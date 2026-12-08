#!/usr/bin/env python3
"""Verifica o layout do PDF: título solto no pé da página, gráfico separado do código que o
gera, bloco de código partido em lugar proibido (menos de 3 linhas sozinhas no pé ou no topo,
comando separado da saída, saída de até 5 linhas cortada ao meio), frase terminada em ":" no
pé da página com a tabela, o bloco ou a lista que ela apresenta só na página seguinte e conteúdo
além da margem inferior. (O preenchimento das páginas fica com checa_paginas.py.)

Uso: python3 checa_layout.py [N|A] [volume1.pdf]    (sem capítulo = PDF todo)
O intervalo de páginas de cada capítulo vem do volume1.toc, ao lado do PDF.
"""
import os
import re
import sys
import warnings

warnings.filterwarnings("ignore")
import fitz

from verif_lib import AQUI, cap_do_argv, encerra

ALTURA = 842                 # página A4 em pontos
MARGEM_INF = 772             # texto abaixo disso invadiu a margem inferior
TOPO_UTIL, BASE_UTIL = 70, ALTURA - 70          # fora disso: cabeçalho e rodapé


def linhas_da_pagina(pg, teto=BASE_UTIL):
    """Linhas de texto da área útil: (y0, y1, texto, fonte, tamanho)."""
    res = []
    for b in pg.get_text("dict")["blocks"]:
        for l in b.get("lines", []):
            t = "".join(s["text"] for s in l["spans"]).strip()
            y0, y1 = l["bbox"][1], l["bbox"][3]
            if t and TOPO_UTIL < y0 < teto:
                res.append((y0, y1, t, l["spans"][0]["font"], l["spans"][0]["size"]))
    return sorted(res)


def eh_capa(pg):
    """Página com imagem de página inteira (capa e contracapa): fora dos detectores de texto."""
    for img in pg.get_images(full=True):
        for r in pg.get_image_rects(img[0]):
            if r.width > pg.rect.width * 0.95 and r.height > pg.rect.height * 0.95:
                return True
    return False


def titulo_solto(doc, paginas):
    """Último item da página é um título (sans em negrito) ou o rótulo de uma caixa."""
    for i in paginas:
        if eh_capa(doc[i]):
            continue
        ls = linhas_da_pagina(doc[i])
        if not ls:
            continue
        y0, y1, t, fonte, tam = ls[-1]
        if "Grotesk" in fonte and ("SemiBold" in fonte or "Bold" in fonte) and tam >= 10.5:
            yield f"layout: p.{i + 1}: título solto no pé da página: {t[:60]!r}"
        if re.match(r"^(E\s*X\s*E\s*R|D\s*E\s*F|E\s*X\s*E\s*M|N\s*O\s*T\s*A|A\s*T\s*E\s*N)", t):
            yield f"layout: p.{i + 1}: rótulo de caixa solto no pé da página: {t[:40]!r}"


def grafico_separado(doc, paginas):
    """Página termina em código (JetBrains Mono) e a seguinte começa pelo gráfico (texto pequeno de eixo)."""
    for i in paginas:
        if i == 0:
            continue
        if eh_capa(doc[i]) or eh_capa(doc[i - 1]):
            continue
        a = linhas_da_pagina(doc[i - 1], teto=772)
        b = linhas_da_pagina(doc[i], teto=772)
        if a and b and "Mono" in a[-1][3] and b[0][4] < 8.5 and "Mono" not in b[0][3] \
                and not b[0][3].startswith("CM") \
                and not b[0][2].replace(" ", "").isupper() \
                and not b[0][2].split("–")[0].replace(" ", "").isupper() \
                and "(continuação)" not in b[0][2]:
            # a 2ª condição ignora o rótulo de caixa ("DEFINIÇÃO – função", "EXERCÍCIO 6.11 – ..."),
            # que também é pequeno e não é gráfico; a 3ª ignora fórmulas no topo da página (fontes
            # matemáticas CM*, como os números de uma fração), que os gráficos nunca usam; a 4ª, o
            # rótulo da continuação de uma caixa ("O QUE VOCÊ APRENDEU (continuação)")
            yield f"layout: p.{i}->p.{i + 1}: gráfico separado do código que o gera ({b[0][2][:30]!r})"


MIN_LINHAS = 3               # bloco partido: nunca menos que isso no pé ou no topo (pos_tex.py, MIN)


MAX_SAIDA_CURTA = 5          # saída com até tantas linhas não pode ser cortada ao meio


def cabecalhos_e_codigo(pg):
    """Cabeçalhos de bloco (título em Hanken 10 pt) e linhas de código/saída (Fira Mono < 9 pt).

    Devolve [(y, "cab", texto)] e [(y, "cod", texto)] juntos, em ordem de y. As partes de uma
    mesma linha visual (comentário à direita, saída em colunas) contam como uma linha só, com o
    texto da parte mais à esquerda (por isso uma saída começa por "##")."""
    cabs, cod = [], {}
    for b in pg.get_text("dict")["blocks"]:
        for l in b.get("lines", []):
            t = "".join(s["text"] for s in l["spans"]).strip()
            x0, y0 = l["bbox"][0], l["bbox"][1]
            if not t or not TOPO_UTIL < y0 < MARGEM_INF:
                continue
            fonte, tam = l["spans"][0]["font"], l["spans"][0]["size"]
            if "Grotesk" in fonte and "Bold" not in fonte and 9.5 <= tam <= 10.5:
                cabs.append((y0, "cab", t))
            elif "Mono" in fonte and tam < 9:
                chave = next((v for v in cod if abs(v - y0) <= 2), y0)
                if chave not in cod or x0 < cod[chave][0]:
                    cod[chave] = (x0, t)
    return sorted(cabs + [(y, "cod", t) for y, (x, t) in cod.items()])


def linhas_apos(itens, k):
    """Linhas de código seguidas logo depois do item k (para no primeiro salto maior que 20 pt).

    Devolve [(y, texto)]."""
    res = []
    for y, tipo, t in itens[k + 1:]:
        if tipo != "cod" or (res and y - res[-1][0] > 20):
            break
        res.append((y, t))
    return res


def eh_saida(t):
    return t.startswith("##")


def bloco_partido(doc, paginas):
    """Bloco de código dividido entre páginas em lugar proibido (pos_tex.py não garante: o
    \\nopagebreak não age dentro do codecard).

    - topo: o cabeçalho "(continuação)" seguido de menos de MIN_LINHAS linhas;
    - pé: o último cabeçalho da página seguido de menos de MIN_LINHAS linhas, e a página
      seguinte começa pelo "(continuação)" do mesmo bloco;
    - comando separado da saída: a continuação abre com uma linha "##" e a página anterior
      termina no comando que a gera;
    - saída curta cortada: uma saída de até MAX_SAIDA_CURTA linhas fica dividida entre as
      páginas.
    Linhas de comando e de saída contam igualmente nos limites de topo e pé."""
    for i in paginas:
        if eh_capa(doc[i]):
            continue
        itens = cabecalhos_e_codigo(doc[i])
        cabs = [k for k, it in enumerate(itens) if it[1] == "cab"]
        for k in cabs:
            if "continuação" in itens[k][2]:
                n = len(linhas_apos(itens, k))
                if n < MIN_LINHAS:
                    yield (f"layout: p.{i + 1}: bloco partido deixa {n} linha(s) sozinha(s) "
                           f"no topo ({itens[k][2][:50]!r})")
        if not cabs or i + 1 >= len(doc):
            continue
        itens2 = cabecalhos_e_codigo(doc[i + 1])
        cabs2 = [k for k, it in enumerate(itens2) if it[1] == "cab"]
        if not cabs2 or "continuação" not in itens2[cabs2[0]][2]:
            continue
        k = cabs[-1]
        pe, topo = linhas_apos(itens, k), linhas_apos(itens2, cabs2[0])
        nome = itens[k][2].replace(" (continuação)", "")[:50]
        if len(pe) < MIN_LINHAS and "continuação" not in itens[k][2]:
            yield (f"layout: p.{i + 1}: bloco partido deixa {len(pe)} linha(s) sozinha(s) no pé "
                   f"({nome!r})")
        if not pe or not topo or not eh_saida(topo[0][1]):
            continue
        if not eh_saida(pe[-1][1]):
            yield (f"layout: p.{i + 1}->p.{i + 2}: comando no pé e a saída dele no topo da "
                   f"seguinte ({pe[-1][1][:40]!r}, bloco {nome!r})")
        else:
            n_pe = len(pe) - next((j for j in range(len(pe) - 1, -1, -1)
                                   if not eh_saida(pe[j][1])), -1) - 1
            n_topo = next((j for j, (y, t) in enumerate(topo) if not eh_saida(t)), len(topo))
            if n_pe + n_topo <= MAX_SAIDA_CURTA:
                yield (f"layout: p.{i + 1}->p.{i + 2}: saída de {n_pe + n_topo} linhas cortada ao "
                       f"meio ({n_pe} no pé, {n_topo} no topo; bloco {nome!r})")


def linhas_com_spans(pg, teto=MARGEM_INF):
    """Linhas da área útil com os trechos (spans): [(y0, texto, [(fonte, tamanho), ...])]."""
    res = []
    for b in pg.get_text("dict")["blocks"]:
        for l in b.get("lines", []):
            t = "".join(s["text"] for s in l["spans"]).strip()
            y0 = l["bbox"][1]
            if t and TOPO_UTIL < y0 < teto:
                res.append((y0, t, [(s["font"], s["size"]) for s in l["spans"] if s["text"].strip()]))
    return sorted(res, key=lambda r: r[0])


def eh_prosa(spans):
    """Linha de texto corrido: tem um trecho em Newsreader normal no corpo do texto (10,9 pt).
    Tabelas (\\small, 10 pt), blocos de código (Fira Mono 8 pt), cabeçalhos de bloco (Hanken
    10 pt), rótulos de caixa e fórmulas destacadas não contam."""
    return any("Newsreader" in f and "Bold" not in f and t >= 10.5 for f, t in spans)


def dois_pontos_no_pe(doc, paginas):
    """Frase que termina em ":" na última linha de texto da página e o que ela apresenta
    (tabela, bloco de código, lista, fórmula) só no topo da página seguinte.

    Não acusa quando a página seguinte começa com texto corrido: aí o ":" é só uma quebra de
    linha no meio da frase ("o resultado:" | "5 e 6") ou a frase continua em prosa, e nada
    ficou separado do que a frase apresenta."""
    for i in paginas:
        if i + 1 >= len(doc) or eh_capa(doc[i]) or eh_capa(doc[i + 1]):
            continue
        a = linhas_com_spans(doc[i])
        b = linhas_com_spans(doc[i + 1])
        if not a or not b:
            continue
        y_fim, t_fim, sp_fim = a[-1]
        if not (t_fim.endswith(":") and eh_prosa(sp_fim)):
            continue
        y_ini = b[0][0]
        topo = [r for r in b if r[0] - y_ini <= 4]       # células da mesma linha visual
        if any(eh_prosa(sp) and not re.match(r"^[•–]", t) for y, t, sp in topo):
            continue
        yield (f"layout: p.{i + 1}->p.{i + 2}: frase termina em ':' no pé da página e o que ela "
               f"apresenta começa na seguinte ({t_fim[-50:]!r} -> {topo[0][1][:30]!r})")


def margem_invadida(doc, paginas):
    for i in paginas:
        pg = doc[i]
        if pg.get_images():                   # capas com arte de página inteira
            continue
        desenhos = [r["rect"].y1 for r in pg.get_drawings() if r["rect"].height < 700]
        # o número da página fica no rodapé de propósito: não conta como invasão
        textos = [b[3] for b in pg.get_text("blocks")
                  if b[4].strip() and not (b[1] >= MARGEM_INF and b[4].strip().isdigit())]
        m = max(desenhos + textos) if (desenhos or textos) else 0
        if m > MARGEM_INF:
            yield f"layout: p.{i + 1}: conteúdo passa da margem inferior (y = {m:.0f})"


def paginas_do_capitulo(cap, pdf, n_paginas):
    toc = os.path.splitext(pdf)[0] + ".toc"
    secoes = re.findall(r"\\contentsline \{section\}\{\\numberline \{(\w+)\}.*?\}\{(\d+)\}\{section", open(toc, encoding="utf-8").read())
    ini = {num: int(p) for num, p in secoes}
    ordem = [num for num, _ in secoes]
    alvo = str(cap)
    if alvo not in ini:
        encerra("layout", [f"layout: capítulo {cap} não está no .toc"])
    prox = ordem.index(alvo) + 1
    fim = int(secoes[prox][1]) - 1 if prox < len(secoes) else n_paginas
    return range(ini[alvo] - 1, fim)


def main():
    cap = cap_do_argv(sys.argv, "checa_layout.py")
    pdfs = [a for a in sys.argv[1:] if a.lower().endswith(".pdf")]
    pdf = pdfs[0] if pdfs else os.path.join(AQUI, "volume1.pdf")
    if not os.path.exists(pdf):
        encerra("layout", [f"layout: {pdf} não existe: rode ./build.sh antes"])
    doc = fitz.open(pdf)
    paginas = range(len(doc)) if cap is None else paginas_do_capitulo(cap, pdf, len(doc))
    problemas = []
    for detector in (titulo_solto, grafico_separado, bloco_partido, dois_pontos_no_pe,
                     margem_invadida):
        problemas += list(detector(doc, paginas))
    encerra("layout", problemas)


if __name__ == "__main__":
    main()
