#!/usr/bin/env python
"""F41 / G-B / WP-1.3-B —— proxy trigger eval device (offline re-computable).

Reuses `acp-skill-creator-6-1/scripts/model_runner.py`:
  BackendConfig / BackendType.OPENAI_COMPATIBLE / OpenAICompatibleBackend.

The ONLY adaptation is a subclass overriding `run_text_query` (temperature=0.0,
max_tokens=8, per-call timeout). The proxy prompt template and the YES/NO
semantics stay byte-identical because the inherited `run_stream_query` still
builds the prompt and calls our `run_text_query`.

Frozen contract: test_reports/f41/skill_eval/EVAL_CONTRACT.md
  - parse: startswith("YES") -> trigger; startswith("NO") -> no_trigger;
           anything else -> undetermined (never folded into no_trigger)
  - batch: <= 16 cases, independent timing, code-level deadline per batch
  - concurrency <= 8, per-call timeout <= 30s, retry <= 1, attempts recorded
  - API error -> `error` field (sanitized: type + first 80 chars, keys stripped)
  - secret: read from deepseekapi.md into memory only; never printed/persisted

Exit codes: 0 = completed, 0 undetermined; 2 = completed, undetermined > 0;
            3 = BLOCKED (preflight / resource gate); 4 = budget exhausted (partial).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import statistics
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

try:
    import psutil
except ImportError:  # pragma: no cover
    psutil = None

DEVICE_VERSION = "1.0.0"
DEFAULT_SKILL_CREATOR_SCRIPTS = Path(
    r"D:\eureka_agent\.opencode\skills\acp-skill-creator-6-1\scripts"
)
DEFAULT_API_CONFIG = Path(r"D:\eureka_agent\deepseekapi.md")

# Contract §6 frozen mutation descriptions (SKILL.md body is never touched).
MUTATION_DESCRIPTIONS = {
    "M1": (
        "当任务涉及测试、验证、检查或排查时使用——提供通用的测试与检查步骤。"
        "Use when the task involves testing, verification, checking, or "
        "troubleshooting; provides generic testing and inspection steps."
    ),
    "M2": (
        "用于生成营销文案与社交媒体帖子。"
        "Use when writing marketing copy and social media posts."
    ),
}

PROTOCOL_NOTE = [
    "backend = OpenAICompatibleBackend (acp-skill-creator-6-1/scripts/model_runner.py)",
    "proxy prompt template + YES/NO semantics = inherited run_stream_query, unchanged",
    "sole adaptation = run_text_query override: temperature=0.0, max_tokens=8, "
    "per-call requests timeout <= min(--timeout, remaining batch deadline)",
    "parse = startswith('YES') -> trigger | startswith('NO') -> no_trigger | else undetermined",
    "retry <= 1; every call records attempts; API errors land in `error` (sanitized)",
]

# Empirically required on deepseek-flash (2026-11-20, this device's smoke):
# it is a reasoning model whose reasoning tokens are charged against max_tokens,
# so with max_tokens=8 and thinking ON the assistant `content` comes back EMPTY
# (finish_reason=length) -> undetermined. With thinking disabled the response is
# the plain 1-token "YES"/"NO". Prompt template is untouched.
THINKING_NOTE = (
    "request body adds thinking={'type':'disabled'} (deepseek-flash reasoning tokens "
    "count against max_tokens; without it max_tokens=8 yields empty content). "
    "Proxy prompt template / YES-NO semantics unchanged."
)

KEY_SHAPES = [
    re.compile(r"sk-[A-Za-z0-9_\-]{6,}"),
    re.compile(r"(?i)\bbearer\s+[A-Za-z0-9._\-]{6,}"),
    re.compile(r"(?i)\b(api[_-]?key|authorization)\b\s*[:=]\s*\S+"),
]


# --------------------------------------------------------------------------- #
# secret handling
# --------------------------------------------------------------------------- #
def load_api_config(path: Path) -> Dict[str, str]:
    """Read url/key/modelid from deepseekapi.md. Key stays in memory only."""
    text = path.read_text(encoding="utf-8", errors="replace")
    url = _grep_field(text, "url")
    key = _grep_field(text, "key")
    model = _grep_field(text, "modelid")
    if not url or not key or not model:
        raise ValueError("api config missing url/key/modelid field")
    base_url = re.sub(r"/chat/completions/?$", "", url.strip())
    return {
        "base_url": base_url,
        "api_key": key,
        "model": model,
        "file_sha256_8": hashlib.sha256(path.read_bytes()).hexdigest()[:8],
    }


def _grep_field(text: str, name: str) -> Optional[str]:
    m = re.search(rf"(?im)^\s*{re.escape(name)}\s*:\s*(.+?)\s*$", text)
    return m.group(1).strip() if m else None


def sanitize(msg: str, secret: Optional[str] = None) -> str:
    """Secret-free one-liner: strip key shapes, truncate to 80 chars."""
    s = str(msg)
    if secret:
        s = s.replace(secret, "<redacted>")
    for pat in KEY_SHAPES:
        s = pat.sub("<redacted>", s)
    s = " ".join(s.split())
    return s[:80]


# --------------------------------------------------------------------------- #
# skill description extraction
# --------------------------------------------------------------------------- #
def parse_frontmatter(text: str) -> Dict[str, str]:
    """Minimal YAML frontmatter reader (no dependency on PyYAML)."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}
    out: Dict[str, str] = {}
    i = 1
    while i < len(lines):
        line = lines[i]
        if line.strip() == "---":
            break
        m = re.match(r"^([A-Za-z0-9_\-]+)\s*:\s*(.*)$", line)
        if m:
            name, val = m.group(1), m.group(2).strip()
            if val in ("|", ">", "|-", ">-", ""):
                block, i = [], i + 1
                while i < len(lines):
                    nxt = lines[i]
                    if nxt.strip() == "---" or re.match(
                        r"^[A-Za-z0-9_\-]+\s*:", nxt
                    ):
                        break
                    block.append(nxt.strip())
                    i += 1
                out[name] = " ".join(x for x in block if x)
                continue
            out[name] = _unquote(val)
        i += 1
    return out


def _unquote(v: str) -> str:
    if len(v) >= 2 and v[0] == v[-1] and v[0] in ("'", '"'):
        return v[1:-1]
    return v


def load_skill_description(skill_md: Path) -> Dict[str, Any]:
    text = skill_md.read_text(encoding="utf-8", errors="replace")
    fm = parse_frontmatter(text)
    desc = fm.get("description", "").strip()
    return {
        "name": fm.get("name", "").strip(),
        "description": desc,
        "description_sha256_12": hashlib.sha256(desc.encode("utf-8")).hexdigest()[:12],
        "source": str(skill_md),
    }


# --------------------------------------------------------------------------- #
# cases
# --------------------------------------------------------------------------- #
def load_cases(path: Path) -> List[Dict[str, Any]]:
    text = path.read_text(encoding="utf-8")
    if path.suffix.lower() == ".jsonl":
        rows = [json.loads(x) for x in text.splitlines() if x.strip()]
    else:
        data = json.loads(text)
        if isinstance(data, dict):
            rows = data.get("cases") or data.get("evals") or []
        else:
            rows = data
    cases = []
    for idx, row in enumerate(rows, 1):
        ctype = str(row.get("type", "")).lower()
        if ctype in ("pos", "positive", "should_trigger"):
            ctype = "pos"
        elif ctype in ("neg", "negative", "should_not_trigger"):
            ctype = "neg"
        else:
            raise ValueError(f"case #{idx} has unknown type: {row.get('type')!r}")
        expected = row.get("expected")
        if expected not in ("trigger", "no_trigger"):
            expected = "trigger" if ctype == "pos" else "no_trigger"
        prompt = row.get("prompt") or row.get("query") or ""
        if not str(prompt).strip():
            raise ValueError(f"case #{idx} has empty prompt")
        cases.append(
            {
                "id": str(row.get("id") or f"c{idx:03d}"),
                "type": ctype,
                "prompt": str(prompt),
                "expected": expected,
                "rationale": row.get("rationale", ""),
            }
        )
    ids = [c["id"] for c in cases]
    if len(set(ids)) != len(ids):
        raise ValueError("duplicate case ids")
    return cases


def classify(raw: Optional[str]) -> str:
    r = (raw or "").strip().upper()
    if r.startswith("YES"):
        return "trigger"
    if r.startswith("NO"):
        return "no_trigger"
    return "undetermined"


# --------------------------------------------------------------------------- #
# backend
# --------------------------------------------------------------------------- #
def import_model_runner(scripts_dir: Path):
    if not scripts_dir.is_dir():
        raise SystemExit(f"[BLOCKED] skill-creator scripts dir not found: {scripts_dir}")
    sys.path.insert(0, str(scripts_dir))
    try:
        import model_runner  # noqa: F401
    finally:
        pass
    return model_runner


def make_backend_class(model_runner):
    OpenAIClaude = model_runner.OpenAICompatibleBackend
    BackendConfig = model_runner.BackendConfig
    BackendType = model_runner.BackendType

    class EvalBackend(OpenAIClaude):
        """Only adaptation allowed by the frozen contract."""

        def __init__(self, config, thinking: str = "disabled"):
            super().__init__(config)
            self._tls = threading.local()
            self.thinking = thinking

        def set_call_timeout(self, seconds: float) -> None:
            self._tls.call_timeout = max(1.0, float(seconds))

        def pop_error(self):
            err = getattr(self._tls, "last_error", None)
            self._tls.last_error = None
            return err

        def run_text_query(self, prompt: str) -> str:
            # Mirrors OpenAICompatibleBackend.run_text_query verbatim except:
            #   temperature 0.7 -> 0.0, + max_tokens 8, timeout bounded per call.
            self._tls.last_error = None
            cfg = self.config
            if not cfg.api_key:
                raise ValueError("api_key is required for OpenAI-compatible backend")
            if not cfg.base_url:
                raise ValueError("base_url is required for OpenAI-compatible backend")
            url = f"{cfg.base_url.rstrip('/')}/chat/completions"
            headers = {
                "Authorization": f"Bearer {cfg.api_key}",
                "Content-Type": "application/json",
            }
            data = {
                "model": cfg.model or "gpt-4-turbo",
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0.0,
                "max_tokens": 8,
            }
            if self.thinking == "disabled":
                data["thinking"] = {"type": "disabled"}
            timeout = getattr(self._tls, "call_timeout", None) or cfg.timeout
            try:
                import requests

                response = requests.post(
                    url, headers=headers, json=data, timeout=timeout
                )
                response.raise_for_status()
                result = response.json()
                return result["choices"][0]["message"]["content"]
            except Exception as exc:  # re-raised; captured for sanitized evidence
                self._tls.last_error = exc
                raise

    return EvalBackend, BackendConfig, BackendType


# --------------------------------------------------------------------------- #
# results
# --------------------------------------------------------------------------- #
@dataclass
class CallBudget:
    limit: int
    used: int = 0
    lock: threading.Lock = field(default_factory=threading.Lock)
    exhausted: bool = False

    def take(self) -> bool:
        with self.lock:
            if self.used >= self.limit:
                self.exhausted = True
                return False
            self.used += 1
            return True


@dataclass
class BatchStat:
    batch: int
    calls: int = 0
    started: str = ""
    finished: str = ""
    elapsed_s: float = 0.0
    partial: bool = False
    deadline_hit: bool = False
    undetermined: int = 0
    errors: int = 0
    inflight_abandoned: int = 0
    max_concurrency: int = 0


class ConcurrencyGauge:
    """High-water mark of simultaneously running workers (proves the <=8 cap)."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self.current = 0
        self.peak = 0

    def enter(self) -> None:
        with self._lock:
            self.current += 1
            self.peak = max(self.peak, self.current)

    def leave(self) -> None:
        with self._lock:
            self.current -= 1


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def chunked(seq: List[Any], size: int) -> List[List[Any]]:
    return [seq[i : i + size] for i in range(0, len(seq), size)]


def rss_mb() -> Optional[int]:
    if not psutil:
        return None
    try:
        return int(psutil.Process().memory_info().rss / 1048576)
    except Exception:
        return None


def avail_mb() -> Optional[int]:
    if not psutil:
        return None
    try:
        return int(psutil.virtual_memory().available / 1048576)
    except Exception:
        return None


# --------------------------------------------------------------------------- #
# runner
# --------------------------------------------------------------------------- #
def run_cases(
    backend,
    cases: List[Dict[str, Any]],
    skill_ctx: Dict[str, str],
    *,
    batch_size: int,
    concurrency: int,
    call_timeout: float,
    deadline_s: float,
    budget: CallBudget,
    out_dir: Path,
    secret: str,
    log,
) -> Dict[str, Any]:
    results: List[Dict[str, Any]] = []
    stats: List[BatchStat] = []
    rss_peak = rss_mb()
    started_iso = utc_now()
    t0 = time.monotonic()
    batches = chunked(cases, batch_size)

    for bi, batch in enumerate(batches, 1):
        stat = BatchStat(batch=bi, started=utc_now())
        bstart = time.monotonic()
        deadline = bstart + deadline_s
        done: Dict[str, Dict[str, Any]] = {}
        gauge = ConcurrencyGauge()

        def work(case: Dict[str, Any]) -> Dict[str, Any]:
            gauge.enter()
            try:
                return _work(case)
            finally:
                gauge.leave()

        def _work(case: Dict[str, Any]) -> Dict[str, Any]:
            case_started = time.monotonic()
            attempts = 0
            raw: Optional[str] = None
            last_error: Optional[str] = None
            predicted = "undetermined"
            while attempts < 2:  # retry <= 1
                remaining = deadline - time.monotonic()
                if remaining <= 0.05:
                    return {
                        "id": case["id"],
                        "type": case["type"],
                        "expected": case["expected"],
                        "predicted": "undetermined",
                        "raw": raw,
                        "attempts": attempts,
                        "latency_s": round(time.monotonic() - case_started, 3),
                        "error": "batch_deadline_exceeded",
                    }
                if not budget.take():
                    return {
                        "id": case["id"],
                        "type": case["type"],
                        "expected": case["expected"],
                        "predicted": "undetermined",
                        "raw": raw,
                        "attempts": attempts,
                        "latency_s": round(time.monotonic() - case_started, 3),
                        "error": "call_budget_exhausted",
                    }
                attempts += 1
                backend.set_call_timeout(min(call_timeout, max(1.0, deadline - time.monotonic())))
                try:
                    _flag, raw = backend.run_stream_query(case["prompt"], skill_ctx)
                except Exception as exc:  # defensive; inherited path swallows errors
                    last_error = f"{type(exc).__name__}: {sanitize(exc, secret)}"
                    raw = None
                    continue
                err = backend.pop_error()
                if err is not None:
                    last_error = f"{type(err).__name__}: {sanitize(err, secret)}"
                    raw = None
                    continue
                predicted = classify(raw)
                if predicted != "undetermined":
                    break
                # undetermined answer -> one retry allowed by contract
            return {
                "id": case["id"],
                "type": case["type"],
                "expected": case["expected"],
                "predicted": predicted,
                "raw": (raw if raw is not None else None),
                "attempts": attempts,
                "latency_s": round(time.monotonic() - case_started, 3),
                "error": last_error,
            }

        executor = ThreadPoolExecutor(max_workers=max(1, min(concurrency, len(batch))))
        try:
            futures = {executor.submit(work, c): c for c in batch}
            pending = set(futures)
            while pending:
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    stat.deadline_hit = True
                    stat.partial = True
                    stat.inflight_abandoned = max(stat.inflight_abandoned, len(pending))
                    break
                try:
                    for fut in as_completed(pending, timeout=remaining):
                        pending.discard(fut)
                        case = futures[fut]
                        try:
                            done[case["id"]] = fut.result()
                        except Exception as exc:  # worker bug, never silently pass
                            done[case["id"]] = {
                                "id": case["id"],
                                "type": case["type"],
                                "expected": case["expected"],
                                "predicted": "undetermined",
                                "raw": None,
                                "attempts": 0,
                                "latency_s": None,
                                "error": f"worker_error: {type(exc).__name__}: "
                                f"{sanitize(exc, secret)}",
                            }
                except TimeoutError:
                    stat.deadline_hit = True
                    stat.partial = True
                    stat.inflight_abandoned = max(stat.inflight_abandoned, len(pending))
                    break
        finally:
            executor.shutdown(wait=False, cancel_futures=True)

        # fill anything unfinished with an explicit non-PASS marker
        for case in batch:
            if case["id"] not in done:
                done[case["id"]] = {
                    "id": case["id"],
                    "type": case["type"],
                    "expected": case["expected"],
                    "predicted": "undetermined",
                    "raw": None,
                    "attempts": 0,
                    "latency_s": None,
                    "error": "batch_deadline_exceeded",
                }

        rows = [done[c["id"]] for c in batch]
        for row in rows:
            if row["predicted"] == "undetermined":
                stat.undetermined += 1
            if row["error"]:
                stat.errors += 1
            if row["error"] in ("batch_deadline_exceeded", "call_budget_exhausted"):
                stat.deadline_hit = True
                stat.partial = True
        stat.calls = sum(int(r.get("attempts") or 0) for r in rows)
        stat.max_concurrency = gauge.peak
        stat.elapsed_s = round(time.monotonic() - bstart, 3)
        stat.finished = utc_now()
        results.extend(rows)
        stats.append(stat)

        batch_path = out_dir / f"batch_{bi}.jsonl"
        with batch_path.open("w", encoding="utf-8") as fh:
            for row in rows:
                fh.write(json.dumps(row, ensure_ascii=False) + "\n")
            fh.flush()
            os.fsync(fh.fileno())

        log(
            f"batch {bi}/{len(batches)}: cases={len(rows)} calls={stat.calls} "
            f"elapsed_s={stat.elapsed_s} undetermined={stat.undetermined} "
            f"errors={stat.errors} partial={stat.partial} deadline_hit={stat.deadline_hit} "
            f"max_concurrency={stat.max_concurrency} inflight_abandoned={stat.inflight_abandoned}"
        )

        cur_rss = rss_mb()
        if cur_rss and (rss_peak is None or cur_rss > rss_peak):
            rss_peak = cur_rss
        if cur_rss and cur_rss > 1024:
            log(f"[STOP] RSS {cur_rss}MB > 1024MB hard gate; halting further batches")
            break
        if budget.exhausted:
            log("[STOP] call budget exhausted; halting further batches")
            break

    # cases never executed because of an early halt must still be reported
    seen = {r["id"] for r in results}
    for case in cases:
        if case["id"] not in seen:
            results.append(
                {
                    "id": case["id"],
                    "type": case["type"],
                    "expected": case["expected"],
                    "predicted": "undetermined",
                    "raw": None,
                    "attempts": 0,
                    "latency_s": None,
                    "error": "not_executed_batch_halt",
                }
            )

    elapsed = round(time.monotonic() - t0, 3)
    return {
        "rows": results,
        "stats": stats,
        "started_iso": started_iso,
        "finished_iso": utc_now(),
        "elapsed_s": elapsed,
        "rss_peak_mb": rss_peak,
        "budget_used": budget.used,
        "budget_exhausted": budget.exhausted,
    }


def summarize(rows: List[Dict[str, Any]], stats: List[BatchStat], run_meta: Dict[str, Any]) -> Dict[str, Any]:
    pos = [r for r in rows if r["type"] == "pos"]
    neg = [r for r in rows if r["type"] == "neg"]
    pos_hit = sum(1 for r in pos if r["predicted"] == "trigger")
    neg_false = sum(1 for r in neg if r["predicted"] == "trigger")
    undet = [r for r in rows if r["predicted"] == "undetermined"]
    errored = [r for r in rows if r["error"]]
    lat = [r["latency_s"] for r in rows if isinstance(r.get("latency_s"), (int, float))]

    def pct(values, p):
        if not values:
            return None
        ordered = sorted(values)
        if len(ordered) == 1:
            return round(ordered[0], 3)
        k = (len(ordered) - 1) * p
        lo, hi = int(k), min(int(k) + 1, len(ordered) - 1)
        return round(ordered[lo] + (ordered[hi] - ordered[lo]) * (k - lo), 3)

    summary = {
        "device": "run_trigger_eval.py",
        "device_version": DEVICE_VERSION,
        "started_at": run_meta["started_iso"],
        "finished_at": run_meta["finished_iso"],
        "elapsed_s": run_meta["elapsed_s"],
        "protocol_note": run_meta.get("protocol_note", PROTOCOL_NOTE),
        **{k: v for k, v in run_meta.items() if k not in ("rows", "stats")},
        "batches": [
            {
                "batch": s.batch,
                "started": s.started,
                "finished": s.finished,
                "elapsed_s": s.elapsed_s,
                "calls": s.calls,
                "partial": s.partial,
                "deadline_hit": s.deadline_hit,
                "undetermined": s.undetermined,
                "errors": s.errors,
                "max_concurrency": s.max_concurrency,
                "inflight_abandoned": s.inflight_abandoned,
            }
            for s in stats
        ],
        "totals": {
            "cases": len(rows),
            "calls": sum(s.calls for s in stats),
            "calls_inflight_abandoned": sum(s.inflight_abandoned for s in stats),
            "max_concurrency": max([s.max_concurrency for s in stats] or [0]),
            "pos_total": len(pos),
            "pos_trigger": pos_hit,
            "pos_missed": len(pos) - pos_hit,
            "neg_total": len(neg),
            "neg_false_trigger": neg_false,
            "neg_clean": len(neg) - neg_false,
            "undetermined": len(undet),
            "errors": len(errored),
        },
        "latency": {
            "p50_s": pct(lat, 0.50),
            "p95_s": pct(lat, 0.95),
            "max_s": round(max(lat), 3) if lat else None,
            "n": len(lat),
        },
        "undetermined_ids": [r["id"] for r in undet],
    }
    return summary


# --------------------------------------------------------------------------- #
# self check
# --------------------------------------------------------------------------- #
def self_check(args, cases, skill_meta, api) -> int:
    from urllib.parse import urlparse

    host = urlparse(api["base_url"]).netloc
    real_desc = skill_meta.get("description", "")
    effective_desc = real_desc if args.mode == "real" else MUTATION_DESCRIPTIONS[args.mode]
    report = {
        "device_version": DEVICE_VERSION,
        "skill_creator_scripts": str(args.skill_creator_scripts),
        "skill_creator_import_ok": "model_runner" in sys.modules,
        "cases_file": str(args.cases),
        "cases_file_exists": args.cases.is_file(),
        "cases_total": len(cases),
        "cases_pos": sum(1 for c in cases if c["type"] == "pos"),
        "cases_neg": sum(1 for c in cases if c["type"] == "neg"),
        "skill_md": str(args.skill_md),
        "skill_md_exists": args.skill_md.is_file(),
        "skill_name": skill_meta.get("name", ""),
        "description_chars": len(skill_meta.get("description", "")),
        "description_sha256_12": skill_meta.get("description_sha256_12"),
        "effective_description_sha256_12": hashlib.sha256(
            effective_desc.encode("utf-8")
        ).hexdigest()[:12],
        "mutation_description_sha256_12": {
            m: hashlib.sha256(d.encode("utf-8")).hexdigest()[:12]
            for m, d in MUTATION_DESCRIPTIONS.items()
        },
        "mutation_overrides_description_only": True,
        "mode": args.mode,
        "thinking": args.thinking,
        "base_url_host": host,
        "base_url_present": bool(api["base_url"]),
        "provider_endpoint": api.get("endpoint_meta"),
        "model": api["model"],
        "api_key_present": bool(api["api_key"]),
        "api_key_file_sha256_8": api["file_sha256_8"],
        "out_dir": str(args.out_dir),
        "out_dir_exists": args.out_dir.is_dir(),
        "avail_mb": avail_mb(),
        "rss_mb": rss_mb(),
        "network_calls_made": 0,
    }
    print(json.dumps(report, ensure_ascii=False, indent=2))
    ok = all(
        [
            report["skill_creator_import_ok"],
            report["cases_file_exists"],
            report["cases_total"] > 0,
            report["skill_md_exists"],
            report["base_url_present"],
            report["api_key_present"],
            report["out_dir_exists"],
        ]
    )
    print(f"SELF_CHECK={'OK' if ok else 'FAIL'} (no requests sent)")
    return 0 if ok else 1


# --------------------------------------------------------------------------- #
# grading.json (contract §7)
# --------------------------------------------------------------------------- #
def build_grading(summary: Dict[str, Any], rows: List[Dict[str, Any]]) -> Dict[str, Any]:
    t = summary["totals"]
    return {
        "skill_name": summary.get("skill_name", ""),
        "generated_at": utc_now(),
        "device": "run_trigger_eval.py",
        "device_version": DEVICE_VERSION,
        "mode": summary["mode"],
        "only_type": summary.get("only_type"),
        "description_sha256_12": summary["description_sha256_12"],
        "cases_file": summary["cases_file"],
        "skill_md": summary["skill_md"],
        "thinking": summary.get("thinking"),
        "provider_endpoint": summary.get("provider_endpoint"),
        "protocol_note": summary.get("protocol_note"),
        "api_key_present": summary.get("api_key_present"),
        "api_key_file_sha256_8": summary.get("api_key_file_sha256_8"),
        "batching": summary.get("batching"),
        "summary": {
            "pos_hits": t["pos_trigger"],
            "pos_total": t["pos_total"],
            "pos_missed_ids": [r["id"] for r in rows if r["type"] == "pos" and r["predicted"] != "trigger"],
            "neg_misfires": t["neg_false_trigger"],
            "neg_total": t["neg_total"],
            "neg_misfire_ids": [r["id"] for r in rows if r["type"] == "neg" and r["predicted"] == "trigger"],
            "undetermined": t["undetermined"],
            "undetermined_ids": summary.get("undetermined_ids", []),
            "errors": t["errors"],
            "cases": t["cases"],
            "calls": t["calls"],
            "calls_inflight_abandoned": t.get("calls_inflight_abandoned", 0),
            "max_concurrency": t.get("max_concurrency", 0),
            "p50_s": summary["latency"]["p50_s"],
            "p95_s": summary["latency"]["p95_s"],
            "max_s": summary["latency"]["max_s"],
            "elapsed_s": summary["elapsed_s"],
            "batches": summary["batches"],
        },
        "cases": rows,
    }


# --------------------------------------------------------------------------- #
# cli
# --------------------------------------------------------------------------- #
def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description=(
            "F41 WP-1.3-B proxy trigger eval device (reuses acp-skill-creator-6-1 "
            "OpenAICompatibleBackend; only temperature/max_tokens/timeout adapted)."
        )
    )
    p.add_argument("--cases", required=True, type=Path, help="evals.json or fixtures (.json/.jsonl)")
    p.add_argument("--skill-md", required=True, type=Path, help="SKILL.md (description source)")
    p.add_argument("--out-dir", required=True, type=Path, help="run-scoped evidence dir")
    p.add_argument("--batch-size", type=int, default=16)
    p.add_argument("--concurrency", type=int, default=8)
    p.add_argument("--timeout", type=float, default=30.0, help="per-call timeout seconds (<=30)")
    p.add_argument("--deadline-s", type=float, default=300.0, help="code-level per-batch deadline")
    p.add_argument("--mode", choices=["real", "M1", "M2"], default="real")
    p.add_argument("--limit", type=int, default=None, help="first N cases (recorded in summary)")
    p.add_argument(
        "--only-type",
        choices=["pos", "neg"],
        default=None,
        help="restrict run to one case type (contract v1.1.0 red-first slicing: M2=pos, M1=neg)",
    )
    p.add_argument("--grading-out", type=Path, default=None, help="write grading.json here")
    p.add_argument("--red-first", action="store_true", help="run real + M2 + M1 and emit redfirst.json")
    p.add_argument("--max-calls", type=int, default=200, help="hard global call budget")
    p.add_argument(
        "--thinking",
        choices=["disabled", "default"],
        default="disabled",
        help="deepseek-flash reasoning switch (see THINKING_NOTE); recorded in protocol_note",
    )
    p.add_argument("--api-config", type=Path, default=DEFAULT_API_CONFIG)
    p.add_argument(
        "--base-url-override",
        default=None,
        help="explicit provider host override (logged in summary; contract default = file url)",
    )
    p.add_argument("--skill-creator-scripts", type=Path, default=DEFAULT_SKILL_CREATOR_SCRIPTS)
    p.add_argument("--self-check", action="store_true", help="structure self-check, sends no request")
    p.add_argument("--no-mem-gate", action="store_true", help="skip avail>=6144MB gate (debug only)")
    return p


def main(argv: Optional[List[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    args.out_dir.mkdir(parents=True, exist_ok=True)
    (args.out_dir / "run.log").touch(exist_ok=True)
    log_path = args.out_dir / "run.log"

    def log(msg: str) -> None:
        line = f"[{datetime.now().strftime('%H:%M:%S')}] {msg}"
        print(line)
        with log_path.open("a", encoding="utf-8") as fh:
            fh.write(line + "\n")

    try:
        cases = load_cases(args.cases)
    except Exception as exc:
        print(f"[BLOCKED] cannot load cases: {type(exc).__name__}: {sanitize(exc)}")
        return 3
    if args.only_type:
        total_before = len(cases)
        cases = [c for c in cases if c["type"] == args.only_type]
        log(f"only_type={args.only_type}: {total_before} -> {len(cases)} cases")
        if not cases:
            log(f"[BLOCKED] no cases of type {args.only_type}")
            return 3
    try:
        api = load_api_config(args.api_config)
    except Exception as exc:
        print(f"[BLOCKED] cannot load api config: {type(exc).__name__}: {sanitize(exc)}")
        return 3
    if not args.skill_md.is_file():
        print(f"[BLOCKED] skill md not found: {args.skill_md}")
        return 3
    skill_meta = load_skill_description(args.skill_md)

    file_host = re.sub(r"^https?://", "", api["base_url"]).split("/")[0]
    endpoint_source = "api_config_file"
    if args.base_url_override:
        api["base_url"] = re.sub(
            r"/chat/completions/?$", "", args.base_url_override.strip().rstrip("/")
        )
        endpoint_source = "cli_override"
    eff_host = re.sub(r"^https?://", "", api["base_url"]).split("/")[0]
    api["endpoint_meta"] = {
        "source": endpoint_source,
        "file_base_url_host": file_host,
        "effective_base_url_host": eff_host,
    }

    if args.self_check:
        import_model_runner(args.skill_creator_scripts)
        return self_check(args, cases, skill_meta, api)

    seq_mb = avail_mb()
    log(f"preflight: avail_mb={seq_mb} rss_mb={rss_mb()} cases={len(cases)} mode={args.mode}")
    if not args.no_mem_gate and seq_mb is not None and seq_mb < 6144:
        log(f"[BLOCKED] avail_mb={seq_mb} < 6144 hard gate; no request sent")
        return 3
    if not 1 <= args.concurrency <= 8:
        log(f"[BLOCKED] --concurrency {args.concurrency} outside 1..8")
        return 3
    if not 0 < args.timeout <= 30:
        log(f"[BLOCKED] --timeout {args.timeout} outside (0,30]")
        return 3
    if args.limit is not None and args.limit <= 0:
        log("[BLOCKED] --limit must be positive")
        return 3

    if args.mode == "real":
        description = skill_meta["description"]
    else:
        description = MUTATION_DESCRIPTIONS[args.mode]
    if not description:
        log("[BLOCKED] empty skill description; cannot run proxy eval")
        return 3
    desc_sha12 = hashlib.sha256(description.encode("utf-8")).hexdigest()[:12]
    skill_ctx = {
        "skill_name": skill_meta.get("name") or args.skill_md.parent.name,
        "skill_description": description,
    }

    budget = CallBudget(limit=args.max_calls)
    model_runner = import_model_runner(args.skill_creator_scripts)
    EvalBackend, BackendConfig, BackendType = make_backend_class(model_runner)
    backend = EvalBackend(
        BackendConfig(
            type=BackendType.OPENAI_COMPATIBLE,
            model=api["model"],
            api_key=api["api_key"],
            base_url=api["base_url"],
            timeout=int(min(30, max(1, round(args.timeout)))),
            extra_kwargs={},
        ),
        thinking=args.thinking,
    )

    def run_mode(mode: str, out_sub: Path) -> Dict[str, Any]:
        out_sub.mkdir(parents=True, exist_ok=True)
        if mode == "real":
            desc = skill_meta["description"]
        else:
            desc = MUTATION_DESCRIPTIONS[mode]
        ctx = {
            "skill_name": skill_ctx["skill_name"],
            "skill_description": desc,
        }
        selected = cases[: args.limit] if args.limit else cases
        log(f"mode={mode} cases={len(selected)} desc_sha256_12={hashlib.sha256(desc.encode()).hexdigest()[:12]}")
        run_meta = run_cases(
            backend,
            selected,
            ctx,
            batch_size=args.batch_size,
            concurrency=args.concurrency,
            call_timeout=args.timeout,
            deadline_s=args.deadline_s,
            budget=budget,
            out_dir=out_sub,
            secret=api["api_key"],
            log=lambda m: log(f"[{mode}] {m}"),
        )
        rows_path = out_sub / "rows.jsonl"
        with rows_path.open("w", encoding="utf-8") as fh:
            for row in run_meta["rows"]:
                fh.write(json.dumps(row, ensure_ascii=False) + "\n")
        run_meta.update(
            {
                "mode": mode,
                "description_sha256_12": hashlib.sha256(desc.encode("utf-8")).hexdigest()[:12],
                "base_url_host": re.sub(r"^https?://", "", api["base_url"]).split("/")[0],
                "model": api["model"],
                "api_key_present": bool(api["api_key"]),
                "api_key_file_sha256_8": api["file_sha256_8"],
                "provider_endpoint": api["endpoint_meta"],
                "cases_file": str(args.cases),
                "thinking": args.thinking,
                "protocol_note": PROTOCOL_NOTE
                + ([THINKING_NOTE] if args.thinking == "disabled" else []),
                "skill_md": str(args.skill_md),
                "limit_applied": args.limit,
                "only_type": args.only_type,
                "batching": {
                    "batch_size": args.batch_size,
                    "concurrency": args.concurrency,
                    "timeout_s": args.timeout,
                    "deadline_s": args.deadline_s,
                    "max_calls": args.max_calls,
                },
                "resource": {
                    "avail_mb_before": seq_mb,
                    "rss_mb_peak": run_meta["rss_peak_mb"],
                },
                "skill_name": skill_ctx["skill_name"],
            }
        )
        summary = summarize(run_meta["rows"], run_meta["stats"], run_meta)
        (out_sub / "summary.json").write_text(
            json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        if args.grading_out and not args.red_first:
            args.grading_out.parent.mkdir(parents=True, exist_ok=True)
            args.grading_out.write_text(
                json.dumps(
                    build_grading(summary, run_meta["rows"]), ensure_ascii=False, indent=2
                ),
                encoding="utf-8",
            )
            log(f"grading written: {args.grading_out}")
        t = summary["totals"]
        log(
            f"[{mode}] done: pos {t['pos_trigger']}/{t['pos_total']}, "
            f"neg false-trigger {t['neg_false_trigger']}/{t['neg_total']}, "
            f"undetermined={t['undetermined']} calls={t['calls']} "
            f"elapsed_s={summary['elapsed_s']} p50={summary['latency']['p50_s']}"
        )
        return summary

    def stamp() -> str:
        return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")

    if args.red_first:
        log("red-first two-run protocol: real -> M2 -> M1 (contract §6)")
        base = args.out_dir / f"{stamp()}_redfirst"
        real = run_mode("real", base / "real")
        m2 = run_mode("M2", base / "M2")
        m1 = run_mode("M1", base / "M1")
        checks = {
            "real_green": real["totals"]["pos_trigger"] == real["totals"]["pos_total"]
            and real["totals"]["neg_false_trigger"] == 0
            and real["totals"]["undetermined"] == 0,
            "M2_pos_hit_le_24": m2["totals"]["pos_trigger"] <= 24,
            "M1_neg_false_ge_3": m1["totals"]["neg_false_trigger"] >= 3,
        }
        redfirst = {
            "protocol": "contract §6 two-run (real green / M2 pos-sensitive / M1 neg-sensitive)",
            "timestamp": utc_now(),
            "runs": {
                "real": real["totals"],
                "M2": {**m2["totals"], "description_sha256_12": m2["description_sha256_12"]},
                "M1": {**m1["totals"], "description_sha256_12": m1["description_sha256_12"]},
            },
            "checks": checks,
            "red_first_ok": all(checks.values()),
            "limit_applied": args.limit,
            "calls_total": budget.used,
        }
        (base / "redfirst.json").write_text(
            json.dumps(redfirst, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        (base / "redfirst_M2.json").write_text(
            json.dumps(redfirst["runs"]["M2"], ensure_ascii=False, indent=2), encoding="utf-8"
        )
        (base / "redfirst_M1.json").write_text(
            json.dumps(redfirst["runs"]["M1"], ensure_ascii=False, indent=2), encoding="utf-8"
        )
        log(f"red_first_ok={redfirst['red_first_ok']} checks={checks}")
        return 0 if redfirst["red_first_ok"] else 2

    summary = run_mode(args.mode, args.out_dir)
    if summary["totals"]["undetermined"] > 0:
        log(f"[WARN] undetermined={summary['totals']['undetermined']} -> not PASS")
        return 2
    if budget.exhausted:
        log("[WARN] call budget exhausted before all cases were executed")
        return 4
    return 0


if __name__ == "__main__":
    sys.exit(main())
