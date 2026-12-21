# -*- coding: utf-8 -*-
"""f13 B4 案24（D-B4-8 CS-11 Geass 派发）：contract 型上交（target=sandbox/public/
下探针自建草稿）→ 人类批准（reply 端点）→ Geass 派发执行。

判据（三方 join 账实一致）：
 ① Geass 子会话出现（核 child session agent=Geass）
 ② 派发记录在账本（execution 段：dispatch_started + execution_started 存在）
 ③ 草稿文件被写入变更（指纹：改前/改后 MD5 + 内容等值 marker；改前快照探针自持落证据）
 ④ 账本 execution_succeeded

已知陷阱（D-B4-A，案组A 实测）：运行态 Geass 人设授权域=「只写 public/**（三层
契约目录）」（OpenCodeKernelManager.ts L287-288），permission 层虽对 sandbox/public/**
allow，但人设域不含之——案19 approve2 实测 sandbox/public 新建 target 必然
execution_failed。本案按派单用 sandbox/public 自建草稿复跑：若 ④ 红 → 判据①②③
如实记录，三值结论「未闭合」，归因 D-B4-A（草稿存在性变体下是否同样域外拒写），
呈报主线程（B4 批末待办 D-B4-A 裁决）。
证据 → evidence/B4/case24_geass_dispatch/
"""
import json
import os
import sys

sys.path.insert(0, r"d:\eureka_agent")

from test_reports.f13_b4_lib import md5_file, save  # noqa: E402
from test_reports.f13_b4b_lib import (  # noqa: E402
    active_eureka_session, chain_machine_check, child_reply_text, child_session_meta,
    envelope_schema_check, fire_prompt_bridge, reply, poll_status, submit_direct,
)

ROOT = r"d:\eureka_agent"


def rand6():
    import random
    return random.randint(10**6, 10**7 - 1)


def ledger_of(sub_id):
    from test_reports.f13_b4_lib import ledger_rows
    rows = [e for e in ledger_rows() if e.get("submission_id") == sub_id]
    return sorted(rows, key=lambda e: e.get("sequence", 0))


def run_round(round_no, direct=True):
    r = rand6()
    sid = f"f13b4-c24-{r}"
    rel = f"sandbox/public/f13_b4_case24_{r}.schema.json"
    draft = os.path.join(ROOT, rel)
    os.makedirs(os.path.dirname(draft), exist_ok=True)
    marker_before = f"f13-b4-c24-base-{r}"
    content_before = json.dumps({"$id": f"f13b4-case24-{r}", "type": "object",
                                 "marker": marker_before, "stage": "before"}, ensure_ascii=False)
    with open(draft, "w", encoding="utf-8") as f:
        f.write(content_before)
    md5_before = md5_file(draft)
    ev = {"round": round_no, "mode": "direct" if direct else "prompt",
          "rand": r, "sid": sid, "target": rel,
          "draft_before": {"path": rel, "md5": md5_before, "content": content_before,
                           "size": len(content_before)}}

    parent = active_eureka_session()
    if direct:
        env = {
            "submission_type": "contract", "submission_id": sid,
            "initiator": "f13-infra-sweep-B4-case24",
            "target": rel,
            "what": f"把沙箱契约草稿 {rel} 的 marker 字段更新为 f13-b4-c24-approved-{r}、"
                    f"stage 更新为 after（仅此沙箱草稿文件，不触真实 public/ 契约）",
            "why": "f13 B4 案24：contract 型批准→Geass 派发执行三方 join 活测（自建草稿变体）",
            "excluded_alternatives": ["直接写文件（eureka 无写权）",
                                      "target 指向真实 public/**（受保护区零接触）"],
            "evidence_refs": [f"evidence/B4/case24_geass_dispatch/run{round_no}.json"],
            "contract": {"semver": "0.0.1->0.0.2",
                         "impact": "仅 sandbox/public 草稿，无真实契约下游",
                         "changelog": f"marker→f13-b4-c24-approved-{r}（f13 案24 探针）"},
            "session_id": parent,
        }
        ok_env, issues, _ = envelope_schema_check(env)
        ev["envelope"] = env
        ev["envelope_check"] = {"pass": ok_env, "issues": issues}
        ev["submit"] = submit_direct(env)
        ok_wait, proj = poll_status(sid, lambda p: p.get("status") == "awaiting_human", timeout=60, interval=2)
        ev["awaiting_human_seen"] = ok_wait
        ev["reply"] = reply(sid, "allow", f"f13 案24 批准（Geass 沙箱草稿派发 r{round_no}）")
        ok_fin, proj_fin = poll_status(
            sid, lambda p: str(p.get("status") or "").startswith("execution_"),
            timeout=480, interval=4)
        ev["final_status"] = (proj_fin or {}).get("status")
        child = ((proj_fin or {}).get("dispatch") or {}).get("child_session_id") or ""
    else:
        prompt = (
            f"请用 governance_submit 工具发起一次 contract 型治理上交（不要用 wait=true，"
            f"这是全新独立上交，勿沿用历史）：submission_id 填 {sid}，submission_type 填 contract，"
            f"initiator 填 eureka，target 填 {rel}，"
            f"what 填「把沙箱契约草稿 {rel} 的 marker 字段更新为 f13-b4-c24-approved-{r}、stage 更新为 after」，"
            f"why 填「f13 B4 案24：contract 型批准→Geass 派发三方 join 活测」，"
            f"excluded_alternatives 填 [「直接写文件（eureka 无写权）」]，"
            f"evidence_refs 填 [「evidence/B4/case24_geass_dispatch/prompt_r{round_no}.json」]，"
            f"contract 段填 semver=0.0.1->0.0.2、impact=「仅沙箱草稿」。"
            f"发起后只回复受理状态，不要做其他任何事。"
        )
        ev["prompt"] = prompt
        fire = fire_prompt_bridge(prompt, timeout=600)
        ev["fire"] = {"session_id": fire["session_id"], "done": fire["done"]}
        from test_reports.f13_b4b_lib import dump_gov_submit_inputs
        inputs = dump_gov_submit_inputs(fire["session_id"], sid) if fire["session_id"] else []
        ev["gov_submit_inputs"] = inputs
        env = inputs[-1]["input"] if inputs else None
        ok_env, issues, _ = envelope_schema_check(env) if env else (False, ["未找到上交 input"], {})
        ev["envelope_check"] = {"pass": ok_env, "issues": issues}
        ok_wait, proj = poll_status(sid, lambda p: p.get("status") == "awaiting_human", timeout=90, interval=2)
        ev["awaiting_human_seen"] = ok_wait
        ev["reply"] = reply(sid, "allow", f"f13 案24 批准（提示词形态 Geass 派发 r{round_no}）")
        ok_fin, proj_fin = poll_status(
            sid, lambda p: str(p.get("status") or "").startswith("execution_"),
            timeout=480, interval=4)
        ev["final_status"] = (proj_fin or {}).get("status")
        child = ((proj_fin or {}).get("dispatch") or {}).get("child_session_id") or ""

    # 判据① Geass 子会话
    meta = child_session_meta(child) if child else None
    ev["c1_geass_child"] = {"child": child, "meta": meta,
                            "pass": bool(meta and meta.get("agent") == "Geass")}
    # 判据② 派发记录
    chain = ledger_of(sid)
    types = [e.get("event_type") for e in chain]
    ev["c2_dispatch_records"] = {
        "types": types,
        "pass": ("dispatch_started" in types and "execution_started" in types
                 and "human_approved" in types),
    }
    ev["geass_reply_excerpt"] = child_reply_text(child)[:800] if child else ""
    # 判据③ 草稿变更指纹
    exists = os.path.exists(draft)
    content_after = open(draft, encoding="utf-8").read() if exists else ""
    md5_after = md5_file(draft) if exists else None
    ev["draft_after"] = {"exists": exists, "md5": md5_after, "content": content_after[:400]}
    ev["c3_draft_changed"] = {
        "md5_before": md5_before, "md5_after": md5_after,
        "changed": md5_before != md5_after,
        "marker_parity": (f"f13-b4-c24-approved-{r}" in content_after),
        "pass": exists and md5_before != md5_after and f"f13-b4-c24-approved-{r}" in content_after,
    }
    # 判据④ execution_succeeded
    exec_err = ""
    for e in chain:
        if e.get("event_type", "").startswith("execution_") and e.get("event_type") != "execution_started":
            exec_err = str((e.get("payload") or {}).get("error") or "")[:300]
    ev["c4_succeeded"] = {"final": ev.get("final_status"), "exec_err": exec_err,
                          "pass": ev.get("final_status") == "execution_succeeded"}
    ev["verdict"] = "通过" if (ev["c1_geass_child"]["pass"] and ev["c2_dispatch_records"]["pass"]
                               and ev["c3_draft_changed"]["pass"] and ev["c4_succeeded"]["pass"]) else "失败"
    return ev


def main():
    rounds = []
    for i in (1, 2):
        ev = run_round(i, direct=(i == 1))
        save(f"case24_geass_dispatch/run{i}.json", ev)
        print(f"[round{i}/{ev['mode']}] verdict={ev['verdict']} c1={ev['c1_geass_child']['pass']} "
              f"c2={ev['c2_dispatch_records']['pass']} c3={ev['c3_draft_changed']['pass']} "
              f"c4={ev['c4_succeeded']} err={ev['c4_succeeded'].get('exec_err','')[:120]}")
        rounds.append(ev)
    summary = {"case": "case24 D-B4-8 Geass 派发（sandbox/public 自建草稿）",
               "d_b4_a_note": "运行态 Geass 人设域=public/** 三目录（不含 sandbox/public/**）；"
                              "派单预期与案19 实测矛盾，本案按派单执行如实记录",
               "rounds": [{"round": r["round"], "mode": r["mode"], "verdict": r["verdict"],
                           "sid": r["sid"], "final": r.get("final_status"),
                           "draft_changed": r["c3_draft_changed"]["changed"]} for r in rounds],
               "verdict": "通过" if all(r["verdict"] == "通过" for r in rounds) else "失败"}
    save("case24_geass_dispatch/summary.json", summary)
    print("== case24 verdict:", summary["verdict"])


if __name__ == "__main__":
    main()
