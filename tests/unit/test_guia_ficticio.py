"""Testes dos verificadores do guia ficticio ACME-Py (evaluation/guia_ficticio)."""
from __future__ import annotations

import textwrap

import pytest

from evaluation.guia_ficticio.catalogo import (
    FAMILIAS,
    GUIA,
    REGRAS,
    REGRAS_POR_ID,
    cita_familia,
    regras_do_chunk,
)
from evaluation.guia_ficticio.verificadores import (
    VERIFICADORES,
    ConflitoDeRegras,
    rotular_arquivo,
    violacoes,
)

_CAB = "#:: acme-py :: teste\n"


def _v(regra: str, codigo: str) -> set[int]:
    return VERIFICADORES[regra](textwrap.dedent(codigo).lstrip("\n"))


# (regra, codigo, linhas violadoras esperadas)
CASOS = [
    # ACME-01 sufixo_classe
    ("sufixo_classe", "class Pedido:\n    pass\n", {1}),
    ("sufixo_classe", "class _Cache(Base):\n    pass\n", {1}),
    ("sufixo_classe", "class PedidoKit:\n    pass\n", set()),
    ("sufixo_classe", "class _CacheKit(Base):\n    pass\n", set()),
    ("sufixo_classe", "class Kit:\n    pass\n", set()),
    # excecao e isenta, mesmo com nome que nao termina em Kit
    ("sufixo_classe", "class FalhaErro(ac.AcmeErro):\n    pass\n", set()),
    ("sufixo_classe", "class Falha(ValueError):\n    pass\n", set()),
    # texto que parece classe
    ("sufixo_classe", 'x = "class Pedido:"\n# class Pedido:\n', set()),
    # ACME-02 prefixo_funcao
    ("prefixo_funcao", "def somar(a):\n    return a\n", {1}),
    ("prefixo_funcao", "async def buscar(a):\n    return a\n", {1}),
    ("prefixo_funcao", "def fz_somar(a):\n    return a\n", set()),
    ("prefixo_funcao", "def _auxiliar(a):\n    return a\n", set()),
    ("prefixo_funcao", "def __getattr__(nome):\n    return nome\n", set()),
    ("prefixo_funcao", "class AKit:\n    def total(self):\n        return 1\n", set()),
    (
        "prefixo_funcao",
        "def fz_a():\n    def passo():\n        return 1\n    return passo\n",
        set(),
    ),
    # ACME-03 prefixo_booleano
    ("prefixo_booleano", "ativo = True\n", {1}),
    ("prefixo_booleano", "def fz_a():\n    pronto: bool = False\n", {2}),
    ("prefixo_booleano", "class AKit:\n    liga = False\n", {2}),
    ("prefixo_booleano", "eh_ativo = True\n", set()),
    ("prefixo_booleano", "_eh_ativo = False\n", set()),
    ("prefixo_booleano", "self.ativo = True\n", set()),
    ("prefixo_booleano", "ativo = bool(x)\nativo = x > 3\nativo = not x\n", set()),
    ("prefixo_booleano", "flags = [True, False]\n", set()),
    ("prefixo_booleano", "def fz_a(ativo=True):\n    return ativo\n", set()),
    # ACME-04 prefixo_constante
    ("prefixo_constante", "MAX_TENTATIVAS = 4\n", {1}),
    ("prefixo_constante", "LIMITE: int = 4\n", {1}),
    ("prefixo_constante", "K_MAX_TENTATIVAS = 4\n", set()),
    ("prefixo_constante", "logger = 1\n__all__ = ['x']\n", set()),
    ("prefixo_constante", "def fz_a():\n    LIMITE = 4\n    return LIMITE\n", set()),
    ("prefixo_constante", "class AKit:\n    LIMITE = 4\n", set()),
    # ACME-05 prefixo_laco
    ("prefixo_laco", "for item in itens:\n    pass\n", {1}),
    ("prefixo_laco", "for it_a, b in pares:\n    pass\n", {1}),
    ("prefixo_laco", "for it_item in itens:\n    pass\n", set()),
    ("prefixo_laco", "for it_a, it_b in pares:\n    pass\n", set()),
    ("prefixo_laco", "for _ in range(3):\n    pass\n", set()),
    ("prefixo_laco", "y = [x for x in xs]\nz = {k: v for k, v in d.items()}\n", set()),
    ("prefixo_laco", "g = sum(n for n in xs)\n", set()),
    # ACME-06 max_parametros
    ("max_parametros", "def fz_a(a, b, c, d):\n    pass\n", {1}),
    ("max_parametros", "def fz_a(a, b, *args, **kw):\n    pass\n", {1}),
    ("max_parametros", "def fz_a(a, *, b, c, d):\n    pass\n", {1}),
    ("max_parametros", "def fz_a(a, b, c):\n    pass\n", set()),
    ("max_parametros", "class AKit:\n    def m(self, a, b, c):\n        pass\n", set()),
    ("max_parametros", "class AKit:\n    def m(self, a, b, c, d):\n        pass\n", {2}),
    ("max_parametros", "class AKit:\n    @classmethod\n    def m(cls, a, b, c):\n        pass\n", set()),
    ("max_parametros", "def fz_a(a, **opcoes):\n    pass\n", set()),
    # ACME-07 max_linhas_funcao
    (
        "max_linhas_funcao",
        "def fz_a():\n" + "    x = 1\n" * 13,
        {1},
    ),
    (
        "max_linhas_funcao",
        "def fz_a():\n" + "    x = 1\n" * 12,
        set(),
    ),
    (
        "max_linhas_funcao",
        "def fz_a():\n" + "    x = 1\n" * 12 + "\n\ndef fz_b():\n    pass\n",
        set(),
    ),
    # a funcao aninhada conta para a externa
    (
        "max_linhas_funcao",
        "def fz_a():\n    def f():\n" + "        x = 1\n" * 12,
        {1},
    ),
    # ACME-08 max_returns
    (
        "max_returns",
        "def fz_a(v):\n    if v:\n        return 1\n    if not v:\n        return 2\n    return 3\n",
        {6},
    ),
    (
        "max_returns",
        "def fz_a(v):\n    if v:\n        return 1\n    return 3\n",
        set(),
    ),
    # return de funcao aninhada nao conta para a externa
    (
        "max_returns",
        "def fz_a(v):\n    def f():\n        if v:\n            return 1\n        return 2\n"
        "    if v:\n        return 3\n    return f\n",
        set(),
    ),
    # ACME-09 proibido_getenv
    ("proibido_getenv", 'import os\nx = os.getenv("A")\n', {2}),
    ("proibido_getenv", 'import os\nx = os.environ.get("A", "b")\n', {2}),
    ("proibido_getenv", 'import os\nx = os.environ["A"]\n', set()),
    ("proibido_getenv", 'import os\nx = os.path.join("a", "b")\n', set()),
    ("proibido_getenv", 'x = cfg.get("A")\ny = ambiente.getenv_like("A")\n', set()),
    ("proibido_getenv", '# os.getenv("A")\ny = "os.getenv(A)"\n', set()),
    # ACME-10 proibido_sleep
    ("proibido_sleep", "import time\ntime.sleep(2)\n", {2}),
    ("proibido_sleep", "import asyncio\nasync def fz_a():\n    await asyncio.sleep(1)\n", set()),
    ("proibido_sleep", "import time\nx = time.monotonic()\n", set()),
    ("proibido_sleep", "sleep_total = 3\n", set()),
    ("proibido_sleep", "ac.pausa.esperar(2)\n", set()),
    # ACME-11 fstring_proibida
    ("fstring_proibida", 'x = f"a {b}"\n', {1}),
    ("fstring_proibida", "x = f'a'\n", {1}),
    ("fstring_proibida", 'x = "a {}".format(b)\n', set()),
    ("fstring_proibida", "x = 'a {b}'\n", set()),
    ("fstring_proibida", 'f = 3\nx = r"{y}"\n', set()),
    # ACME-12 import_acme_core
    ("import_acme_core", "import acme_core\n", {1}),
    ("import_acme_core", "import acme_core as core\n", {1}),
    ("import_acme_core", "from acme_core import cfg\n", {1}),
    ("import_acme_core", "from acme_core.util import cfg\n", {1}),
    ("import_acme_core", "import acme_core.util as ac\n", {1}),
    ("import_acme_core", "import acme_core as ac\n", set()),
    ("import_acme_core", "import acme_core_extra\n", set()),
    ("import_acme_core", "import acme_corelib as ac\n", set()),
    ("import_acme_core", "from acme_coreutils import tool\n", set()),
    ("import_acme_core", "import acme as core\n", set()),
    ("import_acme_core", "from . import acme_core\n", set()),
    # ACME-13 except_registro
    ("except_registro", "try:\n    a()\nexcept KeyError:\n    return None\n", {3}),
    ("except_registro", "try:\n    a()\nexcept KeyError:\n    pass\n", {3}),
    (
        "except_registro",
        "try:\n    a()\nexcept KeyError as e:\n    logger.exception(e)\n",
        {3},
    ),
    ("except_registro", "try:\n    a()\nexcept KeyError as e:\n    ac.registrar_falha(e)\n", set()),
    ("except_registro", "try:\n    a()\nexcept KeyError:\n    raise\n", set()),
    (
        "except_registro",
        "try:\n    a()\nexcept KeyError as e:\n    raise OutroErro() from e\n",
        set(),
    ),
    # so a primeira instrucao conta
    (
        "except_registro",
        "try:\n    a()\nexcept KeyError as e:\n    ac.registrar_falha(e)\n    pass\n",
        set(),
    ),
    ("except_registro", "# except KeyError:\ns = 'except KeyError: pass'\n", set()),
    # ACME-14 excecao_heranca
    ("excecao_heranca", "class Falha(Exception):\n    pass\n", {1}),
    ("excecao_heranca", "class CobrancaError(ValueError):\n    pass\n", {1}),
    ("excecao_heranca", "class FalhaErro(Exception):\n    pass\n", {1}),
    ("excecao_heranca", "class PagamentoFalha(ac.AcmeErro):\n    pass\n", {1}),
    ("excecao_heranca", "class PagamentoErro(ac.AcmeErro):\n    pass\n", set()),
    ("excecao_heranca", "class TempoErro(PagamentoErro):\n    pass\n", set()),
    ("excecao_heranca", "class AcmeErro(Exception):\n    pass\n", set()),
    ("excecao_heranca", "class ErroKit:\n    pass\n", set()),
    ("excecao_heranca", "class PedidoKit(Base):\n    pass\n", set()),
    # ACME-15 cabecalho_modulo
    ("cabecalho_modulo", "#:: acme-py :: cobranca\nx = 1\n", set()),
    ("cabecalho_modulo", "#:: acme-py :: equipe_2\n", set()),
    ("cabecalho_modulo", "'''Doc.'''\nx = 1\n", {1}),
    ("cabecalho_modulo", "# -*- coding: utf-8 -*-\n", {1}),
    ("cabecalho_modulo", "#!/usr/bin/env python3\n", {1}),
    ("cabecalho_modulo", "#:: acme-py :: Cobranca\n", {1}),
    ("cabecalho_modulo", "#:: acme-py cobranca\n", {1}),
    ("cabecalho_modulo", "# :: acme-py :: cobranca\n", {1}),
    ("cabecalho_modulo", "#:: acme-py :: cobranca \n", {1}),
    # um comentario igual fora da primeira linha nao e objeto da regra
    ("cabecalho_modulo", "#:: acme-py :: cobranca\n#:: acme-py :: legado\n", set()),
    # ACME-16 docstring_aspas
    ("docstring_aspas", 'def fz_a():\n    """Doc."""\n', {2}),
    ("docstring_aspas", 'class AKit:\n    """Doc."""\n', {2}),
    ("docstring_aspas", '"""Doc do modulo."""\n', {1}),
    ("docstring_aspas", 'def fz_a():\n    "Doc."\n', {2}),
    ("docstring_aspas", "def fz_a():\n    '''Doc.'''\n", set()),
    ("docstring_aspas", "'''Doc do modulo.'''\n", set()),
    ("docstring_aspas", "def fz_a():\n    r'''Doc.'''\n", set()),
    # string de aspas duplas triplas que nao e docstring
    ('docstring_aspas', 'def fz_a():\n    x = 1\n    """texto solto"""\n    return x\n', set()),
    ("docstring_aspas", 'consulta = """SELECT 1"""\n', set()),
    ("docstring_aspas", "def fz_a():\n    '''Doc.'''\n    y = \"\"\"a\"\"\"\n", set()),
    # ACME-17 comentario_pend
    ("comentario_pend", "# TODO trocar\n", {1}),
    ("comentario_pend", "x = 1  # FIXME depois\n", {1}),
    ("comentario_pend", "# XXX\n", {1}),
    ("comentario_pend", "# PEND trocar\n", {1}),
    ("comentario_pend", "# PEND[ACME-12] curto demais\n", {1}),
    ("comentario_pend", "# PEND[ACME-123456] longo demais\n", {1}),
    ("comentario_pend", "#PEND[ACME-1234] sem espaco\n", {1}),
    ("comentario_pend", "# PEND[ACME-1234] trocar o limite\n", set()),
    ("comentario_pend", "x = 1  # PEND[ACME-123] trocar\n", set()),
    ("comentario_pend", 's = "# TODO"\nt = "FIXME"\n', set()),
    ("comentario_pend", "# todo o saldo e somado\n", set()),
    ("comentario_pend", "# PENDENTE de revisao\n", set()),
    ("comentario_pend", "# o TODO esta na fila\n", set()),
    # ACME-18 linha_93
    ("linha_93", "x = '" + "a" * 90 + "'\n", {1}),
    ("linha_93", "x = '" + "a" * 87 + "'\n", set()),  # 93 colunas
    ("linha_93", "# " + "a" * 92 + "\n", {1}),  # 94 colunas
    ("linha_93", "# " + "a" * 91 + "\n", set()),  # 93 colunas
    ("linha_93", "x = '" + "a" * 80 + "'\n", set()),  # PEP 8 violaria, o guia nao
    ("linha_93", "ok\n" + "y" * 94 + "\n", {2}),
]


@pytest.mark.parametrize("regra,codigo,esperado", CASOS)
def test_regra(regra, codigo, esperado):
    assert _v(regra, codigo) == esperado


def test_linha_93_limite_exato():
    assert _v("linha_93", "x" * 93 + "\n") == set()
    assert _v("linha_93", "x" * 94 + "\n") == {1}


def test_toda_regra_tem_caso_positivo_e_negativo():
    for r in REGRAS:
        casos = [c for c in CASOS if c[0] == r.id]
        assert any(c[2] for c in casos), f"{r.id}: sem caso positivo"
        assert sum(1 for c in casos if not c[2]) >= 2, f"{r.id}: poucos negativos"


def test_toda_regra_tem_verificador():
    assert set(VERIFICADORES) == {r.id for r in REGRAS}
    assert len(REGRAS) == 18
    assert len({r.codigo for r in REGRAS}) == 18


def test_codigo_com_erro_de_sintaxe_nao_quebra():
    for fn in VERIFICADORES.values():
        fn("def (:\n    x = \n")  # nao levanta


# -- rotular_arquivo -------------------------------------------------------------------


def test_rotular_arquivo_rotula_por_linha():
    codigo = (
        _CAB
        + "import time\n"
        + "\n"
        + "\n"
        + "class Pedido:\n"
        + "    '''Doc.'''\n"
        + "\n"
        + "\n"
        + "def fz_a():\n"
        + "    time.sleep(1)\n"
    )
    rotulos = rotular_arquivo(codigo)
    assert len(rotulos) == len(codigo.split("\n"))
    assert rotulos[0] is None
    assert rotulos[4] == "sufixo_classe"
    assert rotulos[9] == "proibido_sleep"
    assert sum(1 for r in rotulos if r) == 2


def test_rotular_arquivo_arquivo_limpo():
    codigo = (
        _CAB
        + "'''Modulo.'''\n"
        + "\n"
        + "import acme_core as ac\n"
        + "\n"
        + "K_LIMITE = 3\n"
        + "\n"
        + "\n"
        + "class CestaKit:\n"
        + "    '''Cesta.'''\n"
        + "\n"
        + "\n"
        + "def fz_total(itens):\n"
        + "    '''Total.'''\n"
        + "    soma = 0\n"
        + "    for it_item in itens:\n"
        + "        soma += it_item\n"
        + "    return soma\n"
    )
    assert all(r is None for r in rotular_arquivo(codigo))


def test_rotular_arquivo_levanta_se_linha_viola_duas_regras():
    # constante em maiusculas atribuida a booleano: ACME-03 e ACME-04
    with pytest.raises(ConflitoDeRegras):
        rotular_arquivo(_CAB + "ATIVO = True\n")


def test_violacoes_devolve_todas_as_regras():
    v = violacoes(_CAB + "x = 1\n")
    assert set(v) == {r.id for r in REGRAS}
    assert all(not linhas for linhas in v.values())


# -- catalogo e guia -------------------------------------------------------------------


def test_guia_existe_com_um_enunciado_por_regra():
    texto = GUIA.read_text(encoding="utf-8")
    assert regras_do_chunk(texto) == {r.id for r in REGRAS}
    for r in REGRAS:
        assert texto.count(f"**Regra {r.codigo}.**") == 1


def test_citacao_cruzada_nao_e_enunciado():
    assert regras_do_chunk("Exceções têm a regra própria ACME-14 e ficam fora.") == set()
    assert regras_do_chunk("**Regra ACME-07.** No máximo 13 linhas.") == {"max_linhas_funcao"}


def test_cada_regra_do_guia_cabe_em_um_chunk():
    from evaluation.bracos import chunks_da_pep8

    chunks = chunks_da_pep8(GUIA)
    por_regra = {r.id: [c for c in chunks if r.id in regras_do_chunk(c["text"])] for r in REGRAS}
    assert all(len(v) == 1 for v in por_regra.values())
    # cada chunk com enunciado traz exatamente uma regra
    for c in chunks:
        assert len(regras_do_chunk(c["text"])) <= 1


def test_familias_citacao():
    assert set(FAMILIAS) == {r.familia for r in REGRAS}
    assert cita_familia("acme-nomes", "ACME-01 Sufixo Kit nas classes")
    assert cita_familia("acme-texto", "Cabeçalho, documentação e layout")
    assert cita_familia("acme-excecoes", "ACME-13")
    assert not cita_familia("acme-estrutura", "ACME-01")
    assert not cita_familia(None, "ACME-01")


def test_cada_regra_tem_familia_conhecida():
    assert all(r.familia in FAMILIAS for r in REGRAS_POR_ID.values())
