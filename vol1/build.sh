#!/bin/bash
# Monta e compila o livro: knitr executa o R, XeLaTeX diagrama.
cd "$(dirname "$0")"
export LANG=pt_BR.UTF-8 LC_ALL=pt_BR.UTF-8 LC_NUMERIC=C
cat 00_preambulo.Rnw $(LC_ALL=C ls [01][0-9]*.Rnw | grep -v "^00_") > volume1.Rnw
echo '\end{document}' >> volume1.Rnw
Rscript -e 'knitr::knit("volume1.Rnw", quiet=TRUE)' 2>&1 | grep -v '^\[1\] "volume1.tex"' | tail -15
python3 pos_tex.py volume1.tex
xelatex -interaction=nonstopmode volume1.tex > /dev/null 2>&1
xelatex -interaction=nonstopmode volume1.tex > /dev/null 2>&1
# arte das capas de capítulo: desce o necessário para não encostar no texto
antes=$(md5sum capas_desloca.tex 2>/dev/null)
python3 capas_desloca.py > /dev/null
[ "$antes" != "$(md5sum capas_desloca.tex)" ] && xelatex -interaction=nonstopmode volume1.tex > /dev/null 2>&1
grep -E "^!" -A3 volume1.log | head -16
grep -A1 "Overfull" volume1.log | grep -oE "[0-9.]+pt too wide" | sort -n | tail -2
pdfinfo volume1.pdf 2>/dev/null | grep Pages
# cópia do PDF, com o número da revisão, na pasta pdf/ da raiz do repositório
if [ -s volume1.pdf ]; then
  mkdir -p ../pdf
  destino="../pdf/Linguagem_R_Volume1_Primeiro_Ciclo_rev$(tr -d '[:space:]' < revisao.txt).pdf"
  cp volume1.pdf "$destino" && echo "PDF copiado para $destino"
fi
