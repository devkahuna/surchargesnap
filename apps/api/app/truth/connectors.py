"""Shopify (OAuth 2.0) and ShipStation (API key) connectors.

Each connector runs in one of two modes:
- live: credentials are configured in the environment; calls go to the real provider APIs.
- mock: credentials are absent; the OAuth handshake goes through this app's own mock endpoints
  and sync returns fixed fixture records. Mock mode is the default in development and CI.

Tokens are kept in process memory only. Production needs an encrypted store (see Step 08 KMS vault).
"""
from __future__ import annotations

from urllib.parse import urlencode

import httpx

from app.core.config import settings
from app.truth.schemas import DimsIn, TruthRecord

MOCK_CODE = "mock-code"
MOCK_TOKEN = "mock-shopify-token"
SHOPIFY_API_VERSION = "2024-10"
SHOPIFY_SCOPES = "read_orders"
HTTP_TIMEOUT = 20.0


def _join(parts: list) -> str:
    return ", ".join(str(p) for p in parts if p)


def mock_shopify_records() -> list[TruthRecord]:
    return [
        TruthRecord(
            source="shopify",
            oms_order_id="#HC-48291",
            oms_status="fulfilled",
            sku_code="DUTCH-OVEN-5.5QT",
            shipped_address="1420 Industrial Pkwy Ste B, Columbus, OH 43204",
            cass_dpv_deliverable=True,
            rdi_classification="commercial",
        ),
        TruthRecord(
            source="shopify",
            oms_order_id="#HC-48302",
            oms_status="cancelled",
            sku_code="SKILLET-12IN",
            shipped_address="88 Ghost Rd, Springfield, IL 62704",
            cass_dpv_deliverable=False,
            rdi_classification="residential",
        ),
    ]


def mock_shipstation_records() -> list[TruthRecord]:
    return [
        TruthRecord(
            source="shipstation",
            oms_order_id="#HC-48291",
            oms_status="fulfilled",
            carton_code="CARTON-B4-RSC",
            dims_in=DimsIn(length_in=18.0, width_in=14.0, height_in=10.0),
            ntep_weight_lb=14.4,
            shipped_address="1420 Industrial Pkwy Ste B, Columbus, OH 43204",
        ),
        TruthRecord(
            source="shipstation",
            oms_order_id="#HC-48310",
            oms_status="fulfilled",
            carton_code="CARTON-C4-RSC",
            dims_in=DimsIn(length_in=16.0, width_in=12.0, height_in=9.0),
            ntep_weight_lb=9.2,
            shipped_address="77 Cedar Ave, Dayton, OH 45402",
        ),
    ]


class ShopifyConnector:
    provider = "shopify"
    auth = "oauth"

    @property
    def mode(self) -> str:
        live = bool(settings.shopify_shop_domain and settings.shopify_client_id and settings.shopify_client_secret)
        return "live" if live else "mock"

    @property
    def redirect_uri(self) -> str:
        return f"{settings.truth_redirect_base}/truth/oauth/shopify/callback"

    def authorize_url(self, state: str) -> str:
        if self.mode == "mock":
            return f"{settings.truth_redirect_base}/truth/mock/shopify/authorize?{urlencode({'state': state})}"
        query = urlencode(
            {
                "client_id": settings.shopify_client_id,
                "scope": SHOPIFY_SCOPES,
                "redirect_uri": self.redirect_uri,
                "state": state,
            }
        )
        return f"https://{settings.shopify_shop_domain}/admin/oauth/authorize?{query}"

    def exchange_code(self, code: str) -> str:
        if self.mode == "mock":
            if code != MOCK_CODE:
                raise ValueError("invalid mock authorization code")
            return MOCK_TOKEN
        resp = httpx.post(
            f"https://{settings.shopify_shop_domain}/admin/oauth/access_token",
            json={
                "client_id": settings.shopify_client_id,
                "client_secret": settings.shopify_client_secret,
                "code": code,
            },
            timeout=HTTP_TIMEOUT,
        )
        resp.raise_for_status()
        return resp.json()["access_token"]

    def fetch_records(self, token: str) -> list[TruthRecord]:
        if self.mode == "mock":
            return mock_shopify_records()
        resp = httpx.get(
            f"https://{settings.shopify_shop_domain}/admin/api/{SHOPIFY_API_VERSION}/orders.json",
            params={"status": "any", "limit": 250},
            headers={"X-Shopify-Access-Token": token},
            timeout=HTTP_TIMEOUT,
        )
        resp.raise_for_status()
        records: list[TruthRecord] = []
        for order in resp.json().get("orders", []):
            addr = order.get("shipping_address") or {}
            if order.get("cancelled_at"):
                status = "cancelled"
            elif order.get("fulfillment_status") == "fulfilled":
                status = "fulfilled"
            else:
                status = "unknown"
            records.append(
                TruthRecord(
                    source="shopify",
                    oms_order_id=str(order.get("name")),
                    oms_status=status,  # type: ignore[arg-type]
                    shipped_address=_join(
                        [addr.get("address1"), addr.get("address2"), addr.get("city"), addr.get("province_code"), addr.get("zip")]
                    )
                    or "unknown",
                )
            )
        return records


class ShipStationConnector:
    provider = "shipstation"
    auth = "api_key"

    @property
    def mode(self) -> str:
        live = bool(settings.shipstation_api_key and settings.shipstation_api_secret)
        return "live" if live else "mock"

    def fetch_records(self) -> list[TruthRecord]:
        if self.mode == "mock":
            return mock_shipstation_records()
        resp = httpx.get(
            "https://ssapi.shipstation.com/orders",
            params={"pageSize": 500},
            auth=(settings.shipstation_api_key, settings.shipstation_api_secret),
            timeout=HTTP_TIMEOUT,
        )
        resp.raise_for_status()
        records: list[TruthRecord] = []
        for order in resp.json().get("orders", []):
            st = order.get("orderStatus")
            status = "cancelled" if st == "cancelled" else "fulfilled" if st == "shipped" else "unknown"
            ship = order.get("shipTo") or {}
            dims = order.get("dimensions") or {}
            dims_in = None
            if dims.get("units") == "inches" and all(dims.get(k) for k in ("length", "width", "height")):
                dims_in = DimsIn(length_in=float(dims["length"]), width_in=float(dims["width"]), height_in=float(dims["height"]))
            weight = order.get("weight") or {}
            ntep = float(weight["value"]) if weight.get("units") == "pounds" and weight.get("value") is not None else None
            records.append(
                TruthRecord(
                    source="shipstation",
                    oms_order_id=str(order.get("orderNumber")),
                    oms_status=status,  # type: ignore[arg-type]
                    dims_in=dims_in,
                    ntep_weight_lb=ntep,
                    shipped_address=_join([ship.get("street1"), ship.get("street2"), ship.get("city"), ship.get("state"), ship.get("postalCode")])
                    or "unknown",
                )
            )
        return records


shopify = ShopifyConnector()
shipstation = ShipStationConnector()
