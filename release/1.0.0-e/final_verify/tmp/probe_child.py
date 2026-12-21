import json
import sys
import time
from types import SimpleNamespace

SESSION_DIR = r"D:\eureka_agent\cherry-studio-1.9\dist\win-unpacked\resources\runtime\modules\模块i_EurekaProkaryon\session".replace("cherry-studio-1.9", "cherry-studio-v1.9")
EMPTY_ROOT = r"D:\eureka_agent\test_reports\release_1_0_0_e\final_verify\tmp\empty_root"

sys.path.insert(0, SESSION_DIR)
import builtin_tools  # noqa: E402

action = sys.argv[1]
sid = sys.argv[2] if len(sys.argv) > 2 else "ses_probe_20261219_b"
builtin_tools.REPO_ROOT = EMPTY_ROOT


def ctx(session_id):
    return {"session": SimpleNamespace(agent="eureka", session_id=session_id)}


out = {
    "action": action,
    "builtin_tools_file": builtin_tools.__file__,
    "resolve_search": list(builtin_tools._resolve_search_provider()),
    "resolve_fetch": list(builtin_tools._resolve_fetch_provider()),
    "search_config_candidates": list(builtin_tools._search_config_candidates()),
}

t0 = time.monotonic()
try:
    if action == "websearch":
        r = builtin_tools.dispatch_tool(
            "websearch",
            {"query": "OpenCode Exa Parallel MCP web search", "numResults": 3},
            context=ctx(sid))
    elif action == "webfetch":
        r = builtin_tools.dispatch_tool(
            "webfetch", {"url": "https://example.com", "format": "text"},
            context=ctx(sid))
    else:
        raise SystemExit("unknown action")
except Exception as exc:  # noqa: BLE001
    r = {"ok": False, "exception": f"{type(exc).__name__}: {exc}"}
dt = round(time.monotonic() - t0, 3)
content = r.get("content") if isinstance(r, dict) else None
if not isinstance(content, dict):
    content = {}
out.update({
    "ok": r.get("ok"),
    "provider": content.get("provider"),
    "count": content.get("count"),
    "elapsed_s": dt,
    "error_code": r.get("error_code"),
    "detail": content.get("detail"),
})
if action == "websearch":
    results = content.get("results") or []
    out["title_url_nonempty"] = sum(
        1 for x in results
        if isinstance(x, dict) and str(x.get("title") or "").strip()
        and str(x.get("url") or "").strip())
    out["titles_urls"] = [
        {"title": x.get("title"), "url": x.get("url")} for x in results[:3]
        if isinstance(x, dict)]
else:
    text = content.get("content")
    out["title"] = content.get("title")
    out["content_len"] = len(text) if isinstance(text, str) else None
    out["content_preview"] = text[:200] if isinstance(text, str) else None

print(json.dumps(out, ensure_ascii=False))
