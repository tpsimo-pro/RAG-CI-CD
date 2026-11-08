"""Verificadores deterministicos das 18 regras do Guia de Estilo ACME-Py.

Cada `verificar_<regra>(codigo)` recebe o codigo-fonte de um arquivo e devolve
o conjunto de numeros de linha (1-based) que violam a regra. A analise usa o
modulo `ast` (e `tokenize` para comentarios) ou expressao regular sobre a
linha; nao ha heuristica nem modelo de linguagem. Codigo com erro de sintaxe
nao tem violacao de regra baseada em AST (o gerador nunca produz esse caso).

`rotular_arquivo(codigo)` junta as 18 regras: devolve, por linha, o id da
regra violada ou None. Uma linha que viola duas regras levanta
`ConflitoDeRegras` (o dataset exige no maximo uma regra por linha).
"""
from __future__ import annotations

import ast
import io
import re
import tokenize
from collections.abc import Callable, Iterator

from evaluation.guia_ficticio.catalogo import REGRAS

MAX_PARAMETROS = 3
MAX_LINHAS_FUNCAO = 13
MAX_RETURNS = 2
MAX_COLUNAS = 93

_EXCECOES_EMBUTIDAS = frozenset(
    {
        "Exception",
        "BaseException",
        "KeyboardInterrupt",
        "StopIteration",
        "SystemExit",
        "GeneratorExit",
    }
)
_CABECALHO = re.compile(r"#:: acme-py :: [a-z][a-z0-9_]*")
_PEND_VALIDO = re.compile(r"# PEND\[ACME-\d{3,5}\] \S.*")
_PROIBIDO_NO_COMENTARIO = re.compile(r"(?:TODO|FIXME|XXX)\b")
_PEND = re.compile(r"PEND\b")


class ConflitoDeRegras(ValueError):
    """Uma linha viola mais de uma regra."""


# -- utilidades ---------------------------------------------------------------


def _linhas(codigo: str) -> list[str]:
    return [linha.rstrip("\r") for linha in codigo.split("\n")]


def _arvore(codigo: str) -> ast.Module | None:
    try:
        return ast.parse(codigo)
    except SyntaxError:
        return None


def _funcoes(arvore: ast.AST) -> Iterator[ast.FunctionDef | ast.AsyncFunctionDef]:
    for no in ast.walk(arvore):
        if isinstance(no, (ast.FunctionDef, ast.AsyncFunctionDef)):
            yield no


def _classes(arvore: ast.AST) -> Iterator[ast.ClassDef]:
    for no in ast.walk(arvore):
        if isinstance(no, ast.ClassDef):
            yield no


def _nome_base(expr: ast.expr) -> str | None:
    if isinstance(expr, ast.Name):
        return expr.id
    if isinstance(expr, ast.Attribute):
        return expr.attr
    return None


def _nome_pontilhado(expr: ast.expr) -> str | None:
    """`os.environ.get` para a cadeia de atributos; None se nao for so nomes."""
    partes: list[str] = []
    while isinstance(expr, ast.Attribute):
        partes.append(expr.attr)
        expr = expr.value
    if not isinstance(expr, ast.Name):
        return None
    partes.append(expr.id)
    return ".".join(reversed(partes))


def _eh_excecao(no: ast.ClassDef) -> bool:
    """Excecao no sentido do guia (ACME-14): nome ou bases denunciam."""
    if no.name.endswith("Erro"):
        return True
    for base in no.bases:
        nome = _nome_base(base)
        if nome and (
            nome in _EXCECOES_EMBUTIDAS or nome.endswith(("Error", "Erro"))
        ):
            return True
    return False


def _alvos_nome(alvo: ast.expr) -> Iterator[ast.Name]:
    for no in ast.walk(alvo):
        if isinstance(no, ast.Name):
            yield no


# -- ACME-01 a ACME-05: nomes ---------------------------------------------------


def verificar_sufixo_classe(codigo: str) -> set[int]:
    arvore = _arvore(codigo)
    if arvore is None:
        return set()
    return {
        c.lineno
        for c in _classes(arvore)
        if not _eh_excecao(c) and not c.name.endswith("Kit")
    }


def verificar_prefixo_funcao(codigo: str) -> set[int]:
    arvore = _arvore(codigo)
    if arvore is None:
        return set()
    return {
        f.lineno
        for f in arvore.body
        if isinstance(f, (ast.FunctionDef, ast.AsyncFunctionDef))
        and not f.name.startswith(("_", "fz_"))
    }


def verificar_prefixo_booleano(codigo: str) -> set[int]:
    arvore = _arvore(codigo)
    if arvore is None:
        return set()
    linhas: set[int] = set()
    for no in ast.walk(arvore):
        if isinstance(no, ast.Assign):
            if len(no.targets) != 1 or not isinstance(no.targets[0], ast.Name):
                continue
            alvo, valor = no.targets[0], no.value
        elif isinstance(no, ast.AnnAssign):
            if not isinstance(no.target, ast.Name) or no.value is None:
                continue
            alvo, valor = no.target, no.value
        else:
            continue
        if isinstance(valor, ast.Constant) and isinstance(valor.value, bool):
            if not re.match(r"_?eh_", alvo.id):
                linhas.add(no.lineno)
    return linhas


def verificar_prefixo_constante(codigo: str) -> set[int]:
    arvore = _arvore(codigo)
    if arvore is None:
        return set()
    linhas: set[int] = set()
    for no in arvore.body:
        if isinstance(no, ast.Assign):
            alvos = [t for t in no.targets if isinstance(t, ast.Name)]
        elif isinstance(no, ast.AnnAssign) and isinstance(no.target, ast.Name):
            alvos = [no.target]
        else:
            continue
        if any(a.id.isupper() and not a.id.startswith("K_") for a in alvos):
            linhas.add(no.lineno)
    return linhas


def verificar_prefixo_laco(codigo: str) -> set[int]:
    arvore = _arvore(codigo)
    if arvore is None:
        return set()
    linhas: set[int] = set()
    for no in ast.walk(arvore):
        if isinstance(no, (ast.For, ast.AsyncFor)):
            for nome in _alvos_nome(no.target):
                if nome.id != "_" and not nome.id.startswith("it_"):
                    linhas.add(no.lineno)
    return linhas


# -- ACME-06 a ACME-08: estrutura -----------------------------------------------


def _n_parametros(f: ast.FunctionDef | ast.AsyncFunctionDef) -> int:
    a = f.args
    nomes = [p.arg for p in (*a.posonlyargs, *a.args, *a.kwonlyargs)]
    n = sum(1 for nome in nomes if nome not in ("self", "cls"))
    return n + (1 if a.vararg else 0) + (1 if a.kwarg else 0)


def verificar_max_parametros(codigo: str) -> set[int]:
    arvore = _arvore(codigo)
    if arvore is None:
        return set()
    return {f.lineno for f in _funcoes(arvore) if _n_parametros(f) > MAX_PARAMETROS}


def verificar_max_linhas_funcao(codigo: str) -> set[int]:
    arvore = _arvore(codigo)
    if arvore is None:
        return set()
    return {
        f.lineno
        for f in _funcoes(arvore)
        if f.end_lineno is not None
        and f.end_lineno - f.lineno + 1 > MAX_LINHAS_FUNCAO
    }


def _returns_proprios(f: ast.FunctionDef | ast.AsyncFunctionDef) -> list[ast.Return]:
    achados: list[ast.Return] = []
    pilha: list[ast.AST] = list(f.body)
    while pilha:
        no = pilha.pop()
        if isinstance(
            no, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda, ast.ClassDef)
        ):
            continue
        if isinstance(no, ast.Return):
            achados.append(no)
        pilha.extend(ast.iter_child_nodes(no))
    achados.sort(key=lambda r: (r.lineno, r.col_offset))
    return achados


def verificar_max_returns(codigo: str) -> set[int]:
    arvore = _arvore(codigo)
    if arvore is None:
        return set()
    linhas: set[int] = set()
    for f in _funcoes(arvore):
        linhas.update(r.lineno for r in _returns_proprios(f)[MAX_RETURNS:])
    return linhas


# -- ACME-09 a ACME-12: chamadas e importacoes ------------------------------------


def _chamadas_de(codigo: str, nomes: frozenset[str]) -> set[int]:
    arvore = _arvore(codigo)
    if arvore is None:
        return set()
    return {
        no.lineno
        for no in ast.walk(arvore)
        if isinstance(no, ast.Call) and _nome_pontilhado(no.func) in nomes
    }


def verificar_proibido_getenv(codigo: str) -> set[int]:
    return _chamadas_de(codigo, frozenset({"os.getenv", "os.environ.get"}))


def verificar_proibido_sleep(codigo: str) -> set[int]:
    return _chamadas_de(codigo, frozenset({"time.sleep"}))


def verificar_fstring_proibida(codigo: str) -> set[int]:
    arvore = _arvore(codigo)
    if arvore is None:
        return set()
    return {no.lineno for no in ast.walk(arvore) if isinstance(no, ast.JoinedStr)}


def _eh_acme_core(modulo: str | None) -> bool:
    return modulo is not None and (modulo == "acme_core" or modulo.startswith("acme_core."))


def verificar_import_acme_core(codigo: str) -> set[int]:
    arvore = _arvore(codigo)
    if arvore is None:
        return set()
    linhas: set[int] = set()
    for no in ast.walk(arvore):
        if isinstance(no, ast.Import):
            for alias in no.names:
                if _eh_acme_core(alias.name) and not (
                    alias.name == "acme_core" and alias.asname == "ac"
                ):
                    linhas.add(no.lineno)
        elif isinstance(no, ast.ImportFrom):
            if no.level == 0 and _eh_acme_core(no.module):
                linhas.add(no.lineno)
    return linhas


# -- ACME-13 e ACME-14: excecoes ----------------------------------------------------


def verificar_except_registro(codigo: str) -> set[int]:
    arvore = _arvore(codigo)
    if arvore is None:
        return set()
    linhas: set[int] = set()
    for no in ast.walk(arvore):
        if not isinstance(no, ast.ExceptHandler):
            continue
        primeira = no.body[0]
        registra = (
            isinstance(primeira, ast.Expr)
            and isinstance(primeira.value, ast.Call)
            and _nome_pontilhado(primeira.value.func) == "ac.registrar_falha"
        )
        if not (registra or isinstance(primeira, ast.Raise)):
            linhas.add(no.lineno)
    return linhas


def verificar_excecao_heranca(codigo: str) -> set[int]:
    arvore = _arvore(codigo)
    if arvore is None:
        return set()
    linhas: set[int] = set()
    for c in _classes(arvore):
        if not _eh_excecao(c) or c.name == "AcmeErro":
            continue
        base_erro = any(
            (_nome_base(b) or "").endswith("Erro") for b in c.bases
        )
        if not (c.name.endswith("Erro") and base_erro):
            linhas.add(c.lineno)
    return linhas


# -- ACME-15 a ACME-18: cabecalho, documentacao e layout ------------------------------


def verificar_cabecalho_modulo(codigo: str) -> set[int]:
    if not codigo:
        return set()
    primeira = _linhas(codigo)[0]
    return set() if _CABECALHO.fullmatch(primeira) else {1}


def _abre_com_aspas_simples_triplas(linhas: list[str], no: ast.Expr) -> bool:
    linha = linhas[no.lineno - 1].encode("utf-8")
    resto = linha[no.col_offset:].decode("utf-8", errors="replace")
    return resto.lstrip("rRuUbB").startswith("'''")


def verificar_docstring_aspas(codigo: str) -> set[int]:
    arvore = _arvore(codigo)
    if arvore is None:
        return set()
    linhas = _linhas(codigo)
    achados: set[int] = set()
    donos = [arvore, *_funcoes(arvore), *_classes(arvore)]
    for dono in donos:
        if not dono.body:
            continue
        primeira = dono.body[0]
        if (
            isinstance(primeira, ast.Expr)
            and isinstance(primeira.value, ast.Constant)
            and isinstance(primeira.value.value, str)
            and not _abre_com_aspas_simples_triplas(linhas, primeira)
        ):
            achados.add(primeira.lineno)
    return achados


def verificar_comentario_pend(codigo: str) -> set[int]:
    achados: set[int] = set()
    try:
        for tok in tokenize.generate_tokens(io.StringIO(codigo).readline):
            if tok.type != tokenize.COMMENT:
                continue
            corpo = tok.string[1:].lstrip()
            if _PROIBIDO_NO_COMENTARIO.match(corpo):
                achados.add(tok.start[0])
            elif _PEND.match(corpo) and not _PEND_VALIDO.fullmatch(tok.string.rstrip()):
                achados.add(tok.start[0])
    except (tokenize.TokenError, IndentationError, SyntaxError):
        return set()
    return achados


def verificar_linha_93(codigo: str) -> set[int]:
    return {i for i, linha in enumerate(_linhas(codigo), 1) if len(linha) > MAX_COLUNAS}


# -- juncao ----------------------------------------------------------------------------

VERIFICADORES: dict[str, Callable[[str], set[int]]] = {
    r.id: globals()[f"verificar_{r.id}"] for r in REGRAS
}


def violacoes(codigo: str) -> dict[str, set[int]]:
    """Linhas violadoras de cada regra (todas as chaves presentes)."""
    return {regra: fn(codigo) for regra, fn in VERIFICADORES.items()}


def rotular_arquivo(codigo: str) -> list[str | None]:
    """Por linha (indice 0 = linha 1), o id da regra violada ou None.

    Levanta `ConflitoDeRegras` se uma linha viola duas regras.
    """
    rotulos: list[str | None] = [None] * len(_linhas(codigo))
    for regra, linhas in violacoes(codigo).items():
        for n in sorted(linhas):
            if not 1 <= n <= len(rotulos):
                continue
            if rotulos[n - 1] is not None:
                raise ConflitoDeRegras(
                    f"linha {n} viola {rotulos[n - 1]} e {regra}: "
                    f"{_linhas(codigo)[n - 1]!r}"
                )
            rotulos[n - 1] = regra
    return rotulos
