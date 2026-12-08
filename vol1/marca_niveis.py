"""Marca o nível de dificuldade de cada exercício com \\nivel{n} logo antes do \\begin{desafio}.

Regra (documentada no AGENTS.md):
- subseção Exercícios: a metade com os enunciados mais curtos fica com nível 1, a outra com 2;
- subseção Desafios: nível 3 (várias etapas, juntando capítulos);
- Apêndice A: enunciados até a mediana de tamanho ficam com 2, os demais com 3.
Rodar de novo recalcula tudo (remove os \\nivel antigos antes).
"""
import glob, re, statistics

ENV = re.compile(r"(\\nivel\{\d\}\n)?(\\begin\{desafio\}.*?\\end\{desafio\})", re.S)


def tamanho(txt):
    return len(re.sub(r"\\[a-zA-Z]+|[{}\[\]]", "", txt).split())


def marca(texto, niveis):
    it = iter(niveis)
    return ENV.sub(lambda m: "\\nivel{%d}\n%s" % (next(it), m.group(2)), texto)


def niveis_capitulo(texto):
    corte = texto.find("\\subsection{Desafios}")
    ex = [m for m in ENV.finditer(texto) if corte < 0 or m.start() < corte]
    tams = sorted(tamanho(m.group(2)) for m in ex)
    med = statistics.median(tams) if tams else 0
    out = []
    for m in ENV.finditer(texto):
        if corte >= 0 and m.start() > corte:
            out.append(3)
        else:
            out.append(1 if tamanho(m.group(2)) <= med else 2)
    return out


def niveis_apendice(texto):
    tams = [tamanho(m.group(2)) for m in ENV.finditer(texto)]
    med = statistics.median(tams)
    return [2 if t <= med else 3 for t in tams]


if __name__ == "__main__":
    for f in sorted(glob.glob("[0-9][0-9]_c*.Rnw")) + ["17_revisao.Rnw"]:
        s = open(f, encoding="utf-8").read()
        nv = niveis_apendice(s) if f.startswith("17_") else niveis_capitulo(s)
        open(f, "w", encoding="utf-8").write(marca(s, nv))
        print(f, "".join(map(str, nv)))
