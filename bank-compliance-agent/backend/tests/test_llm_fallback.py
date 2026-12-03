from __future__ import annotations

import os
import unittest
from json import loads
from unittest.mock import patch

from pydantic import BaseModel

from backend.app.services.llm import AzureOpenAIJsonClient
from backend.app.services.telemetry import emit_structured_telemetry


class _ResponseModel(BaseModel):
    result: str


class _FailingCompletions:
    def create(self, **_: object) -> object:
        raise RuntimeError("429 Too Many Requests")


class _ForbiddenError(RuntimeError):
    def __init__(self) -> None:
        super().__init__("403 Forbidden")
        self.status_code = 403


class _ForbiddenCompletions:
    def create(self, **_: object) -> object:
        raise _ForbiddenError()


class _Usage:
    def __init__(self, *, prompt_tokens: int, completion_tokens: int, total_tokens: int) -> None:
        self.prompt_tokens = prompt_tokens
        self.completion_tokens = completion_tokens
        self.total_tokens = total_tokens


class _Message:
    def __init__(self, content: str) -> None:
        self.content = content


class _Choice:
    def __init__(self, content: str) -> None:
        self.message = _Message(content)


class _SuccessfulResponse:
    def __init__(self, content: str) -> None:
        self.id = "resp_123"
        self._request_id = "req_456"
        self.choices = [_Choice(content)]
        self.usage = _Usage(prompt_tokens=17, completion_tokens=9, total_tokens=26)


class _SuccessfulCompletions:
    def create(self, **_: object) -> object:
        return _SuccessfulResponse('{"result":"ok"}')


class _CapturingCompletions:
    def __init__(self) -> None:
        self.last_kwargs: dict[str, object] | None = None

    def create(self, **kwargs: object) -> object:
        self.last_kwargs = kwargs
        return _SuccessfulResponse('{"result":"ok"}')


class _SuccessfulChat:
    def __init__(self) -> None:
        self.completions = _SuccessfulCompletions()


class _CapturingChat:
    def __init__(self) -> None:
        self.completions = _CapturingCompletions()


class _SuccessfulClient:
    def __init__(self) -> None:
        self.chat = _SuccessfulChat()


class _CapturingClient:
    def __init__(self) -> None:
        self.chat = _CapturingChat()


class _FailingChat:
    def __init__(self) -> None:
        self.completions = _FailingCompletions()


class _ForbiddenChat:
    def __init__(self) -> None:
        self.completions = _ForbiddenCompletions()


class _FailingClient:
    def __init__(self) -> None:
        self.chat = _FailingChat()


class _ForbiddenClient:
    def __init__(self) -> None:
        self.chat = _ForbiddenChat()


class _ConfiguredClient:
    def __init__(self, **_: object) -> None:
        self.chat = _FailingChat()


class LlmFallbackTests(unittest.TestCase):
    def test_complete_json_returns_none_when_llm_call_raises(self) -> None:
        client = AzureOpenAIJsonClient()
        client._model_name = "gpt-test"
        client._provider = "openai"
        client._client = _FailingClient()

        with patch("backend.app.services.llm.logger") as logger_mock:
            response = client.complete_json(
                system_prompt="Return JSON.",
                user_payload={"case_id": "CASE-CBI-20482"},
                response_model=_ResponseModel,
                telemetry_context={
                    "agent_name": "RiskAssessmentAgent",
                    "prompt_version": "proposal-assessment-gpt-v1",
                    "case_id": "CASE-CBI-20482",
                    "operation": "risk_assessment_analysis",
                },
            )

        self.assertIsNone(response)
        logger_mock.warning.assert_called()
        self.assertIn("llm_json_completion_failed", logger_mock.warning.call_args.args[0])

    def test_complete_json_disables_client_after_auth_failure(self) -> None:
        client = AzureOpenAIJsonClient()
        client._model_name = "gpt-test"
        client._provider = "azure-openai"
        client._client = _ForbiddenClient()

        with patch("backend.app.services.llm.logger") as logger_mock:
            response = client.complete_json(
                system_prompt="Return JSON.",
                user_payload={"case_id": "CASE-CBI-20482"},
                response_model=_ResponseModel,
                telemetry_context={
                    "agent_name": "RecommendationAggregatorAgent",
                    "prompt_version": "proposal-assessment-gpt-v1",
                    "case_id": "CASE-CBI-20482",
                    "operation": "recommendation_aggregation",
                },
            )

        self.assertIsNone(response)
        self.assertFalse(client.configured)
        self.assertEqual(client._disabled_reason, "azure_openai_auth_failed:403")
        self.assertIn("disabled_reason=%s", logger_mock.warning.call_args.args[0])
        self.assertEqual(logger_mock.warning.call_args.args[8], 403)
        self.assertEqual(logger_mock.warning.call_args.args[9], "azure_openai_auth_failed:403")

    def test_complete_json_logs_latency_tokens_and_request_id_on_success(self) -> None:
        client = AzureOpenAIJsonClient()
        client._model_name = "gpt-test"
        client._provider = "openai"
        client._client = _SuccessfulClient()

        with patch("backend.app.services.llm.logger") as logger_mock:
            response = client.complete_json(
                system_prompt="Return JSON.",
                user_payload={"case_id": "CASE-CBI-20482"},
                response_model=_ResponseModel,
                telemetry_context={
                    "agent_name": "PolicyConflictAgent",
                    "prompt_version": "proposal-assessment-gpt-v1",
                    "case_id": "CASE-CBI-20482",
                    "operation": "policy_conflict_analysis",
                },
            )

        self.assertIsNotNone(response)
        self.assertEqual(response.result, "ok")
        logger_mock.info.assert_called_once()
        self.assertIn("llm_json_completion_success", logger_mock.info.call_args.args[0])
        self.assertGreaterEqual(logger_mock.info.call_args.args[7], 0)
        self.assertEqual(logger_mock.info.call_args.args[8], "req_456")
        self.assertEqual(logger_mock.info.call_args.args[9], "resp_123")
        self.assertEqual(logger_mock.info.call_args.args[10], 26)
        self.assertEqual(logger_mock.info.call_args.args[11], 17)
        self.assertEqual(logger_mock.info.call_args.args[12], 9)

    def test_complete_json_requests_strict_json_schema(self) -> None:
        client = AzureOpenAIJsonClient()
        client._model_name = "gpt-test"
        client._provider = "azure-openai"
        client._client = _CapturingClient()

        response = client.complete_json(
            system_prompt="Return JSON.",
            user_payload={"case_id": "CASE-CBI-20482"},
            response_model=_ResponseModel,
            telemetry_context={
                "agent_name": "RiskAssessmentAgent",
                "prompt_version": "proposal-assessment-gpt-v1",
                "case_id": "CASE-CBI-20482",
                "operation": "risk_assessment_analysis",
            },
        )

        self.assertIsNotNone(response)
        request_kwargs = client._client.chat.completions.last_kwargs
        self.assertIsNotNone(request_kwargs)
        response_format = request_kwargs["response_format"]
        self.assertEqual(response_format["type"], "json_schema")
        self.assertTrue(response_format["json_schema"]["strict"])
        self.assertEqual(response_format["json_schema"]["name"], "_ResponseModel")
        self.assertEqual(response_format["json_schema"]["schema"]["type"], "object")
        self.assertFalse(response_format["json_schema"]["schema"]["additionalProperties"])
        self.assertEqual(response_format["json_schema"]["schema"]["required"], ["result"])

    def test_client_configures_standard_openai_when_env_present(self) -> None:
        env = {
            "OPENAI_API_KEY": "test-key",
            "OPENAI_MODEL": "gpt-5.4",
            "OPENAI_BASE_URL": "https://api.openai.com/v1",
            "AZURE_OPENAI_ENDPOINT": "",
            "AZURE_OPENAI_CHAT_DEPLOYMENT": "",
            "AZURE_OPENAI_DEPLOYMENT": "",
            "AZURE_OPENAI_API_KEY": "",
            "AZURE_OPENAI_AUTH_MODE": "",
        }

        with patch.dict(os.environ, env, clear=False), patch("openai.OpenAI", _ConfiguredClient):
            client = AzureOpenAIJsonClient()

        self.assertTrue(client.configured)
        self.assertEqual(client.deployment_name, "gpt-5.4")
        self.assertEqual(client.provider_name, "openai")

    def test_timeout_defaults_to_45_seconds(self) -> None:
        with patch.dict(os.environ, {}, clear=False):
            os.environ.pop("AZURE_OPENAI_TIMEOUT_SECONDS", None)
            client = AzureOpenAIJsonClient()

        self.assertEqual(client._timeout_seconds, 45.0)

    def test_timeout_uses_environment_override(self) -> None:
        with patch.dict(os.environ, {"AZURE_OPENAI_TIMEOUT_SECONDS": "30"}, clear=False):
            client = AzureOpenAIJsonClient()

        self.assertEqual(client._timeout_seconds, 30.0)

    def test_emit_structured_telemetry_writes_flattened_json(self) -> None:
        with patch("backend.app.services.telemetry._logger") as logger_factory:
            logger_mock = logger_factory.return_value
            emit_structured_telemetry(
                "llm_completion",
                severity="INFO",
                payload={
                    "event_category": "llm",
                    "agent_name": "RiskAssessmentAgent",
                    "llm_status": "success",
                    "llm_latency_ms": 18.4,
                    "request_id": "req_123",
                    "total_tokens": 42,
                },
            )

        logger_mock.log.assert_called_once()
        level, message = logger_mock.log.call_args.args
        self.assertEqual(level, 20)
        envelope = loads(message)
        self.assertEqual(envelope["event_name"], "llm_completion")
        self.assertEqual(envelope["event_category"], "llm")
        self.assertEqual(envelope["agent_name"], "RiskAssessmentAgent")
        self.assertEqual(envelope["llm_status"], "success")
        self.assertEqual(envelope["llm_latency_ms"], 18.4)
        self.assertEqual(envelope["request_id"], "req_123")
        self.assertEqual(envelope["total_tokens"], 42)


if __name__ == "__main__":
    unittest.main()