# Relatório: experimento do guia de estilo fictício (ACME-Py)

Data: 2026-11-05. Nenhuma chamada ao LLM, à Groq ou ao Qdrant foi feita. Nada foi
commitado. A execução dos quatro braços é da sessão principal, depois de aplicar
`docs/PATCH-GUIA-FICTICIO.md` (não aplicado aqui).

## Resultado

**O experimento está montado e congelado: guia de 18 regras, verificadores por
AST, dataset de 20 PRs gerado por script e conferido regra a regra, prompts,
pré-registro e patch proposto.** `python -m pytest tests` passa: 810 testes, dos
quais 173 novos (a base subiu de 534 porque outras sessões acrescentaram testes
desde então).

| Item | Arquivo |
|---|---|
| Guia | `evaluation/guia_ficticio/guia-acme-py.md` |
| Catálogo (ids, famílias, padrões de citação) | `evaluation/guia_ficticio/catalogo.py` |
| Verificadores e `rotular_arquivo` | `evaluation/guia_ficticio/verificadores.py` |
| Blocos de código e gerador | `evaluation/guia_ficticio/blocos.py`, `gerar_dataset.py` |
| Dataset congelado | `evaluation/guia_ficticio/dataset.json` (+ `dataset.sha256`) |
| Prompts | `rag_reviewer/prompts/system_prompt_ficticio.txt`, `review_template_ficticio.txt` |
| Pré-registro (com hashes) | `docs/PREREGISTRO-GUIA-FICTICIO.md` |
| Patch proposto | `docs/PATCH-GUIA-FICTICIO.md` |
| Testes | `tests/unit/test_guia_ficticio.py` (148), `test_guia_ficticio_dataset.py` (25) |

## Fluxo

```
guia-acme-py.md ──► chunks (19) ──► nenhum | rag (8 de 19) | guia inteiro | oraculo
                                                   │
blocos.py ─► gerar_dataset.py ─► dataset.json ─────┤ (mesmos 20 PRs, mesmo prompt)
   marcadores V/H        │                         ▼
                         └─► verificadores.rotular_arquivo ─► gabarito
                              (falha se divergir do pretendido)
```

## Contagens reais (dataset congelado)

| | |
|---|---|
| PRs | 20 (16 com violação, 4 sem nenhuma: PR-017 a PR-020) |
| Arquivos | 29 (18 novos, 11 modificados; 2 modificados têm linhas removidas no patch) |
| PRs por nº de arquivos | 11 com 1, 9 com 2 |
| Linhas adicionadas | 1.057 (20 a 60 por arquivo, mediana 36; 335 em branco) |
| Positivas | 91 (8,6%) |
| Negativos difíceis | 58 (5,5%) |
| Demais negativos | 908 |
| Arquivos com violação | 23 de 29 (média de 3,1 regras distintas por arquivo, sobre os 29) |
| Regras por PR violador | de 3 a 10 |

| Regra | Seção | Positivas | Neg. difíceis |
|---|---|---:|---:|
| ACME-01 `sufixo_classe` | nomes | 5 | 3 |
| ACME-02 `prefixo_funcao` | nomes | 5 | 3 |
| ACME-03 `prefixo_booleano` | nomes | 5 | 3 |
| ACME-04 `prefixo_constante` | nomes | 5 | 3 |
| ACME-05 `prefixo_laco` | nomes | 5 | 3 |
| ACME-06 `max_parametros` | estrutura | 5 | 4 |
| ACME-07 `max_linhas_funcao` | estrutura | 5 | 3 |
| ACME-08 `max_returns` | estrutura | 6 | 3 |
| ACME-09 `proibido_getenv` | chamadas | 5 | 3 |
| ACME-10 `proibido_sleep` | chamadas | 5 | 3 |
| ACME-11 `fstring_proibida` | chamadas | 5 | 3 |
| ACME-12 `import_acme_core` | chamadas | 5 | 3 |
| ACME-13 `except_registro` | exceções | 5 | 5 |
| ACME-14 `excecao_heranca` | exceções | 5 | 4 |
| ACME-15 `cabecalho_modulo` | texto | 5 | 3 |
| ACME-16 `docstring_aspas` | texto | 5 | 3 |
| ACME-17 `comentario_pend` | texto | 5 | 3 |
| ACME-18 `linha_93` | texto | 5 | 3 |

Por seção (`regra` no dataset): nomes 25 positivas, texto 20, chamadas 20,
estrutura 16, exceções 10. A semente é 20261105; `--verificar` regenera o
dataset em memória e compara byte a byte (conferido com `PYTHONHASHSEED`
diferente).

## Como o guia foi escrito

1. Critérios: cada regra tem de (a) ser verificável por `ast`/`tokenize` ou
   regex sobre a linha, (b) ter um valor ou nome arbitrário (sufixo `Kit`, prefixo
   `fz_`, limite 13 e 93, `ac.registrar_falha`) e (c) dizer no próprio texto o
   que **não** é alcançado, para que o negativo difícil tenha resposta no guia.
2. Escrevi as 18 regras, em português, no formato da PEP 8: seção, enunciado
   `**Regra ACME-NN.**`, exemplo certo, exemplo errado. Cada regra é uma seção
   `###` de menos de 512 palavras, o que faz o chunker atual produzir exatamente
   um chunk por regra (19 chunks com a introdução; testado). O oráculo identifica
   o chunk pelo marcador `**Regra ACME-NN.**`, que não aparece em citações
   cruzadas.
3. Escrevi um verificador por regra e testei com 135 casos (positivos, negativos
   e negativos difíceis, como `os.environ["X"]`, `asyncio.sleep`, variável de
   compreensão sem `it_`, `import acme_core_extra`, docstring `"""` que não é
   docstring).
4. O gerador monta cada arquivo a partir de blocos de código marcados
   (`#~V:regra` para violação pretendida, `#~H:regra` para negativo difícil), roda
   `rotular_arquivo` e **falha** se o rótulo divergir do pretendido, se algo
   violar fora das linhas adicionadas, se uma linha violar duas regras, se um
   texto for positivo e negativo no mesmo arquivo ou se o Python for inválido.
   O gabarito gravado vem dos verificadores, não dos marcadores (testado: 5
   testes forçam a divergência e exigem a falha).
5. Os blocos de código (e, portanto, o conteúdo das violações) foram escritos por
   mim, uma vez, e ficam fixos em `blocos.py`; o script só escolhe variantes e
   substantivos com semente fixa. Não há LLM em tempo de geração.

## Por que as regras não devem estar no conhecimento do modelo

As regras são constantes e nomes de uma empresa inventada. Um revisor sem o guia
não tem como saber que classe termina em `Kit`, que a função pública começa com
`fz_`, que o limite é 13 linhas ou 93 colunas, que a substituta de `os.getenv`
é `ac.cfg.ler` ou que a raiz das exceções é `AcmeErro`. O guia não existe fora
deste repositório. Isso foi decidido por construção, não verificado por busca:
não procurei na web se algum guia real usa exatamente estas convenções.

Risco de o modelo acertar sem o guia, por regra (julgamento meu, a ser medido
pelo braço `nenhum`, não afirmado):

| Risco | Regras | Por quê |
|---|---|---|
| Baixo | 01, 02, 03, 04, 05, 12, 14, 15, 17 (`PEND`) | nomes e formatos sem correspondente convencional |
| Médio | 06, 07, 08, 09, 10, 13, 17 (`TODO`), 18 | "poucos parâmetros", "função curta", "um só return", "não bloquear com sleep", "não engolir exceção" e "linha curta" são conselhos comuns; o valor exato (3, 13, 2, 93) não é |
| Médio, em sentido contrário | 11, 16 | f-strings e docstrings com `"""` são o padrão (PEP 257, Black); sem o guia o modelo deve achar o código normal, e com texto parcial pode inverter |

A verificação prevista no pré-registro (Cobertura do braço `nenhum` por regra,
corte em 0,5) mede isso e separa as regras "inferíveis".

## Limites

- **[WARNING] Regras de baixo nível favorecem a verificação simples.** Prefixos,
  contagens e nomes proibidos são os casos mais fáceis de verificar e de aplicar
  com o texto à frente. Um bom resultado do `rag` não prova nada sobre normas
  interpretativas de um guia real (clareza, nomes significativos, arquitetura).
- **[WARNING] O modelo pode inferir regras plausíveis.** Ver a tabela de risco.
  O limite por regra de 0,5 de Cobertura em `nenhum` é arbitrário; o pré-registro
  pede a análise com e sem as regras inferíveis.
- **[WARNING] A recuperação é fácil.** São 19 chunks e o `rag` recebe 8 (42%).
  Uma recuperação ruim quase não consegue perder a regra certa, então `rag` e
  `oraculo` devem ficar próximos. O guia inteiro custa cerca de 3 mil tokens
  contra 10 mil da PEP 8, então o braço `guia-inteiro` é barato e provavelmente
  igual ou melhor que o `rag`: isso diz que, para corpus pequeno, recuperar é
  dispensável, não que seja para corpus grande.
- **[WARNING] O limiar de similaridade (`SCORE_THRESHOLD=0,55`) foi calibrado para
  a PEP 8 em inglês.** O guia e as mensagens do código são em português. Pode zerar
  o contexto de muitos arquivos no braço `rag`. A verificação é sem LLM e deve vir
  antes de gastar cota; o pré-registro traz uma regra de contingência proposta que
  o autor precisa confirmar.
- **[INFO] Código sintético de gerador.** Vocabulário de 36 substantivos, estrutura
  repetitiva, 86% das linhas são negativos comuns. Os negativos difíceis foram
  desenhados por quem desenhou as regras (eu). Alguns são a forma correta da
  própria regra (por exemplo, `for it_registro in registros:`), que só "imita" a
  violação por ser a linha candidata; outros são formas fora do alcance (método
  em classe para ACME-02, `os.environ["X"]` para ACME-09).
- **[INFO] ACME-15 depende do arquivo inteiro.** O positivo é a primeira linha de
  um arquivo novo; na variante "sem cabeçalho", a linha rotulada é a docstring do
  módulo, e o modelo precisa dizer que falta o cabeçalho citando essa linha. É a
  regra mais difícil de localizar; só existe em arquivo novo (5 positivas em 5
  arquivos).
- **[INFO] Ruído de PEP 8.** O código foi escrito para seguir a PEP 8, exceto onde o
  guia manda diferente (`'''`, 80 a 93 colunas, `...Erro`). Uma checagem informativa
  com ruff (E, W, N, F, sem E501 e N818) acusou 4 achados em 1.057 linhas: 3 nomes
  indefinidos de propósito (`Base`, `abrir`) e 1 variável local em maiúsculas, que
  é o negativo difícil de ACME-04. Um revisor que cobre a PEP 8
  por hábito pode gerar FPs; no `nenhum` isso é parte do que se mede.
- **[INFO] Uma repetição por braço e 20 PRs.** O bootstrap mede amostragem de
  PRs, não variância do LLM; de 5 positivas por regra, o resultado por regra é
  indicação.
- **[INFO] Os 91 positivos não foram revisados por humano além do autor do
  gerador.** O que os valida é a concordância entre o marcador pretendido e o
  verificador, e ambos foram escritos por mim.

## O que falta fazer (da sessão principal)

1. Aplicar `docs/PATCH-GUIA-FICTICIO.md` (`--prompts ficticio`, `--corpus`,
   `--catalogo`, catálogo do oráculo, fingerprint, padrões de citação). Sem ele,
   três dos quatro braços usariam o corpus errado ou contexto vazio sem aviso. O
   trecho de `bracos.py` foi exercitado em memória (oráculo do guia escolhe
   exatamente o chunk da regra, e fica vazio com o catálogo antigo); os de
   `run_evaluation.py` e `metrics.py` não foram aplicados nem executados.
2. Indexar o guia em coleção própria: `python -m indexer.index_pipeline
   --docs-dir evaluation/guia_ficticio --collection acme_chunks --recreate`.
3. Rodar a recuperação sem LLM sobre o dataset e decidir o limiar (ver acima).
   O resultado do run não grava os chunks recuperados, então as métricas de
   recuperação do pré-registro pedem um script pequeno, que não escrevi.
4. Conferir o pré-registro e os hashes, rodar os quatro braços e
   `scripts.comparar_bracos` (comandos no patch).

## Resultados (2026-11-06 e 2026-11-07, sessão principal)

Registrado depois de rodar os quatro braços (`nenhum` e `guia-inteiro` em 2026-11-06; `oraculo` e `rag` em 2026-11-07; 20 PRs, 29 arquivos, `qwen/qwen3.8-27b`, temperatura 0, `max_tokens` 900, uma repetição). Nenhum prompt, regra, rótulo ou métrica foi alterado entre os braços.

| Braço | Precision | Recall | F1 | Arquivo |
|---|---|---|---|---|
| `nenhum` | 0,0000 | 0,0000 | 0,0000 | `evaluation/guia_ficticio/results_nenhum.json` |
| `guia-inteiro` | 0,7609 (IC95% 0,622 a 0,871) | 0,7692 (0,658 a 0,876) | 0,7650 (0,658 a 0,852) | `evaluation/guia_ficticio/results_guia_inteiro.json` |
| `oraculo` | 0,9518 (0,891 a 1,000) | 0,8681 (0,772 a 0,954) | 0,9080 (0,831 a 0,969) | `evaluation/guia_ficticio/results_oraculo.json` |
| `rag` | 0,8615 (0,735 a 0,947) | 0,6154 (0,491 a 0,738) | 0,7179 (0,606 a 0,809) | `evaluation/guia_ficticio/results_rag.json` |

Gate de PR: `guia-inteiro` TP 16, FP 3, TN 1; `oraculo` TP 16, TN 4; `rag` TP 16, FP 3, TN 1 (nenhum FN em nenhum braço). Todas as chamadas dos três braços com guia terminaram com `finish_reason=stop`. Nenhum 429 de cota diária; houve 429 de tokens de saída por minuto, resolvidos pela espera do cliente.

Comparações pareadas por PR (`python -m scripts.comparar_bracos`, 10 mil reamostras, semente 20261105; diferença do primeiro braço menos o segundo, IC95%):

| Comparação | Precision | Recall | F1 |
|---|---|---|---|
| `rag` menos `guia-inteiro` (H3 com sinal invertido) | +0,1007 (0,031 a 0,170) | −0,1538 (−0,286 a −0,041) | −0,0471 (−0,151 a 0,046) |
| `rag` menos `oraculo` (H2 com sinal invertido) | −0,0903 (−0,220 a 0,011) | −0,2527 (−0,386 a −0,139) | −0,1901 (−0,307 a −0,101) |
| `nenhum` menos `rag` | −0,8615 | −0,6154 | −0,7179 (−0,809 a −0,606) |

Leitura (indício, não prova: 20 PRs sintéticos, uma repetição): em relação ao guia inteiro, o `rag` ganha precision e perde recall, e a diferença de F1 fica dentro do ruído (o IC cruza zero). Em relação ao `oraculo`, o `rag` perde em F1 com o IC fora de zero, o que indica perda na recuperação das normas corretas. O padrão (mais precision, menos recall, F1 sem ganho claro) é o mesmo observado na PEP 8. Causas não foram testadas.

**O zero do `nenhum` é detecção ausente, não artefato de métrica.** Nas 29 chamadas o modelo devolveu `{"violations": []}` (11 tokens, 22 caracteres); das 1.057 linhas, 966 deram TN e 91 deram FN, nenhuma foi sinalizada. O `--catalogo pep8` registrado na configuração só afeta o braço `oraculo` e não interfere aqui.

Consequências para a leitura (declarar na monografia):
- **Piso trivial.** O prompt do guia manda comentar só violações do Guia ACME-Py e "não inventar regras". Sem o guia no contexto, o modelo obedece e não comenta nada. A diferença entre `guia-inteiro` e `nenhum` (cerca de +0,77 em F1) mede em grande parte o cumprimento da instrução, não o ganho de recuperar. H1 (`rag` menos `nenhum`) será positiva quase por construção e não deve ser apresentada como evidência forte do RAG.
- **Verificação de conhecimento prévio fraca.** O pré-registro (seção 7) declara "inferível sem o guia" uma regra com Recall do `nenhum` de pelo menos 0,5. Aqui nenhuma regra chega perto (Recall 0 nas 18), mas o resultado não distingue "o modelo não conhece a regra" de "o modelo obedeceu à instrução de ignorar o que não está no guia". Dizer isso como limite.
- **Comparações informativas:** H2 (`oraculo` menos `rag`) e H3 (`guia-inteiro` menos `rag`).
- Não é possível reabrir o prompt do `nenhum` agora (pré-registro, seção de regras: nada muda depois de ver resultado). Qualquer variante sem a regra de ignorar é análise nova, rotulada como exploratória.

## Verificação

`python -m pytest tests` (810 passados). `python -m
evaluation.guia_ficticio.gerar_dataset --verificar` imprime
`OK: dataset.json identico ao regenerado`. Nenhum arquivo existente foi editado;
só foram criados os listados na primeira tabela, mais este relatório, o patch e o
pré-registro.
