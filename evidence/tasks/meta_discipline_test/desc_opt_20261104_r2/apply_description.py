#!/usr/bin/env python3
"""Apply candidate_3 description to the four G0 SKILL.md locations.

Only the frontmatter description line is replaced; every other byte preserved.
Creates r2 pre-change snapshots and emits a verification report (no secrets).
"""
import hashlib
import json
import re
from pathlib import Path

WS = Path(__file__).parent
DESC = (WS / "candidate_4.txt").read_text(encoding="utf-8").strip()
SNAP_DIR = WS / "prechange_r4"

PATHS = {
    "eureka_opencode": Path(r"D:\eureka_agent\.opencode\skills\G0-meta-discipline-ritual\SKILL.md"),
    "eureka_doteureka": Path(r"D:\eureka_agent\.eureka\skills\G0-meta-discipline-ritual\SKILL.md"),
    "jixiehua_opencode": Path(r"D:\机械化内存整理\.opencode\skills\G0-meta-discipline-ritual\SKILL.md"),
    "native_opencode": Path(r"D:\opencode与deepseek原生输出测试\.opencode\skills\G0-meta-discipline-ritual\SKILL.md"),
}

REF_SETS = {
    "eureka_opencode": Path(r"D:\eureka_agent\.opencode\skills\G0-meta-discipline-ritual\references"),
    "eureka_doteureka": Path(r"D:\eureka_agent\.eureka\skills\G0-meta-discipline-ritual\references"),
    "jixiehua_opencode": Path(r"D:\机械化内存整理\.opencode\skills\G0-meta-discipline-ritual\references"),
    "native_opencode": Path(r"D:\opencode与deepseek原生输出测试\.opencode\skills\G0-meta-discipline-ritual\references"),
}


def split_body(text: str):
    lines = text.split("\n")
    delims = [i for i, l in enumerate(lines) if l.strip() == "---"]
    assert len(delims) >= 2 and delims[0] == 0, "unexpected frontmatter"
    end = delims[1]
    return "\n".join(lines[end + 1:])


def sha_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def ref_hashes():
    out = {}
    for label, d in REF_SETS.items():
        for p in sorted(d.rglob("*")):
            if p.is_file():
                out[f"{label}:{p.relative_to(d).as_posix()}"] = sha_bytes(p.read_bytes())
    return out


def main():
    assert len(DESC) <= 1024, f"description too long: {len(DESC)}"
    assert '"' not in DESC, "description contains ASCII double quote"
    assert "\n" not in DESC
    SNAP_DIR.mkdir(parents=True, exist_ok=True)

    refs_before = ref_hashes()
    report = {"description_chars": len(DESC), "locations": {}, "refs_unchanged": None}
    new_hashes = {}
    for label, path in PATHS.items():
        raw = path.read_bytes()
        text = raw.decode("utf-8")
        body_before = split_body(text)
        old_hash = sha_bytes(raw)
        old_size = len(raw)
        old_lines = len(text.splitlines())

        (SNAP_DIR / f"{label}_SKILL.md").write_bytes(raw)

        new_text, n = re.subn(
            r"(?m)^(description:)[^\r\n]*",
            lambda m: m.group(1) + ' "' + DESC + '"',
            text,
            count=1,
        )
        assert n == 1, f"description line not uniquely replaced in {path}"
        body_after = split_body(new_text)
        assert body_after == body_before, f"body changed in {path}"

        new_raw = new_text.encode("utf-8")
        path.write_bytes(new_raw)
        new_hash = sha_bytes(new_raw)
        new_hashes[label] = new_hash
        report["locations"][label] = {
            "path": str(path),
            "old_sha256": old_hash,
            "new_sha256": new_hash,
            "old_size": old_size,
            "new_size": len(new_raw),
            "old_lines": old_lines,
            "new_lines": len(new_text.splitlines()),
            "body_sha256_before": sha_bytes(body_before.encode("utf-8")),
            "body_sha256_after": sha_bytes(body_after.encode("utf-8")),
            "body_unchanged": body_after == body_before,
            "description_matches": DESC in new_text,
        }

    refs_after = ref_hashes()
    report["refs_unchanged"] = refs_before == refs_after
    report["refs_count"] = len(refs_before)
    refs_diff = [k for k in set(refs_before) | set(refs_after)
                 if refs_before.get(k) != refs_after.get(k)]
    report["refs_diff"] = refs_diff
    unique = set(new_hashes.values())
    report["all_four_identical"] = len(unique) == 1
    report["all_bodies_unchanged"] = all(v["body_unchanged"] for v in report["locations"].values())
    report["new_sha256"] = next(iter(unique)) if len(unique) == 1 else sorted(unique)
    report["description"] = DESC
    (WS / "apply_report_r4.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({
        "description_chars": len(DESC),
        "all_four_identical": report["all_four_identical"],
        "all_bodies_unchanged": report["all_bodies_unchanged"],
        "refs_unchanged": report["refs_unchanged"],
        "refs_count": report["refs_count"],
        "new_sha256": report["new_sha256"],
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
