# Teste de design -- DeepSeek

Duas páginas de demonstração no estilo do guia **Linguagem R**:

1. **Página 1 — capa de capítulo.** Usa a arte `cap13.png`, a tipografia
   (Newsreader Display + Hanken Grotesk), o rótulo da parte, o número do
   capítulo, o título, o subtítulo e o sumário "Neste capítulo".
2. **Página 2 — página de conteúdo.** Mostra prosa, uma caixa `definicao`,
   um bloco de código executado de verdade (com título, logo do R e saída
   `##`), duas caixas lado a lado (`atento` e `conexao`) e uma caixa
   `desafio`.

O conteúdo é fictício (um "Capítulo 13" sobre aleatoriedade), mas o desenho
segue o preâmbulo real do Volume 1: cores, fontes, caixas, cabeçalho, rodapé
e blocos de código são os mesmos.

## Arquivos

| Arquivo | O que é |
|---|---|
| `corpo.Rnw` | Corpo da demonstração (editável) |
| `build.ps1` | Concatena o preâmbulo de `vol1/`, roda o knitr e o XeLaTeX |
| `paginas_teste.Rnw` | Arquivo gerado pelo `build.ps1` (preâmbulo + corpo) |
| `paginas_teste.tex` | LaTeX gerado pelo knitr (intermediário) |
| `paginas_teste.pdf` | Resultado final, com as duas páginas |
| `pagina1.png`, `pagina2.png` | Pré-visualização de cada página |

## Como gerar de novo

```powershell
cd "teste deepseek"
powershell -ExecutionPolicy Bypass -File .\build.ps1
```

O script usa o R e o XeLaTeX instalados na máquina, o preâmbulo real de
`vol1/00_preambulo.Rnw` e não altera nenhum arquivo do guia.
