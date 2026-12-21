# -*- coding: utf-8 -*-
"""B-07b 静态切片：把 108 条未执行行按「可立即静态执行 / 需 live / 需人类(restricted) / 缺失前置」三值台账化。
只读审计：不运行任何 live 探针、不起 dev/共享面、不改产品代码。"""
import json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = r"D:\eureka_agent"
rows = json.load(open(os.path.join(HERE, "rows_raw.json"), encoding="utf-8"))
_mp = os.path.join(ROOT, r".trae\specs\f24-dual-channel-suite\ledger\semantic_map.md")
_src = {}
for _l in open(_mp, encoding="utf-8"):
    if not _l.startswith("|"):
        continue
    _c = [c.strip() for c in _l.strip().strip("|").split("|")]
    if len(_c) >= 10 and _c[0] not in ("id",) and not set(_c[0]) <= set("-: "):
        _src[_c[0]] = {"source": _c[3], "semantic": _c[1]}
for _r in rows:
    _r["source"] = _src.get(_r["id"], {}).get("source", "")
    _r["semantic"] = _src.get(_r["id"], {}).get("semantic", "")

audit = json.load(open(os.path.join(ROOT, r"test_reports\f24\channelB\m06\audit_result.json"), encoding="utf-8"))
ids = audit["mapping"]["execution_uncovered_ids"]
assert len(ids) == 108

# ---- 分档 ----
S_SRC = {"OB-31", "OB-32", "OB-33"}
S_READ = {"OB-3", "OB-6", "OB-7", "OB-11", "OB-20", "OB-25", "OB-26", "OB-28",
          "D-B6-B", "D-T9C-2", "T17-2", "T17-3", "T17-4", "case47", "case35"}
S_RECALC = {"case20", "case22", "case23"}
S_TEST = {"CS-05", "CS-07", "CS-08", "CS-09", "CS-11", "CS-12x", "CS-14", "CS-15",
          "CS-16", "CS-17", "CS-18"}
S_TEST.discard("CS-12x")
R_HUMAN = {"OB-12", "D-T9B-1", "D-T9H-1", "case50", "case51"}

STATIC = S_SRC | S_READ | S_RECALC | S_TEST
LIVE = [i for i in ids if i not in STATIC and i not in R_HUMAN]
MISSING = [i for i in ids if i in STATIC | R_HUMAN and i not in ids]  # placeholder

# ---- 每行证据路径（首选复算/证据资产）----
NOTE = {
 "CS-05": "A 侧 modules/模块6_人机信号网关/test_u6.py（单测）；B 侧 f13_b4_case18_ask.py 需 live",
 "CS-06": "仅 tests/integration/test_fault_injection.py（真实核+桥）→ 无纯静态腿",
 "CS-07": "A 侧 modules/模块0_核适配层/test_u0_governance_submission.py（单测）",
 "CS-08": "A 侧 modules/模块3_控制面闸门/test_madoka_orchestrator.py（单测）",
 "CS-09": "A 侧 modules/模块2_状态投影引擎/test_u2_b2.py（单测）",
 "CS-10": "仅 tests/integration/test_gn004_chain.py（真实核+桥）→ 无纯静态腿",
 "CS-11": "A 侧 modules/模块3_控制面闸门/test_geass_agent_config.py（单测）",
 "CS-13": "f13_b5_case29 / f13_b7_case64 需 live（嵌套 task）",
 "CS-14": "A 侧 concurrency.6a4.test.ts（vitest 单模块；spawnHostProbe 起 node 子进程，非 dev 实例；须无窗+超时）",
 "CS-15": "A 侧 modules/模块0_核适配层/test_u0_timing.py（fake 流）",
 "CS-16": "A 侧 test_u0_governance_submission.py（recall）",
 "CS-17": "A 侧 test_blackbox_contract.py（纯 schema 契约；fixture 中 8770 仅为数据串，不发起网络）",
 "CS-18": "A 侧 tests/contract/ide_panel/test_host_protocol_contract.py（契约）",
 "CS-19-a": "f13_b3_case6_hist_recall_v3 / f13_b5_case31 需 live",
 "CS-19-b": "bb6_live3_20260922.py（CDP）需 live",
 "D-3": "f13_b3_case6_hist_recall_v3（CDP）需 live",
 "D-3a'": "f13_b3_d3a_reverify（CDP+kernel）需 live",
 "D-B4-A": "t75_d4_live_probe（live 上交）",
 "D-B4-B": "f13_d4b_live（CDP）",
 "D-B5-1": "f13_b5_case27（live 委派渲染）",
 "D-B5-2": "f13_t75_d6_live（live reload）",
 "D-B6-A": "f13_b6_fix_live（live 渲染）",
 "D-B6-D": "f13_b6_case42（live DOM）；publishEc7Context 零调用可静态 grep 佐证",
 "D-B6-E": "f13_b6ef_restart_convergence（live 重启）",
 "D-B6-F": "f13_b6c_case45（CDP 对抗）",
 "D-B6-G": "f13_b6ef_govexec_overlap（live 冷重启）",
 "D-B7-A": "f13_b7a_live（live 桥自愈）",
 "D-T9-1": "start_dev_fix_selftest（spawn start_dev → 装置窗口）",
 "OB-8": "f13_b4b_inject_probe3（CDP 注入）",
 "OB-9": "f13_b8_d1_face3_ob9_r2（CDP+DB）",
 "OB-16": "f13_b7_case56（live 治理委派）",
 "OB-17": "f13_b7_case59_diag2（live 日志停写）",
 "D-T9D-2": "f13_t9j4_e21_green（CDP+start_dev）",
 "case5": "f13_b3_case5_gn004_live",
 "case6": "f13_b3_case6_hist_recall_v3",
 "case8": "f13_b3_case8_export",
 "case9": "f13_b3_case9_golden_v3",
 "case10": "f13_b3_case10_longsession_v3",
 "case11": "f13_b3_case11_edit_v3",
 "case12": "f13_b3_case12_applypatch_v3",
 "case13": "f13_b3_case13_webfetch_v3",
 "case18": "f13_b4_case18_recalc 内含 CDP（eventTail 补采）→ 非纯离线",
 "case19": "f13_b4_case19_approve3",
 "case21": "f13_b4_case21_reject",
 "case24": "f13_b4_case24_geass",
 "case26": "f13_b5_case26",
 "case27": "f13_b5_case27",
 "case28": "f13_b5_case28",
 "case29": "f13_b5_case29",
 "case30": "f13_b5_case30",
 "case32": "f13_b5_case32",
 "case33": "f13_b5_case33",
 "case34": "f13_b5_case34",
 "case36": "f13_b5_case36",
 "case37": "f13_b5_case37",
 "case38": "f13_b6_case38",
 "case39": "f13_b6_case39_verdict 内含 cdp_eval_sync → 非纯离线",
 "case40": "f13_b6_case40",
 "case41": "f13_b6_case41",
 "case42": "f13_b6_case42",
 "case43": "f13_b6_case43",
 "case44": "f13_b6_case44",
 "case45": "f13_b6c_case45",
 "case46": "f13_b6c_case46（start_dev+CDP）",
 "case48": "f13_b6c_case48",
 "case49": "f13_b6c_case49",
 "case52": "f13_b6a_case52",
 "case53": "f13_b6a_case53",
 "case54": "f13_b6a_case54",
 "case55": "f13_b6a_case55",
 "case56": "f13_b7_case56",
 "case57": "f13_b7_case57",
 "case58": "f13_b7_case58",
 "case59": "f13_b7_case59",
 "case60": "f13_b7_case60",
 "case61": "f13_b7_case61",
 "case62": "f13_b7_case62",
 "case63": "f13_b7_case63",
 "case64": "f13_b7_case64（selftest 离线；r1/r2 案卷在盘）",
 "case65": "f13_b7_case65（redfirst 离线；r1/r2 在盘）",
 "case66": "f13_b7_case66（selftest 离线；r1~r4 在盘）",
 "case67": "f13_b7_case67（selftest 离线；r1/r2 在盘）；= uncovered_new_path",
}

STOP = {
 "S-src": "文件/行号漂移或断言串改写 → 判据失效，停手重核；只读，不改产品码",
 "S-read": "证据文件缺失/结构变更 → 停手记「缺失前置」；只读复核，不新跑 live",
 "S-recalc": "**recalc 的 save() 落 `.trae/documents/f13-infra-sweep/evidence/**`（超 f24 写面 L-I9）→ 须先改落点至 `test_reports/f24/b07b_static_*/` 或取得授权，否则停手**；案卷 json 缺失/字段变更亦停手",
 "S-test": "命令若拉起真实核/桥或 dev 实例 → 停手转 live；正式执行须经 §4.13 F40 适配器 + 代码级时间墙；不改产品码",
 "L": "本次切片不执行；须 offset 领用 + §4.13 v2 前置门 + 单案 ≤120s；未过门 → BLOCKED",
 "R": "禁杀共享核/桥（§4.15）；须人类批准 + SI 私有栈（自管核/桥）方可执行；未批不得执行",
}

SCOPE = {
 "S-src": "完整（源码判据可静态判定）",
 "S-read": "部分（既有证据产物复核；不新增行为观测）",
 "S-recalc": "部分（复算既有案卷；不重跑 live）",
 "S-test": "部分（A 侧腿；B 侧 DOM/账实需 live）",
 "L": "—（须 live 全链）",
 "R": "—（须人类裁决 + SI）",
}

CLASS = {}
for i in ids:
    if i in S_SRC:
        CLASS[i] = ("可立即静态执行", "S-src", "静态源码断言（file:line）")
    elif i in S_READ:
        CLASS[i] = ("可立即静态执行", "S-read", "既有证据产物数值/结构复核")
    elif i in S_RECALC:
        CLASS[i] = ("可立即静态执行", "S-recalc", "离线 recalc（读案卷 json）")
    elif i in S_TEST:
        CLASS[i] = ("可立即静态执行", "S-test", "确定性单测/契约命令（无 dev）")
    elif i in R_HUMAN:
        CLASS[i] = ("需人类（restricted）", "R", "涉共享核/桥杀灭或共享面破坏")
    else:
        CLASS[i] = ("需 live", "L", "dev 实例 + CDP + LLM 提示词注入 / 真实核桥进程")

assert set(CLASS) == set(ids), set(ids) - set(CLASS)

# 证据路径存在性
def cand_paths(s):
    out = []
    for m in re.finditer(r"`([^`]+)`", s):
        tok = m.group(1).strip()
        if "/" in tok or "\\" in tok:
            out.append(tok)
    for m in re.finditer(r"(f13 evidence/[^\s；;）)（(#、]+)", s):
        tok = m.group(1).strip()
        if tok not in out:
            out.append(tok)
    for m in re.finditer(r"((?:modules|tests|test_reports|cherry-studio-v1\.9|public|\.trae)/[^\s；;）)（(、，]+)", s):
        tok = m.group(1).strip().rstrip(".、，")
        if tok not in out:
            out.append(tok)
    return out

def resolve(tok):
    t = tok.replace("/", "\\").strip()
    for sep in ("（", "(", "#"):
        if sep in t:
            t = t.split(sep)[0]
    tries = [t]
    low = t.lower()
    if low.startswith("f13 evidence\\"):
        tries.append(os.path.join(".trae", "documents", "f13-infra-sweep", "evidence", t[len("f13 evidence\\"):]))
    if low.startswith("f13 ledger\\"):
        tries.append(os.path.join(".trae", "documents", "f13-infra-sweep", "ledger", t[len("f13 ledger\\"):]))
    for c in tries:
        p = c if os.path.isabs(c) else os.path.join(ROOT, c)
        if os.path.exists(p):
            return c, True
    return tries[-1], False

def best_evidence(s):
    cands = cand_paths(s)
    for c in cands:
        got, ok = resolve(c)
        if ok:
            return got, True
    if cands:
        return cands[0], False
    return "", None

recs = []
for x in rows:
    i = x["id"]
    tier, sub, why = CLASS[i]
    ev, ok = best_evidence(x.get("source", ""))
    recs.append({
        "id": i, "type": x["type"], "channel": x["channel"],
        "tier": tier, "subtype": sub, "why": why, "static_scope": SCOPE[sub],
        "criterion": x["criterion"], "cmd": x["cmd"],
        "evidence": ev, "evidence_exists": ok, "note": NOTE.get(i, ""),
        "stop": STOP[sub],
    })

from collections import Counter
cnt = Counter(r["tier"] for r in recs)
sub_cnt = Counter((r["tier"], r["subtype"]) for r in recs)

out = {"wall_date": "2026-11-12", "scope": "f24 B-07b 静态切片（108 = 102 unexecuted + 5 undecidable_restricted + 1 uncovered_new_path）",
       "counts": dict(cnt), "subcounts": {f"{a}/{b}": v for (a, b), v in sub_cnt.items()},
       "evidence_missing": [r["id"] for r in recs if r["evidence_exists"] is False],
       "rows": recs}
json.dump(out, open(os.path.join(HERE, "three_value_ledger.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

print("counts:", dict(cnt))
print("sub:", out["subcounts"])
print("evidence missing:", out["evidence_missing"])

# markdown
lines = ["# f24 B-07b 静态切片 · 108 条三值台账", "",
         "> 只读审计；不跑 live、不起 dev/共享面、不改产品代码。**本表不构成执行覆盖，不宣称闭合。**",
         "> 分档：`可立即静态执行` = 无须 dev/CDP/LLM，可用静态源码断言、既有证据复核、离线 recalc 或确定性单测/契约命令完成；`需 live` = 须真实 dev+CDP+提示词注入或真实核桥进程；`需人类（restricted）` = 涉共享核/桥杀灭；`缺失前置` = 复算资产缺失（本次 = 0）。",
         "",
         "## 计数", "",
         "| 分档 | 条数 |", "|---|---:|"]
for k in ["可立即静态执行", "需 live", "需人类（restricted）", "缺失前置"]:
    lines.append(f"| {k} | {cnt.get(k,0)} |")
lines.append(f"| **合计** | **{len(recs)}** |")
lines += ["", "| 子型 | 条数 |", "|---|---:|"]
for k, v in sorted(out["subcounts"].items()):
    lines.append(f"| {k} | {v} |")
lines += ["", "## 逐条台账", "",
          "| # | id | 类型 | 通道 | 分档 | 子型 | 静态覆盖度 | 判据（截断） | 复算/证据 | 在盘 | 停手条件 | 备注 |",
          "|---:|---|---|---|---|---|---|---|---|---|---|---|"]
for n, r in enumerate(recs, 1):
    lines.append("| %d | `%s` | %s | %s | %s | %s | %s | %s | `%s` | %s | %s | %s |" % (
        n, r["id"], r["type"], r["channel"], r["tier"], r["subtype"], r["static_scope"],
        r["criterion"].replace("|", "/")[:90], r["evidence"],
        "是" if r["evidence_exists"] else ("否" if r["evidence_exists"] is False else "—"),
        r["stop"], r["note"].replace("|", "/")))
open(os.path.join(HERE, "three_value_ledger.md"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
print("wrote ledger md, rows:", len(recs))
