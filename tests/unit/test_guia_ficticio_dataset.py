"""Testes do gerador e do dataset congelado do guia ficticio (ACME-Py)."""
from __future__ import annotations

import hashlib
import json
import re
from collections import Counter
from pathlib import Path

import pytest

from evaluation import run_evaluation
from evaluation.bracos import chunks_da_pep8
from evaluation.dataset.patch import linhas_adicionadas, parse_patch
from evaluation.guia_ficticio import gerar_dataset as gd
from evaluation.guia_ficticio.catalogo import GUIA, REGRAS, REGRAS_POR_ID, regras_do_chunk
from evaluation.guia_ficticio.verificadores import rotular_arquivo
from rag_reviewer.diff_parser import FileDiff
from rag_reviewer.llm_client import LLMClient
from rag_reviewer.retriever import RetrievedContext

_PROMPTS = Path(run_evaluation.__file__).parents[1] / "rag_reviewer" / "prompts"


@pytest.fixture(scope="module")
def dataset() -> list[dict]:
    return json.loads(gd.DATASET.read_text(encoding="utf-8"))


def _fonte(arquivo: dict) -> str:
    if arquivo["status"] == "modified":
        return arquivo["source_after"]
    return "\n".join(a["line"] for a in arquivo["added_lines"])


def test_dataset_congelado_e_igual_ao_regenerado():
    assert gd.ler_congelado() == gd.serializar(gd.gerar())


def test_hash_registrado_confere():
    sha = hashlib.sha256(gd.ler_congelado()).hexdigest()
    assert gd.HASH_ARQUIVO.read_text(encoding="utf-8").split()[0] == sha
    prereg = (Path(gd.__file__).parents[2] / "docs" / "PREREGISTRO-GUIA-FICTICIO.md")
    texto = prereg.read_text(encoding="utf-8")
    if "(a registrar)" not in texto:  # depois do congelamento
        assert sha in texto


def test_carrega_pelo_carregador_da_avaliacao():
    dados = run_evaluation._load_dataset(gd.DATASET)
    assert len(dados) == len(json.loads(gd.DATASET.read_text(encoding="utf-8")))


def test_schema(dataset):
    ids = [pr["pr_id"] for pr in dataset]
    assert len(ids) == len(set(ids))
    for pr in dataset:
        assert re.fullmatch(r"PR-\d{3}", pr["pr_id"])
        assert pr["description"]
        assert 1 <= len(pr["files"]) <= 3
        nomes = [f["filename"] for f in pr["files"]]
        assert len(nomes) == len(set(nomes))
        for f in pr["files"]:
            assert f["filename"].endswith(".py")
            assert f["status"] in ("added", "modified")
            assert ("source_after" in f) == (f["status"] == "modified")
            assert 8 <= len(f["added_lines"]) <= 60
            for a in f["added_lines"]:
                assert set(a) == {"line", "viola", "regra", "sub_regra", "hard_negative"}
                if a["viola"]:
                    assert a["sub_regra"] in REGRAS_POR_ID
                    assert a["regra"] == REGRAS_POR_ID[a["sub_regra"]].familia
                    assert a["hard_negative"] is False
                else:
                    assert a["sub_regra"] is None
                    if a["hard_negative"]:
                        assert a["regra"] in {r.familia for r in REGRAS}
                    else:
                        assert a["regra"] is None


def test_patch_consistente_com_added_lines_e_source_after(dataset):
    for pr in dataset:
        for f in pr["files"]:
            parse_patch(f["patch"])
            assert [t for _, t in linhas_adicionadas(f["patch"])] == [
                a["line"] for a in f["added_lines"]
            ]
            if f["status"] == "added":
                n = len(f["added_lines"])
                assert f["patch"].startswith("@@ -0,0 +1,%d @@\n" % n)
            else:
                linhas = f["source_after"].split("\n")
                for n, texto in linhas_adicionadas(f["patch"]):
                    assert linhas[n - 1] == texto


def test_ha_edicoes_com_remocao_em_arquivo_modificado(dataset):
    com_remocao = [
        f for pr in dataset for f in pr["files"]
        if f["status"] == "modified"
        and any(ln.startswith("-") for ln in f["patch"].split("\n"))
    ]
    assert len(com_remocao) >= 2


def test_gabarito_e_o_dos_verificadores(dataset):
    """Cada rotulo do dataset e o que `rotular_arquivo` devolve para a linha."""
    for pr in dataset:
        for f in pr["files"]:
            fonte = _fonte(f)
            rotulos = rotular_arquivo(fonte)
            if f["status"] == "added":
                por_linha = {i: a for i, a in enumerate(f["added_lines"], 1)}
            else:
                por_linha = {n: a for (n, _), a in zip(linhas_adicionadas(f["patch"]), f["added_lines"])}
            for n, a in por_linha.items():
                assert rotulos[n - 1] == a["sub_regra"], (pr["pr_id"], f["filename"], n)
            # nada viola fora das linhas adicionadas
            violadoras = {i for i, r in enumerate(rotulos, 1) if r}
            assert violadoras <= set(por_linha)


def test_arquivo_novo_e_python_valido(dataset):
    import ast

    for pr in dataset:
        for f in pr["files"]:
            ast.parse(_fonte(f))


def test_cobertura_minima_por_regra(dataset):
    pos = Counter(
        a["sub_regra"] for pr in dataset for f in pr["files"] for a in f["added_lines"] if a["viola"]
    )
    hn = gd.contagens_hn_por_regra()
    for r in REGRAS:
        assert pos[r.id] >= 4, r.id
        assert hn[r.id] >= 2, r.id


def test_hn_do_dataset_bate_com_os_marcadores(dataset):
    por_familia = Counter(
        a["regra"] for pr in dataset for f in pr["files"] for a in f["added_lines"] if a["hard_negative"]
    )
    esperado = Counter()
    for regra, n in gd.contagens_hn_por_regra().items():
        esperado[REGRAS_POR_ID[regra].familia] += n
    assert por_familia == esperado


def test_ha_prs_limpos_e_mistura_de_arquivos(dataset):
    limpos = [
        pr for pr in dataset
        if not any(a["viola"] for f in pr["files"] for a in f["added_lines"])
    ]
    assert len(limpos) >= 3
    status = Counter(f["status"] for pr in dataset for f in pr["files"])
    assert status["added"] > 5 and status["modified"] > 5
    assert 18 <= len(dataset) <= 22


def test_nenhum_texto_e_positivo_e_negativo_no_mesmo_arquivo(dataset):
    for pr in dataset:
        for f in pr["files"]:
            vistos: dict[str, set[bool]] = {}
            for a in f["added_lines"]:
                vistos.setdefault(" ".join(a["line"].split()), set()).add(a["viola"])
            assert all(len(v) == 1 for v in vistos.values()), (pr["pr_id"], f["filename"])


def test_um_pr_violador_mistura_regras(dataset):
    for pr in dataset:
        regras = {a["sub_regra"] for f in pr["files"] for a in f["added_lines"] if a["viola"]}
        assert len(regras) == 0 or len(regras) >= 3, pr["pr_id"]


# -- o gerador falha quando o pretendido diverge dos verificadores -----------------------


def _montado(depois: list[str], pretendido: dict[int, tuple[str, str]]) -> gd.ArquivoMontado:
    patch = "@@ -0,0 +1,%d @@\n" % len(depois) + "\n".join("+" + t for t in depois)
    return gd.ArquivoMontado(
        filename="x.py", status="added", patch=patch,
        source_after="\n".join(depois), depois=depois, pretendido=pretendido,
    )


_BASE = [
    "#:: acme-py :: teste", "'''Modulo.'''", "", "", "class CestaKit:", "    '''Cesta.'''",
    "", "", "def fz_total(valores):", "    '''Total.'''", "    return sum(valores)", "",
]


def test_conferir_aceita_arquivo_limpo():
    registros = gd.conferir_arquivo(_montado(list(_BASE), {}))
    assert not any(r["viola"] for r in registros)


def test_conferir_falha_se_violacao_nao_foi_pretendida():
    depois = list(_BASE)
    depois[4] = "class Cesta:"
    with pytest.raises(AssertionError, match="divergem"):
        gd.conferir_arquivo(_montado(depois, {}))


def test_conferir_falha_se_pretendido_nao_viola():
    with pytest.raises(AssertionError, match="divergem"):
        gd.conferir_arquivo(_montado(list(_BASE), {5: ("V", "sufixo_classe")}))


def test_conferir_falha_se_regra_pretendida_e_outra():
    depois = list(_BASE)
    depois[4] = "class Cesta:"
    with pytest.raises(AssertionError, match="divergem"):
        gd.conferir_arquivo(_montado(depois, {5: ("V", "prefixo_funcao")}))


def test_conferir_falha_com_python_invalido():
    depois = list(_BASE) + ["def ("]
    with pytest.raises(AssertionError, match="invalido"):
        gd.conferir_arquivo(_montado(depois, {}))


def test_conferir_falha_com_texto_positivo_e_negativo():
    depois = [
        "#:: acme-py :: teste", "'''Modulo.'''", "",
        "class Cesta:", "    '''A.'''", "",
        "def fz_a():", "    '''B.'''", "    x = 1", "    y = 1",
        "    class Cesta:", "        '''C.'''",
    ]
    # duas linhas "class Cesta:" violam, mas uma delas e dada como negativa
    with pytest.raises(AssertionError):
        gd.conferir_arquivo(_montado(depois, {4: ("V", "sufixo_classe")}))


def test_geracao_e_deterministica():
    assert gd.serializar(gd.gerar()) == gd.serializar(gd.gerar())


# -- guia, chunks e prompts ------------------------------------------------------------------


def test_oraculo_cobre_toda_regra_positiva_do_dataset(dataset):
    chunks = chunks_da_pep8(GUIA)
    rotuladas = {
        a["sub_regra"] for pr in dataset for f in pr["files"] for a in f["added_lines"] if a["viola"]
    }
    presentes = set().union(*(regras_do_chunk(c["text"]) for c in chunks))
    assert rotuladas <= presentes
    assert presentes == {r.id for r in REGRAS}


def test_guia_cabe_em_poucos_tokens():
    palavras = len(GUIA.read_text(encoding="utf-8").split())
    assert palavras < 2500  # cerca de 4 mil tokens: bem menos que a PEP 8


def test_prompts_ficticios_existem_e_citam_o_guia():
    sistema = (_PROMPTS / "system_prompt_ficticio.txt").read_text(encoding="utf-8")
    modelo = (_PROMPTS / "review_template_ficticio.txt").read_text(encoding="utf-8")
    for texto in (sistema, modelo):
        assert "ACME-Py" in texto
        assert "PEP" not in texto
    assert "{retrieved_chunks}" in modelo and "{filename}" in modelo and "{added_lines}" in modelo


def test_prompts_ficticios_tem_a_mesma_estrutura_dos_neutros():
    def forma(texto: str) -> list[str]:
        return [ln for ln in texto.split("\n") if ln.startswith(("##", "{", "REGRAS"))]

    for nome in ("system_prompt", "review_template"):
        neutro = (_PROMPTS / f"{nome}_neutro.txt").read_text(encoding="utf-8")
        fict = (_PROMPTS / f"{nome}_ficticio.txt").read_text(encoding="utf-8")
        assert forma(neutro) == forma(fict)
        assert len(neutro.split("\n")) - len(fict.split("\n")) in range(-3, 4)
    # as oito regras estritas permanecem
    sistema = (_PROMPTS / "system_prompt_ficticio.txt").read_text(encoding="utf-8")
    assert len(re.findall(r"^\d\. ", sistema, re.MULTILINE)) == 8


def test_prompt_ficticio_so_traz_secao_quando_ha_contexto():
    client = LLMClient(prompt_set="ficticio", call_log_path=None)
    diff = FileDiff(
        filename="a.py", patch="", status="modified", additions=1, deletions=0,
        added_lines=["x = 1"],
    )
    sem = client._build_user_message(RetrievedContext(file_diff=diff, chunks=[], query_text=""))
    com = client._build_user_message(
        RetrievedContext(
            file_diff=diff,
            chunks=[{"source": "guia-acme-py.md", "section": "ACME-01", "text": "TRECHO"}],
            query_text="",
        )
    )
    assert "Trechos do guia" not in sem
    assert "Trechos do guia de estilo fornecidos como referência" in com and "TRECHO" in com
    assert "ACME-Py" in sem
