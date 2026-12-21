"""F701 E0b · M2LOOP `throughput_queue` **closed-loop 压载**探针。

与 `probe_m2.py`（注入完再测尾流）不同：本探针在稳态窗内**持续发**——
每个 worker 完成一轮（新会话 + 短 prompt + 等完成）立刻开始下一轮，直到窗口 deadline。

口径（写死）：
  - 负载：N worker × closed-loop（`--n` 默认 100）；完成判定臂差异唯一分支：
      baseline = state != busy ∧ message 数 >= 2
      fixed/adaptive（A0） = state == terminal
  - 窗口：warmup（`--warmup-ms`，全部 worker 至少 1 轮）→ steady（`--steady-ms`）→ drain（`--drain-ms`）
  - 指标：原始 + 归一化两套；`events_in_window / events_total`（window_share）必须落盘
  - effective：复用 `run_0/diag/diaglib.py` 规则（只读 import，失败内联同规则）

代码级墙：step <=30s / case <=110s / stall 30s；第二层 `threading.Timer` + `os._exit(97)`。
六值：PASS / FAIL / BLOCKED / UNDECIDABLE / STALL / TIMEOUT；超时绝不落空值。

live 经 tests/_harness/test_entry_adapter.py（F40 唯一入口）；不直跑。
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from typing import Any, Mapping, Sequence
from urllib.parse import urlparse

import probe_lib as lib
import loop_lib

METRIC = "M2LOOP"
CASE_WALL_MAX_S = 110.0


def selfcheck_names() -> list[tuple[str, str]]:
    return [
        ("db_readable", "DB event 表可读（events_total 可观测）"),
        ("window_opened", "稳态窗口已开启（warmup → steady 记录）"),
        ("completed_sessions_gt_0", "窗口内/前至少完成 1 个会话（closed-loop 真的在发）"),
        ("completed_sessions_per_s_gt_0", "归一化完成率 > 0"),
        ("window_share_ge_min", "events_in_window / events_total >= --min-window-share"),
        ("effective_le_total", "effective_events <= events_total（规则守恒）"),
        ("in_flight_at_end_recorded", "in_flight_at_end 有记录（int，含 0）"),
        ("instance_offset", "实例 offset 与预期一致"),
        ("instance_http_port", "端口 owner / healthz.pid / ports.http 三源一致"),
    ]


def _port_of(base_url: Any) -> int | None:
    if not base_url:
        return None
    try:
        return urlparse(str(base_url)).port
    except (ValueError, TypeError):
        return None


def _window_s(engine: loop_lib.LoopEngine, steady_ms: int) -> float:
    start = engine.window_start_mono
    end = engine.window_deadline_mono
    if start is not None and end is not None and end > start:
        return end - start
    return max(0.001, steady_ms / 1000.0)


def run(args: argparse.Namespace) -> int:
    cfg = lib.load_config(args)
    db_path = str(cfg.get("db") or "")
    base_url = str(cfg.get("base_url") or args.base_url)

    # 代码级墙：本压载装置 case 硬上限 110s（不得降 N；超墙由适配器/本探针判定）。
    args.case_timeout_s = min(float(args.case_timeout_s), CASE_WALL_MAX_S)
    args.whole_timeout_s = min(float(args.whole_timeout_s), CASE_WALL_MAX_S)
    wall = lib.make_wall(args)

    loop_cfg = loop_lib.LoopConfig(
        arm=args.arm,
        n=int(args.n),
        steady_ms=int(args.steady_ms),
        warmup_ms=int(args.warmup_ms),
        drain_ms=int(args.drain_ms),
        poll_ms=int(args.poll_ms),
        turn_timeout_s=float(args.turn_timeout_s),
        max_api_calls=int(args.max_api_calls),
        window_end_grace_ms=int(args.window_end_grace_ms),
        hard_exit_s=min(float(args.case_timeout_s), float(args.whole_timeout_s)) + 2.0,
        min_window_share=float(args.min_window_share),
    )

    if args.dry_run:
        plan = {
            "metric": METRIC,
            "arm": args.arm,
            "n": loop_cfg.n,
            "steady_ms": loop_cfg.steady_ms,
            "warmup_ms": loop_cfg.warmup_ms,
            "drain_ms": loop_cfg.drain_ms,
            "max_api_calls": loop_cfg.max_api_calls,
            "min_window_share": loop_cfg.min_window_share,
            "completion_rule": (
                "baseline: state != busy AND message_count >= 2 | "
                "fixed/adaptive: state == terminal"
            ),
            "note": "[UNMEASURED] dry-run；值须在隔离实例上产出。",
        }
        print(json.dumps(lib.dry_run_payload(plan, lib.dry_selfcheck(selfcheck_names())), ensure_ascii=False, indent=2))
        return 0

    diaglib, rule_source = loop_lib._import_diaglib()

    client = lib.HttpClient(base_url, wall=wall)
    items: list[lib.SelfCheckItem] = []
    engine: loop_lib.LoopEngine | None = None
    try:
        if not db_path:
            raise lib.ObservationUnavailable("--db 未提供：M2LOOP 需 DB event 表计 events_total / events_in_window")
        items.extend(lib.check_instance_consistency(client, cfg.get("offset"), _port_of(base_url)))
        if lib.selfcheck_blocking(items):
            blocked = lib.ProbeResult(
                metric=METRIC, arm=args.arm, status="BLOCKED",
                reason="instance_consistency_mismatch: " + ",".join(
                    i.name for i in items if i.applicable and i.ok is not True
                ),
                selfcheck=[i.as_dict() for i in items], wall=wall.as_dict(), unmeasured=True,
            )
            lib.emit_result(blocked, args.json_out)
            return 2

        engine = loop_lib.LoopEngine(client, wall, loop_cfg)
        summary = engine.run()
        window_s = _window_s(engine, loop_cfg.steady_ms)
        metrics = loop_lib.build_metrics(summary, db_path, window_s, diaglib)
    except (lib.WallExceeded, lib.ObservationTimeout, lib.ObservationUnavailable) as exc:
        result = lib.result_from_exception(METRIC, args.arm, exc, wall, items)
        lib.emit_result(result, args.json_out)
        return 2 if result.status in ("BLOCKED", "TIMEOUT", "STALL") else 4
    except Exception as exc:  # noqa: BLE001
        result = lib.result_from_exception(METRIC, args.arm, exc, wall, items)
        lib.emit_result(result, args.json_out)
        return 4

    # ---- 器械自检 + 负载闸门 ------------------------------------------------
    completed = int(metrics.get("completed_sessions") or 0)
    sessions_per_s = metrics.get("completed_sessions_per_s")
    window_share = metrics.get("window_share")
    effective = int(metrics.get("effective_events") or 0)
    total = int(metrics.get("events_total") or 0)
    min_share = float(loop_cfg.min_window_share)

    items.append(lib.selfcheck(
        "db_readable",
        total >= 0 and metrics.get("events_total") is not None,
        f"events_total={total}",
    ))
    items.append(lib.selfcheck(
        "window_opened",
        bool(summary.get("window_opened")),
        f"window_start_ms={summary.get('window_start_epoch_ms')} window_end_ms={summary.get('window_end_epoch_ms')}",
    ))
    items.append(lib.selfcheck(
        "completed_sessions_gt_0",
        completed > 0,
        f"completed_sessions={completed} completed_turns={metrics.get('completed_turns')}",
    ))
    items.append(lib.selfcheck(
        "completed_sessions_per_s_gt_0",
        bool(sessions_per_s is not None and float(sessions_per_s) > 0),
        f"completed_sessions_per_s={sessions_per_s}",
    ))
    items.append(lib.selfcheck(
        "window_share_ge_min",
        bool(window_share is not None and float(window_share) >= min_share),
        f"window_share={window_share} min={min_share}",
    ))
    items.append(lib.selfcheck(
        "effective_le_total",
        effective <= total,
        f"effective_events={effective} events_total={total}",
    ))
    items.append(lib.selfcheck(
        "in_flight_at_end_recorded",
        isinstance(metrics.get("in_flight_at_end"), int),
        f"in_flight_at_end={metrics.get('in_flight_at_end')}",
    ))
    for item in lib.check_instance_consistency(client, cfg.get("offset"), _port_of(base_url)):
        if item.name not in {i.name for i in items}:
            items.append(item)

    # 器械不成立（阻塞项）→ UNDECIDABLE；负载闸门不成立 → FAIL。
    instrument_names = {"db_readable", "window_opened", "effective_le_total",
                        "in_flight_at_end_recorded", "instance_offset", "instance_http_port"}
    instrument_blocking = any(
        i.applicable and i.ok is not True and i.name in instrument_names for i in items
    )
    errors = list(metrics.get("errors") or [])

    if instrument_blocking:
        status = "UNDECIDABLE"
        reason = "instrument_selfcheck_not_established: " + ",".join(
            i.name for i in items if i.applicable and i.ok is not True and i.name in instrument_names
        )
    elif completed == 0:
        status = "UNDECIDABLE" if errors else "FAIL"
        reason = "load_not_observed: " + (errors[0] if errors else "completed_sessions=0")
    elif sessions_per_s is None or float(sessions_per_s) <= 0:
        status = "FAIL"
        reason = "completed_sessions_per_s_not_positive"
    elif window_share is None or float(window_share) < min_share:
        status = "FAIL"
        reason = f"window_share_below_min: {window_share} < {min_share}"
    else:
        status = "PASS"
        reason = ""

    judgement = "met" if status == "PASS" else ("undecidable" if status == "UNDECIDABLE" else "not_met")

    detail = dict(metrics)
    detail.update({
        "metric": METRIC,
        "arm": args.arm,
        "completion_rule": (
            "baseline: state != busy AND message_count >= 2 | "
            "fixed/adaptive: state == terminal"
        ),
        "warmup_ready_all": summary.get("warmup_ready_all"),
        "outcomes": summary.get("outcomes"),
        "turn_samples": summary.get("turn_samples"),
        "warmup_wait_s": summary.get("warmup_wait_s"),
        "window_opened": summary.get("window_opened"),
        "window_start_epoch_ms": summary.get("window_start_epoch_ms"),
        "window_end_epoch_ms": summary.get("window_end_epoch_ms"),
        "total_elapsed_s": summary.get("total_elapsed_s"),
        "turns_failed": summary.get("turns_failed"),
        "api_calls": summary.get("api_calls"),
        "billable_calls": summary.get("billable_calls"),
        "capped": summary.get("capped"),
        "queue_depth_max_local": summary.get("queue_depth_max_local"),
        "queue_depth_max_health": summary.get("queue_depth_max_health"),
        "queue_depth_max_reported": summary.get("queue_depth_max_reported"),
        "health_samples": summary.get("health_samples"),
        "effective_rule_source": metrics.get("effective_rule_source") or rule_source,
        "min_window_share": min_share,
        "old_tail_window_share_ref": 0.0713,
    })

    result = lib.ProbeResult(
        metric=METRIC,
        arm=args.arm,
        status=status,
        reason=reason,
        value=dict(metrics),
        unit="closed_loop_bundle",
        samples_n=int(summary.get("health_samples") or 0),
        window_ms=int(loop_cfg.steady_ms),
        judgement=judgement,
        source_files=[db_path],
        source_fingerprint=lib.fingerprint_files([db_path]),
        evidence={
            "detail": detail,
            "summary": summary,
        },
        selfcheck=[i.as_dict() for i in items],
        wall=wall.as_dict(),
        unmeasured=False,
    )
    lib.emit_result(result, args.json_out)
    return 0 if status == "PASS" else (1 if status == "FAIL" else 4)


def main(argv: Sequence[str] | None = None) -> int:
    lib.configure_stdio()
    parser = lib.base_argparser("F701 M2LOOP closed-loop load probe", METRIC)
    parser.add_argument("--n", type=int, default=100, help="closed-loop worker 数（默认 100；不得降）")
    parser.add_argument("--steady-ms", type=int, default=5000, help="稳态窗时长（窗口内持续发）")
    parser.add_argument("--warmup-ms", type=int, default=1000, help="warmup 上限（全部 worker 至少 1 轮）")
    parser.add_argument("--drain-ms", type=int, default=3000, help="窗口截止后在途等待上限")
    parser.add_argument("--max-api-calls", type=int, default=0, help="API/费用上限（0 = 不限；超限立刻停并标 capped）")
    parser.add_argument("--poll-ms", type=int, default=20, help="完成轮询间隔")
    parser.add_argument("--turn-timeout-s", type=float, default=30.0, help="单 turn 等待上限（<= step 墙）")
    parser.add_argument("--window-end-grace-ms", type=int, default=250, help="窗口末端宽限（抵消 mirror 观测时延）")
    parser.add_argument("--min-window-share", type=float, default=0.07,
                        help="window_share 下限（旧尾流口径 ≈ 7.13%）")
    args = parser.parse_args(argv)
    if args.selfcheck:
        print(json.dumps([i.as_dict() for i in lib.dry_selfcheck(selfcheck_names())], ensure_ascii=False, indent=2))
        return 0
    return run(args)


if __name__ == "__main__":
    sys.exit(main())
