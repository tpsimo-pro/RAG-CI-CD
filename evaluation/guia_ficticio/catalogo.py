"""Catalogo das 18 regras do Guia de Estilo ACME-Py (guia ficticio).

Fonte unica do verificador, do gerador do dataset e do oraculo de recuperacao.
O guia e inventado: as regras sao arbitrarias de proposito, para nao coincidir
com PEP 8, Google, Black ou pylint. Este modulo e instrumentacao de avaliacao;
o sistema em producao nao o usa.

`familia` e `id` correspondem aos campos `regra` e `sub_regra` do dataset.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

GUIA = Path(__file__).resolve().parent / "guia-acme-py.md"


@dataclass(frozen=True)
class Regra:
    id: str
    """Nome curto, usado em `sub_regra`."""

    codigo: str
    """Codigo no guia (ACME-NN)."""

    familia: str
    """Secao do guia, usada em `regra`."""

    resumo: str


REGRAS: tuple[Regra, ...] = (
    Regra("sufixo_classe", "ACME-01", "acme-nomes", "classe nao excecao termina em Kit"),
    Regra("prefixo_funcao", "ACME-02", "acme-nomes", "funcao publica de modulo comeca com fz_"),
    Regra("prefixo_booleano", "ACME-03", "acme-nomes", "nome atribuido a True/False comeca com eh_"),
    Regra("prefixo_constante", "ACME-04", "acme-nomes", "constante de modulo comeca com K_"),
    Regra("prefixo_laco", "ACME-05", "acme-nomes", "variavel de for comeca com it_"),
    Regra("max_parametros", "ACME-06", "acme-estrutura", "no maximo 3 parametros"),
    Regra("max_linhas_funcao", "ACME-07", "acme-estrutura", "no maximo 13 linhas por funcao"),
    Regra("max_returns", "ACME-08", "acme-estrutura", "no maximo 2 return por funcao"),
    Regra("proibido_getenv", "ACME-09", "acme-chamadas", "os.getenv e os.environ.get proibidos"),
    Regra("proibido_sleep", "ACME-10", "acme-chamadas", "time.sleep proibido"),
    Regra("fstring_proibida", "ACME-11", "acme-chamadas", "f-string proibida"),
    Regra("import_acme_core", "ACME-12", "acme-chamadas", "acme_core so como 'import acme_core as ac'"),
    Regra("except_registro", "ACME-13", "acme-excecoes", "except comeca com ac.registrar_falha ou raise"),
    Regra("excecao_heranca", "ACME-14", "acme-excecoes", "excecao termina em Erro e herda de ...Erro"),
    Regra("cabecalho_modulo", "ACME-15", "acme-texto", "primeira linha '#:: acme-py :: equipe'"),
    Regra("docstring_aspas", "ACME-16", "acme-texto", "docstring com aspas simples triplas"),
    Regra("comentario_pend", "ACME-17", "acme-texto", "pendencia '# PEND[ACME-n]'; sem TODO/FIXME/XXX"),
    Regra("linha_93", "ACME-18", "acme-texto", "linha de ate 93 colunas"),
)

REGRAS_POR_ID: dict[str, Regra] = {r.id: r for r in REGRAS}
REGRAS_POR_CODIGO: dict[str, Regra] = {r.codigo: r for r in REGRAS}

SECOES: dict[str, str] = {
    "acme-nomes": "Nomes",
    "acme-estrutura": "Estrutura",
    "acme-chamadas": "Chamadas e importações",
    "acme-excecoes": "Exceções",
    "acme-texto": "Cabeçalho, documentação e layout",
}

# Padrao de citacao da familia: casa a `norm_reference` devolvida pelo LLM, que
# cita o codigo ACME-NN, o titulo da secao do guia ou o titulo da regra.
FAMILIAS: dict[str, re.Pattern[str]] = {
    "acme-nomes": re.compile(r"ACME-0[1-5]\b|\bnomes?\b|sufixo|prefixo", re.IGNORECASE),
    "acme-estrutura": re.compile(
        r"ACME-0[6-8]\b|estrutura|par[âa]metros|linhas por fun|\breturn\b", re.IGNORECASE
    ),
    "acme-chamadas": re.compile(
        r"ACME-(?:09|1[0-2])\b|chamadas|importa|proibid|f-string", re.IGNORECASE
    ),
    "acme-excecoes": re.compile(r"ACME-1[34]\b|exce[cç]|\bexcept\b", re.IGNORECASE),
    "acme-texto": re.compile(
        r"ACME-1[5-8]\b|cabe[cç]alho|documenta|docstring|coment|layout|93 colunas",
        re.IGNORECASE,
    ),
}

# O enunciado de cada regra no guia abre com "**Regra ACME-NN.**". Citacoes
# cruzadas ("regra propria ACME-14") nao contam como enunciado.
_ENUNCIADO = re.compile(r"\*\*Regra (ACME-\d\d)\.\*\*")


def regras_do_chunk(texto: str) -> set[str]:
    """Ids das regras cujo enunciado esta no texto de um chunk do guia."""
    return {
        REGRAS_POR_CODIGO[c].id
        for c in _ENUNCIADO.findall(texto)
        if c in REGRAS_POR_CODIGO
    }


def ids_da_familia(familia: str) -> set[str]:
    return {r.id for r in REGRAS if r.familia == familia}


def cita_familia(familia: str | None, referencia: str | None) -> bool:
    """Se uma `norm_reference` aponta a familia (secao) da regra violada."""
    padrao = FAMILIAS.get(familia or "")
    return bool(padrao and padrao.search(referencia or ""))
