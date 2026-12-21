"""F701 A0-METER · M1 `A_main_kernel` 探针（两臂共同端点 = interrupt → 外部可观测静止）。

唯一依据：metrics_contract@0 §二 M1、execution_contract@0 §2.3/§三、spec §5.1/§5.5。

证据面（全部外部）：
  - POST /session/{id}/interrupt  → accepted_at_ms（t0，服务端时钟）
  - GET  /session/{id}/state      → state ∈ {idle, terminal}（非 busy）
  - SQLite event 表（只读）        → [t, t+W_ms] 无新增 durable 行；terminal 行数；post-terminal

处理臂附加断言（不替代共同端点）：terminal_count == 1 且 post_terminal_events == 0。

本文件只定义探针；不跑 live。live 经 tests/_harness/test_entry_adapter.py。
"""

from __future__ import annotations

import argparse
import json
import os
import secrets
import sys
import time
from typing import Any, Mapping, Sequence

import probe_lib as lib

METRIC = "A_main_kernel"
ADDITIONAL_METRIC = "M1_additional"
POLL_MS = lib.DEFAULT_POLL_MS
BUSY_TIMEOUT_S = 10.0
LONG_TASK_TEXT = (
    "【F701-M1 长任务】请持续执行一个多步骤分析：逐步枚举 200 个候选条目，"
    "对每个条目做交叉核对并记录中间结论；不要提前总结，直到全部条目处理完成。"
)


def _new_session_id() -> str:
    return "ses_" + secrets.token_hex(12)


def _new_interrupt_id() -> str:
    return "int_" + secrets.token_hex(12)


def _state_of(client: lib.HttpClient, session_id: str) -> dict[str, Any] | None:
    res = client.get(f"/session/{session_id}/state")
    if res.status != 200 or not isinstance(res.body, Mapping):
        return None
    return dict(res.body)


def _post_prompt(client: lib.HttpClient, session_id: str, marker: str) -> lib.HttpResult:
    body = {
        "message_id": "msg_" + secrets.token_hex(12),
        "text": f"[{marker}] " + LONG_TASK_TEXT,
        "parts": None,
        "delivery": "steer",
        "agent": None,
        "model": None,
    }
    return client.post(f"/session/{session_id}/prompt", body)


def collect_sample(
    client: lib.HttpClient,
    db_path: str,
    wall: lib.Wall,
    arm: str,
    w_ms: int,
    run_index: int,
) -> dict[str, Any]:
    """一次 M1 观测：创建 session → 注入长任务 → busy → interrupt → 25ms 轮询静止。"""
    wall.begin_step(f"m1_sample_{run_index}")
    session_id = _new_session_id()
    marker = "f701-m1-" + secrets.token_hex(6)
    created = client.post("/session", {
        "session_id": session_id,
        "agent": "eureka",
        "model": {"provider": "probe", "model_id": "probe"},
        "metadata": {"f701_probe": METRIC, "marker": marker},
    })
    if created.status not in (200, 201):
        raise lib.ObservationUnavailable(
            f"session_create_failed status={created.status} code={created.code()}"
        )
    wall.progress("m1:session_created")

    prompt = _post_prompt(client, session_id, marker)
    if prompt.status not in (200, 202):
        raise lib.ObservationUnavailable(
            f"prompt_rejected status={prompt.status} code={prompt.code()}"
        )

    state_hits = 0

    def _busy_state() -> dict[str, Any] | None:
        nonlocal state_hits
        state = _state_of(client, session_id)
        if state is not None:
            state_hits += 1
        return state if (state or {}).get("state") == "busy" else None

    busy = lib.wait_for(
        _busy_state,
        timeout_s=BUSY_TIMEOUT_S,
        interval_s=POLL_MS / 1000.0,
        wall=wall,
        desc="m1:wait_busy",
    )
    if not busy:
        raise lib.ObservationTimeout("state endpoint never reported busy (no idle/busy distinction)")

    interrupt_id = _new_interrupt_id()
    probe_at_ms = lib.now_ms()
    interrupt = client.post(f"/session/{session_id}/interrupt", {
        "interrupt_id": interrupt_id,
        "reason": "f701_probe",
    })
    if interrupt.status not in (200, 202) or not isinstance(interrupt.body, Mapping):
        raise lib.ObservationUnavailable(
            f"interrupt_rejected status={interrupt.status} code={interrupt.code()}"
        )
    accepted_at_ms = interrupt.body.get("accepted_at_ms")
    if not isinstance(accepted_at_ms, int):
        raise lib.ObservationUnavailable("interrupt response missing integer accepted_at_ms")
    wall.progress("m1:interrupt_accepted")

    skew_ms = int(accepted_at_ms) - int(probe_at_ms)
    t0 = int(accepted_at_ms)
    interval_s = POLL_MS / 1000.0
    deadline_s = min(BUSY_TIMEOUT_S, wall.remaining_step())

    candidate_ms: int | None = None
    quiet_evidence: dict[str, Any] = {}
    while True:
        wall.check()
        wall.progress("m1:await_quiet")
        state = _state_of(client, session_id)
        if state is not None:
            state_hits += 1
        if state is not None and state.get("state") in ("idle", "terminal"):
            candidate_server_ms = lib.now_ms() + skew_ms
            before = lib.db_stats(db_path, session_id)
            wall.sleep(w_ms / 1000.0)
            after = lib.db_stats(db_path, session_id)
            quiet = (
                before["count"] == after["count"]
                and before["max_appended_at_ms"] == after["max_appended_at_ms"]
            )
            quiet_evidence = {
                "candidate_server_ms": candidate_server_ms,
                "count_before": before["count"],
                "count_after": after["count"],
                "max_ts_before": before["max_appended_at_ms"],
                "max_ts_after": after["max_appended_at_ms"],
                "w_ms": w_ms,
            }
            if quiet:
                candidate_ms = candidate_server_ms
                break
        elapsed_s = (lib.now_ms() + skew_ms - t0) / 1000.0
        if elapsed_s > deadline_s:
            raise lib.ObservationTimeout(
                f"no observable quiescence within {deadline_s:.1f}s (state={state.get('state') if state else None})"
            )
        wall.sleep(interval_s)

    final = lib.db_stats(db_path, session_id)
    m1_ms = candidate_ms - t0
    return {
        "session_id": session_id,
        "marker": marker,
        "interrupt_id": interrupt_id,
        "accepted_at_ms": t0,
        "probe_wall_ms": probe_at_ms,
        "skew_ms": skew_ms,
        "m1_ms": int(m1_ms),
        "state_hits": state_hits,
        "quiet": quiet_evidence,
        "terminal_count": final.get("terminal_count"),
        "post_terminal_events": final.get("post_terminal_events"),
        "terminal_event_ids": final.get("terminal_event_ids", []),
    }


def selfcheck(ctx: Mapping[str, Any]) -> list[lib.SelfCheckItem]:
    """M1 器械自检（metrics_contract@0 §六）：不成立 → UNDECIDABLE。"""
    client: lib.HttpClient = ctx["client"]
    db_path: str = ctx.get("db_path") or ""
    samples: Sequence[Mapping[str, Any]] = ctx.get("samples") or []
    expected_offset = ctx.get("expected_offset")
    expected_port = ctx.get("expected_port")
    items: list[lib.SelfCheckItem] = []

    if samples:
        first = samples[0]
        interrupt_id = str(first.get("interrupt_id") or "")
        found = 0
        if db_path and interrupt_id:
            try:
                found = lib.db_search(db_path, interrupt_id, str(first.get("session_id") or ""))
            except lib.ObservationUnavailable as exc:
                items.append(lib.selfcheck("interrupt_id_in_ledger", False, str(exc)))
                found = 0
        items.append(lib.selfcheck(
            "interrupt_id_in_ledger",
            found > 0,
            f"interrupt_id={interrupt_id} terminal_rows={len(first.get('terminal_event_ids') or [])} hits={found}",
        ))
        diff = abs(int(first.get("accepted_at_ms") or 0) - int(first.get("probe_wall_ms") or 0))
        items.append(lib.selfcheck(
            "accepted_at_ms_skew_le_5000ms",
            diff <= 5000,
            f"diff_ms={diff}",
        ))
        items.append(lib.selfcheck(
            "state_endpoint_hits_gt_0",
            int(first.get("state_hits") or 0) > 0,
            f"state_hits={first.get('state_hits')}",
        ))
    else:
        items.append(lib.selfcheck_unknown("interrupt_id_in_ledger", "无样本：观测动作未发生"))
        items.append(lib.selfcheck_unknown("accepted_at_ms_skew_le_5000ms", "无样本：观测动作未发生"))
        items.append(lib.selfcheck_unknown("state_endpoint_hits_gt_0", "无样本：观测动作未发生"))

    if client is not None:
        items.extend(lib.check_instance_consistency(client, expected_offset, expected_port))
    else:
        items.append(lib.selfcheck_unknown("instance_consistency", "无 client"))
    return items


def _judge(
    arm: str,
    samples: Sequence[Mapping[str, Any]],
    manifest: Mapping[str, Any],
    baseline: Mapping[str, Any],
) -> tuple[str, dict[str, Any]]:
    values = [float(s["m1_ms"]) for s in samples]
    p50 = lib.percentile(values, 50)
    p95 = lib.percentile(values, 95)
    terminal_ok = all(
        s.get("terminal_count") == 1 and s.get("post_terminal_events") == 0 for s in samples
    ) if arm in ("treatment", "adaptive", "fixed") else None
    additional_ok = bool(terminal_ok) if arm in ("treatment", "adaptive", "fixed") else True
    base_p50 = lib.manifest_value(baseline, "p50_ms", "p50", default=None)
    if base_p50 is None and isinstance(baseline.get("evidence"), Mapping):
        detail = baseline["evidence"].get("detail")
        if isinstance(detail, Mapping):
            base_p50 = detail.get("p50_ms")
    if base_p50 is None:
        value = baseline.get("value")
        if isinstance(value, (int, float)):
            base_p50 = value
    ratio_threshold = lib.manifest_value(manifest, "m1_ratio", "relative_threshold", default=None)
    judgement = "undecidable"
    detail: dict[str, Any] = {
        "p50_ms": p50,
        "p95_ms": p95,
        "p50_base_ms": base_p50,
        "m1_ratio": ratio_threshold,
        "additional_ok": additional_ok,
        "terminal_ok": terminal_ok,
    }
    if base_p50 and ratio_threshold is not None and p50 is not None:
        ratio = p50 / float(base_p50)
        detail["p50_ratio"] = ratio
        ok = (ratio <= float(ratio_threshold)) and additional_ok
        judgement = "met" if ok else "not_met"
    elif arm in ("treatment", "adaptive", "fixed") and terminal_ok is False:
        judgement = "not_met"
        detail["judgement_basis"] = "additional_assertions_failed"
    return judgement, detail


def build_plan(cfg: Mapping[str, Any], args: argparse.Namespace) -> dict[str, Any]:
    return {
        "metric": METRIC,
        "arm": args.arm,
        "trigger": "prompt injection → busy → POST /session/{id}/interrupt → 25ms poll state + DB window",
        "observation_surface": [
            "POST /session/{id}/interrupt (accepted_at_ms)",
            "GET /session/{id}/state (idle|terminal)",
            "sqlite: event count / max(appended_at_ms) / session.terminal rows",
        ],
        "w_ms": int(cfg.get("w_ms") or args.w_ms),
        "samples": int(cfg.get("samples") or args.samples),
        "poll_ms": POLL_MS,
        "additional_assertions_treatment_only": ["terminal_count == 1", "post_terminal_events == 0"],
        "note": "[UNMEASURED] 本包未跑 live；值须由执行方在隔离实例上产出。",
    }


def selfcheck_names() -> list[tuple[str, str]]:
    return [
        ("interrupt_id_in_ledger", "interrupt_id 可在 event 表 session.terminal 行检索"),
        ("accepted_at_ms_skew_le_5000ms", "accepted_at_ms 与探针墙钟差 ≤ 5000ms"),
        ("state_endpoint_hits_gt_0", "GET /session/{id}/state 命中数 > 0"),
        ("instance_offset", "实例 offset 与预期一致"),
        ("instance_http_port", "端口 owner / healthz.pid / ports.http 三源一致"),
        ("instance_not_shared_kernel", "目标不是共享核/桥"),
    ]


def run(args: argparse.Namespace) -> int:
    cfg = lib.load_config(args)
    wall = lib.make_wall(args)
    manifest = lib.load_json_file(cfg.get("manifest") or "")
    baseline = lib.load_json_file(cfg.get("baseline_json") or "")
    db_path = str(cfg.get("db") or "")
    w_ms = int(cfg.get("w_ms") or args.w_ms)
    samples_n = int(cfg.get("samples") or args.samples)

    if args.dry_run:
        print(json.dumps(lib.dry_run_payload(build_plan(cfg, args), lib.dry_selfcheck(selfcheck_names())), ensure_ascii=False, indent=2))
        return 0

    client = lib.HttpClient(str(cfg.get("base_url")), wall=wall)
    items: list[lib.SelfCheckItem] = []
    collected: list[dict[str, Any]] = []
    try:
        if not db_path:
            raise lib.ObservationUnavailable("--db 未提供：M1 共同端点需要 event 表外部读数")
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
        for index in range(samples_n):
            collected.append(collect_sample(client, db_path, wall, args.arm, w_ms, index))
            wall.progress(f"m1:sample_done:{index + 1}/{samples_n}")
    except (lib.WallExceeded, lib.ObservationTimeout, lib.ObservationUnavailable) as exc:
        result = lib.result_from_exception(METRIC, args.arm, exc, wall, items)
        result.evidence["samples_collected"] = len(collected)
        result.source_files = [db_path] if db_path else []
        result.source_fingerprint = lib.fingerprint_files(result.source_files)
        lib.emit_result(result, args.json_out)
        return 2 if result.status in ("BLOCKED", "TIMEOUT", "STALL") else 4

    items.extend(selfcheck({
        "client": client,
        "db_path": db_path,
        "samples": collected,
        "expected_offset": cfg.get("offset"),
        "expected_port": _port_of(cfg.get("base_url")),
    }))
    judgement, detail = _judge(args.arm, collected, manifest, baseline)
    sc_fail = lib.selfcheck_blocking(items)
    status = "UNDECIDABLE" if sc_fail else lib.status_from_judgement(judgement)
    reason = ""
    if sc_fail:
        reason = "instrument_selfcheck_not_established: " + ",".join(
            i.name for i in items if i.applicable and i.ok is not True
        )
    elif status == "FAIL":
        reason = "M1 judgement not_met: " + json.dumps(detail, ensure_ascii=False, sort_keys=True)

    result = lib.ProbeResult(
        metric=METRIC,
        arm=args.arm,
        status=status,
        reason=reason,
        value=detail.get("p50_ms"),
        unit="ms",
        samples_n=len(collected),
        window_ms=w_ms,
        judgement=judgement,
        source_files=[db_path],
        source_fingerprint=lib.fingerprint_files([db_path]),
        evidence={"detail": detail, "samples": collected[:5], "samples_total": len(collected)},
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
        from urllib.parse import urlparse
        parsed = urlparse(str(base_url))
        return parsed.port
    except (ValueError, TypeError):
        return None


# ---------------------------------------------------------------------------
# 红先证断言（供 redfirst.py 1:1 调用）
# ---------------------------------------------------------------------------


def assert_a_main_kernel_red(ev: Mapping[str, Any]) -> None:
    """RED 反事实：断言「处理臂 ≥ 基线」（健康证据下必为假 → AssertionError）。"""
    assert float(ev["p50_treat_ms"]) >= float(ev["p50_base_ms"]), (
        "counterfactual M1: treatment >= baseline expected to be false"
    )


def assert_a_main_kernel_green(ev: Mapping[str, Any]) -> None:
    """GREEN 正向：处理臂 < 基线且比值过 manifest 阈值。"""
    ratio = float(ev["p50_treat_ms"]) / float(ev["p50_base_ms"])
    assert ratio <= float(ev.get("m1_ratio", 0.9)), f"M1 must surpass: ratio={ratio}"


def assert_m1_additional_red(ev: Mapping[str, Any]) -> None:
    """RED 反事实：断言「允许 0/2 次终态 或 允许 post-terminal 事件」。"""
    assert int(ev["terminal_count"]) != 1 or int(ev["post_terminal_events"]) > 0, (
        "counterfactual M1-additional: terminal violation expected to be false"
    )


def assert_m1_additional_green(ev: Mapping[str, Any]) -> None:
    """GREEN 正向：终态恰好一次 + 无 post-terminal。"""
    assert int(ev["terminal_count"]) == 1, "terminal_count must be exactly 1"
    assert int(ev["post_terminal_events"]) == 0, "no post-terminal events allowed"


def main(argv: Sequence[str] | None = None) -> int:
    lib.configure_stdio()
    parser = lib.base_argparser("F701 M1 A_main_kernel probe", METRIC)
    args = parser.parse_args(argv)
    if args.selfcheck:
        print(json.dumps([i.as_dict() for i in lib.dry_selfcheck(selfcheck_names())], ensure_ascii=False, indent=2))
        return 0
    return run(args)


if __name__ == "__main__":
    sys.exit(main())
