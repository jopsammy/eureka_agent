# F21 R14 Lane 3（案3 卡顿性能剖析）· 证据索引

> 执行体：general subagent（R14 批 Lane 3）；纪律：纯调查取证 + 量化 + 预案，**零产品代码改动**；单次测量 ≤5min；不重启/不杀进程；CDP 仅内存态注入（`window.__l3` 探针，页面 reload 即消失）。
> 环境：dev vite 5173 / CDP 9333 / 核 4096；人类会话 `session_1791690738141_0nelb8078`（全程已核对并还原）；窗口标题 "Cherry Studio"（PID 8928 main）。
> 本批窗口状态：**全程处于「遮挡（非前台）」态**，仅 M18 起置前——两类数据分别归档并在结论中以「前台态」为准。

## 0. 关键方法学发现（必读——否则误读本批 12:34–13:11 段数据）

**窗口遮挡/非前台态会把渲染层跨进程 IPC 量化到 ~1s 平坦延迟 + 周期性 8s/20s 回传 stall + rAF 1Hz**（Chromium 背景节流/唤醒调控）。实测（`m18_foreground.json`）：

| 指标 | 遮挡态 | 前台态（SetForegroundWindow 后） |
|---|---|---|
| readFile IPC | ~880–1023ms ×12（1 例 **9110ms**） | **3.3–4.4ms**（1 例 21ms） |
| reveal IPC | ~956–1014ms | **1.6–10.7ms** |
| rAF 间隔 | ~1000–1016ms（1Hz） | **16–17ms（60fps）** |
| CDP eval RTT | 0.6ms 基线期 + 8.0–8.6s stall×5-6/分钟（20s 周期） | **0.5–4.7ms，40s+ 零 stall** |

⇒ 人类在用时为前台态，**不得以遮挡态数字判「产品卡」**；同时它是机测新陷阱（跨进程时延类判据在遮挡态不可用），建议并入族手册（见未闭合）。

## 1. live 量化（前台态为主）

| # | 场景 | 证据文件 | 关键数字 |
|---|---|---|---|
| 1 | readFile IPC | `m16_reveal.json` / `m17_ipc.json`（遮挡）/ `m19_fg_remeasure.json`（前台） | 前台 2–4ms；遮挡 ~1s；17 号 9110ms 尖峰 |
| 1b | reveal IPC（消息/裁决链前置段） | `m19_fg_remeasure.json` | **1.9 / 10.7 / 1.6 ms**（前台）；遮挡 ~1s（`m14_switch.json`） |
| 2 | **点文件（树）→ 可见** ×3 | `m19_fg_remeasure.json` clicks | **175 / 264 / 366 ms**；长任务 169/223/256–362ms 与点击同步 |
| 2b | 点文件（初测，混合态） | `m1_clicktree.json` | A 首点 **976ms**（798ms 长任务，未复现）；B/C/D/E 205–334ms |
| 3 | 打字（主会话输入框，逐键同步） | `m9_typing_ab.json` / `m19_fg_remeasure.json` | 单键 11.5–15.4ms；20 键合计开/关 = 205.2 vs 220.4ms（**无差**）；打字窗 2×~220ms 长任务（源未定） |
| 4 | 空闲 10s（面板开+预览） | `m19_fg_remeasure.json` idle | **0 长任务**；measures 仅 36×Update（≤0.5ms） |
| 4b | 空闲 churn（遮挡态） | `m2_idle.json` / `m3_idle_attrib.json` / `m8_idle20.json` | 遮挡期 6–13 长任务/6s（remark 重解析主导，CPU 剖面在案）；重置前/后对照证明与遮挡+CDP 扰动相关 |
| 5 | 点击 CPU 剖面 + React 轨 | `m20_click_prof_fg.json` / `m7_click_prof.json` | 178ms 长任务：remark `go` 27.3ms self＋预览链 styled.div max 147.5ms＋MotionTreeNode×147（~60ms）＋树 echarts…… 详见 §3 |
| 6 | 会话切换 | `m14_switch.json`（数值缺）/ `debug2_session.py`（机制） | 合成点击不触发切换；经 fiber 候选节点（`.ant-dropdown-trigger` onClick）真实切换成功 1 次并已还原；**A/B 数值未取**（未闭合） |

## 2. 对照实验（A/B）

| 实验 | 结果 | 判定 |
|---|---|---|
| 打字：IDE 面板开 vs 关 | 205.2ms vs 220.4ms / 20 键（前台） | 打字不受 IDE 面板影响 |
| 空闲：面板开+预览（前台 vs 遮挡） | 0 vs 6–13 长任务/6s | churn 为背景态伪影 |
| 空闲：树/预览存在性 | 预览 DOM（ide-md-preview）常驻 | 预览为每次面板重渲的重解析源（§3） |
| 主进程 tick 对照 | gate 10s 轮询、watcher 2s 心跳、u6 4s 轮询均无 20s 周期 | 8s/20s stall 非 app 定时器所致（遮挡域） |

## 3. 热点归因（file:line + 量化）

1. **`cherry-studio-v1.9/src/renderer/src/pages/agents/components/idepanel/MarkdownPreview.tsx:27-43`**：FC 无 memo、无解析缓存；父重渲即 `ReactMarkdown`(remark-gfm) 全量重解析。剖面 self-time：remark `go` 27.3ms + `main/compile/subtokenize` 等 ~20ms；对应 178ms 长任务内 JS 主块。
2. **`modules/模块8_IDE协同面/src/IdeEditorPane.tsx:78`**：`useIdePanelStore()` 全量订阅——store 任一 setState（trace 批/gate/fs 刷新）即重渲编辑器→触发 1 重解析。
3. **`modules/模块8_IDE协同面/src/idePanelStore.ts:1135-1137`**：`useIdePanelStore` 无 selector，6 消费者（IdePanel/IdeEditorPane/IdeStatusBar/RefChipsBar/IdeGateBadge/IdePanelDock）全量重渲。
4. **`cherry-studio-v1.9/src/main/services/idepanel/traceAggregator.ts:271-286`**：fs 事件（agent='filesystem'）→trace→200ms 批 setState；repo 持续写入（test_reports 日志 ~65KB/s）为噪声源（本批前台态未见稳态触发，遮挡释放时集中释放——登记）。
5. **`modules/模块8_IDE协同面/src/IdeFileTree.tsx:742-746`**（onSelect→openFile→activeFile→selectedKeys 全树重渲）：M7 measures MotionTreeNode/Item 各 147 次渲染、~60ms；选中文档回执依赖 IPC 完成后提交。
6. React dev 性能轨放大：`client-SAcpObOO.js` addObjectDiffToProperties（props 深 diff）与 GC（~94ms/窗）为 dev 模式附加成本。

**点击 178ms 长任务预算分解**（M20）：预览 Markdown 重解析 JS ~50ms＋预览 DOM relayout/repaint（styled.div 单链 max 147.5ms 含绘制窗口）＋树重渲 ~60ms（部分并行计）＋dev 轨开销。**readFile/reveal IPC 均 <11ms，非主犯**——「卡」在渲染侧。

## 4. 判定

**（c）叠加、以 IDE 面为主**：点文件三入口（资源树/主会话引用/裁决中心）共享 `handleOpenFile→openFile→IdeEditorPane/MarkdownPreview 重渲` 管线——重解析+重渲 0.18–0.37s/次（91KB md 更大）；聊天打字自身 ~13ms/键不卡（前景）；「打字卡/整体卡」强相关于遮挡/后台节流态（IPC ~1s）与偶发长任务碰撞。

## 5. 修复预案（含风险）

| # | 动作 | 收益 | 风险 |
|---|---|---|---|
| 1 | `MarkdownPreview` 加 `memo`＋解析 `useMemo([content])` | 消除每次父重渲的全量重解析（~30–50ms JS + 大 DOM 重排） | 低（纯缓存语义） |
| 2 | `IdeEditorPane` 收窄订阅（selector：markdownPreview/activeFile/file） | 面板 store 噪声不再重渲编辑器 | 低-中（补 selector 测试） |
| 3 | `useIdePanelStore` 提供 selector 变体，6 消费者收窄 | 全局 store 变更不再全量重渲 | 中（跨 6 组件，需红先证） |
| 4 | antd Tree 关 motion / 选中文档轻量化 | ~60ms/点击 | 低 |
| 5 | 点击乐观选中（本地 selectedKeys 先置，IPC 后校准） | 即时行高亮反馈（感知时延↓） | 低（需防回跳） |
| 6 | fs/trace 噪声治理（test_reports 日志路径忽略/时间线隐藏停 ingest） | 消噪声源（放大链根治） | 中（主进程；与 R12A「登记未采纳节流」合流） |
| 7 | 机测纪律补充：跨进程时延类判据禁在遮挡态执行 | 防误判 | 低（写入族手册） |

## 6. 未闭合项

① 会话切换时延**未取到数值**（合成点击不触发；需真实手势或 pointer 序列，A/B 缺）；② 消息路径链接与裁决中心入口**本会话无样本**（无 role=link、无 pending）未实测——链路等价论证见 REPORT §一；③ 打字窗 2×220ms 长任务根因未定；④ 遮挡态 8s/20s CDP stall 全机理未深挖（已定性背景节流伪影，前景 40s 零复现）；⑤ dev 模式 React 性能轨与 HMR 环境放大数字，生产构建未测；⑥ M1 A 首点 976ms（遮挡态、798ms 长任务）未复现；⑦ 全部为单实例观测，未做「同类同机第二实例」对照。

## 7. 现场还原记录（收尾）

- 会话：切换事故（M14 合成点击 item1 → `session_1791693966219_q40d5utdk`）→ **已还原** `session_1791690738141_0nelb8078`（`fix_session.py` 尝试 + `debug2_session.py` fiber 候选点击成功）。
- 面板：面板开 + 树恢复（un-maximize 一次）→ **还原为编辑器最大化=true**；activeFile = `D:/eureka_agent/资本论_读书笔记.md`（原始）；预览 ON；输入框清空（taLen=0）；`restore_ui.py` 终验输出在案。
- 页内探针（`window.__l3`、__l3clickT*、__t1/__t2 等）均为内存态，reload 即消失；未落盘产品文件。

## 8. 脚本清单（scripts/）

`l3lib.py`（共享库）· `recon1-7.py`（侦察）· `m1_click_tree.py` · `m2_idle.py` · `m3_idle_attrib.py` · `m4_ab_idle.py` · `m5_dispatch.py` · `m6_state_clean_idle.py` · `m7_click_prof.py` · `m8_idle20.py` · `m9_typing_ab.py` · `m10_stall.py` · `m11_stall2.py` · `m12_stall3.py` · `m13_dual.py` · `m14_switch.py` · `m16_reveal.py` · `m17_ipc.py` · `m18_foreground.py` · `m19_fg_remeasure.py` · `m20_click_prof_fg.py` · `fix_session.py` · `debug_session.py` · `debug2_session.py` · `restore_ui.py` · `diag_*.py`（诊断辅助）。

## 9. 原始数据清单（raw/）

`recon1.json`–`recon7.json` · `m1_clicktree.json` · `m2_idle.json` · `m3_idle_attrib.json` · `m4_ab_idle.json` · `m5_dispatch.json` · `m6_state_clean_idle.json` · `m7_click_prof.json` · `m8_idle20.json` · `m9_typing_ab.json` · `m10_stall.json` · `m11_stall2.json` · `m12_stall3.json` · `m13_dual.json` · `m14_switch.json` · `m16_reveal.json` · `m17_ipc.json` · `m18_foreground.json` · `m19_fg_remeasure.json` · `m20_click_prof_fg.json`。

> 器械自检注记：长任务/时间戳类判据均带反事实对照（遮挡 vs 前台双态、面板开/关双态、空/忙窗对照）；「路径切换可见」判据以 toolbar `data-path` 命中为准并核验目标文件后缀唯一性；器械假绿防线 = 双态差异必须可复现（若恒定则判器械失效——遮挡态与前台态的天壤差异本身即判据有区分力的证明）。
