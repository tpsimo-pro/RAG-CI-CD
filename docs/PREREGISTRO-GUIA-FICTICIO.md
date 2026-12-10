# Pré-registro do experimento do guia de estilo fictício (2026-11-05)

Escrito antes de gerar o conjunto de dados e antes de qualquer chamada ao LLM,
ao Groq ou ao Qdrant neste experimento. Os resultados serão reportados quaisquer
que sejam; nenhum braço, prompt, regra, rótulo ou métrica será alterado depois
de ver os números de um braço. Este arquivo só recebe, depois da geração e
antes da primeira execução, os hashes da seção 9.

## 1. Pergunta

Nos experimentos com a PEP 8, o braço sem recuperação já acerta quase tudo que o
braço com recuperação acerta, porque o modelo conhece a PEP 8 dos dados de
treino. Isso não mostra se a recuperação funciona; mostra que ela é dispensável
quando a norma já está nos pesos do modelo. A pergunta aqui é a que sobra: **se
a norma de revisão não pode estar nos pesos do modelo, a recuperação do trecho
normativo faz o revisor passar de "não sabe" para "sabe"?**

## 2. Corpus: o Guia de Estilo ACME-Py (fictício)

`evaluation/guia_ficticio/guia-acme-py.md`: 18 regras (ACME-01 a ACME-18) em
5 seções, inventadas para este experimento e escolhidas para não coincidir com
PEP 8, guia do Google, Black ou pylint (sufixo `Kit` em classes, prefixo `fz_`
em funções públicas, no máximo 3 parâmetros, no máximo 13 linhas por função,
`time.sleep` proibido com substituta `ac.pausa.esperar`, cabeçalho fixo de
módulo, entre outras). Cada regra é uma seção `###` de menos de 512 palavras e
vira exatamente um chunk no indexador atual: o guia dá 19 chunks (18 regras e a
introdução), 1.235 palavras, contra 43 chunks e 6.927 palavras da PEP 8.

Cada regra é verificável de forma determinística: `ast` ou `tokenize` ou
expressão regular sobre a linha
(`evaluation/guia_ficticio/verificadores.py`, testada em
`tests/unit/test_guia_ficticio.py`). O gabarito do conjunto vem desses
verificadores, não de julgamento humano nem de modelo. O guia é congelado antes
da geração (seção 9).

## 3. Conjunto de dados

Gerado por `evaluation/guia_ficticio/gerar_dataset.py`, com semente fixa e sem
LLM, no schema de `evaluation/dataset/SCHEMA.md` (`pr_id`, `files`, `filename`,
`status`, `patch`, `source_after`, `added_lines` com `line`, `viola`, `regra`,
`sub_regra`, `hard_negative`). Aqui `regra` é a seção do guia (`acme-nomes`,
`acme-estrutura`, `acme-chamadas`, `acme-excecoes`, `acme-texto`) e `sub_regra`
é o id da regra (`sufixo_classe`, `prefixo_funcao`, ...).

Alvo: cerca de 20 PRs de 1 a 3 arquivos, mistura de arquivos novos (`added`) e
modificados (`modified`, com patch de hunks), incluindo PRs sem nenhuma
violação. Cobertura mínima: cada regra com ao menos 4 linhas positivas e ao
menos 2 negativos difíceis (linha que imita a violação e não viola).

Como o rótulo é produzido: o gerador monta cada arquivo a partir de blocos de
código; cada violação é inserida de propósito, e cada negativo difícil também. Depois da
montagem, `rotular_arquivo` roda sobre o arquivo final e o gerador **falha** se
o rótulo dos verificadores divergir do rótulo pretendido em qualquer linha, se
houver violação fora de linha adicionada, se uma linha violar duas regras ou se
um mesmo texto de linha for positivo e negativo no mesmo arquivo (D-003). Cada
arquivo é Python válido.

O conjunto não é de desenvolvimento: não será usado para ajustar prompt,
recuperador, guia ou verificadores depois da primeira execução. Um erro de
verificador encontrado depois da execução é reportado, e o resultado afetado
fica marcado, não corrigido em silêncio.

## 4. Braços

| Braço | Contexto normativo entregue ao LLM |
|---|---|
| `nenhum` | nenhum chunk. O prompt cita o Guia ACME-Py, mas o texto dele não é fornecido |
| `rag` | os 8 chunks recuperados (busca híbrida, produção) de uma coleção Qdrant própria que contém só o guia |
| `guia-inteiro` | todos os chunks do guia, sem busca |
| `oraculo` | só os chunks das regras rotuladas como violadas no arquivo (limite superior da recuperação; arquivo sem violação rotulada recebe contexto vazio) |

O oráculo não é um sistema realizável: usa o gabarito para escolher o contexto.
A coleção do guia é separada da `pep8_chunks`, de modo que o índice usado nos
outros experimentos não é tocado. Os nomes de braço acima correspondem aos
braços `nenhum`, `rag`, `pep8-inteira` e `oraculo` do código atual, com o corpus
e o catálogo trocados (ver `docs/PATCH-GUIA-FICTICIO.md`).

## 5. Fixos em todos os braços

- Modelo `qwen/qwen3.8-27b` na Groq, temperatura 0,0, `max_tokens` 900, uma
  repetição, uma chamada por arquivo, parâmetro de modo de raciocínio não
  enviado, como em `docs/PREREGISTRO-COMPARACAO.md`. Cada chamada é registrada
  (`--log-chamadas`); respostas com `finish_reason=length` são mantidas como
  saíram e contadas, sem repetir a chamada.
- Prompts `system_prompt_ficticio.txt` e `review_template_ficticio.txt`,
  idênticos nos quatro braços; o bloco de trechos só existe quando há contexto.
  Derivam dos prompts neutros trocando "PEP 8" por "Guia de Estilo ACME-Py".
- Mesmo dataset, congelado, nos quatro braços.
- Recuperação (braço `rag`): busca híbrida de produção, `TOP_K_CHUNKS=8`,
  `SCORE_THRESHOLD` de produção (0,55), embedder e codificador esparso de
  produção. Contingência (regra proposta, a confirmar pelo autor antes da
  primeira chamada): o limiar 0,55 foi calibrado para a PEP 8 em inglês e o guia
  está em português. Se a recuperação sobre o dataset, rodada sem LLM, deixar sem
  nenhum chunk mais de 10% dos arquivos com violação rotulada, o limiar passa a
  ser o maior valor que deixe ao menos 90% desses arquivos com contexto, escolhido
  só com a saída do recuperador e nunca com a do LLM, e o valor é registrado
  nesta seção antes de qualquer chamada ao LLM. Caso contrário, vale 0,55.

## 6. Métricas

Primárias, calculadas como em `PREREGISTRO-COMPARACAO.md`:

- Precisão, Cobertura (recall) e F1 por linha;
- precisão da referência normativa entre os TPs: a detecção cita a seção do
  guia ou o código ACME-NN da regra violada (padrões em
  `evaluation/guia_ficticio/catalogo.py`).

Secundárias, descritivas:

- Cobertura por regra (`per_sub_rule_recall`) e métricas por seção (`per_rule`);
- taxa de falso positivo nos negativos difíceis: FP / (FP + TN) sobre as linhas
  com `hard_negative=true`, lida de `per_pr_detail`;
- número de detecções que não caem em linha alguma do arquivo (alucinação) e de
  respostas truncadas;
- no braço `rag`, a fração de arquivos que chegou ao LLM com contexto vazio
  (limiar de similaridade) e, nos arquivos com violação rotulada, a fração em
  que o chunk da regra violada estava entre os recuperados. O resultado do run
  não grava os chunks recuperados; estes dois números saem de uma rodada de
  recuperação sem LLM sobre o mesmo dataset (script a escrever antes da
  execução, não incluído neste experimento).

Incerteza: bootstrap pareado com reamostragem de PRs (`python -m
scripts.comparar_bracos`, 10 mil reamostras, semente 20261105), intervalos de
95%. Sem teste sobre linhas, que não são independentes. Nenhuma métrica nova
será acrescentada depois dos resultados; o que não estiver aqui é exploratório
e será dito.

## 7. Leitura pré-definida

Uma diferença só é descrita como diferença se o intervalo de 95% da diferença
pareada exclui zero; caso contrário, "dentro da incerteza da amostra".

- **H1, valor da recuperação:** `rag` menos `nenhum` em Cobertura e em F1.
  Esperado: positivo. Se o intervalo exclui zero a favor do `rag`, a recuperação
  acrescenta quando a norma não está nos pesos. Se não exclui, o resultado
  contraria a expectativa e é reportado assim, sem reinterpretação.
- **H2, perda por recuperação imperfeita:** `oraculo` menos `rag`. Mede quanto
  da distância até o limite superior o recuperador deixa.
- **H3, recuperar contra entregar tudo:** `guia-inteiro` menos `rag`. O guia
  tem cerca de 3 mil tokens, bem menos que a PEP 8 (cerca de 10 mil), então um
  `guia-inteiro` melhor ou igual ao `rag` é esperado e significa só que, para um
  corpus pequeno, recuperar não ajuda. Não se generaliza para corpora grandes.
- **Verificação de conhecimento prévio:** a Cobertura do braço `nenhum` por
  regra. Uma regra com Cobertura de `nenhum` maior ou igual a 0,5 (com ao
  menos 4 positivas) é declarada "inferível sem o guia" e reportada à parte.
  Ela permanece nas contas; a leitura de H1 é repetida sem ela como análise de
  sensibilidade, e as duas são mostradas.
- **Citação:** a precisão da referência normativa do `nenhum` deve ser baixa
  por construção (o modelo não vê o guia); um valor alto indicaria que o
  modelo cita as seções por dedução do nome, e seria reportado.

## 8. Limites conhecidos

- Regras arbitrárias de baixo nível (prefixos, contagens, nomes proibidos) são
  as mais fáceis de verificar e de aplicar com o texto à frente. Um bom
  resultado do `rag` aqui não prova o mesmo para normas interpretativas, como as
  de um guia real de equipe (clareza, nomes significativos, estrutura).
- O modelo pode inferir regras plausíveis (limite de parâmetros, proibição de
  `time.sleep`) a partir do bom senso. A verificação de conhecimento prévio da
  seção 7 mede isso, mas não o elimina.
- O guia tem 18 regras e 19 chunks. Com 8 chunks recuperados, o `rag` recebe
  42% do guia, uma recuperação muito mais fácil que a de um corpus real grande.
  O `oraculo` e o `rag` tendem a ficar próximos, e o `guia-inteiro` (cerca de 3
  mil tokens) é barato.
- Um arquivo com várias regras violadas precisa de vários chunks; com 8 chunks
  por arquivo isso raramente falta, mas o `rag` pode perder uma regra que o
  `oraculo` entrega.
- Código sintético de gerador: o vocabulário e a estrutura são limitados e
  mais regulares que o de repositórios reais. Os negativos difíceis foram
  desenhados pelo autor do gerador, que também desenhou as regras.
- Uma repetição por braço: o bootstrap mede incerteza por amostragem de PRs,
  não a variância entre repetições do LLM. Com cerca de 20 PRs e de 4 a 8
  positivas por regra, os resultados por regra são indicações.
- Modelo e prompt citam o "Guia de Estilo ACME-Py" também no braço `nenhum`,
  que então revisa contra um guia que não vê. Esse é o contraponto correto do
  braço com guia, mas faz o `nenhum` poder tentar adivinhar o conteúdo.
- Os verificadores medem a regra como o guia a escreve; um caso em que o texto
  do guia e o verificador discordem é um defeito do experimento, não do modelo.

## 9. Congelamento e hashes

Preenchidos depois da geração e antes da primeira chamada ao LLM. Os hashes são
sobre os bytes com finais de linha LF (em Windows com `core.autocrlf`, normalizar
antes de conferir).

| Arquivo | SHA-256 |
|---|---|
| `evaluation/guia_ficticio/guia-acme-py.md` | `23504cc859d12d4e0392cb809da3c87e3e3b64933f6010e86b6dab1cb5474ff7` |
| `evaluation/guia_ficticio/dataset.json` | `1ee6e3ba4f19110af234fad90baee4ac2b2c62d9edc88487adff4c340f301106` |
| `rag_reviewer/prompts/system_prompt_ficticio.txt` | `c72b33532ee56bf99cbd9080b78c0d328f1d7e664f43f9c1daba1c3e69d042d6` |
| `rag_reviewer/prompts/review_template_ficticio.txt` | `fe8802c39b1d3f4f2b29d80480f822c8610f3de2bcde12ed9288b820290c29f2` |
| `evaluation/guia_ficticio/catalogo.py` | `48b4ceec9292f56fdb1d58574d8826fdabfcd1371e8ebd2cdde40007ee34a4d7` |
| `evaluation/guia_ficticio/verificadores.py` | `c3f24f03fb0e1ca793d69e247c30f412fca5f38bbc7d30f82e96edf012409e7c` |
| `evaluation/guia_ficticio/gerar_dataset.py` | `50bf7960119fe92b024bd03ca1b0d07943718501fb98655abb07d6befabe1845` |
| `evaluation/guia_ficticio/blocos.py` | `db9f2514d3da927c82e43e9b21e2487581b3af1344c2c8de60b331e2f84eb369` |

Composição obtida (o plano da seção 3 foi escrito antes da geração; os números
abaixo são os da geração): 20 PRs (16 com violação e 4 sem nenhuma), 29
arquivos (18 novos e 11 modificados), 1.057 linhas adicionadas, 91 positivas
(5 por regra, 6 em `max_returns`), 58 negativos difíceis (de 3 a 5 por regra),
semente 20261105.

Conferência do conjunto: `python -m evaluation.guia_ficticio.gerar_dataset
--verificar` regenera o dataset em memória e compara byte a byte com o arquivo
congelado.

## Registro antes da primeira chamada ao LLM (2026-11-05)

- Guia indexado em `acme_chunks` (19 chunks, 384 dimensões, mesmo embedder de produção). Recuperação sem LLM (`python -m scripts.recuperacao_guia_ficticio`, saída em `evaluation/guia_ficticio/recuperacao.json`): 29 arquivos, 0 sem contexto, 0 arquivos com violação sem contexto, 8,0 chunks por arquivo em média. A contingência do limiar (mais de 10% dos arquivos com violação sem contexto) não foi acionada; a busca híbrida ignora o limiar de similaridade. Vale a configuração de produção do `.env` (`TOP_K_CHUNKS=5` por linha, teto de 8 chunks por arquivo), a mesma do braço RAG na PEP 8. A sugestão de `TOP_K_CHUNKS=8` do patch não foi adotada, para manter a mesma configuração.
- O chunk da regra violada está entre os recuperados em 63 de 91 linhas positivas (69,2%). Como o guia tem 19 chunks e o RAG entrega 8, o contexto do RAG cobre 42% do guia por arquivo; isso limita a diferença entre RAG e guia inteiro e deve ser dito nos resultados.
- Patch aplicado em `evaluation/bracos.py`, `evaluation/run_evaluation.py` e `evaluation/metrics.py`; 812 testes passam.
