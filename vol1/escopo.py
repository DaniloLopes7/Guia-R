"""Limite de escopo do Volume 1: recursos do R por capítulo (tabela do §6 da spec
docs/superpowers/specs/2026-12-01-volume1-foco-em-r-design.md), como dados.

Cada recurso é ensinado no primeiro capítulo da lista em que aparece e pode ser usado depois.
Chave 0 = sempre permitido. Funções do próprio guia (mdc, eh_primo, ...) não entram aqui:
elas são definidas no código com `nome <- function`.
"""

RECURSOS = {
    0: ["c", "function", "<-", "[", "(", ")", "TRUE", "FALSE", "NA", "NULL", "return", "invisible",
        "cat", "print", "paste", "paste0", "sprintf"],

    1: ["+", "-", "*", "/", "^", "%/%", "%%", "sqrt", "NaN", "exp", "log", "log10", "log2",
        "abs", "round", "ceiling", "floor", "trunc", "factorial", "pi", ":", "seq", "length",
        "sum", "mean", "max", "min", "sort", "&", "|", "==", "!=", "<", ">", "<=", ">=", "?"],

    # "!" (negação) é ensinado no Cap. 2 (03_c02_conjuntos.Rnw); o Cap. 1 não o usa
    2: ["!", "unique", "%in%", "setequal", "all", "any", "union", "intersect", "setdiff", "rep", "combn"],

    3: ["typeof", "class", "is.numeric", "is.integer", "as.integer", "Inf", "is.na", "all.equal"],

    # if/else/while/for estreiam no Cap. 4. break e next são ensinados no Cap. 7 (caixa
    # "break e next" de 08_c07_primos.Rnw); repeat não é ensinado no guia e fica fora da tabela.
    4: ["if", "else", "while", "for",
        # auxiliar (ruling do pre-flight)
        "numeric", "logical", "seq_len", "seq_along"],

    5: ["$", ".Machine", "format", "sign", "strtoi", "rev",
        # auxiliar (ruling do pre-flight)
        "stop"],

    6: ["outer", "sd"],

    7: ["break", "next", "sapply", "set.seed", "RNGkind", "runif", "polyroot", "Re", "Im", "uniroot",
        # auxiliar (ruling do pre-flight)
        "which", "prod",
        # NULL (sempre permitido) é apresentado no Cap. 7, junto com is.null
        "is.null"],

    # curve e abline estreiam no Cap. 8; o restante dos gráficos fica no 9 (ruling do pre-flight)
    8: ["Reduce", "range", "curve", "abline",
        # auxiliar (ruling do pre-flight)
        "diff"],

    9: ["ifelse", "is.nan", "optimize", "plot", "points", "lines", "text", "legend", "par",
        "png", "dev.off"],

    10: ["matrix", "solve", "%*%", "cbind", "unname", "det",
         # auxiliar (ruling do pre-flight)
         "nrow", "ncol", "which.max"],

    11: ["dim", "t", "diag", "lm", "coef"],

    # O Cap. 12 só combina funções anteriores (Reduce, uniroot, curve, par, ...); os argumentos
    # novos asp = 1 (plot) e add = TRUE (curve), ensinados na tabela do Cap. 12, não são
    # chamadas de função e por isso não entram aqui (o checa_escopo só verifica funções).
    12: [],
}

# Inventário do R do Cap. 1 atual (Rev. 19): tudo isso continua no Cap. 1.
OBRIGATORIOS_CAP1 = [
    "%/%", "%%", "sqrt", "exp", "log", "log10", "log2", "abs", "round", "ceiling", "floor",
    "trunc", "factorial", "pi", "seq", "length", "sum", "mean", "max", "min", "sort",
    "&", "|", "==", "!=", "function", "?", "NaN",
]

# Funções do guia compartilhadas entre capítulos (AGENTS.md §4): nome -> capítulo que a define.
# A mesma função não pode ser redefinida com outra assinatura (o knitr roda tudo numa sessão só
# e as respostas do Apêndice B rodam no fim) nem chamada antes do capítulo que a define.
CAP_DA_FUNCAO = {
    "media_final": 1,
    "mdc": 4, "digitos": 4, "simplifica": 4,
    "dec_para_bin": 5, "raiz": 5,
    "regra3_direta": 6, "regra3_inversa": 6, "regra3_composta": 6, "avalia_pol": 6, "mult_pol": 6,
    "eh_primo": 7, "fatora": 7, "raizes_2grau": 7, "crivo": 7, "divide_pol": 7,
    "mdc_rec": 8, "mmc": 8,
    "escalona": 10, "classifica": 10,
    "resolver": 11,
    "compor": 12, "inversa": 12,
}
FUNCOES_COMPARTILHADAS = list(CAP_DA_FUNCAO)


def nivel():
    """nome -> menor capítulo em que o recurso é ensinado (0 = sempre permitido)."""
    res = {}
    for k in sorted(RECURSOS):
        for nome in RECURSOS[k]:
            res.setdefault(nome, k)
    return res
