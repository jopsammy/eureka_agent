import hashlib
import json
import re
from pathlib import Path

W = Path(r"D:\eureka_agent\test_reports\meta_discipline_test\desc_opt_20261104_r2")
skills = [
    r"D:\eureka_agent\.opencode\skills\G0-meta-discipline-ritual\SKILL.md",
    r"D:\eureka_agent\.eureka\skills\G0-meta-discipline-ritual\SKILL.md",
    r"D:\机械化内存整理\.opencode\skills\G0-meta-discipline-ritual\SKILL.md",
    r"D:\opencode与deepseek原生输出测试\.opencode\skills\G0-meta-discipline-ritual\SKILL.md",
]
refroots = [
    r"D:\eureka_agent\.opencode\skills\G0-meta-discipline-ritual\references",
    r"D:\eureka_agent\.eureka\skills\G0-meta-discipline-ritual\references",
    r"D:\机械化内存整理\.opencode\skills\G0-meta-discipline-ritual\references",
    r"D:\opencode与deepseek原生输出测试\.opencode\skills\G0-meta-discipline-ritual\references",
]


def sh(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


out = {
    "skills": [
        {"path": p, "sha256": sh(p), "bytes": Path(p).stat().st_size}
        for p in skills
    ]
}
out["skills_identical"] = len({x["sha256"] for x in out["skills"]}) == 1
out["refs"] = {}
for name in ["main-thread.md", "middle-layer.md", "leaf.md"]:
    hs = [sh(Path(r) / name) for r in refroots]
    out["refs"][name] = {
        "sha256": hs[0],
        "identical": len(set(hs)) == 1,
        "bytes": Path(refroots[0], name).stat().st_size,
    }
out["rules7a"] = sh(r"D:\eureka_agent\.opencode\rules\rules-7-a.md")
out["rules7b"] = sh(r"D:\eureka_agent\.opencode\rules\rules-7-b.md")
txt = Path(skills[0]).read_text(encoding="utf-8")
desc = re.search(r'^description: "(.*)"$', txt, re.M).group(1)
cand = (W / "candidate_4.txt").read_text(encoding="utf-8").strip()
out["description_chars"] = len(desc)
out["matches_candidate4"] = desc == cand or desc == cand.strip('"')
r5 = json.loads((W / "results_lead_confirm_r5.json").read_text(encoding="utf-8"))
out["r5_summary"] = r5["summary"]
out["r5_id29"] = [x for x in r5["results"] if x["id"] == 29][0]
out["r5_id88"] = [x for x in r5["results"] if x["id"] == 88][0]
print(json.dumps(out, ensure_ascii=True, indent=2))
(W / "final_hashes.json").write_text(
    json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8"
)
