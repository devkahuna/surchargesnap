from typing import Literal
from pydantic import BaseModel, Field


RuleCode = Literal[
    "AUD-01",  # Bogus DIM Weight Adjustment
    "AUD-02",  # 2026 Cubic Cliff AHS / LPS Mis-Scan
    "AUD-03",  # Invalid Address Correction ($25.25 / $25.50)
    "AUD-04",  # Commercial Billed as Residential
    "AUD-05",  # Duplicate / Manifested-Not-Shipped Label
    "AUD-07",  # Contract Divisor / Incentive Rate Violation
    "AUD-08",  # 3PL Phantom / Cancelled Shopify Order
    "AUD-09",  # 3PL Pick & Pack vs Pre-Pack Overcharge
    "AUD-10",  # Cascading UPS Correction Audit Penalty
]

RoutingAction = Literal["auto_dispute", "review_queue", "packaging_lab", "credited"]


class DimensionsIn(BaseModel):
    length_in: float
    width_in: float
    height_in: float


class WMSGroundTruth(BaseModel):
    oms_order_id: str
    oms_status: Literal["fulfilled", "cancelled", "voided"]
    sku_code: str
    sku_title: str
    carton_code: str
    dims_in: DimensionsIn
    ntep_weight_lb: float
    shipped_address: str
    cass_dpv_deliverable: bool
    rdi_classification: Literal["commercial", "residential"]
    prior_90d_matching_scans: int
    prior_90d_total_scans: int


class CarrierBilledRecord(BaseModel):
    invoice_number: str
    invoice_date: str
    vendor: Literal["UPS", "FedEx", "OnTrac", "ShipBob 3PL"]
    service_level: str
    zone: int
    scanned_dims_in: DimensionsIn | None = None
    billed_weight_lb: int
    expected_cents: int
    billed_cents: int
    surcharge_code: str
    surcharge_label: str
    days_until_dispute_cutoff: int
    hub_location: str


class AuditDiscrepancy(BaseModel):
    id: str
    tracking_number: str
    rule_id: RuleCode
    rule_name: str
    pillar: Literal["Parcel Audit", "3PL Reconcile", "Contract Vault", "Prevention Lab"]
    variance_cents: int = Field(description="Exactrecoverable/preventable amount in integer cents")
    confidence_score: float = Field(ge=0.0, le=1.0)
    routing: RoutingAction
    wms_truth: WMSGroundTruth
    carrier_record: CarrierBilledRecord
    diagnosis_summary: str
    tariff_citation: str
    drafted_dispute_narrative: str
    prevention_recommendation: str | None = None


class LedgerSummary(BaseModel):
    tenant_name: str
    audit_period_label: str
    invoices_stitched: int
    charge_lines_verified: int
    header_invariant_exact: bool
    total_spend_audited_cents: int
    recoverable_pipeline_cents: int
    auto_dispute_ready_count: int
    auto_dispute_ready_cents: int
    expiring_within_7d_count: int
    expiring_within_7d_cents: int
    preventable_monthly_bleed_cents: int
    settled_credits_mtd_cents: int


class CubicSimulationRequest(BaseModel):
    length_in: float = Field(gt=0, le=120)
    width_in: float = Field(gt=0, le=120)
    height_in: float = Field(gt=0, le=120)
    actual_weight_lb: float = Field(gt=0, le=150)
    monthly_volume: int = Field(ge=1, le=200000, default=450)
    dim_divisor: int = Field(default=139, ge=110, le=250)
    carrier: Literal["UPS", "FedEx"] = "UPS"
    cardboard_bulge_in: float = Field(default=0.2, ge=0.0, le=2.0)


class CubicSimulationResponse(BaseModel):
    nominal_rounded_dims: tuple[int, int, int]
    nominal_cubic_in: int
    nominal_billable_lb: int
    nominal_triggers_surcharge: bool
    bulged_rounded_dims: tuple[int, int, int]
    bulged_cubic_in: int
    bulged_billable_lb: int
    bulged_triggers_ahs: bool
    bulged_triggers_lps: bool
    bulged_reason: str | None
    per_box_penalty_cents: int
    projected_monthly_bleed_cents: int
    projected_annual_bleed_cents: int
    prescriptive_fix: str
