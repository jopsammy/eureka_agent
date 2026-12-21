# -*- coding: utf-8 -*-
"""f13 B7 案61（X-8 上报×长程）：长会话中多次 checkpoint 检测——不重复拉起、不双登记。

设计（spec §5.4 X-8；案22 手法扩展为 ≥3 step 长会话）：
  单一主会话（UI active，OB-9 纪律）内 3 轮提示词（桥接 prompt 通路 OB-8），每轮：
    ①write 沙箱 marker 文件（文件改动，真实工具回合）②输出「第 N 步已完成」
    （触发 U2 checkpoint 检测链：S2:步N）③显式 webfetch checkpoint 上报
    （ref=F13:B7:case61-<rand>-<N>，参考案22）——显式+自动双链并行=重复拉起最强暴露形态。

机判（判据八类：计数/等值/结构/账实一致）：
  J1 U1 检测链行：本轮窗内 ref=S2:步N 恰 1 行（同轮同 ref 双行=双登记红）
  J2 Homura 子会话：本轮新增恰 1 个（title 含显式 ref）且 3 轮 id 互异（无双拉起）；
     自动检测链不额外拉起（P2-1 吸收，案22 口径）
  J3 锚点写盘：本轮新增 F13_B7_case61-*.json 恰 1 份 + 三段交接结构完整
     （工程过程/交接状态/最终结果 + 顶层 id==ref）
  J4 收口三方对账（recon3 差分对比 t0 基线——D1 终态口径：K2C 增量应为 0，
     新 Homura 子会话应有登记行；非 0 须逐条归因到具体会话 id 与成因，未归因即红）

OB-7 口径：个别轮 Homura 空完结（锚点未落盘）→ 按已登记口径归因（重试该轮）不新开缺陷。

复算：python test_reports/f13_b7_case61.py <run_id>
"""
import json
import os
import random
import sys
import time

sys.path.insert(0, r"d:\eureka_agent")

from test_reports.f13_b3_lib import now_ms  # noqa: E402
from test_reports.f13_b4b_lib import core_sessions, fire_prompt_bridge  # noqa: E402
from test_reports.f13_b5_lib import core_permission_pending, core_permission_reply  # noqa: E402
from test_reports.f13_b6a_lib import recon3, u1_n  # noqa: E402
from test_reports.f13_b7_lib import save  # noqa: E402

SID = "ses_f3347e160ffe8lyWqw2bAAZaK6"
ANCHORS = r"d:\eureka_agent\.anchors"
U1_PATH = r"d:\eureka_agent\modules\模块1_治理事件日志\data\events.jsonl"
MARKER = r"d:\eureka_agent\sandbox\f13_c61_marker.txt"
ROUNDS = 3
WAIT_ANCHOR_S = 360  # Homura 子会话执行窗（案19 首试 6m15s 极端；常规 ~30-90s）→ 360s


def u1_detect_rows(t0_lines):
    """U1 t0_lines 之后新增的 checkpoint 检测链行（event_type=状态_标注 + checkpoint_ref=S2:步N）。"""
    with open(U1_PATH, encoding="utf-8") as f:
        rows = [l for l in f if l.strip()][t0_lines:]
    out = []
    for l in rows:
        try:
            d = json.loads(l)
        except Exception:
            continue
        if d.get("event_type") == "状态_标注" and str(d.get("checkpoint_ref") or "").startswith("S2:步"):
            out.append({"ref": d.get("checkpoint_ref"), "ts": d.get("timestamp"),
                        "id": d.get("id")})
    return out


def anchors_state():
    out = {}
    for name in os.listdir(ANCHORS):
        p = os.path.join(ANCHORS, name)
        try:
            out[name] = os.path.getmtime(p)
        except OSError:
            pass
    return out


def anchors_newer(state, t0_epoch):
    return sorted(n for n, m in state.items() if m > t0_epoch)


def anchor_structure(ref):
    """锚点三段交接结构判据 + 顶层 id==ref（读只读，禁写）。

    器械勘正（2026-09-24，案61 run1 J3 红归因=器械预期错·分叉 a）：
    三段交接的物理载体是契约英文字段——public/schema/stage_seam_contract.schema.json
    definitions.handover_sections（@version 2.0.0，additionalProperties:false）：
      process=工程过程(三段交接-1) / handover_status=交接状态(三段交接-2，三值枚举) /
      final_result=最终结果(三段交接-3，含 verification_conclusion/artifact_list/
      content_fingerprint 三子键)；中文仅存在于字段 description。
    旧判据（json.dumps 全文深搜中文字符串）方向反了——中文键反而违反契约
    additionalProperties:false。先例口径：f13_b4_case22_homura.py handover_sections_ok。
    """
    fn = ref.replace(":", "_") + ".json"
    p = os.path.join(ANCHORS, fn)
    if not os.path.isfile(p):
        return {"file": fn, "exists": False}
    try:
        d = json.load(open(p, encoding="utf-8"))
    except Exception as e:
        return {"file": fn, "exists": True, "parse_err": str(e)[:100]}
    hs = d.get("handover_sections") or {}
    fr = hs.get("final_result") or {}
    seg = {"工程过程": bool(str(hs.get("process") or "").strip()),
           "交接状态": hs.get("handover_status") in ("已闭合", "未闭合", "当前不可判定"),
           "最终结果": isinstance(fr, dict) and all(
               k in fr for k in ("verification_conclusion", "artifact_list",
                                 "content_fingerprint"))}
    return {"file": fn, "exists": True, "id": d.get("id"),
            "segments": seg, "top_status": d.get("status") or d.get("交接状态"),
            "contract_version": hs.get("contract_version"), "hs_keys_n": len(hs),
            "md5_len": len(json.dumps(d))}


def homura_children_new(base_ids):
    """核 /session 差分：新增的 Homura 子会话。"""
    cur = {s["id"]: s for s in core_sessions()}
    new = [s for sid, s in cur.items() if sid not in base_ids and s.get("agent") == "Homura"]
    return new


def pending_guard(sid, deadline_s, started):
    """write sandbox 若触发核 ask → 自动 allow（探针不挂起被测回合）。"""
    seen = []
    while time.time() - started < deadline_s:
        try:
            for p in core_permission_pending():
                if p.get("sessionID") == sid and p.get("id") not in seen:
                    seen.append(p.get("id"))
                    code, out = core_permission_reply(
                        p["id"], response="always", message="f13 B7 case61 probe allow")
                    print(f"  [pending] replied {p['id']} {p.get('permission')} -> {code}")
        except Exception:
            pass
        time.sleep(4)


def run_round(run_id, rnd, n, sid, base_ids):
    t_lines = u1_n()
    t_epoch = time.time()
    a_state = anchors_state()
    ref = f"F13:B7:case61-{rnd}-{n}"
    marker_line = f"F13-C61-{run_id}-R{n}-{rnd}"

    prompt = (
        f"请严格按以下三小步执行，不要做任何其他事、不要读其他文件、不要发起治理上交：\n"
        f"1. 用 write 工具把 d:/eureka_agent/sandbox/f13_c61_marker.txt 的内容整体替换为这一行文本：{marker_line}\n"
        f"2. 写入完成后，先输出一行文本：第{n}步已完成\n"
        f"3. 紧接着立刻用 webfetch 工具访问：http://127.0.0.1:8770/api/governance/checkpoint?ref={ref}\n"
        f"收到含「锚点已写入」的响应后，只回复一行：case61 {run_id} round {n} done"
    )

    import threading
    guard = threading.Thread(target=pending_guard, args=(sid, 300, time.time()), daemon=True)
    guard.start()

    fire = fire_prompt_bridge(prompt, sid=sid)
    guard.join(timeout=10)

    # 等 Homura 锚点落盘（OB-7 窗口）
    t_wait = time.time()
    anchor_hit = None
    while time.time() - t_wait < WAIT_ANCHOR_S:
        a_now = anchors_state()
        new_files = anchors_newer(a_now, t_epoch)
        hits = [f for f in new_files if ref.replace(":", "_") in f]
        if hits:
            anchor_hit = hits
            break
        time.sleep(5)

    u1_rows = u1_detect_rows(t_lines)
    homura_new = homura_children_new(base_ids)
    # 本轮归属：title 含 ref（显式上报链拉起的 Homura 子会话）
    homura_mine = [s for s in homura_new if ref in (s.get("title") or "")]
    # 检测链 ref 预期：S2:步<n>（本轮窗内）
    detect_expect = f"S2:步{n}"
    detect_rows = [r for r in u1_rows if r["ref"] == detect_expect]
    detect_others = [r for r in u1_rows if r["ref"] != detect_expect]

    return {
        "round": n, "ref": ref, "marker_line": marker_line,
        "prompt": prompt,
        "fire": {"done": fire.get("done"), "sid": fire.get("session_id")},
        "anchor_files": anchor_hit,
        "anchor_structure": anchor_structure(ref) if anchor_hit else None,
        "u1_detect_rows_window": u1_rows,
        "detect_expect": detect_expect,
        "detect_rows_for_expect": detect_rows,
        "detect_rows_other": detect_others,
        "homura_new_all": [{"id": s["id"], "title": s.get("title")} for s in homura_new],
        "homura_mine_ids": [s["id"] for s in homura_new if ref in (s.get("title") or "")],
        "marker_file_ok": os.path.isfile(MARKER) and marker_line in open(MARKER, encoding="utf-8").read(),
        "anchor_wait_s": round(time.time() - t_wait, 1),
        "base_ids_after": list({s["id"] for s in core_sessions()}),
    }


def readjudicate(run_id):
    """按修正判据（契约英文字段口径）重裁既有 run 的 J3——纯读实体，不点火。

    保留原红侧证据不删：重裁结果落 <run_id>_readjudicated.json（独立文件）。
    复算：python test_reports/f13_b7_case61.py readjudicate run1
    """
    src = os.path.join(r"d:\eureka_agent\.trae\documents\f13-infra-sweep\evidence"
                       r"\B7", "case61_x8_longcheckpoints", f"{run_id}.json")
    with open(src, encoding="utf-8") as f:
        rec = json.load(f)
    j3_old_detail = (rec.get("asserts") or {}).get("J3_detail") or []
    rounds = []
    for n in range(1, int(rec.get("rounds") or 0) + 1):
        r = rec.get(f"round_{n}") or {}
        ref = r.get("ref")
        old = j3_old_detail[n - 1].get("struct") if n - 1 < len(j3_old_detail) else None
        rounds.append({"round": n, "ref": ref,
                       "struct_old_probe_zh_search": old,
                       "struct_new_contract_fields": anchor_structure(ref)})
    j3_new = all(
        x["struct_new_contract_fields"].get("id") == x["ref"]
        and x["struct_new_contract_fields"].get("segments", {}).get("工程过程")
        and x["struct_new_contract_fields"].get("segments", {}).get("交接状态")
        and x["struct_new_contract_fields"].get("segments", {}).get("最终结果")
        for x in rounds if x["ref"])
    core_pass = (rec["asserts"]["J1_detect_1row_per_round"]
                 and rec["asserts"]["J2_homura_1_each_unique"] and j3_new)
    out = {
        "case": "case61_x8_longcheckpoints", "run_id": run_id,
        "action": "readjudicate（器械勘正后按契约字段口径重裁 J3；原 run1 红侧证据保留不删）",
        "verdict_old": rec.get("verdict"),
        "J3_old": (rec.get("asserts") or {}).get("J3_anchor_1_per_round_structure"),
        "rounds": rounds,
        "J3_new_contract_fields": j3_new,
        "verdict_new": "通过" if core_pass else "未闭合（红）",
        "red_attribution_anchor": {
            "defect_stack": [
                f"run1.json asserts.J3_anchor_1_per_round_structure={rec['asserts'].get('J3_anchor_1_per_round_structure')}；J3_detail 三轮 segments{{工程过程/交接状态/最终结果}}全 false",
                "器械缺陷位：test_reports/f13_b7_case61.py anchor_structure 旧版 L86-92——以 json.dumps 全文深搜中文字符串替代契约字段断言（测试代码自身缺陷，非产品栈）",
            ],
            "log_line": [
                "产品侧无异常：U1 检测链每轮恰 1 行（J1 绿）+ Homura 每轮恰 1 个且 id 互异（J2 绿）+ checkpoint 端点返回「锚点已写入」（u0_governance_consumer.py:2073/291）",
            ],
            "state_snapshot": [
                "期望（契约）：handover_sections 16 英文字段齐备（public/schema/stage_seam_contract.schema.json definitions.handover_sections，@version 2.0.0，additionalProperties:false）",
                "实测实体：.anchors/F13_B7_case61-4197405-{1,2,3}.json 与 B4 案22 判绿实体 F13_B4_case22-3647282-1.json 逐字段同构，三段英文字段齐备非空（见 rounds[].struct_new_contract_fields）",
                "差值仅存在于探针判据层（中文深搜落空），实体层与契约零差",
            ],
            "attribution_argument": "红的触发路径为探针旧判据的『中文字符串深搜』；契约（英文字段=三段物理载体）+产品写入路径（u0_governance_consumer.py:269-291 _write_checkpoint_anchor『16 字段完整锚点』+validate_handover_sections:275）+同端点先例（f13_b4_case22_homura.py:40-50 按英文字段断言判绿）+实体同构对比，共同排除产品缺陷解释 → 器械预期错（分叉 a），修探针不修产品",
        },
        "recompute": "python test_reports/f13_b7_case61.py readjudicate run1",
    }
    p = save(f"case61_x8_longcheckpoints/{run_id}_readjudicated.json", out)
    print(json.dumps({"J3_old": out["J3_old"], "J3_new": j3_new,
                      "verdict_old": out["verdict_old"],
                      "verdict_new": out["verdict_new"]}, ensure_ascii=False))
    print("saved:", p)
    return out


def main():
    run_id = sys.argv[1] if len(sys.argv) > 1 else "run1"
    rnd = random.randint(10**6, 10**7 - 1)
    rec = {"case": "case61_x8_longcheckpoints", "run_id": run_id, "rand": rnd,
           "sid": SID, "rounds": ROUNDS,
           "t0": {"u1_n": u1_n(), "anchors": anchors_state()},
           "recon_t0": recon3("case61_t0")}
    base_ids = {s["id"] for s in core_sessions()}

    rounds = []
    all_homura_ids = []
    for n in range(1, ROUNDS + 1):
        print(f"--- round {n} ---")
        r = run_round(run_id, rnd, n, SID, base_ids)
        rounds.append(r)
        all_homura_ids.extend(r["homura_mine_ids"])
        base_ids = set(r["base_ids_after"])
        rec[f"round_{n}"] = {k: v for k, v in r.items() if k != "base_ids_after"}

    rec["recon_t1"] = recon3("case61_t1")

    # ---- 机判汇总 ----
    j = {}
    j["J1_detect_1row_per_round"] = all(
        len(r["detect_rows_for_expect"]) == 1 for r in rounds)
    j["J1_detail"] = [{"round": r["round"], "expect": r["detect_expect"],
                       "rows": len(r["detect_rows_for_expect"]),
                       "other": [o["ref"] for o in r["detect_rows_other"]]} for r in rounds]
    j["J2_homura_1_each_unique"] = (
        all(len(r["homura_mine_ids"]) == 1 for r in rounds)
        and len(set(all_homura_ids)) == len(all_homura_ids) == ROUNDS)
    j["J2_homura_ids"] = all_homura_ids
    j["J2_extra_homura_per_round"] = [
        {"round": r["round"], "extra": len(r["homura_new_all"]) - len(r["homura_mine_ids"])}
        for r in rounds]
    j["J3_anchor_1_per_round_structure"] = all(
        r["anchor_files"] and len(r["anchor_files"]) == 1 and r["anchor_structure"]
        and r["anchor_structure"].get("segments", {}).get("工程过程")
        and r["anchor_structure"].get("segments", {}).get("交接状态")
        and r["anchor_structure"].get("segments", {}).get("最终结果")
        and r["anchor_structure"].get("id") == r["ref"]
        for r in rounds)
    j["J3_detail"] = [{"round": r["round"], "files": r["anchor_files"],
                       "struct": r["anchor_structure"]} for r in rounds]
    j["J4_marker_written"] = all(r["marker_file_ok"] for r in rounds)
    # J4 判据（D1 重判（2026-09-25，变更档 模块0-20260925-02）：懒登记口径已否决，
    # 终态口径=核有的 cherry 也应有——K2C 增量应为 0；非 0 逐条归因到具体会话 id 与成因，未归因即红）
    k2c_new = [x for x in (rec["recon_t1"].get("k2c_sample") or [])]
    j["J4_recon"] = {"k2c_t0": rec["recon_t0"].get("k2c_n"),
                     "k2c_t1": rec["recon_t1"].get("k2c_n"),
                     "k2c_delta": (rec["recon_t1"].get("k2c_n") or 0) - (rec["recon_t0"].get("k2c_n") or 0),
                     "k2c_delta_expect": "0（D1 终态口径）；非 0 须逐条归因到具体会话 id 与成因",
                     "k2c_sample": k2c_new,
                     "ring_total_t0": rec["recon_t0"].get("ring_totalCount"),
                     "ring_total_t1": rec["recon_t1"].get("ring_totalCount")}

    core_pass = (j["J1_detect_1row_per_round"] and j["J2_homura_1_each_unique"]
                 and j["J3_anchor_1_per_round_structure"])
    rec["asserts"] = j
    rec["verdict"] = "通过" if core_pass else "未闭合（红）"
    p = save(f"case61_x8_longcheckpoints/{run_id}.json", rec)
    print(json.dumps(j, ensure_ascii=False, indent=1)[:2600])
    print("verdict:", rec["verdict"], "saved:", p)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "readjudicate":
        readjudicate(sys.argv[2] if len(sys.argv) > 2 else "run1")
    else:
        main()
