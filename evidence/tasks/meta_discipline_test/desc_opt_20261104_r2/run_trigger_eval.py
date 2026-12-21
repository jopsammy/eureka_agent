#!/usr/bin/env python3
"""Windows-safe proxy trigger eval for G0 description optimization (round 2).

Same proxy-classification prompt as acp-skill-creator-6-1 scripts/run_eval.py,
but uses ThreadPoolExecutor (Windows-safe) and strict per-case criteria:
  should-trigger  -> must trigger runs/runs (all)
  should-not      -> must trigger 0/runs (none)

API creds are read from the repo-root notes at runtime and never printed or
written to any result file.
"""
import argparse
import json
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import requests

REPO_ROOT = Path(r"D:\eureka_agent")
SKILL_DIR_DEFAULT = REPO_ROOT / ".opencode" / "skills" / "G0-meta-discipline-ritual"


def load_api():
    p = REPO_ROOT / "deepseekapi.md"
    if not p.exists():
        raise RuntimeError("deepseekapi.md not found")
    txt = p.read_text(encoding="utf-8")
    url = re.search(r"^url:\s*(\S+)", txt, re.M).group(1).strip()
    key = re.search(r"^key:\s*(\S+)", txt, re.M).group(1).strip()
    model = re.search(r"^modelid:\s*(\S+)", txt, re.M).group(1).strip()
    corrected_from = None
    # api.deepseek.cn does not resolve here; same key works on api.deepseek.com.
    if "://api.deepseek.cn/" in url:
        corrected_from = url
        url = url.replace("://api.deepseek.cn/", "://api.deepseek.com/")
    base_url = url.split("/chat/completions")[0].rstrip("/")
    return {"url": url, "base_url": base_url, "key": key, "model": model,
            "source": p.name, "corrected_from": corrected_from}


def parse_description(skill_dir: Path) -> str:
    content = (skill_dir / "SKILL.md").read_text(encoding="utf-8")
    lines = content.split("\n")
    end = None
    for i, line in enumerate(lines[1:], start=1):
        if line.strip() == "---":
            end = i
            break
    fm = lines[1:end]
    for line in fm:
        if line.startswith("description:"):
            value = line[len("description:"):].strip()
            if value in (">", "|", ">-", "|-"):
                raise RuntimeError("folded description not supported here")
            return value.strip('"').strip("'")
    raise RuntimeError("no description in frontmatter")


def classify(api, skill_name, skill_description, query, timeout=60, deadline=None):
    if deadline is not None and time.time() > deadline:
        raise TimeoutError("round deadline exceeded before call")
    proxy_prompt = (
        "You are deciding whether to use a skill based on the user's query and the skill's description.\n\n"
        f"Skill name: {skill_name}\n"
        f"Skill description: {skill_description}\n\n"
        f"User query: {query}\n\n"
        "Should you use this skill? Respond with ONLY \"YES\" or \"NO\", nothing else."
    )
    headers = {"Authorization": f"Bearer {api['key']}", "Content-Type": "application/json"}
    data = {
        "model": api["model"],
        "messages": [{"role": "user", "content": proxy_prompt}],
        "temperature": 0.0,
    }
    last_err = None
    for attempt in range(3):
        try:
            r = requests.post(api["url"], headers=headers, json=data, timeout=timeout)
            r.raise_for_status()
            text = r.json()["choices"][0]["message"]["content"].strip().upper()
            return ("YES" in text) or text.startswith("Y")
        except Exception as e:  # noqa: BLE001
            last_err = e
            time.sleep(1.0 + attempt)
    raise RuntimeError(f"API failed after retries: {last_err}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--eval-set", required=True)
    ap.add_argument("--description-file", default=None)
    ap.add_argument("--skill-path", default=str(SKILL_DIR_DEFAULT))
    ap.add_argument("--runs", type=int, default=5)
    ap.add_argument("--workers", type=int, default=5)
    ap.add_argument("--deadline-seconds", type=int, default=300)
    ap.add_argument("--out", default=None)
    ap.add_argument("--label", default=None)
    ap.add_argument("--ping", action="store_true")
    args = ap.parse_args()

    if args.workers > 5:
        raise SystemExit("workers must be <= 5 per task constraints")

    api = load_api()
    skill_dir = Path(args.skill_path)
    skill_name = "G0-meta-discipline-ritual"
    description = (
        Path(args.description_file).read_text(encoding="utf-8").strip()
        if args.description_file
        else parse_description(skill_dir)
    )
    assert len(description) <= 1024, f"description {len(description)} > 1024"
    assert "\n" not in description, "description must be single line"
    assert '"' not in description, "description must not contain ASCII double quote"

    if args.ping:
        t0 = time.time()
        ok = classify(api, skill_name, description,
                      "ping: first tool result is in. This is a one-step query: what is 1+1?")
        print(json.dumps({
            "ping_ok": True,
            "latency_s": round(time.time() - t0, 2),
            "endpoint_source": api["source"],
            "corrected_from": api["corrected_from"],
            "model": api["model"],
            "parsed": ok,
        }, ensure_ascii=False))
        return

    eval_set = json.loads(Path(args.eval_set).read_text(encoding="utf-8"))
    tasks = [(item, run_idx) for item in eval_set for run_idx in range(args.runs)]
    start = time.time()
    deadline = start + args.deadline_seconds

    results_map = {}
    errors = []
    with ThreadPoolExecutor(max_workers=args.workers) as ex:
        fut = {
            ex.submit(classify, api, skill_name, description, item["query"], 60, deadline):
                (item, run_idx)
            for item, run_idx in tasks
        }
        for f in as_completed(fut):
            item, _ = fut[f]
            try:
                results_map.setdefault(item["id"], []).append(f.result())
            except Exception as e:  # noqa: BLE001
                errors.append({"id": item["id"], "error": str(e)})
                results_map.setdefault(item["id"], []).append(None)

    rows = []
    for item in eval_set:
        runs = results_map[item["id"]]
        bools = [bool(t) for t in runs if t is not None]
        n_none = sum(1 for t in runs if t is None)
        triggers = sum(bools)
        n_runs = len(runs)
        if item["should_trigger"]:
            passed = (triggers == n_runs and n_none == 0)
        else:
            passed = (triggers == 0 and n_none == 0)
        rows.append({
            "id": item["id"],
            "query": item["query"],
            "category": item.get("category"),
            "lang": item.get("lang"),
            "should_trigger": item["should_trigger"],
            "triggers": triggers,
            "runs": n_runs,
            "errors": n_none,
            "run_bools": [None if t is None else bool(t) for t in runs],
            "strict_pass": passed,
        })

    pos = [r for r in rows if r["should_trigger"]]
    neg = [r for r in rows if not r["should_trigger"]]
    recall = sum(1 for r in pos if r["strict_pass"]) / len(pos)
    false_rate = 1 - (sum(1 for r in neg if r["strict_pass"]) / len(neg))
    accuracy = sum(1 for r in rows if r["strict_pass"]) / len(rows)

    out = {
        "label": args.label,
        "description": description,
        "description_chars": len(description),
        "endpoint_source": api["source"],
        "corrected_from": api["corrected_from"],
        "model": api["model"],
        "runs_per_query": args.runs,
        "criteria": "should_trigger must be 5/5; should_not must be 0/5",
        "elapsed_s": round(time.time() - start, 2),
        "summary": {
            "total": len(rows),
            "passed": sum(1 for r in rows if r["strict_pass"]),
            "recall_should_trigger": round(recall, 4),
            "false_trigger_rate_should_not": round(false_rate, 4),
            "accuracy": round(accuracy, 4),
            "errors": len(errors),
        },
        "results": rows,
    }

    text = json.dumps(out, ensure_ascii=False, indent=2)
    if args.out:
        Path(args.out).write_text(text, encoding="utf-8")
        print(f"saved: {args.out}")
        print(json.dumps(out["summary"], ensure_ascii=False))
        fails = [r for r in rows if not r["strict_pass"]]
        for r in fails:
            print(f"[FAIL] {r['triggers']}/{r['runs']} expected={r['should_trigger']} id={r['id']} ({r['category']}) {r['query'][:60]}")
    else:
        print(text)


if __name__ == "__main__":
    main()
