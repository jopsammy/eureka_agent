# -*- coding: utf-8 -*-
"""隔离 GREEN：用 Electron(17212) 真实 env（含 DEEPSEEK_API_KEY）+ 现有契约，
在独立端口 23399 起 prokaryon 核，跑一次真实 Cherry-deepseek 回合。

目的：验证「key 在 env 里，核就能解析并使用 deepseek」——即 stale 核（无 key）
是当前 eureka 失败的根因。使用独立 truth DB，避免与在线核 20720 争 SQLite 锁。

不修改产品代码；只读 electron env 并按 cold-start argv 复刻。
"""
import json, os, socket, sqlite3, subprocess, sys, time, urllib.request, urllib.error
import psutil

REPO = r"D:\eureka_agent"
MODULES = os.path.join(REPO, "modules")
CONTRACT = os.path.join(MODULES, "模块i_EurekaProkaryon", "contracts", "provider_contract.json")
RUN = os.path.dirname(os.path.abspath(__file__))
TRUTH_DB = os.path.join(RUN, "truth_isolated.db")
PORT = 23399
BASE = f"http://127.0.0.1:{PORT}"
DEADLINE = 120.0
START = time.monotonic()
NO_WINDOW = 0x08000000
ELECTRON_PID = int(sys.argv[1]) if len(sys.argv) > 1 else 17212


def elapsed():
    return time.monotonic() - START


def until(d, fn, iv=0.25):
    while elapsed() < d:
        v = fn()
        if v:
            return v
        time.sleep(iv)
    return None


def http_get(url, timeout=3):
    with urllib.request.urlopen(url, timeout=timeout) as r:
        return r.status, r.read().decode("utf-8", "replace")


def post(base, path, body, timeout=30):
    data = json.dumps(body).encode()
    req = urllib.request.Request(base + path, data=data,
                                 headers={"Content-Type": "application/json"}, method="POST")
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


def find_kernel_env(pid):
    try:
        p = psutil.Process(pid)
        env = p.environ()
        return {k: env.get(k) for k in (
            "DEEPSEEK_API_KEY", "EUREKA_LOCAL_MODEL_SIDECAR", "EUREKA_INSTANCE_TAG",
            "EUREKA_LOCAL_PORT", "EUREKA_PROVIDER_CONTRACT", "EUREKA_MODEL_REF")}
    except Exception as e:
        return {"err": str(e)}


def main():
    res = {"verdict": "BLOCKED", "evidence": {}}
    # 1) 从 electron 取真实 env（含 key）
    eproc = psutil.Process(ELECTRON_PID)
    eproc_env = eproc.environ()
    res["evidence"]["electron_pid"] = ELECTRON_PID
    res["evidence"]["electron_has_deepseek_key"] = bool(eproc_env.get("DEEPSEEK_API_KEY"))
    if not eproc_env.get("DEEPSEEK_API_KEY"):
        res["detail"] = "electron env has no DEEPSEEK_API_KEY"
        write(res); return 1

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
                          timeout=60, creationflags=NO_WINDOW)
    res["evidence"]["launcher_rc"] = proc.returncode
    res["evidence"]["launcher_err"] = (proc.stderr or "")[-1500:]

    ok = until(50.0, lambda: health(BASE))
    res["evidence"]["kernel_healthy"] = bool(ok)
    if not ok:
        res["verdict"] = "BLOCKED"; res["detail"] = "kernel /healthz not ready"; write(res); return 1

    # 2) 找 23399 核 pid，确认 env 含 key
    kpid = None
    for p in psutil.process_iter(["pid", "cmdline"]):
        try:
            cl = " ".join(p.info["cmdline"] or [])
        except Exception:
            continue
        if "session/server.py" in cl.replace("\\", "/") and f"--port {PORT}" in cl:
            kpid = p.info["pid"]; break
    res["evidence"]["kernel_pid"] = kpid
    kenv = find_kernel_env(kpid) if kpid else {}
    res["evidence"]["kernel_env_masked"] = {
        "has_deepseek_key": bool(kenv.get("DEEPSEEK_API_KEY")),
        "has_sidecar": bool(kenv.get("EUREKA_LOCAL_MODEL_SIDECAR")),
        "has_tag": bool(kenv.get("EUREKA_INSTANCE_TAG")),
    }

    # 3) 真实 eureka + Cherry-deepseek 回合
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
                d = json.loads(r["data"])
                ad = json.loads(a["data"]) if a else None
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
    res["note"] = "隔离核（含 key）验证；不改产品代码。"
    write(res)
    return 0 if res["verdict"] == "PASS" else 1


def write(res):
    res["elapsed_s"] = round(elapsed(), 2)
    out = os.path.join(RUN, "verify_provider_key_result.json")
    json.dump(res, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(json.dumps(res, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    sys.exit(main())
