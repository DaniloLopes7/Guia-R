#!/bin/bash
# Roda o build e todos os verificadores do Volume 1 e imprime um resumo.
# Sai com status diferente de 0 se houver qualquer problema (a ortografia é só informativa:
# ela sempre lista fragmentos de hifenização e nomes próprios; revise a lista à mão).
# Uso: ./verifica.sh [N|A]    (o build é sempre do volume todo; N limita os checadores a um capítulo)
# O volume1.tex, o .pdf, o .log, o .aux, o .toc e o .out são apagados antes do build (build a
# frio, como o de quem compila do zip): se o knit (ou o XeLaTeX) falhar,
# eles não são regerados e o build conta como falha, em vez de os verificadores lerem o PDF velho;
# um .tex sem o \end{document} (knit interrompido no meio) também conta como falha.
cd "$(dirname "$0")"
cap="$1"
falhas=0
resumo=()

echo "=== build.sh"
rm -f volume1.tex volume1.pdf volume1.log volume1.aux volume1.toc volume1.out
saida_build=$(./build.sh 2>&1); echo "$saida_build"
erros=$(grep -c '^!' volume1.log 2>/dev/null); erros=${erros:-0}
overfull=$(grep -c 'Overfull' volume1.log 2>/dev/null); overfull=${overfull:-0}
n=$((erros + overfull))
# o build.sh avisa quando o .aux não estabiliza: links de página e índice podem estar errados
aux_instavel=0
echo "$saida_build" | grep -q "aux não estabilizou" && aux_instavel=1 && n=$((n + 1))
falta=""
[ -s volume1.tex ] || falta+=" volume1.tex"
[ -s volume1.pdf ] || falta+=" volume1.pdf"
[ -s volume1.log ] || falta+=" volume1.log"
# knit interrompido: o .tex pode sair pela metade, sem o \end{document} do fim
[ -s volume1.tex ] && ! tail -c 200 volume1.tex | grep -q 'end{document}' && falta+=" volume1.tex completo"
if [ -n "$falta" ]; then
  n=$((n + 1))
  resumo+=("build: FALHOU, não gerou$falta (knit ou XeLaTeX abortou)")
  echo; echo "================ RESUMO ================"
  printf '%s\n' "${resumo[@]}"
  echo "RESULTADO: build falhou; os verificadores não rodaram"; exit 1
fi
resumo+=("build: $erros erros, $overfull Overfull$([ "$aux_instavel" -eq 1 ] && echo ', .aux NÃO estabilizou')")
[ "$n" -gt 0 ] && falhas=$((falhas + 1))

roda() {  # roda <nome> <comando...>: mostra a saída e guarda a última linha no resumo
  local nome="$1"; shift
  echo; echo "=== $nome"
  local saida; saida=$("$@" 2>&1); local rc=$?
  echo "$saida"
  resumo+=("$(echo "$saida" | tail -1)")
  if [ "$rc" -ne 0 ]; then falhas=$((falhas + 1)); fi
}

# roda_ate N: os blocos dos Caps. 1..N e das respostas 1..N rodam sem erro numa sessão só
# (pega função compartilhada usada antes do capítulo que a define, que o build não pega)
echo; echo "=== roda_ate"
if [ -n "$cap" ]; then lista="${cap^^}"; else lista="$(seq 1 12) A"; fi
ok=0; total=0; erros_ra=()
for k in $lista; do
  total=$((total + 1))
  saida=$(./roda_ate.sh "$k" 2>&1); rc=$?
  echo "N=$k: $(echo "$saida" | tail -1)"
  if [ "$rc" -eq 0 ]; then ok=$((ok + 1)); else erros_ra+=("$k"); fi
done
resumo+=("roda_ate: $ok de $total sem erro${erros_ra:+ (falhou: ${erros_ra[*]})}")
[ "$ok" -eq "$total" ] || falhas=$((falhas + 1))

for c in escopo exercicios foco r; do roda "checa_$c" python3 "checa_$c.py" $cap; done
roda checa_layout python3 checa_layout.py $cap volume1.pdf
if [ -z "$cap" ]; then
  # checa_paginas.py termina com "total: N de M páginas" e não tem código de saída próprio
  echo; echo "=== checa_paginas"
  saida=$(python3 checa_paginas.py volume1.pdf 2>&1); echo "$saida"
  ultima=$(echo "$saida" | tail -1); resumo+=("paginas: $ultima")
  [[ "$ultima" =~ ^total:\ 0\  ]] || falhas=$((falhas + 1))
fi
echo; echo "=== ortografia (informativa)"
orto=$(python3 ortografia.py volume1.pdf 2>&1 | tail -1); echo "$orto  (lista em ortografia_lista.txt)"
resumo+=("ortografia: $orto")

echo; echo "================ RESUMO ================"
printf '%s\n' "${resumo[@]}"
if [ "$falhas" -gt 0 ]; then echo "RESULTADO: $falhas verificação(ões) com problemas"; exit 1; fi
echo "RESULTADO: tudo limpo"
