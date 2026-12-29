from pathlib import Path

p=Path("index.html")
s=p.read_text()

if 'id="aiOpportunityScanner"' not in s:
    section=r'''
<section class="card" id="aiOpportunityScanner">
<h2>AI Market Opportunity Scanner</h2>
<div class="grid">
<div class="metric"><small>Markets Scanned</small><strong id="oppScanned">--</strong></div>
<div class="metric"><small>Breakout Watch</small><strong id="oppBreakouts">--</strong></div>
<div class="metric"><small>Volume Surges</small><strong id="oppVolume">--</strong></div>
<div class="metric"><small>Top Opportunity</small><strong id="oppTop">--</strong></div>
</div>
<div class="controls">
<select id="oppInterval">
<option>5m</option><option selected>15m</option><option>1h</option><option>4h</option>
</select>
<button id="oppRefresh">Scan Markets</button>
</div>
<div class="tablewrap">
<table>
<thead><tr><th>Symbol</th><th>Price</th><th>Change</th><th>RSI</th><th>Volume Ratio</th><th>Trend</th><th>Score</th><th>Setup</th></tr></thead>
<tbody id="oppRows"><tr><td colspan="8">Waiting for scan…</td></tr></tbody>
</table>
</div>
<small id="oppStatus">Scanner ready.</small>
</section>
'''
    s=s.replace("</body>",section+"\n</body>",1)

if "ATBP_OPPORTUNITY_SCANNER_ENGINE" not in s:
    js=r'''
<script id="ATBP_OPPORTUNITY_SCANNER_ENGINE">
(()=>{
"use strict";
const $=id=>document.getElementById(id);
const api="https://api.binance.com/api/v3";
let busy=false;
const ema=(a,n)=>{
 let o=[];if(!a.length)return o;
 const k=2/(n+1);o[0]=a[0];
 for(let i=1;i<a.length;i++)o[i]=a[i]*k+o[i-1]*(1-k);
 return o;
};
const rsi=a=>{
 if(a.length<15)return 50;
 let g=0,l=0;
 for(let i=1;i<=14;i++){let d=a[i]-a[i-1];g+=Math.max(d,0);l+=Math.max(-d,0);}
 let ag=g/14,al=l/14;
 for(let i=15;i<a.length;i++){let d=a[i]-a[i-1];ag=(ag*13+Math.max(d,0))/14;al=(al*13+Math.max(-d,0))/14;}
 return al===0?100:100-100/(1+ag/al);
};
const scoreRows=raw=>{
 const c=raw.map(x=>+x[4]),v=raw.map(x=>+x[5]),last=c.at(-1);
 const e20=ema(c,20).at(-1),e50=ema(c,50).at(-1),rv=rsi(c);
 const avg=v.slice(-21,-1).reduce((a,b)=>a+b,0)/20;
 const volumeRatio=avg?v.at(-1)/avg:0;
 const priorHigh=Math.max(...raw.slice(-21,-1).map(x=>+x[2]));
 const priorLow=Math.min(...raw.slice(-21,-1).map(x=>+x[3]));
 const breakout=last>priorHigh, breakdown=last<priorLow;
 const trend=last>e20&&e20>e50?"BULLISH":last<e20&&e20<e50?"BEARISH":"SIDEWAYS";
 let long=0,short=0;
 if(trend==="BULLISH")long+=30;
 if(trend==="BEARISH")short+=30;
 if(rv>=50&&rv<=68)long+=20;
 if(rv<=50&&rv>=32)short+=20;
 if(volumeRatio>=1.5){if(last>=c.at(-2))long+=20;else short+=20;}
 if(breakout)long+=25;
 if(breakdown)short+=25;
 if(rv>75||rv<25){long=Math.max(0,long-15);short=Math.max(0,short-15);}
 const change=(last-c.at(-2))/c.at(-2)*100;
 const direction=long>short?"CALL":short>long?"PUT":"WAIT";
 const score=Math.max(long,short);
 const setup=breakout?"BREAKOUT":breakdown?"BREAKDOWN":volumeRatio>=1.5?"VOLUME SURGE":trend;
 return {last,change,rv,volumeRatio,trend,score,direction,setup};
};
async function scan(){
 if(busy)return;busy=true;
 $("oppStatus").textContent="Loading exchange markets…";
 try{
  const [tickRes,infoRes]=await Promise.all([
   fetch(api+"/ticker/24hr",{cache:"no-store"}),
   fetch(api+"/exchangeInfo",{cache:"no-store"})
  ]);
  if(!tickRes.ok||!infoRes.ok)throw Error("Exchange market list unavailable");
  const ticks=await tickRes.json(),info=await infoRes.json();
  const allowed=new Set(info.symbols.filter(x=>x.status==="TRADING"&&x.quoteAsset==="USDT"&&x.isSpotTradingAllowed).map(x=>x.symbol));
  const liquid=ticks.filter(x=>allowed.has(x.symbol)&&+x.quoteVolume>500000)
   .sort((a,b)=>+b.quoteVolume-+a.quoteVolume).slice(0,35);
  const interval=$("oppInterval").value;
  const results=await Promise.all(liquid.map(async t=>{
   try{
    const r=await fetch(api+"/klines?symbol="+t.symbol+"&interval="+interval+"&limit=60",{cache:"no-store"});
    if(!r.ok)return null;
    const data=await r.json();
    if(!Array.isArray(data)||data.length<30)return null;
    return {symbol:t.symbol,...scoreRows(data),quoteVolume:+t.quoteVolume};
   }catch{return null;}
  }));
  const rows=results.filter(Boolean).sort((a,b)=>b.score-a.score||b.quoteVolume-a.quoteVolume);
  $("oppScanned").textContent=rows.length;
  $("oppBreakouts").textContent=rows.filter(x=>x.setup==="BREAKOUT"||x.setup==="BREAKDOWN").length;
  $("oppVolume").textContent=rows.filter(x=>x.volumeRatio>=1.5).length;
  $("oppTop").textContent=rows[0]?.symbol||"--";
  $("oppRows").innerHTML=rows.slice(0,30).map(x=>`<tr data-symbol="${x.symbol}">
<td>${x.symbol}</td><td>${x.last.toPrecision(7)}</td>
<td>${x.change.toFixed(2)}%</td><td>${x.rv.toFixed(1)}</td>
<td>${x.volumeRatio.toFixed(2)}x</td><td>${x.trend}</td>
<td>${x.score}/95</td><td>${x.setup} · ${x.direction}</td></tr>`).join("")||'<tr><td colspan="8">No market data returned.</td></tr>';
  $("oppStatus").textContent="Scanned "+rows.length+" liquid USDT spot pairs · "+interval+" · "+new Date().toLocaleTimeString();
 }catch(e){$("oppStatus").textContent="Scanner error: "+e.message;}
 finally{busy=false;}
}
function init(){
 if(!$("oppRefresh"))return;
 $("oppRefresh").addEventListener("click",scan);
 $("oppInterval").addEventListener("change",scan);
 $("oppRows").addEventListener("click",e=>{
  const tr=e.target.closest("tr[data-symbol]");
  if(!tr)return;
  const symbol=tr.dataset.symbol;
  const selector=$("chartSymbol");
  if(selector){
   if(![...selector.options].some(o=>o.value===symbol)){
    const op=document.createElement("option");op.value=symbol;op.textContent=symbol;selector.add(op);
   }
   selector.value=symbol;
   $("chartRefresh")?.click();
   $("singleCoinChart")?.scrollIntoView({behavior:"smooth"});
  }
 });
 scan();
 setInterval(()=>{if(!document.hidden)scan();},180000);
}
if(document.readyState==="loading")document.addEventListener("DOMContentLoaded",init);else init();
})();
</script>
'''
    s=s.replace("</body>",js+"\n</body>",1)

p.write_text(s)
print("Opportunity scanner installed.")
