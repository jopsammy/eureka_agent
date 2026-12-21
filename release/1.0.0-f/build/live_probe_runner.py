# -*- coding: utf-8 -*-
"""Isolated live probe runner executed by packaged win-unpacked python.exe (1.0.0-f)."""
import json
import os
import sys
import time
import types

sys.dont_write_bytecode = True
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

WIN_RUNTIME = r"D:\eureka_agent\cherry-studio-v1.9\dist\win-unpacked\resources\runtime"
SESSION_DIR = os.path.join(WIN_RUNTIME, "modules", "模块i_EurekaProkaryon", "session")

if SESSION_DIR not in sys.path:
    sys.path.insert(0, SESSION_DIR)

import builtin_tools  # noqa: E402


def ctx(session_id):
    return {"session": types.SimpleNamespace(agent="eureka", session_id=session_id)}


def set_root(root):
    builtin_tools.REPO_ROOT = root
    builtin_tools.CURRENT_REPO_ROOT.set(root)


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    if mode == "websearch":
        project_root = sys.argv[2]
        session_id = sys.argv[3]
        query = sys.argv[4]
        num_results = int(sys.argv[5])
        set_root(project_root)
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
            "fallback": content.get("fallback"),
            "has_search_provider_unavailable": "search_provider_unavailable" in json.dumps(result, ensure_ascii=False),
            "results_first3": first3,
            "dispatch_elapsed_s": elapsed,
            "session_id": session_id,
            "project_root": project_root,
        }, ensure_ascii=False))
        return
    if mode == "keyresolve":
        project_root = sys.argv[2]
        fake_key = "sk-smoke-fake"
        set_root(project_root)
        cfg = builtin_tools._load_search_and_files_config()
        resolved = builtin_tools._resolve_search_provider(cfg)
        entries = builtin_tools._deepseek_contract_entries()
        entry_envs = [e.get("api_key_env") for e in entries if isinstance(e, dict)]
        creds = builtin_tools._deepseek_credentials()
        key, base = creds
        api_key = builtin_tools._deepseek_api_key()
        base_url = builtin_tools._deepseek_base_url()
        checks = {
            "cfg_provider_is_deepseek": isinstance(cfg, dict) and (cfg.get("search") or {}).get("provider") == "deepseek",
            "resolve_is_deepseek_none": resolved == ("deepseek", None),
            "entries_ge_2": len(entries) >= 2,
            "entries_envs": entry_envs,
            "custom_my_ds_entry_hit": "EUREKA_PKEY_MY_DS" in entry_envs,
            "key_equals_fake": key == fake_key,
            "key_length": len(key),
            "api_key_equals_creds_key": api_key == key,
            "base_is_https_api_deepseek_com": base_url == "https://api.deepseek.com",
            "creds_base": base,
            "base_url": base_url,
        }
        out = {
            "ok": all([
                checks["cfg_provider_is_deepseek"],
                checks["resolve_is_deepseek_none"],
                checks["entries_ge_2"],
                checks["custom_my_ds_entry_hit"],
                checks["key_equals_fake"],
                checks["api_key_equals_creds_key"],
                checks["base_is_https_api_deepseek_com"],
            ]),
            "resolved": list(resolved),
            "entry_count": len(entries),
            "key_redacted": "<redacted>",
            "key_length": len(key),
            "key_equal_fake": key == fake_key,
            "base_url": base_url,
            "checks": checks,
            "project_root": project_root,
        }
        print(json.dumps(out, ensure_ascii=False))
        return
    print(json.dumps({"ok": False, "error": "unknown mode"}))


if __name__ == "__main__":
    main()
