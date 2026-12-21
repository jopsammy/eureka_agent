# F21 R17 批收口 lane V3：全量回归终验（4 红修复 + wave A/B 全部合流后的干净全量对照）报告

> 执行 = 2026-10-12 01:27~01:32 · lane = V3（收口终验，**不修代码，只跑与定性**）· 对照基线 = `test_reports/f21/r15/r/REPORT.md`（R15R，7 红点）。
> 任务 = 复用 `test_reports/f21/r15/r/run_r15r.py`（node 经 Python subprocess；无窗 `creationflags=0x08000000`；单跑 deadline ≤290s，§4.16）跑 a~e 全量 + 与 R15R 7 红点逐一核对 + 新增红定性 + R17 五路新测试在册核对。
> 纪律：**未启动 / 未重启 dev、核、桥**（基线 5173/9333/4096/8770 本窗口由外部维持，本 lane 零触碰；测试独立不占端口）；实测单跑最长 31.4s ≪ 290s / 5min；收尾零自起残留（vitest 全数正常退出，进程表无本 lane 窗口新起 node）。
> 证据根 = 本目录（各套件原始输出原文 + 摘要）；**本 lane 未改任何代码、未改任何测试**。

## 一、全量对照表（合流终态，每套一次干净全量跑）

| # | 套件（命令） | 文件 | 测试 | 绿 | 红 | 备注（时长） |
|---|---|---|---|---|---|---|
| a | cherry `main`（filter `services/agents`）`main_agents_full.txt` | 65 | 619 | 63 文件 / 617 例 | **2 文件 / 2 例** | 2 红 = e1e2 / terminalFrame（§三；15.35s） |
| b | cherry `renderer-browser` **全量**（无 filter）`browser_full.txt` | 65 | 455 | **65 文件 / 455 例** | **0（0 unhandled）** | R15R 3 红档 + 2 unhandled errors → **全清**（31.08s） |
| c1 | jsdom 批①（`messageThunk`+`AgentMessageDataSource`+`turnCoalesce`+`services/subagent`）`jsdom_batch1.txt` | 18 | 173 | 18 文件 / 171 例 + 2 skip | 0 | 与 R15R 逐字同计数（31.40s） |
| c2 | jsdom 批②（`messageStreaming` 全目录）`jsdom_msgstreaming.txt` | 29 | 211 | 29 文件 / 197 例 + 14 skip | 0 | R14A 环境红漂移观察项保持全绿（25.73s） |
| d | module8 全量 `m8_full.txt` | 50 | 339 | 50 / 339 | 0 | 与 339 基线一致（30.21s） |
| e | typecheck ×3 `typecheck_web.txt`/`typecheck_node.txt`/`typecheck_m8.txt` | — | — | **rc=0 ×3** | 0 | cherry web/node（tsgo）+ m8（tsc）全零输出（2.7s/1.8s/4.7s） |
| f | 【补充】`sessionBaseline` 族 `main_sessionBaseline_family.txt` | 4 | 32 | **32/32**（含 S 新档 6 例） | 0 | filter 外新测试面（8.80s） |
| g | 【补充】`idePanelIpc` 族 `main_idePanelIpc.txt` | 2 | 32 | **32/32**（含 r11gc2 5/5） | 0 | S 连带更新面批跑复现全绿（1.41s） |
| h | 【补充】`routes/agents/__tests__/sessions.test` `main_sessions_route.txt` | 1 | 4 | **4/4** | 0 | D5 新测试面（0.82s） |

> 说明：f/g/h 为任务清单 a~e 之外、覆盖 R17 新测试与连带更新面但不在 `services/agents` filter 内的**补充定向跑**（否则「新测试在册核对」存在盲区）；browser 全量已天然覆盖 3 档新 browser 测试。

## 二、R15R 7 红点逐条转绿核对（4 案件 / 7 例）

| # | R15R 红点（签名） | 修复 lane | V3 终验 | 证据 |
|---|---|---|---|---|
| 1 | `SessionMessageService.e1e2abort.test.ts:185:26` ×1（main，`expected undefined to be truthy`） | R2a | **转绿（3/3）** | `main_agents_full.txt`：`✓ …SessionMessageService.e1e2abort.test.ts (3 tests) 48ms` |
| 2 | `DelegationDrilldownE2E.test.tsx` ×2 + unhandled `Maximum update depth exceeded` | R1 | **转绿（2/2，0 unhandled）** | `browser_full.txt`：`✓ …DelegationDrilldownE2E.test.tsx (2 tests) 401ms`；全文件 unhandled 计数 = 0 |
| 3 | `AgentSessionMessages.f19e5.test.tsx` R2C ×1（`…to include 'a-content'`） | R2b | **转绿（7/7）** | `browser_full.txt`：`✓ …AgentSessionMessages.f19e5.test.tsx (7 tests) 392ms` |
| 4 | `DelegationGroup.f18a5.test.tsx` G1/G2/G4 ×3（`…length of 8 but got 16`） | R2b | **转绿（4/4）** | `browser_full.txt`：`✓ …DelegationGroup.f18a5.test.tsx (4 tests) 168ms` |

**核对结论：7/7 例全部转绿；R15R 的 2 条 unhandled errors 归零；browser 面 3 个红档 → 全绿。** 无残留。

## 三、新增红逐条定性（2 条，均不在 R15R 7 红清单内）

| # | 红点（终态签名） | 定性 | 归因证据链 |
|---|---|---|---|
| 1 | `EurekaAgentService.e1e2.test.ts:302:36` ×1 · 用例「kernel 腿：核 parentID 树外子会话（未登记 cherry）纳入级联面直停（FI-5 宿主补偿）」· `expected [] to deeply equal ['ses_ext_child','ses_ext_grandson']` | **本批引入（R17-K lane 变更引发既有测试夹具未同步）**——性质 = 测试替身-代码面耦合缺口，**非产品行为回归证据** | ① R15R（10-11 18:35）该档 **绿**（`f21/r15/r/main_agents_full.txt`：`✓ …EurekaAgentService.e1e2.test.ts (8 tests)`）；② 该档 mtime = 10-06（R15R 前，无测试侧改动）；③ K 改造（10-11 23:2x）将 `listKernelSessionsFromKernel` 改为 **v2 主路** `${base}/api/session?limit=…`（`EurekaAgentService.ts:5723-5776`，:5751；fallback 亦带 `?limit`，:5696），而 K 前实现为 `${base}/session` 无 query（K pre-snapshot `snapshots_before/…:5299-5308`）；④ 本档 fetch 替身 `installFetchRouter`（`EurekaAgentService.e1e2.test.ts:97-119`）仅拦 `/api/session/:id/interrupt`、`/api/session/status`、`127.0.0.1:4096/session/?$`（旧形态）——v2 URL 不匹配 ⇒ 替身 throw ⇒ 模块不 catch → `kernelTreeDescendants` catch（`:4460-4466`）fail-closed 返回 [] ⇒ `report.children=[]` 断言红；⑤ R2a `agents_post.txt`、D5 `iso_mainsuspect_cur/pre.txt`、本 lane 三处确定性同签名复现（D5 已 A/B 自证零因果；K 的 A/B 未覆盖这两档 → 未拦截） |
| 2 | `EurekaAgentService.terminalFrame.test.ts:330:31` ×1 · 用例「KB-2b kernel-only 腿：独立确证点单发，回退级联发起者频道（cause=cascade-complete）」· `expected [] to deeply equal ['ses_ext_kb2b']` | 同上（同根因、同链路——该档 mtime = 10-08，R15R 前绿，同一 `kernelTreeDescendants→listKernelSessionsFromKernel` 路径） | ① R15R 绿（`✓ …terminalFrame.test.ts (11 tests)`）；② 失败点 = `report.children` 空集（kernel 腿 fail-closed），非帧断言；③ `installFetchRouter` 同款正则（terminalFrame 档 :97-119 同构）；④ 其余 10 例全绿（registry 腿不依赖该路由） |

> **修复归属建议（本 lane 不执行）**：两档测试的 fetch 路由替身补 v2 `/api/session` 分支（含 fallback `?limit=…` 形态），或由 K 面提供统一注入；建议随 R17 收口批或另立微批处理。
> **红先证不适用性说明**：两条红均为「既存测试对改造后代码」的确定性断言红（非新增判据），不涉新增判据红性证明义务。

## 四、R17 新测试在册盘点（全部在册且全绿）

| lane | 新测试文件 | project | 例数 | V3 结果 | 来源 |
|---|---|---|---|---|---|
| D5 | `useSessions.r17d5.test.tsx` | browser | 2 | **✓** | `browser_full.txt`（config L276 登记） |
| D5 | `AgentSessionMessages.r17d5.test.tsx` | browser | 3 | **✓** | `browser_full.txt`（config L274 登记） |
| D5 | `sessionStreamIpc.r17d5.test.ts` | main | 2 | **✓** | `main_agents_full.txt`（自动入册） |
| D5 | `sessions.test.ts` 追加 2 例（共 4） | main | +2 | **✓ 4/4** | 补充跑 `main_sessions_route.txt` |
| K | `EurekaAgentService.kernelMirrorR17.test.ts` | main | 15 | **✓** | `main_agents_full.txt` |
| S | `sessionBaseline.r17s.test.ts` | main | 6 | **✓** | 补充跑（族 32/32） |
| J1 | `AgentSessionInputbar.r17j1.test.tsx` | browser | 5 | **✓** | `browser_full.txt`（config L279 登记） |
| R1 | `DelegationDrilldownE2E.test.tsx`（修复） | browser | 2 | **✓** | `browser_full.txt` |
| R2a | `SessionMessageService.e1e2abort.test.ts`（修复） | main | 3 | **✓** | `main_agents_full.txt` |
| R2b | `AgentSessionMessages.f19e5.test.tsx` / `DelegationGroup.f18a5.test.tsx`（修复） | browser | 7 / 4 | **✓ / ✓** | `browser_full.txt` |

> 「在册」证据：browser 新档已在 `vitest.config.ts` L274-279 登记并被全量跑入；main/jsdom 新档按 glob 自动入册并实际跑入（计数与各 lane 报告逐位一致）。

## 五、未闭合项（如实登记）

1. **2 条新增红未修**（本 lane「只跑与定性」，遵守不修代码约束）：根因 = K 分页改造与两档 stop-cascade 测试替身的路由面缺口（§三）；建议 R17 收口批内小修（改测试替身，不动产品码）。当前不影响其余 65-2 档全绿结论。
2. **通道 B（MDLT live）不在本 lane 范围**：S/K/D5/K3 的 live 复验按各 lane 报告留 R17 收口批；本 lane 未跑 live、未启 dev/核/桥。
3. **无过滤 cherry main 全量（≈1890 例）不在本 lane 任务清单**（任务 a = filter `services/agents`）：D5 lane 已跑并完成 A/B（修后失败集 ⊆ 修前既有集，零新增）；本 lane 引用其结论，不改变其状态。
4. 承载：R2b 的「f18a5 包装层 `data-block-id` 引入方未留档」、R2a 的「5 处惰性 `vi.mock(真实 LoggerService 绝对路径)` 残留（无害）」按各自 REPORT 延续。
5. jsdom `messageStreaming` 全绿漂移（R14A 登记 15 档环境红 → R15R 起全绿）维持观察项（本 lane 29/29 再次全绿复现；未深挖原因，不宣称稳定）。

## 六、证据索引与复跑入口（本目录）

| 用途 | 文件 |
|---|---|
| main agents 面全量 / browser 全量 | `main_agents_full.txt` / `browser_full.txt` |
| jsdom 批①/批② | `jsdom_batch1.txt` / `jsdom_msgstreaming.txt` |
| module8 全量 / typecheck ×3 | `m8_full.txt` / `typecheck_web.txt` / `typecheck_node.txt` / `typecheck_m8.txt` |
| 补充定向（S/D5 面） | `main_sessionBaseline_family.txt` / `main_idePanelIpc.txt` / `main_sessions_route.txt` |

```powershell
# 复跑（跑批器 = 复用 R15R 版；out_file 传绝对路径即可落本目录）
python -X utf8 test_reports/f21/r15/r/run_r15r.py cherry main      test_reports/f21/r17/v3/main_agents_full.txt services/agents
python -X utf8 test_reports/f21/r15/r/run_r15r.py cherry renderer-browser test_reports/f21/r17/v3/browser_full.txt
python -X utf8 test_reports/f21/r15/r/run_r15r.py cherry renderer test_reports/f21/r17/v3/jsdom_batch1.txt messageThunk AgentMessageDataSource turnCoalesce services/subagent
python -X utf8 test_reports/f21/r15/r/run_r15r.py cherry renderer test_reports/f21/r17/v3/jsdom_msgstreaming.txt messageStreaming
python -X utf8 test_reports/f21/r15/r/run_r15r.py m8               test_reports/f21/r17/v3/m8_full.txt
python -X utf8 test_reports/f21/r15/r/run_r15r.py tc-web|tc-node|tc-m8 test_reports/f21/r17/v3/typecheck_*.txt
python -X utf8 test_reports/f21/r15/r/run_r15r.py cherry main      test_reports/f21/r17/v3/main_sessionBaseline_family.txt sessionBaseline
python -X utf8 test_reports/f21/r15/r/run_r15r.py cherry main      test_reports/f21/r17/v3/main_sessions_route.txt routes/agents/__tests__/sessions.test
```
