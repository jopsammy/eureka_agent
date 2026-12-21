import hashlib
import json
import os
import pathlib
import re
import subprocess
import time

ROOT = pathlib.Path(r"D:\eureka_agent")
CHERRY = ROOT / "cherry-studio-v1.9"
EVID = ROOT / "test_reports" / "packaging_prep_20261218" / "prepack_recheck"
NODE = r"C:\Users\jopsa\AppData\Local\Programs\nodejs\node.exe"
PNPM_CMD = r"C:\Users\jopsa\AppData\Roaming\npm\node_global\pnpm.cmd"


def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest().upper()


def run(args, timeout, cwd=CHERRY):
    started = time.time()
    timed_out = False
    try:
        proc = subprocess.run(
            args,
            cwd=str(cwd),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
        )
        rc = proc.returncode
        stdout = proc.stdout
        stderr = proc.stderr
    except subprocess.TimeoutExpired as exc:
        timed_out = True
        rc = None
        stdout = exc.stdout or ""
        stderr = exc.stderr or ""
        if isinstance(stdout, bytes):
            stdout = stdout.decode("utf-8", "replace")
        if isinstance(stderr, bytes):
            stderr = stderr.decode("utf-8", "replace")
    return {
        "command": args,
        "cwd": str(cwd),
        "rc": rc,
        "timed_out": timed_out,
        "elapsed_seconds": round(time.time() - started, 2),
        "stdout": stdout,
        "stderr": stderr,
    }


def processes():
    ps = (
        "Get-CimInstance Win32_Process | Where-Object { $_.Name -match 'node|electron|python|eureka-tui' } "
        "| Select-Object ProcessId,Name,CommandLine | ConvertTo-Json -Depth 3"
    )
    proc = subprocess.run(
        ["powershell", "-NoProfile", "-Command", ps],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=30,
    )
    try:
        data = json.loads(proc.stdout) if proc.stdout.strip() else []
    except Exception:
        data = []
    if isinstance(data, dict):
        data = [data]
    return [
        {"pid": i.get("ProcessId"), "name": i.get("Name"), "cmd": (i.get("CommandLine") or "")[:220]}
        for i in data
    ]


result = {"generated_at": time.strftime("%Y-%m-%d %H:%M:%S")}

# 1. preflight
pf = run([NODE, "scripts/packaging-preflight.js"], timeout=180)
(EVID / "preflight.log").write_text(pf["stdout"] + "\n---STDERR---\n" + pf["stderr"], encoding="utf-8")
m = re.findall(r"PASS=(\d+)\s+WARN=(\d+)\s+FAIL=(\d+)", pf["stdout"])
summary_counts = None
if m:
    summary_counts = {"PASS": int(m[-1][0]), "WARN": int(m[-1][1]), "FAIL": int(m[-1][2])}
pf_lines = pf["stdout"].splitlines()
pass_lines = [l for l in pf_lines if "[PASS]" in l]
warn_lines = [l for l in pf_lines if "[WARN]" in l]
fail_lines = [l for l in pf_lines if "[FAIL]" in l]
result["preflight"] = {
    "rc": pf["rc"],
    "timed_out": pf["timed_out"],
    "elapsed_seconds": pf["elapsed_seconds"],
    "counts": summary_counts,
    "pass_count": len(pass_lines),
    "warn_count": len(warn_lines),
    "fail_count": len(fail_lines),
    "warn_lines": warn_lines[:20],
    "fail_lines": fail_lines[:20],
    "stdout_bytes": len(pf["stdout"].encode("utf-8")),
    "stderr_tail": pf["stderr"][-1000:],
}
(EVID / "preflight_summary.json").write_text(
    json.dumps(
        {
            "counts": summary_counts,
            "rc": pf["rc"],
            "timed_out": pf["timed_out"],
            "elapsed_seconds": pf["elapsed_seconds"],
            "warn_lines": warn_lines[:50],
            "fail_lines": fail_lines[:50],
            "last_5_lines": pf_lines[-5:],
        },
        ensure_ascii=False,
        indent=2,
    ),
    encoding="utf-8",
)

# 2. openapi:check (read-only) + spec hash pre/post
spec = CHERRY / "src" / "main" / "apiServer" / "generated" / "openapi-spec.json"
spec_before = {"exists": spec.exists(), "sha256": sha256_file(spec), "mtime_ns": spec.stat().st_mtime_ns, "size": spec.stat().st_size}
oa = run(["cmd.exe", "/d", "/s", "/c", "pnpm openapi:check"], timeout=120)
spec_after = {"exists": spec.exists(), "sha256": sha256_file(spec), "mtime_ns": spec.stat().st_mtime_ns, "size": spec.stat().st_size}
(EVID / "openapi_check.txt").write_text(
    f"$ cmd.exe /d /s /c pnpm openapi:check\n# cwd={CHERRY}\n# rc={oa['rc']}\n# elapsed_s={oa['elapsed_seconds']}\n"
    f"# timed_out={oa['timed_out']}\n\n--- stdout ---\n{oa['stdout']}\n--- stderr ---\n{oa['stderr']}\n",
    encoding="utf-8",
)
result["openapi_check"] = {
    "rc": oa["rc"],
    "timed_out": oa["timed_out"],
    "elapsed_seconds": oa["elapsed_seconds"],
    "passed": "openapi:check passed" in oa["stdout"],
    "stdout": oa["stdout"].strip(),
    "stderr": oa["stderr"].strip(),
    "spec_unchanged": spec_before == spec_after,
    "spec_before": spec_before,
    "spec_after": spec_after,
}

# 3. post process snapshot + dev log evidence
procs = processes()
logp = ROOT / "test_reports" / "start_dev_latest.log"
tail = ""
if logp.exists():
    tail = "\n".join(logp.read_text(encoding="utf-8", errors="replace").splitlines()[-8:])
result["post_dev_processes"] = {
    "count": len(procs),
    "start_dev_running": any("start_dev.py" in (p["cmd"] or "") for p in procs),
    "electron_vite_preview": any("electron-vite.js preview" in (p["cmd"] or "") for p in procs),
    "electron_running": any(p["name"] == "electron.exe" for p in procs),
    "eureka_tui_running": any((p["name"] or "").lower() == "eureka-tui.exe" for p in procs),
    "kernel_server_src": any("server.py" in (p["cmd"] or "") and "23336" in (p["cmd"] or "") for p in procs),
    "processes": procs,
}
result["dev_log"] = {
    "path": str(logp),
    "size": logp.stat().st_size if logp.exists() else None,
    "mtime": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(logp.stat().st_mtime)) if logp.exists() else None,
    "tail": tail,
}
(EVID / "dev_processes_post.json").write_text(json.dumps(procs, ensure_ascii=False, indent=2), encoding="utf-8")

(EVID / "checks.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
print(
    json.dumps(
        {
            "preflight_counts": summary_counts,
            "preflight_rc": pf["rc"],
            "preflight_elapsed_s": pf["elapsed_seconds"],
            "openapi_rc": oa["rc"],
            "openapi_passed": "openapi:check passed" in oa["stdout"],
            "openapi_spec_unchanged": spec_before == spec_after,
            "post_dev": {k: v for k, v in result["post_dev_processes"].items() if k != "processes"},
            "dev_log_mtime": result["dev_log"]["mtime"],
        },
        ensure_ascii=False,
        indent=2,
    )
)
