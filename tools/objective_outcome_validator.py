from pathlib import Path

p=Path("index.html")
s=p.read_text()

if 'id="aiObjectiveOutcomeValidator"' not in s:
    section=r'''
<section class="card" id="aiObjectiveOutcomeValidator">
 <h2>AI Objective Signal Outcome Validator PRO</h2>
 <div class="muted">Historical candle validation · Independent from manual journal labels</div>
 <div class="controls" style="display:flex;gap:10px;flex-wrap:wrap;margin:12px 0">
  <label>Evaluation horizon
   <select id="ovHorizon"><option value="12">12 candles</option><option value="24" selected>24 candles</option><option value="48">48 candles</option><option value="72">72 candles</option></select>
  </label>
  <label>Stop loss %
   <input id="ovStop" type="number" value="0.6" min="0.1" max="10" step="0.1">
  </label>
  <label>Target %
   <input id="ovTarget" type="number" value="1.0" min="0.1" max="20" step="0.1">
  </label>
  <button class="btn" id="ovRun">Validate outcomes</button>
 </div>
 <div class="grid" style="grid-template-columns:repeat(auto-fit,minmax(130px,1fr));gap:10px">
  <div class="metric"><div class="muted">Evaluated</div><strong id="ovTotal">0</strong></div>
  <div class="metric"><div class="muted">Wins</div><strong id="ovWins">0</strong></div>
  <div class="metric"><div class="muted">Losses</div><strong id="ovLosses">0</strong></div>
  <div class="metric"><div class="muted">Timeout</div><strong id="ovTimeout">0</strong></div>
  <div class="metric"><div class="muted">Win rate</div><strong id="ovRate">—</strong></div>
 </div>
 <div id="ovStatus" class="muted" style="margin:12px 0">Ready. Validation uses historical candles and fixed percentage risk references.</div>
 <div class="tablewrap"><table style="width:100%">
  <thead><tr><th>Symbol</th><th>Side</th><th>Entry</th><th>Exit</th><th>Result</th><th>Return %</th><th>Source</th></tr></thead>
  <tbody id="ovRows"><tr><td colspan="7">No validation results yet.</td></tr></tbody>
 </table></div>
 <div class="muted" style="font-size:12px;margin-top:10px">Uses 5m candles. When both stop and target fall inside the same candle, the conservative assumption is STOP first. Signals without a reliable historical timestamp are skipped. Results are historical simulations, not future predictions.</div>
</section>
'''
    js=r'''
<script id="objectiveOutcomeValidatorEngine">
(()=>{
'use strict';
const $=id=>document.getElementById(id);
const esc=v=>String(v??'—').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"\'":'&#39;'}[c]));
const arr=v=>Array.isArray(v)?v:[];
const pick=(o,keys)=>{for(const k of keys)if(o?.[k]!==undefined&&o[k]!==null)return o[k];return null};
const side=o=>{
 const x=String(pick(o,['signal','direction','action','bias','recommendation','side'])||'').toUpperCase();
 return /CALL|BUY|BULL|LONG/.test(x)?'CALL':/PUT|SELL|BEAR|SHORT/.test(x)?'PUT':null;
};
const symbol=o=>String(pick(o,['symbol','ticker','asset','pair'])||'').toUpperCase();
const stamp=o=>{
 const x=pick(o,['timestamp','created_at','createdAt','signal_time','time']);
 if(typeof x==='number')return x<1e12?x*1000:x;
 const n=Date.parse(x||'');return Number.isFinite(n)?n:null;
};
const price=o=>Number(pick(o,['entry','entry_price','price','close','signal_price']));
let results=[];
let busy=false;
async function getSignals(){
 const paths=['data/alerts.json','data/history.json','data/market.json','data/mtf_confluence.json','data/signal_quality.json'];
 const found=[];
 for(const path of paths){
  try{
   const u=new URL(path,location.href);u.searchParams.set('_',Date.now());
   const r=await fetch(u,{cache:'no-store'});if(!r.ok)continue;
   const j=await r.json();
   let a=arr(j);
   for(const k of ['signals','alerts','markets','history','data','results','changes'])if(!a.length&&Array.isArray(j?.[k]))a=j[k];
   for(const x of a)if(x&&typeof x==='object'&&side(x)&&symbol(x))found.push({x,path});
  }catch(e){}
 }
 const unique=new Map();
 for(const item of found){
  const t=stamp(item.x),key=[symbol(item.x),side(item.x),t||'',price(item.x)||''].join('|');
  if(!unique.has(key))unique.set(key,item);
 }
 return [...unique.values()];
}
async function candles(sym,start,horizon){
 const interval=300000;
 const from=Math.max(0,start-interval);
 const end=start+(horizon+2)*interval;
 const u=new URL('https://api.binance.com/api/v3/klines');
 u.searchParams.set('symbol',sym);
 u.searchParams.set('interval','5m');
 u.searchParams.set('startTime',String(from));
 u.searchParams.set('endTime',String(end));
 u.searchParams.set('limit',String(Math.min(1000,horizon+5)));
 const r=await fetch(u);if(!r.ok)throw Error('Binance HTTP '+r.status);
 return await r.json();
}
function evaluate(item,ks,horizon,sl,tp){
 const x=item.x,sym=symbol(x),dir=side(x),ts=stamp(x);
 if(!ts)return {skip:true,reason:'Missing timestamp'};
 const entryHint=price(x);
 const usable=ks.filter(k=>Number(k[0])>=ts);
 if(!usable.length)return {skip:true,reason:'No candles after signal'};
 const entry=Number(usable[0][1]);
 if(!Number.isFinite(entry)||entry<=0)return {skip:true,reason:'Invalid entry'};
 const stop=dir==='CALL'?entry*(1-sl/100):entry*(1+sl/100);
 const target=dir==='CALL'?entry*(1+tp/100):entry*(1-tp/100);
 const end=usable.slice(0,horizon);
 if(end.length<horizon)return {skip:true,reason:'Insufficient completed candle history'};
 let outcome='TIMEOUT',exit=Number(end[end.length-1][4]),exitTime=Number(end[end.length-1][6]);
 for(const k of end){
  const high=Number(k[2]),low=Number(k[3]);
  const stopHit=dir==='CALL'?low<=stop:high>=stop;
  const targetHit=dir==='CALL'?high>=target:low<=target;
  if(stopHit){outcome='LOSS';exit=stop;exitTime=Number(k[6]);break}
  if(targetHit){outcome='WIN';exit=target;exitTime=Number(k[6]);break}
 }
 const ret=(dir==='CALL'?(exit-entry)/entry:(entry-exit)/entry)*100;
 return {symbol:sym,dir,entry,exit,outcome,ret,source:item.path,ts,exitTime,entryHint};
}
function render(){
 const wins=results.filter(x=>x.outcome==='WIN').length;
 const losses=results.filter(x=>x.outcome==='LOSS').length;
 const timeouts=results.filter(x=>x.outcome==='TIMEOUT').length;
 $('ovTotal').textContent=results.length;
 $('ovWins').textContent=wins;
 $('ovLosses').textContent=losses;
 $('ovTimeout').textContent=timeouts;
 $('ovRate').textContent=wins+losses?((wins/(wins+losses))*100).toFixed(1)+'%':'—';
 $('ovRows').innerHTML=results.slice(0,100).map(x=>`<tr><td>${esc(x.symbol)}</td><td>${esc(x.dir)}</td><td>${x.entry.toPrecision(8)}</td><td>${x.exit.toPrecision(8)}</td><td>${esc(x.outcome)}</td><td>${x.ret.toFixed(3)}%</td><td>${esc(x.source)}</td></tr>`).join('')||'<tr><td colspan="7">No completed historical evaluations.</td></tr>';
}
async function run(){
 if(busy)return;busy=true;
 $('ovRun').disabled=true;
 results=[];
 const horizon=Number($('ovHorizon').value);
 const sl=Number($('ovStop').value)/100;
 const tp=Number($('ovTarget').value)/100;
 try{
  if(!(sl>0&&tp>0))throw Error('Stop and target must be positive.');
  $('ovStatus').textContent='Loading cloud signals…';
  const signals=await getSignals();
  if(!signals.length)throw Error('No timestamped CALL/PUT cloud signals found.');
  const now=Date.now();
  let done=0,skipped=0;
  for(const item of signals.slice(0,80)){
   const ts=stamp(item.x);
   if(!ts||ts>=now){skipped++;continue}
   try{
    const ks=await candles(symbol(item.x),ts,horizon);
    const completed=ks.filter(k=>Number(k[6])<now);
    const result=evaluate(item,completed,horizon,sl,tp);
    if(!result.skip)results.push(result);else skipped++;
   }catch(e){skipped++}
   done++;
   $('ovStatus').textContent=`Evaluating ${done}/${Math.min(signals.length,80)} · Skipped ${skipped}`;
   render();
   await new Promise(resolve=>setTimeout(resolve,180));
  }
  results.sort((a,b)=>b.ts-a.ts);
  render();
  $('ovStatus').textContent=`Completed ${results.length} evaluations · ${skipped} skipped · Historical 5m candle model`;
 }catch(e){$('ovStatus').textContent=e.message}
 finally{busy=false;$('ovRun').disabled=false}
}
$('ovRun').addEventListener('click',run);
})();
</script>
'''
    if '</body>' not in s:
        raise SystemExit('Closing body tag missing; no changes made.')
    s=s.replace('</body>',section+js+'\n</body>',1)
    p.write_text(s)

print("Objective Outcome Validator installed.")
