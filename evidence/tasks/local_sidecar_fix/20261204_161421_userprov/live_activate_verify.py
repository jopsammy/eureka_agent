# -*- coding: utf-8 -*-
"""受控激活复验：按 Electron 主进程 cold-start 的真实 env/argv 拉起 23336 prokaryon 核，
核验核 env 含 EUREKA_LOCAL_MODEL_SIDECAR（且剔除 tag），再做真实 local-chat 回合。

- 不改产品代码；不改 sidecar/契约；只启动应用本来会启动的核（应用随后 attach 复用）。
- 不清理核（留给应用使用），仅清理本脚本自身无子进程。
"""
import json, os, socket, sqlite3, subprocess, sys, tempfile, time, urllib.request, urllib.error

REPO = r"D:\eureka_agent"
MODULES = os.path.join(REPO, "modules")
CONTRACT = os.path.join(MODULES, "模块i_EurekaProkaryon", "contracts", "provider_contract.json")
TRUTH_DB = os.path.join(MODULES, "模块i_EurekaProkaryon", "data", "truth_eureka.db")
SIDECAR = os.path.join(tempfile.gettempdir(), "eureka-local-model-dev-default.json")
RUN = os.path.dirname(os.path.abspath(__file__))
DEADLINE = 120.0
START = time.monotonic()
NO_WINDOW = 0x08000000

def elapsed(): return time.monotonic() - START
def until(d, fn, iv=0.25):
    while elapsed() < d:
        v = fn()
        if v: return v
        time.sleep(iv)
    return None

def http_get(url, timeout=3):
    with urllib.request.urlopen(url, timeout=timeout) as r:
        return r.status, r.read().decode("utf-8", "replace")

def post(base, path, body, timeout=10):
    data = json.dumps(body).encode()
    req = urllib.request.Request(base + path, data=data, headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, json.loads(r.read().decode("utf-8", "replace") or "{}")
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read().decode("utf-8", "replace") or "{}")

def health(base):
    try:
        return 200 <= http_get(base + "/healthz", 2)[0] < 300
    except Exception:
        return False

def find_kernel_env():
    import psutil
    for p in psutil.process_iter(["pid", "cmdline", "name"]):
        try:
            cl = " ".join(p.info["cmdline"] or [])
        except Exception:
            continue
        if "session/server.py" in cl.replace("\\", "/") and "--port 23336" in cl:
            env = p.environ()
            return p.info["pid"], {k: env.get(k) for k in (
                "EUREKA_LOCAL_MODEL_SIDECAR", "EUREKA_INSTANCE_TAG", "EUREKA_LOCAL_PORT", "EUREKA_PROVIDER_CONTRACT")}
    return None, None

def main():
    res = {"verdict": "BLOCKED", "evidence": {}}
    sidecar = json.load(open(SIDECAR, encoding="utf-8"))
    if sidecar.get("running") is not True:
        res["detail"] = f"sidecar not running: {sidecar}"; write(res); return 1
    port = sidecar["port"]; model = sidecar.get("model") or "qwen2.5-0.5b-instruct-q3_k_m"
    res["evidence"]["sidecar"] = {"port": port, "model": model}

    env = dict(os.environ)
    env.update({
        "EUREKA_KERNEL_BACKEND": "prokaryon",
        "EUREKA_TRUTH_DB": TRUTH_DB,
        "EUREKA_MODEL_REF": "Cherry-deepseek/deepseek-v4-flash",
        "EUREKA_PROVIDER_CONTRACT": CONTRACT,
        "EUREKA_LOCAL_API_KEY": "dummy",
        "EUREKA_LOCAL_MODEL_SIDECAR": SIDECAR,
        "EUREKA_INSTANCE_TAG": "dev-default",
        "EUREKA_PROJECT_ROOT": REPO,
        "EUREKA_KERNEL_DEFAULT_MODEL": "deepseek:deepseek-flash",
        "PYTHONPATH": MODULES,
        "PYTHONUTF8": "1",
        "NO_PROXY": "*",
    })
    env.pop("EUREKA_LOCAL_PORT", None)
    env.pop("EUREKA_LOCAL_BASE_URL", None)

    # 复刻 Electron cold-start：python -m u0_kernel_standalone --backend prokaryon --port 23336 ...
    cmd = [sys.executable, "-m", "模块0_核适配层.u0_kernel_standalone",
           "--backend", "prokaryon", "--port", "23336",
           "--truth-db", TRUTH_DB, "--provider-contract", CONTRACT,
           "--model-ref", "Cherry-deepseek/deepseek-v4-flash"]
    proc = subprocess.run(cmd, cwd=REPO, env=env, capture_output=True, text=True,
                          timeout=40, creationflags=NO_WINDOW)
    res["evidence"]["launcher_rc"] = proc.returncode
    res["evidence"]["launcher_out"] = (proc.stdout or "")[-1500:]
    res["evidence"]["launcher_err"] = (proc.stderr or "")[-1500:]

    base = "http://127.0.0.1:23336"
    ok = until(45.0, lambda: health(base))
    res["evidence"]["kernel_healthy"] = bool(ok)
    if not ok:
        res["verdict"] = "BLOCKED"; res["detail"] = "kernel /healthz not ready"; write(res); return 1

    kpid, kenv = find_kernel_env()
    res["evidence"]["kernel_pid"] = kpid
    res["evidence"]["kernel_env"] = kenv
    env_ok = bool(kenv) and kenv.get("EUREKA_LOCAL_MODEL_SIDECAR") == SIDECAR and not kenv.get("EUREKA_INSTANCE_TAG")
    res["evidence"]["env_ok"] = env_ok

    # 真实 local-chat 回合（模型走 Cherry-eureka-local 占位符 → sidecar 端口）
    st, body = post(base, "/session", {"agent": "local-chat",
        "model": {"provider": "Cherry-eureka-local", "model_id": model},
        "metadata": {"workspace_root": REPO}})
    payload = body.get("data") if isinstance(body, dict) else None
    payload = payload if isinstance(payload, dict) else body
    sid = (payload or {}).get("id") or (payload or {}).get("session_id")
    res["evidence"]["session"] = sid
    if not sid:
        res["verdict"] = "FAIL"; res["detail"] = f"create session failed status={st} body={body}"; write(res); return 1
    st2, _ = post(base, f"/session/{sid}/prompt", {"text": "1+1等于几", "agent": "local-chat"})
    res["evidence"]["prompt_status"] = st2

    def session_terminal():
        try:
            c = sqlite3.connect(TRUTH_DB); c.row_factory = sqlite3.Row
            r = c.execute("SELECT data FROM event WHERE aggregate_id=? AND type='session.terminal' ORDER BY seq DESC LIMIT 1", (sid,)).fetchone()
            a = c.execute("SELECT data FROM event WHERE aggregate_id=? AND type='message.assistant' ORDER BY seq DESC LIMIT 1", (sid,)).fetchone()
            c.close()
            if r:
                d = json.loads(r["data"]); ad = json.loads(a["data"]) if a else None
                return {"cause": d.get("cause"), "reason": d.get("error_code"),
                        "assistant": ({"http_status": ad.get("http_status"), "latency_ms": ad.get("latency_ms"), "text_present": bool(ad.get("text"))} if ad else None)}
        except sqlite3.OperationalError:
            return None
        return None

    term = until(60.0, session_terminal)
    res["evidence"]["terminal"] = term
    good = bool(term) and term.get("cause") == "run_completed" and term.get("assistant") and term["assistant"].get("http_status") == 200
    res["verdict"] = "PASS" if (env_ok and good) else "FAIL"
    res["note"] = "核由本脚本按 Electron cold-start env/argv 拉起，应用随后 attach 复用；不清理核。"
    write(res)
    return 0 if res["verdict"] == "PASS" else 1

def write(res):
    res["elapsed_s"] = round(elapsed(), 2)
    out = os.path.join(RUN, "live_verify_result.json")
    json.dump(res, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(json.dumps(res, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    sys.exit(main())
