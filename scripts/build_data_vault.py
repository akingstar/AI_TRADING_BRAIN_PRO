import json, hashlib
from pathlib import Path
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
MARKET = DATA / "market.json"
VAULT = DATA / "vault"
VAULT.mkdir(parents=True, exist_ok=True)

if not MARKET.exists():
    raise SystemExit("market.json missing")

market = json.loads(MARKET.read_text())
if not isinstance(market, dict):
    raise SystemExit("Invalid market root object")

canonical = json.dumps(
    market, sort_keys=True, separators=(",", ":"), ensure_ascii=False
).encode()
digest = hashlib.sha256(canonical).hexdigest()

now = datetime.now(timezone.utc)
version = now.strftime("%Y%m%dT%H%M%SZ") + "-" + digest[:12]

snapshot = {
    "schema_version": 2,
    "version": version,
    "created_at": now.isoformat(),
    "sha256": digest,
    "hash_algorithm": "sha256-canonical-json-v1",
    "market": market
}

target = VAULT / f"{version}.json"
if not target.exists():
    target.write_text(json.dumps(snapshot, separators=(",", ":"), ensure_ascii=False))

index_file = VAULT / "index.json"
try:
    index = json.loads(index_file.read_text())
    if not isinstance(index, list):
        index = []
except Exception:
    index = []

index = [x for x in index if x.get("version") != version]
index.insert(0, {
    "version": version,
    "created_at": now.isoformat(),
    "sha256": digest,
    "schema_version": 2,
    "size_bytes": len(canonical)
})

retention = 100
removed = index[retention:]
index = index[:retention]

for item in removed:
    old = VAULT / f"{item.get('version')}.json"
    if old.exists():
        old.unlink()

index_file.write_text(json.dumps(index, indent=2))
manifest = {
    "generated_at": now.isoformat(),
    "latest_version": version,
    "total_versions": len(index),
    "retention_limit": retention,
    "sha256": digest,
    "hash_algorithm": "sha256-canonical-json-v1",
    "size_bytes": len(canonical)
}
(VAULT / "manifest.json").write_text(json.dumps(manifest, indent=2))
print("Verified-format vault snapshot created:", version)
