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

## Arquivos

- `docs/PREREGISTRO-TESTE-REAL.md`, `docs/RELATORIO-TESTE-REAL.md`
- `evaluation/dataset/teste_real/`: `test_dataset.json`, `selecao.json`,
  `fontes/`, `LICENCAS.md`, `contagens.json`, `amostra_auditoria.csv`,
  `amostra_auditoria_gabarito.csv`
- `scripts/rotulos_teste_real.py`, `scripts/montar_teste_real.py`,
  `scripts/validar_teste_real.py`, `tests/unit/test_teste_real.py`
