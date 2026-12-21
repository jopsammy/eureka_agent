import json
import pathlib
import shutil
import subprocess
import sys
import time

ROOT = pathlib.Path(r"D:\eureka_agent\cherry-studio-v1.9")
OUT = pathlib.Path(r"D:\eureka_agent\test_reports\installer_pages_1_0_0_c")
NODE = shutil.which("node")
assert NODE, "node.exe not found in PATH"


def run(args, name):
    started = time.monotonic()
    p = subprocess.run(
        [NODE, *args],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=240,
        creationflags=0x08000000,
    )
    elapsed = round(time.monotonic() - started, 3)
    text = f"cmd: node {' '.join(args)} (cwd={ROOT})\n[rc={p.returncode}] elapsed={elapsed}s\n--- stdout ---\n{p.stdout}\n--- stderr ---\n{p.stderr}\n"
    (OUT / name).write_text(text, encoding="utf-8")
    return {"rc": p.returncode, "elapsed_s": elapsed, "stdout": p.stdout, "stderr": p.stderr, "file": name}


def main():
    tag = sys.argv[1] if len(sys.argv) > 1 else "run"
    out = {}
    chk = run(["--check", "scripts/packaging-preflight.js"], f"node_check_{tag}.txt")
    out["node_check"] = {"rc": chk["rc"], "file": chk["file"]}
    print(f"node --check: rc={chk['rc']} file={chk['file']}")
    if chk["rc"] != 0:
        print(chk["stdout"], chk["stderr"])
        return 1

    pf = run(["scripts/packaging-preflight.js"], f"preflight_{tag}.txt")
    lines = pf["stdout"].splitlines()
    summary = [l for l in lines if l.startswith("汇总:")]
    fails = [l.strip() for l in lines if l.strip().startswith("[FAIL]")]
    nsis_fails = [l for l in fails if "nsis:" in l or "nsis " in l]
    nsis_lines = [l.strip() for l in lines if l.strip().startswith("[PASS] nsis:")]
    out["preflight"] = {
        "rc": pf["rc"],
        "file": pf["file"],
        "summary": summary[-1] if summary else None,
        "fails": fails,
        "nsis_fail_count": len(nsis_fails),
        "nsis_pass_count": len(nsis_lines),
    }
    (OUT / f"run_summary_{tag}.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"preflight: rc={pf['rc']} file={pf['file']}")
    print(out["preflight"]["summary"])
    print("nsis PASS:", len(nsis_lines), "nsis FAIL:", len(nsis_fails))
    for f in fails:
        print("FAIL:", f)
    return 0 if pf["rc"] in (0, 1) else pf["rc"]


if __name__ == "__main__":
    raise SystemExit(main())
