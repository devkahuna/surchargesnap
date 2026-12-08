"""Contract vault, per tenant. PDFs are encrypted at rest. Compiled terms are not applied to any audit until a person confirms them."""
from __future__ import annotations

import hashlib
import json

from app.ai.interfaces import CompiledContractRules
from app.contracts.compiler import compile_contract
from app.core import crypto
from app.core.tenancy import tenant_dir

VAULT_DIR_NAME = "contract_vault"


def _dir(tenant: str):
    d = tenant_dir(tenant) / VAULT_DIR_NAME
    d.mkdir(parents=True, exist_ok=True)
    return d


def _record_path(tenant: str, contract_id: str):
    return _dir(tenant) / f"{contract_id}.json"


def _pdf_path(tenant: str, contract_id: str):
    return _dir(tenant) / f"{contract_id}.pdf.enc"


def _read(path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def save_contract(tenant: str, pdf_bytes: bytes, filename: str) -> dict:
    """Store a contract. The ID is a hash of the bytes, so re-uploading the same PDF keeps its confirmation."""
    contract_id = hashlib.sha256(pdf_bytes).hexdigest()[:12]
    _pdf_path(tenant, contract_id).write_bytes(crypto.encrypt(pdf_bytes))
    existing = get_contract(tenant, contract_id)
    record = {
        "id": contract_id,
        "filename": filename,
        "confirmed": bool(existing and existing.get("confirmed")),
        "rules": compile_contract(pdf_bytes).model_dump(),
    }
    _record_path(tenant, contract_id).write_text(json.dumps(record, indent=2), encoding="utf-8")
    return record


def confirm_contract(tenant: str, contract_id: str) -> dict | None:
    """Mark a contract's compiled terms as checked by a person. Refuses contracts that did not compile."""
    record = get_contract(tenant, contract_id)
    if record is None:
        return None
    if record["rules"]["status"] != "compiled":
        raise ValueError("contract terms did not compile cleanly; review the PDF before confirming")
    record["confirmed"] = True
    _record_path(tenant, contract_id).write_text(json.dumps(record, indent=2), encoding="utf-8")
    return record


def list_contracts(tenant: str) -> list[dict]:
    return [_read(p) for p in sorted(_dir(tenant).glob("*.json"))]


def get_contract(tenant: str, contract_id: str) -> dict | None:
    path = _record_path(tenant, contract_id)
    return _read(path) if path.exists() else None


def pdf_bytes(tenant: str, contract_id: str) -> bytes | None:
    path = _pdf_path(tenant, contract_id)
    return crypto.decrypt(path.read_bytes()) if path.exists() else None


def confirmed_rules_for_3pl(tenant: str) -> tuple[str, CompiledContractRules] | None:
    """First confirmed contract that carries a 3PL pick-pack or receiving rate. Returns (contract_id, rules)."""
    for record in list_contracts(tenant):
        rules = CompiledContractRules(**record["rules"])
        if record.get("confirmed") and (rules.pick_pack_cents is not None or rules.receiving_pallet_cents is not None):
            return record["id"], rules
    return None
