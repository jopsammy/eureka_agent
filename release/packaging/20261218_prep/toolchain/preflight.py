import hashlib
import json
import os
import shutil
import subprocess
import time
from pathlib import Path

OUT = Path(r"D:\eureka_agent\test_reports\packaging_prep_20261218\toolchain")
CWD = r"D:\eureka_agent\cherry-studio-v1.9"
LOGS = OUT / "logs"
LOGS.mkdir(parents=True, exist_ok=True)


def sha256(path: Path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest().upper()


WATCH_FILES = [
    Path(CWD) / "pnpm-workspace.yaml",
    Path(CWD) / "pnpm-lock.yaml",
    Path(CWD) / "package.json",
    Path(CWD) / "electron-builder.yml",
    Path(CWD) / "src" / "main" / "apiServer" / "generated" / "openapi-spec.json",
]

before = {}
for p in WATCH_FILES:
    if p.exists():
        st = p.stat()
        before[str(p)] = {"sha256": sha256(p), "mtime": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(st.st_mtime)), "size": st.st_size}

pnpm = shutil.which("pnpm")
node = shutil.which("node")
print(json.dumps({"pnpm": pnpm, "node": node}, ensure_ascii=False))

commands = [
    {"name": "electron-builder --version", "argv": ["cmd.exe", "/d", "/s", "/c", r"node_modules\.bin\electron-builder.cmd --version"]},
    {"name": "electron-vite --version", "argv": ["cmd.exe", "/d", "/s", "/c", r"node_modules\.bin\electron-vite.cmd --version"]},
    {"name": "tsx --version", "argv": ["cmd.exe", "/d", "/s", "/c", r"node_modules\.bin\tsx.cmd --version"]},
    {"name": "pnpm --version", "argv": ["cmd.exe", "/d", "/s", "/c", "pnpm --version"]},
    {"name": "node --version", "argv": [node, "--version"]},
    {"name": "pnpm openapi:check", "argv": ["cmd.exe", "/d", "/s", "/c", "pnpm openapi:check"]},
]

results = []
for cmd in commands:
    name = cmd["name"]
    started = time.time()
    rec = {"name": name, "argv": cmd["argv"], "cwd": CWD, "timeout_s": 120}
    try:
        proc = subprocess.run(
            cmd["argv"],
            cwd=CWD,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=120,
        )
        rec["rc"] = proc.returncode
        rec["stdout"] = proc.stdout
        rec["stderr"] = proc.stderr
    except subprocess.TimeoutExpired as e:
        rec["rc"] = "TIMEOUT"
        rec["stdout"] = e.stdout if isinstance(e.stdout, str) else ""
        rec["stderr"] = e.stderr if isinstance(e.stderr, str) else ""
    rec["elapsed_s"] = round(time.time() - started, 2)
    safe = name.replace(" ", "_").replace("--", "").replace(":", "_").replace("/", "_")
    log_path = LOGS / f"{safe}.log"
    log_path.write_text(
        f"$ {' '.join(cmd['argv'])}\n# cwd={CWD}\n# rc={rec['rc']}\n# elapsed_s={rec['elapsed_s']}\n--- stdout ---\n{rec['stdout']}\n--- stderr ---\n{rec['stderr']}\n",
        encoding="utf-8",
    )
    rec["log"] = str(log_path)
    results.append(rec)
    print(json.dumps({"name": name, "rc": rec["rc"], "elapsed_s": rec["elapsed_s"]}, ensure_ascii=False))

after = {}
for p in WATCH_FILES:
    if p.exists():
        st = p.stat()
        after[str(p)] = {"sha256": sha256(p), "mtime": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(st.st_mtime)), "size": st.st_size}

unchanged = {k: before.get(k) == after.get(k) for k in set(before) | set(after)}
out = {"results": results, "watch_before": before, "watch_after": after, "watch_unchanged": unchanged}
(OUT / "preflight_result.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps({"unchanged": unchanged}, ensure_ascii=False))
