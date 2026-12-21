#!/usr/bin/env python3
"""Group-lead integration verification for G0 100x5 description + refs delegation boost.
Reads only evidence/files; prints no secrets.
"""
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(r"D:\eureka_agent")
WORK = ROOT / "test_reports" / "meta_discipline_test" / "desc_opt_20261104_r2"

SKILL_PATHS = {
    "eureka_opencode": Path(r"D:\eureka_agent\.opencode\skills\G0-meta-discipline-ritual\SKILL.md"),
    "eureka_doteureka": Path(r"D:\eureka_agent\.eureka\skills\G0-meta-discipline-ritual\SKILL.md"),
    "jixiehua_opencode": Path(r"D:\机械化内存整理\.opencode\skills\G0-meta-discipline-ritual\SKILL.md"),
    "native_opencode": Path(r"D:\opencode与deepseek原生输出测试\.opencode\skills\G0-meta-discipline-ritual\SKILL.md"),
}
REF_ROOTS = {
    "eureka_opencode": Path(r"D:\eureka_agent\.opencode\skills\G0-meta-discipline-ritual\references"),
    "eureka_doteureka": Path(r"D:\eureka_agent\.eureka\skills\G0-meta-discipline-ritual\references"),
    "jixiehua_opencode": Path(r"D:\机械化内存整理\.opencode\skills\G0-meta-discipline-ritual\references"),
    "native_opencode": Path(r"D:\opencode与deepseek原生输出测试\.opencode\skills\G0-meta-discipline-ritual\references"),
}
REFS = ["main-thread.md", "middle-layer.md", "leaf.md"]

EXPECTED_PRE_SKILL = "a92b87552261c8f43d988aa4eed5f6c7bd1e2e9c7d345d4302d6a104236473f7"
EXPECTED_BODY = "f4efc8fc0782b4c0e2bbb184df6da9a367bca77e05e07ac47777f2200bd26e48"
EXPECTED_PRE_REFS = {
    "main-thread.md": "ddb2dee834ec",
    "middle-layer.md": "021d45b40c05",
    "leaf.md": "c192a18dfdbf",
}
AB_HASHES = {
    "rules-7-a": "257b07612b4042ba633702a1b781bda0865013201c887b2ed1cbab5ee7063b37",
    "rules-7-b": "69005abcf13e406da35fc3b0435ab766f576f479dd27d6c521e987458310e616",
}


def sha_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def split_body(text: str) -> str:
    lines = text.split("\n")
    delims = [i for i, l in enumerate(lines) if l.strip() == "---"]
    assert len(delims) >= 2 and delims[0] == 0
    return "\n".join(lines[delims[1] + 1:])


def parse_description(text: str) -> str:
    lines = text.split("\n")
    end = next(i for i in range(1, len(lines)) if lines[i].strip() == "---")
    for line in lines[1:end]:
        if line.startswith("description:"):
            return line[len("description:"):].strip().strip('"').strip("'")
    raise RuntimeError("no description")


def main():
    out = {}
    # 1. SKILL four-location + body
    skill = {}
    descs = set()
    bodies = set()
    for label, p in SKILL_PATHS.items():
        raw = p.read_bytes()
        text = raw.decode("utf-8")
        d = parse_description(text)
        body = split_body(text)
        descs.add(d)
        bodies.add(sha_bytes(body.encode("utf-8")))
        skill[label] = {
            "sha256": sha_bytes(raw),
            "bytes": len(raw),
            "desc_chars": len(d),
            "body_sha256": sha_bytes(body.encode("utf-8")),
            "has_ascii_double_quote": '"' in d,
            "has_newline": "\n" in d,
        }
    out["skill"] = skill
    out["skill_four_identical"] = len({v["sha256"] for v in skill.values()}) == 1
    out["skill_description_identical"] = len(descs) == 1
    out["description_chars"] = len(next(iter(descs)))
    out["description_le_1024"] = len(next(iter(descs))) <= 1024
    out["description_no_ascii_quote"] = '"' not in next(iter(descs))
    out["body_unchanged_vs_prev"] = bodies == {EXPECTED_BODY}
    out["skill_was_prev_before"] = all(
        (WORK / "prechange_r2" / f"{label}_SKILL.md").exists() for label in SKILL_PATHS
    )
    # prechange snapshot hash matches expected previous
    snap_ok = True
    for label in SKILL_PATHS:
        sp = WORK / "prechange_r2" / f"{label}_SKILL.md"
        if sp.exists():
            snap_ok &= sha_bytes(sp.read_bytes()) == EXPECTED_PRE_SKILL
        else:
            snap_ok = False
    out["prechange_snapshot_matches_prev_hash"] = snap_ok
    out["description"] = next(iter(descs))

    # 2. refs four-location
    refs = {}
    for name in REFS:
        hashes = {}
        for label, root in REF_ROOTS.items():
            raw = (root / name).read_bytes()
            hashes[label] = sha_bytes(raw)
        refs[name] = {
            "hashes": hashes,
            "four_identical": len(set(hashes.values())) == 1,
            "sha256": next(iter(hashes.values())),
            "bytes": (REF_ROOTS["eureka_opencode"] / name).stat().st_size,
            "was_prev_before": all(
                h.startswith(EXPECTED_PRE_REFS[name]) for h in hashes.values()
            ),
        }
        txt = (REF_ROOTS["eureka_opencode"] / name).read_text(encoding="utf-8")
        i_action = txt.find("## 二、行动")
        i_del = txt.find("### 委派默认（动作）")
        i_next = txt.find("## 三")
        refs[name]["delegation_section_present"] = i_del != -1
        refs[name]["delegation_under_action"] = i_action != -1 and i_del != -1 and i_action < i_del
        refs[name]["delegation_before_next"] = i_del != -1 and i_next != -1 and i_del < i_next
    out["refs"] = refs
    out["refs_four_identical_each"] = all(v["four_identical"] for v in refs.values())

    # 3. a/b unchanged
    ab = {}
    for name, expected in AB_HASHES.items():
        for side in ("D:\\eureka_agent\\.opencode\\rules", "D:\\eureka_agent\\.eureka\\rules"):
            p = Path(side) / f"{name}.md"
            ab[f"{name}@{side}"] = sha_bytes(p.read_bytes()) == expected
    out["ab_unchanged"] = all(ab.values())

    # 4. eval set
    es = json.loads((WORK / "eval_set_100.json").read_text(encoding="utf-8"))
    pos = [x for x in es if x["should_trigger"]]
    neg = [x for x in es if not x["should_trigger"]]
    out["eval_set"] = {
        "total": len(es),
        "should_trigger": len(pos),
        "should_not": len(neg),
        "trigger_categories": sorted({x.get("category") for x in pos}),
        "should_not_categories": sorted({x.get("category") for x in neg}),
        "trigger_category_count": len({x.get("category") for x in pos}),
        "should_not_category_count": len({x.get("category") for x in neg}),
        "ids_unique": len({x["id"] for x in es}) == len(es),
    }

    # 5. results summary recompute
    def summarize(fname):
        data = json.loads((WORK / fname).read_text(encoding="utf-8"))
        rows = data["results"]
        rpos = [r for r in rows if r["should_trigger"]]
        rneg = [r for r in rows if not r["should_trigger"]]
        pos_pass = [r for r in rpos if r["triggers"] == r["runs"] == 5]
        neg_pass = [r for r in rneg if r["triggers"] == 0 and r["runs"] == 5]
        return {
            "file": fname,
            "rows": len(rows),
            "all_runs5": all(r["runs"] == 5 for r in rows),
            "pos_total": len(rpos),
            "pos_5of5": len(pos_pass),
            "neg_total": len(rneg),
            "neg_0of5": len(neg_pass),
            "passed": len(pos_pass) + len(neg_pass),
            "recall": round(len(pos_pass) / len(rpos), 3),
            "false_trigger": round(1 - len(neg_pass) / len(rneg), 3),
            "failing_ids": [r["id"] for r in rows if (
                (r["should_trigger"] and r["triggers"] != 5) or
                (not r["should_trigger"] and r["triggers"] != 0)
            )],
            "declared_summary": data.get("summary"),
            "declared_description_matches": data.get("description") == out["description"],
        }

    out["results"] = {
        fname: summarize(fname)
        for fname in [
            "results_round0_baseline.json",
            "results_round1_candidate1.json",
            "results_round2_candidate2.json",
            "results_round3_candidate3.json",
            "results_round3b_confirm.json",
            "results_round4_candidate4.json",
            "results_round4b_confirm.json",
        ]
    }

    # 6. key leak scan (boolean only)
    key_re = re.compile(r"sk-[0-9a-f]{20,}")
    leak = []
    for p in WORK.rglob("*"):
        if p.is_file() and p.suffix in {".json", ".md", ".txt", ".py"}:
            try:
                if key_re.search(p.read_text(encoding="utf-8", errors="ignore")):
                    leak.append(str(p))
            except Exception:
                pass
    out["api_key_leak_files"] = leak

    print(json.dumps(out, ensure_ascii=False, indent=2))
    (WORK / "integration_verify_report.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8"
    )


if __name__ == "__main__":
    main()
