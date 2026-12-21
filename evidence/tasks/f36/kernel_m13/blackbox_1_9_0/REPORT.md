# W1-β / M13 · 模块10 + cherry 适配器 `sessionRing.status='cancelled'`（snapshot.schema 1.9.0）同步实现

- 批次：M13 H1=A（人类/治理终止 = 非失败终态）同步实现
- 契约前提（人类已直接写入，本批**未触碰** `public/**`）：`public/schema/blackbox/snapshot.schema.json`
  - `meta.schemaVersion.const = "1.9.0"`
  - `sessionRing.sessions[].status.enum += "cancelled"`（与 `stateTimeline.transitions[].to` coordinator 域注释同源）
  - `public/schema/blackbox/CHANGELOG.md` 已登记（人类侧）
- 状态：**本批实现与双通道机测已完成；不宣称 W1-β 闭合**（人类活测 / 运行期生效由主线程处置）

---

## 一、写面合规

| 项 | 结果 |
|---|---|
| `modules/模块10_黑盒真相感知/**`（含 dist 重建） | 已改（授权内） |
| `cherry-studio-v1.9/src/main/services/blackbox/index.ts` | 已改（授权内） |
| `test_reports/f36/kernel_m13/blackbox_1_9_0/**` | 已写（授权内） |
| `public/**` | **零改动**（人类已写入 1.9.0；本批只读消费） |
| `opencode/**`、其他模块 | 零改动 |
| 核 / 桥 / dev 重启、MDLT | **未执行**（本批禁止） |

## 二、改前快照

`snapshots/pre/`（原文副本）+ `snapshots/pre/SHA256_PRE.txt`：

| 文件 | SHA256（改前） |
|---|---|
| `modules/模块10_黑盒真相感知/src/collector/types.ts` | `3CE094F6…1A6F0A2` |
| `modules/模块10_黑盒真相感知/src/collector/orchestrator.ts` | `EBE4D281…32F7A6AD` |
| `modules/模块10_黑盒真相感知/src/ui/panelModel.ts` | `9BC432DD…C8449A9B` |
| `cherry-studio-v1.9/src/main/services/blackbox/index.ts` | `19B90345…99C0D179F6F` |

改后：`SHA256_POST.txt`；逐行 diff：`changes.diff`（`git diff --no-index`，pre 副本 vs 现行）。

## 三、改动清单（file:line）

### 3.1 模块10（契约投影 + 生产者）

| file:line | 改动 |
|---|---|
| `modules/模块10_黑盒真相感知/src/collector/types.ts:22` | `schemaVersion: '1.8.0'` → `'1.9.0'`（**常量必须同步**；其余 `1.8.0` 历史节注释按任务保留） |
| `modules/模块10_黑盒真相感知/src/collector/types.ts:44-59` | `SessionStatus` union 宽化：新增 `'cancelled'`（置于 `failed` 后），并加注释「H1=A 人类/治理终止的非失败终态；不得折叠成 failed/succeeded；词表外 fail-closed 不变」 |
| `modules/模块10_黑盒真相感知/src/collector/orchestrator.ts:1405` | 快照 `meta.schemaVersion` 产出 `'1.9.0'`（类型系统强迫同步：**改前即 tsc 红锚点**） |
| `modules/模块10_黑盒真相感知/src/ui/panelModel.ts` | **无需改动**（`PanelSessionView.status` 直接引用 `SessionRingEntry['status']`，`projectSessions` 零映射透传；union 宽化后自动生效）。已由新测试钉死「不折叠」 |
| `modules/模块10_黑盒真相感知/dist/**` | 重建（`vite build`，见 §五） |

消费/映射面核查（`cancelled` 原值透传，无折叠点）：

- `orchestrator.ts:1596-1611` `buildSessionRing`：子会话 `status = host.sessions.childStatus(sid)` 原值入环；
  `inFlight` 只含 `opening|running|stopping`（`:1597`）→ `cancelled` **不计 A 层在飞**，`activeCount` 不含它（`cancelled` 是终态）；
- `orchestrator.ts:1907+` `diffSessionsIntoFlow`：`child:${status}` 原值入流，不归并；
- `ui/panelModel.ts:113/273`：`status` 原值投影；
- `ui/BlackboxPanel.tsx:476`：直接渲染 `${s.status}`（原词，零措辞折叠）；
- `shared/*`：无 `SessionStatus` 词表/白名单映射（词表外值仍按既有 fail-closed 语义，未被本批放宽）。

### 3.2 cherry 适配器

| file:line | 改动 |
|---|---|
| `cherry-studio-v1.9/src/main/services/blackbox/index.ts:162-166` | 去掉 `as SessionStatus` 窄化断言 → `childStatus: (id): SessionStatus => childSessionCoordinator.getStatus(id).state`（**返回类型标注直接消费模块10 类型**，赋值即契约校验，不再有断言遮蔽）；注释同步为 1.9.0 已扩契约 |

`ChildLifecycle`（`agents/services/channels/ChildSessionCoordinator.ts:13-22`）八态与宽化后 `SessionStatus` **逐字同域**，故删断言后无需任何映射。

### 3.3 测试同步（版本常量机械连带，非放宽）

| file:line | 改动 |
|---|---|
| `modules/模块10_黑盒真相感知/src/collector/__tests__/m13Cancelled.test.ts`（新增） | `:22` 类型面 `const CANCELLED: SessionStatus = 'cancelled'`；`:80` 编排层透传 + `activeCount=0`；`:94` 面板投影零折叠 |
| `…/collector/__tests__/collector.test.ts:363,597` | 产出快照版本断言 → `1.9.0` |
| `…/collector/__tests__/e50.test.ts:233,260` | 契约 const 断言 + orchestrator 产出断言 → `1.9.0` |
| `…/collector/__tests__/e57.test.ts:112,115` | 同上 → `1.9.0` |
| `…/collector/__tests__/eventFlow.test.ts:408` | 同上 → `1.9.0` |
| `…/ui/__tests__/panelModel.test.ts:59` | fixture `meta.schemaVersion` → `1.9.0`（类型面连带） |
| `…/ui/__tests__/blackboxHostPromptSubmitWiring.test.ts:80` | 契约 const 断言 → `1.9.0` |
| `cherry …/blackbox/__tests__/export.test.ts:129`、`export.e57.test.ts:166` | fixture `meta.schemaVersion` → `1.9.0`（dist 类型连带） |
| `cherry …/blackbox/__tests__/export.e57.test.ts:136` | 导出快照版本断言 → `1.9.0` |

## 四、RED → GREEN

### RED（改前，`RED_typecheck.log` / `RED_tests.log`）

1. **类型面 RED（本批核心判据）**：新测试先落盘，`tsc --noEmit` 报——
   ```
   src/collector/__tests__/m13Cancelled.test.ts(22,7): error TS2322:
     Type '"cancelled"' is not assignable to type 'SessionStatus'.
   src/collector/__tests__/m13Cancelled.test.ts(59,49): error TS2322:
     Type '"1.9.0"' is not assignable to type '"1.8.0"'.
   ```
   → 证明改前**契约投影不接受 `cancelled`**（窄化断言 `as SessionStatus` 正是遮蔽此缺口的装置）。
2. **运行期 RED（版本常量漂移）**：public 已 1.9.0 而模块测试仍断言 1.8.0 ——
   `3 failed | 411 passed (414)`；失败项 = `e50.test.ts`(契约 const)、`e57.test.ts`(契约 const)、`blackboxHostPromptSubmitWiring.test.ts`(契约 const)。

> 诚实说明：**运行期透传路径改前已经存在**（编排/面板本来就不折叠 status），新测试的 2 条运行期断言在改前即通过；RED 的可判定证据是**类型面**（+版本常量漂移）。这正是「契约缺口被类型断言遮蔽」的形态，本批的修复实质是**让类型面承认契约并去掉遮蔽**。

### GREEN（改后）

| 门 | 命令 | 结果 | 日志 |
|---|---|---|---|
| 模块10 typecheck | `python launcher.py pnpm typecheck` | **0 错** | — |
| 模块10 全量测试 | `python launcher.py pnpm test` | **33 files / 414 tests 全绿** | `GREEN_tests.log` |
| 必跑件（契约投影 + 依赖 DAG） | `pnpm exec vitest run src/shared/__tests__/registry.contract.test.ts src/shared/__tests__/depDag.assert.test.ts` | **2 files / 20 tests 全绿** | `baseline_mandatory_tests.log` |
| 模块10 build | `python launcher.py pnpm build` | **built in 2.56s，0 error**；`dist/index.js` 248.14 kB | `build.log` |
| cherry `typecheck:node` | `python run_pnpm.py typecheck:node` | **EXIT_CODE = 0** | `typecheck_node.log` / `typecheck_node_final.log` |
| cherry `typecheck:web` | `python run_pnpm.py typecheck:web` | **EXIT_CODE = 0** | `typecheck_web.log` |
| cherry blackbox 测试 | `python run_pnpm.py exec vitest run --project main src/main/services/blackbox` | **14 files / 120 tests 全绿，EXIT_CODE = 0** | `cherry_blackbox_tests.log` |

## 五、dist 重建与 public↔dist 一致性

- 重建方式：`modules/模块10_黑盒真相感知/launcher.py` → `pnpm build`（Python subprocess 调 `pnpm.cmd`，`cwd=`模块10，`creationflags=0x08000000` 无窗；单次 <10s，远低于 5min 上限）。
- 产物时间戳：`dist/index.js|cjs|d.ts @ 2026/10/24 12:34`。
- 一致性机械核验（`public_dist_consistency.txt`，读取 public 契约 + dist 产物比对）：
  ```
  public.snapshot.meta.schemaVersion.const = 1.9.0
  public.sessionRing.status.enum = ['idle','opening','running','stopping','succeeded','failed','cancelled','unknown']
  dist.index.js has schemaVersion: "1.9.0" = True
  dist types.d.ts: export type SessionStatus = 'idle' | ... | 'failed' | 'cancelled' | 'unknown';
  CONSISTENT = True
  ```
- 端到端契约校验（`public_dist_consistency` 之外的强证据）：用重建后的 dist 真跑编排器产出含 `cancelled` 的快照
  （`scripts/emit_snapshot.mjs` → `{"schemaVersion":"1.9.0","statuses":["ses-child:cancelled","ses-main:idle"],"activeCount":0}`），
  再以 `jsonschema 4.25.1` 按 `snapshot.schema.json`（draft-07）校验（`schema_validation.txt`）：
  ```
  VALID_AGAINST_PUBLIC_SCHEMA = True
  ```
- **结论：public 与 dist 一致，rebuild 成功**（不触发「停手上报」条件）。

## 六、残余与未闭合项（显式登记，不沉默）

1. **运行期生效未验证**：cherry 主进程 bundle **不热加载**（AGENTS §4.13 陷阱⑤），本批禁止重启核/桥/dev，
   故 dev 实例运行期读到的新 dist 需主线程统一重启后生效——本批只证明「构建/类型/测试/契约」面。
2. **人类活测/观感未做**：本批禁 MDLT 与人类活测；`cancelled` 在面板上以原词 `cancelled` 呈现
   （无中文措辞映射，如「已终止」）——措辞层若需中文化，属后续措辞批（未在本批范围内擅自加）。
3. **`stateTimeline` coordinator 域 `cancelled` 迁移**：机制走既有 `trackStateTransition(to: string)` 原值路径
   （E57 已覆盖 coordinator 迁移），本批**未新增 cancelled 专项迁移用例**（缺失如实登记）。
4. **`snapshot.schema.json` 头部 `$comment` 历史串**仍含 1.8.0 段（契约文本演进史），属 public 侧、本批不得改。
5. **W1-β 闭合未宣称**：本批为「适配实现 + 机测」，闭合裁决权在主线程 / 人类。

## 七、证据索引（本目录）

```
REPORT.md                      本报告
changes.diff                   pre 副本 vs 现行（4 个被改动/被核验文件）
SHA256_POST.txt               改后 SHA256（4 源文件 + dist 三件）
snapshots/pre/*                改前原文副本 + snapshots/pre/SHA256_PRE.txt
RED_typecheck.log              类型面 RED（2 error TS2322）
RED_tests.log                  运行期 RED（3 failed / 411 passed）
GREEN_tests.log                模块10 全量 GREEN（33 files / 414 tests）
baseline_mandatory_tests.log   registry.contract + depDag.assert（2 files / 20 tests）
build.log                      dist 重建（vite build）
typecheck_node.log / typecheck_node_final.log / typecheck_web.log  cherry 双腿 0
cherry_blackbox_tests.log      cherry blackbox 14 files / 120 tests
public_dist_consistency.txt    public 契约 ↔ dist 产物比对
schema_validation.txt          dist 实产快照 × public schema（jsonschema）校验
scripts/emit_snapshot.mjs      快照产出探针（无窗，经 launcher.py）
scripts/snapshot_cancelled.json 探针产出（含 cancelled）
```
