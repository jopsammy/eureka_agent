# F21 R14 Lane D 证据包 —— diff 按轮快照（B2）· 案1

> 变更档：`.trae/documents/20261011_模块8_R14D_diff按轮快照.md`（模块8-20261011-03）
> 人类裁决：**按轮（B2）方案 + 授权 s0601 MINOR（如需）**；本批判定 = **零契约达成，未发起 s0601**（见变更档 §5.2）。
> 纪律：popper-sword-coding（红先证两跑）/ §4.16（无窗 / ≤5min / 有界）/ node 经 Python subprocess（creationflags=0x08000000）。

## 1. 改动清单（三处源码 + 三处测试）

| 文件 | SHA256 | 说明 |
|---|---|---|
| `cherry-studio-v1.9/src/main/services/idepanel/sessionBaseline.ts` | `1A959086730EC40F51800B81BDED4AF6417A58A21A41A22D16CF4AC6722CEEDB` | +`roundSnapshotRoot` +`captureRoundSnapshot`（每轮脏集镜像当前内容→`<sid>.round.snap`，rotate 单轮保留；预算 256KB/32MB/非二进制）；wiring 追加（先基线后轮快照） |
| `cherry-studio-v1.9/src/main/services/idepanel/__tests__/sessionBaseline.r14d.test.ts` | `7000D469143E894CE760D36221F653EF89250F4485CC6A8452DE708ADD4624FA` | 新增 6 用例 |
| `modules/模块8_IDE协同面/src/IdePanel.tsx` | `1596026B8599EFAEED6CCDC86D56EF8F67F51E9AF4DE302C5ABF431588053F72` | `roundSnapshotEntryPath`（baselineId 后缀替换推导轮根——零契约）+ `openDiffEntry` 三级源选择 + `pickAutoOpenEntry` 自动打开 + 提示文案 |
| `modules/模块8_IDE协同面/src/__tests__/r14dRoundSnapshotDiff.test.tsx` | `0290B9628BC3B83D7D5F07472FB6CC390B105695142B8842D84A6BF9B53ADA3B` | 新增 7 用例 |
| `modules/模块8_IDE协同面/src/__tests__/w4SessionDiffPreview.test.tsx` | `3412A6041C4530D81197145E476E3231DCDE046B2F534C37157B7CF504EC8DE4` | 连带更新（added 语义反转，Guardrail ⑥ 论证见变更档 §5.3） |
| `modules/模块8_IDE协同面/src/__tests__/m4sDiffableList.test.tsx` | `CD512AFF1D503B80B2757CCFF70E5664A9531940C9512368C4BA09A9720CCF5F` | 连带更新（自动打开判据升级 2 用例） |

**未触碰**：`public/`（零写）、`idePanelStore.ts`/`IdeEditorPane.tsx`/`IdeFileTree.tsx`（Lane B）、messageStreaming（Lane A）；未重启 dev、未重建 dist。

## 2. 红先证（先红后绿两跑；RED = 对「改前实现」实跑，非纸面）

| 阶段 | 文件 | 结果 |
|---|---|---|
| RED 主进程新测试 | `red_r14d_main_newtests.txt` | **6 failed / 6**（改前无 `captureRoundSnapshot`/`roundSnapshotRoot`——typeof 断言红 + 行为红） |
| RED 渲染层新测试 | `red_r14d_m8_newtests.txt` | **5 failed / 2 passed**（2 个通过者 = 有意保留的无回归判据：轮缺→基线回退、存量基线不走轮读） |
| RED 连带更新用例 | `red_r14d_m8_updated_existing.txt` | **2 failed / 10 passed**（added 全绿自动开 ↘ 不自动开；added 轮 diff baseline 空串 ↘ 轮内容） |
| GREEN 主进程新测试 | `green_r14d_main_newtests.txt` | **6/6 passed** |
| GREEN 渲染层新测试 | `green_r14d_m8_newtests.txt` | **7/7 passed** |
| GREEN 连带更新用例 | `green_r14d_m8_updated.txt` | **12/12 passed** |

RED 程序：post-fix 源文件备份（`postfix_backup/`，恢复后 SHA256 逐位核对）→ 对源文件应用逆向编辑回到改前 → 实跑如上 → 从备份还原。

## 3. 回归与静态检查（改后最终态）

| 套件 | 文件 | 结果 |
|---|---|---|
| cherry main `src/main/services/idepanel` 全量 | `regression_r14d_main_idepanel.txt` | 331 tests：**328 passed，3 failed = 全部为 Lane B 在飞 RED `r14bFsChurn.test.ts`**（traceAggregator 面，本批未触碰；非本批归因） |
| module8 全量 | `regression_r14d_m8_full.txt` | 339 tests：**337 passed，2 failed = 全部为 Lane B 在飞 RED `r14bStoreSelector` / `r14bEditorPaneSubscription`**（store/EditorPane 面，本批未触碰） |
| typecheck cherry main（tsgo） | `typecheck_r14d_cherry-main.txt` | rc 0 |
| typecheck module8（tsc） | `typecheck_r14d_module8.txt` | rc 0 |

## 4. 成本实测（每轮开销可行性）

`measure_summary.txt` / `measure_probe.txt`（scratch 探针，跑毕已删）：真实根 `D:/eureka_agent`（2000 文件窗口）——
首次基线捕获 3191ms（一次性）；`sessionDiff` stat-first 走查 109/97ms（≈ 轮快照每轮扫描的量级）。
⇒ 逐轮全量「walk+stat（脏集）」成本 ≈ 0.1–0.3s，无需依赖 watcher 帧增量集。

## 5. 收口验证（待收口批执行——本批不重启 dev）

`r14d_closeout_verify.py`：
- `rounds` 模式（有界 deadline，无窗）：向已打开会话注入两轮提示（创建三章文件 → 只改第三章），等文件稳定窗；
- `verify` 模式（无等待机判）：经 CDP 调 `window.api.idePanel.sessionDiff/readFile` 取轮快照 vs 当前 → difflib 复算差异块恰 1 处且落在第三章 + UI 冒烟（点条目 → Monaco diff 出现）→ B2-PASS/FAIL。

## 6. 轮边界触发复核（主进程调用链）

`EurekaAgentService.invoke()` → `runInvocation()` → **每次 invoke** 在 `sendKernelPrompt`（:989）前
`await runBeforeFirstPrompt`（:986）⇒ 每轮触发（非仅会话首轮）——无需在 invoke 路径补每轮触发。
`captureBaseline` 幂等语义未变（会话首轮落基线）；轮快照同 handler 内依序后置。
