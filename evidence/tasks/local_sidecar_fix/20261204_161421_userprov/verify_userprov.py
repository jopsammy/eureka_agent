# -*- coding: utf-8 -*-
"""缺陷 B 独立 E2E：用户自配本地回环 provider 经核契约在 prokaryon 核可解析并真实推理。

隔离临时核 + 临时 truth DB + 临时契约；不碰在线栈（共享核 23336 / 桥 8770 / electron / 真实 llama 进程）。
代码级 deadline 120s；finally 精确清理本进程树。
"""
from __future__ import annotations

import json
import os
import socket
import sqlite3
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = r"D:\eureka_agent"
MODULE = os.path.join(REPO, "modules", "模块i_EurekaProkaryon")
SERVER = os.path.join(MODULE, "session", "server.py")
REAL_CONTRACT = os.path.join(MODULE, "contracts", "provider_contract.json")
DEADLINE_S = 120.0
START = time.monotonic()
NO_WINDOW = 0x08000000 if os.name == "nt" else 0


def elapsed() -> float:
    return time.monotonic() - START


def until(deadline_s: float, fn, interval=0.2):
    while elapsed() < deadline_s:
        v = fn()
        if v:
            return v
        time.sleep(interval)
    return None


def free_port() -> int:
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


def post(base: str, path: str, body: dict, timeout=10):
    data = json.dumps(body).encode()
    req = urllib.request.Request(base + path, data=data,
                                 headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, json.loads(r.read().decode("utf-8", "replace") or "{}")
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read().decode("utf-8", "replace") or "{}")


def health(base: str) -> bool:
    try:
        with urllib.request.urlopen(base + "/healthz", timeout=2) as r:
            return 200 <= r.status < 300
    except Exception:
        return False


def create_session(base: str, model_provider: str, model_id: str) -> str:
    st, body = post(base, "/session", {
        "agent": "local-chat",
        "model": {"provider": model_provider, "model_id": model_id},
        "metadata": {"workspace_root": REPO},
    })
    payload = body.get("data") if isinstance(body, dict) else None
    payload = payload if isinstance(payload, dict) else body
    sid = (payload or {}).get("id") or (payload or {}).get("session_id")
    if st not in (200, 201) or not sid:
        raise RuntimeError(f"create_session status={st} body={body}")
    return sid


def read_terminal(db: str, sid: str):
    try:
        c = sqlite3.connect(db)
    except Exception:
        return {}
    c.row_factory = sqlite3.Row
    try:
        try:
            row = c.execute("SELECT reason FROM rm_terminal WHERE session_id=?", (sid,)).fetchone()
            sess = c.execute("SELECT state, terminal_reason FROM rm_session WHERE session_id=?", (sid,)).fetchone()
            msgs = [dict(r) for r in c.execute(
                "SELECT role, content FROM rm_message WHERE session_id=? ORDER BY seq", (sid,)).fetchall()]
        except sqlite3.OperationalError:
            return {}  # 表尚未建（核初始化中）
        return {
            "terminal_reason": row["reason"] if row else None,
            "state": sess["state"] if sess else None,
            "session_terminal_reason": sess["terminal_reason"] if sess else None,
            "messages": msgs,
        }
    finally:
        c.close()


def run_arm(contract_path: str, model_provider: str, model_id: str, db_path: str, label: str) -> dict:
    kport = free_port()
    base = f"http://127.0.0.1:{kport}"
    env = dict(os.environ)
    env.update({
        "EUREKA_KERNEL_BACKEND": "prokaryon",
        "EUREKA_TRUTH_DB": db_path,
        "EUREKA_PROVIDER_CONTRACT": contract_path,
        "EUREKA_MODEL_REF": "Cherry-deepseek/deepseek-v4-flash",
        "EUREKA_LOCAL_API_KEY": "dummy",
        "F701_MODEL_STREAM": "1",
        "EUREKA_KERNEL_DEFAULT_MODEL": "deepseek:deepseek-flash",
        "PYTHONPATH": os.path.join(REPO, "modules"),
        "PYTHONUTF8": "1",
        "NO_PROXY": "*",
        "EUREKA_ISOLATION": "full",
    })
    env.pop("EUREKA_INSTANCE_TAG", None)
    env.pop("EUREKA_LOCAL_PORT", None)
    env.pop("EUREKA_LOCAL_BASE_URL", None)
    env.pop("EUREKA_LOCAL_MODEL_SIDECAR", None)
    proc = subprocess.Popen([sys.executable, SERVER, "--host", "127.0.0.1", "--port", str(kport), "--db", db_path],
                            cwd=MODULE, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                            creationflags=NO_WINDOW)
    out = {"label": label, "kernel_port": kport, "kernel_pid": proc.pid}
    try:
        if not until(45.0, lambda: health(base)):
            out["verdict"] = "BLOCKED"
            out["detail"] = "isolated kernel not healthy within 45s"
            return out
        sid = create_session(base, model_provider, model_id)
        out["session"] = sid
        st, body = post(base, f"/session/{sid}/prompt", {"text": "1+1等于几", "agent": "local-chat"})
        out["prompt_status"] = st
        got = until(60.0, lambda: (lambda t: t if t.get("state") == "terminal" else None)(read_terminal(db_path, sid)))
        out["truth"] = got
        out["verdict"] = "PASS" if (
            got and got.get("session_terminal_reason") in ("completed", "run_completed")) else "FAIL"
        return out
    finally:
        try:
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(proc.pid)],
                           capture_output=True, text=True, creationflags=NO_WINDOW)
        except Exception:
            pass


def main() -> int:
    result = {"verdict": "BLOCKED", "arms": {}, "evidence": {}}
    sidecar_path = os.path.join(tempfile.gettempdir(), "eureka-local-model-dev-default.json")
    try:
        sidecar = json.load(open(sidecar_path, encoding="utf-8"))
    except Exception as exc:
        result["detail"] = f"local sidecar absent/unreadable: {exc} ({sidecar_path})"
        write(result)
        return 1
    if sidecar.get("running") is not True or not isinstance(sidecar.get("port"), int):
        result["detail"] = f"local sidecar not running: {sidecar}"
        write(result)
        return 1
    port = sidecar["port"]
    model_id = sidecar.get("model") or "qwen2.5-0.5b-instruct-q3_k_m"
    result["evidence"]["sidecar"] = {"port": port, "model": model_id, "path": sidecar_path}

    real = json.load(open(REAL_CONTRACT, encoding="utf-8"))
    # 主臂契约：原契约 + 模拟用户自配本地 provider
    with_prov = json.loads(json.dumps(real))
    with_prov["providers"]["Cherry-localtest"] = {
        "base_url": f"http://127.0.0.1:{port}/v1",
        "api_key_env": "EUREKA_LOCAL_API_KEY",
        "models": {model_id: model_id},
    }
    with_contract = os.path.join(HERE, "contract_with_localtest.json")
    without_contract = os.path.join(HERE, "contract_without_localtest.json")
    json.dump(with_prov, open(with_contract, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    json.dump(real, open(without_contract, "w", encoding="utf-8"), ensure_ascii=False, indent=2)

    # GREEN 主臂：契约含 Cherry-localtest → 真 llama 推理出话
    result["arms"]["green_contract_has_localtest"] = run_arm(
        with_contract, "Cherry-localtest", model_id,
        os.path.join(HERE, "truth_green.db"), "green")
    # RED 对照：契约不含 Cherry-localtest → provider_contract_provider_missing
    result["arms"]["red_contract_missing"] = run_arm(
        without_contract, "Cherry-localtest", model_id,
        os.path.join(HERE, "truth_red.db"), "red")

    gv = result["arms"]["green_contract_has_localtest"].get("verdict")
    rv = result["arms"]["red_contract_missing"]
    red_cause = None
    for _ in range(50):
        try:
            c = sqlite3.connect(os.path.join(HERE, "truth_red.db"))
            # 从 event 表读 session.terminal cause（red 臂无 assistant）
            row = c.execute("SELECT data FROM event WHERE type='session.terminal' ORDER BY seq DESC LIMIT 1").fetchone()
            c.close()
            if row:
                d = json.loads(row[0])
                red_cause = d.get("cause") or d.get("error_code")
                if red_cause:
                    break
        except Exception:
            pass
        time.sleep(0.2)
    result["evidence"]["red_cause"] = red_cause
    red_ok = red_cause == "provider_contract_provider_missing"
    result["verdict"] = "PASS" if (gv == "PASS" and red_ok) else "FAIL"
    write(result)
    return 0 if result["verdict"] == "PASS" else 1


def write(result: dict) -> None:
    result["elapsed_s"] = round(elapsed(), 2)
    out = os.path.join(HERE, "result.json")
    json.dump(result, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    sys.exit(main())
