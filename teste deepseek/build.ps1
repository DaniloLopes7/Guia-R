# Gera as duas páginas de demonstração no estilo do guia "Linguagem R".
# Uso: clique com o botão direito > "Executar com PowerShell", ou:
#   powershell -ExecutionPolicy Bypass -File .\build.ps1
$ErrorActionPreference = "Stop"

$here = $PSScriptRoot
$raiz = Split-Path -Parent $here
$vol1 = Join-Path $raiz "vol1"

$rscript = (Get-Command Rscript -ErrorAction SilentlyContinue).Source
if (-not $rscript) { $rscript = "C:\Program Files\R\R-4.6.2\bin\Rscript.exe" }
if (-not (Test-Path $rscript)) { throw "Rscript não encontrado. Ajuste o caminho no build.ps1." }

# 1. Concatena o preâmbulo real do guia com o corpo de demonstração.
$preambulo = [System.IO.File]::ReadAllText((Join-Path $vol1 "00_preambulo.Rnw"))
$corpo = [System.IO.File]::ReadAllText((Join-Path $here "corpo.Rnw"))
$utf8SemBom = New-Object System.Text.UTF8Encoding($false)
$rnw = Join-Path $here "paginas_teste.Rnw"
[System.IO.File]::WriteAllText($rnw, $preambulo + "`n" + $corpo, $utf8SemBom)

# 2. Knit: executa os blocos de R e gera o .tex.
Push-Location $here
try {
  & $rscript -e "knitr::knit('paginas_teste.Rnw', 'paginas_teste.tex')"
  if ($LASTEXITCODE -ne 0) { throw "O knit falhou." }
} finally {
  Pop-Location
}

# 3. XeLaTeX três vezes: a primeira grava o sumário "Neste capítulo",
#    a segunda atualiza os números de página e a terceira fixa o resultado.
Push-Location $vol1
try {
  foreach ($volta in 1..3) {
    & xelatex -interaction=nonstopmode -halt-on-error `
      -output-directory="$here" "$here\paginas_teste.tex"
    if ($LASTEXITCODE -ne 0) { throw "O XeLaTeX falhou (volta $volta)." }
  }
} finally {
  Pop-Location
}

# 4. Remove os auxiliares do LaTeX; o PDF e o .tex ficam.
Remove-Item -Force -ErrorAction SilentlyContinue `
  (Join-Path $here "paginas_teste.aux"), (Join-Path $here "paginas_teste.log"), `
  (Join-Path $here "paginas_teste.out"), (Join-Path $here "paginas_teste.ptc"), `
  (Join-Path $here "paginas_teste.toc")

Write-Host ""
Write-Host "PDF gerado em: $here\paginas_teste.pdf" -ForegroundColor Green
exit 0
