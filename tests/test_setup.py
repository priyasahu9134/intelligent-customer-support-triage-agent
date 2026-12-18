from unittest.mock import MagicMock

import pytest
from groq import RateLimitError
from langchain_core.messages import AIMessage

from app import check_groq, config
from app.agent.llm import create_llm


@pytest.fixture(autouse=True)
def isolated_settings(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "ENV_FILE", tmp_path / ".env")
    monkeypatch.setenv("GROQ_API_KEY", "synthetic-test-key")
    monkeypatch.setenv("GROQ_MODEL", "openai/gpt-oss-20b")
    monkeypatch.delenv("LLM_TIMEOUT_SECONDS", raising=False)
    monkeypatch.delenv("LLM_MAX_RETRIES", raising=False)


def test_model_configuration():
    settings = config.load_settings()
    llm = create_llm(settings)
    assert llm.model_name == settings.model
    assert llm.max_retries == 2
    assert llm.request_timeout == 30
    assert "synthetic-test-key" not in repr(settings)
    llm.with_structured_output(check_groq.SampleOrder, method="json_schema", strict=True)
    llm.bind_tools([check_groq.sample_order_status])


@pytest.mark.parametrize("key,value", [
    ("GROQ_API_KEY", " "), ("GROQ_MODEL", ""), ("LLM_TIMEOUT_SECONDS", "0"),
    ("LLM_MAX_RETRIES", "3"),
])
def test_invalid_settings(key, value, monkeypatch, capsys):
    monkeypatch.setenv(key, value)
    assert check_groq.main() == 1
    assert "synthetic-test-key" not in capsys.readouterr().out


@pytest.fixture
def model(monkeypatch):
    client = MagicMock()
    models = client.return_value.__enter__.return_value.models.list.return_value
    models.data = [MagicMock(id="openai/gpt-oss-20b")]
    monkeypatch.setattr(check_groq, "Groq", client)
    llm = MagicMock()
    monkeypatch.setattr(check_groq, "create_llm", lambda settings: llm)
    llm.invoke.return_value = AIMessage(content="READY")
    llm.with_structured_output.return_value.invoke.return_value = check_groq.SampleOrder(
        order_id="ORD001", status="shipped"
    )
    llm.bind_tools.return_value.invoke.return_value = AIMessage(content="", tool_calls=[
        {"name": "sample_order_status", "args": {"order_id": "ORD001"}, "id": "demo"}
    ])
    return llm


def test_all_checks(model, capsys):
    assert check_groq.main() == 0
    assert capsys.readouterr().out.count("PASS") == 4


def test_unavailable_model(model, monkeypatch):
    monkeypatch.setenv("GROQ_MODEL", "missing-model")
    assert check_groq.main() == 1
    model.invoke.assert_not_called()


def test_wrong_order_is_blocked(model, monkeypatch):
    message = model.bind_tools.return_value.invoke.return_value
    message.tool_calls[0]["args"]["order_id"] = "ORD999"
    invoke = MagicMock()
    monkeypatch.setattr(type(check_groq.sample_order_status), "invoke", invoke)
    assert check_groq.main() == 1
    invoke.assert_not_called()


def test_bad_structured_result(model):
    model.with_structured_output.return_value.invoke.return_value = None
    assert check_groq.main() == 1
    model.bind_tools.assert_not_called()


def test_rate_limit(model, capsys):
    model.invoke.side_effect = RateLimitError("private", response=MagicMock(), body=None)
    assert check_groq.main() == 1
    output = capsys.readouterr().out
    assert "rate limit" in output and "private" not in output
