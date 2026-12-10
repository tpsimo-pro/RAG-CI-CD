# Mapa da resposta à orientadora (2026-11-05 e 2026-11-06)

Ponto de entrada para quem está perdido. Resume o que foi feito nos dois repositórios, onde está cada coisa e o que falta. Escrito em 2026-11-06.

## 1. Os dois repositórios

| Repositório | Caminho | Branch | Estado git |
|---|---|---|---|
| Monografia (LaTeX) | `TCC/artigo/` | `resposta-orientadora-2026-11-05` | Commit `8cd9a87` com texto e docs. Fora do commit: skills novas (`.claude/skills/`), o `.docx` da orientadora e um `.bak`. `docs-organizacao/REVISAO-FORMATACAO.md` é novo e não commitado |
| Código e experimentos | `TCC/RAG-CI-CD/` | `resposta-orientadora-2026-11-05` | **Nada commitado.** Código alterado, arquivos novos e resultados estão como não rastreados |

## 2. Leia nesta ordem

1. Este arquivo.
2. `artigo/docs-organizacao/PENDENCIAS.md` (o que depende de você, itens P-025 a P-038).
3. `artigo/docs-organizacao/VERIFICACOES-2026-11-05.md` (números, modo do modelo, PR-021, bootstrap).
4. `artigo/docs-organizacao/ACOMPANHAMENTO.md` (registro cronológico, uma linha por mudança).
5. `artigo/docs-organizacao/REVISAO-FORMATACAO.md` (o que mudar na formatação ABNT).
6. `artigo/docs-organizacao/DEFESA.md` (respostas curtas às seis perguntas).
7. Neste repositório: `docs/PREREGISTRO-*.md` e `docs/RELATORIO-*.md`.

## 3. O que a orientadora pediu e onde foi tratado

| Pedido | O que foi feito | Onde |
|---|---|---|
| Reposicionar a contribuição (PEP 8 como banco de provas) | Introdução reescrita; nova Seção 1.5 Contribuições | `artigo/textuais/01-introducao.tex` |
| Corrigir 89%, 796 linhas, "alucinação" | 89% = 807/905; coluna "Linhas" por rodada na Tabela 5; termo trocado por falso positivo e erro de localização | `03-metodologia.tex`, `05-avaliacao.tex`; conferido por `scripts/auditar_numeros.py` |
| Modo do modelo e truncamento em 900 tokens | Medido em 3 chamadas e registrado; log por chamada (`finish_reason`, tokens) | `VERIFICACOES-2026-11-05.md`; `rag_reviewer/llm_client.py` |
| PR-021 | Fatos levantados pela API do GitHub; causa não determinada | `VERIFICACOES-2026-11-05.md` |
| Literatura (Copilot, CodeRabbit, lacuna estreita) | Seção 2.4 e Quadro 1 reescritos; 4 entradas novas no `.bib` | `02-referencial-teorico.tex`, `referencias/referencias.bib` |
| Métricas (F1, precisão, acurácia) | Seção 2.5 e 3.6.3 reescritas; bootstrap pareado | `02-referencial-teorico.tex`, `03-metodologia.tex` |
| Mover a Seção 3.4 e as ADRs | Seção 3.4 virou o Quadro 2; ADRs foram para o Apêndice D | `03-metodologia.tex`, `04-artefato-design.tex`, `pos-textuais/apendices.tex` |
| Comparação justa (PEP 8 inteira, oráculo, RAG com prompt neutro) | Quatro braços implementados e três rodados. PEP 8 inteira retirada em 2026-11-06 por custo e prazo (Emenda 1 do pré-registro) | seção 4 abaixo |
| Experimento com guia fictício | Guia ACME-Py com 18 regras, verificadores por AST, 20 PRs | `evaluation/guia_ficticio/` |
| Conjunto de teste novo (código real) | 24 PRs de 11 projetos permissivos | `evaluation/dataset/teste_real/` |
| Terminologia, siglas, "Seção", Quadros | Aplicados no texto inteiro | `config/preambulo.tex`, `pre-textuais/listas.tex` |
| Declaração de uso de IA (regra da UEA) | Adiada, regra desconhecida | P-030 |
| Título | Mantido por decisão sua | P-025 |
| Defesa sem consulta | Rascunho de respostas | `DEFESA.md` |

## 4. Experimentos

Prompt neutro (mesmo texto em todos os braços), modelo `qwen/qwen3.8-27b`, temperatura 0, `max_tokens` 900, uma repetição. Pré-registro: `docs/PREREGISTRO-COMPARACAO.md`.

Conjunto de desenvolvimento: 25 PRs, 905 linhas, 98 positivas.

| Braço | Precisão | Cobertura | F1 | Arquivo |
|---|---|---|---|---|
| Sem contexto | 0,7912 | 0,7347 | 0,7619 | `evaluation/results_braco_nenhum_neutro.json` |
| RAG (prompt neutro) | 0,8706 | 0,7551 | 0,8087 | `evaluation/results_braco_rag_neutro.json` |
| Oráculo | 0,8333 | 0,8163 | 0,8247 | `evaluation/results_braco_oraculo_neutro.json` |
| PEP 8 inteira | retirado | | | Emenda 1 de `docs/PREREGISTRO-COMPARACAO.md` (2026-11-06): ~13 mil tokens por arquivo, cerca de 5 dias de cota |

Comparação pareada (10 mil reamostras de PRs, semente 20261105), por `python -m scripts.comparar_bracos`:
- RAG menos sem contexto: precisão +0,079 (IC95% -0,010 a +0,163), cobertura +0,020, F1 +0,047 (IC95% -0,005 a +0,109). Dentro da incerteza da amostra.
- Oráculo menos sem contexto: cobertura +0,082 (IC95% +0,027 a +0,143), F1 +0,063 (IC95% +0,017 a +0,115). Entregar a norma certa ajuda; a recuperação é o gargalo.

[INFO] Estes números do RAG neutro ainda não estão no texto da monografia.

Guia fictício (20 PRs, 29 arquivos):

| Braço | Estado |
|---|---|
| Sem contexto | concluído (`evaluation/guia_ficticio/results_nenhum.json`) |
| Guia inteiro | 17 de 20 PRs no checkpoint; parou no PR-018 pelo limite diário da Groq; run cancelada |
| Oráculo | não rodou |
| RAG | não rodou |

Conjunto de teste real (24 PRs, 887 linhas, 65 positivas): montado, validado e congelado (SHA-256 e pré-registro). Nenhum braço rodado nele ainda. Só 10 das 23 normas têm positivas (43 das 65 são de layout); a decisão de aceitar o conjunto como está e reportar a limitação está em `docs/RELATORIO-TESTE-REAL.md`.

## 5. Código novo ou alterado em `RAG-CI-CD/`

| Arquivo | Para quê |
|---|---|
| `evaluation/run_evaluation.py` (alterado) | opções `--braco`, `--prompts`, `--corpus`, `--catalogo`, `--log-chamadas`, `--reasoning-effort` |
| `evaluation/bracos.py` (novo) | decide o contexto de cada braço |
| `evaluation/metrics.py` (alterado) | normas do guia fictício no catálogo |
| `rag_reviewer/llm_client.py` (alterado) | log de chamadas, modo do modelo, conjuntos de prompt |
| `rag_reviewer/prompts/*_neutro.txt`, `*_ficticio.txt` (novos) | prompts sem a regra "ignore o que não está no contexto" |
| `scripts/auditar_numeros.py` | recalcula os números dos JSON e confere os `.tex` |
| `scripts/comparar_bracos.py` | bootstrap pareado por PR |
| `scripts/recuperacao_guia_ficticio.py` | recuperação sem LLM no guia fictício |
| `scripts/montar_teste_real.py`, `rotulos_teste_real.py`, `validar_teste_real.py` | construção e validação do conjunto real |
| `evaluation/guia_ficticio/` | guia, verificadores, gerador, dataset e hash |
| `evaluation/dataset/teste_real/` | PRs reais, rótulos, licenças, amostra de auditoria |
| `tests/unit/test_bracos.py`, `test_guia_ficticio*.py`, `test_teste_real.py` | testes novos (suíte: 812 passando) |

## 6. Pendências

Dependem de você:
- Qual LLM gerou os 25 PRs (4 marcadores `TODO(dado)` no texto).
- Segunda pessoa preencher `evaluation/dataset/teste_real/amostra_auditoria.csv` (o kappa de Cohen ainda não tem script).
- Regra da UEA sobre declaração de IA (P-030).
- Formatação: página de aprovação, dedicatória, agradecimentos, epígrafe (ver `REVISAO-FORMATACAO.md`).

Dependem de cota da Groq (200 mil tokens por dia, janela de 24 h):
- Terminar o guia inteiro (~17 mil tokens), depois oráculo e RAG do guia fictício.
- Plano de cota sem a PEP 8 inteira, cerca de 430 mil tokens em ~3 dias: guia inteiro (resto, ~17 mil), guia oráculo (~55 mil), guia RAG (~100 a 125 mil) e, no conjunto real, sem contexto (~30 mil), oráculo (~62 mil) e RAG (~142 mil).
- Os 4 braços no conjunto de teste real.

Depois dos resultados: Seção 5 (novas rodadas), Seção 3.6 (braços), 3.4.2, 5.7, Conclusão, resumo e abstract, `DEFESA.md` (marcadores `[ATUALIZAR]`).

## 7. Comandos úteis (a partir de `RAG-CI-CD/`)

- Retomar o guia inteiro (usa o checkpoint): `python -m evaluation.run_evaluation --dataset evaluation/guia_ficticio/dataset.json --braco pep8-inteira --corpus evaluation/guia_ficticio/guia-acme-py.md --prompts ficticio --output evaluation/guia_ficticio/results_guia_inteiro.json --log-chamadas evaluation/guia_ficticio/llm_calls_guia_inteiro.jsonl`
- Comparar braços: `python -m scripts.comparar_bracos <resultados.json> ...`
- Conferir números do texto: `python -m scripts.auditar_numeros`
- Testes: `python -m pytest tests/unit -q`
