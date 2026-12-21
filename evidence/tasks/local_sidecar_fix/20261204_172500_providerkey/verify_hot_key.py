# -*- coding: utf-8 -*-
"""H1 热读 live 验证（不经 guardian，直起 server.py，独立端口/DB）。

核 env 移除 DEEPSEEK_API_KEY；key 只写入 EUREKA_PROVIDER_KEYS_PATH 覆盖文件。
- S1：文件含真实 key → deepseek 回合应 PASS（证明 key 文件生效，env 无 key）。
- S2：把文件改为 bogus key（不改任何 env/契约/重启）→ 下一回合应 FAIL（证明每次重读，不缓存）。
- S3：恢复真实 key → 再下一回合 PASS（证明恢复即热生效）。
"""
import json, os, socket, sqlite3, subprocess, sys, time, urllib.request, urllib.error
import psutil

REPO = r"D:\eureka_agent"
MODULES = os.path.join(REPO, "modules")
CONTRACT = os.path.join(MODULES, "模块i_EurekaProkaryon", "contracts", "provider_contract.json")
RUN = os.path.dirname(os.path.abspath(__file__))
PORT = 23399
BASE = f"http://127.0.0.1:{PORT}"
TRUTH_DB = os.path.join(RUN, "truth_hotkey.db")
KEYS = os.path.join(RUN, "eureka-provider-keys-keytest.json")
TAG = "keytest"
NO_WINDOW = 0x08000000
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
    data = json.dumps(body).encode()
    req = urllib.request.Request(base + path, data=data, headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, json.loads(r.read().decode("utf-8", "replace") or "{}")
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read().decode("utf-8", "replace") or "{}")
def health(base):
    try: return 200 <= http_get(base + "/healthz", 2)[0] < 300
    except Exception: return False
def write_keys(obj):
    tmp = KEYS + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f: json.dump(obj, f)
    os.replace(tmp, KEYS)

def turn(label):
    st, body = post(BASE, "/session", {"agent": "eureka",
        "model": {"provider": "Cherry-deepseek", "model_id": "deepseek-flash"},
        "metadata": {"workspace_root": REPO}})
    payload = body.get("data") if isinstance(body, dict) else None
    payload = payload if isinstance(payload, dict) else body
    sid = (payload or {}).get("id") or (payload or {}).get("session_id")
    if not sid: return {"label": label, "create_status": st, "error": body}
    st2, _ = post(BASE, f"/session/{sid}/prompt", {"text": "只回复：好", "agent": "eureka"})
    def term():
        try:
            c = sqlite3.connect(TRUTH_DB); c.row_factory = sqlite3.Row
            r = c.execute("SELECT data FROM event WHERE aggregate_id=? AND type='session.terminal' ORDER BY seq DESC LIMIT 1", (sid,)).fetchone()
            a = c.execute("SELECT data FROM event WHERE aggregate_id=? AND type='message.assistant' ORDER BY seq DESC LIMIT 1", (sid,)).fetchone()
            c.close()
            if r:
                d = json.loads(r["data"]); ad = json.loads(a["data"]) if a else None
                return {"cause": d.get("cause"), "reason": d.get("error_code"),
                        "assistant": ({"http_status": ad.get("http_status"), "text_present": bool(ad.get("text"))} if ad else None)}
        except sqlite3.OperationalError:
            return None
        return None
    t = until(60.0, term)
    return {"label": label, "session": sid, "prompt_status": st2, "terminal": t}


def main():
    res = {"verdict": "BLOCKED", "evidence": {}}
    eproc = psutil.Process(27088)  # dev-268 electron (has real key)
    eproc_env = eproc.environ()
    real_key = eproc_env.get("DEEPSEEK_API_KEY")
    res["evidence"]["real_key_present_in_electron"] = bool(real_key)
    if not real_key:
        res["detail"] = "no real deepseek key from electron"; write(res); return 1

    env = dict(eproc_env)
    env.update({
        "EUREKA_KERNEL_BACKEND": "prokaryon", "EUREKA_KERNEL_PORT": str(PORT),
        "EUREKA_KERNEL_BASE_URL": BASE, "EUREKA_KERNEL_DEFAULT_MODEL": "deepseek:deepseek-flash",
        "EUREKA_TRUTH_DB": TRUTH_DB, "EUREKA_MODEL_REF": "Cherry-deepseek/deepseek-flash",
        "EUREKA_PROVIDER_CONTRACT": CONTRACT, "EUREKA_PROJECT_ROOT": REPO,
        "EUREKA_INSTANCE_TAG": TAG, "EUREKA_PROVIDER_KEYS_PATH": KEYS,
        "EUREKA_LOCAL_API_KEY": "dummy", "PYTHONPATH": MODULES, "PYTHONUTF8": "1", "NO_PROXY": "*",
    })
    for k in ("DEEPSEEK_API_KEY", "EUREKA_LOCAL_PORT", "EUREKA_LOCAL_BASE_URL", "EUREKA_KERNEL_PORT_SOURCE"):
        env.pop(k, None)
    res["evidence"]["kernel_env_has_deepseek"] = "DEEPSEEK_API_KEY" in env

    # 先用真实 key 写覆盖文件
    write_keys({"DEEPSEEK_API_KEY": real_key})
    cmd = [sys.executable, os.path.join(MODULES, "模块i_EurekaProkaryon", "session", "server.py"),
           "--host", "127.0.0.1", "--port", str(PORT), "--db", TRUTH_DB]
    out = open(os.path.join(RUN, "server_out.log"), "w", encoding="utf-8")
    err = open(os.path.join(RUN, "server_err.log"), "w", encoding="utf-8")
    proc = subprocess.Popen(cmd, cwd=REPO, env=env, stdout=out, stderr=err, creationflags=NO_WINDOW)
    res["evidence"]["server_pid"] = proc.pid
    ok = until(50.0, lambda: health(BASE))
    res["evidence"]["kernel_healthy"] = bool(ok)
    if not ok:
        res["verdict"] = "BLOCKED"; res["detail"] = "server /healthz not ready"; cleanup(proc); write(res); return 1

    # 确认核 env 不含 DEEPSEEK（key 只来自文件）
    kpid = find_server(PORT)
    kenv = psutil.Process(kpid).environ() if kpid else {}
    res["evidence"]["kernel_pid"] = kpid
    res["evidence"]["kernel_env_has_deepseek"] = "DEEPSEEK_API_KEY" in kenv

    s1 = turn("S1_file_real_key"); res["evidence"]["s1"] = s1
    write_keys({"DEEPSEEK_API_KEY": "sk-bogus-invalid-000"})
    s2 = turn("S2_file_bogus_key"); res["evidence"]["s2"] = s2
    write_keys({"DEEPSEEK_API_KEY": real_key})
    s3 = turn("S3_file_restored_key"); res["evidence"]["s3"] = s3

    def pass_(t):
        x = t.get("terminal") or {}
        a = x.get("assistant") or {}
        return x.get("cause") == "run_completed" and a.get("http_status") == 200
    def fail_(t):
        return not pass_(t)  # 非 run_completed/200 = 被拒绝

    if pass_(s1) and fail_(s2) and pass_(s3):
        res["verdict"] = "PASS"
        res["note"] = "env 无 DEEPSEEK，key 仅来自覆盖文件；S1 通、改 bogus 即失败、恢复即通 = 每次请求重读。"
    else:
        res["verdict"] = "FAIL"
        res["note"] = f"S1={pass_(s1)} S2_fail={fail_(s2)} S3={pass_(s3)}"
    cleanup(proc)
    write(res)
    return 0 if res["verdict"] == "PASS" else 1


def find_server(port):
    for p in psutil.process_iter(["pid", "cmdline"]):
        try:
            cl = " ".join(p.info["cmdline"] or [])
        except Exception:
            continue
        if "session/server.py" in cl.replace("\\", "/") and f"--port {port}" in cl:
            return p.info["pid"]
    return None


def cleanup(proc):
    try:
        kids = psutil.Process(proc.pid).children(recursive=True)
        for k in kids:
            try: k.kill()
            except Exception: pass
        proc.kill(); proc.wait(timeout=5)
    except Exception:
        pass


def write(res):
    res["elapsed_s"] = round(elapsed(), 2)
    json.dump(res, open(os.path.join(RUN, "hot_key_result.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(json.dumps(res, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    sys.exit(main())
