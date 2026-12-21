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
