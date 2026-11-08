# Pré-registro da comparação justa (2026-11-05)

Escrito antes de qualquer rodada nova. Os resultados serão reportados quaisquer que sejam; nenhum braço, prompt ou métrica será alterado depois de ver os números de um braço.

## Pergunta

O que o contexto normativo acrescenta a um LLM que já conhece a PEP 8, quando o prompt é o mesmo em todos os braços? (A comparação anterior, `results_realista_r3.json` contra `results_realista_sem_rag_r3.json`, tem prompts que diferem em três pontos: a seção de trechos, a frase "fornecidas como contexto" e a regra de ignorar o que não está no contexto.)

## Fixos em todos os braços

- Modelo `qwen/qwen3.8-27b` na Groq, temperatura 0,0, `max_tokens` 900, uma repetição, chamada por arquivo.
- Modo de raciocínio: parâmetro não enviado (padrão da API), como nas rodadas 1 a 3. Cada chamada é registrada (`--log-chamadas`): `finish_reason`, tokens, campo de raciocínio. Respostas com `finish_reason=length` são mantidas como saíram (com a recuperação de JSON truncado do `LLMClient`) e contadas; não se repete chamada para "consertá-las".
- Prompt neutro (`system_prompt_neutro.txt`, `review_template_neutro.txt`), idêntico nos braços 0, 2, 3 e 4; o bloco de trechos só existe quando há contexto.
- Conjunto de desenvolvimento: `evaluation/dataset/pilot_dataset.json` (25 PRs, 905 linhas). Conjunto de teste novo: ver `docs/PREREGISTRO-TESTE-REAL.md` (a ser criado pela tarefa do conjunto real), rodado uma única vez por braço, sem ajuste posterior.

## Braços

| Braço | Comando | Contexto |
|---|---|---|
| 0 | `--braco nenhum --prompts neutro` | nenhum |
| 2 | `--braco pep8-inteira --prompts neutro` | os 43 chunks da PEP 8 (~10 mil tokens). **RETIRADO em 2026-11-06, ver Emenda 1** |
| 3 | `--braco oraculo --prompts neutro` | só os chunks que carregam o enunciado das normas rotuladas no arquivo |
| 4 | `--braco rag --prompts neutro` | 8 chunks recuperados (busca híbrida, produção) |
| 1 (já existe) | rodada 3 | 8 chunks recuperados, prompt de produção |

O oráculo é um limite superior da recuperação, não um sistema realizável: ele usa o gabarito para escolher o contexto. Arquivo sem violação rotulada recebe contexto vazio, o que o torna igual ao braço 0 nesses arquivos.

## Emenda 1 (2026-11-06): braço 2 retirado

Decisão do autor, tomada antes de qualquer execução do braço 2 e sem ter visto resultado dele. Motivo: custo. O braço consome cerca de 13 mil tokens por arquivo (35 arquivos no desenvolvimento e 33 no teste real, cerca de 885 mil tokens no total), e a cota diária da Groq é de 200 mil tokens: o braço sozinho tomaria cerca de 5 dias, e o prazo para a entrega (cerca de 2 semanas, com nova rodada de correção da orientadora) não comporta. A API também reporta limite de 8.000 tokens por minuto, o que pode recusar chamadas desse tamanho.

Consequências a declarar na monografia:
- Não foi medido o RAG contra a PEP 8 inteira no contexto. A pergunta "por que RAG se o manual cabe no prompt?" fica respondida só por argumento de custo e escala, não por dados, e isso é limitação.
- Os braços 0, 3, 4 e 1 e o conjunto de teste real não mudam. Nenhum braço, prompt ou métrica foi alterado depois de ver resultados.
- O braço equivalente no guia fictício (guia inteiro no contexto, guia pequeno de cerca de 3 mil tokens) segue previsto em `docs/PREREGISTRO-GUIA-FICTICIO.md` e dá evidência parcial para guias pequenos.

## Métricas e análise

- Primárias: Precisão, Cobertura e F1 por linha, e precisão da referência normativa.
- Incerteza: bootstrap pareado com reamostragem de PRs (`python -m scripts.comparar_bracos`, 10 mil reamostras, semente 20261105). Intervalos de 95%. Sem teste sobre linhas, que não são independentes.
- Leitura pré-definida: uma diferença só é descrita como diferença se o intervalo de 95% da diferença pareada exclui zero; caso contrário, "dentro da incerteza da amostra".
- Nenhuma métrica nova será acrescentada depois dos resultados. O que não estiver aqui é exploratório e será dito.

## Limites conhecidos

- Uma repetição por braço: o bootstrap mede a incerteza por amostragem de PRs, não a variância entre repetições do LLM.
- 25 PRs, 4 a 7 linhas positivas por norma: resultados por norma são indicações.
- Os 25 PRs foram usados no desenvolvimento do sistema (vazamento); o conjunto de teste novo existe para isso.
- Cota da Groq: o braço 2 consome cerca de 11 mil tokens de entrada por arquivo (35 arquivos); pode exigir mais de um dia, e o checkpoint retoma a execução.
