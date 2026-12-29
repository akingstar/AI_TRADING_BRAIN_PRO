from pathlib import Path

p=Path("index.html")
s=p.read_text()

if 'id="aiSignalCalibration"' not in s:
    section=r'''
<section class="card" id="aiSignalCalibration">
<h2>AI Signal Reliability & Confidence Calibration</h2>
<div class="grid">
<div class="metric"><small>Evaluated Signals</small><strong id="calSamples">--</strong></div>
<div class="metric"><small>Overall Win Rate</small><strong id="calWin">--</strong></div>
<div class="metric"><small>Calibration Error</small><strong id="calError">--</strong></div>
<div class="metric"><small>Reliability Grade</small><strong id="calGrade">--</strong></div>
</div>
<div class="tablewrap">
<table>
<thead><tr><th>Confidence Band</th><th>Samples</th><th>Wins</th><th>Win Rate</th><th>Reliability</th></tr></thead>
<tbody id="calRows"><tr><td colspan="5">Waiting for outcome history…</td></tr></tbody>
</table>
</div>
<small id="calStatus">Historical outcome calibration. No predictive guarantee.</small>
</section>
'''
    s=s.replace("</body>",section+"\n</body>",1)

if "ATBP_SIGNAL_CALIBRATION_ENGINE" not in s:
    js=r'''
<script id="ATBP_SIGNAL_CALIBRATION_ENGINE">
(()=>{
"use strict";
const $=id=>document.getElementById(id);
const candidates=[
 "data/outcomes.json","data/outcome_validation.json",
 "data/history.json","data/performance.json"
];
const bands=[
 {name:"50–59",min:50,max:60},
 {name:"60–69",min:60,max:70},
 {name:"70–79",min:70,max:80},
 {name:"80–89",min:80,max:90},
 {name:"90–100",min:90,max:101}
];
const get=(o,...keys)=>{
 for(const k of keys)if(o&&o[k]!==undefined&&o[k]!==null)return o[k];
 return undefined;
};
function extract(data){
 const arrays=[];
 function walk(x,depth=0){
  if(depth>5||!x)return;
  if(Array.isArray(x)){
   if(x.length&&typeof x[0]==="object")arrays.push(x);
   return;
  }
  if(typeof x==="object")for(const v of Object.values(x))walk(v,depth+1);
 }
 walk(data);
 for(const arr of arrays){
  const records=arr.filter(x=>{
   const status=String(get(x,"status","outcome","result","evaluation_status")||"").toUpperCase();
   const hasOutcome=["WIN","WON","LOSS","LOST"].includes(status);
   const confidence=get(x,"confidence","score","signal_score");
   return hasOutcome&&Number.isFinite(Number(confidence));
  });
  if(records.length)return records.map(x=>{
   const status=String(get(x,"status","outcome","result","evaluation_status")).toUpperCase();
   return {confidence:Number(get(x,"confidence","score","signal_score")),win:status==="WIN"||status==="WON"};
  });
 }
 return [];
}
async function load(){
 const status=$("calStatus");
 status.textContent="Loading historical outcome datasets…";
 try{
  let records=[];
  const errors=[];
  for(const path of candidates){
   try{
    const r=await fetch(path+"?t="+Date.now(),{cache:"no-store"});
    if(!r.ok)continue;
    const data=await r.json();
    const found=extract(data);
    if(found.length){records=found;break;}
   }catch(e){errors.push(path);}
  }
  if(!records.length){
   $("calSamples").textContent="0";
   $("calWin").textContent="--";
   $("calError").textContent="--";
   $("calGrade").textContent="INSUFFICIENT";
   $("calRows").innerHTML='<tr><td colspan="5">No compatible evaluated outcome records found.</td></tr>';
   status.textContent="Calibration requires historical WIN/LOSS records with confidence scores. Pending compatible dataset.";
   return;
  }
  const overall=records.filter(x=>x.win).length/records.length*100;
  const populated=[];
  let weightedError=0,weight=0;
  $("calRows").innerHTML=bands.map(b=>{
   const subset=records.filter(x=>x.confidence>=b.min&&x.confidence<b.max);
   if(!subset.length)return `<tr><td>${b.name}</td><td>0</td><td>0</td><td>--</td><td>INSUFFICIENT</td></tr>`;
   const wins=subset.filter(x=>x.win).length;
   const rate=wins/subset.length*100;
   const avg=subset.reduce((a,x)=>a+x.confidence,0)/subset.length;
   const error=Math.abs(avg-rate);
   weightedError+=error*subset.length;weight+=subset.length;
   const reliability=subset.length<20?"LOW SAMPLE":error<=10?"GOOD":error<=20?"FAIR":"WEAK";
   populated.push(subset.length);
   return `<tr><td>${b.name}</td><td>${subset.length}</td><td>${wins}</td><td>${rate.toFixed(1)}%</td><td>${reliability}</td></tr>`;
  }).join("");
  const calibration=weight?weightedError/weight:0;
  $("calSamples").textContent=records.length;
  $("calWin").textContent=overall.toFixed(2)+"%";
  $("calError").textContent=calibration.toFixed(2)+" pp";
  $("calGrade").textContent=records.length<30?"INSUFFICIENT":calibration<=8?"GOOD":calibration<=15?"FAIR":"WEAK";
  status.textContent="Loaded "+records.length+" evaluated outcomes. Confidence bands are descriptive; no probability guarantee.";
 }catch(e){status.textContent="Calibration error: "+e.message;}
}
function init(){if($("calStatus"))load();}
if(document.readyState==="loading")document.addEventListener("DOMContentLoaded",init);else init();
})();
</script>
'''
    s=s.replace("</body>",js+"\n</body>",1)

p.write_text(s)
print("Signal calibration dashboard installed.")
