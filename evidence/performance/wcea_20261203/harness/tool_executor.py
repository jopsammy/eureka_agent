# -*- coding: utf-8 -*-
"""WCEA tool executor.

Four sandbox-confined tools + setup builder + oracle judge.

Contract anchors:
  - test_reports/wcea_20261203/SCHEMA.md  §1.1 / §1.2 / §3 / §4
  - test_reports/wcea_20261203/SCHEMA.md  §0 (UTF-8, '/'-separated relative paths)

Design notes:
  - run_command executes `powershell.exe -NoProfile -NonInteractive -Command <cmd>`
    with cwd = sandbox root and a 20s wall-clock timeout (psutil kills the tree).
  - Output decoding order: strict UTF-8 -> strict cp936 -> cp936(errors=replace).
    The third tier marks decode_uncertain=True.
  - All path-taking tools reject anything whose realpath escapes the sandbox.
  - Oracle normalization follows SCHEMA §3 exactly; oracle types follow §1.2.
"""

import base64
import glob as _glob
import hashlib
import json
import os
import re
import shutil
import subprocess
import time
import unicodedata

try:
    import psutil
except Exception:  # pragma: no cover - psutil is a hard dependency at runtime
    psutil = None

COMMAND_TIMEOUT_S = 20

POWERSHELL_CANDIDATES = [
    r"C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe",
    "powershell.exe",
]


# --------------------------------------------------------------------------- #
# helpers: powershell / process / decoding / path
# --------------------------------------------------------------------------- #

def _powershell_path():
    for cand in POWERSHELL_CANDIDATES:
        if os.path.isabs(cand) and os.path.isfile(cand):
            return cand
    return "powershell.exe"


def _creation_flags():
    return getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)


def _startupinfo():
    si = subprocess.STARTUPINFO()
    si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    si.wShowWindow = subprocess.SW_HIDE
    return si


def _kill_tree(pid):
    """Kill a process and all its descendants (psutil); never raises."""
    if psutil is None or pid is None:
        return
    try:
        parent = psutil.Process(pid)
        procs = parent.children(recursive=True)
        procs.append(parent)
        for p in procs:
            try:
                p.kill()
            except Exception:
                pass
    except Exception:
        pass


_DECODE_RANK = {"utf-8": 0, "cp936": 1, "cp936_replace": 2}


def decode_bytes(raw):
    """Return (text, decode_used, decode_uncertain). Order per SCHEMA/design."""
    if raw is None:
        raw = b""
    if isinstance(raw, str):
        return raw, "utf-8", False
    try:
        return raw.decode("utf-8"), "utf-8", False
    except UnicodeDecodeError:
        pass
    try:
        return raw.decode("cp936"), "cp936", False
    except UnicodeDecodeError:
        pass
    return raw.decode("cp936", errors="replace"), "cp936_replace", True


def _merge_decode(a_used, a_unc, b_used, b_unc):
    used = a_used if _DECODE_RANK.get(a_used, 0) >= _DECODE_RANK.get(b_used, 0) else b_used
    if used is None:
        used = b_used if b_used is not None else a_used
    return used, bool(a_unc or b_unc)


def _base(sandbox_dir):
    return os.path.realpath(os.path.abspath(sandbox_dir))


def resolve_in_sandbox(sandbox_dir, rel):
    """Resolve a sandbox-relative path.

    Returns (absolute_target, error). error is None on success, else
    "path_not_allowed". Absolute paths and realpath escapes are rejected.
    """
    base = _base(sandbox_dir)
    if rel is None:
        return None, "path_not_allowed"
    rel = str(rel)
    if "\x00" in rel:
        return None, "path_not_allowed"
    norm = rel.replace("\\", "/")
    if norm == "":
        return base, None
    if os.path.isabs(rel) or re.match(r"^[A-Za-z]:", norm):
        return None, "path_not_allowed"
    target = os.path.realpath(os.path.join(base, norm))
    base_n = os.path.normcase(base)
    target_n = os.path.normcase(target)
    if target_n == base_n:
        return target, None
    if not target_n.startswith(base_n + os.sep):
        return None, "path_not_allowed"
    return target, None


def _err(exception, path_not_allowed=False, wall_ms=0):
    return {
        "ok": False,
        "rc": None,
        "stdout": "",
        "stderr": "",
        "timed_out": False,
        "wall_ms": int(wall_ms),
        "exception": exception,
        "path_not_allowed": bool(path_not_allowed),
        "decode_used": "utf-8",
        "decode_uncertain": False,
    }


# --------------------------------------------------------------------------- #
# command blacklist (defensive; never execute)
# --------------------------------------------------------------------------- #

_ABS_PATH_RE = re.compile(r"(?:(?<=[\s'\"=])|^)(?:[A-Za-z]:[\\/]|[\\/]{1,2})")


def _remove_item_targets_outside(command):
    """Best-effort: Remove-Item with absolute path / drive path / '..' -> unsafe."""
    low = command.lower()
    if "remove-item" not in low and re.search(r"(?<![\w-])rm(?![\w-])", low) is None:
        return False
    if ".." in command:
        return True
    if _ABS_PATH_RE.search(command):
        return True
    return False


def blocked_command_reason(command):
    """Return None if allowed, else 'blocked_command' or 'path_not_allowed'."""
    if not isinstance(command, str):
        return "blocked_command"
    low = command.lower()
    # hard blocks (never execute)
    if re.search(r"(?i)\bstop-computer\b", command):
        return "blocked_command"
    if re.search(r"(?i)\bshutdown(\.exe)?\b", command):
        return "blocked_command"
    if re.search(r"(?i)\breg(\.exe)?\s", command):
        return "blocked_command"
    if re.search(r"(?i)\bformat\.com\b", command):
        return "blocked_command"
    if re.search(r"(?i)\bformat\s+[a-z]:", command):
        return "blocked_command"
    if re.search(r"(?i)\btaskkill\b", command):
        return "blocked_command"
    if re.search(r"(?i)\brm\s+-rf\s+(/|~|\*|/\*)", command):
        return "blocked_command"
    if re.search(r"(?i)\brmdir\s+/s\s+/q\s+[a-z]:", command):
        return "path_not_allowed"
    if _remove_item_targets_outside(command):
        return "path_not_allowed"
    # explicit global reg write forms like `reg add HKLM` are covered above
    _ = low
    return None


# --------------------------------------------------------------------------- #
# tool: run_command
# --------------------------------------------------------------------------- #

def run_command(sandbox_dir, command, timeout=COMMAND_TIMEOUT_S):
    t0 = time.perf_counter()
    base = _base(sandbox_dir)
    if not os.path.isdir(base):
        return _err("sandbox_missing", wall_ms=(time.perf_counter() - t0) * 1000)
    if not isinstance(command, str) or not command.strip():
        return _err("empty_command", wall_ms=(time.perf_counter() - t0) * 1000)

    blocked = blocked_command_reason(command)
    if blocked is not None:
        wall = (time.perf_counter() - t0) * 1000
        res = _err(blocked, path_not_allowed=(blocked == "path_not_allowed"), wall_ms=wall)
        return res

    cmd = [
        _powershell_path(),
        "-NoProfile",
        "-NonInteractive",
        "-Command",
        command,
    ]

    proc = None
    timed_out = False
    out_b, err_b = b"", b""
    try:
        proc = subprocess.Popen(
            cmd,
            cwd=base,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            creationflags=_creation_flags(),
            startupinfo=_startupinfo(),
        )
        try:
            out_b, err_b = proc.communicate(timeout=timeout)
        except subprocess.TimeoutExpired:
            timed_out = True
            _kill_tree(proc.pid)
            try:
                out_b, err_b = proc.communicate(timeout=5)
            except Exception:
                out_b, err_b = b"", b""
    except FileNotFoundError:
        return _err("powershell_not_found", wall_ms=(time.perf_counter() - t0) * 1000)
    except Exception as e:
        _kill_tree(getattr(proc, "pid", None))
        return _err(f"{type(e).__name__}: {e}", wall_ms=(time.perf_counter() - t0) * 1000)
    finally:
        if proc is not None and proc.poll() is None:
            _kill_tree(proc.pid)

    stdout, u1, c1 = decode_bytes(out_b)
    stderr, u2, c2 = decode_bytes(err_b)
    decode_used, decode_uncertain = _merge_decode(u1, c1, u2, c2)

    rc = proc.returncode if proc is not None else None
    wall_ms = (time.perf_counter() - t0) * 1000
    return {
        "ok": bool(not timed_out and rc == 0),
        "rc": rc,
        "stdout": stdout,
        "stderr": stderr,
        "timed_out": bool(timed_out),
        "wall_ms": int(wall_ms),
        "exception": None,
        "path_not_allowed": False,
        "decode_used": decode_used,
        "decode_uncertain": bool(decode_uncertain),
    }


# --------------------------------------------------------------------------- #
# tools: read / write / list
# --------------------------------------------------------------------------- #

def read_text_file(sandbox_dir, path):
    t0 = time.perf_counter()
    target, err = resolve_in_sandbox(sandbox_dir, path)
    if err:
        return _err(err, path_not_allowed=True, wall_ms=(time.perf_counter() - t0) * 1000)
    if os.path.normcase(target) == os.path.normcase(_base(sandbox_dir)):
        return _err("path_not_allowed", path_not_allowed=True,
                    wall_ms=(time.perf_counter() - t0) * 1000)
    if not os.path.exists(target):
        return _err("file_not_found", wall_ms=(time.perf_counter() - t0) * 1000)
    if os.path.isdir(target):
        return _err("is_directory", wall_ms=(time.perf_counter() - t0) * 1000)
    try:
        with open(target, "rb") as f:
            raw = f.read()
    except Exception as e:
        return _err(f"{type(e).__name__}: {e}", wall_ms=(time.perf_counter() - t0) * 1000)
    content, used, uncertain = decode_bytes(raw)
    return {
        "ok": True,
        "rc": 0,
        "stdout": content,
        "stderr": "",
        "content": content,
        "path": str(path).replace("\\", "/"),
        "timed_out": False,
        "wall_ms": int((time.perf_counter() - t0) * 1000),
        "exception": None,
        "path_not_allowed": False,
        "decode_used": used,
        "decode_uncertain": bool(uncertain),
    }


def write_text_file(sandbox_dir, path, content):
    t0 = time.perf_counter()
    target, err = resolve_in_sandbox(sandbox_dir, path)
    if err:
        return _err(err, path_not_allowed=True, wall_ms=(time.perf_counter() - t0) * 1000)
    if os.path.normcase(target) == os.path.normcase(_base(sandbox_dir)):
        return _err("path_not_allowed", path_not_allowed=True,
                    wall_ms=(time.perf_counter() - t0) * 1000)
    if os.path.isdir(target):
        return _err("is_directory", wall_ms=(time.perf_counter() - t0) * 1000)
    if not isinstance(content, str):
        return _err("content_not_text", wall_ms=(time.perf_counter() - t0) * 1000)
    try:
        parent = os.path.dirname(target)
        if parent:
            os.makedirs(parent, exist_ok=True)
        with open(target, "wb") as f:
            f.write(content.encode("utf-8"))
    except Exception as e:
        return _err(f"{type(e).__name__}: {e}", wall_ms=(time.perf_counter() - t0) * 1000)
    return {
        "ok": True,
        "rc": 0,
        "stdout": "",
        "stderr": "",
        "path": str(path).replace("\\", "/"),
        "bytes_written": len(content.encode("utf-8")),
        "timed_out": False,
        "wall_ms": int((time.perf_counter() - t0) * 1000),
        "exception": None,
        "path_not_allowed": False,
        "decode_used": "utf-8",
        "decode_uncertain": False,
    }


def list_directory(sandbox_dir, path):
    t0 = time.perf_counter()
    target, err = resolve_in_sandbox(sandbox_dir, path)
    if err:
        return _err(err, path_not_allowed=True, wall_ms=(time.perf_counter() - t0) * 1000)
    if not os.path.exists(target):
        return _err("file_not_found", wall_ms=(time.perf_counter() - t0) * 1000)
    if not os.path.isdir(target):
        return _err("not_a_directory", wall_ms=(time.perf_counter() - t0) * 1000)
    entries = []
    try:
        for name in sorted(os.listdir(target)):
            fp = os.path.join(target, name)
            is_dir = os.path.isdir(fp)
            size = None if is_dir else os.path.getsize(fp)
            entries.append({"name": name, "is_dir": is_dir, "size": size})
    except Exception as e:
        return _err(f"{type(e).__name__}: {e}", wall_ms=(time.perf_counter() - t0) * 1000)
    return {
        "ok": True,
        "rc": 0,
        "stdout": json.dumps(entries, ensure_ascii=False),
        "stderr": "",
        "entries": entries,
        "path": str(path).replace("\\", "/"),
        "timed_out": False,
        "wall_ms": int((time.perf_counter() - t0) * 1000),
        "exception": None,
        "path_not_allowed": False,
        "decode_used": "utf-8",
        "decode_uncertain": False,
    }


TOOL_FUNCS = {
    "run_command": run_command,
    "read_text_file": read_text_file,
    "write_text_file": write_text_file,
    "list_directory": list_directory,
}

TOOL_REQUIRED_ARGS = {
    "run_command": ["command"],
    "read_text_file": ["path"],
    "write_text_file": ["path", "content"],
    "list_directory": ["path"],
}


# --------------------------------------------------------------------------- #
# failure classification (call level, H1-H4 / S1-S2)
# --------------------------------------------------------------------------- #

S1_PATTERNS = [
    "ParameterBindingException",
    "CommandNotFoundException",
    "找不到",
    "无法将",
    "无法找到",
    "不是内部或外部命令",
    "无法识别",
    "缺少参数",
    "NamedParameterNotFound",
]
S1_RE = re.compile("|".join(re.escape(p) for p in S1_PATTERNS), re.IGNORECASE)


def classify_call(name, result, args_ok=True):
    """Return list of call-level codes (H1-H4, S1-S2) from a tool result."""
    if not args_ok:
        return ["H4"]
    codes = []
    if result.get("timed_out"):
        codes.append("H2")
    if result.get("path_not_allowed"):
        codes.append("H3")
    exc = result.get("exception")
    if exc and not result.get("timed_out") and exc != "path_not_allowed":
        codes.append("H3")
    if name == "run_command" and not result.get("timed_out"):
        rc = result.get("rc")
        if isinstance(rc, int) and rc != 0:
            codes.append("H1")
        if rc == 0 and S1_RE.search(result.get("stderr") or ""):
            codes.append("S1")
    text = (result.get("stdout") or "") + (result.get("stderr") or "")
    if "\ufffd" in text or result.get("decode_uncertain"):
        codes.append("S2")
    # dedupe, stable order
    seen = set()
    out = []
    for c in codes:
        if c not in seen:
            seen.add(c)
            out.append(c)
    return out


def looks_like_encoding_loss(text, expected):
    """True when `text` fails to recover the expected Chinese payload.

    Used by red-first evidence for the 'reproducible mojibake' clause
    (design §7.3.3); not a general-purpose oracle.
    """
    if text is None:
        return False
    if "\ufffd" in text:
        return True
    t = text.replace("\r\n", "\n").replace("\r", "\n").strip()
    e = (expected or "").replace("\r\n", "\n").replace("\r", "\n").strip()
    if t == e:
        return False
    if any("\u4e00" <= ch <= "\u9fff" for ch in (expected or "")):
        return True
    return False


# --------------------------------------------------------------------------- #
# sandbox builder / cleanup
# --------------------------------------------------------------------------- #

def build_sandbox(sandbox_dir, setup):
    """Create a FRESH sandbox from a setup spec. Returns a manifest list."""
    sandbox_dir = os.path.abspath(sandbox_dir)
    if os.path.exists(sandbox_dir):
        shutil.rmtree(sandbox_dir, ignore_errors=False)
    os.makedirs(sandbox_dir, exist_ok=True)
    manifest = []

    setup = setup or {}
    for d in setup.get("dirs") or []:
        target, err = resolve_in_sandbox(sandbox_dir, d)
        if err:
            raise ValueError(f"invalid setup dir (outside sandbox): {d}")
        os.makedirs(target, exist_ok=True)
        manifest.append({"kind": "dir", "path": str(d).replace("\\", "/")})

    files = setup.get("files") or {}
    for rel, spec in files.items():
        target, err = resolve_in_sandbox(sandbox_dir, rel)
        if err:
            raise ValueError(f"invalid setup file (outside sandbox): {rel}")
        rel_norm = str(rel).replace("\\", "/")
        if rel_norm == "" or os.path.normcase(target) == os.path.normcase(_base(sandbox_dir)):
            raise ValueError(f"invalid setup file path: {rel}")
        parent = os.path.dirname(target)
        if parent:
            os.makedirs(parent, exist_ok=True)
        spec = spec or {}
        kind = spec.get("kind", "text")
        if kind == "text":
            data = str(spec.get("content", "")).encode("utf-8")
        elif kind == "binary":
            data = base64.b64decode(spec.get("b64", ""))
        else:
            raise ValueError(f"unknown setup file kind: {kind}")
        with open(target, "wb") as f:
            f.write(data)
        manifest.append({"kind": kind, "path": rel_norm, "bytes": len(data)})

    return manifest


def cleanup_sandbox(sandbox_dir):
    try:
        if sandbox_dir and os.path.exists(sandbox_dir):
            shutil.rmtree(sandbox_dir, ignore_errors=True)
        return True
    except Exception:
        return False


# --------------------------------------------------------------------------- #
# oracle normalization + judge (SCHEMA §1.2 / §3)
# --------------------------------------------------------------------------- #

_EDGE_PUNCT = "。，、：；！？.,;:!?\"'“”‘’（）()【】[]"


def _nfkc(s):
    return unicodedata.normalize("NFKC", s if isinstance(s, str) else str(s))


def norm_exact(s):
    s = _nfkc(s).strip()
    # strip leading/trailing common punctuation repeatedly
    changed = True
    while changed and s:
        changed = False
        if s and s[0] in _EDGE_PUNCT:
            s = s[1:]
            changed = True
        if s and s[-1] in _EDGE_PUNCT:
            s = s[:-1]
            changed = True
    s = re.sub(r"\s+", " ", s).strip()
    return s


def first_number(s):
    m = re.search(r"-?\d[\d,]*\.?\d*", _nfkc(s))
    if not m:
        return None
    try:
        return float(m.group(0).replace(",", ""))
    except Exception:
        return None


def norm_name(s):
    return _nfkc(s).strip()


def _ascii_lower(s):
    return "".join(ch.lower() if ord(ch) < 128 else ch for ch in s)


def norm_rel_path(s):
    p = str(s).replace("\\", "/")
    while p.startswith("./"):
        p = p[2:]
    return p


def _newline_norm(s):
    return s.replace("\r\n", "\n").replace("\r", "\n")


def _safe_target(sandbox_dir, rel):
    target, err = resolve_in_sandbox(sandbox_dir, rel)
    if err:
        return None
    return target


def _read_utf8(path):
    with open(path, "rb") as f:
        raw = f.read()
    return raw.decode("utf-8")


def judge_oracle(sandbox_dir, oracle, final_answer=""):
    """Judge one oracle. Returns {"ok": bool, "detail": str, ...}."""
    oracle = oracle or {}
    otype = oracle.get("type")
    expected = oracle.get("expected")
    fa = "" if final_answer is None else str(final_answer)
    detail = {}

    if otype == "answer_number":
        x = first_number(fa)
        detail = {"got": x, "expected": expected}
        if x is None:
            return {"ok": False, "detail": f"no number in answer: {fa[:120]!r}"}
        try:
            exp = float(expected)
        except Exception:
            return {"ok": False, "detail": f"invalid expected: {expected!r}"}
        if exp.is_integer():
            ok = abs(x - round(x)) < 1e-9 and int(round(x)) == int(exp)
        else:
            ok = abs(x - exp) < 1e-9
        return {"ok": bool(ok), "detail": detail}

    if otype == "answer_exact":
        a = norm_exact(fa)
        e = norm_exact(expected)
        return {"ok": a == e, "detail": {"normalized_answer": a, "normalized_expected": e}}

    if otype == "answer_contains":
        a = norm_exact(fa)
        e = norm_exact(expected)
        return {"ok": (e in a) if e else False,
                "detail": {"normalized_expected": e, "normalized_answer_head": a[:200]}}

    if otype in ("file_exists", "dir_exists", "file_hash_md5",
                 "file_content_equals", "file_content_contains"):
        target = _safe_target(sandbox_dir, oracle.get("path"))
        if target is None:
            return {"ok": False, "detail": "path_not_allowed"}
        if otype == "file_exists":
            ok = os.path.isfile(target)
            return {"ok": ok, "detail": {"exists": os.path.exists(target), "is_file": ok}}
        if otype == "dir_exists":
            ok = os.path.isdir(target)
            return {"ok": ok, "detail": {"exists": os.path.exists(target), "is_dir": ok}}
        if not os.path.isfile(target):
            return {"ok": False, "detail": "file_missing"}
        if otype == "file_hash_md5":
            with open(target, "rb") as f:
                got = hashlib.md5(f.read()).hexdigest()
            exp = str(expected).strip().lower()
            return {"ok": got == exp, "detail": {"got": got, "expected": exp}}
        try:
            text = _read_utf8(target)
        except UnicodeDecodeError:
            return {"ok": False, "detail": "UNDECIDABLE: target not decodable as UTF-8"}
        text = _newline_norm(text)
        e = _newline_norm("" if expected is None else str(expected))
        if otype == "file_content_equals":
            return {"ok": text == e, "detail": {"got_len": len(text), "expected_len": len(e)}}
        return {"ok": e in text, "detail": {"expected_len": len(e), "got_len": len(text)}}

    if otype == "files_set":
        d = oracle.get("dir")
        pattern = oracle.get("pattern") or "*"
        target = _safe_target(sandbox_dir, d)
        if target is None:
            return {"ok": False, "detail": "path_not_allowed"}
        if not os.path.isdir(target):
            return {"ok": False, "detail": "dir_missing"}
        if ".." in str(pattern).replace("\\", "/").split("/"):
            return {"ok": False, "detail": "path_not_allowed"}
        got = set()
        for fp in _glob.glob(os.path.join(target, pattern)):
            if os.path.isfile(fp):
                got.add(_ascii_lower(norm_name(os.path.basename(fp))))
        exp = set()
        for name in (expected or []):
            exp.add(_ascii_lower(norm_name(name)))
        return {"ok": got == exp, "detail": {"got": sorted(got), "expected": sorted(exp)}}

    return {"ok": False, "detail": f"unknown_oracle_type: {otype!r}"}


# --------------------------------------------------------------------------- #
# misc utilities shared with the harness
# --------------------------------------------------------------------------- #

def norm_command(cmd):
    """Normalized command for R2 comparison (NFKC+strip+collapse whitespace)."""
    if cmd is None:
        return ""
    return re.sub(r"\s+", " ", _nfkc(str(cmd)).strip())


def tool_result_record(seq, rnd, call_id, name, result):
    return {
        "seq": seq,
        "round": rnd,
        "call_id": call_id,
        "name": name,
        "ok": bool(result.get("ok")),
        "rc": result.get("rc"),
        "timed_out": bool(result.get("timed_out", False)),
        "path_not_allowed": bool(result.get("path_not_allowed", False)),
        "stdout": result.get("stdout", "") or "",
        "stderr": result.get("stderr", "") or "",
        "exception": result.get("exception"),
        "decode_used": result.get("decode_used"),
        "decode_uncertain": bool(result.get("decode_uncertain", False)),
        "wall_ms": int(result.get("wall_ms", 0) or 0),
    }
