# Patch proposto: rodar os quatro braços com o guia fictício

Não aplicado. `evaluation/run_evaluation.py` e `rag_reviewer/llm_client.py`
estão em edição por outra sessão; os trechos abaixo foram escritos contra o
`run_evaluation.py` do working tree de 2026-11-05 (âncoras por texto, não por
número de linha). `rag_reviewer/llm_client.py` **não precisa de mudança**:
`_TITULOS_BLOCO` já tem a chave `ficticio` e o construtor carrega
`system_prompt_ficticio.txt` e `review_template_ficticio.txt`, que existem.

## O que o código atual assume da PEP 8

| Onde | Suposição | Efeito com o guia fictício |
|---|---|---|
| `evaluation/bracos.py`, `contexto_do_braco` (braço `oraculo`) | `normas_do_chunk` usa as âncoras da PEP 8 (`NORMAS`) | Nenhum chunk do guia casa; o oráculo entrega contexto vazio e vira o braço `nenhum`, sem aviso |
| `run_evaluation.py`, `run_evaluation()` | `chunks_da_pep8()` sem argumento lê `docs/style_guides/pep-0008.md` | `pep8-inteira` e `oraculo` entregariam a PEP 8 |
| `run_evaluation.py`, `--prompts` | `choices=("producao", "neutro")` | `--prompts ficticio` é recusado |
| `run_evaluation.py`, `_config_fingerprint` | só `"|neutro"` troca a lista de prompts do fingerprint | o checkpoint de `ficticio` hashearia os prompts de produção e não notaria mudança nos prompts fictícios |
| `evaluation/metrics.py`, `cites_norm_of` | `_NORM_PATTERN_POR_REGRA = FAMILIAS` (só `pep8-*`) | `cites_correct_norm` seria sempre falso para as famílias `acme-*`; precisão da referência normativa = 0 |
| `rag` | `VectorStore()` usa `QDRANT_COLLECTION` (padrão `pep8_chunks`) | sem indexar o guia numa coleção própria, o braço `rag` recuperaria a PEP 8 |

Sem o patch, **três dos quatro braços rodariam com o corpus errado ou com
contexto silenciosamente vazio**. O que não precisa mudar: `--dataset` (já
existe), `_build_gold_lines` (usa `regra` e `sub_regra` como vêm),
`per_rule`/`per_sub_rule_recall` (agrupam por campo, sem lista fixa de nomes),
`scripts/comparar_bracos.py` (lê só `per_pr_detail`) e `_ROTULO_REGRA` (usa
`.get(regra, regra)`, então as famílias `acme-*` saem com o próprio id).

## 1. `evaluation/bracos.py`

O catálogo que liga chunk a norma passa a ser argumento.

```diff
 from __future__ import annotations

+from collections.abc import Callable
 from pathlib import Path

 from evaluation.dataset.norms import normas_do_chunk
@@
 def contexto_do_braco(
     braco: str,
     file_diff: FileDiff,
     normas_rotuladas: set[str],
     todos_os_chunks: list[dict],
+    ids_do_chunk: Callable[[str], set[str]] = normas_do_chunk,
 ) -> RetrievedContext | None:
@@
     elif braco == "oraculo":
         chunks = [
-            c for c in todos_os_chunks if normas_do_chunk(c["text"]) & normas_rotuladas
+            c for c in todos_os_chunks if ids_do_chunk(c["text"]) & normas_rotuladas
         ]
```

`chunks_da_pep8(caminho)` já aceita o caminho do corpus; não muda. O padrão
`normas_do_chunk` preserva o comportamento atual.

## 2. `evaluation/run_evaluation.py`

Importações (junto das de `evaluation.bracos`):

```diff
 from evaluation.bracos import BRACOS, chunks_da_pep8, contexto_do_braco  # noqa: E402
+from evaluation.dataset.norms import normas_do_chunk  # noqa: E402
+from evaluation.guia_ficticio.catalogo import regras_do_chunk  # noqa: E402
```

Catálogos e prompts (perto de `_PROMPT_FILES_NEUTRO`):

```diff
 _PROMPT_FILES_NEUTRO = (
     _PROJECT_ROOT / "rag_reviewer" / "prompts" / "system_prompt_neutro.txt",
     _PROJECT_ROOT / "rag_reviewer" / "prompts" / "review_template_neutro.txt",
 )
+_PROMPT_FILES_FICTICIO = (
+    _PROJECT_ROOT / "rag_reviewer" / "prompts" / "system_prompt_ficticio.txt",
+    _PROJECT_ROOT / "rag_reviewer" / "prompts" / "review_template_ficticio.txt",
+)
+
+# Catalogo que liga um chunk do corpus as normas que ele enuncia (braco oraculo).
+_CATALOGOS = {"pep8": normas_do_chunk, "ficticio": regras_do_chunk}
```

Fingerprint do checkpoint (inclui o corpus quando há):

```diff
 def _config_fingerprint(
-    dataset_path: Path, sem_recuperacao: bool = False, variante: str = ""
+    dataset_path: Path,
+    sem_recuperacao: bool = False,
+    variante: str = "",
+    corpus: Path | None = None,
 ) -> str:
@@
-    if "|neutro" in variante:
+    if "|ficticio" in variante:
+        prompts = _PROMPT_FILES_FICTICIO
+    elif "|neutro" in variante:
         prompts = _PROMPT_FILES_NEUTRO
     else:
         prompts = _PROMPT_FILES_SEM_RAG if sem_recuperacao else _PROMPT_FILES
-    for path in (dataset_path, *prompts):
+    extras = (corpus,) if corpus else ()
+    for path in (dataset_path, *prompts, *extras):
         digest.update(path.read_bytes())
```

`_load_checkpoint` e `_save_checkpoint` chamam `_config_fingerprint(dataset_path,
sem_recuperacao, variante)`; passar `corpus` adiante nas duas, ou, mais curto,
codificar o caminho em `variante` (`variante = f"{braco}|{prompt_set}|{corpus}"`)
e ler o arquivo só em `_config_fingerprint`. O importante é que o conteúdo do
guia entre no hash.

`run_evaluation()`:

```diff
 def run_evaluation(
     dataset_path: Path,
     repeticoes: int,
     sem_recuperacao: bool = False,
     reasoning_effort: str | None = None,
     log_chamadas: Path | None = None,
     braco: str = "rag",
     prompt_set: str | None = None,
+    corpus: Path | None = None,
+    catalogo: str = "pep8",
 ) -> tuple[AggregatedEvaluation, str, list[list[dict]]]:
@@
-    chunks_pep8 = chunks_da_pep8() if braco in ("pep8-inteira", "oraculo") else []
+    if catalogo not in _CATALOGOS:
+        raise ValueError(f"catalogo invalido: {catalogo!r} (use um de {tuple(_CATALOGOS)})")
+    if braco in ("pep8-inteira", "oraculo"):
+        chunks_pep8 = chunks_da_pep8(corpus) if corpus else chunks_da_pep8()
+    else:
+        chunks_pep8 = []
@@
                     contexto_do_braco(
                         braco,
                         fd,
                         {a["sub_regra"] for a in f["added_lines"] if a["viola"]},
                         chunks_pep8,
+                        _CATALOGOS[catalogo],
                     )
```

CLI:

```diff
     parser.add_argument(
         "--prompts",
-        choices=("producao", "neutro"),
+        choices=("producao", "neutro", "ficticio"),
         default="producao",
         help=(
             "neutro: mesmo prompt para todos os bracos, sem a regra de ignorar "
-            "o que não está no contexto (isola o efeito do contexto)."
+            "o que não está no contexto (isola o efeito do contexto). "
+            "ficticio: o mesmo texto, citando o Guia de Estilo ACME-Py."
         ),
     )
+    parser.add_argument(
+        "--corpus",
+        type=Path,
+        default=None,
+        help="Markdown do corpus dos bracos pep8-inteira e oraculo (padrao: PEP 8).",
+    )
+    parser.add_argument(
+        "--catalogo",
+        choices=("pep8", "ficticio"),
+        default="pep8",
+        help="Catalogo que liga cada chunk as normas que ele enuncia (braco oraculo).",
+    )
```

`main()`: passar `args.corpus, args.catalogo` ao final da chamada de
`run_evaluation(...)` e acrescentar `"corpus": str(args.corpus) if args.corpus
else None, "catalogo": args.catalogo` ao dicionário de configuração gravado em
`_save_results`.

## 3. `evaluation/metrics.py`

```diff
 from evaluation.dataset.norms import FAMILIAS
+from evaluation.guia_ficticio.catalogo import FAMILIAS as FAMILIAS_ACME
@@
-_NORM_PATTERN_POR_REGRA = FAMILIAS
+_NORM_PATTERN_POR_REGRA = {**FAMILIAS, **FAMILIAS_ACME}
```

As chaves são disjuntas (`pep8-*` e `acme-*`), então a união não muda nenhum
resultado da PEP 8.

## 4. Teste a acrescentar em `tests/unit/test_bracos.py`

```python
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
```

## 5. Indexar o guia numa coleção própria (braço `rag`)

O diretório `evaluation/guia_ficticio/` tem um único `.md` (o guia); o
indexador lê só `.md` e `.txt`, recursivamente.

```bash
python -m indexer.index_pipeline --docs-dir evaluation/guia_ficticio --collection acme_chunks --recreate
```

Para rodar o braço `rag`, apontar o recuperador para essa coleção e usar os
mesmos parâmetros do `rag` de `PREREGISTRO-COMPARACAO.md`:

```powershell
$env:QDRANT_COLLECTION = "acme_chunks"
$env:TOP_K_CHUNKS = "8"
```

Atenção ao `SCORE_THRESHOLD` (padrão 0,55): foi calibrado para a PEP 8 em
inglês, e o guia está em português. Antes de gastar cota, conferir sem LLM
quantos arquivos do dataset ficam com contexto vazio (o
`_retrieve_context` já avisa "Nenhum chunk normativo acima do threshold"). Se
o limiar zerar o contexto de muitos arquivos, a decisão (mudar o limiar,
igual para o guia e a PEP 8, ou manter e reportar) é do autor e deve ser
registrada no pré-registro antes da primeira chamada.

## 6. Comandos dos quatro braços (depois do patch)

```bash
python -m evaluation.run_evaluation --dataset evaluation/guia_ficticio/dataset.json --braco nenhum --prompts ficticio --output evaluation/guia_ficticio/results_nenhum.json --log-chamadas evaluation/guia_ficticio/llm_calls_nenhum.jsonl
```

```bash
python -m evaluation.run_evaluation --dataset evaluation/guia_ficticio/dataset.json --braco pep8-inteira --corpus evaluation/guia_ficticio/guia-acme-py.md --prompts ficticio --output evaluation/guia_ficticio/results_guia_inteiro.json --log-chamadas evaluation/guia_ficticio/llm_calls_guia_inteiro.jsonl
```

```bash
python -m evaluation.run_evaluation --dataset evaluation/guia_ficticio/dataset.json --braco oraculo --corpus evaluation/guia_ficticio/guia-acme-py.md --catalogo ficticio --prompts ficticio --output evaluation/guia_ficticio/results_oraculo.json --log-chamadas evaluation/guia_ficticio/llm_calls_oraculo.jsonl
```

```bash
python -m evaluation.run_evaluation --dataset evaluation/guia_ficticio/dataset.json --braco rag --prompts ficticio --output evaluation/guia_ficticio/results_rag.json --log-chamadas evaluation/guia_ficticio/llm_calls_rag.jsonl
```

Comparação pareada (o primeiro arquivo é o minuendo de cada diferença, então
com o `rag` primeiro saem `rag - nenhum` (H1), `rag - guia-inteiro` e
`rag - oraculo`, os dois últimos com o sinal oposto ao de H3 e H2 do
pré-registro):

```bash
python -m scripts.comparar_bracos evaluation/guia_ficticio/results_rag.json evaluation/guia_ficticio/results_nenhum.json evaluation/guia_ficticio/results_guia_inteiro.json evaluation/guia_ficticio/results_oraculo.json --rotulos RAG nenhum guia-inteiro oraculo
```

Custo: o `guia-inteiro` envia cerca de 3 mil tokens de contexto por arquivo
(29 arquivos), muito menos que os 10 mil da PEP 8 inteira.
