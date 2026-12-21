#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
f25 A 批 · T1 仪器确定性检查脚本（九判据的「可机判子集」）

用途
----
1) judge  : 对真实 f25 四锚跑九判据中可机判子集（SP-01..SP-08），SP-09 显式登记为
            「当前不可判定」（不可机判，不得假装覆盖）。
2) recount: 拓扑复算（PR-03 机判子集）——从点级矩阵独立重算冲突图分组数，
            与拓扑表声明的分组数对照。
3) red    : 红先证 RED 跑——对失真样例（矩阵算出 4 组、拓扑声明 2 组）做
            「反事实断言」（断言它通过），期望 AssertionError。
4) green  : 红先证 GREEN 跑——对干净样例（声明 4 组）做正向断言；
            并顺带断言真实四锚的机判子集不为红。

纪律
----
- 单次运行 ≤5 分钟；无循环等待；无子进程；无窗口。
- 观测动作发生性自检：记录文件读取数、表格行命中数；为 0 则不得报绿。
- SP-09（成本合理性）不可机判，一律记 UNDECIDABLE，**不假装覆盖**。
"""

import argparse
import io
import json
import os
import re
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
F25 = os.path.abspath(os.path.join(BASE, "..", "..", "..", ".trae", "specs",
                                   "f25-eureka-planning-system"))


# ---------------------------------------------------------------- 工具

def read_text(path):
    with io.open(path, "r", encoding="utf-8") as f:
        return f.read()


def section(text, heading_keyword):
    """取以 `## ...heading_keyword...` 起、到下一个同级标题为止的正文。"""
    lines = text.splitlines()
    start = None
    level = None
    for i, ln in enumerate(lines):
        m = re.match(r"^(#{1,6})\s*(.*)$", ln)
        if m and heading_keyword in m.group(2):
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
    """解析 markdown 表格数据行（跳过表头与分隔行）。返回 list[list[str]]。"""
    rows = []
    for ln in block.splitlines():
        s = ln.strip()
        if not s.startswith("|"):
            continue
        cells = [c.strip() for c in s.strip("|").split("|")]
        if all(re.fullmatch(r":?-{2,}:?", c) for c in cells if c):
            continue
        if cells and cells[0] in ("点", "判据", "工作包", "#", "阶段标签", "探针号",
                                  "字段", "点 / 工作包", "判据 / 工作包", "检查点"):
            continue
        rows.append(cells)
    return rows


def norm_id(s):
    return s.replace("*", "").replace("`", "").strip()


# ---------------------------------------------------------------- recount

def parse_matrix(path):
    txt = read_text(path)
    points = []
    for cells in table_rows(txt):
        if len(cells) < 4:
            continue
        pid = norm_id(cells[0])
        if not pid:
            continue
        ws = cells[1].strip()
        dev = cells[2].strip()
        dep = cells[3].strip()
        points.append({"id": pid, "ws": ws, "dev": dev, "dep": dep})
    m = re.search(r"声明分组数\s*[:：]\s*(\d+)", txt)
    declared = int(m.group(1)) if m else None
    return points, declared


def _conflict(a, b):
    if a["ws"] and a["ws"] != "-" and a["ws"] == b["ws"]:
        return True
    if a["dev"] and a["dev"] != "-" and a["dev"] == b["dev"]:
        return True
    if a["dep"] and a["dep"] != "-" and b["id"] in a["dep"]:
        return True
    if b["dep"] and b["dep"] != "-" and a["id"] in b["dep"]:
        return True
    return False


def recount_groups(points):
    """冲突图着色（greedy, 按度数降序）：颜色数 = 独立集组数。"""
    n = len(points)
    adj = [[False] * n for _ in range(n)]
    for i in range(n):
        for j in range(i + 1, n):
            if _conflict(points[i], points[j]):
                adj[i][j] = adj[j][i] = True
    order = sorted(range(n), key=lambda i: -sum(adj[i]))
    color = [-1] * n
    used = 0
    for v in order:
        taken = {color[u] for u in range(n) if adj[v][u] and color[u] >= 0}
        c = 0
        while c in taken:
            c += 1
        color[v] = c
        used = max(used, c + 1)
    groups = {}
    for i in range(n):
        groups.setdefault(color[i], []).append(points[i]["id"])
    return used, {str(k): sorted(v) for k, v in sorted(groups.items())}, adj


def recount_check(path):
    points, declared = parse_matrix(path)
    computed, groups, adj = recount_groups(points)
    edges = sum(1 for i in range(len(points)) for j in range(i + 1, len(points)) if adj[i][j])
    return {
        "matrix": os.path.relpath(path, BASE),
        "points": len(points),
        "conflict_edges": edges,
        "computed_groups": computed,
        "declared_groups": declared,
        "groups": groups,
        "ok": (declared is not None and computed == declared),
    }


# ---------------------------------------------------------------- judge

def judge_plan(f25_dir):
    spec = read_text(os.path.join(f25_dir, "spec.md"))
    topo = read_text(os.path.join(f25_dir, "topology.md"))
    tasks = read_text(os.path.join(f25_dir, "tasks.md"))
    checklist = read_text(os.path.join(f25_dir, "checklist.md"))
    note = read_text(os.path.join(f25_dir, "note.md"))
    files_read = 5

    # --- 采集实体
    fc_spec = []
    for cells in table_rows(section(spec, "闭合判据")):
        if len(cells) >= 3:
            fc = norm_id(cells[0])
            if re.fullmatch(r"FC-?\d+", fc.replace(" ", "")) or fc.startswith("FC"):
                fc_spec.append(fc)

    fc_ck, fc_evid_bad, fc_cmd_bad, fcs_with_point = [], [], [], []
    for cells in table_rows(section(checklist, "闭合判据")):
        if len(cells) < 4:
            continue
        fc = norm_id(cells[0])
        if not fc.startswith("FC"):
            continue
        fc_ck.append(fc)
        if not cells[2].strip() or cells[2].strip() in ("-", "—"):
            fc_evid_bad.append(fc)
        if not cells[3].strip() or cells[3].strip() in ("-", "—"):
            fc_cmd_bad.append(fc)
        if cells[1].strip():
            fcs_with_point.append(fc)

    topo_points = []
    for cells in table_rows(section(topo, "点级矩阵")):
        pid = norm_id(cells[0])
        if pid and re.fullmatch(r"[A-Z]{1,3}\d{0,2}", pid):
            topo_points.append((pid, cells))

    task_points = []
    for m in re.finditer(r"^-\s*\[[ xX]\]\s*\*\*([A-Za-z]+\d+)", tasks, re.M):
        task_points.append(m.group(1))

    probe = {
        "files_read": files_read,
        "spec_fc": len(fc_spec),
        "checklist_fc_rows": len(fc_ck),
        "topology_matrix_rows": len(topo_points),
        "tasks_point_bullets": len(task_points),
    }
    instrument_ok = bool(files_read > 0 and len(fc_spec) > 0 and fc_ck and topo_points)

    # --- SP-01 覆盖性：判据↔节点双向（漏/余）
    miss = sorted(set(fc_spec) - set(fcs_with_point))
    extra = sorted(set(fcs_with_point) - set(fc_spec))
    sp01 = "PASS" if not miss and not extra and instrument_ok else "RED"

    # --- SP-02 粒度适配（六列填满、无待定）
    bad_cells = []
    for pid, cells in topo_points:
        if len(cells) < 7 or any(not c.strip() for c in cells[:7]) or "待定" in "".join(cells):
            bad_cells.append(pid)
    sp02 = "PASS" if topo_points and not bad_cells else "RED"

    # --- SP-03 同构性（三向映射）
    missing_in_tasks = sorted(set(p for p in [norm_id(c[0]) for _, c in topo_points])
                              - set(task_points))
    sp03 = "PASS" if not missing_in_tasks and set(fc_spec) == set(fc_ck) else "RED"

    # --- SP-04 可重入性（三段齐 + 三值）
    has3 = all(k in note for k in ("工程过程", "交接状态", "最终结果"))
    has3v = all(k in note for k in ("已闭合", "未闭合", "当前不可判定"))
    sp04 = "PASS" if has3 and has3v else "RED"

    # --- SP-05 证据映射（每条判据有独立证据 + 复算命令）
    sp05 = "PASS" if fc_ck and not fc_evid_bad and not fc_cmd_bad else "RED"

    # --- SP-06 渐进明细（假设清单 + 重开条件，且区分推断）
    sp06 = "PASS" if ("假设清单" in topo and "重开条件" in topo
                      and "推断" in topo) else "RED"

    # --- SP-07 可监督性（三值 + [V]）
    has_v = "[V]" in spec and "[V]" in checklist
    sp07 = "PASS" if has3v and has_v and has3 else "RED"

    # --- SP-08 协同接口（调度设计表每行非空；接口表在案）
    dispatch = section(topo, "调度设计")
    drows = table_rows(dispatch)
    dispatch_bad = [r for r in drows if len(r) < 2 or not r[1].strip()]
    sp08 = "PASS" if drows and not dispatch_bad and "接口表" in topo else "RED"

    # --- SP-09 成本合理性：不可机判
    sp09 = "UNDECIDABLE"

    results = {
        "SP-01": {"status": sp01, "detail": {"missing_point": miss, "extra_point": extra}},
        "SP-02": {"status": sp02, "detail": {"bad_cells": bad_cells}},
        "SP-03": {"status": sp03, "detail": {"points_missing_in_tasks": missing_in_tasks}},
        "SP-04": {"status": sp04, "detail": {"three_sections": has3, "tri_value": has3v}},
        "SP-05": {"status": sp05, "detail": {"no_evidence": fc_evid_bad, "no_command": fc_cmd_bad}},
        "SP-06": {"status": sp06, "detail": {"assumption": "假设清单" in topo,
                                             "reopen": "重开条件" in topo}},
        "SP-07": {"status": sp07, "detail": {"has_v": has_v, "tri_value": has3v}},
        "SP-08": {"status": sp08, "detail": {"dispatch_rows": len(drows)}},
        "SP-09": {"status": sp09, "detail": {"reason": "成本合理性需外部对照，不可机判；"
                                                       "显式登记当前不可判定，不假装覆盖"}},
    }
    return {"instrument_selfcheck": probe, "instrument_ok": instrument_ok,
            "results": results}


# ---------------------------------------------------------------- modes

def dump(obj, name):
    path = os.path.join(BASE, name)
    with io.open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)
        f.write("\n")
    return path


def mode_judge():
    j = judge_plan(F25)
    out = {"mode": "judge", "f25_dir": os.path.relpath(F25, BASE), **j}
    p = dump(out, "t1_judge_result.json")
    print(json.dumps({"written": os.path.basename(p),
                      "instrument_ok": j["instrument_ok"],
                      "statuses": {k: v["status"] for k, v in j["results"].items()}},
                     ensure_ascii=False))
    return 0


def mode_recount():
    clean = recount_check(os.path.join(BASE, "fixtures", "matrix_clean.md"))
    dirty = recount_check(os.path.join(BASE, "fixtures", "matrix_distorted.md"))
    out = {"mode": "recount", "clean": clean, "distorted": dirty}
    p = dump(out, "t1_recount_result.json")
    print(json.dumps({"written": os.path.basename(p),
                      "clean_ok": clean["ok"], "distorted_ok": dirty["ok"],
                      "computed": clean["computed_groups"],
                      "declared_clean": clean["declared_groups"],
                      "declared_dirty": dirty["declared_groups"]},
                     ensure_ascii=False))
    return 0


def mode_red():
    """RED：反事实断言（断言失真样例『通过』），期望 AssertionError。"""
    dirty = recount_check(os.path.join(BASE, "fixtures", "matrix_distorted.md"))
    record = {
        "mode": "red",
        "expectation": "AssertionError（反事实断言：断言失真样例通过）",
        "fixture": dirty["matrix"],
        "computed_groups": dirty["computed_groups"],
        "declared_groups": dirty["declared_groups"],
        "checker_ok": dirty["ok"],
        "instrument_selfcheck": {"points_parsed": dirty["points"],
                                 "conflict_edges": dirty["conflict_edges"]},
    }
    try:
        assert dirty["ok"] is True, (
            "RED：失真样例未被探出——矩阵独立重算得 %d 组，拓扑声明 %d 组"
            % (dirty["computed_groups"], dirty["declared_groups"]))
    except AssertionError as e:
        record["assertion_error"] = True
        record["error_message"] = str(e)
        record["result"] = "RED_CONFIRMED"
        dump(record, "t1_redgreen_red.json")
        print(json.dumps({"result": "RED_CONFIRMED", "message": str(e)},
                         ensure_ascii=False))
        return 0
    record["assertion_error"] = False
    record["result"] = "RED_NOT_PROVEN"
    dump(record, "t1_redgreen_red.json")
    print(json.dumps({"result": "RED_NOT_PROVEN"}, ensure_ascii=False))
    return 2


def mode_green():
    """GREEN：正向断言（干净样例通过 + 真实四锚机判子集不为红）。"""
    clean = recount_check(os.path.join(BASE, "fixtures", "matrix_clean.md"))
    j = judge_plan(F25)
    statuses = {k: v["status"] for k, v in j["results"].items()}
    record = {
        "mode": "green",
        "expectation": "clean fixture ok=True；SP-01..SP-08 全 PASS；SP-09 = UNDECIDABLE（声明）",
        "fixture": clean["matrix"],
        "computed_groups": clean["computed_groups"],
        "declared_groups": clean["declared_groups"],
        "checker_ok": clean["ok"],
        "plan_statuses": statuses,
        "instrument_selfcheck": j["instrument_selfcheck"],
    }
    assert clean["ok"] is True, "GREEN：干净样例应通过"
    assert j["instrument_ok"] is True, "GREEN：器械自检不成立（观测动作未发生）"
    for sp in ["SP-01", "SP-02", "SP-03", "SP-04", "SP-05", "SP-06", "SP-07", "SP-08"]:
        assert statuses[sp] == "PASS", "GREEN：%s 未 PASS（%s）" % (sp, statuses[sp])
    assert statuses["SP-09"] == "UNDECIDABLE", "GREEN：SP-09 不得冒充可机判"
    record["result"] = "GREEN_CONFIRMED"
    dump(record, "t1_redgreen_green.json")
    print(json.dumps({"result": "GREEN_CONFIRMED", "statuses": statuses,
                      "computed": clean["computed_groups"],
                      "declared": clean["declared_groups"]}, ensure_ascii=False))
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", required=True,
                    choices=["judge", "recount", "red", "green"])
    a = ap.parse_args()
    return {"judge": mode_judge, "recount": mode_recount,
            "red": mode_red, "green": mode_green}[a.mode]()


if __name__ == "__main__":
    sys.exit(main())
