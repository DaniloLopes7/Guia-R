"""Calcula quanto descer a arte de cada capa de capítulo para que ela não encoste no texto.
Lê volume1.pdf (posição real de cada linha de texto na capa) e capas/capNN.png (a arte).
Gera capas_desloca.tex com \\def\\deslocaNN{<mm>}. Rodar após uma compilação e recompilar."""
import warnings; warnings.filterwarnings("ignore")
import fitz, numpy as np
from PIL import Image
PAD = 3.0                                   # folga em mm entre texto e arte
d = fitz.open("volume1.pdf")
import re
capas = [i for i, p in enumerate(d)
         if p.get_images() and re.search(r"C\s*A\s*P\s*Í\s*T\s*U\s*L\s*O|A\s*P\s*Ê\s*N\s*D\s*I\s*C\s*E\s*[AB]\b",
                                       p.get_text()[:300])]
linhas = []
for n, i in enumerate(capas, 1):
    pg = d[i]
    caixas = [l["bbox"] for b in pg.get_text("dict")["blocks"] for l in b.get("lines", [])
              if "".join(s["text"] for s in l["spans"]).strip()]
    a = np.array(Image.open(f"capas/cap{n:02d}.png").convert("L")); H, W = a.shape
    fundo = np.median(a[5:50, 5:50]); arte = a < fundo - 60
    mm_x, mm_y = W / 210, H / 297
    # junta as caixas da mesma linha (ex.: título da seção e número da página no sumário)
    fil = {}
    for x0, y0, x1, y1 in caixas:
        k = round(y1)
        a0, b0, a1, b1 = fil.get(k, (x0, y0, x1, y1))
        fil[k] = (min(a0, x0), min(b0, y0), max(a1, x1), max(b1, y1))
    desce = 0.0
    for x0, y0, x1, y1 in fil.values():
        x0, x1, y1 = x0 / 72 * 25.4, x1 / 72 * 25.4, y1 / 72 * 25.4
        c0, c1 = max(0, int((x0 - PAD) * mm_x)), min(W, int((x1 + PAD) * mm_x))
        lin = np.where(arte[:, c0:c1].sum(1) > 0)[0]
        if len(lin):
            topo = lin[0] / mm_y
            desce = max(desce, y1 + PAD - topo)
    linhas.append(f"\\expandafter\\def\\csname desloca{n}\\endcsname{{{desce:.1f}mm}}")
    print(n, i + 1, f"{desce:.1f} mm")
open("capas_desloca.tex", "w").write("\n".join(linhas) + "\n")
