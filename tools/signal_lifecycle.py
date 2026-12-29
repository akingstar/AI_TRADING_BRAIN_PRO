from pathlib import Path

p=Path("index.html")
s=p.read_text()

if 'id="aiSignalLifecyclePro"' not in s:
    section=r'''
<section class="card" id="aiSignalLifecyclePro">
 <div class="row" style="justify-content:space-between;align-items:center;flex-wrap:wrap">
  <div><h2>AI Signal Lifecycle & Outcome Intelligence PRO</h2><div class="muted">Signal state tracking · Local persistent journal · Read-only</div></div>
  <button class="btn" id="slRefresh">Sync signals</button>
 </div>
 <div class="grid" style="grid-template-columns:repeat(auto-fit,minmax(130px,1fr));gap:10px;margin:12px 0">
  <div class="metric"><div class="muted">Tracked</div><strong id="slTotal">0</strong></div>
  <div class="metric"><div class="muted">Active</div><strong id="slActive">0</strong></div>
  <div class="metric"><div class="muted">Expired</div><strong id="slExpired">0</strong></div>
  <div class="metric"><div class="muted">Resolved</div><strong id="slResolved">0</strong></div>
  <div class="metric"><div class="muted">Win rate</div><strong id="slWinRate">—</strong></div>
 </div>
 <div class="card" style="margin:12px 0">
  <h3>Lifecycle journal</h3>
  <div class="tablewrap"><table style="width:100%">
   <thead><tr><th>Symbol</th><th>Direction</th><th>Score</th><th>State</th><th>Created</th><th>Action</th></tr></thead>
   <tbody id="slRows"><tr><td colspan="6">No tracked signals yet.</td></tr></tbody>
  </table></div>
 </div>
 <div class="row" style="gap:8px;flex-wrap:wrap">
  <button class="btn" id="slExport">Export CSV</button>
  <button class="btn" id="slClear">Clear journal</button>
 </div>
 <div class="muted" style="font-size:12px;margin-top:10px">Outcomes are not assumed. A signal is resolved only after a manual outcome selection. Expiration is a configurable time-based state, not a loss.</div>
</section>
'''
    js=r'''
<script id="slLifecycleEngine">
(()=>{
'use strict';
const $=id=>document.getElementById(id);
const KEY='atbp_signal_lifecycle_v1';
const TTL=6*60*60*1000;
let items=[];
try{items=JSON.parse(localStorage.getItem(KEY)||'[]');if(!Array.isArray(items))items=[]}catch(e){items=[]}
const save=()=>localStorage.setItem(KEY,JSON.stringify(items.slice(-2000)));
const esc=v=>String(v??'—').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const val=(o,keys)=>{for(const k of keys)if(o?.[k]!==undefined&&o[k]!==null)return o[k];return null};
const score=o=>{const n=Number(val(o,['score','confidence','signal_score','quality_score','confluence_score']));return Number.isFinite(n)?n:null};
const direction=o=>{
 const v=String(val(o,['signal','direction','action','bias','recommendation','side'])||'').toUpperCase();
 if(/CALL|BUY|BULL|LONG/.test(v))return 'CALL';
 if(/PUT|SELL|BEAR|SHORT/.test(v))return 'PUT';
 return 'WAIT';
};
const symbol=o=>String(val(o,['symbol','ticker','asset','pair'])||'UNKNOWN');
const id=o=>[symbol(o),direction(o),String(val(o,['timeframe','interval','tf'])||''),String(score(o)??''),String(val(o,['timestamp','created_at','time'])||'')].join('|');
function collect(data){
 if(Array.isArray(data))return data;
 for(const k of ['signals','alerts','markets','data','results','changes'])if(Array.isArray(data?.[k]))return data[k];
 for(const k of ['payload','result','report'])if(data?.[k]&&typeof data[k]==='object'){const a=collect(data[k]);if(a.length)return a}
 return [];
}
function updateStates(){
 const now=Date.now();
 for(const x of items){
  if(x.state==='ACTIVE'&&now-x.createdAt>TTL)x.state='EXPIRED';
 }
}
async function sync(){
 const paths=['data/alerts.json','data/market.json','data/mtf_confluence.json','data/signal_quality.json'];
 let added=0;
 for(const path of paths){
  try{
   const u=new URL(path,location.href);u.searchParams.set('_',Date.now());
   const r=await fetch(u,{cache:'no-store'});if(!r.ok)continue;
   const data=await r.json();
   for(const o of collect(data)){
    if(!o||typeof o!=='object')continue;
    const d=direction(o),sym=symbol(o),sc=score(o);
    if(d==='WAIT'||sym==='UNKNOWN')continue;
    const key=id(o);
    if(items.some(x=>x.key===key))continue;
    const raw=val(o,['timestamp','created_at','time']);
    const parsed=typeof raw==='number'?(raw<1e12?raw*1000:raw):Date.parse(raw||'');
    const createdAt=Number.isFinite(parsed)&&parsed>0?parsed:Date.now();
    items.push({key,symbol:sym,direction:d,score:sc,timeframe:String(val(o,['timeframe','interval','tf'])||'—'),createdAt,state:Date.now()-createdAt>TTL?'EXPIRED':'ACTIVE',outcome:null,source:path});
    added++;
   }
  }catch(e){}
 }
 updateStates();save();render();
 const btn=$('slRefresh');if(btn)btn.textContent='Sync signals ('+added+' new)';
}
function resolve(index,outcome){
 const x=items[index];if(!x||x.state==='RESOLVED')return;
 x.state='RESOLVED';x.outcome=outcome;x.resolvedAt=Date.now();save();render();
}
function render(){
 updateStates();
 const active=items.filter(x=>x.state==='ACTIVE').length;
 const expired=items.filter(x=>x.state==='EXPIRED').length;
 const resolved=items.filter(x=>x.state==='RESOLVED').length;
 const wins=items.filter(x=>x.outcome==='WIN').length;
 const losses=items.filter(x=>x.outcome==='LOSS').length;
 $('slTotal').textContent=items.length;
 $('slActive').textContent=active;
 $('slExpired').textContent=expired;
 $('slResolved').textContent=resolved;
 $('slWinRate').textContent=wins+losses?((wins/(wins+losses))*100).toFixed(1)+'%':'—';
 $('slRows').innerHTML=items.slice(-100).reverse().map((x,i)=>{
  const index=items.length-1-i;
  const action=x.state==='RESOLVED'?esc(x.outcome):`<button class="btn" data-win="${index}">WIN</button> <button class="btn" data-loss="${index}">LOSS</button> <button class="btn" data-void="${index}">VOID</button>`;
  return `<tr><td>${esc(x.symbol)}</td><td>${esc(x.direction)}</td><td>${x.score===null?'—':esc(x.score)}</td><td>${esc(x.state)}</td><td>${new Date(x.createdAt).toLocaleString()}</td><td>${action}</td></tr>`;
 }).join('')||'<tr><td colspan="6">No tracked signals yet. Use Sync signals to import published signals.</td></tr>';
}
$('slRows').addEventListener('click',e=>{
 const b=e.target.closest('button');if(!b)return;
 if(b.dataset.win!==undefined)resolve(Number(b.dataset.win),'WIN');
 if(b.dataset.loss!==undefined)resolve(Number(b.dataset.loss),'LOSS');
 if(b.dataset.void!==undefined)resolve(Number(b.dataset.void),'VOID');
});
$('slRefresh').addEventListener('click',sync);
$('slExport').addEventListener('click',()=>{
 const cols=['symbol','direction','score','timeframe','state','outcome','createdAt','resolvedAt','source'];
 const csv=[cols.join(','),...items.map(x=>cols.map(k=>'"'+String(x[k]??'').replace(/"/g,'""')+'"').join(','))].join('\n');
 const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([csv],{type:'text/csv'}));a.download='ai-signal-lifecycle.csv';a.click();URL.revokeObjectURL(a.href);
});
$('slClear').addEventListener('click',()=>{
 if(!confirm('Clear the complete local signal lifecycle journal?'))return;
 items=[];save();render();
});
render();
sync();
setInterval(()=>{updateStates();save();render()},60000);
})();
</script>
'''
    if '</body>' not in s:
        raise SystemExit('Closing body tag missing; no changes made.')
    s=s.replace('</body>',section+js+'\n</body>',1)
    p.write_text(s)

print("Signal Lifecycle PRO installed.")
