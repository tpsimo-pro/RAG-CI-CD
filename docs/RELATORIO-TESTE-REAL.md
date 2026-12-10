# Relatório do conjunto de TESTE com código real

Gerado em 2026-11-05 seguindo `docs/PREREGISTRO-TESTE-REAL.md`. Nenhuma chamada
ao LLM, ao Groq ou ao Qdrant. O conjunto passa no validador
(`python -m scripts.validar_teste_real`) e na suíte (`python -m pytest tests`:
812 testes, todos passando, dos quais 103 são deste trabalho, em
`tests/unit/test_teste_real.py`).

## Resultado

**24 PRs reais de 11 projetos abertos, 887 linhas adicionadas e
65 positivas, mas só 10 das 23 normas têm ao menos uma positiva e só 4 chegam a
4 (`nome_funcao` 4, `nome_classe` 5, `linha_longa` 43, `comentario_inline` 4); `linha_longa` sozinha tem 43 de
65 (66%).** O conjunto serve para medir recall e precisão
gerais em código real e, com cautela, essas 4 normas; não serve para recall
por norma nas outras 19 (ver "Decisões do autor").

## Contagens (reais, de `contagens.json`)

| Item | Valor |
|---|---|
| PRs | 24 (16 com positiva, 8 limpos) |
| Projetos | 11 (MIT, BSD ou Apache-2.0) |
| Arquivos | 33 (1 novo, 32 modificados) |
| PRs por nº de arquivos | 1 arquivo: 18; 2: 3; 3: 3 |
| Linhas adicionadas | 887 |
| Na matriz de confusão | 784 |
| Positivas | 65 (8.3% da matriz) |
| Negativas | 719 |
| Negativas difíceis (padrão de `NEGATIVOS`) | 200 |
| Negativas em branco | 105 (inflam os verdadeiros negativos) |
| Fora da matriz | 103 (11.6% das linhas) |
| Dessas, fora do catálogo (achado do verificador que as 23 normas não decidem) | 101 |
| Positivas com mais de uma norma na linha | 1 |

Positivas por família:

| Família | Positivas |
|---|---|
| pep8-recomendacoes | 3 |
| pep8-nomes | 13 |
| pep8-layout | 43 |
| pep8-imports | 1 |
| pep8-espacos | 1 |
| pep8-comentarios | 4 |

Positivas por norma (13 sem nenhuma):

| Norma | Família | Positivas | PRs |
|---|---|---|---|
| booleano | pep8-recomendacoes | 3 | 2 |
| nulo | pep8-recomendacoes | 0 | 0 |
| except_nu | pep8-recomendacoes | 0 | 0 |
| not_is | pep8-recomendacoes | 0 | 0 |
| tipo_isinstance | pep8-recomendacoes | 0 | 0 |
| lambda_atribuido | pep8-recomendacoes | 0 | 0 |
| instrucoes_compostas | pep8-recomendacoes | 0 | 0 |
| nome_funcao | pep8-nomes | 4 | 3 |
| nome_classe | pep8-nomes | 5 | 2 |
| nome_proibido | pep8-nomes | 0 | 0 |
| erro_sufixo | pep8-nomes | 1 | 1 |
| self_cls | pep8-nomes | 1 | 1 |
| constante_maiuscula | pep8-nomes | 2 | 2 |
| linha_longa | pep8-layout | 43 | 13 |
| linhas_em_branco | pep8-layout | 0 | 0 |
| import_unico | pep8-imports | 0 | 0 |
| import_topo | pep8-imports | 0 | 0 |
| import_estrela | pep8-imports | 1 | 1 |
| import_ordem | pep8-imports | 0 | 0 |
| espaco_operador | pep8-espacos | 1 | 1 |
| espaco_parenteses | pep8-espacos | 0 | 0 |
| espaco_antes_virgula | pep8-espacos | 0 | 0 |
| comentario_inline | pep8-comentarios | 4 | 3 |

Linhas fora da matriz, por motivo (`ambiguo=true` no JSON):

| Motivo | Linhas |
|---|---|
| fora_do_catalogo | 100 |
| conflito_texto | 2 |
| vizinhanca_em_arquivo_modificado | 1 |

Códigos do Ruff nas linhas fora do catálogo (`achados_fora`; uma linha pode ter mais de um):

| Código | Ocorrências |
|---|---|
| W505 | 37 |
| E117 | 30 |
| E111 | 21 |
| E114 | 5 |
| N816 | 4 |
| I001 | 3 |
| E226 | 1 |
| E221 | 1 |
| W291 | 1 |
| W391 | 1 |
| E303 | 1 |
| N803 | 1 |

Usei `ambiguo=true` nas exclusões porque `run_evaluation._separar_ambiguas` já
tira essas linhas da matriz e as reporta à parte; `fora_catalogo` e
`motivo_exclusao` dizem por quê. Linhas fora do catálogo NÃO são negativas
limpas: o modelo pode acertar ao acusá-las (E111, E117 e W505 são violações
reais da PEP 8), só que o catálogo de 23 normas não as decide.

## PRs selecionados

| PR | Projeto | Commit | Licença | Estrato | Arq. | Linhas | Pos. | Fora |
|---|---|---|---|---|---|---|---|---|
| RT-001 | geekcomputers/Python | `f1cb57c55e` | MIT | limpo | 1 | 50 | 0 | 26 |
| RT-002 | geekcomputers/Python | `284115019d` | MIT | com_positiva | 1 | 64 | 3 | 23 |
| RT-003 | geekcomputers/Python | `4d2780d68b` | MIT | com_positiva | 1 | 40 | 2 | 11 |
| RT-004 | nltk/nltk | `aaa6531cf5` | Apache-2.0 | com_positiva | 1 | 24 | 5 | 3 |
| RT-005 | nltk/nltk | `21f1897d34` | Apache-2.0 | limpo | 3 | 24 | 0 | 3 |
| RT-006 | nltk/nltk | `0bb5b947bd` | Apache-2.0 | com_positiva | 1 | 67 | 6 | 5 |
| RT-007 | kivy/kivy | `5796fd941f` | MIT | limpo | 1 | 29 | 0 | 5 |
| RT-008 | kivy/kivy | `9068fc614b` | MIT | com_positiva | 1 | 45 | 3 | 0 |
| RT-009 | kivy/kivy | `67a5f4ee76` | MIT | com_positiva | 3 | 24 | 2 | 2 |
| RT-010 | ipython/ipython | `6ea9b5d631` | BSD-3-Clause | limpo | 1 | 13 | 0 | 2 |
| RT-011 | ipython/ipython | `6761a5d207` | BSD-3-Clause | com_positiva | 1 | 13 | 1 | 0 |
| RT-012 | ipython/ipython | `7d934cb50a` | BSD-3-Clause | com_positiva | 2 | 37 | 17 | 2 |
| RT-013 | sympy/sympy | `3e95c3cc2f` | BSD-3-Clause | limpo | 1 | 21 | 0 | 0 |
| RT-014 | sympy/sympy | `1837fd2adb` | BSD-3-Clause | com_positiva | 1 | 35 | 3 | 4 |
| RT-015 | sympy/sympy | `b6eb1d0a31` | BSD-3-Clause | com_positiva | 1 | 76 | 9 | 5 |
| RT-016 | TheAlgorithms/Python | `6e03a48579` | MIT | limpo | 1 | 12 | 0 | 0 |
| RT-017 | beetbox/beets | `cf8ed8b99f` | MIT | limpo | 1 | 24 | 0 | 2 |
| RT-018 | beetbox/beets | `0cae01cad2` | MIT | com_positiva | 1 | 65 | 2 | 0 |
| RT-019 | beetbox/beets | `8d03803fcf` | MIT | com_positiva | 3 | 53 | 2 | 0 |
| RT-020 | scrapy/scrapy | `8c8c451121` | BSD-3-Clause | limpo | 2 | 24 | 0 | 0 |
| RT-021 | networkx/networkx | `1660ac379a` | BSD-3-Clause | com_positiva | 2 | 74 | 2 | 10 |
| RT-022 | sphinx-doc/sphinx | `e8ab5cf1c5` | BSD-2-Clause | com_positiva | 1 | 15 | 3 | 0 |
| RT-023 | sphinx-doc/sphinx | `dfe9c2c98c` | BSD-2-Clause | com_positiva | 1 | 42 | 4 | 0 |
| RT-024 | django/django | `2501958b51` | BSD-3-Clause | com_positiva | 1 | 16 | 1 | 0 |

Licenças integrais e commits por projeto: `evaluation/dataset/teste_real/LICENCAS.md`.
A URL do commit de cada PR está no campo `url_commit`.

Varredura (pré-registro, seção 5), em ordem de repositório:

| Projeto | Commits elegíveis avaliados | Aceitos (passada A) |
|---|---|---|
| geekcomputers/Python | 5 | 3 |
| nltk/nltk | 55 | 3 |
| kivy/kivy | 17 | 3 |
| ipython/ipython | 50 | 3 |
| sympy/sympy | 40 | 3 |
| TheAlgorithms/Python | 150 | 1 |
| beetbox/beets | 93 | 3 |
| scrapy/scrapy | 150 | 1 |
| networkx/networkx | 106 | 1 |
| pyglet/pyglet | 20 | 0 |
| mitmproxy/mitmproxy | 18 | 0 |
| sphinx-doc/sphinx | 51 | 2 |
| pallets/flask | 6 | 0 |
| psf/requests | 0 | 0 |
| django/django | 114 | 1 |

A varredura parou em django porque as duas cotas fecharam (16 com positiva e 8
limpos); os projetos seguintes da lista (a partir de astropy) não foram
clonados. Passada B: não foi necessária (`passada_b_aceitos =
0`). Projetos pulados por licença ou falha de clone:
nenhum. psf/requests teve 0 commits elegíveis na janela.

## Reprodução e congelamento

- SHA-256 do pré-registro (gravado em `selecao.json` e conferido pelo
  validador): `c880b6883c303618a3cd134f21af21f813e518f62b4c077ebead5c97eb96ebbd`.
- SHA-256 de `test_dataset.json`: `1fd8914062bee1c13af872df3346fd3009948da5f3f3172c838ced682dd66537`. **Registre-o antes da primeira
  execução do sistema** (pré-registro, seção 7).
- Ambiente: Python 3.12.10, Ruff 0.16.10, git version 2.47.1.windows.1.
- `python -m scripts.montar_teste_real montar` refaz o conjunto sem rede a
  partir de `selecao.json` e `fontes/` e dá o mesmo SHA-256 (verificado).
  `selecionar --trabalho <dir>` refaz a escolha dos commits (precisa de rede).
- Mapeamento achado para norma: `scripts/rotulos_teste_real.py`. Validador:
  `scripts/validar_teste_real.py`, que refaz a rotulagem de cada linha e exige
  rótulo idêntico ao gravado. Não alterei `pilot_dataset.json`,
  `run_evaluation.py` nem `llm_client.py`.

## Auditoria por segunda pessoa

`amostra_auditoria.csv` tem 77 linhas, abaixo das ~100 pedidas porque os
estratos de positivas são pequenos: 8 de layout, 8 de nomes, 4 de comentários,
3 de recomendações, 1 de imports, 1 de espaços, 20 negativas difíceis, 20
comuns e 12 fora do catálogo. Colunas: `id, arquivo, linha, texto,
texto_da_norma_candidata, rotulo_automatico` (em branco), `contexto` (±2 linhas
adicionadas) e `rotulo_anotador` (o segundo anotador responde sim, nao ou
incerto: a linha viola a norma candidata?). O gabarito está em
`amostra_auditoria_gabarito.csv`; o segundo anotador não deve abri-lo. Kappa:
`python -m scripts.montar_teste_real kappa --anotado <csv preenchido>`. As 12
linhas fora do catálogo ficam fora do cálculo (esperado "excluida"). O cálculo
usa 25 "sim" e 40 "nao" esperados, então o intervalo do kappa é largo: trate-o
como indicação.

## Limitações

1. **Positivas por norma.** 13 normas têm zero positivas: nulo, except_nu, not_is, tipo_isinstance, lambda_atribuido, instrucoes_compostas, nome_proibido, linhas_em_branco, import_unico, import_topo, import_ordem, espaco_parenteses, espaco_antes_virgula.
   Só `nome_funcao`, `nome_classe`, `linha_longa`, `comentario_inline` têm 4 ou mais; as outras com positivas têm 1 a 3
   linhas. `nome_classe` tem 4 das 5 num único PR (RT-023, sentinelas em
   maiúsculas) e `comentario_inline` está em 3 PRs.
   Recall por norma não é estimável aqui.
2. **Prevalência enriquecida e código limpo.** Selecionei por estrato (16 com
   positiva, 8 limpos) usando só o Ruff e o AST, então a prevalência de
   8.3% não é a natural. Mesmo assim, quase todo o código novo
   respeita a PEP 8 (os projetos usam formatadores), e as negativas são fáceis
   (muitas em branco ou triviais).
3. **Os verificadores erram.** O rótulo é o do Ruff e do AST, não o de um
   revisor humano. Dois erros conhecidos, achados lendo as positivas que não
   são `linha_longa`: RT-018 `Part: TypeAlias = "str | Symbol | Call"` rotulada
   `constante_maiuscula` (alias de tipo, não constante) e RT-019
   `def _relation(cls)` rotulada `self_cls` (N805) sob `@cached_classproperty`
   (o `cls` é o certo). Há também casos formais mas discutíveis: sentinelas
   `class INSTANCE_ATTR` (N801) em RT-022 e RT-023, e `# type: ignore` colado
   ao código (E261). A auditoria estima a taxa de erro.
4. **Fora do catálogo é grande onde o estilo é diferente.** RT-001
   (geekcomputers, recuo fora do padrão, E111 e E117) perde 26 de 50 linhas; no
   total 103 linhas (11.6%) saem da matriz. W505
   (comentário ou docstring acima de 72 colunas) responde por
   37 ocorrências.
5. **Vizinhança.** Só 1 arquivo é novo; `linhas_em_branco`, `import_topo` e
   `import_ordem` só rotulam em arquivo novo, então praticamente não aparecem
   (zero positivas).
6. **`hard_negative` é mecânico.** Vem do casamento com `norms.NEGATIVOS` (muito
   largo: por exemplo, todo `import` casa), não de julgamento. As
   200 negativas difíceis são um limite superior.
7. **Agrupamento por texto (D-003).** Cópias de texto idêntico com rótulos
   diferentes saem da matriz (motivo `conflito_texto`, 2 linhas).
8. **Contaminação.** A janela é 2025-06-01 a 2026-10-31, mas um commit pode ter
   copiado código mais antigo; não há como excluir isso.
9. **O PR é parcial.** Contém só os `.py` candidatos do commit; testes, docs e
   demais arquivos foram descartados, como a regra manda.

## Desvios e ajustes

- Dois ajustes no texto do pré-registro (seções 4.3 e 4.4) foram feitos ANTES
  de qualquer clone ou rotulagem de commit real: arquivo de teste dentro do
  commit passou a ser ignorado em vez de descartar o commit inteiro, e a
  contagem de linhas passou a vir de `difflib` (a mesma do patch). O SHA-256
  gravado em `selecao.json` é o do texto final.
- A seleção rodou duas vezes: a primeira foi interrompida (sem gravar
  arquivos) por lentidão de rede, um `git show` por blob; a segunda acrescentou
  uma pré-busca em lote (`git diff --numstat`), que só muda o tempo. A lógica de
  seleção e de rotulagem é a mesma nas duas.
- Nenhum desvio depois de ver dados.

## Decisões do autor

1. **As positivas bastam?** Para as 19 normas sem 4 positivas, não. Opções:
   (a) aceitar e reportar como confirmatórios só os números globais e
   `linha_longa`, e o resto como descritivo; (b) ampliar a varredura (mais
   projetos, janela maior ou limite de linhas maior) com novo pré-registro e
   conjunto novo, antes de qualquer execução; (c) injetar violações em código
   real, o que é sintético e reabre a crítica da orientadora, então só como
   conjunto separado.
2. **Corrigir os erros do verificador antes de congelar?** O alias de tipo e o
   `cls` sob decorador pedem correções pequenas no mapeamento (por exemplo,
   ignorar `AnnAssign` com `TypeAlias` e métodos com decorador desconhecido).
   Se aplicar, é um desvio datado: regera-se o conjunto inteiro, o SHA-256 muda e
   nenhuma execução do LLM pode ter ocorrido antes.
3. **Linhas fora do catálogo:** adotei exclusão da matriz. Alternativa: contá-las
   à parte como "violação real não prevista", para medir quanto o modelo acusa
   fora das 23 normas.
4. **Linhas em branco** (105) entram como negativas, como no piloto. Tirá-las
   reduz TN artificial e não muda precisão nem recall.
5. **Gate por PR.** Com 8 PRs limpos e 16 com positiva, a taxa de bloqueio
   indevido tem poucos casos; decida se vai reportá-la.
6. **Segundo anotador:** quem fará a auditoria, e se rotulará também as linhas
   fora do catálogo.
7. **Registrar o SHA-256** de `test_dataset.json` antes da primeira execução.

## Decisão registrada (2026-11-06)

O autor escolheu a opção (a) da decisão 1: **aceitar o conjunto como está e
reportar a limitação.** Consequências para o texto da monografia e para a
análise:

- Confirmatórios: precisão, recall e F1 globais (por linha) e o gate por PR; a
  norma `linha_longa` (43 positivas em 13 PRs) pode ser reportada
  separadamente.
- Descritivos, sem inferência: `nome_funcao`, `nome_classe` e
  `comentario_inline` (4 a 5 linhas cada) e as demais normas com 1 a 3
  positivas. As 13 normas sem positiva são declaradas "não avaliadas neste
  conjunto"; o recall por norma delas continua medido só no piloto (conjunto
  de desenvolvimento).
- Escrever os números com contagens absolutas (por exemplo 3 de 4), nunca só
  percentuais, e declarar a prevalência enriquecida, os erros conhecidos do
  verificador (RT-018 e RT-019) e as linhas fora do catálogo.
- O conjunto não muda: o SHA-256 acima continua válido. Os erros RT-018 e
  RT-019 não são corrigidos; se forem, vale o procedimento de desvio da
  decisão 2.

## Registro de congelamento (2026-11-06)

Hashes calculados antes de qualquer execução do sistema (LLM, Groq, Qdrant)
sobre este conjunto. Qualquer alteração posterior invalida o conjunto como
teste.

| Arquivo | SHA-256 |
|---|---|
| `evaluation/dataset/teste_real/test_dataset.json` | `1fd8914062bee1c13af872df3346fd3009948da5f3f3172c838ced682dd66537` |
| `docs/PREREGISTRO-TESTE-REAL.md` | `c880b6883c303618a3cd134f21af21f813e518f62b4c077ebead5c97eb96ebbd` |

Verificação:

```bash
sha256sum evaluation/dataset/teste_real/test_dataset.json docs/PREREGISTRO-TESTE-REAL.md
```

Estado do repositório no registro: base `c189a06f5d823ab6695d300c87226a1eff1bf4ca`,
arquivos do conjunto ainda não versionados. A data é comprovável por
terceiros apenas depois de um commit com tag (por exemplo
`teste-real-congelado`) ou de envio dos hashes à orientadora.

## Resultados (2026-11-07)

### Braço sem contexto

Primeira execução do sistema sobre o conjunto congelado (hash do
`test_dataset.json` conferido antes: `1fd89140...6537`). 24 PRs, 33 arquivos,
784 linhas na matriz (887 menos as `ambiguo` e `fora_catalogo`), 65 positivas.
`qwen/qwen3.8-27b`, temperatura 0, `max_tokens` 900, prompt neutro, uma
repetição, uma chamada por arquivo (33 chamadas). Nenhum 429. Nenhum prompt,
regra, rótulo ou métrica foi alterado.

| Métrica | Valor | IC95% (bootstrap pareado por PR, 10 mil, semente 20261105) |
|---|---|---|
| Precision | 0,3409 | 0,182 a 0,576 |
| Recall | 0,2308 | 0,146 a 0,333 |
| F1 | 0,2752 | 0,173 a 0,364 |

Matriz por linha: TP 15, FP 29, FN 50, TN 690 (n = 784); acurácia 0,8992
(prevalência de 8,3% de positivas, então a acurácia quase não discrimina).
Detecções: 48 no total, 0 sem linha correspondente (taxa de alucinação 0),
precisão da referência normativa 0,8667. Gate de PR: TP 12, FN 4, FP 3, TN 5.

Por regra (linhas): layout 5 de 43 positivas detectadas (recall 0,1163,
precision 0,5556); nomes 4 de 13 (recall 0,3077); comentários 3 de 4;
recomendações 1 de 3; imports 1 de 1; espaços 1 de 1 (precision 0,20, com 4
FP). A regra de layout concentra 43 das 65 positivas e determina o recall
global baixo.

Arquivos: `evaluation/dataset/teste_real/results_nenhum.json`,
`llm_calls_nenhum.jsonl`, `run_nenhum.log`.

Ressalvas a declarar:
- **Truncamento.** 2 das 33 chamadas terminaram com `finish_reason=length`
  (900 tokens): `kivy/core/video/video_android.py` e
  `sphinx/builders/linkcheck.py`. A resposta pode ter sido cortada e afeta o
  recall deste braço. O limite não pode mudar (mesmo valor nos três braços;
  pré-registro). Reportar o número de casos `length` em todos os braços.
- **Uma repetição, 24 PRs.** O IC reflete a variação entre PRs, não a do
  modelo. Os 24 PRs vêm de 11 projetos; só 10 das 23 normas têm positivas.
- **Sem comparação isolada.** Os braços RAG e oráculo rodaram em 2026-11-08
  (seções seguintes). O resultado deste braço isolado não permite afirmar nada
  sobre o efeito do contexto.
- **Linha de base de conhecimento prévio.** O modelo conhece a PEP 8; o F1 de
  0,2752 sem contexto mostra o que ele detecta só com esse conhecimento neste
  conjunto, com recall baixo sobretudo em layout.

## Resultados (2026-11-08)

### Braço RAG

Segunda execução do sistema sobre o conjunto congelado (hash do
`test_dataset.json` conferido antes e depois: `1fd89140...6537`). Mesmos 24 PRs,
33 arquivos, 784 linhas na matriz e 65 positivas. `qwen/qwen3.8-27b`,
temperatura 0, `max_tokens` 900, prompt neutro, uma repetição, uma chamada por
arquivo (33 chamadas). Contexto: até 8 chunks da busca híbrida sobre a coleção
`pep8_chunks` (43 chunks no corpus). Nenhum 429. Nenhum prompt, regra, rótulo
ou métrica foi alterado. Tokens: 136.068 no total (131.006 de entrada).

| Métrica | Valor | IC95% (bootstrap pareado por PR, 10 mil, semente 20261105) |
|---|---|---|
| Precision | 0,3611 | 0,143 a 0,593 |
| Recall | 0,2000 | 0,073 a 0,304 |
| F1 | 0,2574 | 0,103 a 0,368 |

Matriz por linha: TP 13, FP 23, FN 52, TN 696 (n = 784); acurácia 0,9043.
Detecções: 48 no total, 0 sem linha correspondente (taxa de alucinação 0),
precisão da referência normativa 1,0000 (13 de 13). Gate de PR: TP 8, FN 8,
FP 3, TN 5.

Por regra (linhas): layout 8 de 43 positivas detectadas (recall 0,1860,
precision 0,8000); nomes 2 de 13 (recall 0,1538, precision 0,4000); comentários
0 de 4; recomendações 1 de 3; imports 1 de 1; espaços 1 de 1 (precision 0,50).

Diferença pareada, RAG menos sem contexto (IC95% por bootstrap sobre PRs):

| Métrica | Diferença | IC95% | P(dif > 0) |
|---|---|---|---|
| Precision | +0,0202 | -0,2365 a +0,2579 | 0,522 |
| Recall | -0,0308 | -0,1875 a +0,0896 | 0,296 |
| F1 | -0,0178 | -0,1820 a +0,1076 | 0,394 |

Os três ICs contêm zero: neste conjunto não há diferença detectável entre
RAG e sem contexto. O gate de PR piorou (12 para 8 PRs violadores bloqueados,
FP e TN iguais), mas é contagem sobre 16 PRs e não tem IC aqui.

Arquivos: `evaluation/dataset/teste_real/results_rag.json`,
`llm_calls_rag.jsonl`, `run_rag.log`.

Ressalvas a declarar:
- **Truncamento.** 3 das 33 chamadas terminaram com `finish_reason=length`
  (900 tokens): `kivy/mobile/_platform/ios.py`, `IPython/core/historyapp.py` e
  `networkx/algorithms/perfect_graph.py`. No braço sem contexto foram 2, em
  outros arquivos (`video_android.py`, `linkcheck.py`). Os conjuntos truncados
  diferem entre os braços, então parte da diferença pode vir do corte e não do
  contexto. O efeito não foi medido.
- **Mudança por regra sem poder estatístico.** Comentários foram de 3 de 4
  (sem contexto) para 0 de 4 (RAG), layout de 5 para 8 de 43 e nomes de 4 para
  2 de 13. São contagens pequenas, uma repetição, e não há teste por regra.
- **Corpus pequeno.** O RAG envia até 8 de 43 chunks da PEP 8 (cerca de 19%);
  no guia fictício eram 8 de 19 (cerca de 42%). A proporção não é a mesma entre
  conjuntos.
- **Uma repetição, 24 PRs.** O IC reflete a variação entre PRs, não a do
  modelo.
- **Oráculo.** Rodou depois, na seção seguinte.

### Análise dos falsos positivos (2026-11-08, exploratória)

Posterior aos resultados; não altera o sistema nem as métricas. Dos 23 FP do RAG: 15 de comprimento de linha, 5 de indentação, 2 de anotação (`n : int or None` em docstring *numpydoc*) e 1 de exceção. Nove dos 15 de comprimento estão em duas docstrings (RT-007, RT-021), com o bloco quase todo sinalizado e linhas de 34 a 72 caracteres; 6 são erro de contagem de colunas (linhas de 53 a 79). Sem contexto: 17 de 29 FP de indentação, 1 de comprimento. Oráculo: 9 de 16 de comprimento. Das 48 detecções do RAG, 12 caem em linhas que o Ruff marca fora das 23 normas (10 W505) e ficam fora da matriz; contando-as como acerto, a Precision seria 0,5208 (RAG), 0,3958 (sem contexto) e 0,7091 (oráculo). Decomposição aritmética da queda de 0,8765 (desenvolvimento) para 0,3611: com o Recall do desenvolvimento, 0,67; com a taxa de FP do desenvolvimento (1,2% contra 3,2%), 0,59; com os dois, 0,84. FP em 8 de 24 PRs (máximo 5 em RT-021) contra 6 de 25 no desenvolvimento (máximo 2). Gate: 3 de 8 PRs limpos sinalizados contra 4 de 5.

### Braço oráculo

Terceira execução sobre o conjunto congelado (hash do `test_dataset.json`
conferido antes e depois: `1fd89140...6537`). Mesmos 24 PRs, 33 arquivos, 784
linhas na matriz e 65 positivas; `qwen/qwen3.8-27b`, temperatura 0,
`max_tokens` 900, prompt neutro, uma repetição, uma chamada por arquivo (33
chamadas). Contexto: só os chunks das normas que o gabarito rotulou como
violadas no arquivo; arquivo sem violação rotulada recebe contexto vazio.
Tokens: 42.810 no total (37.116 de entrada). Houve 429 de limite por minuto,
reenviados pelo backoff; as 33 chamadas foram concluídas. Nenhum prompt, regra,
rótulo ou métrica foi alterado.

| Métrica | Valor | IC95% (bootstrap pareado por PR, 10 mil, semente 20261105) |
|---|---|---|
| Precision | 0,6667 | 0,422 a 0,860 |
| Recall | 0,4923 | 0,327 a 0,647 |
| F1 | 0,5664 | 0,391 a 0,698 |

Matriz por linha: TP 32, FP 16, FN 33, TN 703 (n = 784); acurácia 0,9375.
Detecções: 55 no total, 0 sem linha correspondente (taxa de alucinação 0),
precisão da referência normativa 0,9688. Gate de PR: TP 14, FN 2, FP 3, TN 5.

Por regra (linhas), positivas detectadas (recall; precision): layout 18 de 43
(0,4186; 0,8571); nomes 5 de 13 (0,3846; 0,8333); comentários 4 de 4 (1,0;
1,0); recomendações 3 de 3 (1,0; 1,0); imports 1 de 1; espaços 1 de 1 (1,0;
1,0).

Diferenças pareadas (primeiro menos segundo; IC95% por bootstrap sobre PRs):

| Comparação | Precision | Recall | F1 |
|---|---|---|---|
| Oráculo menos sem contexto | +0,3258 (0,069 a 0,537) | +0,2615 (0,100 a 0,386) | +0,2911 (0,141 a 0,400) |
| Oráculo menos RAG | +0,3056 (0,157 a 0,512) | +0,2923 (0,141 a 0,515) | +0,3089 (0,162 a 0,528) |
| RAG menos sem contexto | +0,0202 (-0,237 a 0,258) | -0,0308 (-0,188 a 0,090) | -0,0178 (-0,182 a 0,108) |

Os ICs das duas diferenças do oráculo excluem zero; o da diferença RAG menos
sem contexto contém zero.

Arquivos: `evaluation/dataset/teste_real/results_oraculo.json`,
`llm_calls_oraculo.jsonl`, `run_oraculo.log`.

Ressalvas a declarar:
- **O oráculo é limite superior e usa o gabarito.** Ele recebe o texto das
  normas que o gabarito marcou como violadas no arquivo e contexto vazio nos
  arquivos sem violação rotulada. Isso entrega uma dica de nível de arquivo
  além do texto da norma. A diferença para o RAG mistura o efeito de acertar o
  trecho com o da dica; o experimento não separa as duas causas. Não
  descreve um sistema realizável.
- **Truncamento.** 2 das 33 chamadas terminaram com `finish_reason=length`:
  `IPython/core/historyapp.py` e `networkx/algorithms/perfect_graph.py` (as
  mesmas duas também truncaram no RAG). Os conjuntos truncados diferem entre os
  três braços (sem contexto 2, RAG 3, oráculo 2); o efeito não foi medido.
- **Uma repetição, 24 PRs, 10 de 23 normas com positivas; 43 das 65 positivas
  são de layout.** O IC mede a variação entre PRs, não a do modelo, e não há
  correção para comparações múltiplas.
- **Por regra sem poder estatístico.** Contagens pequenas.

## Arquivos

- `docs/PREREGISTRO-TESTE-REAL.md`, `docs/RELATORIO-TESTE-REAL.md`
- `evaluation/dataset/teste_real/`: `test_dataset.json`, `selecao.json`,
  `fontes/`, `LICENCAS.md`, `contagens.json`, `amostra_auditoria.csv`,
  `amostra_auditoria_gabarito.csv`
- `scripts/rotulos_teste_real.py`, `scripts/montar_teste_real.py`,
  `scripts/validar_teste_real.py`, `tests/unit/test_teste_real.py`
