from pathlib import Path
import re

p = Path("index.html")
s = p.read_text()

if "id=\"singleCoinChart\"" not in s:
    section = r'''
<section class="card" id="singleCoinChart">
  <h2>Live Candlestick Chart & Technical Indicators</h2>
  <div class="controls">
    <select id="chartSymbol">
      <option>BTCUSDT</option><option>ETHUSDT</option><option>BNBUSDT</option>
      <option>SOLUSDT</option><option>XRPUSDT</option><option>DOGEUSDT</option>
      <option>ADAUSDT</option><option>AVAXUSDT</option><option>LINKUSDT</option>
      <option>TRXUSDT</option>
    </select>
    <select id="chartInterval">
      <option>1m</option><option>5m</option><option selected>15m</option>
      <option>30m</option><option>1h</option><option>4h</option><option>1d</option>
    </select>
    <button id="chartRefresh">Refresh Chart</button>
  </div>
  <div class="grid">
    <div class="metric"><small>Last Price</small><strong id="chartLastPrice">--</strong></div>
    <div class="metric"><small>RSI 14</small><strong id="chartRSI">--</strong></div>
    <div class="metric"><small>MACD</small><strong id="chartMACD">--</strong></div>
    <div class="metric"><small>Trend</small><strong id="chartTrend">--</strong></div>
  </div>
  <div style="height:340px;position:relative"><canvas id="chartPrice" style="width:100%;height:340px"></canvas></div>
  <h3>RSI (14)</h3>
  <div style="height:110px"><canvas id="chartRsiCanvas" style="width:100%;height:110px"></canvas></div>
  <h3>MACD (12, 26, 9)</h3>
  <div style="height:130px"><canvas id="chartMacdCanvas" style="width:100%;height:130px"></canvas></div>
  <h3>Volume</h3>
  <div style="height:100px"><canvas id="chartVolume" style="width:100%;height:100px"></canvas></div>
  <small id="chartStatus">Waiting for market data…</small>
</section>
'''
    anchor = re.search(r'<section[^>]*(?:id=["\']aiSignalJournal["\'])', s, re.I)
    if anchor:
        s = s[:anchor.start()] + section + s[anchor.start():]
    else:
        body = s.lower().rfind("</body>")
        if body < 0:
            raise SystemExit("Could not find </body> in index.html")
        s = s[:body] + section + s[body:]

if "ATBP_SINGLE_COIN_CHART_ENGINE" not in s:
    js = r'''
<script id="ATBP_SINGLE_COIN_CHART_ENGINE">
(() => {
"use strict";
const $ = id => document.getElementById(id);
const api = "https://api.binance.com/api/v3";
const state = {busy:false};
const ema = (a,n) => {
  if (!a.length) return [];
  const k=2/(n+1), out=[a[0]];
  for(let i=1;i<a.length;i++) out.push(a[i]*k+out[i-1]*(1-k));
  return out;
};
const rsiSeries = (a,n=14) => {
  const out=Array(a.length).fill(null);
  if(a.length<=n) return out;
  let gain=0,loss=0;
  for(let i=1;i<=n;i++){const d=a[i]-a[i-1];gain+=Math.max(d,0);loss+=Math.max(-d,0);}
  let ag=gain/n,al=loss/n;
  out[n]=al===0?100:100-100/(1+ag/al);
  for(let i=n+1;i<a.length;i++){
    const d=a[i]-a[i-1];
    ag=(ag*(n-1)+Math.max(d,0))/n;
    al=(al*(n-1)+Math.max(-d,0))/n;
    out[i]=al===0?100:100-100/(1+ag/al);
  }
  return out;
};
const macdSeries = a => {
  const f=ema(a,12),sl=ema(a,26),line=a.map((_,i)=>f[i]-sl[i]);
  const signal=ema(line,9);
  return {line,signal,hist:line.map((v,i)=>v-signal[i])};
};
const canvas = (id, draw) => {
  const c=$(id); if(!c)return;
  const w=Math.max(300,c.clientWidth),h=Math.max(70,c.clientHeight);
  const d=window.devicePixelRatio||1;
  c.width=Math.round(w*d);c.height=Math.round(h*d);
  const x=c.getContext("2d");x.setTransform(d,0,0,d,0,0);
  x.clearRect(0,0,w,h);draw(x,w,h);
};
const range=(a)=>{const v=a.filter(Number.isFinite);return v.length?[Math.min(...v),Math.max(...v)]:[0,1];};
const line=(x,a,w,h,min,max,color,width=1.5)=>{
  x.beginPath();x.strokeStyle=color;x.lineWidth=width;
  let started=false;
  a.forEach((v,i)=>{if(!Number.isFinite(v))return;const px=8+i*(w-16)/Math.max(1,a.length-1),py=h-8-(v-min)/Math.max(1e-12,max-min)*(h-16);if(!started){x.moveTo(px,py);started=true;}else x.lineTo(px,py);});
  x.stroke();
};
function drawPrice(rows){
 const closes=rows.map(r=>r.c),e9=ema(closes,9),e21=ema(closes,21);
 canvas("chartPrice",(x,w,h)=>{
  const lo=Math.min(...rows.map(r=>r.l)),hi=Math.max(...rows.map(r=>r.h)),pad=(hi-lo)*.08||1,min=lo-pad,max=hi+pad;
  const y=v=>h-12-(v-min)/(max-min)*(h-24),step=(w-24)/rows.length,cw=Math.max(2,step*.62);
  x.strokeStyle="#777";x.globalAlpha=.25;
  for(let i=0;i<5;i++){let yy=12+i*(h-24)/4;x.beginPath();x.moveTo(0,yy);x.lineTo(w,yy);x.stroke();}
  x.globalAlpha=1;
  rows.forEach((r,i)=>{
   const xx=12+i*step+step/2,up=r.c>=r.o;
   x.strokeStyle=up?"#16a36a":"#dc5151";x.fillStyle=x.strokeStyle;
   x.beginPath();x.moveTo(xx,y(r.h));x.lineTo(xx,y(r.l));x.stroke();
   const top=y(Math.max(r.o,r.c)),bottom=y(Math.min(r.o,r.c));
   x.fillRect(xx-cw/2,top,cw,Math.max(1,bottom-top));
  });
  line(x,e9,w,h,min,max,"#e5a12b",1.4);
  line(x,e21,w,h,min,max,"#4287db",1.4);
  x.fillStyle="currentColor";x.font="11px sans-serif";x.fillText("EMA 9",8,12);x.fillText("EMA 21",65,12);
 });
}
function drawAll(rows){
 const close=rows.map(r=>r.c),vol=rows.map(r=>r.v),rs=rsiSeries(close),m=macdSeries(close);
 drawPrice(rows);
 canvas("chartRsiCanvas",(x,w,h)=>{
  x.strokeStyle="#888";x.setLineDash([4,4]);
  [30,50,70].forEach(v=>{let y=h-8-v/100*(h-16);x.beginPath();x.moveTo(0,y);x.lineTo(w,y);x.stroke();});
  x.setLineDash([]);line(x,rs,w,h,0,100,"#9b69db",1.7);
 });
 canvas("chartMacdCanvas",(x,w,h)=>{
  const [mn,mx]=range([...m.line,...m.signal,...m.hist]),lo=Math.min(0,mn),hi=Math.max(0,mx),y=v=>h-8-(v-lo)/Math.max(1e-12,hi-lo)*(h-16);
  const zero=y(0);x.strokeStyle="#888";x.beginPath();x.moveTo(0,zero);x.lineTo(w,zero);x.stroke();
  const step=(w-16)/m.hist.length;
  m.hist.forEach((v,i)=>{x.fillStyle=v>=0?"#16a36a":"#dc5151";x.fillRect(8+i*step,Math.min(zero,y(v)),Math.max(1,step*.65),Math.max(1,Math.abs(y(v)-zero)));});
  line(x,m.line,w,h,lo,hi,"#4287db",1.4);line(x,m.signal,w,h,lo,hi,"#e5a12b",1.4);
 });
 canvas("chartVolume",(x,w,h)=>{
  const max=Math.max(...vol,1),step=(w-16)/vol.length;
  vol.forEach((v,i)=>{x.fillStyle=rows[i].c>=rows[i].o?"#16a36a":"#dc5151";x.globalAlpha=.7;x.fillRect(8+i*step,h-5-v/max*(h-12),Math.max(1,step*.65),v/max*(h-12));});
  x.globalAlpha=1;
 });
 const last=close.at(-1),rv=rs.at(-1),mv=m.line.at(-1),trend=ema(close,9).at(-1)>ema(close,21).at(-1)?"BULLISH":"BEARISH";
 $("chartLastPrice").textContent=last.toPrecision(8);
 $("chartRSI").textContent=Number.isFinite(rv)?rv.toFixed(2):"--";
 $("chartMACD").textContent=mv.toFixed(6);
 $("chartTrend").textContent=trend;
}
async function load(){
 if(state.busy)return;state.busy=true;
 const symbol=$("chartSymbol").value,interval=$("chartInterval").value;
 $("chartStatus").textContent="Loading "+symbol+" "+interval+"…";
 try{
  const url=api+"/klines?symbol="+encodeURIComponent(symbol)+"&interval="+encodeURIComponent(interval)+"&limit=150";
  const res=await fetch(url,{cache:"no-store"});
  if(!res.ok)throw Error("Binance HTTP "+res.status);
  const raw=await res.json();
  if(!Array.isArray(raw)||!raw.length)throw Error("No candle data");
  const rows=raw.map(k=>({o:+k[1],h:+k[2],l:+k[3],c:+k[4],v:+k[5]}));
  drawAll(rows);
  $("chartStatus").textContent="Updated "+new Date().toLocaleTimeString()+" · "+rows.length+" candles · EMA 9/21 · RSI 14 · MACD 12/26/9";
 }catch(e){$("chartStatus").textContent="Chart error: "+e.message;}
 finally{state.busy=false;}
}
function init(){
 if(!$("chartSymbol")||!$("chartRefresh"))return;
 $("chartRefresh").addEventListener("click",load);
 $("chartSymbol").addEventListener("change",load);
 $("chartInterval").addEventListener("change",load);
 const table=document.querySelector("#markets tbody")||document.querySelector("#markets");
 if(table)table.addEventListener("click",ev=>{
  const tr=ev.target.closest("tr");if(!tr)return;
  const text=tr.innerText||"";
  const match=text.match(/\b([A-Z0-9]{2,15}USDT)\b/);
  if(match){$("chartSymbol").value=match[1];load();$("singleCoinChart").scrollIntoView({behavior:"smooth",block:"start"});}
 });
 load();
 setInterval(()=>{if(!document.hidden)load();},60000);
}
if(document.readyState==="loading")document.addEventListener("DOMContentLoaded",init);else init();
})();
</script>
'''
    pos=s.lower().rfind("</body>")
    if pos < 0:
        raise SystemExit("Could not find </body> in index.html")
    s=s[:pos]+js+s[pos:]

p.write_text(s)
print("Chart engine installed.")
