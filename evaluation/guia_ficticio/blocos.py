"""Biblioteca de blocos de codigo do gerador do dataset do guia ficticio.

Cada bloco e um trecho de Python escrito para ser limpo em relacao as 18 regras
do Guia ACME-Py, exceto onde a violacao e inserida de proposito. As linhas
carregam marcadores no fim:

    #~V:<regra>   a linha viola <regra> (positiva)
    #~H:<regra>   a linha imita uma violacao de <regra> e nao viola (negativo dificil)

O gerador remove os marcadores, monta o arquivo e confere o resultado com os
verificadores (`verificadores.rotular_arquivo`): qualquer divergencia entre o
marcador e o verificador derruba a geracao.

Nos modelos, `@n@`, `@N@` e `@U@` sao um substantivo em minuscula, com inicial
maiuscula e em maiuscula; `@m@`/`@M@` um segundo substantivo; `@num@` um
numero de chamado de 3 a 5 digitos. Nenhuma f-string e usada no codigo gerado.
"""
from __future__ import annotations

import random
import textwrap
from collections.abc import Callable
from dataclasses import dataclass

VOCAB = [
    "pedido", "cliente", "fatura", "estoque", "frete", "cupom", "parcela", "lote",
    "remessa", "fornecedor", "relatorio", "agenda", "sessao", "fila", "tarefa",
    "alerta", "indice", "catalogo", "pacote", "reserva", "conta", "extrato",
    "tarifa", "entrega", "carrinho", "desconto", "produto", "turno", "rota",
    "evento", "contrato", "recibo", "filial", "estorno", "cotacao", "auditoria",
]

EQUIPES = [
    "cobranca", "logistica", "estoque", "vendas", "suporte", "fiscal", "financeiro",
    "plataforma", "relatorios", "atendimento", "compras", "operacoes",
]

_PALAVRAS = [
    "nao", "foi", "possivel", "concluir", "a", "operacao", "porque", "o", "servico",
    "externo", "respondeu", "fora", "do", "prazo", "combinado", "com", "equipe",
    "responsavel", "e", "os", "dados", "enviados", "ficam", "guardados", "ate",
    "nova", "tentativa", "automatica", "no", "proximo", "ciclo", "de", "revisao",
]
_FINAIS = {2: " a", 3: " de", 4: " das", 5: " para", 6: " nesta", 7: " quando"}


@dataclass
class Frag:
    """Um trecho de codigo (com marcadores) e os imports que ele exige."""

    linhas: list[str]
    precisa: tuple[str, ...] = ()
    antes: list[str] | None = None
    """Versao anterior do trecho (edicao em arquivo modificado); None = insercao."""

    sep: int = 2
    """Linhas em branco antes do trecho."""


@dataclass(frozen=True)
class Tpl:
    texto: str
    precisa: tuple[str, ...] = ()
    antes: str | None = None


class Ctx:
    """Estado de um arquivo: gerador aleatorio proprio e substantivos sem repeticao."""

    def __init__(self, rng: random.Random) -> None:
        self.rng = rng
        self._nomes = rng.sample(VOCAB, len(VOCAB))
        self._i = 0

    def noun(self) -> str:
        nome = self._nomes[self._i]
        self._i += 1
        return nome

    def num(self) -> str:
        return str(self.rng.randint(100, 99999))


def _subst(texto: str, n: str, m: str, num: str) -> list[str]:
    texto = textwrap.dedent(texto).strip("\n")
    for chave, valor in (
        ("@n@", n), ("@N@", n.capitalize()), ("@U@", n.upper()),
        ("@m@", m), ("@M@", m.capitalize()), ("@num@", num),
    ):
        texto = texto.replace(chave, valor)
    return texto.split("\n")


def instanciar(ctx: Ctx, item: Tpl | Callable[[Ctx], Frag]) -> Frag:
    if callable(item):
        return item(ctx)
    n = ctx.noun()
    m = ctx.noun() if ("@m@" in item.texto or "@M@" in item.texto) else ""
    num = ctx.num()
    return Frag(
        linhas=_subst(item.texto, n, m, num),
        precisa=item.precisa,
        antes=_subst(item.antes, n, m, num) if item.antes is not None else None,
    )


_FRASES = [
    "o servico externo nao respondeu no prazo combinado",
    "os dados enviados ficam guardados ate a proxima tentativa",
    "a equipe responsavel recebe um aviso a cada falha",
    "nenhuma alteracao e gravada antes da confirmacao",
    "o processamento continua no proximo ciclo de revisao",
    "o registro volta para a fila quando o limite e atingido",
    "a operacao so termina depois que todos os itens forem lidos",
    "valores acima do teto exigem a aprovacao do financeiro",
]


def texto_com_tamanho(rng: random.Random, tamanho: int) -> str:
    """Texto ASCII de exatamente `tamanho` caracteres: frases comuns e, no fim, palavras."""
    frases = rng.sample(_FRASES, len(_FRASES))
    atual = frases[0]
    for frase in frases[1:]:
        if len(atual) + 2 + len(frase) <= tamanho - 8:
            atual += ", " + frase
    while len(atual) < tamanho:
        faltam = tamanho - len(atual)
        if faltam <= 7:
            atual += _FINAIS[faltam]
            break
        palavra = rng.choice(_PALAVRAS)
        resto = faltam - (len(palavra) + 1)
        if resto == 0 or resto >= 2:
            atual += " " + palavra
    return atual[:tamanho]


# -- fillers: codigo limpo, sem marcador ------------------------------------------------

AC = "import acme_core as ac"

FILLERS: list[Tpl] = [
    Tpl("""
        def fz_total_@n@(valores, taxa):
            '''Soma os valores de @n@ e aplica a taxa.'''
            soma = 0
            for it_valor in valores:
                soma += it_valor
            return soma * (1 + taxa)
    """),
    Tpl("""
        class @N@Kit:
            '''Guarda o estado de @n@.'''

            def __init__(self, nome, limite):
                self.nome = nome
                self.limite = limite
                self.itens = []

            def adicionar(self, item):
                '''Acrescenta um item se houver espaco.'''
                if len(self.itens) >= self.limite:
                    return False
                self.itens.append(item)
                return True
    """),
    Tpl("""
        # limite e prefixo usados nas rotinas de @n@
        K_LIMITE_@U@ = 5
        K_PREFIXO_@U@ = "@n@-"
    """),
    Tpl("""
        def fz_filtrar_@n@(registros, minimo):
            '''Mantem so os registros de @n@ acima do minimo.'''
            return [reg for reg in registros if reg.valor >= minimo]
    """),
    Tpl("""
        def fz_ler_limite_@n@():
            '''Le o limite configurado para @n@.'''
            bruto = ac.cfg.ler("LIMITE_@U@")
            return int(bruto or 0)
    """, (AC,)),
    Tpl("""
        def fz_converter_@n@(texto):
            '''Converte o texto de @n@ em inteiro.'''
            try:
                return int(texto)
            except ValueError as erro:
                ac.registrar_falha(erro)
                return 0
    """, (AC,)),
    Tpl("""
        class @N@Erro(ac.AcmeErro):
            '''Falha ao processar @n@.'''
    """, (AC,)),
    Tpl("""
        def fz_rotulo_@n@(codigo, serie):
            '''Monta o rotulo de @n@.'''
            return "@n@-{}-{}".format(codigo, serie)
    """),
    Tpl("""
        def fz_indexar_@n@(registros):
            '''Indexa os registros de @n@ pelo codigo.'''
            indice = {}
            for it_reg in registros:
                indice[it_reg.codigo] = it_reg
            return indice
    """),
    Tpl("""
        def fz_limite_@n@():
            '''Limite fixo de @n@.'''
            # PEND[ACME-@num@] ler o limite da configuracao
            return 40
    """),
    Tpl("""
        def _normalizar_@n@(texto):
            '''Normaliza o texto de @n@.'''
            return texto.strip().lower()
    """),
    Tpl("""
        async def fz_buscar_@n@(cliente, codigo):
            '''Busca @n@ no servico remoto.'''
            resposta = await cliente.obter(codigo)
            return resposta.corpo
    """),
]

# -- positivos e negativos dificeis ------------------------------------------------------

POS: dict[str, list[Tpl | Callable[[Ctx], Frag]]] = {}
HN: dict[str, list[Tpl | Callable[[Ctx], Frag]]] = {}
EDICOES: dict[str, Tpl] = {}

# ACME-01 sufixo_classe
POS["sufixo_classe"] = [
    Tpl("""
        class @N@:  #~V:sufixo_classe
            '''Guarda o estado de @n@.'''

            def __init__(self, codigo):
                self.codigo = codigo
    """),
    Tpl("""
        class _@N@Cache:  #~V:sufixo_classe
            '''Cache local de @n@.'''

            def __init__(self):
                self.dados = {}
    """),
    Tpl("""
        class @N@Servico(Base):  #~V:sufixo_classe
            '''Servico de @n@.'''

            def executar(self, entrada):
                return entrada
    """),
    Tpl("""
        class Kit@N@:  #~V:sufixo_classe
            '''Conjunto de @n@.'''

            itens = []
    """),
    Tpl("""
        class @N@Kits:  #~V:sufixo_classe
            '''Colecao de @n@.'''

            def __len__(self):
                return 0
    """),
    Tpl("""
        class @N@Modelo(object):  #~V:sufixo_classe
            '''Modelo de @n@.'''

            def __init__(self, @m@):
                self.@m@ = @m@
    """),
]
HN["sufixo_classe"] = [
    Tpl("""
        class Falha@N@Erro(ac.AcmeErro):  #~H:sufixo_classe
            '''Falha ao processar @n@.'''
    """, (AC,)),
    Tpl("""
        class _@N@Kit(Base):  #~H:sufixo_classe
            '''Estado interno de @n@.'''

            def __init__(self):
                self.fila = []
    """),
    Tpl("""
        def fz_exemplo_@n@():
            '''Devolve um texto de exemplo.'''
            return "class @N@: pass"  #~H:sufixo_classe
    """),
]

# ACME-02 prefixo_funcao
POS["prefixo_funcao"] = [
    Tpl("""
        def calcular_@n@(valores):  #~V:prefixo_funcao
            '''Soma os valores de @n@.'''
            return sum(valores)
    """),
    Tpl("""
        def obter_@n@(codigo):  #~V:prefixo_funcao
            '''Normaliza o codigo de @n@.'''
            return codigo.strip()
    """),
    Tpl("""
        async def carregar_@n@(cliente):  #~V:prefixo_funcao
            '''Carrega @n@ do servico remoto.'''
            resposta = await cliente.obter("@n@")
            return resposta.corpo
    """),
    Tpl("""
        def @n@_total(itens):  #~V:prefixo_funcao
            '''Conta os itens de @n@.'''
            return len(itens)
    """),
    Tpl("""
        def validar_@n@(registro):  #~V:prefixo_funcao
            '''Valida o registro de @n@.'''
            if registro is None:
                raise ValueError("@n@ vazio")
            return registro
    """),
    Tpl("""
        def executar_@n@():  #~V:prefixo_funcao
            '''Executa a rotina de @n@.'''
            return 0
    """),
]
HN["prefixo_funcao"] = [
    Tpl("""
        def _@n@_interno(valor):  #~H:prefixo_funcao
            '''Auxiliar interno de @n@.'''
            return valor + 1
    """),
    Tpl("""
        class @N@Kit:
            '''Resume @n@.'''

            def total(self, itens):  #~H:prefixo_funcao
                '''Soma os itens.'''
                return sum(itens)
    """),
    Tpl("""
        def fz_compor_@n@(base):
            '''Compoe o valor de @n@.'''

            def passo(valor):  #~H:prefixo_funcao
                return valor + base

            return passo
    """),
]
EDICOES["prefixo_funcao"] = Tpl(
    """
        def calcular_@n@(valores):  #~V:prefixo_funcao
            '''Soma os valores de @n@.'''
            return sum(valores)
    """,
    antes="""
        def fz_calcular_@n@(valores):
            '''Soma os valores de @n@.'''
            return sum(valores)
    """,
)

# ACME-03 prefixo_booleano
POS["prefixo_booleano"] = [
    Tpl("""
        def fz_ativar_@n@(@m@):
            '''Marca @n@ como ativo.'''
            ativo_@n@ = True  #~V:prefixo_booleano
            @m@.estado = ativo_@n@
            return @m@
    """),
    Tpl("""
        def fz_reiniciar_@n@(@m@):
            '''Reinicia o estado de @n@.'''
            pronto_@n@ = False  #~V:prefixo_booleano
            @m@.pronto = pronto_@n@
            return @m@
    """),
    Tpl("""
        def fz_arquivar_@n@(@m@):
            '''Arquiva @n@.'''
            arquivado_@n@: bool = False  #~V:prefixo_booleano
            @m@.arquivado = arquivado_@n@
            return @m@
    """),
    Tpl("""
        # chave de @n@ ligada por padrao
        habilitado_@n@ = True  #~V:prefixo_booleano
    """),
    Tpl("""
        class @N@Kit:
            '''Opcoes de @n@.'''

            visivel_@n@ = True  #~V:prefixo_booleano
    """),
    Tpl("""
        def fz_fechar_@n@(@m@):
            '''Fecha @n@ quando nao ha itens.'''
            concluido_@n@ = False  #~V:prefixo_booleano
            if not @m@.itens:
                concluido_@n@ = bool(@m@)
            return concluido_@n@
    """),
]
HN["prefixo_booleano"] = [
    Tpl("""
        def fz_ativar_@n@(@m@):
            '''Marca @n@ como ativo.'''
            eh_ativo_@n@ = True  #~H:prefixo_booleano
            @m@.estado = eh_ativo_@n@
            return @m@
    """),
    Tpl("""
        class @N@Kit:
            '''Estado de @n@.'''

            def __init__(self):
                self.ativo = True  #~H:prefixo_booleano
                self.itens = []
    """),
    Tpl("""
        def fz_filtrar_@n@(registros, ativos=True):  #~H:prefixo_booleano
            '''Filtra os registros de @n@ pelo estado.'''
            return [reg for reg in registros if reg.ativo == ativos]
    """),
    Tpl("""
        def fz_marcar_@n@(@m@):
            '''Marca @n@ conforme o saldo.'''
            ativo_@n@ = @m@.saldo > 0  #~H:prefixo_booleano
            flags_@n@ = [True, False]  #~H:prefixo_booleano
            return ativo_@n@, flags_@n@
    """),
]

# ACME-04 prefixo_constante
POS["prefixo_constante"] = [
    Tpl("""
        # limite usado nas rotinas de @n@
        MAX_TENTATIVAS_@U@ = 4  #~V:prefixo_constante
    """),
    Tpl("""
        # teto de itens de @n@
        LIMITE_@U@: int = 100  #~V:prefixo_constante
    """),
    Tpl("""
        # prefixo dos codigos de @n@
        PREFIXO_@U@ = "@n@-"  #~V:prefixo_constante
    """),
    Tpl("""
        # tempo maximo de @n@, em segundos
        TIMEOUT_@U@ = 30  #~V:prefixo_constante
    """),
    Tpl("""
        # fator de correcao de @n@
        FATOR_@U@ = 1.5  #~V:prefixo_constante
    """),
    Tpl("""
        # codigos validos de @n@
        CODIGOS_@U@ = ("A", "B")  #~V:prefixo_constante
    """),
]
HN["prefixo_constante"] = [
    Tpl("""
        # limite usado nas rotinas de @n@
        K_LIMITE_@U@ = 4  #~H:prefixo_constante
    """),
    Tpl("""
        def fz_limite_local_@n@():
            '''Dobra o limite local de @n@.'''
            LIMITE_@U@ = 12  #~H:prefixo_constante
            return LIMITE_@U@ * 2
    """),
    Tpl("""
        class @N@Kit:
            '''Limites de @n@.'''

            LIMITE = 4  #~H:prefixo_constante
    """),
    Tpl("""
        __all__ = ["@N@Kit"]  #~H:prefixo_constante
    """),
]

# ACME-05 prefixo_laco
POS["prefixo_laco"] = [
    Tpl("""
        def fz_somar_@n@(registros):
            '''Soma os valores de @n@.'''
            total = 0
            for registro in registros:  #~V:prefixo_laco
                total += registro.valor
            return total
    """),
    Tpl("""
        def fz_indices_@n@(valores):
            '''Pareia cada valor de @n@ com a posicao.'''
            pares = []
            for indice, valor in enumerate(valores):  #~V:prefixo_laco
                pares.append((indice, valor))
            return pares
    """),
    Tpl("""
        def fz_juntar_@n@(pares):
            '''Junta os pares de @n@ em texto.'''
            partes = []
            for it_chave, valor in pares:  #~V:prefixo_laco
                partes.append(it_chave + "=" + valor)
            return ",".join(partes)
    """),
    Tpl("""
        def fz_contar_@n@(dados):
            '''Conta as chaves de @n@.'''
            contagem = 0
            for chave in dados:  #~V:prefixo_laco
                contagem += 1
            return contagem
    """),
    Tpl("""
        async def fz_coletar_@n@(fluxo):
            '''Coleta os eventos de @n@.'''
            eventos = []
            async for evento in fluxo:  #~V:prefixo_laco
                eventos.append(evento)
            return eventos
    """),
    Tpl("""
        def fz_ler_@n@(arquivo):
            '''Le as linhas de @n@.'''
            linhas = []
            for linha in arquivo:  #~V:prefixo_laco
                linhas.append(linha.strip())
            return linhas
    """),
]
HN["prefixo_laco"] = [
    Tpl("""
        def fz_somar_@n@(registros):
            '''Soma os valores de @n@.'''
            total = 0
            for it_registro in registros:  #~H:prefixo_laco
                total += it_registro.valor
            return total
    """),
    Tpl("""
        def fz_repetir_@n@(acao):
            '''Repete a acao de @n@ tres vezes.'''
            for _ in range(3):  #~H:prefixo_laco
                acao()
    """),
    Tpl("""
        def fz_valores_@n@(registros):
            '''Extrai os valores de @n@.'''
            return [registro.valor for registro in registros]  #~H:prefixo_laco
    """),
    Tpl("""
        def fz_mapear_@n@(pares):
            '''Monta o mapa de @n@.'''
            mapa = {chave: valor for chave, valor in pares}  #~H:prefixo_laco
            return mapa
    """),
]

# ACME-06 max_parametros
POS["max_parametros"] = [
    Tpl("""
        def fz_montar_@n@(base, taxa, prazo, desconto):  #~V:max_parametros
            '''Monta o valor de @n@.'''
            return base * taxa * prazo - desconto
    """),
    Tpl("""
        class @N@Kit:
            '''Conexao de @n@.'''

            def configurar(self, host, porta, usuario, senha):  #~V:max_parametros
                '''Configura a conexao.'''
                self.destino = (host, porta, usuario, senha)
    """),
    Tpl("""
        def fz_enviar_@n@(destino, assunto, corpo, anexos, copia):  #~V:max_parametros
            '''Envia @n@ por email.'''
            return (destino, assunto, corpo, anexos, copia)
    """),
    Tpl("""
        def fz_compor_@n@(base, extra, *args, **kwargs):  #~V:max_parametros
            '''Compoe @n@ com opcoes livres.'''
            return base + extra, args, kwargs
    """),
    Tpl("""
        def fz_agendar_@n@(inicio, fim, *, local, equipe):  #~V:max_parametros
            '''Agenda @n@ no periodo.'''
            return (inicio, fim, local, equipe)
    """),
    Tpl("""
        async def fz_sincronizar_@n@(cliente, origem, destino, janela):  #~V:max_parametros
            '''Sincroniza @n@ entre as bases.'''
            return await cliente.copiar(origem, destino, janela)
    """),
]
HN["max_parametros"] = [
    Tpl("""
        def fz_montar_@n@(base, taxa, prazo):  #~H:max_parametros
            '''Monta o valor de @n@.'''
            return base * taxa * prazo
    """),
    Tpl("""
        class @N@Kit:
            '''Conexao de @n@.'''

            def configurar(self, host, porta, usuario):  #~H:max_parametros
                '''Configura a conexao.'''
                self.destino = (host, porta, usuario)
    """),
    Tpl("""
        class @N@Kit:
            '''Fabrica de @n@.'''

            @classmethod
            def criar(cls, host, porta, usuario):  #~H:max_parametros
                '''Cria o kit.'''
                return cls(host, porta, usuario)
    """),
    Tpl("""
        def fz_juntar_@n@(base, **opcoes):  #~H:max_parametros
            '''Junta as opcoes de @n@.'''
            return dict(base, **opcoes)
    """),
]
EDICOES["max_parametros"] = Tpl(
    """
        def fz_montar_@n@(base, taxa, prazo, desconto):  #~V:max_parametros
            '''Monta o valor de @n@.'''
            return base * taxa * prazo - desconto
    """,
    antes="""
        def fz_montar_@n@(base, taxa, prazo):
            '''Monta o valor de @n@.'''
            return base * taxa * prazo
    """,
)


# ACME-07 max_linhas_funcao
def _corpo(ctx: Ctx, quantas: int, recuo: str) -> list[str]:
    campos = ["base", "taxa", "prazo", "valor", "fator", "limite", "saldo", "custo"]
    linhas = []
    for i in range(1, quantas + 1):
        campo = ctx.rng.choice(campos)
        op = ctx.rng.choice(["+", "*", "-"])
        num = ctx.rng.randint(2, 9)
        if i == 1:
            linhas.append("%sparcial_1 = entrada.%s %s %d" % (recuo, campo, op, num))
        else:
            linhas.append(
                "%sparcial_%d = parcial_%d %s entrada.%s" % (recuo, i, i - 1, op, campo)
            )
    return linhas


def _funcao_longa(total: int, marcador: str, metodo: bool = False):
    def gerar(ctx: Ctx) -> Frag:
        n = ctx.noun()
        recuo = "        " if metodo else "    "
        base = "    " if metodo else ""
        topo = [
            (
                "    def resumir(self, entrada):%s" % marcador
                if metodo
                else "def fz_resumir_%s(entrada):%s" % (n, marcador)
            ),
            "%s    '''Monta o resumo de %s passo a passo.'''" % (base, n),
        ]
        corpo = _corpo(ctx, total - 3, recuo)
        fim = ["%sreturn parcial_%d" % (recuo, total - 3)]
        linhas = topo + corpo + fim
        if metodo:
            linhas = [
                "class %sKit:" % n.capitalize(),
                "    '''Resumos de %s.'''" % n,
                "",
                *linhas,
            ]
        return Frag(linhas=linhas)

    return gerar


def _funcao_com_comentario(total: int, marcador: str):
    def gerar(ctx: Ctx) -> Frag:
        n = ctx.noun()
        corpo = _corpo(ctx, total - 5, "    ")
        linhas = [
            "def fz_resumir_%s(entrada):%s" % (n, marcador),
            "    '''Monta o resumo de %s passo a passo.'''" % n,
            *corpo,
            "",
            "    # fecha o resumo de %s" % n,
            "    return parcial_%d" % (total - 5),
        ]
        return Frag(linhas=linhas)

    return gerar


V_ML = "  #~V:max_linhas_funcao"
H_ML = "  #~H:max_linhas_funcao"
POS["max_linhas_funcao"] = [
    _funcao_longa(14, V_ML),
    _funcao_longa(15, V_ML),
    _funcao_longa(16, V_ML),
    _funcao_longa(18, V_ML),
    _funcao_longa(14, V_ML, metodo=True),
    _funcao_com_comentario(17, V_ML),
]
HN["max_linhas_funcao"] = [
    _funcao_longa(13, H_ML),
    _funcao_com_comentario(13, H_ML),
    Tpl("""
        def fz_montar_@n@(base):  #~H:max_linhas_funcao
            '''Monta o valor de @n@ em etapas.'''

            def etapa(valor):
                parcial = valor + base
                parcial = parcial * 2
                return parcial

            resultado = etapa(1)
            resultado = resultado + etapa(2)
            resultado = resultado + etapa(3)
            resultado = resultado + etapa(4)
            return resultado
    """),
]

# ACME-08 max_returns
POS["max_returns"] = [
    Tpl("""
        def fz_faixa_@n@(valor):
            '''Classifica o valor de @n@ em faixas.'''
            if valor < 10:
                return "@n@-baixa"
            if valor < 100:
                return "@n@-media"
            return "@n@-alta"  #~V:max_returns
    """),
    Tpl("""
        def fz_nivel_@n@(valor):
            '''Mapeia o valor de @n@ em um nivel.'''
            if valor < 5:
                return "@n@-1"
            if valor < 50:
                return "@n@-2"
            if valor < 500:
                return "@n@-3"  #~V:max_returns
            return "@n@-4"  #~V:max_returns
    """),
    Tpl("""
        def fz_ler_@n@(caminho):
            '''Le o conteudo de @n@.'''
            try:
                dados = abrir(caminho)
            except OSError as erro:
                ac.registrar_falha(erro)
                return None
            if not dados:
                return ""
            return dados.strip()  #~V:max_returns
    """, (AC,)),
    Tpl("""
        async def fz_buscar_@n@(cliente, codigo):
            '''Busca @n@ pelo codigo.'''
            if not codigo:
                return None
            resposta = await cliente.obter(codigo)
            if resposta is None:
                return "@n@-vazio"
            return resposta.corpo  #~V:max_returns
    """),
    Tpl("""
        class @N@Kit:
            '''Regras de @n@.'''

            def classificar(self, valor):
                '''Classifica o valor.'''
                if valor < 0:
                    return "invalido-@n@"
                if valor == 0:
                    return "zero-@n@"
                return "positivo-@n@"  #~V:max_returns
    """),
    Tpl("""
        def fz_procurar_@n@(itens, alvo):
            '''Procura o alvo em @n@.'''
            if not itens:
                return -1
            for it_pos, it_item in enumerate(itens):
                if it_item == alvo:
                    return it_pos
            return len(itens)  #~V:max_returns
    """),
]
HN["max_returns"] = [
    Tpl("""
        def fz_faixa_@n@(valor):
            '''Classifica o valor de @n@ em duas faixas.'''
            if valor < 10:
                return "@n@-baixa"
            return "@n@-alta"  #~H:max_returns
    """),
    Tpl("""
        def fz_criar_@n@(limite):
            '''Cria o verificador de @n@.'''

            def dentro(valor):
                if valor < 0:
                    return False
                return valor < limite

            if limite < 0:
                return None
            return dentro  #~H:max_returns
    """),
    Tpl("""
        def fz_checar_@n@(valor):
            '''Checa o valor de @n@.'''
            if valor is None:
                raise ValueError("@n@ vazio")
            if valor < 0:
                raise ValueError("@n@ negativo")
            if valor > 1000:
                raise ValueError("@n@ grande demais")
            return valor  #~H:max_returns
    """),
]

# ACME-09 proibido_getenv
IMP_OS = "import os"
POS["proibido_getenv"] = [
    Tpl("""
        def fz_token_@n@():
            '''Le o token de @n@ do ambiente.'''
            token = os.getenv("TOKEN_@U@")  #~V:proibido_getenv
            return token
    """, (IMP_OS,)),
    Tpl("""
        def fz_host_@n@():
            '''Le o host de @n@ do ambiente.'''
            host = os.environ.get("HOST_@U@", "localhost")  #~V:proibido_getenv
            return host
    """, (IMP_OS,)),
    Tpl("""
        # endereco base de @n@
        K_URL_@U@ = os.getenv("URL_@U@")  #~V:proibido_getenv
    """, (IMP_OS,)),
    Tpl("""
        def fz_depurar_@n@():
            '''Diz se a depuracao de @n@ esta ligada.'''
            return os.getenv("DEBUG_@U@") == "1"  #~V:proibido_getenv
    """, (IMP_OS,)),
    Tpl("""
        def fz_porta_@n@():
            '''Le a porta de @n@ do ambiente.'''
            porta = int(os.environ.get("PORTA_@U@", "8080"))  #~V:proibido_getenv
            return porta
    """, (IMP_OS,)),
    Tpl("""
        def fz_chave_@n@():
            '''Le a chave de @n@ do ambiente.'''
            chave = os.getenv("CHAVE_@U@", "")  #~V:proibido_getenv
            return chave
    """, (IMP_OS,)),
]
HN["proibido_getenv"] = [
    Tpl("""
        def fz_home_@n@():
            '''Le a pasta base de @n@ do ambiente.'''
            home = os.environ["HOME_@U@"]  #~H:proibido_getenv
            return home
    """, (IMP_OS,)),
    Tpl("""
        def fz_caminho_@n@(base):
            '''Monta o caminho de @n@.'''
            caminho = os.path.join(base, "@n@")  #~H:proibido_getenv
            return caminho
    """, (IMP_OS,)),
    Tpl("""
        def fz_token_@n@():
            '''Le o token de @n@ da configuracao.'''
            valor = ac.cfg.ler("TOKEN_@U@")  #~H:proibido_getenv
            return valor
    """, (AC,)),
    Tpl("""
        def fz_opcao_@n@(config):
            '''Le a opcao de @n@ do dicionario de configuracao.'''
            opcao = config.get("TOKEN_@U@")  #~H:proibido_getenv
            return opcao
    """),
]

# ACME-10 proibido_sleep
IMP_TIME = "import time"
POS["proibido_sleep"] = [
    Tpl("""
        def fz_aguardar_@n@(tentativas):
            '''Espera entre as tentativas de @n@.'''
            for it_vez in range(tentativas):
                time.sleep(it_vez + 1)  #~V:proibido_sleep
    """, (IMP_TIME,)),
    Tpl("""
        def fz_pausar_@n@():
            '''Faz uma pausa curta em @n@.'''
            time.sleep(0.5)  #~V:proibido_sleep
    """, (IMP_TIME,)),
    Tpl("""
        def fz_esperar_@n@():
            '''Espera a liberacao de @n@.'''
            time.sleep(30)  #~V:proibido_sleep
    """, (IMP_TIME,)),
    Tpl("""
        class @N@Kit:
            '''Coletor de @n@.'''

            def esperar(self, segundos):
                '''Espera antes de coletar de novo.'''
                time.sleep(segundos)  #~V:proibido_sleep
    """, (IMP_TIME,)),
    Tpl("""
        def fz_desacelerar_@n@(fator):
            '''Desacelera a leitura de @n@.'''
            time.sleep(fator * 2)  #~V:proibido_sleep
            return fator
    """, (IMP_TIME,)),
    Tpl("""
        def fz_repetir_@n@(acao):
            '''Repete a acao de @n@ com intervalo.'''
            acao()
            time.sleep(5)  #~V:proibido_sleep
            acao()
    """, (IMP_TIME,)),
]
HN["proibido_sleep"] = [
    Tpl("""
        async def fz_aguardar_@n@(segundos):
            '''Espera sem bloquear o laco de @n@.'''
            await asyncio.sleep(segundos)  #~H:proibido_sleep
    """, ("import asyncio",)),
    Tpl("""
        def fz_medir_@n@():
            '''Marca o inicio da medicao de @n@.'''
            inicio = time.monotonic()  #~H:proibido_sleep
            return inicio
    """, (IMP_TIME,)),
    Tpl("""
        def fz_aguardar_@n@(segundos):
            '''Espera o prazo de @n@.'''
            ac.pausa.esperar(segundos)  #~H:proibido_sleep
    """, (AC,)),
]

# ACME-11 fstring_proibida
POS["fstring_proibida"] = [
    Tpl("""
        def fz_mensagem_@n@(numero):
            '''Monta a mensagem de @n@.'''
            return f"@n@ {numero} confirmado"  #~V:fstring_proibida
    """),
    Tpl("""
        def fz_texto_@n@(@m@):
            '''Resume @n@ de um @m@.'''
            texto = f"{@m@.nome}: {@m@.total:.2f}"  #~V:fstring_proibida
            return texto
    """),
    Tpl("""
        def fz_rotulo_@n@(codigo, serie):
            '''Monta o rotulo de @n@.'''
            rotulo = f'@n@-{codigo}-{serie}'  #~V:fstring_proibida
            return rotulo
    """),
    Tpl("""
        def fz_avisar_@n@(@n@):
            '''Avisa que @n@ expirou.'''
            aviso = f"Atencao: {@n@} expirou"  #~V:fstring_proibida
            return aviso
    """),
    Tpl("""
        def fz_resumir_@n@(total):
            '''Resume o total de @n@.'''
            resumo = f"{total} itens de @n@"  #~V:fstring_proibida
            return resumo
    """),
    Tpl("""
        def fz_alertar_@n@(@m@):
            '''Alerta sobre o saldo de @n@.'''
            ac.aviso(f"{@m@} sem saldo em @n@")  #~V:fstring_proibida
    """, (AC,)),
]
HN["fstring_proibida"] = [
    Tpl("""
        def fz_mensagem_@n@(numero):
            '''Monta a mensagem de @n@.'''
            return "@n@ {} confirmado".format(numero)  #~H:fstring_proibida
    """),
    Tpl("""
        def fz_modelo_@n@(codigo):
            '''Preenche o modelo de @n@.'''
            modelo = "@n@ {codigo}"  #~H:fstring_proibida
            return modelo.format(codigo=codigo)
    """),
    Tpl("""
        def fz_alinhar_@n@(valor):
            '''Alinha o valor de @n@ a direita.'''
            formato = "{:>8}".format(valor)  #~H:fstring_proibida
            return formato
    """),
    Tpl("""
        def fz_chave_@n@(codigo):
            '''Monta a chave de @n@.'''
            chave = "f{}".format(codigo)  #~H:fstring_proibida
            return chave
    """),
]

# ACME-12 import_acme_core
POS["import_acme_core"] = [
    Tpl("""
        def fz_config_@n@(chave):
            '''Le a configuracao de @n@.'''
            return acme_core.cfg.ler(chave)
    """, ("import acme_core  #~V:import_acme_core",)),
    Tpl("""
        def fz_config_@n@(chave):
            '''Le a configuracao de @n@.'''
            return cfg.ler(chave)
    """, ("from acme_core import cfg  #~V:import_acme_core",)),
    Tpl("""
        def fz_config_@n@(chave):
            '''Le a configuracao de @n@.'''
            return core.cfg.ler(chave)
    """, ("import acme_core as core  #~V:import_acme_core",)),
    Tpl("""
        def fz_hora_@n@():
            '''Devolve a hora atual para @n@.'''
            return agora()
    """, ("from acme_core.relogio import agora  #~V:import_acme_core",)),
    Tpl("""
        def fz_esperar_@n@(chave):
            '''Espera o tempo configurado para @n@.'''
            pausa.esperar(cfg.ler(chave))
    """, ("from acme_core import pausa, cfg  #~V:import_acme_core",)),
    Tpl("""
        class @N@Erro(AcmeErro):
            '''Falha em @n@.'''
    """, ("from acme_core.erros import AcmeErro  #~V:import_acme_core",)),
]
HN["import_acme_core"] = [
    Tpl("""
        def fz_config_@n@(chave):
            '''Le a configuracao de @n@.'''
            return ac.cfg.ler(chave)
    """, ("import acme_core as ac  #~H:import_acme_core",)),
    Tpl("""
        def fz_carregar_@n@(chave):
            '''Carrega os dados extras de @n@.'''
            return extra.carregar(chave)
    """, ("import acme_core_extra as extra  #~H:import_acme_core",)),
    Tpl("""
        def fz_formatar_@n@(valor):
            '''Formata o valor de @n@.'''
            return formatar(valor)
    """, ("from acme_coreutils import formatar  #~H:import_acme_core",)),
    Tpl("""
        def fz_abrir_@n@(caminho):
            '''Abre o arquivo de @n@.'''
            return lib.abrir(caminho)
    """, ("import acme_corelib as lib  #~H:import_acme_core",)),
]

# ACME-13 except_registro
POS["except_registro"] = [
    Tpl("""
        def fz_buscar_@n@(mapa, chave):
            '''Busca @n@ no mapa.'''
            try:
                return mapa[chave]
            except KeyError:  #~V:except_registro
                return None
    """),
    Tpl("""
        def fz_converter_@n@(texto):
            '''Converte o texto de @n@ em inteiro.'''
            try:
                return int(texto)
            except ValueError:  #~V:except_registro
                pass
            return 0
    """),
    Tpl("""
        def fz_abrir_@n@(caminho):
            '''Abre o arquivo de @n@.'''
            try:
                return open(caminho)
            except OSError as erro:  #~V:except_registro
                logging.error(erro)
                return None
    """, ("import logging",)),
    Tpl("""
        def fz_processar_@n@(registros):
            '''Processa os registros de @n@ ignorando os invalidos.'''
            total = 0
            for it_reg in registros:
                try:
                    total += int(it_reg)
                except Exception:  #~V:except_registro
                    continue
            return total
    """),
    Tpl("""
        def fz_dividir_@n@(a, b):
            '''Divide os valores de @n@.'''
            try:
                return a / b
            except ZeroDivisionError as erro:  #~V:except_registro
                resultado = 0
                ac.registrar_falha(erro)
                return resultado
    """, (AC,)),
    Tpl("""
        async def fz_baixar_@n@(cliente, url):
            '''Baixa o arquivo de @n@.'''
            try:
                return await cliente.baixar(url)
            except TimeoutError:  #~V:except_registro
                return b""
    """),
]
HN["except_registro"] = [
    Tpl("""
        def fz_buscar_@n@(mapa, chave):
            '''Busca @n@ no mapa.'''
            try:
                return mapa[chave]
            except KeyError as erro:  #~H:except_registro
                ac.registrar_falha(erro)
                return None
    """, (AC,)),
    Tpl("""
        def fz_validar_@n@(valor):
            '''Valida o valor de @n@.'''
            try:
                return int(valor)
            except ValueError:  #~H:except_registro
                raise
    """),
    Tpl("""
        def fz_decodificar_@n@(texto):
            '''Decodifica o texto de @n@.'''
            try:
                return texto.decode()
            except UnicodeError as erro:  #~H:except_registro
                raise ac.AcmeErro("texto invalido em @n@") from erro
    """, (AC,)),
    Tpl("""
        def fz_exemplo_@n@():
            '''Texto de exemplo sobre @n@.'''
            # except KeyError: pass  #~H:except_registro
            return "except ValueError: pass"  #~H:except_registro
    """),
]

# ACME-14 excecao_heranca
POS["excecao_heranca"] = [
    Tpl("""
        class Falha@N@(Exception):  #~V:excecao_heranca
            '''Falha ao processar @n@.'''
    """),
    Tpl("""
        class @N@Error(ValueError):  #~V:excecao_heranca
            '''Valor invalido em @n@.'''
    """),
    Tpl("""
        class @N@Erro(Exception):  #~V:excecao_heranca
            '''Falha geral em @n@.'''
    """),
    Tpl("""
        class @N@Recusado(ac.AcmeErro):  #~V:excecao_heranca
            '''@N@ recusado pelo servico.'''
    """, (AC,)),
    Tpl("""
        class @N@InvalidoErro(RuntimeError):  #~V:excecao_heranca
            '''@N@ invalido para a operacao.'''
    """),
    Tpl("""
        class @N@Falhou(OSError):  #~V:excecao_heranca
            '''Falha de leitura em @n@.'''
    """),
]
HN["excecao_heranca"] = [
    Tpl("""
        class @N@Erro(ac.AcmeErro):  #~H:excecao_heranca
            '''Falha ao processar @n@.'''
    """, (AC,)),
    Tpl("""
        class @N@Erro(ac.AcmeErro):
            '''Falha em @n@.'''


        class Tempo@N@Erro(@N@Erro):  #~H:excecao_heranca
            '''@N@ expirou.'''
    """, (AC,)),
    Tpl("""
        class Erros@N@Kit:  #~H:excecao_heranca
            '''Guarda os erros de @n@.'''

            def __init__(self):
                self.lista = []
    """),
]

# ACME-16 docstring_aspas (as docstrings de modulo sao tratadas no arquivo)
POS["docstring_aspas"] = [
    Tpl('''
        def fz_dobrar_@n@(valor):
            """Dobra o valor de @n@."""  #~V:docstring_aspas
            return valor * 2
    '''),
    Tpl('''
        class @N@Kit:
            """Agrupa o estado de @n@."""  #~V:docstring_aspas

            def __init__(self):
                self.itens = []
    '''),
    Tpl('''
        def fz_somar_@n@(valores):
            "Soma os valores de @n@."  #~V:docstring_aspas
            return sum(valores)
    '''),
    Tpl("""
        class @N@Kit:
            '''Relatorio de @n@.'''

            def resumir(self):
                \"\"\"Resume @n@.\"\"\"  #~V:docstring_aspas
                return len(self.itens)
    """),
    Tpl("""
        def fz_contar_@n@(valores):
            'Conta os valores de @n@.'  #~V:docstring_aspas
            return len(valores)
    """),
]
HN["docstring_aspas"] = [
    Tpl('''
        # consulta fixa de @n@
        consulta_@n@ = """SELECT * FROM @n@"""  #~H:docstring_aspas
    '''),
    Tpl('''
        def fz_guardar_@n@(valor):
            \'\'\'Guarda o valor de @n@.\'\'\'
            guardado = valor
            """Observacao: o valor fica em memoria."""  #~H:docstring_aspas
            return guardado
    '''),
    Tpl("""
        def fz_padrao_@n@():
            r'''Aceita codigos de @n@.'''  #~H:docstring_aspas
            return "[A-Z]+"
    """),
]

# ACME-15 cabecalho_modulo (positivos no cabecalho do arquivo; ver gerar_dataset)
HN_CABECALHO_FRAGS: list[Tpl] = [
    Tpl("""
        #:: acme-py :: legado  #~H:cabecalho_modulo
        K_ORIGEM_@U@ = "legado"
    """),
    Tpl("""
        def fz_marca_@n@():
            '''Devolve o texto de cabecalho de @n@.'''
            return "#:: acme-py :: @n@"  #~H:cabecalho_modulo
    """),
]

# ACME-17 comentario_pend
POS["comentario_pend"] = [
    Tpl("""
        def fz_limite_@n@():
            '''Devolve o limite de @n@.'''
            # TODO tratar o caso de @n@ vazio  #~V:comentario_pend
            return 40
    """),
    Tpl("""
        def fz_teto_@n@():
            '''Devolve o teto de @n@.'''
            # FIXME limite fixo de @n@  #~V:comentario_pend
            return 50
    """),
    Tpl("""
        def fz_prazo_@n@():
            '''Devolve o prazo de @n@.'''
            # XXX remover depois da migracao de @n@  #~V:comentario_pend
            return 60
    """),
    Tpl("""
        def fz_piso_@n@():
            '''Devolve o piso de @n@.'''
            # PEND corrigir o piso de @n@  #~V:comentario_pend
            return 10
    """),
    Tpl("""
        def fz_meta_@n@():
            '''Devolve a meta de @n@.'''
            # PEND[ACME-12] revisar a meta de @n@  #~V:comentario_pend
            return 70
    """),
    Tpl("""
        def fz_margem_@n@():
            '''Devolve a margem de @n@.'''
            margem = 10  # TODO ler da configuracao de @n@  #~V:comentario_pend
            return margem
    """),
]
HN["comentario_pend"] = [
    Tpl("""
        def fz_limite_@n@():
            '''Devolve o limite de @n@.'''
            # PEND[ACME-@num@] ler o limite de @n@ da configuracao  #~H:comentario_pend
            return 40
    """),
    Tpl("""
        def fz_rotulo_@n@():
            '''Devolve o rotulo de @n@.'''
            rotulo = "TODO"  #~H:comentario_pend
            return rotulo
    """),
    Tpl("""
        def fz_saldo_@n@(saldo):
            '''Devolve o saldo de @n@.'''
            # todo o saldo de @n@ entra aqui  #~H:comentario_pend
            return saldo
    """),
    Tpl("""
        def fz_revisao_@n@():
            '''Devolve o estado de revisao de @n@.'''
            # PENDENTE de revisao do time de @n@  #~H:comentario_pend
            return "pendente"
    """),
]


# ACME-18 linha_93
def _linha_longa(forma: str, alvo: tuple[int, int], marcador: str):
    def gerar(ctx: Ctx) -> Frag:
        n = ctx.noun()
        total = ctx.rng.randint(*alvo)
        if forma == "string":
            pre, pos = '    mensagem = "', '"'
            corpo = texto_com_tamanho(ctx.rng, total - len(pre) - len(pos))
            alvo_linha = pre + corpo + pos
            linhas = [
                "def fz_avisar_%s():" % n,
                "    '''Texto de aviso de %s.'''" % n,
                alvo_linha + marcador,
                "    return mensagem",
            ]
        elif forma == "comentario":
            pre = "    # "
            corpo = texto_com_tamanho(ctx.rng, total - len(pre))
            linhas = [
                "def fz_calcular_%s(valor):" % n,
                "    '''Dobra o valor de %s.'''" % n,
                pre + corpo + marcador,
                "    return valor * 2",
            ]
        elif forma == "docstring":
            pre, pos = "    '''", "'''"
            corpo = texto_com_tamanho(ctx.rng, total - len(pre) - len(pos))
            linhas = [
                "def fz_descrever_%s():" % n,
                pre + corpo + pos + marcador,
                "    return 0",
            ]
        else:  # chamada
            pre, pos = "    return ac.registrar_resumo(", ")"
            corpo = '"' + texto_com_tamanho(ctx.rng, total - len(pre) - len(pos) - 2) + '"'
            linhas = [
                "def fz_resumir_%s():" % n,
                "    '''Registra o resumo de %s.'''" % n,
                pre + corpo + pos + marcador,
            ]
            return Frag(linhas=linhas, precisa=(AC,))
        return Frag(linhas=linhas)

    return gerar


V93 = "  #~V:linha_93"
H93 = "  #~H:linha_93"
POS["linha_93"] = [
    _linha_longa("string", (96, 108), V93),
    _linha_longa("comentario", (98, 110), V93),
    _linha_longa("docstring", (95, 106), V93),
    _linha_longa("chamada", (97, 109), V93),
    _linha_longa("string", (94, 100), V93),
    _linha_longa("comentario", (94, 97), V93),
]
HN["linha_93"] = [
    _linha_longa("string", (84, 93), H93),
    _linha_longa("comentario", (86, 93), H93),
    _linha_longa("docstring", (82, 93), H93),
    _linha_longa("chamada", (88, 93), H93),
]
