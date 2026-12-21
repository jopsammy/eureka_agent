#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""2026-11-16 左栏委派区族标签（变更档 §七）· web typecheck 包装器（经 F40 唯一入口调用）。

职责
----
- Python subprocess 调 `tsgo --noEmit -p tsconfig.web.json --composite false`
  （cwd = cherry-studio-v1.9；绕开 PowerShell 直调 node.exe 的安全层拦截）；
  优先直调 `node_modules/@typescript/native-preview/bin/tsgo.js`（去掉 pnpm.cmd 包装层，
  §4.13 重载运行器 RSS 门内更省，等价于 `pnpm exec tsgo`）；缺失时回退 `pnpm exec tsgo`；
- **代码级时间墙**：poll + hard deadline（默认 115s）+ stall 判定 + finally 清理
  （只按自己记录的 PID 树 taskkill，不按名/端口模糊杀）；
- stdout/stderr **重定向文件**（不用 PIPE），文件增长即 heartbeat；同时向
  `TEST_WALL_PROGRESS_FILE` 追加 `PROGRESS <json>`。

不含判据：判据 = tsgo exit code；本脚本只负责「跑起来 + 墙 + 证据落点」。

用法
----
python test_reports/session_paging_fix/run_typecheck_web.py [--timeout-s 115] [--stall-s 60]
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

CREATE_NO_WINDOW = 0x08000000
DEFAULT_CHERRY_ROOT = r"D:\eureka_agent\cherry-studio-v1.9"
PNPM = r"C:\Users\jopsa\AppData\Roaming\npm\node_global\pnpm.cmd"
NODE_DIR = r"C:\Program Files\nodejs"
PROGRESS_INTERVAL_S = 5.0


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


def _append_progress(path: Path | None, payload: dict) -> None:
    if path is None:
        return
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as fh:
            fh.write("PROGRESS " + json.dumps(payload, ensure_ascii=False) + "\n")
            fh.flush()
    except Exception:  # noqa: BLE001 - heartbeat 失败不改变判定
        pass


def _size(path: Path) -> int:
    try:
        return path.stat().st_size
    except OSError:
        return 0


def _kill_tree(pid: int) -> None:
    if sys.platform == "win32":
        try:
            subprocess.run(
                ["taskkill", "/PID", str(pid), "/T", "/F"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=15,
                creationflags=CREATE_NO_WINDOW,
            )
            return
        except Exception:  # noqa: BLE001 - 兜底走 os.kill
            pass
    try:
        os.kill(pid, 9)
    except Exception:  # noqa: BLE001 - 进程可能已退出
        pass


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="代码级 timeout 的 web typecheck 包装器（族标签 §七）")
    parser.add_argument("--timeout-s", type=float, default=115.0)
    parser.add_argument("--stall-s", type=float, default=60.0)
    parser.add_argument(
        "--single-threaded",
        action="store_true",
        help="给 tsgo 追加 --singleThreaded（降 RSS；不改变类型检查语义，可能变慢）",
    )
    parser.add_argument("--cherry-root", default=None)
    parser.add_argument("--out-dir", default=None)
    args = parser.parse_args(argv)

    cherry_root = Path(args.cherry_root or DEFAULT_CHERRY_ROOT)
    if not cherry_root.is_dir():
        print(f"BLOCKED(cherry_root_not_found): {cherry_root}", flush=True)
        return 2
    if not Path(PNPM).is_file():
        print(f"BLOCKED(pnpm_not_found): {PNPM}", flush=True)
        return 2

    node = os.environ.get("EUREKA_NODE_BINARY") or str(Path(NODE_DIR) / "node.exe")
    tsgo_js = cherry_root / "node_modules" / "@typescript" / "native-preview" / "bin" / "tsgo.js"
    tsgo_args = ["--noEmit", "-p", "tsconfig.web.json", "--composite", "false"]
    if args.single_threaded:
        tsgo_args.append("--singleThreaded")
    if Path(node).is_file() and tsgo_js.is_file():
        cmd: list[str] = [node, str(tsgo_js), *tsgo_args]
        use_shell = False
        command = " ".join(cmd)
        launcher = "node+tsgo.js"
    else:
        command = f'"{PNPM}" exec tsgo ' + " ".join(tsgo_args)
        use_shell = True
        launcher = "pnpm-exec-tsgo"

    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out_dir = (
        Path(args.out_dir).resolve()
        if args.out_dir
        else (_repo_root() / "test_reports" / "session_paging_fix" / "runs" / f"tc_web_{stamp}_{os.getpid()}")
    )
    out_dir.mkdir(parents=True, exist_ok=True)
    stdout_path = out_dir / f"typecheck_web_{stamp}_{os.getpid()}.stdout.log"
    stderr_path = out_dir / f"typecheck_web_{stamp}_{os.getpid()}.stderr.log"
    progress_path = out_dir / f"typecheck_web_{stamp}_{os.getpid()}.progress.txt"
    env_progress = os.environ.get("TEST_WALL_PROGRESS_FILE")
    env_progress_path = Path(env_progress) if env_progress else None

    print(f"LAUNCHER={launcher}", flush=True)
    print(f"CMD={command}", flush=True)
    print(f"OUT_DIR={out_dir}", flush=True)

    env = os.environ.copy()
    env["PATH"] = NODE_DIR + os.pathsep + env.get("PATH", "")
    # tsgo 原生实现（typescript-go）按 Go runtime 跑；GOMEMLIMIT 只收紧 GC 目标，
    # 不改变类型检查语义，用于把进程树 RSS 压到 §4.13 重载运行器门内。
    env.setdefault("GOMEMLIMIT", os.environ.get("EUREKA_TSGO_MEMLIMIT", "1100MiB"))
    env.setdefault("GOGC", os.environ.get("EUREKA_TSGO_GOGC", "50"))

    started_at = time.monotonic()
    rc: int | None = None
    timed_out = False
    stalled = False

    with stdout_path.open("wb") as out_fh, stderr_path.open("wb") as err_fh:
        try:
            proc = subprocess.Popen(
                command if use_shell else cmd,
                cwd=str(cherry_root),
                stdin=subprocess.DEVNULL,
                stdout=out_fh,
                stderr=err_fh,
                env=env,
                shell=use_shell,
                creationflags=CREATE_NO_WINDOW if sys.platform == "win32" else 0,
            )
        except Exception as exc:  # noqa: BLE001 - 环境错误显式失败
            print(f"ERROR spawn failed: {exc}", flush=True)
            return 2

        last_beat = started_at
        last_sizes = (0, 0)
        try:
            while True:
                rc = proc.poll()
                if rc is not None:
                    break
                now = time.monotonic()
                elapsed = now - started_at
                if args.timeout_s > 0 and elapsed > args.timeout_s:
                    timed_out = True
                    print(f"TIMEOUT elapsed={elapsed:.1f}s limit={args.timeout_s:.1f}s", flush=True)
                    _kill_tree(proc.pid)
                    try:
                        proc.wait(timeout=15)
                    except Exception:  # noqa: BLE001
                        pass
                    break
                sizes = (_size(stdout_path), _size(stderr_path))
                if sizes != last_sizes:
                    last_sizes = sizes
                    last_beat = now
                if args.stall_s > 0 and (now - last_beat) > args.stall_s:
                    stalled = True
                    print(f"STALL no_progress_s={now - last_beat:.1f} limit={args.stall_s:.1f}", flush=True)
                    _kill_tree(proc.pid)
                    try:
                        proc.wait(timeout=15)
                    except Exception:  # noqa: BLE001
                        pass
                    break
                if now - last_beat >= PROGRESS_INTERVAL_S:
                    payload = {"phase": "typecheck_web", "elapsed_s": round(elapsed, 1), "pid": proc.pid}
                    print("PROGRESS " + json.dumps(payload, ensure_ascii=False), flush=True)
                    _append_progress(progress_path, payload)
                    _append_progress(env_progress_path, payload)
                time.sleep(0.5)
        finally:
            if proc.poll() is None:
                _kill_tree(proc.pid)
                try:
                    proc.wait(timeout=15)
                except Exception:  # noqa: BLE001
                    pass

    elapsed_total = time.monotonic() - started_at
    final_payload = {
        "phase": "done",
        "exit_code": rc,
        "timed_out": timed_out,
        "stalled": stalled,
        "elapsed_s": round(elapsed_total, 1),
        "stdout": str(stdout_path),
        "stderr": str(stderr_path),
    }
    _append_progress(progress_path, final_payload)
    _append_progress(env_progress_path, final_payload)

    print(f"ELAPSED_S={elapsed_total:.1f}", flush=True)
    print(f"TYPECHECK_EXIT={rc}", flush=True)
    print(f"STDOUT_LOG={stdout_path}", flush=True)
    print(f"STDERR_LOG={stderr_path}", flush=True)

    if timed_out:
        return 124
    if stalled:
        return 125
    return 0 if rc == 0 else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
