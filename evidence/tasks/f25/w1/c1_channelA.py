"""C1 (FC9) channel A: assembly existence assertions + red-before-green.

Reads the assembly ledger and the kongming assembly section; asserts every
referenced source path exists, every trigger phrase / output contract term is
present, and that the MIS-1 single-write replaced the placeholder.

RED phase uses a mutated copy (placeholder re-inserted / one source row removed)
and expects the same checker to fail, proving the criterion is not tautological.
"""

import json
import re
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
LEDGER = ROOT / ".trae/specs/f25-eureka-planning-system/ledger/c1_assembly.md"
ALIGN = ROOT / ".trae/specs/f25-eureka-planning-system/ledger/c1_alignment.md"
KONGMING_REF = ROOT / ".eureka/skills/kongming-spec-forge/references/生命周期与装配.md"
KONGMING_SKILL = ROOT / ".eureka/skills/kongming-spec-forge/SKILL.md"

SOURCES = [
    {
        "id": "A1",
        "path": ".eureka/skills/S0-requirement-closure-structuring/SKILL.md",
        "extra": [".eureka/skills/S0-requirement-closure-structuring/references/集群升级层.md"],
        "trigger": ["阻止带着伪需求进入下游", "需求仍是散点"],
        "contract": ["结构化需求摘要", "三值状态", "阻断项"],
        "hangpoint": ["第 1~3 步", "结构对齐检查"],
        "asm": ["需求散点", "三值状态", "原样传给"],
    },
    {
        "id": "A2",
        "path": ".eureka/skills/S1-generating-multiple-schemes/SKILL.md",
        "extra": [".eureka/skills/S1-generating-multiple-schemes/references/集群升级层.md"],
        "trigger": ["真实分叉", "过早收缩"],
        "contract": ["差异表", "设计倾向", "覆盖度"],
        "hangpoint": ["第 5 步", "分叉"],
        "asm": ["过早收缩", "差异表", "不得事后改写"],
    },
    {
        "id": "A3",
        "path": ".eureka/skills/S1-merging-schemes/SKILL.md",
        "extra": [".eureka/skills/S1-merging-schemes/references/集群升级层.md"],
        "trigger": ["硬阻断", "多个候选"],
        "contract": ["取舍理由", "未闭合项", "残余风险"],
        "hangpoint": ["第 5 步", "第 6 步"],
        "asm": ["多候选", "硬阻断", "一并进入拓扑"],
    },
    {
        "id": "A4",
        "path": ".eureka/skills/G1-geass-contract-forge/SKILL.md",
        "extra": [],
        "trigger": ["变更适配", "契约"],
        "contract": ["替身规范", "变更适配"],
        "hangpoint": ["契约"],
        "asm": ["契约写入", "变更适配", "public/"],
    },
    {
        "id": "A5",
        "path": ".eureka/skills/G2-homura-agentsmd-forge/SKILL.md",
        "extra": [],
        "trigger": ["AGENTS.md", "稽核"],
        "contract": ["三查", "稽核"],
        "hangpoint": ["AGENTS.md"],
        "asm": ["AGENTS.md", "三查", "Homura"],
    },
    {
        "id": "A6",
        "path": ".eureka/skills/M4-tenstoneheartslaws/SKILL.md",
        "extra": [],
        "trigger": ["协同锚点", "跨支线"],
        "contract": ["任务安排", "显式逐条共识"],
        "hangpoint": ["调度设计", "跨支线"],
        "asm": ["跨支线", "协同锚点", "逐方确认"],
    },
]


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def section5(text: str) -> str:
    m = re.search(r"## 五、.*?\n(.*?)(?=\n## 六、)", text, re.S)
    return m.group(1) if m else ""


def check_align(text: str) -> list[dict]:
    return [
        {"id": "AL-01", "desc": "D1/D2/D5/D6 改文对齐标记", "ok": text.count("已改文对齐") >= 4},
        {"id": "AL-02", "desc": "已接受差异显式登记", "ok": "已接受差异" in text},
        {"id": "AL-03", "desc": "残余风险显式登记", "ok": "残余风险" in text},
        {"id": "AL-04", "desc": "C1 静态面三值刷新", "ok": "C1 整体（静态面）" in text and "已闭合" in text},
    ]


def check_section5(text: str) -> list[dict]:
    sec = section5(text)
    out = []
    out.append({"id": "S5-01", "desc": "§五 不再含占位标记", "ok": ("占位" not in sec) and sec.strip() != ""})
    for s in SOURCES:
        name = Path(s["path"]).parent.name
        out.append({"id": f"S5-{s['id']}", "desc": f"§五 含源 {name}", "ok": name in sec})
    for token in ["接缝守恒", "D1", "D2", "D5", "D6", "MIS-1", "加载降级"]:
        out.append({"id": f"S5-{token}", "desc": f"§五 含 {token}", "ok": token in sec})
    lines = sec.splitlines()
    for s in SOURCES:
        name = Path(s["path"]).parent.name
        row = next((ln for ln in lines if ln.startswith(f"| {s['id']} |")), "")
        for t in s.get("asm", []):
            out.append({"id": f"S5-{s['id']}-asm-{t}", "desc": f"{s['id']} 行含装配要素: {t}", "ok": t in row})
    return out


def main() -> int:
    records = []

    def add(cid, desc, ok, detail=""):
        records.append({"id": cid, "desc": desc, "result": "PASS" if ok else "FAIL", "detail": detail})

    # 1. source existence + content contracts
    for s in SOURCES:
        p = ROOT / s["path"]
        add(f"{s['id']}-path", f"源存在 {s['path']}", p.is_file(), str(p))
        if not p.is_file():
            continue
        text = read(p)
        for t in s["trigger"]:
            add(f"{s['id']}-trigger-{t}", f"触发语存在: {t}", t in text)
        for c in s["contract"]:
            add(f"{s['id']}-contract-{c}", f"产出契约存在: {c}", c in text)
        for e in s["extra"]:
            add(f"{s['id']}-extra", f"升级层存在 {e}", (ROOT / e).is_file())

    # 2. kongming section 5
    ref_text = read(KONGMING_REF)
    for r in check_section5(ref_text):
        add(r["id"], r["desc"], r["ok"])

    # 3. kongming SKILL pointer not stale
    skill_text = read(KONGMING_SKILL)
    add("KS-01", "SKILL.md 装配登记指针已更新（无『占位待收口』）", "占位待收口" not in skill_text)

    # 4. ledger presence of assembly body + MIS-1 assignment
    ledger_text = read(LEDGER)
    for token in ["MIS-1 单写 owner", "装配正文", "接缝守恒", "D1", "D2", "D5", "D6", "回退点"]:
        add(f"LG-{token}", f"台账含 {token}", token in ledger_text)
    for s in SOURCES:
        name = Path(s["path"]).parent.name
        add(f"LG-{s['id']}", f"台账含源 {name}", name in ledger_text)

    # 5. alignment dispositions
    align_text = read(ALIGN)
    for r in check_align(align_text):
        add(r["id"], r["desc"], r["ok"])

    # 6. reverse existence: every .eureka/skills path cited in assembly surfaces exists
    cited = set(re.findall(r"\.eureka/skills/[A-Za-z0-9_\-\u4e00-\u9fff/]+/SKILL\.md", ledger_text + "\n" + ref_text))
    for c in sorted(cited):
        add(f"REV-{c}", f"被引用路径存在 {c}", (ROOT / c).is_file())

    # 7. RED phase: mutated copies must fail the same checks
    red_text = ref_text.replace("**本节为装配正文**", "**本节为占位**", 1)
    red_text = red_text.replace("| A6 | `M4-tenstoneheartslaws`（TSL）", "| -- | REMOVED", 1)
    red_checks = check_section5(red_text)
    red_failed = [r for r in red_checks if not r["ok"]]
    red_ok = len(red_failed) >= 2  # placeholder re-inserted + A6 removed must both red

    align_red_text = align_text.replace("已接受差异", "正常无差异")
    red_align_checks = check_align(align_red_text)
    red_align_failed = [r for r in red_align_checks if not r["ok"]]
    red_align = len(red_align_failed) > 0

    green_pass = all(r["result"] == "PASS" for r in records)
    overall = "PASS" if (green_pass and red_ok and red_align) else "FAIL"

    doc = {
        "work_package": "C1",
        "criterion": "FC9",
        "channel": "A（过饱和机械化存在性断言）",
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "total": len(records),
        "pass": sum(1 for r in records if r["result"] == "PASS"),
        "fail": sum(1 for r in records if r["result"] == "FAIL"),
        "overall": overall,
        "three_value": "已闭合（静态面）" if overall == "PASS" else "未闭合",
        "red_evidence": {
            "mutated_section5_failed_checks": [r["id"] for r in red_failed],
            "mutated_align_failed_checks": [r["id"] for r in red_align_failed],
            "red_ok": red_ok,
            "align_counterfactual_ok": red_align,
            "note": "RED = 装配正文回填为占位 + 删除 A6 + 抹掉已接受差异 → 同判据必须失败；GREEN = 真实文本全 PASS。两者同时成立方判非恒真。",
        },
        "checks": records,
    }
    out = Path(__file__).with_suffix(".json")
    out.write_text(json.dumps(doc, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"overall": overall, "pass": doc["pass"], "fail": doc["fail"], "red_ok": red_ok}, ensure_ascii=False))
    return 0 if overall == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
