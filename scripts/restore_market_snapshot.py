import json, hashlib, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VAULT = ROOT / "data" / "vault"
DATA = ROOT / "data"
index_file = VAULT / "index.json"

if not index_file.exists():
    raise SystemExit("Vault index missing")

index = json.loads(index_file.read_text())
requested = sys.argv[1] if len(sys.argv) > 1 else ""
if not requested:
    raise SystemExit("Usage: python scripts/restore_market_snapshot.py VERSION")

entry = next((x for x in index if x.get("version") == requested), None)
if not entry:
    raise SystemExit("Requested version not found")

source = VAULT / f"{requested}.json"
snapshot = json.loads(source.read_text())
market = snapshot.get("market")
if not isinstance(market, dict):
    raise SystemExit("Snapshot market payload invalid")

raw = json.dumps(market, indent=2).encode()
digest = hashlib.sha256(raw).hexdigest()

expected = hashlib.sha256(
    json.dumps(market, separators=(",", ":")).encode()
).hexdigest()

if expected != snapshot.get("sha256"):
    raise SystemExit("Snapshot integrity check failed; restore aborted")

target = DATA / "market.json"
backup = DATA / "market.pre-restore.json"
if target.exists():
    backup.write_bytes(target.read_bytes())

target.write_text(json.dumps(market, indent=2))
print("Restored:", requested)
print("Previous market data backup:", backup)
