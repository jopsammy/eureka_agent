#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""会话目录架构测试：代码级 timeout 的 vitest 包装器。

用途
----
经唯一入口适配器运行本脚本（`test_reports/_harness/test_entry_adapter.py --script ...`）。
脚本自身执行代码级时间墙（poll + hard deadline + stall heartbeat + finally 清理），
并把 vitest stdout/stderr 重定向到文件（不使用 PIPE）。

用法
----
python test_reports/session_directory_migration/run_vitest_case.py \
  --files <a.ts> [<b.ts> ...] [--timeout-s 110] [--out-dir DIR]

约定
----
- cherry 根默认 `D:\eureka_agent\cherry-studio-v1.9`，可用 `EUREKA_CHERRY_ROOT` 覆盖；
- node 可执行文件默认 `shutil.which('node')`，可用 `EUREKA_NODE_BINARY` 覆盖；
- vitest 入口从 `<cherry>/node_modules/vitest/package.json` 的 `bin` 字段读取（不猜路径）；
- 退出码：0=vitest 全绿；1=vitest 失败；2=参数/环境错误；124=超时（打印 `TIMEOUT`）；
- Windows 子进程带 `CREATE_NO_WINDOW`（0x08000000），无可见窗；
- 超时只终止本进程树（`taskkill /PID <pid> /T /F`），不按名字/端口模糊杀。
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

CREATE_NO_WINDOW = 0x08000000
DEFAULT_CHERRY_ROOT = r"D:\eureka_agent\cherry-studio-v1.9"
PROGRESS_INTERVAL_S = 5.0


def _repo_root() -> Path:
    # <repo>/test_reports/session_directory_migration/run_vitest_case.py
    return Path(__file__).resolve().parents[2]


def _resolve_cherry_root(raw: str | None) -> Path:
    root = Path(raw or os.environ.get("EUREKA_CHERRY_ROOT") or DEFAULT_CHERRY_ROOT)
    if not root.is_dir():
        raise SystemExit(f"ERROR cherry root not found: {root}")
    return root.resolve()


def _resolve_node() -> str:
    candidate = os.environ.get("EUREKA_NODE_BINARY") or shutil.which("node")
    if not candidate:
        raise SystemExit("ERROR node executable not found (set EUREKA_NODE_BINARY)")
    return candidate


def _resolve_vitest_entry(cherry_root: Path) -> Path:
    package_json = cherry_root / "node_modules" / "vitest" / "package.json"
    if not package_json.is_file():
        raise SystemExit(f"ERROR vitest package.json not found: {package_json}")
    data = json.loads(package_json.read_text(encoding="utf-8"))
    bin_field = data.get("bin")
    rel = bin_field.get("vitest") if isinstance(bin_field, dict) else bin_field
    if not isinstance(rel, str) or not rel:
        raise SystemExit(f"ERROR vitest package.json has no usable bin entry: {package_json}")
    entry = (package_json.parent / rel).resolve()
    if not entry.is_file():
        raise SystemExit(f"ERROR vitest bin entry not found: {entry}")
    return entry


def _resolve_files(raw_files: list[str], cherry_root: Path) -> list[str]:
    repo_root = _repo_root()
    resolved: list[str] = []
    for raw in raw_files:
        p = Path(raw)
        candidates = [p] if p.is_absolute() else [Path.cwd() / p, cherry_root / p, repo_root / p]
        chosen = next((c for c in candidates if c.is_file()), None)
        resolved.append(str(chosen.resolve()) if chosen else raw)
    return resolved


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
        except Exception:  # noqa: BLE001 - 兜底继续尝试单进程 kill
            pass
    try:
        os.kill(pid, 9)
    except Exception:  # noqa: BLE001 - 进程可能已退出
        pass


def _append_progress(path: Path | None, payload: dict) -> None:
    if path is None:
        return
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as fh:
            fh.write("PROGRESS " + json.dumps(payload, ensure_ascii=False) + "\n")
            fh.flush()
    except Exception:  # noqa: BLE001 - heartbeat 写失败不改变测试判定
        pass


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="代码级 timeout 的 vitest 包装器")
    parser.add_argument("--files", nargs="+", required=True, help="要运行的测试文件（1..n）")
    parser.add_argument("--timeout-s", type=float, default=110.0, help="整轮硬上限（秒，默认 110）")
    parser.add_argument(
        "--max-old-space-mb",
        type=int,
        default=None,
        help="可选：给 node 子进程追加 --max-old-space-size（降低 vitest 进程树 RSS，不改测试语义）",
    )
    parser.add_argument(
        "--pool",
        choices=["forks", "threads"],
        default=None,
        help="可选：覆盖 vitest pool（默认沿用项目配置 forks）",
    )
    parser.add_argument("--out-dir", default=None, help="stdout/stderr 落点目录（默认 runs/<utc>_<pid>）")
    parser.add_argument("--cherry-root", default=None, help="cherry 仓根（默认 EUREKA_CHERRY_ROOT 或内置）")
    args = parser.parse_args(argv)

    cherry_root = _resolve_cherry_root(args.cherry_root)
    node = _resolve_node()
    vitest_entry = _resolve_vitest_entry(cherry_root)
    files = _resolve_files(args.files, cherry_root)

    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out_dir = (
        Path(args.out_dir).resolve()
        if args.out_dir
        else (_repo_root() / "test_reports" / "session_directory_migration" / "runs" / f"{stamp}_{os.getpid()}")
    )
    out_dir.mkdir(parents=True, exist_ok=True)
    stem = f"vitest_{stamp}_{os.getpid()}"
    stdout_path = out_dir / f"{stem}.stdout.log"
    stderr_path = out_dir / f"{stem}.stderr.log"
    progress_path = out_dir / f"{stem}.progress.txt"

    env_progress = os.environ.get("TEST_WALL_PROGRESS_FILE")
    env_progress_path = Path(env_progress) if env_progress else None

    cmd = [node, str(vitest_entry), "run", "--project", "main"]
    if args.pool:
        cmd.extend(["--pool", args.pool])
    cmd.extend(files)
    print(f"CMD={' '.join(cmd)}", flush=True)
    print(f"OUT_DIR={out_dir}", flush=True)
    print(f"FILES={len(files)}", flush=True)

    started_at = time.monotonic()
    rc: int | None = None
    timed_out = False

    child_env = os.environ.copy()
    if args.max_old_space_mb and args.max_old_space_mb > 0:
        existing = child_env.get("NODE_OPTIONS", "").strip()
        flag = f"--max-old-space-size={args.max_old_space_mb}"
        child_env["NODE_OPTIONS"] = f"{existing} {flag}".strip()

    with stdout_path.open("wb") as out_fh, stderr_path.open("wb") as err_fh:
        try:
            proc = subprocess.Popen(
                cmd,
                cwd=str(cherry_root),
                stdin=subprocess.DEVNULL,
                stdout=out_fh,
                stderr=err_fh,
                env=child_env,
                creationflags=CREATE_NO_WINDOW if sys.platform == "win32" else 0,
            )
        except Exception as exc:  # noqa: BLE001 - 环境错误显式失败
            print(f"ERROR spawn failed: {exc}", flush=True)
            return 2

        last_beat = started_at
        try:
            while True:
                rc = proc.poll()
                if rc is not None:
                    break
                now = time.monotonic()
                elapsed = now - started_at
                if elapsed > args.timeout_s:
                    timed_out = True
                    print(f"TIMEOUT elapsed={elapsed:.1f}s limit={args.timeout_s:.1f}s", flush=True)
                    _kill_tree(proc.pid)
                    try:
                        proc.wait(timeout=15)
                    except Exception:  # noqa: BLE001 - 已尽力终止
                        pass
                    break
                if now - last_beat >= PROGRESS_INTERVAL_S:
                    payload = {"phase": "vitest", "elapsed_s": round(elapsed, 1), "pid": proc.pid}
                    print("PROGRESS " + json.dumps(payload, ensure_ascii=False), flush=True)
                    _append_progress(progress_path, payload)
                    _append_progress(env_progress_path, payload)
                    last_beat = now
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
        "elapsed_s": round(elapsed_total, 1),
        "stdout": str(stdout_path),
        "stderr": str(stderr_path),
    }
    _append_progress(progress_path, final_payload)
    _append_progress(env_progress_path, final_payload)

    print(f"ELAPSED_S={elapsed_total:.1f}", flush=True)
    print(f"VITEST_EXIT={rc}", flush=True)
    print(f"STDOUT_LOG={stdout_path}", flush=True)
    print(f"STDERR_LOG={stderr_path}", flush=True)

    if timed_out:
        return 124
    return 0 if rc == 0 else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
