"""Mede o preenchimento de cada página do livro e lista as problemáticas.

- Capas (página inteira com imagem) são ignoradas.
- Página de fim de capítulo (a seguinte é uma capa): problema se o conteúdo ocupar menos de 22%.
- Página no meio do capítulo: problema se terminar antes de 62% da área útil
  (buraco grande antes de um bloco que não coube).
Uso: python3 checa_paginas.py livro.pdf
"""
import re
import sys
import warnings
warnings.filterwarnings("ignore")
import fitz

MM = 72 / 25.4
TOPO, BASE = 27 * MM, (297 - 27) * MM          # área útil (sem cabeçalho e rodapé)
ALTURA = BASE - TOPO


def eh_capa(pg):
    for img in pg.get_images(full=True):
        for r in pg.get_image_rects(img[0]):
            if r.width > pg.rect.width * 0.95 and r.height > pg.rect.height * 0.95:
                return True
    return False


def extensao(pg):
    ys = []
    for b in pg.get_text("blocks"):
        x0, y0, x1, y1 = b[:4]
        if y1 > TOPO - 2 and y0 < BASE + 2:
            ys += [max(y0, TOPO), min(y1, BASE)]
    for d in pg.get_drawings():
        r = d["rect"]
        if r.height < pg.rect.height * 0.9 and r.y1 > TOPO and r.y0 < BASE:
            ys += [max(r.y0, TOPO), min(r.y1, BASE)]
    for img in pg.get_images(full=True):
        for r in pg.get_image_rects(img[0]):
            if r.y1 > TOPO and r.y0 < BASE:
                ys += [max(r.y0, TOPO), min(r.y1, BASE)]
    if not ys:
        return 0.0, 0.0
    return (min(ys) - TOPO) / ALTURA, (max(ys) - TOPO) / ALTURA


def main(caminho):
    doc = fitz.open(caminho)
    toc = open(caminho.replace(".pdf", ".toc"), encoding="utf-8").read()
    paginas_capa = {int(p) for p in re.findall(r"\\contentsline \{section\}.*?\}\{(\d+)\}\{section", toc)}
    capas = [eh_capa(p) or (i + 1) in paginas_capa for i, p in enumerate(doc)]
    problemas = []
    for i, pg in enumerate(doc):
        if capas[i] or i < 5:
            continue
        ini, fim = extensao(pg)
        ultima = i + 1 >= len(doc) or capas[i + 1]
        if ultima and (fim - ini) < 0.22:
            problemas.append((i + 1, "fim de capítulo quase vazio", fim - ini))
        elif not ultima and fim < 0.62:
            problemas.append((i + 1, "buraco no meio do capítulo", fim))
    for p, tipo, v in problemas:
        print(f"p.{p:3d}  {tipo:30s} {v:.0%}")
    print(f"total: {len(problemas)} de {len(doc)} páginas")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "livro.pdf")
