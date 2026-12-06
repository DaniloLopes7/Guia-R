"""Corretor ortográfico do livro: texto corrido (fontes que não são monoespaçadas) e
comentários do código (o que vem depois de # nas linhas em Fira Mono). Usa hunspell pt_BR."""
import re, subprocess, collections, warnings
warnings.filterwarnings("ignore")
import fitz
import sys
doc = fitz.open(sys.argv[1] if len(sys.argv) > 1 else "volume1.pdf")
prosa, coment = [], []
for i, pg in enumerate(doc):
    for b in pg.get_text("dict")["blocks"]:
        for l in b.get("lines", []):
            mono = "".join(s["text"] for s in l["spans"] if "Mono" in s["font"])
            outro = " ".join(s["text"] for s in l["spans"] if "Mono" not in s["font"])
            if outro.strip(): prosa.append((i + 1, outro))
            if "#" in mono and not mono.lstrip().startswith("##"):
                coment.append((i + 1, mono.split("#", 1)[1]))
            m = re.findall(r'"([^"]{3,})"', mono)          # textos entre aspas no código
            coment += [(i + 1, t) for t in m]
def palavras(txt):
    return re.findall(r"[A-Za-zÀ-ÿ]{3,}", txt)
contagem = collections.defaultdict(set)
for fonte in (prosa, coment):
    for p, txt in fonte:
        for w in palavras(txt): contagem[w].add(p)
ws = sorted(contagem)
r = subprocess.run(["hunspell", "-d", "pt_BR", "-l"], input="\n".join(ws), capture_output=True, text=True)
desconhecidas = sorted(set(r.stdout.split()))
open("ortografia_lista.txt", "w").write("\n".join(f"{w}\t{sorted(contagem[w])[:6]}" for w in desconhecidas))
print(len(desconhecidas), "palavras desconhecidas")
