# F20 B6-2d · C1 批终验（通道 A 全量独立验收）证据摘要

> 任务：B6-2b（C1 渲染：半终止态 + 确证级收口）+ B6-2c（C1-3 停链压缩）落地后的**通道 A 全量独立验收**。
> 执行时点：2026-10-07 03:21 ~ 03:38（本机；python subprocess → pnpm.cmd 包装；renderer 只走 `renderer-browser` project，§4.8）。
> 执行边界：**只读 + 跑测试；零代码修改；零 dev 进程操作；不 commit；不改 `.trae/`**。
> 执行者：B6-2d 验收 subagent（独立于 B6-2b/c 实现线程）。

---

## 一、数字链汇总（分跑）

| # | 套件 | 工件 | 文件 | 用例 | 通过 | 失败 | skip |
|---|---|---|---|---|---|---|---|
| 1 | **renderer-browser 全量** | `renderer_browser_full.log` | **46**（42 passed / 4 failed） | **314** | **309** | **5** | 0 |
| 2 | **main 全量** | `main_full.log` | **151**（148 passed / 3 failed） | **1687** | **1676** | **3** | 8 |
| 3 | F18 受面/域（8 文件，见 §三） | `f18_surface.log` | 8（7 passed / 1 failed） | 63 | 60 | 3 | 0 |
| 4 | tsgo web | `tsgo_web.txt` | — | — | **EXIT 0** | — | — |
| 5 | tsgo node | `tsgo_node.txt` | — | — | **EXIT 0**（终态复跑；瞬态见 §四） | — | — |

**合并（#1+#2）**：文件 **197**（190 passed / 7 failed）；用例 **2001**（1985 passed / 8 failed / 8 skipped）。
（#3 为 F18 子集重跑，不计入合计、不与全量重复计数。）

---

## 二、失败归属判定（逐条；"本批" = B6-2b/c）

### 2.1 renderer-browser（4 失败文件 / 5 失败用例）

| # | 失败 | 数量 | 归属判定 | 依据 |
|---|---|---|---|---|
| 1 | `AgentChat.test.tsx` | collect（TDZ） | **既有登记**（任务预期清单内） | F19 E4 / F17R4 登记；同签名 |
| 2 | `IdePanel.test.tsx`（`ide-panel-diff-empty` 缺席） | 1 | **既有登记**（任务预期清单内） | R8 档基线红 |
| 3 | `IdePanelBatch3.test.tsx` E6 terminal 回显 | 1 | **既有登记**（任务预期清单内） | R8 档"新增 1 红"（非本批因果，导入图不相交） |
| 4 | **`DelegationGroup.f18a5.test.tsx` G1/G2/G4** | **3** | **非 C1 因果（既有基线红，R8 已登记；B 批报告"绿"= 器械假绿）** | 见下 |

**#4 归因三件套**：

- **① 先于 C1 的同签名证据**：`test_reports/f19_live/e3_e1_verify_reg_renderer_full.log`（**10-05 16:23**，F19 E3 jsdom 全量）即已出现完全同签名失败
  `expected [ 'A5-0', 'A5-0', 'A5-1', …(13) ] to have a length of 8 but got 16`——**先于 C1 落码（10-07 02:0x）约 34 小时**；closeout_prep（10-06 18:5x）与 R8 两轮（`f21/r8/impl/regression_browser_full.txt`、`f21/r8/impl/badge/regression_browser_full.txt`）均沿袭同红；R8 档明列"基线 5 项（AgentChat collect / IdePanel / DelegationGroup G1/G2/G4）"+"基线既有（非本批因果）"。
- **② 机制与 C1 改面不相交**：该用例 `blockIds()` 以 `[data-block-id]` 计数（本文件 :62-63），而 `GroupItem` 包装层（`DelegationGroup.tsx:218`）与测试 mock 子件（本文件 :33）**各带一次** ⇒ 16。C1-1d 变更单（B 档 §5.1：计数派生 / `StoppingBadge` / 删旧口径）不含 `data-block-id` 引入，且同红早于 C1 落码（①）。
- **③ B 批"绿"为器械假绿（已复现对照）**：B 批全量命令为 **bare `node node_modules/vitest/vitest.mjs`**（B 档 §五明载），该跑法下 `vi.mock('../SubagentBlock')` 拦截失效 → 真组件渲染（无 mock 子件 `data-block-id`）→ 命中数恰 8 → **假通过**；标准 `pnpm exec` 跑法（R8-badge 02:41 与本终验 03:21）稳定 3 红。
  - 对照复跑：`dg_solo.log`（pnpm 包装：`1 failed | 3 failed / 4`）vs `dg_solo_barenode.txt`（bare node：`4 passed`）——同一文件同一树态，双跑法结果翻转（器械自检成立）。
  - **R8-badge 轮（02:41，本终验前）同一树态数字 = 46 文件 / 314 用例 / 4 失败文件 / 5 失败用例**，与本终验完全一致 ⇒ 本终验数字为该树态的稳定复现，非本次运行引入。

### 2.2 main（3 失败 / 3 文件）

| # | 失败 | 归属判定 | 依据 |
|---|---|---|---|
| 1 | `OpenCodeKernelManager.providersReadFailure.test.ts`（1） | **既有登记基线红** | R8 档："基线红，F20 别名钉因"（任务书预期清单仅列 e1e2abort，实际含此条——如实报） |
| 2 | `SessionMessageService.e1e2abort.test.ts`（1） | **既有登记基线红**（任务预期清单内） | R8 / F19R2 §5.4 / F19R4 三档登记 |
| 3 | `idePanelBridge.test.ts`「不同 path 互不合并」（1） | **已知基建时序 flake**（非 C1） | F7 OV-3「60ms 窗口负载下可抖，隔离复跑全绿」；f13 E6 Guardrail⑤（B.5/B.5c"复跑即过"）；F19 E2「全量负载时序伪红」。复测：`main_idepanelbridge_solo.log`（5/6，**另一案**红）+ `main_idepanelbridge_solo2.log`（**6/6 绿**）——双向抖动实录 |
| — | 1 unhandled error（ENOENT，`fileFingerprint` 热更 stat 临时文件） | **同 #3 文件/同域 flake 类** | 出自 `idePanelBridge.test.ts` 异步清理 race；R8 跑未见、本跑负载下浮现；非 C1（C1 零触碰 idepanel） |

**C1-3 自身与受面全绿**：`EurekaAgentService.c13ShortCircuit.test.ts` **8/8**；timing **32/32**、e1e2 **8/8**、actorGate **16/16**、f19e2 **9/9**（受面合计 **73/73**，复现 C 批 §七）。
**与 R8 基线差异**：150→151 文件、1679→1687 用例（**+8 = c13ShortCircuit 全绿**）；失败 2→3（+1 = 上表 #3 flake，复跑即过），**零 C1 因果新增红**。

---

## 三、F18 受面基线（口径检索 → 集合确定 → 数字）

**口径检索**：F19R4 档 §5.3 记「F18 受面 **39/39**（=37 原有 + 2 新增 R4b）」；协同 MD §6.1 记「跑 F18 受面基线（**39 项**，R4b 先例数字链）」——两处同指本集合。

**集合（8 文件 63 用例 = 39 项受面 + 3 个 F18 域文件）**：

| 文件 | 用例 | 结果 |
|---|---|---|
| `Sessions.test.tsx`（F18 A1/E2 + R4b） | 9 | ✅ |
| `Sessions.f18a2.test.tsx`（A2/E1） | 6 | ✅ |
| `Sessions.f18a3.test.tsx`（A3/E3） | 8 | ✅ |
| `Sessions.f18a5.test.tsx`（A5/E4） | 5 | ✅ |
| `useDelegatedSessions.test.tsx`（A3.2） | 11 | ✅ |
| **小计（F18 受面 39 项）** | **39** | **39/39 全绿** |
| `DelegationNxMAdversarial.test.tsx`（A2/E1 消息流侧） | 18 | ✅ |
| `AgentSidePanel.f18a7.test.tsx`（A7） | 2 | ✅ |
| `DelegationGroup.f18a5.test.tsx`（A5/E4 消息流侧） | 4 | ✗ 1/4（3 红，§二-2.1#4） |

**判定**：**39/39 全绿、无回退**（37→39 为 R4b 用例回填，与 F19R4 数字链一致）；扩展域仅 `DelegationGroup.f18a5` 红，先于 C1、R8 已登记（见 §二）。

---

## 四、tsgo 双侧说明（含瞬态记录）

- **web**：`tsgo_web.txt` **EXIT 0**（零输出）。
- **node**：`tsgo_node.txt` **终态复跑 EXIT 0**。
  - **瞬态登记（观测记录，供审计）**：首次复跑（03:36:19 完成）曾捕获 **EXIT 2**，4 条错误全部位于 `src/main/services/idepanel/__tests__/hostLifecycle.test.ts`（`'projectRoot' does not exist in type 'EntryPathInput'`，:115/:126/:153/:163）。
  - **归属 = F21 R8-6 在飞批红先证窗口**：该批档 `.trae/documents/20261007_模块0_R8offset实例watcher路径漂移修复.md`（status 修复中，红先证：测试 03:33:49 写入含 `projectRoot` 期望 → 类型 03:36:45 `hostLifecycle.ts` 落位）——**非 C1**（C1 零触碰该域；C 批 03:06 node 侧 EXIT 0 在案）。
  - R8-6 类型落位（03:36:45）后复跑 **EXIT 0** ⇒ C1 双 0 判据达成。

---

## 五、C1 批受面确认（全绿）

| 面 | 套件 | 数字 |
|---|---|---|
| renderer | `F20B6C1StopIntent` + `DelegationAbortBadge`（B 批 24/24） | **9/9 + 15/15 = 24/24** ✅ |
| renderer | `SubagentBlock` 11/11 · `ExecutionGroupSubagentVisibility` 29/29（B 批受面） | ✅ |
| main | `c13ShortCircuit`（C1-3 新套件） | **8/8** ✅ |
| main | timing 32 · e1e2 8 · actorGate 16 · f19e2 9 | **73/73** ✅ |

**结论：C1（B6-2b/c）全部落点及其受面套件零红。**

---

## 六、与 B 批数字链的差异说明（供主线程校正登记）

| 差异 | 说明 |
|---|---|
| renderer 45→46 文件、306→314 用例 | **+InstanceBadge.f21r8（8 用例，全绿）**——F21-R8-3 批 02:36-38 落位（vitest.config include 02:36:19），**非 C1** |
| `DelegationGroup.f18a5`：B 档记"绿" → 实为红 | §二-2.1#4：**B 批跑法（bare node）器械假绿**；B 档 §5.2 该文件"全部绿"表述应更正 |
| main 150→151 文件、+8 用例 | c13ShortCircuit（C1-3，全绿） |
| main 失败 2→3 | +1 = idePanelBridge flake（复跑即过） |

---

## 七、证据清单与复算命令

| 工件 | 路径（`test_reports/f20_live/b6/c1_final_acceptance/`） | SHA256(前16) |
|---|---|---|
| 本摘要 | `SUMMARY.md` | — |
| renderer-browser 全量 | `renderer_browser_full.log` | `C1E2FC368F7B1CAC` |
| main 全量 | `main_full.log` | `FFED00AA06E107BF` |
| F18 受面/域 | `f18_surface.log` | `99A07C83A1B7FE05` |
| tsgo web / node | `tsgo_web.txt` / `tsgo_node.txt` | `A80A4CA364D2E324` / `08EF403F65D9AB7A` |
| DelegationGroup 对照（pnpm / bare-node） | `dg_solo.log` / `dg_solo_barenode.txt` | `645C5C04400AFE1D` / `9E2279C928049ACE` |
| idePanelBridge 复测 ×2 | `main_idepanelbridge_solo.log` / `main_idepanelbridge_solo2.log` | `D29EC55B1258D56F` / `9E0E389AF3D750A6` |
| 拉起器（复算工具） | `run_vitest.py` / `run_tsgo.py` | — |

复算命令（cwd = `d:\eureka_agent`；均经 Python subprocess → pnpm.cmd）：

```powershell
python test_reports/f20_live/b6/c1_final_acceptance/run_vitest.py renderer_browser_full --project renderer-browser
python test_reports/f20_live/b6/c1_final_acceptance/run_vitest.py main_full --project main
python test_reports/f20_live/b6/c1_final_acceptance/run_vitest.py f18_surface --project renderer-browser <8 文件路径，见 f18_surface.log 头>
python test_reports/f20_live/b6/c1_final_acceptance/run_tsgo.py web
python test_reports/f20_live/b6/c1_final_acceptance/run_tsgo.py node
# 对照复跑（DelegationGroup 器械假绿判定）：
#   pnpm 包装 → run_vitest.py dg_solo --project renderer-browser <f18a5 文件>（红）
#   bare node  → python -c "import subprocess,sys; r=subprocess.run(['node','node_modules/vitest/vitest.mjs','run','--project','renderer-browser','src/renderer/src/pages/home/Messages/Blocks/__tests__/DelegationGroup.f18a5.test.tsx'], cwd=r'd:\eureka_agent\cherry-studio-v1.9'); sys.exit(r.returncode)"（绿=假绿实证）
```

---

## 八、异常项 / 显式登记

1. **`DelegationGroup.f18a5` 红 = 既有基线（R8 登记）+ B 批假绿 artifact**（§二-2.1#4）。本终验零修改纪律未动修复；修复方向（去 GroupItem `data-block-id` 或测试选择器收窄为 mock 专用锚）须走批流程，**建议主线程裁定归属并统一处置**；同时**更正 B 档 §5.2 相关表述**。
2. **tsgo node 瞬态 EXIT 2 已随 R8-6 落位解除**（§四；时序 = 测试 03:33:49 / 类型 03:36:45 / 复跑 03:37:59）。
3. **并行批活跃性**：F21-R8-3（02:36-38）、F17-R6（03:22-03:32，messageThunk/burstRevealScheduler/featureFlags）、F21 R8-6（03:33-03:37，hostLifecycle*）均在验收窗口内写入——本数字链对应 **03:21–03:37 树态**；上述并行批后续改动不在本验收范围（其自身红绿由其批次负责）。
4. **unhandled ENOENT（1 error）** 同 §二-2.2（idePanelBridge flake 域）。
5. **数字链口径提醒**：B 批 c1t 数字（45 文件/306 用例）与 R8-badge/本终验（46/314）差异全部由 +InstanceBadge 与跑法差异解释，见 §六——后续合流对账请以本目录数字为 C1 终验基准。
