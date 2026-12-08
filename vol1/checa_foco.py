#!/usr/bin/env python3
"""Verifica o foco no R (o guia deixou de ser de matemática).

Uso: python3 checa_foco.py [N|A]    (sem argumento = volume todo, com capa, apêndice B e contracapa)

Erro quando:
  - uma subseção (exceto Exercícios/Desafios e as do Apêndice A) não tem bloco de código
    (bloco de chunk do knitr ou verbatim de um codecard);
  - a prosa (fora de blocos de código e de \\code{}) traz uma palavra proibida, como palavra
    inteira, sem diferenciar maiúsculas de minúsculas, com plural simples: vestibular, ITA,
    Fuvest, Unicamp, ENEM, Bhaskara, Cardano, Sarrus, demonstração, demonstre, "prove que",
    aula, professor, disciplina, apostila, livro, material/materiais (o guia não tem uso
    legítimo da palavra; regra do AGENTS.md §5.1);
  - uma linha de bloco de código passa de 92 caracteres;
  - um bloco com código visível não tem a opção `titulo`, ou usa `eval=FALSE`
    (regras globais do guia);
  - um \\msg{} (trecho literal de mensagem de erro do R) aparece fora de uma caixa erro.
"""
import re
import sys

from verif_lib import Fonte, arquivos_cap, cap_do_argv, caps_a_verificar, encerra, linha

MAX_LINHA = 92
PROIBIDAS = ["vestibular", "ITA", "Fuvest", "Unicamp", "ENEM", "Bhaskara", "Cardano", "Sarrus",
             "demonstração", "demonstrações", "demonstre", r"prove\s+que", "aula", "professor",
             "disciplina", "apostila", "livro", "material", "materiais"]
RE_PROIBIDAS = re.compile(r"(?<!\w)(" + "|".join(PROIBIDAS) + r")(?:s|es)?(?!\w)", re.I)
ISENTAS = ("Exercícios", "Desafios")
GERAIS = ["01_capa.Rnw", "18_apendice.Rnw", "19_contracapa.Rnw"]


def checa_arquivo(nome, f, exige_codigo):
    problemas = []
    # 1. subseções sem código
    if exige_codigo:
        for titulo, ini, fim in f.subsecoes():
            if titulo.startswith(ISENTAS):
                continue
            if not f.tem_codigo(ini, fim):
                problemas.append(f"foco: {nome}:{linha(f.texto, ini)}: subseção \"{titulo}\" sem bloco de código")
    # 2. palavras proibidas só na prosa
    for m in RE_PROIBIDAS.finditer(f.prosa.replace("~", " ")):
        problemas.append(f"foco: {nome}:{linha(f.prosa, m.start())}: palavra proibida \"{m.group(0)}\"")
    # 3. linhas de bloco longas
    for cod, ln, rotulo in f.blocos():
        for k, texto in enumerate(cod.split("\n")):
            if len(texto) > MAX_LINHA:
                problemas.append(f"foco: {nome}:{ln + k}: linha de {len(texto)} caracteres (máx. {MAX_LINHA}) no bloco {rotulo}")
    # 4. titulo e eval=FALSE
    for c in f.chunks:
        ln = linha(f.texto, c["off"])
        if not c["eval"]:
            problemas.append(f"foco: {nome}:{ln}: bloco {c['label']} usa eval=FALSE")
        if c["include"] and c["echo"] and not c["titulo"]:
            problemas.append(f"foco: {nome}:{ln}: bloco {c['label']} sem a opção titulo")
    # 5. \msg{} (trecho literal de mensagem de erro do R) só dentro das caixas erro
    dentro = [(m.start(), m.end()) for m in
              re.finditer(r"\\begin\{erro\}.*?\\end\{erro\}", f.texto, re.S)]
    for m in re.finditer(r"\\msg\{", f.texto):
        if not any(a <= m.start() < b for a, b in dentro):
            problemas.append(f"foco: {nome}:{linha(f.texto, m.start())}: \\msg{{}} fora de uma caixa erro")
    return problemas


def main():
    cap = cap_do_argv(sys.argv, "checa_foco.py")
    problemas = []
    for c in caps_a_verificar(cap):
        ensino, resp = arquivos_cap(c)
        for n in ensino:
            problemas += checa_arquivo(n, Fonte(n), exige_codigo=(c != "A"))
        for n in resp:
            problemas += checa_arquivo(n, Fonte(n), exige_codigo=False)
    if cap is None:
        for n in GERAIS:
            problemas += checa_arquivo(n, Fonte(n), exige_codigo=False)
    encerra("foco", problemas)


if __name__ == "__main__":
    main()
