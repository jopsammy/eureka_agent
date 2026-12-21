"""F701 A0-METER · 复算 CLI（只读本地证据，确定性、不联网）。

唯一依据：metrics_contract@0 §五（recompute_cli）。

用法：
  python modules/模块i_EurekaProkaryon/tests/fixtures/f701_eureka_prokaryon/metrics/recompute.py \
    --run run_0 --metric A_main_kernel --arm baseline --json-out <path>

输出必含：metric / arm / value / unit / samples_n / window_ms /
          source_files / source_fingerprint / status(PASS|FAIL|UNDECIDABLE)

同一输入必须同输出：文件按路径排序、字段排序输出；不读网络、不写证据目录。
"""

from __future__ import annotations

import argparse
import glob
import hashlib
import json
import os
import sys
from typing import Any, Mapping, Sequence

SIX = ("PASS", "FAIL", "BLOCKED", "UNDECIDABLE", "STALL", "TIMEOUT")
AEP_METRICS = ("aep_scale_events", "aep_migration", "aep_oom", "aep_split_brain")
SEM_METRICS = ("semantic_alignment", "honesty")
KNOWN_METRICS = (
    "A_main_kernel", "M1_additional", "throughput_queue", "memory_per_session",
    "crash_recovery",
) + AEP_METRICS + SEM_METRICS

_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(_HERE))))))
DEFAULT_RUNS_ROOT = os.path.join(_REPO_ROOT, "evidence", "kernel", "f701_eureka_prokaryon")


def fingerprint(paths: Sequence[str]) -> str:
    h = hashlib.sha256()
    for path in sorted(paths):
        h.update(os.path.basename(path).encode("utf-8"))
        try:
            with open(path, "rb") as fh:
                for chunk in iter(lambda: fh.read(65536), b""):
                    h.update(chunk)
        except OSError:
            h.update(b"<missing>")
    return h.hexdigest()


def candidate_files(runs_root: str, run: str, arm: str) -> list[str]:
    base = os.path.join(runs_root, run, arm)
    if not os.path.isdir(base):
        return []
    return sorted(glob.glob(os.path.join(base, "**", "*.json"), recursive=True))


def load_docs(paths: Sequence[str]) -> list[tuple[str, dict[str, Any]]]:
    docs: list[tuple[str, dict[str, Any]]] = []
    for path in paths:
        try:
            with open(path, "r", encoding="utf-8") as fh:
                data = json.load(fh)
        except (OSError, json.JSONDecodeError):
            continue
        if isinstance(data, Mapping):
            docs.append((path, dict(data)))
    return docs


def _status_from(value: Any) -> str:
    if isinstance(value, str) and value in SIX:
        return "UNDECIDABLE" if value not in ("PASS", "FAIL") else value
    return "UNDECIDABLE"


def extract(metric: str, doc: Mapping[str, Any]) -> dict[str, Any] | None:
    """从证据文档提取指标；不适配返回 None。"""
    doc_metric = doc.get("metric")
    if metric == "M1_additional":
        if doc_metric != "A_main_kernel":
            return None
        detail = ((doc.get("evidence") or {}).get("detail") or {})
        additional = detail.get("additional_ok")
        if additional is None:
            return None
        return {
            "value": bool(additional),
            "unit": "boolean",
            "status": "PASS" if additional else "FAIL",
            "samples_n": doc.get("samples_n", 0),
            "window_ms": doc.get("window_ms"),
            "reason": "" if additional else "additional_assertions_failed",
        }
    if doc_metric != metric:
        if metric in AEP_METRICS or metric in SEM_METRICS:
            checks = ((doc.get("evidence") or {}).get("checks") or {})
            if metric not in checks:
                return None
            row = checks[metric] or {}
            return {
                "value": (row.get("evidence") or {}).get("value", row.get("evidence")),
                "unit": row.get("unit", "invariant"),
                "status": _status_from(row.get("status")),
                "samples_n": doc.get("samples_n", 0),
                "window_ms": doc.get("window_ms"),
                "reason": row.get("reason", ""),
            }
        return None
    return {
        "value": doc.get("value"),
        "unit": doc.get("unit", ""),
        "status": _status_from(doc.get("status")),
        "samples_n": doc.get("samples_n", 0),
        "window_ms": doc.get("window_ms"),
        "reason": doc.get("reason", ""),
    }


def recompute(runs_root: str, run: str, metric: str, arm: str) -> dict[str, Any]:
    if metric not in KNOWN_METRICS:
        return {
            "metric": metric,
            "arm": arm,
            "value": None,
            "unit": "",
            "samples_n": 0,
            "window_ms": None,
            "source_files": [],
            "source_fingerprint": fingerprint([]),
            "status": "UNDECIDABLE",
            "reason": f"unsupported_metric: {metric}",
        }
    paths = candidate_files(runs_root, run, arm)
    docs = load_docs(paths)
    for path, doc in docs:
        found = extract(metric, doc)
        if found is not None:
            return {
                "metric": metric,
                "arm": arm,
                "value": found.get("value"),
                "unit": found.get("unit", ""),
                "samples_n": int(found.get("samples_n") or 0),
                "window_ms": found.get("window_ms"),
                "source_files": [path],
                "source_fingerprint": fingerprint([path]),
                "status": found.get("status", "UNDECIDABLE"),
                "reason": found.get("reason", ""),
            }
    return {
        "metric": metric,
        "arm": arm,
        "value": None,
        "unit": "",
        "samples_n": 0,
        "window_ms": None,
        "source_files": paths,
        "source_fingerprint": fingerprint(paths),
        "status": "UNDECIDABLE",
        "reason": "no_matching_evidence",
    }


def main(argv: Sequence[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    parser = argparse.ArgumentParser(description="F701 metrics recompute (offline, deterministic)")
    parser.add_argument("--run", required=True, help="run_<n>")
    parser.add_argument("--metric", required=True, help="|".join(KNOWN_METRICS))
    parser.add_argument("--arm", required=True, choices=("baseline", "fixed", "adaptive"))
    parser.add_argument("--runs-root", default=DEFAULT_RUNS_ROOT, help="证据根（默认 f701_eureka_prokaryon）")
    parser.add_argument("--evidence-dir", default="", help="直接指定证据目录（覆盖 --runs-root/--run/--arm）")
    parser.add_argument("--json-out", default="")
    args = parser.parse_args(argv)

    if args.evidence_dir:
        paths = sorted(glob.glob(os.path.join(args.evidence_dir, "**", "*.json"), recursive=True))
        docs = load_docs(paths)
        payload = None
        for path, doc in docs:
            found = extract(args.metric, doc)
            if found is not None:
                payload = {
                    "metric": args.metric,
                    "arm": args.arm,
                    "value": found.get("value"),
                    "unit": found.get("unit", ""),
                    "samples_n": int(found.get("samples_n") or 0),
                    "window_ms": found.get("window_ms"),
                    "source_files": [path],
                    "source_fingerprint": fingerprint([path]),
                    "status": found.get("status", "UNDECIDABLE"),
                    "reason": found.get("reason", ""),
                }
                break
        if payload is None:
            payload = {
                "metric": args.metric, "arm": args.arm, "value": None, "unit": "",
                "samples_n": 0, "window_ms": None, "source_files": paths,
                "source_fingerprint": fingerprint(paths),
                "status": "UNDECIDABLE", "reason": "no_matching_evidence",
            }
    else:
        payload = recompute(args.runs_root, args.run, args.metric, args.arm)

    text = json.dumps(payload, ensure_ascii=False, sort_keys=True, indent=2)
    if args.json_out:
        parent = os.path.dirname(os.path.abspath(args.json_out))
        if parent:
            os.makedirs(parent, exist_ok=True)
        with open(args.json_out, "w", encoding="utf-8") as fh:
            fh.write(text + "\n")
    print(text)
    return 0 if payload["status"] in ("PASS", "FAIL") else 4


if __name__ == "__main__":
    sys.exit(main())
