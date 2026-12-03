from __future__ import annotations

import json
import logging
import os
import time
from typing import Any, TypeVar

from pydantic import BaseModel, ValidationError

from .telemetry import emit_structured_telemetry


ResponseModelT = TypeVar("ResponseModelT", bound=BaseModel)
logger = logging.getLogger(__name__)


def _close_object_schema(value: Any) -> Any:
    if isinstance(value, dict):
        schema_type = value.get("type")
        if schema_type == "object":
            value["additionalProperties"] = False
            properties = value.get("properties")
            if isinstance(properties, dict):
                value["required"] = list(properties.keys())
        for key, item in list(value.items()):
            value[key] = _close_object_schema(item)
        return value
    if isinstance(value, list):
        return [_close_object_schema(item) for item in value]
    return value


def _strict_json_schema(model: type[BaseModel]) -> dict[str, Any]:
    schema = _close_object_schema(model.model_json_schema())
    schema.pop("title", None)
    return {
        "type": "json_schema",
        "json_schema": {
            "name": model.__name__,
            "strict": True,
            "schema": schema,
        },
    }


def _usage_value(usage: Any, field: str) -> int | None:
    if usage is None:
        return None
    if isinstance(usage, dict):
        value = usage.get(field)
    else:
        value = getattr(usage, field, None)
    try:
        return int(value) if value is not None else None
    except (TypeError, ValueError):
        return None


def _request_id(response: Any) -> str | None:
    value = getattr(response, "_request_id", None)
    return str(value) if value is not None else None


def _response_id(response: Any) -> str | None:
    value = getattr(response, "id", None)
    return str(value) if value is not None else None


def _json_safe(value: Any) -> Any:
    if isinstance(value, BaseModel):
        return {key: _json_safe(item) for key, item in value.model_dump(mode="json").items()}
    if isinstance(value, dict):
        return {str(key): _json_safe(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_safe(item) for item in value]
    return value


def _emit_llm_telemetry(*, telemetry: dict[str, Any], status: str, latency_ms: float, request_id: str | None = None, response_id: str | None = None, prompt_tokens: int | None = None, completion_tokens: int | None = None, total_tokens: int | None = None) -> None:
    emit_structured_telemetry(
        "llm_completion",
        severity="INFO" if status == "success" else "WARNING",
        payload={
            "event_category": "llm",
            "agent_name": telemetry.get("agent_name"),
            "prompt_version": telemetry.get("prompt_version"),
            "case_id": telemetry.get("case_id"),
            "workflow_run_id": telemetry.get("workflow_run_id"),
            "assessment_id": telemetry.get("assessment_id"),
            "operation_name": telemetry.get("operation"),
            "llm_provider": telemetry.get("provider"),
            "llm_model_name": telemetry.get("model"),
            "llm_status": status,
            "llm_latency_ms": latency_ms,
            "request_id": request_id,
            "response_id": response_id,
            "prompt_tokens": prompt_tokens,
            "completion_tokens": completion_tokens,
            "total_tokens": total_tokens,
        },
    )


class AzureOpenAIJsonClient:
    def __init__(self) -> None:
        self._provider = "deterministic-fallback"
        self._model_name = None
        self._disabled_reason: str | None = None
        self._endpoint = os.getenv("AZURE_OPENAI_ENDPOINT")
        self._deployment = os.getenv("AZURE_OPENAI_CHAT_DEPLOYMENT") or os.getenv("AZURE_OPENAI_DEPLOYMENT")
        self._api_version = os.getenv("AZURE_OPENAI_API_VERSION", "2025-03-01-preview")
        self._auth_mode = (os.getenv("AZURE_OPENAI_AUTH_MODE") or "default").strip().lower()
        self._client_id = os.getenv("AZURE_CLIENT_ID") or os.getenv("BANK_COMPLIANCE_IDENTITY_CLIENT_ID")
        self._openai_api_key = os.getenv("OPENAI_API_KEY")
        self._openai_model = os.getenv("OPENAI_MODEL") or os.getenv("OPENAI_CHAT_MODEL")
        self._openai_base_url = os.getenv("OPENAI_BASE_URL")
        self._openai_organization = os.getenv("OPENAI_ORG_ID") or os.getenv("OPENAI_ORGANIZATION")
        self._openai_project = os.getenv("OPENAI_PROJECT")
        self._timeout_seconds = float(os.getenv("AZURE_OPENAI_TIMEOUT_SECONDS", "45"))
        self._max_retries = int(os.getenv("AZURE_OPENAI_MAX_RETRIES", "0"))
        self._client = None

        try:
            from openai import AzureOpenAI, OpenAI
        except ImportError:
            return

        if self._endpoint and self._deployment:
            client = self._build_default_credential_client(AzureOpenAI)
            if client is None and self._auth_mode != "default":
                client = self._build_api_key_client(AzureOpenAI)

            self._client = client
            if client is not None:
                self._provider = "azure-openai"
                self._model_name = self._deployment
                return

        if self._openai_api_key and self._openai_model:
            self._client = self._build_openai_client(OpenAI)
            self._provider = "openai"
            self._model_name = self._openai_model
            return

    @property
    def configured(self) -> bool:
        return self._client is not None and self._model_name is not None

    @property
    def deployment_name(self) -> str:
        return self._model_name or "deterministic-fallback"

    @property
    def provider_name(self) -> str:
        return self._provider

    def _build_default_credential_client(self, azure_openai_cls):
        try:
            from azure.identity import DefaultAzureCredential, get_bearer_token_provider
        except ImportError:
            return None

        credential = DefaultAzureCredential(managed_identity_client_id=self._client_id)
        token_provider = get_bearer_token_provider(credential, "https://cognitiveservices.azure.com/.default")
        return azure_openai_cls(
            api_version=self._api_version,
            azure_endpoint=self._endpoint,
            azure_ad_token_provider=token_provider,
            max_retries=self._max_retries,
            timeout=self._timeout_seconds,
        )

    def _build_api_key_client(self, azure_openai_cls):
        api_key = os.getenv("AZURE_OPENAI_API_KEY")
        if not api_key:
            return None

        return azure_openai_cls(
            api_key=api_key,
            api_version=self._api_version,
            azure_endpoint=self._endpoint,
            max_retries=self._max_retries,
            timeout=self._timeout_seconds,
        )

    def _build_openai_client(self, openai_cls):
        kwargs: dict[str, Any] = {
            "api_key": self._openai_api_key,
            "max_retries": self._max_retries,
            "timeout": self._timeout_seconds,
        }
        if self._openai_base_url:
            kwargs["base_url"] = self._openai_base_url
        if self._openai_organization:
            kwargs["organization"] = self._openai_organization
        if self._openai_project:
            kwargs["project"] = self._openai_project
        return openai_cls(**kwargs)

    def complete_json(
        self,
        *,
        system_prompt: str,
        user_payload: dict[str, Any],
        response_model: type[ResponseModelT],
        temperature: float = 0.2,
        telemetry_context: dict[str, Any] | None = None,
    ) -> ResponseModelT | None:
        if not self.configured:
            return None

        started_at = time.perf_counter()
        telemetry = dict(telemetry_context or {})
        telemetry.setdefault("provider", self._provider)
        telemetry.setdefault("model", self._model_name)
        telemetry.setdefault("operation", "json_completion")

        try:
            response = self._client.chat.completions.create(
                model=self._model_name,
                temperature=temperature,
                response_format=_strict_json_schema(response_model),
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": json.dumps(_json_safe(user_payload), ensure_ascii=False)},
                ],
            )
            elapsed_ms = round((time.perf_counter() - started_at) * 1000, 2)
            usage = getattr(response, "usage", None)
            prompt_tokens = _usage_value(usage, "prompt_tokens")
            completion_tokens = _usage_value(usage, "completion_tokens")
            total_tokens = _usage_value(usage, "total_tokens")
            request_id = _request_id(response)
            response_id = _response_id(response)
            content = response.choices[0].message.content if response.choices else None
            if not content:
                _emit_llm_telemetry(
                    telemetry=telemetry,
                    status="empty",
                    latency_ms=elapsed_ms,
                    request_id=request_id,
                    response_id=response_id,
                    prompt_tokens=prompt_tokens,
                    completion_tokens=completion_tokens,
                    total_tokens=total_tokens,
                )
                logger.warning(
                    "llm_json_completion_empty provider=%s model=%s agent=%s operation=%s prompt_version=%s case_id=%s latency_ms=%s request_id=%s response_id=%s total_tokens=%s prompt_tokens=%s completion_tokens=%s",
                    telemetry.get("provider"),
                    telemetry.get("model"),
                    telemetry.get("agent_name"),
                    telemetry.get("operation"),
                    telemetry.get("prompt_version"),
                    telemetry.get("case_id"),
                    elapsed_ms,
                    request_id,
                    response_id,
                    total_tokens,
                    prompt_tokens,
                    completion_tokens,
                    extra={"llm_telemetry": {**telemetry, "latency_ms": elapsed_ms, "request_id": request_id, "response_id": response_id, "prompt_tokens": prompt_tokens, "completion_tokens": completion_tokens, "total_tokens": total_tokens, "status": "empty"}},
                )
                return None

            parsed = response_model.model_validate(json.loads(content))
            _emit_llm_telemetry(
                telemetry=telemetry,
                status="success",
                latency_ms=elapsed_ms,
                request_id=request_id,
                response_id=response_id,
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
                total_tokens=total_tokens,
            )
            logger.info(
                "llm_json_completion_success provider=%s model=%s agent=%s operation=%s prompt_version=%s case_id=%s latency_ms=%s request_id=%s response_id=%s total_tokens=%s prompt_tokens=%s completion_tokens=%s",
                telemetry.get("provider"),
                telemetry.get("model"),
                telemetry.get("agent_name"),
                telemetry.get("operation"),
                telemetry.get("prompt_version"),
                telemetry.get("case_id"),
                elapsed_ms,
                request_id,
                response_id,
                total_tokens,
                prompt_tokens,
                completion_tokens,
                extra={"llm_telemetry": {**telemetry, "latency_ms": elapsed_ms, "request_id": request_id, "response_id": response_id, "prompt_tokens": prompt_tokens, "completion_tokens": completion_tokens, "total_tokens": total_tokens, "status": "success"}},
            )
            return parsed
        except (json.JSONDecodeError, ValidationError):
            elapsed_ms = round((time.perf_counter() - started_at) * 1000, 2)
            _emit_llm_telemetry(
                telemetry=telemetry,
                status="invalid_json",
                latency_ms=elapsed_ms,
            )
            logger.warning(
                "llm_json_completion_invalid provider=%s model=%s agent=%s operation=%s prompt_version=%s case_id=%s latency_ms=%s",
                telemetry.get("provider"),
                telemetry.get("model"),
                telemetry.get("agent_name"),
                telemetry.get("operation"),
                telemetry.get("prompt_version"),
                telemetry.get("case_id"),
                elapsed_ms,
                extra={"llm_telemetry": {**telemetry, "latency_ms": elapsed_ms, "status": "invalid_json"}},
                exc_info=True,
            )
            return None
        except Exception as exc:
            elapsed_ms = round((time.perf_counter() - started_at) * 1000, 2)
            status_code = getattr(exc, "status_code", None)
            if status_code in {401, 403}:
                self._disabled_reason = f"azure_openai_auth_failed:{status_code}"
                self._client = None
                self._model_name = None
            _emit_llm_telemetry(
                telemetry=telemetry,
                status="failed",
                latency_ms=elapsed_ms,
            )
            logger.warning(
                "llm_json_completion_failed provider=%s model=%s agent=%s operation=%s prompt_version=%s case_id=%s latency_ms=%s status_code=%s disabled_reason=%s",
                telemetry.get("provider"),
                telemetry.get("model"),
                telemetry.get("agent_name"),
                telemetry.get("operation"),
                telemetry.get("prompt_version"),
                telemetry.get("case_id"),
                elapsed_ms,
                status_code,
                self._disabled_reason,
                extra={"llm_telemetry": {**telemetry, "latency_ms": elapsed_ms, "status": "failed", "status_code": status_code, "disabled_reason": self._disabled_reason}},
                exc_info=True,
            )
            return None