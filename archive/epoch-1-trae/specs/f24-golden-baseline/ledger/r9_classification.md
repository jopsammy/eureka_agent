# f24 R9 分类档（R0*/Fva* 4 files / 6 tests）

> 任务：f24 A1 · **B 类 R9 分类叶**（人类裁：逐条二分；intentional-red 保留 known-red，stale-red 修）。
> 日期：2026-11-07｜状态：**分类完成 + 4 条 stale 已修绿；2 条 intentional 保持 known-red**。
> 写面：本档 + `test_reports/f24gb/channelA/static/r9/**`（+ 按人类指令最小修对应测试夹具/扫描区间）。
> 未改产品逻辑 / `public/` / 规则文件 / f24 原证据 / `current-note`。**不宣称 A1 / GB1 / C-GB-1 闭合。**

---

## (1) 工程过程

1. 定位 R9：`retry/logs/R0-Fva-6tests.txt`、`ledger/a1_brief.md`、`ledger/a1_retry_brief.md`、`f24-golden-baseline/spec.md`（§R9）、f39 regression 证据。
2. 逐条读 4 个测试原文与断言，并对照当前契约/产品：
   - `public/schema/subagent/subagent_state.schema.json`（1.2.0，f39 V1）——仍无 `unknown→running`。
   - `public/schema/subagent/subagent_cluster_actions.schema.json`（2.0.0）——`invokeHandlers` 仍含 `cluster-send-parent-message`。
   - `.trae/specs/f39-unified-termination/spec.md` §2.0.2/§2.1（activity-scoped）与 §5.3（`spec.md:448` fixture 审计）。
   - `.trae/documents/20261018_模块4_FV2_unknown_running_s0601草案.md`（s0601 仍为草案/分析中）。
   - `useClusterTreeActions.ts`（按 `record.affected/affectedRuns` 收敛）与 `subagentState.ts`（`driveTo`/`reopenMadokaStatus` 注释）。
3. 判定 6 条（见 (3)）并落 `r9/cases.json` + `r9/brief.md`。
4. 修 4 条 stale（仅测试/夹具/扫描区间），经 F40 适配器重跑：`30 passed / 2 intentional failed`。

---

## (2) 交接状态

- **已闭合（本叶）**：R9 逐条分类、4 条 stale 最小修 + F40 重跑取证、2 条 intentional 的 owner/失效条件登记。
- **未闭合 / 残余**：2 条 intentional-red（`FV-2a`/`FV-2b`）保持 known-red，owner = 模块4/模块0 s0601 契约；失效条件 = s0601 补 `unknown→running` 边。
- **三值**：本叶分类与 stale 修复 = **已闭合（本叶范围）**；R9 整体 known-red 残余 = **未闭合**（intentional 2 条待 s0601）。
- **接续入口**：`r9/cases.json`（机器可读）+ `r9/brief.md`；重跑日志 `r9/logs/R9-rerun.txt`。

---

## (3) 最终结果（逐条分类）

| # | 文件 | 测试 | 分类 | 核心依据 | owner | 失效条件 | 新状态 |
|---|---|---|---|---|---|---|---:|
| 1 | `R0RedF4ParentSurface.r0red.test.ts` | `R0RED-F4-02` | **stale-red** | 测试标题写「终止段」，实现却扫 2.0.0 仍合法的独立 `sendClusterParentMessage` 通道；只禁终止路径使用 | f27/模块0（test 区间错配） | 终止链重现父 `/prompt` 则重归因 | **PASS** |
| 2 | `R0M13TerminateRecord.r0m13.test.tsx` | `R0M13RED-H1-01` | **stale-red** | f39 activity-scoped：运行中 target 必在 `affected`；旧 fixture 不含 target（spec.md:448 明列需更新） | f27/f34（fixture） | f39 口径回退则重归因 | **PASS** |
| 3 | `R0RedH2Terminate.r0red.test.tsx` | `C2-03` | **stale-red** | 同上（共享 fixture `affected` 缺 target） | f27/f34（fixture） | 同上 | **PASS** |
| 4 | `R0RedH2Terminate.r0red.test.tsx` | `C2-04` | **stale-red** | 同上（`record.cause` 已过；卡在 registry 未投影 cancelled） | f27/f34（fixture） | 同上 | **PASS** |
| 5 | `Fva2B3UnknownRunningEdge.test.ts` | `FV-2a` | **intentional-red** | 红先证：契约 1.2.0 无 `unknown→running`；s0601 待批；改绿须契约变更、销毁证据 | 模块4/模块0（s0601） | s0601 补边并同步镜像/测试后 | **FAIL（known-red）** |
| 6 | `Fva2B3UnknownRunningEdge.test.ts` | `FV-2b` | **intentional-red** | 运行层证伪本体：`ingestMadokaStatus(running)` 自 unknown 为 no-op（`driveTo` 静默 return） | 模块4/模块0（s0601） | 同 FV-2a | **FAIL（known-red）** |

**统计**：intentional 2 / stale 4；修绿 4；残余 known-red 2。

---

## (4) stale 最小修证据（改前 → 改后）

### 4.1 `R0RED-F4-02`
- 改前：`extractEurekaParentMessageRegion`：`sendClusterParentMessage` → `getGovernanceChildLifecycle`；命中 3。
- 改后：`extractEurekaTerminationRegion`：`terminateClusterNode` → `getRootTerminalRecord`；命中 0。
- 契约依据：`subagent_cluster_actions.schema.json` 2.0.0 `invokeHandlers`（L20/L37）含 `cluster-send-parent-message`；`m13/contract.md:334`「只禁止终止路径使用 legacy，不要求删除通道定义」。
- 断言未改（仍 0 命中）。

### 4.2 `R0M13RED-H1-01` / `C2-03` / `C2-04`
- 改前：mock record `affected` 不含 target child → hook 按 f39 不伪造 target 终态。
- 改后：对应测试内 `mockResolvedValueOnce({ ...COMPLIANT_RESULT, record: { ...COMPLIANT_RECORD, targetSessionId: child, affected: [child] } })`。
- 契约依据：f39 `spec.md` §2.0.2/§2.1 A1（target 有运行 run ⇒ ∈ affected）+ `spec.md:448`（更新 fixture）。
- 断言未改（state=cancelled / cause=human_terminated / failureKind≠human_aborted）。

---

## (5) 重跑结果（F40 唯一入口）

- 命令要点：`test_entry_adapter.py --script .../run_rb_batch.py --list-file r9/r9_4files.txt --case-timeout-s 120 --whole-timeout-s 300 --approved-overrun --approval-ref R9-CLASSIFY-20261107 --stall-s 0`。
- 结果：`4 files：3 passed / 1 failed`；`32 tests：30 passed / 2 failed`。
- 2 failed = `Fva2B3` `FV-2a`/`FV-2b`（intentional，按设计）。
- 墙/资源：`wall_actual=5.232s`（limit 120s，无违规）；`child_rss_max=836.9MB`（limit 1024MB）；`avail_min=10451.3MB`；无 orphan。
- 修前日志：`r9/logs/R9-before-6tests.txt`（原 `retry/logs/R0-Fva-6tests.txt` 副本）；修后：`r9/logs/R9-rerun.txt`。
- F40 证据：`r9/evidence/R9-rerun-b/**`（run 级 `summary.json` + case 9 件）。
- 说明：首次 `R9-rerun` 因日志目录缺失（脚本 FileNotFoundError）作废，不采信；已以 `R9-rerun-b` 有效跑替代。

---

## (6) 不宣称

- 不宣称 A1 / GB1 / C-GB-1 闭合。
- intentional-red 未改绿（未把红证据改成绿）。
- 未改产品逻辑、未改 `public/`、未改规则文件、未改 f24 原证据、未写 `current-note`。
