"""Pós-processa o livro.tex gerado pelo knitr, antes do XeLaTeX.

Cada bloco de código (kframe) vira um único ambiente alltt em que cada linha termina com
\\linhapresa (proíbe a quebra de página depois dela) ou \\linhalivre (permite). Assim o bloco
pode se dividir entre páginas, mas nunca deixa um pedaço com menos de MIN+1 (4) linhas sozinho
no pé ou no topo de uma página (o checa_layout.py cobra MIN = 3: a linha a mais é folga, e
mudar para exatamente MIN mexeria na paginação do volume inteiro sem ganho), nunca separa um comando da saída logo abaixo dele e nunca corta ao
meio uma saída de até SAIDA_CURTA linhas. Blocos com até CURTO linhas ficam indivisíveis.

Por que não \\nopagebreak: no alltt, o fim de cada linha é um \\par seguido de
\\penalty\\interlinepenalty (0), que é um ponto de quebra legal mesmo depois do \\penalty10000
do \\nopagebreak; o \\vsplit do tcolorbox quebrava ali. As duas macros (no preâmbulo) mudam o
próprio \\interlinepenalty da linha: 10000 (presa) ou 0 (livre). As linhas de saída começam com
\\leavevmode, para a cor não abrir outro ponto de quebra antes delas.
"""
import re
import sys

MIN = 3
CURTO = 6
SAIDA_CURTA = 5


def escapa_verbatim(linha):
    return (linha.replace("\\", "\\textbackslash{}").replace("{", "\\{").replace("}", "\\}")
                 .replace("\\textbackslash\\{\\}", "\\textbackslash{}"))


def reescreve(corpo):
    linhas = []                       # cada item: uma linha já pronta para o alltt
    saida = []                        # True se a linha é saída do R (## ...), False se é comando
    modo = None
    for ln in corpo.split("\n"):
        s = ln.strip()
        if s.endswith("\\begin{alltt}"):
            antes = s[: -len("\\begin{alltt}")]
            if antes:
                linhas.append(antes); saida.append(False)
            modo = "alltt"; continue
        if s == "\\end{alltt}":
            modo = None; continue
        if s.endswith("\\begin{verbatim}"):
            antes = s[: -len("\\begin{verbatim}")]
            if antes:
                linhas.append(antes); saida.append(True)
            modo = "verb"; continue
        if s == "\\end{verbatim}":
            modo = None; continue
        if modo == "alltt":
            linhas.append(ln); saida.append(False)
        elif modo == "verb":
            # \\leavevmode antes da cor: um \\color no modo vertical deixa um nó (whatsit) entre as
            # linhas, e a cola logo depois dele vira um ponto de quebra legal (comando no pé da
            # página e a saída dele no topo da seguinte)
            linhas.append("\\leavevmode{\\color{ghOut}" + escapa_verbatim(ln) + "}"); saida.append(True)
        elif s:
            linhas.append(s); saida.append(True)   # mensagens e avisos do R (já em LaTeX)
    while linhas and not linhas[-1].strip():
        linhas.pop(); saida.pop()
    n = len(linhas)
    if n > CURTO:
        # presa[i]: não pode quebrar a página entre a linha i e a i+1. As MIN primeiras e as MIN
        # últimas fronteiras ficam presas: cada pedaço tem pelo menos MIN+1 linhas
        presa = [False] * n
        for i in list(range(min(MIN, n))) + list(range(max(0, n - MIN - 1), n - 1)):
            presa[i] = True
        i = 0
        while i < n:
            if not saida[i]:
                if i + 1 < n and saida[i + 1]:
                    presa[i] = True               # comando e a saída logo abaixo dele
                i += 1; continue
            j = i
            while j + 1 < n and saida[j + 1]:
                j += 1
            if j - i + 1 <= SAIDA_CURTA:          # saída curta (linhas i..j): inteira
                for k in range(i, j):
                    presa[k] = True
            i = j + 1
        for i in range(n - 1):
            linhas[i] = linhas[i] + ("\\linhapresa" if presa[i] else "\\linhalivre")
    modo_caixa = "unbreakable" if n <= CURTO else "breakable"
    return modo_caixa, "\\begin{alltt}\n" + "\n".join(linhas) + "\n\\end{alltt}"


def main(caminho):
    tex = open(caminho, encoding="utf-8").read()
    padrao = re.compile(r"(\\def\\cbmodo\{)(\w+)(\}(?:(?!\\def\\cbmodo).)*?\\begin\{kframe\}\n)(.*?)(\n\\end\{kframe\})", re.S)
    contagem = {"breakable": 0, "unbreakable": 0}

    def troca(m):
        modo, corpo = reescreve(m.group(4))
        contagem[modo] += 1
        return m.group(1) + modo + m.group(3) + corpo + m.group(5)

    tex = padrao.sub(troca, tex)
    # bloco seguido de gráfico: o gráfico não pode ir sozinho para a página seguinte
    junta = re.compile(r"(\\def\\cbmodo\{)(\w+)(\}(?:(?!\\def\\cbmodo).)*?\\end\{kframe\})(\s*\n\{\\centering \\includegraphics)", re.S)
    def com_grafico(m):
        modo = m.group(2)
        if modo == "breakable" and m.group(3).count("\n") <= 18:   # bloco curto + gráfico: um só conjunto
            modo = "unbreakable"
        return (m.group(1) + modo + ",after={\\par\\nopagebreak\\vspace{10pt}\\nopagebreak}"
                + m.group(3) + m.group(4))
    tex, ngraf = junta.subn(com_grafico, tex)
    contagem["com gráfico"] = ngraf
    # o \color{fgcolor} do knitr deixa um nó na lista vertical que permite quebrar a página
    # entre um título e o bloco logo abaixo; a cor não é usada pelo bloco
    tex = tex.replace("\\color{fgcolor}\\begin{kframe}", "\\begin{kframe}")
    # frase que apresenta o bloco (termina em ":") fica na mesma página que ele.
    # Bloco indivisível: basta proibir a quebra entre os dois. Bloco divisível: o tcolorbox
    # só começa o bloco se couber o título e as primeiras linhas; por isso o parágrafo (e o
    # título de seção logo acima dele, se houver) recebe um \precisa com essa altura.
    def frase(m):
        titulo, par, resto = m.group(1) or "", m.group(2), m.group(3)
        modo = re.match(r"\\def\\cbtitle\{[^\n]*?\\def\\cbmodo\{(\w+)", resto).group(1)
        ini = ""
        if modo == "breakable":
            linhas = len(par) // 90 + 1
            ini = "\\precisa{" + str(linhas + MIN + 5 + (2 if titulo else 0)) + "\\baselineskip}\n"
        return "\n\n" + ini + titulo + par + "\\par\\nopagebreak\n\n" + resto
    tex, nfrase = re.subn(r"\n\n((?:\\sub(?:sub)?section\{[^\n]*\}\n)?)((?:(?!\n\n)[^\\])(?:(?!\n\n).)*?:)[ \t]*\n\n(\\def\\cbtitle\{[^\n]*?\\def\\cbmodo\{\w+)",
                          frase, tex, flags=re.S)
    contagem["frase+bloco"] = nfrase
    # resposta que começa com um bloco: o título "Exercício X" só fica no pé da página se
    # couber também o começo do bloco (o bloco inteiro, se ele for indivisível)
    def precisa_resp(m):
        n = m.group(4).count("\n") + 1
        linhas = n if m.group(3) == "unbreakable" else MIN
        return "\\resp[" + str(int(0.85 * linhas + 6.5)) + "]{" + m.group(1) + "}" + m.group(2)
    tex = re.sub(r"\\resp\{([^}]*)\}(\n\\def\\cbtitle\{[^\n]*?\\def\\cbmodo\{(\w+).*?\\begin\{alltt\}\n(.*?)\n\\end\{alltt\})",
                 precisa_resp, tex, flags=re.S)
    open(caminho, "w", encoding="utf-8").write(tex)
    print("blocos:", contagem)


if __name__ == "__main__":
    main(sys.argv[1])
