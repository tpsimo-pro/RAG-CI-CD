"""Gerador deterministico do dataset do guia ficticio ACME-Py (sem LLM).

Uso:
    python -m evaluation.guia_ficticio.gerar_dataset            # grava dataset.json
    python -m evaluation.guia_ficticio.gerar_dataset --verificar  # confere o congelado
    python -m evaluation.guia_ficticio.gerar_dataset --resumo   # contagens, sem gravar

Como funciona. O plano (PLANO, abaixo) lista, por arquivo, os blocos de codigo
a montar: positivos (`P:regra`), negativos dificeis (`H:regra`), edicoes de
linha existente (`E:regra`), codigo limpo novo (`F`) e codigo limpo de
contexto (`C`, so em arquivo modificado). Os blocos vem de `blocos.py`; a
escolha de variante e de substantivos usa uma semente fixa por arquivo.

Cada bloco traz marcadores `#~V:regra` / `#~H:regra` nas linhas que o autor do
gerador pretende como violacao / negativo dificil. Depois de montar o arquivo,
o gerador roda os verificadores (`verificadores.rotular_arquivo`) e FALHA se o
rotulo dos verificadores divergir do pretendido em qualquer linha; tambem falha
se houver violacao fora das linhas adicionadas, se uma linha violar duas
regras, se um texto de linha for positivo e negativo no mesmo arquivo (D-003),
se o arquivo nao for Python valido ou se a cobertura minima nao for atingida.
O gabarito gravado no dataset vem dos verificadores, nao dos marcadores.
"""
from __future__ import annotations

import argparse
import ast
import difflib
import hashlib
import json
import random
import re
import sys
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

if __package__ in (None, ""):  # rodado como script
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from evaluation.dataset.patch import linhas_adicionadas, parse_patch  # noqa: E402
from evaluation.guia_ficticio import blocos  # noqa: E402
from evaluation.guia_ficticio.blocos import Ctx, Frag  # noqa: E402
from evaluation.guia_ficticio.catalogo import REGRAS, REGRAS_POR_ID  # noqa: E402
from evaluation.guia_ficticio.verificadores import rotular_arquivo  # noqa: E402

SEMENTE = 20261105
AQUI = Path(__file__).resolve().parent
DATASET = AQUI / "dataset.json"
HASH_ARQUIVO = AQUI / "dataset.sha256"

MIN_POSITIVAS = 4
MIN_NEGATIVOS_DIFICEIS = 2
LINHAS_POR_ARQUIVO = (8, 60)

_MARCADOR = re.compile(r"^(.*?)\s*#~([VH]):(\w+)\s*$")

# fmt: off
# (pr_id, descricao, [(arquivo, status, tokens)])
PLANO: list[tuple[str, str, list[tuple[str, str, str]]]] = [
    ("PR-001", "Retentativa de cobranca com espera", [
        ("cobranca/retentativa.py", "added",
         "P:cabecalho_modulo P:sufixo_classe P:prefixo_funcao P:proibido_sleep "
         "P:except_registro H:prefixo_laco"),
    ]),
    ("PR-002", "Leitura de configuracao e rotulos de estado", [
        ("infra/ambiente.py", "added",
         "P:cabecalho_modulo P:proibido_getenv P:prefixo_constante P:fstring_proibida "
         "H:proibido_getenv H:prefixo_constante"),
        ("infra/rotulos.py", "added",
         "P:cabecalho_modulo P:prefixo_booleano P:excecao_heranca H:sufixo_classe "
         "H:fstring_proibida F"),
    ]),
    ("PR-003", "Ajuste do calculo de frete", [
        ("frete/calculo.py", "modified",
         "C E:max_parametros P:max_linhas_funcao P:comentario_pend H:max_parametros C"),
    ]),
    ("PR-004", "Fila de tarefas com reprocessamento", [
        ("tarefas/fila.py", "added",
         "P:cabecalho_modulo P:prefixo_laco P:import_acme_core P:docstring_aspas_modulo "
         "H:max_returns H:prefixo_funcao"),
    ]),
    ("PR-005", "Tabela de precos e descontos", [
        ("catalogo/precos.py", "added",
         "P:cabecalho_modulo P:linha_93 P:max_returns P:sufixo_classe "
         "H:excecao_heranca H:import_acme_core"),
        ("catalogo/descontos.py", "modified",
         "C E:prefixo_funcao P:proibido_getenv H:max_linhas_funcao C"),
    ]),
    ("PR-006", "Saldo de estoque por filial", [
        ("estoque/saldo.py", "modified",
         "C P:prefixo_booleano P:prefixo_constante P:except_registro P:linha_93 "
         "H:prefixo_booleano C"),
    ]),
    ("PR-007", "Turnos e avisos da agenda", [
        ("agenda/turnos.py", "added",
         "P:prefixo_funcao P:docstring_aspas P:fstring_proibida P:max_parametros "
         "H:docstring_aspas H:cabecalho_modulo"),
        ("agenda/avisos.py", "modified",
         "C P:comentario_pend P:proibido_sleep H:proibido_sleep H:comentario_pend C"),
    ]),
    ("PR-008", "Estorno de pagamentos", [
        ("pagamentos/estorno.py", "modified",
         "C P:excecao_heranca P:sufixo_classe P:import_acme_core H:excecao_heranca C"),
    ]),
    ("PR-009", "Resumo de relatorios", [
        ("relatorios/resumo.py", "added",
         "P:max_linhas_funcao P:prefixo_laco P:linha_93 H:linha_93 H:prefixo_laco F"),
    ]),
    ("PR-010", "Cache de sessao e limpeza periodica", [
        ("sessao/cache.py", "added",
         "P:prefixo_constante P:except_registro P:docstring_aspas P:max_parametros "
         "H:prefixo_funcao H:max_parametros"),
        ("sessao/limpeza.py", "modified",
         "C P:proibido_sleep P:comentario_pend H:docstring_aspas C"),
    ]),
    ("PR-011", "Regras de alerta por faixa", [
        ("alertas/regras.py", "modified",
         "C P:prefixo_booleano P:max_returns P:fstring_proibida H:import_acme_core "
         "H:max_returns C"),
    ]),
    ("PR-012", "Rotas e tarifas de entrega", [
        ("entrega/rotas.py", "added",
         "P:sufixo_classe P:prefixo_laco P:max_linhas_funcao P:proibido_getenv "
         "P:import_acme_core P:excecao_heranca"),
        ("entrega/tarifas.py", "modified",
         "C P:max_returns P:except_registro P:docstring_aspas H:except_registro C"),
    ]),
    ("PR-013", "Janela de reservas", [
        ("reserva/janela.py", "added",
         "P:prefixo_funcao P:prefixo_booleano P:max_linhas_funcao P:fstring_proibida "
         "P:proibido_sleep P:linha_93"),
    ]),
    ("PR-014", "Trilha de auditoria", [
        ("auditoria/trilha.py", "added",
         "P:sufixo_classe P:prefixo_constante P:max_returns P:proibido_getenv "
         "P:import_acme_core P:comentario_pend"),
        ("auditoria/filtros.py", "modified",
         "C P:prefixo_laco P:excecao_heranca P:max_parametros H:except_registro C"),
    ]),
    ("PR-015", "Validacao de cupons e contratos", [
        ("cupons/validacao.py", "added",
         "P:prefixo_funcao P:prefixo_booleano P:prefixo_constante P:fstring_proibida "
         "P:proibido_sleep"),
        ("contratos/vigencia.py", "added",
         "P:max_parametros P:proibido_getenv P:except_registro P:comentario_pend "
         "P:linha_93"),
    ]),
    ("PR-016", "Recibos e conciliacao", [
        ("recibos/conciliacao.py", "added",
         "P:prefixo_laco P:max_linhas_funcao P:max_returns P:import_acme_core "
         "P:excecao_heranca P:docstring_aspas"),
    ]),
    ("PR-017", "Utilitarios de formato (sem violacoes)", [
        ("utilitarios/formatos.py", "added",
         "H:sufixo_classe H:prefixo_funcao H:prefixo_booleano H:prefixo_constante "
         "H:cabecalho_modulo"),
        ("utilitarios/limites.py", "modified",
         "C H:max_parametros H:max_linhas_funcao H:proibido_getenv H:proibido_sleep C"),
    ]),
    ("PR-018", "Normalizacao de textos (sem violacoes)", [
        ("textos/normalizar.py", "added",
         "H:sufixo_classe H:prefixo_laco H:max_linhas_funcao H:max_returns "
         "H:import_acme_core H:cabecalho_modulo H:fstring_proibida"),
    ]),
    ("PR-019", "Consulta de filiais (sem violacoes)", [
        ("filiais/consulta.py", "added",
         "H:prefixo_booleano H:prefixo_constante H:proibido_getenv H:proibido_sleep "
         "H:fstring_proibida H:linha_93"),
        ("filiais/sincronia.py", "modified",
         "C H:except_registro H:excecao_heranca H:docstring_aspas H:comentario_pend C"),
    ]),
    ("PR-020", "Fornecedores e estornos (sem violacoes)", [
        ("fornecedores/cadastro.py", "added",
         "H:except_registro H:excecao_heranca H:linha_93 H:max_parametros "
         "H:comentario_pend F"),
    ]),
]
# fmt: on


# -- montagem de um arquivo -------------------------------------------------------------


@dataclass
class Seg:
    antes: list[str]
    depois: list[str]
    sep: int = 2


def _separar(linha: str) -> tuple[str, str | None, str | None]:
    m = _MARCADOR.match(linha)
    if not m:
        return linha, None, None
    return m.group(1), m.group(2), m.group(3)


def _achatar(segs: list[Seg], lado: str) -> list[str]:
    saida: list[str] = []
    for s in segs:
        linhas = getattr(s, lado)
        if not linhas:
            continue
        if saida:
            saida.extend([""] * s.sep)
        saida.extend(linhas)
    return saida


def _grupos_de_imports(linhas: set[str]) -> tuple[list[str], list[str]]:
    """Imports da biblioteca padrao e do pacote acme_core, ordenados e sem repeticao."""
    por_texto: dict[str, str] = {}
    for linha in linhas:
        texto, tipo, _ = _separar(linha)
        if texto not in por_texto or tipo is not None:
            por_texto[texto] = linha
    padrao = sorted(v for k, v in por_texto.items() if "acme_core" not in k)
    acme = sorted(v for k, v in por_texto.items() if "acme_core" in k)
    return padrao, acme


def _cabecalho_ruim(variante: int, equipe: str, doc: str) -> tuple[list[str], str]:
    """(linhas do cabecalho, docstring) para as seis formas de violar ACME-15."""
    marca = "  #~V:cabecalho_modulo"
    formas = [
        ([], doc + marca),
        (["# -*- coding: utf-8 -*-" + marca], doc),
        (["#!/usr/bin/env python3" + marca], doc),
        (["#:: acme-py :: %s%s" % (equipe.capitalize(), marca)], doc),
        (["# Modulo da equipe %s%s" % (equipe, marca)], doc),
        (["#:: acme-py %s%s" % (equipe, marca)], doc),
    ]
    return formas[variante % len(formas)]


@dataclass
class ArquivoMontado:
    filename: str
    status: str
    patch: str
    source_after: str
    depois: list[str]
    pretendido: dict[int, tuple[str, str]]  # linha (1-based) -> (V|H, regra)


def montar_arquivo(
    pr_id: str, filename: str, status: str, tokens: str, contadores: Counter
) -> ArquivoMontado:
    rng = random.Random("%d|%s|%s" % (SEMENTE, pr_id, filename))
    ctx = Ctx(rng)
    equipe = rng.choice(blocos.EQUIPES)
    modulo = ctx.noun()
    doc_ok = "'''Modulo de %s da equipe %s.'''" % (modulo, equipe)
    cab_ok = "#:: acme-py :: %s" % equipe
    added = status == "added"

    cab, doc = [cab_ok], doc_ok
    segs: list[Seg] = []
    imp_antes: set[str] = set()
    imp_depois: set[str] = set()

    def variante(chave: tuple[str, str], quantas: int) -> int:
        v = contadores[chave] % quantas
        contadores[chave] += 1
        return v

    for token in tokens.split():
        if token in ("C", "F"):
            if token == "C" and added:
                raise ValueError("%s: contexto em arquivo novo" % filename)
            item = rng.choice(blocos.FILLERS)
            frag = blocos.instanciar(ctx, item)
            imp_depois.update(frag.precisa)
            if token == "C":
                imp_antes.update(frag.precisa)
                segs.append(Seg(frag.linhas, frag.linhas))
            else:
                segs.append(Seg([], frag.linhas))
            continue

        tipo, regra = token.split(":")
        if tipo == "P" and regra == "cabecalho_modulo":
            if not added:
                raise ValueError("%s: ACME-15 so em arquivo novo" % filename)
            v = variante(("P", regra), 6)
            cab, doc = _cabecalho_ruim(v, equipe, doc_ok)
            continue
        if tipo == "H" and regra == "cabecalho_modulo":
            v = variante(("H", regra), 3)
            if v == 0:
                if not added:
                    raise ValueError("%s: H:cabecalho_modulo v0 so em arquivo novo" % filename)
                cab = ["%s_2  #~H:cabecalho_modulo" % cab_ok]
                continue
            frag = blocos.instanciar(ctx, blocos.HN_CABECALHO_FRAGS[v - 1])
        elif tipo == "P" and regra == "docstring_aspas_modulo":
            if not added:
                raise ValueError("%s: docstring de modulo so em arquivo novo" % filename)
            doc = '"""Modulo de %s da equipe %s."""  #~V:docstring_aspas' % (modulo, equipe)
            continue
        elif tipo == "E":
            if added:
                raise ValueError("%s: edicao em arquivo novo" % filename)
            frag = blocos.instanciar(ctx, blocos.EDICOES[regra])
        else:
            banco = (blocos.POS if tipo == "P" else blocos.HN)[regra]
            frag = blocos.instanciar(ctx, banco[variante((tipo, regra), len(banco))])
        imp_depois.update(frag.precisa)
        segs.append(Seg(frag.antes or [], frag.linhas, frag.sep))

    # cabecalho, docstring e imports
    head: list[Seg] = [
        Seg([] if added else [cab_ok], cab, 0),
        Seg([] if added else [doc_ok], [doc], 0),
    ]
    pad_a, acme_a = _grupos_de_imports(imp_antes)
    pad_d, acme_d = _grupos_de_imports(imp_depois)
    head.append(Seg(pad_a, pad_d, 1))
    head.append(Seg(acme_a, acme_d, 1))
    todos = head + segs

    antes_marcado = _achatar(todos, "antes")
    depois_marcado = _achatar(todos, "depois")

    antes = []
    for linha in antes_marcado:
        texto, tipo, _ = _separar(linha)
        if tipo:
            raise ValueError("%s: marcador em linha anterior: %r" % (filename, linha))
        antes.append(texto)
    depois: list[str] = []
    pretendido: dict[int, tuple[str, str]] = {}
    for i, linha in enumerate(depois_marcado, 1):
        texto, tipo, regra = _separar(linha)
        depois.append(texto)
        if tipo:
            if regra not in REGRAS_POR_ID:
                raise ValueError("%s: regra desconhecida no marcador: %r" % (filename, linha))
            pretendido[i] = (tipo, regra)

    if added:
        patch = "@@ -0,0 +1,%d @@\n" % len(depois) + "\n".join("+" + t for t in depois)
    else:
        diff = list(difflib.unified_diff(antes, depois, n=3, lineterm=""))
        patch = "\n".join(diff[2:])
    return ArquivoMontado(
        filename=filename,
        status=status,
        patch=patch,
        source_after="\n".join(depois),
        depois=depois,
        pretendido=pretendido,
    )


# -- conferencia com os verificadores ------------------------------------------------------


def _normalizar(texto: str) -> str:
    return " ".join(texto.split())


def conferir_arquivo(a: ArquivoMontado) -> list[dict]:
    """Rotula `a` com os verificadores, confere com o pretendido e devolve added_lines."""
    nome = a.filename
    try:
        ast.parse(a.source_after)
    except SyntaxError as exc:
        raise AssertionError("%s: Python invalido: %s" % (nome, exc)) from exc

    rotulos = rotular_arquivo(a.source_after)  # levanta se uma linha viola duas regras
    achados = {i: r for i, r in enumerate(rotulos, 1) if r}
    esperados = {i: r for i, (t, r) in a.pretendido.items() if t == "V"}
    if achados != esperados:
        faltam = {i: r for i, r in esperados.items() if achados.get(i) != r}
        sobram = {i: r for i, r in achados.items() if esperados.get(i) != r}
        raise AssertionError(
            "%s: verificadores divergem do pretendido.\n  pretendido e nao achado: %s\n"
            "  achado e nao pretendido: %s\n  linhas: %s"
            % (
                nome,
                {i: (r, a.depois[i - 1]) for i, r in faltam.items()},
                {i: (r, a.depois[i - 1]) for i, r in sobram.items()},
                "",
            )
        )

    parse_patch(a.patch)  # contadores dos hunks
    adicionadas = linhas_adicionadas(a.patch)
    numeros = {n for n, _ in adicionadas}
    for n, texto in adicionadas:
        if a.depois[n - 1] != texto:
            raise AssertionError("%s: patch e source_after divergem na linha %d" % (nome, n))
    fora = [n for n in {*achados, *a.pretendido} if n not in numeros]
    if fora:
        raise AssertionError(
            "%s: violacao ou negativo dificil fora das linhas adicionadas: %s"
            % (nome, sorted((n, a.depois[n - 1]) for n in fora))
        )
    if not LINHAS_POR_ARQUIVO[0] <= len(adicionadas) <= LINHAS_POR_ARQUIVO[1]:
        raise AssertionError("%s: %d linhas adicionadas" % (nome, len(adicionadas)))

    saida: list[dict] = []
    por_texto: dict[str, set[bool]] = {}
    for n, texto in adicionadas:
        regra_viol = rotulos[n - 1]
        tipo_h = a.pretendido.get(n, (None, None))
        eh_hn = tipo_h[0] == "H"
        if regra_viol:
            registro = {
                "line": texto,
                "viola": True,
                "regra": REGRAS_POR_ID[regra_viol].familia,
                "sub_regra": regra_viol,
                "hard_negative": False,
            }
        elif eh_hn:
            registro = {
                "line": texto,
                "viola": False,
                "regra": REGRAS_POR_ID[tipo_h[1]].familia,
                "sub_regra": None,
                "hard_negative": True,
            }
        else:
            registro = {
                "line": texto,
                "viola": False,
                "regra": None,
                "sub_regra": None,
                "hard_negative": False,
            }
        por_texto.setdefault(_normalizar(texto), set()).add(registro["viola"])
        saida.append(registro)
    colisoes = [t for t, v in por_texto.items() if len(v) > 1]
    if colisoes:
        raise AssertionError("%s: texto positivo e negativo ao mesmo tempo (D-003): %s" % (nome, colisoes))
    return saida


# -- dataset ----------------------------------------------------------------------------------


def gerar() -> list[dict]:
    contadores: Counter = Counter()
    dataset: list[dict] = []
    for pr_id, descricao, arquivos in PLANO:
        files = []
        for filename, status, tokens in arquivos:
            montado = montar_arquivo(pr_id, filename, status, tokens, contadores)
            added_lines = conferir_arquivo(montado)
            entrada = {"filename": filename, "status": status, "patch": montado.patch}
            if status == "modified":
                entrada["source_after"] = montado.source_after
            entrada["added_lines"] = added_lines
            files.append(entrada)
        dataset.append({"pr_id": pr_id, "description": descricao, "files": files})
    validar(dataset)
    return dataset


def contagens_hn_por_regra() -> Counter:
    """Negativos dificeis por regra (reexecuta a montagem para ler os marcadores)."""
    contadores: Counter = Counter()
    hn: Counter = Counter()
    for pr_id, _, arquivos in PLANO:
        for filename, status, tokens in arquivos:
            m = montar_arquivo(pr_id, filename, status, tokens, contadores)
            for (tipo, regra) in m.pretendido.values():
                if tipo == "H":
                    hn[regra] += 1
    return hn


def validar(dataset: list[dict]) -> None:
    """Composicao exigida do dataset (pre-registro, secao 3)."""
    ids = [pr["pr_id"] for pr in dataset]
    assert len(ids) == len(set(ids)), "pr_id repetido"
    for pr in dataset:
        assert 1 <= len(pr["files"]) <= 3, "%s: arquivos fora de 1 a 3" % pr["pr_id"]
        nomes = [f["filename"] for f in pr["files"]]
        assert len(nomes) == len(set(nomes)), "%s: filename repetido" % pr["pr_id"]
    pos = Counter(
        al["sub_regra"]
        for pr in dataset for f in pr["files"] for al in f["added_lines"] if al["viola"]
    )
    hn = contagens_hn_por_regra()
    erros = []
    for r in REGRAS:
        if pos[r.id] < MIN_POSITIVAS:
            erros.append("%s: %d positivas (< %d)" % (r.id, pos[r.id], MIN_POSITIVAS))
        if hn[r.id] < MIN_NEGATIVOS_DIFICEIS:
            erros.append("%s: %d negativos dificeis (< %d)" % (r.id, hn[r.id], MIN_NEGATIVOS_DIFICEIS))
    limpos = [
        pr["pr_id"]
        for pr in dataset
        if not any(al["viola"] for f in pr["files"] for al in f["added_lines"])
    ]
    if len(limpos) < 2:
        erros.append("PRs limpos: %d (< 2)" % len(limpos))
    if erros:
        raise AssertionError("cobertura insuficiente:\n  " + "\n  ".join(erros))


def ler_congelado() -> bytes:
    """Bytes do dataset gravado, com finais de linha LF (Windows com autocrlf converte)."""
    return DATASET.read_bytes().replace(b"\r\n", b"\n")


def serializar(dataset: list[dict]) -> bytes:
    return (json.dumps(dataset, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


def resumo(dataset: list[dict]) -> str:
    pos = Counter(
        al["sub_regra"]
        for pr in dataset for f in pr["files"] for al in f["added_lines"] if al["viola"]
    )
    hn = contagens_hn_por_regra()
    arquivos = [f for pr in dataset for f in pr["files"]]
    linhas = [al for f in arquivos for al in f["added_lines"]]
    limpos = [
        pr["pr_id"]
        for pr in dataset
        if not any(al["viola"] for f in pr["files"] for al in f["added_lines"])
    ]
    saida = [
        "PRs: %d (%d limpos: %s)" % (len(dataset), len(limpos), ", ".join(limpos)),
        "arquivos: %d (%d novos, %d modificados)"
        % (
            len(arquivos),
            sum(1 for f in arquivos if f["status"] == "added"),
            sum(1 for f in arquivos if f["status"] == "modified"),
        ),
        "linhas adicionadas: %d | positivas: %d | negativos dificeis: %d | outras: %d"
        % (
            len(linhas),
            sum(1 for a in linhas if a["viola"]),
            sum(1 for a in linhas if a["hard_negative"]),
            sum(1 for a in linhas if not a["viola"] and not a["hard_negative"]),
        ),
        "",
        "%-20s %-16s %5s %5s" % ("regra", "secao", "pos", "hn"),
    ]
    for r in REGRAS:
        saida.append("%-20s %-16s %5d %5d" % (r.id, r.familia, pos[r.id], hn[r.id]))
    return "\n".join(saida)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--verificar", action="store_true", help="confere o dataset congelado")
    ap.add_argument("--resumo", action="store_true", help="mostra contagens sem gravar")
    ap.add_argument("--forcar", action="store_true", help="sobrescreve um dataset ja congelado")
    a = ap.parse_args()

    dataset = gerar()
    dados = serializar(dataset)
    sha = hashlib.sha256(dados).hexdigest()
    print(resumo(dataset))
    print("\nsha256 (gerado): %s" % sha)
    if a.resumo:
        return 0
    if a.verificar:
        if not DATASET.exists():
            print("dataset.json nao existe")
            return 1
        gravado = ler_congelado()
        if gravado != dados:
            print("DIVERGE: dataset.json difere do regenerado (sha256 %s)" % hashlib.sha256(gravado).hexdigest())
            return 1
        print("OK: dataset.json identico ao regenerado.")
        return 0
    if DATASET.exists() and ler_congelado() != dados and not a.forcar:
        print("dataset.json ja existe e difere; use --forcar para sobrescrever (congelado).")
        return 1
    DATASET.write_bytes(dados)
    HASH_ARQUIVO.write_bytes(("%s  dataset.json\n" % sha).encode("utf-8"))
    print("gravado: %s" % DATASET)
    return 0


if __name__ == "__main__":
    sys.exit(main())
