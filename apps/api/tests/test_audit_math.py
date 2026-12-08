"""
Unit & API tests verifying 2026 fractional-inch rounding, cubic volume cliffs,
exact-cent currency arithmetic, and FastAPI OpenAPI endpoints.
"""
from fastapi.testclient import TestClient
from app.core.money import (
    calc_ups_audit_fee_cents,
    ceil_whole_inch,
    cents_to_dollars_str,
    dollars_to_cents,
    evaluate_2026_package_dims,
)
from app.main import app

client = TestClient(app)


def test_fractional_inch_ceiling_rule():
    assert ceil_whole_inch("10.00") == 10
    assert ceil_whole_inch("10.01") == 11
    assert ceil_whole_inch(18.2) == 19
    assert ceil_whole_inch("19.5") == 20


def test_2026_cubic_cliff_additional_handling():
    # 24 x 22 x 19.5 -> 24 x 22 x 20 = 10,560 cu in (>10,368 cu in 2026 AHS trigger!)
    res = evaluate_2026_package_dims(24.0, 22.0, 19.5, actual_weight_lb=34.0, dim_divisor=139, carrier="UPS")
    assert res.rounded_dims_in == (24, 22, 20)
    assert res.cubic_inches == 10_560
    assert res.triggers_ahs_dimension is True
    assert res.triggers_lps_oversize is False
    # 10,560 / 139 = 75.97 -> 76 lb (> 40 lb min weight)
    assert res.billable_weight_lb == 76


def test_2026_large_package_cubic_cliff():
    # 28 x 26 x 24 = 17,472 cu in (>17,280 cu in 2026 LPS trigger; 90 lb min billable weight)
    res = evaluate_2026_package_dims(28.0, 26.0, 24.0, actual_weight_lb=18.0, dim_divisor=139, carrier="FedEx")
    assert res.cubic_inches == 17_472
    assert res.triggers_lps_oversize is True
    assert res.billable_weight_lb == 126  # 17472/139 = 126 lb (>= 90 lb floor)


def test_ups_audit_penalty_fee_exact_cents():
    # 200 weekly pkgs, 15 corrected pkgs totaling $320.00 ($1.60/pkg avg > $1.00 threshold)
    # Greater of 15 * $1.65 ($24.75 = 2475c) vs 12% of 32000c (3840c) -> 3840c
    assert calc_ups_audit_fee_cents(corrected_pkg_count=15, total_corrections_cents=32_000, total_week_pkgs=200) == 3840
    # Once invalid surcharges are disputed down to $150.00 ($0.75/pkg avg <= $1.00), penalty drops to $0!
    assert calc_ups_audit_fee_cents(corrected_pkg_count=5, total_corrections_cents=15_000, total_week_pkgs=200) == 0


def test_exact_cent_conversion():
    assert dollars_to_cents("25.50") == 2550
    assert cents_to_dollars_str(482050) == "$4,820.50"


def test_fastapi_endpoints():
    r_health = client.get("/api/v1/health")
    assert r_health.status_code == 200
    assert r_health.json()["zero_float_currency"] is True

    r_sum = client.get("/api/v1/audit/summary")
    assert r_sum.status_code == 200
    assert r_sum.json()["header_invariant_exact"] is True

    r_sim = client.post(
        "/api/v1/tools/simulate-cubic-cliff",
        json={
            "length_in": 28.0,
            "width_in": 20.0,
            "height_in": 18.0,
            "actual_weight_lb": 30.0,
            "monthly_volume": 100,
            "dim_divisor": 139,
            "carrier": "UPS",
            "cardboard_bulge_in": 0.2,
        },
    )
    assert r_sim.status_code == 200
    sim_data = r_sim.json()
    assert sim_data["nominal_triggers_surcharge"] is False  # 28*20*18 = 10,080 <= 10,368 & L+G=104 <= 105
    assert sim_data["bulged_triggers_ahs"] is True           # 29*21*19 = 11,571 > 10,368
