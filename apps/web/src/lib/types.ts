export type RuleCode =
  | "AUD-01"
  | "AUD-02"
  | "AUD-03"
  | "AUD-04"
  | "AUD-05"
  | "AUD-07"
  | "AUD-08"
  | "AUD-09"
  | "AUD-10";

export type RoutingAction = "auto_dispute" | "review_queue" | "packaging_lab" | "credited";

export interface DimensionsIn {
  length_in: number;
  width_in: number;
  height_in: number;
}

export interface WMSGroundTruth {
  oms_order_id: string;
  oms_status: "fulfilled" | "cancelled" | "voided";
  sku_code: string;
  sku_title: string;
  carton_code: string;
  dims_in: DimensionsIn;
  ntep_weight_lb: number;
  shipped_address: string;
  cass_dpv_deliverable: boolean;
  rdi_classification: "commercial" | "residential";
  prior_90d_matching_scans: number;
  prior_90d_total_scans: number;
}

export interface CarrierBilledRecord {
  invoice_number: string;
  invoice_date: string;
  vendor: "UPS" | "FedEx" | "OnTrac" | "ShipBob 3PL";
  service_level: string;
  zone: number;
  scanned_dims_in: DimensionsIn | null;
  billed_weight_lb: number;
  expected_cents: number;
  billed_cents: number;
  surcharge_code: string;
  surcharge_label: string;
  days_until_dispute_cutoff: number;
  hub_location: string;
}

export interface AuditDiscrepancy {
  id: string;
  tracking_number: string;
  rule_id: RuleCode;
  rule_name: string;
  pillar: "Parcel Audit" | "3PL Reconcile" | "Contract Vault" | "Prevention Lab";
  variance_cents: number;
  confidence_score: number;
  routing: RoutingAction;
  wms_truth: WMSGroundTruth;
  carrier_record: CarrierBilledRecord;
  diagnosis_summary: string;
  tariff_citation: string;
  drafted_dispute_narrative: string;
  prevention_recommendation: string | null;
}

export interface LedgerSummary {
  tenant_name: string;
  audit_period_label: string;
  invoices_stitched: number;
  charge_lines_verified: number;
  header_invariant_exact: boolean;
  total_spend_audited_cents: number;
  recoverable_pipeline_cents: number;
  auto_dispute_ready_count: number;
  auto_dispute_ready_cents: number;
  expiring_within_7d_count: number;
  expiring_within_7d_cents: number;
  preventable_monthly_bleed_cents: number;
  settled_credits_mtd_cents: number;
}

export interface CubicSimulationResponse {
  nominal_rounded_dims: [number, number, number];
  nominal_cubic_in: number;
  nominal_billable_lb: number;
  nominal_triggers_surcharge: boolean;
  bulged_rounded_dims: [number, number, number];
  bulged_cubic_in: number;
  bulged_billable_lb: number;
  bulged_triggers_ahs: boolean;
  bulged_triggers_lps: boolean;
  bulged_reason: string | null;
  per_box_penalty_cents: number;
  projected_monthly_bleed_cents: number;
  projected_annual_bleed_cents: number;
  prescriptive_fix: string;
}
