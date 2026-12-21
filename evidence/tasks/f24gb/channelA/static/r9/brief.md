# f24 A1 · B 类 R9 分类叶 · brief

> **角色**：f24-golden-baseline · R9 分类叶（B 类，逐条二分：intentional-red / stale-red）。
> **日期**：2026-11-07｜**写面**：`test_reports/f24gb/channelA/static/r9/**` + `.trae/specs/f24-golden-baseline/ledger/r9_classification.md`（+ 按人类指令最小修对应 stale 测试）。
> **唯一入口**：正式执行经 `test_reports/_harness/test_entry_adapter.py`（F40）；未直跑 vitest 作 PASS 证据。
> **未改产品逻辑 / public / 规则 / f24 原证据 / current-note**；**不宣称 A1 / GB1 / C-GB-1 闭合**。

---

## 0. 结论

| 分类 | 数量 | 测试 |
|---|---:|---|
| **intentional-red（保留 known-red）** | **2** | Fva2B3 `FV-2a` / `FV-2b` |
| **stale-red（修测试→转绿）** | **4** | F4 `R0RED-F4-02`、R0M13 `R0M13RED-H1-01`、R0RedH2 `C2-03` / `C2-04` |

- **修改前**：`R0-Fva-6tests` = 4 files / 6 failed + 26 passed。
- **修改后**（F40 适配器 `R9-rerun`）：4 files / **2 failed + 30 passed**；2 failed = 仅剩的 2 个 intentional-red。
- **六值**：case `R9-rerun` = `FAIL`（**预期**：仅 intentional-red 红）；4 个 stale 文件 = `PASS`。`wall_actual=5.232s ≤ 120s`，`child_rss_max=836.9MB < 1024MB`，`avail_min=10451.3MB`，无 orphan。

---

## 1. 逐条分类

| # | 文件 | 测试 | 分类 | 依据（一句话） | 新状态 |
|---|---|---|---|---|---:|
| 1 | `R0RedF4ParentSurface.r0red.test.ts` | `R0RED-F4-02` | **stale-red** | 测试扫错区间：把 2.0.0 仍合法的独立 `sendClusterParentMessage` 当「终止段」；只应禁终止路径使用 | PASS |
| 2 | `R0M13TerminateRecord.r0m13.test.tsx` | `R0M13RED-H1-01` | **stale-red** | f39 activity-scoped：运行中的 target 必在 `affected`；旧 fixture 不含 target（f39 spec 明列需更新） | PASS |
| 3 | `R0RedH2Terminate.r0red.test.tsx` | `C2-03` | **stale-red** | 同上（fixture `affected` 缺 target） | PASS |
| 4 | `R0RedH2Terminate.r0red.test.tsx` | `C2-04` | **stale-red** | 同上（record.cause 已通过；卡在 registry 未投影 cancelled） | PASS |
| 5 | `Fva2B3UnknownRunningEdge.test.ts` | `FV-2a` | **intentional-red** | 红先证：契约 1.2.0 无 `unknown→running` 边；s0601 待批；改绿须契约变更、会销毁证据 | FAIL（known-red） |
| 6 | `Fva2B3UnknownRunningEdge.test.ts` | `FV-2b` | **intentional-red** | 同上（运行层 `ingestMadokaStatus` no-op 的证伪本体） | FAIL（known-red） |

---

## 2. stale 最小修（仅测试/夹具，不改产品）

### 2.1 `R0RED-F4-02`（扫描区间纠偏）
- **修前**：`extractEurekaParentMessageRegion` 取 `export async function sendClusterParentMessage` → `getGovernanceChildLifecycle`；测得 3 命中。
- **修后**：`extractEurekaTerminationRegion` 取 `export async function terminateClusterNode` → `export function getRootTerminalRecord`；测得 0 命中。
- **为什么是 stale 而非产品红**：`subagent_cluster_actions` **2.0.0**（2026-11-06 已落）`invokeHandlers` 仍含 `cluster-send-parent-message`（schema L20/L37）；M13 contract §「legacy parent-message 生命周期」明确「只禁止终止路径使用 legacy，不要求删除通道定义」。测试标题本就写「终止段」，实现却扫了独立通道函数 → 区间错配。
- **覆盖不变**：断言仍为「终止链 0 命中」，未放宽。

### 2.2 `R0M13RED-H1-01` / `C2-03` / `C2-04`（fixture 对齐 f39）
- **修前**：共享 `COMPLIANT_RECORD.affected` 不含本测试的 target child；hook 按 f39 正确语义只收敛 `affected`，target 不被伪造终态 → registry 仍 running。
- **修后**：仅在对应测试内 `mockResolvedValueOnce({ ...COMPLIANT_RESULT, record: { ...COMPLIANT_RECORD, targetSessionId: child, affected: [child] } })`。
- **为什么是 stale**：f39 v12 人类终裁「activity-scoped」——target 自身有运行 run 时必进 `affectedRuns[]/affected[]`；f39 `spec.md:448` 消费者审计**明确**要求「旧 fixture 期望 affected 不含 target → 更新 fixture」。
- **覆盖不变**：断言（state=cancelled、cause=human_terminated、failureKind≠human_aborted）逐字未改；只是让输入记录符合当前契约。

---

## 3. 重跑（F40）

```text
python test_reports/_harness/test_entry_adapter.py \
  --script test_reports/f24gb/channelA/static/retry/run_rb_batch.py \
  --script-arg --list-file --script-arg test_reports/f24gb/channelA/static/r9/r9_4files.txt \
  --script-arg --out --script-arg test_reports/f24gb/channelA/static/r9/logs/R9-rerun.txt \
  --case-id R9-rerun --cwd D:\eureka_agent \
  --case-timeout-s 120 --whole-timeout-s 300 --approved-overrun --approval-ref R9-CLASSIFY-20261107 \
  --stall-s 0 --evidence-dir test_reports/f24gb/channelA/static/r9/evidence/R9-rerun-b
```

- 结果：`Test Files 1 failed | 3 passed (4)`；`Tests 2 failed | 30 passed (32)`。
- 失败仅：`Fva2B3UnknownRunningEdge.test.ts` 的 `FV-2a` / `FV-2b`（intentional）。
- 证据：`r9/evidence/R9-rerun-b/{summary.json,R9-rerun/{result,time_wall,preflight,cmd,stdout,stderr,progress,resources,orphans}.json|log}`。
- 说明：首次 `R9-rerun` 因 `logs/` 目录不存在导致 `run_rb_batch.py` 写日志 FileNotFoundError（器械/环境问题，非产品结果），已建目录并以新证据目录 `R9-rerun-b` 重跑；该无效跑不采信。

---

## 4. 残余（显式）

- **2 个 intentional-red**：`Fva2B3UnknownRunningEdge` `FV-2a`/`FV-2b` 保持 known-red。
  - **owner**：模块4 / 模块0（`subagent_state` s0601 契约）。
  - **失效条件**：s0601 将 `unknown→running` 写入契约并同步三镜像 + 测试后，本用例转绿并去「预期红」。
  - **为什么不能改绿**：这是红先证/反例证据；改绿需 `public/` 契约变更（受保护，须人类批准），且会销毁「契约缺边」的证据。
- stale 4 条已修并转绿；若 f39 activity-scoped 口径回退，或终止链重新引入父 `/prompt`，则重归因。

---

## 5. 证据路径

- 机器可读：`test_reports/f24gb/channelA/static/r9/cases.json`
- 修前日志：`test_reports/f24gb/channelA/static/r9/logs/R9-before-6tests.txt`（= 原 `retry/logs/R0-Fva-6tests.txt` 副本）
- 修后日志：`test_reports/f24gb/channelA/static/r9/logs/R9-rerun.txt`
- F40 证据：`test_reports/f24gb/channelA/static/r9/evidence/R9-rerun-b/**`
- 分类总档：`.trae/specs/f24-golden-baseline/ledger/r9_classification.md`

**不宣称 A1 / GB1 / C-GB-1 闭合。**
