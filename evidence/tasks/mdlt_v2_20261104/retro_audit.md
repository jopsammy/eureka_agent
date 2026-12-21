# MDLT v2 既有绿证回审 · 逐支线逐案表

> 机器可读矩阵 = `retro_audit.json`；判据 = `AGENTS.md §4.13` MDLT v2 + `10_机器活测与对账手册.md §B-增补15`。
> 本表只读既有证据；`不适用` = 非 MDLT 或原文已自判不可判定，不计入四值统计。

## 一、总统计

| 结论 | 数量 |
|---|---:|
| 维持绿 | 5 |
| 需重跑 | 11 |
| 降级 UNDECIDABLE | 4 |
| 降级 BLOCKED | 1 |
| 不适用 | 16 |
| **合计** | **37** |

## 二、逐支线

- **f25**：维持绿 0 / 需重跑 2 / 降级 UNDECIDABLE 1 / 降级 BLOCKED 0 / 不适用 1
- **f26**：维持绿 0 / 需重跑 3 / 降级 UNDECIDABLE 1 / 降级 BLOCKED 0 / 不适用 3
- **f27**：维持绿 0 / 需重跑 2 / 降级 UNDECIDABLE 1 / 降级 BLOCKED 0 / 不适用 1
- **f28**：维持绿 0 / 需重跑 2 / 降级 UNDECIDABLE 0 / 降级 BLOCKED 0 / 不适用 4
- **f29**：维持绿 1 / 需重跑 0 / 降级 UNDECIDABLE 0 / 降级 BLOCKED 0 / 不适用 2
- **f34**：维持绿 3 / 需重跑 0 / 降级 UNDECIDABLE 0 / 降级 BLOCKED 0 / 不适用 2
- **f37**：维持绿 0 / 需重跑 2 / 降级 UNDECIDABLE 1 / 降级 BLOCKED 0 / 不适用 2
- **f38**：维持绿 1 / 需重跑 0 / 降级 UNDECIDABLE 0 / 降级 BLOCKED 1 / 不适用 1

## 三、逐案

| 支线 | 案件 | 证据 | preflight | 长轮询 | needle-only | 行为链 | 自检 | 红先证 | watchdog | 四值 | 结论 | 理由 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| f25 | K6B 条件加载（正/负各 3 例） | `test_reports/f25/k6_channelB_20261103/summary_all.json` | partial | 否 | 否 | full | 是 | 是 | 是 | 否 | **需重跑** | 真实 dev 注入→governance_submit→GN-004 链成立，红先证/自检/240s deadline 齐；但前置门缺 agent API、端口三源、provider 三项，且只有三值、无 BLOCKED/UNDECIDABLE 分离。 |
| f25 | H3 现状对齐（真实回合） | `test_reports/f25/w1/h3_channelB_live.json` | partial | 是 | 否 | full | 是 | 是 | 是 | 否 | **需重跑** | 真实注入→Homura 子会话→三件事成立；但单案从 started 20:37:59 到 final 20:45:40 约 461s，超过 §4.16 单次 ≤5min；状态档另记 20:52 与 live 不一致，且前置门不完整。 |
| f25 | K6 runtime 半 live（非 dev/renderer） | `test_reports/f25/runtime_20261104/README.md` | n/a | 否 | 否 | none | 是 | 是 | 是 | 否 | **降级 UNDECIDABLE** | README 自认 dev 渲染层→桥环未覆盖、当前不可判定；半 live 只证明从生产同形状事件到 GN-004 的链路，不能作为完整 MDLT 绿证。 |
| f25 | 2026-11-01 MDLT 计划（未执行） | `test_reports/f25/w1/channelB_mdlt_status.json` | — | — | — | — | — | — | — | — | **不适用** | 原文已判当前不可判定（无 dev 窗口/无 live 授权），无绿证可回审。 |
| f26 | C3 狂奔档 GN-004 派发 | `test_reports/f26/w1/mdlt_20261103/c3_gn004_madness.json` | partial | 否 | 否 | full | 是 | 是 | 否 | 否 | **需重跑** | 真实 dev 注入→governance_submit→GN-004 dispatch→execution_succeeded 成立；但无代码级 watchdog/子进程 timeout，前置门缺 agent API/端口三源/provider，且无四值分离。 |
| f26 | C2 chat 子句（负例） | `test_reports/f26/w1/mdlt_20261103/c2_c5_chat.json` | partial | 否 | 否 | full | 是 | 是 | 否 | 否 | **需重跑** | 真实 chatbox 注入负例（u1_delta=0 / kernel_delta=0）成立；但同 C3，缺 watchdog 与完整前置门/四值。 |
| f26 | C9 指挥档装配（2026-11-04） | `test_reports/f26/w1/c9_prompt_wire_20261104/README.md` | partial | 否 | 否 | full | 是 | 是 | 否 | 否 | **需重跑** | 真实 eureka 回合 + 核 prompt 三档读回 + GN-004 spotcheck 成立；但无全局 watchdog、前置门不完整、无四值分离。 |
| f26 | UI 活测（README 曾称通道 B/MDLT） | `test_reports/f26/w1/ui_live_20261103/README.md` | partial | 否 | 否 | ui_only | 是 | 否 | 否 | 否 | **降级 UNDECIDABLE** | README 标题称“通道 B（MDLT）”，实际为档位/两态 UI 点选 + 开关采样，无提示词注入→agent 行为逐环链；MDLT 结论不成立（其 UI 形态证据可另作 UI 级）。 |
| f26 | C5 入口门 UI 探针 | `test_reports/f26/w1/c5_f25_entry_gate_20261104/c5_gate_mdlt.json` | — | — | — | — | — | — | — | — | **不适用** | 纯 UI 入口显隐/刷新验证，非提示词驱动行为链；不作为 MDLT 绿证。 |
| f26 | C2 六组合矩阵（wp8） | `test_reports/f26/wp8_matrix/channel_b_wp5_wp8_bridge_new.json` | — | — | — | — | — | — | — | — | **不适用** | UI↔桥六组合矩阵，非 agent 行为链 MDLT；UI 级证据可维持其 UI 结论。 |
| f26 | clean 收口（C5/C9 未闭合） | `test_reports/f26/w1/clean_20261103/README.md` | — | — | — | — | — | — | — | — | **不适用** | 无新增 MDLT 绿证；C5/C9 原文未闭合/闸门包，C2 以 UI 矩阵复核。 |
| f27 | R5 F1 真机复验（集群树/子代理） | `test_reports/f27/r5/live/after_fix/live_verify_f1.json` | partial | 否 | 否 | full | 是 | 是 | 否 | 否 | **需重跑** | 真实 dev 注入→general 子代理→树 19 节点/根 running 成立，修复前红与修复后绿有对照；但无完整前置门/全局 watchdog，且为 2026-10-24 旧装置。 |
| f27 | reload 假 working 修复复测 | `test_reports/f27/w1/reload_fix_20261103/README.md` | partial | 否 | 否 | full | 是 | 是 | 否 | 否 | **需重跑** | reload 类器械自检（timeOrigin/nav_type）与跨版本红先证成立，无假 working；但前置门仅 ENV_GATE（无 agent API/端口三源/provider），且无全局 watchdog。 |
| f27 | 终端冻结 UI 实机 | `test_reports/f27/r5/terminal_freeze_real_live_final.json` | none | 否 | 否 | ui_only | 否 | 否 | 否 | 否 | **降级 UNDECIDABLE** | UI 点击终止后的显示采样，无提示词注入、无器械自检/红先证；只能作 UI 观感旁证，不能作 MDLT 绿证。 |
| f27 | B6/技术收尾（通道 A） | `test_reports/f27/final_tech/REPORT.md` | — | — | — | — | — | — | — | — | **不适用** | 纯代码与单测交付，未启动 dev，不构成通道 B。 |
| f28 | clean2 fork/revert MDLT | `test_reports/f28/w1/clean2_20261103/mdlt_dev26.json` | partial | 否 | 否 | full | 是 | 是 | 否 | 否 | **需重跑** | 真实 dev 注入→UI fork/revert→桥/核/账本逐环机判，旧桥红先证成立；但前置门未含 agent API/端口三源/provider，无全局 watchdog，且 C8 回退判据未达成。 |
| f28 | clean compact 200 + 真实回合 | `test_reports/f28/w1/clean_20261103/channel_b_live.json` | partial | 否 | 否 | full | 是 | 是 | 否 | 否 | **需重跑** | 真实注入→compact 200/true + fork 同 key 同 child，旧桥/旧核红先证成立；但前置门不完整、无全局 watchdog/四值，渲染层头仅私有桥代偿。 |
| f28 | C8 回退演练（旧假绿已修正） | `test_reports/f28/w1/clean2_20261103/rollback_drill.json` | — | — | — | — | — | — | — | — | **不适用** | 非 MDLT；旧 routes_removed 自指假绿已在 clean2 修正为严格判定，且 c8_rollback_criterion_met=false，已自降级为“回退判据未达成”。 |
| f28 | WP3 chatbox 菜单（无通道 B） | `test_reports/f28/wp3_chatbox/SUMMARY.md` | — | — | — | — | — | — | — | — | **不适用** | 原文明确“通道 B（MDLT）未执行”；仅静态/单测与 UI 接线。 |
| f28 | WP4 topics / WP5-6 UI 矩阵 | `test_reports/f28/wp4_topics/channel_b_wp4.json` | — | — | — | — | — | — | — | — | **不适用** | UI 状态/菜单矩阵，非提示词驱动行为链；归 UI 级证据。 |
| f28 | C5 wire/agents UI 实机 | `test_reports/f28/w1/c5_wire_20261103/c5_live.json` | — | — | — | — | — | — | — | — | **不适用** | 真实回合 + 菜单点击的 UI 级验证，未见独立器械自检/红先证文档；不按 MDLT 绿证采信。 |
| f29 | WP1 八环 UI 探针（含环 7 不可判定） | `test_reports/f29/w1/mdlt_summary.json` | full | 否 | 否 | ui_only | 是 | 是 | 否 | 否 | **维持绿** | 纯 UI 形态（设置页探测按钮/路由/六标物/init 落盘）验证，§4.13 允许 UI 手法单独收口；环 1 器械自检 + 环 8 红先证 18/18 齐，环 7 已显式当前不可判定。 |
| f29 | WP2/4/5/6 channelB（UI/配置直读） | `test_reports/f29/w2/wp6_channelB.json` | — | — | — | — | — | — | — | — | **不适用** | UI/配置读回与迁移对话框验证，非提示词驱动 agent 行为链；不按 MDLT 绿证采信。 |
| f29 | WP1 首轮（未启动 dev） | `test_reports/f29/w1/channel_B_status.md` | — | — | — | — | — | — | — | — | **不适用** | 原文已判当前不可判定（挂点缺失、未启动 dev），无绿证。 |
| f34 | T3-5 严格覆盖（guard subtree） | `test_reports/f34/w1/clean_20261103/T3/t3_5_terminal_events_strict.json` | full | 否 | 否 | full | 是 | 是 | 是 | 是 | **维持绿** | 真实模型/核/子代理注入 + guard 驱动四层链；preflight（端口/owner/lease/sidecar/资源）、300s case deadline + 600s watchdog、12/12 自检、红先证、四值分离齐。 |
| f34 | CASE0FG2 前台卡死解锁 | `test_reports/f34/w1/clean_20261103/CASE0FG2/case0fg2_unlock.json` | full | 否 | 否 | full | 是 | 是 | 是 | 是 | **维持绿** | 真实前台 task→子 bash sleep 120→guard 仲裁→父 task settle→根恢复；preflight/止损/自检/红先证齐。 |
| f34 | ROOTGATE 严格门样本 | `test_reports/f34/w1/clean_20261103/ROOTGATE/root_gate.json` | full | 否 | 否 | full | 是 | 是 | 是 | 是 | **维持绿** | 真实根 busy 样本只到严格门（root_strict_pending / 未终止），原文未把 root-auto 冒充绿；在“严格门样本”范围内维持绿。 |
| f34 | f34e fake harness（通道 A） | `test_reports/f34/f34e/REPORT.md` | — | — | — | — | — | — | — | — | **不适用** | fake 核/桥 harness，原文自认真实 MDLT 未跑；2026-10-21 补跑为旧口径，不按 v2 绿证采信。 |
| f34 | 2026-11-03 T3 layered/record（支撑证据） | `test_reports/f34/w1/t3_live_layered_20261103/live_layered_strict.json` | — | — | — | — | — | — | — | — | **不适用** | 作为 clean_20261103 T3-5 的前序支撑，不单独重复计数。 |
| f37 | H-13d live 真实产品回合 | `test_reports/f37/hsg/mdlt_20261103/h13d_live.json` | partial | 否 | 否 | full | 是 | 是 | 否 | 否 | **需重跑** | 真实 dev 注入→eureka 回合→read 工具→HSG archive 86/五视图，注入/核/受保护面自检与 10/10 红先证齐；但前置门缺 agent API/端口三源/provider，且无全局 watchdog/四值。 |
| f37 | H-13d local harness（标题称 MDLT） | `test_reports/f37/hsg/h13/d/channel_b.json` | none | 否 | 否 | ui_only | 是 | 是 | 否 | 否 | **降级 UNDECIDABLE** | 原文自标 local_harness_mdlt / not_product_dev=true，是本地 dist harness 的 UI 交互，不是产品 dev MDLT；标题中的“channel B（MDLT）”应降级为本地 harness。 |
| f37 | H-11 本地 harness / 入口速度 | `test_reports/f37/hsg/h11/mdlt_entry_speed.md` | — | — | — | — | — | — | — | — | **不适用** | 原文明确 product-live 未执行、counted_as_green=False；仅静态 UI 速度对比，不是 MDLT。 |
| f37 | C-HSG-16 S1-S4 真实信号链 | `test_reports/f37/hsg/mdlt_20261103/chsg16_live.json` | partial | 否 | 否 | full | 是 | 是 | 否 | 否 | **需重跑** | 真实注册/四边界 signal_api/零上下文 general 子代理成立；S5 产品自动接线已自判当前不可判定；缺完整前置门、全局 watchdog 与四值。 |
| f37 | B7 桥容量五项 | `test_reports/f37/b7/run_20261104/SUMMARY.json` | — | — | — | — | — | — | — | — | **不适用** | 桥连接/容量探针，非 MDLT；共享窗口 B7-3/B7-4 已自判当前不可判定。 |
| f38 | CUI MDLT v2 主跑（dev-31） | `modules/模块14_崔判官系统/evidence/cui/live/summary.json` | full | 否 | 否 | full | 是 | 是 | 是 | 是 | **维持绿** | v2 范本：preflight 三源/agent API/eureka 真实 UI/路由/provider/输入口/资源全过；动作-读回、120s watchdog、四值、红先证、weak attempt 归档齐。注意 stability=FLAKY，attempt2 有 D_end 产品可见异常。 |
| f38 | dev-30 recon（BLOCKED 参考） | `modules/模块14_崔判官系统/evidence/cui/live/recon.json` | failed | 是 | 否 | none | 否 | 否 | 否 | 是 | **降级 BLOCKED** | 事故现场：madokaEnabled=false、路由 #/、api 23363 vs 实际 23334、agent API Network Error；正确判 BLOCKED，不是产品红/绿。作为 v2 前置门必要性的参考样本，不计绿证。 |
| f38 | attempt1 needle>0 弱判据（已归档） | `modules/模块14_崔判官系统/evidence/cui/live/run_attempt1_weak_criteria.json` | — | — | — | — | — | — | — | — | **不适用** | 原文已归档为弱判据、不计严格通过；是“needle>0 假绿”的真实反例。 |

## 四、缺证据检查

- 全部 `evidence` 路径存在（见 `retro_audit.json.cases[].evidence_info`）。
