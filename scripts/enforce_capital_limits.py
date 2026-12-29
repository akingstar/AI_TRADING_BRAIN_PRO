import json
from pathlib import Path
from datetime import datetime, timezone

p = Path(__file__).resolve().parents[1] / "data" / "market.json"
data = json.loads(p.read_text())
capital = data.get("capital_intelligence")

if not isinstance(capital, dict):
    raise SystemExit("capital_intelligence missing; no changes made")

items = capital.get("allocations")
if not isinstance(items, list):
    raise SystemExit("Capital allocation list missing; no changes made")

field_candidates = (
    "allocation_percent", "allocation_pct", "weight_percent",
    "weight_pct", "allocation", "weight"
)

field = next(
    (k for k in field_candidates if any(
        isinstance(x, dict) and isinstance(x.get(k), (int, float))
        for x in items
    )),
    None
)

if items and field is None:
    raise SystemExit("Allocation percentage field not recognized; no changes made")

valid = []
for item in items:
    if not isinstance(item, dict):
        continue
    value = float(item.get(field, 0) or 0)
    if value > 0:
        valid.append((item, value))

remaining = 80.0
active = list(valid)
result = {id(item): 0.0 for item, _ in valid}

while active and remaining > 1e-9:
    total = sum(weight for _, weight in active)
    if total <= 0:
        break
    capped = []
    for item, weight in active:
        share = remaining * weight / total
        if share >= 20.0 - 1e-9:
            result[id(item)] = 20.0
            remaining -= 20.0
            capped.append((item, weight))
    if not capped:
        for item, weight in active:
            result[id(item)] = remaining * weight / total
        remaining = 0.0
        break
    active = [(item, weight) for item, weight in active if item not in [x[0] for x in capped]]

for item, _ in valid:
    item[field] = round(result[id(item)], 4)

total = round(sum(result.values()), 4)
capital["risk_limits"] = {
    "max_asset_exposure_percent": 20,
    "max_total_exposure_percent": 80,
    "minimum_cash_reserve_percent": 20,
    "actual_exposure_percent": total,
    "cash_reserve_percent": round(100 - total, 4),
    "enforced": True,
    "allocation_field": field,
    "generated_at": datetime.now(timezone.utc).isoformat()
}
capital["allocations"] = items
data["capital_intelligence"] = capital
p.write_text(json.dumps(data, indent=2))
print("Capital exposure limits enforced.")
