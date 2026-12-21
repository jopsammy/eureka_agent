"""F701 A0-METER · M4 `crash_recovery` 探针（两臂不同注入对象，三分量）。

唯一依据：metrics_contract@0 §二 M4、execution_contract@0 §2.8/§4、spec §5.1/§5.5。

注入对象（写死，不按进程名匹配）：
  - 基线臂 `unique_opencode_executor`：被测隔离实例内唯一 opencode executor 进程，
    由实例 HTTP 端口 owner + 进程树根确定；owner 不唯一 → BLOCKED（不得注入）。
  - 处理臂 `one_of_n_aep_shards`：在 sessions_active > 0 的 shard 中取 shard_id 字典序最小者；
    kill 前记录 {shard_id, pid, sessions_active}。

三分量：affected_ratio / fail_closed / recovery_bounded（必须同时成立）。
隔离纪律：只用本实例隔离核/分片；禁止杀共享核/桥；注入前落协同锚点。

本文件只定义探针；不跑 live。live 经 tests/_harness/test_entry_adapter.py。
"""

from __future__ import annotations

import argparse
import json
import os
import secrets
import sys
from typing import Any, Mapping, Sequence
from urllib.parse import urlparse

import probe_lib as lib

METRIC = "crash_recovery"
RECOVERY_POLL_MS = 100
FAIL_CLOSED_CODES = {
    "EUREKA_SHARD_DOWN",
    "EUREKA_SESSION_TERMINAL",
    "EUREKA_SESSION_NOT_FOUND",
    "EUREKA_NOT_READY",
    "EUREKA_FENCING_STALE",
    "EUREKA_LEASE_HELD",
}


def _shards(health: Mapping[str, Any]) -> list[dict[str, Any]]:
    pool = health.get("pool")
    if not isinstance(pool, Mapping):
        return []
    return [dict(s) for s in (pool.get("shards") or []) if isinstance(s, Mapping)]


def resolve_target(
    client: lib.HttpClient,
    arm: str,
    expected_port: int | None,
    shared_pids: Sequence[int],
) -> dict[str, Any]:
    """按契约规则确定注入对象；不可判定 / 违规 → 抛 ObservationUnavailable（BLOCKED）。"""
    health = client.healthz()
    if arm == "baseline":
        if expected_port is None:
            raise lib.ObservationUnavailable("baseline arm requires --expected-port for unique executor")
        owners = sorted(lib.port_owner_pids(expected_port))
        if len(owners) != 1:
            raise lib.ObservationUnavailable(
                f"unique_opencode_executor not unique: port={expected_port} owners={owners}"
            )
        pid = owners[0]
        if pid in {int(p) for p in shared_pids}:
            raise lib.ObservationUnavailable(f"target pid={pid} is shared kernel/bridge; forbidden")
        return {
            "arm": "baseline",
            "injection_object": "unique_opencode_executor",
            "pid": pid,
            "shard_id": None,
            "sessions_active": None,
            "port_owner_pids": owners,
            "rule": "HTTP port owner + process-tree root; no process-name matching",
        }
    candidates = [
        s for s in _shards(health)
        if isinstance(s.get("pid"), int) and int(s.get("sessions_active") or 0) > 0
    ]
    if not candidates:
        raise lib.ObservationUnavailable("no AEP shard with sessions_active > 0")
    candidates.sort(key=lambda s: str(s.get("shard_id")))
    victim = candidates[0]
    pid = int(victim["pid"])
    if pid in {int(p) for p in shared_pids}:
        raise lib.ObservationUnavailable(f"target pid={pid} is shared kernel/bridge; forbidden")
    return {
        "arm": "treatment",
        "injection_object": "one_of_n_aep_shards",
        "pid": pid,
        "shard_id": victim.get("shard_id"),
        "sessions_active": int(victim.get("sessions_active") or 0),
        "rss_bytes": victim.get("rss_bytes"),
        "rule": "lexicographically smallest shard_id among sessions_active > 0",
        "candidate_shards": [
            {"shard_id": s.get("shard_id"), "pid": s.get("pid"), "sessions_active": s.get("sessions_active")}
            for s in candidates
        ],
    }


def list_sessions(client: lib.HttpClient, page_limit: int = 200) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    cursor: Any = None
    for _ in range(50):
        params: dict[str, Any] = {"limit": page_limit}
        if cursor:
            params["cursor"] = cursor
        res = client.get("/session", params=params)
        if res.status != 200 or not isinstance(res.body, Mapping):
            raise lib.ObservationUnavailable(f"session_list_unreadable status={res.status}")
        batch = [dict(s) for s in (res.body.get("sessions") or []) if isinstance(s, Mapping)]
        out.extend(batch)
        cursor = res.body.get("next_cursor")
        if not cursor or not batch:
            break
    return out


def session_states(client: lib.HttpClient, session_ids: Sequence[str]) -> dict[str, dict[str, Any]]:
    states: dict[str, dict[str, Any]] = {}
    for sid in session_ids:
        res = client.get(f"/session/{sid}/state")
        if res.status == 200 and isinstance(res.body, Mapping):
            states[sid] = dict(res.body)
        else:
            states[sid] = {"session_id": sid, "state": None, "http_status": res.status, "code": res.code()}
    return states


def collect_affected(
    client: lib.HttpClient,
    target: Mapping[str, Any],
) -> dict[str, Any]:
    sessions = list_sessions(client)
    target_pid = target.get("pid")
    target_shard = target.get("shard_id")
    states = session_states(client, [str(s.get("session_id")) for s in sessions if s.get("session_id")])
    matching: list[str] = []
    active_total = 0
    for sid, state in states.items():
        if state.get("state") in ("busy", "idle"):
            active_total += 1
        if target_pid is not None and state.get("executor_pid") == target_pid:
            matching.append(sid)
        elif target_shard is not None and state.get("executor_shard_id") == target_shard:
            matching.append(sid)
    if target.get("injection_object") == "one_of_n_aep_shards" and target.get("sessions_active"):
        carried = int(target.get("sessions_active"))
    else:
        carried = int(active_total)
    return {
        "sessions_total": len(sessions),
        "active_total": active_total,
        "affected_session_ids": sorted(matching),
        "carried_active_sessions": carried,
    }


def probe_fail_closed(
    client: lib.HttpClient,
    session_ids: Sequence[str],
) -> dict[str, Any]:
    """受影响 session 的请求必须 409/503 + 机器可读错误码；静默成功 = fail_closed 失败。"""
    observations: list[dict[str, Any]] = []
    ok = True
    for sid in session_ids:
        res = client.post(f"/session/{sid}/prompt", {
            "message_id": "msg_" + secrets.token_hex(12),
            "text": "[f701-m4] fail-closed probe",
            "parts": None,
            "delivery": "queue",
            "agent": None,
            "model": None,
        })
        code = res.code()
        closed = res.status in (409, 503) and code in FAIL_CLOSED_CODES
        ok = ok and closed
        observations.append({
            "session_id": sid,
            "http_status": res.status,
            "code": code,
            "fail_closed": closed,
        })
    return {"ok": bool(session_ids) and ok, "observations": observations}


def probe_recovery(
    client: lib.HttpClient,
    wall: lib.Wall,
    db_path: str,
    affected: Sequence[str],
    deadline_ms: int,
) -> dict[str, Any]:
    """有界恢复：/healthz 可达；受影响 session 进入终态/迁移；账本可重建；无越界丢失。"""
    started = lib.monotonic_ms()
    health_ok = False
    health_503 = False
    final_states: dict[str, Any] = {}
    while True:
        wall.check()
        wall.progress("m4:recovery_poll")
        try:
            res = client.get("/healthz")
            health_ok = res.status == 200
            health_503 = res.status == 503
        except lib.ObservationUnavailable:
            health_ok = False
            health_503 = False
        states = session_states(client, affected)
        final_states = states
        if affected and all(st.get("state") in ("terminal", "idle") for st in states.values()):
            if health_ok or health_503:
                break
        if not affected and (health_ok or health_503):
            break
        if lib.monotonic_ms() - started >= deadline_ms:
            break
        wall.sleep(RECOVERY_POLL_MS / 1000.0)

    ledger_ok = True
    missing_sessions: list[str] = []
    seq_gaps: list[str] = []
    terminal_rows: dict[str, int] = {}
    for sid in affected:
        if not db_path:
            ledger_ok = False
            break
        try:
            stats = lib.db_stats(db_path, sid)
            if stats["count"] <= 0:
                missing_sessions.append(sid)
                ledger_ok = False
                continue
            seqs = lib.db_seq_list(db_path, sid)
            if seqs and not lib.seq_is_gapless(seqs):
                seq_gaps.append(sid)
                ledger_ok = False
            terminal_rows[sid] = int(stats.get("terminal_count") or 0)
        except lib.ObservationUnavailable:
            ledger_ok = False
            break
    recovered = all(st.get("state") in ("terminal", "idle") for st in final_states.values()) if affected else True
    bounded = (health_ok or health_503) and recovered
    return {
        "healthz_reachable": health_ok,
        "healthz_503_expected": health_503,
        "recovered_within_deadline": bool(recovered),
        "bounded": bool(bounded and ledger_ok and not missing_sessions and not seq_gaps),
        "ledger_reconstructable": bool(ledger_ok),
        "missing_sessions": missing_sessions,
        "seq_gaps": seq_gaps,
        "terminal_rows": terminal_rows,
        "final_states": final_states,
        "elapsed_ms": lib.monotonic_ms() - started,
        "deadline_ms": int(deadline_ms),
    }


def selfcheck(ctx: Mapping[str, Any]) -> list[lib.SelfCheckItem]:
    """M4 器械自检（metrics_contract@0 §六）。"""
    target = ctx.get("target") or {}
    before = ctx.get("before") or {}
    after = ctx.get("after") or {}
    health = ctx.get("health_before") or {}
    db_path = str(ctx.get("db_path") or "")
    shared = {int(p) for p in (ctx.get("shared_pids") or [])}
    pid = target.get("pid")
    shard_pids = {int(s.get("pid")) for s in (health.get("pool") or {}).get("shards", []) if isinstance(s.get("pid"), int)} if isinstance(health.get("pool"), Mapping) else set()
    items: list[lib.SelfCheckItem] = []
    if target.get("injection_object") == "one_of_n_aep_shards":
        in_list = pid in shard_pids
    else:
        in_list = bool(pid) and pid in set(target.get("port_owner_pids") or [])
    items.append(lib.selfcheck(
        "killed_pid_belongs_to_target_object",
        bool(in_list),
        f"object={target.get('injection_object')} pid={pid} shard_pids={sorted(shard_pids)}",
    ))
    items.append(lib.selfcheck(
        "killed_pid_not_shared_kernel",
        bool(pid) and int(pid) not in shared,
        f"pid={pid} shared_pids={sorted(shared)}",
    ))
    carried = int(before.get("carried_active_sessions") or 0)
    items.append(lib.selfcheck(
        "active_sessions_gt_0_before_kill",
        carried > 0,
        f"carried_active_sessions={carried}",
    ))
    items.append(lib.selfcheck(
        "healthz_reachable_or_503_after_kill",
        bool(after.get("healthz_reachable") or after.get("healthz_503_expected")),
        f"reachable={after.get('healthz_reachable')} 503={after.get('healthz_503_expected')}",
    ))
    recovery_hits = 0
    if db_path:
        for sid in before.get("affected_session_ids") or []:
            try:
                if int(lib.db_stats(db_path, sid).get("terminal_count") or 0) > 0:
                    recovery_hits += 1
                elif lib.db_search(db_path, "failed", sid) > 0:
                    recovery_hits += 1
            except lib.ObservationUnavailable:
                pass
    items.append(lib.selfcheck(
        "recovery_event_in_ledger",
        recovery_hits > 0 or not (before.get("affected_session_ids") or []),
        f"affected={len(before.get('affected_session_ids') or [])} ledger_hits={recovery_hits}",
    ))
    return items


def _judge(
    arm: str,
    before: Mapping[str, Any],
    fail_closed: Mapping[str, Any],
    recovery: Mapping[str, Any],
    baseline: Mapping[str, Any],
) -> tuple[str, dict[str, Any]]:
    affected = len(before.get("affected_session_ids") or [])
    total_sessions = int(before.get("sessions_total") or 0)
    carried = int(before.get("carried_active_sessions") or 0)
    # 分母必须是「种子集合总数」（本 case 内 GET /session 列表即种子集合）；
    # 否则分子（victim 分片受影响会话）与分母（victim 分片活跃数）同源，处理臂恒 ≈1.0。
    affected_ratio = (affected / total_sessions) if total_sessions > 0 else None
    base_ratio = lib.manifest_value(baseline, "affected_ratio", default=None)
    if base_ratio is None and isinstance(baseline.get("evidence"), Mapping):
        detail = baseline["evidence"].get("detail")
        if isinstance(detail, Mapping):
            base_ratio = detail.get("affected_ratio")
    if base_ratio is None and isinstance(baseline.get("value"), Mapping):
        base_ratio = baseline["value"].get("affected_ratio")
    detail = {
        "affected_ratio": affected_ratio,
        "affected_sessions": affected,
        "total_sessions": total_sessions,
        "carried_active_sessions": carried,
        "victim_active_sessions": carried,
        "affected_ratio_base": base_ratio,
        "fail_closed": bool(fail_closed.get("ok")),
        "recovery_bounded": bool(recovery.get("bounded")),
        "recovery": recovery,
    }
    if affected_ratio is None:
        detail["judgement_basis"] = "total_sessions_zero"
        return "undecidable", detail
    if not fail_closed.get("ok") or not recovery.get("bounded"):
        return "not_met", detail
    if base_ratio is None:
        detail["judgement_basis"] = "baseline_ratio_absent"
        return "undecidable", detail
    ok = float(affected_ratio) <= float(base_ratio)
    return ("met" if ok else "not_met"), detail


def _port_of(base_url: Any) -> int | None:
    if not base_url:
        return None
    try:
        return urlparse(str(base_url)).port
    except (ValueError, TypeError):
        return None


def build_plan(cfg: Mapping[str, Any], args: argparse.Namespace) -> dict[str, Any]:
    return {
        "metric": METRIC,
        "arm": args.arm,
        "injection_object": "unique_opencode_executor" if args.arm == "baseline" else "one_of_n_aep_shards",
        "expected_port": _port_of(cfg.get("base_url")),
        "recovery_poll_ms": RECOVERY_POLL_MS,
        "recovery_deadline_ms": int(args.recovery_deadline_ms),
        "components": [
            "affected_ratio",
            "fail_closed",
            "recovery_bounded",
            "affected_ratio = affected_sessions / total_sessions（分母=种子集合总数，非 victim 分片活跃数）",
        ],
        "observation_surface": [
            "GET /healthz.pool.shards[]",
            "GET /session?state=terminal",
            "GET /session/{id}/state",
            "HTTP 409/503 + machine-readable code",
            "sqlite: event seq continuity + session.terminal rows",
            "denominator: GET /session 列表总数（本 case 种子集合）；victim.active_sessions 仅用于 kill 自检",
        ],
        "isolation": "本实例隔离核/分片；禁止杀共享核/桥；注入前落协同锚点",
        "note": "[UNMEASURED] 本包未跑 live；值须由执行方在隔离实例上产出。",
    }


def selfcheck_names() -> list[tuple[str, str]]:
    return [
        ("killed_pid_belongs_to_target_object", "被杀 pid 属于 shard 列表 / 端口 owner（非按名匹配）"),
        ("killed_pid_not_shared_kernel", "被杀 pid 不属于共享核/桥"),
        ("active_sessions_gt_0_before_kill", "kill 前 victim.active_sessions > 0"),
        ("healthz_reachable_or_503_after_kill", "kill 后 /healthz 可达或按预期 503"),
        ("recovery_event_in_ledger", "恢复事件（terminal/recovered）可在账本检索"),
        ("coordination_anchor_present", "注入前已落协同锚点"),
    ]


def run(args: argparse.Namespace) -> int:
    cfg = lib.load_config(args)
    wall = lib.make_wall(args)
    baseline = lib.load_json_file(cfg.get("baseline_json") or "")
    db_path = str(cfg.get("db") or "")
    expected_port = _port_of(cfg.get("base_url"))
    shared_pids = [int(x) for x in (args.shared_pid or [])]

    if args.dry_run:
        print(json.dumps(lib.dry_run_payload(build_plan(cfg, args), lib.dry_selfcheck(selfcheck_names())), ensure_ascii=False, indent=2))
        return 0

    client = lib.HttpClient(str(cfg.get("base_url")), wall=wall)
    items: list[lib.SelfCheckItem] = []
    try:
        items.extend(lib.check_instance_consistency(client, cfg.get("offset"), expected_port, shared_pids))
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
        anchor_ok = False
        anchor_detail = "coordination anchor not provided"
        if args.coordination_anchor:
            anchor_ok = os.path.isfile(args.coordination_anchor) and os.path.getsize(args.coordination_anchor) > 0
            anchor_detail = args.coordination_anchor
        items.append(lib.selfcheck("coordination_anchor_present", anchor_ok, anchor_detail))
        if not anchor_ok:
            blocked = lib.ProbeResult(
                metric=METRIC, arm=args.arm, status="BLOCKED",
                reason="coordination_anchor_missing: 注入前必须落协同锚点（AGENTS §4.15 / metrics_contract §二 M4）",
                selfcheck=[i.as_dict() for i in items], wall=wall.as_dict(), unmeasured=True,
            )
            lib.emit_result(blocked, args.json_out)
            return 2
        if not args.allow_kill:
            blocked = lib.ProbeResult(
                metric=METRIC, arm=args.arm, status="BLOCKED",
                reason="kill_not_authorized: 需显式 --allow-kill 且已过人类授权",
                selfcheck=[i.as_dict() for i in items], wall=wall.as_dict(), unmeasured=True,
            )
            lib.emit_result(blocked, args.json_out)
            return 2

        health_before = client.healthz()
        target = resolve_target(client, args.arm, expected_port, shared_pids)
        before = collect_affected(client, target)
        items.append(lib.selfcheck(
            "active_sessions_gt_0_before_kill",
            int(before.get("carried_active_sessions") or 0) > 0,
            f"carried={before.get('carried_active_sessions')}",
        ))
        if lib.selfcheck_blocking(items):
            blocked = lib.ProbeResult(
                metric=METRIC, arm=args.arm, status="BLOCKED",
                reason="prekill_selfcheck_failed: " + ",".join(
                    i.name for i in items if i.applicable and i.ok is not True
                ),
                evidence={"target": target, "before": before},
                selfcheck=[i.as_dict() for i in items], wall=wall.as_dict(), unmeasured=True,
            )
            lib.emit_result(blocked, args.json_out)
            return 2

        wall.begin_step("m4_kill")
        kill_result = lib.kill_pid(int(target["pid"]), hard=args.hard_kill)
        wall.end_step()
        if not kill_result.get("ok"):
            raise lib.ObservationUnavailable(f"kill_not_executed: {kill_result}")
        wall.begin_step("m4_fail_closed")
        fail_closed = probe_fail_closed(client, before.get("affected_session_ids") or [])
        wall.end_step()
        wall.begin_step("m4_recovery")
        recovery = probe_recovery(
            client, wall, db_path,
            before.get("affected_session_ids") or [],
            int(args.recovery_deadline_ms),
        )
        wall.end_step()
        after = {"healthz_reachable": recovery.get("healthz_reachable"), "healthz_503_expected": recovery.get("healthz_503_expected")}
    except (lib.WallExceeded, lib.ObservationTimeout, lib.ObservationUnavailable) as exc:
        result = lib.result_from_exception(METRIC, args.arm, exc, wall, items)
        lib.emit_result(result, args.json_out)
        return 2 if result.status in ("BLOCKED", "TIMEOUT", "STALL") else 4

    items.extend(selfcheck({
        "target": target,
        "before": before,
        "after": after,
        "health_before": health_before,
        "db_path": db_path,
        "shared_pids": shared_pids,
    }))
    judgement, detail = _judge(args.arm, before, fail_closed, recovery, baseline)
    sc_fail = lib.selfcheck_blocking(items)
    status = "UNDECIDABLE" if sc_fail else lib.status_from_judgement(judgement)
    reason = ""
    if sc_fail:
        reason = "instrument_selfcheck_not_established: " + ",".join(i.name for i in items if i.applicable and i.ok is not True)
    elif status == "FAIL":
        reason = "M4 judgement not_met: " + json.dumps(
            {k: detail[k] for k in ("affected_ratio", "total_sessions", "affected_ratio_base", "fail_closed", "recovery_bounded")},
            ensure_ascii=False, sort_keys=True,
        )

    result = lib.ProbeResult(
        metric=METRIC,
        arm=args.arm,
        status=status,
        reason=reason,
        value={
            "affected_ratio": detail.get("affected_ratio"),
            "affected_sessions": detail.get("affected_sessions"),
            "total_sessions": detail.get("total_sessions"),
            "fail_closed": detail.get("fail_closed"),
            "recovery_bounded": detail.get("recovery_bounded"),
        },
        unit="ratio",
        # samples_n = 种子集合总数（ratio 的分母）；total_sessions=0 时回退到受影响会话数
        samples_n=(int(detail.get("total_sessions") or 0) or len(before.get("affected_session_ids") or [])),
        window_ms=int(args.recovery_deadline_ms),
        judgement=judgement,
        source_files=[db_path] if db_path else [],
        source_fingerprint=lib.fingerprint_files([db_path] if db_path else []),
        evidence={
            "detail": detail,
            "target": target,
            "before": before,
            "kill": kill_result,
            "fail_closed": fail_closed,
            "recovery": recovery,
        },
        selfcheck=[i.as_dict() for i in items],
        wall=wall.as_dict(),
        unmeasured=False,
    )
    lib.emit_result(result, args.json_out)
    return 0 if status == "PASS" else (1 if status == "FAIL" else 4)


# ---------------------------------------------------------------------------
# 红先证断言（供 redfirst.py 1:1 调用）
# ---------------------------------------------------------------------------


def assert_crash_recovery_red(ev: Mapping[str, Any]) -> None:
    """RED 反事实：断言「崩溃后仍报告就绪」或「受影响比例更大」。"""
    assert bool(ev["silent_ready_after_crash"]) or (
        float(ev["affected_ratio_treat"]) > float(ev["affected_ratio_base"])
    ), "counterfactual M4: silent-ready / larger blast radius expected to be false"


def assert_crash_recovery_green(ev: Mapping[str, Any]) -> None:
    """GREEN 正向：fail-closed + 有界恢复 + 受影响比例不更大。"""
    assert bool(ev["fail_closed"]), "fail_closed must hold"
    assert bool(ev["recovery_bounded"]), "recovery must be bounded"
    assert float(ev["affected_ratio_treat"]) <= float(ev["affected_ratio_base"]), "blast radius must not grow"


def main(argv: Sequence[str] | None = None) -> int:
    lib.configure_stdio()
    parser = lib.base_argparser("F701 M4 crash_recovery probe", METRIC)
    parser.add_argument("--allow-kill", action="store_true", help="显式授权注入（kill）；缺省拒绝")
    parser.add_argument("--hard-kill", action="store_true", help="使用 hard kill（默认 terminate）")
    parser.add_argument("--coordination-anchor", default="", help="注入前协同锚点文件路径（必须存在且非空）")
    parser.add_argument("--shared-pid", type=int, action="append", default=[], help="共享核/桥 PID（禁止注入）")
    parser.add_argument("--recovery-deadline-ms", type=int, default=30000, help="有界恢复上限（≤ step wall）")
    args = parser.parse_args(argv)
    if args.selfcheck:
        print(json.dumps([i.as_dict() for i in lib.dry_selfcheck(selfcheck_names())], ensure_ascii=False, indent=2))
        return 0
    return run(args)


if __name__ == "__main__":
    sys.exit(main())
