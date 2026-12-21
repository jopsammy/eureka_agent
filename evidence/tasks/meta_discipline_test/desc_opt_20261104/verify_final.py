#!/usr/bin/env python3
"""Independent final verification of the four G0 SKILL.md copies."""
import hashlib
import json
from pathlib import Path

PATHS = {
    "eureka_opencode": Path(r"D:\eureka_agent\.opencode\skills\G0-meta-discipline-ritual\SKILL.md"),
    "eureka_doteureka": Path(r"D:\eureka_agent\.eureka\skills\G0-meta-discipline-ritual\SKILL.md"),
    "jixiehua_opencode": Path(r"D:\机械化内存整理\.opencode\skills\G0-meta-discipline-ritual\SKILL.md"),
    "native_opencode": Path(r"D:\opencode与deepseek原生输出测试\.opencode\skills\G0-meta-discipline-ritual\SKILL.md"),
}
SNAP = Path(r"D:\eureka_agent\.trae\documents\meta-discipline-ritual_20261104\p7a\snapshots")


def sha_bytes(b):
    return hashlib.sha256(b).hexdigest()


def parse(text):
    lines = text.split("\n")
    delims = [i for i, l in enumerate(lines) if l.strip() == "---"]
    end = delims[1]
    fm = lines[1:end]
    name = desc = None
    for l in fm:
        if l.startswith("name:"):
            name = l.split(":", 1)[1].strip().strip('"').strip("'")
        if l.startswith("description:"):
            desc = l.split(":", 1)[1].strip().strip('"').strip("'")
    body = "\n".join(lines[end + 1:])
    return name, desc, body, len(text.splitlines())


def main():
    out = {"files": {}, "all_identical": None, "body_all_unchanged": None}
    hashes = []
    body_ok = []
    for label, p in PATHS.items():
        raw = p.read_bytes()
        text = raw.decode("utf-8")
        name, desc, body, nlines = parse(text)
        old = (SNAP / f"{label}_SKILL.md").read_bytes().decode("utf-8")
        _, _, old_body, _ = parse(old)
        h = sha_bytes(raw)
        hashes.append(h)
        body_ok.append(body == old_body)
        out["files"][label] = {
            "path": str(p),
            "sha256": h,
            "size": len(raw),
            "lines": nlines,
            "name": name,
            "description_chars": len(desc),
            "description": desc,
            "description_has_ascii_dquote": '"' in desc,
            "body_sha256": sha_bytes(body.encode("utf-8")),
            "body_sha256_prechange": sha_bytes(old_body.encode("utf-8")),
            "body_unchanged": body == old_body,
        }
    out["all_identical"] = len(set(hashes)) == 1
    out["body_all_unchanged"] = all(body_ok)
    out["new_sha256"] = hashes[0] if out["all_identical"] else sorted(set(hashes))
    text = json.dumps(out, ensure_ascii=False, indent=2)
    Path(r"D:\eureka_agent\test_reports\meta_discipline_test\desc_opt_20261104\final_verification.json").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
