from pathlib import Path

p=Path("index.html")
s=p.read_text()

if 'id="aiPortfolioRiskPro"' not in s:
    section=r'''
<section class="card" id="aiPortfolioRiskPro">
<h2>AI Portfolio Risk & Trade Simulation PRO</h2>
<div class="controls">
<label>Virtual Capital <input id="riskCapital" type="number" min="100" value="10000"></label>
<label>Risk per Trade % <input id="riskPercent" type="number" min="0.1" max="5" step="0.1" value="1"></label>
<label>Max Open Trades <input id="riskMaxTrades" type="number" min="1" max="20" value="5"></label>
<button id="riskRun">Run Paper Simulation</button>
</div>
<div class="grid">
<div class="metric"><small>Virtual Equity</small><strong id="riskEquity">$10,000</strong></div>
<div class="metric"><small>Open Positions</small><strong id="riskOpen">0</strong></div>
<div class="metric"><small>Capital At Risk</small><strong id="riskExposure">$0</strong></div>
<div class="metric"><small>Portfolio Drawdown</small><strong id="riskDrawdown">0%</strong></div>
</div>
<div class="tablewrap">
<table>
<thead><tr><th>Symbol</th><th>Side</th><th>Entry</th><th>Stop</th><th>Target</th><th>Quantity</th><th>Risk</th><th>Status</th></tr></thead>
<tbody id="riskTrades"><tr><td colspan="8">No simulated trades.</td></tr></tbody>
</table>
</div>
<small id="riskStatus">Paper-only simulation. No exchange orders.</small>
</section>
'''
    s=s.replace("</body>",section+"\n</body>",1)

if "ATBP_PORTFOLIO_RISK_PRO" not in s:
    js=r'''
<script id="ATBP_PORTFOLIO_RISK_PRO">
(()=>{
"use strict";
const $=id=>document.getElementById(id);
const KEY="atbp_portfolio_risk_pro_v1";
const fmt=n=>"$"+Number(n||0).toLocaleString(undefined,{maximumFractionDigits:2});
const read=()=>{
 try{return JSON.parse(localStorage.getItem(KEY))||{trades:[],peak:10000,capital:10000};}
 catch{return {trades:[],peak:10000,capital:10000};}
};
let state=read();
const save=()=>localStorage.setItem(KEY,JSON.stringify(state));
function render(){
 const capital=Number($("riskCapital").value)||state.capital||10000;
 const open=state.trades.filter(t=>t.status==="OPEN");
 const closed=state.trades.filter(t=>t.status!=="OPEN");
 const pnl=closed.reduce((a,t)=>a+(t.pnl||0),0);
 const equity=capital+pnl+open.reduce((a,t)=>a+(t.unrealized||0),0);
 state.peak=Math.max(state.peak||equity,equity);
 const exposure=open.reduce((a,t)=>a+t.risk,0);
 $("riskEquity").textContent=fmt(equity);
 $("riskOpen").textContent=open.length;
 $("riskExposure").textContent=fmt(exposure);
 $("riskDrawdown").textContent=(state.peak?Math.max(0,(state.peak-equity)/state.peak*100):0).toFixed(2)+"%";
 $("riskTrades").innerHTML=state.trades.slice().reverse().slice(0,50).map(t=>`<tr>
<td>${t.symbol}</td><td>${t.side}</td><td>${t.entry.toPrecision(7)}</td>
<td>${t.stop.toPrecision(7)}</td><td>${t.target.toPrecision(7)}</td>
<td>${t.qty.toFixed(5)}</td><td>${fmt(t.risk)}</td><td>${t.status}${t.pnl!==undefined?" · "+fmt(t.pnl):""}</td>
</tr>`).join("")||'<tr><td colspan="8">No simulated trades.</td></tr>';
 save();
}
async function run(){
 const btn=$("riskRun");
 if(btn.dataset.busy==="1")return;
 btn.dataset.busy="1";
 try{
  const capital=Math.max(100,Number($("riskCapital").value)||10000);
  const riskPct=Math.min(5,Math.max(.1,Number($("riskPercent").value)||1))/100;
  const maxTrades=Math.min(20,Math.max(1,Number($("riskMaxTrades").value)||5));
  state.capital=capital;
  const existing=state.trades.filter(t=>t.status==="OPEN");
  if(existing.length>=maxTrades){$("riskStatus").textContent="Open-trade limit reached.";return;}
  const source=document.querySelectorAll("#oppRows tr[data-symbol]");
  if(!source.length){$("riskStatus").textContent="Run the opportunity scanner first.";return;}
  const candidates=[...source].slice(0,20).map(tr=>{
   const cells=tr.querySelectorAll("td");
   return {symbol:tr.dataset.symbol,setup:cells[7]?.textContent||"",score:parseFloat(cells[6]?.textContent)||0};
  }).filter(x=>/CALL|PUT/.test(x.setup)&&x.score>=45);
  let added=0;
  for(const c of candidates){
   if(existing.length+added>=maxTrades)break;
   if(state.trades.some(t=>t.symbol===c.symbol&&t.status==="OPEN"))continue;
   try{
    const response=await fetch("https://api.binance.com/api/v3/klines?symbol="+c.symbol+"&interval=15m&limit=60",{cache:"no-store"});
    if(!response.ok)continue;
    const raw=await response.json();
    if(!Array.isArray(raw)||raw.length<30)continue;
    const rows=raw.map(k=>({h:+k[2],l:+k[3],c:+k[4]}));
    const entry=rows.at(-1).c;
    const tr=[];
    for(let i=1;i<rows.length;i++){
     const r=rows[i],prev=rows[i-1].c;
     tr.push(Math.max(r.h-r.l,Math.abs(r.h-prev),Math.abs(r.l-prev)));
    }
    const atr=tr.slice(-14).reduce((a,b)=>a+b,0)/14;
    const side=c.setup.includes("CALL")?"CALL":"PUT";
    const distance=Math.max(atr*1.5,entry*.001);
    const riskCash=capital*riskPct;
    const qty=riskCash/distance;
    const stop=entry+(side==="CALL"?-distance:distance);
    const target=entry+(side==="CALL"?distance*2:-distance*2);
    state.trades.push({id:Date.now()+"-"+c.symbol,symbol:c.symbol,side,entry,stop,target,qty,risk:riskCash,status:"OPEN",created:new Date().toISOString(),unrealized:0});
    added++;
   }catch{}
  }
  if(!added)$("riskStatus").textContent="No eligible fresh paper setups found. No trade opened.";
  else $("riskStatus").textContent=added+" paper positions simulated. Prices are reference estimates.";
  render();
 }finally{btn.dataset.busy="0";}
}
async function update(){
 const open=state.trades.filter(t=>t.status==="OPEN");
 for(const t of open){
  try{
   const r=await fetch("https://api.binance.com/api/v3/ticker/price?symbol="+t.symbol,{cache:"no-store"});
   if(!r.ok)continue;
   const data=await r.json(),price=+data.price;
   const move=t.side==="CALL"?price-t.entry:t.entry-price;
   t.unrealized=move*t.qty;
   if(t.side==="CALL"?(price<=t.stop||price>=t.target):(price>=t.stop||price<=t.target)){
    t.status=price===t.entry?"CLOSED":((t.side==="CALL"&&price>=t.target)||(t.side==="PUT"&&price<=t.target)?"TARGET HIT":"STOP HIT");
    t.exit=price;
    t.pnl=t.unrealized;
    delete t.unrealized;
   }
  }catch{}
 }
 render();
}
function init(){
 if(!$("riskRun"))return;
 $("riskRun").addEventListener("click",run);
 $("riskCapital").addEventListener("change",render);
 render();
 update();
 setInterval(()=>{if(!document.hidden)update();},30000);
}
if(document.readyState==="loading")document.addEventListener("DOMContentLoaded",init);else init();
})();
</script>
'''
    s=s.replace("</body>",js+"\n</body>",1)

p.write_text(s)
print("Portfolio risk simulation installed.")
