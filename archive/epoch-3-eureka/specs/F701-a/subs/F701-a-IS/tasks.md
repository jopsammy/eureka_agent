# F701-a-IS · 执行面（tasks.md）

> **共用** `checklist.md` / `../../topology.md`；本文件只列 IS 工作包。
> **定位**：IS 的批次、[P] 组、七项 leaf brief、双通道测试、F40 执行、委派台账、升级与回退。读者 = 接续执行者、调度者。
> **不变量**：`IS-1..IS-7` 编号/语义不变；主 FC4 / FC-IS-1..7 不变；三重语义、代号、MIS、波次、27 叶点不变。
> **纪律**：叶级 brief 未补齐不得 dispatch；未经 V4/IS-CP1b 不得写 IS-P1 产品码。

## 〇、状态标记

- 三值：`已闭合` / `未闭合` / `当前不可判定`；批次级：`未开始` / `进行中` / `阻塞` / `已完成`。
- 禁止把“未开始”写“已完成”，把“不可判定”写“未闭合”。
- “动作完成”≠“闭合”；闭合须 `checklist.md` 独立证据。

## 一、阶段门（先门后活）

| 门 | 条件 | 未过处置 |
|---|---|---|
| **P0 规划门** | 主三件（本目录 spec/tasks/checklist）齐；主四锚未改；本子支线未越界 | 不得 dispatch |
| **IS-P0 门** | 对象模型 + 键/脏集合/算法草案 + 测试桩 + 基线；**不含产品码** | 停在 P0 |
| **IS-CP1b / V4 门** | 对象模型冻结；N 档位 10/20/50/100/160/200；SLO 阈值；路径；采样数；GN-004 + 人类 `[V]` | 不得写 IS-P1 产品码；FC-IS-6 `当前不可判定` |
| **IS-P1 门** | CP1 写面白名单已登记（含 cherry 授权，如需要）；BP 接口**已冻结**；旧 facts 仅允许 IS-P0 场景基线，不得作为 IS-P1 产品码替代 | 停在 P0/CP1b |
| **IS-CP3 门** | FC-IS-1..7 全有独立证据；回归过；F40 证据九件套齐 | 不得进 INT |

## 二、工作包（编号保持）

| 点 | 内容 | 主判据 | 阶段 | 证据 |
|---|---|---|---|---|
| `IS-1` | 场景对象模型（Node/Edge/Label/Camera/Animation/Selection/Terminal + Stats） | FC-IS-1 | P0 | `test_reports/f701a/is/model/**` |
| `IS-2` | 增量 VM：事件→脏集合→批处理→提交预算→状态-only R1–R10 | FC-IS-2 | P0 设计 / P1 产品 | `test_reports/f701a/is/diff/**` |
| `IS-3` | 节点/边（rails）身份/版本增量；结构变更分阶段 | FC-IS-3 | P0 设计 / P1 产品 | `test_reports/f701a/is/node_edge/**` |
| `IS-4` | 标签/相机独立层；相机不被 tick 重置；标签按需重解 | FC-IS-4 | P0 设计 / P1 产品 | `test_reports/f701a/is/label_camera/**` |
| `IS-5` | 终止最小终态优先通道；重树后置；级联顺序 | FC-IS-5 | P0 旧 facts / P1 原生 | `test_reports/f701a/is/terminal_ui/**` |
| `IS-6` | N 档位 SLO（10/20/50/100/160/200）；V4 阈值；大 N 决策 | FC-IS-6 | P1 | `test_reports/f701a/is/n_slo/**` |
| `IS-7` | 旧交互/视觉/可访问性回归 | FC-IS-7 | P1 | `test_reports/f701a/is/regression/**` |

> 不新增叶点；P0/P1 是阶段，不是第八个叶。

## 三、[P] 组（保持）

- `P-IS-1`：`IS-1`（对象模型，单点）
- `P-IS-2`：`IS-2` + `IS-3`（增量 VM 与节点/边；接口紧，文件隔离）
- `P-IS-3`：`IS-4` + `IS-5`（标签/相机 与 最小终态；可并行）
- `P-IS-4`：`IS-6` + `IS-7`（N SLO 与回归；依赖前三点）

**并行合法性（可复算）**：

- P-IS-2：IS-2 写 `domain/isDelta.ts`/`structureState.ts`/`clusterTree.ts` 增量区段；IS-3 写 `view/ClusterTreeCanvas.tsx`/`ClusterTreeIso.tsx`；文件不交，接口 = 脏集合与版本键（先由 IS-1 冻结）。
- P-IS-3：IS-4 写 `LabelLayer.tsx` + camera 区段；IS-5 写 terminal 优先通道 + `preTerminationOverlay` 只读消费；文件/函数不交，接口 = terminal facts + camera/label 只读。
- P-IS-4：IS-6 只测量/报告；IS-7 回归；两者依赖 IS-1..5 产物，且不共享产品写面。
- 若共享文件冲突：先令牌，后写；不得并行改同一区段。

## 四、执行顺序与批次

| 批次 | 内容 | 前置 | 出口 |
|---|---|---|---|
| **B0 = IS-P0** | IS-1 对象模型；IS-2 键/脏集合/预算草案；IS-3 节点/边增量设计；IS-4 标签/相机设计；IS-5 旧 facts 最小终态设计；测试桩 + 基线 | 主三件齐 | P0 设计包；**无产品码** |
| **B1 = V4** | 对象模型冻结；N 档位/路径/SLO 阈值/采样数；GN-004 + 人类 `[V]` | B0 | V4 指纹；IS-CP1b |
| **B2** | IS-1 定型（如 V4 要求）；IS-2 + IS-3 产品码 | B1 + CP1 白名单 | FC-IS-1/2/3 首版证据 |
| **B3** | IS-4 + IS-5 产品码 | B2 接口 | FC-IS-4/5 首版证据 |
| **B4** | IS-6 N 扫描 + IS-7 回归 | B2/B3 | FC-IS-6/7；IS-CP3 |
| **B5** | 人类汇报 + 交 INT | B4 | 汇报包；不宣称全局闭合 |

> 终止叶（IS-5）在 P0 可用旧 terminal facts 做基线；P1 必须接 BP 已确认 `TerminalView`，不得自造终止语义。

## 五、IS-1..IS-7 七项 brief（dispatch 前必填）

> 七项 = 角色/边界、交付物、消费者、验收、失败回退、拓扑依赖、成本窗口；另加写面。缺一项不得 dispatch（rules-7-a §八）。

### IS-1 场景对象模型

| 项 | 内容 |
|---|---|
| 角色 / 边界 | domain 模型 owner；负责 Node/Edge/Label/Camera/Animation/Selection/Terminal/Stats 的 key/字段/版本/owner/生命周期/独立提交矩阵；**不负责** view、调度、终止语义 |
| 交付物 | `domain/isObjectModel.ts`（类型+键+生命周期纯函数）；`__tests__/isObjectModel.test.ts`；对象模型表与版本键说明（回填 `spec §四` 引用） |
| 消费者 | IS-2（脏集合/预算）、IS-3（节点/边）、IS-4（标签/相机）、IS-5（终止）、IS-6（指标对象） |
| 验收 | FC-IS-1.a–e；键函数纯/不抛；生命周期无跨会话复用；独立提交矩阵覆盖七类对象；单测 + 红先证 |
| 失败回退 | 保留现有 `ClusterTreeNodeVM/ClusterTreeVM` 语义；模型为 additive；失败不进入 IS-2 |
| 拓扑依赖 | 无上游实现依赖；只读主 spec §四/§五；与 IS-2 串行（模型先冻结） |
| 成本窗口 | 1 叶；domain + 测试；无 dev 实例需求（renderer-browser 单测） |
| 写面 | `src/domain/isObjectModel.ts`（新）、`src/__tests__/isObjectModel.test.ts`（新）；不改既有导出 |

### IS-2 增量 VM（事件→脏集合→批处理→预算→R1–R10）

| 项 | 内容 |
|---|---|
| 角色 / 边界 | 增量引擎 owner；负责 `IsDelta` 归一、脏集合分类、同 tick 批处理、提交预算/优先通道、状态-only 断言；**不负责** view 渲染、终止 UI |
| 交付物 | `domain/isDelta.ts`（normalize/classify/dirty/batch/budget/verify）；`structureState.ts` 追加版本键/复用辅助；`clusterTree.ts` add-only 钩子；`__tests__/isDelta.test.ts`、`isDiff.test.ts` |
| 消费者 | IS-3/4/5/6；host 接线（IS-2 提供 API，IS-5 走优先通道） |
| 验收 | FC-IS-2.a–f；R1–R10 可复算；ON/OFF 最终 VM/DOM 等价；非终止状态更新同样通过；红先证（全量重建反例必须 RED） |
| 失败回退 | master OFF → 旧路径逐字；脏集合/预算 bug 不影响旧路径 |
| 拓扑依赖 | IS-1 模型；IS-3/4 消费其键；host 接线在 P1（CP1 登记） |
| 成本窗口 | 1 叶；domain + renderer-browser 单测；无 live 需求（live 在 IS-6） |
| 写面 | `domain/isDelta.ts`（新）、`domain/structureState.ts`（追加）、`domain/clusterTree.ts`（仅 add-only）、`view/r13PanelMemo.ts`（追加判据）、`__tests__/is*.test.ts` |

### IS-3 节点 / 边（rails）增量

| 项 | 内容 |
|---|---|
| 角色 / 边界 | 节点/边渲染增量 owner；负责未变化节点对象复用、`IsoNode` 值比较、rails 几何缓存、状态-only 只改 class/属性、结构变更分阶段；**不负责**对象模型/标签求解/终止 |
| 交付物 | `ClusterTreeCanvas.tsx` 节点/rails/camera 区段增量；`ClusterTreeIso.tsx` iso/points 缓存；测试 `isNodeEdge.test.tsx`、`isRails.test.ts` |
| 消费者 | IS-6（N 指标）、IS-7（回归） |
| 验收 | FC-IS-3.a–f；节点渲染体计数 ≤ 脏节点 + 可见 chrome；rails `d` 字符串复用；结构变更只在 `structuralKey` 变化时发生；状态-only R1–R10 |
| 失败回退 | `__eureka_is_incremental=false` → 旧全树；`__eureka_r13_nplus` 仍可作内部对照 |
| 拓扑依赖 | IS-2 键/脏集合；与 IS-4 共享 Canvas 文件 → 区段令牌（rails/camera vs label 调用） |
| 成本窗口 | 1 叶；renderer-browser；N≤20 真机可选 |
| 写面 | `view/ClusterTreeCanvas.tsx`（rails/camera/IsoNode 区段）、`view/ClusterTreeIso.tsx`（iso/points 区段）、`__tests__/isNodeEdge*.test.*` |

### IS-4 标签 / 相机独立层

| 项 | 内容 |
|---|---|
| 角色 / 边界 | 标签与相机 owner；负责 placement/state 分离、per-label bail、label 预算成员增量、cameraV/applyCamera 门控、状态-only 不 fit；**不负责**节点对象/终止 |
| 交付物 | `LabelLayer.tsx` 增量区段；`ClusterTreeCanvas.tsx` camera 区段；测试 `isLabelIncremental.test.tsx`、`isCamera.test.ts` |
| 消费者 | IS-6（label/camera 指标）、IS-7（视觉/交互回归） |
| 验收 | FC-IS-4.a–f；placement key 不含 state；状态-only 重解数 = 0；cameraV 不变；fit 调用 0；相机变更不触发 tree commit；label 预算/leader parity |
| 失败回退 | 子开关 OFF → 旧标签/相机行为；不删预算/leader |
| 拓扑依赖 | IS-2（脏集合/label state key）；与 IS-3 共享 Canvas → 区段令牌 |
| 成本窗口 | 1 叶；renderer-browser + 可选 live 相机动作 |
| 写面 | `view/LabelLayer.tsx`、`view/ClusterTreeCanvas.tsx`（camera 区段）、`__tests__/isLabel*.test.*`、`__tests__/isCamera*.test.*` |

### IS-5 终止最小终态

| 项 | 内容 |
|---|---|
| 角色 / 边界 | 终止 UI 优先通道 owner；负责 confirmed terminal → 目标节点/祖先 stats/入边/label bucket 的最小提交，结构重树后置；**不负责**终止语义/scope/cascade 计算（TX 权威）、桥投影（BP） |
| 交付物 | terminal 优先通道（host 或 module12 store）；`preTerminationOverlay` 只读消费（不改语义）；测试 `isTerminalFirst.test.tsx`、`isTerminalOrder.test.ts`；live 注入 case |
| 消费者 | IS-6（terminal 指标）、IS-7（交互回归）、INT（终态贯通） |
| 验收 | FC-IS-5.a–f；只用 confirmed；`t_terminal_commit < t_retree_commit`；目标 DOM flip 早于 layout commit；级联逐节点；预终止 overlay 不通过本判据；不触发全量 label 重解/fit |
| 失败回退 | 优先通道 OFF → 旧终止路径；BP 接口未到 → P0 旧 facts，标 `当前不可判定` 原生部分 |
| 拓扑依赖 | IS-2 脏集合/预算；**BP 投影的 `TerminalView` + BP 原生 terminal（P1）**；与 IS-4 共享 label 层只读 |
| 成本窗口 | 1 叶；renderer-browser + live 注入；依赖 BP 时序 |
| 写面 | `view/preTerminationOverlay.ts`（只读消费）、host terminal 接线（cherry 需授权/CP1）、`__tests__/isTerminal*.test.*` |

### IS-6 N 档位 SLO

| 项 | 内容 |
|---|---|
| 角色 / 边界 | 测量与报告 owner；负责六档 N 测试设计、FPS/long task/commit/label/camera/terminal 采集、路径记录、V4 阈值对照；**不负责**产品语义修改 |
| 交付物 | N 扫描脚本/case（F40）；`N_SLO.json` + 报告；红先证；大 N 决策记录；证据 `test_reports/f701a/is/n_slo/**` |
| 消费者 | F701-a/PL、人类、INT、GN-004 |
| 验收 | FC-IS-6.a–f；每档 ≥21 有效样本或显式不可判定；路径记录；V4 指纹；未达 `NOT_MET`；不改判据 |
| 失败回退 | 窗口不可用 → `BLOCKED`；样本不足 → `UNDECIDABLE`；不得用合成数据冒充 live |
| 拓扑依赖 | IS-1..5 产物；MB 基线（非阻断）；F40；dev offset |
| 成本窗口 | 1 叶；六档 × ≥21 样本；按 ≤5min/片拆分；资源门 |
| 写面 | `test_reports/f701a/is/n_slo/**`、测试脚本；不改产品码 |

### IS-7 回归

| 项 | 内容 |
|---|---|
| 角色 / 边界 | 回归 owner；负责旧交互/视觉/可访问性/DOM 锚点/回放/归档/reduced-motion；**不负责**新增功能 |
| 交付物 | 回归套件 + 基线（截图/结构/DOM 锚点）；ON/OFF parity；证据 `test_reports/f701a/is/regression/**` |
| 消费者 | IS-CP3、INT、人类、GN-004 |
| 验收 | FC-IS-7.a–f；旧路径 OFF 逐字；无视觉/交互/a11y 回归；label 预算/leader/hover/选中/终止/回放不破 |
| 失败回退 | 回退 IS 场景 P0；不得以“新视觉更好”跳过回归 |
| 拓扑依赖 | IS-1..5；可与 IS-6 并行（写面不同） |
| 成本窗口 | 1 叶；renderer-browser + live 抽查；截图基线 |
| 写面 | `__tests__/isRegression*.test.*`、`test_reports/f701a/is/regression/**` |

## 六、双通道测试计划（缺通道 B = 计划不完整）

| 点 | 通道 A（过饱和机械化） | 通道 B（提示词注入 → 行为链 → 逐环机判） | 证据 |
|---|---|---|---|
| IS-1 | 对象/键/版本/生命周期单测；红先证 | 终止/状态注入 → 对象身份/版本变化符合模型 | `is/model/**` |
| IS-2 | 差分单测；R1–R10；ON/OFF 等价；全量重建反例 RED | 状态变化注入 → 脏集合/提交只触目标；非终止同样 | `is/diff/**` |
| IS-3 | 节点/边单测；引用复用计数；渲染体计数；全量 map 禁止 | 多节点状态变化 → 只更新目标节点/边 | `is/node_edge/**` |
| IS-4 | 相机/标签单测；placement 键；fit=0；per-label bail | 拖拽/缩放/状态 tick → 相机稳定、标签不重解 | `is/label_camera/**` |
| IS-5 | 最小终态顺序测试；F6 断言；级联 | 终止注入 → 最小反馈先于重树；级联顺序 | `is/terminal_ui/**` |
| IS-6 | N 扫描；FPS/long task/commit/label/camera；路径 | N 档位终止/状态注入；逐环机判 | `is/n_slo/**` |
| IS-7 | 视觉/交互/a11y 回归；ON/OFF parity | 旧路径回归；面板开关/选中/回放 | `is/regression/**` |

**通道 B 必判环**（以终止为例）：

1. 注入提示词 → 真实 agent 行为 → 终端确认；
2. `TerminalView`（BP）确认事实；
3. 目标节点 state/terminated + 最小 overlay；
4. 祖先 stats / 入边 / label bucket；
5. 结构重树/布局后置；
6. 最终 DOM 锚点与视觉终态；
7. `D_total`、`t_terminal_commit`、`t_retree_commit` 记录。

## 七、F40 执行配方（唯一入口）

```text
python test_reports/_harness/test_entry_adapter.py \
  --script <case script> \
  --case-timeout-s 120 --whole-timeout-s 300 --step-timeout-s 30 --stall-s 30 \
  --rss-limit-mb 1024
```

- 默认墙：case 120s / whole 300s / step 30s / stall 30s；>120s 或 >300s 须审批；>5min 须人类该轮显式授权。
- 每 case 证据九件套：`result.json` / `time_wall.json` / `preflight.json` / `cmd.json` / `stdout.log` / `stderr.log` / `progress.txt` / `resources.json` / `orphans.json`。
- 六值：`PASS / FAIL / BLOCKED / UNDECIDABLE / STALL / TIMEOUT`；不得把超时写空/False。
- 清理：只按适配器记录的 PID 树；禁止按名/端口模糊杀；不碰 dev/共享核/桥/cherry。
- 真实 provider 模型 ID 固定 `deepseek-flash`；密钥只读注入、不落盘。

## 八、委派台账（逐次委派一行，字段不可删减）

> `actual agent id` 未启动时保持“待回填（启动后填入真实拉起 ID）”；禁止填状态描述。主线程内联执行注明“主线程（非 subagent）”。禁止编造 ID。
> **叶级 brief 门**：§五 七项 brief 未补齐不得 dispatch。

| 阶段标签 | [P]组 | subagent_type | 任务包 | 上下文 brief | 预期产物 | 第二落点 | 失败回退 | actual agent id | 状态 |
|---|---|---|---|---|---|---|---|---|---|
| IS-1 | P-IS-1 | general | 对象模型 | §五 IS-1 | model | `checklist.md` | IS 场景 P0 | 待回填 | 未开始 |
| IS-2 | P-IS-2 | general | 增量 VM | §五 IS-2 | diff | 同上 | 同上 | 待回填 | 未开始 |
| IS-3 | P-IS-2 | general | 节点/边 | §五 IS-3 | node_edge | 同上 | 同上 | 待回填 | 未开始 |
| IS-4 | P-IS-3 | general | 标签/相机 | §五 IS-4 | label_camera | 同上 | 同上 | 待回填 | 未开始 |
| IS-5 | P-IS-3 | general | 最小终态 | §五 IS-5 | terminal_ui | 同上 | 同上 | 待回填 | 未开始 |
| IS-6 | P-IS-4 | general | N SLO | §五 IS-6 | n_slo | 同上 | 同上 | 待回填 | 未开始 |
| IS-7 | P-IS-4 | general | 回归 | §五 IS-7 | regression | 同上 | 同上 | 待回填 | 未开始 |

**续接纪律**：同一叶续接用 `task_id`；链式登记沿拉起链；不得以“看不到嵌套 ID”拒绝嵌套。E 层由 PL/主线程汇总到 `../../note.md`；子支线不写 note。

## 九、升级 / 停手

| 触发 | 动作 |
|---|---|
| 对象模型与 BP 契约冲突 | 停手；返回闸门包给 F701-a-PL/人类；不私改 |
| SLO 与 feature parity/a11y 冲突 | 停手；列选项（调阈值/减 N/分层）呈裁 |
| 小 N 过度设计 | 撤掉新增抽象；回 M1 |
| WebGL 被提出 | 先执行 §7.5 步骤 1–3；未过不得评估；评估须 V4/人类批准 |
| F34 R14 被要求重跑 | 拒绝：R14 归 FC6/TAIL；本支线只读引用 |
| 共享核/桥/dev 资源冲突 | 按 §4.15 协同；不得单方重启 |
| 连续 2 检查点不可判定 | 按 rules-5 §2.4 升级请示 |
| 写面未授权 | 停手；不得先写后补 |

## 十、交接（三段）

- **(1) 工程过程**：已保持 IS-1..7/P-IS-1..4；已补七项 brief、阶段门、F40 配方、升级规则。
- **(2) 交接状态**：IS `未闭合（草案；未进入 IS-P0）`；V4 未冻结；IS-P1 未启动。
- **(3) 最终结果**：本文件与 `spec.md`/`checklist.md` 构成 IS 执行级三件；未闭合项 = V4/CP1b、对象模型冻结、增量实现、N SLO、回归、R14 尾巴（外部）；不得宣称闭合。

## 十一、叶级 brief 门补齐（append-only；2026-11-15，F701-a-IS lead）

> **门纪律**：本节补齐前 **dispatch 数 = 0**（本 lead 未在补齐前拉起任何 IS 叶）；补齐后仍**不得**直接进入 IS-P1 产品码（需 V4 + IS-CP1b + CP1 写面登记）。
> **补齐内容**：§五 七项 brief（角色/边界、交付物、消费者、验收、失败回退、拓扑依赖、成本窗口）逐叶复核 + 新增 **`time_wall`** + 新增 **AD-1**（服务 FC + 用户可观测结果 + IS 意图对齐四问）。
> **七项原表不改**（§五 已存在）；本节只补第 ⑦ 项内的 `time_wall` 细则与 AD-1，属**追加**，不覆写既有条文。
> **AD-1 依据**：主 `spec.md §16.4` AD-1 + §15.2 IS 四问。**四问在 P0 一律不得答「已满足」**——P0 无产品码、无测量，只能答「设计口径 / 未证明 / 当前不可判定」。

### 11.1 `time_wall` 统一基线（所有 IS 叶默认值；逐叶差异见 11.3）

| 项 | 值 | 说明 |
|---|---|---|
| 单案（case） | `120s` | F40 缺省；>120s 须 `--approved-overrun --approval-ref` |
| 片 / 整轮（whole） | `300s`（单入口跑）/ 分片每片 `≤300s` / 总批 `≤5min` | 六档 N 扫描必须分片，不得整批 >5min |
| 单步（step） | `30s` | 观测/清理等待上限 |
| stall | `30s` | 无 heartbeat（stdout/stderr/progress 增长）即 `STALL` |
| 资源门 | 本进程树 `RSS ≤1024MB`；系统 `avail ≥6144MB` | 重载运行器被 `BLOCKED(resource)` → 如实记录，**不放宽墙**（需人类审批才可 1536MB 复跑） |
| 清理 | `finally` 只按适配器记录的 PID 树 `taskkill /T /F` | **禁止**按进程名/端口/路径模糊杀；不碰 dev/共享核/桥/人类 Cherry |
| 证据落点 | 各叶子目录 + F40 九件套 | `result.json` / `time_wall.json` / `preflight.json` / `cmd.json` / `stdout.log` / `stderr.log` / `progress.txt` / `resources.json` / `orphans.json`；缺一不得 PASS |
| 状态口径 | 六值 | `PASS/FAIL/BLOCKED/UNDECIDABLE/STALL/TIMEOUT`；超时不得写空/False/`[]` |

### 11.2 AD-1 统一口径（逐叶填「服务 FC + 用户可观测结果 + 四问」）

- **服务 FC**：见 11.3 逐叶。
- **用户可观测结果**：必须写成「人类在界面上能看见的差异」，不得写内部指标（如 `render_ms`）。
- **IS 四问**（P0 允许的答案只有三类）：
  1. 「状态-only 是否真的不重建全 VM？」→ P0 只能答 `设计口径：R1–R10 可复算判据；未证明`。
  2. 「终止反馈是否先于重树？」→ P0 只能答 `设计口径：t_terminal_commit < t_retree_commit 顺序断言；未证明（native 未接 → 当前不可判定）`。
  3. 「是否以 memo 开关冒充增量？」→ P0 必须答 `否：memo/开关不得作为闭合证据（J-IS-1 / IS-AP1）；判据为对象身份/版本/脏集合`。
  4. 「收益是否只是把成本搬到 commit/paint？」→ P0 必须答 `未知：须全链分段（render/commit/paint/terminal）；P0 无测量 → 未证明`。

### 11.3 逐叶 `time_wall` + AD-1（IS-1..IS-7）

| 叶 | 服务 FC | 用户可观测结果（P0 目标） | 差异 `time_wall` | AD-1 四问（Q1/Q2/Q3/Q4） |
|---|---|---|---|---|
| **IS-1** | `FC-IS-1`（a–e） | 无（domain 模型；消费者为 IS-2..6） | 纯单测，无 dev / 无浏览器；case 120s（预计 <30s）；片 300s | Q1 设计口径/未证明；Q2 不适用（本叶无终止路径，不得代答）；Q3 否（键/版本，不是 memo）；Q4 不适用（本叶不产出性能主张） |
| **IS-2** | `FC-IS-2`（a–f） | 状态变化时**只有目标节点/边/标签/HUD 计数变化**（P0 只到判据与桩） | 纯单测 + 差分；无 dev；case 120s；片 300s | Q1 设计口径（R1–R10）/未证明；Q2 不适用（IS-5 负责）；Q3 否（脏集合可复算）；Q4 未知/未证明（需全链分段） |
| **IS-3** | `FC-IS-3`（a–f） | 单节点状态变化时**不整棵重绘**、边不闪断（P0 只到引用复用判据） | 单测（module12 jsdom 或多项目）；可选 renderer-browser；case 120s；片 300s | Q1 设计口径/未证明；Q2 不适用；Q3 否；Q4 未知/未证明 |
| **IS-4** | `FC-IS-4`（a–f） | 状态变化时**标签不跳位、相机不重置、不自动 fit**；拖拽/缩放只动镜头 | 单测 + 相机纯函数；P1 才需 live 相机动作；case 120s；片 300s | Q1 设计口径/未证明；Q2 不适用；Q3 否（placement key 不含 state）；Q4 未知/未证明 |
| **IS-5** | `FC-IS-5`（a–f） | 确认终止后**目标节点先变「已终止」并给最小反馈**，整树重排随后；级联逐节点反馈 | P0：无 dev，仅顺序断言单测（合成 marks）；P1：live 注入 ≤120s/案；片 300s | Q1 不适用（本叶只测终止路径，不改状态增量）；Q2 设计口径（顺序断言）/未证明；Q3 否；Q4 未知/未证明 |
| **IS-6** | `FC-IS-6`（a–f） | N 增大时**面板仍可交互**（FPS/长任务/SLO 的可观测后果） | 六档 × ≥21 样本；**必须分片**（每片 ≤300s，总批 ≤5min/次授权）；case 120s；资源门严格 | Q1 未证明（须复用 IS-2 判据）；Q2 未证明；Q3 否（N 扫描不作增量证据）；Q4 必须报全链分段，否则标可疑 |
| **IS-7** | `FC-IS-7`（a–f） | 开/关增量后**旧交互、视觉、可访问性一致**（键盘/焦点/aria/回放/归档/hover） | 回归套件 + 结构/截图对比；case 120s；片 300s；基线目录只追加 | Q1 未证明（回归不代替增量证据）；Q2 未证明；Q3 否（含 OFF 逐字对照）；Q4 未证明（无性能主张） |

### 11.4 补齐后仍不满足 dispatch 的前置（显式）

1. **V4 / IS-CP1b 未冻结** → 不得进入 IS-P1 产品码（本批只到 P0 设计与测试桩）。
2. **CP1 写面白名单未登记**（含 cherry 授权）→ 不得写白名单外产品文件。
3. **BP `TerminalView` 未到** → IS-5 的 native 段一律 `当前不可判定`，P0 只用旧 terminal facts 基线。
4. **叶级 brief 补齐 ≠ 叶闭合**；闭合须 `checklist.md` 独立证据 + 红先证 + 器械自检。

### 11.5 变更区（append-only）

> v1（2026-11-15，IS lead，W1/IS-P0）：新增 §十一 叶级 brief 门补齐（`time_wall` 统一基线 11.1 + AD-1 统一口径 11.2 + 逐叶 11.3 + 未满足前置 11.4）。**未改** §五 七项原表、IS-1..7 编号/语义、主 FC、V4 门与写面边界。

## 十二、IS-P0 执行记录与委派台账（append-only；2026-11-15）

> **s0401 闸门**：目标 = `.eureka/specs/**`（工程交接锚点/白名单 + PL 授权第二落点）；动作 = append-only；判定 = **ALLOWED（轻量）**；回退 = 删除本 §十二 与 §十一 追加段。
> **叶级 brief 门兑现**：§十一 补齐**之前** dispatch 数 = **0**；补齐后才派发（且只派发**独立审阅叶**，未派发产品实现叶——V4/CP1b 未过）。

### 12.1 执行拓扑与"不委派 IS-1..7 产品叶"的理由（rules-7-b §三/§四 留痕）

- **拓扑**：IS lead 内联产出 P0 设计/桩（IS-1..5）+ 2 个并行**独立审阅叶**（producer≠verifier）。
- **不把 IS-1..5 拆成产品叶的原因**：对象模型、键、R1–R10、IS-3/4/5 判据**共享同一组键与版本语义**（组级契约未先冻结时拆叶会各自造键 → `IS-AP8` 双真相）；且 P0 交付物是**一份**自洽规格 + 桩，碎片化的净收益为负。⇒ 记录为"**收缩为叶/内联**"，不设空壳中层（rules-7-b §四-六允许叶↔中层形变，须留痕；本条即留痕）。
- **保留中层职责**：组级契约（对象/键/判据）、跨叶一致性、证据收口、V4 材料、台账与三值。
- **未派发 IS-6/IS-7**：依赖 V4 阈值与 dev 装置；`当前不可判定`/`未启动`。

### 12.2 委派台账（逐字 ID；缺 ID 写"当前不可判定"）

| 阶段标签 | [P]组 | subagent_type | 任务包 | 预期产物 | 第二落点 | actual agent id | 状态 |
|---|---|---|---|---|---|---|---|
| IS-1..IS-5（P0） | P-IS-1/2/3 | **IS lead 内联（非 subagent）** | 对象模型/增量判据/节点边/标签相机/最小终态（设计+桩） | `test_reports/f701a/is/**` + `src/__tests__/is*.test.ts` | 本文件 §十二 + `checklist.md §十二` | 不适用（内联） | 已完成（P0） |
| V1 独立审阅 | — | general | IS-1 对象模型/键/差异登记审阅（read-only） | `model/independent_audit_V1.md` | 本表 | `ses_e21daa43dffeWN0ZPVy5P30qrh` | 已完成（结论：有阻断） |
| V2 独立审阅 | — | general | IS-2 R1–R10/红先证/runner 审阅（read-only） | `diff/independent_audit_V2.md` | 本表 | `ses_e21da8998ffe7A4SohYaFnIxmY` | 已完成（结论：有阻断） |
| IS-6 / IS-7 | P-IS-4 | — | 未派发 | — | — | 当前不可判定（未启动） | 未开始 |

### 12.3 独立审阅发现 → 处置（本轮已修 / 保留为残余）

| 发现（审阅） | 等级 | 处置 | 证据 |
|---|---|---|---|
| **D-7**：`spawning` 桶归属写反（应为 running） | H | **已修**：`object_model.md` bucket 映射 + 三个桩 `bucketOf` + 新增 M-14 断言 | `isObjectModel.test.ts` M-14 |
| **A-1**：Edge owner=Canvas 与几何版本由 host 派生冲突 | H | **已修**：owner 改为 "host（几何）+ Canvas（视觉派生）"；登记 `D-IS-9` | `object_model.md` §1/§6 |
| **B-1**：`stateKeyOf` 含 `displayName` 但版本表把 displayName 归 `displayV` | H | **已修**：明确 K-2 = **粗拒绝键**（stateV∪displayV），不得当 `stateV`；登记 `D-IS-8` | `keys_spec.md` §2 + `object_model.md` |
| **B-3**：M-7 的结构键半段在 bad 下不红（K-1 碰撞未构造） | H | **已修（降级为未证明）**：M-7 仅保留边几何碰撞（已红）；K-1 标 `KINV-7b 未证明` | `keys_spec.md` §3/§4、`criteria.md` |
| **V1-B4**：RED 仅覆盖 6/13 用例 | H(审阅口径) | **保留为残余并文档化**：其余 8 条只有正向断言，"可红"未证明 | `criteria.md §4 覆盖与盲区` |
| **V2-H1**：`delta_design §8` 指向 `diff/runs/**`（调试跑） | H | **已修**：改指权威 run `model/runs/20261115_is_p0_stub_r3/`；新增 `runs/DEBUG_NOTES.md` | 本文件 + DEBUG_NOTES |
| **V2-M2**：R8/R9 的 `domMutations`/`isoNodeRenders` 为自报常量 | M | **已修（降级）**：标 `未证明（器械缺失）`，不得当真实 DOM/渲染上界 | `delta_design.md §8/§9` |
| **V2-M8**：runner 空期望清单平凡满足；仅按名匹配 | M | **已修**：空清单判 FAIL；要求失败项 `failureMessages` 非空且 `assertion_like`；输出 `red_unattributed` | `run_is_stub_tests.py` |
| `RF-R8` 名称与判据 R8 混淆 | M | **已修**：批处理反例改名 `RF-B3`（runner/docs/桩同步） | 同上 |
| V2 其余 M（反例独立性、九件套逐件核验等） | M | **保留为残余**（不阻塞 P0） | 两份 `independent_audit_*.md` |
| **spec §4.1 与 D-IS-9 措辞冲突**（Edge owner=Canvas vs 几何由 host 派生） | E2 候选 | **未私改 spec**；本模型按单一写主解释，**呈 PL 裁决**（建议 V4 时统一措辞） | `object_model.md §6 D-IS-9` |

### 12.4 最终执行证据（F40）

- `run_id=20261115T075127Z_12452`；`PASS`；`total_wall=17.502s`；峰值 RSS ≤ 223.2MB；无 orphan。
- 九件套：`test_reports/f701a/is/model/runs/20261115_is_p0_stub_r3/f40/is_p0_stub/`。
- GREEN 用例数：14 / 13 / 6 / 6 / 6；RED 命中：6 / 7 / 2 / 2 / 2（且 `assertion_failures == failed_count`，即失败均归因于断言）。
- 类型：module12 `tsc --noEmit`（Python→node）`rc=0`。

### 12.5 三值

| 项 | 三值 |
|---|---|
| IS-P0 交付物 | **`PASS`**（齐全 + 桩级两跑制 + 独立审阅已处置 H） |
| IS-1..IS-5 | `未闭合`（设计/桩；产品态 `未证明`） |
| IS-6 / IS-7 | `当前不可判定` / `未启动` |
| IS 子支线 | **`未闭合`** |

### 12.6 变更区（append-only）

> v1（2026-11-15，IS lead）：新增 §十二（执行拓扑与不委派理由、委派台账逐字 ID、审阅发现处置、F40 证据、三值）。**未改** §一–§十一 既有条文与 §五 七项 brief。

## 十三、IS-P1 视图轮次执行记录（append-only；2026-11-15）

### 13.1 拓扑与调度（本轮）

- **IS-3/4/5/7 由 IS lead 内联实现**（不拆实现叶）：五个 view 文件（Canvas/Iso/LabelLayer/Panel/r13PanelMemo）**共享同一 `nplus` 门控与探针契约**，并行改会互相踩写同一文件区段（P-IS-2/P-IS-3 的文件隔离在本轮不成立）。⇒ 串行实现 + 单点收口，避免冲突与语义漂移。
- **独立审阅外置**：GN-004 复核（不自批）。
- **未派发**：IS-6（N/SLO，需 live + 装置窗口）；无 live ⇒ 本叶不需要 dev/5173。

### 13.2 委派台账追加（逐字 ID）

| 阶段标签 | subagent_type | 任务包 | 预期产物 | actual agent id | 状态 |
|---|---|---|---|---|---|
| IS-3/4/5/7（P1 view） | **IS lead 内联（非 subagent）** | 增量门控 + 探针 + 最小终态 + parity | `src/view/*` 区段、`structureState` 追加、4 测试 | 不适用（内联） | 已完成（P1 机制层） |
| GN-004 复核 | `GN-004` | IS-P1 view 独立审阅 | `gn004/gn004_is_p1_view_review.md` | `ses_e21552e00ffeNF5rwxHEV0D6G3` | 已完成（警示放行；HARD 0 / SOFT 8 / INFO 6） |
| IS-6 | — | N/SLO | — | 当前不可判定（未启动） | 未开始 |

### 13.3 写面实际使用（逐文件）

见 `test_reports/f701a/is/cp1b/write_surface_registration.md §5`（新增）。要点：
- 修改：`structureState.ts`（**append**）、`ClusterTreeCanvas.tsx`、`ClusterTreeIso.tsx`、`LabelLayer.tsx`、`ClusterTreePanel.tsx`、`r13PanelMemo.ts`（**append**）；
- **未改**：`preTerminationOverlay.ts`（只读消费）、`clusterTree.ts`（无需钩子）、`src/index*`；
- **零写入**：`cherry-studio-v1.9/**`、`public/**`、`.eureka/.anchors/**`、`current-note.md`、主锚。

### 13.4 开关与回退（默认值未改）

| 开关 | 默认 | 行为 |
|---|---|---|
| `__eureka_is_incremental` | **OFF** | OFF ⇒ 旧路径逐字（`nplus` 仍由 `__eureka_r13_nplus` 决定；不产出 `data-is-*`） |
| `__eureka_is_terminal_priority` | **OFF** | 仅 master ON 生效；OFF ⇒ 无最小终态通道 |
| `__eureka_is_probe` | **OFF** | 仅证据标注；计数器在 RED 臂也需可用（已在 `view_probe/README.md §3` 登记） |

> **默认 ON 须 V4/人类**；本轮未改任何默认值。

### 13.5 三值

| 项 | 三值 |
|---|---|
| IS-3 | `未闭合` |
| IS-4 | `未闭合` |
| IS-5 | `未闭合` |
| IS-7 | `未闭合` |
| IS-P1 | **`部分`**（domain + view 机制；无 live / 无 N SLO / native 未接） |
| IS 子支线 | **`未闭合`** |

### 13.6 残余与停手点

| 项 | 状态 | 原因 |
|---|---|---|
| N 档位 SLO / 收益 | `未证明` | IS-6 未启动；无 dev（未启动 5173） |
| native 终止（BP `TerminalView`） | `当前不可判定` | 上游未就绪；`terminalFacts` 无生产调用方 |
| IS-5 级联（scope/cascade） | `未实现` | 依赖 TX 契约；本轮未做 |
| 祖先 stats（HUD）最小终态 | `未覆盖` | HUD 不在 Canvas 层 |
| R8 `domMutations` | `未证明` | jsdom 无 MutationObserver |
| 二次 GN-004 复审 | `未做` | HARD 0；SOFT 处置点已登记（`checklist §13.5`） |
| 视图层真实重解/渲染计数 | `当前不可判定` | 需浏览器装置（IS-6/7 live 波次） |

> **停手点**：以上任一项在未有装置窗口/上游接口前不得标 PASS；不得以「测试绿」替代 live 证据。

### 13.7 变更区（append-only）

> v1（2026-11-15，IS lead）：新增 §十三（拓扑与不拆实现叶理由、台账逐字 ID、写面、开关回退、三值、残余）。**未改** §一–§十二。

## 十四、R8 器械 + IS-6 live 轮次记录（append-only；2026-11-15）

### 14.1 拓扑与调度

- **R8 器械**：IS lead 内联（测试侧 `MutationObserver`，与现有 view 测试同文件）。
- **IS-6**：IS lead 内联驱动（dev-53 领用 → 装置复用尝试 → 阻断 → 清理）；**未派发**实现叶。
- **装置复用**：只读复用 MB live 装置（不改对方文件）；发现缺陷即停。

### 14.2 台账（逐字 ID）

| 标签 | subagent_type | 任务 | actual agent id | 状态 |
|---|---|---|---|---|
| R8 器械 + IS-6 驱动 | IS lead 内联（非 subagent） | MutationObserver 探针 + dev-53 领用/尝试/清理 | 不适用 | 已完成（R8 通过；IS-6 `undecidable`） |
| GN-004 复审 | `GN-004` | IS-P1 变更 + R8 复审 | `ses_e211d8ef3ffeX1ezrxJROmVS8s` | 已完成（警示放行；HARD 0 / SOFT 3 / INFO 6；S-01/S-02 已处置） |
| IS-6 合规装置改造 | — | 需 MB/PL 授权（`seed_sessions.py` DB 路径参数化 + `--samples`） | 当前不可判定 | 阻塞 |

### 14.3 dev-53 生命周期（现场事实）

| 事件 | 证据 |
|---|---|
| 领用登记（append `OFFSET_REGISTRY.md`） | `IN USE` 行（offset 53，ports 5226/9386/23386） |
| boot PASS（23.9s） | `test_reports/f701a/is/n_slo/dev/dev53_boot.json` |
| CDP/API HTTP 超时（TCP 假就绪） | `IS6_STATUS.md §6` |
| cleanup PASS（端口清零；shared_same=True） | `dev_down_53.py` 输出（`still {}`、`shared_same True`） |
| RELEASED 登记 | `OFFSET_REGISTRY.md`（down 脚本 append） |

### 14.4 事故与处置（必须留痕）

1. **跨实例写**：MB live 装置 `seed_sessions.py` 的 DB 路径**不随 `--runtime-ports`**；对 dev-53 运行会写 dev-52 私有 DB（实测 8430→10 行）。
2. **处置**：立即停用该装置；用装置自带 backup 还原 dev-52 DB（sha256 `6b9d96…`，8430 复原）；未触碰共享核/桥/人类 Cherry。
3. **不越界修**：`seed_sessions.py` 属 MB 支线文件；改造须 MB/PL 授权，本叶只登记不修改。

### 14.5 三值

| 项 | 三值 |
|---|---|
| R8（DOM mutation 观测） | `已证明（测试窗口）` |
| IS-6 | `当前不可判定`（装置/前置双阻断） |
| IS-3/4/5/7 | `未闭合` |
| IS 子支线 | **`未闭合`** |

### 14.6 残余

- IS-6 合规装置（DB 路径参数化 + ≥21 样本 + CDP 健康门）待 MB/PL。
- N≥100 结构性截断（rendered=65）⇒ SLO 只能 `undecidable(rendered_capped_at_65)`。
- FPS 与显示刷新耦合 ⇒ 阈值比较 `undecidable(display_refresh_coupling)`。
- 状态-only live 注入面缺失；terminal confirmed 源缺失。
- GN-004 复审已完成（`ses_e211d8ef3ffeX1ezrxJROmVS8s`，警示放行 HARD 0）；S-01/S-02 已处置。

### 14.7 变更区（append-only）

> v1（2026-11-15，IS lead）：新增 §十四（R8、IS-6 记录、dev-53 生命周期、事故处置、三值、残余）。**未改** §一–§十三。

## 十五、IS-6 第二轮（offset 56）执行记录（append-only；2026-11-15）

### 15.1 拓扑

- IS-6 第二轮：IS lead 内联（装置适配 → dev-56 领用 → 前置门 → 冻结 → 清理）。**未派发**实现/审阅叶。

### 15.2 台账（逐字 ID）

| 标签 | subagent_type | 任务 | actual agent id | 状态 |
|---|---|---|---|---|
| IS-6 第二轮 | IS lead 内联（非 subagent） | 合规装置 + dev-56 + 前置门 + 冻结取证 + 清理 | 不适用 | 已完成（0 样本；`BLOCKED`） |
| GN-004 | — | 本轮未复审（无新采样结论） | 当前不可判定（未启动） | 未开始 |

### 15.3 关键事实

- 装置合规化：`seed_sessions.resolve_targets(own_offset=56)` + 三源校验；sampler = `n_slo/live/run_is6_live.py`（只读 import MB 原语；自定义 seed/restore/脚本注入/Deadline）。
- dev-56：boot PASS 23.8s；20:04:56 健康 200/200；20:06:24 冻结（10 条 mirror 注册后日志停止）；electron CPU 95.3%；HTTP 超时、TCP LISTEN。
- 清理：端口全 closed；shared owner 不变；registry IN USE/RELEASED。

### 15.4 三值

| 项 | 三值 |
|---|---|
| IS-6 | **`BLOCKED`**（无有效样本；装置/实例冻结） |
| R8 | `已证明（测试窗口）`（沿用） |
| IS 子支线 | **`未闭合`** |

### 15.5 残余

- 冻结根因 H1–H4 未定因（P0 信号，交 PL 分诊）。
- live 探针计数需产品侧 `globalThis` 镜像（待授权）。
- N/SLO 全部 `undecidable`；不得以 MB 参照数据替代。

### 15.6 变更区（append-only）

> v1（2026-11-15，IS lead）：新增 §十五（第二轮拓扑/台账/事实/三值/残余）。**未改** §一–§十四。

## 十六、N 口径裁决执行记录（append-only；2026-11-15）

### 16.1 拓扑 / 台账

| 标签 | subagent_type | 任务 | actual agent id | 状态 |
|---|---|---|---|---|
| N 修正（A+B+C） | IS lead 内联（非 subagent） | V4 记录 r2 + 采集界语义化 + 测试 | 不适用 | 已完成（静态 PASS） |
| GN-004 | — | 本轮未复审 | 当前不可判定（未启动） | 未开始 |

### 16.2 完成项

- **A**：`v4_record.md §8`（裁决 1–4 + 重写前后对照）；`v4_freeze.json` r2（r1 备份保留）；本文件 §十六 + checklist §十六。
- **B**：`useChildSessions.ts`（采集界 256 可配置 / `MAX_SUBTREE_NODES` deprecated 不再截断 / 时间预算 / `truncatedReason` / `nextParents` / `visitedIds`）；默认可达 160；测试更新 + 新增；红先证 3 条实际 PASS。
- **C**：FPS 改帧时间口径（p95 ≤16.7ms / p99 ≤33.3ms；不锁 60、不惩罚 >60、裸 FPS 仅诊断）；N=200 `out_of_scope`；160 = baseline 非产品上限。

### 16.3 证据

`test_reports/f701a/is/n_fix/runs/20261115_nfix_r1/`（`run_id=20261115T150756Z_21836`，PASS 24/24，4.183s，九件套齐）；`n_fix/README.md`（设计/红先证/边界）。

### 16.4 三值

| 项 | 三值 |
|---|---|
| N 修正 | `未闭合`（静态 PASS；无 live） |
| IS-6 | `BLOCKED(p0_unresolved)` |
| IS 子支线 | **`未闭合`** |

### 16.5 残余

- 未 live；P0 冻结核因未定因。
- UI「加载更多」未接（`nextParents` 已透出，UI 侧未改）。
- 时间预算 2000ms 未 live 标定（200ms 为候选下限示例）。
- N=200 `out_of_scope`；N>160 留未来迭代。
- cherry 全仓 typecheck 存在既有 `TS6307`（本次改动文件 0 error）。

### 16.6 变更区（append-only）

> v1（2026-11-15，IS lead）：新增 §十六（N 裁决执行：A/B/C、证据、三值、残余）。**未改** §一–§十五。

## 十七、独立复核 A–D 修执行记录（append-only；2026-11-15）

### 17.1 台账

| 标签 | subagent_type | 任务 | actual agent id | 状态 |
|---|---|---|---|---|
| A–D 修 | IS lead 内联（非 subagent） | V4 r2 清残片 / 查询超时 / resume 去重上限 / 行号口径 | 不适用 | 已完成（Node 证据 PASS；浏览器 BLOCKED） |
| GN-004 | — | 本轮未复审 | 当前不可判定（未启动） | 未开始 |

### 17.2 完成项（对应复核 A–D）

- **A**：`v4_freeze.json` r2 清理（备份 `v4_freeze_r2_pre_cleanup.json`）；`v4_record.md §1/§4` 标历史 + 新增 §9。
- **B**：`withQueryTimeout` 覆盖单次 `await list()`；`queryTimeouts` 计数；预算内返收束；守恒保持；行循环每 64 行查预算。
- **C**：`resumeParents` 去重 + 上限 ≤limit + 稳定序。
- **D**：注释/锚点改符号（`DEFAULT_SUBTREE_COLLECT_LIMIT`；`MAX_SUBTREE_NODES` deprecated）；注明行号漂移。

### 17.3 证据

- Node 探针：`test_reports/f701a/is/n_fix/runs/debug_node2`（PASS，B/C 2/2）。
- 浏览器：`run_id=20261115T152746Z_24580` → `BLOCKED(resource_rss_high)`（不重试/不降墙）。
- 上一轮浏览器基线：`20261115T150756Z_21836` PASS 24/24（B/C 前，仅对照）。
- 红先证：B 超时反事实、C 去重/上限反事实 —— 均 PASS。

### 17.4 三值

| 项 | 三值 |
|---|---|
| N 修正（A–D 修后） | `未闭合` |
| IS-6 | `BLOCKED(p0_unresolved)` |
| IS 子支线 | **`未闭合`** |

### 17.5 残余

- 浏览器全量证据缺（资源门 `BLOCKED`）；不据 Node 探针替代浏览器绿。
- `queryTimeouts` 未在 hook 返回面透出（仅 BFS 结果面）。
- 时间预算未 live 标定；N=200 `out_of_scope`；P0 未排除。

### 17.6 变更区（append-only）

> v1（2026-11-15，IS lead）：新增 §十七（A–D 修、证据、三值、残余）。**未改** §一–§十六。

## 十八、复审第二轮执行记录（append-only；2026-11-15）

### 18.1 台账

| 标签 | subagent_type | 任务 | actual agent id | 状态 |
|---|---|---|---|---|
| 复审 A/C/D(+B) | IS lead 内联（非 subagent） | 生成器 r2 化 / nextParents cap / 符号化 / queryTimeouts 透出 | 不适用 | 已完成（Node PASS；浏览器 BLOCKED） |
| GN-004 | — | 本轮未复审 | 当前不可判定（未启动） | 未开始 |

### 18.2 完成项

- **A**：`make_v4_freeze.py` 重写为 **r2 生成器**（帧时间 SLO、无 200、固定 `r2_frozen_at`、`r1_frozen_at` 保留）+ `--check`；幂等实测 sha 不变；`v4_record §2` 更新。
- **C**：`resumeCap = max(1, maxNodes+1)`；新用例（diamond，limit=2，多轮续采）`a1/b1/c1` 全在；旧 cap 切片 RED 成立。
- **D**：freeze `human_decision_20261115.source` 符号化。
- **B（可选）**：hook 透出 `queryTimeouts`。

### 18.3 证据 / 墙实值

- Node：`run_id=20261115T153547Z_29284`，PASS 3/3（2.03s）；九件套 `n_fix/runs/20261115_nfix_node_r3/f40/is_nfix_node/`。
- 浏览器：`run_id=20261115T153552Z_14040`，`BLOCKED(resource_rss_high)`（6.208s；未重试/未降墙）。
- V4：`--check` → `CHECK_PASS r2 (no drift)`。

### 18.4 三值

| 项 | 三值 |
|---|---|
| N 修正（复审第二轮后） | `未闭合` |
| IS-6 | `BLOCKED(p0_unresolved)` |
| IS 子支线 | **`未闭合`** |

### 18.5 残余

- 浏览器全量证据缺（资源门）；`queryTimeouts` 未接 UI；时间预算未 live 标定；N=200 `out_of_scope`；P0 未排除。

### 18.6 变更区（append-only）

> v1（2026-11-15，IS lead）：新增 §十八（复审第二轮：A/C/D/B + 证据 + 三值）。**未改** §一–§十七。

## 十九、浏览器验证叶（无 live）执行记录（append-only；2026-11-16）

### 19.1 台账

| 标签 | subagent_type | 任务 | actual agent id | 状态 |
|---|---|---|---|---|
| N 浏览器验证叶 | general（由 PL 拉起；本叶不可见自身 ID） | renderer-browser 目标文件重跑 + 静态 N 复核 + 自造红先证 | `当前不可判定`（由 F701-a-PL 从 task 工具结果捕获登记） | 已完成（浏览器 `BLOCKED`；静态 PASS；红先证 PASS） |
| GN-004 | — | 本叶未复审 | 当前不可判定（未启动） | 未开始 |

### 19.2 环境 / 运行

- 环境：node `v24.18.0` / pnpm `10.27.0` / vitest `3.2.4`；`renderer-browser` project 定义于 `vitest.config.ts:149-157`（chromium）；preflight avail `10646.9MB`；共享 `4096/8770/23333` 由他方 PID 监听，**未触碰**；本叶未起 dev。
- 浏览器（F40 唯一入口，`--rss-limit-mb 1536`，case 120 / whole 300（approved-overrun）/ step 30 / stall 30）：目标真实 `R3TruncationOrphan.r3.test.ts`（renderer-browser 原生配置）。
  - `run_id=20261115T161935Z_28700` → **`BLOCKED(resource_rss_high)`**；case wall 9.38s / total 9.652s；峰值 child RSS **1673.59MB**（>1536）；avail_min **9068.1MB**；orphans=[]；九件套 `test_reports/f701a/is/n_fix/browser_20261115/runs/adapter_browser/n_browser_r3file/`。
  - 归因：Chromium browser-mode 启动 RSS 单调爬升（108→1392→1673.6MB）在资源门被拦，环境/器械侧（D-T3/D-T4）；**未重试、未降墙、未提上限**；不以 Node/静态证据替代浏览器绿。

### 19.3 静态 N 事实（逐条 file:line；与 note §19.3 一致）

| # | 事实 | 证据 | 判定 |
|---|---|---|---|
| 1 | N=160 可达（默认界 256） | `R3TruncationOrphan.r3.test.ts:366-377`（`:370` length 160）；`useChildSessions.ts:39` + `:139` | ✅ |
| 2 | N=200 `out_of_scope` | `R3TruncationOrphan.r3.test.ts:430`；`test_reports/f701a/is/v4/v4_freeze.json:95-96` + `:218` | ✅ |
| 3 | `DEFAULT_SUBTREE_COLLECT_LIMIT=256` 采集安全界、非产品上限 | `useChildSessions.ts:30-38` + `:39` + `:129` | ✅ |
| 4 | `MAX_SUBTREE_NODES` `@deprecated` 不再作截断依据 | `useChildSessions.ts:58-62`；全仓仅定义+测试引用；collector 用 `resolveSubtreeCollectLimit()`（`:139/:142`） | ✅ |
| 5 | 旧 `expect(MAX_SUBTREE_NODES).toBe(64)` 已移除 | `R3TruncationOrphan.r3.test.ts:71`（`not.toBe`）+ `:73`（反事实必 throw） | ✅ |

### 19.4 自造红先证（实际跑；真实产品源 verbatim）

- 被测源 sha256 `d272ae8dcb6d85103d1a5ceab0a1c29d4f5ea6de494203b0a4a0cf048e16b920`（425 行）；仅第 5 行 import specifier 改 stub（diff_lines=[5]）。
- `run_id=20261115T161929Z_20556` → **`PASS`**；RED/GREEN：①默认界=64 RED / =256 GREEN；②200 纳入 n_levels RED / out_of_scope GREEN；③truncated=false RED / truncated=true+reason=limit GREEN —— **三项 RED×3 + GREEN×3 全成立**。
- 证据：`test_reports/f701a/is/n_fix/browser_20261115/runs/redgreen/node_probe.json` + `provenance.json`；九件套 `runs/adapter_redgreen/nfact_redgreen/`。

### 19.5 三值

| 项 | 三值 |
|---|---|
| N 修正（浏览器验证叶后） | `未闭合`（浏览器 `BLOCKED`） |
| `U-23` 浏览器全量证据 | **`仍 BLOCKED`**（1536 上限峰值 1673.59MB） |
| IS-6 | `BLOCKED(p0_unresolved)` |
| IS 子支线 | **`未闭合`** |

### 19.6 残余 / 边界

- 浏览器全量证据仍缺（资源门 `BLOCKED`）；未以 Node/静态证据替代；R14 未跑；F701-a 未闭合。
- **未起 live；未改产品/契约/public；未改判据；未重试超墙；RSS 未 >1536。**

### 19.7 变更区（append-only）

> v1（2026-11-16，N 浏览器验证叶）：新增 §十九（环境/运行、静态 N 事实、自造红先证、三值、残余）。**未改** §一–§十八。

## 二十、N 浏览器分片验证执行记录（append-only；2026-11-16）

### 20.1 台账

| 标签 | subagent_type | 任务 | actual agent id | 状态 |
|---|---|---|---|---|
| N 浏览器分片验证叶 | general（由 PL 拉起；本叶不可见自身 ID） | N-surface browser 文件枚举 + 逐文件/单用例分片（F40）+ 器械自检 | `当前不可判定`（由 F701-a-PL 从 task 工具结果捕获登记） | 已完成（10/10 文件 `BLOCKED`；`U-23` 仍 BLOCKED） |
| GN-004 | — | 本叶未复审 | 当前不可判定（未启动） | 未开始 |

### 20.2 枚举（覆盖分母）

- 生成器 `browser_shards_20261116/enumerate_n_browser_tests.py` → `enumeration.json`。
- N 符号面 = `DEFAULT_SUBTREE_COLLECT_LIMIT` / `MAX_SUBTREE_NODES` / `resolveSubtreeCollectLimit` / `collectChildSessionsBfs` / `useChildSessions`。
- `n_surface_all=12`；其中 **`n_surface_browser=10`（本批分母）**；`not_in_browser_project=2`（`useChildSessions.e19` / `Sessions.e19`，jsdom glob 面，不计入）。
- 见 `browser_shards_20261116/enumeration.md`。

### 20.3 分片运行（F40 唯一入口；`--rss-limit-mb 1536` 未超）

| 分片 | 目标 | 六值 | 峰值 child RSS | wall |
|---|---|---|---|---|
| `s01_r3_whole` | R3TruncationOrphan.r3.test.ts | **BLOCKED** | 1586.109MB | 7.156s |
| `s02_usechildsessions` | useChildSessions.test.tsx | **BLOCKED** | 1632.848MB | 7.016s |
| `s03_usedelegatedsessions` | useDelegatedSessions.test.tsx | **BLOCKED** | 1643.305MB | 7.359s |
| `s04_sessions_whole` | Sessions.test.tsx | **BLOCKED** | 1576.398MB | 7.391s |
| `s05_sessions_f18a2` | Sessions.f18a2.test.tsx | **BLOCKED** | 1647.539MB | 7.467s |
| `s06_sessions_f18a3` | Sessions.f18a3.test.tsx | **BLOCKED** | 1555.414MB | 7.070s |
| `s07_sessions_f18a5` | Sessions.f18a5.test.tsx | **BLOCKED** | 1665.508MB | 7.189s |
| `s08_sessions_f21w6` | Sessions.f21w6.test.tsx | **BLOCKED** | **1537.484MB（最小）** | 6.777s |
| `s09_sessions_f20b3` | Sessions.f20b3delegationArea.test.tsx | **BLOCKED** | 1621.473MB | 7.210s |
| `s10_sessions_r14e` | Sessions.r14e.test.tsx | **BLOCKED** | 1555.457MB | 7.402s |
| `s00/s11/s12/s13`（补充） | 单用例 `-t` 分片（R3 / useDelegated / f21w6） | **BLOCKED** | 1551.344 / 1680.188 / 1569.090 / 1602.941MB | 6.8–7.3s |

- 全部 `wall_trigger=resource`、`orphans=[]`、九件套齐；均未进入用例执行。
- 聚合：`browser_shards_20261116/coverage_summary.json`；报告：`browser_shards_20261116/report.md`。

### 20.4 覆盖与 `U-23`

- **`covered_files/total_files = 0/10`**；10/10 文件 `BLOCKED`；0 个 browser PASS；0 个未跑。
- **`U-23` = `仍 BLOCKED`**：最小分片峰值 **1537.484MB > 1536**（超 1.484MB），瓶颈为 renderer-browser 启动底座，按用例再分片无法降到 1536 以下。
- 10 个分母文件的**浏览器证据缺失**（不得以 Node/静态证据替代）。

### 20.5 器械自检（F40；小 case）

| 检查 | 结果 | 证据 |
|---|---|---|
| 资源门能红（`--rss-limit-mb 1`） | **BLOCKED(resource_rss_high)** | `selfcheck/sc_resource_red/` |
| 资源门能绿（同脚本 `--rss-limit-mb 1024`） | **PASS** | `selfcheck/sc_green_fail/sc_resource_green/` |
| 失败不误记 PASS（exit 7） | **FAIL（exit_code=7）** | `selfcheck/sc_green_fail/sc_fail_mapping/` |

### 20.6 三值 / 边界

| 项 | 三值 |
|---|---|
| N 修正（分片叶后） | **`未闭合`** |
| `U-23` | **`仍 BLOCKED`** |
| IS 子支线 | **`未闭合`** |

- **未起 live；未改产品/契约/public/.anchors/current-note/主锚；未改判据；未重试超墙；RSS 未 >1536；未跑 N=200；F701-a 未闭合；R14 未跑。**

### 20.7 变更区（append-only）

> v1（2026-11-16，N 浏览器分片验证叶）：新增 §二十（台账、枚举、逐片结果、覆盖/U-23、器械自检、三值/边界）。**未改** §一–§十九。

## 二十一、N 浏览器 1600 分片验证执行记录（append-only；2026-11-16）

### 21.1 台账

| 标签 | subagent_type | 任务 | actual agent id | 状态 |
|---|---|---|---|---|
| N 浏览器 1600 分片验证叶 | general（由 PL 拉起；本叶不可见自身 ID） | 人类专项 `--rss-limit-mb 1600` 下复跑 10 个 N-surface browser 分片 + 器械自检 | `当前不可判定`（由 F701-a-PL 从 task 工具结果捕获登记） | 已完成（10/10 `BLOCKED(resource_rss_high)`；`U-23` 仍 BLOCKED） |
| GN-004 | — | 本叶未复审 | 当前不可判定（未启动） | 未开始 |

### 21.2 授权与门限

- 人类授权：**renderer-browser 专属上限 1600MB**，**仅用于 N 修正全量分片**；`--rss-limit-mb 1600 --approval-ref human-20261116-f701a-n-browser`；**未用 2048**。
- 时间墙：`case 120s / whole 300s / step 30s / stall 30s`；`--approved-overrun`（适配器对 whole=300s 的硬性要求）。
- 唯一入口：`python test_reports/_harness/test_entry_adapter.py`；runner `browser_1600_20261116/run_browser_shard.py`（自上一轮逐字复制，MD5 `464F3F26780C9E683877879B0AC3B5F3`）。
- 枚举引用：`browser_shards_20261116/enumeration.md`（`n_surface_browser=10`）；本轮复核 10 文件均存在（`browser_1600_20261116/file_recheck.json`）。

### 21.3 分片运行（1600 门；逐片独立 case/evidence-dir）

| 分片 | 目标 | 六值 | 峰值 child | 峰值 adapter | 峰值 total | wall |
|---|---|---|---|---|---|---|
| `s01_r3_whole` | R3TruncationOrphan.r3.test.ts | **BLOCKED** | 1710.715 | 27.414 | **1738.129** | 5.656s |
| `s02_usechildsessions` | useChildSessions.test.tsx | **BLOCKED** | 1670.121 | 27.477 | **1697.598** | 4.076s |
| `s03_usedelegatedsessions` | useDelegatedSessions.test.tsx | **BLOCKED** | 1676.695 | 27.301 | **1703.996** | 4.019s |
| `s04_sessions_whole` | Sessions.test.tsx | **BLOCKED** | 1612.199 | 27.410 | **1639.609** | 4.054s |
| `s05_sessions_f18a2` | Sessions.f18a2.test.tsx | **BLOCKED** | 1690.824 | 27.402 | **1718.226** | 4.087s |
| `s06_sessions_f18a3` | Sessions.f18a3.test.tsx | **BLOCKED** | 1733.535 | 27.406 | **1760.941** | 4.595s |
| `s07_sessions_f18a5` | Sessions.f18a5.test.tsx | **BLOCKED** | 1649.910 | 27.457 | **1677.367** | 4.063s |
| `s08_sessions_f21w6` | Sessions.f21w6.test.tsx | **BLOCKED** | 1737.066 | 27.273 | **1764.339** | 5.192s |
| `s09_sessions_f20b3` | Sessions.f20b3delegationArea.test.tsx | **BLOCKED** | 1752.586 | 27.285 | **1779.871**（最大） | 4.607s |
| `s10_sessions_r14e` | Sessions.r14e.test.tsx | **BLOCKED** | 1578.254 | 27.234 | **1605.488**（最小） | 4.171s |

- 10/10 `wall_trigger=resource`、`orphans=[]`、九件套齐；**均无 `work/vitest.json`**（未进入用例执行，无 passed/failed、无失败断言）。
- 门判定 = adapter + child；每片 `rss_limit_mb=1600.0`（无 2048）。
- 聚合：`browser_1600_20261116/coverage_summary.json`；报告：`browser_1600_20261116/report.md`。

### 21.4 覆盖与 `U-23`

- **`covered_files/total_files = 0/10`**；PASS 0 / FAIL 0 / **BLOCKED 10** / 未跑 0。
- **`U-23` = `仍 BLOCKED`**：采样总峰值 **1605.488–1779.871MB** 全 >1600；最小片仅超 5.488MB，瓶颈仍为 renderer-browser 启动底座。
- 按授权：**停片、不重试、不降墙、不改判据**；不以 Node/静态证据替代 browser 绿。

### 21.5 器械自检（F40；小 case）

| 检查 | 结果 | 证据 |
|---|---|---|
| 资源门能红（`--rss-limit-mb 1`） | **BLOCKED(resource_rss_high)**（total 37.106 > 1） | `selfcheck/sc_resource_red/` |
| 资源门能绿（同脚本 `--rss-limit-mb 1024`） | **PASS**（total 46.847 < 1024） | `selfcheck/sc_resource_green/` |
| 失败不误记 PASS（exit 7） | **FAIL（exit_code=7, nonzero_exit:7）** | `selfcheck/sc_fail_mapping/` |

- 1600 门实际峰值：配置 1600.0（10/10 片）；观测 total 峰值 1605.488–1779.871MB ⇒ **不得写「观测未超 1600」**；成立的是「门限=1600、未用 2048、因 total>1600 被拦」。

### 21.6 三值 / 边界

| 项 | 三值 |
|---|---|
| N 修正（1600 分片后） | **`未闭合`** |
| `U-23` | **`仍 BLOCKED`** |
| IS 子支线 | **`未闭合`** |

- **未起 live；未改产品/契约/public/.anchors/current-note/主锚；未改判据；未重试/未降墙；未用 2048；未跑 N=200；F701-a 未闭合；R14 未跑。**

### 21.7 变更区（append-only）

> v1（2026-11-16，N 浏览器 1600 分片验证叶）：新增 §二十一（台账、授权门限、逐片 1600 结果、覆盖/U-23、器械自检、三值/边界）。**未改** §一–§二十。

## 二十二、N 浏览器 1800 分片验证执行记录（append-only；2026-11-16）

### 22.1 台账

| 标签 | subagent_type | 任务 | actual agent id | 状态 |
|---|---|---|---|---|
| N 浏览器 1800 分片验证叶 | general（由 PL 拉起；本叶不可见自身 ID） | 人类专项 `--rss-limit-mb 1800` 下复跑同一 10 个 N-surface browser 分片 + 器械自检 | `当前不可判定`（由 F701-a-PL 从 task 工具结果捕获登记） | 已完成（10/10 `BLOCKED(resource_rss_high)`；`U-23` 仍 BLOCKED） |
| GN-004 | — | 本叶未复审 | 当前不可判定（未启动） | 未开始 |

### 22.2 授权与门限

- 人类本批授权：**renderer-browser 专属上限 1800MB**（`--rss-limit-mb 1800 --approval-ref human-20261116-f701a-n-browser-1800`）；**不得用 2048**；**不得用 Node 替代 browser**；**不改判据**。
- 时间墙：`case 120s / whole 300s / step 30s / stall 30s`；`--approved-overrun`（适配器对 whole=300s 的硬性要求；任务书入口行未含该标志，按适配器契约补齐，未降墙）。
- 唯一入口：`python test_reports/_harness/test_entry_adapter.py`；runner `browser_1800_20261116/run_browser_shard.py`（自 `browser_shards_20261116/` 逐字复制，MD5 `464F3F26780C9E683877879B0AC3B5F3`）。
- 枚举引用：`browser_shards_20261116/enumeration.md` / `browser_1600_20261116/file_recheck.json`（同一 10 文件清单）；本轮复核 10 文件均存在（`browser_1800_20261116/file_recheck.json`，`all_exist=true`）。

### 22.3 分片运行（1800 门；逐片独立 case/evidence-dir；每片仅 1 次）

| 分片 | 目标 | 六值 | 峰值 child | 峰值 adapter | 峰值 total | wall |
|---|---|---|---|---|---|---|
| `s01_r3_whole` | R3TruncationOrphan.r3.test.ts | **BLOCKED** | 1801.449 | 27.355 | **1828.804** | 12.483s |
| `s02_usechildsessions` | useChildSessions.test.tsx | **BLOCKED** | 2169.258 | 27.180 | **2196.438** | 11.346s |
| `s03_usedelegatedsessions` | useDelegatedSessions.test.tsx | **BLOCKED** | 2371.598 | 27.188 | **2398.786** | 11.907s |
| `s04_sessions_whole` | Sessions.test.tsx | **BLOCKED** | 2143.773 | 27.172 | **2170.945** | 11.384s |
| `s05_sessions_f18a2` | Sessions.f18a2.test.tsx | **BLOCKED** | 2312.203 | 27.387 | **2339.590** | 12.090s |
| `s06_sessions_f18a3` | Sessions.f18a3.test.tsx | **BLOCKED** | 2403.949 | 27.473 | **2431.422**（最大） | 11.898s |
| `s07_sessions_f18a5` | Sessions.f18a5.test.tsx | **BLOCKED** | 1867.160 | 27.371 | **1894.531** | 10.926s |
| `s08_sessions_f21w6` | Sessions.f21w6.test.tsx | **BLOCKED** | 2361.043 | 27.328 | **2388.371** | 11.906s |
| `s09_sessions_f20b3` | Sessions.f20b3delegationArea.test.tsx | **BLOCKED** | 2379.480 | 27.203 | **2406.683** | 11.266s |
| `s10_sessions_r14e` | Sessions.r14e.test.tsx | **BLOCKED** | 1792.805 | 27.320 | **1820.125**（最小） | 11.453s |

- 10/10 `wall_trigger=resource`、`orphans=[]`、九件套齐；**均无 `work/vitest.json`**（未进入用例执行，无 passed/failed、无失败断言）。
- 门判定 = adapter + child；每片 `rss_limit_mb=1800.0`（无 2048）。
- 对照 1600 轮：门限放宽后拦截时点由 `≈4.1s` 后移至 `≈11.4s`，观测峰值由 1605.5–1779.9 升到 1820.1–2431.4 —— 1600 轮最小读数是对更早启动阶段的截断观测。
- 聚合：`browser_1800_20261116/coverage_summary.json`；报告：`browser_1800_20261116/report.md`。

### 22.4 覆盖与 `U-23`

- **`covered_files/total_files = 0/10`**；PASS 0 / FAIL 0 / **BLOCKED 10** / 未跑 0。
- **`U-23` = `仍 BLOCKED`**：采样总峰值 **1820.125–2431.422MB** 全 >1800；最小片超 20.125MB，最大片超 631.422MB；瓶颈仍为 renderer-browser 启动底座。
- 按授权：**停片、不重试、不降墙、不改判据**；不以 Node/静态证据替代 browser 绿。

### 22.5 器械自检（F40；actual run）

| 检查 | 结果 | 证据 |
|---|---|---|
| 资源门能红（`--rss-limit-mb 1`） | **BLOCKED(resource_rss_high)**（total 36.215 > 1） | `selfcheck/sc_resource_red/` |
| 资源门能绿（同脚本 `--rss-limit-mb 1024`） | **PASS**（total 46.805 < 1024） | `selfcheck/sc_resource_green/` |
| 失败不误记 PASS（exit 7） | **FAIL（exit_code=7, nonzero_exit:7）** | `selfcheck/sc_fail_mapping/` |
| 1800 实测（未用 2048） | `rss_limit_mb=1800.0`（10/10 片）；`rss_limit_mb_values_observed=[1800.0]` | 各片 `resources.json`；`coverage_summary.json.config` |

- 1800 门实际峰值：配置 1800.0（10/10 片）；观测 total 峰值 1820.125–2431.422MB ⇒ **不得写「观测未超 1800」**；成立的是「门限=1800、未用 2048、因 total>1800 被拦」。

### 22.6 三值 / 边界

| 项 | 三值 |
|---|---|
| N 修正（1800 分片后） | **`未闭合`** |
| `U-23` | **`仍 BLOCKED`** |
| IS 子支线 | **`未闭合`** |

- **未起 live；未改产品/契约/public/.anchors/current-note/主锚；未改判据；未重试/未降墙；未用 2048；未用 Node 替代 browser；未跑 N=200；F701-a 未闭合；R14 未跑；BLOCKED/FAIL 不得写 PASS。**

### 22.7 变更区（append-only）

> v1（2026-11-16，N 浏览器 1800 分片验证叶）：新增 §二十二（台账、授权门限、逐片 1800 结果、覆盖/U-23、器械自检、三值/边界）。**未改** §一–§二十一。

## 二十三、N 浏览器 runner 策略调查与 1 片自检（append-only，2026-11-16）

### 23.1 台账

| 标签 | subagent_type | 任务 | actual agent id | 状态 |
|---|---|---|---|---|
| N 浏览器 runner 策略叶（无 live） | general（由 PL 拉起；本叶不可见自身 ID） | 只读调查 renderer-browser/Chromium 轻量配置；以 s10 经 F40 跑 1 片自检；不扩 10 片 | `当前不可判定`（由 F701-a-PL 从 task 工具结果捕获登记） | 已完成（1 片未通过；无 browser 证据） |
| GN-004 | — | 本叶未复核 | 当前不可判定（未启动） | 未开始 |

### 23.2 调查结论（只读，file:line）

| 项 | 位置 | 结论 |
|---|---|---|
| renderer-browser project | `cherry-studio-v1.9/vitest.config.ts:149-157` | `provider:'playwright'` / `headless:true` / `instances:[{browser:'chromium'}]`；**无 launchOptions** |
| 优化器 include | `vitest.config.ts:122-148` + `electron.vite.config.ts` renderer.optimizeDeps | 12 项显式 include（含 monaco）；renderer 侧另有重包 include |
| Chromium 参数注入点 | `@vitest/browser/dist/webdriver-KA1WiV0q.js:57-80` | `launchOptions = {...this.options?.launch, headless}` → `playwright.chromium.launch` |
| instances 覆盖规则 | `vitest/dist/chunks/cli-api.BkDphVBG.js:7540` | 有 `browser.instances` 时 `browser.providerOptions` **被忽略**；必须把 `launch` 放 instance 上 |
| 本叶产物 | `test_reports/f701a/is/n_fix/runner_20261116/` | `run_browser_runner.py` / `vitest.runner.config.ts` / `mem_probe_global.ts` / `report.md` |

### 23.3 归因（off-heap，不是 V8 heap / 不是 Chromium）

- `attr_debug` 实测：`heapUsed≈150–196MB`、`heapTotal≈274MB`、`external≈13MB`，但 `node.exe` RSS 涨到 **2032MB**；`chrome-headless-shell` 稳定 **237–239MB**（5 进程）。
- `NODE_OPTIONS=--max-old-space-size=1152` **无效**（`attr_heap` 1833.1MB 仍被拦）。
- Chromium `launch` args 已真实注入（CHROME_CMDLINE 含 marker `--n-runner-marker-20261116`），但**不解决 Node 峰值**。
- ⇒ 瓶颈 = **Vite/Rolldown 依赖优化器 native 内存**；同 hash 缓存目录 47+ `deps_temp_*`、无 `_metadata.json`，且出现 `Re-optimizing dependencies because vite config has changed`。

### 23.4 1 片自检（s10；`rss_limit_mb=1800`；F40）

| 候选 | 峰值 total | 六值 | 进入用例 | 备注 |
|---|---|---|---|---|
| native baseline | **2099.9** | **BLOCKED(resource)** | 否 | 复现 1800 轮底座 |
| heap cap 1152 | 1860.6 | **BLOCKED(resource)** | 否 | heap 非瓶颈 |
| native + chromium args + heap 1152 | 2095.4 | **BLOCKED(resource)** | 否 | chrome args 无效 |
| `noDiscovery` | 1738.5 | **FAIL** | 否 | `shallowequal` 缺失 |
| scoped discovery | 1827.8 | **BLOCKED(resource)** | 否 | entries 被覆盖 |
| drop monaco | 2221.1 | **BLOCKED(resource)** | 否 | 非单点 |
| single include + drop monaco | 2110.7 | **BLOCKED(resource)** | 否 | 不限制扫描 |
| `noDiscovery` + 最小 include | 741.9 | **FAIL** | 否 | setup `aria-query` 缺失 |
| `noDiscovery` + 扩展 include | 1693.8 / 1666.0 | **FAIL** | 否 | `react-is` 缺失 |
| root+project include/noDiscovery | **1583.2** | **FAIL** | 否 | `react-is` 仍 raw |

- **无候选达到 `passed>0`**；`total_tests=0`；**未扩其余 9 片**。
- 全部 run：`rss_limit_mb=1800.0`（15/15 `resources.json`，`values=[1800.0]`，**无 2048**）；`orphans=[]`。

### 23.5 下一策略（建议 PL/人类裁决）

1. **一次性授权暖缓存**：以受控更高上限（如 2560MB，仅暖缓存构建步）让 native 优化器完整提交 `_metadata.json`；随后 10 片在 **1800** 门下应回到 ~700MB（证据：2026-11-15 15:07 PASS 698MB）。**不把该上限用于正式证据 run**。
2. **修复缓存反复失效**：定位 config hash/`cacheDir` 稳定性与 `deps_temp_*` 不提交的根因（共享写面/他支线打断）。
3. **预构建 dep cache 产物**并只读挂载给 10 片；仍走真实 Chromium。
4. **独立 Chromium/Playwright 通道** + 预构建 dep cache；不改测试语义。
5. **测试分层**：纯逻辑迁 Node，仅 UI 留 browser；但 **Node 不得替代 browser 证据**，且 N-surface 组件多依赖 React 19 浏览器环境，覆盖有限。
6. **不建议继续**：`--max-old-space-size`、`--disable-gpu`/`--single-process`、单点 drop monaco、`test.include` 收窄。

### 23.6 三值 / 边界

| 项 | 三值 |
|---|---|
| N 修正 | **`未闭合`** |
| `U-23` | **`仍 BLOCKED`**（native s10 total 2099.9 > 1800） |
| IS 子支线 | **`未闭合`** |

- **未起 live；未改产品/契约/public/.anchors/current-note/主锚；未改判据；未降墙；未用 2048；未用 Node 替代 browser；未跑 N=200；F701-a 未闭合；R14 未跑；BLOCKED/FAIL 不得写 PASS。**
- 共享 `4096/8770/23333` 未触碰；未起 dev；`orphans=[]`；仅按适配器记录的本 PID 树清理。

### 23.7 变更区（append-only）

> v1（2026-11-16，N 浏览器 runner 策略叶）：新增 §二十三（调查 file:line、off-heap 归因、候选矩阵、s10 自检、下一策略、三值/边界）。**未改** §一–§二十二。证据：`test_reports/f701a/is/n_fix/runner_20261116/report.md`。


## 二十四、N 浏览器 runner off-heap 修复叶（append-only，2026-11-16）

### 24.1 台账

| 标签 | subagent_type | 任务 | actual agent id | 状态 |
|---|---|---|---|---|
| N 浏览器 runner off-heap 修复叶（无 live） | general（由 PL 拉起；本叶不可见自身 ID） | 查清 re-optimize 反复失效机制；同装置一次性暖缓存；1 片自检（s10）；不通则 3 策略 + BLOCKED | `当前不可判定`（由 F701-a-PL 从 task 工具结果捕获登记） | 已完成（build 步 >1800 → 按纪律停手；未扩 10 片） |
| GN-004 | — | 本叶未复核 | 当前不可判定（未启动） | 未开始 |

### 24.2 re-optimize 反复失效机制（file:line + 实测）

- 缓存目录唯一：`vitest/dist/chunks/cli-api.BkDphVBG.js:5385-5387` + `:6641` → `<root>/node_modules/.vite/vitest/<sha1(test.name)>`；sha1(`renderer-browser`)=`6ef375893d59a022b230d9df3d7d993f036ea8c9`（磁盘唯一带 deps 的目录）。
- 正式/处理目录与提交协议：`vite/dist/node/chunks/node.js:31280-31287`（`deps` / `deps_temp_<hash>`）、`:31061-31090`（commit=写 `_metadata.json` + 两次 rename + 删旧 temp）。
- 失效判定与动作：`node.js:30984-30985`（lockfileHash / **configHash** 变即提示）、`:30992-30995`（**rm -rf depsCacheDir**）。
- 孤儿根因：`node.js:31046-31057` —— `cleanUp()` 只在 `cancel()` 执行；`taskkill /T /F` 既不 commit 也不 cancel ⇒ `deps_temp_*` 永久残留。
- 配置层：`cli-api.BkDphVBG.js:6528-6560` —— 浏览器 web 优化器 **硬编码 `noDiscovery:true` / `entries:[]`**，成本 = `include` 清单（`cherry-studio-v1.9/vitest.config.ts:122-148`，13 项，含 monaco）；`sourcemap` 在 `node.js:31218-31225` 硬置 true，**config 无法关闭**。
- 实测（本轮）：预热 run stdout 逐字 `[vite] (client) Re-optimizing dependencies because vite config has changed`；`deps_temp` **56→57→58**；`deps/_metadata.json` 由「存在（configHash=775e83ed，异配置）」→ **不存在**。
- 结论：**自我强化的冷缓存死循环**——1800 门在优化完成前杀进程 ⇒ 永不 commit ⇒ 下一跑必冷；且任意候选配置会 rm 掉别人的 canonical 缓存。

### 24.3 一次性暖缓存（build 步）实测

| 项 | 值 |
|---|---|
| build case | `runs/prewarm_r3/`（native 配置，最轻文件 `R3TruncationOrphan.r3.test.ts`） |
| 结果 | **`BLOCKED(resource_rss_high)`**；wall 6.948s |
| 峰值 | child **2416.395MB** / adapter 27.469MB / **total 2443.864MB**（t=6.39s 仍上冲） |
| 门限 | `rss_limit_mb=1800.0`（**未用 2048**） |
| 处置 | 按任务纪律**先停**；未用更高上限跑正式测试；请求 PL/人类裁「仅 build 步」一次性上限（建议 ≥4096） |

- 关键事实：**最轻文件同样触发全量重优化且峰值更高**（因为 `noDiscovery:true`，成本与测试文件无关）。

### 24.4 1 片自检（s10，native，1800 门）

| 判据 | 结果 |
|---|---|
| total < 1800 | **不成立**：child 1791.207 + adapter 27.102 = **1818.309MB** |
| 进入用例（有 `vitest.json`） | **否**（`runs/s10_native/work/vitest.json` 不存在） |
| 语义（`react-is`/`aria-query`/`shallowequal`；`passed>0`） | **当前不可判定**（未进入执行，无观测面） |
| 覆盖 | **0/1**；未扩 10 片 |

### 24.5 三值 / U-23 / U-32

| 项 | 三值 |
|---|---|
| N 修正 | **`未闭合`** |
| `U-23` | **`仍 BLOCKED`** |
| `U-32` | **升级：`2048 亦不足`（冷优化 build 步实测 2443.864MB；真实上界当前不可判定）** |
| IS 子支线 | **`未闭合`** |

### 24.6 三策略（判 `BLOCKED(runner_capacity)`）

1. **授权一次性暖缓存 + 缓存写面隔离**（首选）：仅构建步上限 ≥4096MB → 预热至 `_metadata.json` 落盘 → 校验 configHash 一致 → 正式 10 片回 1800；**同时**给实验/候选配置独立 `cacheDir`（防再污染 canonical 缓存）+ 收尾只清自己 label 下的 `deps_temp_*`。
2. **独立 Chromium/Playwright 通道 + 预构建 dep cache 只读挂载**（真实 Chromium；需复刻 vi.mock/alias/setup 语义，工作量大）。
3. **分层**：纯逻辑迁 Node（`main`/`shared`），UI/布局留 browser；**Node 证据不得替代 browser 证据**，分母收缩须留痕。

### 24.7 边界

- **BLOCKED 不得写 PASS**；不以 Node/静态证据替代 browser 绿；未改判据/未降墙/未用 2048/未用 Node 替代 browser/未跑 N=200/未跑 R14。
- **未起 live；未改产品/契约/public/.anchors/current-note/主锚；未改仓库 vitest.config.ts；F701-a 未闭合。**
- 共享 `4096/8770/23333` 未触碰；未起 dev；`orphans=[]`；仅按适配器记录的自身 PID 树清理。

### 24.8 变更区（append-only）

> v1（2026-11-16，N 浏览器 runner off-heap 修复叶）：新增 §二十四（台账、机制 file:line、build 步实测、1 片自检、三值/U-23/U-32、三策略、边界）。**未改** §一–§二十三。证据：`test_reports/f701a/is/n_fix/runner_r2_20261116/report.md`。


## 二十五、N 浏览器 prewarm（build-only 4096）验证叶（append-only，2026-11-16）

### 25.1 台账

| 标签 | subagent_type | 任务 | actual agent id | 状态 |
|---|---|---|---|---|
| N 浏览器 prewarm（build-only 4096）验证叶 | general（由 F701-a-PL 拉起；本叶不可采集自身 ID） | 隔离 cacheDir + 一次 4096 build-only 预热 → 同配置二次初始化（configHash 稳定性）→ s10（1800）→ 扩其余 9 片 → 器械自检/红先证 | `当前不可判定`（由 F701-a-PL 从 task 工具结果逐字登记） | 已完成：10/10 片 PASS；88/88 用例；U-23/U-32 已闭合 |
| GN-004 | — | 本叶未拉起 | `当前不可判定` | 未开始 |

### 25.2 目标 1：隔离 cacheDir + 一次性预热（build-only，4096）

- 装置：`prewarm_isolated.py`（`-t __f701a_prewarm_never_matches__` + `--passWithNoTests`，collect-only）；配置 `vitest.isolated.config.ts` import 仓库 native 配置，仅改各 project `test.cache.dir` 到 `test_reports/f701a/is/n_fix/runner_r3_20261116/cache`。
- 实测（`runs/prewarm_build/`）：PASS，wall **10.611s**；**child 2510.316 / adapter 27.520 / total 2537.836MB**（≤4096；avail min 7356.0 ≥6144）；`deps` 由不存在 → **1305 文件 / 140,296,433 B**；`_metadata.json` commit：**configHash `232579dc`**、hash `94c8354f`、optimized 185 / chunks 507、sha256 `193c3ca2…`。
- 用例执行 = **0**（27 total / 27 pending，0 passed / 0 failed）→ build-only 合规。
- `deps_temp_*`：before 0 / after 0（`cleanup_isolated_temps.py` 定向只清本隔离目录，before 0 / removed 0 / after 0）。

### 25.3 目标 2：configHash 稳定性（二次初始化不 rm）

- `runs/prewarm_stable/`：PASS，wall **3.623s**（build 10.33s ⇒ 无重建）；total 739.082MB；`_metadata.json` **sha256 逐字不变**、**configHash `232579dc` 不变**、deps **1305 → 1305**、`deps_temp` 0→0、**无 `Re-optimizing dependencies because vite config has changed`**；用例仍 0 执行。
- 决定性补充（`runs/probe_confighash_native/`）：仅 cacheDir 不同的另一隔离目录冷预热，得**同一 configHash `232579dc` / hash `94c8354f`**（wall 7.51s，total 2483.692MB）⇒ **cacheDir 不进 configHash**，隔离预热产物对 native 配置同样可复用。

### 25.4 目标 3/4：正式分片（1800）

- s10（`Sessions.r14e.test.tsx`）：**PASS**，total **915.0MB**，wall 5.17s，**2/2 passed / 0 failed**，语义清洁。
- 扩 9 片（各 1 次）：s01 779.6MB 27/27、s02 849.4MB 12/12、s03 696.1MB 11/11、s04 919.8MB 9/9、s05 896.7MB 6/6、s06 903.2MB 8/8、s07 914.8MB 5/5、s08 919.6MB 4/4、s09 903.1MB 4/4 —— **全 PASS，语义清洁**。
- 汇总（`coverage_summary.json`）：`covered/total = 10/10`；`88/88` 用例通过；`failed=0`；`semantic_clean=10/10`；峰值 **696.1–919.8MB**；逐片 `rss_limit_mb=1800.0`、`orphans=[]`、九件齐。

### 25.5 三值 / U-23 / U-32

| 项 | 三值 |
|---|---|
| **N 修正** | **`已闭合`（本叶证据面；live/R14/N=200 不在授权内）** |
| **`U-23`** | **`已闭合`**（10/10 片 PASS、88/88、语义清洁、峰值 ≤919.8MB） |
| **`U-32`** | **`已闭合`（口径澄清）**：冷 build 步需 ~2.5GB（4096 内完成 commit），暖缓存正式片 1800 足够 |
| **IS 子支线** | **`未闭合`** |

### 25.6 边界

- **未起 live；未改产品/契约/public/.anchors/current-note/主锚；未改仓库 `vitest.config.ts`；未改判据/未降墙；未用 2048 跑用例；未用 Node 替代 browser；未跑 N=200；未跑 R14；F701-a 未闭合。**
- canonical 缓存前=后（`deps` 不存在、既有 58 个 `deps_temp_*` 未动）；非 vitest `node_modules/.vite/deps` 6269 文件未动；共享端口未触碰；未起 dev；`orphans=[]`。
- 副作用：① 首个 build run 因相对 `--outputFile` 在 `cherry-studio-v1.9/test_reports/…` 生成 1 个 `vitest.json`（读取取证后删除，runner 已改绝对路径）；② probe 配置首版被 PowerShell 改写致 `base is not defined`（D-T2），改 UTF-8 正确写入后复跑通过；③ 探针 cache 140MB 取证后删除。

### 25.7 变更区（append-only）

> v1（2026-11-16，N 浏览器 prewarm（build-only 4096）验证叶）：新增 §二十五（台账、预热实测、configHash 稳定性 + cacheDir 独立性、10 片表、三值/U-23/U-32、边界）。**未改** §一–§二十四。证据：`test_reports/f701a/is/n_fix/runner_r3_20261116/report.md`。
