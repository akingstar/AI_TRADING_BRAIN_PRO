import json, hashlib, os, tempfile, math
from pathlib import Path
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
MARKET = DATA / "market.json"
errors = []
warnings = []
checks = []

def record(name, passed, detail=""):
    checks.append({"name": name, "passed": bool(passed), "detail": str(detail)})
    if not passed:
        errors.append(name + (": " + str(detail) if detail else ""))

def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()

def digest(obj):
    return hashlib.sha256(canonical(obj)).hexdigest()

def atomic_json(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=path.name + ".", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(obj, f, indent=2, ensure_ascii=False)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    except Exception:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise

if not MARKET.exists():
    record("market_file_exists", False)
    market = {}
else:
    try:
        market = json.loads(MARKET.read_text())
        record("market_json_valid", isinstance(market, dict))
    except Exception as e:
        market = {}
        record("market_json_valid", False, e)

if isinstance(market, dict) and market:
    record("market_generated_at", bool(market.get("generated_at")))
    record("market_timeframes", isinstance(market.get("timeframes"), dict))
    confluence = market.get("ai_confluence", market.get("confluence"))
    record(
        "market_confluence",
        isinstance(confluence, dict) and isinstance(confluence.get("results"), dict),
        "Expected ai_confluence.results object"
    )

    for name in (
        "market_intelligence", "ai_confluence", "signal_quality",
        "adaptive_intelligence", "capital_intelligence",
        "portfolio_guard", "signal_freshness_guard"
    ):
        if not isinstance(market.get(name), dict):
            warnings.append(name + " unavailable")

    capital = market.get("capital_intelligence", {})
    limits = capital.get("risk_limits", {}) if isinstance(capital, dict) else {}
    allocations = capital.get("allocations", []) if isinstance(capital, dict) else []

    if isinstance(limits, dict) and limits.get("enforced"):
        field = limits.get("allocation_field")
        values = []
        for item in allocations if isinstance(allocations, list) else []:
            if isinstance(item, dict):
                value = item.get(field, 0)
                if isinstance(value, (int, float)) and math.isfinite(value):
                    values.append(float(value))
        total = sum(values)
        record("allocation_per_asset_cap", all(x <= 20.0001 for x in values), max(values, default=0))
        record("allocation_total_cap", total <= 80.0001, round(total, 4))
    else:
        warnings.append("Capital limits not yet enforced")

    freshness = market.get("signal_freshness_guard", {})
    if isinstance(freshness, dict):
        status = freshness.get("overall_status", "UNKNOWN")
        if status != "FRESH":
            warnings.append("Signal freshness: " + str(status))
    else:
        warnings.append("Freshness report unavailable")

    pg = market.get("portfolio_guard", {})
    matrix = pg.get("correlation_matrix", {}) if isinstance(pg, dict) else {}
    if isinstance(matrix, dict):
        valid = True
        for row in matrix.values():
            if not isinstance(row, dict):
                valid = False
                continue
            for value in row.values():
                if value is not None and (
                    not isinstance(value, (int, float))
                    or not math.isfinite(value)
                    or not -1.0001 <= value <= 1.0001
                ):
                    valid = False
        record("correlation_matrix_integrity", valid)
    else:
        warnings.append("Correlation matrix unavailable")

else:
    record("market_payload_available", False)

json_files = list(DATA.rglob("*.json"))
bad_json = []
for file in json_files:
    if ".tmp" in file.name:
        continue
    try:
        json.loads(file.read_text())
    except Exception as e:
        bad_json.append(str(file.relative_to(ROOT)) + ": " + str(e)[:100])

record("generated_json_files_valid", not bad_json, bad_json[:10])

vault_index = DATA / "vault" / "index.json"
if vault_index.exists():
    try:
        entries = json.loads(vault_index.read_text())
        record("vault_index_valid", isinstance(entries, list))
        if isinstance(entries, list):
            for entry in entries[:5]:
                version = entry.get("version", "")
                snapshot_file = DATA / "vault" / (version + ".json")
                if not snapshot_file.exists():
                    warnings.append("Vault snapshot missing: " + version)
                    continue
                snap = json.loads(snapshot_file.read_text())
                if snap.get("schema_version") == 2:
                    good = digest(snap.get("market")) == snap.get("sha256")
                    if not good:
                        errors.append("Vault integrity failure: " + version)
    except Exception as e:
        record("vault_index_valid", False, e)
else:
    warnings.append("Vault index not yet available")

now = datetime.now(timezone.utc).isoformat()
status = "PASS" if not errors else "FAIL"

manifest = {
    "schema_version": 1,
    "generated_at": now,
    "status": status,
    "market_sha256": digest(market) if market else None,
    "json_files_checked": len(json_files),
    "checks_passed": sum(1 for x in checks if x["passed"]),
    "checks_total": len(checks),
    "errors": errors,
    "warnings": warnings,
    "checks": checks,
    "deployment_policy": "Core integrity failures block deployment."
}

atomic_json(DATA / "release_manifest.json", manifest)

if errors:
    raise SystemExit("Cloud release blocked: " + " | ".join(errors))

if market:
    backup = {
        "schema_version": 1,
        "created_at": now,
        "sha256": digest(market),
        "market": market
    }
    atomic_json(DATA / "market.last-known-good.json", backup)

print(json.dumps({
    "status": status,
    "checks": f"{manifest['checks_passed']}/{manifest['checks_total']}",
    "warnings": warnings,
    "manifest": "data/release_manifest.json"
}, indent=2))
