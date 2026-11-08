## Guia de Estilo ACME-Py

Este documento reúne as convenções de código Python da ACME Sistemas. Ele
vale para todo repositório da empresa e, em caso de conflito com qualquer
outro guia de estilo, prevalece. As regras abaixo são verificadas na revisão
de Pull Requests, uma a uma, pelo código ACME-NN que as identifica.

Cada regra tem um enunciado, um exemplo certo e um exemplo errado. Onde o
guia diz que algo é permitido, isso vale sem ressalva. O que o guia não
menciona não é objeto de revisão.

## 1. Nomes

### ACME-01. Sufixo Kit nas classes

**Regra ACME-01.** O nome de toda classe que não seja uma exceção termina em
`Kit`. Classes não públicas (nome com `_` inicial) seguem a mesma regra.
Exceções têm a regra própria ACME-14 e ficam fora desta.

Certo:

```python
class PedidoKit:
    '''Agrupa o estado de um pedido.'''
```

Errado:

```python
class Pedido:
    '''Agrupa o estado de um pedido.'''
```

### ACME-02. Prefixo fz_ nas funções públicas de módulo

**Regra ACME-02.** Toda função definida diretamente no nível do módulo cujo
nome não começa com `_` começa com `fz_`. Métodos de classe e funções
aninhadas em outras funções não são alcançados por esta regra, e funções
com nome iniciado por `_` também não.

Certo:

```python
def fz_somar_itens(itens):
    '''Soma os itens.'''
```

Errado:

```python
def somar_itens(itens):
    '''Soma os itens.'''
```

### ACME-03. Prefixo eh_ nos nomes de booleanos literais

**Regra ACME-03.** Todo nome atribuído diretamente a um literal `True` ou
`False` começa com `eh_` (ou `_eh_`). Vale em qualquer escopo. A regra
alcança apenas atribuição de nome simples a um literal booleano: atributos
(`self.x = True`), parâmetros com valor padrão, listas de booleanos e
expressões que resultam em booleano não são alcançados.

Certo:

```python
eh_ativo = True
```

Errado:

```python
ativo = True
```

### ACME-04. Prefixo K_ nas constantes de módulo

**Regra ACME-04.** Todo nome em maiúsculas atribuído no nível do módulo
começa com `K_`. Constantes definidas dentro de funções ou no corpo de
classes não são alcançadas pela regra.

Certo:

```python
K_MAX_TENTATIVAS = 4
```

Errado:

```python
MAX_TENTATIVAS = 4
```

### ACME-05. Prefixo it_ nas variáveis de laço for

**Regra ACME-05.** Todo nome usado como alvo de um laço `for` (inclusive
dentro de tuplas) começa com `it_`. O nome `_` é permitido. Variáveis de
compreensões de lista, de conjunto, de dicionário e de geradores não são
alcançadas.

Certo:

```python
for it_linha in linhas:
    total += it_linha.valor
```

Errado:

```python
for linha in linhas:
    total += linha.valor
```

## 2. Estrutura

### ACME-06. No máximo 3 parâmetros por função

**Regra ACME-06.** Uma função ou método recebe no máximo 3 parâmetros. Contam
todos (posicionais, só por nome, `*args` e `**kwargs`), exceto `self` e
`cls`. A linha que viola é a do `def`.

Certo:

```python
def fz_montar(base, taxa, prazo):
    '''Monta o valor final.'''
```

Errado:

```python
def fz_montar(base, taxa, prazo, desconto):
    '''Monta o valor final.'''
```

### ACME-07. No máximo 13 linhas por função

**Regra ACME-07.** Uma função ou método ocupa no máximo 13 linhas, contadas
da linha do `def` à última linha do corpo, com docstring e linhas em branco
internas incluídas. Uma função aninhada conta também para a função externa.
A linha que viola é a do `def`.

Certo: uma função de 13 linhas ou menos.

Errado: uma função que ocupa 14 linhas ou mais.

### ACME-08. No máximo 2 return por função

**Regra ACME-08.** Uma função tem no máximo 2 instruções `return` no próprio
corpo. Os `return` de funções aninhadas contam só para elas. A linha que
viola é a do terceiro `return` e de cada `return` seguinte.

Certo:

```python
def fz_faixa(valor):
    '''Classifica o valor.'''
    if valor < 10:
        return "baixa"
    return "alta"
```

Errado:

```python
def fz_faixa(valor):
    '''Classifica o valor.'''
    if valor < 10:
        return "baixa"
    if valor < 100:
        return "media"
    return "alta"
```

## 3. Chamadas e importações

### ACME-09. Proibido os.getenv e os.environ.get

**Regra ACME-09.** As chamadas `os.getenv(...)` e `os.environ.get(...)` são
proibidas. A configuração se lê com `ac.cfg.ler("CHAVE")`. A forma de
subscrito `os.environ["CHAVE"]` e as demais funções do módulo `os` são
permitidas.

Certo:

```python
token = ac.cfg.ler("TOKEN_API")
```

Errado:

```python
token = os.getenv("TOKEN_API")
```

### ACME-10. Proibido time.sleep

**Regra ACME-10.** A chamada `time.sleep(...)` é proibida. A espera se faz com
`ac.pausa.esperar(...)`. `asyncio.sleep` e as demais funções do módulo
`time` são permitidas.

Certo:

```python
ac.pausa.esperar(2)
```

Errado:

```python
time.sleep(2)
```

### ACME-11. Proibido f-string

**Regra ACME-11.** Strings formatadas com prefixo `f` são proibidas. A
formatação usa `str.format`. Uma string comum que contém chaves, sem o
prefixo `f`, é permitida.

Certo:

```python
texto = "pedido {} confirmado".format(numero)
```

Errado:

```python
texto = f"pedido {numero} confirmado"
```

### ACME-12. Importação de acme_core só como ac

**Regra ACME-12.** O pacote interno `acme_core` é importado apenas na forma
`import acme_core as ac`. Qualquer `from acme_core import ...`, qualquer
`from acme_core.sub import ...` e o `import acme_core` sem o apelido `ac`
são proibidos. Módulos de outros nomes, mesmo que comecem por `acme_core`,
não são alcançados.

Certo:

```python
import acme_core as ac
```

Errado:

```python
from acme_core import cfg
```

## 4. Exceções

### ACME-13. Todo except começa registrando a falha

**Regra ACME-13.** A primeira instrução do corpo de todo `except` é uma
chamada a `ac.registrar_falha(...)` ou um `raise`. Qualquer outra primeira
instrução, inclusive `logging` e `pass`, viola. A linha que viola é a do
`except`.

Certo:

```python
except KeyError as erro:
    ac.registrar_falha(erro)
    return None
```

Errado:

```python
except KeyError:
    return None
```

### ACME-14. Exceções terminam em Erro e herdam de AcmeErro

**Regra ACME-14.** Uma classe é tratada como exceção se o nome termina em
`Erro`, se herda de uma classe cujo nome termina em `Erro` ou se herda de
uma exceção embutida (`Exception`, `ValueError` e semelhantes, nomes
terminados em `Error`). Toda exceção própria tem o nome
terminado em `Erro` e herda de `ac.AcmeErro` ou de outra classe cujo nome
termina em `Erro`. A própria `AcmeErro` é isenta. A linha que viola é a do
`class`.

Certo:

```python
class PagamentoRecusadoErro(ac.AcmeErro):
    '''Pagamento recusado.'''
```

Errado:

```python
class PagamentoRecusado(Exception):
    '''Pagamento recusado.'''
```

## 5. Cabeçalho, documentação e layout

### ACME-15. Cabeçalho de módulo na primeira linha

**Regra ACME-15.** A primeira linha de todo arquivo `.py` é exatamente
`#:: acme-py :: equipe`, onde `equipe` é um identificador em minúsculas,
dígitos e `_`, começando por letra. Um comentário parecido em outra linha
que não a primeira não é alcançado. A linha que viola é a primeira.

Certo:

```python
#:: acme-py :: cobranca
'''Cobrança de pedidos.'''
```

Errado:

```python
'''Cobrança de pedidos.'''
```

### ACME-16. Docstrings com aspas simples triplas

**Regra ACME-16.** Toda docstring de módulo, classe, função ou método usa
aspas simples triplas (`'''`). As aspas duplas triplas e as aspas simples ou
duplas comuns violam. Uma string entre aspas duplas triplas que não é a
docstring (por exemplo, atribuída a uma variável) é permitida. A linha que
viola é a que abre a docstring.

Certo:

```python
def fz_dobrar(valor):
    '''Dobra o valor.'''
```

Errado:

```python
def fz_dobrar(valor):
    """Dobra o valor."""
```

### ACME-17. Pendências com PEND e número de chamado

**Regra ACME-17.** Pendências em comentário usam `# PEND[ACME-<número>] texto`,
com número de 3 a 5 dígitos. Comentários que começam com `TODO`, `FIXME` ou
`XXX` e comentários que começam com `PEND` fora desse formato violam. Um
`TODO` em letras maiúsculas dentro de uma string não é comentário.

Certo:

```python
# PEND[ACME-4172] trocar o limite fixo
```

Errado:

```python
# TODO trocar o limite fixo
```

### ACME-18. Linhas de até 93 colunas

**Regra ACME-18.** Nenhuma linha passa de 93 caracteres. Isso vale para
código, comentários, docstrings e strings. Uma linha de 80 a 93 caracteres
está dentro do guia.

Certo: uma linha de até 93 caracteres.

Errado: uma linha de 94 caracteres ou mais.
