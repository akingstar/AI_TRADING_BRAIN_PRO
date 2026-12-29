import json, hashlib, sys, tempfile, os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
BACKUP = DATA / "market.last-known-good.json"
MARKET = DATA / "market.json"

if not BACKUP.exists():
    raise SystemExit("Last-known-good snapshot not found")

snapshot = json.loads(BACKUP.read_text())
market = snapshot.get("market")

if not isinstance(market, dict):
    raise SystemExit("Snapshot payload invalid")

canonical = json.dumps(
    market, sort_keys=True, separators=(",", ":"), ensure_ascii=False
).encode()
digest = hashlib.sha256(canonical).hexdigest()

if digest != snapshot.get("sha256"):
    raise SystemExit("Snapshot integrity check failed")

if not market.get("generated_at") or not isinstance(market.get("timeframes"), dict):
    raise SystemExit("Snapshot schema invalid")

if MARKET.exists():
    emergency = DATA / "market.before-lkg-restore.json"
    if emergency.exists():
        raise SystemExit("Emergency backup already exists; refusing overwrite")
    emergency.write_bytes(MARKET.read_bytes())

fd, tmp = tempfile.mkstemp(prefix="market.", suffix=".tmp", dir=DATA)
try:
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(market, f, ensure_ascii=False, indent=2)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, MARKET)
except Exception:
    try:
        os.unlink(tmp)
    except OSError:
        pass
    raise

print("Last-known-good market data restored.")
