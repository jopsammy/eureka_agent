"""f46 P5e 独立复核 · Windows live 独立启动日志（真实检测，不 monkeypatch）。

新起隔离 subprocess：真实 server.setup_kernel_logging + ExecConfig.from_env
+ server.log_startup_hint，落独立 kernel 日志；父进程读回并逐字校验模板。
"""

from __future__ import annotations

import ast
import os
import re
import subprocess
import sys
import time

import independent_common as C

OVERRIDE_KEYS = (
    "EUREKA_SYSTEM_HINT",
    "EUREKA_SYSTEM_HINT_SCOPE",
    "EUREKA_SYSTEM_HINT_OS",
    "EUREKA_SYSTEM_HINT_CHINESE",
    "EUREKA_SYSTEM_HINT_TEXT",
    "EUREKA_PROVIDER_CONTRACT",
)

_LINE_RE = re.compile(
    r"system_hint:\s+enabled=(\S+)\s+os=(\S+)\s+chinese=(\S+)\s+text=(.*)$")

_CHILD_SRC = r'''# -*- coding: utf-8 -*-
import os, sys
REPO = r"__REPO__"
SESSION = r"__SESSION__"
AEP = r"__AEP__"
for _p in (SESSION, AEP, REPO):
    if _p not in sys.path:
        sys.path.insert(0, _p)
from config import ExecConfig
import server
logger = server.setup_kernel_logging(None)
config = ExecConfig.from_env(env={})
try:
    server.log_startup_hint(logger, config)
finally:
    for _h in list(getattr(logger, "handlers", [])):
        try:
            _h.flush()
        except Exception:
            pass
        try:
            _h.close()
        except Exception:
            pass
print("LIVE_CHILD_OK")
'''


def _expected_text(os_family, chinese):
    if os_family in ("windows", "mac", "linux"):
        if chinese is True:
            return "本系统属于 %s 系统，是中文系统。" % os_family
        if chinese is False:
            return "本系统属于 %s 系统，是非中文系统。" % os_family
        return "本系统属于 %s 系统。" % os_family
    if chinese is True:
        return "本系统是中文系统。"
    if chinese is False:
        return "本系统是非中文系统。"
    return None


def main():
    C.bootstrap()
    work = C.case_dir()
    child_path = os.path.join(work, "indep_live_child.py")
    log_path = os.path.join(work, "live_kernel.log")
    if os.path.exists(log_path):
        os.remove(log_path)
    with open(child_path, "w", encoding="utf-8") as handle:
        handle.write(_CHILD_SRC.replace("__REPO__", C.REPO)
                     .replace("__SESSION__", C.SESSION_DIR)
                     .replace("__AEP__", C.AEP_DIR))

    child_env = dict(os.environ)
    for key in OVERRIDE_KEYS:
        child_env.pop(key, None)
    child_env["EUREKA_KERNEL_LOG_PATH"] = log_path
    child_env["PYTHONDONTWRITEBYTECODE"] = "1"
    child_env["PYTHONIOENCODING"] = "utf-8"

    C.beat("live:spawn")
    proc = subprocess.Popen(
        [sys.executable, child_path],
        cwd=C.REPO,
        env=child_env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        creationflags=C.NO_WINDOW,
    )
    deadline = time.monotonic() + 60
    out = err = b""
    exit_code = None
    try:
        while time.monotonic() < deadline:
            C.beat("live:wait")
            if proc.poll() is not None:
                break
            time.sleep(0.1)
        if proc.poll() is None:
            proc.kill()
            raise C.BlockedError("live 子进程 60s 未退出（已清理）")
        out, err = proc.communicate(timeout=5)
        exit_code = proc.returncode
    finally:
        if proc.poll() is None:
            try:
                proc.kill()
            except Exception:
                pass
            try:
                proc.wait(timeout=5)
            except Exception:
                pass

    if not os.path.isfile(log_path):
        raise C.BlockedError("live 日志未落盘: %s (child rc=%s stderr=%s)"
                             % (log_path, exit_code,
                                err.decode("utf-8", "replace")[:400]))
    with open(log_path, "r", encoding="utf-8", errors="replace") as handle:
        log_text = handle.read()
    if not log_text.strip():
        raise C.BlockedError("live 日志为空 (child rc=%s stderr=%s)"
                             % (exit_code, err.decode("utf-8", "replace")[:400]))

    match = None
    line_raw = ""
    for line in log_text.splitlines():
        found = _LINE_RE.search(line)
        if found:
            match = found
            line_raw = line.strip()
            break
    if match is None:
        raise C.VerificationError("live 日志无 system_hint 行: %r"
                                  % log_text[-500:])

    enabled_s, os_s, chinese_s, text_repr = match.groups()
    try:
        parsed_text = ast.literal_eval(text_repr.strip())
    except Exception:
        parsed_text = text_repr.strip()

    if enabled_s != "True":
        raise C.VerificationError("live enabled=%r（期望 True）" % enabled_s)
    if os_s != "windows":
        raise C.VerificationError("live os=%r（本机期望 windows）" % os_s)

    chinese_map = {"True": True, "False": False, "None": None}
    if chinese_s not in chinese_map:
        raise C.VerificationError("live chinese 不可解析: %r" % chinese_s)
    chinese = chinese_map[chinese_s]
    expected = _expected_text(os_s, chinese)
    if parsed_text != expected:
        raise C.VerificationError(
            "live text 与模板不一致: actual=%r expected=%r" % (parsed_text, expected))

    if chinese is True and parsed_text != "本系统属于 windows 系统，是中文系统。":
        raise C.VerificationError("live 中文系统逐字模板不符: %r" % parsed_text)

    return {
        "log_path": log_path,
        "child_exit_code": exit_code,
        "child_stdout": out.decode("utf-8", "replace").strip()[:200],
        "log_line": line_raw,
        "enabled": enabled_s,
        "os": os_s,
        "chinese": chinese_s,
        "text": parsed_text,
        "expected_text": expected,
        "matches_expected": parsed_text == expected,
    }


if __name__ == "__main__":
    raise SystemExit(C.run_gate(main, "live"))
