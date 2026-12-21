"""f46 P5e 独立复核叶 · 公共脚手架（自写，不复用实现者脚本/结论）。

只做：sys.path 引导、适配器证据契约落盘（写 TEST_WALL_CASE_RESULT_FILE）、
进度心跳（防 STALL）、四值归并与退出码。
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import threading
import time
import traceback

REPO = r"D:\eureka_agent"
SESSION_DIR = os.path.join(REPO, "modules", "模块i_EurekaProkaryon", "session")
AEP_DIR = os.path.join(REPO, "modules", "模块i_EurekaProkaryon", "aep")

CASE_RESULT_ENV = "TEST_WALL_CASE_RESULT_FILE"
PROGRESS_ENV = "TEST_WALL_PROGRESS_FILE"

NO_WINDOW = 0x08000000 if os.name == "nt" else 0


class VerificationError(Exception):
    """判据不满足（产品红）。"""


class BlockedError(Exception):
    """前置/资源不满足，未进入被测路径（非产品红/绿）。"""


def bootstrap() -> None:
    # 与产品 server.py 一致的 sys.path 顺序（_HERE, _AEP, _REPO 依次 insert 到 0）。
    for path in (SESSION_DIR, AEP_DIR, REPO):
        if path not in sys.path:
            sys.path.insert(0, path)


def case_dir() -> str:
    target = os.environ.get(CASE_RESULT_ENV)
    if target:
        return os.path.dirname(os.path.abspath(target))
    fallback = os.path.join(REPO, "test_reports", "f46", "indep_manual")
    os.makedirs(fallback, exist_ok=True)
    return fallback


def beat(message: str = "") -> None:
    target = os.environ.get(PROGRESS_ENV)
    if not target:
        return
    try:
        with open(target, "a", encoding="utf-8") as handle:
            handle.write("%.3f %s\n" % (time.time(), message))
    except Exception:
        pass


class Heartbeat:
    """后台每秒写一次进度文件，避免适配器 stall 误判（长 pytest 子进程期间）。"""

    def __init__(self, interval_s: float = 2.0, label: str = "hb") -> None:
        self._interval = max(0.2, float(interval_s))
        self._label = label
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None

    def _loop(self) -> None:
        while not self._stop.wait(self._interval):
            beat(self._label)

    def start(self) -> "Heartbeat":
        beat(self._label + ":start")
        self._thread = threading.Thread(target=self._loop, name="indep-hb", daemon=True)
        self._thread.start()
        return self

    def stop(self) -> None:
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout=2)


def write_verdict(status: str, detail: dict) -> None:
    payload = {"status": status, "detail": detail,
               "ts": time.strftime("%Y-%m-%dT%H:%M:%S")}
    target = os.environ.get(CASE_RESULT_ENV)
    if target:
        try:
            with open(target, "w", encoding="utf-8") as handle:
                json.dump(payload, handle, ensure_ascii=False, indent=2)
        except Exception:
            pass
    try:
        with open(os.path.join(case_dir(), "independent_result.json"),
                  "w", encoding="utf-8") as handle:
            json.dump(payload, handle, ensure_ascii=False, indent=2)
    except Exception:
        pass


def run_pytest(files, env_extra, deadline_s, label, cwd=None):
    """在子进程里跑 pytest（自写命令）；返回 rc/摘要/是否超时。"""
    cwd = cwd or SESSION_DIR
    env = dict(os.environ)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env.setdefault("EUREKA_TEST_WHOLE_WALL_S", "90")
    env.setdefault("EUREKA_TEST_CASE_WALL_S", "40")
    for key, value in (env_extra or {}).items():
        if value is None:
            env.pop(key, None)
        else:
            env[key] = value
    work = case_dir()
    out_path = os.path.join(work, "%s_stdout.txt" % label)
    err_path = os.path.join(work, "%s_stderr.txt" % label)
    cmd = [sys.executable, "-m", "pytest", *list(files), "-q", "-p", "no:cacheprovider"]
    beat(label + ":pytest-start")
    with open(out_path, "wb") as fout, open(err_path, "wb") as ferr:
        proc = subprocess.Popen(cmd, cwd=cwd, env=env, stdin=subprocess.DEVNULL,
                                stdout=fout, stderr=ferr, creationflags=NO_WINDOW)
        deadline = time.monotonic() + float(deadline_s)
        timed_out = False
        while time.monotonic() < deadline:
            beat(label + ":pytest")
            if proc.poll() is not None:
                break
            time.sleep(0.2)
        if proc.poll() is None:
            timed_out = True
            try:
                proc.kill()
            except Exception:
                pass
        try:
            rc = proc.wait(timeout=10)
        except Exception:
            rc = None
    with open(out_path, "r", encoding="utf-8", errors="replace") as handle:
        stdout = handle.read()
    with open(err_path, "r", encoding="utf-8", errors="replace") as handle:
        stderr = handle.read()
    summary = ""
    for line in reversed(stdout.strip().splitlines()):
        if " passed" in line or " failed" in line or " error" in line:
            summary = line.strip()
            break
    return {
        "cmd": cmd,
        "cwd": cwd,
        "rc": rc,
        "timed_out": timed_out,
        "stdout_tail": stdout.strip().splitlines()[-6:],
        "stderr_tail": stderr.strip().splitlines()[-6:],
        "summary": summary,
        "stdout_path": out_path,
    }


def run_gate(fn, label: str) -> int:
    """执行 fn()，按异常类别归入四值并落盘。返回进程退出码（PASS=0）。"""
    hb = Heartbeat(label=label).start()
    status = "UNDECIDABLE"
    detail: dict = {}
    try:
        produced = fn()
        detail = produced if isinstance(produced, dict) else {"value": produced}
        status = "PASS"
    except VerificationError as exc:
        status = "FAIL"
        detail = {"error": str(exc)}
    except BlockedError as exc:
        status = "BLOCKED"
        detail = {"error": str(exc)}
    except BaseException as exc:  # noqa: BLE001 - 任何未知异常都不得伪装成 PASS
        status = "UNDECIDABLE"
        detail = {"error": "%s: %s" % (type(exc).__name__, exc),
                  "trace": traceback.format_exc()}
    finally:
        hb.stop()
    write_verdict(status, detail)
    print("[INDEP][%s] status=%s detail=%s"
          % (label, status, json.dumps(detail, ensure_ascii=False)))
    if status == "PASS":
        return 0
    if status == "FAIL":
        return 1
    return 2
