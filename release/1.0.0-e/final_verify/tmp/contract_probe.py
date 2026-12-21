import json
import os
import sys
from types import SimpleNamespace

SESSION_DIR = r"D:\eureka_agent\cherry-studio-v1.9\dist\win-unpacked\resources\runtime\modules\模块i_EurekaProkaryon\session"
EMPTY_ROOT = r"D:\eureka_agent\test_reports\release_1_0_0_e\final_verify\tmp\empty_root"
sys.path.insert(0, SESSION_DIR)
import builtin_tools  # noqa: E402

builtin_tools.REPO_ROOT = EMPTY_ROOT
calls = []


def fake_post(url, payload, headers, timeout_s):
    calls.append({"url": url, "headers": dict(headers),
                  "args": payload.get("params", {}).get("arguments")})
    text = json.dumps([{"title": "T", "url": "https://example.com"}])
    env = json.dumps({"jsonrpc": "2.0", "id": 1,
                      "result": {"content": [{"type": "text", "text": text}]}})
    return 200, env.encode("utf-8"), "application/json"


builtin_tools._http_post_json = fake_post


def ctx(sid):
    return {"session": SimpleNamespace(agent="eureka", session_id=sid)}


out = {}
os.environ["DEEPSEEK_API_KEY"] = "dk"
os.environ["EXA_API_KEY"] = "ek"
os.environ["PARALLEL_API_KEY"] = "pk"
for label, sid in [("b_exa_key_present", "ses_probe_20261219_b"),
                   ("a_parallel_key_present", "ses_probe_20261219_a")]:
    calls.clear()
    r = builtin_tools.dispatch_tool("websearch", {"query": "q", "numResults": 2},
                                    context=ctx(sid))
    c = calls[-1]
    out[label] = {"ok": r.get("ok"), "provider": (r.get("content") or {}).get("provider"),
                  "url": c["url"], "headers": c["headers"]}
# DeepSeek key only (no exa/parallel keys): free still exa for session b, no key attached
os.environ.pop("EXA_API_KEY")
os.environ.pop("PARALLEL_API_KEY")
calls.clear()
r = builtin_tools.dispatch_tool("websearch", {"query": "q", "numResults": 2},
                                context=ctx("ses_probe_20261219_b"))
c = calls[-1]
out["b_deepseek_key_only"] = {"ok": r.get("ok"), "provider": (r.get("content") or {}).get("provider"),
                              "url": c["url"], "headers": c["headers"]}
# explicit config deepseek without key -> unavailable; test via env explicit deepseek missing key
os.environ.pop("DEEPSEEK_API_KEY")
os.environ["EUREKA_SEARCH_PROVIDER"] = "deepseek"
calls.clear()
r = builtin_tools.dispatch_tool("websearch", {"query": "q"}, context=ctx("ses_probe_20261219_b"))
out["deepseek_missing_key"] = {"ok": r.get("ok"), "error_code": r.get("error_code"),
                               "detail": (r.get("content") or {}).get("detail"),
                               "http_calls": len(calls)}
print(json.dumps(out, ensure_ascii=False, indent=2))
