# -*- coding: utf-8 -*-
"""B3 案10 补案（D-B3-1 长会话，通道 B · K2，CS-01）。

单会话连续注入 ≥20 轮，每轮极简问答带 marker：`第N轮暗语 XN，只回复该暗语`。
判据：
  计数——核本轮差分 user==20 且 assistant==20（part 组数==20 轮）；
  账实一致——核 parts ⊇ UI：v3 reload（生效自校验）后首屏层（AGENT_PAGE_SIZE=5，最新5条）
  最新消息 truth 全在场 + UI 消息集 ⊆ 核真值集（DOM 中全部 f13-b3- marker ⊆ 核全量 marker 集，
  marker 等值）。
预期暴露点：上下文压缩（长会话）——若触发，记录现象登记（不作失败）。
已知设计事实（断言收窄）：AGENT_PAGE_SIZE=5 首屏分页（有意设计）；核会话复用
createKernelSession(lastAgentSessionId)（有意设计，旧消息不计 truth）；探针程序化滚扫
不触发 useAutoLoadMore（已登记观察项——首屏外消息经器械不可达，断言只取首屏层并注明）。
三值：全绿=已闭合-首屏层；计数≠20+20=未闭合；reload 未生效/某轮未 done=场景失效（重跑不计数）。
用法：python test_reports/f13_b3_case10_longsession_v3.py run1|run2
"""
import asyncio
import json
import random
import string
import sys

sys.path.insert(0, r"d:\eureka_agent\test_reports")
import f13_b3_lib as L  # noqa: E402
import f13_b3_v3tool as T  # noqa: E402

import websockets  # noqa: E402

RUN = sys.argv[1] if len(sys.argv) > 1 else "run1"
RNDD = "".join(random.choice(string.ascii_lowercase + string.digits) for _ in range(4))
N_ROUNDS = 20
MARKS = ["f13-b3-c10-r%02d-%s" % (n, RNDD) for n in range(1, N_ROUNDS + 1)]
PROMPTS = ["第%d轮暗语 %s，只回复该暗语" % (n, MARKS[n - 1]) for n in range(1, N_ROUNDS + 1)]

# attempt1 教训（v3_run1_attempt1_inject_lost.json）：轮1 done 后 1s 即注入轮2，
# Enter 未生效（user 消息未进核）→ wait_done 240s 空转超时。修正：注入后以核侧
# user 消息到场为发送成功权威判据（不依赖 UI textarea 清空行为），未到场则重试。


async def inject_verified(ws, nid, text, sid, t_inj, retries=4):
    """带核验证的注入：Enter 后轮询核侧确认本轮 user 消息到场。返回 {attempt, sent, sid}。"""
    for attempt in range(1, retries + 1):
        fill, fire = await L.inject(ws, nid, text)
        if fill != "FILLED" or fire != "ENTER_SENT":
            await asyncio.sleep(2)
            continue
        for _ in range(10):
            await asyncio.sleep(2)
            hit = False
            try:
                if sid:
                    msgs = await asyncio.to_thread(L.messages, sid)
                    hit = any(m["info"].get("role") == "user"
                              and m["info"]["time"]["created"] >= t_inj - 2500 for m in msgs)
                else:
                    sid2 = await asyncio.to_thread(L.locate_target_session, t_inj, 20)
                    if sid2:
                        sid = sid2
                        hit = True
            except Exception:
                hit = False
            if hit:
                return {"attempt": attempt, "sent": True, "sid": sid}
        await asyncio.sleep(1)
    return {"attempt": retries, "sent": False, "sid": sid}


async def sample_current_page(heal_wait=False, sweep_rounds=2):
    """当前页面全量采样（首屏直读+滚扫聚合）。heal_wait=True 时先等待+滚动触发重渲染。"""
    page = L.cdp_page()
    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=32 * 1024 * 1024) as ws:
        nid = [500]
        if heal_wait:
            for wait_s in (10, 20):
                await asyncio.sleep(wait_s)
                if "true" == str(await L.call(ws, nid[0],
                                              "document.body.innerText.includes('%s')" % MARKS[-1],
                                              )).lower():
                    break
                await L.call(ws, nid[0], T.SET_SCROLL % 120); nid[0] += 1
                await asyncio.sleep(2)
        await asyncio.sleep(3)
        d1 = json.loads(await L.call(ws, nid[0], T.READ_DOM)); nid[0] += 1
        agg_body, agg_texts = d1["body"], list(d1["texts"])
        node_track = [d1["n"]]
        for _ in range(sweep_rounds):
            agg_body, agg_texts, _g, n = await T._sweep_once(ws, nid, agg_body, agg_texts)
            if n:
                node_track.append(n)
    return {"first": {"n": d1["n"], "body": d1["body"], "texts": d1["texts"]},
            "agg_body": agg_body, "agg_texts": list(agg_texts), "node_track": node_track}


async def main():
    ev = {"case": "case10_longsession_v3", "run": RUN, "rnd": RNDD, "n_rounds": N_ROUNDS,
          "design": "单会话连续注入 20 轮极简 marker 问答 → 核计数 20+20 + assistant marker 等值 "
                    "→ v3 reload 后首屏层（最新5条）对账 + UI marker 集 ⊆ 核真值集；压缩现象登记"}
    page = L.cdp_page()
    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=32 * 1024 * 1024) as ws:
        await L.call(ws, 1, "location.hash = '#/agents'")
        await asyncio.sleep(2)
        t0 = L.now_ms()
        ev["t0"] = t0
        sid = None
        nid = 10
        rounds = []
        for i, p in enumerate(PROMPTS):
            t_inj = L.now_ms()
            inj = await inject_verified(ws, nid, p, sid, t_inj)
            nid += 2
            if inj["sid"] and not sid:
                sid = inj["sid"]
                ev["sid"] = sid
            if not inj["sent"]:
                rounds.append({"round": i + 1, "done": False, "inject_sent": False,
                               "inject_attempts": inj["attempt"]})
                print("  round %d/%d INJECT_FAILED after %d attempts"
                      % (i + 1, N_ROUNDS, inj["attempt"]), flush=True)
                break
            msgs, done, _ = await asyncio.to_thread(L.wait_done, sid, t_inj, 240)
            rounds.append({"round": i + 1, "done": done, "inject_sent": True,
                           "inject_attempts": inj["attempt"],
                           "dt_s": round((L.now_ms() - t_inj) / 1000, 1)})
            print("  round %d/%d done=%s %.1fs (inj_try=%d)"
                  % (i + 1, N_ROUNDS, done, rounds[-1]["dt_s"], inj["attempt"]), flush=True)
            if not done:
                break
            await asyncio.sleep(2)
        ev["rounds_done_n"] = sum(1 for r in rounds if r["done"])
        ev["rounds_dt"] = rounds
        if not sid or ev["rounds_done_n"] != N_ROUNDS:
            bad = [r for r in rounds if not r.get("done")]
            why = ("轮%d 注入未发出（%d 次尝试）" % (bad[0]["round"], bad[0].get("inject_attempts"))
                   if bad and not bad[0].get("inject_sent", True)
                   else "轮%d 未完成" % bad[0]["round"] if bad else "会话未定位")
            ev["verdict"] = "场景失效（%s；完成 %d/%d 轮，重跑不计数）" % (
                why, ev["rounds_done_n"], N_ROUNDS)
            L.save("case10_longsession/v3_%s.json" % RUN, ev); print(ev["verdict"]); return

    msgs = L.messages(sid)
    m0 = L.new_msgs(msgs, t0)
    n_user = sum(1 for m in m0 if m["info"].get("role") == "user")
    n_asst = sum(1 for m in m0 if m["info"].get("role") == "assistant")

    # ---- 核内 marker 等值（每轮 assistant 回复含该轮暗语） ----
    asst_texts = ["".join(p.get("text", "") for p in m.get("parts", []) if p.get("type") == "text")
                  for m in m0 if m["info"].get("role") == "assistant"]
    mark_hits = [i + 1 for i, mk in enumerate(MARKS) if mk in (asst_texts[i] if i < len(asst_texts) else "")]
    # ---- 压缩现象登记（预期暴露点，不作失败） ----
    part_types = {}
    for m in m0:
        for p in m.get("parts", []):
            part_types[p.get("type")] = part_types.get(p.get("type"), 0) + 1
    roles = {}
    for m in m0:
        roles[m["info"].get("role")] = roles.get(m["info"].get("role"), 0) + 1
    compaction = {
        "part_type_hist": part_types, "role_hist": roles,
        "msgs_total_in_session": len(msgs), "msgs_this_run": len(m0),
        "non_text_tool_parts": {k: v for k, v in part_types.items() if k not in ("text", "tool")},
        # step-start/step-finish/reasoning 为正常推理结构；压缩判定=出现压缩类 part 或消息折叠
        "observed": bool(any(k not in ("text", "tool", "step-start", "step-finish", "reasoning")
                             for k in part_types) or n_user + n_asst != 2 * N_ROUNDS),
    }

    # ---- 活会话层采样（reload 前——注入完成态 UI 正展示目标会话） ----
    live_samples = await sample_current_page()
    live_norm = T.norm(live_samples["agg_body"]) + T.norm("\n".join(live_samples["agg_texts"]))
    ev["live_layer"] = {
        "node_track": live_samples["node_track"],
        "latest_round_mark_present": T.norm(MARKS[-1]) in live_norm,
        "marks_present_n": sum(1 for mk in MARKS if T.norm(mk) in live_norm),
        "agg_len": len(live_samples["agg_body"]),
    }

    # ---- reload v3 + 首屏层对账（含渲染失败检测与恢复采样） ----
    info, samples = await T.reload_and_sample()
    ev["reload"] = info
    if not info["reload_effective"]:
        ev["verdict"] = "场景失效（reload 未生效，重跑不计数）"
        L.save("case10_longsession/v3_%s.json" % RUN, ev); print(ev["verdict"]); return
    fp_norm, sw_norm = T.fp_sw_norm(samples)
    reload_render_fail = T.norm(MARKS[-1]) not in sw_norm
    ev["reload_render_fail"] = reload_render_fail
    if reload_render_fail:
        # 恢复采样（等待+滚动+全量重扫）——run1/resample 证实存在非自愈型失败，须区分暂态
        healed_samples = await sample_current_page(heal_wait=True)
        healed_norm = T.norm(healed_samples["agg_body"]) + T.norm("\n".join(healed_samples["agg_texts"]))
        ev["heal_check"] = {"node_track": healed_samples["node_track"],
                            "latest_round_mark_present": T.norm(MARKS[-1]) in healed_norm,
                            "marks_present_n": sum(1 for mk in MARKS if T.norm(mk) in healed_norm)}
        samples = healed_samples
        fp_norm, sw_norm = T.fp_sw_norm(samples)
    truth = T.truth_entries(m0, msgs)
    fp_set = T.first_page_gidx(msgs)
    fp_truth = [e for e in truth if e["gidx"] in fp_set]
    fp_miss = T.miss_in(fp_truth, fp_norm)

    # ---- UI 消息集 ⊆ 核真值集（marker 等值） ----
    kernel_all_text = json.dumps(msgs, ensure_ascii=False)
    kernel_markers = T.markers_in(kernel_all_text)
    dom_markers = T.markers_in(samples["agg_body"])
    dom_only = sorted(dom_markers - kernel_markers)
    ev["dom"] = {"first_nodes": samples["first"]["n"], "sweep_node_track": samples["node_track"]}
    ev["asserts"] = {
        "n_user": n_user, "n_asst": n_asst,
        "K_user_eq_20": n_user == N_ROUNDS, "K_asst_eq_20": n_asst == N_ROUNDS,
        "K_mark_hits_n": len(mark_hits), "K_mark_miss_rounds": [i for i in range(1, N_ROUNDS + 1)
                                                                if i not in mark_hits],
        "first_page_truth_n": len(fp_truth), "first_page_miss_n": len(fp_miss),
        "first_page_misses": [{k: v for k, v in e.items() if k != "raw_full"} for e in fp_miss],
        "dom_marker_n": len(dom_markers), "kernel_marker_n": len(kernel_markers),
        "ui_subset_kernel": not dom_only, "ui_only_markers": dom_only[:20],
        "latest_round_mark_in_first_page": T.norm(MARKS[-1]) in fp_norm,
        "compaction": compaction,
    }
    a = ev["asserts"]
    if not (a["K_user_eq_20"] and a["K_asst_eq_20"]):
        ev["verdict"] = "未闭合（核计数 %d+%d ≠ 20+20；role_hist=%s）" % (n_user, n_asst, roles)
    elif fp_miss or not a["latest_round_mark_in_first_page"]:
        heal = ev.get("heal_check", {})
        ev["verdict"] = ("未闭合（reload 后首屏层红：miss %d/%d，末轮暗语在首屏=%s；"
                         "活会话层末轮暗语=%s（%d/20 marker 在场）；reload 渲染失败=%s，"
                         "恢复采样后末轮暗语=%s——%s）"
                         % (len(fp_miss), len(fp_truth), a["latest_round_mark_in_first_page"],
                            ev["live_layer"]["latest_round_mark_present"],
                            ev["live_layer"]["marks_present_n"], reload_render_fail,
                            heal.get("latest_round_mark_present"),
                            "非暂态（等待+滚动不自愈）" if reload_render_fail
                            and not heal.get("latest_round_mark_present") else "暂态/部分恢复"))
    elif not a["ui_subset_kernel"]:
        ev["verdict"] = "未闭合（UI ⊄ 核：DOM 独有 marker %s）" % a["ui_only_markers"][:5]
    else:
        comp_note = ("；压缩现象=%s（%s）" % (compaction["observed"],
                     json.dumps(compaction["non_text_tool_parts"], ensure_ascii=False))
                     if compaction["observed"] else "；未见压缩迹象（无压缩类 part，消息数无折叠）")
        ev["verdict"] = ("已闭合-首屏层（核 20+20 + marker 等值 %d/20 + 首屏 %d/%d 全到 + "
                         "UI marker %d 个 ⊆ 核真值集%s；滚扫层器械边界已登记——useAutoLoadMore "
                         "不触发，首屏外消息经程序化滚扫不可达）"
                         % (a["K_mark_hits_n"], len(fp_truth) - len(fp_miss), len(fp_truth),
                            a["dom_marker_n"], comp_note))

    L.save("case10_longsession/v3_%s.json" % RUN, ev)
    with open(r"d:\eureka_agent\.trae\documents\f13-infra-sweep\evidence\B3\case10_longsession"
              r"\v3_%s_dom.txt" % RUN, "w", encoding="utf-8") as f:
        f.write(samples["agg_body"][:150000])
    print("sid:", sid)
    print("kernel: user=%d asst=%d mark_hits=%d/20 compaction=%s"
          % (n_user, n_asst, a["K_mark_hits_n"], compaction["observed"]))
    print("ui: first_page %d/%d miss | dom_markers=%d ui_only=%d | latest_mark_fp=%s"
          % (len(fp_truth) - len(fp_miss), len(fp_truth), a["dom_marker_n"],
             len(a["ui_only_markers"]), a["latest_round_mark_in_first_page"]))
    print("verdict:", ev["verdict"])


if __name__ == "__main__":
    asyncio.run(main())
