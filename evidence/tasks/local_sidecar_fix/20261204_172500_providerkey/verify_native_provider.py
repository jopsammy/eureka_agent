# -*- coding: utf-8 -*-
"""live 验证：新代码下 eureka 会话 providerID 为原生 deepseek（无 Cherry-）。"""
import json, os, sqlite3, subprocess, sys, time, urllib.request, urllib.error
import psutil

REPO = r"D:\eureka_agent"
MODULES = os.path.join(REPO, "modules")
CONTRACT = os.path.join(MODULES, "模块i_EurekaProkaryon", "contracts", "provider_contract.json")
TRUTH_DB = os.path.join(MODULES, "模块i_EurekaProkaryon", "data", "truth_eureka.db")
RUN = os.path.dirname(os.path.abspath(__file__))
PORT = 23336
BASE = f"http://127.0.0.1:{PORT}"
NO_WINDOW = 0x08000000
ELECTRON_PID = int(sys.argv[1]) if len(sys.argv) > 1 else 6732
START = time.monotonic()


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
def post(base, path, body, timeout=60):
    req = urllib.request.Request(base + path, data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, json.loads(r.read().decode("utf-8", "replace") or "{}")
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read().decode("utf-8", "replace") or "{}")
def health(base):
    try: return 200 <= http_get(base + "/healthz", 2)[0] < 300
    except Exception: return False


def main():
    res = {"verdict": "BLOCKED", "evidence": {}}
    env = dict(psutil.Process(ELECTRON_PID).environ())
    res["evidence"]["electron_model_ref"] = env.get("EUREKA_MODEL_REF")
    env.update({
        "EUREKA_KERNEL_BACKEND": "prokaryon", "EUREKA_KERNEL_PORT": str(PORT),
        "EUREKA_KERNEL_BASE_URL": BASE, "EUREKA_KERNEL_DEFAULT_MODEL": "deepseek:deepseek-flash",
        "EUREKA_MODEL_REF": "deepseek/deepseek-v4-flash", "EUREKA_TRUTH_DB": TRUTH_DB,
        "EUREKA_PROVIDER_CONTRACT": CONTRACT, "EUREKA_PROJECT_ROOT": REPO,
        "PYTHONPATH": MODULES, "PYTHONUTF8": "1", "NO_PROXY": "*",
    })
    cmd = [sys.executable, "-m", "模块0_核适配层.u0_kernel_standalone",
           "--backend", "prokaryon", "--port", str(PORT),
           "--truth-db", TRUTH_DB, "--provider-contract", CONTRACT,
           "--model-ref", "deepseek/deepseek-v4-flash"]
    proc = subprocess.run(cmd, cwd=REPO, env=env, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", timeout=60, creationflags=NO_WINDOW)
    res["evidence"]["launcher_rc"] = proc.returncode
    res["evidence"]["launcher_err"] = (proc.stderr or "")[-800:]
    ok = until(50.0, lambda: health(BASE))
    res["evidence"]["kernel_healthy"] = bool(ok)
    if not ok:
        res["detail"] = "kernel not ready"; write(res); return 1

    st, body = post(BASE, "/session", {"agent": "eureka",
        "model": {"provider": "deepseek", "model_id": "deepseek-flash"},
        "metadata": {"workspace_root": REPO}})
    payload = body.get("data") if isinstance(body, dict) else None
    payload = payload if isinstance(payload, dict) else body
    sid = (payload or {}).get("id") or (payload or {}).get("session_id")
    res["evidence"]["create_status"] = st
    res["evidence"]["session"] = sid
    if not sid:
        res["verdict"] = "FAIL"; res["detail"] = f"create failed {body}"; write(res); return 1

    # 读 session.created 的 providerID
    def created():
        try:
            c = sqlite3.connect(TRUTH_DB); c.row_factory = sqlite3.Row
            r = c.execute("SELECT data FROM event WHERE aggregate_id=? AND type='session.created' ORDER BY seq LIMIT 1", (sid,)).fetchone()
            c.close()
            if r:
                d = json.loads(r["data"]); return d
        except Exception:
            return None
        return None
    cd = until(10.0, created)
    prov = None
    if cd:
        prov = ((cd.get("info") or {}).get("model") or {}).get("providerID") or cd.get("model_provider")
    res["evidence"]["session_provider_id"] = prov

    st2, _ = post(BASE, f"/session/{sid}/prompt", {"text": "只回复：好", "agent": "eureka"})
    res["evidence"]["prompt_status"] = st2
    def term():
        try:
            c = sqlite3.connect(TRUTH_DB); c.row_factory = sqlite3.Row
            r = c.execute("SELECT data FROM event WHERE aggregate_id=? AND type='session.terminal' ORDER BY seq DESC LIMIT 1", (sid,)).fetchone()
            a = c.execute("SELECT data FROM event WHERE aggregate_id=? AND type='message.assistant' ORDER BY seq DESC LIMIT 1", (sid,)).fetchone()
            c.close()
            if r:
                d = json.loads(r["data"]); ad = json.loads(a["data"]) if a else None
                return {"cause": d.get("cause"), "assistant": ({"http_status": ad.get("http_status"), "text_present": bool(ad.get("text"))} if ad else None)}
        except Exception:
            return None
        return None
    t = until(60.0, term)
    res["evidence"]["terminal"] = t
    good = prov == "deepseek" and bool(t) and t.get("cause") == "run_completed" and (t.get("assistant") or {}).get("http_status") == 200
    res["verdict"] = "PASS" if good else "FAIL"
    res["note"] = "期望 providerID=deepseek（无 Cherry-）且回合 run_completed"
    write(res)
    return 0 if res["verdict"] == "PASS" else 1


def write(res):
    res["elapsed_s"] = round(elapsed(), 2)
    json.dump(res, open(os.path.join(RUN, "native_provider_result.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(json.dumps(res, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    sys.exit(main())
