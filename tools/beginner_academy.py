from pathlib import Path

p=Path("index.html")
s=p.read_text()

if 'id="aiBeginnerAcademyPro"' not in s:
    section=r'''
<section class="card" id="aiBeginnerAcademyPro">
<style>
#aiBeginnerAcademyPro .academy-card{padding:13px;border:1px solid var(--border,#ddd);border-radius:12px;margin:9px 0}
#aiBeginnerAcademyPro .academy-muted{opacity:.78;font-size:13px;line-height:1.6}
#aiBeginnerAcademyPro .academy-step{display:flex;gap:12px;align-items:flex-start}
#aiBeginnerAcademyPro .academy-num{min-width:28px;height:28px;border-radius:50%;display:grid;place-items:center;background:var(--accent,#477fd1);color:white;font-weight:bold}
#aiBeginnerAcademyPro details{padding:12px;border:1px solid var(--border,#ddd);border-radius:10px;margin:8px 0}
#aiBeginnerAcademyPro summary{cursor:pointer;font-weight:600}
#aiBeginnerAcademyPro .academy-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:9px}
#aiBeginnerAcademyPro input[type=search]{width:100%;padding:11px;border:1px solid var(--border,#aaa);border-radius:9px;background:transparent;color:inherit}
#aiBeginnerAcademyPro .academy-check{display:flex;gap:9px;align-items:flex-start;margin:10px 0;line-height:1.5}
#aiBeginnerAcademyPro .academy-check input{margin-top:4px}
</style>
<div class="row" style="justify-content:space-between;align-items:center;flex-wrap:wrap;gap:10px">
 <div><h2>AI Trading Brain — Beginner Academy PRO</h2><div class="academy-muted">Learn the dashboard · Understand signals · Control risk · Make informed decisions</div></div>
 <button class="btn" id="academyReset">Reset learning progress</button>
</div>
<div class="academy-card">
 <h3>Welcome! Start here</h3>
 <p>यह platform market data और technical indicators को समझने में मदद करता है। यह कोई guaranteed earning machine नहीं है। AI का काम information को organize करना है; final decision और risk control आपकी जिम्मेदारी है।</p>
 <div class="academy-grid">
  <div class="metric"><div class="muted">Learning progress</div><strong id="academyProgress">0%</strong></div>
  <div class="metric"><div class="muted">Lessons completed</div><strong id="academyDone">0 / 8</strong></div>
  <div class="metric"><div class="muted">Recommended mode</div><strong>DEMO FIRST</strong></div>
 </div>
 <div style="height:9px;background:var(--border,#ddd);border-radius:9px;overflow:hidden;margin-top:12px"><div id="academyBar" style="height:100%;width:0%;background:var(--accent,#4788d8)"></div></div>
</div>
<div class="academy-card">
 <h3>आपको app किस क्रम में इस्तेमाल करना चाहिए?</h3>
 <div class="academy-step"><span class="academy-num">1</span><div><strong>Market Health देखें</strong><div class="academy-muted">पहले check करें कि data उपलब्ध और fresh है या नहीं। पुराने या missing data पर decision न लें।</div></div></div>
 <div class="academy-step"><span class="academy-num">2</span><div><strong>Market Scanner समझें</strong><div class="academy-muted">यह अलग-अलग coins में trend और technical setups खोजता है। हर result trade करने लायक नहीं होता।</div></div></div>
 <div class="academy-step"><span class="academy-num">3</span><div><strong>MTF Confluence देखें</strong><div class="academy-muted">5m, 15m, 1h और 4h जैसे timeframes की दिशा compare करें। अलग-अलग timeframe में conflict हो तो सावधानी रखें।</div></div></div>
 <div class="academy-step"><span class="academy-num">4</span><div><strong>Entry, Stop Loss और Target समझें</strong><div class="academy-muted">Entry संभावित प्रवेश मूल्य है। Stop Loss नुकसान सीमित करने का स्तर है। Target संभावित लाभ का स्तर है। ये execution की guarantee नहीं हैं।</div></div></div>
 <div class="academy-step"><span class="academy-num">5</span><div><strong>Backtest और Risk Lab चलाएँ</strong><div class="academy-muted">पुराने data पर strategy की जाँच करें। Fees, slippage, drawdown और sample size जरूर देखें।</div></div></div>
 <div class="academy-step"><span class="academy-num">6</span><div><strong>पहले Paper Trading करें</strong><div class="academy-muted">बिना वास्तविक पैसे के entry, exit और discipline का अभ्यास करें।</div></div></div>
</div>
<div class="academy-card">
 <h3>CALL, PUT और WAIT का मतलब</h3>
 <div class="academy-grid">
  <div class="academy-card"><strong>CALL / BULLISH</strong><p>Price ऊपर जाने की संभावना के पक्ष में technical संकेत हैं। यह खरीदने का आदेश नहीं है।</p></div>
  <div class="academy-card"><strong>PUT / BEARISH</strong><p>Price नीचे जाने की संभावना के पक्ष में technical संकेत हैं। यह बेचने का आदेश नहीं है।</p></div>
  <div class="academy-card"><strong>WAIT / NEUTRAL</strong><p>स्पष्ट setup नहीं है या indicators में disagreement है। Trade न करना भी एक अच्छा decision हो सकता है।</p></div>
 </div>
</div>
<div class="academy-card">
 <h3>AI Score और Confidence कैसे समझें?</h3>
 <p>Score अलग-अलग technical conditions को जोड़कर बनाया गया ranking value हो सकता है। उदाहरण के लिए trend, RSI, volume और timeframe agreement।</p>
 <ul>
  <li>High score का अर्थ केवल अधिक rule confirmations हो सकता है।</li>
  <li>70 score का मतलब 70% जीतने की संभावना नहीं है।</li>
  <li>Confidence तभी वास्तविक probability के करीब माना जा सकता है जब पर्याप्त out-of-sample data पर calibration प्रमाणित हो।</li>
  <li>कम sample size या पुराना data हो तो score पर कम भरोसा करें।</li>
 </ul>
</div>
<div class="academy-card">
 <h3>Indicator Dictionary — आसान भाषा में</h3>
 <input type="search" id="academySearch" placeholder="Search: RSI, EMA, ATR, MACD, drawdown...">
 <div id="academyGlossary">
  <details data-search="ema exponential moving average trend"><summary>EMA — Exponential Moving Average</summary><p>EMA हाल की कीमतों को ज्यादा महत्व देकर औसत trend दिखाता है। Price EMA के ऊपर होना bullish context दे सकता है, लेकिन अकेले entry signal नहीं है।</p></details>
  <details data-search="rsi relative strength index momentum overbought oversold"><summary>RSI — Relative Strength Index</summary><p>RSI momentum मापता है। 70 से ऊपर overbought और 30 से नीचे oversold कहा जाता है, लेकिन strong trend में यह लंबे समय तक ऐसा रह सकता है।</p></details>
  <details data-search="macd moving average convergence divergence momentum"><summary>MACD</summary><p>दो moving averages के अंतर से momentum और trend change समझने में मदद करता है। यह lagging indicator है।</p></details>
  <details data-search="atr average true range volatility stop loss"><summary>ATR — Average True Range</summary><p>ATR price volatility मापता है। बड़ा ATR मतलब सामान्य price movement बड़ा है। यह direction नहीं बताता।</p></details>
  <details data-search="volume trading activity liquidity"><summary>Volume</summary><p>किसी समय में कितनी trading हुई। Volume बढ़ना interest दिखा सकता है, लेकिन अकेले bullish या bearish नहीं बताता।</p></details>
  <details data-search="support resistance price levels"><summary>Support और Resistance</summary><p>Support वह क्षेत्र जहाँ गिरावट रुक सकती है। Resistance वह क्षेत्र जहाँ बढ़त रुक सकती है। ये exact दीवारें नहीं, संभावित zones हैं।</p></details>
  <details data-search="mtf multi timeframe confluence"><summary>MTF — Multi-Timeframe Analysis</summary><p>अलग-अलग timeframes को compare करना। कई timeframes की सहमति setup को मजबूत कर सकती है, पर success सुनिश्चित नहीं करती।</p></details>
  <details data-search="drawdown peak equity loss"><summary>Drawdown</summary><p>Account या strategy की पिछली highest equity से नीचे आने की गिरावट। बड़ा drawdown recovery को कठिन बना सकता है।</p></details>
  <details data-search="win rate accuracy winning trades"><summary>Win Rate</summary><p>कुल resolved trades में winning trades का प्रतिशत। High win rate के बावजूद बड़े losses से strategy घाटे में हो सकती है।</p></details>
  <details data-search="profit factor gross profit gross loss"><summary>Profit Factor</summary><p>Gross profit ÷ Gross loss। 1 से ऊपर historical profit अधिक रहा, लेकिन fees और out-of-sample performance भी जाँचें।</p></details>
  <details data-search="slippage fees spread execution"><summary>Fees, Spread और Slippage</summary><p>Trading cost और execution price का अंतर। Backtest में इन्हें शामिल न करने पर result वास्तविकता से बेहतर दिख सकता है।</p></details>
  <details data-search="monte carlo simulation randomness"><summary>Monte Carlo Simulation</summary><p>Historical trade outcomes को अलग-अलग क्रम में रखकर संभावित drawdown scenarios देखना। यह भविष्य की prediction नहीं है।</p></details>
  <details data-search="liquidity order book bid ask"><summary>Liquidity और Order Book</summary><p>कितनी आसानी से किसी asset को trade किया जा सकता है। कम liquidity में spread और slippage बढ़ सकते हैं।</p></details>
  <details data-search="funding rate open interest futures derivatives"><summary>Funding Rate और Open Interest</summary><p>Funding perpetual futures में long और short positions के बीच payment है। Open Interest खुले contracts का कुल माप है। दोनों market positioning समझने में मदद कर सकते हैं।</p></details>
  <details data-search="expiry timeout horizon candles"><summary>Horizon / Expiry</summary><p>किसी signal को कितने समय या कितनी candles तक evaluate किया जाएगा। अलग horizon पर result अलग हो सकता है।</p></details>
 </div>
</div>
<div class="academy-card">
 <h3>Backtest और Validation में क्या अंतर है?</h3>
 <ul>
  <li><strong>Backtest:</strong> पुराने historical data पर नियम लागू करके performance देखना।</li>
  <li><strong>Walk-forward:</strong> समय के अलग-अलग हिस्सों में strategy को जाँचना। वास्तविक out-of-sample testing जरूरी है।</li>
  <li><strong>Outcome validation:</strong> Entry के बाद price ने target या stop को छुआ या नहीं, यह जाँचना।</li>
  <li><strong>Monte Carlo:</strong> Trade sequence बदलकर drawdown और capital risk scenarios समझना।</li>
 </ul>
 <p class="academy-muted">अलग-अलग modules में sample size, fees, slippage, candle resolution और assumptions अलग हो सकते हैं। दो reports को सीधे compare करने से पहले methodology पढ़ें।</p>
</div>
<div class="academy-card">
 <h3>Trade से पहले मेरी checklist</h3>
 <div id="academyChecklist">
  <label class="academy-check"><input type="checkbox" data-check="1"> मैंने confirm किया कि market data fresh है।</label>
  <label class="academy-check"><input type="checkbox" data-check="2"> मैंने trend और multiple timeframes देखे हैं।</label>
  <label class="academy-check"><input type="checkbox" data-check="3"> मैंने entry, stop loss और target समझे हैं।</label>
  <label class="academy-check"><input type="checkbox" data-check="4"> मैंने position size और संभावित नुकसान calculate किया है।</label>
  <label class="academy-check"><input type="checkbox" data-check="5"> मैंने fees, spread और slippage को ध्यान में रखा है।</label>
  <label class="academy-check"><input type="checkbox" data-check="6"> मैं loss होने पर revenge trading नहीं करूँगा।</label>
  <label class="academy-check"><input type="checkbox" data-check="7"> मैंने पहले paper trading या पर्याप्त testing की है।</label>
 </div>
 <div id="academyChecklistStatus" class="academy-muted">0 / 7 completed</div>
</div>
<div class="academy-card">
 <h3>आपकी पहली सीख — Risk Management</h3>
 <p>Position size तय करने से पहले यह तय करें कि trade गलत होने पर कितना नुकसान स्वीकार कर सकते हैं।</p>
 <p><strong>उदाहरण:</strong> ₹10,000 capital और 1% risk का मतलब अधिकतम ₹100 planned risk है। यदि entry और stop loss के बीच दूरी 2% है, तो approximate position value ₹5,000 होगी — fees और slippage अलग से।</p>
 <p class="academy-muted">यह केवल गणितीय उदाहरण है, निवेश की सलाह नहीं। Leverage से वास्तविक नुकसान तेजी से बढ़ सकता है।</p>
</div>
<div class="academy-card">
 <h3>Learning lessons</h3>
 <div id="academyLessons">
  <label class="academy-check"><input type="checkbox" data-lesson="1"> मैं CALL, PUT और WAIT का अर्थ समझता हूँ।</label>
  <label class="academy-check"><input type="checkbox" data-lesson="2"> मैं EMA, RSI और MACD का basic उपयोग समझता हूँ।</label>
  <label class="academy-check"><input type="checkbox" data-lesson="3"> मैं MTF और market trend समझता हूँ।</label>
  <label class="academy-check"><input type="checkbox" data-lesson="4"> मैं AI score को guaranteed probability नहीं मानता।</label>
  <label class="academy-check"><input type="checkbox" data-lesson="5"> मैं Stop Loss और position sizing समझता हूँ।</label>
  <label class="academy-check"><input type="checkbox" data-lesson="6"> मैं Backtest और Win Rate की सीमाएँ समझता हूँ।</label>
  <label class="academy-check"><input type="checkbox" data-lesson="7"> मैं Drawdown और Monte Carlo समझता हूँ।</label>
  <label class="academy-check"><input type="checkbox" data-lesson="8"> मैं पहले Demo/Paper Trading करूँगा।</label>
 </div>
</div>
<div class="academy-card">
 <h3>सबसे जरूरी नियम</h3>
 <p><strong>WAIT भी एक valid signal है।</strong> किसी भी AI score के कारण जल्दबाजी में trade न करें। पहले data, setup, risk और अपनी strategy की testing समझें। इस dashboard को learning और research tool की तरह इस्तेमाल करें।</p>
</div>
</section>
'''
    js=r'''
<script id="beginnerAcademyEngine">
(()=>{
'use strict';
const root=document.getElementById('aiBeginnerAcademyPro');
if(!root)return;
const $=id=>document.getElementById(id);
const KEY='atbp_beginner_academy_v1';
let saved={};
try{saved=JSON.parse(localStorage.getItem(KEY)||'{}')||{}}catch(e){}
saved.lessons=saved.lessons||{};
saved.checks=saved.checks||{};
function persist(){localStorage.setItem(KEY,JSON.stringify(saved))}
function refresh(){
 const done=Object.values(saved.lessons).filter(Boolean).length;
 const pct=Math.round(done/8*100);
 $('academyProgress').textContent=pct+'%';
 $('academyDone').textContent=done+' / 8';
 $('academyBar').style.width=pct+'%';
 const checks=Object.values(saved.checks).filter(Boolean).length;
 $('academyChecklistStatus').textContent=checks+' / 7 completed';
}
root.querySelectorAll('[data-lesson]').forEach(el=>{
 const k=el.dataset.lesson;
 el.checked=!!saved.lessons[k];
 el.addEventListener('change',()=>{saved.lessons[k]=el.checked;persist();refresh()});
});
root.querySelectorAll('[data-check]').forEach(el=>{
 const k=el.dataset.check;
 el.checked=!!saved.checks[k];
 el.addEventListener('change',()=>{saved.checks[k]=el.checked;persist();refresh()});
});
$('academySearch').addEventListener('input',e=>{
 const q=e.target.value.trim().toLowerCase();
 root.querySelectorAll('#academyGlossary details').forEach(d=>{
  const match=(d.textContent+' '+(d.dataset.search||'')).toLowerCase().includes(q);
  d.style.display=match?'':'none';
  if(q&&match)d.open=true;
  if(!q)d.open=false;
 });
});
$('academyReset').addEventListener('click',()=>{
 if(!confirm('Reset all Academy lessons and checklist progress?'))return;
 saved={lessons:{},checks:{}};
 persist();
 root.querySelectorAll('[data-lesson],[data-check]').forEach(el=>el.checked=false);
 refresh();
});
refresh();
})();
</script>
'''
    if '</body>' not in s:
        raise SystemExit('Closing body tag missing; no changes made.')
    s=s.replace('</body>',section+js+'\n</body>',1)
    p.write_text(s)

print("Beginner Academy installed.")
