---
timestamp: "2026-11-18 10:12:00"
issue_id: "模块0-20261118-02"
status: "分析中"
related_files:
  - "d:/eureka_agent/.trae/specs/r15-stop-scope-identity/spec.md"
  - "d:/eureka_agent/.trae/specs/s5-finalization/cherry-write-surface.md"
affected_modules: ["模块0", "模块8", "模块12", "模块i"]
---

# R15 · topology（结构面：工作图 / 点级矩阵 / 冲突图 / 独立集 / 委派 / 调度）

> 角色：R15 **中层**（group lead）。不自闭合；最终验收归上级 / 人类。
> 结构权威 = 指导书 §4；语义 = `spec.md`；执行 = `tasks.md`；证据 = `checklist.md`。

## 1. 组级契约（本中层交付物）

| 项 | 内容 |
|---|---|
| 组级交付物 | ① R15 四锚 + note；② W1/W2 契约修复与负向用例；③ W3 paired A/B 报告（人读 + 机器 manifest）；④ W4 证据包 |
| 消费者 | 上级（R15 验收）/ f34 残余台账 / f27 集群树 owner / 后续 IS 验证（另立） |
| 验收 | 指导书 §5 A/B/C/D 矩阵，三值可判；F40 唯一入口；红先证 |
| 基线 | 语义基线 = `spec.md §2`；指标基线 = **R15 自采 paired A**（不得用 R14 W21 / R14.5） |
| 失败回退 | 单叶失败 → 回该叶检查点（`tasks.md` 台账 `失败回退点`）；W1 未闭合 → W3 不得开始（指导书 W3 前置） |
| 依赖 | 共享核 / 桥（只读 attach）；`test_reports/_harness/test_entry_adapter.py`；dev 实例（offset 领用） |
| 成本窗口 | 单命令 ≤30s；单测试 ≤5min；单 MDLT 案 ≤120s；不无界等待 |

## 2. 工作图

```text
W0 基线与语义冻结（本中层自做，只读写 .trae/specs/r15-stop-scope-identity/**）
 ├─ spec/topology/tasks/checklist/note
 └─ 读：指导书 / ANSWER.md / W21 / R13.5 / f27 R9-3·usageInstances·terminalFacts / H5·H3 代码
        │
        ▼
W1 停止链契约修复（G1）
 ├─ E1 桥+适配 run 级作用域            [modules/模块0 免检区]
 ├─ E2 mirror 消费 terminal/idle        [cherry main；需令牌 → 闸门 Q-1]
 ├─ E3 停止路径 bypass 500/120          [cherry main；同 Q-1]
 ├─ E4 负向用例（旧 run 不封新 run等）  [modules/0 测试 + cherry 测试区段]
 └─ E5 A-1..A-4 机测（F40）             [依赖 E1-E3]
        │
        ▼
W2 集群树身份/状态（G2）
 ├─ S1 节点 id = childSessionId          [模块12 renderer；需 f27 令牌 → 闸门 Q-2]
 ├─ S2 usageInstances 降为历史
 ├─ S3 visibleInTurns 并集
 ├─ S4 节点状态三态
 ├─ S5 复活/停止
 ├─ S6 ghost 不可点 / 原子替换
 └─ S7 并发复用拒绝 / fork             [宿主侧，可能触及 cherry；同 Q-1]
        │
        ▼
W3 R14-C paired A/B（G3）——仅在 W1/W2 闭合后
 └─ 同实例 / 同输入 / viewport / label；n≥21 paired；D_commit≤80；layout_hash；label_count
        │
        ▼
W4 回归 / 证据 / 人审（G4）
 └─ F40 唯一入口；红先证；人读报告 + 机器 manifest
```

## 3. 点级矩阵（节点 / 写面 / 依赖 / 并行）

| 节点 | 角色 | 写面（精确） | 依赖 | 并行 |
|---|---|---|---|---|
| W0 | 中层（自做） | `.trae/specs/r15-stop-scope-identity/**` | 只读输入 | — |
| W1-E1 | 叶 | `modules/模块0_核适配层/u0_http_bridge.py`、`u0_kernel_adapter.py`（+ 对应 `test_u0_*.py`） | `spec.md §2.2` runId 规则 | 与 W2 设计并行；**与 W1-E2 契约串行前段** |
| W1-E2 | 叶 | `cherry-studio-v1.9/.../EurekaAgentService.ts`（mirror 区段 3960-4200 + 8850 邻域） | E1 的事件形状 | 与 E3 同文件 → **串行** |
| W1-E3 | 叶 | 同上文件（停止确认 / fallback 区段）+ `ChildSessionCoordinator.ts`（poll 区段） | E2 | 同文件串行 |
| W1-E4 | 叶 | `modules/模块0_核适配层/test_u0_bridge_terminal_projection.py` 等；cherry `__tests__/EurekaAgentService.w2BusyPush.test.ts` | E1-E3 | 可与 E1 并行（先写红） |
| W1-E5 | 叶 | `test_reports/r15/w1/**`（证据） | E1-E3 | 串行 |
| W2-S1..S7 | 叶（可合并为 1-2 叶） | `modules/模块12_集群树可视化/src/**`（domain/view/host 接线） | W1 事件语义（只读取） | 与 W1-E1 并行（不同写面） |
| W3 | 叶 | `test_reports/r15/w3/**` + 探针脚本 | W1+W2 闭合 | 两臂串行，逐样本 paired |
| W4 | 叶 | `test_reports/r15/w4/**` | W1-W3 | 串行收口 |

## 4. 冲突图（写面冲突 → 令牌 / 串行）

| 冲突面 | 冲突方 | 处置 |
|---|---|---|
| `EurekaAgentService.ts` | f34（I 组）、f39（K 组）、f29（P 组）、f26（N/L）、R15（mirror / stop 区段） | **A 组式单写**：R15 只写 mirror/stop 区段；与其他支线**不并行**；需人类确认区段授权（Q-1） |
| `modules/模块12/**` | f27 owner（B 组 + §4.1/f27 令牌） | R15 需 f27 owner 令牌（Q-2）；不与 f27 并行写同文件 |
| `u0_http_bridge.py` / `u0_kernel_adapter.py` | 仅 R15（本轮唯一写者） | 免检区，单写；不与 F701-a IS 支线并行 |
| `public/**` | 所有 | **R15 不写**；契约变更走 s0601 |
| 共享核 4096 / 桥 8770 / 23333 | 全机 | **只读**；不重启、不写 |
| `test_reports/**` | 跨支线证据域 | 只写 `test_reports/r15/**`；不改他支线目录 |

## 4.1 模块12 R15 逐文件写面清单（Q-2 授权，2026-11-18；清单外不可写）

```
modules/模块12_集群树可视化/src/
  domain/clusterTree.ts          ← 节点集合 / 去重键
  domain/forest.ts               ← 树结构拼装
  domain/identity.ts             ← 节点身份
  domain/state.ts                ← 节点状态投影（四态）
  domain/turnArchive.ts          ← 跨回合 / visibleInTurns 并集
  view/usageInstances.ts         ← usage 降为历史元数据
  view/usageView.ts              ← usage 视图（不建节点）
  view/ClusterTreeNode.tsx       ← 节点渲染 / ghost 不可点
  view/ClusterTreeCardModel.ts   ← 节点卡片模型
  view/ClusterTreePanel.tsx      ← 面板接线
  view/ClusterTreeCanvas.tsx     ← R15.5f 默认 OFF 越界写「追认并纳入」+ R15.5g nplus 默认；单行可回滚
  view/LabelLayer.tsx            ← R15.5g nplus 默认（仅 isR13NPlusEnabled 缺省值）
  view/intentGhosts.ts           ← ghost 原子替换
  view/NodeActionPanel.tsx       ← 节点动作（真实 id 才能停/进）
  src/__tests__/{clusterTree,usageInstances.r9,stableNodes.r10,f39CrossTurn,ghostHover.r9,intentGhosts.r9,r13CanvasMemo}.test.*
```

- f27 owner **只读复核**；R15 不改 `src/index.ts`、`src/view/index.ts` 导出面（除非仅追加且经 f27 owner 确认）。
- 与 f27 并行纪律：R15 写期间 f27 不在同文件写入；冲突按 `cross-branch-coordination`。

### 4.1a R15.5g 写面追认（2026-11-19 人类裁决）

- `ClusterTreeCanvas.tsx`（默认 OFF `__eureka_camera_bailout`）由 R15.5f 实施时不在本清单，**人类裁决：追认并纳入 R15 写面**；回滚 = 删除 `isCameraBailoutEnabled()` 与 `applyCamera` 的等值 bail 分支（单行开关，默认行为不变）。
- R15.5g B（nplus 默认 ON）写面 = `view/ClusterTreeCanvas.tsx`、`view/LabelLayer.tsx`（`isR13NPlusEnabled` 缺省值）+ cherry `ClusterTreeTrigger.tsx`（同名 helper）；`ClusterTreePanel.tsx` / `ClusterTreeIso.tsx` 只经 `isR13NPlusEnabled` 间接生效，无需改。
- 回滚 = 将各 helper 的 `: true` 改回 `: false`（或运行时显式 `globalThis.__eureka_r13_nplus = false`）。

## 5. 独立集与调度（每轮复核）

| 轮次 | 可并行独立集 | 理由 |
|---|---|---|
| 第 1 轮 | {W1-E1} ∥ {W1-E4 红先证设计} ∥ {W2-S1..S3 只读设计} | 写面互不重叠；E4 先红不依赖绿 |
| 第 2 轮 | {W1-E2} → {W1-E3}（同文件串行） | 单写纪律 |
| 第 3 轮 | {W1-E5 机测} ∥ {W2-S4..S7 实施}（若 Q-2 已解） | 装置窗口不同 |
| 第 4 轮 | {W3 A 臂} → {W3 B 臂}（逐样本 paired，不可并行混轮） | 同实例同输入要求 |
| 第 5 轮 | {W4} | 收口 |

**宽度规则**：资源门 `avail ≥ 6144MB`（目标 8192MB）；每实例串行启动；不设并行数上限，但**同文件单写**优先于并行。

## 6. 委派

- 每叶派发必须携带 `rules-7-a §八` 七项契约 + **G0 召回块**（逐字）：`先加载 G0-zero-mask-meta-discipline-ritual（Zero/lelouch）；每个节点显式召回，继续向下传递。`
- 每叶 `task_id` 由**其拉起方**（本中层）从 task 工具结果捕获并逐字回填 `tasks.md` 台账。
- 叶不得越级宣称闭合；遇人类裁决点 / 契约取舍 / 写面授权缺口 → 返回闸门包（证据 + 选项 + 待决问题 + `parent_task_id`）。
- 本中层的形变留痕：**保持中层**（组级契约仍成立，子分支共享 `spec.md §2` 语义基线与同一写面纪律）。

## 7. 回退点

| 检查点 | 回退内容 | 触发 |
|---|---|---|
| C0 | W0 四锚冻结 | 共识引用错误 / 四锚缺失 |
| C1 | W1-E1 完成（桥+适配 run 级） | 契约测试红且不可归因 |
| C2 | W1-E2/E3 完成（mirror + bypass） | A-2 机测不达标 |
| C3 | W2 完成（身份/状态） | B-1..B-5 任一 FAIL |
| C4 | W3 前置（pair 可成立） | 无 paired / 无 layout_hash → UNDECIDABLE，不得进 W3 结论 |
| C5 | W4 证据包 | F40 证据缺失 |

## 8. 不变量（全流程）

1. `public/**` 不写；共享核/桥不重启；不按名杀进程。
2. `unknown ≠ stopped`；不构造 idle；session 级 tombstone 禁用。
3. 测试唯一入口 = F40；单命令 ≤30s；单测试 ≤5min；无界等待禁止。
4. 每批次推进前先更新 `tasks.md` / `checklist.md` / `note.md`。
