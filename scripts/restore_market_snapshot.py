import json, hashlib, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
VAULT = DATA / "vault"
index_file = VAULT / "index.json"

if len(sys.argv) != 2:
    raise SystemExit("Usage: python scripts/restore_market_snapshot.py VERSION_ID")

if not index_file.exists():
    raise SystemExit("Vault index missing")

index = json.loads(index_file.read_text())
entry = next((x for x in index if x.get("version") == sys.argv[1]), None)
if not entry:
    raise SystemExit("Requested snapshot not found")

source = VAULT / f"{sys.argv[1]}.json"
if not source.exists():
    raise SystemExit("Snapshot file missing")

snapshot = json.loads(source.read_text())
market = snapshot.get("market")
if not isinstance(market, dict):
    raise SystemExit("Invalid snapshot payload")

if snapshot.get("hash_algorithm") != "sha256-canonical-json-v1":
    raise SystemExit("Legacy snapshot has no compatible integrity proof; restore refused.")

canonical = json.dumps(
    market, sort_keys=True, separators=(",", ":"), ensure_ascii=False
).encode()
actual = hashlib.sha256(canonical).hexdigest()

if actual != snapshot.get("sha256") or actual != entry.get("sha256"):
    raise SystemExit("Integrity verification failed; restore aborted.")

target = DATA / "market.json"
backup = DATA / ("market.pre-restore-" + sys.argv[1] + ".json")
if target.exists():
    backup.write_bytes(target.read_bytes())

temporary = DATA / "market.restore.tmp"
temporary.write_bytes(json.dumps(market, indent=2, ensure_ascii=False).encode())
temporary.replace(target)

print("Integrity verified. Snapshot restored:", sys.argv[1])
print("Previous market data backup:", backup)
