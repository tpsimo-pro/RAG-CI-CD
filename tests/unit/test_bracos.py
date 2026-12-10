"""Testes dos bracos da comparacao justa (evaluation/bracos.py)."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from evaluation import run_evaluation
from evaluation.bracos import BRACOS, chunks_da_pep8, contexto_do_braco
from evaluation.dataset.norms import normas_do_chunk
from rag_reviewer.diff_parser import FileDiff
from rag_reviewer.llm_client import LLMClient

_DATASET = Path(run_evaluation.__file__).parent / "dataset" / "pilot_dataset.json"


def _diff() -> FileDiff:
    return FileDiff(
        filename="a.py", patch="", status="modified", additions=1, deletions=0,
        added_lines=["x == None"],
    )


@pytest.fixture(scope="module")
def chunks() -> list[dict]:
    return chunks_da_pep8()


def test_pep8_tem_chunks_com_chaves_esperadas(chunks):
    assert len(chunks) > 20
    assert set(chunks[0]) >= {"text", "source", "section", "score"}


def test_braco_nenhum_nao_traz_chunks(chunks):
    ctx = contexto_do_braco("nenhum", _diff(), {"nulo"}, chunks)
    assert ctx.chunks == []


def test_braco_pep8_inteira_traz_todos(chunks):
    ctx = contexto_do_braco("pep8-inteira", _diff(), set(), chunks)
    assert len(ctx.chunks) == len(chunks)


def test_braco_oraculo_so_traz_chunks_das_normas_rotuladas(chunks):
    ctx = contexto_do_braco("oraculo", _diff(), {"nulo"}, chunks)
    assert 0 < len(ctx.chunks) < len(chunks)
    assert all("nulo" in normas_do_chunk(c["text"]) for c in ctx.chunks)


def test_braco_oraculo_sem_normas_rotuladas_e_vazio(chunks):
    assert contexto_do_braco("oraculo", _diff(), set(), chunks).chunks == []


def test_braco_rag_nao_passa_por_aqui(chunks):
    with pytest.raises(ValueError):
        contexto_do_braco("rag", _diff(), set(), chunks)


def test_oraculo_cobre_toda_norma_positiva_do_dataset(chunks):
    """Se alguma norma rotulada nao estiver em nenhum chunk, o oraculo mente."""
    dataset = json.loads(_DATASET.read_text(encoding="utf-8"))
    rotuladas = {
        a["sub_regra"]
        for pr in dataset
        for f in pr["files"]
        for a in f["added_lines"]
        if a["viola"]
    }
    presentes = set().union(*(normas_do_chunk(c["text"]) for c in chunks))
    assert rotuladas <= presentes


def test_bracos_declarados():
    assert BRACOS == ("rag", "nenhum", "pep8-inteira", "oraculo")


def test_fingerprint_antigo_nao_muda_e_variante_separa(tmp_path):
    ds = tmp_path / "d.json"
    ds.write_text("[]", encoding="utf-8")
    base = run_evaluation._config_fingerprint(ds)
    assert run_evaluation._config_fingerprint(ds, False, "") == base
    assert run_evaluation._config_fingerprint(ds, False, "oraculo|neutro") != base
    assert (
        run_evaluation._config_fingerprint(ds, False, "oraculo|neutro")
        != run_evaluation._config_fingerprint(ds, False, "nenhum|neutro")
    )


def test_prompt_neutro_so_traz_secao_quando_ha_contexto():
    client = LLMClient(prompt_set="neutro", call_log_path=None)
    from rag_reviewer.retriever import RetrievedContext

    sem = client._build_user_message(
        RetrievedContext(file_diff=_diff(), chunks=[], query_text="")
    )
    com = client._build_user_message(
        RetrievedContext(
            file_diff=_diff(),
            chunks=[{"source": "pep-0008.md", "section": "S", "text": "TRECHO"}],
            query_text="",
        )
    )
    assert "Trechos da PEP 8" not in sem
    assert "Trechos da PEP 8 fornecidos como referência" in com and "TRECHO" in com
    # fora o bloco de trechos, o texto e identico nos dois casos
    bloco = (
        "\n## Trechos da PEP 8 fornecidos como referência\n"
        "[Fonte: pep-0008.md | Seção: S]\nTRECHO\n"
    )
    assert com.replace(bloco, "") == sem


def test_oraculo_do_guia_ficticio_escolhe_so_o_chunk_da_regra():
    from evaluation.guia_ficticio.catalogo import GUIA, regras_do_chunk

    chunks = chunks_da_pep8(GUIA)
    ctx = contexto_do_braco(
        "oraculo", _diff(), {"proibido_sleep"}, chunks, regras_do_chunk
    )
    assert len(ctx.chunks) == 1
    assert regras_do_chunk(ctx.chunks[0]["text"]) == {"proibido_sleep"}
    # sem o catalogo certo o oraculo fica vazio, sem erro
    vazio = contexto_do_braco("oraculo", _diff(), {"proibido_sleep"}, chunks)
    assert vazio.chunks == []


def test_fingerprint_inclui_o_conteudo_do_corpus(tmp_path):
    ds = tmp_path / "d.json"
    ds.write_text("[]", encoding="utf-8")
    c1 = tmp_path / "c.md"
    c1.write_text("a", encoding="utf-8")
    v = f"oraculo|ficticio|{c1}"
    h1 = run_evaluation._config_fingerprint(ds, False, v)
    c1.write_text("b", encoding="utf-8")
    assert run_evaluation._config_fingerprint(ds, False, v) != h1
