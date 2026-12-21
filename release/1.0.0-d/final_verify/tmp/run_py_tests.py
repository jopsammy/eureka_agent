import json, os, subprocess, sys, time
from pathlib import Path

ROOT = Path(r"D:\eureka_agent")
FV = ROOT / "test_reports" / "release_1_0_0_d" / "final_verify"
TMP = FV / "tmp"
WIN = ROOT / "cherry-studio-v1.9" / "dist" / "win-unpacked"
PY = WIN / "resources" / "runtime" / "python" / "python.exe"
RUNTIME = WIN / "resources" / "runtime"

env = {k: v for k, v in os.environ.items() if not k.upper().startswith("EUREKA_") and k.upper() not in ("PYTHONPATH", "PYTHONHOME")}
env["PYTHONDONTWRITEBYTECODE"] = "1"
env["PYTHONIOENCODING"] = "utf-8"

def snapshot():
    files = {}
    for p in WIN.rglob("*"):
        if p.is_file():
            st = p.stat()
            files[str(p.relative_to(WIN))] = (st.st_size, st.st_mtime_ns)
    return files

before = snapshot()
results = {}

def run(name, args, timeout=30, stdin=None):
    t0 = time.time()
    try:
        cp = subprocess.run([str(PY)] + args, cwd=str(TMP), env=env, capture_output=True, timeout=timeout)
        rc = cp.returncode
        out = cp.stdout.decode("utf-8", "replace")
        err = cp.stderr.decode("utf-8", "replace")
        timed_out = False
    except subprocess.TimeoutExpired as e:
        rc = "TIMEOUT"
        out = (e.stdout or b"").decode("utf-8", "replace")
        err = (e.stderr or b"").decode("utf-8", "replace")
        timed_out = True
    results[name] = {"args": args, "rc": rc, "timed_out": timed_out, "elapsed": round(time.time() - t0, 2),
                     "stdout": out, "stderr": err}

find_code = (
    "import importlib.util, json, sys\n"
    "a=importlib.util.find_spec('模块0_核适配层')\n"
    "b=importlib.util.find_spec('模块i_EurekaProkaryon')\n"
    "c=importlib.util.find_spec('模块i_EurekaProkaryon.aep.shard_worker')\n"
    "print(json.dumps({'m0': a.origin if a else None, 'mp': b.origin if b else None, 'shard': c.origin if c else None, 'syspath': sys.path}, ensure_ascii=False))\n"
)
run("find_spec", ["-c", find_code])
run("help_standalone", ["-m", "模块0_核适配层.u0_kernel_standalone", "--help"])
const_code = (
    "import json\n"
    "import 模块0_核适配层.kernel_guardian as kg\n"
    "import 模块0_核适配层.f34_hang_guard as f34\n"
    "import 模块0_核适配层.u0_aux_guardian as aux\n"
    "print(json.dumps({'kg_MIN_AVAIL_MB': kg.MIN_AVAIL_MB, 'kg_MIN_SPAWN_AVAIL_MB': kg.MIN_SPAWN_AVAIL_MB, "
    "'kg_RESOURCE_WARN_MB': kg.RESOURCE_WARN_MB, 'kg_RESOURCE_POLICY_VERSION': kg.RESOURCE_POLICY_VERSION, "
    "'f34_DEFAULT_MIN_AVAIL_MB': f34.DEFAULT_MIN_AVAIL_MB, 'aux_MIN_AVAIL_MB': aux.MIN_AVAIL_MB}, ensure_ascii=False))\n"
)
run("consts", ["-c", const_code])
bridge_code = (
    "import sys, json\n"
    "sys.path.insert(0, r'%s')\n"
    "import bridge_guardian\n"
    "print(json.dumps({'file': bridge_guardian.__file__}, ensure_ascii=False))\n" % str(RUNTIME)
)
run("bridge_guardian", ["-c", bridge_code])
run("shard_worker_help", ["-m", "模块i_EurekaProkaryon.aep.shard_worker", "--help"])
run("standalone_status", ["-m", "模块0_核适配层.u0_kernel_standalone", "--status"])

after = snapshot()
added = sorted(set(after) - set(before))
removed = sorted(set(before) - set(after))
changed = sorted(k for k in set(before) & set(after) if before[k] != after[k])
results["_win_unpacked_diff"] = {"added": added, "removed": removed, "changed": changed,
                                 "before_count": len(before), "after_count": len(after)}
(FV / "py_tests.json").write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
for k, v in results.items():
    if k.startswith("_"):
        print(k, json.dumps(v, ensure_ascii=False))
    else:
        print("==", k, "rc=", v["rc"], "elapsed=", v["elapsed"], "out=", v["stdout"][:500].replace("\n", " | "), "err=", v["stderr"][:300].replace("\n", " | "))
