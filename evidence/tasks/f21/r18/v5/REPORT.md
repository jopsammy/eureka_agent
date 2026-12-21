# F21 R18 批收口 lane V5：全量回归终验（四路〔craft / G-P0P1 / P2 / J2〕合流后干净全量对照）报告

> 执行 = 2026-10-12 03:08~03:12 · lane = V5（收口终验，**不修代码，只跑与定性**）· 对照基线 = `test_reports/f21/r17/v3/REPORT.md`（R17 收口）+ `test_reports/f21/r17/kfix/REPORT.md`（2 红转绿）+ `test_reports/f21/r18/j2/REPORT.md`（本批变更 lane 自跑）。
> 任务 = 复用 `test_reports/f21/r15/r/run_r15r.py`（node 经 Python subprocess；无窗 `creationflags=0x08000000`；单跑 deadline ≤290s，§4.16）跑 a~e 全量 + R17 7 红点核对 + R18 新测试在册核对 + 逐红定性。
> 纪律：**未启动 / 未重启 / 未杀 dev、核、桥**（基线 5173/9333/4096 本窗口由外部维持，本 lane 零触碰；vitest 独立不占端口）；跑前实测 avail 13600MB / node 进程 7（外部栈）≥ 资源门；实测单跑最长 30.77s ≪ 290s / 5min；收尾零自起残留（vitest 全数正常退出）。
> 证据根 = 本目录（各套件原始输出原文），**本 lane 未改任何代码、未改任何测试**。

## 一、全量对照表（合流终态）

| # | 套件（命令） | 文件 | 测试 | 绿 | 红 | 备注（时长） |
|---|---|---|---|---|---|---|
| a1 | cherry `main`（filter `services/agents`）首跑 `main_agents_full.txt` | 66 | 622 | 65 文件 / 621 例 | **1 文件 / 1 例** | 红 = r15bc:258（§三 定性；17.56s） |
| a2 | cherry `main` **复跑** `main_agents_full2.txt` | 66 | 622 | **66 文件 / 622 例** | **0** | 同套件即时复跑全绿（12.51s） |
| b | cherry `renderer-browser` **全量**（无 filter）`browser_full.txt` | 66 | 464 | **66 文件 / 464 例** | **0（0 unhandled）** | = R17 455 + J2 9（在册 §二；29.84s） |
| c1 | jsdom 批①（`messageThunk`+`AgentMessageDataSource`+`turnCoalesce`+`services/subagent`）`jsdom_batch1.txt` | 18 | 173 | 18 文件 / 171 例 + 2 skip | 0 | 与 R17 基线逐字同计数（28.57s） |
| c2 | jsdom 批②（`messageStreaming` 全目录）`jsdom_msgstreaming.txt` | 30 | 220 | 30 文件 / 206 例 + 14 skip | 0 | **计数漂移 = +1 文件 +9 例（J2 档自动入 jsdom 项目；§四）**（25.89s） |
| d | module8 全量 `m8_full.txt` | 50 | 339 | 50 / 339 | 0 | 与 339 基线一致（30.77s） |
| e | typecheck ×3 `typecheck_web.txt`/`typecheck_node.txt`/`typecheck_m8.txt` | — | — | **rc=0 ×3** | 0 | cherry web/node（tsgo）+ m8（tsc）全零输出 |

> 主判据 = a2/b/c/d/e 全绿；a1 单红经定性为环境时序 flake（§三），不构成产品红结论。
> R18 四处变更面覆盖说明：craft = 文档（无测试面）；G = opencode 核源码（bun 测试体系，不在本批 vitest 套件面，且 dist 未替换、共享核未重启）；P2 = 根 `.git`/`.gitignore`（a~e 套件零红，无路径遍历假面触发）；J2 = cherry renderer+main 修复 + 新测试（§二 在册核对）。

## 二、R17 红点核对 + R18 新测试在册核对（全绿）

### 2.1 R17 V3 7 红点 + kfix 2 红逐条转绿

| # | R17 红点 | V5 终验 | 证据 |
|---|---|---|---|
| 1 | `SessionMessageService.e1e2abort.test.ts` ×1 | **转绿 3/3** | `main_agents_full2.txt` |
| 2 | `DelegationDrilldownE2E.test.tsx` ×2 + unhandled | **转绿 2/2，0 unhandled** | `browser_full.txt` |
| 3 | `AgentSessionMessages.f19e5.test.tsx` ×1 | **转绿 7/7** | `browser_full.txt` |
| 4 | `DelegationGroup.f18a5.test.tsx` ×3 | **转绿 4/4** | `browser_full.txt` |
| 5 | `EurekaAgentService.e1e2.test.ts` ×1（kfix） | **转绿**（66 文件全绿内） | `main_agents_full2.txt` |
| 6 | `EurekaAgentService.terminalFrame.test.ts` ×1（kfix） | **转绿 11/11** | `main_agents_full2.txt` |

**核对结论：R17 全部红点（7+2）转绿；browser unhandled = 0。**

### 2.2 R18 新测试在册核对（J2 两档）

| 文件 | project | 例数 | V5 结果 | 在册证据 |
|---|---|---|---|---|
| `src/renderer/src/services/messageStreaming/callbacks/__tests__/R18J2OrphanFinishBuffer.test.ts` | renderer-browser | 9 | **✓ 9/9** | `browser_full.txt`（config L193 显式登记；全量 455→464 的 +9 即本档） |
| 同上 | renderer（jsdom） | 9 | **✓ 9/9** | `jsdom_msgstreaming.txt`（jsdom include glob `src/renderer/**/*.test.*` 自动入册——双项目均跑，§四） |
| `src/main/services/agents/services/__tests__/EurekaAgentService.r18j2.test.ts` | main | 3 | **✓ 3/3** | `main_agents_full2.txt`（filter 自动入册；全量 619→622 的 +3 即本档） |

## 三、新增红逐条定性（1 条：环境时序 flake，非本批引入）

| # | 红点（首跑签名） | 定性 | 归因证据链 |
|---|---|---|---|
| 1 | `EurekaAgentService.r15bc.test.ts:258:30` ×1 · 用例「RED→GREEN：核侧仅中途步（全 tool-calls）⇒ 看门狗多窗重臂不收口；真终态事件到达后正常收口」· `AssertionError: expected 1 to be greater than or equal to 2`（`messageFetches>=2`，仅 a1 首跑 1/66 文件、1/622 例） | **环境（co-load 时序敏感 flake）**——非本批引入、非 P2 假面、非产品回归 | ① **不可确定性复现**：同档单文件复跑 ×3 全绿（`r15bc_rerun1/2/3.txt`，15/15 ×3）；全量即时复跑 a2 全绿 622/622 ⇒ 首跑红不具复现性；② **本批无关**：J2 代码面（`mapSubagentFinish` 映射补键 / 渲染层缓冲 / 观测行）不触碰 watchdog/reconcile 路径；该测试面 R17-K/kfix 均未改动（且 kfix 回归 42/42 含 r15bc 15/15、J2 自跑 622/0）；③ **非 P2**：该用例全程 fetch 替身 + 定时器，无任何路径遍历面；④ **机理**：判据设计上限 = `raceSettle` 500ms 窗内等 watchdog 120ms 双窗重臂（≥2 次 message fetch）；co-load 下 event loop 延迟可致第二窗超窗（旁证：首跑 worker 累计用时高于复跑，collect 48.98s vs 41.56s） |

> **建议（本 lane 不执行）**：r15bc 该用例可考虑去时序化稳定（fake timers 或加宽 raceSettle 窗至 ≥2 窗 + 抖动余量）；属可选加固，不影响本批结论。

## 四、计数漂移说明（非红）

- **jsdom 批② 29/211 → 30/220（+1 文件 / +9 例）**：根因 = J2 新档 `R18J2OrphanFinishBuffer.test.ts` 位于 `src/renderer/src/services/messageStreaming/callbacks/__tests__/`，jsdom `renderer` project 的 include 为 `src/renderer/**/*.{test,spec}.{ts,tsx}` 全 glob ⇒ **自动入册**；同档亦经 config L193 显式登记入 renderer-browser。**双项目均跑且均绿（9/9 ×2）**，属新增资产入册的正常基线推进，非异常。
- **browser 65/455 → 66/464（+1 / +9）**、**main 65/619 → 66/622（+1 / +3）**：均为 J2 新档在册进位（§2.2），与 J2 自跑逐位一致。
- 后续对照须知：R18 起 jsdom 批②基线 = 30 文件 / 220 例（206+14 skip）；browser = 66/464；main（services/agents）= 66/622。

## 五、未闭合项（如实登记）

1. **r15bc 时序敏感性观察项**（§三）：首跑 1 红不可复现（solo ×3 + full 复跑全绿）；建议后续批可选稳定化，本 lane 不修。
2. **通道 B（MDLT live）不在本 lane 范围**：J2 的 live 复验（卡 DONE Δ / `[R18 J3]` 观测 / 超前窗对照）与 G 的 in-place dist 替换（需停核窗口）均按各自 REPORT 留 R18 收口批；本 lane 未跑 live、未启 dev/核/桥。
3. **首跑单红原样留档**：`main_agents_full.txt` 保留 rc=1 现场（为不静默）；判定以复跑/单档证据为准（a2 + rerun ×3 全绿）。
4. **G 面**：opencode 新测试为 bun 体系（非本批 vitest 套件）；P0/P1 源码已入库但 dist 未替换、共享核未重启 ⇒ **该修复尚未在生产栈生效**（G REPORT §5 登记延续）。
5. **P2 面**：`.git`/`.gitignore` 在 a~e 套件面零红；IDE git 感知与核默认搜索面变化按 P2 REPORT §四/§六 延续（人类视角观察项）。

## 六、证据索引与复跑入口（本目录）

| 用途 | 文件 |
|---|---|
| main 首跑（含 1 红留档）/ 复跑 | `main_agents_full.txt` / `main_agents_full2.txt` |
| r15bc 单档复跑 ×3 | `r15bc_rerun1.txt` / `r15bc_rerun2.txt` / `r15bc_rerun3.txt` |
| browser 全量 | `browser_full.txt` |
| jsdom 批①/批② | `jsdom_batch1.txt` / `jsdom_msgstreaming.txt` |
| module8 全量 / typecheck ×3 | `m8_full.txt` / `typecheck_web.txt` / `typecheck_node.txt` / `typecheck_m8.txt` |

```powershell
# 复跑（跑批器 = 复用 R15R 版；out_file 传绝对路径即落本目录）
python -X utf8 test_reports/f21/r15/r/run_r15r.py cherry main      D:\eureka_agent\test_reports\f21\r18\v5\main_agents_full.txt services/agents
python -X utf8 test_reports/f21/r15/r/run_r15r.py cherry main      D:\eureka_agent\test_reports\f21\r18\v5\r15bc_rerun1.txt EurekaAgentService.r15bc
python -X utf8 test_reports/f21/r15/r/run_r15r.py cherry renderer-browser D:\eureka_agent\test_reports\f21\r18\v5\browser_full.txt
python -X utf8 test_reports/f21/r15/r/run_r15r.py cherry renderer  D:\eureka_agent\test_reports\f21\r18\v5\jsdom_batch1.txt messageThunk AgentMessageDataSource turnCoalesce services/subagent
python -X utf8 test_reports/f21/r15/r/run_r15r.py cherry renderer  D:\eureka_agent\test_reports\f21\r18\v5\jsdom_msgstreaming.txt messageStreaming
python -X utf8 test_reports/f21/r15/r/run_r15r.py m8               D:\eureka_agent\test_reports\f21\r18\v5\m8_full.txt
python -X utf8 test_reports/f21/r15/r/run_r15r.py tc-web|tc-node|tc-m8 D:\eureka_agent\test_reports\f21\r18\v5\typecheck_*.txt
```
