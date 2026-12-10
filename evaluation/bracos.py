"""
bracos.py - Bracos da comparacao justa (instrumentacao de avaliacao).

O sistema em producao nao usa este modulo. Cada braco decide so o CONTEXTO
normativo entregue ao LLM; o prompt e o modelo sao os mesmos (prompt neutro).

  rag            os chunks recuperados do Qdrant (producao)
  nenhum         nenhum chunk (o LLM usa o que ja conhece da norma)
  pep8-inteira   todos os chunks da PEP 8, sem busca
  oraculo        so os chunks que carregam o enunciado das normas rotuladas
                 como violadas no arquivo (limite superior da recuperacao;
                 arquivo sem violacao rotulada recebe contexto vazio)
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from evaluation.dataset.norms import normas_do_chunk
from indexer.chunker import RecursiveChunker
from indexer.document_loader import DocumentLoader
from rag_reviewer.diff_parser import FileDiff
from rag_reviewer.retriever import RetrievedContext

BRACOS = ("rag", "nenhum", "pep8-inteira", "oraculo")

_PEP8 = Path(__file__).resolve().parents[1] / "docs" / "style_guides" / "pep-0008.md"


def chunks_da_pep8(caminho: Path = _PEP8, chunk_size: int = 512) -> list[dict]:
    """Os mesmos chunks que o indexador grava no Qdrant, sem o banco."""
    docs = DocumentLoader().load(caminho)
    chunks = RecursiveChunker(chunk_size=chunk_size, chunk_overlap=0).split(docs)
    return [
        {"text": c.text, "source": Path(c.source).name, "section": c.section, "score": 1.0}
        for c in chunks
    ]


def contexto_do_braco(
    braco: str,
    file_diff: FileDiff,
    normas_rotuladas: set[str],
    todos_os_chunks: list[dict],
    ids_do_chunk: Callable[[str], set[str]] = normas_do_chunk,
) -> RetrievedContext | None:
    """
    Contexto de um arquivo para os bracos que nao usam o retriever.

    `rag` nao passa por aqui (usa o Retriever); chamar com ele e erro.
    """
    if braco == "nenhum":
        chunks: list[dict] = []
    elif braco == "pep8-inteira":
        chunks = list(todos_os_chunks)
    elif braco == "oraculo":
        chunks = [
            c for c in todos_os_chunks if ids_do_chunk(c["text"]) & normas_rotuladas
        ]
    else:
        raise ValueError(f"braco sem contexto proprio: {braco!r}")
    return RetrievedContext(file_diff=file_diff, chunks=chunks, query_text="")
