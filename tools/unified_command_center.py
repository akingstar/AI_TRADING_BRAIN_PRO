from pathlib import Path

p = Path("index.html")
s = p.read_text()

if 'id="aiUnifiedCommandCenterPro"' not in s:
    section = r'''
<section class="card" id="aiUnifiedCommandCenterPro">
  <div class="row" style="justify-content:space-between;align-items:center;flex-wrap:wrap;gap:10px">
    <div>
      <h2>AI Unified Intelligence Command Center PRO</h2>
      <div class="muted">Cloud intelligence fusion · Read-only · Demo analytics</div>
    </div>
    <button class="btn" id="uccRefresh">Refresh intelligence</button>
  </div>
  <div class="grid" style="grid-template-columns:repeat(auto-fit,minmax(145px,1fr));gap:10px;margin:14px 0">
    <div class="metric"><div class="muted">Cloud status</div><strong id="uccStatus">Loading</strong></div>
    <div class="metric"><div class="muted">Market records</div><strong id="uccMarkets">—</strong></div>
    <div class="metric"><div class="muted">Active alerts</div><strong id="uccAlerts">—</strong></div>
    <div class="metric"><div class="muted">Data modules</div><strong id="uccModules">0</strong></div>
    <div class="metric"><div class="muted">Last refresh</div><strong id="uccUpdated">—</strong></div>
  </div>
  <div class="card" style="margin:12px 0">
    <h3>Intelligence overview</h3>
    <div id="uccOverview" class="muted">Loading cloud intelligence…</div>
  </div>
  <div class="card" style="margin:12px 0">
    <h3>Module availability</h3>
    <div id="uccModulesList" class="grid" style="grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:8px"></div>
  </div>
  <div class="card" style="margin:12px 0">
    <h3>Top cloud signals</h3>
    <div class="tablewrap"><table style="width:100%">
      <thead><tr><th>Symbol</th><th>Direction</th><th>Score</th><th>Timeframe</th><th>Source</th></tr></thead>
      <tbody id="uccSignalRows"><tr><td colspan="5">Waiting for cloud data…</td></tr></tbody>
    </table></div>
  </div>
  <div class="card" style="margin:12px 0">
    <h3>Intelligence findings</h3>
    <div id="uccFindings" class="muted">Waiting for data…</div>
  </div>
  <div class="muted" style="font-size:12px">Cloud files may update on the GitHub Actions schedule. Missing modules are shown as unavailable, not treated as zero. Scores are heuristic analytics, not calibrated probabilities or guaranteed trade outcomes.</div>
</section>
'''
    js = r'''
<script id="uccProEngine">
(()=>{
'use strict';
const $=id=>document.getElementById(id);
const base=location.pathname.replace(/\/?$/,'/');
const files=[
 ['Market scanner','market.json',['markets','data','results','symbols']],
 ['Signal alerts','alerts.json',['alerts','signals','data','results']],
 ['MTF confluence','mtf_confluence.json',['signals','markets','data','results']],
 ['Signal quality','signal_quality.json',['signals','markets','data','results']],
 ['Outcome validation','outcomes.json',['outcomes','signals','data','results']],
 ['Adaptive intelligence','adaptive_intelligence.json',['data','results','strategies']],
 ['Capital intelligence','capital_intelligence.json',['allocations','assets','data','results']],
 ['Portfolio guard','portfolio_guard.json',['assets','positions','data','results']],
 ['Exchange consensus','exchange_consensus.json',['markets','data','results']],
 ['Liquidity intelligence','liquidity.json',['markets','data','results']],
 ['Whale intelligence','whale_intelligence.json',['events','whales','data','results']],
 ['Market anomalies','market_anomalies.json',['anomalies','events','data','results']],
 ['Derivatives intelligence','derivatives.json',['markets','data','results']],
 ['Liquidation risk','liquidation_risk.json',['markets','events','data','results']],
 ['Smart money','smart_money.json',['markets','signals','data','results']],
 ['Release health','release_health.json',['checks','modules','data','results']],
 ['Health report','health.json',['checks','modules','data','results']],
 ['Market changes','market_changes.json',['changes','events','data','results']],
 ['Cloud performance','performance.json',['performance','results','data']]
];
const esc=v=>String(v??'—').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const arr=v=>Array.isArray(v)?v:[];
function rowsOf(obj,keys){
 if(Array.isArray(obj))return obj;
 for(const k of keys)if(Array.isArray(obj?.[k]))return obj[k];
 for(const k of ['payload','result','report','market_data'])if(obj?.[k]&&typeof obj[k]==='object'){
  const r=rowsOf(obj[k],keys);if(r.length)return r;
 }
 return [];
}
function number(v){const n=Number(v);return Number.isFinite(n)?n:null}
function pick(o,keys){for(const k of keys){if(o?.[k]!==undefined&&o[k]!==null)return o[k]}return null}
function direction(o){
 const v=String(pick(o,['signal','direction','action','bias','recommendation','side'])||'').toUpperCase();
 if(/CALL|BUY|BULL|LONG/.test(v))return 'CALL';
 if(/PUT|SELL|BEAR|SHORT/.test(v))return 'PUT';
 return 'WAIT';
}
function score(o){return number(pick(o,['score','confidence','signal_score','quality_score','confluence_score']))}
function symbol(o){return pick(o,['symbol','ticker','asset','pair'])||'—'}
function timeframe(o){return pick(o,['timeframe','interval','tf'])||'—'}
function renderSignals(all){
 const candidates=[];
 for(const [name,obj] of all){
  const rows=rowsOf(obj,['signals','markets','alerts','data','results','changes']);
  for(const r of rows){
   if(!r||typeof r!=='object')continue;
   const sc=score(r),d=direction(r);
   if(sc!==null||d!=='WAIT')candidates.push({r,name,sc,d});
  }
 }
 candidates.sort((a,b)=>(b.sc??-1)-(a.sc??-1));
 $('uccSignalRows').innerHTML=candidates.slice(0,25).map(x=>`<tr><td>${esc(symbol(x.r))}</td><td>${esc(x.d)}</td><td>${x.sc===null?'—':esc(x.sc.toFixed(1))}</td><td>${esc(timeframe(x.r))}</td><td>${esc(x.name)}</td></tr>`).join('')||'<tr><td colspan="5">No signal records found in current cloud files.</td></tr>';
}
function findings(all){
 const out=[];
 for(const [name,obj] of all){
  const rows=rowsOf(obj,['anomalies','events','alerts','changes','checks','modules','results']);
  for(const r of rows.slice(0,4)){
   if(typeof r==='string'){out.push(name+': '+r);continue}
   if(!r||typeof r!=='object')continue;
   const msg=pick(r,['message','reason','finding','description','status','event','type','name']);
   if(msg)out.push(name+': '+String(msg)+' '+(symbol(r)!=='—'?'('+symbol(r)+')':''));
  }
 }
 $('uccFindings').innerHTML=out.length?'<ul>'+out.slice(0,18).map(x=>'<li>'+esc(x)+'</li>').join('')+'</ul>':'No descriptive findings available in the current cloud snapshots.';
}
async function refresh(){
 $('uccStatus').textContent='Loading';
 $('uccOverview').textContent='Reading published cloud snapshots…';
 const results=await Promise.all(files.map(async ([name,file,keys])=>{
  try{
   const u=new URL('data/'+file,location.origin+base);
   u.searchParams.set('_',Date.now());
   const res=await fetch(u,{cache:'no-store'});
   if(!res.ok)throw Error('HTTP '+res.status);
   const data=await res.json();
   return {name,file,keys,data,ok:true};
  }catch(e){return {name,file,keys,data:null,ok:false,error:e.message}}
 }));
 const good=results.filter(x=>x.ok);
 const all=good.map(x=>[x.name,x.data]);
 const market=good.find(x=>x.file==='market.json');
 const alert=good.find(x=>x.file==='alerts.json');
 const marketRows=market?rowsOf(market.data,['markets','data','results','symbols']):[];
 const alertRows=alert?rowsOf(alert.data,['alerts','signals','data','results']):[];
 $('uccStatus').textContent=good.length?'ONLINE / PARTIAL':'UNAVAILABLE';
 $('uccMarkets').textContent=marketRows.length||number(market?.data?.count)||'—';
 $('uccAlerts').textContent=alertRows.length||'—';
 $('uccModules').textContent=good.length+'/'+files.length;
 $('uccUpdated').textContent=new Date().toLocaleTimeString();
 $('uccModulesList').innerHTML=results.map(x=>`<div class="metric" style="padding:9px"><strong>${x.ok?'●':'○'} ${esc(x.name)}</strong><div class="muted" style="font-size:12px">${x.ok?'Available':'Unavailable'}</div></div>`).join('');
 $('uccOverview').innerHTML=`<p><strong>${good.length}</strong> of ${files.length} cloud modules loaded.</p><p><strong>${marketRows.length}</strong> market records and <strong>${alertRows.length}</strong> alert records detected where the published schema exposes arrays.</p><p class="muted">This dashboard reads existing published JSON. It does not place orders or generate guaranteed predictions.</p>`;
 renderSignals(all);
 findings(all);
}
$('uccRefresh')?.addEventListener('click',refresh);
refresh();
setInterval(refresh,180000);
})();
</script>
'''
    if '</body>' not in s:
        raise SystemExit('Could not find closing body tag; no change made.')
    s=s.replace('</body>',section+js+'\n</body>',1)
    p.write_text(s)

print("Unified Command Center installed.")
