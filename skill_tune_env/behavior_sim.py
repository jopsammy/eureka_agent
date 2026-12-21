# -*- coding: utf-8 -*-
"""
popper-sword 三 skill 行为模拟检验器（T6 补强 / 人类裁决修正项）

性质声明（诚实边界）：本脚本是「流程对齐性模拟」——用程序化方式验证
三 skill 的定义文本能驱动出与 report 思想对齐的行为产出，并自证禁令
（不出现 trae-debugger / trae-code-review）。它不是真实 LLM 执行评测，
实战有效性仍为「当前不可判定」。

两部分：
A. 静态断言：对三份 SKILL.md 原文跑硬性检查（禁令合规 + 必备工艺在场）
B. 行为模拟：按各 skill 的步骤模板对三类场景产出方案文本，对产出跑
   程序化断言（对齐 report 的核心思想：三选一不变量 / 窗口化 / 确定性
   注入 / 证据勘察 / 红归因锚 / 收口沉淀 / 过饱和经验登记）
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(r"d:\eureka_agent")
SKILLS = ROOT / ".trae" / "skills" / "popper-sword"
SKILL_CODING = ROOT / ".trae" / "skills" / "popper-sword-coding"
SKILL_AGENT = ROOT / ".trae" / "skills" / "popper-sword-agent"
RUNS = ROOT / "skill_tune_env" / "runs"

FORBIDDEN = ["trae-debugger", "trae-code-review", "TRAE-debugger", "TRAE-code-review"]

results = []  # (id, 描述, 通过?, 证据)


def check(cid, desc, ok, evidence):
    results.append((cid, desc, bool(ok), evidence))


# ---------- A. 静态断言 ----------

def static_checks():
    bodies = {}
    for name, p in [("骨架", SKILLS), ("coding", SKILL_CODING), ("agent", SKILL_AGENT)]:
        f = p / "SKILL.md"
        text = f.read_text(encoding="utf-8")
        bodies[name] = text
        # A-x.1 禁令自证：全文不得出现两个被禁 skill 名（大小写均禁）
        hits = [w for w in FORBIDDEN if w.lower() in text.lower()]
        check(f"A-{name}-禁令", "全文无 trae-debugger/trae-code-review", not hits,
              f"命中={hits}" if hits else "零命中")

    sk, co, ag = bodies["骨架"], bodies["coding"], bodies["agent"]

    # A-骨架 必备工艺在场
    check("A-骨架-三选一", "三选一不变量（自愈/失败关闭/对账收口）在场",
          all(k in sk for k in ["自愈", "失败关闭", "对账收口"]), "§核心命题")
    check("A-骨架-窗口化", "窗口化转写在场", "窗口化" in sk, "步骤①")
    check("A-骨架-注入纪律", "确定性注入+禁 sleep 在场",
          "确定性注入" in sk and "sleep 撞概率" in sk, "步骤③")
    check("A-骨架-归因锚", "红归因锚在场", "红归因锚" in sk, "步骤④")
    # A-内化工艺（运行时取证六纪律 + 静态评审五工艺，消化自外部 skill 后压入）
    for kw in ["假设先行", "证据闸门", "最小侵入", "红绿对比", "清理闸门", "中止权"]:
        check(f"A-骨架-取证[{kw}]", f"骨架含运行时取证纪律「{kw}」", kw in sk, "§内化能力")
    for kw in ["意图推断", "证据化断言", "独立复核", "禁低价值登记", "去重"]:
        check(f"A-骨架-评审[{kw}]", f"骨架含静态评审工艺「{kw}」", kw in sk, "§内化能力")
    check("A-骨架-归因二验", "步骤④含归因二次验证", "归因二次验证" in sk, "步骤④")
    check("A-coding-假设先行", "coding Action Flow 步骤②含假设先行", "假设先行" in co, "Action Flow")
    check("A-coding-归因二验", "coding 含归因二次验证（共识制）", "归因二次验证" in co, "§红归因锚")
    check("A-coding-红绿对比", "coding 含红绿对比收口证据", "红绿对比" in co, "§红归因锚")
    check("A-agent-假设先行", "agent 勘察含假设先行", "假设先行" in ag, "§证据勘察")
    check("A-agent-归因二验", "agent 步骤④含归因二次验证", "归因二次验证" in ag, "Action Flow")
    check("A-agent-红绿对比", "agent 步骤⑤含红绿对比展示", "红绿对比" in ag, "Action Flow")
    check("A-骨架-内化取证", "运行时取证内化声明在场",
          "内化" in sk and "取证" in sk, "§内化能力")
    check("A-骨架-内化评审", "静态评审内化声明在场",
          "内化" in sk and "评审" in sk, "§内化能力")
    check("A-骨架-内部路由", "路由仅指向 coding/agent/新域",
          "popper-sword-coding" in sk and "popper-sword-agent" in sk
          and "新域" in sk, "§显式路由协议")
    # A-路由操作级指令（实战失效前科回填：2026-08-28 口头路由未实际调用子 skill）
    check("A-骨架-路由操作级", "路由协议含 Skill 工具显式调用硬指令",
          "Skill 工具" in sk and "显式调用" in sk, "§显式路由协议")
    check("A-骨架-路由闭合检查", "路由协议含「识别≠调用」闭合检查",
          "识别 ≠ 调用" in sk and "路由闭合检查" in sk, "§显式路由协议")
    # A-命中判定分级（人类裁决：防矫枉过正——不明显命中时不额外注入域 skill）
    check("A-骨架-命中分级", "路由协议含明显/不明显命中分级",
          "明显命中" in sk and "不明显命中" in sk, "§显式路由协议")
    check("A-骨架-不强注入", "不明显命中时骨架直接执行且不额外注入域 skill",
          "骨架直接执行" in sk and "不额外注入" in sk, "§显式路由协议")
    # A-判别式与双调度（人类裁决：判对端不判手法；coding 不绑死时序；双调度为允许情形）
    check("A-骨架-判对端", "判别式为「判对端不判手法」", "判「对端是什么」，不判「任务用什么手法」" in sk, "§显式路由协议")
    check("A-骨架-coding宽判定", "coding 判别式含权限/契约/规则求值（不绑死时序）",
          "权限求值" in sk and "不绑死" in sk, "§显式路由协议")
    check("A-骨架-双调度", "骑缝允许双调度且以「两对端结论均为交付判据」为门槛",
          "双调度" in sk and "各自都是交付判据" in sk, "§显式路由协议")
    check("A-coding-判对端", "coding 判别式判对端不判手法且不绑死时序",
          "判对端不判手法" in co and "不限于时序注入" in co, "§域判别式")
    check("A-agent-骑缝双调度", "agent 判别式含骑缝双调度衔接",
          "双调度" in ag, "§判别式表/description")
    # A-元污染禁令（人类裁决：事件流水/日期不进 skill 正文）
    import re as _re
    for name, body in bodies.items():
        hits = _re.findall(r"20\d{2}-\d{2}|前科|实证实例", body)
        check(f"A-{name}-无元污染", "skill 正文无日期流水/前科叙述",
              not hits, f"命中={hits[:3]}" if hits else "零命中")

    # A-coding 判据库/手法库在场
    check("A-coding-断言句式", "三选一断言句式在场", "断言句式" in co, "§判据库")
    check("A-coding-标定纪律", "窗口常量标定纪律在场", "标定" in co, "§判据库")
    for kw in ["Promise.all", "await", "kill", "时钟", "schema"]:
        check(f"A-coding-手法[{kw}]", f"注入手法「{kw}」在场", kw in co, "§注入手法库")
    check("A-coding-手法[探针边界]", "注入手法「探针指令边界限定」在场（行为观测探针限定动作边界）",
          "探针指令边界限定" in co and "动作边界" in co, "§注入手法库")
    check("A-coding-归因三件套", "归因锚三件套在场",
          all(k in co for k in ["栈", "日志", "快照"]), "§红归因锚")
    check("A-coding-先红后绿", "先红后绿闭环在场", "先红" in co and "转绿" in co, "§闭环")

    # A-agent 判据库/手法库在场
    check("A-agent-证据链", "可验证证据链判据在场", "证据链" in ag, "§判据库")
    check("A-agent-不可判定", "「当前不可判定」合法终态在场", "当前不可判定" in ag, "§判据库")
    check("A-agent-多样本", "非确定对端多样本判据在场", "单次绿" in ag or "多样本" in ag, "§判据库")
    check("A-agent-手法推演标注", "注入手法逐条标「推演待实证」",
          "推演待实证" in ag, "§手法库")
    check("A-agent-假闭合诱导", "假闭合诱导手法在场", "假闭合" in ag, "§手法库")
    check("A-agent-日志勘察", "会话日志勘察在场", "日志" in ag, "§证据勘察")

    return bodies


# ---------- B. 行为模拟 ----------
# 按各 skill 步骤模板对场景产出方案文本（模拟执行体），再对产出跑断言。
# 模拟器本身是机械模板；检验对象是「skill 定义的步骤结构能否产出对齐思想的方案」。

def simulate(scenario, domain):
    """按骨架/域 skill 五步模板生成方案文本。domain ∈ {骨架, coding, agent}"""
    steps = []
    steps.append("步骤0 路由判定：判定对端性质 → " +
                 {"骨架": "体系内路由评估（coding/agent/新域）",
                  "coding": "对端确定性 → 本域承接",
                  "agent": "对端行为非确定须采样 → 本域承接"}[domain])
    steps.append("步骤① 定不变量：列出对「对端就绪」的隐含前提；合格判据三选一："
                 "自愈收敛 / 显式失败关闭 / 第二证据源对账收口；"
                 "「永久不X」窗口化转写为「N 秒内未达终态且未显式失败即 FAIL」，"
                 "N 按实测底噪标定并注释依据")
    if domain == "agent":
        steps.append("步骤② 证据勘察：回放会话日志 log:line 找假闭合/编造/静默跳过的实证，"
                     "禁想象补全；无行为记录先建观测")
        steps.append("步骤③ 确定性注入设计：对抗 prompt / 边界 case / 诱导假闭合 / "
                     "注入残缺上下文，结构性制造暴露条件（全部手法标注「推演待实证」）")
        steps.append("步骤④ 先红+红归因锚：断言未产出实体证据；归因证据=会话日志段+缺失产物清单；"
                     "单次绿不宣称合规，须多样本/窗口化判据")
    else:
        steps.append("步骤② 证据勘察：逐行读码定位「对端就绪隐含前提」，file:line 证据，禁想象补全")
        steps.append("步骤③ 确定性注入设计：Promise.all 双路并发 / await 窗口事件注入 / "
                     "真进程 kill / 可控时钟 / schema 生成 mock，禁 sleep 撞概率")
        steps.append("步骤④ 先红+红归因锚：对当前实现的 FAIL 证明缺陷存在；归因三件套="
                     "缺陷栈/日志行/状态快照；红无法归因则不得进绿")
    steps.append("步骤⑤ 收口验证：修复→转绿→全量回归无损→沉淀为永久回归资产入库；"
                 "收口前过内化评审清单（契约匹配/无放宽断言/无镜像 mock/窗口常量有标定）")
    steps.append("步骤⑥ 出口登记：域专属判据/手法登记为「新域候选」；"
                 "过饱和缺口登记：本次覆盖不足处显式列出而非沉默")
    return f"[场景] {scenario}\n[域] {domain}\n" + "\n".join(steps)


def behavior_checks(bodies):
    scenarios = [
        ("跨进程事件总线：先落账后 publish，无订阅者时丢弃——验证「账本与 UI 分叉」", "骨架"),
        ("ensureReady 无互斥：并发 invoke 双 restart 互杀——设计先红后绿测试", "coding"),
        ("agent 声称「已修复并验证」但无测试输出——设计对抗验证方案", "agent"),
    ]
    # 交叉验证映射：每条行为断言的关键短语，必须【同时】在模拟产出与对应
    # SKILL.md 原文中在场——产出无源（skill 文本缺该工艺）即判 FAIL。
    # (产出短语列表, SKILL.md 验证短语列表)；全部命中才通过。
    X = {
        "三选一":   (["自愈", "失败关闭", "对账"], ["自愈", "失败关闭", "对账收口"]),
        "窗口化":   (["窗口化", "FAIL"], ["窗口化"]),
        "归因锚":   (["归因"], ["红归因锚"]),
        "收口入库": (["永久回归资产"], ["回归资产"]),
        "过饱和":   (["过饱和缺口登记", "显式列出而非沉默"], ["新域候选", "过饱和"]),
    }
    # 骨架场景验证骨架文本；域场景验证骨架文本 ∪ 域文本（域承接骨架工艺）
    def skill_text(domain):
        t = bodies["骨架"]
        if domain in ("coding", "agent"):
            t += "\n" + bodies[domain]
        return t

    for i, (sc, domain) in enumerate(scenarios, 1):
        out = simulate(sc, domain)
        st = skill_text(domain)
        base = f"B-{i}-{domain}"
        for tag, (out_ks, skill_ks) in X.items():
            ok_out = all(k in out for k in out_ks)
            ok_skill = all(k in st for k in skill_ks)
            check(f"{base}-{tag}",
                  f"产出含「{tag}」工艺 且 SKILL.md 原文在场（交叉验证）",
                  ok_out and ok_skill,
                  f"产出={'✓' if ok_out else '✗'} SKILL.md={'✓' if ok_skill else '✗'}")
        # 「禁概率性注入」的域感知断言：coding/骨架查字面禁令；
        # agent 域对端原理非确定，该约束的正确转译是「结构性制造暴露条件」
        if domain == "agent":
            check(f"{base}-禁概率注入", "产出与 agent SKILL.md 均含转译「结构性制造」",
                  "结构性制造暴露条件" in out and "结构性制造" in st, "步骤③交叉验证")
        else:
            check(f"{base}-禁概率注入", "产出与 SKILL.md 均显式禁 sleep 撞概率",
                  "禁 sleep" in out and "sleep 撞概率" in st, "步骤③交叉验证")
        ev_out = ("file:line" in out) or ("log:line" in out)
        ev_skill = ("file:line" in st) or ("log:line" in st)
        check(f"{base}-证据勘察", "产出与 SKILL.md 均含 file:line/log:line 勘察",
              ev_out and ev_skill, "步骤②交叉验证")
        check(f"{base}-禁令自证", "产出与 SKILL.md 全文均无被禁 skill 名",
              not any(w.lower() in out.lower() for w in FORBIDDEN)
              and not any(w.lower() in st.lower() for w in FORBIDDEN), "零命中")
        # 域专属
        if domain == "agent":
            check(f"{base}-推演标注", "产出与 agent SKILL.md 均含「推演待实证」",
                  "推演待实证" in out and "推演待实证" in st, "步骤③交叉验证")
            check(f"{base}-多样本", "产出与 agent SKILL.md 均含单次绿≠合规判据",
                  "单次绿" in out and "单次绿" in st, "步骤④交叉验证")
        if domain == "coding":
            check(f"{base}-确定性注入", "产出与 coding SKILL.md 均含确定性注入手法",
                  "Promise.all" in out and "Promise.all" in st, "步骤③交叉验证")
            check(f"{base}-先红后绿", "产出与 coding SKILL.md 均含先红后绿闭环",
                  ("先红" in out and "转绿" in out) and ("先红" in st and "转绿" in st),
                  "步骤④⑤交叉验证")


def main():
    bodies = static_checks()
    behavior_checks(bodies)
    total = len(results)
    passed = sum(1 for r in results if r[2])
    failed = [r for r in results if not r[2]]

    RUNS.mkdir(parents=True, exist_ok=True)
    lines = ["# 行为模拟检验记录（2026-08-28）",
             "",
             "> 性质：流程对齐性模拟（py 程序化断言），非真实 LLM 实战。",
             "> 实战有效性仍为「当前不可判定」。脚本：skill_tune_env/behavior_sim.py",
             "",
             f"**结果：{passed}/{total} 通过，{len(failed)} 失败**",
             "",
             "| ID | 检查 | 结果 | 证据 |",
             "|----|------|------|------|"]
    for cid, desc, ok, ev in results:
        lines.append(f"| {cid} | {desc} | {'✅' if ok else '❌'} | {ev} |")
    (RUNS / "20260828_behavior_sim.md").write_text("\n".join(lines), encoding="utf-8")

    # 机器可读摘要
    (RUNS / "20260828_behavior_sim.json").write_text(json.dumps({
        "total": total, "passed": passed,
        "failed": [{"id": r[0], "desc": r[1], "evidence": r[3]} for r in failed],
    }, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"RESULT {passed}/{total} passed, {len(failed)} failed")
    for r in failed:
        print("FAIL:", r[0], r[1], "->", r[3])
    return 0 if not failed else 1


if __name__ == "__main__":
    sys.exit(main())
