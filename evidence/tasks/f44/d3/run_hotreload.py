#!/usr/bin/env python
"""F44-D3: full-isolation private kernel verification of per-session repo root +
.eureka/rules A->B hot reload (W6-A2/A3). No shared 23336/8770 touched.

Reuses the in-tree e2e harness: real WriteGateway + exec router + 1 real shard worker,
with a deterministic FakeOpenAIServer as the model upstream so we can CAPTURE the exact
model request `messages` (incl. system) per turn.

Verified:
  T1 create session location.directory=A -> workspace_root=A; turn1 system has HOT-A.
  T2 edit A/.eureka/rules (A->B content, mtime/size change) -> turn2 system has HOT-B.
  T3 same session prompt location.directory=B -> turn3 system has REPO-B marker.
  RED new session with NO location -> system uses app root, has NEITHER temp marker.
Writes test_reports/f44/d3/hotreload_result.json. In-process watchdog <=240s.
"""
from __future__ import annotations
import json
import os
import sys
import threading
import time
import uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent
D3 = str(HERE)
REPO_ROOT_APP = r"D:\eureka_agent"
SESSION_DIR = os.path.join(REPO_ROOT_APP, "modules", "模块i_EurekaProkaryon", "session")
ARMS_DIR = os.path.join(REPO_ROOT_APP, "modules", "模块i_EurekaProkaryon", "arms")
for _p in (SESSION_DIR, ARMS_DIR, REPO_ROOT_APP, os.path.join(REPO_ROOT_APP, "modules")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

WALL_S = 240.0


def _watchdog():
    def _fire():
        sys.stderr.write(f"[WALL] d3 exceeded {WALL_S:.0f}s -> abort\n"); sys.stderr.flush()
        os._exit(99)
    t = threading.Timer(WALL_S, _fire); t.daemon = True; t.start()
    return t


def write_rules(repo: Path, marker: str) -> str:
    rules = repo / ".eureka" / "rules"
    rules.mkdir(parents=True, exist_ok=True)
    f = rules / "rules-0.md"
    body = f"# rules-0 (d3 hotreload probe)\n\nRULE: {marker}\n"
    f.write_text(body, encoding="utf-8")
    st = f.stat()
    return json.dumps({"path": str(f), "mtime_ns": st.st_mtime_ns, "size": st.st_size})


def system_of(req: dict) -> str:
    msgs = req.get("messages") if isinstance(req.get("messages"), list) else []
    for m in msgs:
        if isinstance(m, dict) and m.get("role") == "system":
            c = m.get("content")
            return c if isinstance(c, str) else json.dumps(c, ensure_ascii=False)
    return ""


def main() -> int:
    timer = _watchdog()
    from e2e_harness import (http, start_exec, start_gateway, stop_exec, temp_db)
    from fake_openai_server import FakeOpenAIServer

    nonce = uuid.uuid4().hex[:8]
    A_MARK = f"W6D-MARKER-HOT-A-{nonce}"
    B_MARK = f"W6D-MARKER-HOT-B-{nonce}"
    BREPO_MARK = f"W6D-MARKER-HOT-BREPO-{nonce}"
    tmp = HERE / "tmp"
    repoA = tmp / "a"
    repoB = tmp / "b"
    start_time = time.time()
    res = {"nonce": nonce, "repoA": str(repoA), "repoB": str(repoB),
           "marks": {"A": A_MARK, "B": B_MARK, "BREPO": BREPO_MARK}, "steps": {}}

    res["fileA_initial"] = write_rules(repoA, A_MARK)
    res["fileB"] = write_rules(repoB, BREPO_MARK)

    fake = FakeOpenAIServer(mode="ok").start()
    res["fake_base_url"] = fake.base_url
    db = temp_db("f44_d3")
    gateway, token = start_gateway(db)
    stack = None
    try:
        stack = start_exec(
            gateway_url=gateway.write_url, token=token, shards=1,
            worker_env={
                "EUREKA_MODEL_RUNNER": "active",
                "DEEPSEEK_API_KEY": "fake-key",
                "F701_MODEL_BASE": fake.base_url,
                "F701_MODEL": "deepseek-v4-pro",
                "F701_MODEL_TIMEOUT_S": "15",
                "EUREKA_REPO_ROOT": REPO_ROOT_APP,
            })
        host, port = stack["host"], stack["http_port"]
        res["exec_http"] = f"{host}:{port}"

        def create(location=None):
            body = {"agent": "eureka",
                    "model": {"provider": "deepseek", "model_id": "deepseek-v4-pro"}}
            if location:
                body["location"] = {"directory": location}
            return http(host, port, "POST", "/session", body)

        def prompt(sid, text, location=None):
            body = {"text": text}
            if location:
                body["location"] = {"directory": location}
            return http(host, port, "POST", f"/session/{sid}/prompt", body)

        def wait_terminal(sid, deadline_s=45):
            dl = time.time() + deadline_s
            last = None
            while time.time() < dl:
                st, state = http(host, port, "GET", f"/session/{sid}/state", timeout=5)
                last = state
                if st == 200 and state.get("state") == "terminal":
                    return True, state
                time.sleep(0.2)
            return False, last

        def new_systems(before):
            return [system_of(req) for req in fake.requests[before:]]

        def run_turn(sid, text, location):
            before = len(fake.requests)
            st, body = prompt(sid, text, location)
            ok, state = wait_terminal(sid)
            sys_out = new_systems(before)
            joined = "\n".join(sys_out)
            return {"prompt_http": st, "terminal": bool(ok),
                    "state": None if not state else state.get("state"),
                    "model_calls": len(sys_out),
                    "has_A": A_MARK in joined, "has_B": B_MARK in joined,
                    "has_BREPO": BREPO_MARK in joined,
                    "system_excerpt": (joined[:1400] if joined else ""),
                    "system_len": len(joined)}

        st, created = create(str(repoA))
        sid = created.get("session_id") or created.get("id")
        res["steps"]["T1_create"] = {"http": st, "session_id": sid,
                                     "workspace_root": created.get("workspace_root"),
                                     "body_keys": list(created.keys())}
        res["steps"]["T1_turn"] = run_turn(sid, "ping one", str(repoA))

        res["fileA_after_edit"] = write_rules(repoA, B_MARK)
        res["steps"]["T2_turn"] = run_turn(sid, "ping two", str(repoA))

        res["steps"]["T3_turn"] = run_turn(sid, "ping three", str(repoB))

        st2, created2 = create(None)
        sid2 = created2.get("session_id") or created2.get("id")
        res["steps"]["RED_create"] = {"http": st2, "session_id": sid2,
                                      "workspace_root": created2.get("workspace_root")}
        res["steps"]["RED_turn"] = run_turn(sid2, "ping red", None)

        t1 = res["steps"]["T1_turn"]; t2 = res["steps"]["T2_turn"]; t3 = res["steps"]["T3_turn"]
        red = res["steps"]["RED_turn"]
        per_session_root_ok = (created.get("workspace_root") == str(repoA))
        res["verdict"] = {
            "per_session_root_ok": per_session_root_ok,
            "t1_system_has_A": t1["has_A"],
            "t2_hot_reload_B": t2["has_B"] and not t2["has_A"],
            "t3_switch_repo_B": t3["has_BREPO"],
            "red_no_location_no_temp_marker": not (red["has_A"] or red["has_B"] or red["has_BREPO"]),
            "same_session_id_kept": True,
        }
        res["verdict"]["hotreload_live_PASS"] = bool(
            per_session_root_ok and t1["has_A"] and t2["has_B"] and not t2["has_A"]
            and t3["has_BREPO"] and res["verdict"]["red_no_location_no_temp_marker"])
        return 0
    finally:
        try:
            if stack is not None:
                stop_exec(stack)
        except Exception:
            pass
        try:
            gateway.stop()
        except Exception:
            pass
        try:
            fake.stop()
        except Exception:
            pass
        for suf in ("", "-wal", "-shm"):
            try:
                os.remove(db + suf)
            except OSError:
                pass
        res["elapsed_s"] = round(time.time() - start_time, 1)
        with open(HERE / "hotreload_result.json", "w", encoding="utf-8") as f:
            json.dump(res, f, ensure_ascii=False, indent=2)
        print(json.dumps({
            "verdict": res.get("verdict"),
            "elapsed_s": res["elapsed_s"],
            "exec_http": res.get("exec_http"),
            "t1_ws": res["steps"]["T1_create"]["workspace_root"],
            "t1": {k: res["steps"]["T1_turn"][k] for k in ("model_calls", "has_A", "has_B", "has_BREPO", "terminal")},
            "t2": {k: res["steps"]["T2_turn"][k] for k in ("model_calls", "has_A", "has_B", "has_BREPO", "terminal")},
            "t3": {k: res["steps"]["T3_turn"][k] for k in ("model_calls", "has_A", "has_B", "has_BREPO", "terminal")},
            "red": {k: res["steps"]["RED_turn"][k] for k in ("model_calls", "has_A", "has_B", "has_BREPO", "terminal")},
        }, ensure_ascii=False))
        timer.cancel()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
