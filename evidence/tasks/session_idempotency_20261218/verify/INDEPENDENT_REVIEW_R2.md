# 独立复核报告 R2 · R1 FAIL 修复只读复验（2026-12-18）

> 角色：Phase 2 外置独立复核叶 V（只读续接；非实现者）。
> 已显式加载/召回 `G0-zero-mask-meta-discipline-ritual`（Zero / lelouch）。未向下委派（叶，只读）。
> 本叶 task_id：不可见（未由拉起方回传；不自造）。
> 唯一写面：`D:/eureka_agent/test_reports/session_idempotency_20261218/verify/**`；未修改源码/测试/配置/live 数据/进程；未 git commit。
> 复验时间：2026-12-18 01:43 ~ 01:46（本地时间）。

## 0. 结论（四值）

**总体结论：PASS** —— R1 FAIL-1（`registerKernelMirrorSession` 覆盖目录显示名）已修复并经红先证 + 独立重跑确认；
附带修复 SI env trim 对齐与桥 catalog `content_state` 与 GUI hydration 口径对齐均验证成立；构建产物与证据一致；无新阻断缺陷。

| # | 复验项 | 结果 | 关键证据 |
|---|---|---|---|
| 1 | R1 FAIL-1 修复审阅（mirror 登记保留目录 name） | PASS | `SessionService.ts:2306-2310`；测试 c `:1944` / 新 i `:1947-1975`；红→绿 |
| 2 | SI env trim 对齐 + 桥 scope trim | PASS | `workspaceSessionDirectory.ts:150-151`；`u0_http_bridge.py:6001-6002`；测试 7 `:669-678` |
| 3 | 桥 content_state 与 GUI hydration 一致 | PASS | `u0_http_bridge.py:6159-6162`；测试 `test_u0_session_catalog.py:396-429` |
| 4 | 独立重跑 | PASS | Cherry 7 文件 **184 passed/0 failed**；桥 19+14+3+28 全 OK；TUI **606 passed/0 failed/1 ignored** |
| 5 | 构建产物与红先证 | PASS | out SHA256 `df0d9977…46ab` / size 27,255,865 / mtime 01:42:38 晚于 src 01:41:55；TUI exe 未变仍晚于源码 |
| 6 | 写面/禁改/live 数据 | PASS | 仅 4 个 src/测试 + 2 个桥文件改动；live DB 只读无本次写入 |

---

## 1. 修复审阅（逐项）

### 1.1 FAIL-1：`registerKernelMirrorSession` 根出生目录 upsert 保名
- `SessionService.ts:2305-2310`：`rootRow` 生成后先 `const namedRow = await this.preserveDirectoryDisplayName(rootRow, workspaceKey, id)`，再 `upsertRootSession(workspaceKey, namedRow)`。
- `preserveDirectoryDisplayName`（`SessionService.ts:420-435`）：读目录 live 行（`getRootSessionById`，不含墓碑），目录 name 非空则返回 `{ ...rootRow, name: directoryRow.name }`；目录无行/名空/异常才保留本地 rootRow。目录 UPSERT `name = excluded.name`（`workspaceSessionDirectory.ts:111`）因此写入的是目录已有新名，而非内核 title。
- 复用目录 live 行 id 路径（`SessionService.ts:2219-2223`）→ 本地镜像 insert（`:2234-2252`）→ 根出生 upsert（`:2299-2310`）全链路受保护；目录缺失时仍写镜像名（首次登记/回填语义不变）。
- 测试：
  - `SessionService.sessionDirectory.test.ts:1907-1945`（c）：目录 `name:'custom-x'` + 镜像 `title:'custom-title'` → 复用 id `session_custom_x`、无重复行、`name` 保持 `custom-x`（断言 `:1944`）；二次 register 幂等 `created:false`（`:1932-1936`）。
  - 新增 `SessionService.sessionDirectory.test.ts:1947-1975`（i）：目录 `name:'dir-renamed-name'` + 镜像 `title:'kernel-title-overwrite-attempt'` → `total=1` 且 `name` 保持 `dir-renamed-name`（`:1974`）。
- 红先证：`evidence/cherry_red3.log` 显示 3 failed / 81 passed（84），其中 c 失败 `expected 'custom-title' to be 'custom-x'`、i 失败 `expected 'kernel-title-overwrite-attempt' to be 'dir-renamed-name'`（恰好证明修复前确会覆盖）。修复后 `cherry_green3.log` 3 files / 84 passed；独立重跑 184 passed 一致。

### 1.2 SI env trim 对齐 / 桥 `_directory_scope_for_env` trim
- TS：`workspaceSessionDirectory.ts:150-151` `(process.env.EUREKA_SELF_ITERATION ?? '').trim() === '1' || tag.startsWith('self-iteration-')`（与 Python strip 对齐；tag 仍先 trim，见 `:149`）。
- Python：`u0_http_bridge.py:6001-6002` `tag.strip()` 与 `(EUREKA_SELF_ITERATION or '').strip() == '1'`（既有 trim 保持）。
- 测试：`workspaceSessionDirectory.test.ts:669-678`（7）设置 `EUREKA_SELF_ITERATION=' 1 '` + offset 20009 → 路径含 `.eureka\instances\self-iteration-20009\sessions.index.db`；红先证在 `cherry_red3.log`（该用例失败），GREEN 通过。

### 1.3 桥 `_directory_query_rows` content_state 与 GUI hydration 一致
- 桥：`u0_http_bridge.py:6159-6162`：`stored_state` 非空优先存储；`content_state = "available" if kernel_id else (stored_state or "archived")`；`openable = bool(kernel_id) and content_state != "archived"`（`:6185`）。
- 与 GUI hydration 对齐：`SessionService.ts:840-852` `effectiveKernel = localKernel || directoryKernel`；`content_state = effectiveKernel !== '' ? 'available' : (row.content_state ?? 'archived')`。两端一致：有 kernel → available；无 kernel → 存储值优先，否则 archived。
- 测试：`test_u0_session_catalog.py:396-429`（`test_content_state_matches_gui_hydration_semantics`）覆盖三态：`kernel+stored archived → available/openable=true`；`no kernel+stored available → available/openable=false/agent_session_id=None`；`no kernel+stored None → archived/openable=false`。
- 红先证：`evidence/bridge_red2.log` Ran 19 tests，FAILED (failures=2)：`test_content_state_matches_gui_hydration_semantics` 与 `test_ordering_projection_and_exclusions` 均 `AssertionError: 'archived' != 'available'`（修复前 archived+kernel 被报 archived）；`bridge_green2.log` Ran 19 tests OK。
- 说明：R1 报告 R-6「桥存储优先 vs GUI hydration 强制 available」口径偏差随本次桥侧对齐**已闭合**；R-5 SI trim 偏差亦已闭合。

---

## 2. 独立重跑（原始日志在 verify/*_r2.log）

| 项 | 命令（摘要） | 日志 | 结果 |
|---|---|---|---|
| Cherry main 7 文件 | `python D:\eureka_agent\run_pnpm.py exec vitest run --project main <7 files>` | `verify/cherry_review_r2.log` | **Test Files 7 passed (7) / Tests 184 passed (184) / 0 failed**；EXIT_CODE=0（17.70s） |
| 桥 catalog | `python -X utf8 ...\test_u0_session_catalog.py` | `verify/bridge_review_r2.log` | **Ran 19 tests ... OK**，EXIT_CODE=0（16.044s） |
| 桥 list_proxy | `test_u0_session_list_proxy.py` | `verify/bridge_review_r2.log` | **Ran 14 tests OK**，EXIT_CODE=0 |
| 桥 list_workspace_root | `test_u0_session_list_workspace_root.py` | `verify/bridge_review_r2.log` | **Ran 3 tests OK**，EXIT_CODE=0 |
| 桥 gb2 | `test_u0_gb2_endpoints.py` | `verify/bridge_review_r2.log` | **Ran 28 tests OK**，EXIT_CODE=0 |
| TUI | `cargo test`（workdir=`modules/模块16_TUI终端面`） | `verify/tui_review_r2.log` | **606 passed；0 failed；1 ignored**（既有 `fc_perf_evidence_5k_50k`）；EXIT_CODE=0，4.62s |

- 附加核对（自述证据与独立重跑一致）：`evidence/cherry_green3.log` 84 passed / 0 failed / rc=0；`cherry_regress4.log` 184 passed / 0 failed / rc=0；`bridge_green2.log` 19 OK / rc=0；`bridge_regress2.log` 14 OK + 3 OK + 28 OK / rc=0。R1 已记录的 `test_u0_blackbox.py` 预存在 `os.stat` 守卫失败（`u0_http_bridge.py:5192`，`_bridge_module_snapshot()`，BF 改动区外）本轮未再跑、代码区未变，仍为非阻塞既有项。
- TUI 未改动：`src/bridge/client.rs`(01:27:23)、`src/app.rs`(01:27:48)、`src/ui/layout.rs`(01:27:25) mtime 与 R1 相同；`target/release/eureka-tui.exe` 未重建（仍 01:29:26.648897 / 2,905,600 bytes），重跑 606 passed 确认未被 Cherry/桥修复影响。

---

## 3. 构建与产物（`verify/build_artifacts_review_r2.log`）

- `D:\eureka_agent\cherry-studio-v1.9\out\main\index.js`（第四轮构建 `evidence/cherry_build3.log`，EXIT_CODE=0）：
  - 独立计算：size **27,255,865**；mtime **2026-12-18T01:42:38.952249**（ns 1797529358952248800）；SHA256 **df0d997778c910282b8065615a3dcc986fa60755bbc47b577ac9731e888446ab** —— 与 `evidence/cherry_build_evidence.md:70-73` 完全一致。
  - 最新非测试 src：`workspaceSessionDirectory.ts` 01:41:55.288880（`SessionService.ts` 01:41:54.954777）；out 晚于 = **True**。
  - 标记：`preserveDirectoryDisplayName` **4**（R1 为 3，新增调用生效；证据一致）；`kernelMirrorCherryId` 2 / `findLiveRootSessionByKernelId` 2 / `self-iteration-` 7 / `listKnownRootSessionIds` 2 / `workspaceRoot` 29。
  - 备份 `evidence/out_backup_pre_unify/` 保留：3064 文件 / 124,346,947 bytes（未覆盖）。
- TUI：`target/release/eureka-tui.exe` 2,905,600 bytes；mtime 01:29:26.648897（ns 1797528566648897100），仍晚于最新 `.rs`（`app.rs` 01:27:48.272096）= **True**；`tui_build.log` 有 `Finished release profile`、error token 0。

---

## 4. 写面 / 禁改 / live 数据

- 本轮窗口（≥01:40）扫描（`verify/modified_files_scan_r2.log`）仅：
  - `SessionService.sessionDirectory.test.ts`(01:41:41)、`workspaceSessionDirectory.test.ts`(01:41:41)
  - `test_u0_session_catalog.py`(01:41:45)
  - `SessionService.ts`(01:41:54)、`workspaceSessionDirectory.ts`(01:41:55)
  - `u0_http_bridge.py`(01:42:08) + `__pycache__` 副产品
  - 其余为 live 运行日志/DB 自然更新（`data/b7/*`、`data/logs/*`、`data/cui/*`、`modules/模块i_EurekaProkaryon/data/*.db`），无实现面越界；TUI 未触碰；无 `public/**`、`.eureka/**`、`.trae/rules/**`、根 `AGENTS.md`、`current-note.md`、`vitest.config.ts`、`packages/shared/**` 写入。
- live DB 只读复核（`verify/live_db_ro_review_r2.log`，`mode=ro`）：
  - `D:\eureka_agent\.eureka\sessions.index.db`：**9616 / 1295 / 24 / dup 0**（与 R1 及初始基线一致）。
  - `D:\视频与音乐产出模块\.eureka\sessions.index.db`：**1211 / 23 / 2 / dup 0**（与 R1 相同；初始基线 1209/21/1 的差异仍归因 live GUI 在 01:34 的写入，非本次修复/复核写入）。
  - 默认 `%APPDATA%\EurekaAgent\Data\agents.db`：sessions **1817** 行（与 R1 相同；mtime 01:44:13 为 live GUI 运行期活动，非本次写入）。
- 未重启/终止任何 live 进程/共享核/桥；未写 live DB；未 git commit。

---

## 5. 与 R1 的差异

| 项 | R1 | R2 |
|---|---|---|
| 总结论 | **FAIL**（FAIL-1 mirror 覆盖目录 name） | **PASS** |
| FAIL-1 | 存在（`SessionService.ts:2305-2306` 无保名） | 已修复（`:2306-2310` 先 `preserveDirectoryDisplayName`）；测试 c/i + 红先证确认 |
| SI env trim（R-5） | TS 未 trim vs Py strip 差异 | 已对齐（TS `:150-151` trim；测试 7 覆盖）；**闭合** |
| 桥 content_state 口径（R-6） | 桥存储优先 vs GUI hydration 不一致 | 桥改为 `kernel→available；无 kernel→stored or archived`（`u0_http_bridge.py:6159-6162`），与 GUI 一致；**闭合** |
| Cherry 7 文件重跑 | 182 passed / 0 failed | **184 passed / 0 failed**（新增 c/i 断言与 SI trim 用例） |
| 桥 catalog | 18 OK | **19 OK**（新增 content_state 用例） |
| 桥回归 | 14/3/28 OK | 14/3/28 OK（一致） |
| TUI | 606 passed / 0 failed / 1 ignored | 606 / 0 / 1（一致，TUI 未改） |
| out 产物 | size 27,255,451 / SHA `1891c6e4…` / mtime 01:32:58 | size **27,255,865** / SHA **`df0d9977…46abe`** / mtime **01:42:38.952249**；`preserveDirectoryDisplayName` 计数 3→**4** |
| 新证据 | cherry_red2/green2/regress2 | `cherry_red3`（3 failed）/`cherry_green3`（84 passed）/`cherry_regress4`（184 passed）/`cherry_build3`（rc=0）；`bridge_red2`（2 failed）/`bridge_green2`（19 OK）/`bridge_regress2`（14+3+28 OK） |

---

## 6. 残余（全部非阻塞）

- **R-1** 旧 `instances/dev-*` 浅 scope 目录不自动合并，仅下次启动本地 DB backfill 写回共享目录（设计保留，存量磁盘不动）。
- **R-2** 桥登记行 `agent_id=''`（`u0_http_bridge.py:6094-6096`，agent='eureka' 无 `agent_` 前缀）；待 GUI 镜像/本地物化补全归属，TUI 展示不受影响。
- **R-3** `test_u0_blackbox.py` 全量 1 失败为预存在 `os.stat` 守卫冲突（`u0_http_bridge.py:5192` `_bridge_module_snapshot()`，R6 build 握手块；BF 改动区外），需另行修复/豁免。
- **R-4** 旧 kernel-only 根会话（目录无行）仍依赖 GUI 重启对账 / 列表触发 backfill 进入目录；之前 TUI catalog 不可见（既定兼容路径）。
- **R-7** TUI 新建请求不带 `title`（`client.rs:842-849`），桥目录 name 缺省为 `eureka`；当前保名修复后 TUI 新会话保持 `eureka` 直到显式改名（或后续 create 带 title）。
- **R-8** TUI 既有性能敏感测试偶发（R1 曾记录历史抖动；R2 重跑 606 passed / 0 failed / 1 ignored）。
- **R-9** GUI renderer archived 徽标/拒开为既有代码（`SessionItem.tsx:100,243`、`Sessions.tsx:654-657`）；本次未重跑 renderer 专用测试，仅静态核对。
- **R-10** live DB 自然增长基线差异仍非本次写入：`视频与音乐` DB 1211/23/2（基线 1209/21/1，live GUI 01:34 写入）；默认 agents.db 1817（基线 1809，live GUI 持续活动）；`D:\eureka_agent\.eureka\sessions.index.db` 9616/1295/24 稳定。R2 只读复核未改变任何 live 数据。

---

## 7. 与自述差异

- 自述（`evidence/cherry_build_evidence.md` 第四轮及新日志）所有独立复算数值一致：Cherry 184 passed、桥 catalog 19 OK、桥回归 14/3/28 OK、out size/mtime/SHA256、`preserveDirectoryDisplayName` 计数 4、备份字节 124,346,947、TUI 606/0/1、红先证 3 failed / 2 failed 均真实可核。
- 未发现新的自述与实测差异；R1 报告的 FAIL-1、R-5、R-6 均已按本轮复验闭合。

---

## 8. 复核日志清单（R2）

- `verify/cherry_review_r2.log`
- `verify/bridge_review_r2.log`（含 catalog 19 / list_proxy 14 / list_workspace_root 3 / gb2 28）
- `verify/tui_review_r2.log`
- `verify/build_artifacts_review_r2.log`
- `verify/modified_files_scan_r2.log`
- `verify/live_db_ro_review_r2.log`
- 延续证据：`verify/INDEPENDENT_REVIEW.md`（R1）、`evidence/cherry_red3.log`、`cherry_green3.log`、`cherry_regress4.log`、`cherry_build3.log`、`bridge_red2.log`、`bridge_green2.log`、`bridge_regress2.log`
