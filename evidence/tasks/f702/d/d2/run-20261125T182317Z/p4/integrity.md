# D2 P4 — 完整性 / 冻结区 / 写面 / 静态检查

## 1. EAS sha256
- PRE  = `97E902B5B057108D971140393C5B5962A8ABEF0E93998F4719A128C06FB1E9CE`（`p0/sha256_pre.txt`）
- POST = `C882ED87E23D757818C6F0CB9419BE53125F61B8FBC44DE77CEA1668761C5C37`（`p4/sha256_post.txt`）

## 2. R15 冻结区段逐字未变（行号 <6500，全部早于本叶首个编辑点 ~8625 ⇒ 行号与内容均未漂移）
`p4/frozen_verify.txt` / `p0/frozen_regions.json`：

| 区段 | 行范围 | PRE sha256 | POST | 结论 |
|---|---|---|---|---|
| busy mirror 主体 | 4243-4540 | `E733A0B0…56B6` | 同 | UNCHANGED |
| stop-fresh | 4573-4765 | `9D3F4C70…E199` | 同 | UNCHANGED |
| 120ms TTL 旁路 | 4942-4946 | `38736B68…9BAC` | 同 | UNCHANGED |
| stopGovernance 区 | 6500-6700 | `BEAB2911…4135` | 同 | UNCHANGED |

`FROZEN_ALL_UNCHANGED=True`。

## 3. D1 不回退
- 5 消费点同源：`requireKernelMirrorBaseUrl()` 于 8194 / 9918 / 9954 / 10019 / 10035（GET 消费）、定义 9760、测试钩子 9799；**全部同一 fail-closed 解析器**（未改）。
- 计数器 `kernelMirrorBaseUrlResolve{Rejected,Succeeded}Count` 仍在（8 处引用）。
- 无新增 `4096` 暗路（`4096` 出现 9 次，与 D1 前一致：注释/常量/fail-closed 错误串，`LIVE_DARKPATH_COUNT=0` 不变）。
- `d1KernelBaseUrl` 7/7 + `r17Fix` 11/11 PASS（`p3/regression_d1_r17_vitest.txt`）。

## 4. 写面（仅下列文件被 write/edit 工具触及）
- 产品：`cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts`
- 测试（既有，改热扫三用例为事件驱动）：`__tests__/EurekaAgentService.f19r4.test.ts`、`f20b4m.test.ts`、`kernelMirrorR17.test.ts`
- 测试（新增）：`__tests__/EurekaAgentService.d2HotWatchIncremental.test.ts`
- 证据：`test_reports/f702/d/d2/run-20261125T182317Z/**`

**未写** `modules/**`、`public/**`、R15 冻结区、D1 解析器/计数器、`fetchKernelSessionFromKernel` fail-closed 语义。`git status` 显示仓内皆 untracked（无提交基线），故以「工具写面清单 + sha256 前后 + 冻结区哈希」为证。

## 5. 静态检查（oxlint）
- `p4/oxlint_raw.txt`：EAS 报错行 172/1202/1203/2518/3005/3018/3026/4682/6202/7370/8201/10115/10153——**全部为改前既有**（D1 基线同类：unnecessary-type-assertion / no-unused-vars / fallback-in-spread），**无一处落在本叶新增代码区（8623-8625 / 9530-9624 / 9862-9866 / 9914-9924 / 10018-10030）**。
- 新增测试文件仅 1 条 `consistent-type-imports`（`typeof import(...)`）——与既有兄弟测试 f19r4:59 / f20b4m:67 / kernelMirrorR17:36 **同款既有惯例**（非本叶引入的新类别）。
- 未跑全量 `tsgo typecheck:node`（重载；D1 先例仅 oxlint）；模块经 vitest oxc transform 编译通过且 202 测全绿。

## 6. adapter 正式入口（诚实登记）
- `p2/adapter_green2/summary.json`：`BLOCKED(resource_rss_high)`，`child_rss_mb_max=1200.164 > rss_limit_mb=1024`。
- 口径 = `UNDECIDABLE(entry_not_applicable: rss_gate_1gb < vitest_main_boot_1200mb)`；不写 adapter PASS。
