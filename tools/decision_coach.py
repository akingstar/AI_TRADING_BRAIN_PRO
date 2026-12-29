from pathlib import Path

p=Path("index.html")
s=p.read_text()

if 'id="aiDecisionCoachPro"' not in s:
    section=r'''
<section class="card" id="aiDecisionCoachPro">
<style>
#aiDecisionCoachPro .dc-card{border:1px solid var(--border,#ddd);border-radius:12px;padding:13px;margin:10px 0}
#aiDecisionCoachPro .dc-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:10px}
#aiDecisionCoachPro .dc-muted{font-size:13px;opacity:.78;line-height:1.6}
#aiDecisionCoachPro button{margin:4px}
#aiDecisionCoachPro .dc-option{display:block;width:100%;text-align:left;padding:12px;border:1px solid var(--border,#aaa);border-radius:9px;background:transparent;color:inherit}
#aiDecisionCoachPro .dc-option:disabled{opacity:.8}
</style>
<div class="row" style="justify-content:space-between;align-items:center;flex-wrap:wrap">
 <div><h2>AI Interactive Decision Coach PRO</h2><div class="dc-muted">Learn by practicing · Beginner to Advanced · Demo education only</div></div>
 <select id="dcLevel"><option value="beginner">Beginner</option><option value="intermediate">Intermediate</option><option value="advanced">Advanced</option></select>
</div>
<div class="dc-grid">
 <div class="metric"><div class="muted">Quiz score</div><strong id="dcScore">0</strong></div>
 <div class="metric"><div class="muted">Questions answered</div><strong id="dcAnswered">0</strong></div>
 <div class="metric"><div class="muted">Correct answers</div><strong id="dcCorrect">0</strong></div>
 <div class="metric"><div class="muted">Learning level</div><strong id="dcLevelName">Beginner</strong></div>
</div>
<div class="dc-card">
 <h3>Practice scenario</h3>
 <div id="dcScenario">Start practice to receive your first scenario.</div>
 <div id="dcOptions" style="margin-top:12px"></div>
 <div id="dcFeedback" class="dc-card" style="display:none" aria-live="polite"></div>
 <button class="btn" id="dcNext">Start practice</button>
</div>
<div class="dc-card">
 <h3>Risk calculation practice</h3>
 <p class="dc-muted">Calculate planned position size using account capital and stop-loss distance.</p>
 <div class="dc-grid">
  <label>Capital <input id="dcCapital" type="number" value="10000" min="1"></label>
  <label>Risk % <input id="dcRisk" type="number" value="1" min="0.1" max="10" step="0.1"></label>
  <label>Entry price <input id="dcEntry" type="number" value="100" min="0.00000001"></label>
  <label>Stop price <input id="dcStop" type="number" value="98" min="0.00000001"></label>
 </div>
 <button class="btn" id="dcCalc">Check my calculation</button>
 <div id="dcCalcResult" class="dc-muted"></div>
</div>
<div class="dc-card">
 <h3>Learning roadmap</h3>
 <div id="dcRoadmap"></div>
</div>
<div class="dc-card">
 <h3>Important trading habits</h3>
 <ul>
  <li>Do not trade just because a score is high.</li>
  <li>Understand the reason behind every signal.</li>
  <li>Never increase risk to recover a previous loss.</li>
  <li>Practice on paper before using real money.</li>
  <li>Sometimes WAIT is the best decision.</li>
 </ul>
</div>
<div class="dc-muted">Scenarios are educational examples, not live recommendations. Quiz performance is not evidence of trading profitability.</div>
</section>
'''
    js=r'''
<script id="decisionCoachEngine">
(()=>{
'use strict';
const $=id=>document.getElementById(id);
const KEY='atbp_decision_coach_v1';
let state={answered:0,correct:0,score:0,level:'beginner',completed:{}};
try{state={...state,...JSON.parse(localStorage.getItem(KEY)||'{}')}}catch(e){}
const questions={
 beginner:[
  {q:'Market data is old and the health monitor reports stale data. What should you do?',opts:['Take the highest-scoring signal','Wait until reliable fresh data is available','Double the position size'],a:1,why:'Old data can create misleading signals. Data health comes before signal interpretation.'},
  {q:'Price is above EMA20, but the 1h trend is bearish. What is the sensible response?',opts:['Immediately buy','Ignore the higher timeframe','Wait or investigate the timeframe conflict'],a:2,why:'Conflicting timeframes mean the setup is less clear. WAIT is a valid decision.'},
  {q:'A CALL signal means what?',opts:['Price is guaranteed to rise','Technical conditions suggest a bullish bias','You must buy immediately'],a:1,why:'CALL represents a bullish technical interpretation, not a guaranteed outcome or order.'},
  {q:'Your planned loss exceeds your risk limit. What should you do?',opts:['Increase risk','Reduce position size or skip the trade','Remove the stop loss'],a:1,why:'Position size should be adjusted to the risk budget, not the other way around.'}
 ],
 intermediate:[
  {q:'RSI is 76 during a strong uptrend. What does this mean?',opts:['Price must fall immediately','Momentum is strong; RSI alone is not an exit signal','The market is risk-free'],a:1,why:'RSI can remain overbought during strong trends. Use broader context and risk controls.'},
  {q:'Backtest win rate is 80%, but average loss is four times average win. What matters?',opts:['Only the win rate','Expectancy, costs and drawdown','The highest confidence score'],a:1,why:'Win rate alone is incomplete. Average win, average loss, costs and sample size determine performance.'},
  {q:'5m and 15m are bullish, but 4h is bearish. What is the key issue?',opts:['Timeframe disagreement','Guaranteed breakout','No market risk'],a:0,why:'Short-term strength may conflict with the larger trend. The setup needs additional validation.'},
  {q:'Why include fees and slippage in backtests?',opts:['To make results look better','To approximate real execution costs','To increase the number of trades'],a:1,why:'Ignoring costs can overstate strategy returns.'}
 ],
 advanced:[
  {q:'A strategy has excellent in-sample results but weak out-of-sample results. What is a likely concern?',opts:['Overfitting','Guaranteed future profit','Perfect calibration'],a:0,why:'The strategy may have fitted historical noise and failed to generalize.'},
  {q:'Two targets and a stop are touched within one OHLC candle. What is a conservative assumption?',opts:['Target always first','Stop first or use finer-grained data','Ignore the candle'],a:1,why:'OHLC candles do not reveal intrabar sequence. Stop-first is a conservative assumption.'},
  {q:'Monte Carlo simulation shows low historical ruin frequency. What can you conclude?',opts:['Future ruin is impossible','Only that sampled assumptions produced low simulated frequency','The strategy is guaranteed'],a:1,why:'Simulation is conditional on sample quality, assumptions and market regimes.'},
  {q:'A high confidence score is not calibrated on unseen data. How should it be treated?',opts:['As a proven probability','As a heuristic ranking score','As a guaranteed win rate'],a:1,why:'A score is not a probability until calibration is validated on adequate independent data.'}
 ]
};
let current=null,answeredCurrent=false;
function persist(){localStorage.setItem(KEY,JSON.stringify(state))}
function update(){
 $('dcScore').textContent=state.score;
 $('dcAnswered').textContent=state.answered;
 $('dcCorrect').textContent=state.correct;
 $('dcLevelName').textContent=state.level[0].toUpperCase()+state.level.slice(1);
}
function roadmap(){
 const items=['Understand CALL / PUT / WAIT','Learn EMA, RSI, MACD and ATR','Understand timeframe agreement','Learn stop loss and position sizing','Understand backtest limitations','Study drawdown and Monte Carlo','Practice with paper trading'];
 $('dcRoadmap').innerHTML=items.map((x,i)=>`<label style="display:block;margin:9px 0"><input type="checkbox" data-road="${i}" ${state.completed[i]?'checked':''}> ${x}</label>`).join('');
}
function next(){
 const level=$('dcLevel').value;
 state.level=level;
 const list=questions[level];
 current=list[Math.floor(Math.random()*list.length)];
 answeredCurrent=false;
 $('dcScenario').textContent=current.q;
 $('dcOptions').innerHTML=current.opts.map((x,i)=>`<button class="dc-option" data-answer="${i}">${String.fromCharCode(65+i)}. ${x}</button>`).join('');
 $('dcFeedback').style.display='none';
 $('dcNext').textContent='Next question';
 update();persist();
}
$('dcOptions').addEventListener('click',e=>{
 const b=e.target.closest('[data-answer]');
 if(!b||!current||answeredCurrent)return;
 answeredCurrent=true;
 const answer=Number(b.dataset.answer);
 const ok=answer===current.a;
 state.answered++;
 if(ok){state.correct++;state.score+=10}
 $('dcOptions').querySelectorAll('button').forEach(x=>x.disabled=true);
 $('dcFeedback').style.display='block';
 $('dcFeedback').innerHTML=`<strong>${ok?'Correct!':'Not quite.'}</strong><p>${current.why}</p><p class="dc-muted">Correct answer: ${String.fromCharCode(65+current.a)}. ${current.opts[current.a]}</p>`;
 update();persist();
});
$('dcNext').addEventListener('click',next);
$('dcLevel').addEventListener('change',()=>{state.level=$('dcLevel').value;persist();next()});
$('dcRoadmap').addEventListener('change',e=>{
 const b=e.target.closest('[data-road]');if(!b)return;
 state.completed[b.dataset.road]=b.checked;persist();
});
$('dcCalc').addEventListener('click',()=>{
 const c=Number($('dcCapital').value),r=Number($('dcRisk').value),e=Number($('dcEntry').value),s=Number($('dcStop').value);
 if(!(c>0&&r>0&&r<=10&&e>0&&s>0&&e!==s&&Math.abs(e-s)<e)){
  $('dcCalcResult').textContent='Please enter valid values. Stop distance must be smaller than entry price.';
  return;
 }
 const maxLoss=c*r/100,dist=Math.abs(e-s)/e,notional=maxLoss/dist,qty=notional/e;
 $('dcCalcResult').innerHTML=`Planned maximum loss: <strong>${maxLoss.toFixed(2)}</strong><br>Stop distance: <strong>${(dist*100).toFixed(2)}%</strong><br>Approximate position value: <strong>${notional.toFixed(2)}</strong><br>Approximate quantity: <strong>${qty.toFixed(8)}</strong><p class="dc-muted">Excludes fees, slippage, leverage and execution gaps.</p>`;
});
roadmap();update();next();
})();
</script>
'''
    if '</body>' not in s:
        raise SystemExit('Closing body tag missing; no changes made.')
    s=s.replace('</body>',section+js+'\n</body>',1)
    p.write_text(s)

print("Interactive Decision Coach installed.")
