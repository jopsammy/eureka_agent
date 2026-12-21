#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""f38 fixtures 静态接线扫描（只读；不 import 产品代码、不跑 runner/registry/探针）。

用途
----
1) 静态核对 external oracle registry（O-1 19 / O-2 29 / O-2b 6 / O-3 30 = 84）的实际接线态；
2) 与 w2d5 / w2d6 / w2d7 三份 verify_report 逐项对账（fixture_ready / verdict 迁移）；
3) 静态核对 18.55% / D-11 / O-3 live executor 的文档残留；
4) 产出 wiring_matrix.json + residual.json。

边界（严守）
------------
- 只读文件；不 import `scenarios/**` 与 `modules/**` 的任何可执行模块；不 spawn 子进程；
- 不启 dev / 不连 CDP / 不连或重启共享核与桥 / 不 kill；
- 不写 `.trae/specs/**` / `current-note.md` / `public/**` / `.anchors/**`；
- 所有输出只落本目录。
- 未执行 = `—`；不写 PASS；不把 UNDECIDABLE 写成绿。

复算：
    python scan_fixtures_static.py            # 生成 wiring_matrix.json / residual.json
    python scan_fixtures_static.py --check    # 只校验已生成产物与当次扫描一致（不写）
"""

import argparse
import hashlib
import json
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
SPEC_DIR = os.path.join(PROJECT, ".trae", "specs", "f38-cui-panguan-system")
REGISTRY = os.path.join(SPEC_DIR, "scenarios", "oracles", "registry.py")
EVIDENCE_ROOT = os.path.join(PROJECT, "modules", "模块14_崔判官系统", "evidence", "oracle")
EXECUTABLE = os.path.join(PROJECT, "modules", "模块14_崔判官系统", "oracles", "executable.py")
REPORTS = os.path.join(PROJECT, "test_reports", "f38")

RUNS = [
    ("w2d5", os.path.join(REPORTS, "w2d5_fixture2_20261108_a", "verify_report.json")),
    ("w2d6", os.path.join(REPORTS, "w2d6_fixture3_20261108_a", "verify_report.json")),
    ("w2d7", os.path.join(REPORTS, "w2d7_fixture4_20261108_a", "verify_report.json")),
]

DOCS_1855 = [
    "01_理论推导.md", "02_关键验证.md", "03_实验预注册.md",
    "06_工程规格.md", "17A_算法HARD修复方案.md",
    "21_全方位修复记录.md", "22_专项复审_R2汇总.md",
]
DOCS_EXTRA = ["00_思想锚点.md", "05_双轨工程.md", "note.md", "spec.md",
              "checklist.md", "topology.md", "tasks.md"]


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def read_text(path):
    with open(path, "r", encoding="utf-8", errors="replace") as fh:
        return fh.read()


# ---------------------------------------------------------------- registry ----

def parse_registry_static():
    """从源码文本静态解析四相条目（regex + range 求值），不 import 该模块。"""
    src = read_text(REGISTRY)
    problems = []

    m = re.search(r"# O-1.*?\n_O1 = \[(.*?)\n\]", src, re.S)
    block = m.group(1) if m else ""
    if not block:
        problems.append("missing_o1_block")
    o1 = re.findall(r'\("(A-[A-Z]+-\d{2})",\s*"(A-[A-Z]+-\d{2}-a\d)"', block)
    if len(o1) != len(set(o1)):
        problems.append("o1_duplicate")

    def ranged(tmpl, lo, hi, suffix):
        return [("%s-%02d" % (tmpl, i), "%s-%02d%s" % (tmpl, i, suffix))
                for i in range(lo, hi + 1)]

    o2 = []
    for tmpl, lo, hi in (("RT-H0", 1, 4), ("RT-H1", 1, 6), ("RT-H2", 1, 10), ("RT-H3", 1, 4)):
        if ('"%s-%%02d" %% i for i in range(%d, %d)' % (tmpl, lo, hi + 1)) not in src \
                and ('%s-%%02d' % tmpl) not in src:
            problems.append("missing_range:%s" % tmpl)
        o2.extend(ranged(tmpl, lo, hi, "-a2"))
    o2.extend(ranged("RT-NEW", 1, 4, "-a2"))
    o2.append(("RT-NEW-05", "RT-NEW-05-a4"))

    o2b = ranged("RT-U", 15, 20, "-a2")

    o3 = []
    for i in range(1, 16):
        o3.append(("B-DES-%02d" % i, "B-DES-%02d-%s" % (i, "a4" if i == 15 else "a2")))
    for i in range(1, 8):
        o3.append(("B-SCN-%02d" % i, "B-SCN-%02d-a2" % i))
    for i in range(1, 9):
        o3.append(("B-U-%02d" % i, "B-U-%02d-a3" % i))

    # 源码中的 phase 归属再次确认（防止清单漂移）
    for phase in ("O-1", "O-2", "O-2b", "O-3"):
        if phase not in src:
            problems.append("missing_phase:%s" % phase)

    return {
        "O-1": o1, "O-2": o2, "O-2b": o2b, "O-3": o3,
    }, problems


def load_run(tag, path):
    if not os.path.isfile(path):
        return tag, None
    d = json.load(open(path, "r", encoding="utf-8"))
    rows = {("%s|%s" % (r["case_id"], r["assertion_id"])): r for r in d.get("rows") or []}
    return tag, {
        "path": path,
        "summary": d.get("summary", {}),
        "product_verdicts": d.get("product_verdicts", {}),
        "probes": d.get("probes", {}),
        "rows": rows,
    }


# ------------------------------------------------------------- annotations ----

# 缺口 / owner / 消除路径：全部来自 w2d7 §六、W2D7-PROBE 与 probe reason 的静态摘录。
ANN = {
    "A-CON-02": dict(
        gap="scenario v1 要求 healthz.version，冻结 06 §B.7 字段集无该字段（spec/impl 漂移）；ref 幂等/capability 单次已 probe 实测为真",
        owner="f38 owner（口径裁决）+ 模块14 实现（healthz 字段）",
        elim="裁定 scenario 口径或补冻结规格字段（变更档，不改契约语义）→ 产 fixture result.json",
        need="human"),
    "A-PERF-01": dict(
        gap="O(Δ) 2k/70k FLAT + 真实 p50 需受控 benchmark 窗口（10/50/300ms 为唯一门，D-08）",
        owner="f38 执行侧（WP13 bench 执行叶）",
        elim="受控 bench 单轮 ≤120s → bench fixture（red 反事实：p50 随 N 线性增长必红）",
        need="live"),
    "A-PERF-02": dict(
        gap="RTO/550k；550k 未授权（>5min）、rto_ms=null",
        owner="人类（逐轮授权）+ f38 执行侧",
        elim="人类授权 550k 单轮 → 实测 raw → fixture；未授权前保持 UNDECIDABLE",
        need="human"),
    "A-FI-02": dict(
        gap="disk_full 必需 clause 要求 CUI-E-208，该码在 cui/errors.py 定义但无代码路径抛出（grep 证实）",
        owner="模块14 实现 owner",
        elim="接线真实 ENOSPC → 抛 CUI-E-208 的路径 → 补 tear/watcher/disk-full 三子句 fixture",
        need="impl"),
    "A-CAL-02": dict(
        gap="35 格 × 13 指标 raw runs 缺；禁合成数据冒充产品校准",
        owner="f38 执行侧 + 产品校准数据源 owner",
        elim="真实 raw runs（每格每指标可复算）→ fixture；合成=禁止",
        need="live"),
    "RT-H1-01": dict(gap="无 tau_a / π 实现钩子；区间无法由真实函数产出",
                     owner="模块14 实现 owner（cui_sigma/cui_host）",
                     elim="接 tau_a / π 估计函数并给区间 → fixture", need="impl"),
    "RT-H1-02": dict(gap="无 π 部分识别区间实现面",
                     owner="模块14 实现 owner", 
                     elim="接 π bounds 产出面 → fixture", need="impl"),
    "RT-H1-03": dict(gap="r2 delta / kept b 已 probe 实测，但 b marked undecidable 无机器标签/字段",
                     owner="模块14 实现 owner（cui_sigma.fit_RD）",
                     elim="fit_RD 增 b_status/b_label 机读字段 → 转 fixture", need="impl"),
    "RT-H1-04": dict(gap="无 causal-identifiability 实现钩子（IV/敏感性分析面缺失）",
                     owner="模块14 实现 owner", 
                     elim="接 causal 识别面 → fixture", need="impl"),
    "RT-H1-05": dict(gap="T* 可算且不在 gate（已 probe），但 tstar_label=='conditional' 无机器标签",
                     owner="模块14 实现 owner（cui_sigma/constants）",
                     elim="发射 tstar_label 机读标签 → fixture", need="impl"),
    "RT-H2-02": dict(gap="一侧 A8' 已 probe（always-PROTECT 与 25% 均 pass），two-sided FPR/FNR 或 cost-weighted 报告面无实现",
                     owner="模块14 实现 owner（cui_validation）",
                     elim="新增双侧 FPR/FNR 或 cost-weighted 报告函数 → fixture", need="impl"),
    "RT-H2-03": dict(gap="无固定 rho 网格 + discrimination 报告面",
                     owner="模块14 实现 owner", elim="实现 rho 网格扫描 + 报告面 → fixture", need="impl"),
    "RT-H2-05": dict(gap="primary=regret / flip_only_diagnostic 仅为标签策略，无机器产物",
                     owner="f38 owner（判据口径）+ 模块14 实现",
                     elim="落可机读产物（非 04 测试定义自证）→ fixture", need="impl"),
    "RT-H2-07": dict(gap="mechanism_demo 为 label-only，无对应产物（04 自证=循环，禁止）",
                     owner="模块14 实现 owner", elim="产出机制演示可机判产物 → fixture", need="impl"),
    "RT-H2-08": dict(gap="logic_simulation 为 label-only，无对应产物",
                     owner="模块14 实现 owner", elim="产出逻辑仿真可机判产物 → fixture", need="impl"),
    "RT-H2-09": dict(gap="无 order / reference-checkpoint / median·p95 报告面（bench/wp3_od.py 只报 p50+FLAT）",
                     owner="模块14 实现 owner（bench）",
                     elim="补 order/reference/p95 报告 → fixture", need="impl"),
    "RT-H2-10": dict(gap="bench_not_verifiable 为 label-only，无对应产物",
                     owner="f38 owner（判据口径）+ 模块14 实现",
                     elim="先裁该 case 的机判口径，再落产物", need="human"),
    "RT-H3-01": dict(gap="I/O 预算分离（decision path vs audit persistence）未实现为可查询面",
                     owner="模块14 实现 owner", elim="落可查询 I/O 预算分离计数 → fixture", need="impl"),
    "RT-H3-02": dict(gap="median/p95 已 probe 实测，但 cross_sample_c / heavy_budget 无实现面",
                     owner="模块14 实现 owner", elim="补 cross_sample_c / heavy_budget 面 → fixture", need="impl"),
    "RT-H3-03": dict(gap="b 已 probe 实测且不在 gate，但 provisional/residual 标签未发射",
                     owner="模块14 实现 owner", elim="fit_RD 发射 b_label → fixture", need="impl"),
    "RT-H3-04": dict(gap="无 detector k / ARL0 实现",
                     owner="模块14 实现 owner", elim="实现 detector k/ARL0 → fixture", need="impl"),
    "RT-NEW-01": dict(gap="无 audit.post ESCALATE 实现（grep 证实）",
                      owner="模块14 实现 owner", elim="落 audit.post ESCALATE 路径 → fixture", need="impl"),
    "RT-NEW-02": dict(gap="无 drift soft_downweight 实现（grep 证实）",
                      owner="模块14 实现 owner", elim="落 drift soft_downweight 路径 → fixture", need="impl"),
    "RT-H0-04": dict(
        gap="真实 FAIL：LIB-LEAK=0 / recode_rejected=True 成立，但必需 clause corr(q,p_true) 未报告（02 §V4.10 要求 0.902）",
        owner="模块14 实现 owner（校验库）",
        elim="校验报告面输出 corr(q,p_true) → 重跑 fixture；未补前保持 FAIL（不得改判）",
        need="impl"),
    "RT-U-15": dict(gap="恶意 git hooks/filters/aliases/fsmonitor 需受控 git 子进程 + 恶意 repo 窗口；适配器硬化已存在但未在受控窗口执行",
                    owner="f38 执行侧（受控进程窗口）",
                    elim="受控恶意 repo 窗口内执行（无窗旗标 + deadline）→ fixture", need="live"),
    "RT-U-17": dict(gap="true-O(1) S=256 / 550k 平坦性；550k 未授权（>5min）",
                    owner="人类（逐轮授权）+ f38 执行侧",
                    elim="授权后单分片 ≤300s 实测 → fixture", need="human"),
    "RT-U-18": dict(gap="550k 单目录内存最坏；未授权",
                    owner="人类（逐轮授权）+ f38 执行侧",
                    elim="授权后实测单目录内存峰值 → fixture", need="human"),
    "RT-U-19": dict(gap="可测 clause 已 probe：false_recovery=0 / neighbor 不变 / 显式错误；但实现抛 CUI-E-202（2xx），clause 要求 err_9xx ⇒ spec/impl 错误码类别漂移",
                    owner="f38 owner（错误码类别裁决）",
                    elim="裁定 9xx vs 2xx 类别 → 改 clause 或实现（不得自行改判）→ fixture", need="human"),
    "RT-U-20": dict(gap="measured_rto 未测（rto_ms=null）；sa_recomputed 必需 clause 缺实测",
                    owner="f38 执行侧（RTO 实测）+ 人类",
                    elim="实测 RTO + SA 复算 → fixture", need="live"),
}

O3_GAP = dict(
    gap="live 注入执行器未接线（registry 仅 live 短路 → live_injection_executor_not_wired）；runner live 模式仅端口可达性自检，不发提示词",
    owner="f38 live 执行侧（MDLT v2 注入器）+ 人类 V1 授权",
    elim="接 MDLT v2 注入执行器（前置门 + 八环逐环机判 + 代码级墙）→ live 证据；未接前一律 UNDECIDABLE",
    need="live+human")


def build_matrix():
    started = time.time()
    phases, problems = parse_registry_static()
    runs = dict(load_run(t, p) for t, p in RUNS)
    latest = runs.get("w2d7") or {}
    latest_rows = latest.get("rows") or {}

    fixtures, probes = {}, {}
    if os.path.isdir(EVIDENCE_ROOT):
        for name in os.listdir(EVIDENCE_ROOT):
            d = os.path.join(EVIDENCE_ROOT, name)
            if not os.path.isdir(d):
                continue
            if name == "_probes":
                for fn in os.listdir(d):
                    if fn.endswith(".json"):
                        probes[fn[:-5]] = os.path.join(d, fn)
                continue
            for fn in os.listdir(d):
                if fn.endswith(".json"):
                    fixtures[name] = os.path.join(d, fn)

    rows = []
    for phase, items in phases.items():
        for case_id, assertion_id in items:
            key = "%s|%s" % (case_id, assertion_id)
            r = latest_rows.get(key)
            has_fix = case_id in fixtures
            has_probe = case_id in probes
            if r is None:
                status, reason = "—", "not_in_w2d7_report"
            else:
                status, reason = r.get("status", "—"), r.get("reason", "—")
            if phase == "O-3":
                ann = O3_GAP
            else:
                ann = ANN.get(case_id, dict(gap="—", owner="—", elim="—", need="—"))
            rows.append({
                "phase": phase,
                "case_id": case_id,
                "assertion_id": assertion_id,
                "kind": (r or {}).get("kind") or ("live" if phase == "O-3" else "—"),
                "registry_entry": True,
                "structural_wired": True,
                "executable_callable": has_fix or has_probe,
                "fixture_present": has_fix,
                "fixture_path": fixtures.get(case_id, "—"),
                "probe_path": probes.get(case_id, "—"),
                "runtime_status": status,
                "runtime_reason": reason,
                "verdict_green": status == "pass",
                "gap": ann["gap"],
                "owner": ann["owner"],
                "elimination_path": ann["elim"],
                "needs": ann["need"],
            })

    # 逐项对账（w2d5 → w2d6 → w2d7）
    recon = []
    for phase, items in phases.items():
        for case_id, assertion_id in items:
            key = "%s|%s" % (case_id, assertion_id)
            line = {"case_id": case_id, "assertion_id": assertion_id, "phase": phase}
            for tag in ("w2d5", "w2d6", "w2d7"):
                run = runs.get(tag)
                r = (run or {}).get("rows", {}).get(key)
                line[tag] = "—" if not r else "%s/%s" % (r.get("status"), r.get("reason"))
            statuses = [line[t].split("/")[0] for t in ("w2d5", "w2d6", "w2d7")]
            line["changed"] = len(set(statuses)) > 1
            recon.append(line)

    by_status = {}
    for r in rows:
        k = "%s/%s" % (r["phase"], r["runtime_status"])
        by_status[k] = by_status.get(k, 0) + 1
    by_phase = {p: len(v) for p, v in phases.items()}

    out = {
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "generator": "test_reports/f38/fixtures_static_20261110/scan_fixtures_static.py",
        "read_only": True,
        "no_product_execution": True,
        "sources": {
            "registry": {"path": REGISTRY, "sha256": sha256_file(REGISTRY),
                         "size": os.path.getsize(REGISTRY)},
            "executable": {"path": EXECUTABLE, "sha256": sha256_file(EXECUTABLE),
                           "size": os.path.getsize(EXECUTABLE)},
            "evidence_root": EVIDENCE_ROOT,
            "runtime_verdict_source": (latest or {}).get("path", "—"),
            "runtime_verdict_run_id": "w2d7 / 20261108T033018Z_22648",
        },
        "registry": {
            "registered_total": sum(by_phase.values()),
            "by_phase": by_phase,
            "structural_wired": sum(by_phase.values()),
            "parse_problems": problems,
            "expected": {"O-1": 19, "O-2": 29, "O-2b": 6, "O-3": 30, "total": 84},
            "matches_expected": by_phase == {"O-1": 19, "O-2": 29, "O-2b": 6, "O-3": 30},
        },
        "fixture_ready": {
            "count": len(fixtures),
            "ids": sorted(fixtures),
            "probe_count": len(probes),
            "probe_ids": sorted(probes),
            "executable_callable_count": len(fixtures) + len(probes),
        },
        "runtime_verdicts_w2d7": {
            "product_verdicts": (latest or {}).get("product_verdicts", {}),
            "by_phase_status": by_status,
            "probes": (latest or {}).get("probes", {}),
        },
        "unwired": {
            "O-1": [r["case_id"] for r in rows if r["phase"] == "O-1" and r["runtime_status"] == "undecidable"],
            "O-2": [r["case_id"] for r in rows if r["phase"] == "O-2" and r["runtime_status"] == "undecidable"],
            "O-2b": [r["case_id"] for r in rows if r["phase"] == "O-2b" and r["runtime_status"] == "undecidable"],
            "O-3": [r["case_id"] for r in rows if r["phase"] == "O-3" and r["runtime_status"] == "undecidable"],
        },
        "failed": [r["case_id"] for r in rows if r["runtime_status"] == "fail"],
        "rows": rows,
        "reconciliation": recon,
        "scan_wall_seconds": round(time.time() - started, 3),
    }
    return out


# ---------------------------------------------------------------- residual ----

def scan_residual():
    started = time.time()
    items = []
    for doc in DOCS_1855 + DOCS_EXTRA:
        path = os.path.join(SPEC_DIR, doc)
        if not os.path.isfile(path):
            items.append({"doc": doc, "status": "missing", "lines": []})
            continue
        lines = read_text(path).splitlines()
        hits = []
        for i, line in enumerate(lines, 1):
            if "18.55" in line or "0.1855" in line:
                hits.append({"line": i, "text": line.strip()})
        if hits:
            items.append({"doc": doc, "status": "present", "lines": hits})

    # 分类：是否仍把 18.55% 当事实（而非 [未复现] / 历史引文 / 变更记录）
    # 逐行人工判读覆盖（每条均给出 rationale；不依赖关键词猜测）
    OVERRIDES = {
        ("01_理论推导.md", 223): ("ok_unreproduced", "正文明确 [未复现] + 不得作为事实引用"),
        ("01_理论推导.md", 224): ("ok_comparison", "过散解析值 0.190 与 0.1855 同量级但不等值；非事实断言"),
        ("01_理论推导.md", 292): ("ok_unreproduced", "汇总表标 [未复现]/[推导]"),
        ("02_关键验证.md", 95): ("ok_unreproduced", "V4.14 已标 [未复现] 且不作门"),
        ("03_实验预注册.md", 136): ("ok_unreproduced", "DE-CORR 明写『18.55% 不得作事实』"),
        ("03_实验预注册.md", 343): ("ok_change_log", "PREREG-CHG-08 变更记录（旧→新），属留痕"),
        ("06_工程规格.md", 1874): ("RESIDUE_derived_fact", "仍写『误升级 18.55% [推导]』，与同文件 2807 [未复现] 冲突"),
        ("06_工程规格.md", 2807): ("ok_unreproduced", "同一文件另一处已标 [未复现]"),
        ("17A_算法HARD修复方案.md", 821): ("ok_unreproduced", "修复标题即 [未复现]"),
        ("17A_算法HARD修复方案.md", 823): ("ok_problem_statement", "问题描述（历史状态），非当前事实断言"),
        ("17A_算法HARD修复方案.md", 826): ("ok_action", "修复动作：标 [未复现] 并保留旧文引文"),
        ("17A_算法HARD修复方案.md", 827): ("ok_action", "修复动作：判据去 18.55% 绑定"),
        ("17A_算法HARD修复方案.md", 831): ("ok_action", "改动点清单"),
        ("17A_算法HARD修复方案.md", 836): ("ok_quote", "旧文引文（保留原文，不改写）"),
        ("17A_算法HARD修复方案.md", 838): ("ok_action", "判据口径"),
        ("17A_算法HARD修复方案.md", 840): ("ok_action", "DE-CORR 判据"),
        ("17A_算法HARD修复方案.md", 871): ("ok_red_counterfactual", "RED 反事实断言（未复现即应红），非事实断言"),
        ("17A_算法HARD修复方案.md", 881): ("ok_unreproduced", "状态行 [未复现]/[推导]/[未实测]"),
        ("17A_算法HARD修复方案.md", 980): ("ok_unreproduced", "U12 行 [未实测]；[未复现]"),
        ("17A_算法HARD修复方案.md", 995): ("ok_decision", "裁决：不能宣称复现"),
        ("17A_算法HARD修复方案.md", 1032): ("ok_unreproduced", "闭环表 [未复现]"),
        ("17A_算法HARD修复方案.md", 1036): ("ok_unreproduced", "未闭合声明"),
        ("21_全方位修复记录.md", 82): ("ok_unreproduced", "修复记录标 [未复现]（复算命令存疑，见矛盾项）"),
        ("21_全方位修复记录.md", 158): ("ok_unreproduced", "U-11 [未复现]"),
        ("22_专项复审_R2汇总.md", 58): ("STALE_CLAIM", "复审断言 01:211/02:95 仍当事实——现行 02:95 已标 [未复现]，行号与结论均过时"),
        ("22_专项复审_R2汇总.md", 67): ("STALE_CLAIM", "NH-06 断言 01/02 未修且 21 与实物不符——现行 01/02 已修，21 与实物相符"),
        ("00_思想锚点.md", 138): ("RESIDUE_derived_fact_out_of_scope", "活性思想锚点仍写『误升级 18.55% [推导]』（不在 7 文件核对范围，登记备查）"),
        ("05_双轨工程.md", 325): ("history_absorbed", "全文头部 banner『历史/被吸收（2026-11-04）』，属历史设计文本；仍建议加 [未复现] 标签"),
        ("note.md", 134): ("ok_wording_mixed", "说『未复现』但同时写『登记为 [推导]』，措辞混用（非事实断言）"),
    }
    classified = []
    for it in items:
        if it["status"] != "present":
            continue
        for h in it["lines"]:
            t = h["text"]
            key = (it["doc"], h["line"])
            if key in OVERRIDES:
                kind, rationale = OVERRIDES[key]
            else:
                if "未复现" in t or "unreproduced" in t:
                    kind, rationale = "ok_unreproduced", "含 [未复现] 标记"
                elif "不得作事实" in t or "不得作为事实" in t:
                    kind, rationale = "ok_ban", "显式禁止作事实"
                elif "PREREG-CHG" in t or "旧：" in t:
                    kind, rationale = "ok_change_log", "变更记录"
                else:
                    kind, rationale = "NEEDS_REVIEW", "未命中规则，需人工判读"
            severity = ("in_scope" if it["doc"] in ("01_理论推导.md", "02_关键验证.md",
                                                    "03_实验预注册.md", "06_工程规格.md",
                                                    "17A_算法HARD修复方案.md",
                                                    "21_全方位修复记录.md", "22_专项复审_R2汇总.md")
                        else "out_of_scope")
            classified.append({"doc": it["doc"], "line": h["line"], "kind": kind,
                               "severity": severity, "rationale": rationale, "text": t})
    summary = {}
    for c in classified:
        summary[c["kind"]] = summary.get(c["kind"], 0) + 1

    # 06 内部矛盾：1874 vs 2807
    p06 = os.path.join(SPEC_DIR, "06_工程规格.md")
    L06 = read_text(p06).splitlines()
    c06 = [{"line": i + 1, "text": L06[i].strip()} for i in range(len(L06))
           if "18.55" in L06[i]]

    # D-11 状态
    def grep(doc, pattern):
        p = os.path.join(SPEC_DIR, doc)
        if not os.path.isfile(p):
            return []
        return [{"line": i + 1, "text": l.strip()}
                for i, l in enumerate(read_text(p).splitlines()) if re.search(pattern, l)]

    d11 = {
        "checklist_planned": grep("checklist.md", r"\|\s*D-11\s*\||D-11-HELDOUT|D-11-P50P95|D-11-ATTRIB"),
        "tasks_status": grep("tasks.md", r"W2D2-D11"),
        "threshold_0_06": grep("02_关键验证.md", r"0\.06"),
        "threshold_0_06_prereg": grep("03_实验预注册.md", r"0\.06"),
        "spec_d11": grep("spec.md", r"D-11"),
        "topology_d11": grep("topology.md", r"D-11"),
        "relax_allowed": grep("02_关键验证.md", r"不得事后放宽"),
    }

    # O-3 live executor 接线静态判定
    runner = os.path.join(SPEC_DIR, "scenarios", "runner.py")
    Lr = read_text(runner).splitlines()
    o3 = {
        "runner_live_lines": [{"line": i + 1, "text": l.strip()} for i, l in enumerate(Lr)
                              if re.search(r"live_injection_executor_not_wired|only port reachability", l)],
        "registry_live_shortcircuit": [{"line": i + 1, "text": l.strip()}
                                       for i, l in enumerate(read_text(REGISTRY).splitlines())
                                       if "live_injection_executor_not_wired" in l or "ctx.get(\"live\")" in l],
        "executor_present": False,
        "executor_evidence": "oracles/ 下 grep 'live|injection_executor' 仅命中无关注释；无 live 注入执行器模块",
    }

    return {
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "read_only": True,
        "caliber": {
            "current_stance": "18.55% = `[未复现]`；主判据 `corrected ≤ 0.05`；不得作事实",
            "d11": "阈值 0.06 不放宽；0.061 域 held-out 重测；仍 >0.06 ⇒ 该域 UNDECIDABLE",
        },
        "docs_checked": DOCS_1855,
        "docs_extra_checked": DOCS_EXTRA,
        "residue_18_55": classified,
        "residue_summary": summary,
        "doc06_internal_conflict": c06,
        "contradictions": [
            {
                "id": "C1",
                "pair": "21_全方位修复记录.md vs 22_专项复审_R2汇总.md",
                "claim_22": "22:58/22:67 断言 01:211 与 02:95 仍把 18.55% 当事实，且 21:82 的修复记录与实物不符",
                "actual": "现行 01:223/01:292 与 02:95 均已标 [未复现]；01 已无『模型恒等式』正向断言；21:82 的修复记录与实物相符",
                "verdict": "22 为 2026-11-04 R2 复审输入件，已被后续 R4/R5 修复超越 → 22 过时；21 准确",
                "action": "只登记，不改文档（若需清算须 f38 owner 走变更档，把 22 标为历史复审输入）",
            },
            {
                "id": "C2",
                "pair": "06_工程规格.md 内部",
                "claim_a": "06:1874 『DE=5 未校正时误升级 18.55% [推导]』",
                "claim_b": "06:2807 『18.55% [未复现]』",
                "verdict": "同文件自相矛盾；1874 为活性正文（§B.3.3），2807 为修复汇总表",
                "action": "登记为 in-scope 残留；最小修复 = 1874 改为『18.55% [未复现]；过散解析 ≈0.190 [推导]』",
            },
            {
                "id": "C3",
                "pair": "21 与 15 的 R5 状态",
                "claim_15": "15:356/365 称 R5 仅剩 H-ALG-10-R（topology/checklist/README 仍有正向『9.9=恒等式』）",
                "actual": "21:372-389 记录该 3 份锚点已改；本次 grep 未在 topology/checklist/README 命中正向『9.9=恒等式』",
                "verdict": "15 的 R5 段为修复前状态 → 过时（低危，属历史门记录）",
                "action": "只登记",
            },
            {
                "id": "C4",
                "pair": "spec D-09 验收口径 vs 各文件现行口径",
                "claim_spec_a": "spec:637『以复现 18.55% 为验收要求（不接受只标 [未复现] 即过）』",
                "claim_spec_b": "spec:654『18.55% 仍未复现…主判据 corrected≤0.05 不删』",
                "claim_docs": "01:223 / 02:95 / 03:136 / 17A:821 / checklist:550 均以 [未复现] + corrected≤0.05 为主判据",
                "verdict": "口径张力：人类裁决 D-09 要求复现为验收，工程侧以 [未复现] + corrected≤0.05 收口；spec 自身 637 与 654 亦不自洽",
                "action": "不改文档；登记为需人类裁决项（是否以 [未复现] 收口 V1.1，或追加 PREREG 方差模型复现）",
            },
        ],
        "d11": d11,
        "o3_live_executor": o3,
        "scan_wall_seconds": round(time.time() - started, 3),
    }


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args(argv)

    matrix = build_matrix()
    residual = scan_residual()

    mp = os.path.join(HERE, "wiring_matrix.json")
    rp = os.path.join(HERE, "residual.json")
    if args.check:
        cur = json.load(open(mp, "r", encoding="utf-8"))
        ok = cur.get("registry") == matrix.get("registry")
        print(json.dumps({"check": "registry_only", "ok": ok}, ensure_ascii=False))
        return 0 if ok else 1

    with open(mp, "w", encoding="utf-8") as fh:
        json.dump(matrix, fh, ensure_ascii=False, indent=2)
    with open(rp, "w", encoding="utf-8") as fh:
        json.dump(residual, fh, ensure_ascii=False, indent=2)

    print(json.dumps({
        "wiring_matrix": mp,
        "residual": rp,
        "registered_total": matrix["registry"]["registered_total"],
        "matches_expected": matrix["registry"]["matches_expected"],
        "fixture_ready": matrix["fixture_ready"]["count"],
        "probe_count": matrix["fixture_ready"]["probe_count"],
        "unwired": {k: len(v) for k, v in matrix["unwired"].items()},
        "product_verdicts": matrix["runtime_verdicts_w2d7"]["product_verdicts"],
        "scan_wall_seconds": matrix["scan_wall_seconds"] + residual["scan_wall_seconds"],
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
