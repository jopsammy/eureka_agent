---
task: r16_6-dtotal-ddom-causal
type: note（跨断面交接；与四锚同族同目录；不是第五锚）
created: "2026-11-19"
---

# R16.6 · note

## (1) 工程过程

- 2026-11-19：读取指导书原文（§0/§1/§2/§3/§4/§5/§7/§9/§10/§12/§13/§14）；确认 R16.5 交付事实（C0 clean 21：`D_total 481.8 / D_DOM_MO 197.1 / D_DOM_paint 421.8 / A_main 114.6 / B_render 369.3 / D_commit 169.7 / t_first_feedback 6.1`；storm 22：`580.7 / 199.75 / 429.95 / 151.9 / 376.85 / 160.85`；C4 n=9 `D_DOM_MO 218.9`）。
- 2026-11-19：确认共享面现状（只读 attach）：kernel 23336 = pid 9568；bridge 8770 = pid 19076；human Cherry 23333 = pid 6728；dev-58 persist 5231/9391/23391。avail ≈ 7545MB（低于人类记录的 12.2GB，仍 ≥6144 门）。
- 2026-11-19：冻结四锚（spec/topology/tasks/checklist）；登记 H-2/H-5/H-T/H-8/H-O/H-6/H-C2。
- 2026-11-19：offset 69 领用（vite 5242 / cdp 9402 / api 23402+23403）。
- 2026-11-19：三叶并行完成 —— A1 harness（task `ses_e0e0dc574ffeiXgG1KwF8thIa1`，含续接 fixture 臂）、A2 C2（task `ses_e0def0e80ffeeXOBgaAVRNKNGe`）、A3 fixture（task `ses_e0de0e927ffe3bAsqas3Je4aDI`）。
- 2026-11-19：端口 8779 被他线模块13 Homura UI（pid 8128）占用 → 专用 bridge 改 **8780** 并登记修正。
- 2026-11-19：共享 bridge 8770 owner 外部漂移 19076 → **29264**（12:59:55 guardian 重启，非本线程）；采样前重新基线。
- 2026-11-19：`--arm micro --provision` OK；`--arm micro --start` → **BLOCKED(provider apiKey 为空)**。全端口 FREE、无孤儿。

## (2) 交接状态

- 当前节点：**B1b 测量链未闭合 → 全批 `UNDECIDABLE`**（micro pilot 已完成；代表树 0 valid）。
- 三值状态：**未闭合**（代表树 attempted 5 / valid 0）。

### 崩溃恢复（2026-11-19 14:10–14:13 系统崩溃）

- 15 个零填充文件隔离到 `partial_crash/**`（含 c08 的 case/instr/instrument/truth/timeline/frames、blocked.json、state_r166.json、preflight、ring、trace）；`c08` 不进分母、不重跑同号；**未把零填充改写成 0**。
- micro 8 个崩溃前 valid 全部保留；本轮补 6 个 → **14 valid**（OFF 7 / ON 7）。

### H-KEY 解除后的事实（2026-11-19 15:00–16:07）

- `apiKey` len=35（人类恢复）；隔离栈可启动（kernel 23341 / bridge 8780）。
- **micro 2-node pilot**：OFF p50 `D_total 599.9`、ON 417.2；identity max **0.0ms**；node=2/label=1；observer diff −182.7ms（与暖机混淆）⇒ OFF 为基线。
- **代表树（H-T）门 PASS**：`node_count=12`、`label_count=6`（集群全屏后），fixture `rep_tree_trim`（12 sessions，sha `a6f1ae48…`）。
- **代表树测量链未闭合**：既有 root 激活/注入成功（kernel child busy），UI 15s 内 anchor=0（`ui_anchor_zero`）⇒ 无 `t_commit/t_ui` ⇒ 0 valid。
- 环境事实：该实例侧栏会话列表被持久化状态污染（显示 12 个今日 micro id，与 agents.db 不一致）；清 IndexedDB/Local Storage/Session Storage 后仍复现 ⇒ 侧栏点击激活不可依赖，已改为「集群 root 节点存在即视为已激活」。

### 本轮对 harness 的 live 级修正（均在 `test_reports/r16_6/_harness/**`）

1. `raise Blocked(...)`（未定义名）→ 结构化 `BLOCKED` 返回；
2. 既有 root 激活：面板打开后 `[data-cluster-node=<root>]` 存在即视为已激活；
3. 集群全屏读回接受实际 affordance（`紧凑/回到`）并以 `label_count≥2` 为决定性见证。

### 语义标注

- **做到哪了**：micro pilot 14 valid；代表树门 PASS（12/6）；B1d/B1e/B1f/storm 未跑；C2 未 paired。
- **为什么**：代表树注入后的 child 可见性/出现时延未闭合（U5），没有 `t_ui` 就没有 `D_total`；`BLOCKED`/`UNDECIDABLE` 不得写 PASS。
- **未闭合项**：U5；B1a/B1b/B1d/B1e/B1f/storm；paint 自检；C2 paired；代表树 layout_hash。
- **接续入口**：H-U5 裁决 → 在同一代表树上跑通 1 个 valid（anchor 出现 + t_ui 有值）→ 再铺 21+21。
- **四锚已读**：spec.md / topology.md / tasks.md / checklist.md（2026-11-19）。

## 诊断草稿

- **组级口径（冻结 v0）**：`D_total = t_ui − t_decide`；`D_DOM_MO = t_ui − t_commit`；`D_DOM_paint = t_commit → 下一帧 rAF/独立画面`；`A_main = t_decide → t_frame_emit`；`B_render = t_frame_emit → t_ui`；identity 逐样本容差取 `max(2ms, 2%)` 但报告以 2ms 为主判据。
- **代表树**：H-T 明确用产品实际树；若库中无 `label_count>1/node_count≥10` 的真实树，B1b 只能 `BLOCKED(no_representative_tree)`——不得合成（合成本身推翻 H-T）。
- **C2 语义**：开关 OFF 时 `useSubagentRunning.ts` 仍按原路径订阅；ON 时 root 不订阅终态、per-node selector 只提交集群树子树、notify 合并。单行回滚 = 每处加 `if (!R16_6_C2) {原路径}` 或等价早退。
- **测量伪影**：R16.5 `D_DOM_paint` 421.8 与 C4 226.3 差异提示 paint mark 归因未证；B1d 必须用独立画面（screenshot/Chromium frame）同采。
- **storm 不混**：storm 仅 C0 21，作为压力复验；C2 storm 留 R17（H-6）。

## 审查记录

（待 GN-004 追加）

## 终态处理

（未定）
