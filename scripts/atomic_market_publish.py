import json
import os
import hashlib
import tempfile
from pathlib import Path
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
MARKET = DATA / "market.json"
BACKUP = DATA / "market.last-known-good.json"
REPORT = DATA / "atomic_publish.json"

def canonical_hash(value):
    raw = json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    ).encode()
    return hashlib.sha256(raw).hexdigest()

def atomic_write(path, payload):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(prefix=path.name + ".", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)
            f.flush()
            os.fsync(f.fileno())
        os.replace(name, path)
    except Exception:
        try:
            os.unlink(name)
        except OSError:
            pass
        raise

if not MARKET.exists():
    raise SystemExit("market.json missing; cannot establish last known good data")

try:
    current = json.loads(MARKET.read_text())
except Exception as e:
    raise SystemExit(f"Current market JSON invalid: {e}")

if not isinstance(current, dict):
    raise SystemExit("Market root must be a JSON object")

if not current.get("generated_at") or not isinstance(current.get("timeframes"), dict):
    raise SystemExit("Core market schema incomplete; publishing aborted")

digest = canonical_hash(current)

if BACKUP.exists():
    try:
        old = json.loads(BACKUP.read_text())
        old_digest = canonical_hash(old["market"])
        if old_digest != old.get("sha256"):
            raise ValueError("Previous backup hash mismatch")
    except Exception:
        raise SystemExit("Existing last-known-good backup is invalid; refusing overwrite")

atomic_write(BACKUP, {
    "schema_version": 1,
    "created_at": datetime.now(timezone.utc).isoformat(),
    "sha256": digest,
    "market": current
})

report = {
    "generated_at": datetime.now(timezone.utc).isoformat(),
    "status": "PUBLISHED",
    "market_sha256": digest,
    "backup_file": BACKUP.name,
    "atomic_replace": True
}
atomic_write(REPORT, report)
print("Last-known-good market snapshot secured:", digest)
