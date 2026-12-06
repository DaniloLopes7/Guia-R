#!/bin/bash
# Incrementa o número da revisão (rodar uma vez a cada nova entrega) e grava a data.
cd "$(dirname "$0")"
n=$(cat revisao.txt 2>/dev/null || echo 0); n=$((n+1)); echo $n > revisao.txt
printf '\\def\\revisao{Rev. %s}\\def\\revdata{%s}\n' "$n" "$(date +%d/%m/%Y)" > revisao.tex
echo "Revisão $n"
