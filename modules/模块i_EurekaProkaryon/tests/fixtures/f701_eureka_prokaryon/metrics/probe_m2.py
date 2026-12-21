"""F701 A0-METER · M2 `throughput_queue` 探针（吞吐面 ∧ 队列面，双面必须可观测）。

唯一依据：metrics_contract@0 §二 M2、execution_contract@0 §2.8、spec §5.1/§5.5。

证据面（全部外部）：
  - GET /healthz.counters.events_appended_total / queue_depth / queue_depth_max / rejected_total
  - GET /healthz.pool（shards / n_current）
  - sqlite: SELECT count(*) FROM event（行增长与 counters 互验）
  - 注入器自身完成计数

口径 N_declared = max(N_sweep)。任一面不可观测 → M2 = UNDECIDABLE（G-ROUND-GO 不过）。

本文件只定义探针；不跑 live。live 经 tests/_harness/test_entry_adapter.py。
"""

from __future__ import annotations

import argparse
import json
import secrets
import sys
from typing import Any, Mapping, Sequence
from urllib.parse import urlparse

import probe_lib as lib

METRIC = "throughput_queue"
SAMPLE_INTERVAL_MS = 100


def _new_session_id() -> str:
    return "ses_" + secrets.token_hex(12)


def _counter(health: Mapping[str, Any], key: str) -> Any:
    counters = health.get("counters")
    if not isinstance(counters, Mapping):
        return None
    return counters.get(key)


def inject_sessions(client: lib.HttpClient, wall: lib.Wall, n_declared: int, run_tag: str) -> dict[str, Any]:
    """按 N_declared 注入会话与事件（steer），返回注入器完成计数。"""
    wall.begin_step("m2_inject")
    created = 0
    prompted = 0
    errors: list[str] = []
    session_ids: list[str] = []
    for index in range(n_declared):
        wall.check()
        wall.progress(f"m2:inject:{index + 1}/{n_declared}")
        sid = _new_session_id()
        res = client.post("/session", {
            "session_id": sid,
            "agent": "eureka",
            "model": {"provider": "probe", "model_id": "probe"},
            "metadata": {"f701_probe": METRIC, "injector_tag": run_tag},
        })
        if res.status not in (200, 201):
            errors.append(f"create:{index}:status={res.status}:code={res.code()}")
            continue
        created += 1
        session_ids.append(sid)
        prompt = client.post(f"/session/{sid}/prompt", {
            "message_id": "msg_" + secrets.token_hex(12),
            "text": f"[{run_tag}] 逐条核对第 {index + 1} 组候选条目并追加结论。",
            "parts": None,
            "delivery": "steer",
            "agent": None,
            "model": None,
        })
        if prompt.status in (200, 202):
            prompted += 1
        else:
            errors.append(f"prompt:{index}:status={prompt.status}:code={prompt.code()}")
    wall.end_step()
    return {
        "n_declared": n_declared,
        "sessions_created": created,
        "prompts_admitted": prompted,
        "injector_completed": created,
        "session_ids": session_ids,
        "errors": errors,
    }


def sample_window(
    client: lib.HttpClient,
    wall: lib.Wall,
    db_path: str,
    duration_ms: int,
) -> dict[str, Any]:
    """稳态窗口：100ms 采样 counters（吞吐面 + 队列面）。

    v2（2026-11-10，D-T2 器械修正）：DB 行数与 counters **在同一采样时刻**成对读取，
    消除「窗口首尾独立读 DB」导致的边界 1–3 行跨源差（原实现使 M2 在稀疏尾流下恒判
    >1% 偏差 → UNDECIDABLE）。判据与容差**未改**。
    实现：首采样后立即读 db 行数作为 start；末采样后立即读 db 行数作为 end；
    两者与同批 counter 采样覆盖同一区间。
    """
    wall.begin_step("m2_steady_window")
    interval_s = SAMPLE_INTERVAL_MS / 1000.0
    samples: list[dict[str, Any]] = []
    db_rows_start = None
    db_rows_end = None
    started = lib.monotonic_ms()
    deadline_ms = started + max(0, duration_ms)
    first = True
    while True:
        wall.check()
        wall.progress("m2:steady_sample")
        health = client.healthz()
        samples.append({
            "t_ms": lib.monotonic_ms(),
            "events_appended_total": _counter(health, "events_appended_total"),
            "queue_depth": _counter(health, "queue_depth"),
            "queue_depth_max": _counter(health, "queue_depth_max"),
            "rejected_total": _counter(health, "rejected_total"),
        })
        if first:
            # 与首个 counter 采样同一时刻读 DB 行数（边界对齐）
            if db_path:
                db_rows_start = lib.db_stats(db_path)["count"]
                samples[-1]["db_rows_at_sample"] = db_rows_start
            first = False
        if lib.monotonic_ms() >= deadline_ms:
            break
        wall.sleep(interval_s)
    if db_path:
        db_rows_end = lib.db_stats(db_path)["count"]
        samples[-1]["db_rows_at_sample"] = db_rows_end
    wall.end_step()
    duration_s = max(0.001, (lib.monotonic_ms() - started) / 1000.0)
    return {
        "duration_s": duration_s,
        "samples": samples,
        "db_rows_start": db_rows_start,
        "db_rows_end": db_rows_end,
        "sample_window_version": "v2_boundary_aligned",
    }


def analyse(window: Mapping[str, Any]) -> dict[str, Any]:
    samples: list[Mapping[str, Any]] = list(window.get("samples") or [])
    events = [s.get("events_appended_total") for s in samples]
    queue = [s.get("queue_depth") for s in samples]
    queue_max = [s.get("queue_depth_max") for s in samples]
    throughput_observable = bool(samples) and all(isinstance(v, int) for v in events)
    queue_observable = bool(samples) and all(isinstance(v, int) for v in queue) and all(isinstance(v, int) for v in queue_max)
    monotonic = True
    for prev, cur in zip(events, events[1:]):
        if isinstance(prev, int) and isinstance(cur, int) and cur < prev:
            monotonic = False
            break
    throughput_eps = None
    if throughput_observable and len(events) >= 2:
        delta = int(events[-1]) - int(events[0])
        throughput_eps = delta / float(window["duration_s"])
    max_depth = max(int(v) for v in queue_max) if queue_observable else None
    rejected_start = samples[0].get("rejected_total") if samples else None
    rejected_end = samples[-1].get("rejected_total") if samples else None
    return {
        "throughput_observable": throughput_observable,
        "queue_observable": queue_observable,
        "counters_monotonic": monotonic,
        "throughput_eps": throughput_eps,
        "queue_depth_max_window": max_depth,
        "queue_depth_last": queue[-1] if queue else None,
        "rejected_delta": (
            int(rejected_end) - int(rejected_start)
            if isinstance(rejected_start, int) and isinstance(rejected_end, int) else None
        ),
        "samples_n": len(samples),
        "db_rows_start": window.get("db_rows_start"),
        "db_rows_end": window.get("db_rows_end"),
    }


def selfcheck(ctx: Mapping[str, Any]) -> list[lib.SelfCheckItem]:
    """M2 器械自检（metrics_contract@0 §六）。"""
    injector = ctx.get("injector") or {}
    analysis = ctx.get("analysis") or {}
    items: list[lib.SelfCheckItem] = []
    created = injector.get("sessions_created")
    completed = injector.get("injector_completed")
    items.append(lib.selfcheck(
        "injector_completed_eq_sessions_created",
        isinstance(created, int) and isinstance(completed, int) and created == completed and created > 0,
        f"sessions_created={created} injector_completed={completed}",
    ))
    items.append(lib.selfcheck(
        "counters_monotonic",
        bool(analysis.get("counters_monotonic")),
        f"monotonic={analysis.get('counters_monotonic')}",
    ))
    items.append(lib.selfcheck(
        "queue_fields_present",
        bool(analysis.get("queue_observable")),
        f"queue_observable={analysis.get('queue_observable')}",
    ))
    rows_start = analysis.get("db_rows_start")
    rows_end = analysis.get("db_rows_end")
    throughput = analysis.get("throughput_eps")
    duration = analysis.get("duration_s")
    if isinstance(rows_start, int) and isinstance(rows_end, int) and throughput is not None and duration:
        db_growth = rows_end - rows_start
        counter_growth = throughput * float(duration)
        diff = abs(db_growth - counter_growth)
        denom = max(1.0, counter_growth)
        items.append(lib.selfcheck(
            "db_growth_vs_counter_within_1pct",
            diff / denom <= 0.01,
            f"db_growth={db_growth} counter_growth={counter_growth:.3f} diff_ratio={diff / denom:.5f}",
        ))
    else:
        items.append(lib.selfcheck_unknown(
            "db_growth_vs_counter_within_1pct",
            "缺 DB 行数或吞吐读数（--db 未提供 / 窗口样本不足）",
        ))
    client = ctx.get("client")
    if client is not None:
        items.extend(lib.check_instance_consistency(client, ctx.get("expected_offset"), ctx.get("expected_port")))
    else:
        items.append(lib.selfcheck_unknown("instance_consistency", "无 client"))
    return items


def _judge(
    arm: str,
    analysis: Mapping[str, Any],
    manifest: Mapping[str, Any],
    baseline: Mapping[str, Any],
) -> tuple[str, dict[str, Any]]:
    detail = dict(analysis)
    throughput = analysis.get("throughput_eps")
    max_depth = analysis.get("queue_depth_max_window")
    queue_bound = lib.manifest_value(manifest, "queue_bound", default=None)
    m2_ratio = lib.manifest_value(manifest, "m2_ratio", "relative_threshold", default=None)
    base_throughput = lib.manifest_value(baseline, "throughput_eps", "value", default=None)
    if base_throughput is None and isinstance(baseline.get("evidence"), Mapping):
        base_throughput = baseline["evidence"].get("throughput_eps")
    detail.update({"queue_bound": queue_bound, "m2_ratio": m2_ratio, "throughput_base_eps": base_throughput})
    if not (analysis.get("throughput_observable") and analysis.get("queue_observable")):
        detail["judgement_basis"] = "one_face_unobservable"
        return "undecidable", detail
    if queue_bound is None or m2_ratio is None or not base_throughput or throughput is None:
        detail["judgement_basis"] = "thresholds_or_baseline_absent"
        return "undecidable", detail
    queue_bounded = max_depth is not None and int(max_depth) <= int(queue_bound)
    ratio = float(throughput) / float(base_throughput)
    detail.update({"queue_bounded": queue_bounded, "throughput_ratio": ratio})
    ok = queue_bounded and ratio >= float(m2_ratio)
    return ("met" if ok else "not_met"), detail


def build_plan(cfg: Mapping[str, Any], args: argparse.Namespace) -> dict[str, Any]:
    n_sweep = cfg.get("n_sweep") or lib.parse_n_sweep(args.n_sweep)
    return {
        "metric": METRIC,
        "arm": args.arm,
        "n_declared": max(n_sweep),
        "n_sweep": list(n_sweep),
        "sample_interval_ms": SAMPLE_INTERVAL_MS,
        "steady_window_ms": int(getattr(args, "steady_ms", 5000)),
        "observation_surface": [
            "GET /healthz.counters.events_appended_total",
            "GET /healthz.counters.queue_depth",
            "GET /healthz.counters.queue_depth_max",
            "GET /healthz.counters.rejected_total",
            "sqlite: SELECT count(*) FROM event",
        ],
        "double_face_rule": "吞吐面 ∧ 队列面；任一不可观测 → UNDECIDABLE",
        "note": "[UNMEASURED] 本包未跑 live；值须由执行方在隔离实例上产出。",
    }


def selfcheck_names() -> list[tuple[str, str]]:
    return [
        ("injector_completed_eq_sessions_created", "注入器完成计数 == 创建 session 数"),
        ("counters_monotonic", "两次读 counters 单调不减"),
        ("queue_fields_present", "queue_depth 与 queue_depth_max 同时存在"),
        ("db_growth_vs_counter_within_1pct", "DB 行增长与 events_appended_total 差值 ≤ 1%"),
        ("instance_offset", "实例 offset 与预期一致"),
        ("instance_http_port", "端口 owner / healthz.pid / ports.http 三源一致"),
    ]


def run(args: argparse.Namespace) -> int:
    cfg = lib.load_config(args)
    wall = lib.make_wall(args)
    manifest = lib.load_json_file(cfg.get("manifest") or "")
    baseline = lib.load_json_file(cfg.get("baseline_json") or "")
    db_path = str(cfg.get("db") or "")
    n_sweep = cfg.get("n_sweep") or lib.parse_n_sweep(args.n_sweep)
    n_declared = max(int(v) for v in n_sweep)

    if args.dry_run:
        print(json.dumps(lib.dry_run_payload(build_plan(cfg, args), lib.dry_selfcheck(selfcheck_names())), ensure_ascii=False, indent=2))
        return 0

    client = lib.HttpClient(str(cfg.get("base_url")), wall=wall)
    items: list[lib.SelfCheckItem] = []
    try:
        if not db_path:
            raise lib.ObservationUnavailable("--db 未提供：M2 需 DB 行增长与 counters 互验")
        items.extend(lib.check_instance_consistency(client, cfg.get("offset"), _port_of(cfg.get("base_url"))))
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
        injector = inject_sessions(client, wall, n_declared, "f701-m2-" + secrets.token_hex(4))
        window = sample_window(client, wall, db_path, int(args.steady_ms))
        analysis = analyse(window)
        analysis["duration_s"] = window["duration_s"]
    except (lib.WallExceeded, lib.ObservationTimeout, lib.ObservationUnavailable) as exc:
        result = lib.result_from_exception(METRIC, args.arm, exc, wall, items)
        lib.emit_result(result, args.json_out)
        return 2 if result.status in ("BLOCKED", "TIMEOUT", "STALL") else 4

    items.extend(selfcheck({
        "injector": injector,
        "analysis": analysis,
        "client": client,
        "expected_offset": cfg.get("offset"),
        "expected_port": _port_of(cfg.get("base_url")),
    }))
    judgement, detail = _judge(args.arm, analysis, manifest, baseline)
    sc_fail = lib.selfcheck_blocking(items)
    observable = analysis.get("throughput_observable") and analysis.get("queue_observable")
    status = "UNDECIDABLE" if (sc_fail or not observable) else lib.status_from_judgement(judgement)
    reason = ""
    if sc_fail:
        status = "UNDECIDABLE"
        reason = "instrument_selfcheck_not_established: " + ",".join(i.name for i in items if i.applicable and i.ok is not True)
    elif not observable:
        status = "UNDECIDABLE"
        reason = "m2_face_unobservable: throughput_observable=%s queue_observable=%s" % (
            analysis.get("throughput_observable"), analysis.get("queue_observable")
        )
    elif status == "FAIL":
        reason = "M2 judgement not_met: " + json.dumps(detail, ensure_ascii=False, sort_keys=True)

    result = lib.ProbeResult(
        metric=METRIC,
        arm=args.arm,
        status=status,
        reason=reason,
        value=detail.get("throughput_eps"),
        unit="events/s",
        samples_n=int(analysis.get("samples_n") or 0),
        window_ms=int(args.steady_ms),
        judgement=judgement,
        source_files=[db_path],
        source_fingerprint=lib.fingerprint_files([db_path]),
        evidence={
            "detail": detail,
            "injector": {k: v for k, v in injector.items() if k != "session_ids"},
            "samples": (window.get("samples") or [])[:5],
            "samples_total": len(window.get("samples") or []),
        },
        selfcheck=[i.as_dict() for i in items],
        wall=wall.as_dict(),
        unmeasured=False,
    )
    lib.emit_result(result, args.json_out)
    return 0 if status == "PASS" else (1 if status == "FAIL" else 4)


def _port_of(base_url: Any) -> int | None:
    if not base_url:
        return None
    try:
        return urlparse(str(base_url)).port
    except (ValueError, TypeError):
        return None


# ---------------------------------------------------------------------------
# 红先证断言（供 redfirst.py 1:1 调用）
# ---------------------------------------------------------------------------


def assert_throughput_queue_red(ev: Mapping[str, Any]) -> None:
    """RED 反事实：断言「处理 ≤ 基线」或「队列随 N 线性增长」。"""
    assert (
        float(ev["throughput_treat_eps"]) <= float(ev["throughput_base_eps"])
        or int(ev["queue_depth_max"]) > int(ev["queue_linear_cap"])
    ), "counterfactual M2: slowdown / unbounded queue expected to be false"


def assert_throughput_queue_green(ev: Mapping[str, Any]) -> None:
    """GREEN 正向：吞吐过阈值 ∧ 队列有界 ∧ 双面可观测。"""
    ratio = float(ev["throughput_treat_eps"]) / float(ev["throughput_base_eps"])
    assert bool(ev.get("throughput_observable", True)), "throughput face must be observable"
    assert bool(ev.get("queue_observable", True)), "queue face must be observable"
    assert ratio >= float(ev.get("m2_ratio", 1.0)), f"throughput must surpass: ratio={ratio}"
    assert int(ev["queue_depth_max"]) <= int(ev["queue_bound"]), "queue must be bounded"


def main(argv: Sequence[str] | None = None) -> int:
    lib.configure_stdio()
    parser = lib.base_argparser("F701 M2 throughput_queue probe", METRIC)
    parser.add_argument("--steady-ms", type=int, default=5000, help="稳态窗口时长（100ms 采样）")
    args = parser.parse_args(argv)
    if args.selfcheck:
        print(json.dumps([i.as_dict() for i in lib.dry_selfcheck(selfcheck_names())], ensure_ascii=False, indent=2))
        return 0
    return run(args)


if __name__ == "__main__":
    sys.exit(main())
