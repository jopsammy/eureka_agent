#!/usr/bin/env python3
"""Apply the winning description to the four G0 SKILL.md locations.

Only the frontmatter description line is replaced; every other byte is preserved.
Creates pre-change snapshots and emits a verification report (no secrets).
"""
import hashlib
import json
import re
from pathlib import Path

DESC = Path(r"D:\eureka_agent\test_reports\meta_discipline_test\desc_opt_20261104\candidate_B.txt").read_text(encoding="utf-8").strip()
SNAP_DIR = Path(r"D:\eureka_agent\.trae\documents\meta-discipline-ritual_20261104\p7a\snapshots")

PATHS = {
    "eureka_opencode": Path(r"D:\eureka_agent\.opencode\skills\G0-meta-discipline-ritual\SKILL.md"),
    "eureka_doteureka": Path(r"D:\eureka_agent\.eureka\skills\G0-meta-discipline-ritual\SKILL.md"),
    "jixiehua_opencode": Path(r"D:\机械化内存整理\.opencode\skills\G0-meta-discipline-ritual\SKILL.md"),
    "native_opencode": Path(r"D:\opencode与deepseek原生输出测试\.opencode\skills\G0-meta-discipline-ritual\SKILL.md"),
}


def split_body(text: str):
    lines = text.split("\n")
    delims = [i for i, l in enumerate(lines) if l.strip() == "---"]
    assert len(delims) >= 2 and delims[0] == 0, "unexpected frontmatter"
    end = delims[1]
    return "\n".join(lines[end + 1:])


def sha(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def sha_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def main():
    assert len(DESC) <= 1024, f"description too long: {len(DESC)}"
    assert '"' not in DESC, "description contains ASCII double quote"
    assert "\n" not in DESC
    SNAP_DIR.mkdir(parents=True, exist_ok=True)

    report = {"description_chars": len(DESC), "locations": {}}
    new_hashes = {}
    for label, path in PATHS.items():
        raw = path.read_bytes()
        text = raw.decode("utf-8")
        body_before = split_body(text)
        old_hash = sha_bytes(raw)
        old_size = len(raw)
        old_lines = len(text.splitlines())

        # pre-change snapshot (byte-exact)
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
            "body_sha256_before": sha(body_before),
            "body_sha256_after": sha(body_after),
            "body_unchanged": body_after == body_before,
            "description_matches": DESC in new_text,
        }

    unique = set(new_hashes.values())
    report["all_four_identical"] = len(unique) == 1
    report["new_sha256"] = next(iter(unique)) if len(unique) == 1 else sorted(unique)
    report["description"] = DESC
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
