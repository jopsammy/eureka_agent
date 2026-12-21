# -*- coding: utf-8 -*-
"""
Phase-1 决策注册表构建（可复跑）
------------------------------------------------
方法：
  1) 逐 spec 支线（.trae/specs/* + .eureka/specs/*）：从候选池中检索该支线的人类决策/闭合行，
     提取一个「主决策事件」（优先闭合/批准/裁决/签收/[V]/授权，取最晚日期），tier 按支线性质粗分。
  2) 跨支线 / 架构 / 流程 / 产品级「主决策」：内联 curated 清单（人工语义判读，附来源）。
  3) 合并、按 (date, summary 主题) 粗去重，输出 decisions_draft.json + totals。
说明：这是 Phase-1 草案；逐字语义细读与完整去重留 Wave2。
"""
import json, io, os, re, glob, collections

ROOT = r"D:\eureka_agent"
OUT = os.path.join(ROOT, "test_reports", "promo_research", "q3_decisions", "out")
CAND = os.path.join(OUT, "candidates.jsonl")

rows = []
with io.open(CAND, encoding="utf-8") as f:
    for line in f:
        rows.append(json.loads(line))

CLOSURE_KW = ["正式全部闭合", "批准闭合", "批准正式闭合", "正式闭合", "闭合（", "已闭合", "签收",
              "终审", "终裁", "批准", "裁决", "授权", "[V]", "立项", "启动"]
DATE_RE = re.compile(r"(2026)-(\d{2})-(\d{2})")

def extract_date(s):
    m = DATE_RE.search(s or "")
    return f"{m.group(1)}-{m.group(2)}-{m.group(3)}" if m else None

def norm_name(n):
    return n.strip()

# ---- 1) spec 支线 ----
spec_dirs = []
for base, tag in [(".trae/specs", "trae"), (".eureka/specs", "eureka")]:
    b = os.path.join(ROOT, base)
    for d in os.listdir(b):
        p = os.path.join(b, d)
        if os.path.isdir(p) and d != "_template":
            spec_dirs.append((d, tag))

# 预索引：支线名 -> 候选行
by_branch = collections.defaultdict(list)
for r in rows:
    p = r["path"].replace("\\", "/")
    for d, tag in spec_dirs:
        if f"/{d}/" in p:
            by_branch[d].append(r)

def pick_branch_decision(branch):
    rs = by_branch.get(branch, [])
    rs = [r for r in rs if r["strength"] == "strong"]
    if not rs:
        return None
    # 只认「闭合/批准/裁决/签收/终审/授权」类行，且须带人类主体语境或「已闭合（」
    REAL = ["已闭合", "闭合（", "批准", "裁决", "签收", "终审", "终裁", "立项", "授权", "正式全部闭合"]
    clos = []
    for r in rs:
        s = r["snippet"]
        if not any(k in s for k in REAL):
            continue
        # 需人类主体或闭合登记语境
        if ("人类" in s or "用户" in s or "已闭合" in s or "立项" in s or "签收" in s or "[V]" in s):
            clos.append(r)
    if not clos:
        return None  # 无人类闭判据：视为未闭合/未找到，不计入
    clos = sorted(clos, key=lambda r: (r["date"] or "0000-00-00"))
    chosen = clos[-1]
    date = chosen["date"] or next((r["date"] for r in reversed(clos) if r["date"]), None)
    return {"date": date, "source_main": {"path": chosen["path"], "line": chosen["line"]},
            "snippet": chosen["snippet"][:200]}

# 支线性质 -> tier（粗分；Wave2 复核）
CRITICAL_BRANCH = {"s1-activation", "s2-continuity", "s3a-power-control", "s3b-idempotency-branch",
    "s3b-independent-review", "s5-finalization", "converge-s3a-runtime", "converge-s45-render-alignment",
    "converge-s45-unified", "f23-ac-paradigm-migration", "f23-rules-reconciliation", "F701_eureka-prokaryon",
    "F701-a", "F702-kernel-potential-release", "eureka-prokaryon", "f32-guidance-reconciliation",
    "f37-anchor-discovery", "f25-eureka-planning-system", "ur-sl-undo-semantics", "ursl-undo-semantics"}
ROUTINE_BRANCH = {"f30-brand-presentation", "evaluation-guide-refinement", "evaluation-guide-behavior-calibration",
    "f10-website-progress-tree", "f35-ux-soundscape", "gui-tray-lifecycle", "hsg-cui-guardian"}

# 已被 cross-cutting CURATED 覆盖的主支线：其 branch 条目丢弃，避免重复计数
DROP_BRANCH = {
    "f29-runtime-config", "f44-runtime-bundle", "f34-product-wiring", "F701_eureka-prokaryon",
    "eureka-prokaryon", "F701-a", "F702-kernel-potential-release", "f32-guidance-reconciliation",
    "f23-ac-paradigm-migration", "f37-anchor-discovery", "gui-tray-lifecycle",
    "f24-beta-final-freeze", "s5-finalization", "s3b-idempotency-branch", "s3b-independent-review",
}

branch_entries = []
open_branches = []
for d, tag in spec_dirs:
    if d in DROP_BRANCH:
        continue
    dec = pick_branch_decision(d)
    if not dec:
        open_branches.append(d)
        continue
    if d in CRITICAL_BRANCH:
        tier = "关键"
    elif d in ROUTINE_BRANCH:
        tier = "常规"
    else:
        tier = "重要"
    s = dec["snippet"]
    conf = "high" if (("已闭合（2026" in s) or ("人类" in s and any(k in s for k in ["批准", "裁决", "签收", "终审"]))) else "low"
    branch_entries.append({
        "id": None,
        "date": dec["date"],
        "source_main": dec["source_main"],
        "source_aux": [f"{'.trae' if tag=='trae' else '.eureka'}/specs/{d}/"],
        "summary": f"支线 {d}：{dec['snippet'][:120]}",
        "type": "branch_decision",
        "tier": tier,
        "confidence": conf,
        "rationale": f"spec 支线 {d} 的{'关键' if tier=='关键' else ('常规' if tier=='常规' else '特征')}决策/闭合事件（Phase-1 自动抽取，confidence={conf}，Wave2 复核）",
        "branch": d,
    })

# ---- 2) curated 跨支线主决策（人工语义判读）----
# 字段：date, summary, tier, type, src, rationale
CURATED = [
 ("2026-08-08","opencode edit/write 错误映射透传 CorrectedError.feedback（S1 定向修复）","重要","architecture","AGENTS.md §4.2 / S1 裁决","修正拒绝理由不可行动问题（红线7）"),
 ("2026-08-14","S3a 治理上交重构：Madoka 编排 + 三态模型 + 双拒绝语义","关键","architecture","doc 20260814_S3a治理上交tool_Madoka编排设计","确立 agent 主动上交治理范式，成为后续所有治理事务前提"),
 ("2026-08-27","三族标准名全局统一为 GN-004 / Homura / Geass（独立立项全局修）","重要","process","doc 20260827_三族标准名全局统一立项","统一治理族命名，跨模块一致性"),
 ("2026-09-02","IDE 集成设计 v1 被否决→v2 按意图链整体重写（T12 冻结）","关键","architecture","doc 20260902_模块0_IDE集成设计书_v2 / v1草案","否决工程便利驱动路线，改锚定系统意图（重大方向纠正）"),
 ("2026-09-24","机测纪律 I7 器械自检 + I8 红先证全案强制 + 设计决策逐个裁决批","重要","process","current-note L563","把机测可信性写成硬纪律；设计决策从批量剥离逐个裁决"),
 ("2026-10-08","多开并行活测纪律 + 实现工艺锚点入册（AGENTS §4.15）","重要","process","doc 20261008_AGENTS_v29多开并行活测纪律与craft入册","确立默认并行/真阻塞口径/offset 领用，解除多开互阻"),
 ("2026-10-12","F20 运行态丢失修复 D1~D4 全做（含两次结构性缺口锤死）","关键","architecture","ANCHORSHISTORY §四-3 / doc 20261012_F20运行态丢失刺探","修复会话切换/子会话终态化两结构性缺口"),
 ("2026-10-13","S4.5 正式全部闭合（MVP-1 达成）+ ANCHORSHISTORY.md 建立授权","关键","closure","ANCHORSHISTORY §四-3 L238 / §二 L4","阶段里程碑闭合；建立留痕路由中枢"),
 ("2026-10-17","f23 AC 范式迁移闭合 + S5 W1 启动 + 应用名定为 Eureka Agent（V5）","关键","closure","ANCHORSHISTORY §四-5 / L295","阶段转段 + 产品命名 + .eureka 全形态落地"),
 ("2026-10-18","f32 一级事故整改闭合 + s0101~0103 就地转化 + 委派深度不设上限（废止固定层数）","关键","architecture","ANCHORSHISTORY §四-8 / L272 / L285","纠正规则路由二级事故；重构委派深度模型"),
 ("2026-10-19","f24 包圆攻坚 + f27 挂起转 W1-β + f34/f35 立项（F34+F27 并列）","重要","branch_decision","current-note L522 / L525","支线编排与并列运行决策"),
 ("2026-10-20","拓扑与委派动态优化五要点（AGENTS §4.17，最高优先级）","重要","process","ANCHORSHISTORY L41","确立组级语义层强制与每轮拓扑复核"),
 ("2026-10-21","f24 R-04 七条测试执行口径（typecheck 分片/大文件墙/renderer 串行）","常规","process","ANCHORSHISTORY L43","测试执行工程口径落地"),
 ("2026-11-03","f38 崔判官系统立项（S5 W1 独立支线）","重要","branch_decision","current-note L535","新增产品子系统支线"),
 ("2026-11-04","元纪律/仪式落地 v40~v45 + 锚点净化保守档（授权 Homura 方向）","重要","process","ANCHORSHISTORY L45~L55 / L168","治理元纪律与锚点净化机制建立"),
 ("2026-11-07","疯狂档 contract 关闭人类裁决（Geass 预授权）+ X4/Homura 锚点固定口径","重要","governance","ANCHORSHISTORY L420~ / v46","档位治理语义 + 规划锚点固定流程"),
 ("2026-11-10","F701 纳入 S5 特殊支线 + F34 立即冻结 + V1~V6 系列裁决","关键","architecture","ANCHORSHISTORY L480","新核（Prokaryon）架构主线立项，F34 冻结让路"),
 ("2026-11-11","F701 性能证据升级：N=20 解锁门 + E2 Benchmark 架构性能证据包","关键","architecture","ANCHORSHISTORY L502 / L504","把架构优势转为可说服性能证据（服务宣发）"),
 ("2026-11-12","F34 R12 小规模授权 + F701 V2 五件契约批准","重要","branch_decision","ANCHORSHISTORY L530 / L532","渲染性能实验 + 契约冻结"),
 ("2026-11-13","R13.5 选 A：补 Prokaryon task/bash 忠实器械后重跑因果账本","重要","architecture","ANCHORSHISTORY L544","性能归因方法学决策"),
 ("2026-11-14","R13.5b P0-2 授权 public/schema/anchor 7 文件改动（窗口内合法）","重要","governance","ANCHORSHISTORY L554","契约写面授权"),
 ("2026-11-16","f37 锚点发现落地[V] + H1–H5「切干净」+ GN-004 契约 MAJOR 切薄（去授权语义）","关键","architecture","ANCHORSHISTORY L312/L326/L640","Homura's Gun 落地 + 治理语义修正（GN-004 无授权）"),
 ("2026-11-19","F41 MDLT 加速套件四锚冻结 v1.0.0（12WP/4组级层/深度2）","重要","process","ANCHORSHISTORY L598","测试加速体系规划"),
 ("2026-11-20","dev 启动链路全局恢复 + 新核/新桥独立看护 A′ + 多开隔离 shared/full","关键","architecture","ANCHORSHISTORY L573/L584","根治孤儿核/桥、确立双守护线"),
 ("2026-11-21","启动面 P1/P2 缺陷 D1–D6 全修（--scope=all 按名杀彻底删除等）","重要","architecture","ANCHORSHISTORY L575/L582","启动安全与幂等"),
 ("2026-11-22","F701-a E2E/MDLT/P5 终局（A–F 7/7 PASS）","重要","closure","ANCHORSHISTORY L469","新核端到端验证"),
 ("2026-11-24","锚点净化 Wave1 激进档（授权 Homura 调度）+ F34/F701/F701-a program-level 闭合","关键","closure","current-note status_closed / ANCHORSHISTORY L426/L474","大规模锚点收敛 + 三线收口"),
 ("2026-11-25","F702 规划基线 [V] V1–V12 批量裁决（36点/6波/9[P]组）","关键","architecture","current-note L482","新核潜力释放支线规划冻结"),
 ("2026-11-26","F702 面-B 签收 + 授权面-C live 窗口 + SurfaceMode 起源判定口径","重要","branch_decision","current-note L492/L505","执行面推进 + 表面模式安全口径"),
 ("2026-11-27","GUI 档位坏按钮修复 + f42 251 案 MDLT/permission 语义按人类裁决切除","重要","architecture","current-note L306/L503","修复 GUI 致命按钮 + 移除 permission 授权语义"),
 ("2026-11-28","F702 整体 program-level 收口（人类指令，接受残余）","重要","closure","current-note L266","支线收口"),
 ("2026-11-29","新核无 skill/无常驻 .eureka/rules 能力全面诊断→整体修复（双通道后交验收）","重要","architecture","current-note L335","核能力完整性大修"),
 ("2026-11-30","共享核 + dev 栈受控重载授权 + GUI 思考链/工具/token 异常检查","重要","branch_decision","current-note L352/L358","运行面重载 + 观测修复"),
 ("2026-12-01","响应速度极致调优（波普尔之剑+充分插桩）+ eureka 默认人设清理","重要","architecture","current-note L612/L544","性能深挖 + 提示词净化"),
 ("2026-12-02","f29 工程仓初始化与热加载四项裁决（工程仓穿透/初始化只增不覆盖/不再提醒/独立演出）","关键","architecture","current-note L391","初始化核心语义"),
 ("2026-12-02","f44 runtime bundle 六项裁决（Q3_K_M/本地兜底/GPU优先/best-effort/打包后置/22skill一般化）","关键","architecture","current-note L403","运行时打包与本地降级战略"),
 ("2026-12-02","F34 产品接线（指令+[V] A3/B1/C1/D1/E1；公开契约 2.2.0 批准）","关键","architecture","current-note L201","超时墙/豁免/语义卡死治理产品化"),
 ("2026-12-02","GUI 界面可用性 1–12 逐项修复授权","重要","branch_decision","current-note L418","可用性批量修复"),
 ("2026-12-03","provider 契约正式化（去 Cherry- 正式名）+ 本地纯对话降级（零 eureka 注入）","关键","architecture","current-note L165","provider 正式化 + 本地降级边界"),
 ("2026-12-03","f43 启动运行时 B scope 人类签收（极速口径 = prebuilt 路径）","重要","closure","current-note L284","启动性能口径签收"),
 ("2026-12-04","HSG/CUI 独立守护 + 随核退出（共享+detached+Job Object 无孤儿；契约预授权）","关键","architecture","current-note L31","aux 服务生命周期治理（根治孤儿）"),
 ("2026-12-04","prewarm 暖机加速（[V] kernel shard 并行/bridge /healthz 解耦/guardian 泄漏修复）","重要","architecture","current-note L46","冷启性能 −54%"),
 ("2026-12-04","本地 provider eureka 态不可用修复（bundled sidecar + 用户自配契约覆盖；契约/重启授权）","重要","architecture","current-note L152","根治用户本地部署核缺陷"),
 ("2026-12-04","madoka 子部分 HSG+崔判官 全量启动 + 随包（打包必须齐）","重要","architecture","current-note L113","Madoka 抽象层完整性"),
 ("2026-12-04","f48 GUI 托盘感知与退出治理 [V1/V2/V3]（动态 kill/写面附录A）","重要","branch_decision","current-note L75","GUI 生命周期治理"),
 ("2026-12-04","设置页语义与视觉精简（语义保留+折叠收敛）","常规","product","current-note L137","UI 精简"),
 ("2026-12-04","provider key 热更新（改 key/provider 无需重启）","重要","architecture","current-note L159","热更新能力"),
 ("2026-12-04","清除 Cherry- 前缀残留（用户「清干净」）","常规","product","current-note L160","命名净化"),
 ("2026-12-04","未配置 provider 时 eureka 入口与警示条修正（4 项）","常规","product","current-note L627","入口可用性"),
 ("2026-12-04","星轨 chatbox 托管修复（bat 默认 chatbox 托管 HSG）","常规","product","current-note L102","启动编排修复"),
 ("2026-12-03","WCEA Windows/中文环境提示词消融实验（160/臂，deepseek-flash）","常规","experiment","current-note L176","方法论基线实验"),
]

curated_entries = []
for i,(d,summ,tier,typ,src,rat) in enumerate(CURATED, 1):
    curated_entries.append({
        "id": None, "date": d,
        "source_main": {"path": src, "line": None},
        "source_aux": [],
        "summary": summ, "type": typ, "tier": tier,
        "rationale": rat, "branch": None,
    })

# ---- 合并 + 去重（curated 优先作为主条目；branch 条目若与 curated 同日期且主题重叠则标注）----
all_entries = curated_entries + branch_entries

# 简单去重：相同 (date, 前12字主题) 合并
seen = {}
final = []
for e in all_entries:
    key = (e["date"], (e["summary"][:12]))
    if key in seen:
        # 合并 source_aux
        seen[key]["source_aux"].append(e["source_main"]["path"])
        continue
    seen[key] = e
    final.append(e)

# 编号
for i, e in enumerate(final, 1):
    e["id"] = f"Q3-{i:03d}"

tier_count = collections.Counter(e["tier"] for e in final)
type_count = collections.Counter(e["type"] for e in final)
conf_count = collections.Counter(e.get("confidence", "verified") for e in final)
tier_conf = collections.Counter((e["tier"], e.get("confidence", "verified")) for e in final)

# 输出
data = {
    "phase": "Phase-1 draft",
    "as_of": "2026-12-05",
    "unit_definition": "一次人类决策事件 = 一个有记录的人类方向性干预（指令/裁决/授权/批准闭合/否决/重定向/[V]），在一检查点做出；同批多选项算一次事件（子选项另计）",
    "totals": {
        "curated_cross_cutting": len(curated_entries),
        "branch_decisions_with_human_closure": len(branch_entries),
        "branches_open_no_human_closure": len(open_branches),
        "merged_unique_phase1": len(final),
        "by_tier": dict(tier_count),
        "by_type": dict(type_count),
        "by_confidence": dict(conf_count),
        "tier_x_confidence": {f"{k[0]}/{k[1]}": v for k, v in tier_conf.items()},
    },
    "open_branches_no_human_closure": open_branches,
    "entries": final,
}
with io.open(os.path.join(OUT, "decisions_draft.json"), "w", encoding="utf-8") as f:
    json.dump(data, f, ensure_ascii=False, indent=2)

print("curated:", len(curated_entries), "branch:", len(branch_entries), "merged:", len(final))
print("by_tier:", dict(tier_count))
print("by_type:", dict(type_count))
