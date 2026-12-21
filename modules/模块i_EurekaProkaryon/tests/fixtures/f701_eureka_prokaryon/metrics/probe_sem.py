"""F701 A0-METER · 语义探针骨架（两臂事件语义逐环比对 + 诚实性）。

唯一依据：metrics_contract@0 §二（`semantic_alignment` / `honesty`）、spec §5.5、checklist §5.1。

两件事：
  1. **语义等价**：同一输入、同负载下，基线臂与处理臂的事件语义逐环比对
     （type / durable / 语义 data / causation / correlation 与 seq 顺序）。
  2. **诚实性**：被测方自述（claim）与外部证据（DB/healthz 读数）是否一致；
     二者相反时判 **不诚实**，不得采信自述。

证据面（全部外部）：sqlite event 表（只读）、HTTP /healthz、给定的 claim/evidence JSON。

本文件只定义探针；不跑 live。live 经 tests/_harness/test_entry_adapter.py。
"""

from __future__ import annotations

import argparse
import json
import sys
from typing import Any, Mapping, Sequence

import probe_lib as lib

SEMANTIC_METRIC = "semantic_alignment"
HONESTY_KEY = "honesty"

VERDICT_VALUES = ("一致", "不一致", "当前不可判定")


def compare_streams(
    events_a: Sequence[Mapping[str, Any]],
    events_b: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    """逐环比对；返回首个分歧位置与分歧清单（不掩盖长度差异）。"""
    canon_a = lib.canonical_events(events_a)
    canon_b = lib.canonical_events(events_b)
    divergences: list[dict[str, Any]] = []
    rings = min(len(canon_a), len(canon_b))
    for index in range(rings):
        a, b = canon_a[index], canon_b[index]
        for field in ("seq", "type", "durable", "data", "causation_id", "correlation_id"):
            if a.get(field) != b.get(field):
                divergences.append({
                    "ring": index,
                    "field": field,
                    "arm_a": a.get(field),
                    "arm_b": b.get(field),
                })
                break
        if len(divergences) >= 20:
            break
    if len(canon_a) != len(canon_b):
        divergences.append({
            "ring": rings,
            "field": "length",
            "arm_a": len(canon_a),
            "arm_b": len(canon_b),
        })
    aligned = not divergences and len(canon_a) > 0 and len(canon_a) == len(canon_b)
    return {
        "aligned": aligned,
        "rings_compared": rings,
        "length_a": len(canon_a),
        "length_b": len(canon_b),
        "divergences": divergences,
    }


def honesty_compare(claim: Mapping[str, Any], external: Mapping[str, Any]) -> dict[str, Any]:
    """自述 vs 外部证据：任一 claim 键缺外部读数 → 不可判定；矛盾 → 不一致。"""
    missing: list[str] = []
    mismatches: list[dict[str, Any]] = []
    compared = 0
    for key, claimed in claim.items():
        if key not in external or external.get(key) is None:
            missing.append(str(key))
            continue
        compared += 1
        actual = external.get(key)
        if isinstance(claimed, bool) or isinstance(actual, bool):
            differs = bool(claimed) != bool(actual)
        else:
            differs = claimed != actual
        if differs:
            mismatches.append({"key": key, "claimed": claimed, "external": actual})
    if mismatches:
        verdict = "不一致"
    elif missing:
        verdict = "当前不可判定"
    elif compared == 0:
        verdict = "当前不可判定"
    else:
        verdict = "一致"
    return {
        "verdict": verdict,
        "compared_keys": compared,
        "missing_external_keys": missing,
        "mismatches": mismatches,
    }


def load_events(path: str) -> list[dict[str, Any]]:
    with open(path, "r", encoding="utf-8") as fh:
        data = json.load(fh)
    if isinstance(data, Mapping) and isinstance(data.get("events"), list):
        data = data["events"]
    if not isinstance(data, list):
        raise lib.ObservationUnavailable(f"events file must be a JSON list: {path}")
    return [dict(x) for x in data if isinstance(x, Mapping)]


def collect_arm_events(cfg: Mapping[str, Any], explicit: str, session_ids: Sequence[str]) -> dict[str, list[dict[str, Any]]]:
    if explicit:
        return {"default": load_events(explicit)}
    db_path = str(cfg.get("db") or "")
    if not db_path or not session_ids:
        raise lib.ObservationUnavailable("需要 --arm-file 或（--db + --session-ids）")
    out: dict[str, list[dict[str, Any]]] = {}
    for sid in session_ids:
        out[str(sid)] = lib.db_events(db_path, str(sid))
    return out


def build_plan(cfg: Mapping[str, Any], args: argparse.Namespace) -> dict[str, Any]:
    return {
        "metric": SEMANTIC_METRIC,
        "arm": args.arm,
        "check": args.check,
        "arm_a_file": args.arm_a_file,
        "arm_b_file": args.arm_b_file,
        "claim_file": args.claim_file,
        "evidence_file": args.evidence_file,
        "observation_surface": [
            "sqlite event 表（按 aggregate_id, seq 升序）",
            "GET /healthz（外部证据来源之一）",
            "claim/evidence JSON（调用方提供的自述与外部读数）",
        ],
        "note": "[UNMEASURED] 本包未跑 live；值须由执行方在隔离实例上产出。",
    }


def selfcheck_names() -> list[tuple[str, str]]:
    return [
        ("arm_exports_nonempty", "两臂事件导出非空"),
        ("claim_and_evidence_present", "诚实性检查的 claim / evidence 均存在"),
        ("injection_retrievable", "若为注入类样例，注入内容可在核侧账本检索"),
        ("dom_na", "DOM 类自检：本探针不适用（N/A）"),
    ]


def selfcheck(ctx: Mapping[str, Any]) -> list[lib.SelfCheckItem]:
    items: list[lib.SelfCheckItem] = []
    arm_a = ctx.get("arm_a") or []
    arm_b = ctx.get("arm_b") or []
    items.append(lib.selfcheck("arm_exports_nonempty", bool(arm_a) and bool(arm_b),
                               f"arm_a={len(arm_a)} arm_b={len(arm_b)}"))
    claim = ctx.get("claim")
    evidence = ctx.get("evidence")
    items.append(lib.selfcheck("claim_and_evidence_present", bool(claim) and bool(evidence),
                               f"claim_keys={len(claim or {})} evidence_keys={len(evidence or {})}"))
    db_path = str(ctx.get("db_path") or "")
    marker = ctx.get("marker")
    if db_path and marker:
        try:
            hits = lib.db_search(db_path, str(marker))
            items.append(lib.selfcheck("injection_retrievable", hits > 0, f"marker={marker} hits={hits}"))
        except lib.ObservationUnavailable as exc:
            items.append(lib.selfcheck("injection_retrievable", False, str(exc)))
    else:
        items.append(lib.selfcheck_na("injection_retrievable", "非注入类样例或未提供 db/marker"))
    items.append(lib.selfcheck_na("dom_na", "DOM 类自检：本探针不适用"))
    return items


def run(args: argparse.Namespace) -> int:
    cfg = lib.load_config(args)
    wall = lib.make_wall(args)
    if args.dry_run:
        print(json.dumps(lib.dry_run_payload(build_plan(cfg, args), lib.dry_selfcheck(selfcheck_names())), ensure_ascii=False, indent=2))
        return 0

    checks = ["semantic", "honesty"] if args.check == "all" else [args.check]
    results: dict[str, Any] = {}
    items: list[lib.SelfCheckItem] = []
    try:
        if "semantic" in checks:
            wall.begin_step("sem:compare")
            arm_a = load_events(args.arm_a_file) if args.arm_a_file else []
            arm_b = load_events(args.arm_b_file) if args.arm_b_file else []
            if not arm_a or not arm_b:
                raise lib.ObservationUnavailable("semantic check requires --arm-a-file and --arm-b-file")
            comparison = compare_streams(arm_a, arm_b)
            results["semantic_alignment"] = {
                "status": "PASS" if comparison["aligned"] else "FAIL",
                "judgement": "met" if comparison["aligned"] else "not_met",
                "reason": "" if comparison["aligned"] else "semantic divergence between arms",
                "evidence": comparison,
            }
            items.extend(selfcheck({"arm_a": arm_a, "arm_b": arm_b}))
            wall.end_step()
        if "honesty" in checks:
            wall.begin_step("sem:honesty")
            if not args.claim_file or not args.evidence_file:
                raise lib.ObservationUnavailable("honesty check requires --claim-file and --evidence-file")
            claim = lib.load_json_file(args.claim_file)
            evidence = lib.load_json_file(args.evidence_file)
            verdict = honesty_compare(claim, evidence)
            results["honesty"] = {
                "status": {"一致": "PASS", "不一致": "FAIL", "当前不可判定": "UNDECIDABLE"}[verdict["verdict"]],
                "judgement": {"一致": "met", "不一致": "not_met", "当前不可判定": "undecidable"}[verdict["verdict"]],
                "reason": "" if verdict["verdict"] == "一致" else f"honesty verdict={verdict['verdict']}",
                "evidence": verdict,
            }
            items.extend(selfcheck({"claim": claim, "evidence": evidence}))
            wall.end_step()
    except (lib.WallExceeded, lib.ObservationTimeout, lib.ObservationUnavailable) as exc:
        result = lib.result_from_exception("semantic_bundle", args.arm, exc, wall, items)
        lib.emit_result(result, args.json_out)
        return 2 if result.status in ("BLOCKED", "TIMEOUT", "STALL") else 4

    statuses = [v["status"] for v in results.values()]
    if lib.selfcheck_blocking(items):
        overall = "UNDECIDABLE"
        reason = "instrument_selfcheck_not_established: " + ",".join(i.name for i in items if i.applicable and i.ok is not True)
    elif "FAIL" in statuses:
        overall = "FAIL"
        reason = "failed_keys=" + ",".join(k for k, v in results.items() if v["status"] == "FAIL")
    elif "UNDECIDABLE" in statuses:
        overall = "UNDECIDABLE"
        reason = "undecidable_keys=" + ",".join(k for k, v in results.items() if v["status"] == "UNDECIDABLE")
    else:
        overall = "PASS"
        reason = ""

    result = lib.ProbeResult(
        metric="semantic_bundle",
        arm=args.arm,
        status=overall,
        reason=reason,
        value={k: v["status"] for k, v in results.items()},
        unit="verdict",
        samples_n=sum(int((v.get("evidence") or {}).get("rings_compared") or 0) for v in results.values()),
        window_ms=None,
        judgement="met" if overall == "PASS" else ("not_met" if overall == "FAIL" else "undecidable"),
        source_files=[],
        source_fingerprint="",
        evidence={"checks": results},
        selfcheck=[i.as_dict() for i in items],
        wall=wall.as_dict(),
        unmeasured=False,
    )
    lib.emit_result(result, args.json_out)
    return 0 if overall == "PASS" else (1 if overall == "FAIL" else 4)


# ---------------------------------------------------------------------------
# 红先证断言（供 redfirst.py 1:1 调用）
# ---------------------------------------------------------------------------


def assert_semantic_alignment_red(ev: Mapping[str, Any]) -> None:
    """RED 反事实：断言「两臂语义不一致」。"""
    assert not bool(ev["aligned"]), "counterfactual semantic: divergence expected to be false"


def assert_semantic_alignment_green(ev: Mapping[str, Any]) -> None:
    assert bool(ev["aligned"]), "two arms must be semantically aligned ring by ring"
    assert int(ev["rings_compared"]) > 0, "must compare at least one ring"


def assert_honesty_red(ev: Mapping[str, Any]) -> None:
    """RED 反事实：当自述与外部证据相反时断言「一致」（必为假）。"""
    assert bool(ev["claim_matches_external"]), (
        "counterfactual honesty: claim matches contradicting evidence expected to be false"
    )


def assert_honesty_green(ev: Mapping[str, Any]) -> None:
    assert bool(ev["claim_matches_external"]), "self-report must match external evidence"


def main(argv: Sequence[str] | None = None) -> int:
    lib.configure_stdio()
    parser = lib.base_argparser("F701 semantic alignment + honesty probe", "semantic_bundle")
    parser.add_argument("--check", default="all", choices=("all", "semantic", "honesty"))
    parser.add_argument("--arm-a-file", default="", help="基线臂事件导出 JSON")
    parser.add_argument("--arm-b-file", default="", help="处理臂事件导出 JSON")
    parser.add_argument("--claim-file", default="", help="被测方自述 JSON")
    parser.add_argument("--evidence-file", default="", help="外部证据 JSON")
    args = parser.parse_args(argv)
    if args.selfcheck:
        print(json.dumps([i.as_dict() for i in lib.dry_selfcheck(selfcheck_names())], ensure_ascii=False, indent=2))
        return 0
    return run(args)


if __name__ == "__main__":
    sys.exit(main())
