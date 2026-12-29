from pathlib import Path

p=Path("index.html")
s=p.read_text()

if 'id="aiMonteCarloRiskLab"' not in s:
    section=r'''
<section class="card" id="aiMonteCarloRiskLab">
 <h2>AI Strategy Robustness & Monte Carlo Risk Lab PRO</h2>
 <div class="muted">Trade-sequence randomization · Drawdown distribution · Capital survival simulation</div>
 <div class="controls" style="display:flex;gap:10px;flex-wrap:wrap;margin:12px 0">
  <label>Starting capital <input id="mcCapital" type="number" min="100" value="10000"></label>
  <label>Risk per trade % <input id="mcRisk" type="number" min="0.1" max="10" step="0.1" value="1"></label>
  <label>Simulations <select id="mcRuns"><option>500</option><option selected>1000</option><option>2500</option><option>5000</option></select></label>
  <label>Trades per simulation <select id="mcTrades"><option>50</option><option selected>100</option><option>200</option><option>300</option></select></label>
  <button class="btn" id="mcRun">Run Monte Carlo</button>
 </div>
 <div class="grid" style="grid-template-columns:repeat(auto-fit,minmax(140px,1fr));gap:10px">
  <div class="metric"><div class="muted">Median return</div><strong id="mcMedian">—</strong></div>
  <div class="metric"><div class="muted">95th percentile DD</div><strong id="mcDD">—</strong></div>
  <div class="metric"><div class="muted">Ruin probability</div><strong id="mcRuin">—</strong></div>
  <div class="metric"><div class="muted">Median ending equity</div><strong id="mcEquity">—</strong></div>
  <div class="metric"><div class="muted">Worst losing streak</div><strong id="mcStreak">—</strong></div>
 </div>
 <div id="mcStatus" class="muted" style="margin:12px 0">Run a completed backtest first or load historical outcomes.</div>
 <div class="card" style="margin:12px 0">
  <h3>Drawdown distribution</h3>
  <div id="mcDistribution" class="muted">No simulation results yet.</div>
 </div>
 <div class="card" style="margin:12px 0">
  <h3>Risk interpretation</h3>
  <div id="mcInterpretation" class="muted">Simulation results will appear here.</div>
 </div>
 <div class="muted" style="font-size:12px">Monte Carlo output is conditional on the supplied historical trade returns. Randomized sequences do not predict future markets and cannot eliminate selection bias, regime changes, or execution costs.</div>
</section>
'''
    js=r'''
<script id="monteCarloRiskLabEngine">
(()=>{
'use strict';
const $=id=>document.getElementById(id);
const money=n=>Number(n).toLocaleString(undefined,{maximumFractionDigits:2});
let last=null;
function percentile(a,p){
 const x=[...a].sort((u,v)=>u-v);
 if(!x.length)return 0;
 const i=(x.length-1)*p,lo=Math.floor(i),hi=Math.ceil(i);
 return x[lo]+(x[hi]-x[lo])*(i-lo);
}
function readTrades(){
 const sources=[];
 try{if(Array.isArray(window.results))sources.push(window.results)}catch(e){}
 try{if(Array.isArray(window.backtestResults))sources.push(window.backtestResults)}catch(e){}
 try{if(Array.isArray(window.btResults))sources.push(window.btResults)}catch(e){}
 for(const a of sources){
  const out=a.map(x=>{
   const n=Number(x.returnPct??x.return??x.pnlPct??x.pnl_percent??x.profitPercent);
   return Number.isFinite(n)?n:null;
  }).filter(x=>x!==null&&Math.abs(x)<100);
  if(out.length>=5)return out;
 }
 for(const key of ['atbp_backtest_results','atbp_backtest_history','ai_backtest_results']){
  try{
   const v=JSON.parse(localStorage.getItem(key)||'null');
   const a=Array.isArray(v)?v:(v?.trades||v?.results||[]);
   const out=a.map(x=>Number(x.returnPct??x.return??x.pnlPct??x.pnl_percent)).filter(x=>Number.isFinite(x)&&Math.abs(x)<100);
   if(out.length>=5)return out;
  }catch(e){}
 }
 return [];
}
function simulate(returns,capital,risk,runs,count){
 const endings=[],drawdowns=[],streaks=[];
 let ruined=0;
 for(let n=0;n<runs;n++){
  let eq=capital,peak=capital,maxDD=0,streak=0,maxStreak=0;
  for(let i=0;i<count;i++){
   const r=returns[Math.floor(Math.random()*returns.length)];
   const fraction=Math.max(-0.95,Math.min(2,r/100));
   eq*=Math.max(0.0001,1+risk*fraction);
   peak=Math.max(peak,eq);
   maxDD=Math.max(maxDD,(peak-eq)/peak*100);
   if(r<0){streak++;maxStreak=Math.max(maxStreak,streak)}else streak=0;
   if(eq<capital*0.2)ruined++;
  }
  endings.push(eq);
  drawdowns.push(maxDD);
  streaks.push(maxStreak);
 }
 return {endings,drawdowns,streaks,ruin:ruined/(runs*count)*100};
}
function render(r){
 const ret=r.endings.map(x=>(x/r.capital-1)*100);
 const med=percentile(ret,.5),dd=percentile(r.drawdowns,.95);
 $('mcMedian').textContent=med.toFixed(2)+'%';
 $('mcDD').textContent=dd.toFixed(2)+'%';
 $('mcRuin').textContent=r.ruin.toFixed(3)+'%';
 $('mcEquity').textContent=money(percentile(r.endings,.5));
 $('mcStreak').textContent=String(Math.round(percentile(r.streaks,.95)));
 const bins=[0,5,10,15,20,30,40,50,100];
 const counts=bins.slice(0,-1).map((b,i)=>r.drawdowns.filter(x=>x>=b&&x<(bins[i+1])).length);
 $('mcDistribution').innerHTML=counts.map((v,i)=>`<div style="display:grid;grid-template-columns:90px 1fr 45px;gap:8px;align-items:center;margin:6px 0"><span>${bins[i]}–${bins[i+1]}%</span><div style="background:var(--border,#ddd);height:10px;border-radius:8px;overflow:hidden"><div style="height:100%;width:${100*v/Math.max(1,r.runs)}%;background:var(--accent,#4788d8)"></div></div><strong>${(v/r.runs*100).toFixed(1)}%</strong></div>`).join('');
 const note=dd>30?'High simulated drawdown exposure: reduce risk assumptions and investigate strategy stability.':dd>15?'Moderate-to-high drawdown exposure: test lower position risk and additional market regimes.':'Lower simulated drawdown in this sample; this is not a safety guarantee.';
 $('mcInterpretation').textContent=note+' Results depend on historical trade sample, costs, and chosen risk per trade.';
 $('mcStatus').textContent=`${r.runs.toLocaleString()} simulations · ${r.count} trades each · ${r.sample} historical observations · Bootstrap with replacement`;
}
function run(){
 const returns=readTrades();
 if(returns.length<5){
  $('mcStatus').textContent='At least 5 numeric historical trade returns are required. Run a backtest that exposes trade-level results first.';
  return;
 }
 const capital=Number($('mcCapital').value),risk=Number($('mcRisk').value)/100;
 const runs=Number($('mcRuns').value),count=Number($('mcTrades').value);
 if(!(capital>0&&risk>0&&risk<=.1)){ $('mcStatus').textContent='Enter valid capital and risk between 0.1% and 10%.';return}
 $('mcRun').disabled=true;
 $('mcStatus').textContent='Running simulations…';
 setTimeout(()=>{
  try{
   last={...simulate(returns,capital,risk,runs,count),capital,runs,count,sample:returns.length};
   render(last);
  }catch(e){$('mcStatus').textContent='Simulation error: '+e.message}
  finally{$('mcRun').disabled=false}
 },30);
}
$('mcRun').addEventListener('click',run);
})();
</script>
'''
    if '</body>' not in s:
        raise SystemExit('Closing body tag missing; no changes made.')
    s=s.replace('</body>',section+js+'\n</body>',1)
    p.write_text(s)

print("Monte Carlo Risk Lab installed.")
