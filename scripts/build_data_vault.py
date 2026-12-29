import json, hashlib, time
from pathlib import Path
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
MARKET = DATA / "market.json"
VAULT = DATA / "vault"
VAULT.mkdir(parents=True, exist_ok=True)

if not MARKET.exists():
    raise SystemExit("market.json missing")

raw = MARKET.read_bytes()
market = json.loads(raw)
digest = hashlib.sha256(raw).hexdigest()
now = datetime.now(timezone.utc)
version = now.strftime("%Y%m%dT%H%M%SZ") + "-" + digest[:10]

snapshot = {
    "version": version,
    "created_at": now.isoformat(),
    "sha256": digest,
    "market": market
}

target = VAULT / f"{version}.json"
if not target.exists():
    target.write_text(json.dumps(snapshot, separators=(",", ":")))

index_file = VAULT / "index.json"
try:
    index = json.loads(index_file.read_text())
except Exception:
    index = []

index = [x for x in index if x.get("version") != version]
index.insert(0, {
    "version": version,
    "created_at": now.isoformat(),
    "sha256": digest,
    "size_bytes": len(raw)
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
    "size_bytes": len(raw)
}
(VAULT / "manifest.json").write_text(json.dumps(manifest, indent=2))

print("Vault snapshot:", version)
