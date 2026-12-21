"""T3 (FC7) channel A: trigger-contract field completeness + degradation/failure branch assertions.

GREEN = the contract file carries every required field and every DG/FP branch
with its required columns.
RED   = mutate the text (delete DG-C row) and expect the same branch check to
fail, proving the assertion is not tautological.
"""

import json
import re
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
CONTRACT = ROOT / ".trae/specs/f25-eureka-planning-system/contracts/t1_trigger_contract.md"

HEADINGS = [
    "## 一、事件定义",
    "## 二、触发类型",
    "## 三、GN-004 拉起契约",
    "## 四、过渡期降级路径",
    "## 五、失败路径",
    "## 六、观测字段与证据格式",
    "## 七、三值与残余",
]

EVENT_CONDS = ["**C1 写面闭合**", "**C2 锚件齐备", "**C3 关键字段齐备**", "**C4 观测动作发生**", "**C5 幂等去重**"]
TRIGGER_TYPES = ["TR-T1-FULL", "TR-T1-LITE", "TR-NONE", "TR-BLOCKED"]
LAUNCH = [f"**LC-{i}" for i in range(1, 8)]
DG_IDS = ["DG-A", "DG-B", "DG-C", "DG-D"]
FP_IDS = [f"FP-{i}" for i in range(1, 8)]
JSON_KEYS = ["event", "trigger_type", "content_fingerprint", "observation_action_occurred",
             "instrument_loaded", "gn004_result"]


def rows(text: str, prefix: str) -> list[list[str]]:
    out = []
    for line in text.splitlines():
        if line.startswith(f"| **{prefix}"):
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            out.append(cells)
    return out


def check_dg(text: str) -> list[dict]:
    res = []
    got = rows(text, "DG-")
    res.append({"id": "DG-count", "desc": "降级分支数 = 4", "ok": len(got) == 4, "detail": f"count={len(got)}"})
    for cells in got:
        rid = cells[0].strip("* ")
        res.append({"id": f"{rid}-cols", "desc": f"{rid} 五列齐（入口条件/动作/证据/三值）",
                    "ok": len(cells) == 5 and all(cells[1:]), "detail": f"cols={len(cells)}"})
    return res


def check_fp(text: str) -> list[dict]:
    res = []
    got = rows(text, "FP-")
    res.append({"id": "FP-count", "desc": "失败分支数 = 7", "ok": len(got) == 7, "detail": f"count={len(got)}"})
    for cells in got:
        rid = cells[0].strip("* ")
        res.append({"id": f"{rid}-cols", "desc": f"{rid} 五列齐（失败形态/检测/动作/三值）",
                    "ok": len(cells) == 5 and all(cells[1:]), "detail": f"cols={len(cells)}"})
    return res


def main() -> int:
    text = CONTRACT.read_text(encoding="utf-8")
    records = []

    def add(cid, desc, ok, detail=""):
        records.append({"id": cid, "desc": desc, "result": "PASS" if ok else "FAIL", "detail": detail})

    for h in HEADINGS:
        add(f"H-{h}", f"章节存在: {h}", h in text)
    for c in EVENT_CONDS:
        add(f"EV-{c}", f"事件条件存在: {c}", c in text)
    for t in TRIGGER_TYPES:
        add(f"TR-{t}", f"触发类型存在: {t}", t in text)
    for l in LAUNCH:
        add(f"LC-{l}", f"拉起条款存在: {l}", l in text)
    for d in DG_IDS:
        add(f"DG-{d}", f"降级分支存在: {d}", d in text)
    for f in FP_IDS:
        add(f"FP-{f}", f"失败分支存在: {f}", f in text)
    for k in JSON_KEYS:
        add(f"JSON-{k}", f"观测字段存在: {k}", f'"{k}"' in text)

    add("SV-01", "三值含 当前不可判定", "当前不可判定" in text)
    add("SV-02", "三值含 未闭合（FC7 整体）", "FC7 整体" in text and "未闭合" in text)
    add("SV-03", "显式标注通道 B 未跑", "通道 B" in text and "无 live" in text)

    dg_checks = check_dg(text)
    fp_checks = check_fp(text)
    for r in dg_checks + fp_checks:
        add(r["id"], r["desc"], r["ok"], r.get("detail", ""))

    # RED: remove DG-C row; branch check must fail (count 3 and DG-C missing)
    red_text = "\n".join(line for line in text.splitlines() if not line.startswith("| **DG-C"))
    red_dg = check_dg(red_text)
    red_failed = [r for r in red_dg if not r["ok"]]
    red_ok = len(red_failed) > 0

    green_pass = all(r["result"] == "PASS" for r in records)
    overall = "PASS" if (green_pass and red_ok) else "FAIL"

    doc = {
        "work_package": "T3",
        "criterion": "FC7",
        "channel": "A（契约字段齐备 + 降级/失败分支断言）",
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "total": len(records),
        "pass": sum(1 for r in records if r["result"] == "PASS"),
        "fail": sum(1 for r in records if r["result"] == "FAIL"),
        "overall": overall,
        "three_value": "已闭合（契约文本 + 通道 A）；FC7 整体 未闭合（通道 B 当前不可判定）" if overall == "PASS" else "未闭合",
        "red_evidence": {
            "mutation": "删除 DG-C 行",
            "failed_checks": [r["id"] for r in red_failed],
            "red_ok": red_ok,
            "note": "RED = 缺分支必红；GREEN = 真实契约全分支在案。",
        },
        "channel_b": {
            "status": "当前不可判定",
            "reason": "无 live / 无 runtime 观测器 / 无 GN-004 拉起授权",
        },
        "checks": records,
    }
    out = Path(__file__).with_suffix(".json")
    out.write_text(json.dumps(doc, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"overall": overall, "pass": doc["pass"], "fail": doc["fail"], "red_ok": red_ok}, ensure_ascii=False))
    return 0 if overall == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
