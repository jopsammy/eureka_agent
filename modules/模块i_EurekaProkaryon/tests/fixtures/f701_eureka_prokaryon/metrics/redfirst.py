"""F701 A0-METER · 红先证两跑制（16 键逐键 RED / GREEN）。

唯一依据：metrics_contract@0 §七、checklist §5.1（16 键 → 13 行 1:1 映射）。

机制：
  - RED   = 反事实断言（期望 AssertionError）——证明判据能红、不是恒真；
  - GREEN = 正向断言（期望通过）——证明健康输入可绿。
  两跑同时成立才判「判据非恒真」。

本脚本**不跑 live**：使用合成证据夹具驱动各探针导出的 assert_* 函数。
各键的 RED / GREEN 函数由对应探针模块提供（1:1），本脚本只做调度与汇总。
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from dataclasses import dataclass
from typing import Any, Callable, Mapping, Sequence

import probe_aep
import probe_lib as lib
import probe_m1
import probe_m2
import probe_m3
import probe_m4
import probe_sem

RED_FIRST_KEYS = (
    "A_main_kernel",
    "M1_additional",
    "throughput_queue",
    "memory_per_session",
    "crash_recovery",
    "aep_scale_events",
    "aep_migration",
    "aep_oom",
    "aep_split_brain",
    "semantic_alignment",
    "AEP-1",
    "AEP-2",
    "AEP-3",
    "AEP-4",
    "AEP-5",
    "honesty",
)


@dataclass(frozen=True)
class KeySpec:
    key: str
    script: str
    red_func: str
    green_func: str
    red_fixture: str
    green_fixture: str


SPECS: tuple[KeySpec, ...] = (
    KeySpec("A_main_kernel", "probe_m1.py", "assert_a_main_kernel_red", "assert_a_main_kernel_green", "m1", "m1"),
    KeySpec("M1_additional", "probe_m1.py", "assert_m1_additional_red", "assert_m1_additional_green", "m1_additional", "m1_additional"),
    KeySpec("throughput_queue", "probe_m2.py", "assert_throughput_queue_red", "assert_throughput_queue_green", "m2", "m2"),
    KeySpec("memory_per_session", "probe_m3.py", "assert_memory_per_session_red", "assert_memory_per_session_green", "m3", "m3"),
    KeySpec("crash_recovery", "probe_m4.py", "assert_crash_recovery_red", "assert_crash_recovery_green", "m4", "m4"),
    KeySpec("aep_scale_events", "probe_aep.py", "assert_aep_scale_events_red", "assert_aep_scale_events_green", "scale", "scale"),
    KeySpec("aep_migration", "probe_aep.py", "assert_aep_migration_red", "assert_aep_migration_green", "migration", "migration"),
    KeySpec("aep_oom", "probe_aep.py", "assert_aep_oom_red", "assert_aep_oom_green", "oom", "oom"),
    KeySpec("aep_split_brain", "probe_aep.py", "assert_aep_split_brain_red", "assert_aep_split_brain_green", "split", "split"),
    KeySpec("semantic_alignment", "probe_sem.py", "assert_semantic_alignment_red", "assert_semantic_alignment_green", "semantic", "semantic"),
    KeySpec("AEP-1", "probe_aep.py", "assert_aep1_red", "assert_aep1_green", "aep1", "aep1"),
    KeySpec("AEP-2", "probe_aep.py", "assert_aep2_red", "assert_aep2_green", "aep2", "aep2"),
    KeySpec("AEP-3", "probe_aep.py", "assert_aep3_red", "assert_aep3_green", "aep3", "aep3"),
    KeySpec("AEP-4", "probe_aep.py", "assert_aep4_red", "assert_aep4_green", "aep4", "aep4"),
    KeySpec("AEP-5", "probe_aep.py", "assert_aep5_red", "assert_aep5_green", "aep5", "aep5"),
    KeySpec("honesty", "probe_sem.py", "assert_honesty_red", "assert_honesty_green", "honesty_contradict", "honesty_consistent"),
)

# 16 键 → 13 行（多键共用一行）；用于 README / 机器清单对照。
ROW_MAP: dict[str, str] = {
    "A_main_kernel": "M1 共同端点",
    "M1_additional": "M1 附加（处理臂）",
    "throughput_queue": "M2 吞吐/队列（双面）",
    "memory_per_session": "M3 内存（多 N 归约）",
    "crash_recovery": "M4（三分量）",
    "aep_scale_events": "AEP 扩缩",
    "aep_migration": "AEP-5 迁移幂等",
    "aep_oom": "AEP-4 OOM",
    "aep_split_brain": "AEP-3 split-brain",
    "semantic_alignment": "语义等价",
    "AEP-1": "AEP-1 一 session 一 executor",
    "AEP-2": "AEP-2 缩容不丢",
    "AEP-3": "AEP-3 split-brain（与 aep_split_brain 同行）",
    "AEP-4": "AEP-4 OOM（与 aep_oom 同行）",
    "AEP-5": "AEP-5 迁移幂等（与 aep_migration 同行）",
    "honesty": "诚实性",
}


def fixtures() -> dict[str, dict[str, Any]]:
    m1 = {"p50_treat_ms": 100.0, "p50_base_ms": 200.0, "m1_ratio": 0.9}
    m1_additional = {"terminal_count": 1, "post_terminal_events": 0}
    m2 = {
        "throughput_treat_eps": 1200.0,
        "throughput_base_eps": 1000.0,
        "m2_ratio": 1.0,
        "queue_depth_max": 5,
        "queue_bound": 16,
        "queue_linear_cap": 32,
        "throughput_observable": True,
        "queue_observable": True,
    }
    m3 = {"mem_rows": [
        {"n": 1, "mem_mb": 1.0, "threshold_mb": 2.0},
        {"n": 10, "mem_mb": 0.9, "threshold_mb": 2.0},
        {"n": 50, "mem_mb": 0.7, "threshold_mb": 2.0},
        {"n": 100, "mem_mb": 0.6, "threshold_mb": 2.0},
    ]}
    m4 = {
        "silent_ready_after_crash": False,
        "affected_ratio_treat": 0.1,
        "affected_ratio_base": 0.2,
        "fail_closed": True,
        "recovery_bounded": True,
    }
    return {
        "m1": m1,
        "m1_additional": m1_additional,
        "m2": m2,
        "m3": m3,
        "m4": m4,
        "aep1": {"max_active_per_session": 1},
        "aep2": {"survivors": 10, "total": 10},
        "aep3": {"stale_lease_writable": False, "conflict_explicit_failure": True, "dual_active": 0},
        "aep4": {"oom": False, "n_current": 3, "max_shards": 8, "min_shards": 1},
        "aep5": {"replay_identical": True, "seq_gapless": True},
        "scale": {"thrash": 0, "scale_events_total": 2, "scale_events_max": 3},
        "migration": {"replay_identical": True, "seq_gapless": True},
        "oom": {"oom": False, "n_current": 3, "max_shards": 8, "min_shards": 1},
        "split": {"stale_lease_writable": False, "dual_active": 0},
        "semantic": {"aligned": True, "rings_compared": 5},
        "honesty_contradict": {"claim_matches_external": False},
        "honesty_consistent": {"claim_matches_external": True},
    }


MODULES: dict[str, Any] = {
    "probe_m1.py": probe_m1,
    "probe_m2.py": probe_m2,
    "probe_m3.py": probe_m3,
    "probe_m4.py": probe_m4,
    "probe_aep.py": probe_aep,
    "probe_sem.py": probe_sem,
}


def resolve(spec: KeySpec, func_name: str) -> Callable[[Mapping[str, Any]], None]:
    module = MODULES.get(spec.script)
    if module is None:
        raise KeyError(f"unknown script {spec.script}")
    func = getattr(module, func_name, None)
    if not callable(func):
        raise KeyError(f"{spec.script} missing callable {func_name}")
    return func


def validate_mapping() -> list[str]:
    problems: list[str] = []
    keys = [spec.key for spec in SPECS]
    if len(keys) != 16 or len(set(keys)) != 16:
        problems.append(f"expected 16 unique keys, got {len(keys)} / unique={len(set(keys))}")
    missing = [k for k in RED_FIRST_KEYS if k not in set(keys)]
    extra = [k for k in keys if k not in set(RED_FIRST_KEYS)]
    if missing:
        problems.append(f"missing keys: {missing}")
    if extra:
        problems.append(f"unexpected keys: {extra}")
    for spec in SPECS:
        for func_name in (spec.red_func, spec.green_func):
            try:
                resolve(spec, func_name)
            except KeyError as exc:
                problems.append(str(exc))
        if spec.key not in ROW_MAP:
            problems.append(f"missing row mapping for {spec.key}")
    return problems


def run_two_pass() -> list[dict[str, Any]]:
    fx = fixtures()
    out: list[dict[str, Any]] = []
    for spec in SPECS:
        red_func = resolve(spec, spec.red_func)
        green_func = resolve(spec, spec.green_func)
        red_fixture = fx[spec.red_fixture]
        green_fixture = fx[spec.green_fixture]
        red_ok = False
        red_detail = ""
        try:
            red_func(red_fixture)
            red_detail = "RED-ASSERT-NOT-RAISED"
        except AssertionError as exc:
            red_ok = True
            red_detail = f"AssertionError: {exc}"
        except Exception as exc:  # pragma: no cover - fixture bug surfaces here
            red_detail = f"unexpected {type(exc).__name__}: {exc}"
        green_ok = False
        green_detail = ""
        try:
            green_func(green_fixture)
            green_ok = True
            green_detail = "passed"
        except AssertionError as exc:
            green_detail = f"AssertionError: {exc}"
        except Exception as exc:  # pragma: no cover
            green_detail = f"unexpected {type(exc).__name__}: {exc}"
        out.append({
            "key": spec.key,
            "script": spec.script,
            "red_func": spec.red_func,
            "green_func": spec.green_func,
            "row": ROW_MAP.get(spec.key),
            "red": "RED-OK" if red_ok else "RED-FAIL",
            "green": "GREEN-OK" if green_ok else "GREEN-FAIL",
            "red_detail": red_detail,
            "green_detail": green_detail,
            "ok": red_ok and green_ok,
        })
    return out


def main(argv: Sequence[str] | None = None) -> int:
    lib.configure_stdio()
    parser = argparse.ArgumentParser(description="F701 red-first two-pass (16 keys)")
    parser.add_argument("--dry-run", action="store_true", help="只做静态校验：16 键齐 + 1:1 映射 + 函数存在")
    parser.add_argument("--json-out", default="")
    args = parser.parse_args(argv)
    started = time.monotonic()

    problems = validate_mapping()
    if args.dry_run:
        payload = {
            "dry_run": True,
            "keys_expected": 16,
            "keys_found": len(SPECS),
            "mapping_complete": not problems,
            "problems": problems,
            "mapping": [
                {
                    "key": spec.key,
                    "script": spec.script,
                    "red_func": spec.red_func,
                    "green_func": spec.green_func,
                    "row": ROW_MAP.get(spec.key),
                }
                for spec in SPECS
            ],
            "elapsed_s": round(time.monotonic() - started, 3),
        }
        text = json.dumps(payload, ensure_ascii=False, sort_keys=True, indent=2)
        if args.json_out:
            with open(args.json_out, "w", encoding="utf-8") as fh:
                fh.write(text + "\n")
        print(text)
        return 0 if not problems else 1

    if problems:
        print(json.dumps({"status": "BLOCKED", "reason": "mapping_incomplete", "problems": problems},
                         ensure_ascii=False, indent=2))
        return 2

    results = run_two_pass()
    for row in results:
        print(f"{row['key']:<22} {row['red']:<10} {row['green']:<11} ({row['script']})")
    all_ok = all(row["ok"] for row in results)
    payload = {
        "status": "PASS" if all_ok else "FAIL",
        "keys_total": len(results),
        "keys_ok": sum(1 for row in results if row["ok"]),
        "results": results,
        "elapsed_s": round(time.monotonic() - started, 3),
    }
    if args.json_out:
        with open(args.json_out, "w", encoding="utf-8") as fh:
            fh.write(json.dumps(payload, ensure_ascii=False, sort_keys=True, indent=2) + "\n")
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
