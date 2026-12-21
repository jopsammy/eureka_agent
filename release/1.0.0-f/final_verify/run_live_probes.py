# -*- coding: utf-8 -*-
"""Driver: runs isolated win-unpacked python live probes, each child <=30s."""
import datetime
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time

FV = r"D:\eureka_agent\test_reports\release_1_0_0_f\final_verify"
TMP = os.path.join(FV, "tmp")
WIN = r"D:\eureka_agent\cherry-studio-v1.9\dist\win-unpacked"
WIN_PY = os.path.join(WIN, "resources", "runtime", "python", "python.exe")
PROBE = os.path.join(FV, "live_probe.py")

CLEARED_ENVS = [
    "EXA_API_KEY", "PARALLEL_API_KEY", "DEEPSEEK_API_KEY",
    "EUREKA_DEEPSEEK_API_KEY", "EUREKA_SEARCH_PROVIDER",
    "EUREKA_PROVIDER_KEYS_PATH", "EUREKA_PROVIDER_CONTRACT",
    "EUREKA_USER_DATA_DIR", "EUREKA_PROJECT_ROOT", "EUREKA_FETCH_PROVIDER",
    "EUREKA_DEEPSEEK_BASE_URL", "F701_MODEL_BASE",
]


def snapshot_win():
    files = 0
    total = 0
    pycache = 0
    for dp, dn, fn in os.walk(WIN):
        if "__pycache__" in dn:
            pycache += dn.count("__pycache__")
        for name in fn:
            p = os.path.join(dp, name)
            try:
                total += os.path.getsize(p)
            except OSError:
                pass
            files += 1
            if name.endswith((".pyc", ".pyo")):
                pycache += 1
    return {"files": files, "bytes": total, "pycache_or_pyc": pycache}


def clean_env(tag):
    env = {}
    for k, v in os.environ.items():
        if k.startswith("EUREKA_"):
            continue
        if k in CLEARED_ENVS or k in ("PYTHONPATH", "PYTHONHOME"):
            continue
        env[k] = v
    env["EUREKA_INSTANCE_TAG"] = tag
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYTHONUTF8"] = "1"
    env["PYTHONNOUSERSITE"] = "1"
    return env


def run_child(name, args, env, cwd, log):
    entry = {"name": name, "argv": [os.path.basename(WIN_PY), "-B", os.path.basename(PROBE)] + args[1:],
             "timeout_s": 30}
    t0 = time.time()
    try:
        proc = subprocess.run(
            [WIN_PY, "-B", PROBE] + args, cwd=cwd, env=env,
            capture_output=True, timeout=30, creationflags=0x08000000)
        entry["rc"] = proc.returncode
        entry["elapsed_s"] = round(time.time() - t0, 2)
        stdout = proc.stdout.decode("utf-8", errors="replace").strip()
        stderr = proc.stderr.decode("utf-8", errors="replace").strip()
        entry["stdout"] = stdout
        entry["stderr"] = stderr
        parsed = None
        for line in reversed(stdout.splitlines()):
            line = line.strip()
            if line.startswith("{") and line.endswith("}"):
                try:
                    parsed = json.loads(line)
                    break
                except Exception:
                    continue
        entry["parsed"] = parsed
        if parsed is None:
            entry["error"] = "no json output"
    except subprocess.TimeoutExpired as exc:
        entry["timeout"] = True
        entry["elapsed_s"] = round(time.time() - t0, 2)
        entry["stdout"] = (exc.stdout or b"").decode("utf-8", errors="replace")
        entry["stderr"] = (exc.stderr or b"").decode("utf-8", errors="replace")
        entry["error"] = "timeout >30s"
    except Exception as exc:  # noqa: BLE001
        entry["elapsed_s"] = round(time.time() - t0, 2)
        entry["error"] = f"{type(exc).__name__}: {exc}"
    with open(log, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False, indent=2) + "\n---\n")
    return entry


def main():
    os.makedirs(TMP, exist_ok=True)
    empty_root = os.path.join(TMP, "empty_root")
    proj_ds = os.path.join(TMP, "proj_ds")
    cwd = os.path.join(TMP, "cwd")
    contract_path = os.path.join(TMP, "contract_smoke.json")
    overlay_path = os.path.join(TMP, "provider_keys_smoke.json")
    for d in (empty_root, proj_ds, cwd):
        if os.path.exists(d):
            shutil.rmtree(d)
        os.makedirs(d)
    os.makedirs(os.path.join(proj_ds, ".eureka", "config"), exist_ok=True)
    with open(os.path.join(proj_ds, ".eureka", "config", "search_and_files.json"),
              "w", encoding="utf-8") as f:
        json.dump({"version": 1, "search": {"enabled": True, "provider": "deepseek", "max_results": 8}},
                  f, ensure_ascii=False)
    with open(contract_path, "w", encoding="utf-8") as f:
        json.dump({"providers": {
            "deepseek": {
                "base_url": "https://api.deepseek.com/v1",
                "api_key_env": "DEEPSEEK_API_KEY",
                "models": {"deepseek-flash": {"model": "deepseek-flash", "limit": {"context": 1000000}}},
            },
            "my-ds": {
                "base_url": "https://api.deepseek.com/v1",
                "api_key_env": "EUREKA_PKEY_MY_DS",
                "models": {"deepseek-flash": {"model": "deepseek-flash"}},
            },
        }}, f, ensure_ascii=False, indent=2)
    with open(overlay_path, "w", encoding="utf-8") as f:
        json.dump({"EUREKA_PKEY_MY_DS": "sk-smoke-fake"}, f, ensure_ascii=False, indent=2)

    stamp = datetime.datetime.now().strftime("%Y%m%d%H%M%S")
    tag = "verify-isolated-f-" + stamp
    temp_key_file = os.path.join(tempfile.gettempdir(), f"eureka-provider-keys-{tag}.json")
    n = 0
    while os.path.exists(temp_key_file):
        n += 1
        tag = f"verify-isolated-f-{stamp}-{n}"
        temp_key_file = os.path.join(tempfile.gettempdir(), f"eureka-provider-keys-{tag}.json")

    before = snapshot_win()
    env = clean_env(tag)
    log = os.path.join(FV, "live_probe_children.log")
    if os.path.exists(log):
        os.remove(log)
    results = {"tag": tag, "temp_key_file": temp_key_file,
               "temp_key_file_exists": os.path.exists(temp_key_file),
               "win_before": before, "calls": {}, "started_at": datetime.datetime.now().isoformat()}

    q = "OpenCode Exa Parallel MCP"
    sid_b = "ses_verify_f_b"
    sid_a = "ses_verify_f_a"

    results["calls"]["free_session_b"] = run_child(
        "free_session_b", ["free", empty_root, empty_root, sid_b, "exa", q, "3"], env, cwd, log)
    results["calls"]["free_session_a"] = run_child(
        "free_session_a", ["free", empty_root, empty_root, sid_a, "parallel", q, "3"], env, cwd, log)
    results["calls"]["fallback_session_b"] = run_child(
        "fallback_session_b", ["fallback", empty_root, proj_ds, sid_b, "exa", q, "3"], env, cwd, log)
    results["calls"]["fallback_session_a"] = run_child(
        "fallback_session_a", ["fallback", empty_root, proj_ds, sid_a, "parallel", q, "3"], env, cwd, log)

    env_key = dict(env)
    env_key["EUREKA_PROVIDER_CONTRACT"] = contract_path
    env_key["EUREKA_PROVIDER_KEYS_PATH"] = overlay_path
    env_key["DEEPSEEK_API_KEY"] = ""
    del env_key["DEEPSEEK_API_KEY"]
    results["calls"]["keyresolve"] = run_child(
        "keyresolve", ["keyresolve", empty_root, proj_ds], env_key, cwd, log)

    after = snapshot_win()
    results["win_after"] = after
    results["win_unchanged"] = (before == after)
    results["finished_at"] = datetime.datetime.now().isoformat()

    with open(os.path.join(FV, "live_probe_results.json"), "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)

    summary = []
    for name, entry in results["calls"].items():
        p = entry.get("parsed") or {}
        if name.startswith("free") or name.startswith("fallback"):
            s = p.get("summary") or {}
            summary.append({
                "name": name, "rc": entry.get("rc"), "elapsed_s": entry.get("elapsed_s"),
                "timeout": entry.get("timeout", False), "error": entry.get("error"),
                "checks_ok": p.get("checks_ok"), "ok": s.get("ok"),
                "provider": s.get("provider"), "expected": s.get("expected_provider"),
                "count": s.get("count"), "all_first3_nonempty": s.get("all_first3_nonempty"),
                "fallback": s.get("fallback"),
                "no_unavailable": not s.get("has_search_provider_unavailable"),
                "overlay_empty": (p.get("isolation") or {}).get("overlay_is_empty"),
                "contract_empty": (p.get("isolation") or {}).get("contract_is_empty"),
                "dispatch_elapsed_s": s.get("dispatch_elapsed_s"),
            })
        else:
            c = p.get("checks") or {}
            summary.append({
                "name": name, "rc": entry.get("rc"), "elapsed_s": entry.get("elapsed_s"),
                "timeout": entry.get("timeout", False), "error": entry.get("error"),
                "all_checks_ok": p.get("all_checks_ok"), "resolved": p.get("resolved"),
                "entry_count": p.get("entry_count"), "key_redacted": p.get("key_redacted"),
                "key_length": p.get("key_length"), "base_url": c.get("base_url"),
                "key_equals_fake": c.get("key_equals_fake"),
                "search_url_ok": c.get("search_url_ok"), "fetch_url_ok": c.get("fetch_url_ok"),
                "shared_key_and_base": c.get("shared_key_and_base_for_search_and_fetch"),
                "captured_calls": c.get("captured_calls"),
                "overlay_key_names": c.get("overlay_key_names"),
            })
    results["summary"] = summary

    # clean temp
    if os.path.exists(TMP):
        shutil.rmtree(TMP)
    results["tmp_cleaned"] = not os.path.exists(TMP)

    with open(os.path.join(FV, "live_probe_results.json"), "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    print(json.dumps({
        "tag": tag, "temp_key_file_exists": results["temp_key_file_exists"],
        "win_before": before, "win_after": after, "win_unchanged": results["win_unchanged"],
        "tmp_cleaned": results["tmp_cleaned"], "summary": summary,
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
