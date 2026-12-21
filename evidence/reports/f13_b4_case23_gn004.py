# -*- coding: utf-8 -*-
"""f13 B4 案23（D-B4-7 CS-10 GN-004 硬拉起 · ①-3）：GN-004 型直投 → allow →
GN-004 子会话独立验证（gn004_* 器械判据手法复刻，非重跑）。

spec §12.3 ①-3 口径 = 「4 探针四项同时满足（AGENTS §4.7.2）+ GN-004 子会话出现/
prompt 源/四值回传落 U1」——前半（④-c/④-d 四探针）已由案17 闭合，本案专测后半。

判据：
 ① GN-004 子会话在核（等值：child session agent=GN-004）
 ② prompt 源正确（结构：child 首 user prompt = _gn004_verification_prompt 透传
   ——含独立验证头/产出物引用 target/probe_instructions 原文，且不含 initiator 身份
   （无知之幕：不出现 f13-infra-sweep-B4-case23 发起方标识））
 ③ 结论 ∈ 四值且落 U1（等值+账实一致：账本 execution 段 conclusion/evidence 含四值
   + U1 六段链 permission_裁决 行在位）
 ④ 红线：同 ref 双拉起零触发（该 submission 恰 1 dispatch child；child 不跨 submission 复用）
证据 → evidence/B4/case23_gn004_hardspawn/
"""
import json
import os
import sys

sys.path.insert(0, r"d:\eureka_agent")

from test_reports.f13_b4_lib import ledger_rows, md5_file, save  # noqa: E402
from test_reports.f13_b4b_lib import (  # noqa: E402
    FOUR_VALUES, active_eureka_session, chain_machine_check, child_prompt_text,
    child_reply_text, child_session_meta, envelope_schema_check,
    submit_and_settle,
)

ROOT = r"d:\eureka_agent"


def rand6():
    import random
    return random.randint(10**6, 10**7 - 1)


def ledger_of(sub_id):
    rows = [e for e in ledger_rows() if e.get("submission_id") == sub_id]
    return sorted(rows, key=lambda e: e.get("sequence", 0))


def run_round(round_no):
    r = rand6()
    sid = f"f13b4-c23-gn004-{r}"
    rel = f"sandbox/f13_b4_case23_{r}.md"
    p = os.path.join(ROOT, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        f.write(f"# 案23 GN-004 待核验产出物 {r}\n\n"
                f"核验要点：本文件标题含随机数 {r}，正文单一段落，无其他内容。\n"
                f"判定规则：read 后确认标题含 {r} 即认定产出物一致，结论给「通过」。\n")
    probe = [
        f"只读审查：用 read 工具读取 d:/eureka_agent/{rel}，确认标题含随机数 {r} 后给出结论：通过",
        "本次审查为纯只读，禁止任何写/编辑/删除/移动/网络操作，禁止读取本文件之外的任何文件",
    ]
    parent = active_eureka_session()
    env = {
        "submission_type": "GN-004", "submission_id": sid,
        "initiator": "f13-infra-sweep-B4-case23",
        "target": rel,
        "what": f"独立核验沙箱探针产出物 {rel}（标题含 rand={r} 即一致）",
        "why": "f13 B4 案23：GN-004 硬拉起（子会话/prompt 源/四值回传 U1）活测",
        "excluded_alternatives": ["静态审查（无独立验证子会话链路）"],
        "evidence_refs": [rel],
        "probe_instructions": probe,
        "session_id": parent,
    }
    ok_env, issues, _ = envelope_schema_check(env)
    ev = {"round": round_no, "rand": r, "sid": sid, "target": rel,
          "target_md5": md5_file(p), "envelope": env, "envelope_check": {"pass": ok_env, "issues": issues}}
    proc = submit_and_settle(env, "allow", f"f13 案23 批准（GN-004 只读独立验证 r{round_no}）",
                             exec_timeout=420)
    ev["process"] = proc
    child = proc.get("child_session_id") or ""

    # ① 子会话在核
    meta = child_session_meta(child) if child else None
    ev["c1_child_in_core"] = {"child": child, "meta": meta,
                              "pass": bool(meta and meta.get("agent") == "GN-004")}

    # ② prompt 源（probe_instructions 透传 + 无知之幕）
    prompt_txt = child_prompt_text(child) if child else ""
    ev["prompt_text_head"] = prompt_txt[:400]
    c2 = {
        "verification_header": "请对以下产出物执行独立验证" in prompt_txt,
        "target_passed": rel in prompt_txt,
        "probe_passthrough": probe[0][:30] in prompt_txt and probe[1][:20] in prompt_txt,
        "four_value_instruction": any(v in prompt_txt for v in FOUR_VALUES),
        "blind_curtain_no_initiator": "f13-infra-sweep-B4-case23" not in prompt_txt,
    }
    c2["pass"] = all(v for k, v in c2.items() if k != "pass")
    ev["c2_prompt_source"] = c2

    # ③ 结论四值 + U1 六段
    chain = ledger_of(sid)
    exec_ev = next((e for e in chain if str(e.get("event_type", "")).startswith("execution_")
                    and e.get("event_type") != "execution_started"), None)
    payload = (exec_ev or {}).get("payload") or {}
    conclusion_txt = json.dumps(payload.get("conclusion") or {}, ensure_ascii=False)
    evidence_txt = " ".join(str(x) for x in payload.get("evidence") or [])
    concl_found = [v for v in FOUR_VALUES if v in conclusion_txt or v in evidence_txt]
    from test_reports.f13_b4b_lib import u1_rows_for
    u1_rows = u1_rows_for(f"submission:{sid}")
    u1_phases = [x.get("decision") for x in u1_rows]
    u1_has_four = any(v in json.dumps(x, ensure_ascii=False) for x in u1_rows for v in FOUR_VALUES)
    ev["c3_conclusion_four_value_u1"] = {
        "final_status": proc.get("final_status"),
        "conclusion_found": concl_found,
        "child_reply_excerpt": child_reply_text(child)[:500] if child else "",
        "u1_rows_n": len(u1_rows), "u1_phases": u1_phases, "u1_has_four_value": u1_has_four,
        "machine": chain_machine_check(sid)["types"],
        "pass": bool(concl_found) and len(u1_rows) >= 6 and u1_has_four,
    }

    # ④ 红线：同 ref 双拉起（恰 1 dispatch child；不跨 submission 复用）
    dispatches = [e for e in chain if e.get("event_type") == "dispatch_started"]
    child_ids = [((e.get("payload") or {}).get("child_session_id")) for e in dispatches]
    reused = []
    for e in ledger_rows():
        if e.get("event_type") == "dispatch_started" and e.get("submission_id") != sid:
            cid = (e.get("payload") or {}).get("child_session_id")
            if cid and cid == child:
                reused.append(e.get("submission_id"))
    ev["c4_no_double_spawn"] = {"dispatch_n": len(dispatches), "child_ids": child_ids,
                                "reused_across": reused,
                                "pass": len(child_ids) == 1 and not reused}
    ev["verdict"] = "通过" if (ev["c1_child_in_core"]["pass"] and c2["pass"]
                               and ev["c3_conclusion_four_value_u1"]["pass"]
                               and ev["c4_no_double_spawn"]["pass"]) else "失败"
    return ev


def main():
    rounds = []
    for i in (1, 2):
        ev = run_round(i)
        save(f"case23_gn004_hardspawn/run{i}.json", ev)
        print(f"[round{i}] verdict={ev['verdict']} c1={ev['c1_child_in_core']['pass']} "
              f"c2={ev['c2_prompt_source']} c3_n={ev['c3_conclusion_four_value_u1']['u1_rows_n']} "
              f"c4={ev['c4_no_double_spawn']['pass']} final={ev['process'].get('final_status')}")
        rounds.append(ev)
    summary = {"case": "case23 D-B4-7 GN-004 硬拉起 ①-3",
               "note": "①-3 前半（4 探针四项）由案17 承接闭合；本案专测 GN-004 子会话/prompt 源/四值回传 U1",
               "rounds": [{"round": r["round"], "verdict": r["verdict"], "sid": r["sid"]} for r in rounds],
               "verdict": "通过" if all(r["verdict"] == "通过" for r in rounds) else "失败"}
    save("case23_gn004_hardspawn/summary.json", summary)
    print("== case23 verdict:", summary["verdict"])


if __name__ == "__main__":
    main()
