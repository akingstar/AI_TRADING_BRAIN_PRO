from pathlib import Path
import re, shutil, subprocess, time

root=Path.cwd()
scanner=root/"scripts/cloud_scanner.py"
workflow=root/".github/workflows/pages.yml"
if not scanner.exists() or not workflow.exists():
    raise SystemExit("Required cloud files missing.")

backup=Path.home()/"AI_TRADING_BRAIN_PRO_backups"
backup.mkdir(exist_ok=True)
stamp=time.strftime("%Y%m%d-%H%M%S")
shutil.copy2(scanner,backup/f"cloud_scanner-{stamp}.py")
shutil.copy2(workflow,backup/f"pages-{stamp}.yml")

s=scanner.read_text()
start=s.index("BASE = ")
end=s.index("\ndef ema(",start)

replacement='''BASES = [
    "https://data-api.binance.vision/api/v3",
    "https://api.binance.com/api/v3",
    "https://api1.binance.com/api/v3",
]

def api(path):
    failures = []
    for base in BASES:
        req = urllib.request.Request(
            base + path,
            headers={"User-Agent": "AI-Trading-Brain-Pro/1.0"}
        )
        try:
            with urllib.request.urlopen(req, timeout=20) as response:
                return json.loads(response.read())
        except urllib.error.HTTPError as exc:
            failures.append(f"{base}: HTTP {exc.code}")
            if exc.code not in (403, 451, 418, 429, 500, 502, 503, 504):
                raise
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            failures.append(f"{base}: {exc}")
    raise RuntimeError("All Binance market-data endpoints failed: " + " | ".join(failures))
'''
s=s[:start]+replacement+s[end:]
scanner.write_text(s)

w=workflow.read_text()
pattern=r'(?m)^      - name: Build versioned market API\n.*?(?=^      - name: Upload website and cloud data)'
fixed='''      - name: Build versioned market API
        run: |
          python scripts/build_health_report.py
          python scripts/build_market_api.py

'''
w2,n=re.subn(pattern,fixed,w,flags=re.S)
if n!=1:
    raise SystemExit(f"Could not safely repair workflow build step; matches={n}")
workflow.write_text(w2)

ignore=root/".gitignore"
existing=ignore.read_text() if ignore.exists() else ""
rules=["*.bak","*.bak.*","*.bak_*","*.backup"]
with ignore.open("a") as f:
    for rule in rules:
        if rule not in existing.splitlines():
            f.write(rule+"\n")

subprocess.run(["python","-m","py_compile",str(scanner)],check=True)
subprocess.run(["git","add",".gitignore","scripts/cloud_scanner.py",".github/workflows/pages.yml"],check=True)

tracked=subprocess.check_output(["git","ls-files"],text=True).splitlines()
backup_files=[x for x in tracked if re.search(r'(^|/)[^/]*\.bak(?:[./_-]|$)',x)]
if backup_files:
    subprocess.run(["git","rm","--cached","-f","--",*backup_files],check=True)

subprocess.run(["git","add",".gitignore","scripts/cloud_scanner.py",".github/workflows/pages.yml"],check=True)
print("Binance endpoint fallback installed.")
print("Workflow YAML build step repaired.")
print("Tracked backup files removed:",len(backup_files))
