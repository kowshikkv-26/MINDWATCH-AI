"""Assistant orchestration and provider implementations.

The API layer delegates all assistant work to :class:`AssistantService`. The
service preserves the existing safety/context/conversation flow; providers only
turn a bounded prompt into assistant text.
"""

from __future__ import annotations

import json
import logging
import re
from datetime import datetime, timezone
from time import perf_counter
from typing import Any

from sqlalchemy.orm import Session

from config import settings
from models.models import Conversation, ConversationMessage, User
from services.assistant_prompt import (
    MAX_HISTORY_MESSAGES,
    MINDWATCH_SYSTEM_PROMPT,
    build_assistant_messages,
)
from services.context_service import ContextService
from services.safety_service import SafetyService


logger = logging.getLogger(__name__)


class ProviderResponse(str):
    """Normalized provider text with internal metadata.

    It subclasses ``str`` so existing direct provider consumers that expect the
    original string interface continue to work, while ``content``, ``provider``,
    ``model``, and ``fallback_reason`` provide the normalized internal result.
    The public API still returns only the assistant text.
    """

    def __new__(
        cls,
        content: str = "",
        provider: str = "unknown",
        model: str = "unknown",
        fallback_reason: str | None = None,
    ) -> "ProviderResponse":
        text = str(content or "").strip()
        instance = str.__new__(cls, text)
        instance.content = text
        instance.provider = provider
        instance.model = model
        instance.fallback_reason = fallback_reason
        return instance

    def __getitem__(self, key):
        if key == "content":
            return self.content
        if key == "provider":
            return self.provider
        if key == "model":
            return self.model
        if key == "fallback_reason":
            return self.fallback_reason
        return str.__getitem__(self, key)

    def get(self, key, default=None):
        try:
            return self[key]
        except (KeyError, IndexError, TypeError):
            return default


class AIProvider:
    """Provider interface used by :class:`AssistantService`."""

    provider_name = "base"
    model = "unknown"

    def generate_response(
        self,
        user_message: str,
        context: dict,
        history: list,
    ) -> str | ProviderResponse:
        raise NotImplementedError


class FallbackProvider(AIProvider):
    """Deterministic local provider used when the external LLM is unavailable."""

    provider_name = "fallback"
    model = "local-fallback"

    def generate_response(self, user_message: str, context: dict, history: list) -> str:
        message = user_message.lower()
        period = context.get("period", "7d")
        if "mood" in message or "sentiment" in message:
            return (
                f"Based on your last {period}, your average sentiment score was "
                f"{context.get('average_sentiment', 0)}. Your dominant emotion was "
                f"{context.get('dominant_emotion', 'unknown')}."
            )
        if "topic" in message:
            topics = ", ".join(context.get("top_topics", []))
            return f"Your most common topics recently have been: {topics if topics else 'none detected'}."
        if "stress" in message:
            return f"Your stress-related language level has been {context.get('stress_level', 'unknown')}."
        return (
            "I am currently in fallback mode using the local assistant. I can still "
            "provide summaries of your mood, topics, or stress if you ask "
            "about them directly."
        )


class DummyLLMProvider(AIProvider):
    """Explicit opt-in test provider retained for backwards compatibility."""

    provider_name = "dummy"
    model = "simulated"

    def generate_response(self, user_message: str, context: dict, history: list) -> str:
        return (
            "[Simulated LLM] Reflecting on your message. Your recent dominant "
            f"emotion is {context.get('dominant_emotion', 'unknown')}."
        )


class ProviderConfigurationError(RuntimeError):
    """Internal error raised when the external provider cannot be configured."""


class OpenAICompatibleProvider(AIProvider):
    """Base OpenAI-compatible provider with token redaction and fallback handling."""

    provider_name = "openai_compatible"
    token_setting = "HF_TOKEN"
    model_setting = "HF_MODEL"
    base_url_setting = "HF_BASE_URL"
    timeout_setting = "HF_TIMEOUT"
    default_base_url = "https://router.huggingface.co/v1"
    default_model = "openai/gpt-oss-120b"
    default_timeout = 30.0

    def __init__(self, fallback: AIProvider | None = None, client_factory=None):
        self.fallback = fallback or FallbackProvider()
        self.model = getattr(settings, self.model_setting, self.default_model)
        self._client_factory = client_factory
        self._cached_client = None
        self._cached_client_key = None

    def _get_token(self) -> str:
        return (getattr(settings, self.token_setting, None) or "").strip()

    def _get_base_url(self) -> str:
        raw_url = getattr(settings, self.base_url_setting, self.default_base_url) or self.default_base_url
        return str(raw_url).rstrip("/")

    def _get_timeout(self) -> float:
        return float(getattr(settings, self.timeout_setting, self.default_timeout))

    @property
    def is_configured(self) -> bool:
        return bool(self._get_token())

    def _create_client(self):
        if self._client_factory is not None:
            return self._client_factory()

        token = self._get_token()
        if not token:
            raise ProviderConfigurationError("missing_token")

        base_url = self._get_base_url()
        timeout = self._get_timeout()
        cache_key = (token, base_url, timeout)
        if self._cached_client is not None and self._cached_client_key == cache_key:
            return self._cached_client

        try:
            from openai import OpenAI
        except ImportError as exc:
            raise ProviderConfigurationError("client_dependency_unavailable") from exc

        client = OpenAI(
            api_key=token,
            base_url=base_url,
            timeout=timeout,
            max_retries=0,
        )
        self._cached_client = client
        self._cached_client_key = cache_key
        return client

    @staticmethod
    def _response_text(response: Any) -> str:
        choices = response.get("choices") if isinstance(response, dict) else getattr(response, "choices", None)
        if not choices:
            return ""
        first = choices[0]
        message = first.get("message") if isinstance(first, dict) else getattr(first, "message", None)
        if isinstance(message, dict):
            content = message.get("content")
        else:
            content = getattr(message, "content", None) if message is not None else None
        if isinstance(content, list):
            parts: list[str] = []
            for item in content:
                if isinstance(item, dict):
                    value = item.get("text", "")
                else:
                    value = getattr(item, "text", "")
                if value:
                    parts.append(str(value))
            content = "".join(parts)
        return str(content or "").strip()

    @staticmethod
    def _clean_content(content: str, token: str = "") -> str:
        """Reject prompt echoes, strip internal reasoning tags, and redact tokens."""
        cleaned = str(content or "").strip()
        if not cleaned:
            return ""
        # Strip thinking reasoning chains emitted by models like Qwen or DeepSeek
        cleaned = re.sub(r"<think>.*?</think>", "", cleaned, flags=re.DOTALL).strip()
        if not cleaned:
            return ""
        if MINDWATCH_SYSTEM_PROMPT in cleaned or "MINDWATCH_CONTEXT (aggregated" in cleaned:
            return ""
        if token:
            cleaned = cleaned.replace(token, "[redacted]")
        return cleaned.strip()

    @staticmethod
    def _error_category(error: Exception) -> str:
        status_code = getattr(error, "status_code", None)
        try:
            status_number = int(status_code) if status_code is not None else None
        except (TypeError, ValueError):
            status_number = None
        name = type(error).__name__.lower()
        if "timeout" in name or isinstance(error, TimeoutError):
            return "timeout"
        if status_number == 429 or "ratelimit" in name:
            return "rate_limit"
        if status_number in {401, 403} or "authentication" in name or "permission" in name:
            return "authentication"
        if status_number is not None and status_number >= 500:
            return "provider_unavailable"
        if isinstance(error, ProviderConfigurationError):
            return str(error)
        if "connection" in name or "network" in name or isinstance(error, (ConnectionError, OSError)):
            return "network_failure"
        return "api_error"

    def _fallback_response(
        self,
        reason: str,
        user_message: str,
        context: dict,
        history: list,
    ) -> ProviderResponse:
        fallback_started = perf_counter()
        try:
            raw_response = self.fallback.generate_response(user_message, context, history)
        except Exception:
            logger.error("assistant_local_fallback_failed")
            raw_response = "The assistant is temporarily unavailable. Your journal and analytics are still safe."
        logger.info(
            "assistant_local_fallback_completed provider=%s latency_ms=%.1f",
            getattr(self.fallback, "provider_name", "fallback"),
            (perf_counter() - fallback_started) * 1000,
        )
        if isinstance(raw_response, ProviderResponse):
            return raw_response
        if isinstance(raw_response, dict):
            return ProviderResponse(
                content=str(raw_response.get("content", "")),
                provider=str(raw_response.get("provider", getattr(self.fallback, "provider_name", "fallback"))),
                model=str(raw_response.get("model", getattr(self.fallback, "model", "local-fallback"))),
                fallback_reason=reason,
            )
        return ProviderResponse(
            content=str(raw_response),
            provider=getattr(self.fallback, "provider_name", "fallback"),
            model=getattr(self.fallback, "model", "local-fallback"),
            fallback_reason=reason,
        )

    def generate_response(
        self,
        user_message: str,
        context: dict,
        history: list,
    ) -> ProviderResponse:
        started = perf_counter()
        if not self.is_configured:
            logger.warning(
                "assistant_provider_fallback_activated provider=%s "
                "category=missing_token latency_ms=%.1f",
                self.provider_name,
                (perf_counter() - started) * 1000,
            )
            return self._fallback_response("missing_token", user_message, context, history)

        logger.info(
            "assistant_provider_request_started provider=%s model=%s",
            self.provider_name,
            self.model,
        )
        try:
            client = self._create_client()
            messages = build_assistant_messages(user_message, context, history)
            response = client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=0.4,
                max_tokens=500,
                stream=False,
            )
            content = self._clean_content(self._response_text(response), self._get_token())
            if not content:
                logger.warning(
                    "assistant_provider_fallback_activated provider=%s "
                    "category=empty_response latency_ms=%.1f",
                    self.provider_name,
                    (perf_counter() - started) * 1000,
                )
                return self._fallback_response("empty_response", user_message, context, history)

            logger.info(
                "assistant_provider_request_completed provider=%s model=%s latency_ms=%.1f",
                self.provider_name,
                self.model,
                (perf_counter() - started) * 1000,
            )
            return ProviderResponse(content=content, provider=self.provider_name, model=self.model)
        except Exception as error:
            category = self._error_category(error)
            logger.warning(
                "assistant_provider_fallback_activated provider=%s "
                "category=%s latency_ms=%.1f",
                self.provider_name,
                category,
                (perf_counter() - started) * 1000,
            )
            return self._fallback_response(category, user_message, context, history)


class HuggingFaceProvider(OpenAICompatibleProvider):
    """OpenAI-compatible client for Hugging Face Inference Providers."""

    provider_name = "huggingface"
    token_setting = "HF_TOKEN"
    model_setting = "HF_MODEL"
    base_url_setting = "HF_BASE_URL"
    timeout_setting = "HF_TIMEOUT"
    default_base_url = "https://router.huggingface.co/v1"
    default_model = "openai/gpt-oss-120b"
    default_timeout = 30.0


class GroqProvider(OpenAICompatibleProvider):
    """OpenAI-compatible client for Groq API inference."""

    provider_name = "groq"
    token_setting = "GROQ_API_KEY"
    model_setting = "GROQ_MODEL"
    base_url_setting = "GROQ_BASE_URL"
    timeout_setting = "GROQ_TIMEOUT"
    default_base_url = "https://api.groq.com/openai/v1"
    default_model = "openai/gpt-oss-120b"
    default_timeout = 30.0


class OllamaProvider(AIProvider):
    """Local OpenAI-compatible client for Ollama."""

    provider_name = "ollama"

    def __init__(self, fallback: AIProvider | None = None, client_factory=None):
        self.fallback = fallback or FallbackProvider()
        self.model = getattr(settings, "OLLAMA_MODEL", "qwen3:8b")
        self._client_factory = client_factory

    @property
    def is_configured(self) -> bool:
        return True

    def _create_client(self):
        if self._client_factory is not None:
            return self._client_factory()

        try:
            from openai import OpenAI
        except ImportError as exc:
            raise ProviderConfigurationError("client_dependency_unavailable") from exc

        return OpenAI(
            api_key="ollama",
            base_url=getattr(settings, "OLLAMA_BASE_URL", "http://localhost:11434/v1").rstrip("/"),
            timeout=getattr(settings, "OLLAMA_TIMEOUT", 60.0),
            max_retries=0,
        )

    def generate_response(
        self,
        user_message: str,
        context: dict,
        history: list,
    ) -> ProviderResponse:
        started = perf_counter()
        logger.info(
            "assistant_provider_request_started provider=ollama model=%s",
            self.model,
        )
        try:
            client = self._create_client()
            messages = build_assistant_messages(user_message, context, history)
            response = client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=0.6,
                max_tokens=600,
                stream=False,
            )
            content = HuggingFaceProvider._clean_content(HuggingFaceProvider._response_text(response))
            if not content:
                logger.warning(
                    "assistant_provider_fallback_activated provider=ollama category=empty_response latency_ms=%.1f",
                    (perf_counter() - started) * 1000,
                )
                raw = self.fallback.generate_response(user_message, context, history)
                return raw if isinstance(raw, ProviderResponse) else ProviderResponse(
                    content=str(raw), provider="fallback", model="local-fallback", fallback_reason="empty_response"
                )

            logger.info(
                "assistant_provider_request_completed provider=ollama model=%s latency_ms=%.1f",
                self.model,
                (perf_counter() - started) * 1000,
            )
            return ProviderResponse(content=content, provider=self.provider_name, model=self.model)
        except Exception as error:
            logger.warning(
                "assistant_provider_fallback_activated provider=ollama error=%s latency_ms=%.1f",
                error,
                (perf_counter() - started) * 1000,
            )
            raw = self.fallback.generate_response(user_message, context, history)
            if isinstance(raw, ProviderResponse):
                return raw
            return ProviderResponse(
                content=str(raw),
                provider=getattr(self.fallback, "provider_name", "fallback"),
                model=getattr(self.fallback, "model", "local-fallback"),
                fallback_reason="ollama_unavailable",
            )


class AssistantService:
    """Coordinates safety, context, providers, and conversation persistence."""

    def __init__(self, provider: AIProvider | None = None, fallback_provider: AIProvider | None = None):
        self.fallback_provider = fallback_provider or FallbackProvider()
        if provider is not None:
            self.provider = provider
        else:
            provider_name = (settings.AI_PROVIDER or "ollama").strip().lower()
            if provider_name in {"ollama", "local_ollama"}:
                self.provider = OllamaProvider(fallback=self.fallback_provider)
            elif provider_name == "groq":
                self.provider = GroqProvider(fallback=self.fallback_provider)
            elif provider_name in {"huggingface", "hf", "openai_compatible"}:
                # Try Hugging Face first; if credit or provider error, seamlessly fall back to local Ollama before static fallback
                hf_fallback = OllamaProvider(fallback=self.fallback_provider)
                self.provider = HuggingFaceProvider(fallback=hf_fallback)
            elif provider_name == "dummy":
                self.provider = DummyLLMProvider()
            else:
                self.provider = self.fallback_provider

        logger.info(
            "assistant_provider_selected provider=%s model=%s configured=%s",
            getattr(self.provider, "provider_name", "unknown"),
            getattr(self.provider, "model", "unknown"),
            bool(getattr(self.provider, "is_configured", False)),
        )

    @staticmethod
    def _normalize_provider_result(raw_result: str | dict | ProviderResponse) -> ProviderResponse:
        if isinstance(raw_result, ProviderResponse):
            return raw_result
        if isinstance(raw_result, dict):
            return ProviderResponse(
                content=str(raw_result.get("content", "")).strip(),
                provider=str(raw_result.get("provider", "unknown")),
                model=str(raw_result.get("model", "unknown")),
                fallback_reason=raw_result.get("fallback_reason"),
            )
        return ProviderResponse(
            content=str(raw_result or "").strip(),
            provider="unknown",
            model="unknown",
        )

    @staticmethod
    def _controlled_safety_response(safety_level: str) -> str:
        if safety_level == "URGENT":
            return (
                "I'm really sorry you're going through something this difficult. "
                "If you may be in immediate danger or think you might act on these thoughts, "
                "please contact local emergency services or go to the nearest emergency department now. "
                "Consider contacting someone you trust and staying with them."
            )
        return (
            "It sounds like things have been feeling particularly difficult recently. "
            "If this is becoming hard to manage, talking with someone you trust or a "
            "qualified mental-health professional may help."
        )

    def generate_reflection(self, prompt: str, context: dict) -> str:
        """Generate a report reflection through the same safety/provider seam."""
        started = perf_counter()
        safety_level = SafetyService.classify_message(str(prompt or ""))
        if safety_level in {"URGENT", "CONCERNING"}:
            logger.info(
                "assistant_request_completed provider=safety_override model=safety-rule latency_ms=%.1f",
                (perf_counter() - started) * 1000,
            )
            return self._controlled_safety_response(safety_level)

        result = self._generate_with_fallback(str(prompt or ""), context, [])
        logger.info(
            "assistant_request_completed provider=%s model=%s latency_ms=%.1f",
            result.provider,
            result.model,
            (perf_counter() - started) * 1000,
        )
        return result.content

    def _generate_with_fallback(
        self,
        user_message: str,
        context: dict,
        history: list,
    ) -> ProviderResponse:
        started = perf_counter()
        try:
            result = self._normalize_provider_result(
                self.provider.generate_response(user_message, context, history)
            )
            if not result.content:
                raise RuntimeError("empty_provider_response")
            if not result.provider or result.provider == "unknown":
                result = ProviderResponse(
                    content=result.content,
                    provider=getattr(self.provider, "provider_name", "unknown"),
                    model=getattr(self.provider, "model", "unknown"),
                    fallback_reason=result.fallback_reason,
                )
            return result
        except Exception:
            fallback_started = perf_counter()
            logger.warning(
                "assistant_provider_fallback_activated provider=service "
                "category=provider_exception latency_ms=%.1f",
                (perf_counter() - started) * 1000,
            )
            try:
                fallback_result = self._normalize_provider_result(
                    self.fallback_provider.generate_response(user_message, context, history)
                )
            except Exception:
                logger.error("assistant_local_fallback_failed")
                fallback_result = ProviderResponse(
                    content="The assistant is temporarily unavailable. Your journal and analytics are still safe.",
                    provider="fallback",
                    model="local-fallback",
                    fallback_reason="provider_exception",
                )
            if not fallback_result.content:
                fallback_result = ProviderResponse(
                    content="The assistant is temporarily unavailable. Your journal and analytics are still safe.",
                    provider="fallback",
                    model="local-fallback",
                    fallback_reason="provider_exception",
                )
            elif fallback_result.provider == "unknown":
                fallback_result = ProviderResponse(
                    content=fallback_result.content,
                    provider=getattr(self.fallback_provider, "provider_name", "fallback"),
                    model=getattr(self.fallback_provider, "model", "local-fallback"),
                    fallback_reason="provider_exception",
                )
            logger.info(
                "assistant_local_fallback_completed provider=%s latency_ms=%.1f",
                fallback_result.provider,
                (perf_counter() - fallback_started) * 1000,
            )
            return fallback_result

    def process_message(
        self,
        db: Session,
        user: User,
        conversation_id: int | None,
        user_message: str,
    ) -> dict:
        """Run safety, context, provider, and persistence steps in order."""
        request_started = perf_counter()
        user_message = str(user_message or "").strip()
        # Safety always runs before context construction or any external call.
        safety_level = SafetyService.classify_message(user_message)
        provider_name = "safety_override"
        provider_model = "safety-rule"

        convo = None
        if conversation_id:
            convo = db.query(Conversation).filter(
                Conversation.id == conversation_id,
                Conversation.user_id == user.id,
            ).first()
            if not convo:
                raise ValueError("Conversation not found")

        context_data: dict[str, Any] = {}
        history: list[dict[str, str]] = []
        if safety_level in {"URGENT", "CONCERNING"}:
            assistant_text = self._controlled_safety_response(safety_level)
        else:
            context_data = ContextService.build_analytics_context(db, user)
            if convo is not None:
                history_records = (
                    db.query(ConversationMessage)
                    .filter(ConversationMessage.conversation_id == convo.id)
                    .order_by(ConversationMessage.created_at.desc(), ConversationMessage.id.desc())
                    .limit(MAX_HISTORY_MESSAGES)
                    .all()
                )
                history = [
                    {"role": record.role, "content": record.content}
                    for record in reversed(history_records)
                ]
            provider_result = self._generate_with_fallback(user_message, context_data, history)
            assistant_text = provider_result.content
            provider_name = provider_result.provider
            provider_model = provider_result.model

        # Perform all database writes atomically in a single commit after LLM generation completes.
        if convo is None:
            title = user_message[:30] + "..." if len(user_message) > 30 else user_message
            convo = Conversation(user_id=user.id, title=title)
            db.add(convo)

        user_message_record = ConversationMessage(
            conversation=convo,
            role="user",
            content=user_message,
        )
        db.add(user_message_record)

        if user.settings and getattr(user.settings, 'include_ai_in_analytics', False):
            db.flush()
            try:
                from services.analysis_service import AnalysisService
                AnalysisService.analyze_and_create_record(
                    text=user_message,
                    db=db,
                    source_type="assistant_chat",
                    source_id=user_message_record.id,
                    user_id=user.id,
                    skip_db_flush=True,
                )
            except Exception:
                logger.exception("NLP analysis failed for assistant user message")

        assistant_message = ConversationMessage(
            conversation=convo,
            role="assistant",
            content=assistant_text,
            context_json=json.dumps(context_data, default=str),
        )
        db.add(assistant_message)
        convo.updated_at = datetime.now(timezone.utc).replace(tzinfo=None)

        for attempt in range(3):
            try:
                db.commit()
                break
            except Exception as commit_err:
                if "locked" in str(commit_err).lower() and attempt < 2:
                    import time
                    time.sleep(0.2)
                    continue
                db.rollback()
                raise commit_err

        logger.info(
            "assistant_request_completed provider=%s model=%s latency_ms=%.1f",
            provider_name,
            provider_model,
            (perf_counter() - request_started) * 1000,
        )

        return {
            "conversation_id": convo.id,
            "message": assistant_text,
            "context_used": context_data,
        }
