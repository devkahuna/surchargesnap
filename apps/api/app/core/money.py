"""
Exact-cent financial primitives and 2026 UPS / FedEx / Regional dimensional math.
HARD ARCHITECTURAL INVARIANT: Never perform currency math with IEEE-754 floats.
"""
from dataclasses import dataclass
from decimal import Decimal, ROUND_CEILING, ROUND_HALF_UP


def dollars_to_cents(amount: str | Decimal | int) -> int:
    d = Decimal(str(amount)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return int(d * 100)


def cents_to_dollars_str(cents: int) -> str:
    sign = "-" if cents < 0 else ""
    abs_d = (Decimal(abs(cents)) / Decimal(100)).quantize(Decimal("0.01"))
    return f"{sign}${abs_d:,.2f}"


def ceil_whole_inch(measurement: str | float | Decimal) -> int:
    """
    Post-August 18, 2025 UPS & FedEx Fractional-Inch Rule:
    Any fraction of an inch (e.g., 10.01") rounds UP to the next whole inch (11").
    """
    d = Decimal(str(measurement))
    if d <= 0:
        raise ValueError("Package dimension must be strictly positive.")
    return int(d.to_integral_value(rounding=ROUND_CEILING))


@dataclass(frozen=True)
class DimEvaluation2026:
    rounded_dims_in: tuple[int, int, int]  # Sorted (longest, middle, shortest)
    cubic_inches: int
    length_plus_girth_in: int
    raw_dim_weight_lb: int
    billable_weight_lb: int
    triggers_ahs_dimension: bool
    triggers_lps_oversize: bool
    ahs_reason: str | None
    estimated_surcharge_cents: int


# 2026 Published Zone-5 Reference Accessorial Benchmarks (in integer cents)
AHS_DIM_2026_ZONE5_CENTS = 3850     # $38.50 Additional Handling - Dimension (Zone 5-6)
LPS_OVERSIZE_2026_ZONE5_CENTS = 32000  # $320.00 Large Package / Oversize (Zone 5-6)


def evaluate_2026_package_dims(
    length_in: float | Decimal,
    width_in: float | Decimal,
    height_in: float | Decimal,
    actual_weight_lb: float | Decimal,
    dim_divisor: int = 139,
    carrier: str = "UPS",
) -> DimEvaluation2026:
    """
    Deterministic 2026 UPS & FedEx dimensional and cubic-volume evaluator:
    1. Rounds each axis UP to the next whole inch prior to volume math.
    2. Checks Jan 2026 Cubic Cliffs:
       - Additional Handling - Dimension: >10,368 cu in OR L >48" OR W >30" OR L+Girth >105" (40 lb min weight)
       - Large Package / Oversize: >17,280 cu in OR L >96" OR L+Girth >130" (UPS) / >165" (FedEx) (90 lb min weight)
    """
    sides = sorted(
        [ceil_whole_inch(length_in), ceil_whole_inch(width_in), ceil_whole_inch(height_in)],
        reverse=True,
    )
    longest, middle, shortest = sides[0], sides[1], sides[2]
    cubic_in = longest * middle * shortest
    l_plus_girth = longest + 2 * (middle + shortest)

    raw_dim_lb = int((Decimal(cubic_in) / Decimal(dim_divisor)).to_integral_value(rounding=ROUND_CEILING))
    ceil_actual_lb = int(Decimal(str(actual_weight_lb)).to_integral_value(rounding=ROUND_CEILING))

    lps_girth_limit = 130 if carrier.upper() == "UPS" else 165
    triggers_lps = (
        cubic_in > 17_280
        or longest > 96
        or l_plus_girth > lps_girth_limit
        or ceil_actual_lb > 110
    )

    ahs_reasons: list[str] = []
    if cubic_in > 10_368:
        ahs_reasons.append(f"Cubic volume {cubic_in:,} cu in > 10,368 cu in 2026 threshold")
    if longest > 48:
        ahs_reasons.append(f"Longest side {longest}\" > 48\" threshold")
    if middle > 30:
        ahs_reasons.append(f"Second-longest side {middle}\" > 30\" threshold")
    if l_plus_girth > 105:
        ahs_reasons.append(f"Length+Girth {l_plus_girth}\" > 105\" threshold")

    triggers_ahs = (len(ahs_reasons) > 0) and not triggers_lps

    billable_lb = max(ceil_actual_lb, raw_dim_lb)
    surcharge_cents = 0
    reason_str: str | None = None

    if triggers_lps:
        billable_lb = max(billable_lb, 90)
        surcharge_cents = LPS_OVERSIZE_2026_ZONE5_CENTS
        reason_str = f"Large Package / Oversize ({cubic_in:,} cu in; 90 lb min billable weight)"
    elif triggers_ahs:
        billable_lb = max(billable_lb, 40)
        surcharge_cents = AHS_DIM_2026_ZONE5_CENTS
        reason_str = "; ".join(ahs_reasons)

    return DimEvaluation2026(
        rounded_dims_in=(longest, middle, shortest),
        cubic_inches=cubic_in,
        length_plus_girth_in=l_plus_girth,
        raw_dim_weight_lb=raw_dim_lb,
        billable_weight_lb=billable_lb,
        triggers_ahs_dimension=triggers_ahs,
        triggers_lps_oversize=triggers_lps,
        ahs_reason=reason_str,
        estimated_surcharge_cents=surcharge_cents,
    )


def calc_ups_audit_fee_cents(corrected_pkg_count: int, total_corrections_cents: int, total_week_pkgs: int) -> int:
    """
    2026 UPS Shipping Charge Correction Audit Fee:
    Applies when average weekly correction exceeds $1.00/package across the invoice.
    Fee = greater of $1.65 per corrected package OR 12% of total corrections.
    """
    if total_week_pkgs <= 0 or corrected_pkg_count <= 0:
        return 0
    avg_cents = Decimal(total_corrections_cents) / Decimal(total_week_pkgs)
    if avg_cents <= Decimal(100):
        return 0
    per_pkg_fee = corrected_pkg_count * 165
    pct_fee = int((Decimal(total_corrections_cents) * Decimal("0.12")).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
    return max(per_pkg_fee, pct_fee)


def parse_money_to_cents(raw: str) -> int:
    """
    Exact parse of carrier money strings: "$1,234.50", "14.80", "(12.00)", "-3.10".
    Empty strings are rejected instead of being treated as zero.
    """
    text = str(raw).strip().replace("$", "").replace(",", "")
    if not text:
        raise ValueError("empty amount")
    negative = False
    if text.startswith("(") and text.endswith(")"):
        negative = True
        text = text[1:-1]
    try:
        value = Decimal(text)
    except Exception as exc:  # noqa: BLE001
        raise ValueError(f"invalid amount {raw!r}") from exc
    if value != value.quantize(Decimal("0.01")):
        raise ValueError(f"amount {raw!r} has more than two decimal places")
    cents = int(value * 100)
    return -cents if negative else cents
