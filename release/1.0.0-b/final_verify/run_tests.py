import json
import shutil
import subprocess
import time
from pathlib import Path

ROOT = Path(r"D:\eureka_agent\cherry-studio-v1.9")
OUT = Path(r"D:\eureka_agent\test_reports\release_1_0_0_b\final_verify")
OUT.mkdir(parents=True, exist_ok=True)

node = shutil.which("node")
print("node:", node)

runs = [
    (
        "test_main_EurekaRuntimeManager",
        [
            node,
            r"node_modules\vitest\vitest.mjs",
            "run",
            "--project",
            "main",
            "src/main/services/__tests__/EurekaRuntimeManager.test.ts",
        ],
        280,
    ),
    (
        "test_renderer_resource_warning",
        [
            node,
            r"node_modules\vitest\vitest.mjs",
            "run",
            "--project",
            "renderer",
            "src/renderer/src/components/Eureka/__tests__/PrewarmIndicator.test.tsx",
            "src/renderer/src/components/Eureka/__tests__/prewarmLamp.test.ts",
            "src/renderer/src/hooks/__tests__/useEurekaEngage.resourceWarning.test.tsx",
            "src/renderer/src/hooks/__tests__/useRuntimeStatus.warning.test.tsx",
        ],
        280,
    ),
]

for name, cmd, timeout in runs:
    t0 = time.time()
    try:
        proc = subprocess.run(
            cmd,
            cwd=str(ROOT),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            creationflags=0x08000000,
        )
        rc, so, se = proc.returncode, proc.stdout, proc.stderr
    except subprocess.TimeoutExpired as exc:
        rc = -999
        so = exc.stdout.decode("utf-8", "replace") if isinstance(exc.stdout, bytes) else (exc.stdout or "")
        se = exc.stderr.decode("utf-8", "replace") if isinstance(exc.stderr, bytes) else (exc.stderr or "")
    elapsed = round(time.time() - t0, 2)
    (OUT / f"{name}.stdout.txt").write_text(so, encoding="utf-8")
    (OUT / f"{name}.stderr.txt").write_text(se, encoding="utf-8")
    (OUT / f"{name}.meta.json").write_text(
        json.dumps({"cmd": cmd, "cwd": str(ROOT), "rc": rc, "elapsed_s": elapsed}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print("====", name, "rc=", rc, "elapsed=", elapsed)
    print(so[-5000:].encode("ascii", "replace").decode("ascii"))
    if se:
        print("STDERR:", se[-2000:].encode("ascii", "replace").decode("ascii"))
