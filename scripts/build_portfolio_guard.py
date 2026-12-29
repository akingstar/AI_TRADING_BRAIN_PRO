import json, math, time, urllib.request
from pathlib import Path
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[1]
FILE = ROOT / "data" / "market.json"
data = json.loads(FILE.read_text())

alloc = data.get("capital_intelligence", {}).get("allocations", [])
symbols = [x["symbol"] for x in alloc if x.get("symbol")][:8]

def fetch(symbol):
    url = f"https://api.binance.com/api/v3/klines?symbol={symbol}&interval=1h&limit=100"
    req = urllib.request.Request(url, headers={"User-Agent":"AI-Trading-Brain-Pro/1.0"})
    with urllib.request.urlopen(req, timeout=20) as r:
        rows = json.loads(r.read().decode())
    closes = [float(x[4]) for x in rows]
    return [math.log(closes[i]/closes[i-1]) for i in range(1,len(closes)) if closes[i-1] > 0]

def corr(a,b):
    n=min(len(a),len(b))
    if n<20: return None
    a,b=a[-n:],b[-n:]
    ma,mb=sum(a)/n,sum(b)/n
    va=sum((x-ma)**2 for x in a)
    vb=sum((x-mb)**2 for x in b)
    if va==0 or vb==0: return None
    return round(sum((a[i]-ma)*(b[i]-mb) for i in range(n))/math.sqrt(va*vb),4)

returns={}
errors=[]
for symbol in symbols:
    try:
        returns[symbol]=fetch(symbol)
        time.sleep(.15)
    except Exception as e:
        errors.append({"symbol":symbol,"error":str(e)[:120]})

matrix={}
pairs=[]
for a in returns:
    matrix[a]={}
    for b in returns:
        value=1.0 if a==b else corr(returns[a],returns[b])
        matrix[a][b]=value
        if a<b and value is not None:
            pairs.append(value)

avg_abs=round(sum(abs(x) for x in pairs)/len(pairs),4) if pairs else None
high_pairs=[]
for a in returns:
    for b in returns:
        if a<b and matrix[a][b] is not None and abs(matrix[a][b])>=.80:
            high_pairs.append({"asset_a":a,"asset_b":b,"correlation":matrix[a][b]})

allocation_total=sum(float(x.get("allocation_percent") or 0) for x in alloc)
scenarios={}
for shock in (-10,-20,-30,-40):
    estimated=sum(
        float(x.get("allocation_percent") or 0)*shock/100
        for x in alloc
    )
    scenarios[str(shock)] = {
        "market_shock_percent":shock,
        "estimated_portfolio_impact_percent":round(estimated,2)
    }

warnings=[]
if avg_abs is not None and avg_abs>=.70:
    warnings.append("High average absolute correlation: diversification may be limited.")
if high_pairs:
    warnings.append("Highly correlated asset pairs detected.")
if allocation_total>80:
    warnings.append("Configured exposure ceiling exceeded.")
if errors:
    warnings.append("Some market history requests failed.")

data["portfolio_guard"]={
    "generated_at":datetime.now(timezone.utc).isoformat(),
    "method":"hourly_log_return_pearson_correlation",
    "assets_processed":len(returns),
    "average_absolute_correlation":avg_abs,
    "correlation_matrix":matrix,
    "high_correlation_pairs":high_pairs,
    "stress_scenarios":scenarios,
    "configured_exposure_percent":round(allocation_total,2),
    "warnings":warnings,
    "errors":errors
}
FILE.write_text(json.dumps(data,indent=2))
print("Portfolio guard updated:",len(returns),"assets")
