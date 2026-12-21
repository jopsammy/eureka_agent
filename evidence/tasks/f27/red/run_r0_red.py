# -*- coding: utf-8 -*-
"""R0-2（W1-β / G0）RED 基线复跑器（renderer-browser，真实 Chromium headless）。

纪律（AGENTS.md）：
- Python subprocess 调 node.exe（本机安全层拦截 PS 直调 node.exe）。
- 单次 subprocess 内建 deadline（单文件 240s；合并批 280s —— 均 < §4.16 5min 硬上限）。
- 无窗旗标 creationflags=0x08000000（§4.15 测试装置禁可见窗）。
- 不启 dev/核/桥；不连 4093/8770/9333；只跑 vitest + 本地测试文件。
- cwd 固定 cherry realpath（防小写盘符类路径分裂）。

用法：
  python run_r0_red.py            # 逐文件 + 合并批（全量 RED 批次）
  python run_r0_red.py <key>      # 只跑某一批
keys: h3 | h2 | f1 | f2 | f4 | all
"""
import json
import os
import subprocess
import sys
import time

CHERRY = os.path.realpath(r"D:\eureka_agent\cherry-studio-v1.9")
RED_DIR = os.path.dirname(os.path.abspath(__file__))
LOG_DIR = os.path.join(RED_DIR, "logs")
VITEST = os.path.join(CHERRY, "node_modules", "vitest", "vitest.mjs")

FILES = {
    "h3": "src/renderer/src/services/subagent/__tests__/R0RedH3Origin.r0red.test.ts",
    "h2": "src/renderer/src/pages/agents/hooks/__tests__/R0RedH2Terminate.r0red.test.tsx",
    "f1": "src/renderer/src/services/messageStreaming/callbacks/__tests__/R0RedF1Finish.r0red.test.ts",
    "f2": "src/renderer/src/pages/agents/components/__tests__/R0RedF2ClickV103.r0red.test.tsx",
    "f4": "src/renderer/src/services/subagent/__tests__/R0RedF4ParentSurface.r0red.test.ts",
}

ORDER = ["h3", "h2", "f1", "f2", "f4"]


def run_batch(name: str, keys: list, deadline_s: int) -> dict:
    os.makedirs(LOG_DIR, exist_ok=True)
    files = [FILES[k] for k in keys]
    cmd = [
        "node.exe",
        VITEST,
        "run",
        "--project",
        "renderer-browser",
        "--reporter=verbose",
        "--no-color",
        *files,
    ]
    out_path = os.path.join(LOG_DIR, "red_%s.log" % name)
    started = time.strftime("%Y-%m-%d %H:%M:%S")
    t0 = time.time()
    try:
        p = subprocess.run(
            cmd,
            cwd=CHERRY,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=deadline_s,
            creationflags=(0x08000000 if os.name == "nt" else 0),
        )
        exit_code = p.returncode
        body = (p.stdout or "") + "\n[stderr]\n" + (p.stderr or "")
    except subprocess.TimeoutExpired as e:
        exit_code = "TIMEOUT(%ss)" % deadline_s
        body = "[deadline %ss 触发，已停手（§4.16）]\n%s" % (deadline_s, e)
    wall = round(time.time() - t0, 3)
    header = (
        "# batch: %s\n# files: %s\n# cmd: %s\n# started: %s\n# deadline_s: %s\n# wall_s: %s\n# exit: %s\n\n"
        % (name, ", ".join(files), " ".join(cmd), started, deadline_s, wall, exit_code)
    )
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(header + body)
    print("[r0-red] %-8s exit=%-14s wall=%6.1fs -> %s" % (name, exit_code, wall, out_path))
    return {"batch": name, "files": files, "exit": exit_code, "wall_s": wall, "log": out_path}


def main() -> None:
    arg = sys.argv[1] if len(sys.argv) > 1 else "all"
    keys = ORDER if arg in ("all", "") else [arg]
    if any(k not in FILES for k in keys):
        print(__doc__)
        sys.exit(2)

    results = []
    for key in keys:
        results.append(run_batch(key, [key], 240))
    if arg in ("all", ""):
        results.append(run_batch("batch_all", ORDER, 280))

    meta_path = os.path.join(LOG_DIR, "run_meta.json")
    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump({"runs": results}, f, ensure_ascii=False, indent=2)
    print("[r0-red] meta -> %s" % meta_path)


if __name__ == "__main__":
    main()
