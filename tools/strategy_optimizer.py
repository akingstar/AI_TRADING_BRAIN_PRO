from pathlib import Path

p=Path("index.html")
s=p.read_text()

if 'id="aiStrategyOptimizerPro"' not in s:
    section=r'''
<section class="card" id="aiStrategyOptimizerPro">
<h2>AI Strategy Optimizer PRO</h2>
<div class="controls">
<select id="optSymbol"><option>BTCUSDT</option><option>ETHUSDT</option><option>BNBUSDT</option><option>SOLUSDT</option><option>XRPUSDT</option></select>
<select id="optInterval"><option>5m</option><option selected>15m</option><option>1h</option><option>4h</option></select>
<button id="optRun">Optimize Strategies</button>
</div>
<div class="grid">
<div class="metric"><small>Combinations</small><strong id="optCount">--</strong></div>
<div class="metric"><small>Best Parameters</small><strong id="optBest">--</strong></div>
<div class="metric"><small>Best Return</small><strong id="optReturn">--</strong></div>
<div class="metric"><small>Recent Return</small><strong id="optRecent">--</strong></div>
</div>
<div class="tablewrap">
<table>
<thead><tr><th>EMA Fast</th><th>EMA Slow</th><th>RSI Buy</th><th>RSI Sell</th><th>Trades</th><th>Win Rate</th><th>Return</th><th>Drawdown</th></tr></thead>
<tbody id="optRows"><tr><td colspan="8">Waiting for optimization…</td></tr></tbody>
</table>
</div>
<small id="optStatus">Historical parameter research only. No live orders.</small>
</section>
'''
    s=s.replace("</body>",section+"\n</body>",1)

if "ATBP_STRATEGY_OPTIMIZER_ENGINE" not in s:
    js=r'''
<script id="ATBP_STRATEGY_OPTIMIZER_ENGINE">
(()=>{
"use strict";
const $=id=>document.getElementById(id);
const endpoint="https://api.binance.com/api/v3/klines";
let busy=false;
const ema=(a,n)=>{
 const out=[];if(!a.length)return out;
 const k=2/(n+1);out[0]=a[0];
 for(let i=1;i<a.length;i++)out[i]=a[i]*k+out[i-1]*(1-k);
 return out;
};
const rsi=(a,n=14)=>{
 const out=Array(a.length).fill(50);if(a.length<=n)return out;
 let g=0,l=0;
 for(let i=1;i<=n;i++){let d=a[i]-a[i-1];g+=Math.max(d,0);l+=Math.max(-d,0);}
 let ag=g/n,al=l/n;
 out[n]=al===0?100:100-100/(1+ag/al);
 for(let i=n+1;i<a.length;i++){
  let d=a[i]-a[i-1];
  ag=(ag*(n-1)+Math.max(d,0))/n;
  al=(al*(n-1)+Math.max(-d,0))/n;
  out[i]=al===0?100:100-100/(1+ag/al);
 }
 return out;
};
function test(c,fast,slow,buy,sell){
 const ef=ema(c,fast),es=ema(c,slow),rv=rsi(c);
 let equity=100,peak=100,dd=0,wins=0,gain=0,loss=0,trades=0,position=0,entry=0;
 const outcomes=[];
 for(let i=slow+5;i<c.length;i++){
  let signal=0;
  if(ef[i]>es[i]&&rv[i]>=buy&&rv[i]<75)signal=1;
  else if(ef[i]<es[i]&&rv[i]<=sell&&rv[i]>25)signal=-1;
  if(position&&signal!==position){
   const ret=(c[i]-entry)/entry*position*100-.30;
   equity*=1+ret/100;trades++;outcomes.push(ret);
   if(ret>0){wins++;gain+=ret;}else loss+=Math.abs(ret);
   position=0;
  }
  if(!position&&signal){position=signal;entry=c[i];}
  peak=Math.max(peak,equity);dd=Math.max(dd,(peak-equity)/peak*100);
 }
 if(position){
  const ret=(c.at(-1)-entry)/entry*position*100-.30;
  equity*=1+ret/100;trades++;outcomes.push(ret);
  if(ret>0){wins++;gain+=ret;}else loss+=Math.abs(ret);
 }
 const split=Math.floor(outcomes.length*.7);
 const recent=outcomes.slice(split).reduce((a,b)=>a+b,0);
 return {trades,win:trades?wins/trades*100:0,ret:equity-100,dd,pf:loss?gain/loss:(gain?99:0),recent,samples:outcomes.length};
}
async function run(){
 if(busy)return;busy=true;$("optRun").disabled=true;
 $("optStatus").textContent="Downloading historical candles and evaluating parameter sets…";
 try{
  const symbol=$("optSymbol").value,interval=$("optInterval").value;
  const r=await fetch(endpoint+"?symbol="+symbol+"&interval="+interval+"&limit=1000",{cache:"no-store"});
  if(!r.ok)throw Error("Binance HTTP "+r.status);
  const raw=await r.json(),c=raw.map(k=>+k[4]);
  if(c.length<150)throw Error("Not enough historical candles");
  const combinations=[];
  for(const fast of [5,9,12,15,20])
   for(const slow of [30,40,50,60])
    for(const buy of [45,50,55])
     for(const sell of [45,50,55]){
      if(fast>=slow)continue;
      const result=test(c,fast,slow,buy,sell);
      if(result.trades>=5)combinations.push({fast,slow,buy,sell,...result});
     }
  combinations.sort((a,b)=>{
   const score=x=>x.ret-1.5*x.dd+Math.min(x.pf,3)*2;
   return score(b)-score(a);
  });
  const best=combinations[0];
  $("optCount").textContent=combinations.length;
  $("optBest").textContent=best?best.fast+"/"+best.slow:"Insufficient data";
  $("optReturn").textContent=best?best.ret.toFixed(2)+"%":"--";
  $("optRecent").textContent=best?best.recent.toFixed(2)+"%":"--";
  $("optRows").innerHTML=combinations.slice(0,20).map(x=>`<tr>
  <td>${x.fast}</td><td>${x.slow}</td><td>${x.buy}</td><td>${x.sell}</td>
  <td>${x.trades}</td><td>${x.win.toFixed(1)}%</td>
  <td>${x.ret.toFixed(2)}%</td><td>${x.dd.toFixed(2)}%</td></tr>`).join("")||'<tr><td colspan="8">No combinations met the minimum sample size.</td></tr>';
  $("optStatus").textContent="Completed "+symbol+" · "+interval+" · "+combinations.length+" qualifying combinations. Fixed 0.30% round-trip cost assumption; recent segment is not independent validation.";
 }catch(e){$("optStatus").textContent="Optimizer error: "+e.message;}
 finally{busy=false;$("optRun").disabled=false;}
}
function init(){if($("optRun"))$("optRun").addEventListener("click",run);}
if(document.readyState==="loading")document.addEventListener("DOMContentLoaded",init);else init();
})();
</script>
'''
    s=s.replace("</body>",js+"\n</body>",1)

p.write_text(s)
print("Strategy optimizer installed.")
