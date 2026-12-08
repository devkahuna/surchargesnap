"""Step 03 routes: connector OAuth/connect, sync, CSV drop, classification."""
from __future__ import annotations

import secrets

from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.responses import RedirectResponse

from app.truth import store
from app.truth.classifier import classify
from app.truth.connectors import MOCK_CODE, shipstation, shopify
from app.truth.csv_drop import MissingColumnsError, parse_csv_drop
from app.truth.schemas import Classification, ConnectionStatus, CsvDropReport, SyncReport, TruthRecord

router = APIRouter(prefix="/truth", tags=["Ground truth"])

# In-memory connection state. Cleared on restart; tokens are never written to disk.
_TOKENS: dict[str, str] = {}
_PENDING_STATES: set[str] = set()
_CONNECTED: dict[str, bool] = {}


@router.get("/connections", response_model=list[ConnectionStatus])
def connections() -> list[ConnectionStatus]:
    return [
        ConnectionStatus(provider="shopify", mode=shopify.mode, connected=shopify.provider in _TOKENS, auth="oauth"),
        ConnectionStatus(
            provider="shipstation", mode=shipstation.mode, connected=_CONNECTED.get("shipstation", False), auth="api_key"
        ),
    ]


@router.get("/oauth/shopify/start")
def shopify_start() -> dict:
    state = secrets.token_urlsafe(16)
    _PENDING_STATES.add(state)
    return {"authorize_url": shopify.authorize_url(state), "mode": shopify.mode}


@router.get("/mock/shopify/authorize", include_in_schema=False)
def mock_shopify_authorize(state: str) -> RedirectResponse:
    # Stands in for Shopify's consent screen in mock mode.
    return RedirectResponse(f"{shopify.redirect_uri}?code={MOCK_CODE}&state={state}", status_code=302)


@router.get("/oauth/shopify/callback")
def shopify_callback(code: str, state: str) -> dict:
    if state not in _PENDING_STATES:
        raise HTTPException(status_code=400, detail="unknown or reused OAuth state")
    _PENDING_STATES.discard(state)
    try:
        _TOKENS[shopify.provider] = shopify.exchange_code(code)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"connected": True, "mode": shopify.mode}


@router.post("/connect/shipstation")
def connect_shipstation() -> dict:
    # ShipStation authenticates with an API key pair, so there is no OAuth redirect.
    _CONNECTED["shipstation"] = True
    return {"connected": True, "mode": shipstation.mode}


@router.post("/sync/{provider}", response_model=SyncReport)
def sync(provider: str) -> SyncReport:
    if provider == "shopify":
        if shopify.provider not in _TOKENS:
            raise HTTPException(status_code=409, detail="Shopify is not connected")
        records = shopify.fetch_records(_TOKENS[shopify.provider])
        mode = shopify.mode
    elif provider == "shipstation":
        if not _CONNECTED.get("shipstation"):
            raise HTTPException(status_code=409, detail="ShipStation is not connected")
        records = shipstation.fetch_records()
        mode = shipstation.mode
    else:
        raise HTTPException(status_code=404, detail="unknown provider")
    upserted = store.upsert(records)
    return SyncReport(provider=provider, mode=mode, fetched=len(records), upserted=upserted)  # type: ignore[arg-type]


@router.post("/csv", response_model=CsvDropReport)
async def csv_drop(file: UploadFile = File(...)) -> CsvDropReport:
    raw = await file.read()
    try:
        records, errors = parse_csv_drop(raw)
    except MissingColumnsError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except UnicodeDecodeError as exc:
        raise HTTPException(status_code=400, detail="file must be UTF-8 CSV") from exc
    store.upsert(records)
    return CsvDropReport(accepted=len(records), rejected=len(errors), errors=errors)


@router.get("/records", response_model=list[TruthRecord])
def records() -> list[TruthRecord]:
    return store.read_records()


@router.get("/classifications", response_model=list[Classification])
def classifications() -> list[Classification]:
    return [classify(r) for r in store.read_records()]
