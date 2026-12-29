import json, math
from pathlib import Path
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
MARKET = DATA / "market.json"
errors, warnings, checks = [], [], []

def check(name, condition, detail=""):
    checks.append({"name": name, "passed": bool(condition), "detail": detail})
    if not condition:
        errors.append(name + (": " + detail if detail else ""))

def reject_constant(value):
    raise ValueError("Invalid JSON numeric constant: " + value)

if not MARKET.exists():
    check("market_json_exists", False, "data/market.json missing")
    market = {}
else:
    try:
        market = json.loads(MARKET.read_text(), parse_constant=reject_constant)
        check("market_json_parse", isinstance(market, dict))
    except Exception as e:
        market = {}
        check("market_json_parse", False, str(e)[:200])

check("market_root_object", isinstance(market, dict))
check("generated_at_present", bool(market.get("generated_at")))
check("timeframes_object", isinstance(market.get("timeframes"), dict))
confluence = market.get("ai_confluence", market.get("confluence"))
check("confluence_object", isinstance(confluence, dict))
if isinstance(confluence, dict):
    check("confluence_results_object", isinstance(confluence.get("results"), dict))

for key in (
    "market_intelligence",
    "ai_confluence",
    "signal_quality",
    "adaptive_intelligence",
    "capital_intelligence",
    "portfolio_guard",
    "signal_freshness_guard"
):
    present = isinstance(market.get(key), dict)
    check(key + "_available", present)
    if not present:
        warnings.append(key + " is missing or unavailable")

capital = market.get("capital_intelligence", {})
limits = capital.get("risk_limits", {}) if isinstance(capital, dict) else {}
allocations = capital.get("allocations", []) if isinstance(capital, dict) else []

if isinstance(limits, dict) and limits.get("enforced"):
    values = []
    for item in allocations if isinstance(allocations, list) else []:
        if isinstance(item, dict):
            value = item.get(limits.get("allocation_field"), 0)
            if isinstance(value, (int, float)) and math.isfinite(value):
                values.append(float(value))
    total = sum(values)
    per_asset_ok = all(x <= 20.0001 for x in values)
    total_ok = total <= 80.0001
    check("allocation_per_asset_limit", per_asset_ok, f"maximum={max(values, default=0):.2f}%")
    check("allocation_total_limit", total_ok, f"total={total:.2f}%")
else:
    warnings.append("Capital risk limits have not been enforced yet")

fresh = market.get("signal_freshness_guard", {})
if isinstance(fresh, dict):
    status = fresh.get("overall_status", "UNKNOWN")
    check("freshness_report_present", bool(fresh))
    if status != "FRESH":
        warnings.append("Signal freshness status: " + str(status))
else:
    warnings.append("Signal freshness report unavailable")

guard = market.get("portfolio_guard", {})
if isinstance(guard, dict) and guard:
    matrix = guard.get("correlation_matrix", {})
    check("correlation_matrix_object", isinstance(matrix, dict))
    if isinstance(matrix, dict):
        for symbol, row in matrix.items():
            if not isinstance(row, dict):
                errors.append("Invalid correlation row: " + str(symbol))
                continue
            for other, value in row.items():
                if value is not None and (
                    not isinstance(value, (int, float))
                    or not math.isfinite(value)
                    or value < -1.0001
                    or value > 1.0001
                ):
                    errors.append(f"Invalid correlation value: {symbol}/{other}")

report = {
    "generated_at": datetime.now(timezone.utc).isoformat(),
    "status": "PASS" if not errors else "FAIL",
    "checks_passed": sum(1 for x in checks if x["passed"]),
    "checks_total": len(checks),
    "errors": errors,
    "warnings": warnings,
    "checks": checks,
    "deployment_policy": "Core JSON and schema failures block deployment; optional intelligence gaps are warnings."
}

(DATA / "release_health.json").write_text(json.dumps(report, indent=2))
print(json.dumps({
    "status": report["status"],
    "checks_passed": report["checks_passed"],
    "checks_total": report["checks_total"],
    "errors": errors,
    "warnings": warnings
}, indent=2))

if errors:
    raise SystemExit("Release validation failed")
