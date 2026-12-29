import json, hashlib, os
from pathlib import Path
from datetime import datetime, timezone

ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/"data"
OUT=DATA/"api"
OUT.mkdir(parents=True,exist_ok=True)

def load(name,default):
    p=DATA/name
    try:
        return json.loads(p.read_text())
    except Exception:
        return default

market=load("market.json",{})
history=load("history.json",[])
performance=load("performance.json",{})

if not isinstance(market,dict):
    market={"markets":market if isinstance(market,list) else []}
if not isinstance(history,list):
    history=[]
if not isinstance(performance,(dict,list)):
    performance={}

generated=market.get("generated_at") or datetime.now(timezone.utc).isoformat()
payload={
 "schema_version":"1.0",
 "generated_at":generated,
 "published_at":datetime.now(timezone.utc).isoformat(),
 "source":"public_market_scanner",
 "mode":"research_demo",
 "market":market,
 "performance":performance,
 "history_count":len(history),
 "history_latest":history[-500:],
}
canonical=json.dumps(payload,sort_keys=True,separators=(",",":"),default=str)
payload["content_hash"]=hashlib.sha256(canonical.encode()).hexdigest()

(OUT/"latest.json").write_text(json.dumps(payload,indent=2,default=str))
(OUT/"market.json").write_text(json.dumps(market,indent=2,default=str))
(OUT/"performance.json").write_text(json.dumps(performance,indent=2,default=str))

archive=OUT/"snapshots"
archive.mkdir(exist_ok=True)
stamp=datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
snapshot={
 "generated_at":generated,
 "content_hash":payload["content_hash"],
 "market":market,
 "performance":performance,
}
(archive/(stamp+".json")).write_text(json.dumps(snapshot,separators=(",",":"),default=str))

files=sorted(archive.glob("*.json"))
for old in files[:-500]:
    old.unlink()

index={
 "schema_version":"1.0",
 "count":min(len(files),500),
 "snapshots":[{"file":f.name,"url":"snapshots/"+f.name} for f in sorted(archive.glob("*.json"))[-500:]],
}
(archive/"index.json").write_text(json.dumps(index,indent=2))
