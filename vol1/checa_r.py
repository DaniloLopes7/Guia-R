#!/usr/bin/env python3
"""Verifica a execução do R lida em volume1.tex (saída do knitr; rode ./build.sh antes).

Uso: python3 checa_r.py [N|A]    (sem argumento = volume todo)

Erro quando:
  - uma saída traz Error/Erro num bloco cujo rótulo não termina em `_erro` (só as caixas
    "Quando dá erro" mostram erros, com error=TRUE), ou um bloco `_erro` não mostra erro nenhum
    ou termina no erro, sem código nem saída depois do último erro (a correção);
  - uma saída traz Warning/Aviso num bloco que não está em AVISOS_ESPERADOS;
  - um bloco usa runif/sample (e afins) sem set.seed antes, no mesmo arquivo (capítulo ou respostas).
Aviso (não conta como problema, é para revisão humana): `==` entre números com casa decimal.

Como o knitr não grava o rótulo do bloco no .tex, cada saída é ligada ao seu bloco pela ordem:
o i-ésimo `\\def\\cbtitle` do .tex é o i-ésimo bloco incluído dos .Rnw (na ordem do build.sh),
e o título tem de coincidir (senão o verificador avisa que ficou fora de sincronia).
"""
import glob
import os
import re
import sys

from verif_lib import Fonte, arq, arquivos_cap, cap_do_argv, encerra, limpa, linha

# Blocos cujo aviso do R é o ponto da explicação (rótulo do bloco). Só amplie com motivo:
AVISOS_ESPERADOS = {
    "c1_raizes",     # sqrt(-4) mostra "NaNs produzidos": o Cap. 1 ensina a ler esse aviso
}
SORTEIOS = ["runif", "sample", "sample.int", "rnorm", "rbinom", "rpois", "rexp"]
RE_SORTEIO = re.compile(r"(?<![\w.$])(" + "|".join(re.escape(s) for s in SORTEIOS) + r")\s*\(")
RE_SEED = re.compile(r"(?<![\w.$])set\.seed\s*\(")
RE_IGUAL_DEC = re.compile(r"==")
RE_DEC = re.compile(r"(?<![\w.])\d+\.\d+")
RE_ERRO = re.compile(r"(?:\\#\\#|##)\s*(?:Error|Erro)\b")
RE_AVISO = re.compile(r"(?:\\#\\#|##)\s*(?:Warning|Aviso)\b")
# a mensagem de erro do knitr vem pintada com errorcolor (dentro ou fora do alltt)
RE_ERRO_KNITR = re.compile(r"\\color\{errorcolor\}")
# o \def do bloco do knitr vem colado em \begin{knitrout} (o pos_tex.py pode mexer no \cbmodo);
# o do verbatim de codecard escrito no .Rnw não
RE_TITULO = re.compile(r"\\def\\cbtitle\{(.*?)\}\\def\\cbmodo\{[^\n]*?\}\s*(?=\\begin\{knitrout\})")


def ordem_do_build():
    nomes = sorted(os.path.basename(p) for p in glob.glob(arq("[01][0-9]*.Rnw")))
    return [n for n in nomes if not n.startswith("00_") and n != "volume1.Rnw"]


def capitulo_do_arquivo(nome):
    m = re.match(r"\d\d_c(\d\d)_", nome) or re.match(r"18r(\d\d)\.", nome)
    if m:
        return int(m.group(1))
    return "A" if nome in ("17_revisao.Rnw", "18rA.Rnw") else None


def escapa_titulo(t):
    return re.sub(r"([_%&#$])", r"\\\1", t)


def titulo_do_chunk(c):
    m = re.search(r'titulo\s*=\s*"((?:[^"\\]|\\.)*)"', c["opts"])
    return escapa_titulo(m.group(1)) if m else "Código R"


def main():
    cap = cap_do_argv(sys.argv, "checa_r.py")
    caminho_tex = arq("volume1.tex")
    if not os.path.exists(caminho_tex):
        encerra("r", ["r: volume1.tex não existe: rode ./build.sh antes"])
    tex = open(caminho_tex, encoding="utf-8").read()
    # blocos incluídos, na ordem do build
    blocos = []
    for nome in ordem_do_build():
        f = Fonte(nome)
        for c in f.chunks:
            if c["include"]:
                blocos.append((nome, f, c))
    # saídas do tex, uma por bloco
    marcas = list(RE_TITULO.finditer(tex))
    problemas, avisos = [], []
    if len(marcas) != len(blocos):
        problemas.append(f"r: volume1.tex tem {len(marcas)} blocos e os .Rnw têm {len(blocos)}: "
                         f"o build está desatualizado ou o knitr parou num erro? (rode ./build.sh; "
                         f"se o knitr abortou, ./roda_ate.sh A mostra o bloco que falha)")
    else:
        for i, (m, (nome, f, c)) in enumerate(zip(marcas, blocos)):
            fim = marcas[i + 1].start() if i + 1 < len(marcas) else len(tex)
            saida = tex[m.end():fim]
            if m.group(1) != titulo_do_chunk(c):
                problemas.append(f"r: bloco {i + 1} ({nome}, {c['label']}): título do .tex "
                                 f"'{m.group(1)}' difere do .Rnw: fora de sincronia")
                continue
            if cap is not None and capitulo_do_arquivo(nome) != cap:
                continue
            onde = f"{nome}:{linha(f.texto, c['off'])}"
            secs = re.findall(r"\\begin\{alltt\}(.*?)\\end\{alltt\}", saida, re.S)
            tem_erro = bool(RE_ERRO_KNITR.search(saida)) or any(RE_ERRO.search(s) for s in secs)
            if c["label"].endswith("_erro"):
                if not tem_erro:
                    problemas.append(f"r: {onde}: bloco {c['label']} (caixa de erro) não mostra erro nenhum")
                else:
                    # depois do último erro tem de vir a correção: código ou saída
                    bloco = saida.split("\\end{knitrout}")[0]
                    ult = list(RE_ERRO_KNITR.finditer(bloco))
                    resto = bloco[bloco.find("\n", ult[-1].end()) + 1:] if ult else ""
                    if ult and not re.search(r"\\hl[a-z]+\{|\\color\{ghOut\}", resto):
                        problemas.append(f"r: {onde}: bloco {c['label']} (caixa de erro) termina no "
                                         f"erro: falta a correção executada depois dele")
            elif tem_erro:
                problemas.append(f"r: {onde}: bloco {c['label']} tem saída com Error/Erro")
            for sec in secs:
                if RE_AVISO.search(sec) and c["label"] not in AVISOS_ESPERADOS:
                    problemas.append(f"r: {onde}: bloco {c['label']} tem saída com Warning/Aviso (não esperado)")
    # sorteios sem set.seed antes, no mesmo arquivo
    for nome in ordem_do_build():
        k = capitulo_do_arquivo(nome)
        if k is None or (cap is not None and k != cap):
            continue
        f = Fonte(nome)
        viu_seed = False
        for c in f.chunks:
            if not c["include"]:
                continue
            cod = limpa(c["codigo"])
            ln0 = linha(f.texto, c["off_corpo"])
            for n, texto in enumerate(cod.split("\n")):
                if RE_SEED.search(texto):
                    viu_seed = True
                m = RE_SORTEIO.search(texto)
                if m and not viu_seed:
                    problemas.append(f"r: {nome}:{ln0 + n}: {m.group(1)}() sem set.seed antes neste arquivo")
                if "==" in texto and RE_DEC.search(texto):
                    avisos.append(f"r: aviso: {nome}:{ln0 + n}: '==' com número decimal: {texto.strip()[:70]}")
    for a in avisos:
        print(a)
    if avisos:
        print(f"r: {len(avisos)} avisos para revisão humana (não contam como problema)")
    encerra("r", problemas)


if __name__ == "__main__":
    main()
