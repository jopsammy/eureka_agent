# 批次2 独立验证报告 (R4b，只读复核)

> 本报告为**独立验证叶 R4b（批次2）**产出，只读复核，不改生产代码。证据目录 = 本目录。
> 判定值冻结：`PASS` / `FAIL` / `BLOCKED` / `UNDECIDABLE`。不自闭合；不确定处如实登记。
> 环境：Python 3.13.5 / pytest 9.0.2；node C:\Users\jopsa\AppData\Local\Programs\nodejs\node.EXE（经 Python subprocess）。
> 时间：2026-12-08 17:38。

## 三项纪律召回（逐节点·本报告为 P0 检测→P2 判定节点）

- ① 翁法罗斯之环（M4-ringofamphoreus）：我是独立验证叶 R4b（批次2），节点=检测/判定，执行 §四节点1「对照触发清单界定共享面」+ §一触发判据#6（用户点名），产物=本报告，证据落点=本目录。
- ② 石心十人（TSL）：卡1·发起方识别义务——就 `AgentService.ts` mtime 与 `session/router.py` 15:46 是否为并发线做识别；无跨线修复动作，不发起 episode。
- ③ lelouch（G0）：角色=**叶**（委派契约显式指定"独立验证叶"，按 G0 §点名锚定#1「上级指定角色例外」）；只读复核、不越位、结论外置。

## 判定总表

| # | 项 | 判定 | 依据（file:line / 命令 / 计数） |
|---|---|---|---|
| 1 | ①路由 | **PASS** | 见 §1 |
| 2 | ③预热 | **PASS** | 见 §2 |
| 3 | ④autoscale | **PASS** | 见 §3 |
| 4 | ②工作区根UX | **PASS** | 见 §4 |
| 5 | 写面/变更档 | **PASS**（public 以 mtime 验证；git untracked 局限已登记） | 见 §5 |
| 6 | 风险 AgentService.ts | **PASS（证伪"并发改动"担忧）** | 见 §6 |
| 7 | 正式闭合（adapter/MDLT） | **UNDECIDABLE（非本次复核范围/未执行）** | 见 §7 |

---

## §1 ① 路由（PASS）

- `builtin_tools.py:133`：`bash` 工具描述含 `FILE DISCOVERY: do NOT use recursive listing (dir /s, Get-ChildItem -Recurse, find, ls -R) - it is bounded by a short 10s wall; use glob / list ...`。
- `builtin_tools.py:228/566/613`：glob/list/read 描述各含 `FILE DISCOVERY: ... prefer glob / list / read ...`。
- `builtin_tools.py:4005`：`DEFAULT_BASH_LIST_TIMEOUT_S = 10.0`（`EUREKA_BASH_LIST_TIMEOUT_S` 可覆写，`builtin_tools.py:4004`）。
- `builtin_tools.py:3160-3173`：`_bash_is_recursive_listing` 启发式；`3222-3226` 递归命令 `timeout_s = min(timeout_s, list_wall)`。
- `builtin_tools.py:2681-2697`：`_bash_kill_error(..., recursive_listing=)` 超时/取消附 `hint`+`next_action`；两处 kill 调用（`3341`/`3351`）传 `recursive_listing=recursive_listing`。
- `builtin_tools.py:3418-3420`：**失败分支（非零退出）**也补 `hint`+`next_action`。
- `builtin_tools.py:4006-4009`：`BASH_RECURSIVE_NEXT_ACTION="use_glob_or_list"`、`BASH_RECURSIVE_HINT`（含"默认 10s 短墙…glob / list…"）。
- `prompt_assembly.py:489-492`：`FILE_DISCOVERY_HINT` 常量；`534-536`：**仅 `agent == "eureka"`** 注入（步 6.5），`test` 断言 `0 < len <= 200`。
- **测试（复核复跑）**：`pytest test_file_discovery_routing.py -q` → **10 passed**（`pytest_routing.log`）；`pytest test_bash_recursive_guard.py -q` → **16 passed**（`pytest_recursive_guard.log`）。

## §2 ③ 预热（PASS）

- `search_manifest.py:147-186` `warm_manifest`：非阻塞复用 `_schedule_build`（`183`）；`156-157` `EUREKA_SEARCH_PREWARM=0` 或 `EUREKA_SEARCH_MANIFEST=0` → False；已新鲜（`age < DEFAULT_TTL_S`，`176-177`）→ False；非法/非目录 root → False（`163-164`）；异常静默（`160-161/184-185`）。
- `execution.py:926-935` `_warm_search_manifest`（懒 import + try/except 静默 + 空 root 返回）；`938-944` `_maybe_warm_workspace`（`root != sess.repo_root` 才触发）。
- 调用点：`execution.py:1634`（`create_session` 校验通过后）、`1886`（`prompt` 根切换）。
- **测试（复核复跑）**：`pytest test_search_prewarm.py -q` → **12 passed**（`pytest_prewarm.log`），含 `test_first_glob_hits_manifest_after_warm`（**预热后首查 source=manifest**）、`test_first_glob_falls_back_to_walk_when_manifest_disabled`。
- 小树首查 source=manifest：由 `test_first_glob_hits_manifest_after_warm` 直接验证（复核复跑 `1 passed`）。**未另起独立核做真机 87k E2E**（见 §7）。

## §3 ④ autoscale busy-defer（PASS）

- `autoscaler.py:191` `_BUSY_STATE="busy"`；`194-214` `_busy_sessions_on`：读 `pool.session_state`，不可读/异常→空列表（fail-open 于缩容侧，绝不误判 busy）。
- `autoscaler.py:251-267` `shrink_to`：victim 含 busy → 早返回 `reason="shrink_deferred:busy_session"`、`migration_count=0`、带 `deferred_victims`/`busy_sessions`，**不调 migrator、不 interrupt**；非 busy 路径（`269+`）不变（idle/terminal 迁移照旧）。
- `autoscaler.py:360` `_defer_total=0`；`463-464` `run_once` 对 `reason.startswith("shrink_deferred")` +1；`488-500` `status()["defer_total"]`（additive）。
- **测试（复核复跑）**：`pytest aep/test_autoscaler.py -q` → **14 passed**（`pytest_autoscaler.log`），含 `test_shrink_defers_when_busy_session_on_victim` / `test_shrink_proceeds_when_busy_session_on_kept_shard`（不误 defer）/ `test_shrink_resumes_after_busy_clears`（空闲后缩）。
- **未改 router/config/pool 默认（mtime + drain 现状）**：
  - `session/config.py` mtime **2026-12-05 05:27**（非 12-08 → 未改）。
  - `aep/pool.py` mtime **2026-12-05 05:14**（非 12-08 → 未改）。
  - `session/router.py` mtime **2026-12-08 15:46:08** ⚠️（批次2窗口内被**另一线**改动；autoscale 变更自身文件仅 `autoscaler.py` 16:56 + `test_autoscaler.py` 16:54，未含 router）。**关键：`router.py:2644 drain()`、`2654-2656 if meta.state == _BUSY → POST /session/{id}/interrupt` 仍存**——autoscale busy-defer 的根因前提未被 15:46 改动移除，修复仍有效。→ autoscale 变更"未改 router 默认"成立；router 15:46 为并发线，见 §7 残余。

## §4 ② 工作区根 UX（PASS）

- `useAgents.ts:32-41` `pickDefaultAgentId`：`defaultAgent`（命中现有 agent）→ 首个 `type==='eureka'` → `agents[0]`；空→null。
- `AgentPage.tsx:57-65`：`activeAgentId` 为空时用 `pickDefaultAgentId(agents, defaultAgent)`（`useSettings()` 取 `defaultAgent`），依赖含 `defaultAgent`（`60-65`）。
- `SessionWorkspaceMeta.tsx:53-104`：「工作目录」显性标签（`94` `accessible_paths.label`）、整块可点 `role=button`/键盘可达（`80-92`）、`data-workspace-root`（`82`）、`data-workspace-kind ∈ {path,data-fallback,empty}`（`57-61,83`）、data-fallback/空根 `data-workspace-warn`（`96-103`）+ `TriangleAlert`；切换逻辑不变（`38-51` `selectFolder`→`promoteAccessiblePath`→`updateSession`）。
- **测试（复核复跑）**：
  - `--project renderer`（jsdom）`workspaceRootUX.test.tsx` + `SessionWorkspaceMeta.test.tsx` → **2 文件 13 passed**（`frontend_jsdom_workspaceRootUX_SessionWorkspaceMeta.log`；= 9 + 4）。
  - `--project renderer-browser`（Chromium）`AgentPage.f21r8f2.test.tsx` → **1 文件 6 passed**（`frontend_browser_AgentPage.f21r8f2.log`）。
- **typecheck（`tsgo --noEmit -p tsconfig.web.json --composite false`）**：RC2，**4 条错误全在无关测试文件**（`SemGuiSidebar.f702.test.tsx`、`SemGuiInputbarTools.f702.test.tsx`、`remarkClickableFilePaths.test.ts`×2）；**均非 ② 改动文件**（useAgents/AgentPage/SessionWorkspaceMeta/两测试文件）→「改动文件 0 错」**成立**（`typecheck_web.log`）。

## §5 写面 / 变更档（PASS，方法局限已登记）

- **public 零改动**：`public/` 在 git **完全 untracked**（`git ls-files public/` = 0，`git status` = `?? public/`），git diff 不可用；改以 **mtime** 验证——`public/` 下最新文件 `public/schema/CHANGELOG.md` mtime = **2026-12-07 22:32:25**（早于批次2的 12-08 窗口）→ 批次2**未写 public**。局限：untracked 下删除无法经 git 检出（依赖 rules-0 §10 人类授权闸门兜底）。
- **变更档三份均存在且 metadata/related_files 齐**：
  - `.trae/documents/20261208_模块i_文件发现WPD_WFTS.md`：frontmatter(timestamp/issue_id/status=已完成/related_files×4/affected_modules)齐；含「最终结果」节。
  - `.trae/documents/20261208_模块i_autoscale_busy_defer.md`：metadata 齐（related_files×2）；含「第四章 预期效果与验证」结果节。
  - `.trae/documents/20261208_模块8_工作区根UX.md`：metadata 齐（related_files×7）；含「第四章 预期效果与验证」+「自检」。
- 未发现对未授权文件的写入迹象（批2 生产改动集中在：builtin_tools/search_manifest/execution/prompt_assembly 16:25~16:34；autoscaler/test 16:53~16:56；cherry useAgents/AgentPage/SessionWorkspaceMeta 17:05~17:06）。

## §6 风险项：AgentService.ts mtime（PASS，担忧被证伪）

- `cherry-studio-v1.9/src/main/services/agents/services/AgentService.ts` mtime = **2026-12-01 18:04:08**（**12月1日 18:04**，非 12-08）；`git status` 对该文件**无输出**（干净）。
- 结论：②报告"未改 AgentService.ts"**成立**；任务所述"mtime 18:04 疑并发线"系把 **12-01 18:04** 误读为 **12-08 18:04**。**非并发改动**。

## §7 残余 / 未闭合（不自闭合）

1. **正式证据未走唯一入口**：本复核复跑为直接 `pytest` / `vitest`，按 §4.13/§4.10「通道A 正式执行/取证须经 `test_entry_adapter.py`」**不构成正式闭合证据**；正式双通道闭合仍待 adapter 跑（autoscale 变更档 §残余3 亦已自述此点）。
2. **`session/router.py` mtime 2026-12-08 15:46:08**：批次2窗口内被**另一并发线**改动（非 autoscale 变更文件）；已核 `drain()` busy→interrupt 现状未变、autoscale 前提有效，但该 router 改动属他线，**应归其所属支线核验**（不在本 R4b 范围）。
3. **③ 真机 87k E2E 未复跑**：本复核仅验证工具/单元层（首查 source=manifest 用例通过）；真实仓/独立核模型驱动 E2E 未起（不重启共享栈，符合纪律）。
4. **typecheck 4 条既有关联**：确认非 ② 改动文件；其是否"既有"未做 baseline diff（无关文件、untracked），不据此判红。
5. **② 真机 dev 端到端 BLOCKED**（变更档已登记）：未启 cherry 栈，A 的真实核 workspace_root=项目根未真机跑通——属变更档已声明残余，保持未闭合。

## 证据文件清单（本目录）

- `pytest_routing.log`（10 passed）/ `pytest_recursive_guard.log`（16）/ `pytest_prewarm.log`（12）/ `pytest_execution.log`（21）/ `pytest_autoscaler.log`（14）
- `frontend_jsdom_workspaceRootUX_SessionWorkspaceMeta.log`（13 passed）
- `frontend_browser_AgentPage.f21r8f2.log`（6 passed）
- `typecheck_web.log`（RC2，4 既有关联错误，非改动文件）
- `RESULTS.md`（本文件）

## 自报：证实 / 证伪

- **证实**：①路由、③预热、④autoscale、②工作区根UX 四项代码锚点与测试计数**均与变更档一致**（10/16/12/21/14/13/6 全 PASS）；三份变更档 metadata/related_files 齐；public 批次2 零改动（mtime）；typecheck 改动文件 0 错。
- **证伪**：`AgentService.ts` "12-08 18:04 并发改动"担忧 —— mtime 实为 **12-01 18:04**，git 干净，**未改**。
- **如实登记（非 PASS 项）**：正式 MDLT/adapter 闭合未执行（UNDECIDABLE/范围外）；`session/router.py` 15:46 为另一并发线改动（需其支线核验）；真机 E2E 未复跑。
