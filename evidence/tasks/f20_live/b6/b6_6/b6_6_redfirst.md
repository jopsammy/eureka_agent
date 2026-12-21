# F20 B6-6（F1 治理停重试 + F5 cause/计数落盘）—— 红先证两跑制 + 回归证据

> **变更档**：`.trae/documents/20261008_模块0_F20B6治理停重试与cause落盘.md`（issue_id `模块0-20261008-01`）
> **权威依据**：`test_reports/f20_live/b6/b6_3c_defect_and_latency_analysis.md`（R2 缺陷根因 §A.1/§A.4 + 验证设计 §四-2）
> **纪律**：本批零进程操作（未启动/杀/重启任何进程；未碰探针与桥）；写面 = `EurekaAgentService.ts` + 新测试文件 + 本目录证据；未碰渲染层、`public/`、`opencode/`、`modules/`、`.trae/specs/`；不 commit。
> **证据时间**：2026-10-08 01:04~01:10（本机）；**复算命令**见文末。

---

## 一、两跑制总表（RED = 新判据对**未改代码**先跑〔期望 AssertionError〕/ GREEN = 实施后正向）

**复算命令**（经 python subprocess → pnpm.cmd；主进程测试一律 `pnpm.cmd exec vitest run <files>`，禁止 bare node vitest.mjs——vi.mock 失效=器械假绿，B6-2d 已登记）：

```powershell
cd D:\eureka_agent
# RED（先红：新测试对未改代码；本目录 red_pre.log）
python -X utf8 test_reports/f20_live/b6/b6_6/run_vitest.py red_pre --project main src/main/services/agents/services/__tests__/EurekaAgentService.b6_6StopRetry.test.ts
# GREEN（实施后：新测试；green_new.log）
python -X utf8 test_reports/f20_live/b6/b6_6/run_vitest.py green_new --project main src/main/services/agents/services/__tests__/EurekaAgentService.b6_6StopRetry.test.ts
# 受面套件（green_affected.log）/ 目录全量（green_regression.log）/ tsgo / oxlint
python -X utf8 test_reports/f20_live/b6/b6_6/run_tsgo.py
python -X utf8 test_reports/f20_live/b6/b6_6/run_oxlint.py src/main/services/agents/services/__tests__/EurekaAgentService.b6_6StopRetry.test.ts
```

| 案 | 判据（断言） | RED 跑（改前，`red_pre.log`） | GREEN 跑（改后，`green_new.log`） |
|---|---|---|---|
| **B6-6-1** 首停重试救回 | 治理中断恰 2 发 ∧ 终态 failed/human_aborted ∧ 回退零发 ∧ status 轮询 ≥1 ∧ 退避 120ms 实等 ≤240ms | **FAIL**（`expected 1 to be 2`——改前无重试，恰 1 发） | **PASS**（elapsed=139ms ⇒ 退避确实发生） |
| **B6-6-2** 双败有界 + 无风暴 | 首停恰 2 ∧ 回退恰 2 ∧ 终态 unknown ∧ 静置 150ms 后仍各 2 | **FAIL**（`expected 1 to be 2`——改前恰 1 发） | **PASS** |
| **B6-6-3** 回退重试救回 | 终态 failed/human_aborted ∧ 首停 2 ∧ 回退 2 ∧ busy 轮询 ≥1 | **FAIL**（`expected { childSessionId: 'ses_b66_gov', …(2) } to match object { state: 'failed', …(1) }`——改前 unknown） | **PASS** |
| **B6-6-4a** HTTP 5xx 不重试 | 首停恰 1 ∧ 回退恰 1 ∧ unknown | PASS（护栏红绿同态） | **PASS** |
| **B6-6-4b** 本地超时不重试 | 首停恰 1 ∧ 回退恰 1 ∧ unknown | PASS（护栏红绿同态） | **PASS** |
| **B6-6-5a** 首停 F5 观测 | warn `cause` 含 ECONNREFUSED ∧ transportFailure ∧ retryScheduled ∧ 计数 ≥1 ∧ 救回 info | **FAIL**（`expected 'undefined' to contain 'ECONNREFUSED'`——改前无 cause 字段） | **PASS** |
| **B6-6-5b** 回退 F5 观测 | warn `cause` 含 ECONNRESET ∧ 计数 ≥2 ∧ 会话流救回 info | **FAIL**（终态未知红锚先触发，同 B6-6-3 形态） | **PASS** |
| **B6-6-6** 首停成功不回退 | 终态 failed ∧ 首停恰 1 ∧ 回退零发 | PASS（护栏红绿同态） | **PASS** |

**两跑结果**：RED = **5 failed / 3 passed**（8 案）→ GREEN = **8/8 全绿**。5 条判别性判据全部经「能红」证明（AssertionError 原文如上）；3 条护栏（4a/4b/6）红绿同态 = 证明「非传输级不重试 / 成功不回退 / 失败关闭口径」未被新路径污染。

## 二、器械自检（观测动作发生性，§4.13）

- **路由器计数**：B6-6-1 断言 `governanceStatusFetches ≥ 1`（确认轮询确实发生）；B6-6-3 断言 `busyFetches ≥ 1`（回退救回后的核 busy 确认确实发生）——判据非「未观测即判定」。
- **退避实等**：B6-6-1 计时窗口 [100, 240)ms（env 120ms）——若退避未发生（0ms）或未走 env（250ms 默认）均越界；实测 139ms。
- **未匹配 URL 抛错**（路由器兜底 `unexpected fetch in test`）——防静默假绿；RED 跑证明该兜底未误伤（8 案均执行到判据面）。
- **cause 内容断言**：注入形态与生产实测同款（`TypeError: fetch failed` + cause `ECONNREFUSED/ECONNRESET`），断言 cause 链字符串包含连接级码。

## 三、受面套件 + 目录全量回归（改后）

| 套件 | 结果 | 日志 |
|---|---|---|
| b6_6（新文件，8 案） | **8/8** | `green_new.log` |
| 受面 7 文件（c13 13 + timing 32 + e1e2 8 + actorGate 16 + f19e2 9 + getHistoryEnvelope 11 + b6_6 8） | **97/97 全绿** | `green_affected.log` |
| 目录全量（services/__tests__/，32 文件） | **288 通过 + 1 既有基线红**（`SessionMessageService.e1e2abort.test.ts`「cancelled 事件路径」`expected undefined to be truthy`）；**零新增红** | `green_regression.log` |

**基线红归因（沿用既有四档登记，不越界修）**：R8 / F19R2 §5.4 / F19R4 / C1-3 系列同款登记；该案 `vi.mock('../EurekaAgentService')` 整体替身 ⇒ 本批代码不加载、因果不可能；本批目录全量计数对照见下。

**计数对照（防假闭合）**：本批前（`c1_3_d_regression.log`，2026-10-07 16:23）= 31 文件 / 278 用例（277+1 红）→ 本批后 = 32 文件 / 289 用例（288+1 红）。增量 = 本批新文件 +8 案 **+** `AgentService.test.ts` 3→6（+3，**外部在飞批改动**，非本批写面，全绿）。**本批净增 = 1 文件 / 8 案，零新增红。**

## 四、tsgo / oxlint

- **tsgo node**：**EXIT 0**（`tsgo_node.txt`；`pnpm exec tsgo --noEmit -p tsconfig.node.json --composite false`）。
- **oxlint（附报，非本批验收项）**：新测试文件 = 0 warnings / 1 error（`consistent-type-imports`：`type Mod = typeof import('../EurekaAgentService')`——与既有 c13/timing 测试文件同款规则命中，repo 基线非 lint-clean）；`EurekaAgentService.ts` 既有 8 条 finding（行 845/846/1095/1983/2418/4649/4735/4773）**均在本批修改区之外**（本批修改区 = 3190-3319 / 3432-3494 / 3706-3707，oxlint 对修改区零命中）。

## 五、产物指纹（2026-10-08 01:10 本机）

| 文件 | 行数（前→后） | SHA256（前 32） |
|---|---|---|
| `EurekaAgentService.ts` | 4743 → 4881（净 +138） | 前：`17D2928E770903B44E63F9F203E21718…`（= B6-3d 收口值）→ 后：`0F80C4E1957B6B0A2B5BE6DAF7F861AF…` |
| `__tests__/EurekaAgentService.b6_6StopRetry.test.ts`（新） | 370 | `903ADA983874A0A34A6CCBEE7EE83184…` |

## 六、通道 B 衔接（不在本批范围，交主线程）

- b63c 复跑条件机判（B6-3c §四-2）：若出现 `session-stream interrupt failed` ⇒ 同一 sid 桥日志须出现 ≥2 条 interrupt 入站（重试证据）或最终 lifecycle ∈ {failed, succeeded}；全败 ⇒ warn 须含 `attempt:2` + `interrupt_send_fail_n` 计数（本批已落盘）。
- 新增 info 锚（机判可用）：`F20 B6-6 governance child interrupt retry recovered` / `F20 B6-6 session-stream interrupt retry recovered`。
- 根因面（桥 accept 饱和硬化，F2/C3）= 独立批；本批只补「一次兜底」。
