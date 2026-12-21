# f29 · WP8 / FC8 · G1 索引投影静态核对报告（2026-11-10）

> **叶身份**：S5 残余机器面 lane / 「f29 WP8 索引投影静态核对」叶（只读静态，不跑 live、不起 dev）。
> **写面**：仅 `test_reports/f29/wp8_static_20261110/**`。**未写** `.trae/specs/f29-runtime-config/**`（四锚 / ledger）、`current-note.md`、`public/**`、`.eureka/**`（含 `sessions.index.jsonl`，只读）、rules、产品码、cherry、核、F701 / F34 任何路径。
> **未执行项一律写 `—`；本报告不写任何 PASS 作为 FC8 / WP8 / CP2 / f29 闭合证据。**

> **四锚已读: spec.md / topology.md / tasks.md / checklist.md**
> 路径：`D:\eureka_agent\.trae\specs\f29-runtime-config\{spec.md,topology.md,tasks.md,checklist.md}` + 同目录 `note.md`；读取日期 = **2026-11-10**（当日原文全文读取）。同读输入：`ledger/f04_impl_brief.md`、`ledger/F04_REUSE_ANALYSIS.md`、`ledger/f29_wp0_wp8_brief.md`。

---

## 〇、首屏结论

| 项 | 本叶结论 | 依据 |
|---|---|---|
| G1=A 三个 append 写点 | **静态核对成立（符号 + 调用点齐备）** | `SessionService.ts:728 / 857 / 977 / 1212`；`workspaceSessionIndex.ts:149` |
| append-only（无整表重建） | **静态成立** | 两文件均无 `writeFileSync` / `truncateSync` / `createWriteStream`；写侧唯一落盘 = `fs.appendFileSync`（`workspaceSessionIndex.ts:122`） |
| 幂等去重 | **静态成立（进程内）**，跨进程有已知边界 | `appendWorkspaceSessionIndexIfChanged`（:149-160）+ 语义等价比较（:163-177，忽略 `updated_at` / `instanceTag`） |
| 索引基线（只读复算） | raw **29034** / folded **28092** / 未命名 **1211** / parent 非空 **1373** / 重复 id **586** / 字段缺失 **0** | `index_baseline.json` |
| 通道 A（静态） | **PASS（本叶静态判据）** green 22/22 + red 10/10 | `channelA_green.json` / `channelA_red.json` / `f40_summary.json` |
| 通道 B（live 三轨迹 + 索引对账） | **未执行 = `—`（当前不可判定）** | 本叶禁 live |
| WP8 / FC8 三值 | **`未闭合`**（live 缺口；本叶不改三值） | — |
| 依赖阻塞（当前） | **无硬阻塞**（TK-1 已授权；TK-10 / TK-3 对零核路径**不需要**；f25 骨架不构成阻塞） | §四 |
| 新发现（静态观察，非红/绿判定） | legacy 行不回填 / 降级名堆叠 / 跨进程幂等边界 | §七 |

---

## 一、G1=A 索引投影实现核对（代码符号 + 调用点）

源码：`cherry-studio-v1.9/src/main/services/agents/services/SessionService.ts`（1314 行）、`.../workspaceSessionIndex.ts`（233 行）。
符号与行号由脚本**动态定位**（非硬编码），完整机器可读版见 `source_symbols.json`。

### 1.1 命名/父子/出生 三类写点

| # | 语义 | 触发函数 | 调用点 | 写入 symbol | 判据要点 |
|---|---|---|---|---|---|
| 1 | **改名 append** | `updateSession` | `SessionService.ts:690-691`（`nameChanged` 判定）→ `:727-741`（分支体）→ **`:728`** | `appendWorkspaceSessionIndexIfChanged` | 守卫 `!workspaceMoved && nameChanged && newWorkspaceKey && result`；`nameChanged = updates.name !== undefined && (updates.name ?? '') !== (existing.name ?? '')` |
| 2a | **子会话父子 append（新插）** | `registerChildSession` | `:976-990`，**`:977`** | `appendWorkspaceSessionIndexIfChanged` | 行内含 `parent_session_id: parentSessionId`；仓键 = 父行 `workspace_key` ?? 父 `accessible_paths` 归一化（`:902-904`） |
| 2b | **子会话父子 append（幂等命中补锚 heal）** | `registerChildSession` | `:818-877`，**`:857`** | `appendWorkspaceSessionIndexIfChanged` | 仅当既有行 `parent_session_id === null` 时 UPDATE 补锚 + 正名，并回写索引（`:818`） |
| 3 | **核镜像出生 append** | `registerKernelMirrorSession` | `:1207-1225`，**`:1212`** | `appendWorkspaceSessionIndexIfChanged` | 行内含 `parent_session_id: parent?.id ?? null`；覆盖冷启动差集回填 / task 子会话零登记 |
| 4 | （既有，非本批新增）创建投影 | `createSession` | `:365`（`workspaceKey` 非空） | `appendWorkspaceSessionIndex` | 原有写者 |
| 5 | （既有）搬仓投影 | `updateSession` | `:697`（旧仓 tombstone）/ `:707`（新仓 append） | `tombstoneWorkspaceSessionIndex` / `appendWorkspaceSessionIndex` | 原有写者 |

调用点集合核对（脚本输出）：`appendWorkspaceSessionIndexIfChanged` 的 4 处调用，其最近外层方法 = `{updateSession, registerChildSession, registerKernelMirrorSession}` —— **任务所指「改名 / 子会话父子 / 核镜像出生」三类点全部命中**（子会话含 heal + 新插两处）。

### 1.2 append-only 与幂等去重

| 判据 | 结果 | 证据 |
|---|---|---|
| 唯一落盘动作为追加 | 成立 | `workspaceSessionIndex.ts:118-131` `appendLine` → `fs.appendFileSync`（:122） |
| 无整表重建 / 覆盖写 | 成立 | `workspaceSessionIndex.ts` 与 `SessionService.ts` 内 `writeFileSync` / `truncateSync` / `createWriteStream` / `fs.truncate` **全部 0 命中**（脚本 S4/S5） |
| 「未变不写」 | 成立 | `appendWorkspaceSessionIndexIfChanged`：`prev && isIndexRowSemanticallyEqual(prev,row) → return false`（:149-160） |
| 语义等价仅比内容字段 | 成立 | `isIndexRowSemanticallyEqual`（:163-177）比较 `id / agent_id / agent_type / name / model / source / parent_session_id / workspace_key / accessible_paths`；**不含** `updated_at` / `instanceTag` |
| 追加后缓存同步 | 成立 | `appendLine` 末尾 `foldRowInto(foldedRowsOf(...), row)`（:123） |
| 失败容忍（投影不阻断主流程） | 成立 | append 失败仅 `logger.warn("... projection drift tolerated, DB is truth")`（:125-129），不上抛 |

> **一处需显式澄清（避免误判为违规）**：`EurekaAgentService.ts:1507` 存在 `fs.writeFileSync`，但写的是 **kernel provider 配置文件**（`configPath`），与 `sessions.index.jsonl` 无关。本叶已就地核对（上下文 = `EurekaAgentService` provider sync），**不属索引写面**。

### 1.3 静态边界（诚实边界，非缺陷判定）

1. **幂等仅进程内**：`foldedCache` 惰性读一次入内存（`workspaceSessionIndex.ts:79-115`），此后不再重读文件。多实例并发写同一 jsonl 时「语义未变不写」只在单进程成立；跨进程仍是各自 append（源码注释 :19-22 已登记「无跨进程原子保证」）。基线的 `rows_over_unique = 940` 与此形态一致（见 §二）。
2. **legacy 行不回填**：`registerKernelMirrorSession` 幂等命中即早退（`:1041-1043`），不再 append；`registerChildSession` 的 heal 只在 `parent_session_id === null` 时回写。⇒ **F-04 之前已存在、且此后未改名/未搬仓/未补锚的行，其索引旧名不会被自动纠正**。这与折叠态仍余 1211 条「未命名」直接相关（§七 F-1）。

---

## 二、`.eureka/sessions.index.jsonl` 只读基线复算

- 文件：`D:\eureka_agent\.eureka\sessions.index.jsonl`（**只读**，本叶未写）
- 大小 **11,214,833 B**；mtime **2026-11-10T13:17:49**；扫描时点 **2026-11-10**（脚本 `scanned_at_iso`）
- 完整数据：`index_baseline.json`；复算命令见 §六

| 指标 | 值 | 说明 |
|---|---|---|
| raw_lines | **29034** | 物理行（无空行 / malformed **0**） |
| unique_ids | **28094** | 按 `id` 去重 |
| folded_alive | **28092** | last-wins 折叠 + 剔除 `deleted:true` 后 |
| deleted_folded | **2** | 墓碑生效行 |
| dup_id_count / max_rows_per_id | **586 / 4** | 物理行重复的 id 数 / 单 id 最大行数 |
| rows_over_unique | **940** | raw − unique（追加多版本行） |
| raw 名字 = `未命名` | **1474** | 物理行口径 |
| **folded 名字 = `未命名`** | **1211** | 折叠后口径 |
| folded 名字为空 | **0** | — |
| **folded `parent_session_id` 非空** | **1373** | delegation 1363 / governance 10 |
| 字段完整性 | **缺失 0 行** | 11 个必需字段（`id/agent_id/agent_type/name/accessible_paths/model/source/parent_session_id/created_at/updated_at/workspace_key`）全在 |
| workspace_key | **1 个** = `d:/eureka_agent` | 该文件为工程根单仓索引 |
| source 分布 | delegation 14569 / user 11742 / governance 1781 | agent_type 全为 `eureka` |
| 名字形态（折叠） | `New session - *` 2647 / `Child session - *` 64 / 含 `subagent` 13345 / 治理族后缀 1 | — |
| created_at ≥ 2026-11-09 | **19146 + 7653（11-10）** | 11-09 与 11-10 两日占绝大多数 → 索引处于**活跃回填/新增**状态 |

### 2.1 与 `F04_REUSE_ANALYSIS` 基线对账

| 指标 | F04_REUSE 基线（2026-11-08 静态） | 本叶复算（2026-11-10） | 差 |
|---|---|---|---|
| raw | 1163 | **29034** | +27871 |
| folded | 1159 | **28092** | +26933 |
| `未命名`（折叠） | 961 | **1211** | +250 |
| `parent_session_id` 非空 | **0** | **1373** | **+1373** |

**判读**：`parent` 从 0 → 1373 是 G1 三类点落地后的**可观测静态迹象**（父子链首次进入索引投影）；raw 体量激增与 `created_at` 集中在 11-09/11-10 一致，指向**冷启动差集回填 / 新登记批量进入索引**（`registerKernelMirrorSession` 出生 append 的覆盖效果）。
**但**：本叶**只做静态计数**，不据此判「命名打通通过」——① 未验每行 DB↔索引语义一致；② 未跑 live 三轨迹；③ `未命名` 仍有 1211 条（其中一部分是 user 会话默认名，不代表命名失败）。

### 2.2 「索引是投影、DB 是真相」口径

源码注释已原位声明：`workspaceSessionIndex.ts:23`「**索引是投影不是真相源**：写侧失败 warn 留痕、不阻断主流程（本地 DB 为权威）」；`:8-16` 定义 last-wins / deleted 剔除 / 半行跳过；`:214-228` 远端行只在「本地无行」时对外（`excludeLocalIds` 命中即本地 DB 权威）。读侧亦如此：`listRemoteWorkspaceSessions(workspaceKey, localIds)` 仅合并*远端*行（`F04_REUSE_ANALYSIS.md §1.3` 引 `SessionService.ts:455-457`）。

⇒ 因此：**索引计数变化 ≠ 命名能力通过**；FC8 的「索引 `name` 自动填充」应理解为**投影收敛**，其正确性判据仍是「DB 行 name 正确 + 投影最终收敛」，而不是「索引零未命名」。历史遗留行的回填范围属**人类口径项**（§五 human-3）。

---

## 三、依赖项逐条核对（f25 骨架 / TK-10 / TK-3 / TK-1）

| 依赖 | 与 WP8 的关系 | 当前状态 | 依据 |
|---|---|---|---|
| **f25 骨架** | WP8 向 `.eureka` 的唯一写入 = `sessions.index.jsonl`（文件已存在）；`.eureka/config/**` 属 f29 写面 | **满足 / 不构成阻塞**（实体存在，无待建目录） | `.eureka/` 现有 15 项（含 `specs/_template`、`rules`、`agents`、`config` 9 文件）；`ledger/s_c4_package.md`：「WP8 不是被 f25 骨架卡住…`sessions.index.jsonl` 已存在」 |
| **TK-1**（cherry 写面令牌） | G1 需改 cherry **主进程** | **已满足**（2026-11-09 人类授权，`cherry-write-surface.md` **P 组**逐文件列名） | P 组覆盖 `SessionService.ts` / `workspaceSessionIndex.ts` / `EurekaAgentService.ts`（仅 `handleSubagentStart` 登记区段）/ `sessionNaming.ts` / `useTopic.ts` / `messageThunk.ts` / `ApiService.ts` + 三个测试文件 |
| **TK-10**（核 title 令牌） | 仅「路线 B：核侧给子会话自动命名」需要 | **不需要**（未取得，但不阻塞） | F-04 裁 G1=A = 主进程补投影，`opencode/**` 零改动；`f29_wp0_wp8_brief §三 3.1` 路线 A 推荐 |
| **TK-3**（U0 title 区段令牌） | 仅「U0 侧自动补名」需要 | **不需要**（未取得，但不阻塞） | G3 命名发生在机械登记层（`registerChildSession`），不经模型/U0；`f04_impl_brief §三` |
| （附）**V2 / FC0** | 零核路径不需要 V2 才能执行 WP8 | **`未闭合`**（欠账，非本叶阻塞） | `f29_wp0_wp8_brief §1.1` P1；`checklist §三 CP0b` |

**结论**：按 F-04 裁决后的实际形态（G1=A 零核），WP8 的**代码写面依赖已全部满足**；剩余唯一未满足项是 **live 通道 B**（装置/资源窗口），不是授权阻塞。
**若**后续改走路线 B（核侧子会话自动命名）或加 U0 自动补名 ⇒ **TK-10 / TK-3 未取得 → 必须标 `BLOCKED`**，不得硬跑。

---

## 四、WP8 / FC8 静态证据矩阵

### 4.1 已做静态项（可复算）

| ID | 静态判据 | 结果 | 证据 / 复算 |
|---|---|---|---|
| S1–S3 | `appendWorkspaceSessionIndexIfChanged` / `appendWorkspaceSessionIndex` 导出；`appendLine` 用 `fs.appendFileSync` | 成立 | `source_symbols.json`；`channelA_green.json` |
| S4–S5 | 两文件无 `writeFileSync` / `truncateSync` / `createWriteStream` / `fs.truncate` | 成立（[] 命中） | 同上 |
| S6–S8 | IfChanged 语义等价比较、未变返回 false、忽略 `updated_at`/`instanceTag`、比较 name+parent | 成立 | `workspaceSessionIndex.ts:149-177` |
| S9–S10 | SessionService 导入三符号；改名投影守卫 `!workspaceMoved && nameChanged && newWorkspaceKey` | 成立 | `SessionService.ts:29-34, 690-691, 727` |
| S11–S14 | 三类写点外层函数命中（updateSession / registerChildSession / registerKernelMirrorSession）+ 出生行携带 parent + createSession 既有写点 | 成立 | `source_symbols.json.session_service.append_ifchanged_calls` |
| I1–I8 | 索引行数恒等 / 折叠恒等 / 字段完整 / 名字非空 / parent 链存在 / 单仓 / 非全量 parent / 11-09 后有新增 | 成立 | `index_baseline.json` |
| — | 通道 A 统计 | **green 22/22、red 10/10（`not_raised=[]`）** | `channelA_green.json` / `channelA_red.json` / `f40_summary.json` |

复算命令（**唯一入口**，F40 适配器；已实际执行并留证）：

```powershell
$env:PYTHONIOENCODING='utf-8'
python "D:\eureka_agent\test_reports\_harness\test_entry_adapter.py" `
  --script "D:\eureka_agent\test_reports\f29\wp8_static_20261110\check_wp8_g1_static.py" `
  --script-arg --mode --script-arg green `
  --script-arg --json-out --script-arg "D:\eureka_agent\test_reports\f29\wp8_static_20261110\channelA_green.json" `
  --script-arg --baseline-out --script-arg "D:\eureka_agent\test_reports\f29\wp8_static_20261110\index_baseline.json" `
  --script-arg --symbols-out --script-arg "D:\eureka_agent\test_reports\f29\wp8_static_20261110\source_symbols.json" `
  --script "D:\eureka_agent\test_reports\f29\wp8_static_20261110\check_wp8_g1_static.py" `
  --script-arg --mode --script-arg red `
  --script-arg --json-out --script-arg "D:\eureka_agent\test_reports\f29\wp8_static_20261110\channelA_red.json" `
  --case-id green --case-id red --case-timeout-s 120 --whole-timeout-s 120 `
  --evidence-dir "D:\eureka_agent\test_reports\f29\wp8_static_20261110\f40_run_b" `
  --json-out "D:\eureka_agent\test_reports\f29\wp8_static_20261110\f40_summary.json"
```

### 4.2 需 live 项（本叶未执行 = `—`，需资源窗口）

| ID | 项 | 判据（机判） | 前置（只读探测，2026-11-10） |
|---|---|---|---|
| L1 | 轨迹 1：主会话自动命名 | 核 `GET /session/:id.title` 非「未命名」/ 非默认名；cherry 列表显示名一致 | offset45 端口 5218 / 9378 / 23378 = **FREE**；需起 dev + 真实模型回合 → 现为 `—` |
| L2 | 轨迹 2：`task` 子会话命名 | 子会话名含任务描述（或 `父: 任务` 形态）；核 title 与 cherry 显示一致 | 同上 |
| L3 | 轨迹 3：≥3 层深嵌套命名 | 每层有可辨识名；集群树节点可读 | 同上 |
| L4 | 索引对账 | 三轨迹各自在折叠态出现新行且 `name` = 期望名、`parent_session_id` 有值；无重复生效行；无整表重建 | 需 live 后读索引（本叶只读快照） |
| L5 | 失败降级 | 断网/无 key → 会话仍创建 + 兜底名 + 降级登记（不阻塞） | 需可控故障注入，单案 ≤120s |
| L6 | live 红先证 R1–R8 | 坏命名 / 超长 / 子会话无冒号 / 阻塞 / 整表重建 / 未回填 / 重复行 / 缺父子 逐条能红 | 设计见 `f29_wp0_wp8_brief §5.2`（未执行） |

> 本叶对共享面只做**只读端口探测**：4096 LISTEN owner=19804、8770 owner=3084、23333 owner=27772（2026-11-10 时点）。**未连接、未重启、未替换**。

### 4.3 需人类项

| ID | 事项 | 为什么需要人类 | 建议 |
|---|---|---|---|
| H1 | **FC8「索引 name 自动填充」的历史范围** | 现状可保证「新登记 / 改名 / 补锚」收敛，但**不回填 F-04 之前的历史行**（当前折叠仍 1211 条 `未命名`）。是否要求一次性历史回填属产品口径 | 二选一：A 仅新行为准（现状）；B 追加一次性回填批（需新写面/脚本通道） |
| H2 | **F-WP8-1（零核 vs 改核）逐字留痕** | 静态证据支持「零核」，F-04 G1=A 已按零核落地，但未见逐字「F-WP8-1=A」裁决行 | 一次性确认即可（否则后续 review 会重复追问 TK-10） |
| H3 | **降级名堆叠是否允许**（§七 F-2） | `未命名: 子任务 1: 子任务 1` 类形态疑似 live 痕迹；本叶非 live 执行方，无法归因 | 若确认存在，须由 live 叶按 WP9 纪律判（本叶不判红/绿） |

---

## 五、红先证 / 器械自检 / 测试缺陷登记

### 5.1 红先证（两跑制）

- **RED**：10 条反事实断言（parent=0 / 未命名=0 / `writeFileSync` 存在 / 无 IfChanged 导出 / raw=folded+1 / `updated_at` 入等价比较 / 无镜像写点 / governance 占绝对多数 / `truncateSync` 存在 / 全量 parent），**10/10 全部抛 `AssertionError`**（`channelA_red.json.not_raised = []`）。
- **GREEN**：同一套事实断言 22/22 成立（S1–S14 + I1–I8）。
- 结论：判据**非恒真**（能红能绿），脚本未用「恒真断言」凑绿。

### 5.2 器械自检（观测动作确实发生）

| 观测类型 | 自检 | 结果 |
|---|---|---|
| 文件读取（源码） | 匹配到的符号行号均 > 0，且符号名与源码字面一致（`workspaceSessionIndex.ts:149` / `SessionService.ts:690-691`） | 成立 |
| 索引读取 | `raw_lines=29034`（≫0）、`malformed=0`、`folded_alive=28092`、字段缺失 0 | 成立 |
| 判据区分力 | RED 10/10 `AssertionError` | 成立 |
| 进程/资源 | 适配器 `avail_mb_min=16879.3`（≥6144）、`adapter_rss_max=27.3MB` / `child_rss_max=80.9MB`（≤1024）、`orphans=[]` | 成立 |
| 窗口 | `no_window=true`（无可见窗） | 成立 |

### 5.3 测试缺陷登记（D-T 分类）

| ID | 类别 | 现象 | 处置 |
|---|---|---|---|
| D-T1 | **D-T2 器械缺陷** | 首跑 green `rc=1`：检查项 S4 误用键名 `wsi["workspace_session_index"]` → `KeyError`（判据代码缺陷，非产品红） | 就地修正为 `symbols["forbidden_writes"]["workspace_session_index"]`；重跑 PASS。证据：`f40_run/green/stdout.log`（失败）+ `f40_run_b/green/stdout.log`（通过） |
| D-T2 | **D-T3 环境/参数缺陷** | 首跑整轮被 preflight 拒绝：`whole_timeout_s=300s>120s requires --approved-overrun`（exit 2，未 spawn） | 改用 `whole=120s`（同时满足「脚本 ≤120s / 整轮 ≤300s」的收紧口径）复跑；证据 `f40_summary.json` |

> 两处均**未**被写成产品红/绿；单次运行 wall 均 < 2s，无无界循环，无窗口。

---

## 六、实际 wall 与资源

| 项 | 值 |
|---|---|
| 脚本代码级墙 | `--max-seconds 100s`（watchdog 线程 + 分阶段 `monotonic` 检查；超时 `os._exit(124)`） |
| 适配器 case 墙 / 整轮墙 | 120s / 120s（`stall=30s`、`step=30s`） |
| green case `wall_actual` | **1.061s** |
| red case `wall_actual` | **1.062s** |
| `wall_actual_total` | **2.143s** |
| 脚本自报 wall | green 0.643s / red 0.693s（含索引 11.2MB 单趟扫描） |
| 资源 | avail 前 16964.8MB / 最低 16879.3MB；无 orphan；`exit_code=0` |

---

## 七、静态发现（观察项，不构成红/绿判定）

| ID | 观察 | 证据 | 影响 / 处置 |
|---|---|---|---|
| **F-1** | **legacy 行不回填**：镜像幂等命中即早退、heal 仅补缺锚 ⇒ F-04 前的历史行若未改名/未搬仓/未补锚，索引旧名不被纠正 | `SessionService.ts:1041-1043`、`:818`；折叠 `未命名` 1211 | 与 FC8 原文「`name:未命名` 被自动填充」的范围口径相关 → **H1 人类项**；不是 append-only 缺陷 |
| **F-2** | **降级名堆叠**：3016 条折叠行名字含 ≥2 个冒号；433 条含「子任务」；示例 `session_1794232524594_1e22mhixh` 4 行依次为 `未命名` → `未命名: 子任务 1` → `未命名: 子任务 1: 子任务 1` → `未命名: 子任务 1: : 子任务 1`（`instanceTag=dev-45`，updated_at 2026-11-09T13:55Z–13:56Z） | `index_baseline.json`（`name_colon_ge2` / `name_fallback_subtask` / `top_dup_ids`） | 疑似 live 命名链降级痕迹（append-only 行为本身正确：每次名字变化各追加一行）。**本叶未跑 live ⇒ 归因 `UNDECIDABLE`**，不判产品红；建议 live 叶按 WP9 纪律核 |
| **F-3** | **跨进程幂等边界**：`foldedCache` 每进程惰性读一次；多实例并发时「未变不写」不跨进程 | `workspaceSessionIndex.ts:19-22, 79-115` | 与源码已登记边界一致；表现为 `rows_over_unique=940` / `dup_id_count=586`（物理行虚增，折叠后仍 1 行）。属既定设计取舍 |
| **F-4** | **父子链覆盖仍低**：`parent_session_id` 非空 1373 / 28092 ≈ 4.9% | `index_baseline.json` | 与 F04_REUSE 的 DB 抽样（parent 非空 2251/4565 ≈ 49%）差异显著 ⇒ 索引父子链仍**部分覆盖**；是否需回填同属 H1 口径 |

---

## 八、三值声明（本叶不改任何既有三值）

| 项 | 三值 | 说明 |
|---|---|---|
| G1 索引投影实现（静态） | **已完成（静态核对）** | 三写点 + append-only + 幂等去重均静态成立 |
| 通道 A（静态） | **PASS（仅限本叶静态判据）** | green 22/22 + red 10/10；**不等于 FC8 通过** |
| 通道 B（live 三轨迹 + 索引对账） | **`—`（未执行 / 当前不可判定）** | 本叶禁 live |
| WP8 / FC8 | **`未闭合`** | live 缺口未消；不越级宣称 |
| CP2 / CP3 / CP4 / CP6 / f29 / C11 | **`未闭合`** | 本叶不改变 |

---

## 九、产出物与边界自查

| 文件 | 说明 |
|---|---|
| `REPORT.md` | 本报告 |
| `index_baseline.json` | 索引只读基线（复算结果快照 + 扫描时点 + mtime） |
| `source_symbols.json` | 三个 append 写点 / helper / 守卫 / 调用点的 file:line 机读版 |
| `check_wp8_g1_static.py` | 静态判据脚本（green/red 双模；代码级墙 100s；单趟读，无无界循环） |
| `channelA_green.json` / `channelA_red.json` / `f40_summary.json` | 通道 A 结果（green 22/22、red 10/10、exit 0） |
| `f40_run/` / `f40_run_b/` | F40 证据（每 case 10 件）；`f40_run` = 首跑失败（D-T1/D-T2），`f40_run_b` = 修后通过 |

**未触碰**：`.trae/specs/f29-runtime-config/**`（四锚 / ledger）、`current-note.md`、`public/**`、`.eureka/**`（`sessions.index.jsonl` 只读）、`.eureka/config/**`、rules、`modules/**`、cherry 源码、核 `opencode/**`、F701 / F34 任何路径；**未起 dev、未连 CDP、未连/重启共享核 4096 / 桥 8770 / 23333、未杀任何进程**。
