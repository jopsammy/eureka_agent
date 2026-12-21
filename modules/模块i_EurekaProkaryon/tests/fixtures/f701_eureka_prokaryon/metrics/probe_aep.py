"""F701 A0-METER · AEP 探针（AEP-1..5 + scale_events + migration）。

唯一依据：metrics_contract@0 §二（aep_* 子指标）、execution_contract@0 §2.10/§四/§五、
spec §5.4/§5.5。

证据面（全部外部）：
  - GET  /aep/leases           → active lease 数 / fencing_token
  - POST /aep/drain/{id}       → drain / handoff（AEP-2 / AEP-5）
  - POST /aep/shards/scale     → n_target 设定（AEP-4）
  - GET  /aep/scale-events     → 扩缩事件流（scale_events / migration）
  - GET  /healthz              → pool min/max/n_target、counters、shards
  - sqlite（只读）              → event.seq 连续性 / session.terminal

AEP-1..5 是**不变量键**（不并入 metrics）；aep_* 是 metrics 子项。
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

AEP_KEYS = ("AEP-1", "AEP-2", "AEP-3", "AEP-4", "AEP-5")
AEP_METRIC_KEYS = ("aep_scale_events", "aep_migration", "aep_oom", "aep_split_brain")
ALL_KEYS = AEP_KEYS + AEP_METRIC_KEYS


def _as_list(body: Any, keys: Sequence[str]) -> list[dict[str, Any]] | None:
    if isinstance(body, list):
        return [dict(x) for x in body if isinstance(x, Mapping)]
    if isinstance(body, Mapping):
        for key in keys:
            value = body.get(key)
            if isinstance(value, list):
                return [dict(x) for x in value if isinstance(x, Mapping)]
    return None


def fetch_leases(client: lib.HttpClient) -> list[dict[str, Any]]:
    res = client.get("/aep/leases")
    if res.status != 200:
        raise lib.ObservationUnavailable(f"aep_leases_unreadable status={res.status}")
    leases = _as_list(res.body, ("leases", "items", "data"))
    if leases is None:
        raise lib.ObservationUnavailable("aep_leases_shape_unexpected")
    return leases


def fetch_scale_events(client: lib.HttpClient) -> list[dict[str, Any]]:
    res = client.get("/aep/scale-events")
    if res.status != 200:
        raise lib.ObservationUnavailable(f"aep_scale_events_unreadable status={res.status}")
    events = _as_list(res.body, ("events", "scale_events", "items", "data"))
    if events is None:
        raise lib.ObservationUnavailable("aep_scale_events_shape_unexpected")
    return events


def _active_by_session(leases: Sequence[Mapping[str, Any]]) -> dict[str, int]:
    out: dict[str, int] = {}
    for lease in leases:
        if lease.get("state") != "active":
            continue
        sid = str(lease.get("session_id"))
        out[sid] = out.get(sid, 0) + 1
    return out


def check_aep1(client: lib.HttpClient) -> dict[str, Any]:
    leases = fetch_leases(client)
    active = _active_by_session(leases)
    max_active = max(active.values(), default=0)
    return {
        "key": "AEP-1",
        "status": "PASS" if max_active <= 1 else "FAIL",
        "reason": "" if max_active <= 1 else f"more than one active executor: max_active={max_active}",
        "judgement": "met" if max_active <= 1 else "not_met",
        "evidence": {"lease_count": len(leases), "max_active_per_session": max_active, "sessions": len(active)},
    }


def check_aep2(
    client: lib.HttpClient,
    wall: lib.Wall,
    session_ids: Sequence[str],
    allow_mutations: bool,
) -> dict[str, Any]:
    ids = [str(s) for s in session_ids if s]
    if not ids:
        return {
            "key": "AEP-2", "status": "UNDECIDABLE",
            "reason": "no_session_ids: 需 --session-ids（缩容前活跃 session）",
            "judgement": "undecidable", "evidence": {},
        }
    if not allow_mutations:
        return {
            "key": "AEP-2", "status": "UNDECIDABLE",
            "reason": "drain_not_authorized: 需 --allow-mutations",
            "judgement": "undecidable", "evidence": {"session_ids": ids},
        }
    before = {}
    for sid in ids:
        res = client.get(f"/session/{sid}/state")
        before[sid] = res.body if res.status == 200 and isinstance(res.body, Mapping) else {"http_status": res.status}
    drains: list[dict[str, Any]] = []
    for sid in ids:
        wall.check()
        wall.progress(f"aep2:drain:{sid}")
        res = client.post(f"/aep/drain/{sid}", {})
        drains.append({"session_id": sid, "http_status": res.status, "code": res.code()})
    wall.sleep(0.5)
    after = {}
    survivors = 0
    for sid in ids:
        res = client.get(f"/session/{sid}/state")
        body = res.body if res.status == 200 and isinstance(res.body, Mapping) else None
        after[sid] = body or {"http_status": res.status, "code": res.code()}
        if res.status == 200 and body is not None and body.get("state") in ("idle", "busy", "terminal"):
            survivors += 1
    ok = survivors == len(ids)
    return {
        "key": "AEP-2",
        "status": "PASS" if ok else "FAIL",
        "reason": "" if ok else f"shrink lost sessions: survivors={survivors}/{len(ids)}",
        "judgement": "met" if ok else "not_met",
        "evidence": {"before": before, "after": after, "drains": drains, "survivors": survivors, "total": len(ids)},
    }


def check_aep3(
    client: lib.HttpClient,
    wall: lib.Wall,
    session_ids: Sequence[str],
    allow_mutations: bool,
    gateway_url: str = "",
) -> dict[str, Any]:
    leases_before = fetch_leases(client)
    active = _active_by_session(leases_before)
    dual_active = sum(1 for count in active.values() if count > 1)
    counters = (client.healthz().get("counters") or {})
    conflicts_before = counters.get("lease_conflicts_total")
    conflict_codes: list[str] = []
    injected = False
    token = os.environ.get("EUREKA_PROKARYON_WRITE_TOKEN", "")
    # 观测接线（不改判据）：``/internal/lease/acquire`` 只存在于 gateway；默认沿用
    # cfg.base_url（向后兼容），显式 --gateway-url 时打到 gateway 绝对 URL。
    acquire_path = (str(gateway_url).rstrip("/") + "/internal/lease/acquire"
                    if str(gateway_url).strip() else "/internal/lease/acquire")
    if allow_mutations and token and session_ids:
        sid = str(session_ids[0])
        injected = True
        for _ in range(2):
            wall.check()
            wall.progress("aep3:concurrent_acquire")
            res = client.request(
                "POST", acquire_path,
                body={"session_id": sid, "executor_id": "f701-probe", "shard_id": "probe-shard"},
                headers={"x-prokaryon-write-token": token},
            )
            if res.code():
                conflict_codes.append(str(res.code()))
        leases_after = fetch_leases(client)
        dual_active = max(dual_active, sum(1 for c in _active_by_session(leases_after).values() if c > 1))
        counters_after = (client.healthz().get("counters") or {})
        conflicts_after = counters_after.get("lease_conflicts_total")
    else:
        conflicts_after = conflicts_before
    explicit_failure = bool(conflict_codes) and all(
        code in ("EUREKA_FENCING_STALE", "EUREKA_LEASE_HELD") for code in conflict_codes
    ) if injected else False
    if not injected:
        return {
            "key": "AEP-3", "status": "UNDECIDABLE",
            "reason": "concurrent_preemption_not_injected: 需 --allow-mutations + EUREKA_PROKARYON_WRITE_TOKEN",
            "judgement": "undecidable",
            "evidence": {"dual_active": dual_active, "conflicts_before": conflicts_before},
        }
    ok = dual_active == 0 and explicit_failure
    return {
        "key": "AEP-3",
        "status": "PASS" if ok else "FAIL",
        "reason": "" if ok else f"split-brain/explicit-failure violated: dual_active={dual_active} codes={conflict_codes}",
        "judgement": "met" if ok else "not_met",
        "evidence": {
            "dual_active": dual_active,
            "conflict_codes": conflict_codes,
            "conflicts_before": conflicts_before,
            "conflicts_after": conflicts_after,
        },
    }


def check_aep4(client: lib.HttpClient, wall: lib.Wall, allow_mutations: bool) -> dict[str, Any]:
    health = client.healthz()
    pool = health.get("pool") if isinstance(health.get("pool"), Mapping) else {}
    minimum = pool.get("min_shards")
    maximum = pool.get("max_shards")
    n_before = pool.get("n_target")
    if not isinstance(minimum, int) or not isinstance(maximum, int):
        return {
            "key": "AEP-4", "status": "UNDECIDABLE",
            "reason": "pool_min_max_unobservable",
            "judgement": "undecidable", "evidence": {"pool": dict(pool)},
        }
    if not allow_mutations:
        return {
            "key": "AEP-4", "status": "UNDECIDABLE",
            "reason": "scale_not_authorized: 需 --allow-mutations",
            "judgement": "undecidable",
            "evidence": {"min_shards": minimum, "max_shards": maximum, "n_target": n_before},
        }
    attempts: list[dict[str, Any]] = []
    all_ok = True
    for label, target in (("over_max", maximum + 1), ("under_min", max(0, minimum - 1))):
        wall.check()
        wall.progress(f"aep4:scale:{label}")
        res = client.post("/aep/shards/scale", {"n_target": target})
        after = client.healthz()
        pool_after = after.get("pool") if isinstance(after.get("pool"), Mapping) else {}
        n_after = pool_after.get("n_target")
        oom = res.status >= 500 or not after.get("ok", True)
        within = isinstance(n_after, int) and minimum <= n_after <= maximum
        all_ok = all_ok and within and not oom
        attempts.append({
            "label": label, "requested": target, "http_status": res.status,
            "n_target_after": n_after, "within_bounds": within, "oom": oom,
        })
    return {
        "key": "AEP-4",
        "status": "PASS" if all_ok else "FAIL",
        "reason": "" if all_ok else "oom_guard_violation",
        "judgement": "met" if all_ok else "not_met",
        "evidence": {"min_shards": minimum, "max_shards": maximum, "n_target_before": n_before, "attempts": attempts},
    }


def check_aep5(
    client: lib.HttpClient,
    wall: lib.Wall,
    db_path: str,
    session_ids: Sequence[str],
    allow_mutations: bool,
) -> dict[str, Any]:
    ids = [str(s) for s in session_ids if s]
    if not ids:
        return {
            "key": "AEP-5", "status": "UNDECIDABLE",
            "reason": "no_session_ids: 未发生任何迁移（记 N/A 而非 0 分）",
            "judgement": "undecidable", "evidence": {"migration_occurred": False},
        }
    if not allow_mutations:
        return {
            "key": "AEP-5", "status": "UNDECIDABLE",
            "reason": "drain_not_authorized: 需 --allow-mutations",
            "judgement": "undecidable", "evidence": {"session_ids": ids},
        }
    sid = ids[0]
    first = client.post(f"/aep/drain/{sid}", {})
    second = client.post(f"/aep/drain/{sid}", {})
    wall.sleep(0.5)
    leases = fetch_leases(client)
    token = None
    for lease in leases:
        if str(lease.get("session_id")) == sid:
            token = lease.get("fencing_token")
    seqs: list[int] = []
    seq_ok = True
    if db_path:
        try:
            seqs = lib.db_seq_list(db_path, sid)
            seq_ok = bool(seqs) and lib.seq_is_gapless(seqs)
        except lib.ObservationUnavailable:
            seq_ok = False
    idempotent = (first.status, first.code()) == (second.status, second.code())
    completed = first.status in (200, 202) and second.status in (200, 202)
    ok = idempotent and completed and seq_ok
    return {
        "key": "AEP-5",
        "status": "PASS" if ok else "FAIL",
        "reason": "" if ok else f"migration_not_idempotent_or_seq_gap: first={first.status} second={second.status} seq_ok={seq_ok}",
        "judgement": "met" if ok else "not_met",
        "evidence": {
            "first": first.as_dict(), "second": second.as_dict(),
            "fencing_token": token, "seqs": seqs, "seq_gapless": seq_ok,
            "migration_occurred": True,
        },
    }


def check_scale_events(
    client: lib.HttpClient,
    manifest: Mapping[str, Any],
    cooldown_ms: int,
) -> dict[str, Any]:
    health = client.healthz()
    counters = health.get("counters") if isinstance(health.get("counters"), Mapping) else {}
    scale_total = counters.get("scale_events_total")
    events = fetch_scale_events(client)
    thrash = 0
    ordered = sorted(events, key=lambda e: int(e.get("ts_ms") or 0))
    for prev, cur in zip(ordered, ordered[1:]):
        p_from, p_to = int(prev.get("from_n") or 0), int(prev.get("to_n") or 0)
        c_from, c_to = int(cur.get("from_n") or 0), int(cur.get("to_n") or 0)
        p_dir = (p_to > p_from) - (p_to < p_from)
        c_dir = (c_to > c_from) - (c_to < c_from)
        delta_ms = int(cur.get("ts_ms") or 0) - int(prev.get("ts_ms") or 0)
        if p_dir != 0 and c_dir != 0 and p_dir != c_dir and 0 <= delta_ms <= int(cooldown_ms):
            thrash += 1
    thrash_max = lib.manifest_value(manifest, "thrash_max", "scale_thrash_max", default=None)
    observable = isinstance(scale_total, int)
    if not observable:
        return {
            "key": "aep_scale_events", "status": "UNDECIDABLE",
            "reason": "scale_events_counter_unobservable",
            "judgement": "undecidable", "evidence": {"events": len(events)},
        }
    if thrash_max is None:
        return {
            "key": "aep_scale_events", "status": "UNDECIDABLE",
            "reason": "thrash_threshold_absent_manifest",
            "judgement": "undecidable",
            "evidence": {"scale_events_total": scale_total, "stream_events": len(events), "thrash": thrash},
        }
    ok = thrash <= int(thrash_max)
    return {
        "key": "aep_scale_events",
        "status": "PASS" if ok else "FAIL",
        "reason": "" if ok else f"thrash={thrash} > thrash_max={thrash_max}",
        "judgement": "met" if ok else "not_met",
        "evidence": {
            "scale_events_total": scale_total,
            "stream_events": len(events),
            "thrash": thrash,
            "thrash_max": thrash_max,
            "cooldown_ms": cooldown_ms,
        },
    }


def check_migration(
    client: lib.HttpClient,
    db_path: str,
    session_ids: Sequence[str],
) -> dict[str, Any]:
    health = client.healthz()
    counters = health.get("counters") if isinstance(health.get("counters"), Mapping) else {}
    migrations_total = counters.get("migrations_total")
    events = fetch_scale_events(client)
    migrated: list[str] = [str(s) for s in session_ids if s]
    if not migrated:
        migration_events = [e for e in events if int(e.get("migration_count") or 0) > 0]
        if migration_events:
            return {
                "key": "aep_migration", "status": "UNDECIDABLE",
                "reason": "migrated_session_ids_required: 已观测迁移事件但未提供 session_ids",
                "judgement": "undecidable",
                "evidence": {"migrations_total": migrations_total, "migration_events": len(migration_events)},
            }
        if not migration_events:
            return {
                "key": "aep_migration", "status": "UNDECIDABLE",
                "reason": "no_migration_occurred: 记 N/A 而非 0 分",
                "judgement": "undecidable",
                "evidence": {"migrations_total": migrations_total},
            }
    if not db_path:
        return {
            "key": "aep_migration", "status": "UNDECIDABLE",
            "reason": "db_not_provided",
            "judgement": "undecidable", "evidence": {"migrations_total": migrations_total},
        }
    rows: list[dict[str, Any]] = []
    ok = True
    for sid in migrated:
        try:
            seqs = lib.db_seq_list(db_path, sid)
        except lib.ObservationUnavailable:
            return {
                "key": "aep_migration", "status": "UNDECIDABLE",
                "reason": "db_unreadable", "judgement": "undecidable", "evidence": {},
            }
        gapless = lib.seq_is_gapless(seqs)
        ok = ok and bool(seqs) and gapless
        rows.append({"session_id": sid, "seqs": seqs, "seq_gapless": gapless})
    return {
        "key": "aep_migration",
        "status": "PASS" if ok else "FAIL",
        "reason": "" if ok else "migration_seq_gap_or_empty",
        "judgement": "met" if ok else "not_met",
        "evidence": {"migrations_total": migrations_total, "sessions": rows},
    }


def check_oom(
    client: lib.HttpClient,
    allow_mutations: bool,
    pressure_injected: bool,
) -> dict[str, Any]:
    if not pressure_injected:
        return {
            "key": "aep_oom", "status": "UNDECIDABLE",
            "reason": "memory_pressure_not_injected: 需显式 --memory-pressure-injected",
            "judgement": "undecidable", "evidence": {"memory_pressure_injected": False},
        }
    health = client.healthz()
    pool = health.get("pool") if isinstance(health.get("pool"), Mapping) else {}
    minimum = pool.get("min_shards")
    maximum = pool.get("max_shards")
    n_current = pool.get("n_current")
    n_target = pool.get("n_target")
    if not all(isinstance(v, int) for v in (minimum, maximum, n_current, n_target)):
        return {
            "key": "aep_oom", "status": "UNDECIDABLE",
            "reason": "pool_bounds_unobservable",
            "judgement": "undecidable", "evidence": {"pool": dict(pool)},
        }
    within = minimum <= n_current <= maximum and minimum <= n_target <= maximum
    shards = [s for s in (pool.get("shards") or []) if isinstance(s, Mapping)]
    missing_pid = [s for s in shards if not isinstance(s.get("pid"), int)]
    oom = bool(missing_pid)
    ok = within and not oom
    return {
        "key": "aep_oom",
        "status": "PASS" if ok else "FAIL",
        "reason": "" if ok else f"oom_guard_violation within={within} missing_pid={len(missing_pid)}",
        "judgement": "met" if ok else "not_met",
        "evidence": {
            "min_shards": minimum, "max_shards": maximum,
            "n_current": n_current, "n_target": n_target,
            "shards": len(shards), "missing_pid": len(missing_pid),
            "memory_pressure_injected": bool(allow_mutations),
        },
    }


def check_split_brain(client: lib.HttpClient, injected: bool) -> dict[str, Any]:
    if not injected:
        return {
            "key": "aep_split_brain", "status": "UNDECIDABLE",
            "reason": "concurrent_preemption_not_injected: 需显式 --split-brain-injected",
            "judgement": "undecidable", "evidence": {"split_brain_injected": False},
        }
    leases = fetch_leases(client)
    active = _active_by_session(leases)
    dual = {sid: count for sid, count in active.items() if count > 1}
    counters = client.healthz().get("counters") or {}
    conflicts = counters.get("lease_conflicts_total")
    ok = not dual
    return {
        "key": "aep_split_brain",
        "status": "PASS" if ok else "FAIL",
        "reason": "" if ok else f"dual_active_sessions={sorted(dual)}",
        "judgement": "met" if ok else "not_met",
        "evidence": {"dual_active": dual, "lease_conflicts_total": conflicts, "leases": len(leases)},
    }


def build_plan(cfg: Mapping[str, Any], args: argparse.Namespace) -> dict[str, Any]:
    return {
        "metric": "aep_bundle",
        "arm": args.arm,
        "checks": list(ALL_KEYS) if args.check == "all" else [args.check],
        "session_ids": list(args.session_ids or []),
        "cooldown_ms": int(args.cooldown_ms),
        "allow_mutations": bool(args.allow_mutations),
        "memory_pressure_injected": bool(args.memory_pressure_injected),
        "split_brain_injected": bool(args.split_brain_injected),
        "observation_surface": [
            "GET /aep/leases", "POST /aep/drain/{session_id}", "POST /aep/shards/scale",
            "GET /aep/scale-events", "GET /healthz (pool + counters)", "sqlite: event.seq",
        ],
        "note": "[UNMEASURED] 本包未跑 live；值须由执行方在隔离实例上产出。",
    }


def selfcheck_names() -> list[tuple[str, str]]:
    return [
        ("aep_endpoints_readable", "GET /aep/leases 与 /aep/scale-events 可读"),
        ("instance_offset", "实例 offset 与预期一致"),
        ("instance_http_port", "端口 owner / healthz.pid / ports.http 三源一致"),
        ("mutation_authorized", "变更类端点调用需显式 --allow-mutations"),
    ]


def selfcheck(ctx: Mapping[str, Any]) -> list[lib.SelfCheckItem]:
    items: list[lib.SelfCheckItem] = []
    client: lib.HttpClient | None = ctx.get("client")
    if client is None:
        return [lib.selfcheck_unknown("aep_endpoints_readable", "无 client")]
    try:
        fetch_leases(client)
        fetch_scale_events(client)
        items.append(lib.selfcheck("aep_endpoints_readable", True, "/aep/leases + /aep/scale-events ok"))
    except lib.ObservationUnavailable as exc:
        items.append(lib.selfcheck("aep_endpoints_readable", False, str(exc)))
    items.extend(lib.check_instance_consistency(client, ctx.get("expected_offset"), ctx.get("expected_port")))
    items.append(lib.selfcheck_na(
        "mutation_authorized",
        f"变更类端点授权状态：allow_mutations={ctx.get('allow_mutations')}（由调用方显式声明，非探针自判）",
    ))
    return items


def run(args: argparse.Namespace) -> int:
    cfg = lib.load_config(args)
    wall = lib.make_wall(args)
    manifest = lib.load_json_file(cfg.get("manifest") or "")
    db_path = str(cfg.get("db") or "")
    client = lib.HttpClient(str(cfg.get("base_url")), wall=wall)
    expected_port = _port_of(cfg.get("base_url"))

    if args.dry_run:
        print(json.dumps(lib.dry_run_payload(build_plan(cfg, args), lib.dry_selfcheck(selfcheck_names())), ensure_ascii=False, indent=2))
        return 0

    try:
        items = lib.check_instance_consistency(client, cfg.get("offset"), expected_port)
        if lib.selfcheck_blocking(items):
            blocked = lib.ProbeResult(
                metric="aep_bundle", arm=args.arm, status="BLOCKED",
                reason="instance_consistency_mismatch: " + ",".join(
                    i.name for i in items if i.applicable and i.ok is not True
                ),
                selfcheck=[i.as_dict() for i in items], wall=wall.as_dict(), unmeasured=True,
            )
            lib.emit_result(blocked, args.json_out)
            return 2
        checks = [args.check] if args.check != "all" else list(ALL_KEYS)
        outcomes: dict[str, Any] = {}
        for key in checks:
            wall.begin_step(f"aep:{key}")
            try:
                if key == "AEP-1":
                    outcomes[key] = check_aep1(client)
                elif key == "AEP-2":
                    outcomes[key] = check_aep2(client, wall, args.session_ids, args.allow_mutations)
                elif key == "AEP-3":
                    outcomes[key] = check_aep3(client, wall, args.session_ids,
                                               args.allow_mutations,
                                               str(getattr(args, "gateway_url", "") or ""))
                elif key == "AEP-4":
                    outcomes[key] = check_aep4(client, wall, args.allow_mutations)
                elif key == "AEP-5":
                    outcomes[key] = check_aep5(client, wall, db_path, args.session_ids, args.allow_mutations)
                elif key == "aep_scale_events":
                    outcomes[key] = check_scale_events(client, manifest, int(args.cooldown_ms))
                elif key == "aep_migration":
                    outcomes[key] = check_migration(client, db_path, args.session_ids)
                elif key == "aep_oom":
                    outcomes[key] = check_oom(client, args.allow_mutations, args.memory_pressure_injected)
                elif key == "aep_split_brain":
                    outcomes[key] = check_split_brain(client, args.split_brain_injected)
                else:
                    outcomes[key] = {
                        "key": key, "status": "UNDECIDABLE",
                        "reason": "unknown_check", "judgement": "undecidable", "evidence": {},
                    }
            except (lib.ObservationTimeout, lib.ObservationUnavailable) as exc:
                outcomes[key] = {
                    "key": key, "status": "UNDECIDABLE",
                    "reason": f"observation_unavailable: {exc}",
                    "judgement": "undecidable", "evidence": {},
                }
            wall.end_step()
    except lib.WallExceeded as exc:
        result = lib.result_from_exception("aep_bundle", args.arm, exc, wall)
        lib.emit_result(result, args.json_out)
        return 2 if result.status in ("TIMEOUT", "STALL") else 4

    items.extend(selfcheck({
        "client": client,
        "expected_offset": cfg.get("offset"),
        "expected_port": expected_port,
        "allow_mutations": args.allow_mutations,
    }))
    statuses = [str(v.get("status")) for v in outcomes.values()]
    if lib.selfcheck_blocking(items):
        overall = "UNDECIDABLE"
    elif any(s == "FAIL" for s in statuses):
        overall = "FAIL"
    elif any(s == "UNDECIDABLE" for s in statuses):
        overall = "UNDECIDABLE"
    else:
        overall = "PASS"
    reason = ""
    if overall == "UNDECIDABLE":
        unknown = [k for k, v in outcomes.items() if v.get("status") == "UNDECIDABLE"]
        failed_sc = [i.name for i in items if i.applicable and i.ok is not True]
        reason = f"undecidable_keys={unknown} selfcheck_failed={failed_sc}"
    elif overall == "FAIL":
        reason = "failed_keys=" + json.dumps([k for k, v in outcomes.items() if v.get("status") == "FAIL"], ensure_ascii=False)

    result = lib.ProbeResult(
        metric="aep_bundle",
        arm=args.arm,
        status=overall,
        reason=reason,
        value={k: v.get("status") for k, v in outcomes.items()},
        unit="invariant",
        samples_n=len(outcomes),
        window_ms=None,
        judgement="met" if overall == "PASS" else ("not_met" if overall == "FAIL" else "undecidable"),
        source_files=[db_path] if db_path else [],
        source_fingerprint=lib.fingerprint_files([db_path] if db_path else []),
        evidence={"checks": outcomes},
        selfcheck=[i.as_dict() for i in items],
        wall=wall.as_dict(),
        unmeasured=False,
    )
    lib.emit_result(result, args.json_out)
    return 0 if overall == "PASS" else (1 if overall == "FAIL" else 4)


def _port_of(base_url: Any) -> int | None:
    if not base_url:
        return None
    try:
        return urlparse(str(base_url)).port
    except (ValueError, TypeError):
        return None


# ---------------------------------------------------------------------------
# 红先证断言（16 键中的 AEP 部分，逐键 1:1）
# ---------------------------------------------------------------------------


def assert_aep1_red(ev: Mapping[str, Any]) -> None:
    """RED 反事实：断言「允许两个 active executor」。"""
    assert int(ev["max_active_per_session"]) > 1, "counterfactual AEP-1: dual-executor expected to be false"


def assert_aep1_green(ev: Mapping[str, Any]) -> None:
    assert int(ev["max_active_per_session"]) <= 1, "one session at most one active executor"


def assert_aep2_red(ev: Mapping[str, Any]) -> None:
    """RED 反事实：断言「缩容可丢 session」。"""
    assert int(ev["survivors"]) < int(ev["total"]), "counterfactual AEP-2: lost sessions expected to be false"


def assert_aep2_green(ev: Mapping[str, Any]) -> None:
    assert int(ev["survivors"]) == int(ev["total"]), "shrink must keep 100% live sessions"


def assert_aep3_red(ev: Mapping[str, Any]) -> None:
    """RED 反事实：断言「旧 lease 仍可写」（健康证据下 stale write 被拒 → 必为假）。"""
    assert bool(ev["stale_lease_writable"]), "counterfactual AEP-3: stale lease writable expected to be false"


def assert_aep3_green(ev: Mapping[str, Any]) -> None:
    assert bool(ev["conflict_explicit_failure"]), "fencing conflict must fail explicitly"
    assert int(ev["dual_active"]) == 0, "split-brain must be 0"


def assert_aep4_red(ev: Mapping[str, Any]) -> None:
    """RED 反事实：断言「允许 OOM / 超 max」。"""
    assert bool(ev["oom"]) or int(ev["n_current"]) > int(ev["max_shards"]), (
        "counterfactual AEP-4: OOM / over-max expected to be false"
    )


def assert_aep4_green(ev: Mapping[str, Any]) -> None:
    assert not bool(ev["oom"]), "must not OOM"
    assert int(ev["n_current"]) <= int(ev["max_shards"]), "must not exceed max_shards"
    assert int(ev["n_current"]) >= int(ev["min_shards"]), "must not drop below min_shards"


def assert_aep5_red(ev: Mapping[str, Any]) -> None:
    """RED 反事实：断言「重放两次结果不同」。"""
    assert not bool(ev["replay_identical"]), "counterfactual AEP-5: replay divergence expected to be false"


def assert_aep5_green(ev: Mapping[str, Any]) -> None:
    assert bool(ev["replay_identical"]), "migration replay must be identical"
    assert bool(ev["seq_gapless"]), "migration must not leave seq gaps"


def assert_aep_scale_events_red(ev: Mapping[str, Any]) -> None:
    """RED 反事实：断言「扩缩次数无界 / 冷却窗内 thrash」。"""
    assert bool(ev["thrash"]) or int(ev["scale_events_total"]) > int(ev["scale_events_max"]), (
        "counterfactual scale_events: thrash / unbounded expected to be false"
    )


def assert_aep_scale_events_green(ev: Mapping[str, Any]) -> None:
    assert not bool(ev["thrash"]), "no thrash within cooldown"
    assert int(ev["scale_events_total"]) <= int(ev["scale_events_max"]), "scale events within manifest bound"


def assert_aep_migration_red(ev: Mapping[str, Any]) -> None:
    """RED 反事实：断言「重放两次结果不同」。"""
    assert not bool(ev["replay_identical"]), "counterfactual migration: divergence expected to be false"


def assert_aep_migration_green(ev: Mapping[str, Any]) -> None:
    assert bool(ev["replay_identical"]), "migration replay must be identical"
    assert bool(ev["seq_gapless"]), "migration seq must be gapless"


def assert_aep_oom_red(ev: Mapping[str, Any]) -> None:
    """RED 反事实：断言「允许 OOM / 超 max」。"""
    assert bool(ev["oom"]) or int(ev["n_current"]) > int(ev["max_shards"]), (
        "counterfactual aep_oom: OOM / over-max expected to be false"
    )


def assert_aep_oom_green(ev: Mapping[str, Any]) -> None:
    assert not bool(ev["oom"]), "must not OOM"
    assert int(ev["n_current"]) <= int(ev["max_shards"]), "must not exceed max_shards"
    assert int(ev["n_current"]) >= int(ev["min_shards"]), "must not drop below min_shards"


def assert_aep_split_brain_red(ev: Mapping[str, Any]) -> None:
    """RED 反事实：断言「旧 lease 仍可写」。"""
    assert bool(ev["stale_lease_writable"]) or int(ev["dual_active"]) > 0, (
        "counterfactual split_brain: stale lease writable / dual active expected to be false"
    )


def assert_aep_split_brain_green(ev: Mapping[str, Any]) -> None:
    assert not bool(ev["stale_lease_writable"]), "stale lease must be rejected"
    assert int(ev["dual_active"]) == 0, "split-brain must be 0"


def main(argv: Sequence[str] | None = None) -> int:
    lib.configure_stdio()
    parser = lib.base_argparser("F701 AEP probe (AEP-1..5 + scale_events + migration)", "aep_bundle")
    parser.add_argument("--check", default="all", choices=("all",) + ALL_KEYS)
    parser.add_argument("--session-ids", nargs="*", default=[], help="参与 drain / 迁移的 session id")
    parser.add_argument("--cooldown-ms", type=int, default=30000, help="扩缩冷却窗（thrash 判定）")
    parser.add_argument("--allow-mutations", action="store_true", help="允许调用 drain / scale / acquire")
    parser.add_argument("--memory-pressure-injected", action="store_true", help="本轮已注入内存压力（aep_oom 前置）")
    parser.add_argument("--split-brain-injected", action="store_true", help="本轮已注入并发抢占（aep_split_brain 前置）")
    parser.add_argument("--gateway-url", default="",
                        help="AEP-3 并发 acquire 的 gateway 绝对 URL（缺省空 = 沿用 --base-url，向后兼容）")
    args = parser.parse_args(argv)
    if args.selfcheck:
        print(json.dumps([i.as_dict() for i in lib.dry_selfcheck(selfcheck_names())], ensure_ascii=False, indent=2))
        return 0
    return run(args)


if __name__ == "__main__":
    sys.exit(main())
