#!/bin/bash
# Roda no R, numa sessão só, os blocos dos capítulos 1..N e depois os das respostas 1..N
# (a mesma ordem do build). Para no primeiro erro, dizendo arquivo e bloco. Nos blocos cujo
# rótulo termina em _erro (caixas "Quando dá erro"), o erro é esperado: eles falham só se não
# derem erro nenhum ou se a última linha (a correção) também der erro.
# Uso: ./roda_ate.sh N       (N de 1 a 12; "A" = capítulos 1 a 12, revisão e respostas do Apêndice A)
cd "$(dirname "$0")"
export LANG=pt_BR.UTF-8 LC_ALL=pt_BR.UTF-8 LC_NUMERIC=C
N="$1"
if [[ "$N" != "A" && ! "$N" =~ ^([1-9]|1[0-2])$ ]]; then
  echo "uso: ./roda_ate.sh N   (N de 1 a 12, ou A)" >&2; exit 2
fi
ate=$N; [ "$N" = "A" ] && ate=12
arquivos=()
for k in $(seq 1 "$ate"); do arquivos+=($(ls $(printf "[0-9][0-9]_c%02d_*.Rnw" "$k"))); done
[ "$N" = "A" ] && arquivos+=(17_revisao.Rnw)
for k in $(seq 1 "$ate"); do arquivos+=($(printf "18r%02d.Rnw" "$k")); done
[ "$N" = "A" ] && arquivos+=(18rA.Rnw)

aqui=$(pwd)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cat > "$tmp/roda.R" <<'RSCRIPT'
# Todo o estado do executor fica dentro de uma função: o código do guia roda num ambiente
# próprio (filho do global), então não vê nem sobrescreve as variáveis do executor.
.roda_ate_main <- function(args) {
  aqui <- args[1]; tmp <- args[2]; arquivos <- args[-(1:2)]
  setwd(tmp)                      # arquivos criados pelos exemplos (png, ...) ficam aqui
  options(OutDec = ".", scipen = 0, width = 80, warn = 1)
  cairo_pdf(nullfile())           # gráficos vão para um dispositivo que descarta (aceita Unicode)
  env_guia <- new.env(parent = globalenv())   # ambiente único e limpo para o código do guia
  n_blocos <- 0
  for (arq in arquivos) {
    saida <- file.path(tmp, paste0(basename(arq), ".R"))
    knitr::purl(file.path(aqui, arq), output = saida, documentation = 1, quiet = TRUE)
    linhas <- readLines(saida, encoding = "UTF-8")
    inicio <- grep("^## ----", linhas)
    if (!length(inicio)) next
    fim <- c(inicio[-1] - 1, length(linhas))
    for (i in seq_along(inicio)) {
      rotulo <- sub("^## ----(.*?)----.*$", "\\1", linhas[inicio[i]])
      rotulo <- sub(",.*$", "", rotulo)
      codigo <- paste(linhas[(inicio[i] + 1):fim[i]], collapse = "\n")
      if (inicio[i] + 1 > fim[i] || !nzchar(trimws(codigo))) next
      n_blocos <- n_blocos + 1
      sink(nullfile())
      if (grepl("_erro$", rotulo)) {
        # bloco "Quando dá erro" (error=TRUE no knitr): o erro é esperado e o bloco continua
        # depois dele; o bloco falha se nenhuma linha der erro
        # e a última expressão (a correção) tem de rodar sem erro
        n_erros <- 0
        ok <- TRUE
        for (expr in parse(text = codigo, keep.source = FALSE)) {
          ok <- tryCatch({
            r <- withVisible(eval(expr, envir = env_guia))
            if (r$visible) print(r$value)
            TRUE
          }, error = function(err) FALSE)
          if (!ok) n_erros <- n_erros + 1
        }
        res <- if (n_erros == 0) "o bloco _erro não deu erro nenhum" else
          if (!ok) "o bloco _erro termina com erro: a correção também falha" else NULL
      } else {
        res <- tryCatch({
          for (expr in parse(text = codigo, keep.source = FALSE)) {
            r <- withVisible(eval(expr, envir = env_guia))
            if (r$visible) print(r$value)
          }
          NULL
        }, error = function(err) conditionMessage(err))
      }
      sink()
      if (!is.null(res)) {
        cat(sprintf("roda_ate: ERRO em %s, bloco '%s': %s\n", arq, rotulo, res))
        quit(status = 1)
      }
    }
  }
  cat(sprintf("roda_ate: %d blocos de %d arquivos rodaram sem erro\n", n_blocos, length(arquivos)))
}
.roda_ate_main(commandArgs(TRUE))
RSCRIPT
Rscript "$tmp/roda.R" "$aqui" "$tmp" "${arquivos[@]}"
