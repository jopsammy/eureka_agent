# -*- coding: utf-8 -*-
"""Extract a skill's frontmatter name/description from SKILL.md.

Usage:
  python skill_desc.py --skill-md <path> [--out <desc.txt>]

Prints JSON: {name, description, desc_len, desc_sha256, body_sha256}
description is the unquoted YAML scalar value (fallback: raw text after 'description:').
body_sha256 is sha256 of everything after the closing frontmatter '---\n'.
"""
import argparse
import hashlib
import io
import json
import re
import sys

import yaml


def split_frontmatter(text):
    m = re.match(r"^---\r?\n(.*?)\r?\n---\r?\n?", text, re.S)
    if not m:
        raise RuntimeError("no frontmatter")
    fm = m.group(1)
    body = text[m.end():]
    return fm, body


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--skill-md", required=True)
    ap.add_argument("--out", default="")
    args = ap.parse_args()

    with io.open(args.skill_md, "r", encoding="utf-8") as f:
        text = f.read()
    fm, body = split_frontmatter(text)
    meta = yaml.safe_load(fm) or {}
    name = meta.get("name", "")
    desc = meta.get("description", "")
    if not isinstance(desc, str):
        desc = str(desc)
    if desc.strip() in ("-", ""):
        # no auto-recall description
        desc = ""
    if args.out:
        with io.open(args.out, "w", encoding="utf-8", newline="") as f:
            f.write(desc)
    out = {
        "name": name,
        "description": desc,
        "desc_len": len(desc),
        "desc_sha256": hashlib.sha256(desc.encode("utf-8")).hexdigest(),
        "body_sha256": hashlib.sha256(body.encode("utf-8")).hexdigest(),
    }
    json.dump(out, sys.stdout, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
