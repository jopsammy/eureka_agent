"""叶 W1 可观测性探针：真实 gateway + 真实 shard 子进程，测单 shard 与批量 spawn 耗时。

隔离性：gateway 为进程内 WriteGateway（临时 sqlite），shard 为 `python -m aep.shard_worker`
真实子进程；不碰共享核 23336 / 共享桥 8770，不开窗（Pool 内 _NO_WINDOW）。
清理：只按本探针创建的 Pool 自身 PID（shutdown → stop_shard → terminate/kill）+ gateway.stop。

用法：python probe_pool_spawn_timing.py [--n N] [--rounds R] [--cap C] [--out PATH]
内建代码级 deadline（默认 100s），超墙 os._exit(99)。
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import threading
import time

_BASE = r"D:\eureka_agent\modules\模块i_EurekaProkaryon"
_SESSION = os.path.join(_BASE, "session")
_AEP = os.path.join(_BASE, "aep")
if _SESSION not in sys.path:
    sys.path.insert(0, _SESSION)

from e2e_harness import start_gateway, temp_db  # noqa: E402  (内部补齐 aep/root 路径)
from pool import Pool, PoolConfig, read_avail_mb  # noqa: E402

DEADLINE_S = float(os.environ.get("LEAFW1_PROBE_DEADLINE_S", "100"))


def _arm_deadline() -> None:
    def _fire() -> None:
        sys.stderr.write(f"\n[WALL] probe exceeded {DEADLINE_S:.0f}s -> abort\n")
        sys.stderr.flush()
        os._exit(99)

    timer = threading.Timer(max(1.0, DEADLINE_S), _fire)
    timer.daemon = True
    timer.start()


def _round(gateway, token: str, n: int, cap: int) -> dict:
    cfg = PoolConfig(mode="fixed", min_shards=n, max_shards=n,
                     spawn_concurrency_max=cap)
    started = time.monotonic()
    pool = Pool(cfg, manage_processes=True, gateway_url=gateway.write_url,
                write_token=token, spawn_timeout_s=25.0)
    elapsed_ms = (time.monotonic() - started) * 1000.0
    try:
        timings = list(pool.spawn_timings_ms)
        shards = len(pool.shards)
    finally:
        pool.shutdown()
    return {
        "n": n,
        "cap": cap,
        "shard_count": shards,
        "init_wall_ms": round(elapsed_ms, 1),
        "per_shard_ms": [round(t, 1) for t in timings],
        "per_shard_max_ms": round(max(timings), 1) if timings else 0.0,
        "per_shard_sum_ms": round(sum(timings), 1),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--n", type=int, default=7)
    parser.add_argument("--rounds", type=int, default=3)
    parser.add_argument("--out", default="")
    args = parser.parse_args()

    _arm_deadline()
    avail = read_avail_mb()
    db_path = temp_db("leafw1_spawn")
    gateway, token = start_gateway(db_path)
    result: dict = {"avail_mb": avail, "n": args.n, "rounds": args.rounds,
                    "single": [], "serial": [], "concurrent": []}
    try:
        for _ in range(args.rounds):
            result["single"].append(_round(gateway, token, 1, 0))
        for _ in range(args.rounds):
            result["serial"].append(_round(gateway, token, args.n, 1))
        for _ in range(args.rounds):
            result["concurrent"].append(_round(gateway, token, args.n, 0))
    finally:
        try:
            gateway.stop()
        except Exception:  # noqa: BLE001
            pass
        for suffix in ("", "-wal", "-shm"):
            try:
                os.remove(db_path + suffix)
            except OSError:
                pass

    result["avail_mb_after"] = read_avail_mb()
    text = json.dumps(result, ensure_ascii=False, indent=2)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as handle:
            handle.write(text)
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
