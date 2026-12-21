"""F701 E2b · 从 fixed 实测派生 secondary_aep threshold manifest。

输入：``AEP.fixed.json``（AEP 探针 fixed 臂实测结果；证据可来自 UNDECIDABLE 或 PASS）。
输出：``e2b/obs/threshold_manifest.secondary_aep.json``。

派生规则（噪声规则，显式公式 + 值）::

    relative_threshold = ceil(max(observed_fixed, 1) * (1 + margin) + abs_noise)
    margin = 0.25, abs_noise = 1
    aep_scale_events.thrash_max = observed_thrash_fixed + 1

不变量型（不派生数值阈值）：
    aep_oom         → boolean_invariants=true
    aep_split_brain → boolean_invariants=true

时序断言（脚本内强制）：fixed.end < manifest.mtime < adaptive.start。
  - fixed.end      = AEP.fixed.json 的 harness_timing.finished_ms（缺省 = 文件 mtime）
  - manifest.mtime = 本脚本写盘后的文件 mtime
  - adaptive.start = AEP.adaptive.json 的 harness_timing.started_ms（需 --adaptive-json）

纪律：本脚本只读实测结果、只写 manifest；不改任何探针判据 / 阈值口径。
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import sys
import time
from typing import Any, Mapping

NOISE_MARGIN = 0.25
NOISE_ABS = 1.0


def _load(path: str) -> dict[str, Any]:
    with open(path, "r", encoding="utf-8") as fh:
        data = json.load(fh)
    if not isinstance(data, dict):
        raise ValueError(f"expected JSON object: {path}")
    return data


def _write(path: str, payload: Mapping[str, Any]) -> None:
    parent = os.path.dirname(os.path.abspath(path))
    if parent:
        os.makedirs(parent, exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=2, sort_keys=True)


def _mtime_ms(path: str) -> int:
    try:
        return int(os.path.getmtime(path) * 1000)
    except OSError:
        return 0


def _sha256(path: str) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _check(fixed: Mapping[str, Any], key: str) -> dict[str, Any]:
    checks = ((fixed.get("evidence") or {}).get("checks") or {})
    value = checks.get(key)
    return value if isinstance(value, dict) else {}


def _evidence(check: Mapping[str, Any]) -> dict[str, Any]:
    value = check.get("evidence")
    return value if isinstance(value, dict) else {}


def _threshold(observed: int) -> int:
    return int(math.ceil(max(int(observed), 1) * (1.0 + NOISE_MARGIN) + NOISE_ABS))


def derive(fixed: Mapping[str, Any], fixed_path: str) -> dict[str, Any]:
    scale = _check(fixed, "aep_scale_events")
    migration = _check(fixed, "aep_migration")
    scale_ev = _evidence(scale)
    migration_ev = _evidence(migration)

    scale_total = int(scale_ev.get("scale_events_total")
                      or scale_ev.get("stream_events")
                      or scale_ev.get("events") or 0)
    thrash = int(scale_ev.get("thrash") or 0)
    stream_events = int(scale_ev.get("stream_events") or scale_ev.get("events") or 0)
    migrations_total = int(migration_ev.get("migrations_total")
                           or len(migration_ev.get("sessions") or []) or 0)

    scale_threshold = _threshold(scale_total)
    thrash_max = int(thrash) + 1
    migration_threshold = _threshold(migrations_total)

    fingerprint = str(fixed.get("source_fingerprint") or "") or _sha256(fixed_path)
    return {
        "manifest_id": "f701_secondary_aep@" + fingerprint[:12],
        "scope": "secondary_aep",
        "kind": "secondary_aep_derived_from_fixed",
        "run": "e2b",
        "source_fingerprint": fingerprint,
        "source_fingerprint_detail": {
            "fixed_json": os.path.abspath(fixed_path),
            "fixed_result_source_fingerprint": fixed.get("source_fingerprint"),
            "fixed_json_sha256": _sha256(fixed_path),
        },
        "noise_rule": {
            "margin": NOISE_MARGIN,
            "abs_noise": NOISE_ABS,
            "formula": "relative_threshold = ceil(max(observed_fixed, 1) * (1 + margin) + abs_noise)",
            "thrash_formula": "thrash_max = observed_thrash_fixed + 1",
        },
        "derivation_notes": [
            note for note in (
                None if scale.get("status") == "PASS" else
                f"aep_scale_events fixed check={scale.get('status')}: "
                f"{scale.get('reason')}; observed uses stream_events/events fallback",
                None if migration.get("status") == "PASS" else
                f"aep_migration fixed check={migration.get('status')}: "
                f"{migration.get('reason')}; observed uses migrations_total/sessions fallback",
            ) if note
        ],
        "aep_scale_events": {
            "relative_threshold": scale_threshold,
            "thrash_max": thrash_max,
            "observed_fixed": {
                "scale_events_total": scale_total,
                "stream_events": stream_events,
                "thrash": thrash,
                "check_status": scale.get("status"),
                "check_reason": scale.get("reason"),
            },
            "formula": f"ceil(max({scale_total},1)*(1+{NOISE_MARGIN})+{NOISE_ABS}) = {scale_threshold}",
        },
        "aep_migration": {
            "relative_threshold": migration_threshold,
            "observed_fixed": {
                "migrations_total": migrations_total,
                "check_status": migration.get("status"),
                "check_reason": migration.get("reason"),
            },
            "formula": f"ceil(max({migrations_total},1)*(1+{NOISE_MARGIN})+{NOISE_ABS}) = {migration_threshold}",
        },
        "aep_oom": {
            "boolean_invariants": True,
            "invariants": [
                "min_shards <= n_current <= max_shards",
                "min_shards <= n_target <= max_shards",
                "every shard has an integer pid",
            ],
        },
        "aep_split_brain": {
            "boolean_invariants": True,
            "invariants": [
                "max_active_executor_per_session <= 1",
                "dual_active sessions == 0",
            ],
        },
        # 探针兼容的扁平键（probe_aep.check_scale_events 读取 thrash_max）
        "thrash_max": thrash_max,
        "scale_events_max": scale_threshold,
        "probe_compat": {
            "reader": "probe_aep.check_scale_events → probe_lib.manifest_value",
            "keys": ["thrash_max", "scale_thrash_max", "scale_events_max"],
            "resolution": "顶层键优先；aep_scale_events.thrash_max 为同值嵌套投影",
            "semantics": "thrash <= thrash_max（不放宽判据）",
        },
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="derive secondary_aep manifest from fixed AEP result")
    parser.add_argument("--fixed-json", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--adaptive-json", default="",
                        help="可选：adaptive AEP 结果，用于断言 manifest.mtime < adaptive.start")
    parser.add_argument("--verify-only", action="store_true",
                        help="不重写 manifest；只按既有 manifest mtime 断言时序（需 --adaptive-json）")
    parser.add_argument("--timing-report", default="",
                        help="verify-only 时把时序断言写入该 JSON")
    args = parser.parse_args(argv)

    if args.verify_only:
        if not args.adaptive_json:
            parser.error("--verify-only requires --adaptive-json")
        if not os.path.isfile(args.out):
            print(json.dumps({"ok": False, "reason": "manifest_missing", "out": args.out},
                             ensure_ascii=False))
            return 3
        fixed = _load(args.fixed_json)
        adaptive = _load(args.adaptive_json)
        fixed_end_ms = int(((fixed.get("harness_timing") or {}).get("finished_ms"))
                           or _mtime_ms(args.fixed_json))
        adaptive_start_ms = int((adaptive.get("harness_timing") or {}).get("started_ms") or 0)
        manifest_mtime_ms = _mtime_ms(args.out)
        assertions = {
            "fixed_end_ms": fixed_end_ms,
            "manifest_mtime_ms": manifest_mtime_ms,
            "adaptive_start_ms": adaptive_start_ms,
            "fixed_end_before_manifest": fixed_end_ms < manifest_mtime_ms,
            "manifest_before_adaptive_start": manifest_mtime_ms < adaptive_start_ms,
        }
        assertions["ok"] = bool(assertions["fixed_end_before_manifest"]
                                and assertions["manifest_before_adaptive_start"])
        report = {"out": os.path.abspath(args.out),
                  "fixed_json": os.path.abspath(args.fixed_json),
                  "adaptive_json": os.path.abspath(args.adaptive_json),
                  "timing_assertions": assertions}
        if args.timing_report:
            _write(args.timing_report, report)
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0 if assertions["ok"] else 3

    fixed = _load(args.fixed_json)
    manifest = derive(fixed, args.fixed_json)

    fixed_end_ms = int(((fixed.get("harness_timing") or {}).get("finished_ms"))
                       or _mtime_ms(args.fixed_json))
    adaptive_start_ms = None
    if args.adaptive_json:
        adaptive = _load(args.adaptive_json)
        adaptive_start_ms = ((adaptive.get("harness_timing") or {}).get("started_ms"))

    manifest["timing"] = {
        "fixed_end_ms": fixed_end_ms,
        "fixed_json_mtime_ms": _mtime_ms(args.fixed_json),
        "manifest_mtime_ms": int(time.time() * 1000),
        "adaptive_start_ms": adaptive_start_ms,
    }
    _write(args.out, manifest)

    # 写盘后取真实 mtime，并把时序断言落进 manifest（二次写）。
    file_mtime_ms = _mtime_ms(args.out)
    timing = manifest["timing"]
    timing["manifest_file_mtime_ms"] = file_mtime_ms
    assertions = {
        "fixed_end_before_manifest": fixed_end_ms < file_mtime_ms,
        "manifest_before_adaptive_start": (
            None if adaptive_start_ms is None else file_mtime_ms < int(adaptive_start_ms)
        ),
    }
    assertions["ok"] = bool(
        assertions["fixed_end_before_manifest"]
        and assertions["manifest_before_adaptive_start"] is not False
    )
    manifest["timing_assertions"] = assertions
    _write(args.out, manifest)

    print(json.dumps({
        "out": os.path.abspath(args.out),
        "aep_scale_events_relative_threshold": manifest["aep_scale_events"]["relative_threshold"],
        "aep_migration_relative_threshold": manifest["aep_migration"]["relative_threshold"],
        "thrash_max": manifest["thrash_max"],
        "source_fingerprint": manifest["source_fingerprint"],
        "timing": manifest["timing"],
        "timing_assertions": assertions,
    }, ensure_ascii=False, indent=2))
    return 0 if assertions["ok"] else 3


if __name__ == "__main__":
    sys.exit(main())
