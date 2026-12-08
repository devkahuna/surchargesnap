"""Step 03 schemas: WMS / OMS ground truth and the classifier output."""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel

Source = Literal["shopify", "shipstation", "csv_drop"]
OmsStatus = Literal["fulfilled", "cancelled", "voided", "unknown"]
RdiClass = Literal["commercial", "residential", "unknown"]


class DimsIn(BaseModel):
    length_in: float
    width_in: float
    height_in: float


class TruthRecord(BaseModel):
    """One order-level ground-truth row. Fields the source does not provide stay None."""

    source: Source
    oms_order_id: str
    oms_status: OmsStatus
    tracking_number: str | None = None
    sku_code: str | None = None
    carton_code: str | None = None
    dims_in: DimsIn | None = None
    ntep_weight_lb: float | None = None
    shipped_address: str
    # None = not yet verified against USPS CASS/DPV.
    cass_dpv_deliverable: bool | None = None
    rdi_classification: RdiClass = "unknown"


class Classification(BaseModel):
    source: Source
    oms_order_id: str
    tracking_number: str | None
    deliverable: bool | None
    rdi_classification: RdiClass
    cancelled: bool
    flags: list[str]


class CsvDropReport(BaseModel):
    accepted: int
    rejected: int
    errors: list[str]


class ConnectionStatus(BaseModel):
    provider: Literal["shopify", "shipstation"]
    mode: Literal["live", "mock"]
    connected: bool
    auth: Literal["oauth", "api_key"]


class SyncReport(BaseModel):
    provider: Literal["shopify", "shipstation"]
    mode: Literal["live", "mock"]
    fetched: int
    upserted: int
