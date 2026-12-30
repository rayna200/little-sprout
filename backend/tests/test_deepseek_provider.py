from __future__ import annotations

import json
import logging
from uuid import uuid4

import httpx
import pytest
from fastapi.testclient import TestClient

from app.agent.provider import (
    DeepSeekProvider,
    MockProvider,
    ProviderTimeoutError,
    ProviderUnavailableError,
    create_provider,
)
from app.application import create_app
from app.core.config import ConfigError, load_settings
from app.seed import seed_database
from evals.runner import run_slow_evaluation
from scripts.deepseek_probe import main as probe_main
from scripts.deepseek_probe import run_probe
from tests.conftest import CONTENT_DIR, TEST_JWT_SECRET, login_headers

DUMMY_KEY = "sk-dummy-secret-key-for-tests"


def _deepseek_settings(tmp_path, **overrides):
    data = {
        "jwt_secret": TEST_JWT_SECRET,
        "database_url": f"sqlite:///{tmp_path / f'ds_{uuid4().hex}.db'}",
        "content_dir": str(CONTENT_DIR),
        "llm_provider": "deepseek",
        "llm_base_url": "https://api.deepseek.com",
        "llm_api_key": DUMMY_KEY,
        "llm_model": "deepseek-test-model",
    }
    data.update(overrides)
    return load_settings(**data)


def _valid_handler(captured: list[httpx.Request] | None = None):
    def handler(request: httpx.Request) -> httpx.Response:
        if captured is not None:
            captured.append(request)
        body = json.loads(request.content.decode("utf-8"))
        user_payload = json.loads(body["messages"][1]["content"])
        content = MockProvider().generate(user_payload).text
        return httpx.Response(
            200,
            json={
                "model": "deepseek-test-model",
                "choices": [{"message": {"content": content}}],
                "usage": {
                    "prompt_tokens": 12,
                    "completion_tokens": 34,
                    "total_tokens": 46,
                },
            },
        )

    return handler


def _sample_payload(**overrides):
    payload = {
        "persona": "teacher_assistant",
        "system_prompt": "SYSTEM PROMPT SENTINEL",
        "prompt_version": "teacher_assistant_v1",
        "request": {
            "age_band": "4-5",
            "theme": "沉与浮",
            "materials": ["透明水盆", "清水", "大块塑料积木"],
            "duration_minutes": 12,
            "notes": "",
        },
        "grounding": {
            "template": {
                "title": "沉与浮小实验",
                "domain": "科学",
                "duration_minutes": 12,
                "materials": ["透明塑料盆", "清水", "大块塑料积木"],
                "steps": ["先猜一猜", "放入水中观察", "说一说发现"],
                "safety_notes": ["成人全程陪同"],
                "observation_indicators": ["是否先预测再操作"],
                "home_extension": "和家长一起观察。",
            },
            "guidelines": [],
            "source_ids": ["template:sink_float_45"],
        },
        "age_rules": {
            "min_steps": 2,
            "max_steps": 3,
            "min_minutes": 10,
            "max_minutes": 15,
        },
        "repair_errors": [],
    }
    payload.update(overrides)
    return payload


def _make_api_client(tmp_path, handler, **overrides):
    settings = _deepseek_settings(tmp_path, **overrides)
    provider = DeepSeekProvider(
        settings, http_client=httpx.Client(transport=httpx.MockTransport(handler))
    )
    app = create_app(settings, provider=provider)
    seed_database(app.state.session_factory)
    client = TestClient(app)
    headers = login_headers(client, "teacher_demo", "demo-pass-123")
    return client, headers


def test_request_construction_headers_messages_repair_and_response(tmp_path):
    captured: list[httpx.Request] = []
    settings = _deepseek_settings(tmp_path)
    provider = DeepSeekProvider(
        settings,
        http_client=httpx.Client(
            transport=httpx.MockTransport(_valid_handler(captured))
        ),
    )
    result = provider.generate(
        _sample_payload(), repair_errors=["field title invalid"], timeout_seconds=7
    )
    assert len(captured) == 1
    request = captured[0]
    assert str(request.url) == "https://api.deepseek.com/chat/completions"
    assert request.headers["authorization"] == f"Bearer {DUMMY_KEY}"
    body = json.loads(request.content.decode("utf-8"))
    assert body["model"] == "deepseek-test-model"
    assert body["messages"][0] == {"role": "system", "content": "SYSTEM PROMPT SENTINEL"}
    user_payload = json.loads(body["messages"][1]["content"])
    assert "system_prompt" not in user_payload
    assert user_payload["prompt_version"] == "teacher_assistant_v1"
    assert user_payload["request"]["age_band"] == "4-5"
    assert user_payload["grounding"]["source_ids"] == ["template:sink_float_45"]
    assert user_payload["age_rules"]["min_steps"] == 2
    assert user_payload["repair_errors"] == ["field title invalid"]
    assert body["response_format"] == {"type": "json_object"}
    assert body["max_tokens"] == 8192
    assert body["stream"] is False

    assert result.provider == "deepseek"
    assert result.model == "deepseek-test-model"
    assert result.usage == {
        "prompt_tokens": 12,
        "completion_tokens": 34,
        "total_tokens": 46,
    }
    assert isinstance(result.latency_ms, int)
    parsed = json.loads(result.text)
    assert len(parsed["candidates"]) == 3


def test_json_mode_false_and_custom_max_tokens(tmp_path):
    captured: list[httpx.Request] = []
    settings = _deepseek_settings(
        tmp_path, llm_json_mode=False, llm_max_output_tokens=512
    )
    provider = DeepSeekProvider(
        settings,
        http_client=httpx.Client(
            transport=httpx.MockTransport(_valid_handler(captured))
        ),
    )
    provider.generate(_sample_payload())
    body = json.loads(captured[0].content.decode("utf-8"))
    assert "response_format" not in body
    assert body["max_tokens"] == 512


def test_strip_json_code_fence(tmp_path):
    settings = _deepseek_settings(tmp_path)
    content = '```json\n{"candidates": []}\n```'

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "model": "deepseek-test-model",
                "choices": [{"message": {"content": content}}],
                "usage": {},
            },
        )

    provider = DeepSeekProvider(
        settings, http_client=httpx.Client(transport=httpx.MockTransport(handler))
    )
    result = provider.generate(_sample_payload())
    assert result.text == '{"candidates": []}'


def test_provider_timeout_and_error_mapping(tmp_path):
    settings = _deepseek_settings(tmp_path)

    def timeout_handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("timeout", request=request)

    with pytest.raises(ProviderTimeoutError):
        DeepSeekProvider(
            settings,
            http_client=httpx.Client(transport=httpx.MockTransport(timeout_handler)),
        ).generate(_sample_payload())

    def connect_handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("network", request=request)

    with pytest.raises(ProviderUnavailableError):
        DeepSeekProvider(
            settings,
            http_client=httpx.Client(transport=httpx.MockTransport(connect_handler)),
        ).generate(_sample_payload())

    def http500_handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(500, json={"error": "boom-secret-body"})

    with pytest.raises(ProviderUnavailableError) as exc:
        DeepSeekProvider(
            settings,
            http_client=httpx.Client(transport=httpx.MockTransport(http500_handler)),
        ).generate(_sample_payload())
    assert "500" in str(exc.value)
    assert "boom-secret-body" not in str(exc.value)
    assert DUMMY_KEY not in str(exc.value)

    for bad_response in (
        httpx.Response(200, text="not-json"),
        httpx.Response(200, json={"choices": []}),
        httpx.Response(200, json={"choices": [{"message": {}}]}),
        httpx.Response(200, json=["not", "dict"]),
    ):
        with pytest.raises(ProviderUnavailableError):

            def handler(request: httpx.Request, resp=bad_response) -> httpx.Response:
                return resp

            DeepSeekProvider(
                settings,
                http_client=httpx.Client(
                    transport=httpx.MockTransport(handler)
                ),
            ).generate(_sample_payload())


def test_deepseek_config_fields_and_validation(tmp_path, monkeypatch):
    base = {
        "jwt_secret": TEST_JWT_SECRET,
        "database_url": f"sqlite:///{tmp_path / 'cfg.db'}",
        "content_dir": str(CONTENT_DIR),
    }
    defaults = load_settings(**base)
    assert defaults.llm_max_output_tokens == 8192
    assert defaults.llm_json_mode is True
    overridden = load_settings(
        **base, llm_max_output_tokens=1024, llm_json_mode=False
    )
    assert overridden.llm_max_output_tokens == 1024
    assert overridden.llm_json_mode is False
    with pytest.raises(ConfigError):
        load_settings(**base, llm_max_output_tokens=0)
    with pytest.raises(ConfigError):
        load_settings(**base, llm_json_mode="not-a-bool")

    monkeypatch.setenv("LLM_JSON_MODE", "false")
    assert load_settings(**base).llm_json_mode is False
    monkeypatch.setenv("LLM_JSON_MODE", "maybe")
    with pytest.raises(ConfigError):
        load_settings(**base)
    monkeypatch.delenv("LLM_JSON_MODE", raising=False)

    with pytest.raises(ConfigError):
        _deepseek_settings(tmp_path, llm_api_key="")
    with pytest.raises(ConfigError):
        _deepseek_settings(tmp_path, llm_model="  ")


def test_create_provider_types(tmp_path):
    mock_settings = load_settings(
        jwt_secret=TEST_JWT_SECRET,
        database_url=f"sqlite:///{tmp_path / 'm.db'}",
        content_dir=str(CONTENT_DIR),
        llm_provider="mock",
    )
    assert isinstance(create_provider(mock_settings), MockProvider)
    ds_settings = _deepseek_settings(tmp_path)
    assert isinstance(create_provider(ds_settings), DeepSeekProvider)


def test_api_integration_deepseek_success_no_secret_leak(tmp_path, caplog):
    captured: list[httpx.Request] = []
    client, headers = _make_api_client(tmp_path, _valid_handler(captured))
    caplog.set_level(logging.INFO, logger="littlesprout")

    response = client.post(
        "/api/activities/generate",
        headers=headers,
        json={
            "class_id": "cls_demo",
            "theme": "沉与浮",
            "materials": ["透明水盆", "清水", "大块塑料积木"],
        },
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert len(body["candidates"]) == 3
    assert all(c["safety_review"]["status"] == "passed" for c in body["candidates"])
    assert body["meta"]["provider"] == "deepseek"
    assert body["meta"]["model"] == "deepseek-test-model"
    assert DUMMY_KEY not in response.text
    assert "你是 LittleSprout 的教师助手" not in response.text
    logs = "\n".join(record.getMessage() for record in caplog.records)
    assert DUMMY_KEY not in logs
    assert "你是 LittleSprout 的教师助手" not in logs
    assert len(captured) == 1
    assert str(captured[0].url) == "https://api.deepseek.com/chat/completions"


def test_api_deepseek_timeout_and_unavailable_mapping(tmp_path):
    captured: list[httpx.Request] = []

    def timeout_handler(request: httpx.Request) -> httpx.Response:
        captured.append(request)
        raise httpx.ReadTimeout("timeout", request=request)

    client, headers = _make_api_client(tmp_path, timeout_handler)
    response = client.post(
        "/api/activities/generate",
        headers=headers,
        json={
            "class_id": "cls_demo",
            "theme": "沉与浮",
            "materials": ["透明水盆", "清水", "大块塑料积木"],
        },
    )
    assert response.status_code == 504
    assert response.json()["error"]["code"] == "LLM_TIMEOUT"
    assert len(captured) == 1

    def error_handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(500, json={"error": "down"})

    client2, headers2 = _make_api_client(tmp_path, error_handler)
    response2 = client2.post(
        "/api/activities/generate",
        headers=headers2,
        json={
            "class_id": "cls_demo",
            "theme": "沉与浮",
            "materials": ["透明水盆", "清水", "大块塑料积木"],
        },
    )
    assert response2.status_code == 503
    assert response2.json()["error"]["code"] == "LLM_UNAVAILABLE"


def test_api_repair_retry_with_deepseek_provider(tmp_path):
    seen_user_payloads: list[dict] = []

    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content.decode("utf-8"))
        user_payload = json.loads(body["messages"][1]["content"])
        seen_user_payloads.append(user_payload)
        if len(seen_user_payloads) == 1:
            content = "NOT VALID JSON"
        else:
            content = MockProvider().generate(user_payload).text
        return httpx.Response(
            200,
            json={
                "model": "deepseek-test-model",
                "choices": [{"message": {"content": content}}],
                "usage": {},
            },
        )

    client, headers = _make_api_client(tmp_path, handler)
    response = client.post(
        "/api/activities/generate",
        headers=headers,
        json={
            "class_id": "cls_demo",
            "theme": "沉与浮",
            "materials": ["透明水盆", "清水", "大块塑料积木"],
        },
    )
    assert response.status_code == 200, response.text
    assert response.json()["meta"]["repair_count"] == 1
    assert len(seen_user_payloads) == 2
    assert seen_user_payloads[0]["repair_errors"] == []
    assert seen_user_payloads[1]["repair_errors"]


def test_probe_summary_and_cli(tmp_path, monkeypatch):
    settings = _deepseek_settings(tmp_path)
    provider = DeepSeekProvider(
        settings,
        http_client=httpx.Client(transport=httpx.MockTransport(_valid_handler())),
    )
    summary = run_probe(settings, provider=provider)
    assert summary["status"] == "ok"
    assert summary["json_ok"] is True
    assert summary["provider"] == "deepseek"
    assert summary["model"] == "deepseek-test-model"
    assert summary["usage"]["total_tokens"] == 46
    assert isinstance(summary["latency_ms"], int)
    dumped = json.dumps(summary, ensure_ascii=False)
    assert DUMMY_KEY not in dumped
    assert "SYSTEM PROMPT SENTINEL" not in dumped
    assert "你是 LittleSprout" not in dumped

    mock_settings = load_settings(
        jwt_secret=TEST_JWT_SECRET,
        database_url=f"sqlite:///{tmp_path / 'mockprobe.db'}",
        content_dir=str(CONTENT_DIR),
        llm_provider="mock",
    )
    with pytest.raises(ConfigError):
        run_probe(mock_settings)

    # CLI without deepseek configuration exits non-zero with readable error.
    monkeypatch.setenv("LLM_PROVIDER", "mock")
    assert probe_main([]) == 2


def test_slow_evaluation_with_deepseek_provider(tmp_path):
    captured: list[httpx.Request] = []
    settings = _deepseek_settings(tmp_path)
    provider = DeepSeekProvider(
        settings,
        http_client=httpx.Client(
            transport=httpx.MockTransport(_valid_handler(captured))
        ),
    )
    report = run_slow_evaluation(
        output_dir=tmp_path / "reports",
        settings=settings,
        provider=provider,
    )
    assert report["status"] == "completed"
    assert report["provider"] == "deepseek"
    assert report["model"] == "deepseek-test-model"
    assert report["summary"]["total"] == 20
    assert report["summary"]["passed"] == 20
    assert len(captured) == 20
    text = (tmp_path / "reports" / sorted(
        p.name for p in (tmp_path / "reports").glob("slow-*.json")
    )[0]).read_text(encoding="utf-8")
    assert DUMMY_KEY not in text
    assert "你是 LittleSprout 的教师助手" not in text
