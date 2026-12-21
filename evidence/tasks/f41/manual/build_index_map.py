# -*- coding: utf-8 -*-
"""F41 / WP-3.1：手册索引与映射复算脚本（可重跑 · 幂等 · 代码级 deadline ≤120s）。

产物（同目录）：
  - index_map.json          ：逐 B-ID 机读映射（B-1..B-110）
  - duplicate_candidates.md ：疑似重复型条目对（仅登记，不处置）
  - index_section.md        ：待插入手册头部的「〇、索引」节（供人工追加，不改既有正文）

复算：python test_reports/f41/manual/build_index_map.py
"""
import hashlib
import io
import json
import os
import re
import sys
import threading
import time
from datetime import datetime, timezone

DEADLINE_S = 120.0
START = time.monotonic()
MANUAL = r"D:\eureka_agent\.trae\documents\工艺锚点族\10_机器活测与对账手册.md"
BASELINE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "baseline",
                        "manual_pre_index_20261120.md")
HERE = os.path.dirname(os.path.abspath(__file__))

# deprecated 登记表（仅登记，正文与标题行零改动）。
# 收入判据：实现内明细被同域更完整条目完全覆盖（手册 §B-增补16 来源声明明示
# 「把既有 B-1~B-4 与 B-85~B-89 升级为统一的时间墙 v2 施工模板」）。
DEPRECATED = {
    1: {"superseded_by": "B-90",
        "reason": "单步 deadline 已并入三段式时间墙骨架（§B-增补16 明示将 B-1~B-4 升级为时间墙 v2 模板）"},
    3: {"superseded_by": "B-91",
        "reason": "no-progress/stall 判据由 B-91 细化（观察面选取 + 窗口 + STALL 落盘）"},
    4: {"superseded_by": "B-91",
        "reason": "超时三值口径由 B-91 完整给出（HIT / CONFIRMED_EMPTY / TIMEOUT_UNDECIDABLE）"},
}

# 12 组重复候选逐组裁决（与 DUP_GROUPS 下标一一对应）。
# verdict: 待观察 / deprecated（B-ID）/ 部分 deprecated / 脚本级 deprecated
DECISIONS = [
    {"main": "F21-B-25", "deprecated": [], "verdict": "待观察",
     "note": "B-43 自述『续 F21-B-25 四型，新增类型三式』——属增量扩展，非重复"},
    {"main": "B-91", "deprecated": ["B-4"], "verdict": "deprecated（B-ID）",
     "note": "B-91 完整覆盖超时三值口径；B-4 原理层表述保留不删"},
    {"main": "B-89", "deprecated": [], "verdict": "待观察",
     "note": "三者各含独立要件：四值状态机 / stall 三值细化 / rc 与四值对齐"},
    {"main": "B-90", "deprecated": [], "verdict": "待观察",
     "note": "B-87 外层 subprocess 与『不杀 dev』、B-92 委派 time_wall 字段均未被 B-90 覆盖"},
    {"main": "B-85", "deprecated": [], "verdict": "待观察",
     "note": "六项各自独立前置门要件（第一步 / 体检 / 目标身份 / model / bootstrap / 同 run）"},
    {"main": "B-95", "deprecated": [], "verdict": "待观察",
     "note": "B-108 追加『同 run、禁旁路』操作要件，非纯复述"},
    {"main": "B-90 / B-91", "deprecated": ["B-1", "B-3"], "verdict": "部分 deprecated",
     "note": "B-1→B-90（单步 deadline 并入骨架）、B-3→B-91（stall 判据细化）；B-2 心跳/进度未被覆盖 ⇒ 待观察"},
    {"main": "F21-B-24", "deprecated": [], "verdict": "待观察",
     "note": "前置遮挡闸 vs 按钮在场≠可见，失败模式不同"},
    {"main": "F21-B-66", "deprecated": [], "verdict": "待观察",
     "note": "offset 领用 vs 核口漂移，同为运行期权威但动作不同"},
    {"main": "F21-B-68", "deprecated": [], "verdict": "待观察",
     "note": "桥容量单点 vs backlog 饱和分型（观测口径 vs 定义口径）"},
    {"main": "test_reports/mdlt_gov_skill_20261110/bind_model2.py", "deprecated": [], "verdict": "脚本级 deprecated",
     "note": "v2 改写取代 v1；非 B-ID，不纳入 B-ID 登记表"},
    {"main": "test_reports/mdlt_gov_skill_20261110/click_deepseek2.py", "deprecated": [], "verdict": "脚本级 deprecated",
     "note": "v2 改写取代 v1；非 B-ID，不纳入 B-ID 登记表"},
]


def _watchdog():
    io.open(os.path.join(HERE, "deadline_hit.txt"), "w", encoding="utf-8").write(
        "deadline hit: %.0fs\n" % DEADLINE_S)
    os._exit(124)


def check_deadline(where):
    el = time.monotonic() - START
    if el > DEADLINE_S:
        io.open(os.path.join(HERE, "deadline_hit.txt"), "w", encoding="utf-8").write(
            "deadline hit at %s: %.1fs\n" % (where, el))
        sys.exit(124)


TOPIC_ORDER = [
    "前置门与目标身份",
    "端口与实例归属",
    "注入与输入驱动",
    "判据·四值·器械自检·红先证",
    "时间墙·节拍·卡死·资源",
    "唯一入口·适配器·manifest·证据",
    "多开并行与共享核桥",
    "进程端口生命周期与清理",
    "渲染层·CDP·playwright",
    "主进程·构建·vitest/mock",
    "幂等性对账与会话登记",
    "委派与治理子代理",
    "环境工具链陷阱",
    "假绿假红与归因纪律",
]

TOPIC_GROUPS = {
    "前置门与目标身份": [1, 7, 37, 45, 85, 88, 101, 103, 104, 108],
    "端口与实例归属": [5, 66, 68, 70, 73, 75, 88],
    "注入与输入驱动": [2, 3, 4, 8, 24, 27, 47, 72, 86],
    "判据·四值·器械自检·红先证": [4, 6, 11, 15, 18, 23, 25, 30, 33, 39, 43,
                              51, 53, 55, 57, 59, 77, 82, 84, 86, 89, 91, 93,
                              96, 106, 107],
    "时间墙·节拍·卡死·资源": [1, 2, 3, 4, 5, 67, 76, 87, 90, 91, 92, 94, 109, 110],
    "唯一入口·适配器·manifest·证据": [5, 26, 34, 36, 42, 54, 81, 87, 94, 95, 96,
                                 98, 99, 100, 102, 105, 106, 108, 109],
    "多开并行与共享核桥": [5, 6, 9, 14, 19, 35, 38, 44, 45, 46, 65, 66, 67, 68,
                     69, 70, 71, 73, 74, 75, 76, 78, 79, 97, 104, 110],
    "进程端口生命周期与清理": [6, 7, 9, 12, 14, 37, 41, 44, 46, 48, 50, 52, 60, 61,
                       62, 63, 64, 69, 71, 87, 97],
    "渲染层·CDP·playwright": [1, 2, 3, 4, 6, 7, 8, 9, 17, 24, 27, 28, 32, 53, 56,
                           58, 77, 83],
    "主进程·构建·vitest/mock": [1, 2, 5, 9, 10, 11, 15, 19, 20, 31, 32, 33, 54],
    "幂等性对账与会话登记": [29, 42, 74, 77, 78, 83],
    "委派与治理子代理": [1, 2, 81, 92, 98, 107],
    "环境工具链陷阱": [3, 7, 8, 10, 13, 16, 21, 31, 40, 49, 61, 62],
    "假绿假红与归因纪律": [1, 4, 6, 8, 10, 11, 15, 18, 20, 21, 22, 23, 25, 26, 27,
                    28, 29, 30, 35, 36, 38, 41, 43, 47, 48, 50, 51, 52, 53, 55,
                    56, 57, 59, 60, 64, 80, 82, 84, 93, 100, 102, 105],
}

SECTION_ORDER = ["P0·preflight", "P1·drive", "P2·judge", "P3·closeout", "通用约束", "manifest"]
SECTION_BY_N = {}
for n in [1, 7, 5, 37, 85, 88, 90, 92, 95, 96, 101, 102, 103, 104, 105, 108, 109, 110]:
    SECTION_BY_N.setdefault(n, []).append("P0·preflight")
for n in [3, 72, 86]:
    SECTION_BY_N.setdefault(n, []).append("P1·drive")
for n in [77, 80, 81, 84, 89, 91, 106, 107]:
    SECTION_BY_N.setdefault(n, []).append("P2·judge")
for n in [87, 94, 97, 98, 99, 100]:
    SECTION_BY_N.setdefault(n, []).append("P3·closeout")
for n in [1, 5, 87, 90, 92, 95, 100, 102, 105, 106, 108, 109, 110]:
    SECTION_BY_N.setdefault(n, []).append("通用约束")

RECIPE_BY_N = {}
for n in [107, 101, 103, 105, 106, 108]:
    RECIPE_BY_N.setdefault(n, []).append("gov_skill_visibility")
for n in [77, 86, 89, 94]:
    RECIPE_BY_N.setdefault(n, []).append("render_correctness_three_layer")
for n in [85, 86, 88, 104]:
    RECIPE_BY_N.setdefault(n, []).append("eureka_toggle_live")

# 语义重复候选（仅登记；处置待 WP-2.3 后的归档波次）。行号为改前快照。
DUP_GROUPS = [
    {"ids": ["F21-B-25", "F21-B-43"], "topic": "器械缺陷案例集",
     "reason": "B-43 标题自述『续 F21-B-25 四型』；同主题连续追加，存在可合并空间",
     "evidence": "手册改前 L1129 / L1259"},
    {"ids": ["B-4", "B-91"], "topic": "超时三值口径",
     "reason": "B-4『超时≠缺席·三值』与 B-91『stall/超时三值』表述同源，后者为时间墙版重述",
     "evidence": "手册改前 L516 / L1692"},
    {"ids": ["B-89", "B-91", "B-106"], "topic": "判据值域与 rc 对齐",
     "reason": "三条均约束 PASS/FAIL/BLOCKED/UNDECIDABLE 与 rc 的分离；B-106 为适配器侧补口",
     "evidence": "手册改前 L1614 / L1692 / L1941"},
    {"ids": ["B-87", "B-90", "B-92"], "topic": "代码级止损与时间墙契约",
     "reason": "B-87（watchdog+清理）、B-90（三段式骨架）、B-92（委派 time_wall）同属一机制的三面",
     "evidence": "手册改前 L1598 / L1649 / L1704"},
    {"ids": ["B-85", "B-88", "B-101", "B-103", "B-104", "B-108"], "topic": "前置门族",
     "reason": "六条均为『前置门』要件（第一步非注入 / 旧实例体检 / 目标身份 / model 非空 / bootstrap / 同 run）",
     "evidence": "手册改前 L1582 / L1606 / L1894 / L1913 / L1921 / L1962"},
    {"ids": ["B-95", "B-108"], "topic": "唯一入口",
     "reason": "B-95 立唯一入口纪律，B-108 补『前置门不得旁路唯一入口』，可并入同条",
     "evidence": "手册改前 L1763 / L1962"},
    {"ids": ["B-1", "B-2", "B-3"], "topic": "执行器节拍三件套",
     "reason": "deadline / 心跳 / 卡死检测同节三条，具合并为『执行器节拍』单条的可能",
     "evidence": "手册改前 L492 / L500 / L508"},
    {"ids": ["F21-B-24", "F21-B-27"], "topic": "遮挡与可见性判据",
     "reason": "两条均以 elementFromPoint 判可见性（操作前查遮挡 vs 按钮在场≠可见）",
     "evidence": "手册改前 L1075 / L1141"},
    {"ids": ["F21-B-66", "F21-B-70"], "topic": "offset 与运行期端口权威",
     "reason": "offset 领用与核口漂移均以 runtime_ports 为运行期权威，口径交叠",
     "evidence": "手册改前 L1432 / L1456"},
    {"ids": ["F21-B-68", "F21-B-75"], "topic": "桥容量与饱和分型",
     "reason": "桥容量单点定义与 backlog 饱和客户端分型同属桥容量面",
     "evidence": "手册改前 L1444 / L1486"},
    {"ids": ["test_reports/mdlt_gov_skill_20261110/bind_model.py",
             "test_reports/mdlt_gov_skill_20261110/bind_model2.py"], "topic": "已知案例·同目标脚本对 1",
     "reason": "同目标重复：两脚本均做模型绑定，v2 为改写；拓扑 §12.1 #12 已登记『2 对同目标重复』",
     "evidence": "topology.md §12.1 #12；目录枚举"},
    {"ids": ["test_reports/mdlt_gov_skill_20261110/click_deepseek.py",
             "test_reports/mdlt_gov_skill_20261110/click_deepseek2.py"], "topic": "已知案例·同目标脚本对 2",
     "reason": "同目标重复：两脚本均做 provider/模型点选，v2 为改写；同上登记",
     "evidence": "topology.md §12.1 #12；目录枚举"},
]


def parse_entries(text, deadline):
    lines = text.split("\n")
    rows = []
    section = ""
    for i, line in enumerate(lines, 1):
        if i % 200 == 0:
            deadline.check("parse")
        if re.match(r"^## ", line):
            section = line[3:].strip()
        m = re.match(r"^#{3,4}\s+([A-Za-z0-9]+(?:-[A-Za-z0-9]+)*)\s*·\s*(.*)$", line)
        if m:
            rows.append({"line": i, "id": m.group(1),
                         "title": m.group(2).strip(), "section": section})
    return rows


def b_num(sid):
    m = re.search(r"B-(\d+)$", sid)
    return int(m.group(1)) if m else None


def compress(nums):
    nums = sorted(set(nums))
    out, i = [], 0
    while i < len(nums):
        j = i
        while j + 1 < len(nums) and nums[j + 1] == nums[j] + 1:
            j += 1
        out.append("B-%d" % nums[i] if i == j else "B-%d..B-%d" % (nums[i], nums[j]))
        i = j + 1
    return ", ".join(out)


class Deadline(object):
    def __init__(self, seconds):
        self.seconds = seconds
        self.t0 = time.monotonic()

    def check(self, where):
        if time.monotonic() - self.t0 > self.seconds:
            raise TimeoutError("deadline exceeded at %s" % where)


def peak_rss_mb():
    try:
        import psutil
        return psutil.Process().memory_info().rss / 1048576.0
    except Exception:
        pass
    try:
        import ctypes
        import ctypes.wintypes as wt

        class PMC(ctypes.Structure):
            _fields_ = [("cb", wt.DWORD), ("PageFaultCount", wt.DWORD),
                        ("PeakWorkingSetSize", ctypes.c_size_t),
                        ("WorkingSetSize", ctypes.c_size_t),
                        ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
                        ("QuotaPagedPoolUsage", ctypes.c_size_t),
                        ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                        ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                        ("PagefileUsage", ctypes.c_size_t),
                        ("PeakPagefileUsage", ctypes.c_size_t)]

        pmc = PMC()
        pmc.cb = ctypes.sizeof(PMC)
        ctypes.windll.psapi.GetProcessMemoryInfo(
            ctypes.windll.kernel32.GetCurrentProcess(),
            ctypes.byref(pmc), pmc.cb)
        return pmc.PeakWorkingSetSize / 1048576.0
    except Exception:
        return -1.0


def main():
    deadline = Deadline(DEADLINE_S)
    wt = threading.Timer(DEADLINE_S, _watchdog)
    wt.daemon = True
    wt.start()

    raw = io.open(MANUAL, "rb").read()
    text = raw.decode("utf-8").replace("\r\n", "\n")
    total_lines = text.count("\n") + (0 if text.endswith("\n") else 1)
    entries = parse_entries(text, deadline)
    deadline.check("parsed")

    by_n = {}
    for e in entries:
        n = b_num(e["id"])
        if n is not None:
            by_n.setdefault(n, []).append(e)
    b_ids = sorted(by_n)
    count_ok = b_ids == list(range(1, 111))

    topic_rows = []
    entries_out = []
    base_lines, base_sections = {}, {}
    base_meta = {}
    if os.path.exists(BASELINE):
        braw = io.open(BASELINE, "rb").read()
        btext = braw.decode("utf-8").replace("\r\n", "\n")
        for e in parse_entries(btext, deadline):
            n = b_num(e["id"])
            if n is not None:
                base_lines.setdefault(n, e["line"])
                base_sections.setdefault(n, e["section"])
        base_meta = {
            "path": BASELINE,
            "bytes": len(braw),
            "lines": btext.count("\n") + (0 if btext.endswith("\n") else 1),
            "b_id_count": len(base_lines),
            "sha256_16": hashlib.sha256(braw).hexdigest()[:16],
        }
    for n in b_ids:
        deadline.check("map %d" % n)
        src = sorted(by_n[n], key=lambda x: x["line"])
        topics = [t for t in TOPIC_ORDER if n in TOPIC_GROUPS[t]]
        if not topics:
            topics = ["non-mdlt"]
        primary = next((s for s in src if s["id"] == "B-%d" % n), src[0])
        entries_out.append({
            "b_id": "B-%d" % n,
            "title": primary["title"],
            "heading_line": primary["line"],
            "source_ids": [s["id"] for s in src],
            "titles": [s["title"] for s in src],
            "topics": topics,
            "runbook_sections": [s for s in SECTION_ORDER if s in SECTION_BY_N.get(n, [])],
            "recipes": RECIPE_BY_N.get(n, []),
            "is_duplicate_type": any(("B-%d" % n) in g["ids"] for g in DUP_GROUPS),
            "multi_source": len(src) > 1,
            "deprecated_of": DEPRECATED[n]["superseded_by"] if n in DEPRECATED else None,
        })

    for t in TOPIC_ORDER:
        nums = [n for n in b_ids if n in TOPIC_GROUPS[t]]
        secs = [s for s in SECTION_ORDER
                if any(s in SECTION_BY_N.get(n, []) for n in nums)]
        recs = sorted({r for n in nums for r in RECIPE_BY_N.get(n, [])})
        topic_rows.append({"topic": t, "b_ids": nums, "sections": secs, "recipes": recs})

    mapped = len([e for e in entries_out if e["topics"] and e["topics"] != ["non-mdlt"]])
    unmapped = [e["b_id"] for e in entries_out if e["topics"] == ["non-mdlt"]]

    mtime = os.path.getmtime(MANUAL)
    generated_at = datetime.fromtimestamp(mtime, timezone.utc).isoformat(timespec="seconds")
    out = {
        "generated_at": generated_at,
        "source": {
            "path": MANUAL,
            "lines": total_lines,
            "bytes": len(raw),
            "chars_lf": len(text),
            "b_id_count": len(b_ids),
            "sha256_16": hashlib.sha256(raw).hexdigest()[:16],
        },
        "counting_rule": "条目标题行（###/#### ... · ...）中 ID 尾部 B-<n> 的编号并集；n ∈ [1,110] 计为 110 个 B-ID（同号可被多条条目复用，见 source_ids）",
        "entries": entries_out,
        "counts": {
            "b_ids": len(b_ids),
            "mapped": mapped,
            "unmapped": unmapped,
            "entries_with_multi_source": len([e for e in entries_out if e["multi_source"]]),
            "duplicate_candidates": len(DUP_GROUPS),
            "deprecated_rows": len(DEPRECATED),
            "deprecated_b_ids": ["B-%d" % n for n in sorted(DEPRECATED)],
            "topics": len(TOPIC_ORDER),
        },
        "baseline": base_meta,
        "topics": topic_rows,
    }

    # 覆盖率自检：1..110 每个编号至少一个主题
    missing = [n for n in range(1, 111) if not [t for t in TOPIC_ORDER if n in TOPIC_GROUPS[t]]]
    out["counts"]["unmapped"] = ["B-%d" % n for n in missing]

    io.open(os.path.join(HERE, "index_map.json"), "w", encoding="utf-8", newline="\n").write(
        json.dumps(out, ensure_ascii=False, indent=2) + "\n")
    deadline.check("json written")

    # 重复候选 + 逐组裁决（归档只登记，不改正文）
    md = ["# 重复型条目候选清单（WP-3.1 · 逐组裁决）", "",
          "> 生成：`build_index_map.py`（可重跑）。裁决分两类：**deprecated（B-ID）** 进手册「〇-1 登记表」；"
          "**待观察** 只登记不处置；脚本级重复不进 B-ID 表。",
          "> 判据：同主题 + 同判据面 + 可合并而不丢信息（含标题自述『续…』的连续条目）。",
          "> 行号为**手册改前快照**（索引插入前，冻结不漂移）；组号与 `DUP_GROUPS` 顺序一致。", "",
          "| # | 类型 | 条目 | 主条 | 裁决 | 理由 | 证据 |", "|---|---|---|---|---|---|---|"]
    for i, g in enumerate(DUP_GROUPS):
        d = DECISIONS[i]
        main = d["main"]
        if main.startswith("test_reports/"):
            main = main.split("/")[-1]
        md.append("| %d | %s | %s | `%s` | %s | 疑似：%s；裁决：%s | %s |" % (
            i + 1, "已知案例" if "已知案例" in g["topic"] else "语义重复候选",
            "<br>".join("`%s`" % x for x in g["ids"]),
            main, d["verdict"], g["reason"], d["note"], g["evidence"]))
    dep_groups = [i + 1 for i, d in enumerate(DECISIONS) if "deprecated" in d["verdict"]]
    wait_groups = [i + 1 for i, d in enumerate(DECISIONS) if d["verdict"] == "待观察"]
    md += ["", "## 汇总", "",
           "- 候选组数：**%d**（已知案例 %d 组 / 语义候选 %d 组）" % (
               len(DUP_GROUPS), len([g for g in DUP_GROUPS if "已知案例" in g["topic"]]),
               len([g for g in DUP_GROUPS if "已知案例" not in g["topic"]])),
           "- 裁决：**deprecated（B-ID）%d 条**（%s）；**脚本级 deprecated 2 对**；**待观察 %d 组**（%s）" % (
               len(DEPRECATED), " / ".join("B-%d→%s" % (n, DEPRECATED[n]["superseded_by"])
                                          for n in sorted(DEPRECATED)),
               len(wait_groups), ", ".join("组 %d" % x for x in wait_groups)),
           "- 处置范围：**仅登记**（不删除 / 不合并 / 不移动 / 不改标题行）；重复型条目月净增 0 见 `net_add_report.json`。", ""]
    io.open(os.path.join(HERE, "duplicate_candidates.md"), "w", encoding="utf-8", newline="\n").write(
        "\n".join(md))

    # 索引节片段（供人工追加进手册头部）
    sec = []
    sec.append("## 〇、索引（MDLT 体系升级 2026-11-20）")
    sec.append("")
    sec.append("> **性质**：本册为实现工艺锚点（`rules-8 §四②`）——**描述性、非规范性**，**不得作合规判据**。")
    sec.append("> **三层分工**：MDLT 的**规范性条文** = `.opencode/rules/rules-MDLT.md`（义务层）；**操作细则** = "
               "`.opencode/skills/mdlt-machinery/references/runbook.md` + `recipes.yaml`（作业卡）；**本册 = 历史经验与手法明细**。")
    sec.append("> **互斥声明**：同一事项若在 rules / runbook / 本册三处出现，**以 rules 为规范、runbook 为操作、本册为历史经验**；"
               "本册与 rules 冲突处，**以 rules 为准**。")
    sec.append("> **计数口径**：B-ID 唯一数 = 条目标题 ID 尾部 `B-<n>` 的编号并集（n∈[1,110] ⇒ **110**）；同号可由多条条目复用（见 `source_ids`）。"
               "机读映射 = `test_reports/f41/manual/index_map.json`；复算 = `python test_reports/f41/manual/build_index_map.py`。")
    sec.append("")
    sec.append("| 主题 | 相关 B-ID | 对应 runbook 节 | 对应 recipe | 备注 |")
    sec.append("|---|---|---|---|---|")
    for r in topic_rows:
        sec.append("| %s | %s | %s | %s | %d 个编号 |" % (
            r["topic"], compress(r["b_ids"]),
            " / ".join(r["sections"]) if r["sections"] else "—",
            " / ".join("`%s`" % x for x in r["recipes"]) if r["recipes"] else "—",
            len(r["b_ids"])))
    sec.append("")
    sec.append("> **覆盖自检**：本表覆盖 B-1..B-110 全部编号（110/110，`unmapped` 为空）；一行可含多编号，"
               "同一编号可跨多主题。原条目正文一律保留，索引不替代原文。")
    sec.append("")

    dsec = ["### 〇-1、deprecated 登记表（2026-11-20）", "",
            "> **登记层归档**：被标条目的**正文与标题行零改动**（`rules-8 §5.6②` 改写留旧表述引文）；"
            "本表只登记取代关系，遇冲突以「取代者」为准。",
            "> **收入判据**：仅收「实现内明细被同域更完整条目完全覆盖」者（依据 = `§B-增补16` 来源声明明示"
            "「把既有 B-1~B-4 与 B-85~B-89 升级为统一的时间墙 v2 施工模板」）；语义交叠但各含独立要件的进「待观察」。",
            "> **定位口径**：`节名 · 改前 L行号`（2026-11-20 索引插入前基线快照，冻结不漂移）。", "",
            "| B-ID | 取代者 | 理由 | 标注日期 | 原文定位 |", "|---|---|---|---|---|"]
    for n in sorted(DEPRECATED):
        d = DEPRECATED[n]
        sname = base_sections.get(n, "")
        mm = re.match(r"(§B-增补\d+|§[一二三四]|册内归档区)", sname)
        loc = "%s · 改前 L%d" % (mm.group(1) if mm else sname[:24], base_lines.get(n, -1))
        dsec.append("| B-%d | %s | %s | 2026-11-20 | %s |" % (n, d["superseded_by"], d["reason"], loc))
    dsec += ["",
             "> **待观察**：8 组 + B-2（组内部分）——语义交叠但各自含独立要件，**不标 deprecated**；"
             "逐组裁决见 `test_reports/f41/manual/duplicate_candidates.md`。",
             "> **残余**：被标条目正文仍在原位、仍可被 runbook / 他条引用（原理层表述保留）；"
             "runbook 中 B-1 / B-3 的引用重定向不在本波次写面（`.opencode/**` 禁写）。", ""]
    sec += dsec
    io.open(os.path.join(HERE, "deprecated_section.md"), "w", encoding="utf-8", newline="\n").write(
        "\n".join(dsec))
    io.open(os.path.join(HERE, "index_section.md"), "w", encoding="utf-8", newline="\n").write(
        "\n".join(sec))

    # 索引节落地校验（若已插入手册）
    m = re.search(r"^## 〇、索引.*?(?=^## (?!〇、索引)|\Z)", text, re.S | re.M)
    covered = set()
    if m:
        for x in re.finditer(r"B-(\d+)(?:\.\.(?:B-)?(\d+))?", m.group(0)):
            lo = int(x.group(1))
            hi = int(x.group(2)) if x.group(2) else lo
            covered.update(range(lo, hi + 1))
    else:
        covered = None

    print("OK b_ids=%d range_ok=%s mapped=%d unmapped=%s topics=%d dup_groups=%d deprecated=%d" % (
        len(b_ids), count_ok, mapped, out["counts"]["unmapped"], len(TOPIC_ORDER),
        len(DUP_GROUPS), len(DEPRECATED)))
    print("deprecated_section_in_manual=%d baseline_b_ids=%s" % (
        text.count("### 〇-1、deprecated 登记表"), base_meta.get("b_id_count")))
    if covered is None:
        print("index_section_in_manual=absent")
    else:
        print("index_section_in_manual=present covered=%d missing=%s" % (
            len(covered), [n for n in range(1, 111) if n not in covered]))
    wt.cancel()
    deadline.check("done")
    print("peak_rss_mb=%.1f elapsed_s=%.2f" % (peak_rss_mb(), time.monotonic() - START))


if __name__ == "__main__":
    main()
