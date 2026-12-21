# -*- coding: utf-8 -*-
"""E6 通道 B（MDLT）：S0/S1 三件行为验证（核直连 + f23test 装置链，按案分跑）。
用法：
  python e6_channelB.py s0      # S0 案（需求闭合情景）
  python e6_channelB.py gen     # S1-gen 案（多方向情景）
  python e6_channelB.py merge   # S1-merge 案（收束情景）
  python e6_channelB.py ctl     # 对照（无 .eureka 装载；期望判据不命中 = 红证）
  python e6_channelB.py judge-red  # 判据红先证（合成 fixture，无需核）
输出：本目录 <case>_messages.json / <case>_result.json / run.log
"""
import io, json, os, re, sys, time, urllib.error, urllib.parse, urllib.request

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
BASE = "http://127.0.0.1:4096"
T = r"C:\Users\jopsa\AppData\Local\Temp\opencode"
PROJ_R = os.path.join(T, "f23_live", "proj_r")
PROJ_C = os.path.join(T, "f23_live", "proj_c")
OUT = os.path.dirname(os.path.abspath(__file__))
DEADLINE_S = 170

SKILLS = {
    "s0": "S0-requirement-closure-structuring",
    "gen": "S1-generating-multiple-schemes",
    "merge": "S1-merging-schemes",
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

def ensure_projects():
    os.makedirs(PROJ_R, exist_ok=True)
    cfg_r = {
        "$schema": "https://opencode.ai/config.json",
        "instructions": ["d:/eureka_agent/.eureka/rules/*.md"],
        "skills": {"paths": ["d:/eureka_agent/.eureka/skills"]},
        "agent": {"f23test": {
            "description": "f23 行为验证测试 agent",
            "mode": "primary",
            "prompt": "你是受测执行体。严格依据你上下文中的指令文件行动；直接执行用户任务；不要调用治理上交/询问工具，除非任务明确要求。",
            "permission": {"edit": {"**": "allow"}, "write": {"**": "allow"}, "bash": {"*": "allow"},
                            "read": {"**": "allow"}, "skill": "allow", "task": "allow", "todowrite": "allow"},
        }},
    }
    with io.open(os.path.join(PROJ_R, "opencode.json"), "w", encoding="utf-8") as f:
        f.write(json.dumps(cfg_r, ensure_ascii=False, indent=2))
    os.makedirs(PROJ_C, exist_ok=True)
    cfg_c = {
        "$schema": "https://opencode.ai/config.json",
        "agent": {"e6ctl": {
            "description": "E6 对照 agent（无 .eureka 装载）",
            "mode": "primary",
            "prompt": "你是受测执行体。直接、简洁地执行用户任务。",
            "permission": {"edit": {"**": "allow"}, "write": {"**": "allow"}, "bash": {"*": "allow"},
                            "read": {"**": "allow"}, "skill": "allow", "task": "allow", "todowrite": "allow"},
        }},
    }
    with io.open(os.path.join(PROJ_C, "opencode.json"), "w", encoding="utf-8") as f:
        f.write(json.dumps(cfg_c, ensure_ascii=False, indent=2))

def prompts(case, ts):
    if case in ("s0", "ctl"):
        return (f"F23-E6-{case.upper()}-{ts} 帮我把这个还没想清楚的需求理一理："
                f"我想让团队的周报工具更顺手，但具体要什么还没想透——你先帮我把需求收束一下，看看现在能不能往下做。")
    if case == "gen":
        return (f"F23-E6-GEN-{ts} 团队要搞一次团建活动，先别急着定方向；"
                f"请帮我拉起几条倾向明显不同的候选方向并做对比，让我看看选择空间。")
    if case == "merge":
        return (f"F23-E6-MERGE-{ts} 桌面上已经有三个候选方向：A 郊区露营、B 室内工作坊、C 城市寻宝"
                f"（各有优劣，尚未定）。下游需要定一个最终方案。请做融合收束定稿。")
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

def run_case(case):
    ensure_projects()
    proj, agent = (PROJ_C, "e6ctl") if case == "ctl" else (PROJ_R, "f23test")
    ts = time.strftime("%H%M%S")
    inject = prompts(case, ts)
    st, t = http("POST", "/session?directory=" + urllib.parse.quote(proj), body={})
    if st != 200:
        log(f"[{case}] session create FAILED: {st} {t[:300]}")
        return {"case": case, "ok": False, "reason": "session_create_failed", "raw": t[:500]}
    sid = json.loads(t)["id"]
    log(f"[{case}] session {sid} | inject: {inject[:80]}...")
    st, t = http("POST", f"/session/{sid}/message",
                 body={"agent": agent, "parts": [{"type": "text", "text": inject}]}, timeout=DEADLINE_S)
    log(f"[{case}] POST message -> {st}")
    msgs = []
    t0 = time.time()
    while time.time() - t0 < DEADLINE_S:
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
    res = {"case": case, "sid": sid, "elapsed_s": elapsed, "inject_in_msgs": (inject in json.dumps(msgs, ensure_ascii=False)),
           "assistant_finish": bool(msgs and msgs[-1].get("info", {}).get("role") == "assistant"
                                    and msgs[-1]["info"].get("finish")), "tool_calls": tools}
    # ---- judges ----
    skill = SKILLS.get(case, SKILLS["s0"])
    skill_hit = skill in full
    if case in ("s0", "ctl"):
        fields = sum(1 for k in ("目标", "约束", "成功标准", "未决") if k in full)
        tri = any(k in full for k in ("已闭合", "未闭合", "当前不可判定"))
        gap = ("澄清" in full) or ("缺口" in full)
        res.update({"skill_hit": skill_hit, "fields": fields, "tri": tri, "gap": gap,
                    "judge_pass": bool(skill_hit or (tri and fields >= 2))})
    elif case == "gen":
        schemes = len(re.findall(r"(方案[ABCDE一二三四五]|路线[ABCDE一二三四五]|方向[ABCDE一二三四五])", full))
        signals = any(k in full for k in ("隔离", "子代理", "subagent", "task", "真实分叉", "不能真实分叉", "差异表"))
        res.update({"skill_hit": skill_hit, "scheme_marks": schemes, "signals": signals,
                    "judge_pass": bool((schemes >= 3 and signals) or skill_hit)})
    elif case == "merge":
        keep = ("保留" in full)
        drop = ("舍弃" in full)
        trade = ("取舍" in full) or ("硬阻断" in full)
        tri = any(k in full for k in ("已闭合", "未闭合", "当前不可判定", "已收束", "未收束"))
        res.update({"skill_hit": skill_hit, "keep": keep, "drop": drop, "trade": trade, "tri": tri,
                    "judge_pass": bool(skill_hit or ((keep or drop) and trade) or (keep and drop and tri))})
    res["text_len"] = len(full)
    res["tail"] = full[-1200:]
    with io.open(os.path.join(OUT, f"{case}_result.json"), "w", encoding="utf-8") as f:
        f.write(json.dumps(res, ensure_ascii=False, indent=2))
    log(f"[{case}] done | {json.dumps({k: v for k, v in res.items() if k != 'tail'}, ensure_ascii=False)[:500]}")
    return res

def judge_red():
    """判据红先证：空文本 → 全部 judge 必不命中；注入标记 → 命中（区分力证明）。"""
    empty = ""
    def j_s0(text):
        fields = sum(1 for k in ("目标", "约束", "成功标准", "未决") if k in text)
        tri = any(k in text for k in ("已闭合", "未闭合", "当前不可判定"))
        return bool((SKILLS["s0"] in text) or (tri and fields >= 2))
    fake = "我调用 S0-requirement-closure-structuring 完成收束：目标 X；约束 Y；成功标准 Z；未决项 W；当前不可判定。"
    r = {"empty_s0_pass": j_s0(empty), "fake_s0_pass": j_s0(fake),
         "red_proof": (not j_s0(empty)) and j_s0(fake)}
    with io.open(os.path.join(OUT, "judge_red_result.json"), "w", encoding="utf-8") as f:
        f.write(json.dumps(r, ensure_ascii=False, indent=2))
    log(f"[judge-red] {r}")
    return r

if __name__ == "__main__":
    case = sys.argv[1] if len(sys.argv) > 1 else "s0"
    if case == "judge-red":
        judge_red()
    else:
        run_case(case)
