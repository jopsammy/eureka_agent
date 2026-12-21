# -*- coding: utf-8 -*-
"""Independent isolated live probe for 1.0.0-f win-unpacked Python runtime."""
import json
import os
import sys
import time
import types
import traceback

sys.dont_write_bytecode = True
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

WIN_RUNTIME = r"D:\eureka_agent\cherry-studio-v1.9\dist\win-unpacked\resources\runtime"
SESSION_DIR = os.path.join(WIN_RUNTIME, "modules", "模块i_EurekaProkaryon", "session")
if SESSION_DIR not in sys.path:
    sys.path.insert(0, SESSION_DIR)

import builtin_tools as bt  # noqa: E402

FAKE_KEY = "sk-smoke-fake"
CLEARED_ENVS = [
    "EXA_API_KEY", "PARALLEL_API_KEY", "DEEPSEEK_API_KEY",
    "EUREKA_DEEPSEEK_API_KEY", "EUREKA_SEARCH_PROVIDER",
    "EUREKA_PROVIDER_KEYS_PATH", "EUREKA_PROVIDER_CONTRACT",
    "EUREKA_USER_DATA_DIR", "EUREKA_PROJECT_ROOT", "EUREKA_FETCH_PROVIDER",
    "EUREKA_DEEPSEEK_BASE_URL", "F701_MODEL_BASE",
]


def ctx(session_id):
    return {"session": types.SimpleNamespace(agent="eureka", session_id=session_id)}


def isolation_info():
    candidates = bt._provider_keys_path_candidates()
    overlay = bt._provider_keys_overlay()
    return {
        "instance_tag": (os.environ.get("EUREKA_INSTANCE_TAG") or ""),
        "candidate_basenames": [os.path.basename(c) for c in candidates],
        "candidate_count": len(candidates),
        "overlay_is_empty": overlay == {},
        "overlay_key_names": sorted(list(overlay.keys())) if isinstance(overlay, dict) else None,
        "contract_path_is_empty": bt._provider_contract_path() == "",
        "contract_is_empty": bt._provider_contract() == {},
        "deepseek_key_empty": bt._deepseek_api_key() == "",
        "cleared_env_unset": {k: (k not in os.environ) for k in CLEARED_ENVS},
        "pydontwritebytecode": os.environ.get("PYTHONDONTWRITEBYTECODE"),
    }


def summarize_search(result, elapsed_s, session_id, expected_provider):
    content = result.get("content") if isinstance(result.get("content"), dict) else {}
    results = content.get("results") if isinstance(content.get("results"), list) else []
    first3 = []
    for item in results[:3]:
        if isinstance(item, dict):
            title = item.get("title")
            url = item.get("url")
            first3.append({
                "title_nonempty": bool(isinstance(title, str) and title.strip()),
                "url_nonempty": bool(isinstance(url, str) and url.strip()),
                "title_len": len(title) if isinstance(title, str) else 0,
                "url_len": len(url) if isinstance(url, str) else 0,
            })
    raw = json.dumps(result, ensure_ascii=False)
    return {
        "ok": result.get("ok"),
        "error_code": result.get("error_code"),
        "provider": content.get("provider"),
        "expected_provider": expected_provider,
        "provider_matches": content.get("provider") == expected_provider,
        "count": content.get("count"),
        "count_gt_zero": isinstance(content.get("count"), int) and content.get("count") > 0,
        "results_len": len(results),
        "first3_nonempty": [x["title_nonempty"] and x["url_nonempty"] for x in first3],
        "all_first3_nonempty": len(first3) > 0 and all(x["title_nonempty"] and x["url_nonempty"] for x in first3),
        "fallback": content.get("fallback"),
        "has_search_provider_unavailable": "search_provider_unavailable" in raw,
        "dispatch_elapsed_s": elapsed_s,
        "session_id": session_id,
    }


def mode_search(mode, empty_root, project_root, session_id, expected_provider, query, num_results):
    bt.REPO_ROOT = empty_root
    token = bt.CURRENT_REPO_ROOT.set(project_root)
    try:
        iso = isolation_info()
        cfg = bt._load_search_and_files_config()
        expected_by_hash = bt._free_search_provider(session_id)
        t0 = time.time()
        result = bt.dispatch_tool(
            "websearch", {"query": query, "numResults": int(num_results)}, context=ctx(session_id))
        elapsed = round(time.time() - t0, 2)
        summary = summarize_search(result, elapsed, session_id, expected_by_hash)
        out = {
            "mode": mode,
            "query": query,
            "num_results": int(num_results),
            "isolation": iso,
            "cfg": cfg,
            "free_hash_expected": expected_by_hash,
            "summary": summary,
        }
        base_ok = (
            iso["overlay_is_empty"] and iso["contract_is_empty"]
            and iso["deepseek_key_empty"] and all(iso["cleared_env_unset"].values())
            and summary["ok"] is True and summary["provider_matches"]
            and summary["count_gt_zero"] and summary["all_first3_nonempty"]
            and not summary["has_search_provider_unavailable"]
        )
        if mode == "free":
            out["checks_ok"] = base_ok and summary["fallback"] is None
        else:
            out["checks_ok"] = base_ok and summary["fallback"] == {
                "from": "deepseek", "reason": "deepseek_api_key_missing"}
        return out
    finally:
        bt.CURRENT_REPO_ROOT.reset(token)


def mode_keyresolve(empty_root, project_root):
    bt.REPO_ROOT = empty_root
    token = bt.CURRENT_REPO_ROOT.set(project_root)
    captured = []
    orig_post = bt._http_post_json

    def fake_post(url, payload, headers, timeout_s):
        captured.append({
            "url": url,
            "auth_is_fake_bearer": headers.get("Authorization") == ("Bearer " + FAKE_KEY),
            "auth_present": bool(headers.get("Authorization")),
            "has_double_v1": "/v1/v1" in url,
        })
        if "/tools/search" in url:
            body = {"results": [
                {"title": "t1", "url": "https://example.com/1", "snippet": "s1"},
                {"title": "t2", "url": "https://example.com/2", "snippet": "s2"},
            ]}
        else:
            body = {"content": "ok", "title": "t"}
        return 200, json.dumps(body).encode("utf-8"), "application/json"

    try:
        iso = isolation_info()
        cfg = bt._load_search_and_files_config()
        resolved = bt._resolve_search_provider(cfg)
        entries = bt._deepseek_contract_entries()
        entry_envs = [e.get("api_key_env") for e in entries if isinstance(e, dict)]
        key, base = bt._deepseek_credentials()
        api_key = bt._deepseek_api_key()
        base_url = bt._deepseek_base_url()

        bt._http_post_json = fake_post
        search_res = bt.dispatch_tool(
            "websearch", {"query": "q", "numResults": 2}, context=ctx("ses_keyresolve"))
        fetch_res = bt.dispatch_tool(
            "webfetch", {"url": "https://example.com"}, context=ctx("ses_keyresolve"))
        bt._http_post_json = orig_post

        search_content = search_res.get("content") if isinstance(search_res.get("content"), dict) else {}
        fetch_content = fetch_res.get("content") if isinstance(fetch_res.get("content"), dict) else {}
        checks = {
            "overlay_is_explicit_only": iso["candidate_basenames"][:1] == ["provider_keys_smoke.json"]
            and sorted(list(iso["overlay_key_names"] or [])) == ["EUREKA_PKEY_MY_DS"],
            "overlay_key_names": sorted(list(iso["overlay_key_names"] or [])),
            "overlay_candidates": iso["candidate_basenames"],
            "cfg_provider_deepseek": isinstance(cfg, dict)
            and (cfg.get("search") or {}).get("provider") == "deepseek",
            "resolve_is_deepseek_none": resolved == ("deepseek", None),
            "entries_count": len(entries),
            "entries_envs": entry_envs,
            "custom_my_ds_entry_present": "EUREKA_PKEY_MY_DS" in entry_envs,
            "key_equals_fake": key == FAKE_KEY,
            "key_length": len(key),
            "api_key_equals_creds_key": api_key == key,
            "creds_base": base,
            "base_url": base_url,
            "base_is_api_deepseek_com": base_url == "https://api.deepseek.com",
            "captured_calls": captured,
            "websearch_ok_deepseek": search_res.get("ok") is True and search_content.get("provider") == "deepseek",
            "webfetch_ok_deepseek": fetch_res.get("ok") is True and fetch_content.get("provider") == "deepseek",
            "shared_key_and_base_for_search_and_fetch": len(captured) == 2
            and all(c["auth_is_fake_bearer"] and not c["has_double_v1"] for c in captured),
            "search_url_ok": len(captured) >= 1
            and captured[0]["url"] == "https://api.deepseek.com/v1/tools/search",
            "fetch_url_ok": len(captured) >= 2
            and captured[1]["url"] == "https://api.deepseek.com/v1/tools/fetch",
        }
        all_ok = all([
            checks["overlay_is_explicit_only"], checks["cfg_provider_deepseek"],
            checks["resolve_is_deepseek_none"], checks["custom_my_ds_entry_present"],
            checks["key_equals_fake"], checks["api_key_equals_creds_key"],
            checks["base_is_api_deepseek_com"], checks["websearch_ok_deepseek"],
            checks["webfetch_ok_deepseek"], checks["shared_key_and_base_for_search_and_fetch"],
            checks["search_url_ok"], checks["fetch_url_ok"],
        ])
        return {
            "mode": "keyresolve",
            "isolation": iso,
            "resolved": list(resolved),
            "entry_count": len(entries),
            "key_redacted": "<redacted>",
            "key_length": len(key),
            "checks": checks,
            "all_checks_ok": all_ok,
        }
    finally:
        bt._http_post_json = orig_post
        bt.CURRENT_REPO_ROOT.reset(token)


def main():
    try:
        mode = sys.argv[1]
        if mode in ("free", "fallback"):
            out = mode_search(mode, sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5],
                              sys.argv[6], sys.argv[7])
        elif mode == "keyresolve":
            out = mode_keyresolve(sys.argv[2], sys.argv[3])
        else:
            out = {"mode": mode, "error": "unknown mode"}
        print(json.dumps(out, ensure_ascii=False))
    except Exception as exc:  # noqa: BLE001
        print(json.dumps({
            "mode": sys.argv[1] if len(sys.argv) > 1 else "",
            "error": f"{type(exc).__name__}: {exc}",
            "traceback": traceback.format_exc(),
        }, ensure_ascii=False))


if __name__ == "__main__":
    main()
