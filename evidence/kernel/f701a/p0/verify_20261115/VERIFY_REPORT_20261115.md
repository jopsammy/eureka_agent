# F701-a P0 诊断独立复核报告（fresh 复核叶）· 2026-11-15

> 角色：P0 诊断独立复核叶（不是诊断作者），向 F701-a-PL 汇报。
> 被核对象：`test_reports/f701a/p0/diagnosis_20261115/DIAGNOSIS_20261115.md`（sha256 `f214d4e3…c568`，156 行）+ 同目录 25 个只读产物（合计 26 个文件：1 md + 18 py + 2 json + 5 txt）。
> 原则：**不采信诊断作者自述**；全部关键数字由本叶独立重算，并外置一次盲复算。
> 边界：**未起/未停任何 dev、共享核、桥、23333；未写产品/契约/public/`.anchors`/`current-note`；未按名杀进程。**
> 写面：仅 `test_reports/f701a/p0/verify_20261115/**`。
> 三值：`采信 / 不采信 / 当前不可判定(UNDECIDABLE)`；推断标 `[推断]`。

---

## 0. 一句话

诊断的**五个数字全部可复算**（7,238 / 100% 核命中 / 8,429 且窗口内 0 新建 / 16,247 / 0.495s 级），**「无自激」与「有界」采信**；但其**两处因果归因不成立或被过度解读**：①「dev-55 重复映射 = P0-2 查重缺陷」实为**探针 fixture 截断 DB 后冷启动重镜像**（且 dev-54 同型、DB 有 UNIQUE 部分索引）；②「静默 CPU 自旋」的 **CPU 侧无任何留证**（仅一句作者自述），应降 `UNDECIDABLE`。另发现 1 处**时间线引用错误**（`_smoke.json` 实为 20:05:57，非「~20:14」）与 1 处**遗漏假设**（note 的 H5 他路未被处理）。

**总判定：`部分采信`。**

---

## 1. 「7,238」复核 —— 采信（数字）/「10 条」误读 —— 事实层采信，机制层 `[推断]`

### 1.1 本叶独立计数（不复用诊断脚本）

- 独立正则：去 ANSI → 判 `line.rstrip().endswith("Kernel mirror session registered {")`。
- 命令原文与产物：`verify_20261115/vA_log_counts.py` → `vA_log_counts.json`（连续两次运行输出 sha256 均为 `ffaa4d561606a36ee2bc3434d59f5bd50bba521977c941229a3b6dd9b8ab92da`，逐字节一致）。

| 项 | 本叶结果 | 诊断主张 | 判定 |
|---|---|---|---|
| dev-56 marker 行数 | **7,238** | 7,238 | ✅ |
| 首/末 marker 时间（内层） | 20:05:01.063 / **20:06:43.043** | 同 | ✅ |
| 分钟桶 | 20:05=4,866 / 20:06=2,372 | 同 | ✅ |
| 块结构自检 | **7,238 / 7,238 通过，0 异常** | 「5 行一条块」 | ✅（块 = 头行 + 5 行） |
| `kernelSessionId` 行 / 唯一 | 7,238 / **7,238**（0 重复） | 「每个互不相同」 | ✅ |
| dev-53 marker 行数 | **6,522** | 6,522 | ✅ |
| 末块行号 | 头行 **43,782**、`}` 在 43,787 | 诊断写「`:43783`（块首）」 | ⚠️ 差 1 行（43783 是 cherryId 行） |
| 盲复算叶（task_id `ses_e20d9149fffeuAb3mvOXRm8Esy`） | 7,238 / 7,238 唯一 | — | ✅ 与本叶一致 |

### 1.2 「日志止于 10 条」是否为误读

- 原始主张位置（我独立定位，非采信诊断）：`.eureka/specs/F701-a/note.md:457`、`subs/F701-a-IS/checklist.md:522`、`is/n_slo/IS6_STATUS_v3.md:13`。
- **事实层：主张错误（强证）**。即使按 note 自己写的时点 20:06:24 截断，此刻已存在 **6,344** 条 marker；日志真实末条为 20:06:43.043。故「日志止于 10 条」在任何口径下都不成立。
- 进阶：`IS6_STATUS_v3.md:34` 另有「**实例 DB 有 10 条新 mirror 会话**」——同样不成立：dev-56 DB 现存 **7,240 行 / 7,239 非空镜像 id**（§2.2）。诊断只更正了「日志 10 条」，**未更正「DB 10 条」**，应补。
- **机制层：`[推断]`，不予采信为已证。** 诊断称「10 条 = 把相邻 5 行一条块误读」。方向可信（块确为 5 行体 + 头行），但我无法从任何块对齐计数复现「10」，也不能排除源于 DB 侧「10 行」或别的截取口径。**结论：事实错误成立，错因待定。**

---

## 2. 「无自激」复核 —— 采信（强）

### 2.1 独立抽样升级为**全量**核对

- 命令：`verify_20261115/vB_db_provenance.py` → `vB_db_provenance.json`。
- dev-56 DB 非空 `agent_session_id` **7,239 条全部**（非 300 抽样）→ 共享核 `opencode-dev.db` 命中 **7,239 / 7,239 = 100.0%**，miss 0。

| 项 | 本叶结果 | 诊断主张 | 判定 |
|---|---|---|---|
| 核 `session` 总数 | **8,429** | 8,429 | ✅ |
| 核 `time_created` 全域 | 2026-08-14 13:54 → **2026-11-13 15:18** | 跨度 08-14 → 11-13 | ✅ |
| 核库文件 mtime | **2026-11-14 00:15:48** | — | ✅ 11-15 全天未被写 |
| 窗口 [11-15 20:04:00, 20:07:00] 内新建 | **0** | 0 | ✅ |
| 11-15 00:00 之后新建 | **0** | — | ✅ 更强 |
| 混淆库 `opencode.db`（31.4GB）抽样 20 个 id 命中 | **0 / 20** | 0 / 3 | ✅ |
| 盲复算叶 | 8,429 / 窗口 0 | — | ✅ |

> 附：DB 非空镜像 id = 7,239，而日志 marker = 7,238 → 差 1 条（`ses_efe0363f6ffe72pghs4CbAx0lA`，`kind=kernel-mirror`，`created_at 12:06:43.047Z`）。该行的日志行在末次截断时丢失 ⇒ **7,238 是成功登记数的下界**，不是矛盾。

### 2.2 代码反证（file:line）

- 登记本体 `cherry-studio-v1.9/src/main/services/agents/services/SessionService.ts:1022-1235`：只做本地 DB `select`（:1031-1040 幂等查重）→ `insert`（:1153）→ 父子自愈 `update`（:1195-1205）→ `appendWorkspaceSessionIndexIfChanged`（:1212）→ 日志（:1227）。**全程无任何核 HTTP 调用**。
- 出生事件入口 `EurekaAgentService.ts:7876-7932`（`globalEventStream.tap` 于 :8227）；稀疏帧回填 `fetchKernelSession` → `EurekaAgentService.ts:8943-8954` 的 `fetch(${KERNEL_MIRROR_BASE_URL}/session/{id})`（**无 method ⇒ GET**）。
- 列表源 `EurekaAgentService.ts:8869-8922`：`GET /api/session`（v2 cursor）/ legacy GET；只读核 HTTP API（:8863 注释亦声明「核侧零改动」）。
- **唯一会创建核会话的入口**：`createKernelSession`（`EurekaAgentService.ts:1521-1546`，`POST /api/session`），全仓仅 **一处调用** `EurekaAgentService.ts:1246`（回合起点），与 mirror 登记链无调用关系 ⇒ **登记的例外面 = 无**。
- 自激回边：`kernelMirrorRegisteredIds` / `kernelMirrorInflightIds`（:7724-7726，命中短路 :7890）切断「登记→事件→再登记」；`registerKernelMirrorSession` 幂等命中返回 `created:false` 且**不再打 `registered` 日志、不再写索引**（:1041-1090 提前返回）。

**判定：采信。**「登记不创建核会话、无自激回边」有 DB 事实 + 全量命中 + 代码路径三重独立证据。

---

## 3. 「有界」复核 —— 常量与日志证据全部成立（附一条限定）

| 断言 | 代码证据（本叶逐行核对） | 日志证据（本叶原文） | 判定 |
|---|---|---|---|
| gap heal 上限 300 | `EurekaAgentService.ts:8074-8078`（默认 300）；封顶判据 `:8157`（`created + skippedExisting >= MAX`） | `dev56_stdout.log:2140-2147`：`listed:8429, created:300, skippedKnown:0, skippedExisting:0, failed:0, truncated:true` @20:05:04.310 | ✅ |
| heal 心跳 600s / 单轮预算 60s | `:8070-8073`（600_000）、`:8090-8093`（60_000） | `:73`：`healIntervalMs: 600000` | ✅ |
| reconcile 总预算 120s | `:8778-8781`（默认 120_000）；预算检查 `:7961-7973` | dev-56 **无** `budget reached` / `reconcile done`（未到预算即被截断） | ✅ |
| 单飞 | reconcile `:8045`；heal `:8121-8123` | — | ✅ |
| 20s 延迟单发 + 退避 | `:7738-7740`（20_000）、`:8243-8263`（`scheduleAttempt(1,base)`） | `:68-74`：`reconcileDelayMs:20000, maxAttempts:10, retryCapMs:180000` | ✅ |

**限定（新增，不推翻诊断）**：上述「有界」是**每轮/每周期有界**——reconcile 每次核就绪事件都会重新武装、heal 每 600s 一轮（各 300 上限），稳态不膨胀的前提是**本地 DB 保留已登记行**（幂等短路）。一旦本地 DB 被清空（如探针 fixture，见 §4），下一次冷启动会**合法地**再镜像 ~8k 条。故「有界」应写成「**单轮有界 + 稳态依赖本地行留存**」，不能读作「全局写入有硬上限」。

---

## 4. 「dev-55 重复映射」复核 —— 日志/索引数字采信；**因果归因不采信**

### 4.1 数字层（全部成立）

- `dev55_stdout.log:96686-96692` 原文（本叶独立解析）：`reconcile done { listed:8429, registered:7818, skipped:0, failed:3, truncated:true }` @19:50:59.513。✅
- 共享索引 `D:\eureka_agent\.eureka\sessions.index.jsonl`：**85,788 行 / 33,196,038 B**，`instanceTag=dev-55` 行 **16,247**（= 16,246 marker + 1）；dev-54 = **16,205**（= 16,204 + 1）。✅（盲复算叶一致）

### 4.2 归因层（不成立/证据不足）

1. **DB 层不可能长期重复**：`agents.db` 有 **UNIQUE 部分索引** `idx_sessions_agent_session_id_uniq ON sessions(agent_session_id) WHERE agent_session_id IS NOT NULL AND agent_session_id != ''`——现存 dev-55 库与 **19:48:42 备份库**均含该索引（`verify_20261115/vD_schema_indexes.py`、`vD2_backup_indexes.py`）。故「同一批 kernel session 被再次插入（DB）」在约束层即被否决。
2. **查重未命中的真实原因 = 探针 fixture 截断 DB**：`test_reports/f701a/mb/n_scan/live/seed_sessions.py:12`（`--n N  DELETE all sessions/session_messages`）、`:342-343`（`DELETE FROM session_messages; DELETE FROM sessions`）。每次探针 run 先清库 → 冷启动 mirror 自然「查无此行」→ 全量重镜像。dev-55 在 19:48:52（`probe_N10_both`）正是这样一次冷启动。
3. **现存库已被还原**：`probe_seed_restore` 于 **19:56:25** 与 **20:01:00** 两次以 sha `71320bbd…` 的 19:48:42 备份还原 dev-55 DB（`runs/20261115T_p55_build*/probe_seed_restore/stdout.log`）。当前 dev-55 库 = 8,168 行 / 8,167 非空互异 / **0 重复**；`created_at` 上限 19:47:41.809（第二次 sweep 的行确实不在了）。
   - 诊断写「该库在 19:48:42 被备份、随后被还原」——**备份时点对**，但「随后」实际是 **19:56 / 20:01**（19:48:42 之后还有一轮 sweep），表述需收紧。
4. **dev-54 完全同型**（诊断只举证 dev-55）：`dev54_stdout.log:96460` 第二次 `reconcile done { registered:7975, skipped:0, failed:0 }`，marker 16,204 / 唯一 sid 8,277（重复 7,935 条 sid 行），索引 16,205。⇒ **这是「fixture 每轮清库 + 冷启动重镜像」的系统性现象，不是 dev-55 特有缺陷**。
5. **3 次 `register failed` 的归因无证据**：日志仅 `error: 'Failed query: insert into "sessions" …'`（`dev55:86902/94911/96584`），**未出现约束名**。诊断「不是唯一冲突路径」属 `[推断]`，不可作为结论。

### 4.3 是否污染当前库

- **实例库：否**（已还原，0 重复）。
- **共享索引：是（持久污染）**——`.eureka/sessions.index.jsonl` 33.2MB / 85,788 行，dev-45 20,233 / dev-55 16,247 / dev-54 16,205 / dev-52 8,430 / dev-49 7,654 / dev-56 7,239 / dev-53 6,523 …（同一 `workspace_key=d:/eureka_agent`）。这是**产品路径文件被测试轮次放大**的事实，但**触发条件是 fixture 清库**，不是产品自激。

**判定：数字采信；「P0-2 查重未命中的写放大缺陷」不采信；应改写为「共享索引跨实例/跨轮次膨胀（fixture 触发，已持久污染）」，并把 dev-54 列为同型旁证。**

---

## 5. 「零 I/O + 高 CPU」复核 —— 零写采信（限三文件）；**CPU 主张 UNDECIDABLE**

### 5.1 零写（可证）

`verify_20261115/vE_mtimes.py`：

| 文件 | 末次修改 | 结论 |
|---|---|---|
| `dev56_stdout.log` | 2026-11-15 **20:06:43** | 之后无写 |
| `instances/dev-56/…/agents.db` | **20:06:43**.051 | 之后无写（目录内无 -wal/-shm） |
| `.eureka/sessions.index.jsonl` | **20:06:43**.042 | 之后无写 |
| `dev-56/userData/logs/app.2026-11-15.log` | 20:05:06 | 本就更早停 |

⇒ **「20:06:43 之后三文件零写入」成立**。但「零 I/O」是**全称过强**：mtime 只能证「无写这三文件」，不覆盖读/网络/其他文件。建议改为「三文件零写」。

### 5.2 高 CPU（不可判定）

- 诊断目录内**无任何 CPU 采样产物、无 profile、无 sampler 输出**（本叶列目录 + 全仓 `95.3|psutil` 检索确认）。
- 唯一来源 = `is/n_slo/IS6_STATUS_v3.md:15` 的一行散文：「`electron.exe` PID 14836 CPU 95.3%、RSS 707MB｜psutil 1.2s 采样」。**单次瞬时采样 + 无原始输出**，且是**作者自述**。
- dev-56 进程已于 20:17 清理（现无 electron 进程、5229/9389/23389 无监听），**无法复测**（且本叶禁止起实例）。
- ⇒ **CPU 侧 = `UNDECIDABLE(no_raw_cpu_sample)`**；「持续 10 分钟 95.3%」应降级为「**~20:16 单点瞬时采样（未留证）**」。H7「静默 CPU 自旋」的「现象强」不成立（见 §6）。

### 5.3 附：一处时间线引用错误（影响冻结叙事）

- 诊断 §1 写「~20:14 预检复测：TCP 三端口 open，`/json/version` 与 `/` 15s 超时 → `is/n_slo/live/_smoke.json`」。
- 实际该文件 `generated_at = 2026-11-15T12:05:57Z`（= **20:05:57 本地**），mtime **20:06:03**；内容 `status=BLOCKED(preflight_gate)`、`cdp_json_version.ok=false`、`api_root.ok=false`、`ports_tcp` 三真、`wall_actual_s=6.17`。
- **含义改变**：HTTP/CDP 不可用发生在**末条日志（20:06:43）之前 ~46s**，不是「~20:14」。即「HTTP 假就绪」早于「日志停止」，而 mirror 日志仍在继续——这与「主线程完全 wedge」并不自洽，指向「端点 handler 侧阻塞 / renderer 未就绪」而非「事件循环全停」。诊断未处理这一点，且把该 artifact 的时点写错了一个量级（10 分钟）。

---

## 6. H1–H7 排序复核（过度 / 不足 / 缺失）

> 编号说明：note §15.2 的假设集是 **H1…H5**（H5 = 他路）；诊断重排为 H1–H4 并**新造 H6/H7**，且**未处理 H5** ⇒ 存在编号冲突与遗漏（应显式声明「诊断 H6/H7 为新候选，H5 他路另行处置」）。

| 假设 | 诊断定位 | 本叶复核 | 判据 |
|---|---|---|---|
| **H1 注册自旋/量级** | 部分成立（强） | **过度**（应再降） | 冻结实例登记**更少**且**未跑完** reconcile（dev-56 7,238 / dev-53 6,522，各 1 轮）；未冻结实例 16,204 / 16,246（各 2 轮，均 `reconcile done`）。量级与冻结**负相关** ⇒ 只有「存在大量登记流量」成立，「量级是因素」被数据反证。「自激被证伪」部分成立。 |
| **H3 DB ~10 行触发** | 被证伪（强） | **恰当** | DB 实为 7,240 行；未冻结实例更多（8,168）。 |
| **H2 与本支线 IS 改动相关** | 无正证据（弱） | **不足** | 唯一与冻结系统性同现的因子是「**IS 实例** vs MB 实例」（冻结对 = dev-53/dev-56 均为 IS；未冻结对 = dev-54/dev-55 均为 MB）。「同工作树同构建」不控制**IS live harness / 注入 / UI 分支状态**；n=2 过小。诊断 live 计划（E1/E2/E3）**没有任何 H2 对照** —— 这是计划缺口。 |
| **H4 共享核/桥交互** | 仅量级成立（中） | **过度** | 窗口内核侧 0 新建、核库 11-14 起未写；桥窗口内无 counters（诊断自认）；「量级成立」实为 H1 重述 ⇒ 应为「无正证据 / 低」。 |
| **H5 他路（note §15.2）** | 未提及 | **缺失** | note 记「ops 核验发现 dev-56 进程谱系含 `start_dev.py --no-kill` 与 `electron out-offset-56`，属本叶」；诊断未裁决该假设归属。 |
| **H6 共享索引写放大** | 新候选（中） | **分类错位** | 属实（33MB/85,788 行、每次登记同步 `appendFileSync`、首触全量 read+parse `workspaceSessionIndex.ts:79-115/118-131`；0.495s 已实测）；但作为冻结候选**负相关**（冻结实例索引行更少），且观察到的触发是 **fixture 清库** ⇒ 应归「基础设施/卫生缺陷」，不作冻结候选。 |
| **H7 静默 CPU 自旋** | 现象强（强）/ 成因不可判定 | **过度** | 零写成立；**CPU 无留证**（§5.2）⇒ 整体应 `UNDECIDABLE`；且缺 profile/stack。 |

**缺失项（建议补）**：① H5 显式裁决；② 「HTTP/CDP 于 20:05:57 已不可用、日志仍续到 20:06:43」的机制假设；③ H2 的 A/B 设计（IS ON/OFF 或 stash，同一 harness、同 offset）；④ 桥 `bridgeCounters` 窗口内快照。

---

## 7. 器械自检 + 红先证

### 7.1 被核对象指纹（sha256 + 行数，26 个文件全量记录）

`verify_20261115/vA_log_counts.py` 前置自检输出（节选；全量见本报告附录/命令可复算）：

| 文件 | 行数 | sha256 |
|---|---|---|
| `DIAGNOSIS_20261115.md` | 156 | `f214d4e3470e973f22c5f14c42af8ba3a1218790f480a47b38b5ef1fa8c6c568` |
| `mirror_log_analysis.json` | 687 | `055b13a29caf5c9a13256cb6393e3d55d7957deee985d8909a2a32b057e77d6a` |
| `mirror_blocks_analysis.json` | 2250 | `0180c80b8dca205449c211dd003a5a4dec9aaf9820286855f677df29b50e940a` |
| `analyze_mirror_logs.py` | 137 | `69d7f67c38486f7033e3fb3702aa16fc8d2ce09482256cbc287992134fdb3d08` |
| `kernel_id_provenance.py` | 22 | `c0fe712be2e99516cfec79f76809ebe25f88b138c4fec961aa5ccead074f4c4f` |
| `dup_mapping_check.py` | 20 | `7bccfa3a0f23a7e845a61cc5ba58c5b82cc1342674cc4f9300a2d2b84c661bfb` |

（其余 19 个文件指纹见 `vA_run1.txt`/命令复算；本报告不逐一罗列。）

### 7.2 本叶器械缺陷（自检抓到 2 个，均已修正后重跑）

1. **D-T2（块结构判据）**：首版把闭合 `}` 行与 `"}"` 全等比较，而实际行带 launcher 前缀 ⇒ `block_struct_ok=0`（**器械假红**）。修正为 `rstrip().endswith("}")` 后 → 7,238/7,238 通过。若不修，会把「计数正确」误报成「块结构异常」。
2. **红先证方向颠倒**：首版 `vF_redfirst_crosscheck.py` 对 `registered > 100000` 用了「断言为真才 raise」的写法，输出「NO RED」——是**器械方向错误**（D-T2），不是数据问题。改用「声明断言 + 期望结果」语义（`vF2_redfirst.py`）后 5/5 通过。

### 7.3 红先证结果（`vF2_redfirst.py` → `vF2_redfirst.json`）

| 断言 | 实测 | 期望 | 通过 |
|---|---|---|---|
| `registered == 10`（note 主张） | false | false | ✅ |
| `registered > 100000` | false | false | ✅ |
| `registered == 0`（空提取） | false | false | ✅ |
| `registered == 7238` | true | true | ✅ |
| `registered > 7000` | true | true | ✅ |

**判据非恒真**（3 个反事实均如期望为假，2 个正控为真）。

### 7.4 二次独立复算（外置）

- 盲复算叶（`subagent_type=general`，task_id **`ses_e20d9149fffeuAb3mvOXRm8Esy`**）在**不读诊断目录/不复用本叶脚本**条件下复算：`7238 / 7238 唯一 / 85788 行 & dev-55 16247 / 8429 & 窗口 0 / 7240 & 7239 & 7239`，与本叶逐项一致；其自述「无超时（主 0.69s / 复核 0.529s）、无解析失败、两法一致」。产物 `verify_20261115/blind/blind_result.json`。

### 7.5 其它交叉核对

- `Timeout waiting for Redux store to be ready` 行数：dev-56 **9**、dev-53 **9**、dev-55 **15**、dev-54 **15** ⇒ **支持诊断第 4 条**（假就绪/Redux 未就绪不是冻结判别特征）。
- 实例库 `sessions` 唯一部分索引存在（§4.2）。
- 环境只读证据：无 `electron` 进程；`5229/9389/23389` 无监听；共享 `4096/8770/23333` 由原 owner（13844/13364/27940）保持。

---

## 8. 结论（逐条判定 + 修订建议）

**总判定：`部分采信`。**

| # | 诊断主张 | 本叶判定 | 依据 |
|---|---|---|---|
| 1 | dev-56 注册 7,238、id 互异；「10 条」为误读 | **采信（数字）**；「10 条」**事实错误成立**；误读机制 `[推断]` 不采信；并应补正「实例 DB 10 条」同样为误 | §1 |
| 2 | 无自激（不建核会话 / 无回边 / 有界） | **采信（强）** | §2（全量 7,239 命中 + 核库未写 + 代码路径） |
| 3 | 有界（heal 300 / reconcile 120s / 单飞 / 20s） | **采信**；须加「稳态依赖本地行留存」限定 | §3 |
| 4 | dev-55 重复映射写入（写放大） | **数字采信；因果不采信**：UNIQUE 部分索引 + fixture `DELETE FROM sessions` + dev-54 同型 + 已还原 | §4 |
| 5 | 20:06:43 后零 I/O + 95.3% CPU 静默自旋 | **零写采信（三文件）**；**CPU = `UNDECIDABLE`**；`_smoke.json` 时点引用错误需更正 | §5 |
| 6 | H1–H7 排序 | H1/H4/H6/H7 **过度**；H2 **不足**；H5 **缺失**；H3 **恰当** | §6 |
| 7 | 器械自检 / 红先证 | 完成；自检抓到并修正 2 处 D-T2；红先证 5/5 | §7 |

### 修订建议（按优先级）

1. **§4 因果段重写**：删「P0-2 查重未命中 = 写放大缺陷」，改为「探针 fixture（`seed_sessions.py` 清库）导致冷启动合法重镜像；持久污染在**共享索引**，实例库已还原；dev-54 同型；DB 侧受 UNIQUE 部分索引约束不可能重复」。删除或改注「3 次 failed 非唯一冲突」为 `[推断]`。
2. **§5 / H7 降级**：把「95.3% CPU 持续」改为 `UNDECIDABLE(no_raw_cpu_sample)`，明确缺「原始 psutil 输出 / 多点采样 / CPU profile」；零写限定为「三文件 mtime 无变化」。
3. **§1 时间线更正**：`_smoke.json` = 20:05:57（mtime 20:06:03），非 ~20:14；并据其「HTTP/CDP 20:05:57 已不可用、日志续到 20:06:43」重写冻结起点与机制假设。
4. **补 H5**：显式裁决「他路」假设（属本叶自起 / 待查），避免编号冲突。
5. **H2 提升 + live 计划补 E4**：加一组「同一 harness、同 offset 的 IS ON/OFF 或 stash 对照」，否则唯一与冻结同现的因子不被检验。
6. **H6/H7 重新分类**：H6 = 卫生/基础设施缺陷（并登记 `sessions.index.jsonl` 污染现状）；H7 = 待证（先拿 profile 再排名）。
7. **§1 引号修正**：末条 marker 块首行号 43,782（非 43,783）。
8. **§3 补**：源分布计数引证不一致（诊断 §2 正文 dev-56 `user 2,248`、dev-53 `user 1,862`；§3 表 dev-56 `2,250`；DB 实测 **dev-56 2,250 / dev-53 1,863**，含 1 条空 `agent_session_id` 根行，差异 1–2 属计入口径）——不影响结论，但建议统一口径并注明根行。

---

## 9. 声明

- **未起 live**：本叶全程未启动任何 dev 实例、未复测、未做注入。
- **未改产品/共享面**：未写 `public/`、契约、`.anchors`、`current-note`、`modules/`；未起停共享核（4096）/桥（8770）/23333；未按名/端口杀进程；只读 sqlite 一律 `mode=ro`。
- **结论用途**：仅用于 **F701-a 分诊**。
- **F701-a 未闭合；R14 未跑。**
- 本叶产出的数字虽经「本叶独立重算 + 盲复算叶」双算一致，但**仍是单轮静态测量**；诊断的 H 排序修订与 live 证伪方案须由 PL/人类裁决，不由本叶闭合。

---

## 10. 复算入口（全部只读）

```
python test_reports/f701a/p0/verify_20261115/vA_log_counts.py     # 日志计数/块结构（两次一致）
python test_reports/f701a/p0/verify_20261115/vB_db_provenance.py   # 全量核溯源/窗口新建/DB 行数
python test_reports/f701a/p0/verify_20261115/vC_index_reconcile.py # 索引分桶 + reconcile 汇总块
python test_reports/f701a/p0/verify_20261115/vD_schema_indexes.py  # sessions 索引定义
python test_reports/f701a/p0/verify_20261115/vD2_backup_indexes.py # 备份库索引/行数
python test_reports/f701a/p0/verify_20261115/vE_mtimes.py          # mtime 快照
python test_reports/f701a/p0/verify_20261115/vF_redfirst_crosscheck.py  # Redux 计数/DB-log 差集/首版红先证
python test_reports/f701a/p0/verify_20261115/vF2_redfirst.py       # 红先证（正确方向）5/5
python test_reports/f701a/p0/verify_20261115/vG_blocks.py          # started/heal 块原文
```
