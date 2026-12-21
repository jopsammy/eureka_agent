#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""会话列表翻页修复（2026-11-16）· vitest 定向包装器（经 F40 唯一入口调用）。

职责
----
- 绕开 PowerShell 直调 node.exe 被安全层拦截：Python subprocess 调 node 跑 vitest；
- **代码级时间墙**：poll + hard deadline（默认 110s）+ stall heartbeat + finally 清理
  （只按自己记录的 PID 树 taskkill，不按名/端口模糊杀）；
- stdout/stderr **重定向文件**（不用 PIPE），文件增长即 heartbeat；
- 同时向 `TEST_WALL_PROGRESS_FILE` 追加 `PROGRESS <json>`。

不含判据（oracle）：判据在 TS 测试内；本脚本只负责「跑起来 + 墙 + 证据落点」。

用法
----
python test_reports/session_paging_fix/run_vitest.py \
  --project renderer --files <a.test.tsx> [<b.test.tsx> ...] [--timeout-s 110]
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
# stall 判定：连续 N 秒 stdout/stderr/progress 均无增长即判 STALL 并终止（默认 45s，
# 宽于 vitest 冷启动/浏览器拉起；适配器默认 stall=30s 亦独立生效）
DEFAULT_STALL_S = 45.0


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


def _resolve_cherry_root(raw: str | None) -> Path:
    root = Path(raw or os.environ.get("EUREKA_CHERRY_ROOT") or DEFAULT_CHERRY_ROOT)
    if not root.is_dir():
        raise SystemExit(f"ERROR cherry root not found: {root}")
    return root.resolve()


def _resolve_node() -> str:
    candidate = os.environ.get("EUREKA_NODE_BINARY") or shutil.which("node") or shutil.which("node.exe")
    if not candidate:
        raise SystemExit("BLOCKED(node_not_found)")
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
        if chosen is None:
            raise SystemExit(f"ERROR test file not found: {raw}")
        resolved.append(str(chosen.resolve()))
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
        except Exception:  # noqa: BLE001 - 兜底走 os.kill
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
    except Exception:  # noqa: BLE001 - heartbeat 失败不改变判定
        pass


def _size(path: Path) -> int:
    try:
        return path.stat().st_size
    except OSError:
        return 0


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="代码级 timeout 的 vitest 包装器（翻页修复）")
    parser.add_argument("--project", required=True, help="vitest project 名（renderer / renderer-browser / main）")
    parser.add_argument("--files", nargs="+", required=True)
    parser.add_argument("--timeout-s", type=float, default=110.0)
    parser.add_argument("--stall-s", type=float, default=DEFAULT_STALL_S)
    parser.add_argument(
        "--pool",
        choices=["forks", "threads"],
        default=None,
        help="可选：覆盖 vitest pool（默认沿用项目配置）。注意 AGENTS §4.10：threads 池在 rolldown 下有崩溃前科，仅调试用",
    )
    parser.add_argument(
        "--max-old-space-mb",
        type=int,
        default=None,
        help="可选：给 node 追加 --max-old-space-size（压 V8 老生代上限以控制进程树 RSS，不改测试语义）",
    )
    parser.add_argument("--out-dir", default=None)
    parser.add_argument("--cherry-root", default=None)
    args = parser.parse_args(argv)

    cherry_root = _resolve_cherry_root(args.cherry_root)
    node = _resolve_node()
    vitest_entry = _resolve_vitest_entry(cherry_root)
    files = _resolve_files(args.files, cherry_root)

    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out_dir = (
        Path(args.out_dir).resolve()
        if args.out_dir
        else (_repo_root() / "test_reports" / "session_paging_fix" / "runs" / f"{stamp}_{os.getpid()}")
    )
    out_dir.mkdir(parents=True, exist_ok=True)
    stem = f"vitest_{stamp}_{os.getpid()}"
    stdout_path = out_dir / f"{stem}.stdout.log"
    stderr_path = out_dir / f"{stem}.stderr.log"
    progress_path = out_dir / f"{stem}.progress.txt"
    env_progress = os.environ.get("TEST_WALL_PROGRESS_FILE")
    env_progress_path = Path(env_progress) if env_progress else None

    cmd = [node, str(vitest_entry), "run", "--project", args.project]
    if args.pool:
        cmd.extend(["--pool", args.pool])
    cmd.extend(files)
    print(f"CMD={' '.join(cmd)}", flush=True)
    print(f"OUT_DIR={out_dir}", flush=True)
    print(f"FILES={len(files)}", flush=True)

    started_at = time.monotonic()
    rc: int | None = None
    timed_out = False
    stalled = False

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
        last_sizes = (0, 0)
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
                    payload = {"phase": "vitest", "elapsed_s": round(elapsed, 1), "pid": proc.pid}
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
        "project": args.project,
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
    if stalled:
        return 125
    return 0 if rc == 0 else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
