"""Gera 18z_indice.Rnw: o Índice de funções (recursos do R e página da primeira aparição).

Lê os marcadores \\indfun{chave}{nome} dos .Rnw (inseridos por insere_indfun.py) e escreve
a lista em ordem alfabética (ignorando %, . e $), em 3 colunas. O arquivo é gerado: não edite.
Uso: python3 gera_indice.py   (o build.sh roda antes de concatenar os .Rnw)
"""
import glob
import os
import re

from verif_lib import AQUI, desfaz_escapes

SAIDA = "18z_indice.Rnw"


def chave_ordem(nome):
    cru = desfaz_escapes(nome).replace("\\textbar{}", "|")
    base = re.sub(r"[%.$]", "", cru).lower()
    simbolo = not re.match(r"[a-z0-9]", base)       # operadores e símbolos primeiro
    return (0 if simbolo else 1), base, cru.lower()


def main():
    itens = {}
    for p in sorted(glob.glob(os.path.join(AQUI, "[0-9][0-9]*.Rnw"))):
        if os.path.basename(p) == SAIDA or os.path.basename(p).startswith("00_"):
            continue
        with open(p, encoding="utf-8") as f:
            t = f.read()
        for linha in t.split("\n"):
            if linha.lstrip().startswith("%"):
                continue
            for m in re.finditer(r"\\indfun\{([^}]*)\}\{((?:[^{}]|\{[^{}]*\})*)\}", linha):
                itens.setdefault(m.group(1), m.group(2))
    ordem = sorted(itens.items(), key=lambda kv: chave_ordem(kv[1]))
    out = [
        "% =====================================================================",
        "% GERADO por gera_indice.py: não edite (o build.sh recria este arquivo).",
        "\\clearpage\\phantomsection\\addcontentsline{toc}{section}{Índice de funções}%",
        "\\markboth{Índice de funções}{}%",
        "{\\grot\\bfseries\\fontsize{14.5}{18}\\selectfont\\color{ink}Índice de funções}\\par",
        "{\\color{line}\\rule{\\linewidth}{0.6pt}}\\par\\vspace{3pt}",
        "{\\grot\\footnotesize\\color{ink2}Cada recurso do R aparece com a página em que o guia o apresenta"
        " pela primeira vez.}\\par\\vspace{8pt}",
        "\\begingroup\\fontsize{8.8}{10.6}\\selectfont\\raggedcolumns\\setlength{\\columnsep}{14pt}\\setlength{\\parskip}{1.2pt}",
        "\\begin{multicols}{3}",
    ]
    for chave, nome in ordem:
        nome = re.sub(r"(?<!\\)_", r"\\_", nome)
        out.append(f"\\noindent\\code{{{nome}}}\\leaders\\hbox to 0.7em{{\\hss.\\hss}}\\hfill"
                   f"\\hyperref[fn:{chave}]{{\\pageref*{{fn:{chave}}}}}\\par")
    out += ["\\end{multicols}", "\\endgroup", ""]
    with open(os.path.join(AQUI, SAIDA), "w", encoding="utf-8") as f:
        f.write("\n".join(out))
    print(f"gera_indice: {len(ordem)} recursos em {SAIDA}")


if __name__ == "__main__":
    main()
