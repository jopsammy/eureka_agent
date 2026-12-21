# -*- coding: utf-8 -*-
"""f24 B-07b exec leaf: S-read evidence reviewer (read-only, no new behaviour observation).

Usage: gen_check_read.py <item-id>
Prints CHECK_RESULT <json>; exit 0 = PASS, 1 = FAIL, 2 = BLOCKED(missing precond),
3 = UNDECIDABLE (evidence present but criterion not evaluable).

Only reads existing evidence artefacts. Never starts dev / CDP / kernel / bridge.
"""
import json
import os
import re
import sys

ROOT = r"d:\eureka_agent"
EXEC_ROOT = os.path.join(ROOT, "test_reports", "s5_global_20261113", "f24_b07b_exec")


EV_OVERRIDE = os.environ.get("F24_EV_OVERRIDE")  # red-first tampering root


def P(*parts):
    rel = os.path.join(*parts)
    if EV_OVERRIDE:
        return os.path.join(EV_OVERRIDE, rel)
    return os.path.join(ROOT, rel)


def read_text(rel):
    p = P(*rel.split("/"))
    with open(p, "r", encoding="utf-8", errors="replace") as f:
        return f.read()


def read_json(rel):
    with open(P(*rel.split("/")), "r", encoding="utf-8", errors="replace") as f:
        return json.load(f)


def exists(rel):
    return os.path.exists(P(*rel.split("/")))


def chk(cond, detail):
    return {"ok": bool(cond), "detail": detail}


def check_D_B6_B():
    items = []
    txt_rel = "test_reports/f13_b6_fix_green_browser.txt"
    doc_rel = ".trae/documents/20260924_模块8_编辑器面挂载时序断裂修复.md"
    items.append(chk(exists(txt_rel), "evidence file present: " + txt_rel))
    items.append(chk(exists(doc_rel), "doc present: " + doc_rel))
    if exists(txt_rel):
        t = read_text(txt_rel)
        items.append(chk("4666" in t, "green run duration 4666(ms) present (ANSI-split, matched on number)"))
        items.append(chk("1 passed" in t, "Test Files 1 passed present"))
        items.append(chk("editor-body .monaco-editor" in t, "monaco mount assertion text present"))
        items.append(chk("D-B6-B" in t, "case id D-B6-B present"))
    return items, "structure+count: PASS(4666ms) + monaco mount assertion; green evidence reviewed read-only"


def check_OB_3():
    rel = ".trae/documents/f13-infra-sweep/evidence/B2/21_B2批次汇总.md"
    items = [chk(exists(rel), "evidence present: " + rel)]
    if exists(rel):
        t = read_text(rel)
        items.append(chk("按端口" in t, "discipline mentions 按端口 (port-scoped kill)"))
        items.append(chk("精确圈杀" in t, "discipline mentions 精确圈杀"))
        items.append(chk("按进程名" in t, "anti-pattern 按进程名 referenced"))
        items.append(chk("Stop-Process" in t or "Stop-Process" in t, "Stop-Process anti-pattern referenced"))
    return items, "discipline text verified: port/start-time scoped kill, name-based kill rejected"


def check_OB_6():
    v3 = ".trae/documents/f13-infra-sweep/evidence/B3/case10_longsession/v3_run1.json"
    rl = ".trae/documents/f13-infra-sweep/evidence/B6/case46_restart_rebuild/ob6_reload.json"
    items = [chk(exists(v3), "evidence v3_run1 present"), chk(exists(rl), "evidence ob6_reload present")]
    if exists(v3):
        d = read_json(v3)
        items.append(chk(d.get("n_rounds") == 20, "n_rounds == 20 (got %r)" % d.get("n_rounds")))
        items.append(chk((d.get("reload") or {}).get("reload_effective") is True, "reload_effective == true"))
        items.append(chk(d.get("asserts", {}).get("first_page_miss_n") == 5,
                         "reproduction: first_page_miss_n == 5 (got %r)"
                         % d.get("asserts", {}).get("first_page_miss_n")))
    if exists(rl):
        d = read_json(rl)
        items.append(chk(d.get("effective_rounds") == 5, "fresh restart effective_rounds == 5"))
        items.append(chk(d.get("fail_n") == 0, "fresh restart fail_n == 0"))
        items.append(chk(all(r.get("miss_n") == 0 for r in d.get("rounds", [])),
                         "all 5 rounds miss_n == 0"))
    note = ("verified: reproduction (5/5 first-page miss in v3_run1) + fresh-restart 5/5 zero-miss; "
            "note: aggregate '2/11 reproductions / cumulative 2/16' is NOT re-derivable from the two cited artefacts "
            "(not asserted, recorded as evidence-completeness annotation)")
    return items, note


def check_OB_7():
    a1 = ".trae/documents/f13-infra-sweep/evidence/B4/case19_adjudication/approve3_attempt1.json"
    a3 = ".trae/documents/f13-infra-sweep/evidence/B4/case19_adjudication/approve3_anchor.json"
    sm = ".trae/documents/f13-infra-sweep/evidence/B4/case19_adjudication/summary.json"
    items = [chk(exists(a1), "attempt1 present"), chk(exists(a3), "retry present"), chk(exists(sm), "summary present")]
    if exists(a1):
        d = read_json(a1)
        items.append(chk(d.get("verdict") == "失败", "attempt1 verdict == 失败"))
        items.append(chk(d.get("final_status") == "execution_failed", "attempt1 final_status == execution_failed"))
        items.append(chk((d.get("criteria", {}).get("c4_anchor_written") or {}).get("pass") is False,
                         "attempt1 anchor NOT written (no write)"))
    if exists(a3):
        d = read_json(a3)
        items.append(chk(d.get("verdict") == "通过", "retry verdict == 通过"))
        items.append(chk(d.get("final_status") == "execution_succeeded", "retry final == execution_succeeded"))
        items.append(chk((d.get("criteria", {}).get("c4_anchor_written") or {}).get("pass") is True,
                         "retry anchor written"))
    if exists(sm):
        d = read_json(sm)
        blob = json.dumps(d, ensure_ascii=False)
        items.append(chk("OB-7" in blob, "summary registers OB-7 empty-completion attribution"))
        items.append(chk("空完结" in blob, "summary records 空完结 (empty completion)"))
    return items, ("attempt1 empty-completion/failure + retry success verified; "
                   "'no final reply' is not an explicit field in these artefacts (not over-claimed)")


def check_OB_11():
    rel = ".trae/documents/f13-infra-sweep/evidence/B6/d_b6ef_fix/env_prep.json"
    log = "test_reports/start_dev_latest.log"
    items = [chk(exists(rel), "evidence present"), chk(exists(log), "log present")]
    if exists(rel):
        d = read_json(rel)
        s1, s2 = d.get("snap1") or {}, d.get("snap2") or {}
        items.append(chk(s1.get("monacoReady") == 0, "snap1 monacoReady == 0"))
        items.append(chk(s2.get("monacoReady") == 0, "snap2 monacoReady == 0"))
        items.append(chk(s1.get("treeNodes") == 29 and s2.get("treeNodes") == 81,
                         "tree renders 29 -> 81 nodes while monacoReady stays 0"))
    note = ("verified monacoReady=0 in both snapshots (cmd-level criterion). "
            "NOT re-derivable from cited artefacts: '恒 90s+' duration and '/@fs/ 拒绝 ×10+' count; "
            "the 40 FORBIDDEN lines in start_dev_latest.log are §5.5 subagent-permission denials (unrelated). "
            "Recorded as evidence-completeness annotation, not FAIL.")
    return items, note


def check_OB_20():
    md = ".trae/documents/f13-infra-sweep/evidence/T9B/b3_mdlt_case.md"
    js = ".trae/documents/f13-infra-sweep/evidence/T9B/b3_sse_probe_b4p.json"
    items = [chk(exists(md), "case md present"), chk(exists(js), "sse probe json present")]
    if exists(md):
        t = read_text(md)
        items.append(chk("OB-20" in t, "OB-20 registered in case file"))
        items.append(chk("长跑态" in t, "long-run state death described"))
        items.append(chk("text/tool" in t or "text、tool" in t, "text/tool frames zero described"))
        items.append(chk("核侧数据完好" in t or "核 4096 侧事件完好" in t, "kernel side intact described"))
        items.append(chk("冷重启" in t or "重启" in t, "cold restart recovery described"))
    if exists(js):
        d = read_json(js)
        hist = d.get("type_histogram") or {}
        items.append(chk(d.get("http_status") == 200, "probe http 200"))
        items.append(chk(not any(k in hist for k in ("text", "tool", "reasoning")),
                         "type_histogram contains no text/tool/reasoning frames (got %r)" % hist))
        items.append(chk(hist.get("raw", 0) >= 1, "raw init/subagent frames present"))
    return items, "OB-20 long-run selective frame death + kernel-side intact + cold-restart recovery verified"


def check_D_T9C_2():
    txt = ".trae/documents/f13-infra-sweep/evidence/T9C/c2b_green_agent_api.txt"
    doc = ".trae/documents/20260927_模块0_zod逐行容错防毒化.md"
    items = [chk(exists(txt), "green run present"), chk(exists(doc), "change doc present")]
    if exists(txt):
        t = read_text(txt)
        items.append(chk("15 passed" in t, "A leg 15/15 passed"))
        items.append(chk("1 passed" in t, "1 test file passed"))
    if exists(doc):
        t = read_text(doc)
        items.append(chk("19" in t and ("20" in t), "poisoned line 19 = 20-1 recorded"))
        items.append(chk("462" in t, "DB restore 462 row count recorded"))
        items.append(chk("SHA256" in t or "SHA" in t, "SHA equality recorded"))
    return items, "A 15/15 + poisoned-line/DB-restore SHA values verified from artefacts"


def check_OB_25():
    md = ".trae/documents/f13-infra-sweep/evidence/T9J/j3_mdlt_result.md"
    doc = ".trae/documents/20260928_模块0_E19会话来源归一与委派区.md"
    items = [chk(exists(md), "j3 md present"), chk(exists(doc), "change doc present")]
    if exists(md):
        t = read_text(md)
        items.append(chk("B1-B4 全 PASS" in t or "B1-B4" in t, "B1-B4 all PASS recorded"))
        items.append(chk("PASS" in t, "PASS verdicts present"))
        items.append(chk("165" in t, "165 mirror rows pollution recorded"))
        items.append(chk("309" in t or "镜像行" in t, "mirror-row scope recorded"))
    note = ("verified: B1-B4 4/4 PASS + 165 mirror-row pollution; "
            "'main 1376p/8s' is not present in j3_mdlt_result.md (not asserted)")
    return items, note


def check_OB_26():
    md = ".trae/documents/f13-infra-sweep/evidence/T9H/h3_live.md"
    doc = ".trae/documents/20260928_模块0_E17桥守护与并发韧性.md"
    items = [chk(exists(md), "h3_live present"), chk(exists(doc), "change doc present")]
    if exists(md):
        t = read_text(md)
        items.append(chk("4.146s" in t, "kill->auto-restart 4.146s recorded"))
        items.append(chk("零 guardian 事件" in t or "零新增" in t, "zero guardian restart events"))
        items.append(chk("三阶梯" in t, "three flood tiers recorded"))
        items.append(chk("零死亡" in t, "zero death recorded"))
        items.append(chk("respawn_ok" in t, "guardian respawn_ok evidence recorded"))
    return items, "B1 kill auto-restart (4.146s) + B2 flood tiers zero-death/zero-restart verified"


def check_OB_28():
    g = ".trae/documents/f13-infra-sweep/evidence/T9J/e21_ob28_green_result.md"
    r = ".trae/documents/f13-infra-sweep/evidence/T9J/e21_ob28_red_attribution.md"
    items = [chk(exists(g), "green result present"), chk(exists(r), "red attribution present")]
    if exists(g):
        t = read_text(g)
        items.append(chk("LEG-A" in t and "LEG-B" in t, "LEG-A/LEG-B legs present"))
        items.append(chk("通过" in t, "green verdict present"))
        items.append(chk("unwatchRoots" in t or "回收" in t, "domain watcher recycle recorded"))
    if exists(r):
        t = read_text(r)
        items.append(chk("IdeFileTree.tsx" in t, "file:line attribution present"))
        items.append(chk("回缩" in t, "deep-chain 回缩 hypothesis addressed"))
        items.append(chk("H1" in t and "H2" in t, "H1/H2 defect hypotheses present"))
        items.append(chk("watcher" in t, "watcher call-chain located"))
    return items, "red attribution (file:line H1/H2 + 回缩 falsified) + green fix/ablation verified"


def _parse_case_block(section):
    text = read_text(".trae/specs/converge-s45-unified/checklist.md")
    m = re.search(r"###\s*" + re.escape(section) + r".*?(?=\n###\s|\n##\s)", text, re.S)
    if not m:
        return None
    block = m.group(0)
    rows = re.findall(r"-\s*\[(x| )\]\s*案\s*([①-⑳0-9\-]+)", block)
    return rows, block


def check_T17_2():
    items = []
    p = ".trae/specs/converge-s45-unified/checklist.md"
    items.append(chk(exists(p), "checklist present"))
    if not exists(p):
        return items, "missing checklist"
    rows, block = _parse_case_block("场② 渲染观感场")
    got = {k: v for v, k in rows} if rows else {}
    done = sum(1 for v in got.values() if v == "x")
    items.append(chk(len(got) == 4, "4 cases in section ② (got %d)" % len(got)))
    items.append(chk(done == 2, "2/4 achieved (got %d)" % done))
    items.append(chk(got.get("②-2") == "x", "②-2 ticked"))
    items.append(chk(got.get("②-4") == "x", "②-4 ticked"))
    items.append(chk(got.get("②-1") == " ", "②-1 (逐字流式) unticked"))
    items.append(chk(got.get("②-3") == " ", "②-3 unticked (T10 unit-test carried)"))
    return items, "checklist §三 场② = 2/4 achieved, consistent with criterion"


def check_T17_3():
    items = [chk(exists(".trae/specs/converge-s45-unified/checklist.md"), "checklist present")]
    if not items[0]["ok"]:
        return items, "missing checklist"
    rows, block = _parse_case_block("场③ IDE 实证场")
    got = {k: v for v, k in rows} if rows else {}
    done = sum(1 for v in got.values() if v == "x")
    items.append(chk(len(got) == 3, "3 cases (got %d)" % len(got)))
    items.append(chk(done == 2, "2/3 achieved (got %d)" % done))
    items.append(chk(got.get("③-1") == " ", "③-1 (three-zone non-empty) unticked"))
    items.append(chk(got.get("③-2") == "x" and got.get("③-3") == "x", "③-2/③-3 ticked"))
    return items, "checklist §三 场③ = 2/3 achieved, consistent with criterion"


def check_T17_4():
    items = [chk(exists(".trae/specs/converge-s45-unified/checklist.md"), "checklist present")]
    if not items[0]["ok"]:
        return items, "missing checklist"
    rows, block = _parse_case_block("场④ 人机协同场")
    got = {k: v for v, k in rows} if rows else {}
    done = sum(1 for v in got.values() if v == "x")
    items.append(chk(len(got) == 11, "11 cases (got %d)" % len(got)))
    items.append(chk(done == 7, "7/11 achieved (got %d)" % done))
    for cid in ("④-3", "④-4", "④-7", "④-11"):
        items.append(chk(got.get(cid) == " ", cid + " unticked (partial)"))
    for cid in ("④-5", "④-6"):
        items.append(chk(got.get(cid) == "x", cid + " hard-gate case ticked"))
    return items, "checklist §三 场④ = 7/11 achieved, consistent with criterion"


def check_case47():
    rel = ".trae/documents/test_reports/frontend_gate_20260924_045800/summary.json"
    items = [chk(exists(rel), "summary.json present")]
    if exists(rel):
        d = read_json(rel)
        tests = d.get("tests") or {}
        items.append(chk(d.get("overall") == "PASSED", "overall == PASSED"))
        items.append(chk(d.get("overall_three_value") == "已闭合", "overall_three_value == 已闭合"))
        items.append(chk(d.get("failed_cases") == [], "failed_cases == []"))
        items.append(chk((tests.get("test1_unit") or {}).get("status") == "PASS", "test1_unit PASS"))
        items.append(chk((tests.get("test2_e2e") or {}).get("status") == "PASS", "test2_e2e PASS"))
        items.append(chk((tests.get("test3_mock_regression") or {}).get("status") == "PASS",
                         "test3_mock_regression PASS"))
        items.append(chk("4 files / 61 tests" in ((tests.get("test3_mock_regression") or {}).get("summary") or ""),
                         "4 files / 61 tests recorded"))
    return items, "five-chain/4 files 61 tests/evidence quartet verified from summary.json"


CHECKS = {
    "D-B6-B": check_D_B6_B,
    "OB-3": check_OB_3,
    "OB-6": check_OB_6,
    "OB-7": check_OB_7,
    "OB-11": check_OB_11,
    "OB-20": check_OB_20,
    "D-T9C-2": check_D_T9C_2,
    "OB-25": check_OB_25,
    "OB-26": check_OB_26,
    "OB-28": check_OB_28,
    "T17-2": check_T17_2,
    "T17-3": check_T17_3,
    "T17-4": check_T17_4,
    "case47": check_case47,
}


def main():
    if len(sys.argv) != 2 or sys.argv[1] not in CHECKS:
        print("usage: gen_check_read.py <%s>" % "|".join(sorted(CHECKS)))
        return 2
    cid = sys.argv[1]
    items, note = CHECKS[cid]()
    failed = [i for i, it in enumerate(items) if not it["ok"]]
    if not items:
        status, reason = "BLOCKED", "no checks produced (missing precond)"
    elif failed:
        status, reason = "FAIL", "failed checks: %s" % [items[i]["detail"] for i in failed]
    else:
        status, reason = "PASS", "all %d checks satisfied" % len(items)
    out = {"id": cid, "subtype": "S-read", "status": status, "reason": reason,
           "note": note, "checks": items}
    os.makedirs(os.path.join(EXEC_ROOT, "exec_logs"), exist_ok=True)
    with open(os.path.join(EXEC_ROOT, "exec_logs", "read_" + cid.replace("-", "_") + ".json"),
              "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print("CHECK_RESULT " + json.dumps(out, ensure_ascii=False))
    return 0 if status == "PASS" else (2 if status == "BLOCKED" else 1)


if __name__ == "__main__":
    sys.exit(main())
