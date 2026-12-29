from pathlib import Path

p=Path("index.html")
s=p.read_text()

if 'id="aiTradePlanBuilderPro"' not in s:
    section=r'''
<section class="card" id="aiTradePlanBuilderPro">
<style>
#aiTradePlanBuilderPro .tp-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(145px,1fr));gap:10px}
#aiTradePlanBuilderPro .tp-box{border:1px solid var(--border,#ccc);border-radius:11px;padding:12px;margin:10px 0}
#aiTradePlanBuilderPro input,#aiTradePlanBuilderPro select{width:100%;max-width:100%;box-sizing:border-box}
#aiTradePlanBuilderPro .tp-muted{font-size:12px;opacity:.75;line-height:1.5}
#aiTradePlanBuilderPro .tp-good{color:#16a34a}#aiTradePlanBuilderPro .tp-bad{color:#dc2626}
#aiTradePlanBuilderPro button{margin:4px}
</style>
<div class="row" style="justify-content:space-between;align-items:center;flex-wrap:wrap">
 <div><h2>AI Trade Plan Builder PRO</h2><div class="tp-muted">Plan first. Risk second. Trade only after review.</div></div>
 <span class="badge">PAPER / PLANNING ONLY</span>
</div>
<div class="tp-box">
 <h3>1. Setup details</h3>
 <div class="tp-grid">
  <label>Symbol<input id="tpSymbol" value="BTCUSDT" maxlength="24"></label>
  <label>Direction<select id="tpSide"><option value="LONG">CALL / LONG</option><option value="SHORT">PUT / SHORT</option></select></label>
  <label>Timeframe<select id="tpTf"><option>5m</option><option selected>15m</option><option>30m</option><option>1h</option><option>4h</option><option>1d</option></select></label>
  <label>Account capital<input id="tpCapital" type="number" min="0" value="10000"></label>
  <label>Risk per trade (%)<input id="tpRisk" type="number" min="0.1" max="5" step="0.1" value="1"></label>
  <label>Entry price<input id="tpEntry" type="number" min="0" step="any" placeholder="Entry"></label>
  <label>Stop-loss price<input id="tpStop" type="number" min="0" step="any" placeholder="Stop loss"></label>
  <label>Target 1<input id="tpTarget1" type="number" min="0" step="any" placeholder="Target 1"></label>
  <label>Target 2<input id="tpTarget2" type="number" min="0" step="any" placeholder="Target 2"></label>
  <label>Estimated fees (%) round trip<input id="tpFees" type="number" min="0" max="5" step="0.01" value="0.2"></label>
 </div>
 <button class="btn" id="tpCalculate">Calculate trade plan</button>
 <button class="btn" id="tpSave">Save plan</button>
 <div id="tpResult" class="tp-box tp-muted" aria-live="polite">Enter your setup details to calculate the plan.</div>
</div>
<div class="tp-box">
 <h3>2. Pre-trade safety checklist</h3>
 <div id="tpChecklist"></div>
 <div id="tpReadiness" class="tp-muted">Complete the checklist before considering a setup.</div>
</div>
<div class="tp-box">
 <h3>3. Saved trade plans</h3>
 <div class="tp-muted">Plans are saved only in this browser on this device.</div>
 <div id="tpSaved"></div>
 <button class="btn" id="tpExport">Export plans CSV</button>
</div>
<div class="tp-muted">Calculations are estimates. They exclude funding, taxes, liquidity, exchange rules, leverage and execution gaps. A plan is not an order or a recommendation.</div>
</section>
'''
    js=r'''
<script id="tradePlanBuilderEngine">
(()=>{
'use strict';
const $=id=>document.getElementById(id);
const KEY='atbp_trade_plans_v1';
const checks=[
 'Market data is fresh and the exchange source is understood.',
 'Higher timeframe trend has been reviewed.',
 'Entry reason and invalidation level are clear.',
 'Stop-loss is placed beyond the setup invalidation point.',
 'Position risk is within my account risk limit.',
 'There is no major event or unusual volatility I have ignored.',
 'I accept the planned loss without moving the stop further away.'
];
let plans=[],lastPlan=null;
try{plans=JSON.parse(localStorage.getItem(KEY)||'[]');if(!Array.isArray(plans))plans=[]}catch(e){plans=[]}
function val(id){return Number($(id).value)}
function esc(x){return String(x??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]))}
function calculate(){
 const symbol=$('tpSymbol').value.trim().toUpperCase();
 const side=$('tpSide').value,tf=$('tpTf').value;
 const capital=val('tpCapital'),risk=val('tpRisk'),entry=val('tpEntry'),stop=val('tpStop');
 const t1=val('tpTarget1'),t2=val('tpTarget2'),fees=val('tpFees');
 if(!symbol||symbol.length>24||!(capital>0&&risk>0&&risk<=5&&entry>0&&stop>0&&t1>0&&t2>0&&fees>=0&&fees<=5)){
  $('tpResult').textContent='Please enter valid positive values. Risk must be between 0 and 5%, and fees between 0 and 5%.';
  lastPlan=null;return null;
 }
 const valid=side==='LONG'?(stop<entry&&t1>entry&&t2>=t1):(stop>entry&&t1<entry&&t2<=t1);
 if(!valid){$('tpResult').textContent='Price levels do not match the selected direction. LONG: stop below entry and targets above. SHORT: stop above entry and targets below.';lastPlan=null;return null}
 const distance=Math.abs(entry-stop);
 const riskAmount=capital*risk/100;
 const qty=riskAmount/distance;
 const notional=qty*entry;
 const feeCost=notional*fees/100;
 const stopLoss=riskAmount+feeCost;
 const rr1=Math.abs(t1-entry)/distance;
 const rr2=Math.abs(t2-entry)/distance;
 const net1=qty*Math.abs(t1-entry)-feeCost;
 const net2=qty*Math.abs(t2-entry)-feeCost;
 const plan={id:Date.now(),created:new Date().toISOString(),symbol,side,tf,capital,risk,entry,stop,t1,t2,fees,riskAmount,qty,notional,feeCost,stopLoss,rr1,rr2,net1,net2};
 lastPlan=plan;
 $('tpResult').innerHTML=`
 <div class="tp-grid">
 <div><span class="tp-muted">Risk budget</span><h3>${riskAmount.toFixed(2)}</h3></div>
 <div><span class="tp-muted">Estimated quantity</span><h3>${qty.toFixed(8)}</h3></div>
 <div><span class="tp-muted">Position value</span><h3>${notional.toFixed(2)}</h3></div>
 <div><span class="tp-muted">Estimated stop loss incl. fees</span><h3>${stopLoss.toFixed(2)}</h3></div>
 <div><span class="tp-muted">Target 1 R:R</span><h3>${rr1.toFixed(2)}R</h3></div>
 <div><span class="tp-muted">Target 2 R:R</span><h3>${rr2.toFixed(2)}R</h3></div>
 </div>
 <p>Estimated net at target 1: <strong>${net1.toFixed(2)}</strong></p>
 <p>Estimated net at target 2: <strong>${net2.toFixed(2)}</strong></p>
 <p class="tp-muted">Fee estimate uses entry notional for both sides as a simplified approximation. Actual fees may differ. Stop loss is not guaranteed at the specified price.</p>`;
 return plan;
}
function renderChecks(){
 $('tpChecklist').innerHTML=checks.map((x,i)=>`<label style="display:block;margin:9px 0"><input type="checkbox" data-tpc="${i}"> ${x}</label>`).join('');
 updateReadiness();
}
function updateReadiness(){
 const all=[...$('tpChecklist').querySelectorAll('[data-tpc]')];
 const n=all.filter(x=>x.checked).length;
 $('tpReadiness').textContent=`Checklist: ${n}/${checks.length} completed. ${n===checks.length?'All checks completed. This still does not guarantee a safe or profitable trade.':'Review the remaining items before considering the setup.'}`;
 $('tpReadiness').className='tp-muted '+(n===checks.length?'tp-good':'');
}
function save(){
 const plan=calculate();if(!plan)return;
 const all=[...$('tpChecklist').querySelectorAll('[data-tpc]')];
 plan.checksCompleted=all.filter(x=>x.checked).length;
 plans.unshift(plan);plans=plans.slice(0,300);
 localStorage.setItem(KEY,JSON.stringify(plans));
 renderSaved();
 $('tpSave').textContent='Saved!';
 setTimeout(()=>$('tpSave').textContent='Save plan',1200);
}
function renderSaved(){
 if(!plans.length){$('tpSaved').textContent='No saved plans yet.';return}
 $('tpSaved').innerHTML=plans.slice(0,30).map((p,i)=>`<div class="tp-box"><strong>${esc(p.symbol)} · ${esc(p.side)} · ${esc(p.tf)}</strong><div class="tp-muted">${new Date(p.created).toLocaleString()} · Entry ${Number(p.entry).toPrecision(8)} · Stop ${Number(p.stop).toPrecision(8)} · T1 ${Number(p.t1).toPrecision(8)} · Risk ${Number(p.riskAmount).toFixed(2)} · ${p.checksCompleted||0}/${checks.length} checks</div><button class="btn" data-load="${i}">Load plan</button><button class="btn" data-delete="${i}">Delete</button></div>`).join('');
}
function load(i){
 const p=plans[i];if(!p)return;
 for(const [id,v] of Object.entries({tpSymbol:p.symbol,tpSide:p.side,tpTf:p.tf,tpCapital:p.capital,tpRisk:p.risk,tpEntry:p.entry,tpStop:p.stop,tpTarget1:p.t1,tpTarget2:p.t2,tpFees:p.fees}))$(id).value=v;
 calculate();window.document.getElementById('aiTradePlanBuilderPro').scrollIntoView({behavior:'smooth'});
}
function csv(){
 const fields=['created','symbol','side','tf','capital','risk','entry','stop','t1','t2','riskAmount','qty','notional','rr1','rr2','net1','net2','checksCompleted'];
 const lines=[fields.join(',')];
 for(const p of plans)lines.push(fields.map(k=>'"'+String(p[k]??'').replace(/"/g,'""')+'"').join(','));
 const blob=new Blob([lines.join('\n')],{type:'text/csv;charset=utf-8'});
 const url=URL.createObjectURL(blob),a=document.createElement('a');
 a.href=url;a.download='ai-trade-plans.csv';a.click();URL.revokeObjectURL(url);
}
$('tpCalculate').addEventListener('click',calculate);
$('tpSave').addEventListener('click',save);
$('tpChecklist').addEventListener('change',updateReadiness);
$('tpExport').addEventListener('click',csv);
$('tpSaved').addEventListener('click',e=>{
 const loadBtn=e.target.closest('[data-load]'),del=e.target.closest('[data-delete]');
 if(loadBtn)load(Number(loadBtn.dataset.load));
 if(del){plans.splice(Number(del.dataset.delete),1);localStorage.setItem(KEY,JSON.stringify(plans));renderSaved()}
});
renderChecks();renderSaved();
})();
</script>
'''
    if '</body>' not in s:
        raise SystemExit('Closing body tag missing; no changes made.')
    s=s.replace('</body>',section+js+'\n</body>',1)
    p.write_text(s)

print("Trade Plan Builder PRO installed.")
