#!/usr/bin/env python3
"""Windows-safe proxy trigger eval for G0 description optimization.

Equivalent to acp-skill-creator-6-1 scripts/run_eval.py (same proxy-classification
prompt), but uses ThreadPoolExecutor instead of ProcessPoolExecutor so it is safe
on Windows. API credentials are read from the repo root API notes at runtime and
never printed or written.

Usage:
  python run_trigger_eval.py --eval-set eval_set.json [--description-file desc.txt]
                             [--skill-path <skill dir>] [--runs 3] [--workers 6]
                             [--out results.json] [--ping]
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
    for name in ("deepseekapi.md", "deepseekapi-oc.md"):
        p = REPO_ROOT / name
        if not p.exists():
            continue
        txt = p.read_text(encoding="utf-8")
        url = re.search(r"^url:\s*(\S+)", txt, re.M).group(1).strip()
        key = re.search(r"^key:\s*(\S+)", txt, re.M).group(1).strip()
        model = re.search(r"^modelid:\s*(\S+)", txt, re.M).group(1).strip()
        corrected_from = None
        # The primary note lists api.deepseek.cn, but that host does not resolve on
        # this machine; the same key is served by api.deepseek.com (matches the
        # opencode provider config). Record the correction, never the key.
        if "://api.deepseek.cn/" in url:
            corrected_from = url
            url = url.replace("://api.deepseek.cn/", "://api.deepseek.com/")
        base_url = url.split("/chat/completions")[0].rstrip("/")
        return {"url": url, "base_url": base_url, "key": key, "model": model,
                "source": name, "corrected_from": corrected_from}
    raise RuntimeError("no API note found")


def parse_description(skill_dir: Path) -> str:
    content = (skill_dir / "SKILL.md").read_text(encoding="utf-8")
    lines = content.split("\n")
    end = None
    for i, line in enumerate(lines[1:], start=1):
        if line.strip() == "---":
            end = i
            break
    fm = lines[1:end]
    i = 0
    while i < len(fm):
        line = fm[i]
        if line.startswith("description:"):
            value = line[len("description:"):].strip()
            if value in (">", "|", ">-", "|-"):
                cont = []
                i += 1
                while i < len(fm) and (fm[i].startswith("  ") or fm[i].startswith("\t")):
                    cont.append(fm[i].strip())
                    i += 1
                return " ".join(cont)
            return value.strip('"').strip("'")
        i += 1
    raise RuntimeError("no description in frontmatter")


def classify(api, skill_name, skill_description, query, timeout=60):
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
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--threshold", type=float, default=0.5)
    ap.add_argument("--out", default=None)
    ap.add_argument("--label", default=None)
    ap.add_argument("--ping", action="store_true")
    args = ap.parse_args()

    api = load_api()
    skill_dir = Path(args.skill_path)
    skill_name = "G0-meta-discipline-ritual"
    description = (
        Path(args.description_file).read_text(encoding="utf-8").strip()
        if args.description_file
        else parse_description(skill_dir)
    )

    if args.ping:
        ok = classify(api, skill_name, description, "ping: just answer YES to confirm connectivity")
        print(json.dumps({
            "ping_ok": True,
            "endpoint_source": api["source"],
            "corrected_from": api["corrected_from"],
            "model": api["model"],
            "parsed": ok,
        }))
        return

    eval_set = json.loads(Path(args.eval_set).read_text(encoding="utf-8"))
    tasks = []
    for item in eval_set:
        for run_idx in range(args.runs):
            tasks.append((item, run_idx))

    results_map = {}
    with ThreadPoolExecutor(max_workers=args.workers) as ex:
        fut = {
            ex.submit(classify, api, skill_name, description, item["query"]): (item, run_idx)
            for item, run_idx in tasks
        }
        for f in as_completed(fut):
            item, _ = fut[f]
            results_map.setdefault(item["id"], []).append(f.result())

    rows = []
    for item in eval_set:
        triggers = results_map[item["id"]]
        rate = sum(1 for t in triggers if t) / len(triggers)
        passed = (rate >= args.threshold) if item["should_trigger"] else (rate < args.threshold)
        rows.append({
            "id": item["id"],
            "query": item["query"],
            "category": item.get("category"),
            "lang": item.get("lang"),
            "should_trigger": item["should_trigger"],
            "triggers": sum(1 for t in triggers if t),
            "runs": len(triggers),
            "trigger_rate": round(rate, 3),
            "pass": passed,
        })

    pos = [r for r in rows if r["should_trigger"]]
    neg = [r for r in rows if not r["should_trigger"]]
    recall = sum(1 for r in pos if r["pass"]) / len(pos) if pos else 0.0
    false_rate = sum(1 for r in neg if not r["pass"]) / len(neg) if neg else 0.0
    accuracy = sum(1 for r in rows if r["pass"]) / len(rows)

    out = {
        "label": args.label,
        "description": description,
        "description_chars": len(description),
        "endpoint_source": api["source"],
        "corrected_from": api["corrected_from"],
        "model": api["model"],
        "runs_per_query": args.runs,
        "threshold": args.threshold,
        "summary": {
            "total": len(rows),
            "passed": sum(1 for r in rows if r["pass"]),
            "recall_should_trigger": round(recall, 3),
            "false_trigger_rate_should_not": round(false_rate, 3),
            "accuracy": round(accuracy, 3),
        },
        "results": rows,
    }

    text = json.dumps(out, ensure_ascii=False, indent=2)
    if args.out:
        Path(args.out).write_text(text, encoding="utf-8")
        print(f"saved: {args.out}")
        print(json.dumps(out["summary"], ensure_ascii=False))
        for r in rows:
            print(f"[{'PASS' if r['pass'] else 'FAIL'}] {r['triggers']}/{r['runs']} expected={r['should_trigger']} id={r['id']} ({r['category']}) {r['query'][:50]}")
    else:
        print(text)


if __name__ == "__main__":
    main()
