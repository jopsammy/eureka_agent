"""第二批③ 冷路径预热 E2E（进程内小树；不碰共享核 23336）。

对比：
- cold:   无预热，首查 glob 走 walk（source=walk）。
- prewarm: warm_manifest 后等后台 build 就绪（≤5s），首查 glob 走 manifest（source=manifest）。
- session: 经 ExecutionService.create_session(location.directory=root) 触发预热 → 首查 manifest。

记录首查 p50/p95；验证预热非阻塞（create_session 耗时无可观测增量）。
"""

from __future__ import annotations

import os
import sys
import tempfile
import time
from types import SimpleNamespace

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
SESS = os.path.join(REPO, "modules", "模块i_EurekaProkaryon", "session")
AEP = os.path.join(REPO, "modules", "模块i_EurekaProkaryon", "aep")
for p in (SESS, AEP):
    if p not in sys.path:
        sys.path.insert(0, p)

import builtin_tools as bt  # noqa: E402
import execution as ex  # noqa: E402
import search_manifest as sm  # noqa: E402


def pctl(v, q):
    s = sorted(v)
    return round(s[min(len(s) - 1, max(0, int(round(q * (len(s) - 1)))))], 2) if s else None


def stats(v):
    return {"p50": pctl(v, 0.5), "p95": pctl(v, 0.95),
            "min": round(min(v), 2), "max": round(max(v), 2), "n": len(v)}


def dot_glob():
    r = bt.dispatch_tool("glob", {"pattern": "**/*.txt", "path": "."},
                         context={"session": SimpleNamespace(agent="eureka")})
    return r["content"]


def mkroot(n=800):
    root = tempfile.mkdtemp(prefix="eureka_prewarm_ws_")
    for i in range(n):
        with open(os.path.join(root, "f%05d.txt" % i), "w", encoding="utf-8") as fh:
            fh.write("needle %d\n" % i)
    with open(os.path.join(root, "115会议_纪要.marp"), "w", encoding="utf-8") as fh:
        fh.write("115会议\n")
    return root


def fresh_idx():
    d = tempfile.mkdtemp(prefix="eureka_prewarm_idx_")
    os.environ["EUREKA_INDEX_DIR"] = d
    os.environ.pop("EUREKA_SEARCH_MANIFEST", None)
    os.environ.pop("EUREKA_SEARCH_PREWARM", None)
    sm._reset_failure_state()
    return d


def wait_ready(root, deadline_s=5.0):
    t0 = time.monotonic()
    deadline = t0 + deadline_s
    while time.monotonic() < deadline:
        if sm.query_paths_nonblocking(root, exclude=tuple(bt._search_exclude_names()))["available"]:
            return round((time.monotonic() - t0) * 1000.0, 1)
        time.sleep(0.03)
    return None


def main():
    root = mkroot(800)
    bt.REPO_ROOT = root
    exc = tuple(bt._search_exclude_names())
    K = 10
    cold_ms, pre_ms, build_ms = [], [], []
    cold_src = warm_src = None

    # cold：无预热首查
    for _ in range(K):
        fresh_idx()
        t0 = time.perf_counter()
        c = dot_glob()
        cold_ms.append((time.perf_counter() - t0) * 1000.0)
        cold_src = c.get("source")

    # prewarm：预热 + 就绪 + 首查
    for _ in range(K):
        fresh_idx()
        assert sm.warm_manifest(root, exclude=exc) is True
        w = wait_ready(root)
        build_ms.append(w if w is not None else -1)
        t0 = time.perf_counter()
        c = dot_glob()
        pre_ms.append((time.perf_counter() - t0) * 1000.0)
        warm_src = c.get("source")

    # session 路径（create_session 触发预热 → 就绪 → 首查）
    from config import ExecConfig
    from controller import AepController
    from fake_event_port import FakeEventPort
    from pool import Pool, PoolConfig

    fresh_idx()
    port = FakeEventPort()
    pool = Pool(PoolConfig(mode="fixed", min_shards=2, max_shards=2), manage_processes=False)
    ctrl = AepController(port, executor_id="exec", pool=pool)
    cfg = ExecConfig.from_env(env={"EUREKA_TURN_STEPS": "10", "EUREKA_TURN_STEP_MS": "5",
                                   "EUREKA_INSTANCE_ID": "inst-pre", "EUREKA_AEP_CONTROL": "1"})
    svc = ex.ExecutionService(port=port, pool=pool, controller=ctrl, config=cfg)
    t0 = time.perf_counter()
    status, _ = svc.create_session({"agent": "eureka",
                                    "model": {"provider": "p", "model_id": "m"},
                                    "location": {"directory": root}})
    create_session_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    w = wait_ready(root)
    session_first = dot_glob()

    report = {
        "root_files": 800,
        "create_session": {"status": status, "elapsed_ms": create_session_ms},
        "cold_first_query": {"stats": stats(cold_ms), "source": cold_src},
        "prewarm_build_wait_ms": {"stats": stats([b for b in build_ms if b >= 0])},
        "prewarm_first_query": {"stats": stats(pre_ms), "source": warm_src},
        "session_prewarm_ready_ms": w,
        "session_first_query_source": session_first.get("source"),
        "session_first_query_state": session_first.get("state"),
    }
    import json
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
