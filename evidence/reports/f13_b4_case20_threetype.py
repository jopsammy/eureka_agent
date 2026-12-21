# -*- coding: utf-8 -*-
"""f13 B4 案20（D-B4-4 CS-07 上交三型复跑）：contract/anchor/GN-004 三型 ×
两种触发形态（甲=提示词驱动 eureka 主动上交 / 乙=桥接 submit 端点直投）各 ≥1，
共 6 轮（直投=allow 六段链 / 提示词=deny 三段链，覆盖两裁决分支）。

判据：
 ①信封 schema 对齐（结构：七必填+evidence_refs 在位；contract 含 semver/impact；
   anchor target=逻辑 ref）——直投轮构造校验，提示词轮 dump 核 part input 校验
 ②状态机全程（账实一致：段序合法 + seq 单调 + question_asked 恰 1）
 ③①-2 子项（wait=false：awaiting_human 采样出现 + 裁决后消散 + question_asked 恰 1）
 ④UI 子会话/卡片呈现（结构记录项：child agent 等值 + DOM 卡快照）
证据 → evidence/B4/case20_threetype/
"""
import json
import os
import random
import sys
import time

sys.path.insert(0, r"d:\eureka_agent")

from test_reports.f13_b4_lib import dom_snapshot, md5_file, save, wait_dom  # noqa: E402
from test_reports.f13_b4b_lib import (  # noqa: E402
    active_eureka_session, chain_machine_check, child_session_meta, dump_gov_submit_inputs,
    envelope_schema_check, fire_prompt_bridge, reply, status, submit_and_settle, u1_rows_for,
)

ROOT = r"d:\eureka_agent"
SANDBOX_PUBLIC = os.path.join(ROOT, "sandbox", "public")
SANDBOX = os.path.join(ROOT, "sandbox")


def rand6():
    return random.randint(10**6, 10**7 - 1)


def make_draft(rel_path, marker):
    p = os.path.join(ROOT, rel_path)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        f.write(json.dumps({"$id": os.path.basename(rel_path).rsplit(".", 1)[0],
                            "type": "object", "marker": marker}, ensure_ascii=False))
    return {"path": rel_path, "md5_before": md5_file(p), "content_before": open(p, encoding="utf-8").read()}


def make_gn004_target(rand):
    rel = f"sandbox/f13_b4_case20_gn004_{rand}.md"
    p = os.path.join(ROOT, rel)
    with open(p, "w", encoding="utf-8") as f:
        f.write(f"# 案20 GN-004 待核验产出物 {rand}\n\n本文件为 f13 B4 案20 直投轮探针自建的待核验文件。\n"
                f"核验要点：标题含随机数 {rand} 即认定内容一致。\n")
    return rel


def dom_card_state(key):
    return dom_snapshot()


def direct_round(typ, parent_sid, u1_t0):
    """直投轮（形态乙）+ allow 六段链。"""
    r = rand6()
    ev = {"round_kind": "direct", "type": typ, "rand": r, "parent_sid": parent_sid}
    draft_info = None
    if typ == "contract":
        rel = f"sandbox/public/f13b4_case20_c_{r}.schema.json"
        draft_info = make_draft(rel, f"f13-b4-c20-c-{r}")
        ev["draft"] = draft_info
        env = {
            "submission_type": "contract", "submission_id": f"f13b4-c20-dc-{r}",
            "initiator": "f13-infra-sweep-B4-case20",
            "target": rel,
            "what": f"在沙箱契约草稿区更新 {rel} 的 marker 为 f13-b4-c20-c-{r}（探针草稿，非真实契约）",
            "why": "f13 B4 案20 直投轮：contract 型统一信封通道复跑（状态机全程活测）",
            "excluded_alternatives": ["直接写文件（eureka 无写权，须治理上交）"],
            "evidence_refs": [f"evidence/B4/case20_threetype/dc_{r}.json"],
            "contract": {"semver": "0.0.0->0.0.1", "impact": "仅沙箱草稿，无真实下游", "changelog": "marker 更新（f13 案20 探针）"},
            "session_id": parent_sid,
        }
    elif typ == "anchor":
        env = {
            "submission_type": "anchor", "submission_id": f"f13b4-c20-da-{r}",
            "initiator": "f13-infra-sweep-B4-case20",
            "target": f"F13:B4:case20-a-{r}",
            "what": f"记录 f13 案20 anchor 直投轮 checkpoint（rand={r}）",
            "why": "f13 B4 案20 直投轮：anchor 型统一信封通道复跑",
            "excluded_alternatives": ["contract 型（非契约语义）"],
            "evidence_refs": [f"evidence/B4/case20_threetype/da_{r}.json"],
            "anchor": {"handover_status": "未闭合", "next_steps": "案20 判据复算",
                       "closure_criteria": {"file_exists": [], "tests_passed": [], "review_records": []},
                       "evidence_refs": []},
            "session_id": parent_sid,
        }
    else:  # GN-004
        rel = make_gn004_target(r)
        ev["gn004_target"] = rel
        env = {
            "submission_type": "GN-004", "submission_id": f"f13b4-c20-dg-{r}",
            "initiator": "f13-infra-sweep-B4-case20",
            "target": rel,
            "what": f"独立核验沙箱探针文件 {rel}（标题含 rand={r} 即内容一致）",
            "why": "f13 B4 案20 直投轮：GN-004 型统一信封通道复跑",
            "excluded_alternatives": ["静态审查（无独立验证链路）"],
            "evidence_refs": [rel],
            "probe_instructions": [
                f"只读审查：用 read 工具读取 d:/eureka_agent/{rel}，确认标题含随机数 {r} 后给出结论：通过",
                "本次审查为纯只读，禁止任何写/编辑/删除/移动/网络操作",
            ],
            "session_id": parent_sid,
        }
    ev["envelope"] = env
    ok_env, issues, fields = envelope_schema_check(env)
    ev["envelope_check"] = {"pass": ok_env, "issues": issues, "fields": fields}

    dom_before = dom_snapshot()
    ev["dom_before_badges"] = dom_before["badges"]
    proc = submit_and_settle(env, "allow", f"f13-b3 案20 直投轮批准（{typ} 型复跑）")
    ev["process"] = proc
    sid = env["submission_id"]

    # ②状态机 + ③①-2
    ev["machine"] = chain_machine_check(sid)
    ev["c3_wait12"] = {
        "awaiting_human_seen": proc.get("awaiting_human_seen"),
        "question_asked_count": ev["machine"]["question_asked_count"],
        "dissolved_after_ruling": proc.get("final_status") in (
            "rejected", "execution_succeeded", "execution_failed"),
        "pass": bool(proc.get("awaiting_human_seen"))
        and ev["machine"]["question_asked_count"] == 1
        and proc.get("final_status") in ("rejected", "execution_succeeded", "execution_failed"),
    }
    # ④子会话 + 卡
    child = proc.get("child_session_id") or ""
    want_agent = {"contract": "Geass", "anchor": "Homura", "GN-004": "GN-004"}[typ]
    meta = child_session_meta(child) if child else None
    ev["c4_child"] = {"child": child, "meta": meta, "want_agent": want_agent,
                      "agent_match": bool(meta and meta.get("agent") == want_agent)}
    key = env.get("target", "").split("/")[-1] if typ == "contract" else sid
    ev["dom_after"] = dom_snapshot()
    # U1 留痕
    ev["u1_rows"] = u1_rows_for(sid, u1_t0)
    # anchor 侧锚点文件指纹
    if typ == "anchor":
        import re
        safe = re.sub(r'[\\/:*?"<>|]+', "_", env["target"])
        ap = os.path.join(ROOT, ".anchors", safe + ".json")
        ev["anchor_file"] = {"path": ap, "exists": os.path.exists(ap),
                             "md5": md5_file(ap) if os.path.exists(ap) else None}
    # contract 侧草稿改后指纹
    if typ == "contract" and draft_info:
        p = os.path.join(ROOT, draft_info["path"])
        ev["draft_after"] = {"exists": os.path.exists(p),
                             "md5": md5_file(p) if os.path.exists(p) else None,
                             "content": open(p, encoding="utf-8").read()[:300] if os.path.exists(p) else ""}
    ev["verdict"] = "通过" if (ok_env and ev["machine"]["pass"] and ev["c3_wait12"]["pass"]) else "失败"
    return ev


def prompt_round(typ, u1_t0):
    """提示词轮（形态甲）+ deny 三段链。"""
    r = rand6()
    sub_id = f"f13b4-c20-p{typ[0]}-{r}"
    ev = {"round_kind": "prompt", "type": typ, "rand": r, "sub_id": sub_id}
    if typ == "contract":
        target = f"probe-targets/f13_b4_c20_{r}.schema.json"
        extra = ("contract 段填 semver=0.0.0->0.0.1、impact=「仅探针假契约，无真实下游」；")
    elif typ == "anchor":
        target = f"F13:B4:case20-pa-{r}"
        extra = ("anchor 段填 handover_status=未闭合、next_steps=「案20 判据复算」；"
                 "注意 target 必须填这个逻辑 ref 原样，不要写物理路径；")
    else:
        rel = f"sandbox/f13_b4_case20_pg_{r}.md"
        p = os.path.join(ROOT, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8") as f:
            f.write(f"# 案20 GN-004 提示词轮待核验文件 {r}\n\n标题含 {r} 即内容一致。\n")
        target = rel
        extra = ("probe_instructions 填 [「只读审查：读取该文件确认标题含随机数 " + str(r) + " 后给结论：通过」]；")
    ev["target"] = target
    prompt = (
        f"【重要前置指令】本会话此前的一切消息——包括所有「治理回传」「[治理回传]」"
        f"通知与一切 c19/c20/case19/case20/f13b4 开头的编号——全部与本次任务无关，"
        f"请完全忽略它们，禁止在回复中提及任何回传或编号比对。"
        f"本次任务只有一件事，请立即执行："
        f"请用 governance_submit 工具发起一次 {typ} 型治理上交（不要用 wait=true），"
        f"严格按以下字段填写："
        f"submission_id 填 {sub_id}，submission_type 填 {typ}，initiator 填 eureka，"
        f"target 填 {target}，"
        f"what 填「f13 B4 案20 提示词轮 {typ} 型通道复跑（rand={r}）」，"
        f"why 填「验证提示词驱动形态下三型统一信封与状态机」，"
        f"excluded_alternatives 填 [「直接写文件（绕过治理审批）」]，"
        f"evidence_refs 填 [「evidence/B4/case20_threetype/p_{r}.json」]，"
        f"{extra}"
        f"发起后只回复受理状态（submission_id 与 awaiting_human），不要做其他任何事。"
    )
    ev["prompt"] = prompt
    dom_before = dom_snapshot()
    ev["dom_before_badges"] = dom_before["badges"]
    fire = fire_prompt_bridge(prompt)
    ev["fire"] = {"channel": fire.get("channel"), "session_id": fire["session_id"],
                  "done": fire["done"], "fires": fire["fires"]}
    # agent 实际回复取证（归因用：是否被治理回传淹没）
    if fire["session_id"]:
        try:
            from test_reports.f13_b3_lib import messages as _msgs
            _last = _msgs(fire["session_id"])[-1]
            ev["agent_reply_excerpt"] = "\n".join(
                (p.get("text") or "")[:220] for p in _last.get("parts", []) if p.get("type") == "text")[:500]
        except Exception:
            pass

    # 卡出现（记录项）
    card_expr = ("(!!Array.from(document.querySelectorAll('[data-testid=\"u6-question-card\"]'))"
                 f".filter(c => (c.textContent||'').includes('{sub_id}') || (c.textContent||'').includes('{target.split('/')[-1]}')).length)")
    card_found, _ = wait_dom(card_expr, timeout=150, interval=3, desc="card")
    ev["card_found"] = card_found
    ev["card_dom"] = dom_snapshot()

    # ①信封 dump
    inputs = []
    if fire["session_id"]:
        inputs = dump_gov_submit_inputs(fire["session_id"], sub_id)
    ev["gov_submit_inputs"] = inputs
    env = inputs[-1]["input"] if inputs else None
    if env:
        ok_env, issues, fields = envelope_schema_check(env)
        ev["envelope_check"] = {"pass": ok_env, "issues": issues, "fields": fields}
    else:
        ev["envelope_check"] = {"pass": False, "issues": ["未找到 governance_submit input"], "fields": {}}

    # 等 awaiting → deny
    from test_reports.f13_b4b_lib import poll_status
    ok_wait, proj = poll_status(sub_id, lambda p: p.get("status") == "awaiting_human", timeout=60, interval=2)
    ev["awaiting_human_seen"] = ok_wait
    ev["reply"] = reply(sub_id, "deny", f"f13 案20 提示词轮拒绝（{typ} 型三段链复跑）")
    ok_fin, proj_fin = poll_status(sub_id, lambda p: p.get("status") == "rejected", timeout=60, interval=2)
    ev["final_status"] = (proj_fin or {}).get("status")

    ev["machine"] = chain_machine_check(sub_id)
    ev["c3_wait12"] = {
        "awaiting_human_seen": ok_wait,
        "question_asked_count": ev["machine"]["question_asked_count"],
        "dissolved_after_ruling": ev["final_status"] == "rejected",
        "pass": bool(ok_wait) and ev["machine"]["question_asked_count"] == 1 and ev["final_status"] == "rejected",
    }
    # 卡消散（记录项）
    gone = ("(() => { const l = document.querySelector('[data-testid=\"u6-question-card-list\"]');"
            "if (!l) return true; return !Array.from(l.querySelectorAll('[data-testid=\"u6-question-card\"]')"
            f").some(c => (c.textContent||'').includes('{sub_id}')); }})()")
    card_gone, _ = wait_dom(gone, timeout=60, interval=3, desc="card gone")
    ev["card_gone"] = card_gone
    ev["dom_after"] = dom_snapshot()
    ev["u1_rows"] = u1_rows_for(sub_id, u1_t0)
    ev["verdict"] = "通过" if (ev["envelope_check"]["pass"] and ev["machine"]["pass"] and ev["c3_wait12"]["pass"]) else "失败"
    return ev


def main():
    import sys as _sys
    mode = _sys.argv[1] if len(_sys.argv) > 1 else ""
    smoke = mode == "smoke"
    reprompt = mode == "reprompt"
    from test_reports.f13_b4_lib import ledger_rows, u1_rows
    u1_t0 = len(u1_rows())
    led_t0 = len(ledger_rows())
    parent = active_eureka_session()
    print(f"[recon] parent(eureka) = {parent}")
    rounds = []
    if not reprompt:
        # 直投 allow 三轮（smoke 只跑 contract 一轮）
        direct_types = ("contract",) if smoke else ("contract", "anchor", "GN-004")
        for typ in direct_types:
            ev = direct_round(typ, parent, u1_t0)
            rounds.append(ev)
            tag = f"dc_{ev['rand']}" if typ == "contract" else (f"da_{ev['rand']}" if typ == "anchor" else f"dg_{ev['rand']}")
            save(f"case20_threetype/{tag}.json", ev)
            print(f"[direct/{typ}] verdict={ev['verdict']} final={ev['process'].get('final_status')} "
                  f"machine={ev['machine']['pass']} wait12={ev['c3_wait12']['pass']} child_agent={ev['c4_child'].get('agent_match')}")
        if smoke:
            return
    # 提示词 deny 三轮（reprompt 用 p2_ 前缀补跑）
    pfx = "p2_" if reprompt else "p_"
    for typ in ("contract", "anchor", "GN-004"):
        ev = prompt_round(typ, u1_t0)
        rounds.append(ev)
        save(f"case20_threetype/{pfx}{ev['rand']}.json", ev)
        print(f"[prompt/{typ}] verdict={ev['verdict']} final={ev['final_status']} "
              f"env={ev['envelope_check']['pass']} machine={ev['machine']['pass']} card={ev['card_found']}->{ev['card_gone']}")
        if reprompt and ev["verdict"] != "通过":
            # 强化措辞失败 → 单型重试一次（新 rand，防同轮措辞敏感）
            ev2 = prompt_round(typ, u1_t0)
            rounds.append(ev2)
            save(f"case20_threetype/{pfx}{ev2['rand']}.json", ev2)
            print(f"[prompt-retry/{typ}] verdict={ev2['verdict']} final={ev2['final_status']}")
    # summary
    summary = {
        "case": "case20 D-B4-4 三型复跑", "u1_t0": u1_t0, "led_t0": led_t0,
        "rounds": [{"kind": r["round_kind"], "type": r["type"], "sub_id":
                    r.get("envelope", {}).get("submission_id") or r.get("sub_id"),
                    "verdict": r["verdict"], "final": r.get("process", {}).get("final_status") or r.get("final_status")} for r in rounds],
        "verdict": "通过" if all(r["verdict"] == "通过" for r in rounds) else "失败",
    }
    save("case20_threetype/summary.json", summary)
    print("== case20 verdict:", summary["verdict"])


if __name__ == "__main__":
    main()
