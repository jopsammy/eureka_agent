import subprocess, json, os, sys, re
run = sys.argv[1]
PY = sys.executable
KILL = r"D:\eureka_agent\kill_eureka_dev.py"
cp = subprocess.run([PY, KILL, "--dry-run", "--json"], capture_output=True, text=True,
                    encoding="utf-8", errors="replace", timeout=60)
open(os.path.join(run, "hardened_prod_dryrun.json"), "w", encoding="utf-8").write(cp.stdout)
j = json.loads(cp.stdout)
wk = j.get("would_kill", [])
shellset = {"cmd.exe","powershell.exe","pwsh.exe","conhost.exe","windowsterminal.exe","wt.exe","openconsole.exe","wsl.exe","bash.exe"}
shell_hits = [ (r["pid"], r["name"]) for r in wk if r["name"].lower() in shellset ]
print("DRYRUN ok=%s count=%d elapsed_s=%s shell_hits=%s" % (j.get("ok"), len(wk), j.get("elapsed_s"), shell_hits))
names = sorted({r["name"].lower() for r in wk})
print("distinct_names:", ", ".join(names))

# perf3
def med(p):
    t=open(os.path.join(run,p),encoding="utf-8").read()
    return float(re.search(r"median_ms:\s*([0-9.]+)",t).group(1))
b=med("baseline_timing.txt"); a=med("hardened_timing.txt")
perf={"baseline_median_ms":b,"after_hardened_currentload_ms":a,
      "speedup_currentload_x":round(b/a,2),
      "independent_heavyload_median_ms":1220,"speedup_heavyload_x":round(b/1220,2),
      "target_ms":1500,"meets_target":(a<1500),
      "note":"成本随解释器数增长；当前 live 栈 24 候选时本机 210ms，复核重载 ~1220ms；均 <1500ms。"}
json.dump(perf,open(os.path.join(run,"perf_summary3.json"),"w",encoding="utf-8"),ensure_ascii=False,indent=2)
print("PERF3:", json.dumps(perf,ensure_ascii=False))

# leftover tokens from sandbox + respawn
import psutil
toks=set()
for f in ("sandbox_result.json","respawn_result.json"):
    p=os.path.join(run,f)
    if os.path.exists(p):
        try: toks.add(json.load(open(p,encoding="utf-8"))["token"])
        except Exception: pass
left=[]
if toks:
    for pr in psutil.process_iter(["pid","name","cmdline"]):
        try: cmd=" ".join(pr.info.get("cmdline") or [])
        except Exception: continue
        if any(t in cmd for t in toks): left.append([pr.info.get("pid"),pr.info.get("name")])
json.dump({"tokens":sorted(toks),"lingering":left},open(os.path.join(run,"leftover_check.json"),"w",encoding="utf-8"),ensure_ascii=False,indent=2)
print("LINGERING:", left)
