from pathlib import Path

p=Path("index.html")
s=p.read_text()

if 'id="aiMtfTradeSetup"' not in s:
    section = r'''
<section class="card" id="aiMtfTradeSetup">
<h2>AI Multi-Timeframe Trade Setup Intelligence</h2>
<div class="grid">
<div class="metric"><small>Market Bias</small><strong id="mtfBias">--</strong></div>
<div class="metric"><small>Confluence</small><strong id="mtfConfluence">--</strong></div>
<div class="metric"><small>Setup Quality</small><strong id="mtfQuality">--</strong></div>
<div class="metric"><small>Risk / Reward</small><strong id="mtfRR">--</strong></div>
</div>
<div class="controls">
<button id="mtfRefresh">Analyze Selected Coin</button>
</div>
<div class="tablewrap">
<table>
<thead><tr><th>Timeframe</th><th>Trend</th><th>RSI</th><th>ATR %</th><th>Signal</th></tr></thead>
<tbody id="mtfRows"><tr><td colspan="5">Waiting for analysis…</td></tr></tbody>
</table>
</div>
<div class="grid">
<div class="metric"><small>Entry Reference</small><strong id="mtfEntry">--</strong></div>
<div class="metric"><small>Stop Reference</small><strong id="mtfStop">--</strong></div>
<div class="metric"><small>Target 1 (1:1)</small><strong id="mtfTarget1">--</strong></div>
<div class="metric"><small>Target 2 (1:2)</small><strong id="mtfTarget2">--</strong></div>
<div class="metric"><small>Support</small><strong id="mtfSupport">--</strong></div>
<div class="metric"><small>Resistance</small><strong id="mtfResistance">--</strong></div>
</div>
<p id="mtfExplanation">Technical analysis only. No trade is executed.</p>
<small id="mtfStatus">Analysis not started.</small>
</section>
'''
    s=s.replace("</body>",section+"\n</body>",1)

if "ATBP_MTF_SETUP_INTELLIGENCE" not in s:
    js=r'''
<script id="ATBP_MTF_SETUP_INTELLIGENCE">
(() => {
"use strict";
const $=id=>document.getElementById(id);
const api="https://api.binance.com/api/v3/klines";
const frames=["5m","15m","1h","4h"];
const ema=(a,n)=>{
 let out=[];if(!a.length)return out;
 let k=2/(n+1);out[0]=a[0];
 for(let i=1;i<a.length;i++)out[i]=a[i]*k+out[i-1]*(1-k);
 return out;
};
const rsi=a=>{
 if(a.length<15)return 50;
 let g=0,l=0;
 for(let i=1;i<=14;i++){let d=a[i]-a[i-1];g+=Math.max(d,0);l+=Math.max(-d,0);}
 let ag=g/14,al=l/14;
 for(let i=15;i<a.length;i++){let d=a[i]-a[i-1];ag=(ag*13+Math.max(d,0))/14;al=(al*13+Math.max(-d,0))/14;}
 return al===0?100:100-100/(1+ag/al);
};
const analyze=rows=>{
 const c=rows.map(x=>x.c),last=c.at(-1),e20=ema(c,20).at(-1),e50=ema(c,50).at(-1);
 let tr=[];
 for(let i=1;i<rows.length;i++){
  const r=rows[i],prev=rows[i-1].c;
  tr.push(Math.max(r.h-r.l,Math.abs(r.h-prev),Math.abs(r.l-prev)));
 }
 const atr=tr.slice(-14).reduce((a,b)=>a+b,0)/Math.max(1,tr.slice(-14).length);
 const rv=rsi(c);
 const trend=last>e20&&e20>e50?"BULLISH":last<e20&&e20<e50?"BEARISH":"SIDEWAYS";
 const signal=trend==="BULLISH"&&rv>=45&&rv<=70?"CALL":trend==="BEARISH"&&rv>=30&&rv<=55?"PUT":"WAIT";
 return {last,atr,atrPct:atr/last*100,rsi:rv,trend,signal,e20,e50};
};
const fmt=n=>Number.isFinite(n)?n.toPrecision(8):"--";
async function load(){
 const btn=$("mtfRefresh");
 if(!btn||btn.dataset.busy==="1")return;
 btn.dataset.busy="1";
 $("mtfStatus").textContent="Fetching 5m, 15m, 1h and 4h market data…";
 try{
  const symbol=$("chartSymbol")?.value||"BTCUSDT";
  const results=await Promise.all(frames.map(async interval=>{
   const url=api+"?symbol="+encodeURIComponent(symbol)+"&interval="+interval+"&limit=100";
   const r=await fetch(url,{cache:"no-store"});
   if(!r.ok)throw Error(interval+" data unavailable (HTTP "+r.status+")");
   const data=await r.json();
   return {interval,analysis:analyze(data.map(k=>({h:+k[2],l:+k[3],c:+k[4]})))};
  }));
  const weights={"5m":1,"15m":2,"1h":3,"4h":4};
  let bull=0,bear=0;
  results.forEach(x=>{
   if(x.analysis.trend==="BULLISH")bull+=weights[x.interval];
   if(x.analysis.trend==="BEARISH")bear+=weights[x.interval];
  });
  const total=10,bias=bull>bear?"BULLISH":bear>bull?"BEARISH":"MIXED";
  const dominant=Math.max(bull,bear),pct=Math.round(dominant/total*100);
  const aligned=results.filter(x=>x.analysis.signal!=="WAIT"&&x.analysis.signal===(bias==="BULLISH"?"CALL":"PUT")).length;
  const quality=aligned>=3&&pct>=70?"HIGH":aligned>=2&&pct>=60?"MODERATE":"LOW";
  $("mtfBias").textContent=bias;
  $("mtfConfluence").textContent=pct+"%";
  $("mtfQuality").textContent=quality;
  $("mtfRR").textContent="1 : 2";
  $("mtfRows").innerHTML=results.map(x=>`<tr><td>${x.interval}</td><td>${x.analysis.trend}</td><td>${x.analysis.rsi.toFixed(1)}</td><td>${x.analysis.atrPct.toFixed(3)}%</td><td>${x.analysis.signal}</td></tr>`).join("");
  const base=results.find(x=>x.interval==="15m").analysis;
  const entry=base.last,dist=Math.max(base.atr*1.5,entry*.001);
  const direction=bias==="BEARISH"?-1:1;
  const stop=entry-direction*dist;
  $("mtfEntry").textContent=fmt(entry);
  $("mtfStop").textContent=fmt(stop);
  $("mtfTarget1").textContent=fmt(entry+direction*dist);
  $("mtfTarget2").textContent=fmt(entry+direction*dist*2);
  const lows=results.length?await (async()=>{
   const r=await fetch(api+"?symbol="+symbol+"&interval=15m&limit=50",{cache:"no-store"});
   if(!r.ok)throw Error("Support/resistance data unavailable");
   return r.json();
  })():[];
  const low=Math.min(...lows.map(k=>+k[3]));
  const high=Math.max(...lows.map(k=>+k[2]));
  $("mtfSupport").textContent=fmt(low);
  $("mtfResistance").textContent=fmt(high);
  $("mtfExplanation").textContent=
   "Weighted timeframe alignment: bullish "+bull+"/10, bearish "+bear+"/10. "+
   "ATR-based levels are illustrative references, not guaranteed execution prices. "+
   (quality==="LOW"?"Conflicting or weak timeframe evidence; avoid treating this as a confirmed setup.":"Wait for independent confirmation before considering any trade.");
  $("mtfStatus").textContent="Updated "+new Date().toLocaleTimeString()+" · "+symbol+" · 4 timeframes";
 }catch(e){
  $("mtfStatus").textContent="Analysis error: "+e.message;
 }finally{btn.dataset.busy="0";}
}
function init(){
 if(!$("mtfRefresh"))return;
 $("mtfRefresh").addEventListener("click",load);
 $("chartSymbol")?.addEventListener("change",load);
 load();
 setInterval(()=>{if(!document.hidden)load();},120000);
}
if(document.readyState==="loading")document.addEventListener("DOMContentLoaded",init);else init();
})();
</script>
'''
    s=s.replace("</body>",js+"\n</body>",1)

p.write_text(s)
print("MTF setup intelligence installed.")
