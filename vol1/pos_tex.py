"""Pós-processa o livro.tex gerado pelo knitr, antes do XeLaTeX.

Cada bloco de código (kframe) vira um único ambiente alltt em que as primeiras e as últimas
linhas recebem \\nopagebreak. Assim o bloco pode se dividir entre páginas, mas nunca deixa um
pedaço com menos de MIN linhas sozinho no pé ou no topo de uma página. Blocos com até
CURTO linhas ficam indivisíveis.
"""
import re
import sys

MIN = 3
CURTO = 6


def escapa_verbatim(linha):
    return (linha.replace("\\", "\\textbackslash{}").replace("{", "\\{").replace("}", "\\}")
                 .replace("\\textbackslash\\{\\}", "\\textbackslash{}"))


def reescreve(corpo):
    linhas = []                       # cada item: uma linha já pronta para o alltt
    modo = None
    for ln in corpo.split("\n"):
        s = ln.strip()
        if s.endswith("\\begin{alltt}"):
            antes = s[: -len("\\begin{alltt}")]
            if antes:
                linhas.append(antes)
            modo = "alltt"; continue
        if s == "\\end{alltt}":
            modo = None; continue
        if s.endswith("\\begin{verbatim}"):
            antes = s[: -len("\\begin{verbatim}")]
            if antes:
                linhas.append(antes)
            modo = "verb"; continue
        if s == "\\end{verbatim}":
            modo = None; continue
        if modo == "alltt":
            linhas.append(ln)
        elif modo == "verb":
            linhas.append("{\\color{ghOut}" + escapa_verbatim(ln) + "}")
        elif s:
            linhas.append(s)          # mensagens e avisos do R (já em LaTeX)
    while linhas and not linhas[-1].strip():
        linhas.pop()
    n = len(linhas)
    if n > CURTO:
        for i in list(range(min(MIN, n))) + list(range(max(0, n - MIN - 1), n - 1)):
            linhas[i] = linhas[i] + "\\nopagebreak"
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
