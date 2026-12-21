# F701-a INT-W13 · INT-EXPORT 叶交付（模块12 TerminalView 公共面 + 纯映射）

> 叶：INT-EXPORT（W13 第 2 项前置）。日期：2026-11-16。
> **未自闭合**：INT / FC5 / F701-a 均未闭合；未跑 live / 通道 B；未接 cherry 宿主。
> 边界：只写模块12 `src/domain/**` / `src/index.ts` / 测试 / 证据；**未写 cherry / public / 模块0 / 其它模块**；未启动 dev；未重启共享核/桥。
> 方法：popper-sword + popper-sword-coding（红先证两跑制）；正式执行经 F40 唯一入口适配器。
> task_id：本会话未见自身 `task_id` → **当前不可判定**（按 rules-7-a 不伪造）。

## 一、导出公共面（file:line）

| 符号 | 落点 |
|---|---|
| `applyTerminalView` | `src/domain/index.ts:32`（named re-export，绑定 `./isObjectModel` 同一实现，无平行克隆） |
| `TerminalViewLike` / `TerminalSnapshot` / `TerminalApplyResult` | `src/domain/index.ts:33`（type-only re-export） |
| `applyTerminalViewToFact` | `src/domain/index.ts:35` |
| `SessionStateTerminalLike` / `TerminalFactLike` / `TerminalViewFactResult` / `TerminalViewReason` | `src/domain/index.ts:36-41` |
| 传递导出 | `src/index.ts:7` `export * from './domain'`（**未改动**，无需新增入口/平行 UI） |

未采用 `export * from './isObjectModel'`：显式点名四个符号，避免与既有 domain 导出面产生歧义。

## 二、纯映射 helper

`src/domain/terminalViewFact.ts`

- 入参：`TerminalSnapshot` + 兼容 V2 `SessionStateView.terminal` 的最小视图（`status/confirmed/integrity/source/terminal_id` + optional `reason/confirmed_at/terminal_event_id`；**`accepted_at` 不在类型里**）。
- 调用 `applyTerminalView`（K-11）做接受门；仅当事实可产出时才推进 snapshot。
- `endedAt` **只取 `confirmed_at`**，按 `terminal_view.schema.json#/definitions/timestamp` 形状校验；缺失/非法 → fail-closed。
- 映射（fail-closed，不伪造）：`failed→failed`；`interrupted→cancelled`；`completed/null/其它 → 不产出`。
- 幂等：重复 `terminalId` → `idempotent_duplicate`，无新 fact、版本不增。
- 不变量：`accepted === (fact !== null)`；`reason === null ⇔ accepted`；`accepted` 时 snapshot.version 才 +1；缺 `confirmed_at` 时 snapshot **不推进**（同一 terminal_id 补齐后仍可产出，不被 `seenTerminalIds` 毒化）。
- 返回：`{ snapshot, fact, accepted, reason }`。

## 三、测试（命令 / 计数 / PASS）

统一入口（所有执行均经 F40）：

```powershell
python test_reports/_harness/test_entry_adapter.py ^
  --script test_reports/f701a/integration/int_w13_20261116/export/run_m12_vitest.py ^
  --script-arg --environment --script-arg node --script-arg --pool --script-arg threads ^
  --script-arg src/__tests__/terminalViewFact.test.ts ^
  --case-timeout-s 120 --whole-timeout-s 300 --step-timeout-s 30 --stall-s 30 ^
  --approved-overrun --approval-ref "<delegation>" ^
  --evidence-dir test_reports/f701a/integration/int_w13_20261116/export/<case>
```

| 轮次 | 用例 | 结果 | 证据 |
|---|---|---|---|
| 目标绿 | `terminalViewFact.test.ts` 11 用例 | **PASS 11/11** | `evidence_green_target/**` |
| 导出面红 | 补 barrel 导出前 | **RED 1 failed**（E1 仅导出面断言红，其余 10 绿） | `evidence_red_export2/**` |
| 反事实红 | `TV_FACT_IMPL=bad` | **RED 7 failed**（G3/G4/G5/G6/G7/G9/G10；G9 明确 `accepted_at` 冒充报错） | `evidence_red_badimpl_final/**` |
| domain 回归 | 16 文件 / 262 tests（含目标 11） | **PASS，0 failed** | `evidence_green_regression_final/**`、`evidence_green_cluster_nodeopts/**`、`evidence_green_parity_nodeopts/**` |
| typecheck | `tsc --noEmit`（含 `src/index` 类型级导出探针） | **PASS rc=0** | `evidence_green_typecheck/**` |

回归覆盖：`isObjectModel`、`isTerminalFirst`、`isDelta`、`isDiff`、`isLabelCamera`、`isNodeEdge`、`domainParity.r9`、`r13DomainParity`、`r13StructureState`、`clusterTree`、`clusterIso`、`f39NodeActivity`、`R3GovernanceGroup.r3`、`stableNodes.r10`、`turnTimelineWorkTime.r9`、`terminalViewFact`。

> 运行说明（非判据放宽）：module12 的 vitest + jsdom/domain barrel 进程树在 1024MB 墙附近抖动；正式轮次使用 `--environment node --pool threads`，近墙用例追加 `NODE_OPTIONS=--max-old-space-size=512`。中间 `BLOCKED(resource_rss_high)` 轮次全部保留证据、拆分复跑，**未跳过任何用例、未放宽断言**。

## 四、红先证（两跑制）

1. **未导出形态必须红**：先写测试、后补 barrel。首跑 E1 红：
   `expected '/**\n * Module 12 domain public surfa…' to match /export \{ applyTerminalView \} …/`，同时 G1–G10 全绿 → 该判据只对导出面敏感（非恒真）。
2. **把 pending/failed 当 terminal、用 accepted_at 冒充 confirmed 必须红**：`TV_FACT_IMPL=bad` 下 7 条契约断言失败，其中
   `G9: expected '2026-11-16T09:00:00Z' to be '2026-11-16T10:00:00Z'`（bad 用 accepted_at），
   `G6: expected 'bad:missing' to be 'pending_is_not_terminal'`（bad 放行 pending）；
   E1/G1/G2/G8 仍绿 → 失败可归因到注入的反事实缺陷，而非 oracle 自身。

## 五、module12 文件 SHA-256

见 `export_evidence.json > module12_sha256`。关键：

| 文件 | SHA-256 |
|---|---|
| `src/domain/terminalViewFact.ts` | `01808448D0A4EF828FB6AD1C3C4E343024488AE84D4CFA4E38290EE7788AE130` |
| `src/domain/index.ts` | `8001D6C01D1759E34AD98F6809648EA24D420975B4355A3FB4F259EC9693CF11` |
| `src/__tests__/terminalViewFact.test.ts` | `95D8FA2AB115614272ECAC40F268C0BA3BA1A1790859253AB547F7006CDA18D6` |
| `src/index.ts`（未改） | `6D117265C59DFFFB779C036EFA27FAC24066751EB72368DE7F4A3C33AFD0556A` |
| `src/domain/isObjectModel.ts`（未改） | `FB8E1C91E385BB96A26D381902CB66B4552891D4385C808E8C9F85EBFA721DF7` |

## 六、dist 重建（需上层知悉）

`domainParity.r9.test.ts` 以 `dist/` 为仲裁者。新增导出后未重建 dist 时该回归红（`本地 barrel 相对 dist 命名空间的额外值为空`）。
已用 `build_m12_dist.py`（vite build，墙 110s，实耗 23.41s，rc=0）重建**模块12 自身 dist**；cherry/public 未触碰。
**这是超出「只写 src」最小写面的生成物**，在此显式登记；若上层要求不落 dist，则必须同时接受 domainParity 红或另行裁决。

## 七、残余 / 未闭合

1. **`src/index` 运行期 import 未执行**：module12 domain barrel 在 vitest 下进程树约 1GB，逼近/越过 F40 1024MB 墙；导出链由 **tsc 类型级探针**（`typeof import('../index')['applyTerminalView']`）+ E1 源行 oracle 证明。若需运行期 import 实证，须人类批准抬高 RSS 上限或改用非 vitest 独立 node 运行器。
2. **`reason=completed` 不产出 fact**（fail-closed）；若产品需要“正常完成”事实，须由 owner 扩展 `TerminalFactLike` 值域，本叶不擅自伪造。
3. **jsdom 视图层测试未跑**（不在本叶范围，且同一 1024MB 墙）。
4. **V2 terminal schema 仍标注“待批，未冻结”**；契约冻结后需复核字段/映射。
5. **rules-6 变更档未写 `.trae/documents/`**（受叶写边界约束）；本报告 + `export_evidence.json` 作为叶级变更记录，由上层按需归档。
6. 自身 `task_id` 未见 → 当前不可判定。

## 八、禁止写面核查

cherry：**否**；public：**否（只读）**；模块0 / 其它模块：**否**；live/dev/共享面：**未运行/未重启**。唯一越出最小 src 写面的对象 = **模块12 自身 `dist/`（构建产物，已登记）**。

## 九、不能宣称

不得据此宣称 INT 闭合、FC5 全过、CP3 过、F701-a 闭合、R14 完成；不得把 `UNCLOSED(demand_first_no_consumer)` 改写为产品红/绿；不得把 f39 `terminalFacts` 或测试桩当作 F701 消费者。
