from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "SurchargeSnap Forensic API"
    app_version: str = "0.1.0"
    app_env: str = "development"
    api_v1_prefix: str = "/api/v1"
    autopilot_confidence_floor: float = 0.90
    review_confidence_floor: float = 0.65
    # PydanticAI model string, e.g. "openai:gpt-4o-mini", "anthropic:claude-sonnet-4-5", "google-gla:gemini-2.5-flash".
    # Empty = schema mapper stays offline and unknown layouts are held for review.
    llm_model: str = ""
    # Backup model, used only when the primary call fails. Same "provider:model" format.
    llm_fallback_model: str = ""
    llm_timeout_seconds: float = 45.0
    # Provider keys. A model is used only when its provider key is set, so blank keys keep the mapper offline.
    deepseek_api_key: str = ""
    deepseek_base_url: str = "https://api.deepseek.com"
    openai_api_key: str = ""
    openai_base_url: str = ""  # empty = the OpenAI default endpoint
    # Step 03 connectors. Empty credentials = mock mode (fixture records, mock OAuth endpoints).
    truth_redirect_base: str = "http://127.0.0.1:8000/api/v1"
    shopify_shop_domain: str = ""
    shopify_client_id: str = ""
    shopify_client_secret: str = ""
    shipstation_api_key: str = ""
    shipstation_api_secret: str = ""
    # Step 08 hardening. Tenant keys: "key1:tenant-a,key2:tenant-b". Empty = dev tenant only (refused in production).
    tenant_api_keys: str = ""
    kms_master_key_arn: str = ""
    # Metered verified-credit fee in basis points. 0 = not set, so nothing is metered. The rate is a commercial decision.
    verified_credit_fee_bps: int = 0
    stripe_secret_key: str = ""

    # Read the repo-root .env first, then apps/api/.env if present. Works from any working directory.
    model_config = SettingsConfigDict(
        env_file=(Path(__file__).resolve().parents[4] / ".env", ".env"),
        extra="ignore",
    )


settings = Settings()
