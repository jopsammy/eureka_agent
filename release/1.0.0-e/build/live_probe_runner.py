# -*- coding: utf-8 -*-
"""Isolated live probe runner executed by packaged win-unpacked python.exe (-B safe)."""
import json
import os
import sys
import time
import types

sys.dont_write_bytecode = True
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

WIN_RUNTIME = r"D:\eureka_agent\cherry-studio-v1.9\dist\win-unpacked\resources\runtime"
SESSION_DIR = os.path.join(WIN_RUNTIME, "modules", "模块i_EurekaProkaryon", "session")
EMPTY_ROOT = r"D:\eureka_agent\test_reports\release_1_0_0_e\smoke_tmp\empty_root2"

if SESSION_DIR not in sys.path:
    sys.path.insert(0, SESSION_DIR)

import builtin_tools  # noqa: E402

builtin_tools.REPO_ROOT = EMPTY_ROOT


def ctx(session_id):
    return {"session": types.SimpleNamespace(agent="eureka", session_id=session_id)}


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    if mode == "fnv":
        routes = {
            "ses_probe_20261219_b": builtin_tools._free_search_provider("ses_probe_20261219_b"),
            "ses_probe_20261219_a": builtin_tools._free_search_provider("ses_probe_20261219_a"),
        }
        ok = routes["ses_probe_20261219_b"] == "exa" and routes["ses_probe_20261219_a"] == "parallel"
        print(json.dumps({"ok": ok, "routes": routes, "repo_root": builtin_tools.REPO_ROOT,
                          "default_provider": builtin_tools.DEFAULT_SEARCH_PROVIDER}, ensure_ascii=False))
        return
    if mode == "websearch":
        session_id = sys.argv[2]
        query = sys.argv[3]
        num_results = int(sys.argv[4])
        t0 = time.time()
        result = builtin_tools.dispatch_tool(
            "websearch", {"query": query, "numResults": num_results}, context=ctx(session_id))
        elapsed = round(time.time() - t0, 2)
        content = result.get("content") if isinstance(result.get("content"), dict) else {}
        results = content.get("results") if isinstance(content.get("results"), list) else []
        first3 = []
        for item in results[:3]:
            if isinstance(item, dict):
                title = item.get("title")
                url = item.get("url")
                first3.append({
                    "title": title if isinstance(title, str) else "",
                    "url": url if isinstance(url, str) else "",
                    "title_nonempty": bool(isinstance(title, str) and title.strip()),
                    "url_nonempty": bool(isinstance(url, str) and url.strip()),
                })
        print(json.dumps({
            "ok": result.get("ok"),
            "error_code": result.get("error_code"),
            "provider": content.get("provider"),
            "count": content.get("count"),
            "truncated": content.get("truncated"),
            "results_first3": first3,
            "dispatch_elapsed_s": elapsed,
            "session_id": session_id,
        }, ensure_ascii=False))
        return
    if mode == "webfetch":
        url = sys.argv[2]
        fmt = sys.argv[3]
        t0 = time.time()
        result = builtin_tools.dispatch_tool(
            "webfetch", {"url": url, "format": fmt}, context=ctx("ses_probe_20261219_b"))
        elapsed = round(time.time() - t0, 2)
        content = result.get("content") if isinstance(result.get("content"), dict) else {}
        ok = result.get("ok")
        error_code = result.get("error_code")
        status = 200 if ok is True else None
        if not ok and isinstance(error_code, str) and error_code.startswith("fetch_http_"):
            try:
                status = int(error_code.rsplit("_", 1)[1])
            except Exception:  # noqa: BLE001
                status = None
        text = content.get("content") if isinstance(content.get("content"), str) else ""
        print(json.dumps({
            "ok": ok,
            "error_code": error_code,
            "provider": content.get("provider"),
            "status": status,
            "status_note": "dispatch_tool contract exposes no raw status; ok=true maps to 2xx; error_code fetch_http_<n> carries non-2xx",
            "url": content.get("url") or url,
            "final_url": content.get("final_url"),
            "title": content.get("title"),
            "content_len": len(text),
            "truncated": content.get("truncated"),
            "dispatch_elapsed_s": elapsed,
        }, ensure_ascii=False))
        return
    print(json.dumps({"ok": False, "error": "unknown mode"}))


if __name__ == "__main__":
    main()
