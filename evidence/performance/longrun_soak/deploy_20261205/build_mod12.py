import subprocess, os, json, time, sys, glob

MOD = r"D:\eureka_agent\modules\模块12_集群树可视化"
DIST = os.path.join(MOD, "dist")
NPM = r"C:\Users\jopsa\AppData\Local\Programs\nodejs\npm.cmd"
OUT = r"D:\eureka_agent\test_reports\longrun_soak\deploy_20261205"
LOG = os.path.join(OUT, "mod12_build.log")

def dist_mtime():
    if not os.path.isdir(DIST):
        return None
    idx = os.path.join(DIST, "index.js")
    if os.path.exists(idx):
        return os.path.getmtime(idx)
    return max((os.path.getmtime(os.path.join(r, f)) for r, _, fs in os.walk(DIST) for f in fs), default=None)

forest = os.path.join(MOD, "src", "domain", "forest.ts")
res = {"mod": MOD, "forest_mtime": os.path.getmtime(forest) if os.path.exists(forest) else None,
       "dist_index_before": dist_mtime(), "ts": time.time()}

env = dict(os.environ)
env["CI"] = "1"
t0 = time.time()
with open(LOG, "w", encoding="utf-8", errors="replace") as lf:
    lf.write("=== npm run build :: %s ===\n" % MOD)
    try:
        # npm.cmd must be invoked via cmd; use shell-less list with npm.cmd works on win via CreateProcess? use cmd /c
        cmd = ["cmd", "/c", NPM, "run", "build"]
        p = subprocess.run(cmd, cwd=MOD, capture_output=True, text=True, timeout=300,
                           encoding="utf-8", errors="replace", env=env,
                           creationflags=0x08000000)
        lf.write(p.stdout or "")
        lf.write("\n=== STDERR ===\n")
        lf.write(p.stderr or "")
        res["rc"] = p.returncode
        res["elapsed_s"] = round(time.time() - t0, 1)
    except subprocess.TimeoutExpired as e:
        lf.write("\n!!! TIMEOUT 300s !!!\n")
        lf.write((e.stdout or "") if isinstance(e.stdout, str) else "")
        res["rc"] = None
        res["timeout"] = True
        res["elapsed_s"] = round(time.time() - t0, 1)
    except Exception as e:
        lf.write("\n!!! EXCEPTION: %r\n" % e)
        res["rc"] = None
        res["error"] = repr(e)
        res["elapsed_s"] = round(time.time() - t0, 1)

res["dist_index_after"] = dist_mtime()
res["dist_rebuilt"] = (res.get("dist_index_after") or 0) > (res.get("dist_index_before") or 0) + 1
res["ok"] = (res.get("rc") == 0 and res["dist_rebuilt"])
print(json.dumps(res, ensure_ascii=True, indent=2))
sys.exit(0 if res["ok"] else 1)
