import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

OUT = Path(r"D:\eureka_agent\test_reports\packaging_prep_20261218\latest_code_reconfirm")
NODE = Path(r"C:\Users\jopsa\AppData\Local\Programs\nodejs\node.exe")
if not NODE.exists():
    w = shutil.which("node")
    NODE = Path(w) if w else NODE

t0 = time.time()
proc = subprocess.run(
    [str(NODE), str(OUT / "drift_audit.js")],
    cwd=r"D:\eureka_agent\cherry-studio-v1.9",
    stdout=subprocess.PIPE,
    stderr=subprocess.PIPE,
    timeout=240,
    creationflags=0x08000000,
)
elapsed = time.time() - t0
stdout = proc.stdout.decode("utf-8", errors="replace")
stderr = proc.stderr.decode("utf-8", errors="replace")
(OUT / "drift_stderr.txt").write_text(stderr, encoding="utf-8")
meta = {"rc": proc.returncode, "elapsed_s": round(elapsed, 2), "stdout_bytes": len(proc.stdout), "stderr_bytes": len(proc.stderr)}
if proc.returncode == 0:
    try:
        d = json.loads(stdout)
        d["_runner"] = meta
        (OUT / "drift_result.json").write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")
        summary = {
            "runner": meta,
            "modules": {k: d["modules"][k] for k in ["expected_files", "expected_bytes", "actual_files", "actual_bytes", "missing_count", "different_count", "extra_count"]},
            "public": {k: len(d["public"][k]) if isinstance(d["public"][k], list) else d["public"][k] for k in ["expected_files", "expected_bytes", "actual_files", "actual_bytes", "missing", "different", "extra"]},
            "templates": {k: len(d["templates"][k]) if isinstance(d["templates"][k], list) else d["templates"][k] for k in ["expected_files", "expected_bytes", "actual_files", "actual_bytes", "missing", "different", "extra", "has_x6"]},
            "runtime_total": {"files": d["runtime_total"]["files"], "bytes": d["runtime_total"]["bytes"]},
            "manifest_generatedAt": d["manifest"]["generatedAt"],
            "manifest_generatedAt_local": d["manifest"]["generatedAt_local"],
            "manifest_sha256": d["manifest"]["sha256"],
            "component_checks": {k: {kk: v[kk] for kk in ("sha256_equal", "size_equal", "fileCount_equal") if kk in v} for k, v in d["manifest"]["component_checks"].items()},
            "model_equal": d["manifest"]["model"]["equal"],
            "vc_equal": d["manifest"]["vc_redist"]["equal"],
            "tui": d["manifest"]["tui"],
            "modulesMirror": d["manifest"]["modulesMirror"],
        }
        print(json.dumps(summary, ensure_ascii=False, indent=2))
    except Exception as e:
        print("JSON_PARSE_FAIL", repr(e))
        print(stdout[:2000])
        sys.exit(2)
else:
    print("NODE_FAIL", meta)
    print(stderr[:4000])
    sys.exit(proc.returncode or 1)
