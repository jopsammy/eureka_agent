# R2-6 · 模块10 SessionStatus × cancelled 对齐 —— 停手上报

- 时间：2026-10-24
- 角色：W1-β / R2 小收口叶（**不宣称 W1-β 闭合**）
- 结论：**BLOCKED（停手上报）**。`SessionStatus` 是 `public/schema/blackbox/` 契约的 TS 投影，宽化需 s0601 + 人类裁决 + Geass 写面；本叶按指令**未改任何代码、未改 public、未重建 dist、未跑构建/测试**。

---

## 1. 阻断依据（为什么本叶不能直接改）

`SessionStatus` 不是模块 10 私有类型，而是 `snapshot.sessionRing.sessions[].status` 的直接投影；该字段在 public 契约中是**闭枚举**：

| 证据 | 位置 | 内容 |
|---|---|---|
| 契约枚举（缺 `cancelled`） | `public/schema/blackbox/snapshot.schema.json:56` | `"status": { "type": "string", "enum": ["idle","opening","running","stopping","succeeded","failed","unknown"] }` |
| 契约版本 | `public/schema/blackbox/snapshot.schema.json:18` + `:6 $comment` | `schemaVersion` const `"1.8.0"`；$comment 明确 1.8.0 经 s0601 人类授权 |
| TS 投影（缺 `cancelled`） | `modules/模块10_黑盒真相感知/src/collector/types.ts:44` | `export type SessionStatus = 'idle' \| ... \| 'failed' \| 'unknown'` |
| 投影承载字段 | `modules/模块10_黑盒真相感知/src/collector/types.ts:50` | `status: SessionStatus`（`SessionRingEntry`） |
| 契约描述另一处 | `public/schema/blackbox/snapshot.schema.json:383` | coordinator scope 描述仍写「七态」（描述层，非枚举） |
| frames 契约复用 | `public/schema/blackbox/frames.schema.json:19` | `snapshot: { "$ref": "snapshot.schema.json" }` |
| ipc 契约复用 | `public/schema/blackbox/ipc.schema.json:52` | `snapshot: { "$ref": "snapshot.schema.json" }` |

**关键否决点**：模块 10 对 `childStatus` 是**原值透传**，不做状态映射：

- `modules/模块10_黑盒真相感知/src/collector/orchestrator.ts:1596`：`const status = isChild ? this.host.sessions.childStatus(sid) : ...`
- `modules/模块10_黑盒真相感知/src/collector/orchestrator.ts:1604`：`status,`（直接写入 `SessionRingEntry`）
- `modules/模块10_黑盒真相感知/src/ui/panelModel.ts:264`：`status: e.status`（继续原值投影到面板）

因此只在 `types.ts:44` 加字面量，会让运行时快照真的出现 `status:"cancelled"`，**直接违反 snapshot 契约枚举**（帧/导出/渲染帧同样经 `$ref` 校验）。任务要求的「不得默认映射成 failed/succeeded」也排除了在模块 10 内做降级映射——把已确证的 `cancelled` 写成 `unknown` 同样违背 I3（未知即未知，不得把已知写成未知）。

**已登记同因**：`test_reports/f27/r2r3/g2/G2_REPORT.md:222`（残余 #13）与 `g2/wp-p1/REPORT.md §6-1` 已明确「正解 = 模块 10 走 s0601 宽化」；`cherry-studio-v1.9/src/main/services/blackbox/index.ts:163-165` 注释亦写明同一结论。

---

## 2. 本叶实际动作（只读 + 证据落盘）

- 已读：模块 10 的 `AGENTS.md`（§3.3 契约锚点 / §3.4 改 `src/` 必重建 dist）、`launcher.py` 用法、`types.ts`、`orchestrator.ts`、`panelModel.ts`、`registry.contract.test.ts`、cherry `blackbox/index.ts`、public snapshot 契约。
- 已建改前快照（**未修改任何源文件**）：`test_reports/f27/r2r3/snapshots/pre/r2-6/`
  - `modules/模块10_黑盒真相感知/src/collector/types.ts`
  - `modules/模块10_黑盒真相感知/src/collector/orchestrator.ts`
  - `modules/模块10_黑盒真相感知/src/ui/panelModel.ts`
  - `modules/模块10_黑盒真相感知/src/collector/__tests__/eventFlow.test.ts`
  - `cherry-studio-v1.9/src/main/services/blackbox/index.ts`
  - `SHA256SUMS.txt`（含 `dist/index.js` / `dist/index.d.ts` 基线指纹）
  - 说明：public schema **未复制、未哈希**——本机策略对含 `public/**` 路径的 shell 命令一律拒绝；契约内容以只读 `read` 工具取证，且**未做任何改动**。

### 未做的事（显式）

- 未改 `types.ts`、未加 `cancelled`
- 未改 cherry `blackbox/index.ts`、未去掉 `as SessionStatus`
- 未改 `public/schema/blackbox/**`
- 未跑模块 10 测试 / typecheck / build，未重建 dist
- 未跑 cherry `typecheck:node/web`
- 未跑 MDLT / 未重启 dev / 未触共享核桥

因此本叶**没有 RED→GREEN 记录**：RED 的前置条件（可合法落地的 `cancelled` 用例）在契约未授权前无法建立。

---

## 3. 授权后的一次性执行清单（供 lead/人类裁决后复用）

若走 s0601 MINOR 宽化，建议一次做完以下闭环（否则只改 TS 会红）：

1. **public 契约（Geass 写面，s0601）**
   - `snapshot.schema.json:56` enum 增 `"cancelled"`（放在 `failed` 附近或 `failed` 后）。
   - `snapshot.schema.json:383` coordinator 描述「七态」→ 补 `cancelled`（描述层）。
   - 版本推进：`$comment @version` + `:18 schemaVersion const`。注意 `meta.schemaVersion` 是 const，**MINOR 必须同步 1.9.0**；同时 `types.ts:22 SnapshotMeta.schemaVersion` 需同步。
   - `frames.schema.json` / `ipc.schema.json` 为 `$ref`，无需改字段，但需回归样例。
   - CHANGELOG / 变更档留痕（s0601 流程）。
2. **模块 10**
   - `types.ts:44` 加 `'cancelled'`，注释注明来源 = H1=A 主进程协调器终态（`ChildLifecycle`）。
   - `orchestrator.ts:1597` `inFlight` 判定保持 `cancelled` 为**终态**（不并入 opening/running/stopping）；`activeCount` 语义不变。
   - 新增可机判用例：child 状态 `cancelled` → `sessionRing.sessions[].status === 'cancelled'`（或 `childStatus` 投影层）；并做先红（改前类型/枚举拒绝）后绿。
   - 跑 `registry.contract.test.ts` + `depDag.assert.test.ts` + 模块 10 typecheck；`launcher.py pnpm build` 重建 dist。
3. **cherry**
   - `blackbox/index.ts:166` 去 `as SessionStatus`；删除/改写 `:162-165` 的临时说明注释。
   - `typecheck:node` / `typecheck:web` 归零。

### 备选（不建议）

- 保持 `as SessionStatus` 现状：运行时值不丢，但类型面缺口持续，且断言会掩盖未来同类漂移。
- 在 cherry 侧映射 `cancelled → unknown`：可去断言且契约不破，但**把已确证终态降级为未知**，违背黑盒 I3 与 H1=A 的可观测语义，不建议作为收口。

---

## 4. 残余 / 回报主线程

1. **本叶 BLOCKED**：`SessionStatus` 属 public 契约（`snapshot.schema.json:56` 枚举），宽化必须 s0601；请 lead 决定是否立项 s0601 并授权 Geass 写 `public/schema/blackbox/snapshot.schema.json`。
2. 若授权，请同时确认 **schemaVersion 1.8.0 → 1.9.0** 的 MINOR 推进（`meta.schemaVersion` 为 const，波及 `types.ts:22` 与契约测试/样例）。
3. `as SessionStatus` 在 s0601 落地前**保持现状**（运行时保留 `'cancelled'`，不伪装 failed）；本叶未动它。
4. 写面约束遵守：未触碰 `public/**`、`opencode/**`、其他模块、共享核/桥/dev。
5. **不宣称 W1-β 闭合**。
