from pathlib import Path

p=Path("index.html")
s=p.read_text()

if 'id="aiGuidedDashboardPro"' not in s:
    section=r'''
<section class="card" id="aiGuidedDashboardPro">
<style>
#aiGuidedDashboardPro .gd-card{border:1px solid var(--border,#ddd);border-radius:12px;padding:13px;margin:10px 0}
#aiGuidedDashboardPro .gd-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:10px}
#aiGuidedDashboardPro .gd-muted{font-size:13px;opacity:.78;line-height:1.6}
#aiGuidedDashboardPro input,#aiGuidedDashboardPro select{max-width:100%;padding:9px;border-radius:8px;border:1px solid var(--border,#aaa);background:transparent;color:inherit}
#aiGuidedDashboardPro .gd-highlight{outline:2px solid var(--accent,#4788d8);outline-offset:3px}
#aiGuidedDashboardPro .gd-help{border:1px solid var(--border,#aaa);border-radius:50%;width:25px;height:25px;display:inline-grid;place-items:center;cursor:pointer}
#aiGuidedDashboardPro .gd-step{font-weight:700;margin-bottom:5px}
</style>
<div class="row" style="justify-content:space-between;align-items:center;flex-wrap:wrap;gap:10px">
 <div><h2>AI Guided Dashboard PRO</h2><div class="gd-muted">Your personal guide to understanding every trading decision</div></div>
 <select id="gdLanguage"><option value="hi">हिंदी + English</option><option value="en">English</option></select>
</div>
<div class="gd-card">
 <h3 id="gdWelcomeTitle">आइए, अपना dashboard समझते हैं!</h3>
 <p id="gdWelcomeText">यह guided mode आपको बताता है कि कौन-सा section क्या करता है और उसे कैसे इस्तेमाल करना है।</p>
 <div class="row" style="gap:8px;flex-wrap:wrap">
  <button class="btn" id="gdStart">Start guided tour</button>
  <button class="btn" id="gdNext" disabled>Next step</button>
  <button class="btn" id="gdStop" disabled>End tour</button>
 </div>
 <div id="gdTourStatus" class="gd-muted" style="margin-top:10px">Tour शुरू करने के लिए button दबाएँ।</div>
</div>
<div class="gd-card">
 <h3>Dashboard sections — आसान भाषा में</h3>
 <div class="gd-grid" id="gdModules"></div>
</div>
<div class="gd-card">
 <h3>CALL / PUT / WAIT — Example समझें</h3>
 <div class="gd-grid">
  <div class="gd-card"><strong>CALL example</strong><p>Price EMA20 के ऊपर है, EMA20 EMA50 से ऊपर है और RSI 55 है। ये bullish conditions हो सकती हैं।</p><span class="gd-muted">लेकिन entry से पहले stop-loss और timeframe confirm करें।</span></div>
  <div class="gd-card"><strong>PUT example</strong><p>Price EMA20 के नीचे है, EMA20 EMA50 से नीचे है और RSI 42 है। ये bearish conditions हो सकती हैं।</p><span class="gd-muted">यह भी guaranteed downward movement नहीं है।</span></div>
  <div class="gd-card"><strong>WAIT example</strong><p>5m bullish है, लेकिन 1h bearish है और volume कमजोर है। Setup में disagreement है।</p><span class="gd-muted">अभी trade न करना बेहतर हो सकता है।</span></div>
 </div>
</div>
<div class="gd-card">
 <h3>Position Size Calculator</h3>
 <p class="gd-muted">यह calculator बताता है कि तय risk के अनुसार कितनी position value रखी जा सकती है। यह order place नहीं करता।</p>
 <div class="gd-grid">
  <label>Account capital
   <input id="gdCapital" type="number" min="1" value="10000">
  </label>
  <label>Risk per trade (%)
   <input id="gdRisk" type="number" min="0.01" max="10" step="0.1" value="1">
  </label>
  <label>Entry price
   <input id="gdEntry" type="number" min="0.00000001" step="any" value="100">
  </label>
  <label>Stop-loss price
   <input id="gdStop" type="number" min="0.00000001" step="any" value="98">
  </label>
 </div>
 <button class="btn" id="gdCalculate" style="margin-top:12px">Calculate position size</button>
 <div id="gdResult" class="gd-card" aria-live="polite">Values enter करके calculate करें।</div>
</div>
<div class="gd-card">
 <h3>Trading शब्दों का आसान अर्थ</h3>
 <details><summary>Entry Price</summary><p>वह अनुमानित price जहाँ trade शुरू करने की योजना है।</p></details>
 <details><summary>Stop Loss</summary><p>वह price जहाँ trade गलत होने पर नुकसान सीमित करने के लिए exit की योजना होती है। Actual execution अलग हो सकता है।</p></details>
 <details><summary>Take Profit</summary><p>वह price जहाँ planned profit लेने की योजना होती है।</p></details>
 <details><summary>Risk / Reward</summary><p>संभावित नुकसान की तुलना में संभावित लाभ। उदाहरण: 1:2 में ₹100 planned risk के बदले ₹200 potential reward।</p></details>
 <details><summary>Drawdown</summary><p>Account की पिछली highest value से आई गिरावट।</p></details>
 <details><summary>Paper Trading</summary><p>वास्तविक पैसे के बिना trading का अभ्यास।</p></details>
</div>
<div class="gd-card">
 <h3>हर trade से पहले 5 सवाल</h3>
 <ol>
  <li>क्या data fresh और reliable है?</li>
  <li>क्या trend और timeframe एक-दूसरे से सहमत हैं?</li>
  <li>क्या मुझे entry और stop-loss पता है?</li>
  <li>क्या मैं संभावित नुकसान सह सकता हूँ?</li>
  <li>क्या यह tested setup है या सिर्फ जल्दबाजी?</li>
 </ol>
 <strong>इनमें से किसी का जवाब नहीं है तो WAIT करें।</strong>
</div>
<div class="gd-muted">Educational tool only. AI scores are not guaranteed probabilities. Calculator excludes fees, slippage, leverage, funding and minimum order constraints. Start with paper trading.</div>
</section>
'''
    js=r'''
<script id="guidedDashboardEngine">
(()=>{
'use strict';
const root=document.getElementById('aiGuidedDashboardPro');
if(!root)return;
const $=id=>document.getElementById(id);
const modules=[
 {id:'aiUnifiedCommandCenterPro',hi:'Unified Intelligence',en:'Unified Intelligence',desc:'सभी cloud modules का एक overview। यहाँ data availability और signals की स्थिति देखें।',enDesc:'One overview of cloud modules, data availability and signals.'},
 {id:'aiOpportunityScanner',hi:'Opportunity Scanner',en:'Opportunity Scanner',desc:'यह coins में technical setups खोजता है। हर result trade signal नहीं होता।',enDesc:'Finds technical setups across coins. Not every result is a trade.'},
 {id:'aiMtfTradeSetup',hi:'MTF Trade Setup',en:'MTF Trade Setup',desc:'अलग-अलग timeframe की trend direction compare करें।',enDesc:'Compare trend direction across multiple timeframes.'},
 {id:'aiSignalCalibration',hi:'Signal Calibration',en:'Signal Calibration',desc:'Historical outcomes से score और actual win rate का संबंध समझें।',enDesc:'Compare historical scores with observed outcomes.'},
 {id:'aiPortfolioRiskPro',hi:'Portfolio Risk',en:'Portfolio Risk',desc:'Paper trades, position exposure और simulated risk देखें।',enDesc:'Review paper trades, exposure and simulated risk.'},
 {id:'aiWalkForwardPro',hi:'Walk-forward Backtest',en:'Walk-forward Backtest',desc:'Historical periods पर strategy का प्रदर्शन जाँचें।',enDesc:'Evaluate strategy performance across historical periods.'},
 {id:'aiStrategyOptimizerPro',hi:'Strategy Optimizer',en:'Strategy Optimizer',desc:'अलग-अलग parameter combinations compare करें।',enDesc:'Compare different strategy parameter combinations.'},
 {id:'aiMonteCarloRiskLab',hi:'Monte Carlo Risk Lab',en:'Monte Carlo Risk Lab',desc:'Randomized trade sequences से drawdown scenarios समझें।',enDesc:'Explore drawdown scenarios using randomized trade sequences.'},
 {id:'aiObjectiveOutcomeValidator',hi:'Outcome Validator',en:'Outcome Validator',desc:'Historical candles के आधार पर पुराने signals का outcome जाँचें।',enDesc:'Evaluate historical signals using candle data.'},
 {id:'aiSignalLifecyclePro',hi:'Signal Lifecycle',en:'Signal Lifecycle',desc:'Signals को active, expired और resolved states में track करें।',enDesc:'Track signals through active, expired and resolved states.'},
 {id:'aiBeginnerAcademyPro',hi:'Beginner Academy',en:'Beginner Academy',desc:'Indicators, risk और trading terminology सीखें।',enDesc:'Learn indicators, risk and trading terminology.'}
];
let lang='hi',steps=[],index=0;
const esc=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
function renderModules(){
 $('gdModules').innerHTML=modules.map(m=>{
  const exists=!!document.getElementById(m.id);
  return `<div class="gd-card"><div class="row" style="justify-content:space-between"><strong>${esc(lang==='hi'?m.hi:m.en)}</strong><span class="gd-help" title="${esc(lang==='hi'?m.desc:m.enDesc)}">?</span></div><p class="gd-muted">${esc(lang==='hi'?m.desc:m.enDesc)}</p><div class="gd-muted">${exists?'● Section available':'○ Section not found on this page'}</div><button class="btn" data-jump="${esc(m.id)}" ${exists?'':'disabled'}>Open section</button></div>`;
 }).join('');
}
function finish(){
 root.querySelectorAll('.gd-highlight').forEach(x=>x.classList.remove('gd-highlight'));
 $('gdNext').disabled=true;$('gdStop').disabled=true;
 $('gdTourStatus').textContent=lang==='hi'?'Tour पूरा हुआ! अब sections खुद explore करें।':'Tour completed! Explore the sections.';
}
function show(){
 root.querySelectorAll('.gd-highlight').forEach(x=>x.classList.remove('gd-highlight'));
 const m=steps[index];
 if(!m){finish();return}
 const el=document.getElementById(m.id);
 if(el){el.classList.add('gd-highlight');el.scrollIntoView({behavior:'smooth',block:'center'})}
 $('gdTourStatus').textContent=`${index+1}/${steps.length} · ${lang==='hi'?m.hi:m.en} — ${lang==='hi'?m.desc:m.enDesc}`;
 $('gdNext').disabled=false;$('gdStop').disabled=false;
}
$('gdStart').addEventListener('click',()=>{
 steps=modules.filter(m=>document.getElementById(m.id));index=0;
 if(!steps.length){$('gdTourStatus').textContent='No supported sections found on this page.';return}
 show();
});
$('gdNext').addEventListener('click',()=>{index++;if(index>=steps.length)finish();else show()});
$('gdStop').addEventListener('click',finish);
$('gdLanguage').addEventListener('change',e=>{
 lang=e.target.value;
 $('gdWelcomeTitle').textContent=lang==='hi'?'आइए, अपना dashboard समझते हैं!':'Let us understand your dashboard!';
 $('gdWelcomeText').textContent=lang==='hi'?'यह guided mode आपको बताता है कि कौन-सा section क्या करता है और उसे कैसे इस्तेमाल करना है।':'This guided mode explains what each section does and how to use it.';
 renderModules();
 if(steps.length&&index<steps.length)show();
});
$('gdModules').addEventListener('click',e=>{
 const b=e.target.closest('[data-jump]');if(!b)return;
 const el=document.getElementById(b.dataset.jump);
 if(el)el.scrollIntoView({behavior:'smooth',block:'start'});
});
$('gdCalculate').addEventListener('click',()=>{
 const capital=Number($('gdCapital').value);
 const risk=Number($('gdRisk').value);
 const entry=Number($('gdEntry').value);
 const stop=Number($('gdStop').value);
 const distance=Math.abs(entry-stop);
 if(!(capital>0&&risk>0&&risk<=10&&entry>0&&stop>0&&distance>0&&distance<entry)){
  $('gdResult').textContent='Please enter valid capital, risk, entry and stop-loss values. Stop-loss must be different from entry.';
  return;
 }
 const riskMoney=capital*risk/100;
 const position=riskMoney/(distance/entry);
 const quantity=position/entry;
 $('gdResult').innerHTML=`<strong>Planned risk:</strong> ${riskMoney.toFixed(2)}<br><strong>Stop distance:</strong> ${(distance/entry*100).toFixed(2)}%<br><strong>Approximate position value:</strong> ${position.toFixed(2)}<br><strong>Approximate quantity:</strong> ${quantity.toFixed(8)}<p class="gd-muted">यह simplified calculation है। Fees, slippage, leverage, lot size और execution gap से actual loss अलग हो सकता है।</p>`;
});
renderModules();
})();
</script>
'''
    if '</body>' not in s:
        raise SystemExit('Closing body tag missing; no changes made.')
    s=s.replace('</body>',section+js+'\n</body>',1)
    p.write_text(s)

print("Guided Dashboard PRO installed.")
