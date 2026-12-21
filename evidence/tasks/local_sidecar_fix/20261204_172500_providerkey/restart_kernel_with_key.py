# -*- coding: utf-8 -*-
"""外科式修复+验证：停 stale guardian/kernel（无 DEEPSEEK key），用 Electron(17212)
真实 env（含 DEEPSEEK_API_KEY）在 23336 起新核，跑真实 Cherry-deepseek 回合。

- 复刻 app cold-start argv（u0_kernel_standalone --backend prokaryon --port 23336 ...）
- 用 electron env 作基底，确保核继承 DEEPSEEK_API_KEY
- 复用在线 truth DB（app 会 attach 到 23336 新核）
"""
import json, os, socket, sqlite3, subprocess, sys, time, urllib.request, urllib.error
import psutil

REPO = r"D:\eureka_agent"
MODULES = os.path.join(REPO, "modules")
CONTRACT = os.path.join(MODULES, "模块i_EurekaProkaryon", "contracts", "provider_contract.json")
TRUTH_DB = os.path.join(MODULES, "模块i_EurekaProkaryon", "data", "truth_eureka.db")
RUN = os.path.dirname(os.path.abspath(__file__))
PORT = 23336
BASE = f"http://127.0.0.1:{PORT}"
DEADLINE = 120.0
START = time.monotonic()
NO_WINDOW = 0x08000000
ELECTRON_PID = int(sys.argv[1]) if len(sys.argv) > 1 else 17212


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
def post(base, path, body, timeout=30):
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
def port_free(port):
    s = socket.socket(); r = s.connect_ex(("127.0.0.1", port)); s.close(); return r != 0
def find_kernel(port):
    for p in psutil.process_iter(["pid", "cmdline"]):
        try:
            cl = " ".join(p.info["cmdline"] or [])
        except Exception:
            continue
        if "session/server.py" in cl.replace("\\", "/") and f"--port {port}" in cl:
            return p.info["pid"]
    return None
def kill_pid(pid):
    try:
        p = psutil.Process(pid); p.kill(); p.wait(timeout=5); return True
    except Exception:
        return False


def main():
    res = {"verdict": "BLOCKED", "evidence": {}}
    eproc = psutil.Process(ELECTRON_PID)
    eproc_env = eproc.environ()
    res["evidence"]["electron_pid"] = ELECTRON_PID
    res["evidence"]["electron_has_deepseek_key"] = bool(eproc_env.get("DEEPSEEK_API_KEY"))
    if not eproc_env.get("DEEPSEEK_API_KEY"):
        res["detail"] = "electron env has no DEEPSEEK_API_KEY"; write(res); return 1

    # 1) 停 stale guardian/kernel（按 PID；仅在 23336 端口 owner）
    stale = []
    for p in psutil.process_iter(["pid", "cmdline"]):
        try:
            cl = " ".join(p.info["cmdline"] or [])
        except Exception:
            continue
        if "session/server.py" in cl.replace("\\", "/") and f"--port {PORT}" in cl:
            stale.append(p.info["pid"])
        if "kernel_guardian" in cl and f"--port {PORT}" in cl:
            stale.append(p.info["pid"])
    res["evidence"]["killed_pids"] = []
    for pid in sorted(set(stale)):
        ok = kill_pid(pid)
        res["evidence"]["killed_pids"].append({"pid": pid, "killed": ok})

    # 2) 等端口释放
    freed = until(15.0, lambda: port_free(PORT))
    res["evidence"]["port_freed"] = bool(freed)
    if not freed:
        res["verdict"] = "BLOCKED"; res["detail"] = "port 23336 still in use"; write(res); return 1

    # 3) 用 electron env 起新核（含 key）
    env = dict(eproc_env)
    env.update({
        "EUREKA_KERNEL_BACKEND": "prokaryon",
        "EUREKA_KERNEL_PORT": str(PORT),
        "EUREKA_KERNEL_BASE_URL": BASE,
        "EUREKA_KERNEL_DEFAULT_MODEL": "deepseek:deepseek-flash",
        "EUREKA_TRUTH_DB": TRUTH_DB,
        "EUREKA_MODEL_REF": "Cherry-deepseek/deepseek-flash",
        "EUREKA_PROVIDER_CONTRACT": CONTRACT,
        "EUREKA_PROJECT_ROOT": REPO,
        "EUREKA_INSTANCE_TAG": "dev-default",
        "EUREKA_LOCAL_API_KEY": "dummy",
        "EUREKA_LOCAL_MODEL_SIDECAR": os.path.join(os.environ.get("TEMP", ""), "eureka-local-model-dev-default.json"),
        "PYTHONPATH": MODULES,
        "PYTHONUTF8": "1",
        "NO_PROXY": "*",
    })
    env.pop("EUREKA_KERNEL_PORT_SOURCE", None)
    env.pop("EUREKA_LOCAL_PORT", None)
    env.pop("EUREKA_LOCAL_BASE_URL", None)

    cmd = [sys.executable, "-m", "模块0_核适配层.u0_kernel_standalone",
           "--backend", "prokaryon", "--port", str(PORT),
           "--truth-db", TRUTH_DB, "--provider-contract", CONTRACT,
           "--model-ref", "Cherry-deepseek/deepseek-flash"]
    proc = subprocess.run(cmd, cwd=REPO, env=env, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", timeout=60, creationflags=NO_WINDOW)
    res["evidence"]["launcher_rc"] = proc.returncode
    res["evidence"]["launcher_out"] = (proc.stdout or "")[-1200:]
    res["evidence"]["launcher_err"] = (proc.stderr or "")[-1200:]

    ok = until(50.0, lambda: health(BASE))
    res["evidence"]["kernel_healthy"] = bool(ok)
    if not ok:
        res["verdict"] = "BLOCKED"; res["detail"] = "kernel /healthz not ready"; write(res); return 1

    kpid = find_kernel(PORT)
    res["evidence"]["kernel_pid"] = kpid
    kenv = {}
    if kpid:
        try:
            kenv = psutil.Process(kpid).environ()
        except Exception:
            pass
    res["evidence"]["kernel_env_masked"] = {
        "has_deepseek_key": bool(kenv.get("DEEPSEEK_API_KEY")),
        "has_sidecar": bool(kenv.get("EUREKA_LOCAL_MODEL_SIDECAR")),
        "has_tag": bool(kenv.get("EUREKA_INSTANCE_TAG")),
    }

    # 4) 真实 eureka + Cherry-deepseek 回合
    st, body = post(BASE, "/session", {"agent": "eureka",
        "model": {"provider": "Cherry-deepseek", "model_id": "deepseek-flash"},
        "metadata": {"workspace_root": REPO}})
    payload = body.get("data") if isinstance(body, dict) else None
    payload = payload if isinstance(payload, dict) else body
    sid = (payload or {}).get("id") or (payload or {}).get("session_id")
    res["evidence"]["session"] = sid
    if not sid:
        res["verdict"] = "FAIL"; res["detail"] = f"create session failed status={st} body={body}"; write(res); return 1
    st2, _ = post(BASE, f"/session/{sid}/prompt", {"text": "只回复两个字：你好", "agent": "eureka"})
    res["evidence"]["prompt_status"] = st2

    def terminal():
        try:
            c = sqlite3.connect(TRUTH_DB); c.row_factory = sqlite3.Row
            r = c.execute("SELECT data FROM event WHERE aggregate_id=? AND type='session.terminal' ORDER BY seq DESC LIMIT 1", (sid,)).fetchone()
            a = c.execute("SELECT data FROM event WHERE aggregate_id=? AND type='message.assistant' ORDER BY seq DESC LIMIT 1", (sid,)).fetchone()
            c.close()
            if r:
                d = json.loads(r["data"]); ad = json.loads(a["data"]) if a else None
                return {"cause": d.get("cause"), "reason": d.get("error_code"),
                        "assistant": ({"http_status": ad.get("http_status"), "latency_ms": ad.get("latency_ms"),
                                       "text_present": bool(ad.get("text"))} if ad else None)}
        except sqlite3.OperationalError:
            return None
        return None

    term = until(90.0, terminal)
    res["evidence"]["terminal"] = term
    good = bool(term) and term.get("cause") == "run_completed" and term.get("assistant") and term["assistant"].get("http_status") == 200
    res["verdict"] = "PASS" if good else "FAIL"
    res["note"] = "外科式重启：用 electron env 起核；app 可 attach 到 23336。"
    write(res)
    return 0 if res["verdict"] == "PASS" else 1


def write(res):
    res["elapsed_s"] = round(elapsed(), 2)
    out = os.path.join(RUN, "restart_kernel_with_key_result.json")
    json.dump(res, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(json.dumps(res, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    sys.exit(main())
