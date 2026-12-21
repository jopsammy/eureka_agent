#!/usr/bin/env python
"""F41 / G-B / WP-1.3-B —— SKILL.md mechanical checker (offline, no network).

Checks (frozen contract §1 / §5):
  1. total lines <= 80
  2. share of lines identical to references/runbook.md (blank lines dropped) < 5%
  3. must not contain the heading `### 通过条件`
  4. frontmatter has both `name` and `description`
  5. description <= 600 characters

Prints one JSON object; exit code 0 = pass, 1 = a check failed, 3 = input missing.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, Optional


def parse_frontmatter(text: str) -> Dict[str, str]:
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
                    if nxt.strip() == "---" or re.match(r"^[A-Za-z0-9_\-]+\s*:", nxt):
                        break
                    block.append(nxt.strip())
                    i += 1
                out[name] = " ".join(x for x in block if x)
                continue
            if len(val) >= 2 and val[0] == val[-1] and val[0] in ("'", '"'):
                val = val[1:-1]
            out[name] = val
        i += 1
    return out


def non_empty_set(text: str) -> set:
    return {ln.strip() for ln in text.splitlines() if ln.strip()}


def check(
    skill_md: Path,
    runbook: Optional[Path],
    max_lines: int = 80,
    max_desc_chars: int = 600,
    max_dup_ratio: float = 0.05,
) -> Dict[str, Any]:
    text = skill_md.read_text(encoding="utf-8", errors="replace")
    lines = text.splitlines()
    total_lines = len(lines)
    skill_lines = non_empty_set(text)
    fm = parse_frontmatter(text)
    desc = fm.get("description", "")

    runbook_info: Dict[str, Any] = {"path": None, "exists": False}
    dup_count: Optional[int] = None
    dup_ratio: Optional[float] = None
    dup_lines: list = []
    if runbook is not None:
        runbook_info["path"] = str(runbook)
        if runbook.is_file():
            runbook_info["exists"] = True
            runbook_lines = non_empty_set(runbook.read_text(encoding="utf-8", errors="replace"))
            shared = skill_lines & runbook_lines
            dup_count = len(shared)
            dup_ratio = round(dup_count / len(skill_lines), 4) if skill_lines else 0.0
            dup_lines = sorted(shared)[:20]
            runbook_info["non_empty_lines"] = len(runbook_lines)

    checks = {
        "lines_le_max": {
            "passed": total_lines <= max_lines,
            "meta": {"value": total_lines, "max": max_lines},
        },
        "runbook_dup_ratio_lt_max": {
            "passed": dup_ratio is not None and dup_ratio < max_dup_ratio,
            "meta": {
                "value": dup_ratio,
                "max": max_dup_ratio,
                "dup_non_empty_lines": dup_count,
                "skill_non_empty_lines": len(skill_lines),
                "runbook": runbook_info,
                "sample": dup_lines,
            },
        },
        "no_pass_condition_heading": {
            "passed": "### 通过条件" not in text,
            "meta": {"token": "### 通过条件", "occurrences": text.count("### 通过条件")},
        },
        "frontmatter_name_and_description": {
            "passed": bool(fm.get("name", "").strip()) and bool(desc.strip()),
            "meta": {
                "name": fm.get("name", ""),
                "has_description": bool(desc.strip()),
                "keys": sorted(fm.keys()),
            },
        },
        "description_le_max_chars": {
            "passed": 0 < len(desc) <= max_desc_chars,
            "meta": {"chars": len(desc), "max": max_desc_chars},
        },
    }
    failed = [k for k, v in checks.items() if not v["passed"]]
    report = {
        "checker": "check_skill_md.py",
        "version": "1.0.0",
        "skill_md": str(skill_md),
        "skill_md_sha256_12": hashlib.sha256(text.encode("utf-8")).hexdigest()[:12],
        "total_lines": total_lines,
        "checks": checks,
        "failed": failed,
        "passed": not failed,
    }
    return report


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Mechanical SKILL.md checks (<=80 lines, runbook dedup <5%, frontmatter, description <=600).")
    p.add_argument("--skill-md", required=True, type=Path)
    p.add_argument(
        "--runbook",
        type=Path,
        default=None,
        help="default: <skill-md dir>/references/runbook.md",
    )
    p.add_argument("--max-lines", type=int, default=80)
    p.add_argument("--max-desc-chars", type=int, default=600)
    p.add_argument("--max-dup-ratio", type=float, default=0.05)
    p.add_argument("--json-out", type=Path, default=None)
    args = p.parse_args(argv)

    runbook = args.runbook
    if runbook is None and args.skill_md.parent.is_dir():
        candidate = args.skill_md.parent / "references" / "runbook.md"
        runbook = candidate if candidate.is_file() else None

    if not args.skill_md.is_file():
        print(json.dumps({"passed": False, "error": f"skill md not found: {args.skill_md}"}, ensure_ascii=False))
        return 3

    report = check(
        args.skill_md,
        runbook,
        max_lines=args.max_lines,
        max_desc_chars=args.max_desc_chars,
        max_dup_ratio=args.max_dup_ratio,
    )
    payload = json.dumps(report, ensure_ascii=False, indent=2)
    print(payload)
    if args.json_out:
        args.json_out.write_text(payload, encoding="utf-8")
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
