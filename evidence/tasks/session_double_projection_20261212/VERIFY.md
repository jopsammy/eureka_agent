# 独立验证报告 — 左侧栏会话二重投影修复（2026-12-12）

- 验证角色：**独立验证叶**（异主体、对抗性、盲复核；不参与实现，不采信实现声明）。
- 被验对象：变更档 `.trae/documents/20261212_模块0_会话二重投影修复.md`；源码 `SessionService.ts` / `SessionMessageService.ts` / `EurekaAgentService.ts` / `workspaceSessionDirectory.ts`。
- 证据根：`test_reports/session_double_projection_20261212/`。
- 边界遵守：只改 `test_reports/.../**`、新增 1 个独立测试文件、追加 `cherry-write-surface.md` AZ 测试清单；未改产品源码一行、未写 `public/ modules/ .eureka/ current-note.md vitest.config.ts`、未 git commit；**未写 live DB**（仅 `Copy-Item` 只读复制 + `file:...?mode=ro`）；未重启/停止共享核(23336)/桥(8770)/用户实例；未按进程名 kill。

## 判决（一句话）

**PASS（程序级）**：A–E 全部通过（E 附 RSS 观测注记）；发现 1 个 LOW 级可观测性小问题 + 1 个理论边界残留，均不影响本 bug 修复正确性。**可进入人类重启后活测**（`out/main` 已由本次 E 重建并含修复，重启即可加载）。

---

## A. 静态审查（逐文件读实现代码）

**A1 bindKernelSessionMapping ↔ 旧 persistAgentSessionId 语义等价性 — PASS（附口径说明）**
`SessionService.ts:1078-1211`。逐项核对：
- holder 查询：`eq(agent_session_id, kernelId)`，命中且 `id !== sessionId` 方进入合并。
- 镜像判定：新 `isMirrorConfiguration`（`:127-137`，JSON.parse + `mirror===true`）**覆盖旧 `includes('"mirror":true')`**：对合法 JSON 的空白/键序为超集；对**畸形 JSON 字符串**旧实现会误判为镜像，新实现返回 false（fail-closed）——更安全，非回归。
- 重指 4 张外部表：`sessions.parent_session_id` → `session_messages` → `task_run_logs` → `channels`，随后 `DELETE sessions`（`:1123-1139`），与 data_0005 冻结顺序「先重指后删除」一致（见 `20260901_模块0_data0005迁移.md:86-89`）。
- 更新本行 `agent_session_id` + `source=COALESCE(source,'user')`（`:1150-1157`）；孤儿父锚自愈（`:1160-1168`）；`syncRootSessionToDirectory`（`:1170`）。
- 错误处理：非镜像 holder → `logger.error` + `return false`（不写不删，fail-closed，`:1112-1119`）；DB 异常 `throw`，交由调用方（persist try/catch / 安全包装）决定（`:1202-1210`）。
- **相对旧实现的唯一语义增量**（即本次修复本身）：合并镜像行后**补 tombstone 其目录行**（`:1145-1147`）+ 同 workspace 同 ks 其它目录行**防御收敛**（`:1172-1199`）。旧实现只 `syncRootSessionToDirectory(UI)` 不撤镜像目录行（变更档 §1 根因 4）。此为有意修复，非等价性破坏。
- 限制：仓库 `git log` 无任何提交（`fatal: branch main does not have any commits yet`），无法做旧源码逐字节 diff；等价性结论基于「旧语义文字描述 + 保留下来的旧注释块（`SessionMessageService.ts:596-607`）+ data_0005 冻结顺序」三方交叉。

**A2 目录防御收敛 SQL 谓词 — PASS**
`listAllLiveRootSessions(workspaceKey)` 内部 `WHERE workspace_key=? AND deleted=0`（`workspaceSessionDirectory.ts:402-415`）；bind 再过滤 `id !== sessionId && agent_session_id.trim()===kernelId`；`tombstoneRootSessions` 每条再带 `workspace_key=? AND id=?`（`:421-446`）。⇒ 严格限定本 workspace + 排除自身 + 同 ks。空 ks 行不匹配；他 workspace 行不可被 tombstone（谓词隔离）。未按 agent_id 限制：同 workspace 同 ks = 同一逻辑会话的重复投影，tombstone 正确（fork 有独立 ks，不受影响）。

**A3 repairWorkspaceDirectoryDuplicatesOnce — PASS**
`SessionService.ts:502-585`。
- 每进程每 workspace 一次：`directoryRepairedWorkspaces` 守卫（`:503-504`），在 `backfillWorkspaceDirectoryOnce` 末尾调用（`:487`）。
- 重复组保留规则与代码一致：本地非镜像 owner 在组 → owner（`:547`）；否则本地任意 owner 在组 → owner（`:548`）；否则 `created_at` 最早（`:549`）。与变更档「本地非镜像 > 本地任意 > created_at 最早」一致。
- orphan 规则与代码一致：`localIds.has(id)` 跳过（`:556`）；ks 无 owner → `keptRemote++` 保留（`:560-562`）；`!owner.isMirror && owner.id !== row.id` 才 tombstone（`:564`）。即「仅当 ks 归属本地**非镜像**行且 id 不同」。
- 保护：fork/历史镜像目录行 id 命中本地行（本地 mirror 有行、无 UI 行）→ 被 `:556` 跳过，且其 ks 唯一不入重复组 ⇒ 保留（T3 实证）。
- 幂等：第二次调用被 memo 短路；强制清 memo 重跑无新增 tombstone（T5 实证）。

**A4 EurekaAgentService 调用点 — PASS**
`createKernelSession`（`:1714-1720`）返回后**立即** `await bindKernelSessionMappingSafely(session.id, kernelSessionId)`（`:1728`），之后才 `emitChunk({type:'raw', rawValue:{type:'init'}})`（`:1735-1743`）。复用分支（`:2249-2260`）与新建分支都经同一 `return`，单一调用点覆盖两路。安全包装（`:1463-1480`）`try/catch` 只 warn 返回 false，不阻断。未触及 f34/f39/f29 既有区段；邻域回归全绿。
**注**：实现者单测仅覆盖安全包装的抛错语义（`kernelMirror.test.ts:273-284`），未覆盖 `invoke` 内真实调用序。我以**独立源码序守卫测试 T7** 补齐（读真实 `EurekaAgentService.ts` 断言 create→bind→init 顺序，见 B-T7）。

**A5 persistAgentSessionId 委托 — PASS（附 LOW 注记）**
`SessionMessageService.ts:651-661` 纯委托 `sessionService.bindKernelSessionMapping`，`agentSessionId` 空短路、`try/catch` 吞错不抛（回合不阻断）。三处调用点 `:337/:392/:448` 未改；`ensureSessionRowForAbortPersistence`（`:616-649`）未受影响。
- **LOW（新发现，仅日志）**：`bindKernelSessionMapping` 返回 `false`（非镜像 holder fail-closed）时 persist 仍打印 `debug('Persisted agent session id mapping')`，措辞与实际不符。仅 debug 级可观测性，无功能影响。

---

## B. 行为复现（独立用例，非实现者用例）

新增独立测试文件：`cherry-studio-v1.9/src/main/services/agents/services/__tests__/SessionService.doubleProjection.verify.test.ts`（与实现者文件不同名；已登记 `cherry-write-surface.md` AZ 行）。自建 drizzle→node:SQLite 契约 harness + 真实 libsql 临时 workspace 目录，**不导入实现者测试 helper**。

| 用例 | 断言 | 结果 |
|---|---|---|
| T1 出生先/bind 后 | bind 后本地仅 1 行；镜像目录行 `deleted=1`（`getRootSessionById`=null + 不在 live 列表）；UI 目录行 ks=核 id；`listSessions(workspaceKey)` 仅 1 条且 `name≠'eureka'`；`getSession(UI)` 返回 UI 行 | PASS |
| T2 bind 先/出生后 | `registerKernelMirrorSession` 返回 `created:false`、`cherryId=UI`；本地行数不变；list 仅 UI | PASS |
| T3 fork/历史镜像 | 本地 mirror 根行（无 UI 所有）经 backfill+repair 后目录 `deleted=0`、仍可见 | PASS |
| T4 跨实例远端 | 目录 id 不在本地、ks 不属于本地任何行 → repair 后保留 | PASS |
| T5 幂等（强制重跑） | 首轮 tombstone 陈旧 orphan；清 memo 后第二轮 live 集合不变（无新增 tombstone） | PASS |
| T6 非镜像 holder | bind 返回 false；本地 2 行不变；UI ks 仍空；holder 未删 | PASS |
| T7 首回合绑定调用序 | 真实源码 `createKernelSession` < `await bindKernelSessionMappingSafely` < `type:'init'`；包装含 `catch` + `return false` | PASS |
| T8 分页/总数 | `listRootSessions` total == rows.length，不含已 tombstone id | PASS |

运行：`python run_vitest.py <file> main <log> 240` → **8 passed (8)**（`log_verify_t1t8.txt`）。

**正式入口（F40 适配器，通道 A）**：
```
python test_reports/_harness/test_entry_adapter.py --script run_vitest.py \
  --script-arg <verify.test.ts> --script-arg main --script-arg <log> --script-arg 90 \
  --cwd cherry-studio-v1.9 --case-id session-double-projection-verify --mdlt-gate off \
  --case-timeout-s 120 --whole-timeout-s 120 --evidence-dir .../adapter_run2 --no-window
```
结果：`status=PASS, exit_code=0, child_rss_mb_max=575.9 (<1024), avail_mb_min=9960.5 (>6144), orphans=0`（`adapter_run2/summary.json` / `.../resources.json`）。
> 说明：实现者对其较大的 `sessionDirectory.test.ts` 报 BLOCKED(rss≈1215.6MB)；我这条更小的独立套件在本机实测 575.9MB，故适配器 PASS。两者不矛盾。

---

## C. 独立 dry-run（只读副本，复算修复规则）

输入：`Copy-Item` live `agents.db` 与 `.eureka/sessions.index.db`（**含 `-wal`/`-shm`**）到 `db_copies/`；脚本 `analyze_dryrun.py` 独立复算规则（不导入产品代码）。

**关键方法学注记**：目录 DB 处于 **WAL 模式**，`sessions.index.db-wal` 约 4.1MB 未 checkpoint。**只复制 `.db` 会漏掉 WAL**（首次复算 scanned=1271/dupGroups=9，与实现者 1276/12 不符）；**补齐 `-wal`+`-shm` 后完全复现 1276/12/12**（`diag.py`）。故实现者的 12/12 数字与「含 WAL 快照」一致，非错误。

复算结果（`dryrun_output.txt`）：
- `scanned(live) = 1276`；`dupGroups = 12`；`tombstone = 12`；`keptRemote = 0`。
- **误删本地非镜像行（UI 本地行）= 0**。
- **fork/历史镜像目录行 = 1213，被 tombstone = 0**。
- 12 组结构逐条核对：均为「真实名行 + `name='eureka'` 镜像行」；每组保留 UI 行、tombstone eureka 行。
- 12 条被 tombstone 行：其 ks 归属**均为本地非镜像行**（`isMirror=False, fromLocal=True`），且被删 id 均不在本地（陈旧 orphan）。
- 结论：**RESULT: OK**（误删 0、fork 保护 0）。

限制：C 为「规则等价复算」，非直接以真实函数跑 live 副本（真实函数行为已由 B 的 T1–T8 覆盖）。二者叠加构成完整证据。

---

## D. 回归

命令：逐文件 `python run_vitest.py <file> main <log> 240`（`fork singleFork` 串行）。

| 文件 | 结果 |
|---|---|
| `SessionService.test.ts` | 47 passed |
| `workspaceSessionDirectory.test.ts` | 22 passed |
| `SessionMessageService.persist.test.ts` | 3 passed |
| `EurekaAgentService.kernelMirror.test.ts` | 12 passed |
| `EurekaAgentService.kernelMirrorR17.test.ts` | 16 passed |
| `EurekaAgentService.kernelMirrorRetry.test.ts` | 4 passed |
| `SessionService.sessionDirectory.test.ts`（含实现者新增用例） | 23 passed / **1 failed（:15 既有）** |
| `SessionService.e62.test.ts` | 12 passed / **1 failed（:635 既有）** |
| `SessionService.e19.test.ts` | 4 passed / **1 failed（:361 既有）** |

新增/邻域「非既有」用例**全绿**（104 passed + sessionDirectory 新增 4 + e62 其余 12 + e19 其余 4）。

**3 个「改前既有失败」独立三值判断 — 均为「无关」**（读断言 + 错误栈 + 归因代码块）：
1. `sessionDirectory.test.ts:15`（`total` 期望 1 实得 2）：断言 `registerKernelMirrorSession`（根出生）**不写目录**；但 2026-12-10 起根 kernel-mirror 出生**有意写目录**（`SessionService.ts:1940-1953` `isRootBirth` 块，注释明标 2026-12-10）。**2026-12-12 改动未触及该块** → 无关。
2. `e62.test.ts:635`（`expected {...15} to be undefined`）：同因——根镜像出生写目录，`find(...)` 命中 → 无关（同一 2026-12-10 块）。
3. `e19.test.ts:361`（`ERR_SQLITE_ERROR SQL logic error`）：e19 自建 harness 的 `sessions` 表**缺 `workspace_key` 列**（`e19.test.ts:100-114`），而 `registerKernelMirrorSession` 自 2026-12-10 起 insert 该列（`SessionService.ts:1927`）→ 无关。
> 归因口径：无 git 提交基线可做「改前跑一遍」对比，故以「失败断言内容 + 触发该值的生产代码块（均内联标注 2026-12-10，且不在本 2026-12-12 变更清单内）」归因为**无关**；置信度高。

---

## E. 构建

`python build_runner.py`（node.exe 经 Python subprocess 调 `electron-vite build`，无窗，300s 时间墙，psutil 采样进程树 RSS + 系统 avail）：
- **RC = 0**，elapsed 19.54s。
- `out/main/index.js` 重建于 14:16:34，产物内含 `bindKernelSessionMapping` / `repairWorkspaceDirectoryDuplicatesOnce`（已 grep 确认）⇒ **修复已进入构建产物，重启即生效**。
- 观测：构建进程树 **峰值 RSS = 3755.5MB**（electron-vite/vite/rolldown 工具链固有，远超 1GB 测试运行器门）、**系统 avail 最低 6441.2MB（>6144 安全门）**，无系统风险。
- 结论：**PASS（RC=0）**；RSS 超 1GB「测试运行器门」如实记录（构建非测试装置，avail 未破安全门）。

---

## 新发现问题与严重度

| # | 问题 | 严重度 | 说明 |
|---|---|---|---|
| N1 | `persistAgentSessionId` 在 `bindKernelSessionMapping` 返回 false（非镜像 holder）时仍打 debug「Persisted…」 | LOW | 仅 debug 日志措辞，无功能影响。建议：委托后用返回布尔决定日志。 |
| N2 | repair 在「本地非镜像 owner 的目录行缺失 且 ≥2 个 eureka orphan 同 ks」时，keeper 退化为保留一个 orphan（`created_at` 最早） | LOW（理论） | 真实活跃库每组 UI 目录行恒在（backfill/sync 保证），不触发；且下次进程 repair 会自愈。非本修复引入。 |
| N3（口径） | `isMirrorConfiguration` 对畸形 JSON holder 比旧 `includes` 更严（fail-closed） | INFO | 更安全，非回归。 |

未发现 HIGH 级新问题；无「绕过/漏检/误删」证据。

---

## 是否可进入人类重启后活测 —— **可以**

前置：`out/main` 已由 E 重建（14:16:34，含修复）。**须重启用户 Cherry 实例**以加载新主进程代码（未由我重启，遵守边界）。

**验收步骤（人类）**：
1. 重启 Cherry / Eureka 用户实例（只由人类自行或按自身 PID 树重启；本报告未做）。
2. **新会话无二重投影**：左侧栏新建会话并发送首条消息 → 仅出现 **1 条**该会话，**不再**多出 `name='eureka'` 的另一条；点击可正常加载，内容与新会话一致（不复现「无法加载 / 内容一模一样」）。
3. **存量污染自愈**：重启后首次打开目标 workspace（如 `d:/eureka_agent`）列表时，repair 触发；原 12 组「真实名 + eureka」重复应消失（左侧该类 eureka 行从 12 → 0）。
4. **DB 核对（可选）**：`agents.db` 本地会话行数不变；目标 workspace 目录 `root_sessions` 中 `deleted=1` 增加 12；无两条活行共享同一 `agent_session_id`。
5. 回归观感：fork/历史会话仍可见；治理/委派子会话仍不在根侧栏。

---

## 证据清单（`test_reports/session_double_projection_20261212/`）

- `VERIFY.md`（本报告）
- `log_verify_t1t8.txt`（T1–T8 8 passed）
- `adapter_run2/summary.json`、`adapter_run2/session-double-projection-verify/resources.json`（F40 适配器 PASS，child RSS 575.9MB）
- `adapt_arg` 首次尝试记录：`adapter_run/`（pre-spawn approval gate，非产品结论，仅留痕）
- `analysis`: `analyze_dryrun.py` + `dryrun_output.txt`；`diag.py` + `diag_output.txt`（WAL 对照）
- `db_copies/`（带 WAL/SHM 的只读副本）
- `log_reg_*.txt`（9 个回归文件）
- `log_build.txt`（构建 RC=0 + RSS/avail 采样 + SUMMARY）
- `run_vitest.py` / `build_runner.py` / `summary_counts.py`（复算工具）
- 独立测试文件：`cherry-studio-v1.9/src/main/services/agents/services/__tests__/SessionService.doubleProjection.verify.test.ts`

---

# 二次复核 · 最终版（2026-12-12，repair 跨实例收紧 + out/ 重建）

> 本轮不沿用上一轮结论，对**最终版源码**重新独立验证。角色：独立验证叶。

## 最终判决

**PASS（程序级）**：1–5 全通过；收紧规则实现与声称一致，**未引入误删本地非镜像行 / 远端行 / fork 行**；唯一既有 failed（`sessionDirectory:15`）经复核仍为「无关」。**可进入人类重启后活测**（`out/main` 已含最终符号，重启即生效）。

## 1. 静态（最终 `repairWorkspaceDirectoryDuplicatesOnce` = `SessionService.ts:508-599`）— PASS

逐条比对声称：
- **收敛门槛**：`owner=ksOwner.get(ks)`；`if (!owner || owner.isMirror || !ids.has(owner.id)) continue`（`:554-556`）⇒ **仅当组内存在本地非镜像所有者才收敛，否则整组不动**。一致。
- **keeper=本地非镜像行**：`const keeper = owner.id`（`:558`）。一致。
- **loser 仅 tombstone 本地镜像行**：`if (localIds.has(row.id) && idIsMirror.get(row.id) === true) tombstones.add(row.id)`（`:561-562`）⇒ 远端 loser / 本地非镜像 loser 均**不在此步删除**。一致。
- **orphan 规则未放宽**：`if (!localIds.has) ... if (!owner) keptRemote++; else if (!owner.isMirror && owner.id !== row.id) tombstone`（`:568-578`），与上一轮逐字相同。一致。
- **每 workspace 一次守卫仍在且可复位**：`directoryRepairedWorkspaces`（`:299`）has/add 守卫（`:509-510`）；测试经 cast `delete(key)` 复位（V5/S3 实证）。
- **本地非镜像行不可被误删**：dup 步只删 `idIsMirror===true`；orphan 步对 `localIds.has(id)` 直接 `continue`。⇒ 两条路径都不会删本地非镜像行（V2/V3/dry-run 误删=0 实证）。
- **`bindKernelSessionMapping` 未被本次改动影响**：`SessionService.ts:1092-1219` 与上轮逐行一致（holder/镜像合并/4 表重指/COALESCE/孤儿自愈/sync/防御收敛均未变；文件仅因 repair 增 14 行而整体位移）。
  - **INFO 残留**：bind 的「防御性目录收敛」（`:1186-1213`）仍是**无条件** tombstone 同 workspace 同 ks 的其它目录行（不含「本地非镜像所有者」收紧）。属 bind 定向绑定语义（该 ks 的唯一权威绑定就是本 UI 行），且**本次未要求改**；跨实例极端复用同核 id 时理论可 tombstone 他实例行。低概率，非本轮回归，登记为 INFO。

## 2. 行为（独立用例，追加于我的验证文件）— PASS

在 `SessionService.doubleProjection.verify.test.ts` 追加 **V1–V5**（不引用实现者 S1–S3），全文件 **13 passed**（T1–T8 + V1–V5）`log_verify_v2_final.txt`：

| 用例 | 断言 | 结果 |
|---|---|---|
| V1 `[本地镜像, 远端同 ks]` | **RED 反事实**：旧规则等价实现 `oldRuleTombstones` 会对该 fixture 产出含 `session_remote_ui` 的删除集（证明旧规则误删远端）；**GREEN**：真实 repair 后两条都保留 | PASS（RED+GREEN 均成立） |
| V2 `[本地 UI(非镜像), 远端同 ks]` | 远端经 orphan 规则 tombstone、本地 UI 保留 | PASS |
| V3 `[本地 UI, 本地镜像]` | 保 UI、tombstone 本地镜像 loser | PASS |
| V4 fork（本地镜像无 UI owner） | 唯一 ks、无 owner → 保留 | PASS |
| V5 跨实例用例二次 repair | 清守卫强制重跑，live 集合不变（不复活/不拉锯） | PASS |
| T1–T8 回归 | 同上一轮 | 13 内全绿 |

**正式入口（F40 适配器）**：`adapter_final/summary.json` → `PASS, exit_code=0, child_rss_mb_max=569.0 (<1024), avail_mb_min=9750.2 (>6144), blocked_reason=null`；vitest 13 passed。

## 3. dry-run（最终规则，独立新副本含 WAL/SHM）— PASS

新副本 `db_copies_v2/`（`agents.db` + `.eureka/sessions.index.db` **含 `-wal`(4.1MB)/`-shm`**，只读 `file:?mode=ro`）；脚本 `analyze_dryrun_final.py`（不导入产品码）：
```
scanned=1276  dupGroups=12  convergedGroups=12  tombstone=12  keptRemote=0
fork/history mirror dir rows: kept=1213  tombstoned=0
误删本地非镜像行=[]  误删远端(无本地 owner)=[]
```
- 12 组均 `converged=True`（owner 为本地非镜像 UI 行、在组内），成员 = 真实名行 + `eureka` 行。
- **12 条被 tombstone 全部 `inLocal=False`（orphan 陈旧指针），ks 归属均为本地非镜像行**（`dryrun_final_output.txt` 明细）。
- 关键语义校验：dup 步 `convergedGroups=12` 但**未删任何远端 loser**（loser 非本地镜像 → 不进 tombstone）；12 条实际由 **orphan 规则**删除 —— 正是「loser 仅删本地镜像、远端交给 orphan」的设计，与被删 12 条「均为 orphan」一致。
- 无任何远端行 / fork/历史行被删；无本地非镜像行被删。**RESULT: OK**。
- 方法学：再次确认必须含 `-wal` 才得 1276/12（仅 `.db` 会得 1271/9）。

## 4. 构建产物 — PASS

- 复核实现者构建：`out/main/index.js` 观测 mtime **14:22:56**（晚于我上轮 14:16 build，即收紧后重建）。
- **我另行独立重建**（`build_runner.py`，node via Python subprocess）：**RC=0**，19.31s，peak RSS 3526.2MB，avail min 6507.8MB（>` (6144)）；`out/main/index.js` mtime 更新为 **14:26:50**。
- 产物符号（grep `out/main/index.js`）：`bindKernelSessionMapping`=13、`repairWorkspaceDirectoryDuplicatesOnce`=2、`duplicate repair`（日志串）=2、**`convergedGroups`=3（最终版新字段，排除旧版产物）**。证据：`log_build.txt`（本轮 RC/SUMMARY）、`log_build_round1.txt`（上轮留存）。

## 5. 回归（最终源码）— PASS（除唯一既有 failed）

| 文件 | 结果 |
|---|---|
| `SessionService.sessionDirectory.test.ts`（含实现者新 S1–S3 + 我已登记文件） | **26 passed / 1 failed（:15 既有）**（27） |
| `SessionMessageService.persist.test.ts` | 3 passed |
| `EurekaAgentService.kernelMirror.test.ts` | 12 passed |
| `EurekaAgentService.kernelMirrorR17.test.ts` | 16 passed |
| `EurekaAgentService.kernelMirrorRetry.test.ts` | 4 passed |
| 我的独立验证文件 | 13 passed |

**唯一 failed = `sessionDirectory.test.ts:15`「registerChildSession / registerKernelMirrorSession：目录不存在对应 id、行数不增加」→ `expected 2 to be 1`。三值判定：无关。** 归因不变：根 kernel-mirror 出生自 2026-12-10 起**有意写目录**（`SessionService.ts` `isRootBirth` 块，非本 2026-12-12 收紧范围）；该用例只调 `registerChildSession`/`registerKernelMirrorSession` + 直接 `listRootSessions`，**不触发 repair**，计数 2=父行+根镜像行。S1/S2/S3 全绿。复跑证据 `log_final_SessionService.sessionDirectory.txt`。

## 新发现（本轮）

| # | 内容 | 严重度 |
|---|---|---|
| F1 | bind「防御性目录收敛」仍为无条件同 ks tombstone（未套用本轮「本地非镜像所有者」收紧），跨实例极端复用同核 id 时理论可删他实例行 | INFO（非本轮回归，bind 为定向权威绑定；本轮不要求改） |
| F2 | 上轮 N1/N2 未变（persist 对 fail-closed 仍打 debug「Persisted…」；repair 极端 owner-目录行缺失下理论上退保留 1 orphan） | LOW（仅日志 / 理论，活跃库不触发） |

无不影响判决的新 HIGH 级问题。

## 可否人类重启活测 — 可以（同上一轮验收步骤，`out/main` 已含最终版）

重启 Cherry 加载新 `out/main`（本报告未重启）→ ①新建会话发首条仅 1 条、无多余 `eureka`、点击内容一致；②首开目标 workspace 列表触发 repair → 原 12 组 eureka 重复消失；③（可选）目录 `deleted=1` +12、无两活行同 ks；④fork/历史/治理子会话可见性不变。

## 本轮新增证据

- `log_verify_v2_final.txt`（13 passed）；`adapter_final/`（F40 PASS，RSS 569MB）
- `dryrun_final_output.txt`（1276/12/12、fork 0 误删、orphan 明细）；`analyze_dryrun_final.py`；`db_copies_v2/`
- `log_build.txt`（本轮独立 RC=0）、`log_build_round1.txt`（上轮留存）
- `log_final_*.txt`（5 个回归文件）
