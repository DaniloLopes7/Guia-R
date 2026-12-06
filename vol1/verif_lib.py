"""Funções comuns dos verificadores (checa_*.py): leitura dos .Rnw, blocos de código,
trechos \\code{}, subseções e o argumento de capítulo.

Convenção dos verificadores: `python3 checa_x.py [N|A]` (sem argumento = volume todo);
imprime uma linha por problema e termina com `<nome>: N problemas`; sai com 0 só se N = 0.
"""
import glob
import os
import re
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
CAPS = list(range(1, 13))
LIMITE_A = 8                      # o Apêndice A revisa os Capítulos 1 a 8


def arq(nome):
    return os.path.join(AQUI, nome)


def arquivos_cap(cap):
    """(arquivos do capítulo, arquivos das respostas) de um capítulo 1..12 ou 'A'."""
    if cap == "A":
        return ["17_revisao.Rnw"], ["18rA.Rnw"]
    achados = sorted(os.path.basename(p) for p in glob.glob(arq(f"[0-9][0-9]_c{cap:02d}_*.Rnw")))
    return achados, [f"18r{cap:02d}.Rnw"]


def limite_cap(cap):
    return LIMITE_A if cap == "A" else cap


def cap_do_argv(argv, nome="checa"):
    """Primeiro argumento que não é arquivo .pdf: número do capítulo, 'A' ou None (volume todo)."""
    args = [a for a in argv[1:] if not a.lower().endswith(".pdf")]
    if not args:
        return None
    a = args[0].upper()
    if a == "A":
        return "A"
    if a.isdigit() and 1 <= int(a) <= 12:
        return int(a)
    print(f"uso: {nome} [1..12|A]", file=sys.stderr)
    sys.exit(2)


def caps_a_verificar(cap):
    return [cap] if cap is not None else CAPS + ["A"]


def ler(nome):
    with open(arq(nome), encoding="utf-8") as f:
        return f.read()


def linha(texto, off):
    return texto.count("\n", 0, off) + 1


def encerra(nome, problemas, extra=""):
    for p in problemas:
        print(p)
    print(f"{nome}: {len(problemas)} problemas{extra}")
    sys.exit(1 if problemas else 0)


# ---------------------------------------------------------------- blocos do .Rnw
RE_CHUNK = re.compile(r"^<<(.*?)>>=[ \t]*\r?\n(.*?)^@[ \t]*$", re.M | re.S)
RE_VERB = re.compile(r"\\begin\{verbatim\}\n?(.*?)\\end\{verbatim\}", re.S)


def chunks(texto):
    """Lista de dicts: label, opts, titulo (bool), include, echo, eval, codigo, off_corpo, off."""
    res = []
    for m in RE_CHUNK.finditer(texto):
        cab = m.group(1)
        partes = [p.strip() for p in cab.split(",", 1)]
        label = partes[0] if "=" not in partes[0] else ""
        res.append({
            "label": label, "opts": cab, "off": m.start(), "off_corpo": m.start(2),
            "codigo": m.group(2),
            "titulo": re.search(r"\btitulo\s*=", cab) is not None,
            "include": not re.search(r"\binclude\s*=\s*(FALSE|F)\b", cab),
            "echo": not re.search(r"\becho\s*=\s*(FALSE|F)\b", cab),
            "eval": not re.search(r"\beval\s*=\s*(FALSE|F)\b", cab),
        })
    return res


def verbatims(texto):
    return [{"codigo": m.group(1), "off_corpo": m.start(1)} for m in RE_VERB.finditer(texto)]


def _branco(m):
    return re.sub(r"[^\n]", " ", m.group(0))


def sem_codigo(texto):
    """Texto com chunks e blocos verbatim apagados (mantém as quebras de linha e os deslocamentos)."""
    t = RE_CHUNK.sub(_branco, texto)
    return RE_VERB.sub(_branco, t)


def sem_comentarios(texto):
    return re.sub(r"(?<!\\)%[^\n]*", lambda m: " " * len(m.group(0)), texto)


_DESFAZ = [(r"\textbackslash{}", "\\"), (r"\textbackslash", "\\"), (r"\textasciitilde{}", "~"),
           (r"\textasciicircum{}", "^"), (r"\textbar{}", "|"), (r"\textbar", "|"), (r"\^{}", "^"),
           (r"\%", "%"), (r"\#", "#"), (r"\_", "_"), (r"\$", "$"), (r"\&", "&"),
           (r"\{", "{"), (r"\}", "}")]


def desfaz_escapes(s):
    for a, b in _DESFAZ:
        s = s.replace(a, b)
    return s


def trechos_code(texto_sem_codigo):
    """Todos os \\code{...} do texto: lista de (conteúdo já sem escapes de LaTeX, deslocamento)
    e o texto com esses trechos trocados por 'CODE' (a prosa)."""
    t = texto_sem_codigo
    achados, prosa, i = [], [], 0
    while True:
        j = t.find("\\code{", i)
        if j < 0:
            prosa.append(t[i:])
            break
        prosa.append(t[i:j])
        k, prof = j + 6, 1
        while k < len(t) and prof:
            c = t[k]
            if c == "\\":
                k += 2
                continue
            prof += (c == "{") - (c == "}")
            k += 1
        achados.append((desfaz_escapes(t[j + 6:k - 1]), j + 6))
        prosa.append("CODE" + "\n" * t[j:k].count("\n"))
        i = k
    return achados, "".join(prosa)


class Fonte:
    """Um arquivo .Rnw já separado em blocos de código, \\code{} e prosa."""

    def __init__(self, nome):
        self.nome = nome
        self.texto = ler(nome)
        self.chunks = chunks(self.texto)
        self.verbs = verbatims(self.texto)
        base = sem_comentarios(sem_codigo(self.texto))
        self.codes, self.prosa = trechos_code(base)
        self.base = base           # texto sem blocos e sem comentários (mantém deslocamentos)

    def blocos(self, so_visiveis=True):
        """Blocos de código (por padrão só os exibidos: sem include=FALSE nem echo=FALSE):
        (codigo, linha da primeira linha, rótulo)."""
        for c in self.chunks:
            if so_visiveis and not (c["include"] and c["echo"]):
                continue
            yield c["codigo"], linha(self.texto, c["off_corpo"]), c["label"] or "chunk"
        for v in self.verbs:
            yield v["codigo"], linha(self.texto, v["off_corpo"]), "verbatim"

    def trechos_code(self):
        """Só os \\code{}: (codigo, linha)."""
        for cod, off in self.codes:
            yield cod, linha(self.texto, off)

    def trechos(self):
        """Todo o código, inclusive o de blocos ocultos (echo=FALSE), e os \\code{}: (codigo, linha)."""
        for cod, ln, _ in self.blocos(so_visiveis=False):
            yield cod, ln
        for cod, off in self.codes:
            yield cod, linha(self.texto, off)

    def subsecoes(self):
        """Lista de (nome, início, fim) das \\subsection; 'fim' = próxima \\subsection ou fim do arquivo."""
        ms = list(re.finditer(r"\\subsection\*?\{", self.base))
        res = []
        for n, m in enumerate(ms):
            fim = ms[n + 1].start() if n + 1 < len(ms) else len(self.texto)
            k, prof = m.end(), 1                  # o título pode ter chaves aninhadas
            while k < len(self.base) and prof:
                prof += (self.base[k] == "{") - (self.base[k] == "}")
                k += 1
            res.append((self.base[m.end():k - 1].strip(), m.start(), fim))
        return res

    def tem_codigo(self, ini, fim):
        return any(ini <= c["off"] < fim and c["include"] and c["echo"] for c in self.chunks) or \
            any(ini <= v["off_corpo"] < fim for v in self.verbs)

    def n_desafios(self, ini=0, fim=None):
        fim = len(self.texto) if fim is None else fim
        return len(re.findall(r"\\begin\{desafio\}", self.base[ini:fim]))


# ---------------------------------------------------------------- limpeza de código R
def limpa(code, manter_strings=False):
    """Código R sem comentários e, por padrão, com cada string trocada por '' (mantém as quebras
    de linha, para os números de linha continuarem valendo)."""
    out, i, n = [], 0, len(code)
    while i < n:
        c = code[i]
        if c in "\"'`":
            j = i + 1
            while j < n and code[j] != c:
                j += 2 if code[j] == "\\" else 1
            corpo = code[i + 1:j]
            out.append(c + corpo + c if manter_strings else c + c + "\n" * corpo.count("\n"))
            i = j + 1
        elif c == "#":
            while i < n and code[i] != "\n":
                i += 1
        else:
            out.append(c)
            i += 1
    return "".join(out)


def args_balanceados(code, abre):
    """Texto entre os parênteses que abrem em code[abre] (que é '(')."""
    prof, k = 0, abre
    while k < len(code):
        prof += (code[k] == "(") - (code[k] == ")")
        k += 1
        if prof == 0:
            return code[abre + 1:k - 1]
    return code[abre + 1:]


def divide_args(args):
    """Divide a lista de argumentos nas vírgulas de nível 0."""
    partes, prof, atual = [], 0, ""
    for ch in args:
        if ch in "([{":
            prof += 1
        elif ch in ")]}":
            prof -= 1
        if ch == "," and prof == 0:
            partes.append(atual)
            atual = ""
        else:
            atual += ch
    if atual.strip():
        partes.append(atual)
    return [p.strip() for p in partes]


RE_DEF = re.compile(r"(?<![\w.$])([A-Za-z.][\w.]*)\s*(?:<<-|<-|=(?!=))\s*function\s*\(")
RE_FUN = re.compile(r"\bfunction\s*\(")


def definicoes(code):
    """Funções definidas em um trecho: lista de (nome, assinatura sem espaços, parâmetros)."""
    c = limpa(code, manter_strings=True)
    res = []
    for m in RE_DEF.finditer(c):
        args = args_balanceados(c, m.end() - 1)
        ps = [p.split("=")[0].strip() for p in divide_args(args)]
        res.append((m.group(1), re.sub(r"\s+", "", args), ps))
    return res


def parametros(code):
    """Nomes de parâmetros de qualquer 'function(...)', inclusive as anônimas."""
    c = limpa(code)
    ps = set()
    for m in RE_FUN.finditer(c):
        for p in divide_args(args_balanceados(c, m.end() - 1)):
            ps.add(p.split("=")[0].strip())
    return ps


RE_ATRIB = re.compile(r"(?<![\w.$])([A-Za-z.][\w.]*)\s*(?:<<-|<-)")


def atribuidos(code):
    """Nomes que recebem valor com `<-` (não conta `nome =`, que costuma ser argumento nomeado)."""
    return set(RE_ATRIB.findall(limpa(code)))
