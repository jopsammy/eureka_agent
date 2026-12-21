# -*- coding: utf-8 -*-
"""f39 test-alignment runner: run named vitest groups, write UTF-8 logs.

Scope: evidence root only (default `test_reports/f39/testalign_20261105/runs/`).
No dev, no shared kernel/bridge, no git.

【W1-B / A1-06 器械修复（2026-11-08）】
  - `--outdir`：证据落点可显式指定；缺省 `<OUT>/runs/<utc>_<pid>`（唯一，消 D-T4 竞态）；
    `--legacy-out` 保留旧固定落点兼容。
  - 写面前置校验：命中受保护路径（public/ .anchors/ modules/ cherry 源码 / opencode 源码 /
    rules / 根锚点）即 fail-closed，不写任何文件。
  - tempdir 隔离 + 原子落盘：日志先写同目录临时文件再 os.replace，避免并发半文件（D-T3）。
  - progress heartbeat：子进程输出即时 tee 到 stdout（适配器 heartbeat）+ 周期写
    TEST_WALL_PROGRESS_FILE（静默兜底，消假 STALL）。
  - native-exit：任一 case 非 0 / 超时 -> 本 runner 非 0（旧版恒 return 0）。
"""
from __future__ import annotations

import argparse
import ctypes
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

ROOT = Path(r"D:\eureka_agent")
OUT = ROOT / "test_reports" / "f39" / "testalign_20261105"
CHERRY = ROOT / "cherry-studio-v1.9"
NODE = "node"
ANSI = re.compile(r"\x1b\[[0-9;]*m")

_PROTECTED_DIR_PARTS = (
    ("public",), (".anchors",), ("modules",),
    ("cherry-studio-v1.9", "src"), ("opencode", "src"),
    (".trae", "rules"), (".opencode", "rules"), (".eureka", "rules"),
)
_PROTECTED_BASENAMES = ("AGENTS.md", "current-note.md")


class MEMORYSTATUSEX(ctypes.Structure):
    _fields_ = [
        ("dwLength", ctypes.c_ulong),
        ("dwMemoryLoad", ctypes.c_ulong),
        ("ullTotalPhys", ctypes.c_ulonglong),
        ("ullAvailPhys", ctypes.c_ulonglong),
        ("ullTotalPageFile", ctypes.c_ulonglong),
        ("ullAvailPageFile", ctypes.c_ulonglong),
        ("ullTotalVirtual", ctypes.c_ulonglong),
        ("ullAvailVirtual", ctypes.c_ulonglong),
        ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
    ]


def avail_mb() -> int:
    st = MEMORYSTATUSEX()
    st.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(st))
    return int(st.ullAvailPhys / (1024 * 1024))


def strip_ansi(s: str) -> str:
    return ANSI.sub("", s)


def parse_counts(text: str) -> dict:
    t = strip_ansi(text)
    out: dict = {}
    for key in ("Test Files", "Tests"):
        matches = re.findall(rf"^\s*{key}\s+(.+)$", t, flags=re.MULTILINE)
        if matches:
            out[key] = matches[-1].strip()
    failed = re.findall(r"^\s*FAIL\s+(.+)$", t, flags=re.MULTILINE)
    if failed:
        out["failed_files"] = sorted({x.strip() for x in failed})
    return out


def _norm(p) -> str:
    return os.path.normcase(os.path.abspath(str(p))).replace("\\", "/")


def validate_write_surface(path) -> tuple[bool, str]:
    norm = _norm(path)
    parts = norm.split("/")
    for prot in _PROTECTED_DIR_PARTS:
        for i in range(0, len(parts) - len(prot) + 1):
            if tuple(parts[i:i + len(prot)]) == prot:
                return False, "protected_path:" + "/".join(prot)
    if os.path.basename(norm) in _PROTECTED_BASENAMES:
        return False, "protected_file:" + os.path.basename(norm)
    if "/test_reports/" not in norm and not norm.endswith("/test_reports"):
        return False, "outside_evidence_root"
    return True, "ok"


def _atomic_write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=path.name + ".", suffix=".tmp", dir=str(path.parent))
    try:
        with io.open(fd, "w", encoding="utf-8") as f:
            f.write(text)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, str(path))
    finally:
        if os.path.exists(tmp):
            try:
                os.remove(tmp)
            except Exception:
                pass


class _Heartbeat:
    def __init__(self, interval=5.0):
        self.interval = interval
        self._stop = threading.Event()
        self._path = os.environ.get("TEST_WALL_PROGRESS_FILE")
        self._t0 = time.monotonic()
        self._n = 0
        self._thr = None

    def start(self):
        if not self._path:
            return
        self._thr = threading.Thread(target=self._loop, daemon=True)
        self._thr.start()

    def _loop(self):
        while not self._stop.wait(self.interval):
            self.beat("alive")

    def beat(self, tag):
        if not self._path:
            return
        self._n += 1
        line = 'PROGRESS {"src":"f39_run_align","n":%d,"t":%.3f,"tag":"%s"}\n' % (
            self._n, time.monotonic() - self._t0, tag)
        try:
            with io.open(self._path, "a", encoding="utf-8") as f:
                f.write(line)
                f.flush()
        except Exception:
            pass

    def stop(self):
        self._stop.set()
        if self._thr is not None:
            self._thr.join(timeout=2.0)


def vitest(files: list[str], project: str, extra: list[str] | None = None) -> list[str]:
    return [NODE, "node_modules/vitest/vitest.mjs", "run", "--project", project] + (extra or []) + files


def build_cases() -> dict:
    hooks = "src/renderer/src/pages/agents/hooks/__tests__/"
    f28 = "src/renderer/src/pages/home/Messages/__tests__/messageMenubar.f28.test.ts"
    contract = "src/main/services/agents/services/channels/__tests__/clusterActionsContract.test.ts"
    return {
        "red-f28": [dict(name="red-f28-messageMenubar", project="renderer", files=[f28], timeout=300)],
        "red-contract": [dict(name="red-contract-clusterActions", project="main", files=[contract], timeout=300)],
        "red-termination": [
            dict(
                name="red-termination-hooks",
                project="renderer-browser",
                files=[hooks + "useClusterTreeActions.test.tsx", hooks + "R2TerminateAction.r2.test.tsx"],
                timeout=420,
            )
        ],
        "green-f28": [dict(name="green-f28-messageMenubar", project="renderer", files=[f28], timeout=300)],
        "green-contract": [dict(name="green-contract-clusterActions", project="main", files=[contract], timeout=300)],
        "green-termination": [
            dict(
                name="green-termination-hooks",
                project="renderer-browser",
                files=[hooks + "useClusterTreeActions.test.tsx", hooks + "R2TerminateAction.r2.test.tsx"],
                timeout=420,
            )
        ],
        "full-browser": [dict(name="full-renderer-browser", project="renderer-browser", files=[], timeout=300)],
        "full-browser-r2d": [
            dict(
                name="full-renderer-browser-r2d",
                project="renderer-browser",
                files=[],
                config=str(ROOT / "test_reports/f27/r5/r2d/vitest.r2d.config.ts"),
                timeout=300,
            )
        ],
        "isolate-extra": [
            dict(
                name="isolate-ClusterTreeStateIntegration",
                project="renderer-browser",
                files=["src/renderer/src/pages/agents/components/__tests__/ClusterTreeStateIntegration.r1.test.tsx"],
                timeout=300,
            ),
            dict(
                name="isolate-ClusterTreeTrigger-r9phase",
                project="renderer-browser",
                files=["src/renderer/src/pages/agents/components/__tests__/ClusterTreeTrigger.r9phase.test.tsx"],
                timeout=300,
            ),
            dict(
                name="isolate-ClusterTreeTrigger",
                project="renderer-browser",
                files=["src/renderer/src/pages/agents/components/__tests__/ClusterTreeTrigger.test.tsx"],
                timeout=300,
            ),
        ],
    }


def run_case(c: dict, outdir: Path) -> dict:
    env = dict(os.environ)
    env.update(PYTHONIOENCODING="utf-8", NO_COLOR="1", FORCE_COLOR="0", CI="1")
    argv = vitest(c["files"], c["project"], c.get("extra"))
    if c.get("config"):
        argv = [NODE, "node_modules/vitest/vitest.mjs", "run", "--config", c["config"], "--project", c["project"]] + c["files"]
    t0 = time.time()
    before = avail_mb()
    hb = _Heartbeat()
    hb.start()
    hb.beat("spawn:" + c["name"])
    p = subprocess.Popen(
        argv, cwd=str(CHERRY), env=env,
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        text=True, encoding="utf-8", errors="replace", bufsize=1,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    timed_out = {"v": False}

    def _killer():
        try:
            p.wait(timeout=c["timeout"])
        except Exception:
            timed_out["v"] = True
            try:
                p.kill()
            except Exception:
                pass

    threading.Thread(target=_killer, daemon=True).start()
    chunks = []
    try:
        assert p.stdout is not None
        for line in p.stdout:
            chunks.append(line)
            sys.stdout.write(line)
            sys.stdout.flush()
        rc = p.wait()
    finally:
        hb.beat("exit:" + c["name"])
        hb.stop()
    combined = "".join(chunks)
    dur = round(time.time() - t0, 2)
    after = avail_mb()
    log_path = outdir / f"{c['name']}.log"
    log_text = (
        f"CMD: {' '.join(argv)}\nCWD: {CHERRY}\nRC: {'TIMEOUT' if timed_out['v'] else rc}\nDURATION_S: {dur}\n"
        f"AVAIL_MB_BEFORE: {before}\nAVAIL_MB_AFTER: {after}\n\n----- STDOUT+STDERR -----\n{combined}"
    )
    _atomic_write_text(log_path, log_text)
    rec = dict(
        name=c["name"],
        project=c["project"],
        cmd=" ".join(argv),
        rc=("TIMEOUT" if timed_out["v"] else rc),
        timeout=timed_out["v"],
        duration_s=dur,
        counts=parse_counts(combined),
        avail_before=before,
        avail_after=after,
        log=str(log_path),
    )
    tail = strip_ansi("\n".join(combined.strip().splitlines()[-6:]))
    rec["tail"] = tail
    return rec


def _resolve_outdir(ns) -> tuple[Path, bool]:
    if ns.outdir:
        outdir = Path(ns.outdir)
    elif ns.legacy_out:
        outdir = OUT
    else:
        stamp = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
        outdir = OUT / "runs" / ("%s_%d" % (stamp, os.getpid()))
    ok, reason = validate_write_surface(outdir)
    if not ok:
        print("[run_align] 拒绝写面（%s）：%s" % (reason, outdir), file=sys.stderr)
        return outdir, False
    try:
        outdir.mkdir(parents=True, exist_ok=True)
    except Exception as exc:
        print("[run_align] 无法创建 outdir: %s" % exc, file=sys.stderr)
        return outdir, False
    return outdir, True


def main(argv=None) -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    ap = argparse.ArgumentParser()
    ap.add_argument("group")
    ap.add_argument("--outdir", default=None, help="evidence outdir (validated; default unique runs/<utc>_<pid>)")
    ap.add_argument("--legacy-out", action="store_true", help="write to legacy fixed OUT dir")
    args = ap.parse_args(argv)
    groups = build_cases()
    if args.group not in groups:
        print(f"unknown group: {args.group}; have {list(groups)}")
        return 2
    outdir, ok = _resolve_outdir(args)
    if not ok:
        return 3
    scratch = tempfile.mkdtemp(prefix="f39_align_")
    results = []
    rc_all = 0
    try:
        print(f"GROUP {args.group} avail={avail_mb()}MB outdir={outdir}")
        for c in groups[args.group]:
            rec = run_case(c, outdir)
            results.append(rec)
            if rec["timeout"] or (isinstance(rec["rc"], int) and rec["rc"] != 0):
                rc_all = 1
            print(f"[{rec['name']}] rc={rec['rc']} dur={rec['duration_s']}s counts={rec['counts']}")
            if rec["tail"]:
                print("   tail: " + rec["tail"].replace("\n", " | "))
            sys.stdout.flush()
        res_path = outdir / f"results_{args.group}.json"
        _atomic_write_text(res_path, json.dumps(dict(group=args.group, results=results), ensure_ascii=False, indent=2))
        print(f"RESULTS -> {res_path}")
    finally:
        shutil.rmtree(scratch, ignore_errors=True)
    return rc_all


if __name__ == "__main__":
    sys.exit(main())
