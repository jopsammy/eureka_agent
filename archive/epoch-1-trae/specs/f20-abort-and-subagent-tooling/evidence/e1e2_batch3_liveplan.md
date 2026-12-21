# E1/E2 批 3 活测方案（机械活测 MDLT 设计，本波禁执行）

> 本档 = 通道 B 设计稿（触发路径 / 机判判据 / 红先证设计 / 陷阱规避）。**本波严格禁活测**——以下方案待代码相闭合 + 人类放行后由后续波次执行。方法纪律 = 根 AGENTS.md §4.13（器械自检 + 红先证全案强制）+ 族册 `10_机器活测与对账手册.md`。

## 一、方案面总览

| 案 | 覆盖 | 触发路径 | 核心机判判据 |
|---|---|---|---|
| L-1 | E1 级联（主 busy 中人类中止 → 子树全停） | CDP 9333 注入提示词拉起带子会话的长回合 → 渲染层暂停 → 探针对账 | 核侧子树全部 idle；cherry DB 子会话行 `human_aborted`；主进程日志含级联 child id 集合（S4 修复点） |
| L-2 | E2-① fail-close（无映射 id） | preload `interruptGovernanceChild('session_zzz_fake')`（FI-1 复跑） | `{ok:false}` + 桥日志**零** POST（与 FI-1 观测形态吻合）+ 主进程 error 落盘含 reason=no-mapping |
| L-3 | E2-② human_aborted 落账 | 真治理子会话运行中 interrupt → 轮询 | IPC 返回 ok:true；协调器终态 `failed/human_aborted`；sessionStreamIpc ok 覆盖 |
| L-4 | 统一停止通道（task 子会话经治理端点） | 治理上交拉起 task 子会话（无委派块形态）→ 中止 | 「无上交记录」应答不再落 unknown 报错；核真相轮询 settle 为 `failed(human_aborted)` |
| L-5 | R1-F1 回归（abort 持久化） | 主会话流式中中止 → +5s 查 agents.db | `agent_session_id` 映射存在（R1 实测 null 的反面）；cancel 回调 persist 结果日志落盘 |

## 二、器械自检项（每案报结论前必提交）

1. **注入类**：注入提示词在核侧可检索（核 DB `ses_*` 行存在 + part 表含注入文本）。
2. **DOM 类**：目标锚点 querySelector 命中数 > 0（暂停钮/委派块）。
3. **进程类**：dev/核/桥 PID 与 4096/8770/9333 端口 owner 一致（IPv4+IPv6 双栈全 owner 去重，禁 `Select -First 1`）。
4. **reload 类**（如涉及）：`timeOrigin` 已变 + `nav_type=reload`。
5. **日志类**：观测窗内主进程日志**确有新行**（防日志管线死窗被当静默证据——R1-F3/FI-1 两次踩过）。

## 三、红先证设计（两跑制，逐案）

| 案 | RED（反事实断言，期望 AssertionError） | GREEN（修复后期望通过） |
|---|---|---|
| L-1 | 断言「级联日志不含任何 child id」对修复后代码跑 ⇒ 必须红 | 断言含完整 child id 集合 |
| L-2 | 对**未修复**代码跑 fail-close 断言（期望零 POST）⇒ 必须红（现行透传会发 POST，timing:581-601 绿为旁证） | 修复后同断言通过 |
| L-3 | 断言「ok 判定拒绝 human_aborted」对修复后代码 ⇒ 必须红 | ok=true |
| L-4 | 对现行代码断言「task 子会话 settle=failed(human_aborted)」⇒ 必须红（现行为 unknown） | 修复后通过 |
| L-5 | 对未插服务层 persist 的构建断言「abort 后映射即时可查」⇒ 预期红或不可判定（R1 实测 null；现今行已被清理，根因不可判定——红侧只证判据有区分力） | 修复后通过 |

## 四、已知陷阱规避清单（族册 §二 对齐）

- 点击链面会 toggle 面板 ⇒ 中止动作用键盘/探针直调 preload，不走点击。
- 渲染层失焦 rAF ~1Hz ⇒ DOM 断言窗口 ≥1.5s 或强制聚焦。
- 主进程 bundle 不热加载 ⇒ 改 collector/orchestrator 类代码须重启 dev（本批 E1/E2 全在主进程 ⇒ 每轮活测前重启 dev）。
- FI-1 教训：IPC 返回 `{ok:false}` 不等于链路到达 ⇒ 三通道对账（桥日志 POST 计数 + 主进程日志行 + DB 行）。
- 判据区分「压缩/裁剪」类混淆 ⇒ 本批无 UI 几何判据，不适用。

## 五、执行前提（人类放行闸门）

1. 代码相闭合（红先证两跑全录于 `e1e2_batch3_redfirst.md`）。
2. 通道 A 全绿（含既有过饱和套件无新增红——F19 在途红区以基线对照法归因）。
3. F19 支线对 EurekaAgentService 的在途改动落定（或主线程裁决合并序）。
