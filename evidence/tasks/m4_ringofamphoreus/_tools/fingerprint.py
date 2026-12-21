# -*- coding: utf-8 -*-
"""Write a UTF-8 fingerprint JSON for a SKILL.md (name/description/len/sha256/body_sha256)."""
import argparse
import hashlib
import io
import json
import re
import yaml


def split_frontmatter(text):
    m = re.match(r"^---\r?\n(.*?)\r?\n---\r?\n?", text, re.S)
    if not m:
        raise RuntimeError("no frontmatter")
    return m.group(1), text[m.end():]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--skill-md", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--desc-out", default="")
    args = ap.parse_args()

    text = io.open(args.skill_md, "r", encoding="utf-8").read()
    fm, body = split_frontmatter(text)
    meta = yaml.safe_load(fm) or {}
    name = meta.get("name", "")
    desc = meta.get("description", "")
    if not isinstance(desc, str):
        desc = str(desc)
    out = {
        "name": name,
        "description": desc,
        "desc_len": len(desc),
        "desc_sha256": hashlib.sha256(desc.encode("utf-8")).hexdigest(),
        "body_sha256": hashlib.sha256(body.encode("utf-8")).hexdigest(),
    }
    io.open(args.out, "w", encoding="utf-8").write(json.dumps(out, ensure_ascii=False, indent=2))
    if args.desc_out:
        io.open(args.desc_out, "w", encoding="utf-8", newline="").write(desc)
    print("wrote", args.out)


if __name__ == "__main__":
    main()
