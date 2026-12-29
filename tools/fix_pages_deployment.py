from pathlib import Path
import re, shutil, subprocess, sys

root=Path.cwd()
wf=root/".github/workflows/pages.yml"
if not wf.exists():
    raise SystemExit("pages.yml missing; deployment configuration needs recovery.")

workflow=wf.read_text()
paths=re.findall(r'(?m)^\s*path:\s*["\']?([^\'"\s#]+)',workflow)
publish="."
for candidate in paths:
    if candidate.startswith("${{"):
        continue
    publish=candidate.rstrip("/") or "."
    break

target=(root/publish/"index.html").resolve()
try:
    target.relative_to(root.resolve())
except ValueError:
    raise SystemExit("Unsafe Pages publish path; stopped.")

if not target.exists():
    alternatives=[root/"index.html",root/"docs/index.html",root/"public/index.html"]
    found=next((x for x in alternatives if x.exists()),None)
    if found is None:
        raise SystemExit(f"Published index not found: {target}")
    target=found.resolve()

backup=Path.home()/"AI_TRADING_BRAIN_PRO_backups"
backup.mkdir(exist_ok=True)
shutil.copy2(target,backup/f"pages-index-{__import__('time').strftime('%Y%m%d-%H%M%S')}.html")

html=target.read_text()
marker='id="atbpDeploymentRepair"'
if marker not in html:
    panel=r'''
<section id="atbpDeploymentRepair" style="margin:18px 0;padding:16px;border:2px solid #3985d6;border-radius:14px;background:rgba(40,120,210,.08);color:inherit">
<style>
#atbpDeploymentRepair .atbp-links{display:grid;grid-template-columns:repeat(auto-fit,minmax(145px,1fr));gap:9px;margin-top:12px}
#atbpDeploymentRepair a{display:block;padding:11px;border:1px solid #3985d6;border-radius:9px;text-decoration:none;color:inherit;font-weight:600}
#atbpDeploymentRepair p{font-size:13px;opacity:.8}
</style>
<h2>🚀 AI TRADING BRAIN PRO — Intelligence Modules</h2>
<p>Updated dashboard navigation · Learning · Strategy research · Risk management · Demo practice</p>
<div class="atbp-links" id="atbpModuleLinks"></div>
<p id="atbpModuleStatus">Loading available modules…</p>
</section>
<script id="atbpDeploymentNavigation">
(()=>{
const modules=[
['Guided Dashboard','aiGuidedDashboardPro'],
['Beginner Academy','aiBeginnerAcademyPro'],
['Interactive Decision Coach','aiDecisionCoachPro'],
['Trade Plan Builder','aiTradePlanBuilderPro'],
['Opportunity Scanner','aiOpportunityScanner'],
['MTF Trade Setup','aiMtfTradeSetup'],
['Signal Calibration','aiSignalCalibration'],
['Portfolio Risk PRO','aiPortfolioRiskPro'],
['Walk-Forward Backtest','aiWalkForwardPro'],
['Strategy Optimizer','aiStrategyOptimizerPro'],
['Monte Carlo Risk Lab','aiMonteCarloRiskLab'],
['Outcome Validator','aiObjectiveOutcomeValidator'],
['Signal Lifecycle','aiSignalLifecyclePro'],
['Unified Command Center','aiUnifiedCommandCenterPro']
];
const links=document.getElementById('atbpModuleLinks');
let available=0;
modules.forEach(([name,id])=>{
const section=document.getElementById(id);
if(!section)return;
available++;
const a=document.createElement('a');
a.href='#'+id;
a.textContent='↗ '+name;
links.appendChild(a);
});
document.getElementById('atbpModuleStatus').textContent=
available+' modules found on this published page. '+(available?'Select a module to open it.':'Modules are not present in this published HTML yet.');
})();
</script>
'''
    match=re.search(r'<body[^>]*>',html,re.I)
    if not match:
        raise SystemExit("HTML body tag missing; stopped safely.")
    html=html[:match.end()]+panel+html[match.end():]
    target.write_text(html)

print("Pages publish target:",target.relative_to(root))
print("Visible navigation installed.")
print("Existing module sections:",sum(1 for x in ["aiGuidedDashboardPro","aiBeginnerAcademyPro","aiDecisionCoachPro","aiTradePlanBuilderPro","aiOpportunityScanner","aiMtfTradeSetup","aiSignalCalibration","aiPortfolioRiskPro","aiWalkForwardPro","aiStrategyOptimizerPro","aiMonteCarloRiskLab","aiObjectiveOutcomeValidator","aiSignalLifecyclePro","aiUnifiedCommandCenterPro"] if f'id="{x}"' in html))
