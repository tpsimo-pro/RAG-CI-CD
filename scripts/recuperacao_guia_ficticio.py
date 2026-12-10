"""Recuperacao sem LLM sobre o dataset do guia ficticio.

Para cada arquivo: quantos chunks o retriever de producao entrega e se o chunk
de cada regra violada esta entre eles. Nao chama o Groq; usa o Qdrant e o
embedder. Saida em JSON e resumo no terminal.

Uso: python -m scripts.recuperacao_guia_ficticio [--colecao acme_chunks]
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from evaluation.guia_ficticio.catalogo import regras_do_chunk
from evaluation.run_evaluation import _build_file_diff

RAIZ = Path(__file__).resolve().parent.parent
DATASET = RAIZ / "evaluation" / "guia_ficticio" / "dataset.json"


def main() -> None:
    from rag_reviewer.embedder import Embedder
    from rag_reviewer.retriever import Retriever
    from rag_reviewer.vector_store import VectorStore

    ap = argparse.ArgumentParser()
    ap.add_argument("--colecao", default="acme_chunks")
    ap.add_argument("--saida", type=Path, default=RAIZ / "evaluation" / "guia_ficticio" / "recuperacao.json")
    a = ap.parse_args()

    dataset = json.loads(DATASET.read_text(encoding="utf-8"))
    retriever = Retriever(embedder=Embedder(), store=VectorStore(collection_name=a.colecao))
    linhas, arquivos = [], []
    for pr in dataset:
        for f in pr["files"]:
            ctx = retriever.retrieve_for_file(_build_file_diff(f))
            chunks = ctx.chunks if ctx is not None else []
            presentes = set()
            for c in chunks:
                presentes |= regras_do_chunk(c["text"])
            arquivos.append({"pr_id": pr["pr_id"], "filename": f["filename"], "n_chunks": len(chunks)})
            for al in f["added_lines"]:
                if al["viola"]:
                    linhas.append(
                        {
                            "pr_id": pr["pr_id"],
                            "filename": f["filename"],
                            "sub_regra": al["sub_regra"],
                            "regra_no_contexto": al["sub_regra"] in presentes,
                        }
                    )
    vazios = sum(1 for x in arquivos if x["n_chunks"] == 0)
    com_viol = {(x["pr_id"], x["filename"]) for x in linhas}
    vazios_viol = sum(1 for x in arquivos if x["n_chunks"] == 0 and (x["pr_id"], x["filename"]) in com_viol)
    no_ctx = sum(1 for x in linhas if x["regra_no_contexto"])
    resumo = {
        "arquivos": len(arquivos),
        "arquivos_sem_contexto": vazios,
        "arquivos_com_violacao_sem_contexto": vazios_viol,
        "arquivos_com_violacao": len(com_viol),
        "linhas_positivas": len(linhas),
        "linhas_com_regra_no_contexto": no_ctx,
        "fracao_regra_no_contexto": round(no_ctx / len(linhas), 4) if linhas else None,
        "chunks_por_arquivo_medio": round(sum(x["n_chunks"] for x in arquivos) / len(arquivos), 2),
    }
    a.saida.write_text(json.dumps({"resumo": resumo, "arquivos": arquivos, "linhas": linhas}, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(resumo, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
