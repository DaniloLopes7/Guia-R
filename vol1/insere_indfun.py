"""Insere os marcadores \\indfun{chave}{nome} do Índice de funções.

Para cada recurso de escopo.RECURSOS (menos operadores aritméticos, de comparação e
parênteses), põe `\\indfun` logo antes da primeira ocorrência de `\\code{nome` na prosa do
capítulo que o ensina. Os recursos da chave 0 (sempre permitidos) vão para o primeiro capítulo
em que aparecem em `\\code{}` na prosa. Nunca insere dentro de título de seção nem de argumento
opcional de caixa. Idempotente: quem já tem marcador no volume é pulado.

Uso: python3 insere_indfun.py [--seco]
"""
import re
import sys

import escopo
from verif_lib import AQUI, CAPS, Fonte, arquivos_cap, ler, arq, trechos_code

FORA = {"+", "-", "*", "/", "^", "(", ")", "[", "<-", "?", "==", "!=", "<", ">", "<=", ">="}
SIMBOLOS = {"%/%": "divint", "%%": "resto", "%in%": "em", "%*%": "matmul", "&": "e", "|": "ou",
            "!": "nao", "$": "cifrao", ":": "doispontos"}


def chave(nome):
    return SIMBOLOS.get(nome, nome)


def escapa(nome):
    return (nome.replace("_", "\\_").replace("%", "\\%").replace("$", "\\$").replace("&", "\\&")
            .replace("|", "\\textbar{}"))


def casa(conteudo, nome):
    """Recurso com nome de palavra: o \\code{} começa com ele; operador: aparece em qualquer ponto."""
    if re.match(r"[\w.]", nome[-1]):
        if not conteudo.startswith(nome):
            return False
        return not re.match(r"[\w.]", conteudo[len(nome):len(nome) + 1])
    if nome == ":" and conteudo.strip() != ":" and not re.fullmatch(r"[\w.()+\-]+:[\w.()+\-]+", conteudo):
        return False
    if nome == "$" and not re.search(r"[\w)]\$[\w.]", conteudo):
        return False
    i = conteudo.find(nome)
    while i >= 0:
        resto = conteudo[i + len(nome):i + len(nome) + 1]
        ant = conteudo[i - 1:i] if i else ""
        if nome == "!" and resto == "=":
            pass
        elif nome in ("&", "|", ":") and (resto == nome or ant == nome):
            pass
        else:
            return True
        i = conteudo.find(nome, i + 1)
    return False


def em_argumento_proibido(base, pos):
    """True se pos está num título (\\subsection etc.), em \\capitulo/\\parte ou em [...] de caixa."""
    ini = base.rfind("\n", 0, pos) + 1
    for m in re.finditer(r"\\(?:sub)*section\*?\{|\\capitulo(?:\[[^\]]*\])?\{|\\parte\{|\\paragraph\{"
                         r"|\\def\\cbtitle\{|\\caption\{", base[max(0, pos - 3000):pos]):
        k = max(0, pos - 3000) + m.end()
        prof = 1
        while k < len(base) and prof and k < pos:
            prof += (base[k] == "{") - (base[k] == "}")
            k += 1
        if k >= pos and prof:
            return True
    # opcional de \begin{caixa}[...] na mesma linha ou nas anteriores até fechar
    for m in re.finditer(r"\\begin\{\w+\}\[", base[max(0, pos - 600):pos]):
        k = max(0, pos - 600) + m.end()
        prof = 1
        while k < len(base) and prof and k < pos:
            prof += (base[k] == "[") - (base[k] == "]")
            k += 1
        if k >= pos and prof:
            return True
    return False


CAIXAS_FRACAS = ("atento", "observacao", "conexao", "desafio")


def caixas(base):
    """(tipo, início da linha do \\begin, fim da linha do \\begin, fim da caixa)."""
    res = []
    for m in re.finditer(r"\\begin\{(\w+)\}", base):
        e = re.compile(r"\\end\{" + m.group(1) + r"\}").search(base, m.end())
        if e:
            res.append((m.group(1), m.start(), base.find("\n", m.end()), e.end()))
    return res


def primeira_ocorrencia(nome, arqs):
    """(arquivo, deslocamento) onde o recurso é ensinado: o corpo da caixa `definicao` cujo título
    cita o recurso; senão a primeira \\code{nome} na prosa, fora do parágrafo de abertura do
    capítulo e de caixas atento/observacao/conexao/desafio (que só o mencionam)."""
    for a in arqs:
        f = Fonte(a)
        m1 = re.search(r"\\subsection\*?\{", f.base)
        ini = m1.start() if m1 else 0          # o parágrafo de abertura do capítulo não conta
        cs = caixas(f.base)
        for tipo, b0, b1, fim in cs:
            if tipo != "definicao" or b0 < ini:
                continue
            titulo = f.base[b0:b1]
            if "[" not in titulo:
                continue
            titulo = titulo[titulo.index("["):]
            if any(casa(c, nome) for c, _ in trechos_code(titulo)[0]):
                for cont, off in f.codes:
                    if b1 < off < fim and casa(cont, nome):
                        return a, off - 6
                return a, b1 + 1
        for fracas in (False, True):           # 2ª passada: só se o recurso só aparece em caixa fraca
            for cont, off in f.codes:
                if off < ini:
                    continue
                if not fracas and any(t in CAIXAS_FRACAS and b0 < off < fim for t, b0, _, fim in cs):
                    continue
                if casa(cont, nome) and not em_argumento_proibido(f.base, off - 6):
                    return a, off - 6
    return None


def main():
    seco = "--seco" in sys.argv
    marcados = set()
    for n in range(1, 13):
        for a in arquivos_cap(n)[0]:
            marcados.update(re.findall(r"\\indfun\{([^}]*)\}", ler(a)))
    todos = {n: arquivos_cap(n)[0] for n in CAPS}
    pedidos = []                      # (nome, [arquivos onde procurar])
    vistos = set()
    for cap in sorted(escopo.RECURSOS):
        for nome in escopo.RECURSOS[cap]:
            if nome in FORA or nome in vistos:
                continue
            vistos.add(nome)
            if cap == 0:
                arqs = [a for n in CAPS for a in todos[n]]
            else:
                arqs = todos[cap]
            pedidos.append((nome, arqs))
    inserções = {}                    # arquivo -> [(deslocamento, texto)]
    faltam = []
    for nome, arqs in pedidos:
        if chave(nome) in marcados:
            continue
        r = primeira_ocorrencia(nome, arqs)
        if r is None:
            faltam.append(nome)
            continue
        inserções.setdefault(r[0], []).append((r[1], f"\\indfun{{{chave(nome)}}}{{{escapa(nome)}}}"))
    for a, itens in inserções.items():
        t = ler(a)
        for off, txt in sorted(itens, reverse=True):
            t = t[:off] + txt + t[off:]
        if not seco:
            with open(arq(a), "w", encoding="utf-8") as f:
                f.write(t)
    n = sum(len(v) for v in inserções.values())
    print(f"insere_indfun: {n} marcadores inseridos, {len(marcados)} já existiam")
    if faltam:
        print("sem \\code{} na prosa (sem marcador):", " ".join(faltam))


if __name__ == "__main__":
    main()
