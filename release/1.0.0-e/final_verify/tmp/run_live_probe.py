import json
import os
import subprocess
import time

ROOT = r"D:\eureka_agent"
WU = os.path.join(ROOT, "cherry-studio-v1.9", "dist", "win-unpacked")
RUNTIME = os.path.join(WU, "resources", "runtime")
PY = os.path.join(RUNTIME, "python", "python.exe")
OUT = os.path.join(ROOT, "test_reports", "release_1_0_0_e", "final_verify")
TMP = os.path.join(OUT, "tmp")
CHILD = os.path.join(TMP, "probe_child.py")
EMPTY = os.path.join(TMP, "empty_root")
CWD = os.path.join(OUT, "probe_cwd")

os.makedirs(EMPTY, exist_ok=True)
os.makedirs(CWD, exist_ok=True)

DROP = {
    "EXA_API_KEY", "PARALLEL_API_KEY", "DEEPSEEK_API_KEY", "EUREKA_DEEPSEEK_API_KEY",
    "EUREKA_SEARCH_PROVIDER", "EUREKA_PROVIDER_KEYS_PATH", "EUREKA_PROJECT_ROOT",
    "EUREKA_FETCH_PROVIDER", "EUREKA_DEEPSEEK_BASE_URL", "F701_MODEL_BASE",
    "PYTHONPATH", "PYTHONHOME",
}


def snapshot():
    snap = {}
    pycache = pyc = tc = 0
    for dp, dn, fn in os.walk(WU):
        if os.path.basename(dp) == "__pycache__":
            pycache += 1
        for f in fn:
            p = os.path.join(dp, f)
            try:
                st = os.stat(p)
                snap[p] = [st.st_size, st.st_mtime_ns]
            except OSError:
                snap[p] = None
            if f.endswith(".pyc"):
                pyc += 1
            if f.startswith("test_context_") and f.endswith(".py"):
                tc += 1
    return snap, {"pycache": pycache, "pyc": pyc, "test_context": tc}


def diff(a, b):
    added = sorted(set(b) - set(a))
    removed = sorted(set(a) - set(b))
    changed = sorted(k for k in a if k in b and a[k] != b[k])
    return {"added": added[:20], "removed": removed[:20], "changed": changed[:20],
            "added_n": len(added), "removed_n": len(removed), "changed_n": len(changed)}


before, before_counts = snapshot()
env = os.environ.copy()
for k in list(env.keys()):
    if k in DROP or k.upper().startswith("EUREKA_"):
        env.pop(k, None)
env["PYTHONDONTWRITEBYTECODE"] = "1"
env["PYTHONUTF8"] = "1"
env["PYTHONIOENCODING"] = "utf-8"

res = {
    "python": PY,
    "python_exists": os.path.isfile(PY),
    "empty_root": EMPTY,
    "empty_root_was_empty": not any(fs for _, _, fs in os.walk(EMPTY)),
    "cwd": CWD,
    "env_dropped_sample": sorted(k for k in DROP),
    "env_eureka_remaining": sorted(k for k in env if k.upper().startswith("EUREKA_")),
    "before_count": len(before),
    "before_counts": before_counts,
    "calls": {},
}

runs = [
    ("websearch_b", ["websearch", "ses_probe_20261219_b"]),
    ("websearch_a", ["websearch", "ses_probe_20261219_a"]),
    ("webfetch_example", ["webfetch", "ses_probe_20261219_wf"]),
]
for label, args in runs:
    t0 = time.monotonic()
    rec = {}
    try:
        cp = subprocess.run(
            [PY, "-B", "-X", "utf8", CHILD] + args,
            cwd=CWD, env=env, capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=30,
            creationflags=0x08000000)
        rec["rc"] = cp.returncode
        rec["elapsed_s"] = round(time.monotonic() - t0, 3)
        try:
            rec["result"] = json.loads(cp.stdout.strip().splitlines()[-1])
        except Exception:
            rec["stdout_tail"] = cp.stdout[-2000:]
            rec["stderr_tail"] = cp.stderr[-2000:]
    except subprocess.TimeoutExpired as exc:
        rec["timeout"] = True
        rec["elapsed_s"] = round(time.monotonic() - t0, 3)
        rec["stderr_tail"] = str(exc.stderr)[-1000:] if exc.stderr else ""
    res["calls"][label] = rec

after, after_counts = snapshot()
res["after_count"] = len(after)
res["after_counts"] = after_counts
res["diff"] = diff(before, after)
res["empty_root_still_empty"] = not any(fs for _, _, fs in os.walk(EMPTY))

out_path = os.path.join(OUT, "live_probe_result.json")
with open(out_path, "w", encoding="utf-8") as f:
    json.dump(res, f, ensure_ascii=False, indent=2)
print(json.dumps(res, ensure_ascii=False, indent=2))
