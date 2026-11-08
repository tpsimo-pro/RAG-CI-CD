"""Testes unitários para rag_reviewer/llm_client.py e rag_reviewer/reviewer.py.

Todos os testes são isolados via unittest.mock — sem chamadas reais à API.
"""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from rag_reviewer.diff_parser import FileDiff
from rag_reviewer.llm_client import _VALID_SEVERITIES, LLMClient, Violation
from rag_reviewer.retriever import RetrievedContext

# ── Helpers de fixture ────────────────────────────────────────────────────────


def make_file_diff(
    filename: str = "src/app.py",
    added_lines: list | None = None,
) -> FileDiff:
    if added_lines is None:
        added_lines = ["def foo():", "    return 42"]
    return FileDiff(
        filename=filename,
        patch="",
        status="modified",
        additions=len(added_lines),
        deletions=0,
        added_lines=added_lines,
    )


def make_chunk(
    text: str = "Funções devem ter responsabilidade única.",
    source: str = "coding_standards.md",
    section: str = "3.2 Funções",
    score: float = 0.85,
) -> dict:
    return {
        "text": text,
        "source": source,
        "section": section,
        "score": score,
    }


def make_context(
    filename: str = "src/app.py",
    added_lines: list | None = None,
    chunks: list | None = None,
) -> RetrievedContext:
    fd = make_file_diff(filename=filename, added_lines=added_lines)
    return RetrievedContext(
        file_diff=fd,
        chunks=chunks if chunks is not None else [make_chunk()],
        query_text=f"Arquivo: {filename}\n",
    )


def make_violation_dict(
    line_content: str = "    return 42",
    violation_description: str = "Função retorna valor mágico",
    norm_reference: str = "coding_standards.md § 3.2",
    severity: str = "HIGH",
    suggestion: str = "Use uma constante nomeada",
) -> dict:
    return {
        "line_content": line_content,
        "violation_description": violation_description,
        "norm_reference": norm_reference,
        "severity": severity,
        "suggestion": suggestion,
    }


def make_llm_response(violations: list | None = None) -> str:
    """Gera uma resposta JSON simulando a saída do LLM."""
    data = {
        "violations": violations if violations is not None else [make_violation_dict()]
    }
    return json.dumps(data)


def make_llm_client(api_key: str = "sk-test") -> LLMClient:
    """Cria LLMClient com api_key explícita para evitar dependência do .env."""
    with patch.object(LLMClient, "_load_prompt", return_value="prompt mock"):
        client = LLMClient.__new__(LLMClient)
        client._api_key = api_key
        client._model = "groq-test"
        client._max_tokens = 1024
        client._temperature = 0.0
        client._client = None
        client._system_prompt = "system mock"
        client._review_template = "## Arquivo\n{filename}\n## Linhas\n{added_lines}\n## Normas\n{retrieved_chunks}"
    return client


# ══════════════════════════════════════════════════════════════════════════════
# Testes: Violation dataclass
# ══════════════════════════════════════════════════════════════════════════════


class TestViolation:
    def test_construction(self):
        v = Violation(
            line_content="x = 1",
            violation_description="Desc",
            norm_reference="doc § 1",
            severity="HIGH",
            suggestion="Fix it",
        )
        assert v.severity == "HIGH"
        assert v.line_content == "x = 1"

    def test_valid_severities_set(self):
        assert _VALID_SEVERITIES == frozenset({"HIGH", "MEDIUM", "LOW"})
        assert "CRITICAL" not in _VALID_SEVERITIES


# ══════════════════════════════════════════════════════════════════════════════
# Testes: LLMClient — prompts
# ══════════════════════════════════════════════════════════════════════════════


class TestLLMClientPrompts:
    def test_system_prompt_file_exists(self):
        path = (
            Path(__file__).parent.parent.parent
            / "rag_reviewer"
            / "prompts"
            / "system_prompt.txt"
        )
        assert path.exists(), f"system_prompt.txt não encontrado em {path}"

    def test_review_template_file_exists(self):
        path = (
            Path(__file__).parent.parent.parent
            / "rag_reviewer"
            / "prompts"
            / "review_template.txt"
        )
        assert path.exists(), f"review_template.txt não encontrado em {path}"

    def test_review_template_pede_a_linha_que_abre_o_bloco(self):
        path = (
            Path(__file__).parent.parent.parent
            / "rag_reviewer"
            / "prompts"
            / "review_template.txt"
        )
        template = path.read_text(encoding="utf-8")
        assert "linha que abre o bloco" in template
        # As chaves literais do schema continuam escapadas.
        template.format(filename="f.py", added_lines="x", retrieved_chunks="y")

    def test_load_prompt_raises_when_file_missing(self):
        with pytest.raises(FileNotFoundError, match="nonexistent.txt"):
            LLMClient._load_prompt("nonexistent.txt")

    def test_review_template_contains_placeholders(self):
        template = LLMClient._load_prompt("review_template.txt")
        assert "{filename}" in template
        assert "{added_lines}" in template
        assert "{retrieved_chunks}" in template


# ══════════════════════════════════════════════════════════════════════════════
# Testes: LLMClient — _validate_api_key
# ══════════════════════════════════════════════════════════════════════════════


class TestLLMClientValidation:
    def test_raises_when_api_key_missing(self):
        client = make_llm_client(api_key="")
        with pytest.raises(ValueError, match="GROQ_API_KEY"):
            client._validate_api_key()

    def test_passes_when_api_key_present(self):
        client = make_llm_client(api_key="sk-valid")
        client._validate_api_key()  # não deve levantar


# ══════════════════════════════════════════════════════════════════════════════
# Testes: LLMClient — _build_user_message
# ══════════════════════════════════════════════════════════════════════════════


class TestBuildUserMessage:
    def test_includes_filename(self):
        client = make_llm_client()
        ctx = make_context(filename="src/payment.py")
        msg = client._build_user_message(ctx)
        assert "src/payment.py" in msg

    def test_includes_added_lines(self):
        client = make_llm_client()
        ctx = make_context(added_lines=["amount = price * 1.1"])
        msg = client._build_user_message(ctx)
        assert "amount = price * 1.1" in msg

    def test_includes_chunk_source(self):
        client = make_llm_client()
        ctx = make_context(chunks=[make_chunk(source="clean_code.md")])
        msg = client._build_user_message(ctx)
        assert "clean_code.md" in msg

    def test_includes_chunk_section(self):
        client = make_llm_client()
        ctx = make_context(chunks=[make_chunk(section="4.1 Naming")])
        msg = client._build_user_message(ctx)
        assert "4.1 Naming" in msg

    def test_includes_chunk_text(self):
        client = make_llm_client()
        ctx = make_context(chunks=[make_chunk(text="Nomes devem ser descritivos.")])
        msg = client._build_user_message(ctx)
        assert "Nomes devem ser descritivos." in msg

    def test_multiple_chunks_separated(self):
        client = make_llm_client()
        ctx = make_context(
            chunks=[
                make_chunk(text="Norma A"),
                make_chunk(text="Norma B"),
            ]
        )
        msg = client._build_user_message(ctx)
        assert "Norma A" in msg
        assert "Norma B" in msg
        assert "---" in msg  # separador entre chunks


# ══════════════════════════════════════════════════════════════════════════════
# Testes: LLMClient — _extract_json
# ══════════════════════════════════════════════════════════════════════════════


class TestExtractJson:
    def test_recupera_violacoes_completas_de_resposta_truncada(self):
        client = make_llm_client()
        raw = (
            '{"violations": [{"line_content": "a", "severity": "LOW"}, '
            '{"line_content": "b", "severity": "LOW"}, {"line_content": "c'
        )
        result = client._extract_json(raw)
        assert [v["line_content"] for v in result["violations"]] == ["a", "b"]

    def test_recupera_com_virgula_sobrando_antes_de_chave(self):
        client = make_llm_client()
        raw = (
            '{\n  "violations": [\n    {\n      "line_content": "a",\n'
            '      "severity": "LOW",\n    },\n    {\n      "line_content": "b'
        )
        result = client._extract_json(raw)
        assert [v["line_content"] for v in result["violations"]] == ["a"]

    def test_truncada_sem_nenhuma_violacao_completa_levanta(self):
        client = make_llm_client()
        with pytest.raises(json.JSONDecodeError):
            client._extract_json('{"violations": [{"line_content": "a')

    def test_direct_json_parsing(self):
        client = make_llm_client()
        raw = '{"violations": []}'
        assert client._extract_json(raw) == {"violations": []}

    def test_extracts_json_from_code_block(self):
        client = make_llm_client()
        raw = 'Texto antes\n```json\n{"violations": []}\n```\nTexto depois'
        result = client._extract_json(raw)
        assert result == {"violations": []}

    def test_extracts_json_from_plain_code_block(self):
        client = make_llm_client()
        raw = '```\n{"violations": []}\n```'
        result = client._extract_json(raw)
        assert result == {"violations": []}

    def test_raises_when_no_valid_json(self):
        import json as _json

        client = make_llm_client()
        with pytest.raises(_json.JSONDecodeError):
            client._extract_json("Isso não é JSON de jeito nenhum.")

    def test_nested_json_preserved(self):
        client = make_llm_client()
        raw = json.dumps({"violations": [make_violation_dict()]})
        data = client._extract_json(raw)
        assert len(data["violations"]) == 1


# ══════════════════════════════════════════════════════════════════════════════
# Testes: LLMClient — _parse_single_violation
# ══════════════════════════════════════════════════════════════════════════════


class TestParseSingleViolation:
    def test_parses_valid_dict(self):
        client = make_llm_client()
        v = client._parse_single_violation(make_violation_dict())
        assert isinstance(v, Violation)
        assert v.severity == "HIGH"

    def test_severity_normalized_to_uppercase(self):
        client = make_llm_client()
        d = make_violation_dict(severity="high")
        v = client._parse_single_violation(d)
        assert v.severity == "HIGH"

    def test_critical_is_no_longer_valid_and_defaults_to_low(self):
        client = make_llm_client()
        v = client._parse_single_violation(make_violation_dict(severity="CRITICAL"))
        assert v.severity == "LOW"

    def test_invalid_severity_defaults_to_low(self):
        client = make_llm_client()
        d = make_violation_dict(severity="BLOCKER")  # não existe
        v = client._parse_single_violation(d)
        assert v.severity == "LOW"

    def test_missing_required_field_raises(self):
        client = make_llm_client()
        d = make_violation_dict()
        del d["line_content"]
        with pytest.raises(KeyError):
            client._parse_single_violation(d)


# ══════════════════════════════════════════════════════════════════════════════
# Testes: LLMClient — _parse_response
# ══════════════════════════════════════════════════════════════════════════════


class TestParseResponse:
    def test_returns_violations_from_json(self):
        client = make_llm_client()
        raw = make_llm_response([make_violation_dict()])
        violations = client._parse_response(raw)
        assert len(violations) == 1
        assert isinstance(violations[0], Violation)

    def test_empty_violations_returns_empty_list(self):
        client = make_llm_client()
        raw = json.dumps({"violations": []})
        violations = client._parse_response(raw)
        assert violations == []

    def test_multiple_violations_parsed(self):
        client = make_llm_client()
        raw = make_llm_response(
            [
                make_violation_dict(line_content="line1"),
                make_violation_dict(line_content="line2"),
            ]
        )
        violations = client._parse_response(raw)
        assert len(violations) == 2

    def test_invalid_violation_entry_is_skipped(self):
        client = make_llm_client()
        bad = {"wrong_key": "no required fields"}
        raw = json.dumps({"violations": [make_violation_dict(), bad]})
        violations = client._parse_response(raw)
        # O inválido deve ser ignorado, o válido deve ser parseado
        assert len(violations) == 1

    def test_missing_violations_key_returns_empty(self):
        client = make_llm_client()
        raw = json.dumps({"other_key": "value"})
        violations = client._parse_response(raw)
        assert violations == []


# ══════════════════════════════════════════════════════════════════════════════
# Testes: LLMClient — review (integração mockada)
# ══════════════════════════════════════════════════════════════════════════════


class TestLLMClientReview:
    def _mock_api_response(self, text: str) -> MagicMock:
        message = MagicMock()
        message.content = text
        choice = MagicMock()
        choice.message = message
        response = MagicMock()
        response.choices = [choice]
        return response

    def test_review_returns_violations(self):
        client = make_llm_client()
        mock_api = MagicMock()
        mock_api.chat.completions.create.return_value = self._mock_api_response(
            make_llm_response([make_violation_dict()])
        )
        client._client = mock_api

        ctx = make_context()
        violations = client.review(ctx)
        assert len(violations) == 1
        assert isinstance(violations[0], Violation)

    def test_review_calls_api_with_model(self):
        client = make_llm_client()
        mock_api = MagicMock()
        mock_api.chat.completions.create.return_value = self._mock_api_response(
            json.dumps({"violations": []})
        )
        client._client = mock_api

        ctx = make_context()
        client.review(ctx)

        call_kwargs = mock_api.chat.completions.create.call_args.kwargs
        assert call_kwargs["model"] == "groq-test"

    def test_review_raises_when_no_api_key(self):
        client = make_llm_client(api_key="")
        with pytest.raises(ValueError, match="GROQ_API_KEY"):
            client.review(make_context())

    def test_review_returns_empty_for_no_violations(self):
        client = make_llm_client()
        mock_api = MagicMock()
        mock_api.chat.completions.create.return_value = self._mock_api_response(
            json.dumps({"violations": []})
        )
        client._client = mock_api

        violations = client.review(make_context())
        assert violations == []


class TestAmbiguous:
    def test_ambiguous_true_forces_low(self):
        client = make_llm_client()
        d = make_violation_dict(severity="HIGH")
        d["ambiguous"] = True
        v = client._parse_single_violation(d)
        assert v.ambiguous is True
        assert v.severity == "LOW"

    def test_ambiguous_absent_defaults_to_false(self):
        client = make_llm_client()
        v = client._parse_single_violation(make_violation_dict())
        assert v.ambiguous is False

    @pytest.mark.parametrize("valor", [False, "false", "true", 1, None])
    def test_only_boolean_true_is_ambiguous(self, valor):
        client = make_llm_client()
        d = make_violation_dict()
        d["ambiguous"] = valor
        assert client._parse_single_violation(d).ambiguous is False


class TestPromptsDaProducao:
    _PASTA = Path(__file__).resolve().parents[2] / "rag_reviewer" / "prompts"

    def test_prompts_nao_citam_critical_nem_normas_organizacionais(self):
        for nome in ("system_prompt.txt", "review_template.txt"):
            texto = (self._PASTA / nome).read_text(encoding="utf-8")
            assert "CRITICAL" not in texto
            assert "organizacion" not in texto.lower()

    def test_template_pede_o_campo_ambiguous(self):
        texto = (self._PASTA / "review_template.txt").read_text(encoding="utf-8")
        assert '"ambiguous"' in texto


class TestSemRecuperacao:
    def test_prompts_da_linha_de_base_nao_citam_trechos_recuperados(self):
        with patch("rag_reviewer.llm_client.get_settings") as settings:
            settings.return_value.groq_api_key = "k"
            settings.return_value.llm_model = "m"
            settings.return_value.llm_temperature = 0.0
            client = LLMClient(sem_recuperacao=True)
        assert "{retrieved_chunks}" not in client._review_template
        assert "fornecid" not in client._system_prompt
        msg = client._build_user_message(
            make_context(chunks=[make_chunk(text="Norma que nao deve aparecer")])
        )
        assert "Norma que nao deve aparecer" not in msg

    def test_prompts_da_linha_de_base_seguem_o_esquema_de_producao(self):
        pasta = Path(__file__).resolve().parents[2] / "rag_reviewer" / "prompts"
        sistema = (pasta / "system_prompt_sem_rag.txt").read_text(encoding="utf-8")
        modelo = (pasta / "review_template_sem_rag.txt").read_text(encoding="utf-8")
        assert "CRITICAL" not in sistema + modelo
        assert "HIGH, MEDIUM ou LOW" in sistema
        assert '"ambiguous"' in modelo

    def test_prompts_padrao_seguem_com_chunks(self):
        with patch("rag_reviewer.llm_client.get_settings") as settings:
            settings.return_value.groq_api_key = "k"
            settings.return_value.llm_model = "m"
            settings.return_value.llm_temperature = 0.0
            client = LLMClient()
        assert "{retrieved_chunks}" in client._review_template


# ══════════════════════════════════════════════════════════════════════════════
# Testes: registro de chamadas e modo de raciocínio
# ══════════════════════════════════════════════════════════════════════════════


class TestRegistroDeChamadas:
    def _resposta(self, finish_reason="stop", completion_tokens=120):
        message = MagicMock()
        message.content = '{"violations": []}'
        message.reasoning = None
        choice = MagicMock()
        choice.message = message
        choice.finish_reason = finish_reason
        response = MagicMock()
        response.choices = [choice]
        response.usage.prompt_tokens = 800
        response.usage.completion_tokens = completion_tokens
        return response

    def test_registra_finish_reason_e_tokens(self):
        client = make_llm_client()
        mock_api = MagicMock()
        mock_api.chat.completions.create.return_value = self._resposta("length", 900)
        client._client = mock_api
        ctx = MagicMock()
        ctx.file_diff.filename = "app/x.py"
        ctx.file_diff.added_lines = ["x = 1"]
        ctx.chunks = []
        client.review(ctx)
        assert len(client.call_log) == 1
        entrada = client.call_log[0]
        assert entrada["filename"] == "app/x.py"
        assert entrada["finish_reason"] == "length"
        assert entrada["completion_tokens"] == 900
        assert entrada["has_reasoning_field"] is False
        assert entrada["think_tag_in_content"] is False

    def test_grava_jsonl_quando_ha_caminho(self, tmp_path):
        client = make_llm_client()
        client._call_log_path = tmp_path / "log" / "chamadas.jsonl"
        mock_api = MagicMock()
        mock_api.chat.completions.create.return_value = self._resposta()
        client._client = mock_api
        ctx = MagicMock()
        ctx.file_diff.filename = "a.py"
        ctx.file_diff.added_lines = ["y = 2"]
        ctx.chunks = []
        client.review(ctx)
        linhas = client._call_log_path.read_text(encoding="utf-8").splitlines()
        assert len(linhas) == 1
        assert json.loads(linhas[0])["filename"] == "a.py"

    def test_reasoning_effort_vai_em_extra_body(self):
        client = make_llm_client()
        client._reasoning_effort = "none"
        mock_api = MagicMock()
        mock_api.chat.completions.create.return_value = self._resposta()
        client._client = mock_api
        client._call_api("msg")
        kwargs = mock_api.chat.completions.create.call_args.kwargs
        assert kwargs["extra_body"] == {"reasoning_effort": "none"}

    def test_sem_reasoning_effort_nao_envia_parametro(self):
        client = make_llm_client()
        mock_api = MagicMock()
        mock_api.chat.completions.create.return_value = self._resposta()
        client._client = mock_api
        client._call_api("msg")
        kwargs = mock_api.chat.completions.create.call_args.kwargs
        assert "extra_body" not in kwargs
