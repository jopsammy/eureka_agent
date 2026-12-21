# S5 双通道审计（只读证据叶）

> **性质**：只读审计。未起 dev、未连 CDP、未碰共享核 4096 / 桥 8770 / 人类 Cherry 23333；未改任何锚点 / 代码 / `public/`；未 git 提交。
> **审计时点**：2026-11-04（以被引证据文件 mtime / 文中 as-of 为准，不重写证据）。
> **判定口径**（AGENTS §4.10 / §4.13 / §4.14）：
> - **通道 A** = 受控环境机械化测试（单测 / 契约 / 静态断言 / 故障注入 / 对抗用例）。
> - **通道 B / MDLT** = **提示词注入 → 真实 agent 行为 → 可观测结果逐环机判**。**纯 UI 点选 / 开关面板 / 本地静态 harness 不算 MDLT**；单次绿不算窗口化。
> - 三值：`已闭合` / `未闭合` / `当前不可判定`；无法判定不冒充红/绿。

---

## 一、结论摘要

| 支线 | 通道 A | 通道 B / MDLT | 支线结论 |
|---|---|---|---|
| **f26 模式与启闭** | 各 WP 单测/契约/静态断言多数绿；`typecheck:web` 2 条他支线既有红 | **严格意义未做**：只有 UI 点选 / 相位采样 / 桥回读，无“提示词注入 → agent 行为”证据；C3/WP7/WP9/C9 行为面缺失 | **未闭合**；不可整支签收 |
| **f37 Homura-s-gun（HSG）** | **通过**：H-11 A 67/67（+2 declared-only 不计绿）、W1~W5 已闭合、CP-F37-SYS 机器 15/15 | **部分**：H-11 B 22/22 为**本地静态 harness**；H-13d 产品 dev 为**只读 UI 点选**（`session_messages_sent=0`、`product_turns_run=0`）；**C-HSG-16 真实会话四边界 live 未执行** | 通道 A 通过；严格 MDLT **未通过**；H-14f 待人类审阅 |
| **f29 运行时配置** | 做（WP1/WP2/WP4/WP5/WP6 单测、契约、24 格矩阵、红先证） | **混合**：WP2 迁移为**真实模型回合**（38/38）；WP1 为 UI 探针八环；WP5 24 格为 **manifest/resolver 层 + 夹具**，非真实 masked kernel 端到端、非提示词注入 | **CP4 只差人类收口裁决（按其登记边界）**；**f29 整体不是只差人类**（CP2 WP7/WP8 未启动、CP3 WP9 未启动、CP6 未达） |

**“只差人类座签/活测”项数**：主矩阵中 **5 项**（详见 §五）：
f27 CP-V-Design（Gate D 裁决）、f29 CP4（B-2 收口）、f34 W1 同窗子集（T2 + T3-1/2/4）、f37 CP-F37-SYS/H-14f（人类审阅）、f37 C-HSG-6（legacy 分类人类复核）。

---

## 二、主矩阵

### 2.1 f25-eureka-planning-system

| 支线 | 判据 / 检查点 | 通道 A（做/未做/部分，证据） | 通道 B / MDLT（做/未做/部分，触发路径 + 机判 + 证据） | 是否只差人类活测 | 结论 |
|---|---|---|---|---|---|
| f25 | V4 #3 K6 条件加载（T2） | **做（静态面）**：`test_reports/f25/w1/channelA_static.json`（93/93）、`t3_event_eval_v2.json`、红先证 | **未做**：`t3_channelB_prepared.py` 仅 plan/self-check，`--mode execute` 抛 `NotImplementedError`；`t3_channelB_status_v2.json` = `executed=false`、`status=当前不可判定`（缺 dev 窗口 / 模型回合 / GN-004 授权） | 否（还需人类裁 T2 四问 + 机器 MDLT） | **未闭合** |
| f25 | V4 #1/#2/#4/#5/#7 | **做**：`channelA_static.json`、`t1_redgreen_*`、`fc12_reconciliation` | **做（H2/H3 面）**：`h2_channelB.py` 验证入口注入固定规划指令且不自动发送；`h3_channelB.py` **Enter 注入真实回合** + 核侧 `session/{id}/message` 首条 user 对账 + DOM bubble；`h3_channelB_live.json`（`value_len=111`、`red_ok/green_ok`、核侧命中） | 否（已闭合） | 已闭合（文本/静态/对应 live 面） |
| f25 | V4 #6 装配语义 / #8 写边界 C4 发生性 | **部分**：静态闭合；`#8` 观测器未落地 | **部分**：`#6` 无 live 行为对齐；`#8` C4 观测发生性 `当前不可判定` | 否 | **V4 整体未闭合**（缺任一即未闭合） |

> 关键证据：`test_reports/f25/v4_gap_list.md` §一/§三/§四；`test_reports/f25/w1/t3_channelB_status_v2.json`；`test_reports/f25/w1/t3_channelB_prepared.py:1-30,567-600`。

### 2.2 f26-mode-switch-system

| 支线 | 判据 / 检查点 | 通道 A（做/未做/部分，证据） | 通道 B / MDLT（做/未做/部分，触发路径 + 机判 + 证据） | 是否只差人类活测 | 结论 |
|---|---|---|---|---|---|
| f26 | **C1** U7 编译核心 | **做**：`wp1_contract/pytest.txt` 23 passed + 12 subtests；红先证 9/9；V3 契约指纹 | 不需要（编译核心；下游切换归 C2） | 否 | **已闭合** |
| f26 | **C2** 档位×启闭六组合 / chat 子句 | **做**：`wp5_mode_ui`、`wp8_matrix` 桥回读、幂等单测 | **部分**：`f26_live.json` 三档 UI `data-eureka-tier` 与桥 GET 一致（sage→command→madness）、POST 200、无回滚；**但 chat/* 桥仍 `mode=指挥档/狂奔档、active=true`**（`channel_b_wp5_wp8_bridge_new.json`）；**无 chat 态注入观察** | 否 | **未闭合（拆条）**：切换/幂等成立；chat 子句 `当前不可判定` |
| f26 | **C3** 狂奔下 GN-004 在岗 | **做（但无区分力）**：`test_u7_mode_runtime.py` 恒真校验；模块3 353 passed | **未做**：`f26_live.json` 三档 `review_court_active=true` 是**恒真回显**（`u7_mode_runtime.py:90/160-162`）；**无 GN-004 真实派发事件/调度口/日志**；无“必然触发 governance_submit(GN-004)”提示词注入 | 否 | **未闭合**（唯一判据级硬缺口） |
| f26 | **C4** 自压缩门控 + 纪律 | **做**：提示词段 14 passed/3 skipped + 红先证；UI `isCompactionMenuVisible` 15 passed；桥 `self_compaction_exposed` | **部分**：UI 菜单 sage 仅 `[revert,fork]`、command `[revert,compact,fork]`（f28 证据域只读借用）；`summarize_sage=403`；**madness 菜单未直接观测**；**未做提示词注入行为**（C4 是门控面，行为注入非必做） | 否（还缺 madness UI 观测 + Q12 人类追认） | **条件闭合（口径 A 待 Q12）** |
| f26 | **C5** eureka·chat 启闭 | **做**：WP6 单测 14 passed + 3 mount | **部分**：`f26_live.json` leave/enter 相位 + URL + 截图（**UI 相位面成立**）；**“关=原生 chatbox / eureka 独有能力不可达”未成立**：`wp7_capability/SUMMARY.md` 明言核/桥/能力/提示词仍全量存在，**open 30/43**；无 chat 态逐项不可达遍历、无注入 | 否 | **未闭合** |
| f26 | **C6** 拨动机制单一 | **做**：WP4 25 passed + 两态回归 17 passed + 静态断言仅一个 Toggle | **部分（UI 可替代）**：live DOM 同时命中 `[data-madoka-switch]` 与 `[data-eureka-tier]`；组件级 React 点击未单测（纯 UI 形态，UI 证据可覆盖） | 否 | **已闭合** |
| f26 | **C7** 双通道全绿 | **部分**：多数 WP 单测/契约绿；`typecheck:web` 2 条他支线既有红、`prettier` 顶层不可执行 | **部分（非全绿）**：缺 C3 在岗、WP7 用户可见面逐项、WP9 注入、C9 矩阵、WP8 双通道聚合报告 | 否 | **未闭合** |
| f26 | **C8** 回退可执行 + 契约零未授权 | **部分**：f26 自有 3 契约字节一致；`rollback_drill.json` 注入 500 → `visual=error` 约 0.9s、档位/localStorage 不变 | **部分**：`wp8_rollback/` 不存在；整体回退（cherry 渲染 + i18n + 模块7/3）未做；engage 失败回滚 live 不可判定 | 否 | **未闭合（部分）** |
| f26 | **C9** 指挥档语义与行为纪律 | **部分**：WP1 编译产物 + WP9 段库 14 passed/3 skipped + 红先证；三档 UI 顺序单测钉死 | **未做**：三档行为映射矩阵未合并；**无注入活测**（设计分叉→question / 普通推进→不 question）；`collect_segments` 无生产调用方 | 否 | **未闭合（部分）** |
| f26 | 整支 `[V]f26-1` / 坐签① | — | — | 否（C1~C9 未全满足，Q1~Q15 未裁） | **不可签收** |

> 关键证据：`test_reports/f26/closeout_package.md` §二/§四/§六；`test_reports/f26/w1/ui_live_20261103/{README.md,f26_live.json,f26_live.py}`；`test_reports/f26/wp8_matrix/channel_b_wp5_wp8_bridge_new.json`；`test_reports/f26/wp7_capability/SUMMARY.md`。

### 2.3 f27-agent-cluster-tree

| 支线 | 判据 / 检查点 | 通道 A（做/未做/部分，证据） | 通道 B / MDLT（做/未做/部分，触发路径 + 机判 + 证据） | 是否只差人类活测 | 结论 |
|---|---|---|---|---|---|
| f27 | CP-V-Design 设计合规门 | **做**：离线 40/19/21 + 6 files/55 tests；`CP_V_SAMPLES_V2.json` 判别式 11/11；材料层 `CPV_SPLIT_MATERIALS.md` | **做**：`live_r8_20261103` 注入真实提示词委派 `general` 子代理，抓帧级 `coexist/hole_frames/empty_commits/same-frame` + 相位 `idle→preparing→working→idle`；`reload_fix_20261103` 跨版本红先证 | **是（座签/裁决：Gate D 口径确认）** | **条件性可闭合（未闭合）** |
| f27 | CP-V-Value / B7 稳定门 | **部分**：F1–F6 V10.3 未重签；F6 性能重跑未完成 | **未做**：B7 稳定门 **0/5**（单趟<2s / append=0 / CPU 峰值<30% 5min 回落 / 0 客户端 CPU<1% / healthz 200）；V2a/V2b/V3/V4 live 未执行；SI 不可替代共享 8770 | 否 | **未闭合（前置未满足）** |
| f27 | CP1~CP4 检查点重签 | **部分**：R1~R7 证据散在，检查点表未重签 | **未做**：无 T2/T3 型重签记录 | 否 | **当前不可判定** |
| f27 | CP5 / CP6 | — | — | 否（以 CP-V-Value 为门） | **未闭合** |

> 关键证据：`test_reports/f27/closeout_package.md` §二/§三；`test_reports/f27/w1/live_r8_20261103/README.md`（注真实提示词委派）、`test_reports/f27/w1/live/SUMMARY.md`；B7：`.trae/specs/f37-b7-reconcile-overhaul/checklist.md` §六（通道 B `未执行`）。

### 2.4 f28-capability-fusion

| 支线 | 判据 / 检查点 | 通道 A（做/未做/部分，证据） | 通道 B / MDLT（做/未做/部分，触发路径 + 机判 + 证据） | 是否只差人类活测 | 结论 |
|---|---|---|---|---|---|
| f28 | C1–C2 设计/机制 | **部分**：`wp1_mechanism` 20 passed + 红先证；设计仍草案 | **未做**：无行为级 MDLT；C2 能力语义未落运行时 | 否 | **未闭合** |
| f28 | C3 桥层贯通 | **部分**：`test_u0_session_capability_bridge.py` + `test_u0_capability_exposure.py` 27 passed；真机 revert/fork/unrevert/messages 200 | **未做**：compact 无任何 200 证据；生产桥 handler 裸 `_forward_kernel`，不消费 `u0_session_capability_bridge` / `capability_keys`；无桥层幂等账本 | 否 | **未闭合（部分达成）** |
| f28 | C4–C5 渲染层融汇 | **部分**：菜单/桥门控静态测试 16 passed；`useTopic.ts` 零改动 | **部分（仅 UI 点选）**：`ui_fix_20261103/f28_fix_live.json` UI revert/fork 桥 200；`c5_live.json` / `c5_agents_live.json` 两态 badge；**home 面为注入式非有机路径**；**无提示词注入 → agent 行为** | 否 | **未闭合（C5 三面呈现成立）** |
| f28 | C6–C8 幂等/触核/双通道 | **部分**：`wp5_idempotency` 8 passed/1 skipped；`i18n:check` f28 自身键序红；`typecheck:web` 2 条既有红 | **未做**：跨层重复触发端到端幂等未测；回退演练未执行；无双通道聚合 | 否 | **未闭合** |

> 关键证据：`test_reports/f28/closeout_package.md` §二/§八（rev.2 已下调 C3/C5，纠正原“已闭合”）；`test_reports/f28/w1/ui_fix_20261103/f28_fix_live.json`；`test_reports/f28/w1/c5_wire_20261103/c5_live.json`。

### 2.5 f29-runtime-config

| 支线 | 判据 / 检查点 | 通道 A（做/未做/部分，证据） | 通道 B / MDLT（做/未做/部分，触发路径 + 机判 + 证据） | 是否只差人类活测 | 结论 |
|---|---|---|---|---|---|
| f29 | WP1 探测骨架（FC1） | **做**：89/89 通道 A；骨架 8 目录；拒绝零落盘 | **做（UI 探针八环）**：`wp1_channel_B_round2.md` + `ring1~8*.json`；CDP 真机导航→设 root→trigger→`idle→probing→ready`，六对标物与磁盘一致，init/拒绝路径；环 7 EACCES `当前不可判定` | 否（环 7 机器不可判定） | WP1 通道 B GREEN（环 7 例外登记） |
| f29 | WP2/FC2 迁移选择面 | **做**：38/38 红先证、器械自检 | **做（严格 MDLT）**：`wp2_real_migration.py` 流程 = `inject-migration-prompt → wait-turn → reconcile → verdict`；三案真实模型回合 38/38（`case2_rerun_20261103/`） | 否（人类已签 WP2/FC2） | **已闭合（人类 2026-11-03 签收）** |
| f29 | WP5/FC5 – CP4 | **做**：24 格（16 可运行 + 8 N/A）+ 逐格 checks + 红先证 + 器械自检 | **部分**：24 格通道 B 为 **manifest/resolver 层 + 夹具**，非真实 masked kernel 逐格端到端；**非提示词注入**；W-2/W-3/W-4 已登记边界 | **是（座签/裁决）**，但仅按其登记边界 | **CP4 未闭合：唯一门 = B-2 人类收口** |
| f29 | CP2（W2 收口） | **部分**：WP2/FC2 已闭合 | **未做**：WP7/WP8 `未开始` | 否 | **未闭合** |
| f29 | CP3（W3 收口） | **部分**：WP4/FC4 已闭合 | **未做**：WP9 `未启动` | 否 | **未闭合** |
| f29 | CP6 / f29 整体 | — | — | 否 | **未闭合** |

> 关键证据：`test_reports/f29/cp4_final_package.md` §二/§六；`test_reports/f29/cp4_signoff_sheet.md` §四；`test_reports/f29/w1/wp1_channel_B_round2.md`；`test_reports/f29/w2/f29_w2_REPORT.md`；`test_reports/f29/w2/wp2_real_migration.py:1-10`。

### 2.6 f34-subagent-hang-guard

| 支线 | 判据 / 检查点 | 通道 A（做/未做/部分，证据） | 通道 B / MDLT（做/未做/部分，触发路径 + 机判 + 证据） | 是否只差人类活测 | 结论 |
|---|---|---|---|---|---|
| f34 | W1 同窗 T2 + T3-1/T3-2/T3-4 | **做**：`test_f34_hang_guard_logic/integration` + `test_f34_eureka_guard` 90 passed | **做**：T3 conductor **注入分层提示词**（root→A→B→C1,C2 真实 `task` 委派）+ guard 终止 + 核/DB/DOM 四方同帧机判；`t3_record_20261103/` | **是（条件签收/座签）** | 技术面绿，可条件签收 |
| f34 | T1 / T8 | **做（历史）**：2026-10-21/22 B2 证据 | **部分**：旧 guard 代码，`fix_r1~r4` 后未重跑 | 否 | **当前不可判定（W1 同窗）** |
| f34 | T3-5 后代终态 | **部分**：`dom_reobserve.json` 两后代 `failed/terminated` | **部分**：artifact 无 `terminal_events`，覆盖差集无法直接求值；N6/N7/N13 待裁 | 否 | **当前不可判定** |
| f34 | C-f34-3 / C-f34-4 / CP-f34-2/final | **部分**：通道 A 覆盖 A-01~A-N7 | **未做**：根策略真实样本 = `当前不可判定`（fake 不代）；case 0（start_dev/bash 管道持有）复刻无证据 | 否 | **支线总闭合未达成** |

> 关键证据：`test_reports/f34/closeout_package.md` §二/§四/§九；`test_reports/f34/closeout_gate_package.md`；`test_reports/f34/w1/t3_record_20261103/{README.md,T3R/result.json,terminalAttribution_records.json}`；`test_reports/f34/w1/t3_strict_20261103/SUMMARY.md`。

### 2.7 f37-homura-s-gun（含 f37-b7）

| 支线 | 判据 / 检查点 | 通道 A（做/未做/部分，证据） | 通道 B / MDLT（做/未做/部分，触发路径 + 机判 + 证据） | 是否只差人类活测 | 结论 |
|---|---|---|---|---|---|
| f37 | HSG 通道 A（H-11 / W1~W5 / CP-F37-SYS 机器面） | **做**：H-11 A 67/67（+2 declared-only 不计绿）、红先证 29/29；H-08/09/10 复跑 131/119/56；受保护树零改动；CP-F37-SYS machine 15/15 | —（A 面） | 否 | **通道 A 通过** |
| f37 | H-11 通道 B（UI 本地 harness） | — | **部分**：Playwright headless 加载本地静态 harness（临时回环口），13/13 DOM 用例 + 22/22 checks；**非产品 live、非提示词注入**（DECL-B1 明确：真实会话未接线） | 否 | **本地/UI 面通过；严格 MDLT 未做** |
| f37 | H-13d 产品 dev UI | **部分**：24/24 checks + H-13b 12 tests | **部分（仅只读 UI 点选）**：CDP 附着既有 dev 页面，点击 trigger/tabs/gem/Esc/X；`product_dev_archive.json` = `session_messages_sent:0`、`product_turns_run:0`；**未发送会话消息 / 未跑产品回合** | 否 | **P0（archive 86 不可见）不成立；不构成 MDLT** |
| f37 | C-HSG-16 真实 push 四边界 | **做（库级）**：H-09 119/119 + H-11 A | **未做**：真实会话 `session_start/resume/pre_closure/pre_high_risk` 四边界 + 零上下文模型据卡行动未执行；H-11 §五 明确“本地 harness ≠ 产品 live，不代签” | 否 | **未闭合** |
| f37 | C-HSG-6 legacy 分类人类复核 | **做**：62/12/12=86、0 violations | 人类复核（非机器活测） | **是（座签/复核）** | **未闭合（仅差人类复核）** |
| f37 | CP-F37-SYS / H-14f | **做**：机器 15/15 + 44 文档 / 0 violations / coverage 44/44 / fold==replay；`public` 契约已落（as-of 2026-11-03T08:03:01） | —（H-14f = 人类审阅 44 篇真实 task 锚点文档） | **是（审阅/座签）** | CP 机器绿；**H-14f 未审 → H-14/F37 未闭合** |
| f37 | C-HSG-12 迁移/回滚 | **部分**：dry-run 可恢复 | **未做**：真实迁移窗口未执行 | 否 | **未闭合** |
| f37-b7 | B7 稳定门（C-f37-9） | **做**：W1~W6 实现层/离线层已闭环 | **未执行**：真实 turn CPU<30% / 客户端 CPU / healthz 等未验证；W7-01/04/05/06 未闭合；`checklist.md §九.2` 记 “通道 B / live = 未执行，按指令不重跑” | 否 | **B7 未闭合；R9 L2-LIVE 暂停** |

> 关键证据：`test_reports/f37/hsg/h11/REPORT.md` §三/§五；`test_reports/f37/hsg/h13/d/REPORT.md` §八/§十一 + `product_dev_archive.json`；`test_reports/f37/hsg/h14/e/checkpoint/CP-F37-SYS.md` §一/§四；`test_reports/f37/hsg/h14/f/REVIEW_PACKAGE.md` §五；`.trae/specs/f37-homura-s-gun/checklist.md` §八；`.trae/specs/f37-b7-reconcile-overhaul/checklist.md` §六/§九。

### 2.8 f24-β / W3

| 支线 | 判据 / 检查点 | 通道 A | 通道 B / MDLT | 是否只差人类活测 | 结论 |
|---|---|---|---|---|---|
| f24-β | 分发前最终复跑 / 再冻结（C2b） | **未做** | **未做** | 否（未启动） | **预留 / 未启动** |
| W3 | F37-SYS 收口 → f24-β → S5 T3 → V6 | **部分**：F37-SYS 机器面绿 | **部分**：H-14f 未审、f24-β 未启动、C-HSG-16 live 未做 | 否 | **W3 闸门未达** |

> 关键证据：`.trae/specs/f24-beta-final-freeze/{spec,checklist,tasks}.md`（均写“未启动”）；`.trae/specs/s5-finalization/tasks.md` §W3-TOTAL/§GL-S5-GATE；`.trae/specs/f37-homura-s-gun/checklist.md` §8.3。

---

## 三、三支线重点回答

### 3.1 f26 是否真的没做 MDLT？

**是，严格意义未做。** 依据：
1. `f26_live.py` 未出现任何 `Input.insertText` / `KeyboardEvent` / `nativeInputValueSetter` / Enter 注入；`f26_live.py:200-236` 只做相位采样与 DOM/桥字段读取。
2. `ui_live_20261103/README.md:4` 自述“通道 B（MDLT，CDP 真机 + **提示词注入**/受控点击）”，但同目录证据没有提示词注入；`closeout_package.md §六.1/§六.4` 已改判 C3 无在岗证据、WP9/C9 无注入。
3. C3 只有 `review_court_active=true` 恒真回显（`u7_mode_runtime.py:90/160-162`），无 GN-004 派发事件/日志；C2 chat 子句无注入观察；C5 只有 UI 相位集合；C9 无行为注入。
4. 因此 f26 的通道 B 只能算“UI 点选 / 桥回读 / 相位采样”，不满足 AGENTS §4.13 的 MDLT 定义。

### 3.2 f37 的通道 A 与 MDLT 是否都通过（H-14f / CP-F37-SYS 前）？

- **通道 A：通过。** H-11 A 67/67（+2 declared-only 不计绿），红先证 29/29；W1~W5 已闭合（CAUTION-PASS）；CP-F37-SYS 机器面 15/15、44 文档 0 violations、coverage 44/44、fold==replay，且 `public` 契约已落（as-of 2026-11-03T08:03:01）。
- **MDLT：未通过（严格口径）。** H-11 B 22/22 是**本地静态 harness**（DECL-B1 声明真实会话未接线）；H-13d 标题含“MDLT”，但 `product_dev_archive.json` 明确 `session_messages_sent:0`、`product_turns_run:0`，仅做只读 UI 点选；**C-HSG-16 真实会话四边界 live 未执行**。按 AGENTS §4.13，UI 点选/本地 harness ≠ MDLT。
- 因此：**H-14f 之前，f37 是“通道 A 绿 + 通道 B 本地/UI 部分绿”，不是“双通道全绿”。**

### 3.3 f29 是否只差人类活测/签收？

- **CP4：是，只差人类收口裁决（B-2）**；证据侧 A1–A12 / B-1 / W 项已闭环，GN-004 两轮 CAUTION-PASS，`cp4_signoff_sheet.md` 仅剩 H-CP4-1~4 待填。但必须同时引用 W-2/W-3/W-4 边界：24 格是 manifest/resolver 层 + 夹具，**不是真实 masked kernel 逐格端到端**。
- **f29 整体：不是。** CP2 仍 `未闭合`（WP7/WP8 未开始）、CP3 仍 `未闭合`（WP9 未启动）、CP6 未达；f29 不可宣称闭合。
- 严格 MDLT 视角：WP2 迁移是真实模型回合（可算 MDLT）；WP5/CP4 24 格不是提示词注入 MDLT；若人类要求“真实 masked kernel 端到端”，CP4 还需补证（当前仅登记边界）。

---

## 四、矩阵内“只差人类”项汇总

| # | 项 | 人类动作类型 | 机器侧状态 | 证据 |
|---|---|---|---|---|
| 1 | f27 CP-V-Design | 座签 / 裁决（Gate D 口径确认） | 材料层 + ①②③ + GN-004 已齐；①′ 已补源码强证据 | `test_reports/f27/closeout_package.md` §三/§四-D |
| 2 | f29 CP4 | 座签 / 裁决（H-CP4-1~4） | A1–A12 / B-1 / W 项闭环；两轮 GN-004 CAUTION-PASS | `test_reports/f29/cp4_signoff_sheet.md` §四/§五 |
| 3 | f34 W1 同窗子集（T2 + T3-1/2/4） | 条件签收 / 座签（Q3/Q4 另裁） | 技术面绿；GN-004 复审 CAUTION-PASS | `test_reports/f34/closeout_package.md` §九/§十 |
| 4 | f37 CP-F37-SYS / H-14f | 审阅 / 座签（44 篇真实 task 锚点文档） | 机器 15/15 + 语义已裁；`public` 已落 | `test_reports/f37/hsg/h14/f/REVIEW_PACKAGE.md`；`.../e/checkpoint/CP-F37-SYS.md` |
| 5 | f37 C-HSG-6 legacy 分类 | 座签 / 复核（62/12/12=86） | 分类守恒、0 violations | `.trae/specs/f37-homura-s-gun/checklist.md` §一 C-HSG-6 |

> 说明：表内 5 项均为“机器侧已绿、仅剩人类动作”。**f26 收口、f28 收口、f25 V4、f24-β/W3、f29 CP2/CP3 不在此列**——它们仍有机器侧未做项（见 §二）。

---

## 五、“声称做了但实际没做”（含已被后续复核纠正者）

| # | 声称 | 实际 | 证据 |
|---|---|---|---|
| 1 | f26 `ui_live_20261103/README.md:4` 称通道 B 为 “MDLT，CDP 真机 + **提示词注入**/受控点击” | `f26_live.py` 无任何提示词注入代码；仅 UI 点位/相位/DOM/桥读取；C3/WP9/C9 行为注入全缺 | `test_reports/f26/w1/ui_live_20261103/README.md:4`；`f26_live.py:195-236`；`test_reports/f26/closeout_package.md §六.1/§六.4` |
| 2 | f26 `ui_live_20261103/README.md:12/14` 称 “C3 已闭合（字段级）”“C5 已闭合” | C3 字段恒真、无 GN-004 派发证据；C5 仅 UI 相位，能力面 30/43 未门控 | `README.md:12,14`；`test_reports/f26/closeout_package.md §二 C3/C5、§六.1`；`test_reports/f26/wp7_capability/SUMMARY.md` |
| 3 | f37 H-13d 标题/`REPORT.md:26` 称 “UI 产品化验证 / MDLT”“B 机械活测（MDLT）PASS” | 同文件 `:4/:122` 明确“未发送任何会话消息、未跑产品回合”；`product_dev_archive.json` = `session_messages_sent:0`、`product_turns_run:0`；仅 UI 点选 | `test_reports/f37/hsg/h13/d/REPORT.md:1,4,26,122`；`test_reports/f37/hsg/h13/d/product_dev_archive.json:8-9` |
| 4 | f37 H-11 “通道 B = 已闭合（22/22）” | 22/22 是**本地静态 harness**；DECL-B1 明确真实会话未接线；C-HSG-16 live 未执行 | `test_reports/f37/hsg/h11/REPORT.md §三/§五/§六.2`；`channel_b.json.declared_only[DECL-B1]` |
| 5 | f28 首版包 C3/C5 “已闭合” | GN-004 首轮阻断：C3 compact 无 200、生产桥不消费能力路由；C5 项集合/持久化/f29 对账缺；rev.2 已下调 | `test_reports/f28/closeout_package.md §八 8.1 F1/F3` |
| 6 | f34 首轮 C-f34-5 “已闭合” | GN-004 首轮 P0-1 阻断：四锚未写、变更档提前 `[x]`；修正后才闭合 | `test_reports/f34/closeout_package.md §八 P0-1` |
| 7 | f29 CP4 首轮包预写“GN-004 复核结论” | GN-004 首轮 SB-B：复核结论在审查前预写、签收单缺失；已改为引用真实结果与 `task_id` | `test_reports/f29/cp4_final_package.md §4.1` |
| 8 | f37 checklist §三 列出 B-C2-01/B-C3-01/B-C5-01/B-C6-01/B-C7-01/B-C8-01/02/B-C10-01 等通道 B 用例 | H-11 实际只执行 13 个 UI DOM 用例（22 checks）；其余 B 用例未见独立执行证据（`B-C8-02` 零上下文模型读卡无 live 输出） | `.trae/specs/f37-homura-s-gun/checklist.md` §三；`test_reports/f37/hsg/h11/channel_b.json.cases`（13 项，全为 B-01~B-13） |

> 说明：第 1–2 项已被 `f26/closeout_package.md`（rev.3）纠正；第 5–7 项已被各自 GN-004 复核纠正。此处保留，用于“声称—实际”可追溯，不重复判产品红。

---

## 六、不可判定 / 边界（不得沉默）

1. **f26 C2 chat 态档位**：`wp8_matrix` chat/* 仍 `mode=指挥档/狂奔档、active=true`；`u3_control_plane_gate.py:313` 全局 `_DEFAULT_REPLY` → 当前不可判定。
2. **f26 C4 口径 A**：设计档原写“人类口径待裁”，四锚 11-02 晚改“人类裁 A”无裁决 id → 条件闭合（Q12）。
3. **f26 WP7 能力面**：30/43 open，核/桥/能力/提示词仍存在；C5 只认 UI 相位。
4. **f29 CP4 W-2/W-3/W-4**：24 格非真实 masked kernel E2E；global 格无启动侧 mask；五态证据未含 `OPENCODE_CONFIG` 读回。
5. **f37 CP-F37-SYS as-of**：`.trae/specs/**` 并行写入导致证据漂移，分发前须复跑；`H-14f` 未审前不得以 CP 代替 H-14/F37 闭合。
6. **f37 C-HSG-16**：库级/本地 harness 证据不能替代真实会话四边界 live。
7. **f34 C-f34-3/4**：root-auto 为 fake，case 0 无复刻证据；不得以 W1 子集绿代替支线闭合。
8. **f27 B7**：共享 8770 单窗口、真实回合 CPU/healthz 未执行；SI 私面不可替代。
9. **f24-β**：预留未启动；未执行前不得写“分发前最终基线已冻结”。

---

## 七、复算 / 阅读入口（只读）

```powershell
# f25 K6 通道 B 未执行
Get-Content test_reports/f25/w1/t3_channelB_status_v2.json
Select-String test_reports/f25/w1/t3_channelB_prepared.py -Pattern "NotImplementedError|execute_refused"

# f26 UI 活测（无提示词注入）
Select-String test_reports/f26/w1/ui_live_20261103/f26_live.py -Pattern "Input.insertText|KeyboardEvent|dispatchEvent|keyDown|textarea"

# f37 H-13d 产品 dev 未跑回合
Get-Content test_reports/f37/hsg/h13/d/product_dev_archive.json | Select-String "session_messages_sent|product_turns_run"

# f37 CP-F37-SYS 机器输入
Get-Content test_reports/f37/hsg/h14/e/checkpoint/machine_inputs.json
Get-Content test_reports/f37/hsg/h14/e/checkpoint/CP-F37-SYS.md

# f29 CP4 签收单
Get-Content test_reports/f29/cp4_signoff_sheet.md
```

---

## 八、2026-11-04 postscript（f37 B7 五项推进）

> 只追加，不重写上文审计结论；f27 B7 的 0/5 已由本轮推进更新。

- **B7 技术面 = 5/5 真实绿样本**（私面隔离窗口；真实核 4096 + 真实模型回合、0 客户端）；证据 = `test_reports/f37/b7/run_20261104/`。
- **共享 8770 单窗口 = 3/5 绿 + B7-3/B7-4 当前不可判定**（2 被动 SSE 客户端 + bridge idle 20.3%）。
- **f27 CP-V-Value 前置 = 未满足（严格共享单窗口）**；闸门包 = `test_reports/f37/b7/run_20261104/GATE_PACKAGE.json`（A/B/C）。
- 上文 §二 2.3 f27 B7 行与 §六.8 的「共享 8770 单窗口未执行」口径，以本节为准；审计矩阵其余结论不变。
