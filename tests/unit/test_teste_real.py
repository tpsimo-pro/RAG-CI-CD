"""Testes do conjunto de teste real: rotulagem, patch, cotas, auditoria, kappa.

Offline: nenhum teste clona repositorio. O Ruff e usado como nos demais testes
do projeto (`evaluation/dataset/conformity.py`).
"""
from __future__ import annotations

import textwrap

import pytest

from evaluation.dataset.norms import NORMAS, NORMAS_POR_ID
from evaluation.dataset.patch import linhas_adicionadas, parse_patch
from scripts import montar_teste_real as mt
from scripts import rotulos_teste_real as rot
from scripts import validar_teste_real as vt


def _src(texto: str) -> list[str]:
    return textwrap.dedent(texto).strip("\n").split("\n")


def _rotular(texto: str, status: str = "added", so: set[int] | None = None):
    fonte = _src(texto)
    idx = sorted(so) if so is not None else list(range(len(fonte)))
    return fonte, rot.entradas_added_lines(fonte, idx, status)


def _por_texto(fonte, entradas):
    return {e["line"]: e for e in entradas}


class TestMapeamento:
    def test_todo_codigo_do_catalogo_mapeia_exceto_os_refinados(self):
        do_catalogo = {c for n in NORMAS for c in n.ruff}
        mapeados = set(rot.CODIGO_PARA_NORMAS)
        assert do_catalogo - mapeados == set(rot.CODIGOS_QUE_NAO_ROTULAM)
        assert mapeados <= do_catalogo

    def test_refinamentos_do_preregistro(self):
        assert rot.CODIGOS_QUE_NAO_ROTULAM == {"I001", "N806"}
        assert "I001" not in rot.CODIGO_PARA_NORMAS
        assert rot.CODIGO_PARA_NORMAS["E401"] == ("import_unico",)
        assert rot.CODIGO_PARA_NORMAS["E741"] == ("nome_proibido",)

    @pytest.mark.parametrize("norma", [n for n in NORMAS if n.id != "import_ordem"])
    def test_exemplo_do_catalogo_rotula_a_propria_norma(self, norma):
        fonte = norma.exemplo.rstrip("\n").split("\n")
        entradas = rot.entradas_added_lines(fonte, list(range(len(fonte))), "added")
        normas = {e["sub_regra"] for e in entradas if e["viola"]}
        normas |= {n for e in entradas for n in e.get("outras_normas", [])}
        assert norma.id in normas


class TestRotulagem:
    def test_negativa_limpa(self):
        _, es = _rotular('''
            """Doc."""
            VALOR = 1
        ''')
        assert all(not e["viola"] and not e.get("ambiguo") for e in es)

    def test_positiva_e_multinorma_pela_ordem_do_catalogo(self):
        fonte, es = _rotular("""
            def f(o):
                if o == None: return 1
        """, so={1})
        e = es[0]
        assert e["viola"] and e["sub_regra"] == "nulo"
        assert e["outras_normas"] == ["instrucoes_compostas"]
        assert e["regra"] == "pep8-recomendacoes"

    def test_fora_do_catalogo_sai_da_matriz(self):
        fonte, es = _rotular("x = [1,2]")
        e = es[0]
        assert not e["viola"] and e["ambiguo"] and e["fora_catalogo"]
        assert e["motivo_exclusao"] == rot.MOTIVO_FORA
        assert "E231" in e["achados_fora"]

    def test_n806_nao_rotula(self):
        fonte, es = _rotular("""
            def f():
                Foo = 2
                return Foo
        """, so={1})
        e = es[0]
        assert not e["viola"] and e["achados_fora"] == ["N806"]

    def test_n816_so_com_literal(self):
        _, es = _rotular("""
            maxRetries = 3
            fooBar = make()
        """)
        assert es[0]["viola"] and es[0]["sub_regra"] == "constante_maiuscula"
        assert not es[1]["viola"] and es[1]["achados_fora"] == ["N816"]

    def test_i001_nao_rotula_import_ordem(self):
        _, es = _rotular("""
            import os
            import json
        """)
        assert not any(e["viola"] for e in es)

    def test_import_ordem_padrao_depois_de_terceiros(self):
        fonte, es = _rotular("""
            import requests
            import os
        """)
        assert es[1]["viola"] and es[1]["sub_regra"] == "import_ordem"

    def test_import_ordem_so_em_arquivo_novo(self):
        fonte, es = _rotular("""
            import requests
            import os
        """, status="modified", so={1})
        e = es[0]
        assert not e["viola"] and e["motivo_exclusao"] == rot.MOTIVO_VIZINHANCA

    def test_vizinhanca_em_arquivo_modificado_vai_para_fora(self):
        fonte, es = _rotular("""
            def a():
                return 1
            def b():
                return 2
        """, status="modified", so={2})
        e = es[0]
        assert not e["viola"] and e["fora_catalogo"]
        assert e["motivo_exclusao"] == rot.MOTIVO_VIZINHANCA

    def test_except_nu_so_pass_viola(self):
        _, es = _rotular("""
            try:
                run()
            except:
                pass
        """)
        assert es[2]["viola"] and es[2]["sub_regra"] == "except_nu"

    def test_except_nu_que_relanca_e_negativo(self):
        _, es = _rotular("""
            try:
                run()
            except:
                raise
        """)
        assert not any(e["viola"] or e.get("ambiguo") for e in es)

    def test_except_nu_com_outro_corpo_sai_da_matriz(self):
        _, es = _rotular("""
            try:
                run()
            except:
                print("x")
        """)
        e = es[2]
        assert e["ambiguo"] and e["motivo_exclusao"] == rot.MOTIVO_EXCEPT

    def test_slice_com_espacos_nao_e_espaco_antes_virgula(self):
        _, es = _rotular("y = x[1 : 2]")
        assert not es[0]["viola"]

    def test_achado_em_linha_de_contexto_e_ignorado(self):
        fonte = _src("""
            x=1
            y = 2
        """)
        es = rot.entradas_added_lines(fonte, [1], "modified")
        assert not es[0]["viola"] and not es[0].get("ambiguo")

    def test_continuacao_de_import_ordem_sai_da_matriz(self):
        fonte, es = _rotular("""
            import requests
            from os import (
                path,
                sep,
            )
        """)
        assert es[1]["viola"]
        assert [e.get("motivo_exclusao") for e in es[2:]] == [rot.MOTIVO_CONTINUACAO] * 3

    def test_copia_positiva_igual_nao_gera_conflito(self):
        fonte = _src("""
            x=1
            def f():
                x=1
        """)
        es = rot.entradas_added_lines(fonte, [0, 2], "added")
        assert es[0]["viola"] and es[1]["viola"]

    def test_conflito_texto_exclui_a_copia_negativa_do_positivo(self):
        # `except:` com pass viola; `except:` que relanca nao viola. O texto e
        # o mesmo, e o classificador (D-003) nao distingue as duas linhas.
        _, es = _rotular("""
            try:
                run()
            except:
                pass
            try:
                run()
            except:
                raise
        """)
        assert es[2]["viola"]
        assert es[6]["ambiguo"] and es[6]["motivo_exclusao"] == rot.MOTIVO_CONFLITO
        assert es[6]["fora_catalogo"] is False

    def test_hard_negative_pelo_padrao_do_catalogo(self):
        _, es = _rotular("""
            if x is not None:
                pass
        """)
        assert es[0]["hard_negative"] and es[0]["regra"] == "pep8-recomendacoes"

    def test_docstring_publica_nao_e_rotulada(self):
        _, es = _rotular("""
            def publica():
                return 1
        """)
        assert not any(e["viola"] or e.get("ambiguo") for e in es)


class TestImportOrdem:
    def test_sem_violacao(self):
        assert rot.import_ordem_linhas("import os\nimport requests\n") == []

    def test_future_e_docstring_nao_contam(self):
        codigo = '"""Doc."""\nfrom __future__ import annotations\nimport os\n'
        assert rot.import_ordem_linhas(codigo) == []

    def test_relativo_antes_de_padrao(self):
        assert rot.import_ordem_linhas("from . import a\nimport os\n") == [1]

    def test_para_no_primeiro_comando(self):
        codigo = "import requests\nX = 1\nimport os\n"
        assert rot.import_ordem_linhas(codigo) == []


class TestPatch:
    def test_arquivo_novo(self):
        patch, adicionadas = mt.construir_patch(None, ["a", "b", "c"])
        assert patch == "@@ -0,0 +1,3 @@\n+a\n+b\n+c"
        assert adicionadas == [0, 1, 2]

    def test_modificado_confere_com_o_parser_do_validador(self):
        antes = [f"l{i}" for i in range(20)]
        depois = antes[:10] + ["novo1", "novo2"] + antes[10:]
        depois[3] = "trocada"
        patch, adicionadas = mt.construir_patch(antes, depois)
        partes = parse_patch(patch)
        mais = [t for tipo, n, t in partes if tipo == "+"]
        assert mais == [depois[j] for j in adicionadas] == ["trocada", "novo1", "novo2"]
        for tipo, n, t in partes:
            if tipo in (" ", "+"):
                assert depois[n - 1] == t
        assert [t for _, t in linhas_adicionadas(patch)] == mais

    def test_hunk_com_contadores_mesmo_de_uma_linha(self):
        patch, _ = mt.construir_patch(["a"], ["a", "b"])
        assert patch.startswith("@@ -1,1 +1,2 @@")

    def test_construir_arquivo_modificado_traz_source_after(self):
        f = mt.ArquivoFonte("m.py", "modified", "a = 1\nb = 2\n", "a = 1\n")
        arq = mt.construir_arquivo(f)
        assert arq["source_after"] == "a = 1\nb = 2"
        assert [e["line"] for e in arq["added_lines"]] == ["b = 2"]

    def test_construir_arquivo_novo_sem_source_after(self):
        arq = mt.construir_arquivo(mt.ArquivoFonte("n.py", "added", "a = 1\n"))
        assert "source_after" not in arq


class TestFiltros:
    @pytest.mark.parametrize("caminho,esperado", [
        ("pkg/mod.py", True),
        ("tests/test_a.py", False),
        ("pkg/tests/helpers.py", False),
        ("pkg/test_x.py", False),
        ("pkg/x_test.py", False),
        ("pkg/conftest.py", False),
        ("docs/conf.py", False),
        ("pkg/migrations/0001.py", False),
        ("pkg/_vendor/x.py", False),
        ("pkg/api_pb2.py", False),
        ("pkg/README.md", False),
        ("setup.py", True),
    ])
    def test_caminho_candidato(self, caminho, esperado):
        assert mt.caminho_candidato(caminho) is esperado

    def test_cabecalho_gerado(self):
        assert mt.cabecalho_gerado(["# Generated by protoc", "x = 1"])
        assert mt.cabecalho_gerado(["# DO NOT EDIT"])
        assert not mt.cabecalho_gerado(["x = 1"] * 10 + ["# generated"])

    @pytest.mark.parametrize("dados,motivo", [
        (b"\xff\xfe", "nao_utf8"),
        (b"a = 1\r\n", "cr"),
        (b"\xef\xbb\xbfa = 1\n", "nao_utf8"),
        (b"def (:\n", "ast"),
        (b"", "tamanho"),
        (("x = 1\n" * 2001).encode(), "tamanho"),
        (b"# autogenerated\nx = 1\n", "gerado"),
    ])
    def test_conteudo_rejeitado(self, dados, motivo):
        texto, m = mt.conteudo_aceitavel(dados)
        assert texto is None
        if motivo != "nao_utf8":
            assert m == motivo or (motivo == "nao_utf8" and m == "bom")

    def test_conteudo_aceito(self):
        texto, m = mt.conteudo_aceitavel(b"x = 1\n")
        assert texto == "x = 1\n" and m == ""

    def test_elegivel_por_nomes(self):
        ok = [("M", "a.py"), ("M", "README.md")]
        assert mt.elegivel_por_nomes(ok, "ana", "Fix bug") == [("M", "a.py")]
        assert mt.elegivel_por_nomes(ok, "dependabot[bot]", "Fix") is None
        assert mt.elegivel_por_nomes(ok, "ana", "Revert x") is None
        assert mt.elegivel_por_nomes([("D", "a.py")], "ana", "x") is None
        assert mt.elegivel_por_nomes([("M", "README.md")], "ana", "x") is None
        quatro = [("M", f"m{i}.py") for i in range(4)]
        assert mt.elegivel_por_nomes(quatro, "ana", "x") is None
        nove = [("M", "a.py")] + [("M", f"d{i}.md") for i in range(8)]
        assert mt.elegivel_por_nomes(nove, "ana", "x") is None

    def test_arquivo_de_teste_e_ignorado_nao_descarta_o_commit(self):
        misto = [("M", "src/a.py"), ("M", "tests/test_a.py")]
        assert mt.elegivel_por_nomes(misto, "ana", "x") == [("M", "src/a.py")]
        so_teste = [("M", "tests/test_a.py")]
        assert mt.elegivel_por_nomes(so_teste, "ana", "x") is None
        assert mt.elegivel_por_nomes(
            [("M", "src/a.py"), ("D", "tests/test_a.py")], "ana", "x"
        ) == [("M", "src/a.py")]
        assert mt.elegivel_por_nomes(
            [("M", "src/a.py"), ("D", "src/b.py")], "ana", "x") is None

    def test_detectar_licenca(self):
        assert mt.detectar_licenca("Permission is hereby granted, free of charge, to") == "MIT"
        assert mt.detectar_licenca("Apache License\nVersion 2.0, January 2004") == "Apache-2.0"
        bsd = "Redistribution and use in source and binary forms"
        assert mt.detectar_licenca(bsd + " ... Neither the name of") == "BSD-3-Clause"
        assert mt.detectar_licenca(bsd) == "BSD-2-Clause"
        assert mt.detectar_licenca("GNU GENERAL PUBLIC LICENSE") is None


def _cand(repo, commit, estrato, positivas):
    pr = {"estrato": estrato}
    return mt.Candidato(repo, commit, pr, mt.Counter(positivas))


class TestSeletor:
    def test_limpo_respeita_cota_por_repo_e_global(self):
        s = mt.Seletor(meta_positiva=2, meta_limpo=2)
        a = _cand("r1", "c1", "limpo", {})
        b = _cand("r1", "c2", "limpo", {})
        c = _cand("r2", "c3", "limpo", {})
        assert s.pode(a)
        s.aceitar(a)
        assert not s.pode(b)  # 1 limpo por repo
        assert s.pode(c)

    def test_positiva_exige_cobertura_na_passada_a(self):
        s = mt.Seletor(meta_positiva=5, meta_limpo=0, minimo_cobertura=2)
        s.aceitar(_cand("r1", "c1", "com_positiva", {"nulo": 2}))
        repetida = _cand("r2", "c2", "com_positiva", {"nulo": 1})
        nova = _cand("r2", "c3", "com_positiva", {"nulo": 1, "booleano": 1})
        assert not s.pode(repetida)
        assert s.pode(repetida, relaxado=True)
        assert s.pode(nova)

    def test_limite_por_repo_de_positivas(self):
        s = mt.Seletor(meta_positiva=5, meta_limpo=0, max_positiva_repo=1)
        s.aceitar(_cand("r1", "c1", "com_positiva", {"nulo": 1}))
        assert not s.pode(_cand("r1", "c2", "com_positiva", {"booleano": 1}))

    def test_completo_e_repo_cheio(self):
        s = mt.Seletor(meta_positiva=1, meta_limpo=1, max_positiva_repo=1,
                       max_limpo_repo=1)
        s.aceitar(_cand("r1", "c1", "com_positiva", {"nulo": 1}))
        assert not s.completo() and not s.repo_cheio("r1")
        s.aceitar(_cand("r1", "c2", "limpo", {}))
        assert s.completo() and s.repo_cheio("r1")

    def test_nao_aceita_o_mesmo_commit_duas_vezes(self):
        s = mt.Seletor()
        c = _cand("r1", "c1", "com_positiva", {"nulo": 1})
        s.aceitar(c)
        assert not s.pode(c)


class TestAvaliacao:
    def test_pr_com_positiva_e_limpo(self):
        meta = {"pr_id": "RT-001", "description": "d"}
        sujo = [mt.ArquivoFonte("a.py", "added", "\n".join(["x=1"] + ["y = 1"] * 11))]
        pr = mt.avaliar_arquivos(sujo, meta)
        assert pr["estrato"] == "com_positiva"
        limpo = [mt.ArquivoFonte("a.py", "added", "\n".join(f"v{i} = {i}" for i in range(12)))]
        assert mt.avaliar_arquivos(limpo, meta)["estrato"] == "limpo"

    def test_rejeita_fora_da_faixa_de_linhas(self):
        meta = {"pr_id": "RT-001", "description": "d"}
        curto = [mt.ArquivoFonte("a.py", "added", "v = 1\n")]
        assert mt.avaliar_arquivos(curto, meta) is None
        longo = [mt.ArquivoFonte("a.py", "added", "\n".join(f"v{i} = 1" for i in range(81)))]
        assert mt.avaliar_arquivos(longo, meta) is None


def _dataset_pequeno():
    meta = {"pr_id": "RT-001", "description": "d", "repo": "o/r", "commit": "a" * 40,
            "licenca": "MIT", "data_commit": "2026-01-01",
            "url_commit": "https://github.com/o/r/commit/" + "a" * 40}
    corpo = ["import requests", "import os, sys", "x=1", "y = [1,2]", "z = 1", ""]
    corpo += [f"v{i} = {i}" for i in range(14)]
    corpo += ["if z is not None:", "    pass"]
    pr = mt.avaliar_arquivos(
        [mt.ArquivoFonte("a.py", "added", "\n".join(corpo) + "\n")], meta)
    return [pr]


class TestAuditoria:
    def test_amostra_nao_traz_rotulo_e_e_deterministica(self):
        ds = _dataset_pequeno()
        pep8 = mt.ler_texto(mt.PEP8)
        pub1, gab1 = mt.amostra_auditoria(ds, pep8)
        pub2, gab2 = mt.amostra_auditoria(ds, pep8)
        assert pub1 == pub2 and gab1 == gab2
        assert all(r["rotulo_automatico"] == "" and r["rotulo_anotador"] == ""
                   for r in pub1)
        assert set(pub1[0]) >= {"id", "arquivo", "linha", "texto",
                                "texto_da_norma_candidata", "rotulo_automatico"}
        assert not any("viola" in r or "sub_regra" in r for r in pub1)
        assert all(r["texto"].strip() for r in pub1)

    def test_gabarito_confere_com_a_candidata(self):
        ds = _dataset_pequeno()
        pub, gab = mt.amostra_auditoria(ds, mt.ler_texto(mt.PEP8))
        por_id = {g["id"]: g for g in gab}
        for p in pub:
            g = por_id[p["id"]]
            assert p["texto_da_norma_candidata"].startswith(f"[{g['norma_candidata']}]")
            if g["viola"] and g["sub_regra"] == g["norma_candidata"]:
                assert g["esperado_para_candidata"] == "sim"

    def test_enunciado_vem_da_pep8(self):
        texto = mt.enunciado_da_norma("nulo", mt.ler_texto(mt.PEP8))
        assert "None" in texto and len(texto) <= 400


class TestKappa:
    def test_concordancia_total(self):
        assert mt.kappa_cohen(["sim", "nao", "sim"], ["sim", "nao", "sim"]) == 1.0

    def test_exemplo_conhecido(self):
        a = ["sim"] * 20 + ["nao"] * 5 + ["sim"] * 10 + ["nao"] * 15
        b = ["sim"] * 20 + ["sim"] * 5 + ["nao"] * 10 + ["nao"] * 15
        assert mt.kappa_cohen(a, b) == pytest.approx(0.4, abs=1e-9)

    def test_tamanhos_diferentes(self):
        with pytest.raises(ValueError):
            mt.kappa_cohen(["sim"], [])

    def test_calcular_kappa_ignora_excluidas_e_incertas(self):
        gab = [
            {"id": "A001", "esperado_para_candidata": "sim"},
            {"id": "A002", "esperado_para_candidata": "nao"},
            {"id": "A003", "esperado_para_candidata": "excluida"},
            {"id": "A004", "esperado_para_candidata": "nao"},
        ]
        ann = [
            {"id": "A001", "rotulo_anotador": "Sim"},
            {"id": "A002", "rotulo_anotador": "nao"},
            {"id": "A003", "rotulo_anotador": "sim"},
            {"id": "A004", "rotulo_anotador": "incerto"},
        ]
        r = mt.calcular_kappa(gab, ann)
        assert r["n_comparadas"] == 2 and r["excluidas_do_calculo"] == 1
        assert r["sem_resposta_ou_incerta"] == 1
        assert r["concordancia_observada"] == 1.0


class TestPreRegistro:
    def test_repositorios_do_script_estao_no_preregistro(self):
        texto = mt.PREREGISTRO.read_text(encoding="utf-8")
        for slug, licenca in mt.REPOS:
            assert f"| {slug} | {licenca} |" in texto

    def test_parametros_do_script_estao_no_preregistro(self):
        texto = mt.PREREGISTRO.read_text(encoding="utf-8")
        assert mt.JANELA_INICIO[:10] in texto and mt.JANELA_FIM[:10] in texto
        assert mt.CLONE_DESDE in texto
        assert str(mt.SEMENTE_AUDITORIA) in texto
        assert rot.RUFF_VERSION in texto
        assert str(mt.MAX_ELEGIVEIS_POR_REPO) in texto

    def test_ruff_instalado_e_o_do_preregistro(self):
        assert mt.versao_ruff() == rot.RUFF_VERSION


def test_norma_ids_no_dataset_pequeno_sao_do_catalogo():
    for e in _dataset_pequeno()[0]["files"][0]["added_lines"]:
        if e["viola"]:
            assert e["sub_regra"] in NORMAS_POR_ID


class TestValidador:
    def _pr(self):
        pr = _dataset_pequeno()[0]
        return pr

    def test_pr_valido_passa(self):
        erros: list[str] = []
        vt.validar_pr(self._pr(), erros)
        assert erros == []

    def test_rotulo_adulterado_reprova(self):
        pr = self._pr()
        pr["files"][0]["added_lines"][-1]["viola"] = True
        pr["files"][0]["added_lines"][-1]["regra"] = "pep8-nomes"
        pr["files"][0]["added_lines"][-1]["sub_regra"] = "nome_classe"
        erros: list[str] = []
        vt.validar_pr(pr, erros)
        assert any("difere do verificador" in e for e in erros)

    def test_patch_inconsistente_reprova(self):
        pr = self._pr()
        pr["files"][0]["patch"] = pr["files"][0]["patch"].replace("+z = 1", "+z = 2")
        erros: list[str] = []
        vt.validar_pr(pr, erros)
        assert any("patch" in e for e in erros)

    def test_licenca_fora_da_lista_reprova(self):
        pr = self._pr()
        pr["licenca"] = "GPL-3.0"
        erros: list[str] = []
        vt.validar_pr(pr, erros)
        assert any("licenca" in e for e in erros)

    def test_estrato_incoerente_reprova(self):
        pr = self._pr()
        pr["estrato"] = "limpo"
        erros: list[str] = []
        vt.validar_pr(pr, erros)
        assert any("estrato" in e for e in erros)

    def test_arquivo_de_teste_reprova(self):
        pr = self._pr()
        pr["files"][0]["filename"] = "tests/test_a.py"
        erros: list[str] = []
        vt.validar_pr(pr, erros)
        assert any("candidato" in e for e in erros)

    def test_quantidade_de_prs(self):
        erros = vt.validar_dataset(_dataset_pequeno())
        assert any("PRs, fora de" in e for e in erros)

    def test_pr_id_duplicado(self):
        erros = vt.validar_dataset(_dataset_pequeno() * 2)
        assert any("duplicado" in e for e in erros)

    def test_contagens_do_dataset_pequeno(self):
        c = mt.contagens(_dataset_pequeno())
        t = c["totais"]
        assert t["prs"] == 1 and t["arquivos"] == 1
        assert t["linhas"] == t["positivas"] + t["negativas"] + t["fora_da_matriz"]
        assert sum(c["positivas_por_norma"].values()) == t["positivas"]
        assert sum(c["positivas_por_familia"].values()) == t["positivas"]
