"""F39 改前黑盒探针：假 streaming runner 10ms/片驱动 ExecutionService(delta_sink=True)。

不依赖 pytest，不 spawn dev/核/桥；仅进程内 FakeEventPort + 进程内 gateway。
运行前 sys.path 指向改前冻结快照（prefix_tree/session），其余包（aep/readmodel）取活动树。
输出落地账事件序列（每条 delta 的墙钟/长度/间隔），复现「第 8 条后停流 + 末条巨块」。
"""
import json
import os
import sys
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
SNAP = os.path.join(HERE, "prefix_tree", "session")
LIVE_MOD = os.path.abspath(os.path.join(HERE, "..", "..", "modules", "模块i_EurekaProkaryon"))
LIVE_AEP = os.path.join(LIVE_MOD, "aep")
# 快照 session 优先（execution.py = 改前冻结），sibling 包取活动树（fix 不改它们）
for p in (SNAP, LIVE_MOD, LIVE_AEP):
    if p not in sys.path:
        sys.path.insert(0, p)

from config import ExecConfig  # noqa: E402
from controller import AepController  # noqa: E402
from fake_event_port import FakeEventPort  # noqa: E402
from http_api import ExecutionApp, make_server  # noqa: E402
from ids import new_session_id  # noqa: E402
from model_runner import ModelResponse  # noqa: E402
from pool import Pool, PoolConfig  # noqa: E402
from execution import ExecutionService  # noqa: E402

# 记录实际执行的 execution 模块文件 + sha，供证据
import hashlib  # noqa: E402


def _sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(65536), b""):
            h.update(b)
    return h.hexdigest()


class StubStreamRunner:
    """确定性流式 stub：每 piece 间隔 interval_s 回调 on_delta（零网络）。"""

    stream = True

    def __init__(self, pieces, interval_s=0.01):
        self._pieces = list(pieces)
        self._interval = float(interval_s)

    def status(self):
        return {"mode": "active", "blocked_reason": None, "stream": True}

    def chat(self, messages, *, tools=None, tool_choice=None, cancel=None, on_delta=None):
        started = time.monotonic()
        for piece in self._pieces:
            if self._interval:
                time.sleep(self._interval)
            if cancel is not None and cancel.is_set():
                from model_runner import ModelCancelled
                raise ModelCancelled(0, None)
            if on_delta is not None:
                on_delta(piece)
        text = "".join(self._pieces)
        return ModelResponse(text=text, tool_calls=[],
                             usage={"prompt_tokens": 1, "completion_tokens": len(text),
                                    "total_tokens": 1 + len(text)},
                             latency_ms=int((time.monotonic() - started) * 1000), http_status=200,
                             model="deepseek-flash", ttft_ms=0, stream=True,
                             chunks=len(self._pieces))


def _request(rt, method, path, body=None, timeout=8.0):
    import urllib.error
    import urllib.request
    data = None if body is None else json.dumps(body).encode("utf-8")
    req = urllib.request.Request(f"http://{rt['host']}:{rt['port']}{path}", data=data,
                                 method=method,
                                 headers={"Content-Type": "application/json; charset=utf-8"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return int(resp.status), json.loads(resp.read().decode("utf-8") or "{}")
    except urllib.error.HTTPError as exc:
        return int(exc.code), json.loads(exc.read().decode("utf-8") or "{}")


def _wait(pred, timeout, interval=0.01):
    dl = time.monotonic() + timeout
    while time.monotonic() < dl:
        v = pred()
        if v:
            return v
        time.sleep(interval)
    return pred()


def build_runtime(runner):
    event_port = FakeEventPort()
    pool = Pool(PoolConfig(mode="fixed", min_shards=1, max_shards=1), manage_processes=False)
    controller = AepController(event_port, executor_id="exec", pool=pool)
    config = ExecConfig.from_env(env={
        "EUREKA_TURN_STEPS": "1", "EUREKA_TURN_STEP_MS": "5",
        "EUREKA_SSE_HEARTBEAT_MS": "120", "EUREKA_SSE_MAX_BACKLOG": "64",
        "EUREKA_INSTANCE_ID": "inst-f39-prefix", "EUREKA_AEP_CONTROL": "1",
    })
    service = ExecutionService(port=event_port, pool=pool, controller=controller,
                               config=config, runner=runner, delta_sink=True)
    app = ExecutionApp(service=service, controller=controller, pool=pool, config=config)
    server = make_server(app, "127.0.0.1", 0)
    config.port = int(server.server_address[1])
    th = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.02}, daemon=True)
    th.start()
    return {"host": "127.0.0.1", "port": config.port, "app": app, "service": service,
            "event_port": event_port, "config": config, "server": server, "thread": th}


def stop_runtime(rt):
    rt["app"].stop()
    rt["server"].shutdown()
    rt["server"].server_close()
    rt["thread"].join(timeout=5)


def run(pieces, interval_s, deadline_s=120):
    runner = StubStreamRunner(pieces, interval_s)
    rt = build_runtime(runner)
    t0 = time.monotonic()
    try:
        sid = new_session_id()
        st, _ = _request(rt, "POST", "/session",
                         {"agent": "eureka", "model": {"provider": "deepseek",
                                                       "model_id": "deepseek-v4-pro"},
                          "session_id": sid})
        assert st in (200, 201), st
        st, _ = _request(rt, "POST", f"/session/{sid}/prompt", {"text": "stream this"})
        assert st == 202, st
        done = _wait(lambda: _request(rt, "GET", f"/session/{sid}/state")[1].get("state")
                     == "terminal", timeout=min(deadline_s, 110))
        assert done, "turn did not reach terminal within deadline"
        rows = rt["event_port"].events_for(sid)
    finally:
        stop_runtime(rt)

    # 归集 text part delta
    parts = {}
    for r in rows:
        typ = r["type"]
        data = r["data"]
        if isinstance(data, str):
            try:
                data = json.loads(data)
            except Exception:
                continue
        pid = data.get("part_id")
        if not pid:
            continue
        p = parts.setdefault(pid, {"kind": ("reasoning" if "reasoning" in typ else "text"),
                                   "deltas": [], "ended": None})
        if typ.endswith(".delta"):
            p["deltas"].append({"index": data.get("index"), "len": len(data.get("text") or ""),
                                "ts": r["appended_at_ms"]})
        elif typ.endswith(".ended"):
            p["ended"] = data

    out_parts = []
    for pid, p in parts.items():
        ds = sorted(p["deltas"], key=lambda x: (x["index"] if x["index"] is not None else 0))
        if not ds:
            continue
        gaps = [ds[i + 1]["ts"] - ds[i]["ts"] for i in range(len(ds) - 1)]
        ended = p["ended"] or {}
        ended_len = len(ended.get("text") or "")
        sumd = sum(x["len"] for x in ds)
        out_parts.append({
            "part_id": pid, "kind": p["kind"], "n_delta": len(ds),
            "indexes": [x["index"] for x in ds], "lens": [x["len"] for x in ds],
            "gaps_ms": gaps, "max_gap_ms": (max(gaps) if gaps else 0),
            "gap_8_9_ms": (ds[8]["ts"] - ds[7]["ts"] if len(ds) >= 9 else None),
            "last_delta_len": ds[-1]["len"], "ended_chunks": ended.get("chunks"),
            "ended_len": ended_len, "sum_delta_len": sumd,
            "ended_eq_sum": (ended_len == sumd),
            "first_ts": ds[0]["ts"], "last_ts": ds[-1]["ts"],
        })
    return {"execution_file": sys.modules["execution"].__file__,
            "execution_sha256": _sha(sys.modules["execution"].__file__),
            "total_pieces": len(pieces), "total_chars": sum(len(x) for x in pieces),
            "interval_ms": interval_s * 1000, "wall_s": round(time.monotonic() - t0, 3),
            "parts": out_parts}


def main():
    case = sys.argv[1] if len(sys.argv) > 1 else "main"
    if case == "main":
        pieces = ["01234567"] * 300  # 2400 chars, 10ms/片 => ~3s
        res = run(pieces, 0.01)
    else:
        pieces = ["x" * 8] * 100
        res = run(pieces, 0.01)
    payload = json.dumps(res, ensure_ascii=False, indent=1)
    with open(os.path.join(HERE, "probe_prefix_%s.json" % case), "w", encoding="utf-8") as f:
        f.write(payload)
    # 控制台摘要（避免中文乱码：只打数值）
    print("exec_sha256=", res["execution_sha256"])
    print("exec_file=", res["execution_file"])
    print("pieces=%d chars=%d interval_ms=%s wall_s=%s" % (
        res["total_pieces"], res["total_chars"], res["interval_ms"], res["wall_s"]))
    for p in res["parts"]:
        print("PART %s kind=%s n=%d lens=%s gaps=%s maxgap=%d gap8_9=%s lastlen=%d ended_chunks=%s ended=%d sum=%d eq=%s" % (
            p["part_id"][:16], p["kind"], p["n_delta"], p["lens"], p["gaps_ms"], p["max_gap_ms"],
            p["gap_8_9_ms"], p["last_delta_len"], p["ended_chunks"], p["ended_len"],
            p["sum_delta_len"], p["ended_eq_sum"]))


if __name__ == "__main__":
    main()
