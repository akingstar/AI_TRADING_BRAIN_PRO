from pathlib import Path

p=Path("index.html")
s=p.read_text()

if 'id="aiWalkForwardPro"' not in s:
    section=r'''
<section class="card" id="aiWalkForwardPro">
<h2>AI Walk-Forward Backtesting PRO</h2>
<div class="controls">
<select id="wfSymbol">
<option>BTCUSDT</option><option>ETHUSDT</option><option>BNBUSDT</option>
<option>SOLUSDT</option><option>XRPUSDT</option><option>DOGEUSDT</option>
</select>
<select id="wfInterval">
<option>5m</option><option selected>15m</option><option>1h</option><option>4h</option>
</select>
<select id="wfHorizon">
<option value="3">3 candles</option><option value="5" selected>5 candles</option>
<option value="10">10 candles</option>
</select>
<label>Fee % <input id="wfFee" type="number" value="0.10" min="0" max="2" step="0.01"></label>
<label>Slippage % <input id="wfSlip" type="number" value="0.05" min="0" max="2" step="0.01"></label>
<button id="wfRun">Run Backtest</button>
</div>
<div class="grid">
<div class="metric"><small>Trades</small><strong id="wfTrades">--</strong></div>
<div class="metric"><small>Win Rate</small><strong id="wfWin">--</strong></div>
<div class="metric"><small>Net Return</small><strong id="wfReturn">--</strong></div>
<div class="metric"><small>Profit Factor</small><strong id="wfPF">--</strong></div>
<div class="metric"><small>Max Drawdown</small><strong id="wfDD">--</strong></div>
<div class="metric"><small>Expectancy / Trade</small><strong id="wfExpectancy">--</strong></div>
</div>
<div class="tablewrap">
<table>
<thead><tr><th>Period</th><th>Trades</th><th>Win Rate</th><th>Net Return</th><th>Profit Factor</th></tr></thead>
<tbody id="wfPeriods"><tr><td colspan="5">Awaiting backtest…</td></tr></tbody>
</table>
</div>
<div style="height:220px"><canvas id="wfEquity" style="width:100%;height:220px"></canvas></div>
<small id="wfStatus">Historical simulation only. No live orders.</small>
</section>
'''
    s=s.replace("</body>",section+"\n</body>",1)

if "ATBP_WALK_FORWARD_ENGINE" not in s:
    js=r'''
<script id="ATBP_WALK_FORWARD_ENGINE">
(()=>{
"use strict";
const $=id=>document.getElementById(id);
const api="https://api.binance.com/api/v3/klines";
let busy=false;
const ema=(a,n)=>{
 const o=[];if(!a.length)return o;
 const k=2/(n+1);o[0]=a[0];
 for(let i=1;i<a.length;i++)o[i]=a[i]*k+o[i-1]*(1-k);
 return o;
};
const rsi=(a)=>{
 const out=Array(a.length).fill(50);
 if(a.length<15)return out;
 let g=0,l=0;
 for(let i=1;i<=14;i++){let d=a[i]-a[i-1];g+=Math.max(0,d);l+=Math.max(0,-d);}
 let ag=g/14,al=l/14;
 out[14]=al===0?100:100-100/(1+ag/al);
 for(let i=15;i<a.length;i++){
  let d=a[i]-a[i-1];
  ag=(ag*13+Math.max(0,d))/14;
  al=(al*13+Math.max(0,-d))/14;
  out[i]=al===0?100:100-100/(1+ag/al);
 }
 return out;
};
const fmt=n=>(n>=0?"+":"")+n.toFixed(2)+"%";
function strategy(c,i,e20,e50,rv){
 if(c[i]>e20[i]&&e20[i]>e50[i]&&rv[i]>=50&&rv[i]<=68)return 1;
 if(c[i]<e20[i]&&e20[i]<e50[i]&&rv[i]<=50&&rv[i]>=32)return -1;
 return 0;
}
function calculate(rows,horizon,fee,slip){
 const c=rows.map(x=>x.c),e20=ema(c,20),e50=ema(c,50),rv=rsi(c);
 const trades=[];
 for(let i=55;i<rows.length-horizon;i++){
  const side=strategy(c,i,e20,e50,rv);
  if(!side)continue;
  const entry=rows[i+1].o;
  const exit=rows[i+horizon].c;
  if(!entry||!exit)continue;
  const gross=((exit-entry)/entry)*100*side;
  const net=gross-2*(fee+slip);
  trades.push({i,net});
  i+=horizon-1;
 }
 return trades;
}
function metrics(trades){
 let equity=100,peak=100,maxDD=0,wins=0,gain=0,loss=0;
 const curve=[100];
 trades.forEach(t=>{
  equity*=1+t.net/100;
  peak=Math.max(peak,equity);
  maxDD=Math.max(maxDD,(peak-equity)/peak*100);
  curve.push(equity);
  if(t.net>0){wins++;gain+=t.net;}else loss+=Math.abs(t.net);
 });
 return {
  count:trades.length,
  win:trades.length?wins/trades.length*100:0,
  ret:equity-100,
  pf:loss?gain/loss:(gain?Infinity:0),
  dd:maxDD,
  expectancy:trades.length?trades.reduce((a,t)=>a+t.net,0)/trades.length:0,
  curve
 };
}
function draw(curve){
 const c=$("wfEquity");if(!c)return;
 const w=Math.max(300,c.clientWidth),h=Math.max(100,c.clientHeight),d=devicePixelRatio||1;
 c.width=w*d;c.height=h*d;
 const x=c.getContext("2d");x.setTransform(d,0,0,d,0,0);
 x.clearRect(0,0,w,h);
 if(curve.length<2)return;
 const min=Math.min(...curve),max=Math.max(...curve),range=max-min||1;
 x.strokeStyle="#269c76";x.lineWidth=2;x.beginPath();
 curve.forEach((v,i)=>{
  const px=8+i*(w-16)/(curve.length-1),py=h-10-(v-min)/range*(h-20);
  if(i===0)x.moveTo(px,py);else x.lineTo(px,py);
 });
 x.stroke();
}
async function run(){
 if(busy)return;busy=true;$("wfRun").disabled=true;
 $("wfStatus").textContent="Downloading historical candles…";
 try{
  const symbol=$("wfSymbol").value,interval=$("wfInterval").value;
  const horizon=+$("wfHorizon").value;
  const fee=Math.max(0,+$("wfFee").value||0);
  const slip=Math.max(0,+$("wfSlip").value||0);
  const url=api+"?symbol="+symbol+"&interval="+interval+"&limit=1000";
  const response=await fetch(url,{cache:"no-store"});
  if(!response.ok)throw Error("Binance HTTP "+response.status);
  const raw=await response.json();
  if(!Array.isArray(raw)||raw.length<100)throw Error("Insufficient candle history");
  const rows=raw.map(k=>({o:+k[1],h:+k[2],l:+k[3],c:+k[4]}));
  const all=calculate(rows,horizon,fee,slip);
  const m=metrics(all);
  $("wfTrades").textContent=m.count;
  $("wfWin").textContent=m.win.toFixed(2)+"%";
  $("wfReturn").textContent=fmt(m.ret);
  $("wfPF").textContent=Number.isFinite(m.pf)?m.pf.toFixed(2):"∞";
  $("wfDD").textContent=m.dd.toFixed(2)+"%";
  $("wfExpectancy").textContent=fmt(m.expectancy);
  const periods=[];
  for(let j=0;j<3;j++){
   const start=Math.floor(all.length*j/3),end=Math.floor(all.length*(j+1)/3);
   const part=all.slice(start,end),v=metrics(part);
   periods.push({label:["Earlier","Middle","Recent"][j],v});
  }
  $("wfPeriods").innerHTML=periods.map(x=>`<tr><td>${x.label}</td><td>${x.v.count}</td><td>${x.v.win.toFixed(1)}%</td><td>${fmt(x.v.ret)}</td><td>${Number.isFinite(x.v.pf)?x.v.pf.toFixed(2):"∞"}</td></tr>`).join("");
  draw(m.curve);
  $("wfStatus").textContent="Completed "+symbol+" · "+interval+" · "+rows.length+" candles · "+new Date().toLocaleTimeString()+". Three chronological segments are descriptive, not independent validation.";
 }catch(e){$("wfStatus").textContent="Backtest error: "+e.message;}
 finally{busy=false;$("wfRun").disabled=false;}
}
function init(){
 if(!$("wfRun"))return;
 $("wfRun").addEventListener("click",run);
}
if(document.readyState==="loading")document.addEventListener("DOMContentLoaded",init);else init();
})();
</script>
'''
    s=s.replace("</body>",js+"\n</body>",1)

p.write_text(s)
print("Walk-forward backtesting engine installed.")
