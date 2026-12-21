# -*- coding: utf-8 -*-
"""L-U3 evidence runner：产出 RED.log / GREEN.log / bench.json（合成 soak，含 2k/16k）。

用法（仓库根目录）：
    python test_reports/longrun_soak/wave5/L-U3/run_u3_evidence.py
"""

import importlib.util
import json
import os
import statistics
import sys
import tempfile
from datetime import datetime, timedelta
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]  # test_reports/longrun_soak/wave5/L-U3 -> repo root
for _entry in (str(ROOT / "modules"), str(ROOT)):
    if _entry not in sys.path:
        sys.path.insert(0, _entry)

_text = HERE / "submission_store.py.orig"  # 存在性说明：原文件快照用于回滚
_module_path = ROOT / "modules" / "模块3_控制面闸门" / "test_submission_store_retention.py"
_spec = importlib.util.spec_from_file_location("u3_retention_helpers", str(_module_path))
helpers = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(helpers)

from 模块3_控制面闸门.submission_store import SubmissionStore  # noqa: E402


def _retention_counts(count: int, env: dict) -> dict:
    tmp = tempfile.TemporaryDirectory()
    try:
        path = str(Path(tmp.name) / "submission_events.jsonl")
        events = []
        now = datetime.now()
        for index in range(count):
            events.extend(helpers._terminal_events("sub-%d" % index, now, kind="rejected"))
        helpers._write_ledger(path, events)
        with mock.patch.dict(os.environ, env):
            store = SubmissionStore(path)
        return store.retention_metrics()
    finally:
        tmp.cleanup()


def _awaiting_mark(ttl: str) -> dict:
    tmp = tempfile.TemporaryDirectory()
    try:
        path = str(Path(tmp.name) / "submission_events.jsonl")
        with mock.patch.dict(os.environ, {"EUREKA_AWAITING_HUMAN_TTL_S": ttl}):
            store = SubmissionStore(path)
            store.submit(helpers._payload_dict("aw-1"), session_id="ses-1")
            store.ask_question("aw-1")
        store.sweep_retention(now=datetime.now() + timedelta(days=2))
        return {
            "ttl": ttl,
            "awaiting_expired": store.retention_metrics()["awaiting_expired"],
            "status": store.snapshot("aw-1")["status"],
        }
    finally:
        tmp.cleanup()


def _bench_pair(incremental: bool) -> dict:
    small = helpers.bench_incremental(incremental, 2000, 60)
    large = helpers.bench_incremental(incremental, 16000, 60)
    ratio = large["bytes_per_call"] / max(small["bytes_per_call"], 1.0)
    return {
        "incremental": incremental,
        "small": small,
        "large": large,
        "bytes_ratio_16k_over_2k": ratio,
        "ms_ratio_16k_over_2k": large["avg_ms"] / max(small["avg_ms"], 1e-9),
    }


def main() -> int:
    # RED：回退开关逐字节复现旧行为
    red_unbounded_300 = _retention_counts(300, {"EUREKA_SUBMISSION_RETENTION": "0"})
    red_unbounded_3000 = _retention_counts(3000, {"EUREKA_SUBMISSION_RETENTION": "0"})
    red_awaiting = _awaiting_mark("0")
    red_bench = _bench_pair(False)

    # GREEN：默认/收紧上限
    green_bounded_300 = _retention_counts(300, {
        "EUREKA_SUBMISSION_TERMINAL_MAX": "100",
        "EUREKA_SUBMISSION_TERMINAL_TTL_S": "604800",
    })
    green_bounded_3000 = _retention_counts(3000, {
        "EUREKA_SUBMISSION_TERMINAL_MAX": "2000",
        "EUREKA_SUBMISSION_TERMINAL_TTL_S": "604800",
    })
    green_awaiting = _awaiting_mark("86400")
    green_bench = _bench_pair(True)

    bench = {"RED": red_bench, "GREEN": green_bench}
    (HERE / "bench.json").write_text(json.dumps(bench, ensure_ascii=False, indent=2), encoding="utf-8")

    red_lines = [
        "[RED] 旧行为（回退开关逐字节复现）",
        "  retention=0  300  → projection=%d terminal=%d evictions=%d"
        % (red_unbounded_300["projection_size"], red_unbounded_300["terminal_count"], red_unbounded_300["evictions"]),
        "  retention=0 3000  → projection=%d terminal=%d evictions=%d"
        % (red_unbounded_3000["projection_size"], red_unbounded_3000["terminal_count"], red_unbounded_3000["evictions"]),
        "  awaiting_ttl=0 → awaiting_expired=%d status=%s（无超时标记）"
        % (red_awaiting["awaiting_expired"], red_awaiting["status"]),
        "  incremental=0  bytes/call 2k=%.0f 16k=%.0f ratio=%.2f  ms 2k=%.3f 16k=%.3f"
        % (red_bench["small"]["bytes_per_call"], red_bench["large"]["bytes_per_call"],
           red_bench["bytes_ratio_16k_over_2k"], red_bench["small"]["avg_ms"], red_bench["large"]["avg_ms"]),
    ]
    (HERE / "RED.log").write_text("\n".join(red_lines) + "\n", encoding="utf-8")
    print("\n".join(red_lines))

    green_lines = [
        "[GREEN] 新行为（默认/收紧上限）",
        "  max=100   300  → terminal=%d evictions=%d"
        % (green_bounded_300["terminal_count"], green_bounded_300["evictions"]),
        "  max=2000 3000  → terminal=%d evictions=%d"
        % (green_bounded_3000["terminal_count"], green_bounded_3000["evictions"]),
        "  awaiting_ttl=86400 → awaiting_expired=%d status=%s（不自动拒绝）"
        % (green_awaiting["awaiting_expired"], green_awaiting["status"]),
        "  incremental=1  bytes/call 2k=%.0f 16k=%.0f ratio=%.2f  ms 2k=%.3f 16k=%.3f"
        % (green_bench["small"]["bytes_per_call"], green_bench["large"]["bytes_per_call"],
           green_bench["bytes_ratio_16k_over_2k"], green_bench["small"]["avg_ms"], green_bench["large"]["avg_ms"]),
    ]
    (HERE / "GREEN.log").write_text("\n".join(green_lines) + "\n", encoding="utf-8")
    print("\n".join(green_lines))

    with open(HERE / "samples.jsonl", "a", encoding="utf-8") as handle:
        for phase, payload in (("RED", {"retention_300": red_unbounded_300, "retention_3000": red_unbounded_3000,
                                        "awaiting": red_awaiting, "bench": red_bench}),
                               ("GREEN", {"retention_300": green_bounded_300, "retention_3000": green_bounded_3000,
                                          "awaiting": green_awaiting, "bench": green_bench})):
            handle.write(json.dumps({"phase": phase, "runner": "run_u3_evidence", **payload},
                                    ensure_ascii=False) + "\n")

    ok = (
        red_bench["bytes_ratio_16k_over_2k"] > 3.0
        and green_bench["bytes_ratio_16k_over_2k"] < 2.0
        and green_bounded_300["terminal_count"] <= 100
        and green_bounded_3000["terminal_count"] <= 2000
        and green_awaiting["awaiting_expired"] >= 1
        and green_awaiting["status"] == "awaiting_human"
    )
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
