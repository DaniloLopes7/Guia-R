#!/usr/bin/env python3
"""Verifica exercícios, desafios e respostas.

Uso: python3 checa_exercicios.py [N|A]    (sem argumento = volume todo)

Por capítulo (1 a 12):
  - existem as subseções "Exercícios" e "Desafios";
  - 8 a 10 caixas `desafio` em Exercícios e exatamente 3 em Desafios;
  - o conjunto de \\resp{N.M} (18rNN.Rnw) é igual ao dos exercícios, sem repetição.
Apêndice A: 15 a 20 caixas em 17_revisao.Rnw, com as respostas \\resp{A.M} em 18rA.Rnw.
Só no volume todo: total de exercícios entre 150 e 170.
Em qualquer modo: nenhuma ocorrência de "Desafios de vestibular" e toda menção a
"Exercício N.M", "Desafio N.M" (caixa da subseção Desafios ou do Apêndice A) e "Capítulo N"
aponta para algo que existe. No volume todo, também 01_capa, 18_apendice e 19_contracapa.
"""
import re
import sys
from collections import Counter

from verif_lib import (Fonte, arquivos_cap, cap_do_argv, caps_a_verificar, encerra, linha, CAPS)

RE_RESP = re.compile(r"\\resp(?:\[[^\]]*\])?\{([^}]+)\}")
ID = r"(?:\d+|A)\.\d+"
RE_EXERC = re.compile(r"Exerc[íi]cios?[~\s]+(" + ID + r"(?:\s*(?:,|e|a|ao)\s*" + ID + r")*)")
RE_DESAF = re.compile(r"Desafios?[~\s]+(" + ID + r"(?:\s*(?:,|e|a|ao)\s*" + ID + r")*)")
RE_CAP = re.compile(r"Cap[íi]tulos?[~\s]+(\d+(?:\s*(?:,|e|a|ao)\s*\d+)*)")
TOTAL_MIN, TOTAL_MAX = 150, 170
EX_MIN, EX_MAX, DESAFIOS, A_MIN, A_MAX = 8, 10, 3, 15, 20


def ids_exercicios(cap, fontes):
    n = sum(fontes[a].n_desafios() for a in arquivos_cap(cap)[0])
    return [f"{cap}.{m}" for m in range(1, n + 1)]


def ids_desafios(cap, fontes):
    """Números das caixas da subseção "Desafios" (no Apêndice A, todas as caixas)."""
    if cap == "A":
        return ids_exercicios(cap, fontes)
    f = fontes[arquivos_cap(cap)[0][0]]
    subs = {s[0]: s for s in f.subsecoes()}
    if "Desafios" not in subs:
        return []
    _, ini, _ = subs["Desafios"]
    antes = f.n_desafios(0, ini)
    return [f"{cap}.{antes + m}" for m in range(1, f.n_desafios(ini, subs["Desafios"][2]) + 1)]


def checa_capitulo(cap, fontes):
    problemas = []
    ensino, resp = arquivos_cap(cap)
    nome = ensino[0]
    f = fontes[nome]
    if cap == "A":
        n = f.n_desafios()
        if not A_MIN <= n <= A_MAX:
            problemas.append(f"exercicios: {nome}: Apêndice A tem {n} desafios de revisão (esperado {A_MIN} a {A_MAX})")
    else:
        subs = {s[0]: s for s in f.subsecoes()}
        for titulo, lo, hi in (("Exercícios", EX_MIN, EX_MAX), ("Desafios", DESAFIOS, DESAFIOS)):
            if titulo not in subs:
                problemas.append(f"exercicios: {nome}: falta a subseção \"{titulo}\"")
                continue
            _, ini, fim = subs[titulo]
            n = f.n_desafios(ini, fim)
            if not lo <= n <= hi:
                esperado = f"{lo}" if lo == hi else f"{lo} a {hi}"
                problemas.append(f"exercicios: {nome}: \"{titulo}\" tem {n} caixas (esperado {esperado})")
    # respostas = exercícios, sem repetição
    esperados = ids_exercicios(cap, fontes)
    achadas = RE_RESP.findall(fontes[resp[0]].base)
    rep = sorted(k for k, v in Counter(achadas).items() if v > 1)
    if rep:
        problemas.append(f"exercicios: {resp[0]}: respostas repetidas: {', '.join(rep)}")
    falta, sobra = sorted(set(esperados) - set(achadas)), sorted(set(achadas) - set(esperados))
    if falta:
        problemas.append(f"exercicios: {resp[0]}: sem resposta para {', '.join(falta)}")
    if sobra:
        problemas.append(f"exercicios: {resp[0]}: resposta sem exercício: {', '.join(sobra)}")
    return problemas


def checa_vestibular(fontes, nomes):
    problemas = []
    for n in nomes:
        for m in re.finditer(r"Desafios\s+de\s+vestibular", fontes[n].base, re.I):
            problemas.append(f"exercicios: {n}:{linha(fontes[n].texto, m.start())}: 'Desafios de vestibular' deve sumir")
    return problemas


def checa_referencias(fontes, nomes, existentes, desafios):
    problemas = []
    for n in nomes:
        f = fontes[n]
        texto = f.prosa.replace("~", " ")
        for m in RE_EXERC.finditer(texto):
            for i in re.findall(ID, m.group(1)):
                if i not in existentes:
                    problemas.append(f"exercicios: {n}:{linha(f.texto, m.start())}: o Exercício {i} não existe")
        for m in RE_DESAF.finditer(texto):
            for i in re.findall(ID, m.group(1)):
                if i not in desafios:
                    problemas.append(f"exercicios: {n}:{linha(f.texto, m.start())}: o Desafio {i} não existe")
        for m in RE_CAP.finditer(texto):
            for k in re.findall(r"\d+", m.group(1)):
                if not 1 <= int(k) <= 12:
                    problemas.append(f"exercicios: {n}:{linha(f.texto, m.start())}: o Capítulo {k} não existe")
    return problemas


def main():
    cap = cap_do_argv(sys.argv, "checa_exercicios.py")
    todos = [n for c in CAPS + ["A"] for g in arquivos_cap(c) for n in g]
    fontes = {n: Fonte(n) for n in todos}
    existentes = {i for c in CAPS + ["A"] for i in ids_exercicios(c, fontes)}
    desafios = {i for c in CAPS + ["A"] for i in ids_desafios(c, fontes)}
    problemas = []
    for c in caps_a_verificar(cap):
        problemas += checa_capitulo(c, fontes)
    if cap is None:
        total = len(existentes)
        if not TOTAL_MIN <= total <= TOTAL_MAX:
            problemas.append(f"exercicios: total de {total} exercícios (esperado {TOTAL_MIN} a {TOTAL_MAX})")
        gerais = ["01_capa.Rnw", "18_apendice.Rnw", "19_contracapa.Rnw"]
        fontes.update({n: Fonte(n) for n in gerais})
        nomes = todos + gerais
    else:
        nomes = [n for g in arquivos_cap(cap) for n in g]
    problemas += checa_vestibular(fontes, nomes)
    problemas += checa_referencias(fontes, nomes, existentes, desafios)
    encerra("exercicios", problemas)


if __name__ == "__main__":
    main()
