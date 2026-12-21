"""A0 执行面 smoke（独立可执行；整轮 ≤120s，代码级墙 + finally 精确清理自身 PID）。

链路：gateway（真相面）→ exec router → 2 个 shard_worker 子进程 → 建会话 / prompt /
interrupt（停止发事实 + terminal 恰好一次）/ 隔离（另一分片仍可 prompt）。

输出**一行 JSON**：
    {"ok":true,"steps":[{"name","ok","detail"}],"evidence":{"event_count","terminal_count",
     "m1_quiescent_ms","shard_pids","seq_gaps"}}

退出码：0 = ok；1 = 失败；99 = 时间墙触发（已清理）。

运行：
    python -m modules.模块i_EurekaProkaryon.session.smoke_e2e
    python "modules/模块i_EurekaProkaryon/session/smoke_e2e.py"
"""

from __future__ import annotations

import json
import os
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
import uuid

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODULE_DIR = os.path.dirname(_HERE)
_AEP_DIR = os.path.join(_MODULE_DIR, "aep")
_REPO_ROOT = os.path.dirname(os.path.dirname(_MODULE_DIR))
for _path in (_HERE, _AEP_DIR, _REPO_ROOT):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from config import ExecConfig  # noqa: E402
from http_api import ExecutionApp, make_server  # noqa: E402
from router import RouterService  # noqa: E402

from controller import AepController  # noqa: E402
from pool import Pool, PoolConfig  # noqa: E402

WHOLE_WALL_S = 120.0
STEP_WALL_S = 30.0
STALL_S = 30.0

_STEPS: list[dict] = []
_EVIDENCE: dict = {}
_CLEANUP = {"done": False}


def _wall_exit(code: int) -> None:
    _cleanup()
    sys.stdout.write(json.dumps({"ok": False, "steps": _STEPS,
                                 "evidence": _EVIDENCE}, ensure_ascii=False) + "\n")
    sys.stdout.flush()
    os._exit(code)


def _arm_wall(seconds: float, label: str, code: int) -> threading.Timer:
    def _fire() -> None:
        _STEPS.append({"name": label, "ok": False, "detail": f"time wall {seconds:.0f}s"})
        _wall_exit(code)

    timer = threading.Timer(seconds, _fire)
    timer.daemon = True
    timer.start()
    return timer


def _step(name: str, ok: bool, detail: str) -> None:
    _STEPS.append({"name": name, "ok": bool(ok), "detail": detail})


def _request(host: str, port: int, method: str, path: str, body=None, timeout: float = 8.0):
    data = None if body is None else json.dumps(body).encode("utf-8")
    request = urllib.request.Request(
        f"http://{host}:{port}{path}", data=data, method=method,
        headers={"Content-Type": "application/json; charset=utf-8"},
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return int(response.status), json.loads(response.read().decode("utf-8") or "{}")
    except urllib.error.HTTPError as exc:
        raw = exc.read()
        try:
            payload = json.loads(raw.decode("utf-8") or "{}")
        except Exception:  # noqa: BLE001
            payload = {}
        return int(exc.code), payload


def _wait(predicate, timeout: float = STEP_WALL_S, interval: float = 0.05):
    deadline = time.monotonic() + min(timeout, STALL_S)
    while time.monotonic() < deadline:
        value = predicate()
        if value:
            return value
        time.sleep(interval)
    return predicate()


def _cleanup() -> None:
    if _CLEANUP["done"]:
        return
    _CLEANUP["done"] = True
    app = _CLEANUP.get("app")
    server = _CLEANUP.get("server")
    gateway = _CLEANUP.get("gateway")
    db_path = _CLEANUP.get("db_path")
    try:
        if app is not None:
            app.stop()
    except Exception:  # noqa: BLE001
        pass
    try:
        if server is not None:
            server.shutdown()
            server.server_close()
    except Exception:  # noqa: BLE001
        pass
    try:
        if gateway is not None:
            gateway.stop()
    except Exception:  # noqa: BLE001
        pass
    if db_path:
        for suffix in ("", "-wal", "-shm"):
            try:
                os.remove(db_path + suffix)
            except OSError:
                pass


def main() -> int:
    wall = _arm_wall(WHOLE_WALL_S, "whole-smoke", 99)
    cfg = ExecConfig.from_env(env={
        "EUREKA_INSTANCE_ID": f"smoke-{os.getpid()}",
        "EUREKA_TURN_STEPS": "20",
        "EUREKA_TURN_STEP_MS": "20",
        "EUREKA_AEP_CONTROL": "1",
        "EUREKA_SSE_HEARTBEAT_MS": "200",
    })
    cfg.port = 0
    host, port_num = "127.0.0.1", 0
    token = f"tok-{uuid.uuid4().hex}"
    db_path = os.path.join(tempfile.gettempdir(), f"eureka_smoke_{os.getpid()}_{uuid.uuid4().hex[:6]}.db")
    gateway = None
    try:
        from modules.模块i_EurekaProkaryon.event import WriteGateway

        gateway = WriteGateway(db_path, token=token)
        gateway.start()
        _CLEANUP["gateway"] = gateway
        _CLEANUP["db_path"] = db_path
        _step("gateway_start", True, gateway.write_url)

        pool = Pool(PoolConfig(mode="fixed", min_shards=2, max_shards=2),
                    manage_processes=True, gateway_url=gateway.write_url,
                    write_token=token, spawn_timeout_s=25.0)
        _CLEANUP["pool"] = pool
        from event_port import load_event_port

        event_port = load_event_port(env={"EUREKA_GATEWAY_WRITE_URL": gateway.write_url,
                                          "EUREKA_PROKARYON_WRITE_TOKEN": token})
        controller = AepController(event_port, executor_id="exec", pool=pool,
                                   lease_ttl_ms=cfg.lease_ttl_ms)
        router = RouterService(pool=pool, port=event_port, config=cfg, controller=controller)
        app = ExecutionApp(service=router, controller=controller, pool=pool, config=cfg)
        server = make_server(app, host, port_num)
        cfg.port = int(server.server_address[1])
        _CLEANUP["app"] = app
        _CLEANUP["server"] = server
        thread = threading.Thread(target=server.serve_forever,
                                  kwargs={"poll_interval": 0.02}, daemon=True)
        thread.start()
        _step("exec_and_shards_start", True,
              json.dumps({"exec_port": cfg.port, "shards": [s.pid for s in pool.shards]}))

        # 选两个落在不同分片上的 session
        chosen: dict[str, str] = {}
        for _ in range(20):
            status, created = _request(host, cfg.port, "POST", "/session",
                                       {"agent": "eureka",
                                        "model": {"provider": "p", "model_id": "m"}})
            if status != 201:
                _step("create_session", False, json.dumps(created))
                return _finish(False)
            sid = created["session_id"]
            shard = pool.shard_of(sid)
            if shard and shard not in chosen:
                chosen[shard] = sid
            if len(chosen) >= 2:
                break
        if len(chosen) < 2:
            _step("create_session", False, "未能在 2 个分片上各放置一个 session")
            return _finish(False)
        sid_a = chosen["shard-1"]
        sid_b = chosen["shard-2"]
        _step("create_session", True, json.dumps({"session_a": sid_a, "session_b": sid_b}))

        status, admitted = _request(host, cfg.port, "POST", f"/session/{sid_a}/prompt",
                                    {"text": "smoke"})
        if status != 202:
            _step("prompt", False, json.dumps(admitted))
            return _finish(False)
        _step("prompt", True, f"admitted_seq={admitted.get('admitted_seq')}")

        if not _wait(lambda: len(event_port.fetch_events(session_id=sid_a, after_seq=-1,
                                                         limit=100)) >= 2):
            _step("events_appended", False, "no durable events")
            return _finish(False)
        _step("events_appended", True, ">=2 durable events")

        status, receipt = _request(host, cfg.port, "POST", f"/session/{sid_a}/interrupt",
                                   {"reason": "user"})
        if status != 202:
            _step("interrupt", False, json.dumps(receipt))
            return _finish(False)
        t0 = int(receipt["accepted_at_ms"])
        _step("interrupt", True, f"accepted_at_ms={t0}")

        terminal_state = _wait(lambda: (
            (lambda payload: payload if payload and payload.get("state") == "terminal" else None)(
                (lambda result: result[1] if result[0] == 200 else None)(
                    _request(host, cfg.port, "GET", f"/session/{sid_a}/state")))
        ))
        if not terminal_state:
            _step("terminal_state", False, "state 未转 terminal")
            return _finish(False)
        quiescent_ms = int(time.time() * 1000)

        events = event_port.fetch_events(session_id=sid_a, after_seq=-1, limit=5000)
        terminals = [row for row in events if row["type"] == "session.terminal"]
        leaked = [row for row in events
                  if row["type"] != "session.terminal" and int(row["appended_at_ms"]) > t0]
        seqs = [int(row["seq"]) for row in events]
        gaps = [b for a, b in zip(seqs, seqs[1:]) if b != a + 1]
        _step("terminal_exactly_once", len(terminals) == 1, f"terminal_count={len(terminals)}")
        _step("no_post_interrupt_facts", len(leaked) == 0, f"leaked={len(leaked)}")
        _step("seq_contiguous", not gaps, f"seqs={seqs}")

        status, prompted_b = _request(host, cfg.port, "POST", f"/session/{sid_b}/prompt",
                                      {"text": "isolated"})
        _step("other_shard_unaffected", status == 202, f"status={status}")

        _EVIDENCE.update({
            "event_count": int(event_port.counters().get("events_appended_total", len(events))),
            "terminal_count": int(event_port.counters().get("terminal_total", len(terminals))),
            "m1_quiescent_ms": max(0, int(quiescent_ms - t0)),
            "shard_pids": [int(s.pid) for s in pool.shards],
            "seq_gaps": len(gaps),
        })
        ok = all(step["ok"] for step in _STEPS)
        return _finish(ok)
    except Exception as exc:  # noqa: BLE001
        _step("exception", False, f"{type(exc).__name__}: {exc}")
        return _finish(False)
    finally:
        wall.cancel()
        _cleanup()


def _finish(ok: bool) -> int:
    sys.stdout.write(json.dumps({"ok": bool(ok), "steps": _STEPS, "evidence": _EVIDENCE},
                                ensure_ascii=False, separators=(",", ":")) + "\n")
    sys.stdout.flush()
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
