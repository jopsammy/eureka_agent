#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
f25 A 批 · 通道 A（过饱和机械化）静态断言

断言范围
--------
P1  SKILL.md 六要素 + frontmatter 合规
P2  4 深页存在 + 速览/结论行 + D4 的「装配登记」占位
P3  5 模板存在 + 三值/三段/失败回退点/证据落点字段 + `.eureka/documents/.gitkeep`
T1  无 description + 九判据 + 六探针 + 对照物清单 + 失败分级表 + 输出结构 + 2 参考卡
C1  ledger 两件存在（装配登记 / 行为对齐对账）
H1  双本三问段 + 一行结论格式 + eureka 标记翻转（eureka-migration 未动）+ hash manifest
FC12 对账器可跑且差异清单为空
红先证证据文件存在且结果为已确认

输出：channelA_static.json（逐项 result + 汇总结论，三值）
"""

import io
import json
import os
import re
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(BASE, "..", "..", ".."))
EV = BASE

P1 = os.path.join(ROOT, ".eureka", "skills", "kongming-spec-forge", "SKILL.md")
P1_REF = os.path.join(ROOT, ".eureka", "skills", "kongming-spec-forge", "references")
DEEP = ["拆点与拓扑.md", "四锚规范.md", "T1自检视图.md", "生命周期与装配.md"]
TPL = os.path.join(ROOT, ".eureka", "specs", "_template")
TPLS = ["spec.md", "topology.md", "tasks.md", "checklist.md", "note.md"]
T1 = os.path.join(ROOT, ".eureka", "skills", "gn004-eurekaspec-review", "SKILL.md")
T1_REF = os.path.join(ROOT, ".eureka", "skills", "gn004-eurekaspec-review", "references")
LEDGER = os.path.join(ROOT, ".trae", "specs", "f25-eureka-planning-system", "ledger")
R_OPEN = os.path.join(ROOT, ".opencode", "rules", "rules-1.md")
R_EUR = os.path.join(ROOT, ".eureka", "rules", "rules-1.md")
MANIFEST = os.path.join(EV, "h1_hash_manifest.json")

results = []


def rec(item, check, ok, detail=""):
    results.append({"item": item, "check": check,
                    "result": "PASS" if ok else "FAIL", "detail": detail})
    return ok


def read(p):
    with io.open(p, "r", encoding="utf-8") as f:
        return f.read()


def frontmatter(text):
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    if not m:
        return None
    kv = {}
    for ln in m.group(1).splitlines():
        if ":" in ln:
            k, v = ln.split(":", 1)
            kv[k.strip()] = v.strip()
    return kv


def main():
    ok_all = True

    # ---------------- P1
    ok_all &= rec("P1", "SKILL.md 存在", os.path.isfile(P1))
    t = read(P1)
    fm = frontmatter(t) or {}
    ok_all &= rec("P1", "frontmatter name = kongming-spec-forge",
                  fm.get("name") == "kongming-spec-forge", str(fm.get("name")))
    ok_all &= rec("P1", "frontmatter 含 description（可召回）",
                  bool(fm.get("description")) and len(fm.get("description", "")) > 40,
                  "len=%d" % len(fm.get("description", "")))
    for label, needle in [("五问", "规划五问"), ("九步", "九步程序"),
                          ("分级 L0/L1/L2", "L2"), ("四锚模板指针", "_template/spec.md"),
                          ("T1 自检视图", "T1 自检视图"), ("生命周期", "生命周期")]:
        ok_all &= rec("P1", "含要素：%s" % label, needle in t)
    ok_all &= rec("P1", "自检视图含 SP-01..SP-09",
                  all(("SP-0%d" % i) in t for i in range(1, 10)))
    ok_all &= rec("P1", "深页正文未内联（未出现 D1 专有长段标记）",
                  "拆点四步（从交付物反推" not in t)

    # ---------------- P2
    for d in DEEP:
        p = os.path.join(P1_REF, d)
        ok_all &= rec("P2", "深页存在：%s" % d, os.path.isfile(p))
        if os.path.isfile(p):
            body = read(p)
            ok_all &= rec("P2", "深页含可核对结论：%s" % d, "可核对结论" in body)
    d4 = read(os.path.join(P1_REF, "生命周期与装配.md"))
    ok_all &= rec("P2", "D4 含「装配登记」占位节", "装配登记（占位" in d4)
    ok_all &= rec("P2", "D4 装配占位未预写装配内容",
                  "上游台账" in d4 and "待收口合并" in d4)

    # ---------------- P3
    for n in TPLS:
        p = os.path.join(TPL, n)
        exists = os.path.isfile(p)
        ok_all &= rec("P3", "模板存在：%s" % n, exists)
        if exists:
            body = read(p)
            ok_all &= rec("P3", "三值标记齐：%s" % n,
                          all(k in body for k in ("已闭合", "未闭合", "当前不可判定")))
            ok_all &= rec("P3", "三段交接字段：%s" % n,
                          ("工程过程" in body and "交接状态" in body and "最终结果" in body))
            ok_all &= rec("P3", "失败回退点字段：%s" % n,
                          ("失败回退" in body) or ("回退" in body))
            ok_all &= rec("P3", "证据落点字段：%s" % n,
                          ("证据落点" in body))
    ok_all &= rec("P3", "`.eureka/documents/.gitkeep` 存在",
                  os.path.isfile(os.path.join(ROOT, ".eureka", "documents", ".gitkeep")))

    # ---------------- T1
    ok_all &= rec("T1", "T1 SKILL.md 存在", os.path.isfile(T1))
    t1 = read(T1)
    fm1 = frontmatter(t1) or {}
    ok_all &= rec("T1", "frontmatter 无 description 字段", "description" not in fm1, str(list(fm1)))
    ok_all &= rec("T1", "frontmatter name = gn004-eurekaspec-review",
                  fm1.get("name") == "gn004-eurekaspec-review")
    ok_all &= rec("T1", "九判据 SP-01..SP-09 全在",
                  all(("SP-0%d" % i) in t1 for i in range(1, 10)))
    ok_all &= rec("T1", "六探针 PR-01..PR-06 全在",
                  all(("PR-0%d" % i) in t1 for i in range(1, 7)))
    for label in ["对照物清单", "失败分级表", "T1 输出结构", "判据执行卡", "探针协议卡", "降级"]:
        ok_all &= rec("T1", "含构件：%s" % label, label in t1)
    ok_all &= rec("T1", "判据执行卡.md 存在",
                  os.path.isfile(os.path.join(T1_REF, "判据执行卡.md")))
    ok_all &= rec("T1", "探针协议卡.md 存在",
                  os.path.isfile(os.path.join(T1_REF, "探针协议卡.md")))
    canon = read(os.path.join(T1_REF, "判据执行卡.md"))
    ok_all &= rec("T1", "正本总表含 9 条在案", canon.count("| **SP-0") == 9,
                  "count=%d" % canon.count("| **SP-0"))
    probe = read(os.path.join(T1_REF, "探针协议卡.md"))
    ok_all &= rec("T1", "探针卡含六探针", all(("PR-0%d" % i) in probe for i in range(1, 7)))

    # ---------------- C1
    a1 = os.path.join(LEDGER, "c1_assembly.md")
    a2 = os.path.join(LEDGER, "c1_alignment.md")
    ok_all &= rec("C1", "c1_assembly.md 存在", os.path.isfile(a1))
    ok_all &= rec("C1", "c1_alignment.md 存在", os.path.isfile(a2))
    if os.path.isfile(a1):
        body = read(a1)
        ok_all &= rec("C1", "装配登记四列齐（源路径/触发语/产出契约/挂点）",
                      all(k in body for k in ("源 skill 路径", "触发语", "产出契约", "规划链挂点")))
    if os.path.isfile(a2):
        body = read(a2)
        # 差异行必须实质：>=8 行，且任一差异行不得以「未发现 / 无差异」充当结论
        d_rows = [ln for ln in body.splitlines() if ln.startswith("| **D")]
        no_placeholder = all(("未发现" not in ln and "无差异" not in ln) for ln in d_rows)
        ok_all &= rec("C1", "对齐表显式登记差异（>=8 行，且无占位式结论）",
                      len(d_rows) >= 8 and no_placeholder,
                      "diff_rows=%d, no_placeholder=%s" % (len(d_rows), no_placeholder))
        ok_all &= rec("C1", "对 Geass/Homura/GN-004 三族均对账",
                      all(k in body for k in ("Geass", "Homura", "GN-004")))

    # ---------------- H1
    ok_all &= rec("H1", "`.opencode/rules/rules-1.md` 存在", os.path.isfile(R_OPEN))
    ok_all &= rec("H1", "`.eureka/rules/rules-1.md` 存在", os.path.isfile(R_EUR))
    ro, re_ = read(R_OPEN), read(R_EUR)
    for name, body in (("opencode", ro), ("eureka", re_)):
        ok_all &= rec("H1", "%s 含三问钩子段" % name, "规划三问钩子" in body)
        ok_all &= rec("H1", "%s 含一行结论固定格式" % name,
                      "定档=L<0|1|2>" in body and "规划三问结论" in body)
        ok_all &= rec("H1", "%s 含再入指路牌" % name, "再入指路牌" in body)
        ok_all &= rec("H1", "%s 含写边界 J8" % name, "J8" in body)
    ok_all &= rec("H1", "eureka 表 A S0 行已指向新段落",
                  "规划三问钩子 = 本文件 §四" in re_)
    ok_all &= rec("H1", "eureka 表 A S6 行 gn004 已翻转（不再「暂名·未落地」）",
                  "**f25 已落地**" in re_ and "gn004-eurekaspec-review（暂名" not in re_)
    ok_all &= rec("H1", "eureka 表 B kongming 已翻转",
                  "**f25 已落地**（`.eureka/skills/kongming-spec-forge/`）" in re_)
    ok_all &= rec("H1", "eureka-migration 占位未被改动（仍「暂名·未落地」）",
                  "`eureka-migration` | 迁移转化工具" in re_ and "暂名·未落地" in re_)

    # hash manifest
    ok_all &= rec("H1", "h1_hash_manifest.json 存在", os.path.isfile(MANIFEST))
    if os.path.isfile(MANIFEST):
        man = json.load(io.open(MANIFEST, encoding="utf-8"))
        import hashlib
        for ent in man["files"]:
            p = os.path.join(ROOT, ent["path"].replace("/", os.sep))
            cur = hashlib.sha256(open(p, "rb").read()).hexdigest().upper()
            ok_all &= rec("H1", "改后 hash 一致：%s" % ent["path"],
                          cur == ent["sha256_after"].upper(), cur[:16])

    # ---------------- 红先证 / FC12 证据
    for fn, key in (("t1_redgreen_red.json", "RED_CONFIRMED"),
                    ("t1_redgreen_green.json", "GREEN_CONFIRMED"),
                    ("fc12_redgreen_red.json", "RED_CONFIRMED"),
                    ("fc12_redgreen_green.json", "GREEN_CONFIRMED")):
        p = os.path.join(EV, fn)
        exists = os.path.isfile(p)
        ok_all &= rec("红先证", "证据存在：%s" % fn, exists)
        if exists:
            d = json.load(io.open(p, encoding="utf-8"))
            ok_all &= rec("红先证", "结果已确认：%s" % fn, d.get("result") == key,
                          d.get("result"))

    # ---------------- FC12 对账器复跑
    sys.path.insert(0, EV)
    try:
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            "fc12", os.path.join(EV, "fc12_reconcile.py"))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        res = mod.reconcile(mod.SELF_DEFAULT)
        ok_all &= rec("FC12", "对账差异清单为空", not res["diffs"],
                      json.dumps(res["diffs"], ensure_ascii=False)[:200])
        ok_all &= rec("FC12", "9 条判据全 PASS",
                      all(r["verdict"] == "PASS" for r in res["rows"]))
        ok_all &= rec("FC12", "自检视图区无探针/分级越界",
                      not res["scope_violations"])
    except Exception as e:  # noqa: BLE001
        ok_all &= rec("FC12", "对账器可执行", False, repr(e))

    passes = sum(1 for r in results if r["result"] == "PASS")
    fails = [r for r in results if r["result"] == "FAIL"]
    out = {
        "channel": "A（过饱和机械化静态断言）",
        "date": "2026-11-01",
        "total": len(results),
        "pass": passes,
        "fail": len(fails),
        "overall": "PASS" if ok_all and not fails else "FAIL",
        "three_value": "已闭合" if ok_all and not fails else "未闭合",
        "failed_items": fails,
        "results": results,
    }
    p = os.path.join(EV, "channelA_static.json")
    with io.open(p, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
        f.write("\n")
    print(json.dumps({"overall": out["overall"], "pass": passes,
                      "fail": len(fails),
                      "failed": [f["item"] + ":" + f["check"] for f in fails]},
                     ensure_ascii=False))
    return 0 if out["overall"] == "PASS" else 2


if __name__ == "__main__":
    sys.exit(main())
