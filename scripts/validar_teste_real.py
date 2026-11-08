"""Validador do conjunto de teste real (adaptado de validate_pilot_dataset.py).

Confere o schema do piloto mais os campos extras do pre-registro, a
consistencia do patch com `added_lines` e `source_after`, e refaz a rotulagem
com o mapeamento congelado (`scripts/rotulos_teste_real.py`): o rotulo gravado
precisa ser identico ao que o verificador (Ruff + AST) produz. A composicao
exigida e a do pre-registro (15 a 25 PRs, 1 a 3 arquivos, 10 a 80 linhas).

Uso (da raiz do projeto):
    python -m scripts.validar_teste_real
Saida: 0 se tudo passar, 1 caso contrario (com a lista de falhas).
"""
from __future__ import annotations

import ast
import json
import re
import sys
from collections import Counter
from pathlib import Path

from evaluation.dataset.norms import FAMILIAS, NORMAS_POR_ID
from evaluation.dataset.validate_pilot_dataset import _mapa_linhas
from scripts import montar_teste_real as mt
from scripts import rotulos_teste_real as rot

DATASET = mt.DIR_TESTE / "test_dataset.json"
N_PRS = (mt.MIN_PRS, 25)
ARQUIVOS_POR_PR = (1, mt.MAX_PY)
ESTRATOS = ("com_positiva", "limpo")
CAMPOS_PR = ("pr_id", "description", "repo", "commit", "licenca", "url_commit",
             "data_commit", "estrato", "files")
CAMPOS_LINHA = ("line", "viola", "regra", "sub_regra", "hard_negative")
_COMMIT = re.compile(r"^[0-9a-f]{40}$")
_PR_ID = re.compile(r"^RT-\d{3}$")


def _fonte(arquivo: dict) -> list[str]:
    if arquivo["status"] == "modified":
        return arquivo["source_after"].split("\n")
    return [e["line"] for e in arquivo["added_lines"]]


def _validar_linha(loc: str, e: dict, status: str, erros: list[str]) -> None:
    for campo in CAMPOS_LINHA:
        if campo not in e:
            erros.append(f"{loc}: campo ausente: {campo}")
            return
    if not isinstance(e["viola"], bool) or not isinstance(e["hard_negative"], bool):
        erros.append(f"{loc}: 'viola' e 'hard_negative' devem ser bool.")
        return
    if e["viola"]:
        norma = NORMAS_POR_ID.get(e["sub_regra"])
        if norma is None or e["regra"] != norma.familia:
            erros.append(f"{loc}: positiva fora do catalogo: "
                         f"{e['regra']!r}/{e['sub_regra']!r}")
        elif norma.so_arquivo_novo and status == "modified":
            erros.append(f"{loc}: {norma.id} so vale em arquivo novo.")
        if e["hard_negative"] or e.get("ambiguo"):
            erros.append(f"{loc}: positiva com hard_negative/ambiguo.")
        for outra in e.get("outras_normas", []):
            if outra not in NORMAS_POR_ID:
                erros.append(f"{loc}: outras_normas fora do catalogo: {outra!r}")
        return
    if e["sub_regra"] is not None:
        erros.append(f"{loc}: viola=false mas sub_regra={e['sub_regra']!r}.")
    if e.get("ambiguo"):
        motivo = e.get("motivo_exclusao")
        validos = rot.MOTIVOS_FORA_CATALOGO | {rot.MOTIVO_CONTINUACAO, rot.MOTIVO_CONFLITO}
        if motivo not in validos:
            erros.append(f"{loc}: motivo_exclusao invalido: {motivo!r}")
        if e.get("fora_catalogo") is not (motivo in rot.MOTIVOS_FORA_CATALOGO):
            erros.append(f"{loc}: fora_catalogo incoerente com o motivo.")
        if e["hard_negative"] or e["regra"] is not None:
            erros.append(f"{loc}: linha excluida da matriz com regra/hard_negative.")
        if e.get("fora_catalogo") and not e.get("achados_fora"):
            erros.append(f"{loc}: fora_catalogo sem achados_fora.")
    elif e["hard_negative"]:
        if e["regra"] not in FAMILIAS:
            erros.append(f"{loc}: hard_negative exige regra valida.")
    elif e["regra"] is not None:
        erros.append(f"{loc}: negativo comum deve ter regra=null.")


def validar_arquivo(pr_id: str, arq: dict, erros: list[str]) -> bool:
    loc0 = f"{pr_id}:{arq.get('filename')}"
    for campo in ("filename", "status", "patch", "added_lines"):
        if campo not in arq:
            erros.append(f"{loc0}: campo ausente: {campo}")
            return False
    if arq["status"] not in ("added", "modified"):
        erros.append(f"{loc0}: status invalido: {arq['status']!r}")
        return False
    if (arq["status"] == "modified") != ("source_after" in arq):
        erros.append(f"{loc0}: source_after so em arquivo modified.")
        return False
    if not mt.caminho_candidato(arq["filename"]):
        erros.append(f"{loc0}: caminho nao e candidato (teste, doc, gerado ou nao .py).")
    if not arq["added_lines"]:
        erros.append(f"{loc0}: sem linhas adicionadas.")
        return False
    for i, e in enumerate(arq["added_lines"]):
        if e.get("line", "").startswith("+"):
            erros.append(f"{loc0}[{i}]: 'line' com prefixo '+' do diff.")
        _validar_linha(f"{loc0}[{i}]", e, arq["status"], erros)
    n_antes = len(erros)
    mapa = _mapa_linhas(pr_id, arq, erros)
    if mapa is None or len(erros) > n_antes:
        return False
    fonte = _fonte(arq)
    try:
        ast.parse("\n".join(fonte))
    except SyntaxError as exc:
        erros.append(f"{loc0}: arquivo nao e Python valido: {exc}")
        return False
    # Oraculo: o rotulo gravado e o que o verificador produz.
    esperado = rot.entradas_added_lines(fonte, mapa, arq["status"])
    for i, (g, e) in enumerate(zip(arq["added_lines"], esperado)):
        if g != e:
            erros.append(
                f"{loc0}[{i}]: rotulo difere do verificador: gravado {g!r}, "
                f"esperado {e!r}"
            )
    return True


def validar_pr(pr: dict, erros: list[str]) -> None:
    pr_id = pr.get("pr_id", "<sem pr_id>")
    for campo in CAMPOS_PR:
        if campo not in pr:
            erros.append(f"{pr_id}: campo ausente: {campo}")
            return
    if not _PR_ID.match(pr["pr_id"]):
        erros.append(f"{pr_id}: pr_id fora do formato RT-NNN.")
    if not _COMMIT.match(pr["commit"]):
        erros.append(f"{pr_id}: commit nao e um hash de 40 hex.")
    if pr["licenca"] not in mt.LICENCAS_ACEITAS:
        erros.append(f"{pr_id}: licenca nao aceita: {pr['licenca']!r}")
    if pr["url_commit"] != f"https://github.com/{pr['repo']}/commit/{pr['commit']}":
        erros.append(f"{pr_id}: url_commit incoerente com repo/commit.")
    if pr["estrato"] not in ESTRATOS:
        erros.append(f"{pr_id}: estrato invalido: {pr['estrato']!r}")
    arquivos = pr["files"]
    if not (ARQUIVOS_POR_PR[0] <= len(arquivos) <= ARQUIVOS_POR_PR[1]):
        erros.append(f"{pr_id}: {len(arquivos)} arquivos, fora de {ARQUIVOS_POR_PR}.")
    nomes = [a.get("filename") for a in arquivos]
    if len(set(nomes)) != len(nomes):
        erros.append(f"{pr_id}: filename repetido no PR.")
    ok = all([validar_arquivo(pr_id, a, erros) for a in arquivos])
    total = sum(len(a.get("added_lines", [])) for a in arquivos)
    if not (mt.LINHAS_ADICIONADAS[0] <= total <= mt.LINHAS_ADICIONADAS[1]):
        erros.append(f"{pr_id}: {total} linhas adicionadas, fora de {mt.LINHAS_ADICIONADAS}.")
    if not ok:
        return
    _, matriz, pos = mt.resumo_pr(pr)
    if matriz < mt.MIN_LINHAS_NA_MATRIZ:
        erros.append(f"{pr_id}: {matriz} linhas na matriz, minimo {mt.MIN_LINHAS_NA_MATRIZ}.")
    esperado = "com_positiva" if sum(pos.values()) else "limpo"
    if pr["estrato"] != esperado:
        erros.append(f"{pr_id}: estrato {pr['estrato']!r}, as linhas indicam {esperado!r}.")


def validar_contra_selecao(
    data: list[dict], selecao: dict, dir_teste: Path, erros: list[str]
) -> None:
    if selecao.get("preregistro_sha256") != mt.sha256(mt.PREREGISTRO):
        erros.append("pre-registro alterado depois da selecao (SHA-256 difere).")
    if selecao.get("ruff") != rot.RUFF_VERSION:
        erros.append(f"selecao feita com Ruff {selecao.get('ruff')}, esperado {rot.RUFF_VERSION}.")
    sel = {p["pr_id"]: p for p in selecao["prs"]}
    if set(sel) != {p["pr_id"] for p in data}:
        erros.append("pr_id do dataset difere do de selecao.json.")
        return
    licencas = (dir_teste / "LICENCAS.md").read_text(encoding="utf-8")
    for pr in data:
        s = sel[pr["pr_id"]]
        for campo in ("repo", "commit", "licenca", "data_commit", "description"):
            if pr[campo] != s[campo]:
                erros.append(f"{pr['pr_id']}: {campo} difere de selecao.json.")
        if pr["commit"] not in licencas or pr["repo"] not in licencas:
            erros.append(f"{pr['pr_id']}: ausente de LICENCAS.md.")
        for arq in pr["files"]:
            base = dir_teste / "fontes" / pr["pr_id"]
            depois = base / "depois" / arq["filename"]
            if not depois.exists():
                erros.append(f"{pr['pr_id']}:{arq['filename']}: fonte 'depois' ausente.")
                continue
            if mt.texto_para_linhas(depois.read_bytes().decode("utf-8")) != _fonte(arq):
                erros.append(f"{pr['pr_id']}:{arq['filename']}: fonte difere do dataset.")
            if arq["status"] == "modified" and not (base / "antes" / arq["filename"]).exists():
                erros.append(f"{pr['pr_id']}:{arq['filename']}: fonte 'antes' ausente.")
    for repo, lic in selecao["licencas"].items():
        if lic["spdx"] not in mt.LICENCAS_ACEITAS:
            erros.append(f"{repo}: licenca {lic['spdx']!r} nao aceita.")


def validar_dataset(
    data: list, selecao: dict | None = None, dir_teste: Path | None = None
) -> list[str]:
    erros: list[str] = []
    if not isinstance(data, list):
        return ["raiz do JSON deve ser uma lista de PRs."]
    if not (N_PRS[0] <= len(data) <= N_PRS[1]):
        erros.append(f"{len(data)} PRs, fora de {N_PRS}.")
    ids = Counter(p.get("pr_id") for p in data)
    erros += [f"pr_id duplicado: {i}" for i, n in ids.items() if n > 1]
    for pr in data:
        validar_pr(pr, erros)
    if selecao is not None and dir_teste is not None:
        validar_contra_selecao(data, selecao, dir_teste, erros)
    return erros


def main() -> int:
    bruto = DATASET.read_bytes()
    if bruto.startswith(b"\xef\xbb\xbf"):
        print("FALHA: BOM UTF-8 no arquivo.")
        return 1
    try:
        data = json.loads(bruto.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        print(f"FALHA CRITICA: JSON invalido ou nao-UTF-8: {exc}")
        return 1
    selecao = json.loads((mt.DIR_TESTE / "selecao.json").read_text(encoding="utf-8"))
    erros = validar_dataset(data, selecao, mt.DIR_TESTE)
    if erros:
        print(f"FALHAS ({len(erros)}):")
        for e in erros[:200]:
            print(f"  - {e}")
        return 1
    c = mt.contagens(data)["totais"]
    print("Todas as verificacoes passaram.")
    print(f"PRs {c['prs']}, arquivos {c['arquivos']}, linhas {c['linhas']}, "
          f"positivas {c['positivas']}, negativas {c['negativas']}, "
          f"fora da matriz {c.get('fora_da_matriz', 0)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
