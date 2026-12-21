"""F45 governance file tools probe (F40 adapter entry target).

Modes:
  --mode red    : pre-fix proof that the new core has NO read/write tools, so a
                  Geass session cannot write public/** (tool_not_allowed).
  --mode green  : post-fix permission-matrix / negative / atomic-write checks
                  against an INJECTED temporary repo root (never touches real public/**).

The probe is self-contained (plain asserts, exit 0/1) and is meant to be run via
test_reports/_harness/test_entry_adapter.py (<=120s case wall).
"""

from __future__ import annotations

import argparse
import os
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO_ROOT = os.path.dirname(os.path.dirname(_HERE))  # test_reports/f45_file_tools -> repo root
_SESSION_DIR = os.path.join(_REPO_ROOT, "modules", "模块i_EurekaProkaryon", "session")
if _SESSION_DIR not in sys.path:
    sys.path.insert(0, _SESSION_DIR)

import builtin_tools  # noqa: E402


def _print(msg: str) -> None:
    print(msg, flush=True)


def _session(agent):
    return {"session": SimpleNamespace(agent=agent)}


def _tool_names() -> list[str]:
    names: list[str] = []
    for spec in builtin_tools.TOOL_SPECS:
        fn = spec.get("function") if isinstance(spec, dict) else None
        if isinstance(fn, dict) and isinstance(fn.get("name"), str):
            names.append(fn["name"])
    return names


def _dispatch(name, args, agent, *, session=True, context=None):
    ctx = context if context is not None else (_session(agent) if session else None)
    return builtin_tools.dispatch_tool(name, args, context=ctx)


def run_red() -> int:
    names = _tool_names()
    _print("RED tool names: %r" % (names,))
    assert "write" not in names, "pre-fix expectation broken: write already registered"
    assert "read" not in names, "pre-fix expectation broken: read already registered"
    assert "write" not in builtin_tools.ALLOWED_TOOL_NAMES
    assert "read" not in builtin_tools.ALLOWED_TOOL_NAMES

    w = _dispatch("write", {"path": "public/probe.json", "content": "{}"}, "Geass")
    r = _dispatch("read", {"path": "public/probe.json"}, "Geass")
    _print("RED write -> %r" % (w,))
    _print("RED read  -> %r" % (r,))
    assert w.get("ok") is False and w.get("error_code") == "tool_not_allowed"
    assert r.get("ok") is False and r.get("error_code") == "tool_not_allowed"
    _print("RED OK: Geass cannot write/read; no file tool exists pre-fix")
    return 0


def _make_root() -> Path:
    root = Path(tempfile.mkdtemp(prefix="eureka_file_tool_"))
    (root / "public").mkdir(parents=True, exist_ok=True)
    (root / ".anchors").mkdir(parents=True, exist_ok=True)
    (root / ".eureka" / ".anchors").mkdir(parents=True, exist_ok=True)
    (root / "src").mkdir(parents=True, exist_ok=True)
    (root / "src" / "code.txt").write_text("hello-src", encoding="utf-8")
    (root / "public" / "target.json").write_text('{"a":1}', encoding="utf-8")
    return root


def run_green() -> int:
    root = _make_root()
    original_root = builtin_tools.REPO_ROOT
    builtin_tools.REPO_ROOT = str(root)
    checks = 0
    try:
        # -- registration -------------------------------------------------
        names = _tool_names()
        assert "read" in names and "write" in names, names
        assert "read" in builtin_tools.ALLOWED_TOOL_NAMES
        assert "write" in builtin_tools.ALLOWED_TOOL_NAMES
        checks += 1

        # -- Geass: public/** allowed for read+write ----------------------
        w = _dispatch("write", {"path": "public/new.json", "content": '{"k":"v"}'}, "Geass")
        assert w.get("ok") is True, w
        assert w["content"]["path"] == "public/new.json"
        assert w["content"]["bytes"] == len('{"k":"v"}'.encode("utf-8"))
        assert (root / "public" / "new.json").read_text(encoding="utf-8") == '{"k":"v"}'
        r = _dispatch("read", {"path": "public/target.json"}, "Geass")
        assert r.get("ok") is True and r["content"]["text"] == '{"a":1}', r
        assert r["content"]["path"] == "public/target.json"
        checks += 1

        # -- Geass: outside public denied ---------------------------------
        assert _dispatch("write", {"path": ".anchors/x.json", "content": "{}"}, "Geass")["error_code"] == "path_not_allowed"
        assert _dispatch("write", {"path": "src/x.txt", "content": "x"}, "Geass")["error_code"] == "path_not_allowed"
        assert _dispatch("read", {"path": "src/code.txt"}, "Geass")["error_code"] == "path_not_allowed"
        checks += 1

        # -- Homura: anchors only -----------------------------------------
        assert _dispatch("write", {"path": ".anchors/state.json", "content": "{}"}, "Homura")["ok"] is True
        assert _dispatch("write", {"path": ".eureka/.anchors/s.json", "content": "{}"}, "Homura")["ok"] is True
        assert _dispatch("write", {"path": "public/x.json", "content": "{}"}, "Homura")["error_code"] == "path_not_allowed"
        assert _dispatch("read", {"path": "public/target.json"}, "Homura")["error_code"] == "path_not_allowed"
        assert _dispatch("read", {"path": ".anchors/state.json"}, "Homura")["ok"] is True
        checks += 1

        # -- GN-004: read-only all, write denied --------------------------
        assert _dispatch("read", {"path": "src/code.txt"}, "GN-004")["ok"] is True
        assert _dispatch("write", {"path": "public/x.json", "content": "{}"}, "GN-004")["error_code"] == "tool_not_allowed"
        checks += 1

        # -- other agents: read-only all, write denied --------------------
        for agent in ("eureka", "general"):
            assert _dispatch("read", {"path": "src/code.txt"}, agent)["ok"] is True
            w = _dispatch("write", {"path": "public/x.json", "content": "{}"}, agent)
            assert w.get("ok") is False and w.get("error_code") == "tool_not_allowed", (agent, w)
        checks += 1

        # -- missing / unknown context -> reject --------------------------
        for bad_ctx in (None, {}, {"session": None}, {"session": SimpleNamespace(agent="")},
                        {"session": SimpleNamespace(agent=None)}):
            w = builtin_tools.dispatch_tool("write", {"path": "public/x", "content": "x"}, context=bad_ctx)
            r = builtin_tools.dispatch_tool("read", {"path": "public/target.json"}, context=bad_ctx)
            assert w.get("ok") is False and w.get("error_code") == "tool_not_allowed", (bad_ctx, w)
            assert r.get("ok") is False and r.get("error_code") == "tool_not_allowed", (bad_ctx, r)
        checks += 1

        # -- traversal / absolute / out-of-repo escapes -------------------
        assert _dispatch("write", {"path": "../escape.txt", "content": "x"}, "Geass")["error_code"] == "path_not_allowed"
        assert _dispatch("read", {"path": "..\\..\\windows\\win.ini"}, "eureka")["error_code"] == "path_not_allowed"
        assert _dispatch("read", {"path": "C:\\Windows\\win.ini"}, "eureka")["error_code"] == "path_not_allowed"
        abs_outside = str((root.parent / "definitely_outside.txt"))
        assert _dispatch("write", {"path": abs_outside, "content": "x"}, "Geass")["error_code"] == "path_not_allowed"
        checks += 1

        # -- size cap (2MB) ------------------------------------------------
        big = "a" * (2 * 1024 * 1024 + 1)
        assert _dispatch("write", {"path": "public/big.txt", "content": big}, "Geass")["error_code"] == "file_too_large"
        checks += 1

        # -- write to directory / missing parent --------------------------
        assert _dispatch("write", {"path": "public", "content": "x"}, "Geass")["error_code"] == "path_not_allowed"
        assert _dispatch("write", {"path": "public/nope/x.txt", "content": "x"}, "Geass")["error_code"] == "path_not_allowed"
        checks += 1

        # -- read missing file --------------------------------------------
        assert _dispatch("read", {"path": "public/missing.json"}, "Geass")["error_code"] == "file_not_found"
        checks += 1

        # -- atomic write: injected os.replace failure keeps original -----
        keep = root / "public" / "keep.json"
        keep.write_text("ORIGINAL", encoding="utf-8")
        real_replace = builtin_tools._os_replace
        builtin_tools._os_replace = lambda *_a, **_k: (_ for _ in ()).throw(OSError("injected"))
        try:
            w = _dispatch("write", {"path": "public/keep.json", "content": "NEW"}, "Geass")
        finally:
            builtin_tools._os_replace = real_replace
        assert w.get("ok") is False and w.get("error_code") == "write_failed", w
        assert keep.read_text(encoding="utf-8") == "ORIGINAL", "original file corrupted on failed replace"
        leftovers = [p.name for p in (root / "public").iterdir() if p.name.startswith(".eureka_write_")]
        assert not leftovers, leftovers
        checks += 1

        # -- tool intent auto-extraction (no hardcoding) ------------------
        import tool_intent
        assert tool_intent.has_tool_intent("请用 Write 工具写入目标文件") is True
        assert tool_intent.has_tool_intent("use the read tool to inspect the file") is True
        assert tool_intent.has_tool_intent("今天天气不错") is False
        checks += 1

        _print("GREEN OK: %d groups passed (root=%s)" % (checks, root))
        return 0
    finally:
        builtin_tools.REPO_ROOT = original_root
        try:
            import shutil
            shutil.rmtree(root, ignore_errors=True)
        except Exception:
            pass


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=("red", "green"), default="green")
    parser.add_argument("--progress-file", default=os.environ.get("TEST_WALL_PROGRESS_FILE", ""))
    args = parser.parse_args()

    def _beacon(tag: str) -> None:
        if args.progress_file:
            try:
                with open(args.progress_file, "a", encoding="utf-8") as fh:
                    fh.write("PROGRESS %s\n" % tag)
            except OSError:
                pass

    _beacon("start:%s" % args.mode)
    code = run_red() if args.mode == "red" else run_green()
    _beacon("done:%s:%d" % (args.mode, code))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
