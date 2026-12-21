# -*- coding: utf-8 -*-
"""Trigger-recall evaluator for kongming-spec-forge.

Protocol (frozen):
  - Each case = one independent request to deepseek-flash.
  - Prompt carries ONLY skill name + description + the case `task` text.
    It MUST NOT carry id / expected / reason / category / domain.
  - temperature=0, max_tokens=300, base=https://api.deepseek.com/v1.
  - 5 runs per case; should-trigger passes iff 5/5 trigger=true;
    should-not passes iff 0/5 trigger=true (all false), all 5 parsed.
  - concurrency <=5, per-request timeout 30s, code-level deadline, stall detection,
    memory guard, checkpoint/resume (JSONL append).

Usage:
  python eval_trigger.py --cases cases.json --description-file desc.txt \
      --out results.json --ckpt results.jsonl --max-seconds 270
"""
import argparse
import hashlib
import json
import os
import re
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor, wait, FIRST_COMPLETED

import requests

KEY_FILE = r"D:\eureka_agent\deepseekapi.md"
BASE_URL = "https://api.deepseek.com/v1"
MODEL = "deepseek-flash"
MAX_TOKENS = 2048
TEMPERATURE = 0
PER_REQ_TIMEOUT = (10, 30)   # connect, read
STALL_SECONDS = 30
RSS_LIMIT_MB = 1024
AVAIL_MIN_MB = 6144

SYSTEM_PROMPT = (
    "你是一个 skill 触发判定器。给定一个可用 skill 的名称与 description，"
    "以及用户即将开始的一项任务，判断「在任务开始时是否应调用这个 skill」。"
    "只依据 skill 的 description 与任务内容做判断，不要臆测隐藏信息。"
    "输出必须是严格 JSON（不要 markdown 代码块、不要额外文字）："
    '{"trigger": true 或 false, "reason": "一句话理由"}'
)


def read_key():
    with open(KEY_FILE, "r", encoding="utf-8", errors="replace") as f:
        t = f.read()
    m = re.search(r"sk-[A-Za-z0-9]{10,}", t)
    if not m:
        raise RuntimeError("no api key found in key file")
    return m.group(0)


def build_user_prompt(name, description, task):
    # IMPORTANT: only `task` is interpolated after the label. No id/expected/reason.
    return (
        "可用 skill\n"
        f"名称：{name}\n"
        "description：\n"
        f"{description}\n\n"
        "用户任务：\n"
        f"{task}\n\n"
        "请判断任务开始时是否应调用该 skill，仅输出 JSON。"
    )


def parse_trigger(text):
    if text is None:
        return None, ""
    s = text.strip()
    # strip markdown fence if present
    s = re.sub(r"^```(?:json)?\s*", "", s)
    s = re.sub(r"\s*```$", "", s)
    try:
        obj = json.loads(s)
        if isinstance(obj, dict) and isinstance(obj.get("trigger"), bool):
            return obj["trigger"], str(obj.get("reason", ""))
    except Exception:
        pass
    i, j = s.find("{"), s.rfind("}")
    if i != -1 and j > i:
        try:
            obj = json.loads(s[i:j + 1])
            if isinstance(obj, dict) and isinstance(obj.get("trigger"), bool):
                return obj["trigger"], str(obj.get("reason", ""))
        except Exception:
            pass
    return None, s[:200]


def mem_avail_mb():
    import psutil
    return psutil.virtual_memory().available / (1024 * 1024)


def proc_rss_mb():
    import psutil
    return psutil.Process().memory_info().rss / (1024 * 1024)


def call_once(key, name, description, task):
    prompt = build_user_prompt(name, description, task)
    # harness assertion: the task appears verbatim, and no label fields are injected
    assert task in prompt, "task not embedded verbatim"
    assert '"trigger"' not in prompt, "label token leaked into prompt"
    assert '"not"' not in prompt, "label token leaked into prompt"
    payload = {
        "model": MODEL,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ],
        "temperature": TEMPERATURE,
        "max_tokens": MAX_TOKENS,
        "stream": False,
    }
    headers = {"Authorization": f"Bearer {key}", "Content-Type": "application/json"}
    last_err = None
    for attempt in range(4):
        try:
            r = requests.post(
                BASE_URL + "/chat/completions",
                headers=headers, json=payload, timeout=PER_REQ_TIMEOUT,
            )
            if r.status_code in (429, 500, 502, 503, 504) and attempt < 3:
                time.sleep(2 + attempt * 3)
                continue
            r.raise_for_status()
            data = r.json()
            ch = data["choices"][0]
            content = ch["message"].get("content") or ""
            finish = ch.get("finish_reason")
            if not content.strip():
                last_err = f"empty_content finish={finish}"
                if attempt < 3:
                    time.sleep(1 + attempt)
                    continue
                return {"parse_ok": False, "trigger": None,
                        "reason": last_err, "raw": "", "finish_reason": finish}
            trig, reason = parse_trigger(content)
            if trig is None and attempt < 3:
                last_err = f"unparsed finish={finish}: {content[:120]}"
                time.sleep(1 + attempt)
                continue
            return {"parse_ok": trig is not None, "trigger": trig,
                    "reason": reason[:300], "raw": content[:500],
                    "finish_reason": finish}
        except Exception as e:
            last_err = f"{type(e).__name__}: {str(e)[:200]}"
            if attempt < 3:
                time.sleep(2 + attempt * 3)
                continue
    return {"parse_ok": False, "trigger": None, "reason": last_err or "error", "raw": ""}


def load_ckpt(path):
    done = {}
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    o = json.loads(line)
                    done.setdefault(o["case_id"], {})[o["run_idx"]] = o
                except Exception:
                    continue
    return done


def write_progress(completed, total):
    """Heartbeat for the F40 adapter (TEST_WALL_PROGRESS_FILE)."""
    prog = os.environ.get("TEST_WALL_PROGRESS_FILE")
    if not prog:
        return
    try:
        with open(prog, "a", encoding="utf-8") as pf:
            pf.write(json.dumps({"completed": completed, "total": total,
                                 "ts": round(time.time(), 3)}) + "\n")
    except Exception:
        pass


def aggregate(cases, done, runs_per_case):
    out = []
    for c in cases:
        recs = done.get(c["id"], {})
        runs = []
        for k in range(runs_per_case):
            r = recs.get(k)
            runs.append(r if r else {"parse_ok": False, "trigger": None, "reason": "MISSING"})
        parsed = all(x.get("parse_ok") and isinstance(x.get("trigger"), bool) for x in runs)
        hits = sum(1 for x in runs if x.get("trigger") is True)
        if c["expected"] == "trigger":
            passed = parsed and hits == runs_per_case
        else:
            passed = parsed and hits == 0
        out.append({
            "id": c["id"], "category": c["category"], "expected": c["expected"],
            "runs": runs, "hits": hits, "parsed": parsed, "pass": passed,
        })
    return out


def summarize(results):
    trig = [r for r in results if r["expected"] == "trigger"]
    nott = [r for r in results if r["expected"] == "not"]
    by_cat = {}
    for r in results:
        d = by_cat.setdefault(r["category"], {"total": 0, "pass": 0})
        d["total"] += 1
        d["pass"] += 1 if r["pass"] else 0
    return {
        "trigger_total": len(trig), "trigger_pass": sum(1 for r in trig if r["pass"]),
        "not_total": len(nott), "not_pass": sum(1 for r in nott if r["pass"]),
        "failed": [r["id"] for r in results if not r["pass"]],
        "by_category": by_cat,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cases", required=True)
    ap.add_argument("--description-file", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--ckpt", required=True)
    ap.add_argument("--max-seconds", type=int, default=270)
    ap.add_argument("--workers", type=int, default=5)
    ap.add_argument("--runs", type=int, default=5)
    ap.add_argument("--description-sha256", required=True)
    args = ap.parse_args()

    # resource guard must be available; fail-closed if psutil is missing
    try:
        import psutil  # noqa: F401
    except Exception as e:
        raise RuntimeError("psutil is required for the resource guard (fail-closed)") from e

    # protocol constraints (fail-closed)
    if not (1 <= args.workers <= 5):
        raise SystemExit("--workers must be in 1..5 (protocol constraint)")
    if args.runs != 5:
        raise SystemExit("--runs must be exactly 5 (protocol constraint)")

    start = time.monotonic()
    key = read_key()
    print("key=***")
    with open(args.cases, "r", encoding="utf-8") as f:
        cases_raw = f.read()
    payload = json.loads(cases_raw)
    cases = payload["cases"]
    name = payload.get("skill_name", "kongming-spec-forge")
    with open(args.description_file, "r", encoding="utf-8") as f:
        description = f.read().strip()
    desc_sha = hashlib.sha256(description.encode("utf-8")).hexdigest()
    if args.description_sha256:
        assert desc_sha == args.description_sha256, (
            f"description sha256 mismatch: {desc_sha} != {args.description_sha256}")
    print(f"description_sha256={desc_sha}")

    # checkpoint binding: refuse to mix results from different cases/description/run-config
    meta_path = args.ckpt + ".meta.json"
    cases_sha = hashlib.sha256(cases_raw.encode("utf-8")).hexdigest()
    meta = {
        "cases_sha256": cases_sha,
        "description_sha256": desc_sha,
        "skill_name": name,
        "model": MODEL,
        "temperature": TEMPERATURE,
        "max_tokens": MAX_TOKENS,
        "runs": args.runs,
        "base_url": BASE_URL,
    }
    if os.path.exists(meta_path):
        old = json.load(open(meta_path, "r", encoding="utf-8"))
        if old != meta:
            raise SystemExit("checkpoint meta mismatch (cases/description changed); use a new ckpt file")
    else:
        json.dump(meta, open(meta_path, "w", encoding="utf-8"), indent=2)
    print(f"cases_sha256={cases_sha}")

    # anti-side-channel: shuffle order; only `task` is ever fed
    import random
    order = list(cases)
    random.Random(20261104).shuffle(order)

    done = load_ckpt(args.ckpt)
    jobs = []
    for c in order:
        have = done.get(c["id"], {})
        for k in range(args.runs):
            if k not in have:
                jobs.append((c, k))

    if not jobs:
        print("no outstanding jobs; aggregating")
    else:
        print(f"outstanding runs: {len(jobs)} | workers={args.workers} | max_seconds={args.max_seconds}")

    last_progress = time.monotonic()
    aborted = None
    lock = threading.Lock()
    total_runs = len(cases) * args.runs
    write_progress(sum(len(v) for v in done.values()), total_runs)
    if jobs:
        ex = ThreadPoolExecutor(max_workers=args.workers)
        futs = {ex.submit(call_once, key, name, description, c["task"]): (c, k) for c, k in jobs}
        pending = set(futs)
        try:
            while pending:
                finished, pending = wait(pending, timeout=2, return_when=FIRST_COMPLETED)
                for fut in finished:
                    c, k = futs[fut]
                    try:
                        res = fut.result()
                    except Exception as e:
                        res = {"parse_ok": False, "trigger": None, "reason": f"future:{e}", "raw": ""}
                    rec = {"case_id": c["id"], "run_idx": k, **res}
                    with lock:
                        with open(args.ckpt, "a", encoding="utf-8") as f:
                            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
                        done.setdefault(c["id"], {})[k] = rec
                        write_progress(sum(len(v) for v in done.values()), total_runs)
                    last_progress = time.monotonic()
                now = time.monotonic()
                if now - start > args.max_seconds:
                    aborted = "deadline"
                    break
                if now - last_progress > STALL_SECONDS:
                    aborted = "stall"
                    break
                try:
                    avail = mem_avail_mb()
                    rss = proc_rss_mb()
                except Exception as e:
                    aborted = f"resource-guard-error {type(e).__name__}"
                    break
                if avail < AVAIL_MIN_MB or rss > RSS_LIMIT_MB:
                    aborted = f"resource avail={avail:.0f}MB rss={rss:.0f}MB"
                    break
        finally:
            for fut in pending:
                fut.cancel()
            ex.shutdown(wait=False, cancel_futures=True)

    done = load_ckpt(args.ckpt)
    results = aggregate(cases, done, args.runs)
    summary = summarize(results)
    total_outstanding = sum(1 for c in cases for k in range(args.runs)
                            if k not in done.get(c["id"], {}))
    wall = round(time.monotonic() - start, 1)
    output = {
        "skill_name": name, "model": MODEL, "temperature": TEMPERATURE,
        "max_tokens": MAX_TOKENS, "runs_per_case": args.runs,
        "base_url": BASE_URL,
        "description": description,
        "description_sha256": desc_sha, "cases_sha256": cases_sha,
        "wall_seconds": wall, "aborted": aborted,
        "outstanding_runs": total_outstanding,
        "summary": summary, "results": results,
    }
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)

    print(f"wall={wall}s aborted={aborted} outstanding={total_outstanding}")
    print(f"trigger {summary['trigger_pass']}/{summary['trigger_total']}  "
          f"not {summary['not_pass']}/{summary['not_total']}")
    if summary["failed"]:
        print("failed:", ",".join(summary["failed"]))
    # exit 2 means incomplete / aborted / unparseable (rerun or investigate; do not treat as product red)
    unparsed = sum(1 for r in results for x in r["runs"] if not x.get("parse_ok"))
    print(f"unparsed_runs={unparsed}")
    sys.exit(2 if (total_outstanding > 0 or aborted or unparsed > 0) else 0)


if __name__ == "__main__":
    main()
