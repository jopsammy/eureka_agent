# -*- coding: utf-8 -*-
"""Run cherry tsgo typecheck legs, write logs to a validated, isolated outdir.

【W1-B / A1-06 器械修复（2026-11-08）】
  - `--outdir`：证据落点可显式指定；缺省落到 `<OUT>/runs/<utc>_<pid>`（每跑唯一，
    消 D-T4 tempdir/证据竞态）。`--legacy-out` 保留旧固定落点做兼容。
  - 写面前置校验：解析后的 outdir 若命中受保护路径（public/ .anchors/ modules/
    cherry 源码 / opencode 源码 / rules / 根锚点）则 fail-closed，不写任何文件。
  - tempdir 隔离：所有中间/临时件落 `tempfile.mkdtemp()`，finally 清理；最终日志
    用“临时文件 + os.replace”原子落盘，避免并发读到半文件（D-T3 证据写脏）。
  - progress heartbeat：子进程输出行即时 tee 到 stdout（F40 适配器 heartbeat）+
    周期性写 TEST_WALL_PROGRESS_FILE（静默期兜底，消假 STALL）。
  - native-exit：任一腿非 0 -> 本 runner 非 0（旧版恒 return 0，会被适配器读成 PASS）。
"""
from __future__ import annotations

import io
import os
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
TSGO = ["node", "node_modules/@typescript/native-preview/bin/tsgo.js"]

_PROTECTED_DIR_PARTS = (
    ("public",), (".anchors",), ("modules",),
    ("cherry-studio-v1.9", "src"), ("opencode", "src"),
    (".trae", "rules"), (".opencode", "rules"), (".eureka", "rules"),
)
_PROTECTED_BASENAMES = ("AGENTS.md", "current-note.md")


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
    # 证据域收敛：只允许写 test_reports 下（或显式本 runner 目录树）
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
        line = 'PROGRESS {"src":"f39_run_typecheck","n":%d,"t":%.3f,"tag":"%s"}\n' % (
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


def _stream_leg(name: str, cfg: str, outdir: Path, timeout: float) -> int:
    env = dict(os.environ)
    env.update(NO_COLOR="1", FORCE_COLOR="0", CI="1")
    argv = TSGO + ["--noEmit", "-p", cfg, "--composite", "false"]
    t0 = time.time()
    hb = _Heartbeat()
    hb.start()
    hb.beat("spawn:" + name)
    p = subprocess.Popen(
        argv, cwd=str(CHERRY), env=env,
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        text=True, encoding="utf-8", errors="replace", bufsize=1,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )

    def _killer():
        try:
            p.wait(timeout=timeout)
        except Exception:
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
        hb.beat("exit:" + name)
        hb.stop()
    body = "".join(chunks)
    errors = [ln for ln in body.splitlines() if "error TS" in ln]
    log_text = (
        "CMD: %s --noEmit -p %s --composite false\nRC: %s\nDURATION_S: %s\n\n%s"
        % (" ".join(TSGO), cfg, rc, round(time.time() - t0, 2), body)
    )
    _atomic_write_text(outdir / ("%s.log" % name), log_text)
    print("[%s] rc=%s errors=%d -> %s" % (name, rc, len(errors), outdir / ("%s.log" % name)))
    for ln in errors:
        print("   " + ln.strip())
    return rc


def _resolve_outdir(argv) -> tuple[Path, bool]:
    """返回 (outdir, ok)。--outdir 优先；--legacy-out 用旧固定落点；否则唯一 runs 子目录。"""
    outdir = None
    legacy = "--legacy-out" in argv
    for i, a in enumerate(argv):
        if a == "--outdir" and i + 1 < len(argv):
            outdir = Path(argv[i + 1])
            break
    if outdir is None:
        if legacy:
            outdir = OUT
        else:
            stamp = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
            outdir = OUT / "runs" / ("%s_%d" % (stamp, os.getpid()))
    ok, reason = validate_write_surface(outdir)
    if not ok:
        print("[run_typecheck] 拒绝写面（%s）：%s" % (reason, outdir), file=sys.stderr)
        return outdir, False
    try:
        outdir.mkdir(parents=True, exist_ok=True)
    except Exception as exc:
        print("[run_typecheck] 无法创建 outdir: %s" % exc, file=sys.stderr)
        return outdir, False
    return outdir, True


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    outdir, ok = _resolve_outdir(argv)
    if not ok:
        return 3
    scratch = tempfile.mkdtemp(prefix="f39_tc_")
    rc_all = 0
    try:
        for name, cfg in (("typecheck-web", "tsconfig.web.json"), ("typecheck-node", "tsconfig.node.json")):
            rc = _stream_leg(name, cfg, outdir, timeout=420)
            if rc != 0:
                rc_all = rc if isinstance(rc, int) else 1
    finally:
        shutil.rmtree(scratch, ignore_errors=True)
    print("[run_typecheck] outdir=%s rc=%s" % (outdir, rc_all))
    return rc_all


if __name__ == "__main__":
    raise SystemExit(main())
