#!/usr/bin/env python3
"""Verifica o limite de escopo do R (escopo.RECURSOS).

Uso: python3 checa_escopo.py [N|A]    (sem argumento = volume todo)

Para o capítulo N, coleta os nomes chamados (`nome(`), os operadores (`%...%`, `$`, `[[`) e as
palavras especiais (`pi`, `Inf`, `else`...) nos blocos de código e nos \\code{} de NN_cNN_*.Rnw
e de 18rNN.Rnw (Apêndice A = 17_revisao.Rnw + 18rA.Rnw, limite = Cap. 8). Erro quando:
  - o nome não está em RECURSOS[0..N] (fora da tabela, ou só ensinado num capítulo posterior);
  - uma função compartilhada é definida com assinaturas diferentes em dois lugares;
  - um bloco de código chama (ou passa pelo nome) uma função compartilhada antes do capítulo que
    a define (escopo.CAP_DA_FUNCAO; Apêndice A = até o Cap. 8);
  - no Cap. 1, falta um item de OBRIGATORIOS_CAP1.
Nomes definidos no próprio volume (`nome <- function`, parâmetros, variáveis) são ignorados.
"""
import glob
import os
import re
import subprocess
import sys

import escopo
from verif_lib import (Fonte, arq, arquivos_cap, cap_do_argv, caps_a_verificar, definicoes,
                       atribuidos, parametros, encerra, limite_cap, limpa, linha, CAPS)

NIVEL = escopo.nivel()
RE_CHAMADA = re.compile(r"(?<![\w.$@])([A-Za-z.][\w.]*)\s*\(")
RE_OPER = re.compile(r"%[^%\s]*%")
RE_CIFRAO = re.compile(r"(?<=[\w)\]])\$(?=[A-Za-z.])")
RE_COLCH2 = re.compile(r"\[\[")
BARE = ["pi", "Inf", "NaN", "NA", "NULL", "TRUE", "FALSE", "else", "repeat", "break", "next", ".Machine"]
RE_BARE = re.compile(r"(?<![\w.$@])(" + "|".join(re.escape(b) for b in BARE) + r")(?![\w.])")
# função passada pelo nome, como em sapply(x, sum) ou Reduce(mdc, v)
RE_PASSADA = re.compile(r"[(,]\s*([A-Za-z.][\w.]*)\s*(?=[,)])")
RE_PALAVRA = re.compile(r"^[A-Za-z.][\w.]*$")
# símbolos do inventário do Cap. 1; & e | contam só sozinhos (não como parte de && e ||)
SIMBOLOS = {"&": re.compile(r"(?<!&)&(?!&)"), "|": re.compile(r"(?<!\|)\|(?!\|)"),
            "==": re.compile(r"=="), "!=": re.compile(r"!="), "?": re.compile(r"\?")}
# && e || não estão na tabela de recursos: aparecem como "fora da tabela"
RE_LOGICO2 = re.compile(r"&&|\|\|")
# negação (sem contar !=)
RE_NAO = re.compile(r"!(?!=)")


def todos_os_arquivos():
    nomes = sorted(os.path.basename(p) for p in glob.glob(arq("*.Rnw")))
    return [n for n in nomes if n != "volume1.Rnw" and re.match(r"(\d\d_c\d\d_|17_|18r)", n)]


def funcoes_do_r():
    """Nomes de funções do R base e dos pacotes que vêm carregados (base, stats, graphics, utils,
    grDevices, methods), obtidos uma vez do próprio R. Sem Rscript, devolve o vazio."""
    expr = ('x <- unlist(lapply(c("package:base","package:stats","package:graphics","package:utils",'
            '"package:grDevices","package:methods"), function(p) ls(p, all.names=TRUE)));'
            'cat(unique(x[vapply(x, exists, NA, mode="function")]), sep="\\n")')
    try:
        r = subprocess.run(["Rscript", "-e", expr], capture_output=True, text=True, timeout=60)
        nomes = set(r.stdout.split())
    except (OSError, subprocess.SubprocessError):
        nomes = set()
    if not nomes:
        print("escopo: AVISO: não consegui listar as funções do R com o Rscript; nomes que "
              "recebem valor com <- podem esconder funções do R nesta execução", file=sys.stderr)
    return nomes


class Mundo:
    """Nomes definidos pelo próprio guia. Regra de quem pode ser chamado como `nome(`:
      1. funções definidas com `nome <- function` em qualquer lugar do volume;
      2. parâmetros de `function(...)` do MESMO trecho de código (f(x) dentro de compor(f, g));
      3. nomes que recebem valor com `<-` em qualquer lugar do volume, SE não forem uma função do
         R (base/stats/graphics/utils/...): assim `h <- compor(f, g)` e depois `h(2)` passa, mas
         `cor(...)`, `beta(...)` e `col(...)` continuam sujeitos à tabela de recursos.
    `nome =` no começo de linha (argumento nomeado) nunca esconde nada."""

    def __init__(self, fontes):
        self.funcoes, atrib = set(), set()
        for f in fontes.values():
            for cod, _ in f.trechos():
                self.funcoes.update(nome for nome, _, _ in definicoes(cod))
                atrib |= atribuidos(cod)
        self.funcoes_r = funcoes_do_r() if atrib else set()
        self.valores = {a for a in atrib if a not in self.funcoes_r}
        self.chamaveis_globais = self.funcoes | self.valores


def tokens(cod, mundo):
    """Recursos usados num trecho: lista de (nome, deslocamento no código limpo), mais o código limpo."""
    c = limpa(cod)
    res = []
    locais = parametros(cod)                   # parâmetros de function(...) deste trecho
    for m in RE_CHAMADA.finditer(c):
        if m.group(1) not in mundo.chamaveis_globais and m.group(1) not in locais:
            res.append((m.group(1), m.start()))
    res += [(m.group(0), m.start()) for m in RE_OPER.finditer(c)]
    res += [("$", m.start()) for m in RE_CIFRAO.finditer(c)]
    res += [("[[", m.start()) for m in RE_COLCH2.finditer(c)]
    res += [(m.group(0), m.start()) for m in RE_LOGICO2.finditer(c)]
    res += [("!", m.start()) for m in RE_NAO.finditer(c)]
    res += [(m.group(1), m.start()) for m in RE_BARE.finditer(c)]
    for m in RE_PASSADA.finditer(c):
        nome = m.group(1)
        if nome in NIVEL and nome not in mundo.funcoes and nome not in locais \
                and nome not in atribuidos(cod) and nome not in BARE:
            res.append((nome, m.start(1)))
    return res, c


def usos(fonte, mundo):
    """nome -> (arquivo:linha) do primeiro uso, e o conjunto de tudo o que aparece (para o Cap. 1)."""
    achados, presentes = {}, set()
    # um \\code{} com uma palavra só (\\code{while}, \\code{sapply}) também é um uso do recurso
    simples = {ln_cod for ln_cod in fonte.trechos_code() if RE_PALAVRA.match(ln_cod[0].strip())}
    for cod, ln in fonte.trechos():
        toks, c = tokens(cod, mundo)
        if (cod, ln) in simples:
            nome = cod.strip()
            if nome in NIVEL and nome not in mundo.funcoes:
                toks = toks + [(nome, c.find(nome))]
        presentes.update(s for s, rx in SIMBOLOS.items() if rx.search(c))
        for nome, off in toks:
            presentes.add(nome)
            achados.setdefault(nome, f"{fonte.nome}:{ln + c.count(chr(10), 0, off)}")
    return achados, presentes


def checa_capitulo(cap, fontes, mundo):
    problemas = []
    lim = limite_cap(cap)
    ensino, resp = arquivos_cap(cap)
    todos, usados_cap1 = {}, set()
    for nome in ensino + resp:
        achados, presentes = usos(fontes[nome], mundo)
        for k, v in achados.items():
            todos.setdefault(k, v)
        if nome in ensino and cap == 1:
            usados_cap1 = presentes
    for nome, onde in sorted(todos.items(), key=lambda kv: kv[1]):
        k = NIVEL.get(nome)
        if k is None:
            problemas.append(f"escopo: {onde}: '{nome}' está fora da tabela de recursos (§6)")
        elif k > lim:
            problemas.append(f"escopo: {onde}: '{nome}' só é ensinado no Cap. {k} (limite aqui: Cap. {lim})")
    problemas += compartilhadas_antes(cap, ensino + resp, fontes)
    if cap == 1:
        for item in escopo.OBRIGATORIOS_CAP1:
            if item not in usados_cap1:
                problemas.append(f"escopo: Cap. 1: falta '{item}' (inventário obrigatório do Cap. 1)")
    return problemas


def compartilhadas_antes(cap, nomes, fontes):
    """Chamada (ou passagem pelo nome) de função compartilhada, num bloco de código, antes do
    capítulo que a define. Um arquivo que define a própria função não é acusado por ela, e um
    parâmetro ou variável local de mesmo nome (como `inversa` em regra3) também não."""
    lim = limite_cap(cap)
    problemas = []
    for nome in nomes:
        f = fontes[nome]
        definidas = {fn for c in f.chunks for fn, _, _ in definicoes(c["codigo"])}
        for c in f.chunks:
            cod = limpa(c["codigo"])
            ln0 = linha(f.texto, c["off_corpo"])
            locais = parametros(c["codigo"]) | atribuidos(c["codigo"])   # inversa = FALSE etc.
            achados = [(m.group(1), m.start(1)) for m in RE_CHAMADA.finditer(cod)]
            achados += [(m.group(1), m.start(1)) for m in RE_PASSADA.finditer(cod)]
            for fn, off in sorted(achados, key=lambda t: t[1]):
                k = escopo.CAP_DA_FUNCAO.get(fn)
                if k is not None and k > lim and fn not in definidas and fn not in locais:
                    problemas.append(f"escopo: {nome}:{ln0 + cod.count(chr(10), 0, off)}: '{fn}' "
                                     f"é definida no Cap. {k} (limite aqui: Cap. {lim})")
    return problemas


def checa_assinaturas(fontes, caps):
    """Mesma função compartilhada definida com assinaturas diferentes (olhando os capítulos 1..máx
    e as respostas) = erro. Em modo de um capítulo, só conta se um dos lugares estiver nele."""
    # as respostas do Apêndice A rodam depois de tudo: para o 'A', vale o volume inteiro
    cap_max = 12 if "A" in caps else max(caps)
    alvo = set()
    for c in caps:
        e, r = arquivos_cap(c)
        alvo.update(e + r)
    arquivos = []
    for k in CAPS[:cap_max]:
        arquivos += arquivos_cap(k)[0]
    for k in CAPS[:cap_max]:
        arquivos += arquivos_cap(k)[1]
    if "A" in caps:
        e, r = arquivos_cap("A")
        arquivos += e + r
    defs = {}
    for nome in arquivos:
        f = fontes[nome]
        for c in f.chunks:
            ln0 = linha(f.texto, c["off_corpo"])
            for fn, sig, _ in definicoes(c["codigo"]):
                if fn in escopo.FUNCOES_COMPARTILHADAS:
                    defs.setdefault(fn, []).append((sig, f"{nome}:{ln0}"))
    problemas = []
    for fn, lista in sorted(defs.items()):
        sigs = {s for s, _ in lista}
        if len(sigs) > 1 and any(onde.split(":")[0] in alvo for _, onde in lista):
            detalhe = "; ".join(f"({s}) em {onde}" for s, onde in lista)
            problemas.append(f"escopo: '{fn}' definida com assinaturas diferentes: {detalhe}")
    return problemas


def main():
    cap = cap_do_argv(sys.argv, "checa_escopo.py")
    fontes = {n: Fonte(n) for n in todos_os_arquivos()}
    mundo = Mundo(fontes)
    caps = caps_a_verificar(cap)
    problemas = []
    for c in caps:
        problemas += checa_capitulo(c, fontes, mundo)
    problemas += checa_assinaturas(fontes, caps)
    encerra("escopo", problemas)


if __name__ == "__main__":
    main()
