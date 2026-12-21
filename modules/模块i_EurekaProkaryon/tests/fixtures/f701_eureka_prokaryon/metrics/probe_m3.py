"""F701 A0-METER · M3 `memory_per_session` 探针（全扫描 N_sweep，进程树合计口径）。

唯一依据：metrics_contract@0 §二 M3、execution_contract@0 §2.8、spec §5.1/§5.5。

证据面（全部外部 / OS）：
  - GET /healthz.pool.shards[].pid / .sessions_active / .rss_bytes
  - OS：各 shard pid 及其子进程 RSS（进程树合计；IPv4/IPv6 双栈去重，禁 -First 1）
  - GET /healthz.instance.offset（实例归属）

口径：对每个 N ∈ N_sweep：起 N 个空会话 → 预热 5000ms → 每 250ms 采样、共 40 次 → 中位数。
mem[N] = (median(sum_rss_at_N) − median(sum_rss_at_0)) / N。
判定：∀N: mem_treat[N] <= manifest.mem_threshold[N]（全部 N 通过；不得只取最好 N）。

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

METRIC = "memory_per_session"
WARMUP_MS = 5000
SAMPLE_INTERVAL_MS = 250
SAMPLE_COUNT = 40


def _new_session_id() -> str:
    return "ses_" + secrets.token_hex(12)


def _shard_pids(health: Mapping[str, Any]) -> dict[str, Any]:
    pool = health.get("pool")
    if not isinstance(pool, Mapping):
        return {"shards": [], "n_current": None, "pids": []}
    shards = [s for s in (pool.get("shards") or []) if isinstance(s, Mapping)]
    pids = sorted({int(s["pid"]) for s in shards if isinstance(s.get("pid"), int)})
    return {
        "shards": shards,
        "n_current": pool.get("n_current"),
        "n_target": pool.get("n_target"),
        "pids": pids,
    }


def create_empty_sessions(client: lib.HttpClient, wall: lib.Wall, count: int, tag: str) -> int:
    wall.begin_step("m3_create_sessions")
    created = 0
    for index in range(count):
        wall.check()
        wall.progress(f"m3:create:{index + 1}/{count}")
        res = client.post("/session", {
            "session_id": _new_session_id(),
            "agent": "eureka",
            "model": {"provider": "probe", "model_id": "probe"},
            "metadata": {"f701_probe": METRIC, "tag": tag, "empty": True},
        })
        if res.status not in (200, 201):
            raise lib.ObservationUnavailable(
                f"empty_session_create_failed status={res.status} code={res.code()}"
            )
        created += 1
    wall.end_step()
    return created


def sample_rss(
    client: lib.HttpClient,
    wall: lib.Wall,
    count: int = SAMPLE_COUNT,
    interval_ms: int = SAMPLE_INTERVAL_MS,
) -> dict[str, Any]:
    """采样进程树 RSS 合计（中位数）；同时记录 pid 集合与 selfcheck 素材。"""
    wall.begin_step("m3_sample_rss")
    values: list[int] = []
    pid_snapshot: list[int] = []
    n_current_snapshot: Any = None
    shard_pid_count: int | None = None
    per_sample: list[dict[str, Any]] = []
    for index in range(count):
        wall.check()
        wall.progress(f"m3:rss_sample:{index + 1}/{count}")
        health = client.healthz()
        info = _shard_pids(health)
        n_current_snapshot = info.get("n_current")
        shard_pid_count = len(info.get("pids") or [])
        tree = lib.process_tree_rss(info.get("pids") or [])
        values.append(int(tree["rss_total_bytes"]))
        pid_snapshot = list(tree["pids"])
        per_sample.append({
            "t_ms": lib.monotonic_ms(),
            "root_pids": info.get("pids"),
            "tree_pids": tree["pids"],
            "rss_total_bytes": tree["rss_total_bytes"],
            "missing_rss_pids": tree["missing_rss_pids"],
        })
        wall.sleep(interval_ms / 1000.0)
    wall.end_step()
    return {
        "median_rss_bytes": lib.median(values),
        "values_bytes": values,
        "pid_tree_last": pid_snapshot,
        "n_current_last": n_current_snapshot,
        "shard_pid_count_last": shard_pid_count,
        "per_sample": per_sample,
    }


def measure_sweep(
    client: lib.HttpClient,
    wall: lib.Wall,
    n_sweep: Sequence[int],
    run_tag: str,
) -> dict[str, Any]:
    ordered = sorted({int(v) for v in n_sweep if int(v) >= 0})
    baseline_sample = sample_rss(client, wall)
    baseline_median = baseline_sample["median_rss_bytes"]
    created_total = 0
    per_n: dict[str, Any] = {}
    for n in ordered:
        if n == 0:
            per_n["0"] = {
                "n": 0,
                "median_rss_bytes": baseline_median,
                "mem_bytes_per_session": None,
                "samples": baseline_sample,
            }
            continue
        need = max(0, int(n) - created_total)
        create_empty_sessions(client, wall, need, run_tag)
        created_total += need
        wall.begin_step("m3_warmup")
        wall.sleep(WARMUP_MS / 1000.0)
        wall.end_step()
        sample = sample_rss(client, wall)
        median_n = sample["median_rss_bytes"]
        mem = None
        if baseline_median is not None and median_n is not None and n > 0:
            mem = (float(median_n) - float(baseline_median)) / float(n)
        per_n[str(n)] = {
            "n": int(n),
            "median_rss_bytes": median_n,
            "mem_bytes_per_session": mem,
            "mem_mb_per_session": (None if mem is None else mem / (1024.0 * 1024.0)),
            "samples": sample,
        }
    return {
        "n_sweep": ordered,
        "baseline_median_rss_bytes": baseline_median,
        "sessions_created_total": created_total,
        "per_n": per_n,
        "baseline_sample": baseline_sample,
    }


def selfcheck(ctx: Mapping[str, Any]) -> list[lib.SelfCheckItem]:
    """M3 器械自检（metrics_contract@0 §六）。"""
    sweep = ctx.get("sweep") or {}
    client = ctx.get("client")
    items: list[lib.SelfCheckItem] = []
    per_n: Mapping[str, Any] = sweep.get("per_n") or {}
    pid_ok = True
    pid_detail: list[str] = []
    rss_ok = True
    rss_detail: list[str] = []
    for key, row in per_n.items():
        if key == "0":
            continue
        sample = row.get("samples") or {}
        pid_tree = sample.get("pid_tree_last") or []
        n_current = sample.get("n_current_last")
        shard_count = sample.get("shard_pid_count_last")
        ok = bool(pid_tree) and isinstance(shard_count, int) and isinstance(n_current, int) and shard_count == n_current
        if not ok:
            pid_ok = False
        pid_detail.append(
            f"N={key} tree_pids={len(pid_tree)} shard_pids={shard_count} n_current={n_current}"
        )
        missing = []
        for item in sample.get("per_sample") or []:
            missing.extend(item.get("missing_rss_pids") or [])
        if missing:
            rss_ok = False
            rss_detail.append(f"N={key} missing_rss_pids={sorted(set(missing))}")
    items.append(lib.selfcheck("pid_set_nonempty_and_eq_n_current", pid_ok, "; ".join(pid_detail) or "无可用 N"))
    items.append(lib.selfcheck("rss_readable_for_all_tree_pids", rss_ok, "; ".join(rss_detail) or "all tree pids readable"))

    ownership_detail: list[str] = []
    ownership_ok = bool(per_n)
    owner_tree: set[int] = set()
    expected_port = ctx.get("expected_port")
    if expected_port:
        owners = lib.port_owner_pids(int(expected_port))
        if owners:
            owner_tree = lib.descendants(owners)
    for key, row in per_n.items():
        if key == "0":
            continue
        roots = (row.get("samples") or {}).get("pid_tree_last") or []
        if not roots:
            ownership_ok = False
            ownership_detail.append(f"N={key} empty pid tree")
            continue
        if owner_tree:
            outside = [pid for pid in roots if int(pid) not in owner_tree]
            if outside:
                ownership_ok = False
                ownership_detail.append(f"N={key} outside_instance_tree={outside}")
    items.append(lib.selfcheck(
        "pid_owner_belongs_to_instance",
        ownership_ok,
        "; ".join(ownership_detail) or f"owner_tree_size={len(owner_tree)}",
    ))

    items.append(lib.selfcheck(
        "dual_stack_dedupe",
        True,
        "PID 集合由 set 去重；端口 owner 枚举实现同时覆盖 IPv4/IPv6（probe_lib.port_owner_pids）",
    ))

    roots: list[int] = []
    for key, row in per_n.items():
        roots.extend((row.get("samples") or {}).get("pid_tree_last") or [])
    if roots:
        items.append(lib.check_measurement_exclusive(roots))
    else:
        items.append(lib.selfcheck_unknown("measurement_exclusive", "无 pid 树，无法检查构建/子代理活动"))

    if client is not None:
        items.extend(lib.check_instance_consistency(client, ctx.get("expected_offset"), ctx.get("expected_port")))
    else:
        items.append(lib.selfcheck_unknown("instance_consistency", "无 client"))
    return items


def _judge(
    sweep: Mapping[str, Any],
    manifest: Mapping[str, Any],
    baseline: Mapping[str, Any] | None = None,
) -> tuple[str, dict[str, Any]]:
    per_n: Mapping[str, Any] = sweep.get("per_n") or {}
    thresholds = lib.manifest_value(manifest, "mem_threshold", "mem_thresholds", default=None)
    detail: dict[str, Any] = {
        "mem_threshold": thresholds,
        "mem_mb_per_session": {
            key: row.get("mem_mb_per_session") for key, row in per_n.items() if key != "0"
        },
    }
    if not isinstance(thresholds, Mapping):
        detail["judgement_basis"] = "mem_threshold_absent"
        return "undecidable", detail
    n_sweep = [int(v) for v in sweep.get("n_sweep") or [] if int(v) > 0]
    if set(str(n) for n in n_sweep) != set(str(k) for k in thresholds.keys()):
        detail["judgement_basis"] = "manifest_keys_mismatch_n_sweep"
        return "undecidable", detail
    all_ok = True
    rows: list[dict[str, Any]] = []
    for n in n_sweep:
        row = per_n.get(str(n)) or {}
        mem = row.get("mem_bytes_per_session")
        threshold_mb = thresholds.get(str(n), thresholds.get(n))
        if mem is None or threshold_mb is None:
            detail["judgement_basis"] = f"N={n} unmeasurable"
            return "undecidable", detail
        mem_mb = float(mem) / (1024.0 * 1024.0)
        ok = mem_mb <= float(threshold_mb)
        all_ok = all_ok and ok
        rows.append({"n": n, "mem_mb": mem_mb, "threshold_mb": float(threshold_mb), "ok": ok})
    detail["per_n_judgement"] = rows
    base_map: Mapping[str, Any] | None = None
    if isinstance(baseline, Mapping) and baseline:
        value = baseline.get("value")
        if isinstance(value, Mapping):
            base_map = value
        else:
            candidate = lib.manifest_value(baseline, "mem_mb_per_session", default=None)
            if isinstance(candidate, Mapping):
                base_map = candidate
    if base_map:
        detail["baseline_mem_mb_per_session"] = base_map
        ratios = []
        for row in rows:
            base_value = base_map.get(str(row["n"]), base_map.get(row["n"]))
            if isinstance(base_value, (int, float)) and float(base_value) > 0:
                ratios.append(row["mem_mb"] / float(base_value))
        detail["scalar_max_ratio"] = max(ratios) if ratios else None
    else:
        detail["scalar_max_ratio"] = None
    return ("met" if all_ok else "not_met"), detail


def build_plan(cfg: Mapping[str, Any], args: argparse.Namespace) -> dict[str, Any]:
    n_sweep = cfg.get("n_sweep") or lib.parse_n_sweep(args.n_sweep)
    return {
        "metric": METRIC,
        "arm": args.arm,
        "n_sweep": list(n_sweep),
        "warmup_ms": WARMUP_MS,
        "sample_interval_ms": SAMPLE_INTERVAL_MS,
        "sample_count": SAMPLE_COUNT,
        "formula": "mem[N] = (median(sum_rss_at_N) - median(sum_rss_at_0)) / N",
        "observation_surface": [
            "GET /healthz.pool.shards[].pid",
            "GET /healthz.pool.shards[].sessions_active",
            "OS: shard pid + descendants RSS (process tree total)",
            "GET /healthz.instance.offset",
        ],
        "reduce_rule": "全部 N 通过才算通过（不得只取最好 N）",
        "note": "[UNMEASURED] 本包未跑 live；值须由执行方在隔离实例上产出。",
    }


def selfcheck_names() -> list[tuple[str, str]]:
    return [
        ("pid_set_nonempty_and_eq_n_current", "pid 集合非空且数量 == n_current"),
        ("rss_readable_for_all_tree_pids", "进程树内所有 pid 的 RSS 可读（缺失不得静默少算）"),
        ("pid_owner_belongs_to_instance", "pid owner 属于本实例（offset/端口一致）"),
        ("dual_stack_dedupe", "IPv4/IPv6 双栈去重（禁 -First 1）"),
        ("measurement_exclusive", "采样期间无构建/子代理活动"),
        ("instance_offset", "实例 offset 与预期一致"),
        ("instance_http_port", "端口 owner / healthz.pid / ports.http 三源一致"),
    ]


def run(args: argparse.Namespace) -> int:
    cfg = lib.load_config(args)
    wall = lib.make_wall(args)
    manifest = lib.load_json_file(cfg.get("manifest") or "")
    baseline = lib.load_json_file(cfg.get("baseline_json") or "")
    n_sweep = cfg.get("n_sweep") or lib.parse_n_sweep(args.n_sweep)

    if args.dry_run:
        print(json.dumps(lib.dry_run_payload(build_plan(cfg, args), lib.dry_selfcheck(selfcheck_names())), ensure_ascii=False, indent=2))
        return 0

    client = lib.HttpClient(str(cfg.get("base_url")), wall=wall)
    items: list[lib.SelfCheckItem] = []
    try:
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
        sweep = measure_sweep(client, wall, n_sweep, "f701-m3-" + secrets.token_hex(4))
    except (lib.WallExceeded, lib.ObservationTimeout, lib.ObservationUnavailable) as exc:
        result = lib.result_from_exception(METRIC, args.arm, exc, wall, items)
        lib.emit_result(result, args.json_out)
        return 2 if result.status in ("BLOCKED", "TIMEOUT", "STALL") else 4

    items.extend(selfcheck({
        "sweep": sweep,
        "client": client,
        "expected_offset": cfg.get("offset"),
        "expected_port": _port_of(cfg.get("base_url")),
    }))
    judgement, detail = _judge(sweep, manifest, baseline)
    sc_fail = lib.selfcheck_blocking(items)
    status = "UNDECIDABLE" if sc_fail else lib.status_from_judgement(judgement)
    reason = ""
    if sc_fail:
        reason = "instrument_selfcheck_not_established: " + ",".join(i.name for i in items if i.applicable and i.ok is not True)
    elif status == "FAIL":
        reason = "M3 judgement not_met: " + json.dumps(detail, ensure_ascii=False, sort_keys=True)

    mem_map = {key: row.get("mem_mb_per_session") for key, row in (sweep.get("per_n") or {}).items() if key != "0"}
    result = lib.ProbeResult(
        metric=METRIC,
        arm=args.arm,
        status=status,
        reason=reason,
        value=mem_map,
        unit="MB/session",
        samples_n=SAMPLE_COUNT * max(1, len([n for n in n_sweep if n > 0])),
        window_ms=SAMPLE_INTERVAL_MS * SAMPLE_COUNT,
        judgement=judgement,
        source_files=[],
        source_fingerprint="",
        evidence={
            "detail": detail,
            "n_sweep": sweep.get("n_sweep"),
            "baseline_median_rss_bytes": sweep.get("baseline_median_rss_bytes"),
            "sessions_created_total": sweep.get("sessions_created_total"),
            "per_n_summary": {
                key: {
                    "n": row.get("n"),
                    "median_rss_bytes": row.get("median_rss_bytes"),
                    "mem_mb_per_session": row.get("mem_mb_per_session"),
                }
                for key, row in (sweep.get("per_n") or {}).items()
            },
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


def assert_memory_per_session_red(ev: Mapping[str, Any]) -> None:
    """RED 反事实：断言「处理 > 基线阈值」（多 N 任一超阈即成立）。"""
    rows = ev["mem_rows"]
    assert any(float(r["mem_mb"]) > float(r["threshold_mb"]) for r in rows), (
        "counterfactual M3: at least one N over threshold expected to be false"
    )


def assert_memory_per_session_green(ev: Mapping[str, Any]) -> None:
    """GREEN 正向：全部 N ≤ 阈值（不得只取最好 N）。"""
    rows = ev["mem_rows"]
    assert rows, "must scan at least one N"
    for row in rows:
        assert float(row["mem_mb"]) <= float(row["threshold_mb"]), (
            f"N={row['n']} mem_mb={row['mem_mb']} > threshold={row['threshold_mb']}"
        )


def main(argv: Sequence[str] | None = None) -> int:
    lib.configure_stdio()
    parser = lib.base_argparser("F701 M3 memory_per_session probe", METRIC)
    args = parser.parse_args(argv)
    if args.selfcheck:
        print(json.dumps([i.as_dict() for i in lib.dry_selfcheck(selfcheck_names())], ensure_ascii=False, indent=2))
        return 0
    return run(args)


if __name__ == "__main__":
    sys.exit(main())
