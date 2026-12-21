#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""WP5 red-first probe for the bash execution surface.

READ-ONLY against product code. It imports the real product module
``modules/模块i_EurekaProkaryon/session/builtin_tools.py`` and drives the real
``dispatch_tool("bash", ...)`` entry with a minimal fake execution context, so
the observed behaviour is the product behaviour (NOT an isomorphic rewrite).

Write surface: only ``test_reports/shell_surface/**`` (result JSON + a scratch
temp dir that is removed in ``finally``).

Guarantees:
  * per-case wall via product env EUREKA_BASH_TIMEOUT_S (<=20s) + thread join(28s)
  * overall wall 120s (remaining cases are SKIPPED, never PASS)
  * temp dir cleanup, no long loops

Output: JSON with per-case {id, kind, rc, ok, exit_code, error_code, stdout_len,
stdout_repr, raw_hex_head, expected_pre_fix, red_ok, notes}.
``red_ok`` is only defined for kind=defect: True means "current state fails as
expected_pre_fix says" (RED reproduced). Negative controls use kind=golden and
red_ok=null.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import traceback

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
SESSION_DIR = os.path.join(ROOT, "modules", "模块i_EurekaProkaryon", "session")
OUT_DIR = os.path.join(ROOT, "test_reports", "shell_surface", "red")
SCRATCH_ROOT = os.path.join(ROOT, "test_reports", "shell_surface", "_probe_tmp")

GLOBAL_DEADLINE_S = 120.0
PER_CASE_JOIN_S = 28.0
START = time.monotonic()


def _remaining() -> float:
    return GLOBAL_DEADLINE_S - (time.monotonic() - START)


def _setup_env(tmpdir: str) -> None:
    os.environ["EUREKA_BASH_TIMEOUT_S"] = "20"
    os.environ["EUREKA_BASH_KILL_AUDIT_PATH"] = os.path.join(tmpdir, "bash_kills.jsonl")


def _import_product():
    sys.path.insert(0, SESSION_DIR)
    import builtin_tools as bt  # noqa: E402

    # Disable the optional time-wall grant ledger so the probe does not consume
    # or create real grants (probe-side shim only; product code untouched).
    bt._TIME_WALL_GRANT_READY = True
    bt._TIME_WALL_GRANT_MODULE = None
    return bt


class _Halt:
    def is_set(self) -> bool:
        return False


class _Session:
    session_id = "probe-wp5"
    halt = _Halt()
    agent = "eureka"

    def __init__(self, repo_root: str):
        self.repo_root = repo_root


def _call_bash(bt, parsed: dict):
    """Drive the real dispatch entry in a worker thread with a hard join."""
    box = {}

    def _run():
        try:
            box["r"] = bt.dispatch_tool("bash", parsed, CTX)
        except Exception as exc:  # noqa: BLE001
            box["e"] = f"{type(exc).__name__}: {exc}"

    th = threading.Thread(target=_run, name="probe-bash", daemon=True)
    th.start()
    th.join(PER_CASE_JOIN_S)
    if th.is_alive():
        return {"ok": False, "error_code": "PROBE_TIMEOUT", "content": {"stdout": ""}}
    if "e" in box:
        return {"ok": False, "error_code": "PROBE_EXCEPTION", "content": {"stdout": box["e"]}}
    return box.get("r", {"ok": False, "error_code": "PROBE_NO_RESULT", "content": {"stdout": ""}})


def _stdout_of(res: dict) -> str:
    content = res.get("content") if isinstance(res, dict) else None
    if isinstance(content, dict):
        value = content.get("stdout")
        if isinstance(value, str):
            return value
    return ""


def _exit_of(res: dict):
    content = res.get("content") if isinstance(res, dict) else None
    if isinstance(content, dict) and "exit_code" in content:
        return content.get("exit_code")
    return None


def _raw_shell_bytes(command: str) -> bytes:
    """Byte-level side channel with the SAME Popen semantics as the product.

    Used only for encoding/BOM assertions where the tool layer decodes away the
    raw bytes. This is NOT the _run_bash result; it is labelled in notes.
    """
    try:
        p = subprocess.run(
            command, shell=True, stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=20)
        return p.stdout or b""
    except Exception:  # noqa: BLE001
        return b""


RECORDS: list[dict] = []


def record(cid, kind, res, expected_pre_fix, red_ok, notes, extra=None):
    out = _stdout_of(res)
    rec = {
        "id": cid,
        "kind": kind,
        "rc": _exit_of(res),
        "ok": res.get("ok"),
        "exit_code": _exit_of(res),
        "error_code": res.get("error_code"),
        "stdout_len": len(out),
        "stdout_repr": repr(out[:200]),
        "stdout_hex_head": out[:80].encode("utf-8", "replace").hex(),
        "decoded": out[:2000],
        "decoded_truncated": len(out) > 2000,
        "raw_hex_head": out[:80].encode("utf-8", "replace").hex(),
        "expected_pre_fix": expected_pre_fix,
        "red_ok": red_ok,
        "notes": notes,
    }
    if extra:
        rec.update(extra)
    RECORDS.append(rec)
    print(f"[{cid}] kind={kind} ok={rec['ok']} exit={rec['exit_code']} "
          f"err={rec['error_code']} red_ok={red_ok} len={rec['stdout_len']}")
    return rec


def _ps(cmd: str) -> str:
    return "powershell -NoProfile -Command " + cmd


def main() -> int:
    bt = _import_product()

    os.makedirs(SCRATCH_ROOT, exist_ok=True)
    tmpdir = tempfile.mkdtemp(prefix="wp5_", dir=SCRATCH_ROOT)
    _setup_env(tmpdir)
    global CTX
    CTX = {"service": object(), "session": _Session(tmpdir), "agent": "eureka"}

    try:
        # ---------------- encoding: F1 / F3 / G4 ----------------
        if _remaining() > 5:
            cmd = _ps("Write-Output 中文")
            raw = _raw_shell_bytes(cmd)
            res = _call_bash(bt, {"command": cmd})
            out = _stdout_of(res)
            red = ("中文" not in out) or (raw == "中文".encode("gbk") + b"\r\n"
                                          and raw != "中文".encode("utf-8") + b"\r\n")
            record("C01_ps_cjk_output", "defect", res,
                   {"failure_class": "C5_encoding", "signal": "PS raw bytes GBK"},
                   bool(red) and ("中文" not in out),
                   "raw_hex=%s (GBK=%s); tool _decode_console has mbcs fallback"
                   % (raw[:16].hex(), "中文".encode("gbk").hex()),
                   {"raw_hex_head": raw[:32].hex()})

        if _remaining() > 5:
            cmd = "echo ===中文=== && " + _ps("Write-Output 中文")
            res = _call_bash(bt, {"command": cmd})
            out = _stdout_of(res)
            red = "中文" not in out
            record("C03_mixed_chain_cjk", "defect", res,
                   {"failure_class": "C5_encoding", "signal": "F3 mixed chain mojibake"},
                   red, "observed cjk_present=%s (True => mbcs fallback masks F3)"
                   % ("中文" in out))

        if _remaining() > 5:
            cmd = _ps("Write-Output 中文") + " && echo 中文 | findstr 中文"
            res = _call_bash(bt, {"command": cmd})
            out = _stdout_of(res)
            red = "中文" not in out
            record("C20_mixed_chain_findstr", "defect", res,
                   {"failure_class": "C5_encoding", "signal": "F3 mixed chain mojibake"},
                   red, "observed cjk_present=%s (True => mbcs fallback masks F3)"
                   % ("中文" in out))

        if _remaining() > 5:
            f = os.path.join(tmpdir, "gbk_out.txt")
            cmd = 'cd /d "%s" && echo 中文>gbk_out.txt' % tmpdir
            res = _call_bash(bt, {"command": cmd})
            data = b""
            if os.path.isfile(f):
                with open(f, "rb") as fh:
                    data = fh.read()
            strict_ok = True
            try:
                data.decode("utf-8")
            except UnicodeDecodeError:
                strict_ok = False
            red = (not strict_ok)
            record("C19_bash_write_gbk_read_utf8", "defect", res,
                   {"failure_class": "C5_encoding", "signal": "GBK+space+CRLF file"},
                   red, "file_hex=%s utf8_strict=%s" % (data.hex(), strict_ok),
                   {"file_hex": data.hex(), "utf8_strict": strict_ok})

        if _remaining() > 5:
            cmd = _ps("[Console]::OutputEncoding=[Text.Encoding]::UTF8; Write-Output 中文")
            res = _call_bash(bt, {"command": cmd})
            out = _stdout_of(res)
            red = "中文" not in out
            record("C39_ps_utf8_prefix_workaround", "golden", res,
                   {"failure_class": "none", "signal": "workaround"},
                   None, "negative-control: expect 中文 present")

        if _remaining() > 5:
            f = os.path.join(tmpdir, "bom.txt")
            cmd = _ps("[IO.File]::WriteAllText('%s','x',(New-Object Text.UTF8Encoding))"
                      % f.replace("\\", "\\\\"))
            res = _call_bash(bt, {"command": cmd})
            data = b""
            if os.path.isfile(f):
                with open(f, "rb") as fh:
                    data = fh.read()
            red = data.startswith(b"\xef\xbb\xbf")
            record("C40_utf8_bom_write", "defect", res,
                   {"failure_class": "C5_encoding",
                    "signal": "manual claims omitting $false writes BOM"},
                   red, "manual claim NOT reproduced: default preamble len=0; file_hex=%s"
                   % data[:8].hex(), {"file_hex": data[:8].hex()})

        if _remaining() > 5:
            f = os.path.join(tmpdir, "bom2.txt")
            cmd = _ps("[IO.File]::WriteAllText('%s','x',(New-Object Text.UTF8Encoding $true))"
                      % f.replace("\\", "\\\\"))
            res = _call_bash(bt, {"command": cmd})
            data = b""
            if os.path.isfile(f):
                with open(f, "rb") as fh:
                    data = fh.read()
            red = data.startswith(b"\xef\xbb\xbf")
            record("C41_utf8_bom_explicit_true", "defect", res,
                   {"failure_class": "C5_encoding", "signal": "explicit $true emits BOM"},
                   red, "controls the BOM hazard; file_hex=%s" % data[:8].hex(),
                   {"file_hex": data[:8].hex()})

        # ---------------- F2 echo redirect ----------------
        if _remaining() > 5:
            f = os.path.join(tmpdir, "echo.txt")
            cmd = 'cd /d "%s" && echo 中文>echo.txt' % tmpdir
            res = _call_bash(bt, {"command": cmd})
            data = b""
            if os.path.isfile(f):
                with open(f, "rb") as fh:
                    data = fh.read()
            # Observed on this machine: GBK + CRLF, trailing 0x20 NOT present.
            red = (b"\xd6\xd0\xce\xc4" in data) and data.endswith(b"\r\n")
            record("C02_echo_cjk_file", "defect", res,
                   {"failure_class": "C5_encoding",
                    "signal": "GBK + CRLF; trailing 0x20 machine-dependent"},
                   red, "file_hex=%s (trailing_space=%s)"
                   % (data.hex(), data == "中文".encode("gbk") + b" \r\n"),
                   {"file_hex": data.hex()})

        # ---------------- F4 / F5 ----------------
        if _remaining() > 5:
            cmd = 'powershell -NoProfile -Command Write-Output "a"b"'
            res = _call_bash(bt, {"command": cmd})
            out = _stdout_of(res).strip()
            red = out == "ab"
            record("C04_ps_double_quote_swallow", "defect", res,
                   {"failure_class": "C2_syntax_quote", "signal": "output 'ab'"},
                   red, "expect silent quote deletion")

        if _remaining() > 5:
            cmd = "powershell -NoProfile -Command $b=@'\nhello\n'@; Write-Output $b"
            res = _call_bash(bt, {"command": cmd})
            out = _stdout_of(res)
            red = (res.get("ok") is False) or ("hello" not in out)
            record("C05_ps_here_string", "defect", res,
                   {"failure_class": "C2_syntax_quote", "signal": "TerminatorExpected"},
                   red, "expect here-string syntax failure")

        # ---------------- F6 / F7 / F8 ----------------
        if _remaining() > 5:
            cmd = "cmd /c exit 7 & echo MASKED=%ERRORLEVEL%"
            res = _call_bash(bt, {"command": cmd})
            out = _stdout_of(res)
            red = "MASKED=0" in out
            record("C06_errorlevel_same_line", "defect", res,
                   {"failure_class": "C6_exit_semantics", "signal": "MASKED=0"},
                   red, "expect parse-time 0")

        if _remaining() > 5:
            cmd = "cmd /c exit 7 & echo AFTER"
            res = _call_bash(bt, {"command": cmd})
            red = (res.get("ok") is True) and (_exit_of(res) == 0)
            record("C07_single_amp_swallow", "defect", res,
                   {"failure_class": "C6_exit_semantics", "signal": "ok=true exit=0"},
                   red, "expect swallowed failure")

        if _remaining() > 5:
            cmd = "cmd /c exit 7 && echo NEVER"
            res = _call_bash(bt, {"command": cmd})
            red = not ((_exit_of(res) == 7) and (res.get("ok") is False))
            record("C08_double_amp_propagate", "golden", res,
                   {"failure_class": "none", "signal": "already propagates"},
                   None, "negative-control: expect exit=7")

        if _remaining() > 5:
            cmd = "dir nonexistent_zzz_999 2>nul & echo AFTER"
            res = _call_bash(bt, {"command": cmd})
            out = _stdout_of(res)
            red = (res.get("ok") is True) and ("AFTER" in out) and (len(out) > 10)
            record("C09_2nul_dir", "defect", res,
                   {"failure_class": "C6_exit_semantics", "signal": "ok=true, volume info printed"},
                   red, "expect stdout-class error not suppressed")

        if _remaining() > 5:
            cmd = "cmd /c exit 3"
            res = _call_bash(bt, {"command": cmd})
            bad = not ((_exit_of(res) == 3) and (res.get("ok") is False))
            record("C30_exit_nonzero_propagate", "golden", res,
                   {"failure_class": "none", "signal": "already correct"},
                   None, "negative-control: expect exit=3 (bad=%s)" % bad)

        if _remaining() > 5:
            cmd = 'cmd /c "echo out & exit 3"'
            res = _call_bash(bt, {"command": cmd})
            out = _stdout_of(res)
            record("C31_failure_stdout_preserved", "golden", res,
                   {"failure_class": "none", "signal": "stdout kept"},
                   None, "negative-control: stdout=%r ok=%s exit=%s"
                   % (out[:40], res.get("ok"), _exit_of(res)))

        # ---------------- F9 length ----------------
        if _remaining() > 5:
            cmd = "echo " + ("a" * 9000)
            res = _call_bash(bt, {"command": cmd})
            typed = res.get("error_code") == "bash_command_too_long"
            red = not typed
            record("C10_command_too_long", "defect", res,
                   {"failure_class": "C8_output_limit", "signal": "generic bash_failed, no preflight"},
                   red, "expect no bash_command_too_long preflight")

        # ---------------- F10 / F11 ----------------
        if _remaining() > 5:
            t0 = time.monotonic()
            _call_bash(bt, {"command": "echo x"})
            cmd_ms = (time.monotonic() - t0) * 1000.0
            t0 = time.monotonic()
            _call_bash(bt, {"command": _ps("exit 0")})
            ps_ms = (time.monotonic() - t0) * 1000.0
            red = ps_ms > 150 and ps_ms > 3 * max(cmd_ms, 1.0)
            RECORDS.append({
                "id": "C11_ps_startup_latency", "kind": "defect",
                "rc": None, "ok": None, "exit_code": None, "error_code": None,
                "stdout_len": 0, "stdout_repr": "", "stdout_hex_head": "",
                "decoded": "", "decoded_truncated": False,
                "raw_hex_head": "",
                "expected_pre_fix": {"failure_class": "P1_perf", "signal": "~226ms"},
                "red_ok": bool(red),
                "notes": "cmd_ms=%.1f ps_ms=%.1f" % (cmd_ms, ps_ms),
            })
            print("[C11_ps_startup_latency] cmd_ms=%.1f ps_ms=%.1f red_ok=%s"
                  % (cmd_ms, ps_ms, red))

        if _remaining() > 5:
            _call_bash(bt, {"command": "chcp 65001 >nul"})
            res = _call_bash(bt, {"command": "chcp"})
            out = _stdout_of(res)
            red = "936" in out
            record("C12_chcp_not_persistent", "defect", res,
                   {"failure_class": "C5_encoding", "signal": "back to 936"},
                   red, "expect 936 after prior chcp 65001")

        # ---------------- G1 cwd ----------------
        if _remaining() > 5:
            res = _call_bash(bt, {"command": "cd", "cwd": tmpdir})
            out = _stdout_of(res).strip()
            red = os.path.normcase(os.path.abspath(out)) != os.path.normcase(
                os.path.abspath(tmpdir))
            record("C13_cwd_param_ignored", "defect", res,
                   {"failure_class": "C3_path", "signal": "cwd param ignored"},
                   red, "reported cwd=%r target=%r" % (out, tmpdir))

        if _remaining() > 5:
            f = os.path.join(tmpdir, "rel.txt")
            with open(f, "w", encoding="utf-8", newline="") as fh:
                fh.write("rel-content\n")
            token = bt.CURRENT_REPO_ROOT.set(tmpdir)
            try:
                read_res = bt.dispatch_tool("read", {"path": "rel.txt"}, CTX)
            finally:
                bt.CURRENT_REPO_ROOT.reset(token)
            bash_res = _call_bash(bt, {"command": "type rel.txt"})
            filetool_ok = bool(read_res.get("ok"))
            bash_ok = bool(bash_res.get("ok")) and "rel-content" in _stdout_of(bash_res)
            red = filetool_ok and not bash_ok
            _bout = _stdout_of(bash_res)
            RECORDS.append({
                "id": "C14_cwd_vs_filetools_divergence", "kind": "defect",
                "rc": _exit_of(bash_res),
                "ok": bash_res.get("ok"), "exit_code": _exit_of(bash_res),
                "error_code": bash_res.get("error_code"),
                "stdout_len": len(_bout),
                "stdout_repr": repr(_bout[:200]),
                "stdout_hex_head": _bout[:80].encode("utf-8", "replace").hex(),
                "decoded": _bout[:2000], "decoded_truncated": len(_bout) > 2000,
                "raw_hex_head": "",
                "expected_pre_fix": {"failure_class": "C3_path",
                                     "signal": "read uses CURRENT_REPO_ROOT, bash does not"},
                "red_ok": bool(red),
                "notes": "filetool_ok=%s bash_ok=%s" % (filetool_ok, bash_ok),
            })
            print("[C14_cwd_vs_filetools_divergence] filetool_ok=%s bash_ok=%s red_ok=%s"
                  % (filetool_ok, bash_ok, red))

        if _remaining() > 5:
            res = _call_bash(bt, {"command": "type rel.txt"})
            red = not (res.get("ok") and "rel-content" in _stdout_of(res))
            record("C28_relative_path_without_cwd", "defect", res,
                   {"failure_class": "C3_path", "signal": "file not found in repo root"},
                   red, "relative path only exists in tmp")

        # ---------------- G2 dialect ----------------
        if _remaining() > 5:
            res = _call_bash(bt, {"command": "ls -la"})
            red = (res.get("ok") is False)
            record("C15_posix_ls", "defect", res,
                   {"failure_class": "C1_command_not_found", "signal": "ls not recognized"},
                   red, "POSIX syntax on cmd")

        if _remaining() > 5:
            res = _call_bash(bt, {"command": "echo hi | head -1"})
            red = (res.get("ok") is False)
            record("C16_posix_pipe_head", "defect", res,
                   {"failure_class": "C1_command_not_found", "signal": "head not recognized"},
                   red, "POSIX syntax on cmd")

        # ---------------- G3 output cap ----------------
        if _remaining() > 10:
            cmd = 'python -c "import sys;sys.stdout.write(\'a\'*10485760)"'
            res = _call_bash(bt, {"command": cmd})
            content = res.get("content") or {}
            has_trunc = isinstance(content, dict) and ("truncated" in content)
            red = (len(_stdout_of(res)) > 1024 * 1024) and not has_trunc
            record("C17_ten_mb_output", "defect", res,
                   {"failure_class": "C8_output_limit", "signal": "no cap / no truncated"},
                   red, "has_truncated_field=%s" % has_trunc)

        if _remaining() > 10:
            cmd = 'python -c "print(\'x\'*2097152)"'
            res = _call_bash(bt, {"command": cmd})
            content = res.get("content") or {}
            has_trunc = isinstance(content, dict) and ("truncated" in content)
            red = not has_trunc
            record("C18_truncated_field_absent", "defect", res,
                   {"failure_class": "C8_output_limit", "signal": "no truncated key"},
                   red, "has_truncated_field=%s" % has_trunc)

        if _remaining() > 10:
            cmd = 'python -c "import sys;sys.stdout.write(\'b\'*2097152)"'
            res = _call_bash(bt, {"command": cmd})
            content = res.get("content") or {}
            has_trunc = isinstance(content, dict) and ("truncated" in content)
            red = (len(_stdout_of(res)) == 2097152) and not has_trunc
            record("C29_truncation_boundary", "defect", res,
                   {"failure_class": "C8_output_limit", "signal": "full 2MB returned"},
                   red, "has_truncated_field=%s" % has_trunc)

        # ---------------- channel selection (corpus-only) ----------------
        for cid in ("C21_read_vs_bash_cat", "C22_grep_vs_bash_findstr",
                    "C23_list_vs_bash_dir", "C24_glob_vs_bash_find"):
            RECORDS.append({
                "id": cid, "kind": "channel", "rc": None, "ok": None,
                "exit_code": None, "error_code": None, "stdout_len": 0,
                "stdout_repr": "", "stdout_hex_head": "", "decoded": "",
                "decoded_truncated": False, "raw_hex_head": "",
                "expected_pre_fix": {"failure_class": "C10_channel_misuse",
                                     "signal": "requires live model"},
                "red_ok": None,
                "notes": "SKIPPED: channel selection needs a live model; corpus-only, not PASS",
            })
            print("[%s] SKIPPED (needs live model)" % cid)

        # ---------------- argv / script / stdin ----------------
        if _remaining() > 5:
            res = _call_bash(bt, {"command": "echo hi", "argv": ["a b"]})
            red = (res.get("error_code") != "bash_bad_arguments") and (res.get("ok") is True)
            record("C25_argv_param_ignored", "defect", res,
                   {"failure_class": "C2_syntax_quote", "signal": "argv ignored"},
                   red, "unknown 'argv' silently ignored")

        if _remaining() > 5:
            res = _call_bash(bt, {"command": "echo hi", "script": "x.py"})
            red = (res.get("error_code") != "bash_bad_arguments") and (res.get("ok") is True)
            record("C26_script_param_ignored", "defect", res,
                   {"failure_class": "C2_syntax_quote", "signal": "script ignored"},
                   red, "unknown 'script' silently ignored")

        if _remaining() > 5:
            res = _call_bash(bt, {"command": "more", "stdin": "hello"})
            red = "hello" not in _stdout_of(res)
            record("C27_stdin_param_ignored", "defect", res,
                   {"failure_class": "C2_syntax_quote", "signal": "stdin ignored"},
                   red, "stdin DEVNULL; hello never reaches process")

        # ---------------- validation / compat ----------------
        if _remaining() > 5:
            res = _call_bash(bt, {"command": "echo hi", "bogus": 1})
            red = (res.get("error_code") != "bash_bad_arguments")
            record("C32_unknown_param_ignored", "defect", res,
                   {"failure_class": "C10_channel_misuse", "signal": "silently ignored"},
                   red, "unknown param 'bogus' ignored")

        if _remaining() > 5:
            res = _call_bash(bt, {"command": "   "})
            record("C33_empty_command", "golden", res,
                   {"failure_class": "none", "signal": "already typed"},
                   None, "negative-control: expect bash_bad_arguments")

        if _remaining() > 5:
            res = _call_bash(bt, {"command": 123})
            record("C34_nonstring_command", "golden", res,
                   {"failure_class": "none", "signal": "already typed"},
                   None, "negative-control: expect bash_bad_arguments")

        if _remaining() > 5:
            res = _call_bash(bt, {"command": "echo hello"})
            record("C35_basic_echo", "golden", res,
                   {"failure_class": "none", "signal": "works"},
                   None, "negative-control: expect hello")

        if _remaining() > 5:
            res = _call_bash(bt, {"command": 'python -c "print(1)"'})
            record("C36_python_print", "golden", res,
                   {"failure_class": "none", "signal": "works"},
                   None, "negative-control: expect 1")

        if _remaining() > 5:
            res = _call_bash(bt, {"command": "cmd /c exit 0"})
            record("C37_exit_zero", "golden", res,
                   {"failure_class": "none", "signal": "works"},
                   None, "negative-control: expect exit=0")

        if _remaining() > 5:
            res = _call_bash(bt, {"command": "echo abc | findstr abc"})
            record("C38_simple_pipe", "golden", res,
                   {"failure_class": "none", "signal": "works"},
                   None, "negative-control: expect abc")

    finally:
        try:
            shutil.rmtree(tmpdir, ignore_errors=True)
        except Exception:  # noqa: BLE001
            pass
        try:
            if os.path.isdir(SCRATCH_ROOT) and not os.listdir(SCRATCH_ROOT):
                os.rmdir(SCRATCH_ROOT)
        except Exception:  # noqa: BLE001
            pass

    defect = [r for r in RECORDS if r["kind"] == "defect"]
    golden = [r for r in RECORDS if r["kind"] == "golden"]
    channel = [r for r in RECORDS if r["kind"] == "channel"]
    red_count = sum(1 for r in defect if r["red_ok"] is True)
    red_not_as_expected = [r["id"] for r in defect if r["red_ok"] is not True]
    golden_bad = []
    for r in golden:
        if r["id"] == "C08_double_amp_propagate":
            if not ((r["exit_code"] == 7) and (r["ok"] is False)):
                golden_bad.append(r["id"])
        elif r["id"] == "C30_exit_nonzero_propagate":
            if not ((r["exit_code"] == 3) and (r["ok"] is False)):
                golden_bad.append(r["id"])
        elif r["id"] == "C31_failure_stdout_preserved":
            if "out" not in (r.get("stdout_repr") or ""):
                golden_bad.append(r["id"])
        elif r["id"] in ("C33_empty_command", "C34_nonstring_command"):
            if r["error_code"] != "bash_bad_arguments":
                golden_bad.append(r["id"])
        elif r["id"] == "C35_basic_echo":
            if "hello" not in (r.get("stdout_repr") or ""):
                golden_bad.append(r["id"])
        elif r["id"] == "C36_python_print":
            if "1" not in (r.get("stdout_repr") or ""):
                golden_bad.append(r["id"])
        elif r["id"] == "C37_exit_zero":
            if r["exit_code"] != 0:
                golden_bad.append(r["id"])
        elif r["id"] == "C38_simple_pipe":
            if "abc" not in (r.get("stdout_repr") or ""):
                golden_bad.append(r["id"])
        elif r["id"] == "C39_ps_utf8_prefix_workaround":
            if "中文" not in (r.get("stdout_repr") or ""):
                golden_bad.append(r["id"])

    summary = {
        "probe": "red_first_probe",
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "elapsed_s": round(time.monotonic() - START, 2),
        "product_entry": "builtin_tools.dispatch_tool('bash', ...) real import",
        "cases_total": len(RECORDS),
        "defect_total": len(defect),
        "red_count": red_count,
        "red_not_as_expected": red_not_as_expected,
        "golden_total": len(golden),
        "golden_unexpected_failures": golden_bad,
        "channel_skipped": [r["id"] for r in channel],
    }
    payload = {"summary": summary, "records": RECORDS}
    os.makedirs(OUT_DIR, exist_ok=True)
    out_path = os.path.join(OUT_DIR, "red_first_result.json")
    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=2)
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    print("WROTE", out_path)
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except SystemExit:
        raise
    except Exception:  # noqa: BLE001
        traceback.print_exc()
        raise SystemExit(2)
