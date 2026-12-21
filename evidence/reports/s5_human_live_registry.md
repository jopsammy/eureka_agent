# S5 人类座签 / 人类活测集中总表

> **性质**：只读汇总；供人类决定“下一步做什么”。**不构成闭合声明**，不替代各支线锚点与 GN-004。
> **两类动作严格区分**：
> - **【座签/审阅】** = 人类看机器证据、做裁决、签字；**不需要在 Cherry 里操作**。
> - **【人类活测】** = 人类需在 Cherry / dev 中实际操作并观察（观感、体感、价值裁决、最终签收）；机器不可替代。
> - **【裁决】** = 人类做方向 / 范围 / 口径决策；可能同时解锁后续机器工作。
> **纪律**：所有活测按 AGENTS §4.16 单次 ≤5 分钟；长流程拆成多次。共享核 / 桥窗口按 §4.15 协同。

---

## 一、总表

| 编号 | 支线 | 人类要做什么（座签 / 活测 / 裁决） | 前置（机器侧是否已绿） | 看什么（具体可观察点 / 预期） | 证据路径 | 预计时长 | 阻塞 / 风险 |
|---|---|---|---|---|---|---|---|
| **H-01** | f25-eureka-planning-system（V4） | **【裁决】** K6 T2 四问（正本归属 / 写面授权 / 投影退役时机 / 条件粒度）；**【活测】** 授权后补 K6 通道 B | **未绿**：V4 8 项中 5 项已闭合、2 项静态闭合+运行期不可判定、**#3 K6 通道 B 未执行**（`executed=false`，`--mode execute` 抛 `NotImplementedError`） | 裁决后：审查对象为 eureka spec 规划时 `gn004-eurekaspec-review` 被强制加载；仅当基线读时不加载；`words.md §6.1` 与 GN-004 `prompt.md` 同段逐字节一致 | `test_reports/f25/v4_gap_list.md` §二/§三/§四；`test_reports/f25/w1/t3_channelB_status_v2.json`；`test_reports/f25/w1/t3_channelB_prepared.py` | 裁决 10–15 分钟；活测另计（分次 ≤5 分钟） | **写面授权是硬阻塞**；未授权则后续九项实施链不启动；runtime 触发机械属治理层 |
| **H-02** | f26-mode-switch-system（收口） | **【裁决】** Q1–Q15（C3 口径 / WP7 范围 / WP9 活测 / C7 全绿定义 / C4 口径 A 追认 / C2 chat 子句 / 品牌残留 / 空目录等）；**【活测】** 裁决后按需补 C3/C2 chat/C5 能力面/C9 | **未绿**：C1、C6 无条件闭合；C4 条件闭合；**C2/C5/C8/C9 部分；C3/C7 未闭合**；无严格 MDLT | 活测点：① 疯狂档注入“必然触发 `governance_submit(GN-004)`”的提示词 → 观察 GN-004 派发事件/日志（不是只看 `review_court_active` 字段）；② chat 态选档 → 桥回读应 `tier.count=0`、`active=false`；③ chatbox → eureka 独有能力不可达（当前 WP7 30/43 open）；④ 指挥档注入普通推进 vs 设计分叉 → question 只应出现在后者 | `test_reports/f26/closeout_package.md` §二/§四/§六/§七；`test_reports/f26/w1/ui_live_20261103/f26_live.json`；`test_reports/f26/wp8_matrix/channel_b_wp5_wp8_bridge_new.json`；`test_reports/f26/wp7_capability/SUMMARY.md` | 裁决 20–30 分钟；活测分 3–4 次，每次 ≤5 分钟 | **C3 是唯一判据级硬缺口**；C4 口径 A 无裁决 id；V3 两条治理快照仍 `awaiting_human`；`public/schema/CHANGELOG.md` 变化归 f37，不是 f26 |
| **H-03** | f27-agent-cluster-tree（CP-V-Design） | **【座签/裁决】** 确认 Gate D 口径（主判据 = 无空窗 + 同批替换；`hole_ms`/`gapMs` 为负载敏感辅助项）+ ①′ 处置 | **已绿（本门）**：材料层 + ①②③ + GN-004 复审 + ①′ 源码强证据齐；`all_ok=false` 已如实披露 | `case_summary_swap.json`：`coexist=0 / hole_frames=0 / empty_commits=0 / 同批替换 / same-frame`；辅助项 `gapMs=45.7/60.9ms`、`hole_ms=50.1/16.8ms` 按负载敏感读；`case_summary_phase.json` 的 `working→idle` 不应当作 regression；①′ = `root===true` 结构门 | `test_reports/f27/closeout_package.md` §一/§二/§四-D；`test_reports/f27/w1/live_r8_20261103/case_summary_{swap,phase}.json`；`test_reports/f27/w1/reload_fix_20261103/` | 10–15 分钟 | **不签不影响**；若人类要求 `hole_ms≤16.7` 则需追加连续隔离复跑 |
| **H-04** | f27（CP-V-Value / B7） | **【活测 + 裁决】** 批共享 8770 单窗口；观察 B7 五项稳定门 + f27 V2a/V2b/V3/V4 | **部分推进（2026-11-04）**：B7 技术面 **5/5 真实绿样本**（私面隔离窗口）；**共享 8770 单窗口 3/5 绿 + B7-3/B7-4 当前不可判定**（2 被动 SSE 客户端 + bridge idle 20.3%）；f27 CP-V-Value 前置 **未满足（严格共享单窗口）**；V2a/V2b/V3/V4 未执行；f27 CP1~CP4 未重签 | B7：单趟 <2s / 第二趟 append=0 / 完整 eureka 回合 CPU 峰值 <30% 且 5 分钟内回落 / 0 客户端 CPU<1% / `healthz` 200；f27：V2a 首帧、V2b 换根、V3 跨回合 origin、V4 归档；观感：立方体呼吸 / 替换 / reload 不假 working | `test_reports/f37/b7/run_20261104/`（README/SUMMARY/GATE_PACKAGE）；`test_reports/f27/closeout_package.md` §二 2.4/§四-B；`.trae/specs/f37-b7-reconcile-overhaul/checklist.md` §六/§九/§十；`test_reports/f27/w1/live/SUMMARY.md` | 分 2–3 次，每次 ≤5 分钟；窗口准备另计 | **跨支线共享面**：必须走 §4.15 协同通告 + 避让窗口；B7 严格共享单窗口未过前 CP-V-Value 不能判；闸门包 A/B/C = `test_reports/f37/b7/run_20261104/GATE_PACKAGE.json` |
| **H-05** | f28-capability-fusion（收口） | **【裁决】** Q1–Q7 + 总体 A/B/C（WP0/WP6 口径、C2/C3 生产接线、C4/C5 收窄、C6 幂等价值、C7 指纹、C8 回退）；**【活测】** 裁决后复测 C4/C5 | **未绿**：无一条判据整体闭合；C3/C5 部分；C6 幂等缺生产消费者；C8 i18n 自身红 / 回退未演练 | 活测：① command/madness 菜单点 compact → 期望桥 200（当前无任何 200 证据）；② UI revert/fork 连点两次 → 不应产生两份 child；③ reload 后 `[data-eureka-topic-state]` 是否保留（当前内存 Redux，预计丢失）；④ C5 项集合 ↔ 能力矩阵逐项一致 | `test_reports/f28/closeout_package.md` §二/§五/§八；`test_reports/f28/w1/ui_fix_20261103/f28_fix_live.json`；`test_reports/f28/w1/c5_wire_20261103/c5_live.json`；`test_reports/f28/wp7_rollback/SUMMARY.md` | 裁决 20–30 分钟；活测分 2–3 次，每次 ≤5 分钟 | **compact 参数链** 与 f26 gate 协调；**幂等价值**是价值取舍，不是普通范围；不改 cherry 约束下 i18n 红可能作为残余接受 |
| **H-06** | f29-runtime-config（CP4） | **【座签/裁决】** H-CP4-1 收口（A 批准 / B 补材料 / C 暂不）；H-CP4-2 边界强度（W-2/W-3/W-4）；H-CP4-3 SB-B；H-CP4-4 H-3 性质 | **已绿（按其登记边界）**：A1–A12 全通过；B-1 已消除；GN-004 两轮 CAUTION-PASS；CP4 唯一门 = B-2 人类裁决 | 确认 24 格（16 可运行 + 8 N/A，0 空格）、逐格 `verdict=PASS`、`machinery=PASS`、红先证非恒真、mask<compat 方向；同时接受边界：W-2 非真实 masked kernel 逐格 E2E、W-3 guardian 无全局层回退、W-4 五态未补 `OPENCODE_CONFIG` 读回 | `test_reports/f29/cp4_final_package.md` §五/§六；`test_reports/f29/cp4_signoff_sheet.md` §一/§四/§五；`test_reports/f29/w2/wp5_channelB_*.json` | 5–10 分钟 | **CP4 收口 ≠ CP2/CP3/CP6/f29 闭合**；W-4 如实未补证；W-2 如被要求“真实内核逐格”则升阻断 |
| **H-07** | f29-runtime-config（CP2） | **【裁决】** 是否启动 WP7/WP8（current-note 默认全局加载 + 三轨迹命名/索引回填）；CP2 保持未闭合 | **未绿**：WP2/FC2 已闭合；**WP7/WP8 `未开始`**；CP2 判据 = WP2/WP7/WP8 | 裁决后看：改 `current-note.md` → 下一轮核侧可检索且利弊评估有记录；主/子/深嵌套会话 `name` ≠ “未命名”，`.eureka/sessions.index.jsonl` 回填 | `.trae/specs/f29-runtime-config/checklist.md` §二 WP7/WP8、§二十四/§二十五；`test_reports/f29/cp2_review_package.md` | 裁决 5 分钟；执行另排 | 人类 H-2=A 已定“先推 WP7/WP8”；不启动则 CP2/CP6 永久未闭合 |
| **H-08** | f34-subagent-hang-guard（W1 同窗） | **【座签/条件签收】** 签收 W1 子集 T2 + T3-1/T3-2/T3-4；**【裁决】** Q3（T3-5 N6/N7/N13）、Q4（`graceMs/confirmMs` 契约 G-5） | **已绿（子集）**：T2 / T3-1 / T3-2 / T3-3 / T3-4 / T3-6 已闭合；GN-004 复审 CAUTION-PASS；T1/T8 移出同窗，T3-5 待裁 | `T2/result.json` 7 环；`T3R/result.json`：`T3_1_layered_strict` layer0 evidence 3 / layer1 6、`missing_layers=[]`；`T3_2` delivered 3/3、fallback 0、parent_delta 0；`T3-4` record 3/3、`mismatch=false`、`terminatedBy=cherry_main_action`；披露 T4/T5 原生 false 由 guard-aware 重算 | `test_reports/f34/closeout_package.md` §二/§九/§十；`test_reports/f34/closeout_gate_package.md` §三；`test_reports/f34/w1/t3_record_20261103/{T3R/result.json,terminalAttribution_records.json}` | 10–15 分钟 | **只签 W1 子集，不签支线**；C-f34-3/4 未达成（root-auto fake / case 0 无证据）；T3-5 当前不可判定 |
| **H-09** | f37-homura-s-gun（H-14f / CP-F37-SYS） | **【审阅/座签】** 按 `SHORTEST_PATH_3.md` 抽 3 篇（5 分钟）或 12 条建议抽查集，填 H-14f 审阅记录（可信 / 不可信 / 需澄清） | **已绿（机器面）**：CP-F37-SYS 机器 15/15；44 文档 / 0 violations / coverage 44/44 / 0 伪 SUPPORTED / 0 伪造 authority / fold==replay；`public` 契约已落（as-of 2026-11-03T08:03:01） | 四问：Q1 状态有原文 `文件:行号`；Q2 authority 有原文（human/gn004/none 不伪造）；Q3 证据 sha256 可复算；Q4 残余/条件闭合/冷藏/挂起已列。重点样本：`f35-ux-soundscape`（authority=none）、`f8-delegation-presentation`（gn004 单侧）、`f24-beta-final-freeze`（deferred）、`converge-s45-render-alignment`（冷藏=closure） | `test_reports/f37/hsg/h14/f/REVIEW_PACKAGE.md` §二/§四/§五；`test_reports/f37/hsg/h14/f/SHORTEST_PATH_3.md`；`test_reports/f37/hsg/h14/e/checkpoint/CP-F37-SYS.md` §一/§四/§九；`test_reports/f37/hsg/h14/documents/*.md` | 5–15 分钟 | **H-14f 未审前，H-14 / F37 不得宣称闭合**；CP ≠ H-14/F37；as-of 绑定，分发前需复跑；CH-HSG-2 已落 public，引用需换口径 |
| **H-10** | f37-homura-s-gun（C-HSG-6） | **【座签/复核】** 复核 legacy 86 分类守恒（62 placeholder / 12 unbacked / 12 legacy_open = 86） | **已绿**：分类守恒 62/12/12=86；legacy 草案 86 claims、0 violations；W1 已闭合 CAUTION-PASS | 打开 `test_reports/f37/hsg/h05/**`：三桶互斥且总数 86；与 status 74/8/4 相容；不得把“归档”写成“活跃” | `.trae/specs/f37-homura-s-gun/checklist.md` §一 C-HSG-6；`test_reports/f37/hsg/h05/**` | 5–10 分钟 | 人类复核未发生前 C-HSG-6 未闭合；不得以机器绿代签 |
| **H-11** | f37-homura-s-gun（C-HSG-16 live） | **【人类活测】** 在 Cherry 真实会话中触发四类边界，观察 push 卡与零上下文行动 | **未绿**：库级 4 边界 + 本地 harness 有；**真实会话 live 未执行**（H-11 §五）；H-13d 只读 UI 无产品回合 | 触发：`session_start` / `session_resume` / `pre_closure` / `pre_high_risk` 各一次；每非 OK 卡必须有 `meaning` + `action`（动词 + 目标 id）；记录模型输出是否含 action 动词与目标 id；不得用 Eureka 词汇自证 | `test_reports/f37/hsg/h11/REPORT.md` §五/§六；`test_reports/f37/hsg/h13/d/REPORT.md` §八/§十一；`.trae/specs/f37-homura-s-gun/checklist.md` §一 C-HSG-16/§三 B-C8-02 | 15–30 分钟（分次 ≤5 分钟） | 需要真实产品 dev / 会话窗口；当前无该窗口；本地 harness 不得代签 |
| **H-12** | f24-β / W3 | **【裁决】** 是否激活 F24-β（须等 S5 全部支线闭合 + 分发前）；**【座签/活测】** 最终基线复跑后 [V] + GN-004 T3 | **未绿**：F24-β 预留 / 未启动；W3 未达（F37-SYS 未收口、H-14f 未审、C-HSG-16 live 未做、f24-β 未跑） | 激活后：通道 A L0–L5 全量复跑（分片 ≤300s）；通道 B 65 路径 + 13 案（不得 UI 点选代替行为活测）；刷新 R-00b 环境指纹 + 数字链；对照 f24 冻结基线零劣化；残余三值登记 | `.trae/specs/f24-beta-final-freeze/{spec,checklist,tasks}.md`；`.trae/specs/s5-finalization/tasks.md` §W3-TOTAL/§GL-S5-GATE；`.trae/specs/f37-homura-s-gun/checklist.md` §8.3 | 准备 10 分钟；全量执行 1–2 小时（分片） | **阻塞于所有支线闭合**；未激活不得写“分发前最终基线已冻结”；共享面窗口需协同 |

---

## 二、按动作类型分组

### 2.1 只需人类座签 / 审阅 / 裁决（机器侧已绿或本门已绿）

| 编号 | 项 | 类型 |
|---|---|---|
| H-03 | f27 CP-V-Design | 裁决（Gate D 口径） |
| H-06 | f29 CP4 | 座签（H-CP4-1~4） |
| H-08 | f34 W1 子集 | 条件签收 |
| H-09 | f37 H-14f / CP-F37-SYS | 审阅 / 座签 |
| H-10 | f37 C-HSG-6 | 复核 / 座签 |

> 与 `s5_dual_channel_audit.md` 主矩阵“只差人类”5 项一致。

### 2.2 需要人类活测（必须在 Cherry 中操作并观察）

| 编号 | 项 | 人类要观察的行为链 |
|---|---|---|
| H-04 | f27 CP-V-Value / B7 | 真实回合稳定性 + 立方体生命周期的观感/体感 |
| H-11 | f37 C-HSG-16 | 真实会话四边界 push + 零上下文行动 |
| H-02 | f26（裁决后） | 疯狂档 GN-004 真实派发 / chat 态档位 / 原生 chatbox 能力不可达 / 指挥档行为 |
| H-05 | f28（裁决后） | compact 200 / revert/fork 幂等 / reload badge |
| H-12 | f24-β（激活后） | 分发前全量基线复跑与最终批准 |

### 2.3 需要人类裁决后才会产生机器工作

| 编号 | 项 | 裁决解锁什么 |
|---|---|---|
| H-01 | f25 V4 | K6 T2 四问 → 写面授权 → 落码 + 通道 B |
| H-02 | f26 | Q1–Q15 → C3/WP7/WP9/C9 追加批 + 坐签① |
| H-05 | f28 | Q1–Q7 → C2/C3/C6/C7/C8 追加批或收窄 |
| H-07 | f29 CP2 | WP7/WP8 启动 |
| H-08 | f34 | T3-5 N6/N7/N13 裁定；G-5 契约取舍 |

---

## 三、风险提示（跨项）

1. **“双通道全绿”不能按支线自述字面采信**：f26 README 曾称 MDLT；f37 H-13d 标题称 MDLT；f37 H-11 B 是本地 harness。严格按 AGENTS §4.13 复核后，只有 f29 WP2（真实迁移回合）/ f27 live（真实委派注入）/ f34 T3（真实 task 委派）/ f25 H2/H3（真实回合）满足“提示词注入 → agent 行为 → 逐环机判”。
2. **共享面风险**：H-04（B7 / 8770）、H-11（产品 dev 会话）、H-12（全量复跑）涉及共享核 / 桥 / 产品窗口，必须按 AGENTS §4.15 先协同、后执行；不得单方重启 / kill。
3. **as-of 风险**：f37 CP-F37-SYS 绑定 as-of；`.trae/specs/**` 并行写入会使证据哈希漂移，H-09 审阅后若再有写入需刷新。
4. **边界不可当成已消除**：f29 CP4 W-2/W-3/W-4、f37 CH-HSG-2 public 口径、f34 T3-5、f27 B7 均为已登记边界；签收时必须随结论引用，不得静默当作绿。
5. **不可越级**：本表任何一项的“座签”不等于支线闭合；f26/f28/f29/f34/f37 的整体闭合仍按各自四锚与 S5 总门。

---

## 四、证据总入口

```text
f25: test_reports/f25/v4_gap_list.md
f26: test_reports/f26/closeout_package.md
f27: test_reports/f27/closeout_package.md
f28: test_reports/f28/closeout_package.md
f29: test_reports/f29/cp4_signoff_sheet.md / cp4_final_package.md
f34: test_reports/f34/closeout_package.md / closeout_gate_package.md
f37 HSG: test_reports/f37/hsg/h14/f/REVIEW_PACKAGE.md / h14/e/checkpoint/CP-F37-SYS.md
f37 B7: .trae/specs/f37-b7-reconcile-overhaul/checklist.md
f24-β/W3: .trae/specs/f24-beta-final-freeze/ / .trae/specs/s5-finalization/tasks.md
```

---

## 五、2026-11-04 f26 MDLT 补齐批（更新 H-02 机器侧状态）

> 证据 = `test_reports/f26/w1/mdlt_20261103/`。**不改变 H-02 的人类裁决项（Q1–Q15）与坐签① 时机。**

| 子项 | 本批机器状态 | 剩余动作 |
|---|---|---|
| C3 狂奔档 GN-004 在岗 | **已闭合**（真实 `governance_submit` → GN-004 派发 → `execution_succeeded` 结论=通过） | 无（人类可在坐签时确认） |
| C2 chat 态档位 | **chat 子句已闭合（行为面）**（chat 回合无 U3/U1 痕迹、无核会话、无报错） | C2 整条由主线程按六组合复核 |
| C5 chat 态能力面 | **未闭合**（chat 态 `[data-f25-plan-entry]` 仍可见；`governance_submit` 不可达） | 机器侧 WP7 补门控，**不是人类活测** |
| C9 指挥档行为纪律 | **当前不可判定**（`task`=2 / `question`=0；WP9 段未装配，`collect_segments` 无生产调用方） | 机器侧接线后复跑，**不是人类活测** |

- **结论**：本批**未新增“仅剩人类活测”项**；H-02 仍以 Q1–Q15 裁决 + 坐签① 为人类动作。C5/C9 需机器工作后再评估是否进入人类活测。


---

## 五、f28「做干净」批更新（2026-11-04，append-only）

> 证据总入口：`test_reports/f28/w1/clean_20261103/README.md`。**H-05 前两行仍有效；以下为增量。**

| 项 | 更新后状态 | 人类动作 |
|---|---|---|
| **H-05 compact 200** | **已由机器取证**（私有桥→共享核，无 body → 200 true）；无需人类重复验证 compact 参数 | 可在最终坐签时抽查 |
| **H-05 重复 fork** | **已由机器取证**（同 key 同 child）；旧桥两 child 红侧已留证 | 可在最终坐签时抽查 |
| **H-05 reload badge 持久化** | 仍未做（rev.2 残余） | 人类活测项保留 |
| **H-05 项集合↔矩阵机判** | 仍未做（rev.2 残余） | 人类活测项保留 |
| **H-05 渲染层 UI fork 头取证** | **未完成**：dev-26 主进程 `kernel/bridge fetch failed`（环境阻塞，非产品红） | 若人类要求 UI 级取证，需换可用 dev 实例 |
| **H-05 C1/C2/C4/C5/C7** | 未闭合（C1 WP0 收口、C2 令牌、C4/C5 rev.2 残余、C7 pre-f28 public 基线） | 人类裁 Q1–Q7 仍待 |
| **共享面事故** | 共享核 4096 于 01:22:19 被 guardian respawn（17984→25096）；本叶未执行 kill/restart，真实回合负载间接触发 | **需人类知悉**；后续大回合须与 guardian 探针阈值协调或使用私有核 |
| **f28 签收** | **仍不可签收**（f28 整体未闭合） | 不进入 `[V]f28-1` |

> **残余清单**：`clean_20261103/README.md §四（C1/C2/C5）+ §五（C7）+ §九（未闭合项）`。

---

## 六、f26「做干净」叶更新（2026-11-04，append-only）

> 证据总入口：`test_reports/f26/w1/clean_20261103/README.md`；闸门包：同目录 `gate_package.md`。**H-02 前两段仍有效；以下为增量。**

| 项 | 更新后状态 | 人类动作 |
|---|---|---|
| **H-02 C2（六组合）** | **已由机器闭合**：matrix 6/6 + green + negative control；三档 UI↔桥一致；幂等 10 passed/1 skipped；chat 回合 u1/kernel delta=0、无 error | **无需人类活测**；坐签① 时可抽查 |
| **H-02 C5（chat 态能力面）** | **未闭合（机器侧闸门包）**：chat 态 f25 规划/对齐入口仍可见=1/1；渲染点 `TabContainer.tsx:293-311` = f25 G 组 | **不是人类活测**：需 f25 区段令牌 + 最小补丁（gate_package §一）后机器复跑 |
| **H-02 C9（指挥档纪律）** | **未闭合（机器侧闸门包）**：段库可用但生产调用方 0；核 prompt 不含纪律段；装配点 `OpenCodeKernelManager.ts:362-441` 不在 f26 写面 | **需人类授权**：批准 f26 对该 cherry 文件单行追加（或转 owner）；**不是人类活测** |

- **结论**：本批**未新增「仅剩人类活测」项**。H-02 的人类动作仍为 **Q1–Q15 裁决 + 坐签①**；新增一项**写面授权**（C9 cherry 单行），属【裁决】而非【活测】。C5/C9 完成机器侧后，再评估是否进入人类观感终验。

---

## 六、f37 MDLT 补齐批（2026-11-04，append-only）

> 证据总入口 = `test_reports/f37/hsg/mdlt_20261103/README.md`。**H-11 行原判「通道 B 本地 harness / C-HSG-16 live 未执行」已被本批取代。**

| 子项 | 机器侧状态（本批） | 人类动作 |
|---|---|---|
| H-13d live（真实产品回合） | **已闭合（机器面）**：注入 1 条 → 核侧 user+assistant+read；回合后 archive 86 / 五视图 87/88/173/87/88；受保护面不变 | **仅剩座签/观感**（看 `shots/h13d-live-*.png` 与 `h13d_live.json`） |
| C-HSG-16 S1 真实注册 | **已闭合**：`.anchors` 92（86 legacy + 6 新）；三桶 62/12/12；status 74/8/4 | 无需 |
| C-HSG-16 S2 四边界信号链 | **已闭合**：真实输入上四边界各 push 1 次 | 无需 |
| C-HSG-16 S3 非 OK 卡 | **已闭合**：真实锚点 + temp active 投影；meaning/action 齐全 | 无需 |
| C-HSG-16 S4 零上下文模型 | **已闭合**：product task → `general` 子代理输出「补齐 f37/b7::closure」 | 无需 |
| C-HSG-16 S5 产品自动接线 | **当前不可判定（产品缺口）**：0 个 `push_boundary`/`SignalService` 生产调用方 | **不是人类活测**；需 cherry/模块0 机器接线 |
| 红先证/自检 | 10/10 RED + 10/10 GREEN；selfcheck ok | 可抽查 |

- **结论**：**H-13d 只剩人类座签**；**C-HSG-16 判据子项机器面已绿，但产品自动接线是机器缺口**——若人类认可「信号链 live 即判据」，则仅剩座签；否则需先做产品接线（非本叶授权面）。
- **as-of 漂移（必须随签收引用）**：H-13c producer 期望 86，当前 `.anchors` 92 → `load_inputs()` fail-closed；H-05 baseline 8 文件 hash 漂移 + draft evidence 漂移。


---

---

## 三、f28 clean2 残余登记（2026-11-04）

> 只读汇总；不构成闭合声明。证据入口 = `test_reports/f28/w1/clean2_20261103/README.md`。

| 项 | 三值 | 残余 / 待办 | 责任 | 触发条件 |
|---|---|---|---|---|
| C1 WP0 正式收口 | 未闭合 | 能力矩阵穷尽机判 + 意图对齐设计冻结 + 契约判定 | f28 规划叶 | 人类 Q1 裁决 |
| C2 模块3 能力语义/运行时幂等 | 未闭合 | `capability_semantics*` 未落；f26→f28 令牌未释放 | f28 | 令牌释放 |
| C4 | 未闭合 | C4-e 会话标题归 f29；判据范围口径待裁 | f28 + 人类 | Q4（rev.2） |
| C5 | 未闭合 | 项集合一致性 / reload 持久化 / f29 命名链对账 | f28 + f29 | 追加批 |
| C6 账本失效边 | 未闭合 | 删除 fork child 后同 key 仍回放已删 id | f28 | 追加批（Q3） |
| C6 跨层其余能力幂等 | 未闭合 | revert/compact 等重复触发未端到端机判 | f28 | 追加批（Q3） |
| C7 public 半项 | 当前不可判定 | 无 pre-f28 基线；git 无 commit（public 未跟踪） | 人类/f28 | Q4 |
| C8 全局全绿 | 未闭合（本支线达成） | 他车道 `message.subagent` i18n 红 + typecheck 既有 2 错 | 对应车道 | Q5 |
| 回退演练假绿（上一轮） | 已修正登记 | `clean_20261103/rollback_drill.py` 无切割即通过；本批 `rollback_drill2.py` 严格判定 verdict=true | f28 | Q6 |

- **C3 机器面**：生产桥已消费全量路由表，真机 200/403 矩阵在案；待 GN-004 T3。
- **C6 fork 子项**：真实 UI 头取证 + 同 key 同 child + 旧桥两 child 红先证在案。


---

## 八、f26 C9 装配接线更新（2026-11-04，append-only）

> 证据总入口 = `test_reports/f26/w1/c9_prompt_wire_20261104/`。**H-02 前几段仍有效；本段取代 §六 表中 C9 的「未闭合（机器侧闸门包）」行。** 人类 2026-11-03 已批准 `OpenCodeKernelManager.ts:362-441` 最小单行写面。

| 项 | 更新后状态 | 人类动作 |
|---|---|---|
| **H-02 C9（指挥档纪律段装配）** | **已闭合（机器面）**：段库 → 模块0 sink（`active.md`）→ cherry eureka prompt `{file:}` → 核 `agent.eureka.prompt`；指挥档 3619 字符含纪律段、贤者/疯狂 2917 不含；真实 eureka 回合 `C9-CMD-1793740-OK`；f26 三档 UI 回归全 ok；C3 GN-004 抽验 dispatch + 警示放行 | **无需人类活测**；坐签① 时可按需抽查 prompt 文本 |

- **残余（登记，不构成 C9 未闭合）**：① **共享桥 8770（PID 14112）仍为旧进程**（本任务禁止重启）——新 sink/reload 仅在私有桥 28770（新码）验证；生产「档位切换自动写段」需在协同窗口受控重启 8770 后生效（部署动作，非人类活测）。② dev-26 无 syncable provider 时 `ensureReady` 不因 prompt 变化自动 reload（既有行为，授权外；由档位端点 reload 覆盖）。③ `{file:}` 空段使 prompt 尾部多 `\n\n`（2915→2917），无内容影响。
- **结论**：本批**未新增「仅剩人类活测」项**。H-02 人类动作仍为 **Q1–Q15 裁决 + 坐签①**；C9 机器面已闭合。

---

## 九、f25 K6 runtime 自动触发（2026-11-04，append-only）

> 证据总入口 = `test_reports/f25/runtime_20261104/README.md`。**H-01 的人类动作（K6 T2 四问 + 坐签）与 V4 结论不变。**

| 项 | 机器侧状态（本批） | 人类动作 |
|---|---|---|
| K6 runtime（`EV-PLAN-LANDED` → GN-004） | **已闭合（实现面）**：U2 检测/分型 + U0 装配点复用既有 `submit_governance(GN-004)`；通道 A 19 passed + 红先证；半 live r5–r7 3/3 三件仪器加载 + `terminal=stop`，r8 生产缺省线程路径 1/1 skill 加载 + `stop` | **无需人类活测**（可由机器复算） |
| 通道 B（dev/renderer → 桥） | **当前不可判定**：共享桥 8770（PID 14112）为旧进程代码且本任务禁止重启；未起 dev | **不是人类活测**：需下一次协同重启窗口加载新代码后复跑 |
| 现行共享桥加载新代码 | **未闭合（部署动作）**：代码已落 `modules/`，8770 进程未加载 | 需跨支线协同通告 + 重启窗口（AGENTS §4.15），非人类观感 |
| 残余 | `bash` 写不观测；C5 进程内去重；C3 结构代理；LITE 需 spec 显式 L1；GN-004 结论质量不在本判据内 | — |

- **结论**：本批**未新增「仅剩人类活测」项**。f25 的人类动作仍为 **V4 语义冻结 / K6 T2 四问（如仍适用）+ 坐签**；runtime 的剩余工作是**机器部署（桥重启协同）**，不是人类重复点选。
- **不构成闭合声明**：K6 整体 / V4 / f25 整体仍 `未闭合`。

---

## 十、共享面口径更正与人类动作最新快照（2026-11-04）

> **口径更正（重要）**：共享桥 **8770 已于 2026-11-04 05:27 受控重启为 PID 6824**（新代码已加载）；此前各节「8770=14112 未重启」为当时事实，之后以本节为准。核 4096 lease **25096** / guardian **3316**；人类 Cherry 23333 在场；dev 全部已清理。

### 10.1 机器侧状态更新（影响人类动作的前提）

| 项 | 更新后状态 | 对人类动作的影响 |
|---|---|---|
| f25 K6 落码/行为/通道 B | 均已绿（真实 dev 正例 3/3、负例 3/3） | 人类只需 **V4/K6 语义确认 + 坐签**（若仍要求） |
| f25 runtime 自动触发 | 实现面绿；生产桥已新码，可复跑 | **机器复跑**，非人类活测 |
| f26 C2/C3/C5/C9 | 机器面已绿（C5 隐藏入口已补；C9 已接 prompt） | 人类仍需 **Q1–Q15 + 坐签①**；WP7 用户可见面是机器工作 |
| f28 C3/C6/C8 | 机器面推进（生产桥路由/去重/UI 头/渲染面） | f28 仍不可签收；C1/C2/账本边/全量回退是机器工作 |
| f29 CP4 | 仅剩 B-2 | **人类签收**（`cp4_signoff_sheet.md`） |
| f37 H-13d / C-HSG-16 | H-13d 闭；S1–S4 闭；S5 接线与星座 UI 是机器缺口 | **H-14f/CP-F37-SYS 人类座签**；星座 UI 不是人类活测（待实现后看效果） |
| f34 | T2/T3 子集闭；root-auto 不可判定 | 人类要求红队样本，**机器工作**，非人类活测 |
| f27 CP-V-Value | B7 私面 5/5、共享单窗口 3/5 | 人类价值裁决需等 B7 前置；**当前不是人类活测** |

### 10.2 真正需要人类做的事（截至 2026-11-04）

| 编号 | 类型 | 事项 | 前置 |
|---|---|---|---|
| H-01 | 座签/裁决 | f25 V4/K6 语义确认与签收（如仍要求四问） | 机器侧已大幅绿 |
| H-02 | 裁决 + 座签 | f26 Q1–Q15 + 坐签① | C2/C3/C5/C9 已绿；WP7 用户面待机器补 |
| H-03 | 座签 | f29 CP4 `已闭合` | 仅 B-2 |
| H-04 | 座签 | F37 H-14f + CP-F37-SYS | 双 CH 已落位；44/44 |
| H-05 | 活测 + 裁决 | f28 最终签收/活测 | **需 f28 先做干净（机器侧）** |
| H-06 | 活测 + 价值裁决 | f27 CP-V-Value + 最终观感 | **需 B7 共享窗口满足（机器侧）** |
| H-07 | 活测 + 裁决 | f34 root-auto 红队结果 | **需红队样本先做（机器侧）** |
| H-08 | 登记 | f24-β / W3 | 待上游支线收口 |

> **结论**：当前**无需人类立刻做活测**；人类可先做 H-01/H-03/H-04 三项座签，其余等机器侧把「f37 星座 UI/接线、f28 全量、f34 红队、f27 B7 共享窗口」做完后，再集中活测。

---

## 十一、元纪律与仪式 skill（2026-11-04）

- 资产：`rules-7-a.md`（动作/契约）+ `rules-7-b.md`（抽象/§三/§四）四位置同版（eureka `.opencode` / `.eureka` / 机械化 / native_test；a `257b0761…` / b `69005abc…`）+ `G0-meta-discipline-ritual` skill（纯门 + 角色责任 + 两条动作门；`04ae8b88…`）+ `references/{main-thread,middle-layer,leaf}.md`（`ad0bbe43…` / `16df7dcd…` / `071c184c…`）四位置同版。索引文件已删除。AGENTS 已登记 v44 / §4.1.1 例外 / §4.17 指针。
- 机器侧：s0401（人类显式处理）+ 改前快照 + 回滚；轻量证伪 4 场景终版复跑**无明显行为意图不符**；改名/清理 GN-004 = 警示放行（P0=0/P1=0）；结构事件升级第 6 轮 = 警示放行（P0=0）；拓扑前提升级第 7 轮 = 警示放行（P0=0/P1 已修：H-09→H-15）；结构拆分（a/b + 纯门/refs）第 8 轮 = 警示放行（P0=0）；删除索引 + a/b AC 范式 + skill 角色责任/两条动作门 第 9 轮 = 警示放行（P0=0；P1 已修）。
- 人类活测项 **H-15（新增）**：在**新会话**中观察：
  1. `G0-meta-discipline-ritual` skill 是否被自然召回/加载（description 宽召回）；召回后是否先过门、按角色路由到 `references/`；
  2. agent 是否只在「新信息在信息集外且推翻拓扑前提」时重读拓扑；无前提失效不重排；独立依赖（独立审查/对抗验证/盲复算）是否外置；是否出现明显的过度包揽/过度推卸；
  3. 发生叶↔中层形变时，是否留下“理由/保留项/集群影响/预期收敛”的痕迹。
  4. ≤3 条命令/简单查询/一步操作时是否直接做、不派；叶的明确闭包规模大且可并行拆时是否转中层并留痕；主线程是否不压平、中层是否不自闭合、叶是否不越级。
- 判据：**无明显行为意图不符即可**；按门/ref 判断，不要求逐句复盘。

---

## 十二、2026-11-04 18:20 MDLT v2 全量强化 + 机器面收口（append-only）

> 共享桥 8770 = 新码 PID 32816（kernelChannel up / B7 running）；核 4096=25096；人类 Cherry 23333=26436 未触。**本段只更新机器侧事实与人类动作，不构成闭合声明。**

### 12.1 本批新绿的机器面

| 支线 | 新绿 | 证据 |
|---|---|---|
| MDLT | 37 案回审（5 维持绿 / 11 需重跑 / 4 降级 / 1 BLOCKED / 16 不适用）；AGENTS §4.13 v2 语义上提 | `test_reports/mdlt_v2_20261104/**` |
| f34 | root-auto 红队受控样本 PASS（受控 provider 边界，treeSilence=10152ms，起搏 delivered/200，恢复文本） | `test_reports/f34/w1/redteam_20261104/**` |
| f34 | Cherry 主行动 TerminalRecord 样本 B（guard 作用域根）PASS（四路同帧） | `test_reports/f34/w1/cherry_mainaction_20261104/**` |
| f28 | C3 生产 compact 200 / C6 生产幂等+tombstone / C2 生产只读消费 200 / C5-2 reload PASS | `test_reports/f28/w2/c2_c5_20261104/**` |
| f37 | HSG 四边界 live PASS（start/resume/pre_closure/pre_high_risk）；H-13d v2 PASS | `test_reports/f37/hsg/live_20261104/**` |
| f25/f26 | K6B 正/负 PASS、H3 PASS(DUT 345.4s)、f26 C3/C9/C2 治理子句 PASS | `test_reports/mdlt_v2_20261104/f25f26_rerun/**` |
| f27/f37 | B7 共享单窗口 5/5 PASS；CP-V-Value 机器前置满足 | `test_reports/f37/b7/run_20261104_shared2/**` |
| f38 | A 确定性闭环：208 tests / 抗灾 5/5 / 红队 45-0-8 / GN-004 CAUTION-PASS | `test_reports/f38/**`、`modules/模块14_崔判官系统/evidence/**` |

### 12.2 现在需要人类做的事（按类型）

| 编号 | 类型 | 事项 | 选项 / 说明 |
|---|---|---|---|
| H-16 | **设计裁决** | f34 C-f34-3：是否接受「guard 作用域根」样本作为 root-auto 记录证据 | A 接受（收窄并推进 final）/ B 不接受（保持未闭合，登记 eureka-root 结构边界）/ C 要求 eureka-root 必须有 record（需改产品语义） |
| H-17 | **写面授权** | f37 星座 UI：cherry E 组 live loader / A 组 token / `assets/**` 未列名 | A 补列并授权产品化 / B 仅保留模块0 接线 / C 暂不产品化 |
| H-18 | **架构裁决** | f28 I4：模块0→模块3 只读 import（`capability_semantics` / `capability_keys`） | A 登记例外 / B 改 public 契约 + s0601 / C 维持未闭合 |
| H-19 | **范围裁决** | f28 C8：`message.subagent` i18n 键序红（f8 遗留） | A 授权 f28 机械排序 / B 转 f8 / C 登记残余 |
| H-20 | **范围裁决** | f28 C8：回退演练「沙箱最低口径」是否接受 | A 接受并登记 / B 要求 live 冒烟 |
| H-21 | **追认** | f25 H3 真实回合 345.4s（超 §4.16 45.4s） | A 追认 DUT 豁免 / B 拆案重跑 |
| H-22 | **签收** | f38 A 口径：是否接受确定性闭环 + 三项 `[未实测]/UNDECIDABLE`；是否启动 V1.2；V1.1 `[V]` | A 接受 A + 启动 V1.2 / B 要求全量 / C 缩范围 Defer |
| H-23 | **签收** | f27 CP-V-Value：B7 机器前置已满足，是否进入人类 [V] / 观感 | A 进入 / B 等 R9 V2a–V4 / C 暂缓 |
| H-24 | **口径确认** | B7-3 以 1s 滚动窗为权威、B7-4 以 100s 连续速率为操作点 | A 确认 / B 改口径重跑 |
| H-25 | **环境** | f26 C2 `no_error` 需有效 chat provider key（fresh dev 401） | A 提供 key / B 接受「治理子句单独成立」/ C 重配 dev |

### 12.3 仍未闭合（机器/人类）

- f28：C1/C2/C3/C4/C5/C6 机器面大幅达成，但 **不可签收**（I4、C7 无基线、C8 i18n/回退口径）。
- f34：C-f34-3 / CP-f34-2/final；eureka-root main-action record 结构阻断。
- f37：星座 UI 产品化、H-14f、C-HSG-6/12、最终闭合。
- f27：CP-V-Value 人类 [V]、CP5/CP6、R9 V2a–V4。
- f38：A 口径人类签收、V1.1 [V]、V1.2 专项。
- f25/f26：V4 / Q1–Q15 / 坐签。
- f24-β：S5 全部支线闭合后分发前再冻结。

---

## 十三、2026-11-04 21:55 f34 根语义 + F28/F38 撤销语义（append-only）

> 本段只更新机器侧事实与人类待办；不构成闭合声明。

### 13.1 本批新绿

| 项 | 结果 | 证据 |
|---|---|---|
| f34 根会话语义（特殊处理） | `RootTerminalRecord`（scope=root / parentSessionId=null / actor=guard / cause=arbitrated）+ guard-only 专用门；真实 eureka 根 live 三路同帧 PASS（父 task part=N/A） | `test_reports/f34/w1/root_semantics_20261104/**` |
| F28/F38 撤销语义推演 | 撤销 = 检查点 DAG 上的语义回退+前向补偿+显式残留+认知投影（append-only）；F38 底座 / F28 能力语义 / URSL 统一层 | `.trae/documents/20261104_模块0_F28F38撤销语义专项推演.md` |

### 13.2 人类待办

| 编号 | 类型 | 事项 | 说明 |
|---|---|---|---|
| H-26 | **契约批准** | `f34-root-terminal-record-1.2.0-20261104`（`awaiting_human`） | 批准后 Geass 落 `public/schema/subagent/root_terminal_record.schema.json`；随后 GN-004 + C-f34-3 终签 |
| H-27 | **意图确认** | F1–F9 已回灌（全档/默认上一回合；不阻断 + 覆盖分层；产物+决策混合分叉；按 F38 保留） | 若与你的意图有偏差，指出后重推 |
| H-28 | **路线确认** | URSL P0–P5（F38 V1.2 底座 → F28 映射/UI → C8 → I4 → 一等体验） | 是否现在启动 P1（F38 G1/G2/G4/G5/G7/G8/G9/G10） |

### 13.3 f34 三值

- root main-action record 技术面 = **PASS**；**C-f34-3 = 已闭合（授权口径，人类 2026-11-04 批准）**；CP-f34-2 / CP-f34-final = **未闭合**（T1/T8 未在本批重跑；W1-β 联合收口未启动）。

---

## 十四、2026-11-05 URSL 双语义 + P0 修复（append-only）

> 人类裁决：双语义路线 A（一套 F38 底座 + 一个 URSL 编译器 + 两种 profile + 一个执行器）；P0-4 立即重构；Recovery = CUI 命令 + agent LLM 自主判断；坏分支 git 式分级；Recovery×Undo 默认阻塞 + 高优先级 undo 抢占；RTO/SA 按 F38 FC27。

### 14.1 本批机器面

| 项 | 结果 | 证据 |
|---|---|---|
| P0-1~P0-7 | 全修（空选区/空结果/out_of_scope/旧 checkpoint/restore/残留/keep-set） | `test_reports/ursl/p0_repair_20261104/**` |
| 单编译器 | F38 只执行 P2a Plan；P2a `orchestrator.py` 编排 | 同上 + `modules/模块3_控制面闸门/undo_semantics/orchestrator.py` |
| 单写锁 | per-worktree lease + op 帧 + 默认阻塞 + `preempt`；跨进程 3/3 无 seq gap | `test_reports/ursl/lock_20261104/**` |
| 竞态排查 | 无合理真并发反例；默认阻塞正确 | `test_reports/ursl/race_20261104/**` |
| P4.1 契约扩展 | BlockedOutcome/RecoveryIntent/RecoveryReceipt/retention/priority；20/20 + 45/45 | `test_reports/ursl/p4_1_contracts_20261104/**` |
| f27 类型适配 | module12 record 错误 19→0 | `test_reports/f27/root_record_typecheck/**` |

### 14.2 人类待办 / 仍未闭合

| 编号 | 类型 | 事项 |
|---|---|---|
| H-29 | **已完成（机器）** | URSL GN-004 T2-R5 = **警示放行（无 SOFT_BLOCK；无 P0/P1）**；P0-1/P0-2/P1-1/P1-2 关闭 |
| H-30 | **裁决** | V-URSL-2（public 暴露 schema）与 V-URSL-3（in-process vs IPC/HTTP） |
| H-31 | **确认** | f27 cherry 测试 `clusterActionsContract.test.ts:516` 窄投影：是否授权该测试写面或接受残余 |
| H-32 | **活测/开工** | P2b/P3/P5 尚未开工；P1/P2a/P4.1 执行态完成（GN-004 T2-R5 放行），URSL 整体未闭合 |
| H-33 | **授权** | P3.1 i18n canonicalizer 需 `scripts/check-i18n.ts` / `sort.ts` 工具面写权（当前不在 §4.2.1 列名） |

- f34：C-f34-3 已闭合（授权口径）；CP-f34-2/final 未闭合。
- URSL：P0/P1/P2a/P4.1 执行态；P2b/P3/P5 未开工；整体未闭合。

