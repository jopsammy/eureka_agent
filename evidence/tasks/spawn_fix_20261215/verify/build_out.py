"""Independent rebuild of cherry-studio-v1.9 out/ (offset 0) via python subprocess node.exe."""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path

CHERRY = Path(r"D:\eureka_agent\cherry-studio-v1.9")
NODE = r"C:\Users\jopsa\AppData\Local\Programs\nodejs\node.exe"
VERIFY = Path(r"D:\eureka_agent\test_reports\spawn_fix_20261215\verify\build")
VERIFY.mkdir(parents=True, exist_ok=True)


def snapshot():
    out = CHERRY / "out"
    main_index = out / "main" / "index.js"
    assets = out / "renderer" / "assets"
    files = []
    if assets.is_dir():
        for p in sorted(assets.iterdir(), key=lambda x: x.name):
            if p.is_file():
                st = p.stat()
                files.append({"name": p.name, "size": st.st_size, "mtime": st.st_mtime})
    return {
        "out_exists": out.is_dir(),
        "out_mtime": out.stat().st_mtime if out.is_dir() else None,
        "main_index_mtime": main_index.stat().st_mtime if main_index.exists() else None,
        "main_index_size": main_index.stat().st_size if main_index.exists() else None,
        "asset_count": len(files),
        "assets_sample": files,
    }


def main() -> int:
    before = snapshot()
    (VERIFY / "before_out_manifest.json").write_text(json.dumps(before, indent=2), encoding="utf-8")
    env = dict(os.environ)
    env.pop("EUREKA_SPECTRUM_OFFSET", None)
    env.pop("EUREKA_INSTANCE_TAG", None)
    env.pop("EUREKA_DEV_USER_DATA", None)
    cmd = [NODE, r"node_modules\electron-vite\bin\electron-vite.js", "build"]
    t0 = time.time()
    timed_out = False
    try:
        proc = subprocess.run(
            cmd,
            cwd=str(CHERRY),
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=300,
            creationflags=0x08000000,
        )
        rc = proc.returncode
        stdout, stderr = proc.stdout, proc.stderr
    except subprocess.TimeoutExpired as exc:
        rc = -9
        timed_out = True
        stdout = exc.stdout if isinstance(exc.stdout, str) else ""
        stderr = (exc.stderr if isinstance(exc.stderr, str) else "") + "\nTIMEOUT after 300s\n"
    elapsed = time.time() - t0
    after = snapshot()
    (VERIFY / "after_out_manifest.json").write_text(json.dumps(after, indent=2), encoding="utf-8")
    with open(VERIFY / "build_out.log", "w", encoding="utf-8") as fh:
        fh.write(f"CMD: {cmd}\nCWD: {CHERRY}\nENV_EUREKA_SPECTRUM_OFFSET: <unset>\n")
        fh.write(f"ELAPSED_S: {elapsed:.2f}\nTIMED_OUT: {timed_out}\nRC: {rc}\n")
        fh.write("\n===== STDOUT =====\n" + (stdout or ""))
        fh.write("\n===== STDERR =====\n" + (stderr or ""))
    # Diff of assets
    old_names = {a["name"] for a in before.get("assets_sample", [])}
    new_names = {a["name"] for a in after.get("assets_sample", [])}
    summary = {
        "rc": rc,
        "timed_out": timed_out,
        "elapsed_s": round(elapsed, 2),
        "before_main_mtime": before["main_index_mtime"],
        "after_main_mtime": after["main_index_mtime"],
        "after_main_size": after["main_index_size"],
        "before_asset_count": before["asset_count"],
        "after_asset_count": after["asset_count"],
        "added_assets": sorted(new_names - old_names)[:100],
        "removed_assets": sorted(old_names - new_names)[:100],
    }
    (VERIFY / "build_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    print(json.dumps(summary, indent=2))
    return rc


if __name__ == "__main__":
    sys.exit(main())
