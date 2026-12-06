# Linguagem R

**do primeiro comando aos sistemas** · Volume 1 · Primeiro ciclo

Guia para aprender **R do zero**, voltado a quem está começando em Ciência de Dados. Cada tema de
matemática do primeiro ciclo (conjuntos, números, potências, polinômios, funções, sistemas) é o
ponto de partida para um recurso do R: vetores, decisões e laços, funções, gráficos e matrizes.
Todo o código do guia foi executado de verdade, e as saídas que aparecem no PDF são as do R.

📄 **Baixe o PDF:** [`pdf/Linguagem_R_Volume1_Primeiro_Ciclo_rev21.pdf`](pdf/Linguagem_R_Volume1_Primeiro_Ciclo_rev21.pdf)
(205 páginas, Rev. 21, dezembro de 2026)

## O que tem no guia

| Parte | Capítulos |
|---|---|
| I · Fundamentos | 1. Primeiros passos no R · 2. Teoria dos conjuntos · 3. Conjuntos numéricos · 4. Números inteiros e racionais |
| II · Leis algébricas | 5. Potências e radicais · 6. Regra de três, produtos notáveis e fatoração · 7. Primos, polinômios e equações · 8. Proporção, MDC, MMC e inequações |
| III · Funções e sistemas | 9. Funções I · 10. Sistemas de equações I · 11. Sistemas de equações II · 12. Funções II |
| Apêndices | A. Desafios de revisão · B. Respostas comentadas |

São **152 exercícios e desafios de programação**, todos com resposta completa em código no
Apêndice B.

## Estrutura do repositório

```
.
├── vol1/      fontes do Volume 1 (arquivos .Rnw do knitr, scripts de build e verificadores)
├── livro/     fontes do guia completo, versão anterior (Rev. 1, modelo antigo)
├── pdf/       PDF compilado do Volume 1
├── docs/      documento de design e plano da reescrita com foco no R (Rev. 20)
└── AGENTS.md  contexto completo do projeto: regras de conteúdo e layout, convenções e histórico
```

## Como compilar

Requisitos:

- R 4.3 ou mais recente, com o pacote `knitr`;
- XeLaTeX (TeX Live 2023 ou mais recente) com `fontspec`, `tcolorbox`, `tikz` e `titletoc`;
- Python 3 com `pymupdf`, `numpy` e `Pillow`;
- `hunspell` com o dicionário pt_BR (só para a checagem de ortografia).

```bash
cd vol1
./build.sh       # gera volume1.pdf
./verifica.sh    # build + todos os verificadores; termina em "RESULTADO: tudo limpo"
```

As fontes (Newsreader, Hanken Grotesk e Fira Mono, licença OFL) já estão em `vol1/fonts/estaticas/`;
não é preciso instalar nada no sistema. Os detalhes do build, dos verificadores e das regras do
guia estão no [`AGENTS.md`](AGENTS.md).

## Créditos

- **Danilo Almeida Lopes** — idealização, elaboração e construção
  ([GitHub](https://github.com/DaniloLopes7) · [LinkedIn](https://www.linkedin.com/in/danlopes7))
- **Isaac Cristopher Lona Wu** — experimentação de layout
- **Vitor Lisboa Durval Souza** — teste dos códigos
  ([GitHub](https://github.com/Vitor-lisboa))

Edição 2026 · Santos/SP
