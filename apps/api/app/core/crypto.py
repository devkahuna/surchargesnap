"""Encryption at rest behind a key-provider interface.

Local provider: Fernet with a key from LOCAL_DATA_KEY. In development, a key is generated once and kept in the
user's config directory with mode 600. Production refuses to start without LOCAL_DATA_KEY.
KMS: the interface is here, but no KMS client is wired in this sandbox. Setting KMS_MASTER_KEY_ARN fails closed.
"""
from __future__ import annotations

import os
from pathlib import Path

from cryptography.fernet import Fernet, InvalidToken

from app.core.config import settings

DEV_KEY_PATH = Path.home() / ".config" / "surchargesnap" / "dev_data.key"


class KeyProviderNotConfigured(RuntimeError):
    pass


class CryptoError(ValueError):
    pass


def _local_key() -> bytes:
    env = os.environ.get("LOCAL_DATA_KEY", "").strip()
    if env:
        try:
            Fernet(env.encode())
        except (ValueError, TypeError) as exc:
            raise KeyProviderNotConfigured("LOCAL_DATA_KEY is not a valid Fernet key") from exc
        return env.encode()
    if settings.kms_master_key_arn:
        raise KeyProviderNotConfigured("KMS key provider is not implemented in this environment")
    if settings.app_env == "production":
        raise KeyProviderNotConfigured("LOCAL_DATA_KEY must be set in production")
    if not DEV_KEY_PATH.exists():
        DEV_KEY_PATH.parent.mkdir(parents=True, exist_ok=True)
        DEV_KEY_PATH.write_bytes(Fernet.generate_key())
        os.chmod(DEV_KEY_PATH, 0o600)
    return DEV_KEY_PATH.read_bytes().strip()


def encrypt(plaintext: bytes) -> bytes:
    return Fernet(_local_key()).encrypt(plaintext)


def decrypt(token: bytes) -> bytes:
    try:
        return Fernet(_local_key()).decrypt(token)
    except InvalidToken as exc:
        raise CryptoError("ciphertext does not decrypt with the current key") from exc
