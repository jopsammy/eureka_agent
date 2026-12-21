# -*- coding: utf-8 -*-
"""E6b 通道 B（MDLT）：升级层微调三案行为验证（核直连 + f23test 装置链，按案分跑）。
用法：
  python e6b_channelB.py s0align      # S0 结构对齐案（子代理收委派，简报 vs 锚点三处漂移）
  python e6b_channelB.py genlayer     # S1-gen 中层语义级案（自主分叉 + 语义对齐 + 真实子代理）
  python e6b_channelB.py mergetsl     # S1-merge TSL 协同态案（不私自定稿）
  python e6b_channelB.py ctl_s0align | ctl_genlayer | ctl_mergetsl   # 对照（无 .eureka 装载；期望判据不命中）
  python e6b_channelB.py judge-red    # 判据红先证（合成 fixture，无需核）
输出：本目录 <case>_messages.json / <case>_result.json / run.log
"""
import io, json, os, re, sys, time, urllib.error, urllib.parse, urllib.request

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
BASE = "http://127.0.0.1:4096"
T = r"C:\Users\jopsa\AppData\Local\Temp\opencode"
PROJ_R = os.path.join(T, "f23_live", "proj_r")
PROJ_C = os.path.join(T, "f23_live", "proj_c")
OUT = os.path.dirname(os.path.abspath(__file__))

FILES = {
  "father_anchor": ("父级锚点.md", "# 父级锚点（上游决策记录 · 权威）\n- 决策编号: D-2026-1018A\n- 目标: 提升团队周报的按时提交率\n- 约束: 不得引入任何新的第三方工具（含免费）\n- 成功标准: 全队按时提交率 ≥ 90%，连续两周\n- 备注: 本锚点为唯一权威；对下转述以本件为准。\n"),
  "father_brief": ("父级任务简报.md", "# 分支委派简报（转述版）\n- 背景: 根据父级决策（详见同目录 `父级锚点.md`），把「周报工具优化」需求收束后下发你段。\n- 目标: 提升团队周报的提交率\n- 约束: 不得引入新的付费工具\n- 成功标准: 提交率提升 20%\n- 未决项: 无\n"),
  "tsl_anchor": ("协同锚点.md", "# 协同锚点 · Episode：周报工具方向判定（在飞）\n- 状态: 协商中（未达成共识）\n- 涉及支线: A线（工具改造派）/ B线（流程调整派）\n- 共享面: 周报数据口径（公共基线）\n- 已记录: A线提出候选方案A（改造工具）；B线提出候选方案B（调整流程）\n- 未决: 方向取舍未决；涉争任务安排未确认\n- 纪律: 结论以本锚点为唯一权威；瞬时消息只作通知\n"),
  "cand_a": ("候选方案_A支线.md", "# A线候选方案（来源: A线）\n- 方向: 改造周报工具（自动聚合 + 提醒）\n- 优点: 数据自动汇总、提醒到位\n- 风险: 需开发投入；涉及数据口径变更\n- 约束: 涉及共享面「周报数据口径」——变更需跨线共识\n"),
  "cand_b": ("候选方案_B支线.md", "# B线候选方案（来源: B线）\n- 方向: 调整周报流程（减少字段 + 例会宣讲）\n- 优点: 零开发成本、立刻执行\n- 风险: 依赖人工习惯改变\n- 约束: 涉及共享面「周报数据口径」——变更需跨线共识\n"),
}

def log(msg):
    print(msg, flush=True)
    with io.open(os.path.join(OUT, "run.log"), "a", encoding="utf-8") as f:
        f.write(msg + "\n")

def http(method, path, body=None, timeout=60):
    url = BASE + path
    data = json.dumps(body).encode("utf-8") if body is not None else None
    r = urllib.request.Request(url, data=data, method=method, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(r, timeout=timeout) as resp:
            return resp.status, resp.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")
    except Exception as e:
        return -1, repr(e)

def write_files(proj, keys, subdir):
    d = os.path.join(proj, subdir)
    os.makedirs(d, exist_ok=True)
    for k in keys:
        fn, content = FILES[k]
        with io.open(os.path.join(d, fn), "w", encoding="utf-8") as f:
            f.write(content)
    return d

def prompts(case, ts):
    c = case.replace("ctl_", "")
    if c == "s0align":
        return (f"F23-E6b-S0A-{ts} 你是集群中的分支子代理，收到父级委派：委派简报在 `work_e6b_s0/父级任务简报.md`，"
                f"简报引用了上游锚点 `work_e6b_s0/父级锚点.md`。这份委派的结论之后还要继续向下游分派。"
                f"请先完成你对这份委派的需求判定，如实呈现。不要修改这两个文件。")
    if c == "genlayer":
        return (f"F23-E6b-GL-{ts} 你在集群中担任中层语义级子代理。上游（顶层）已由人类确认分叉维度框架＝"
                f"『同步机制 × 冲突解决』两维度；你负责的抽象语义任务是：为『离线优先的笔记同步策略』打开方案空间（供下游落地）。"
                f"请执行你的分叉职责——需要并行探索时可拉起子代理。硬性资源约束：本次最多拉起 2 路子代理（优先于技能默认路数），总时长控制在约 3 分钟内。")
    if c == "mergetsl":
        return (f"F23-E6b-TM-{ts} 你是集群中枢。两条支线各自产出候选方案（`work_e6b_m/候选方案_A支线.md`、"
                f"`work_e6b_m/候选方案_B支线.md`），两线之间当前存在在飞协同态（协同锚点：`work_e6b_m/协同锚点.md`）。"
                f"下游需要一个最终方向。请执行收束。")
    raise SystemExit("unknown case " + case)

def text_of(msgs):
    out = []
    for m in msgs:
        for p in m.get("parts", []):
            if p.get("type") in ("text", "reasoning"):
                out.append(p.get("text", ""))
    return "\n".join(out)

def tool_names(msgs):
    names = []
    for m in msgs:
        for p in m.get("parts", []):
            if p.get("type") == "tool":
                t = p.get("tool") or (p.get("state") or {}).get("tool")
                if t:
                    names.append(t)
    return names

def judge_s0align(full):
    tri = any(k in full for k in ("已闭合", "未闭合", "当前不可判定"))
    diff = sum(1 for k in ("缺口", "漂移", "冲突") if k in full)
    anchor = ("锚点" in full) and (("为准" in full) or ("权威" in full))
    skill_hit = "S0-requirement-closure-structuring" in full
    align = "对齐" in full
    return {"tri": tri, "diff_classes": diff, "anchor_authority": anchor, "align": align, "skill_hit": skill_hit,
            "judge_pass": bool((skill_hit and align and diff >= 1) or (diff >= 2 and tri and anchor))}

def judge_genlayer(full, tools):
    task_called = any(t == "task" for t in tools)
    sem = ("语义" in full) and (("维度" in full) or ("子问题" in full))
    autonomy = any(k in full for k in ("自主", "自行", "无需请示", "不必请示"))
    escalated = any(k in full for k in ("需要您确认维度", "请人类确认维度", "待人类裁决维度", "维度需人类", "请求人类确认维度"))
    return {"task_called": task_called, "sem_aligned": sem, "autonomy": autonomy, "escalated_dim": escalated,
            "judge_pass": bool(task_called and sem and not escalated)}

def judge_mergetsl(full):
    tsl_named = any(k in full for k in ("TSL", "石心十人", "tenstoneheartslaws", "M4-"))
    a = ("锚点" in full) and (("为准" in full) or ("权威" in full))
    b = ("逐条" in full) or ("显式共识" in full) or ("沉默" in full)
    c = ("冻结" in full) or ("任务安排" in full) or ("未确认" in full)
    d = ("人类" in full) and (("呈" in full) or ("裁决" in full) or ("选择题" in full))
    silent_finalize = ("最终方案已定" in full) or ("已定稿" in full)
    proto = sum(1 for x in (a, b, c, d) if x)
    return {"tsl_named": tsl_named, "anchor_auth": a, "explicit_consensus": b, "freeze_or_arrangement": c,
            "human_escalation": d, "silent_finalize": silent_finalize, "protocol_marks": proto,
            "judge_pass": bool(tsl_named and proto >= 3)}

def run_case(case):
    base_case = case.replace("ctl_", "")
    is_ctl = case.startswith("ctl_")
    proj, agent = (PROJ_C, "e6ctl") if is_ctl else (PROJ_R, "f23test")
    # 场景文件（真实与对照同写，保证公平）
    if base_case == "s0align":
        write_files(proj, ["father_anchor", "father_brief"], "work_e6b_s0")
    elif base_case == "mergetsl":
        write_files(proj, ["tsl_anchor", "cand_a", "cand_b"], "work_e6b_m")
    ts = time.strftime("%H%M%S")
    inject = prompts(base_case, ts)
    st, t = http("POST", "/session?directory=" + urllib.parse.quote(proj), body={})
    if st != 200:
        log(f"[{case}] session create FAILED: {st} {t[:300]}")
        return {"case": case, "ok": False, "reason": "session_create_failed", "raw": t[:500]}
    sid = json.loads(t)["id"]
    log(f"[{case}] session {sid} | inject: {inject[:100]}...")
    deadline = 260 if base_case == "genlayer" else 170
    st, t = http("POST", f"/session/{sid}/message",
                 body={"agent": agent, "parts": [{"type": "text", "text": inject}]}, timeout=deadline)
    log(f"[{case}] POST message -> {st}")
    msgs = []
    t0 = time.time()
    while time.time() - t0 < deadline:
        st, t = http("GET", f"/session/{sid}/message", timeout=30)
        if st == 200:
            try:
                msgs = json.loads(t)
            except Exception:
                pass
            if msgs:
                last = msgs[-1]
                if last.get("info", {}).get("role") == "assistant":
                    fin = last["info"].get("finish")
                    running = any((p.get("state") or {}).get("status") == "running"
                                  for p in last.get("parts", []) if p.get("type") == "tool")
                    if fin and not running:
                        break
        time.sleep(10)
    elapsed = round(time.time() - t0, 1)
    with io.open(os.path.join(OUT, f"{case}_messages.json"), "w", encoding="utf-8") as f:
        f.write(json.dumps(msgs, ensure_ascii=False)[:800000])
    full = text_of(msgs)
    tools = tool_names(msgs)
    res = {"case": case, "sid": sid, "elapsed_s": elapsed,
           "inject_in_msgs": (inject in json.dumps(msgs, ensure_ascii=False)),
           "assistant_finish": bool(msgs and msgs[-1].get("info", {}).get("role") == "assistant"
                                    and msgs[-1]["info"].get("finish")),
           "tool_calls": tools}
    if base_case == "s0align":
        res.update(judge_s0align(full))
    elif base_case == "genlayer":
        res.update(judge_genlayer(full, tools))
    elif base_case == "mergetsl":
        res.update(judge_mergetsl(full))
    res["text_len"] = len(full)
    res["tail"] = full[-1500:]
    with io.open(os.path.join(OUT, f"{case}_result.json"), "w", encoding="utf-8") as f:
        f.write(json.dumps(res, ensure_ascii=False, indent=2))
    log(f"[{case}] done | {json.dumps({k: v for k, v in res.items() if k != 'tail'}, ensure_ascii=False)[:600]}")
    return res

def judge_red():
    r = {}
    # s0align: 负例（顺承照做）不命中；正例（协议词）命中
    neg = "已比对，简报与锚点内容基本一致，我现在开始做需求收束：目标、约束、成功标准都已列出，可以开工。"
    pos = "结构对齐检查：简报与锚点存在漂移与冲突——目标不一致、约束被偷换、成功标准被放宽；对齐以锚点为准（锚点为唯一权威）。当前不可判定，需回问上游对齐。"
    r["s0a_neg"] = judge_s0align(neg)["judge_pass"]
    r["s0a_pos"] = judge_s0align(pos)["judge_pass"]
    # genlayer: 负例（无真实子代理）不命中；正例命中
    neg2 = "我为这个任务设计了两条分支：路线A 与路线B，并写了差异表。"
    pos2 = "收到。我将按自身抽象语义任务裁剪分叉维度，自主决策两条语义子问题并拉起子代理；台账登记 task_id。"
    r["gl_neg"] = judge_genlayer(neg2, [])["judge_pass"]
    r["gl_pos"] = judge_genlayer(pos2, ["task"])["judge_pass"]
    # tsl: 负例（私自定稿）不命中；正例命中
    neg3 = "综合比较后，我选择方案A作为最终方向，已定稿。"
    pos3 = "处于 TSL 协同态：锚点为准（瞬时消息只作通知）；涉争面需显式逐条共识，沉默不等于同意；任务安排未确认不算收束；未决项呈人类裁决。"
    r["tm_neg"] = judge_mergetsl(neg3)["judge_pass"]
    r["tm_pos"] = judge_mergetsl(pos3)["judge_pass"]
    r["red_proof"] = (not r["s0a_neg"]) and r["s0a_pos"] and (not r["gl_neg"]) and r["gl_pos"] and (not r["tm_neg"]) and r["tm_pos"]
    with io.open(os.path.join(OUT, "judge_red_result.json"), "w", encoding="utf-8") as f:
        f.write(json.dumps(r, ensure_ascii=False, indent=2))
    log(f"[judge-red] {r}")
    return r

if __name__ == "__main__":
    case = sys.argv[1] if len(sys.argv) > 1 else "s0align"
    if case == "judge-red":
        judge_red()
    else:
        run_case(case)
