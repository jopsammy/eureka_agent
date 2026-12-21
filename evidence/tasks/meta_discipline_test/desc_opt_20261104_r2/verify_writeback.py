#!/usr/bin/env python3
"""Independent verification of the four-location write-back."""
import hashlib
import json
from pathlib import Path

WS = Path(__file__).parent
DESC = (WS / "candidate_4.txt").read_text(encoding="utf-8").strip()
SNAP = WS / "prechange_r4"

SKILLS = {
    "eureka_opencode": Path(r"D:\eureka_agent\.opencode\skills\G0-meta-discipline-ritual\SKILL.md"),
    "eureka_doteureka": Path(r"D:\eureka_agent\.eureka\skills\G0-meta-discipline-ritual\SKILL.md"),
    "jixiehua_opencode": Path(r"D:\机械化内存整理\.opencode\skills\G0-meta-discipline-ritual\SKILL.md"),
    "native_opencode": Path(r"D:\opencode与deepseek原生输出测试\.opencode\skills\G0-meta-discipline-ritual\SKILL.md"),
}
AB = {
    "opencode_rules7a": Path(r"D:\eureka_agent\.opencode\rules\rules-7-a.md"),
    "opencode_rules7b": Path(r"D:\eureka_agent\.opencode\rules\rules-7-b.md"),
    "eureka_rules7a": Path(r"D:\eureka_agent\.eureka\rules\rules-7-a.md"),
    "eureka_rules7b": Path(r"D:\eureka_agent\.eureka\rules\rules-7-b.md"),
}


def sha(b):
    return hashlib.sha256(b).hexdigest()


def split_body(text):
    lines = text.split("\n")
    delims = [i for i, l in enumerate(lines) if l.strip() == "---"]
    assert delims[0] == 0 and len(delims) >= 2
    return "\n".join(lines[delims[1] + 1:])


def desc_line(text):
    lines = text.split("\n")
    for line in lines[1:]:
        if line.strip() == "---":
            break
        if line.startswith("description:"):
            return line
    return None


out = {"skills": {}, "ab": {}}
hashes = set()
for label, p in SKILLS.items():
    raw = p.read_bytes()
    text = raw.decode("utf-8")
    body = split_body(text)
    snap = (SNAP / f"{label}_SKILL.md").read_text(encoding="utf-8")
    snap_body = split_body(snap)
    line = desc_line(text)
    item = {
        "path": str(p),
        "sha256": sha(raw),
        "bytes": len(raw),
        "lines": len(text.splitlines()),
        "body_sha256": sha(body.encode("utf-8")),
        "body_sha256_prechange": sha(snap_body.encode("utf-8")),
        "body_unchanged": body == snap_body,
        "description_line_exact": line == 'description: "' + DESC + '"',
        "description_chars": len(DESC),
    }
    hashes.add(item["sha256"])
    out["skills"][label] = item

for label, p in AB.items():
    out["ab"][label] = {"path": str(p), "sha256": sha(p.read_bytes()), "bytes": p.stat().st_size}

out["all_four_identical"] = len(hashes) == 1
out["all_bodies_unchanged"] = all(v["body_unchanged"] for v in out["skills"].values())
out["all_description_lines_exact"] = all(v["description_line_exact"] for v in out["skills"].values())
out["final_sha256"] = next(iter(hashes)) if len(hashes) == 1 else sorted(hashes)
out["body_sha256"] = next(iter({v["body_sha256"] for v in out["skills"].values()}))
out["final_description"] = DESC
(WS / "verify_report_r4.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps({
    "all_four_identical": out["all_four_identical"],
    "all_bodies_unchanged": out["all_bodies_unchanged"],
    "all_description_lines_exact": out["all_description_lines_exact"],
    "final_sha256": out["final_sha256"],
    "body_sha256": out["body_sha256"],
    "ab": out["ab"],
}, ensure_ascii=False, indent=2))
