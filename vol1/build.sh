#!/bin/bash
# Monta e compila o livro: knitr executa o R, XeLaTeX diagrama.
cd "$(dirname "$0")"
export LANG=pt_BR.UTF-8 LC_ALL=pt_BR.UTF-8 LC_NUMERIC=C
python3 gera_indice.py
cat 00_preambulo.Rnw $(LC_ALL=C ls [01][0-9]*.Rnw | grep -v "^00_") > volume1.Rnw
echo '\end{document}' >> volume1.Rnw
Rscript -e 'knitr::knit("volume1.Rnw", quiet=TRUE)' 2>&1 | grep -v '^\[1\] "volume1.tex"' | tail -15
python3 pos_tex.py volume1.tex
# XeLaTeX até o .aux estabilizar (no máximo 4 rodadas): a frio, sem .aux, são 2 ou 3 (se os
# totais das caixas resumo mudarem a paginação na 2ª, só a 3ª acerta os links e o índice)
estavel=0
for rodada in 1 2 3 4; do
  aux_antes=$(md5sum volume1.aux 2>/dev/null)
  xelatex -interaction=nonstopmode volume1.tex > /dev/null 2>&1
  if [ -n "$aux_antes" ] && [ "$aux_antes" = "$(md5sum volume1.aux 2>/dev/null)" ]; then
    estavel=1; break
  fi
done
if [ "$estavel" -eq 1 ]; then
  echo "xelatex: $rodada rodada(s) até o .aux estabilizar"
else
  # o verifica.sh procura esta frase e conta o build como falha
  echo "aviso: .aux não estabilizou em 4 rodadas"
fi
# arte das capas de capítulo: desce o necessário para não encostar no texto
antes=$(md5sum capas_desloca.tex 2>/dev/null)
python3 capas_desloca.py > /dev/null
[ "$antes" != "$(md5sum capas_desloca.tex)" ] && xelatex -interaction=nonstopmode volume1.tex > /dev/null 2>&1
grep -E "^!" -A3 volume1.log | head -16
grep -A1 "Overfull" volume1.log | grep -oE "[0-9.]+pt too wide" | sort -n | tail -2
pdfinfo volume1.pdf 2>/dev/null | grep Pages
