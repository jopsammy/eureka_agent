#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
f25 A 批 · FC12 判据镜像对账器（J9：正本一份、两投影）

对账三方
--------
正本     : .eureka/skills/gn004-eurekaspec-review/references/判据执行卡.md  （§一 正本总表）
审查视图 : .eureka/skills/gn004-eurekaspec-review/SKILL.md                   （§三 九判据）
自检视图 : .eureka/skills/kongming-spec-forge/SKILL.md                       （§六 T1 自检视图）

对账项（逐条 SP-01..SP-09）
--------------------------
1. 正本条文 sha256[:8]（对规范化后的条文取前 8 位十六进制）
2. 审查视图存在 = 该 ID 在审查视图表中，且其「判据条文」与正本逐字一致
3. 自检视图存在 = 该 ID 在自检视图表中，且其「摘要」与正本「自检摘要」逐字一致
4. 摘要一致 = 自检视图摘要 == 正本自检摘要
5. 镜像范围纪律：自检视图区不得出现探针协议（PR-）与失败分级细则（HARD/SOFT）

闭合规则：差异清单必须为空；任一判定 != PASS -> FC12 = 当前不可判定。

用法
----
  --mode report            产出台账（markdown + json）
  --mode red               红先证 RED：对「改了一条自检视图条文」的副本做反事实断言，期望 AssertionError
  --mode green             红先证 GREEN：对真实三件做正向断言，期望差异清单为空
  --p1 <path>              覆盖自检视图路径（RED 跑指向变异副本）
"""

import argparse
import hashlib
import io
import json
import os
import re
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(BASE, "..", "..", ".."))

CANON = os.path.join(ROOT, ".eureka", "skills", "gn004-eurekaspec-review",
                     "references", "判据执行卡.md")
REVIEW = os.path.join(ROOT, ".eureka", "skills", "gn004-eurekaspec-review",
                      "SKILL.md")
SELF_DEFAULT = os.path.join(ROOT, ".eureka", "skills", "kongming-spec-forge",
                            "SKILL.md")

SP_IDS = ["SP-0%d" % i for i in range(1, 10)]


def read_text(p):
    with io.open(p, "r", encoding="utf-8") as f:
        return f.read()


def norm(s):
    s = s.replace("**", "").replace("`", "").replace("\u3000", "")
    s = re.sub(r"\s+", "", s)
    return s


def sha8(s):
    return hashlib.sha256(norm(s).encode("utf-8")).hexdigest()[:8]


def section(text, keyword):
    lines = text.splitlines()
    start = level = None
    for i, ln in enumerate(lines):
        m = re.match(r"^(#{1,6})\s*(.*)$", ln)
        if m and keyword in m.group(2):
            start, level = i, len(m.group(1))
            break
    if start is None:
        return ""
    out = []
    for ln in lines[start + 1:]:
        m = re.match(r"^(#{1,6})\s", ln)
        if m and len(m.group(1)) <= level:
            break
        out.append(ln)
    return "\n".join(out)


def table_rows(block):
    rows = []
    for ln in block.splitlines():
        s = ln.strip()
        if not s.startswith("|"):
            continue
        cells = [c.strip() for c in s.strip("|").split("|")]
        if all(re.fullmatch(r":?-{2,}:?", c) for c in cells if c):
            continue
        rows.append(cells)
    return rows


def parse_canon(text):
    out = {}
    for cells in table_rows(section(text, "正本总表")):
        if len(cells) < 4:
            continue
        cid = norm(cells[0])
        if cid in SP_IDS:
            out[cid] = {"clause": cells[1], "digest": cells[2],
                        "grade": cells[3], "evid": cells[4] if len(cells) > 4 else ""}
    return out


def parse_review(text):
    out = {}
    for cells in table_rows(section(text, "九判据")):
        if len(cells) < 4:
            continue
        cid = norm(cells[0])
        if cid in SP_IDS:
            out[cid] = {"clause": cells[1], "evid": cells[2], "grade": cells[3]}
    return out


def parse_self(text):
    out = {}
    for cells in table_rows(section(text, "T1 自检视图")):
        if len(cells) < 3:
            continue
        cid = norm(cells[0])
        if cid in SP_IDS:
            out[cid] = {"digest": cells[1], "evid": cells[2]}
    return out


def reconcile(p1_path):
    canon = parse_canon(read_text(CANON))
    review = parse_review(read_text(REVIEW))
    selfv_text = read_text(p1_path)
    selfv = parse_self(selfv_text)
    scope_block = section(selfv_text, "T1 自检视图")

    rows, diffs = [], []
    for sid in SP_IDS:
        c = canon.get(sid)
        if not c:
            rows.append({"id": sid, "sha8": "-", "in_review": "N",
                         "in_self": "N", "digest_match": "N", "verdict": "FAIL"})
            diffs.append({"id": sid, "reason": "正本缺该判据"})
            continue
        r = review.get(sid)
        s = selfv.get(sid)
        in_review = "Y" if (r and norm(r["clause"]) == norm(c["clause"])) else "N"
        in_self = "Y" if (s and norm(s["digest"]) == norm(c["digest"])) else "N"
        digest_match = "Y" if (s and norm(s["digest"]) == norm(c["digest"])) else "N"
        verdict = "PASS" if (in_review == "Y" and in_self == "Y"
                             and digest_match == "Y") else "FAIL"
        if verdict == "FAIL":
            reason = []
            if in_review != "Y":
                reason.append("审查视图缺该 ID 或条文不一致")
            if in_self != "Y":
                reason.append("自检视图缺该 ID 或摘要不一致")
            if digest_match != "Y":
                reason.append("摘要与正本自检摘要不一致")
            diffs.append({"id": sid, "reason": "；".join(reason),
                          "canon_digest": c["digest"], "self_digest": s["digest"] if s else None})
        rows.append({"id": sid, "sha8": sha8(c["clause"]), "in_review": in_review,
                     "in_self": in_self, "digest_match": digest_match,
                     "verdict": verdict})

    # 镜像范围纪律：自检视图区不得含探针协议 / 失败分级细则
    scope_violations = []
    if re.search(r"PR-0\d", scope_block):
        scope_violations.append("自检视图区出现探针协议 ID（PR-0x）")
    if re.search(r"HARD|SOFT", scope_block):
        scope_violations.append("自检视图区出现失败分级细则（HARD/SOFT）")

    return {
        "rows": rows,
        "diffs": diffs,
        "scope_violations": scope_violations,
        "instrument_selfcheck": {
            "canon_items": len(canon),
            "review_items": len(review),
            "self_items": len(selfv),
            "self_view_path": os.path.relpath(p1_path, ROOT),
            "self_scope_block_chars": len(scope_block),
        },
        "ok": (not diffs and not scope_violations and len(canon) == 9),
    }


def to_markdown(res):
    lines = []
    lines.append("| 判据ID | 正本条文 sha256[:8] | 审查视图存在 | 自检视图存在 | 摘要一致 | 判定 |")
    lines.append("|---|---|---|---|---|---|")
    for r in res["rows"]:
        lines.append("| %s | %s | %s | %s | %s | %s |" % (
            r["id"], r["sha8"], r["in_review"], r["in_self"],
            r["digest_match"], r["verdict"]))
    return "\n".join(lines)


def dump(obj, name):
    p = os.path.join(BASE, name)
    with io.open(p, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)
        f.write("\n")
    return p


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", required=True, choices=["report", "red", "green"])
    ap.add_argument("--p1", default=SELF_DEFAULT)
    a = ap.parse_args()

    if a.mode == "report":
        res = reconcile(SELF_DEFAULT)
        md = to_markdown(res)
        with io.open(os.path.join(BASE, "fc12_reconciliation.md"), "w",
                     encoding="utf-8") as f:
            f.write("# FC12 判据镜像对账\n\n")
            f.write("> 由 `fc12_reconcile.py --mode report` 生成；"
                    "正本 = `gn004-eurekaspec-review/references/判据执行卡.md`，"
                    "审查视图 = 仪器 `SKILL.md`，自检视图 = `kongming-spec-forge/SKILL.md`。\n\n")
            f.write(md + "\n\n")
            f.write("差异清单：%s\n" % ("（空）" if not res["diffs"]
                                        else json.dumps(res["diffs"], ensure_ascii=False)))
            f.write("镜像范围违规：%s\n" % ("（无）" if not res["scope_violations"]
                                            else json.dumps(res["scope_violations"], ensure_ascii=False)))
        dump(res, "fc12_reconciliation.json")
        print(json.dumps({"mode": "report", "ok": res["ok"],
                          "diffs": len(res["diffs"]),
                          "scope_violations": len(res["scope_violations"])},
                         ensure_ascii=False))
        return 0

    if a.mode == "red":
        res = reconcile(a.p1)
        record = {
            "mode": "red",
            "self_view_path": os.path.relpath(a.p1, ROOT),
            "expectation": "AssertionError（反事实断言：断言差异清单为空，而变异副本必然不一致）",
            "diffs": res["diffs"],
            "rows": res["rows"],
            "instrument_selfcheck": res["instrument_selfcheck"],
        }
        try:
            assert not res["diffs"], (
                "RED：变异副本未被探出——差异清单非空 %s"
                % json.dumps(res["diffs"], ensure_ascii=False))
        except AssertionError as e:
            record["assertion_error"] = True
            record["error_message"] = str(e)
            record["result"] = "RED_CONFIRMED"
            dump(record, "fc12_redgreen_red.json")
            print(json.dumps({"result": "RED_CONFIRMED",
                              "diffs": len(res["diffs"])}, ensure_ascii=False))
            return 0
        record["assertion_error"] = False
        record["result"] = "RED_NOT_PROVEN"
        dump(record, "fc12_redgreen_red.json")
        print(json.dumps({"result": "RED_NOT_PROVEN"}, ensure_ascii=False))
        return 2

    res = reconcile(SELF_DEFAULT)
    record = {
        "mode": "green",
        "self_view_path": os.path.relpath(SELF_DEFAULT, ROOT),
        "expectation": "差异清单为空；scope_violations 为空；9 条 SP 全 PASS",
        "diffs": res["diffs"],
        "scope_violations": res["scope_violations"],
        "rows": res["rows"],
        "instrument_selfcheck": res["instrument_selfcheck"],
    }
    assert res["instrument_selfcheck"]["canon_items"] == 9, "GREEN：正本判据数不为 9"
    assert res["instrument_selfcheck"]["review_items"] == 9, "GREEN：审查视图判据数不为 9"
    assert res["instrument_selfcheck"]["self_items"] == 9, "GREEN：自检视图判据数不为 9"
    assert not res["scope_violations"], "GREEN：自检视图区越界承载探针/分级"
    assert not res["diffs"], "GREEN：差异清单非空"
    assert all(r["verdict"] == "PASS" for r in res["rows"]), "GREEN：存在非 PASS 判定"
    record["result"] = "GREEN_CONFIRMED"
    dump(record, "fc12_redgreen_green.json")
    print(json.dumps({"result": "GREEN_CONFIRMED", "diffs": 0}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
