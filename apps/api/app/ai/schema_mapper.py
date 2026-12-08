"""
AI Schema Mapper (PydanticAI agent).

Contract:
  * The model sees only header names and up to 25 sample rows.
  * It returns a typed ProposedMapping: canonical field -> exact header string (or null).
  * Its output is validated by app.ingest.mapping.validate_ai_mapping before any use.
  * The model never performs money math, date conversion, or totals. Those stay in deterministic code.

Providers:
  * Primary: settings.llm_model, e.g. "deepseek:deepseek-flash".
  * Backup:  settings.llm_fallback_model, e.g. "openai:gpt-6-luna". Used only if the primary call fails.
  * A model is used only when its provider key is set. With no keys, nothing is called and the mapper stays offline.
"""
from __future__ import annotations

import json

from pydantic import BaseModel, Field
from pydantic_ai import Agent
from pydantic_ai.models.deepseek import DeepSeekChatModel
from pydantic_ai.models.openai import OpenAIChatModel
from pydantic_ai.providers.deepseek import DeepSeekProvider
from pydantic_ai.providers.openai import OpenAIProvider
from pydantic_ai.settings import ModelSettings

from app.core.config import settings

SYSTEM_PROMPT = (
    "You map column headers of carrier and third-party-logistics invoice exports to canonical fields. "
    "Copy header names EXACTLY as given in the provided list; never invent, rename, or combine headers. "
    "Set a field to null when no header plausibly holds it. Never compute, convert, or total any amount."
)


class MapperUnavailable(RuntimeError):
    """Every configured model failed. The pipeline holds the file for review."""


class ProposedMapping(BaseModel):
    """Canonical field -> source header. Required fields must be non-null."""

    invoice_number: str = Field(description="Header holding the invoice identifier")
    invoice_date: str | None = Field(default=None, description="Header holding the invoice or ship date")
    tracking_number: str = Field(description="Header holding the shipment tracking number")
    charge_code: str = Field(description="Header holding the charge type or fee code")
    charge_description: str | None = Field(default=None, description="Header holding the charge description")
    billed_weight_lb: str | None = Field(default=None, description="Header holding billed weight")
    scanned_dims_in: str | None = Field(default=None, description="Header holding scanned dimensions")
    amount: str = Field(description="Header holding the billed amount in dollars")


def build_agent(model) -> Agent:
    return Agent(model, output_type=ProposedMapping, system_prompt=SYSTEM_PROMPT)


def _prompt(headers: list[str], sample_rows: list[dict]) -> str:
    return (
        "Headers (exact strings):\n"
        + json.dumps(headers, ensure_ascii=False)
        + "\n\nSample rows (first 25):\n"
        + json.dumps(sample_rows[:25], ensure_ascii=False, default=str)
    )


def _key_for(provider: str) -> str:
    return {"deepseek": settings.deepseek_api_key, "openai": settings.openai_api_key}.get(provider, "")


def has_key(spec: str) -> bool:
    provider, _, name = spec.partition(":")
    return bool(name) and bool(_key_for(provider))


def configured_models() -> list[str]:
    """Primary first, then backup. Only specs whose provider key is set."""
    return [spec for spec in (settings.llm_model, settings.llm_fallback_model) if spec and has_key(spec)]


def build_model(spec: str):
    provider, _, name = spec.partition(":")
    if provider == "deepseek":
        return DeepSeekChatModel(
            name,
            provider=DeepSeekProvider(api_key=settings.deepseek_api_key, base_url=settings.deepseek_base_url),
        )
    if provider == "openai":
        return OpenAIChatModel(
            name,
            provider=OpenAIProvider(
                api_key=settings.openai_api_key,
                base_url=settings.openai_base_url or None,
            ),
        )
    raise ValueError(f"unsupported model provider '{provider}'. Use deepseek or openai.")


def propose_mapping_with_llm(headers: list[str], sample_rows: list[dict], model=None) -> dict | None:
    """Returns the raw proposal dict (not yet trusted), or None when no model is configured.

    Raises MapperUnavailable when every configured model fails. Tests pass `model` directly.
    """
    if model is not None:
        result = build_agent(model).run_sync(_prompt(headers, sample_rows))
        return result.output.model_dump(exclude_none=True)

    specs = configured_models()
    if not specs:
        return None

    failures: list[str] = []
    for spec in specs:
        try:
            agent_model = build_model(spec)
            result = build_agent(agent_model).run_sync(
                _prompt(headers, sample_rows),
                model_settings=ModelSettings(timeout=settings.llm_timeout_seconds),
            )
            return result.output.model_dump(exclude_none=True)
        except Exception as exc:  # noqa: BLE001 - recorded, then the backup is tried
            failures.append(f"{spec}: {type(exc).__name__}")
    raise MapperUnavailable("; ".join(failures))
