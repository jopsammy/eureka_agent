"""Leaf B 独立端到端取证：本地 sidecar 修复（RED/GREEN 双 arm）。

不改产品代码；起两个隔离 prokaryon 核（顺序、各自临时 truth DB 与端口），
在真实 HTTP 核路径上验证 provider_contract_base_missing 缺陷与修复。

硬约束：整轮代码级时间墙（watchdog），精确 PID 树清理，禁按名/按端口模糊杀，
绝不触碰共享核 23336 / 桥 8770 / electron / 真实 llama（只发只读/推理 HTTP）。
"""

from __future__ import annotations

import json
import os
import socket
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time
import traceback
import urllib.error
import urllib.request

RUN_DIR = os.path.dirname(os.path.abspath(__file__))
REPO = r"D:\eureka_agent"
MODULES = os.path.join(REPO, "modules")
SERVER = os.path.join(MODULES, "模块i_EurekaProkaryon", "session", "server.py")
CONTRACT = os.path.join(MODULES, "模块i_EurekaProkaryon", "contracts", "provider_contract.json")
SIDECAR_DEV = os.path.join(tempfile.gettempdir(), "eureka-local-model-dev-default.json")
SIDECAR_DEFAULT = os.path.join(tempfile.gettempdir(), "eureka-local-model-default.json")

PY = sys.executable
NO_WINDOW = 0x08000000 if os.name == "nt" else 0
PROMPT_TEXT = "请回答：1+1等于几？"

HARD_WALL_S = 118.0
START_MONO = time.monotonic()
SOFT_WALL_S = 108.0
HEALTH_WAIT_S = 35.0
TERMINAL_WAIT_S = 40.0
STALL_S = 30.0

_ACTIVE_PROCS: set[int] = set()
_LOCK = threading.Lock()


# ------------------------------------------------------------------ basics
def now() -> float:
    return time.monotonic()


def remaining() -> float:
    return SOFT_WALL_S - (now() - START_MONO)


def read_json(path: str):
    try:
        with open(path, "r", encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:
        return None


def write_result(payload: dict) -> None:
    path = os.path.join(RUN_DIR, "result.json")
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=2)
    os.replace(tmp, path)


def log(msg: str) -> None:
    line = f"[verify {now() - START_MONO:6.2f}s] {msg}"
    try:
        print(line, flush=True)
    except Exception:
        pass


def free_port() -> int:
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])
    finally:
        s.close()


def kill_tree(pid: int) -> None:
    if not pid or pid <= 0:
        return
    try:
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(pid)],
                       capture_output=True, creationflags=NO_WINDOW, timeout=15)
    except Exception as exc:  # noqa: BLE001
        log(f"kill_tree({pid}) error: {type(exc).__name__}: {exc}")


def _watchdog() -> None:
    time.sleep(HARD_WALL_S)
    log("HARD WALL hit -> emergency clean + exit")
    with _LOCK:
        pids = list(_ACTIVE_PROCS)
    for pid in pids:
        kill_tree(pid)
    try:
        write_result({"verdict": "UNDECIDABLE", "reason": "hard_wall_timeout",
                      "run_dir": RUN_DIR, "started_mono": START_MONO})
    except Exception:
        pass
    os._exit(97)


# ------------------------------------------------------------------ http
def http_json(port: int, method: str, path: str, body=None, timeout: float = 8.0):
    data = None if body is None else json.dumps(body, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        f"http://127.0.0.1:{port}{path}", data=data, method=method,
        headers={"Content-Type": "application/json; charset=utf-8"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8") or "{}"
            return int(resp.status), json.loads(raw)
    except urllib.error.HTTPError as exc:
        raw = exc.read()
        try:
            payload = json.loads(raw.decode("utf-8") or "{}")
        except Exception:
            payload = {"_raw": raw.decode("utf-8", "replace")[:500]}
        return int(exc.code), payload
    except Exception as exc:  # noqa: BLE001
        return -1, {"_error": f"{type(exc).__name__}: {exc}"}


# ------------------------------------------------------------------ env
def base_kernel_env(extra: dict) -> tuple[dict, dict]:
    """模拟 guardian 消毒后的核 env：起点 os.environ，剔除实例/tag/本地口族，再叠基础键。"""
    env = {str(k): str(v) for k, v in os.environ.items()}
    removed = []
    for k in list(env):
        if k.startswith("EUREKA_LOCAL_") or k in ("EUREKA_INSTANCE_TAG", "EUREKA_SPECTRUM_OFFSET"):
            env.pop(k, None)
            removed.append(k)
    base = {
        "EUREKA_KERNEL_BACKEND": "prokaryon",
        "EUREKA_PROVIDER_CONTRACT": CONTRACT,
        "EUREKA_MODEL_REF": "Cherry-deepseek/deepseek-v4-flash",
        "EUREKA_MODEL_RUNNER": "active",
        "EUREKA_LOCAL_API_KEY": "dummy",
        "F701_MODEL_STREAM": "1",
        "EUREKA_KERNEL_DEFAULT_MODEL": "deepseek:deepseek-flash",
        "PYTHONPATH": MODULES,
        "PYTHONUTF8": "1",
        "NO_PROXY": "*",
        "EUREKA_ISOLATION": "full",
        # 仅隔离核分片数（与被测机制无关）：固定 1 片，降低资源与不确定性
        "AEP_MODE": "fixed",
        "AEP_MIN": "1",
        "AEP_MAX": "1",
    }
    env.update(base)
    env.update({str(k): str(v) for k, v in extra.items()})
    probe = {
        "has_instance_tag": "EUREKA_INSTANCE_TAG" in env,
        "has_local_port": "EUREKA_LOCAL_PORT" in env,
        "has_sidecar_key": "EUREKA_LOCAL_MODEL_SIDECAR" in env,
        "sidecar_key_value": env.get("EUREKA_LOCAL_MODEL_SIDECAR"),
        "stripped_from_parent": sorted(set(removed)),
    }
    return env, probe


# ------------------------------------------------------------------ kernel
def start_kernel(tag: str, extra: dict) -> dict:
    db = os.path.join(RUN_DIR, f"truth_{tag}.db")
    port = free_port()
    env, env_probe = base_kernel_env({"EUREKA_TRUTH_DB": db, **extra})
    log_path = os.path.join(RUN_DIR, f"kernel_{tag}.log")
    log_fh = open(log_path, "w", encoding="utf-8")
    handle = {"tag": tag, "db": db, "port": port, "env_probe": env_probe,
              "log_path": log_path, "proc": None, "ready": False,
              "startup_error": None}
    try:
        proc = subprocess.Popen(
            [PY, SERVER, "--host", "127.0.0.1", "--port", str(port), "--db", db],
            cwd=REPO, env=env, stdout=log_fh, stderr=subprocess.STDOUT,
            creationflags=NO_WINDOW)
    except Exception as exc:  # noqa: BLE001
        log_fh.close()
        handle["startup_error"] = f"spawn_failed: {type(exc).__name__}: {exc}"
        return handle
    handle["proc"] = proc
    handle["log_fh"] = log_fh
    with _LOCK:
        _ACTIVE_PROCS.add(proc.pid)
    deadline = min(now() + HEALTH_WAIT_S, now() + max(1.0, remaining()))
    while now() < deadline:
        if proc.poll() is not None:
            handle["startup_error"] = f"kernel_exited rc={proc.returncode}"
            break
        st, body = http_json(port, "GET", "/healthz", timeout=1.5)
        if 200 <= st < 300:
            handle["ready"] = True
            break
        time.sleep(0.3)
    if not handle["ready"] and handle["startup_error"] is None:
        handle["startup_error"] = "healthz_not_ready_within_budget"
    log(f"kernel[{tag}] pid={proc.pid} port={port} ready={handle['ready']} "
        f"err={handle['startup_error']}")
    return handle


def stop_kernel(handle: dict) -> None:
    proc = handle.get("proc")
    if proc is not None:
        kill_tree(proc.pid)
        try:
            proc.wait(timeout=10)
        except Exception:
            pass
        with _LOCK:
            _ACTIVE_PROCS.discard(proc.pid)
    fh = handle.get("log_fh")
    if fh is not None:
        try:
            fh.close()
        except Exception:
            pass
    handle["stopped"] = True


# ------------------------------------------------------------------ truth db
def read_events(db: str, sid: str) -> list:
    if not os.path.exists(db):
        return []
    conn = None
    try:
        conn = sqlite3.connect(db, timeout=8.0)
        rows = conn.execute(
            "SELECT seq, type, data FROM event WHERE aggregate_id=? ORDER BY seq",
            (sid,)).fetchall()
    except Exception as exc:  # noqa: BLE001
        return [{"_db_error": f"{type(exc).__name__}: {exc}"}]
    finally:
        if conn is not None:
            try:
                conn.close()
            except Exception:
                pass
    out = []
    for seq, typ, data in rows:
        try:
            parsed = json.loads(data)
        except Exception:
            parsed = {}
        out.append({"seq": int(seq), "type": str(typ), "data": parsed})
    return out


def summarize_events(events: list) -> dict:
    types = [e.get("type") for e in events if "type" in e]
    terminals = [e for e in events if e.get("type") == "session.terminal"]
    assistants = [e for e in events if e.get("type") == "message.assistant"]
    text = ""
    if assistants:
        text = str((assistants[-1].get("data") or {}).get("text") or "")
    if not text:
        for e in reversed(events):
            if e.get("type") in ("part.text.ended", "part.text"):
                cand = str((e.get("data") or {}).get("text") or "")
                if cand:
                    text = cand
                    break
    terminal = terminals[-1]["data"] if terminals else {}
    all_base_missing = any(
        (e.get("data") or {}).get("error_code") == "provider_contract_base_missing"
        for e in events) or text.find("provider_contract_base_missing") >= 0
    return {
        "event_types": types,
        "terminal_reason": terminal.get("reason"),
        "terminal_error_code": terminal.get("error_code"),
        "assistant_text": text,
        "assistant_text_len": len(text),
        "terminal_count": len(terminals),
        "contains_base_missing": bool(all_base_missing),
    }


# ------------------------------------------------------------------ arm
def run_arm(tag: str, extra: dict, model_id: str, expected: str) -> dict:
    res = {"arm": tag, "expected": expected, "verdict": "UNDECIDABLE",
           "session_id": None, "http": {}, "kernel": {}, "evidence": {}}
    handle = start_kernel(tag, extra)
    res["kernel"] = {
        "pid": handle.get("proc").pid if handle.get("proc") else None,
        "port": handle["port"],
        "db": handle["db"],
        "log_path": handle["log_path"],
        "env_probe": handle["env_probe"],
        "startup_error": handle["startup_error"],
        "ready": handle["ready"],
    }
    if not handle["ready"]:
        res["verdict"] = "BLOCKED"
        stop_kernel(handle)
        res["kernel"]["stopped"] = True
        return res
    port = handle["port"]
    sid = None
    try:
        st, body = http_json(port, "POST", "/session", {
            "agent": "local-chat",
            "model": {"provider": "Cherry-eureka-local", "model_id": model_id},
        })
        res["http"]["create"] = {"status": st, "body": body}
        if st != 201 or not isinstance(body, dict):
            res["verdict"] = "FAIL"
            return res
        sid = body.get("session_id")
        res["session_id"] = sid
        if not sid:
            res["verdict"] = "FAIL"
            return res
        st2, body2 = http_json(port, "POST", f"/session/{sid}/prompt",
                               {"text": PROMPT_TEXT, "agent": "local-chat"})
        res["http"]["prompt"] = {"status": st2, "body": body2}
        if st2 not in (200, 202):
            res["verdict"] = "FAIL"
            return res

        deadline = min(now() + TERMINAL_WAIT_S, now() + max(1.0, remaining()))
        last_state = None
        last_change = now()
        terminal = False
        state_obj = None
        while now() < deadline:
            st3, stobj = http_json(port, "GET", f"/session/{sid}/state", timeout=5.0)
            cur = stobj.get("state") if isinstance(stobj, dict) else None
            if st3 == 200 and cur != last_state:
                last_state = cur
                last_change = now()
            if st3 == 200 and cur == "terminal":
                terminal = True
                state_obj = stobj
                break
            if now() - last_change > STALL_S:
                res["evidence"]["stall"] = True
                break
            time.sleep(0.25)
        res["http"]["state"] = state_obj
        res["evidence"]["terminal_seen_via_http"] = terminal
        res["evidence"]["last_state"] = last_state
    finally:
        stop_kernel(handle)
    res["kernel"]["stopped"] = True

    events = read_events(handle["db"], sid) if sid else []
    summ = summarize_events(events)
    res["evidence"].update(summ)
    res["evidence"]["snippet_events"] = events[:40]

    if expected == "RED":
        if summ["terminal_reason"] and summ["terminal_error_code"] == "provider_contract_base_missing":
            res["verdict"] = "PASS"
        elif summ["terminal_reason"] in ("completed", "run_completed"):
            res["verdict"] = "UNDECIDABLE"
            res["evidence"]["note"] = "RED 意外成功完成，判据不成立"
        elif summ["terminal_reason"]:
            res["verdict"] = "FAIL"
        else:
            res["verdict"] = "UNDECIDABLE"
    else:  # GREEN
        if summ["contains_base_missing"]:
            res["verdict"] = "FAIL"
        elif summ["terminal_reason"] in ("completed", "run_completed") and summ["assistant_text_len"] > 0:
            res["verdict"] = "PASS"
        elif summ["terminal_reason"]:
            res["verdict"] = "FAIL"
        else:
            res["verdict"] = "UNDECIDABLE"
    return res


# ------------------------------------------------------------------ env chain
def repro_env_chain(sidecar_path: str) -> dict:
    out = {"ok": False}
    try:
        for p in (REPO, MODULES):
            if p not in sys.path:
                sys.path.insert(0, p)
        import start_dev  # noqa: E402
        import u0_kernel_standalone as u0ks  # noqa: E402
        import kernel_guardian as kg  # noqa: E402

        base_env = {"EUREKA_INSTANCE_TAG": "dev-default",
                    "PATH": os.environ.get("PATH", ""),
                    "SystemRoot": os.environ.get("SystemRoot", "")}
        built = start_dev.build_prokaryon_kernel_env(
            base_env, 4096, os.path.join(RUN_DIR, "truth_envchain.db"), None,
            CONTRACT, "Cherry-deepseek/deepseek-v4-flash")
        after_build = {k: built.get(k) for k in
                       ("EUREKA_LOCAL_MODEL_SIDECAR", "EUREKA_INSTANCE_TAG")}
        guard_env = u0ks.sanitize_guard_env(built)
        after_guard = {k: guard_env.get(k) for k in
                       ("EUREKA_LOCAL_MODEL_SIDECAR", "EUREKA_INSTANCE_TAG")}
        # guardian 实际 spawn 前：self.env(含 --env) -> sanitize_kernel_env -> strategy.prepare_env
        guardian_base = dict(guard_env)
        if built.get("EUREKA_LOCAL_MODEL_SIDECAR"):
            guardian_base["EUREKA_LOCAL_MODEL_SIDECAR"] = built["EUREKA_LOCAL_MODEL_SIDECAR"]
        sanitized = kg.sanitize_kernel_env(guardian_base, 4096, None)
        strategy = kg.ProkaryonBackendStrategy(
            canonical_port=4096, port_range_end=4106, paths=None,
            kernel_bin=sys.executable, config_path=None,
            truth_db=os.path.join(RUN_DIR, "truth_envchain.db"),
            provider_contract=CONTRACT,
            model_ref="Cherry-deepseek/deepseek-v4-flash", host="127.0.0.1")
        final = strategy.prepare_env(guardian_base, 4096)
        out = {
            "ok": True,
            "after_build_sidecar": after_build.get("EUREKA_LOCAL_MODEL_SIDECAR"),
            "after_build_has_tag": "EUREKA_INSTANCE_TAG" in built,
            "after_guard_sidecar": after_guard.get("EUREKA_LOCAL_MODEL_SIDECAR"),
            "after_guard_has_tag": "EUREKA_INSTANCE_TAG" in guard_env,
            "sanitized_has_sidecar": "EUREKA_LOCAL_MODEL_SIDECAR" in sanitized,
            "sanitized_has_tag": "EUREKA_INSTANCE_TAG" in sanitized,
            "final_has_sidecar": "EUREKA_LOCAL_MODEL_SIDECAR" in final,
            "final_has_tag": "EUREKA_INSTANCE_TAG" in final,
            "final_sidecar_value": final.get("EUREKA_LOCAL_MODEL_SIDECAR"),
            "expected_sidecar": sidecar_path,
            "matches_real_sidecar": final.get("EUREKA_LOCAL_MODEL_SIDECAR") == sidecar_path,
        }
        out["chain_ok"] = (out["final_has_sidecar"] and not out["final_has_tag"]
                           and out["matches_real_sidecar"])
    except Exception as exc:  # noqa: BLE001
        out = {"ok": False, "error": f"{type(exc).__name__}: {exc}",
               "trace": traceback.format_exc()[-1200:]}
    return out


# ------------------------------------------------------------------ main
def main() -> int:
    threading.Thread(target=_watchdog, daemon=True).start()

    result = {"leaf": "Leaf B (independent verification)", "run_dir": RUN_DIR,
              "started_at": time.strftime("%Y-%m-%d %H:%M:%S"),
              "contract": CONTRACT, "server": SERVER, "arms": {},
              "sidecar": {}, "env_chain": {}, "cleanup": {}, "verdict": "UNDECIDABLE"}

    sidecar = read_json(SIDECAR_DEV)
    result["sidecar"] = {
        "path_dev": SIDECAR_DEV,
        "present": sidecar is not None,
        "content": sidecar,
        "default_path": SIDECAR_DEFAULT,
        "default_path_exists": os.path.exists(SIDECAR_DEFAULT),
    }
    if not isinstance(sidecar, dict) or sidecar.get("running") is not True:
        result["verdict"] = "BLOCKED"
        result["blocked_reason"] = "resource: local sidecar absent or not running"
        write_result(result)
        log("BLOCKED: local sidecar absent/not running")
        return 0

    # model_id：优先 sidecar.model；sidecar 契约无该字段时回落该 provider 唯一映射
    model_id = sidecar.get("model")
    model_source = "sidecar.model"
    if not isinstance(model_id, str) or not model_id.strip():
        contract = read_json(CONTRACT) or {}
        models = ((contract.get("providers") or {}).get("Cherry-eureka-local") or {}).get("models") or {}
        model_id = next(iter(models), None)
        model_source = "contract_fallback(Cherry-eureka-local.models)"
    result["sidecar"]["model_id_used"] = model_id
    result["sidecar"]["model_source"] = model_source
    if not model_id:
        result["verdict"] = "BLOCKED"
        result["blocked_reason"] = "provider contract has no Cherry-eureka-local model"
        write_result(result)
        return 0
    result["sidecar"]["port"] = sidecar.get("port")
    result["sidecar"]["base_url"] = sidecar.get("base_url")

    llama_probe = http_json(int(sidecar.get("port") or 0), "GET", "/v1/models", timeout=6.0)
    result["sidecar"]["llama_models_probe"] = {
        "status": llama_probe[0],
        "reachable": llama_probe[0] == 200,
    }

    # RED：无 tag / 无 local port / 无 sidecar 覆盖键
    log("Arm RED ...")
    result["arms"]["RED"] = run_arm("RED", {}, model_id, "RED")

    # GREEN：唯一差异 = 注入真实 sidecar 绝对路径，仍无 tag / 无 local port
    log("Arm GREEN ...")
    result["arms"]["GREEN"] = run_arm(
        "GREEN", {"EUREKA_LOCAL_MODEL_SIDECAR": SIDECAR_DEV}, model_id, "GREEN")

    # 可选：env 链复算
    log("Env chain repro ...")
    result["env_chain"] = repro_env_chain(SIDECAR_DEV)

    red = result["arms"]["RED"]["verdict"]
    green = result["arms"]["GREEN"]["verdict"]
    if red == "PASS" and green == "PASS":
        result["verdict"] = "PASS"
    elif "FAIL" in (red, green):
        result["verdict"] = "FAIL"
    elif red == "PASS" or green == "PASS":
        result["verdict"] = "UNDECIDABLE"
    else:
        result["verdict"] = "BLOCKED"

    # 清理核对
    result["cleanup"] = {
        "RED_pid": result["arms"]["RED"]["kernel"].get("pid"),
        "GREEN_pid": result["arms"]["GREEN"]["kernel"].get("pid"),
        "RED_port": result["arms"]["RED"]["kernel"].get("port"),
        "GREEN_port": result["arms"]["GREEN"]["kernel"].get("port"),
    }
    result["finished_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
    result["elapsed_s"] = round(now() - START_MONO, 2)
    write_result(result)
    log(f"DONE verdict={result['verdict']} RED={red} GREEN={green}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except SystemExit:
        raise
    except Exception as exc:  # noqa: BLE001
        with _LOCK:
            pids = list(_ACTIVE_PROCS)
        for pid in pids:
            kill_tree(pid)
        payload = {"verdict": "UNDECIDABLE", "reason": f"unhandled: {type(exc).__name__}: {exc}",
                   "trace": traceback.format_exc()[-1500:], "run_dir": RUN_DIR}
        try:
            write_result(payload)
        except Exception:
            pass
        raise
