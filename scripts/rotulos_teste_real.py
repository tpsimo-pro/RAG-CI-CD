"""Rotulagem do conjunto de teste real: achado do verificador -> norma.

Congelado pelo pre-registro `docs/PREREGISTRO-TESTE-REAL.md` (secao 6). So usa
verificadores independentes do LLM: Ruff (mesmos argumentos de
`evaluation/dataset/conformity.py`) e checagens AST. Nao chama LLM, Groq nem
Qdrant.

A funcao central e `entradas_added_lines`: dado o arquivo inteiro depois da
mudanca e os indices das linhas adicionadas, devolve as entradas `added_lines`
no schema do piloto, mais os campos extras do pre-registro.
"""
from __future__ import annotations

import ast
import re
import sys
from collections import defaultdict
from dataclasses import dataclass

from evaluation.dataset import conformity
from evaluation.dataset.norms import NEGATIVOS, NORMAS, NORMAS_POR_ID
from evaluation.dataset.validate_pilot_dataset import except_labels
from evaluation.metrics import normalize_line

RUFF_VERSION = "0.16.10"

ORDEM_NORMAS: dict[str, int] = {n.id: i for i, n in enumerate(NORMAS)}

# Codigos do catalogo que o pre-registro NAO deixa rotular (secao 6):
# N806 (qualquer local em maiusculas; l/O/I ja vem em E741) e I001 (isort exige
# ordem alfabetica, que a PEP 8 nao exige; import_ordem vem do AST de grupos).
CODIGOS_QUE_NAO_ROTULAM = frozenset({"I001", "N806"})

# N816 so rotula se a checagem AST do catalogo tambem aponta a linha.
CODIGOS_CONDICIONADOS_AO_AST = frozenset({"N816"})

# E722 depende do corpo do except (criterio de `except_labels`).
CODIGOS_DO_EXCEPT = frozenset({"E722"})


def _montar_mapa() -> dict[str, tuple[str, ...]]:
    mapa: dict[str, list[str]] = defaultdict(list)
    for norma in NORMAS:
        for codigo in sorted(norma.ruff):
            if codigo in CODIGOS_QUE_NAO_ROTULAM:
                continue
            mapa[codigo].append(norma.id)
    return {codigo: tuple(ids) for codigo, ids in mapa.items()}


CODIGO_PARA_NORMAS: dict[str, tuple[str, ...]] = _montar_mapa()

MOTIVO_FORA = "fora_do_catalogo"
MOTIVO_VIZINHANCA = "vizinhanca_em_arquivo_modificado"
MOTIVO_EXCEPT = "except_nu_fora_de_escopo"
MOTIVO_CONTINUACAO = "continuacao"
MOTIVO_CONFLITO = "conflito_texto"
# Motivos que significam "ha achado do verificador que o catalogo nao decide".
MOTIVOS_FORA_CATALOGO = frozenset({MOTIVO_FORA, MOTIVO_VIZINHANCA, MOTIVO_EXCEPT})


def import_ordem_linhas(codigo: str) -> list[int]:
    """Linhas (0-based) de import da biblioteca padrao depois de nao padrao.

    Olha so o bloco inicial de imports do modulo: percorre o corpo ate o
    primeiro comando que nao e docstring nem import. Um import relativo ou de
    modulo fora da biblioteca padrao marca "visto nao padrao"; um import da
    biblioteca padrao depois disso e a violacao (PEP 8: padrao, terceiros,
    local, nessa ordem). `from __future__` fica de fora.
    """
    tree = ast.parse(codigo)
    visto_nao_padrao = False
    saida: list[int] = []
    for pos, no in enumerate(tree.body):
        if (
            pos == 0
            and isinstance(no, ast.Expr)
            and isinstance(no.value, ast.Constant)
            and isinstance(no.value.value, str)
        ):
            continue
        if isinstance(no, ast.Import):
            nomes = [a.name.split(".")[0] for a in no.names]
            padrao = all(n in sys.stdlib_module_names for n in nomes)
        elif isinstance(no, ast.ImportFrom):
            if no.module == "__future__" and no.level == 0:
                continue
            raiz = (no.module or "").split(".")[0]
            padrao = no.level == 0 and raiz in sys.stdlib_module_names
        else:
            break
        if padrao and visto_nao_padrao:
            saida.append(no.lineno - 1)
        if not padrao:
            visto_nao_padrao = True
    return saida


def _fim_das_instrucoes(codigo: str) -> dict[int, int]:
    """Primeira linha -> ultima linha (0-based) de cada instrucao do modulo."""
    tree = ast.parse(codigo)
    return {no.lineno - 1: (no.end_lineno or no.lineno) - 1 for no in tree.body}


@dataclass
class _Achados:
    normas: dict[int, set[str]]
    tags: dict[int, list[str]]
    fora: dict[int, list[tuple[str, str]]]


def classificar_achados(fonte: list[str], status: str) -> _Achados:
    """Achados do verificador por linha (0-based) do arquivo inteiro."""
    codigo = "\n".join(fonte)
    rotulos_exc, erros_exc = except_labels(codigo)
    erros_idx = {int(re.match(r"linha (\d+):", m).group(1)) for m in erros_exc}
    ast_const = {
        i for i, t in conformity.ast_findings(codigo) if t == "constante_maiuscula"
    }
    ordem = set(import_ordem_linhas(codigo))
    novo = status == "added"
    normas: dict[int, set[str]] = defaultdict(set)
    tags: dict[int, list[str]] = defaultdict(list)
    fora: dict[int, list[tuple[str, str]]] = defaultdict(list)

    def positivo(idx: int, norma: str, tag: str) -> None:
        normas[idx].add(norma)
        if tag not in tags[idx]:
            tags[idx].append(tag)

    for idx, cod in conformity.ruff_findings(codigo):
        if cod in CODIGOS_DO_EXCEPT:
            if rotulos_exc.get(idx) == "except_nu":
                positivo(idx, "except_nu", cod)
            elif idx in rotulos_exc and rotulos_exc[idx] is None:
                continue  # tolerado pela PEP 8 (registra ou relanca)
            else:
                assert idx in erros_idx or idx not in rotulos_exc
                fora[idx].append((cod, MOTIVO_EXCEPT))
            continue
        if cod in CODIGOS_CONDICIONADOS_AO_AST:
            if idx not in ast_const:
                fora[idx].append((cod, MOTIVO_FORA))
            continue
        alvo = CODIGO_PARA_NORMAS.get(cod)
        if not alvo:
            fora[idx].append((cod, MOTIVO_FORA))
            continue
        for nome in alvo:
            if NORMAS_POR_ID[nome].so_arquivo_novo and not novo:
                fora[idx].append((cod, MOTIVO_VIZINHANCA))
            else:
                positivo(idx, nome, cod)
    for idx in ast_const:
        positivo(idx, "constante_maiuscula", "constante_maiuscula")
    for idx in ordem:
        if novo:
            positivo(idx, "import_ordem", "import_ordem")
        else:
            fora[idx].append(("import_ordem", MOTIVO_VIZINHANCA))
    return _Achados(normas, tags, fora)


def _entrada_base(texto: str) -> dict:
    return {
        "line": texto,
        "viola": False,
        "regra": None,
        "sub_regra": None,
        "hard_negative": False,
    }


def _excluir(entrada: dict, motivo: str, codigos: list[str] | None = None) -> None:
    entrada["viola"] = False
    entrada["regra"] = None
    entrada["sub_regra"] = None
    entrada["hard_negative"] = False
    entrada["ambiguo"] = True
    entrada["fora_catalogo"] = motivo in MOTIVOS_FORA_CATALOGO
    entrada["motivo_exclusao"] = motivo
    if codigos:
        entrada["achados_fora"] = sorted(set(codigos))
    entrada.pop("outras_normas", None)
    entrada.pop("achados", None)


def estado(entrada: dict) -> str:
    """`pos`, `neg` ou `exc` (fora da matriz) de uma entrada."""
    if entrada["viola"]:
        return "pos"
    return "exc" if entrada.get("ambiguo") else "neg"


def hard_negative_de(texto: str) -> str | None:
    """Familia da primeira norma do catalogo cujo padrao de negativo casa."""
    for norma in NORMAS:
        if any(p.search(texto) for p in NEGATIVOS[norma.id]):
            return norma.familia
    return None


def entradas_added_lines(
    fonte: list[str], adicionadas: list[int], status: str
) -> list[dict]:
    """Entradas `added_lines` (uma por linha adicionada, em ordem).

    `fonte` e o arquivo inteiro depois da mudanca (sem o `\\n` final);
    `adicionadas` os indices 0-based das linhas adicionadas; `status` e
    `added` ou `modified`.
    """
    achados = classificar_achados(fonte, status)
    fim = _fim_das_instrucoes("\n".join(fonte))
    posicao = {idx: pos for pos, idx in enumerate(adicionadas)}
    entradas: list[dict] = []
    for idx in adicionadas:
        e = _entrada_base(fonte[idx])
        normas = sorted(achados.normas.get(idx, ()), key=ORDEM_NORMAS.__getitem__)
        if normas:
            primeira = NORMAS_POR_ID[normas[0]]
            e.update(
                viola=True,
                regra=primeira.familia,
                sub_regra=primeira.id,
                achados=list(achados.tags[idx]),
            )
            if len(normas) > 1:
                e["outras_normas"] = normas[1:]
        elif achados.fora.get(idx):
            pares = achados.fora[idx]
            motivos = [m for _, m in pares]
            motivo = next(
                (m for m in (MOTIVO_EXCEPT, MOTIVO_VIZINHANCA, MOTIVO_FORA) if m in motivos)
            )
            _excluir(e, motivo, [c for c, _ in pares])
        entradas.append(e)

    # Continuacao: positiva por AST em instrucao de varias linhas.
    for idx in adicionadas:
        if not achados.normas.get(idx) or not (
            {"constante_maiuscula", "import_ordem"} & set(achados.tags[idx])
        ):
            continue
        for j in range(idx + 1, fim.get(idx, idx) + 1):
            pos = posicao.get(j)
            if pos is not None and estado(entradas[pos]) == "neg":
                _excluir(entradas[pos], MOTIVO_CONTINUACAO)

    # D-003: o classificador agrupa linhas de mesmo texto normalizado.
    grupos: dict[str, list[int]] = defaultdict(list)
    for pos, e in enumerate(entradas):
        texto = normalize_line(e["line"])
        if texto:
            grupos[texto].append(pos)
    for posicoes in grupos.values():
        if len(posicoes) < 2:
            continue
        estados = {
            "exc" if estado(entradas[p]) == "exc" and entradas[p]["fora_catalogo"]
            else estado(entradas[p])
            for p in posicoes
        }
        if "neg" in estados and ("pos" in estados or "exc" in estados):
            for p in posicoes:
                if estado(entradas[p]) == "neg":
                    _excluir(entradas[p], MOTIVO_CONFLITO)

    for e in entradas:
        if estado(e) == "neg":
            familia = hard_negative_de(e["line"])
            if familia is not None:
                e["hard_negative"] = True
                e["regra"] = familia
    return entradas
