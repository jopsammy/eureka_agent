# F21 R15 修复批收口 lane R15R：全量回归对照（通道 A）报告

> 执行 = 2026-10-11 18:16~18:35 · lane = R15R（收口对照）· 人类指令 = 五路修复（R15BC/F/A/E + B1 仅文档）合流后做一次干净全量对照并逐一定性红点。
> 纪律：node 经 Python subprocess（`run_r15r.py`，无窗 `creationflags=0x08000000`）；单跑 deadline ≤290s（实测最长 27s，均未触限）；未重启 dev、未杀核/桥（5173/9333/4096/8770 复核仍在）；收尾零自起残留进程（本机 chrome 进程 = 人类个人浏览器 Profile 2，非本 lane）。
> 证据根 = 本目录（原始输出摘要）；**不修任何代码**。

## 一、全量对照表（合流终态，每套一次干净全量跑）

| # | 套件（命令） | 文件 | 测试 | 绿 | 红 | 备注 |
|---|---|---|---|---|---|---|
| a | cherry `main`（filter `services/agents`，覆盖 R15BC 面）`main_agents_full.txt` | 63 | 602 | 62 文件 / 601 例 | **1 文件 / 1 例** | 唯一红 = `SessionMessageService.e1e2abort`（§二-1） |
| b | cherry `renderer-browser` **全量**（无 filter）`browser_full.txt` | 62 | 445 | 59 文件 / 439 例 | **3 文件 / 6 例 + 2 unhandled errors** | 红 = E2E×2 + f19e5 R2C×1 + DelegationGroup.f18a5×3（§二 2/3/4） |
| b' | jsdom 批①（`messageThunk` + `AgentMessageDataSource` + `turnCoalesce` + `services/subagent`）`jsdom_batch1.txt` | 18 | 173 | 18 文件 / 171 例 + 2 skip | 0 | 本批触碰面（F 案纯函数层）全绿 |
| b'' | jsdom 批②（`messageStreaming` 全目录）`jsdom_msgstreaming.txt` | 29 | 211 | 29 文件 / 197 例 + 14 skip | 0 | 对照 R14A 登记的 15 个环境态红文件 → **现已全绿**（登记为观察项，§四-3） |
| c | module8 全量 `m8_full.txt` | 50 | 339 | 50 / 339 | 0 | 与 339 基线一致 |
| d | typecheck `typecheck_web.txt` / `typecheck_node.txt` / `typecheck_m8.txt` | — | — | rc=0 ×3 | 0 | cherry web（tsgo）/ cherry node（tsgo）/ module8（tsc）全 0 输出 |

**结论：0 条本批引入红**；全部 7 条红点均为既有（详见 §二，逐条含改前/更早基线证据）。

## 二、红点逐一定性（每条：复跑稳定 ✓ → 归因证据 → 结论）

**复跑稳定确认**：browser 3 红点定向复跑 `rerun_reds_browser.txt` = 3 文件 / 6 红 / 7 绿 + 2 errors，与全量逐字同签名；main 红点复跑 `rerun_red_e1e2.txt` = 1 红，同签名。

| # | 红点 | 签名（终态） | 定性 | 归因证据链 |
|---|------|--------------|------|------------|
| 1 | `SessionMessageService.e1e2abort.test.ts:185:26` ×1（main） | `expected undefined to be truthy`（persist 结果 info 未落盘） | **既有（环境退化族；本批未触该文件）** | 同签名 red 更早基线：R9 `f21/r9/fix/regress_main_full.txt`（4 红含此例）→ closeout 改前 `f21/closeout_prep/final_cherry_main.txt`（3 红含此例）→ 本 lane 两跑同红。属 R14A/R15BC 已登记的「invoke 族 full-flow 环境退化」族；R15 五路均未改 `SessionMessageService.ts` |
| 2 | `DelegationDrilldownE2E.test.tsx` ×2（T5 逐层点击 + W6#7 导航链；伴随 unhandled `Maximum update depth exceeded`） | `toBeNull ...`（弹套截图路径同 R11/R13 逐字同族） | **既有（R11 G-B2 期起，非本批）** | 时序链：R10/W6 绿（`f21/r10/w6_delegation/regression_browser_full.txt` E2E 2✓）→ **R11 红**（`f21/r11/g_b2/probe_drilldown_env.txt` 2F + Maximum update depth）→ R12B 登记「既有失败」(`f21/r12/b/00_证据与结论.md` §四) → R13D 消融对照仍红（`f21/r13/d/ablation_e2e_r13d.txt`）→ R15A 受控还原仍红（`r15a/revert_check_drilldown.txt`）→ R15F coalesce 旁路仍红（`r15f/ablation_e2e_coalesce_bypass.txt`）→ 本 lane 两跑同红 |
| 3 | `AgentSessionMessages.f19e5.test.tsx` R2C ×1（browser；该文件 6/7） | `expected [ 'a-empty', 'u1' ] to include 'a-content'` | **既有（R13D 合并语义引入；本批未触）** | 时序链：R12B 该文件 **7/7 绿**（`f21/r12/b/reg_browser_agentsessionmessages.txt`）→ R13D 引入 `turnCoalesce` 合并（id 锚 = 首片段 `a-empty`）→ R15F 消融：临时旁路 `coalesceTurnFragments` ⇒ **7/7 全绿**（`f21/r15/r15f/ablation_r2c_coalesce_bypass.txt`，跑后字节还原 + SHA 复核）⇒ 红因 = R13D 资产而非 R15；R15E/F 报告均登记为重复同签名 |
| 4 | `DelegationGroup.f18a5.test.tsx` G1/G2/G4 ×3（browser） | `toHaveLength ...:99:54`：`expected [...] to have a length of 8 but got 16`（条目录入双份） | **既有（R8 期起长期红，F18 A5 遗留）** | 同签名 red 更早基线：**R8 `f21/r8/impl/regression_browser_full.txt`（10-07，3F/4）** → R10 W6 → R11 g_b2 → R14 `f21/r14/fe/regression_rest.txt` → closeout 改前（同 `got 16` 签名）→ 本 lane。R15 五路均未触 `pages/home/Messages/Blocks/**` |

> 历史绿→红窗口补充：E2E 红窗口起点 = R11 G-B2（R10 尚绿）；f19e5 R2C 红窗口起点 = R13D（R12B 尚绿）。两案均早于本批（R15）且各自有消融/还原对照钉死非本批因果。

## 三、本批新增测试盘点（五路 lane，全部在册且全绿）

| lane | 新测试文件 | project | 例数 | 本轮结果 | 登记 |
|---|---|---|---|---|---|
| R15BC | `main/.../services/__tests__/EurekaAgentService.r15bc.test.ts` | main | 15 | ✓ 全绿 | 自动入册 |
| R15BC | `main/.../channels/__tests__/SessionStreamBus.r15.test.ts` | main | 5 | ✓ 全绿 | 自动入册 |
| R15A | `renderer/.../idepanel/__tests__/MarkdownPreview.r15a.test.tsx` | browser | 5 | ✓ 全绿 | `vitest.config.ts:265-266` |
| R15A | `AgentChat.test.tsx` 内 R15A 新增用例（挂靠既有文件） | browser | +2（并入 32/32） | ✓ 全绿 | 既有文件 |
| R15E | `renderer/.../components/__tests__/SubagentLoadingIndicator.r15e.test.tsx` | browser | 4 | ✓ 全绿 | `vitest.config.ts:269-270` |
| R15E | `renderer/.../components/__tests__/AgentSessionMessages.r15e.test.tsx` | browser | 6 | ✓ 全绿 | `vitest.config.ts:271-272` |
| R15F | `renderer/.../components/__tests__/AgentSessionMessages.r15f.test.tsx` | browser | 4 | ✓ 全绿 | `vitest.config.ts:267-268` |
| R15F | `renderer/.../components/__tests__/turnCoalesce.r15f.test.ts` | jsdom | 4 | ✓ 全绿 | 自动入册 |
| R15F | `renderer/.../services/db/__tests__/AgentMessageDataSource.r15f.test.ts` | jsdom | 5 | ✓ 全绿 | 自动入册 |
| R15B1 | —（仅文档：桥槽位解耦方案候选） | — | 0 | n/a | n/a |

小计：**8 个新测试文件 / 48 例 + AgentChat 2 新增用例，全部在册、全绿**（新增 browser 4 文件均已登记 vitest.config.ts）。

## 四、未闭合项（如实登记）

1. **通道 B（MDLT live）不在本 lane 范围**（本 lane = 通道 A 收口）：R15BC/E/F 的 live 复验按其报告登记为合流后项；本 lane 未跑 live、未重启 dev（不抢占共享实例）。
2. **4 条既有红未修**（遵「只报告不修」纪律）：其中 E2E×2 与 f19e5 R2C 位于本批修复链同面（C/F 案邻域），建议主线程裁决立项归属（R13D 契约面 vs E2E 测试语义）；DelegationGroup×3（R8 遗留）与 e1e2abort（环境族）与本批无关。
3. **jsdom `messageStreaming` 全绿漂移观察**：R14A 曾登记 15 个环境态红文件（`f21/r14/fa/regression_messageStreaming.txt`：15F/29、25 红），本轮同 filter 全绿（29/29，197P+14S）——改善原因未深挖（非本 lane 范围；疑与 dist/缓存状态演化有关，登记备查，不宣称稳定）。
4. R15A/E/F 报告中的其他待办（虚拟化、B1 桥槽位解耦、文案待人类审、自愈探针 fail-closed 边界等）均按各 lane 登记延续，本 lane 不改变其状态。

## 五、复跑入口（本目录）

```powershell
# 全量/复跑（project = main | renderer | renderer-browser；m8 全量另用 m8 模式）
python -X utf8 test_reports/f21/r15/r/run_r15r.py cherry renderer-browser browser_full.txt            # 全量 browser
python -X utf8 test_reports/f21/r15/r/run_r15r.py cherry main main_agents_full.txt services/agents    # 主进程 agents 面
python -X utf8 test_reports/f21/r15/r/run_r15r.py cherry renderer jsdom_batch1.txt messageThunk AgentMessageDataSource turnCoalesce services/subagent
python -X utf8 test_reports/f21/r15/r/run_r15r.py cherry renderer jsdom_msgstreaming.txt messageStreaming
python -X utf8 test_reports/f21/r15/r/run_r15r.py m8 m8_full.txt
python -X utf8 test_reports/f21/r15/r/run_r15r.py tc-web|tc-node|tc-m8 typecheck_*.txt
```

## 六、证据索引（本目录）

| 用途 | 文件 |
|---|---|
| 主进程 agents 全量 / 红复跑 | `main_agents_full.txt` / `rerun_red_e1e2.txt` |
| browser 全量 / 红复跑 | `browser_full.txt` / `rerun_reds_browser.txt` |
| jsdom 批①/批② | `jsdom_batch1.txt` / `jsdom_msgstreaming.txt` |
| module8 全量 | `m8_full.txt` |
| typecheck ×3 | `typecheck_web.txt` / `typecheck_node.txt` / `typecheck_m8.txt` |
| 跑批器 | `run_r15r.py` |
