# f28 W5-f28 · C3/C5/C6 live 叶 · 交接 brief

> **角色**：W5-f28（f28 C3/C5/C6 live 叶；offset 45）。
> **人类裁决背景**：W4-M2 已落 Q3=B / Q5=B / Q6=B 代码 + 静态证据（`ledger/w4m2_impl_brief.md`），本叶补齐 live。
> **本叶边界**：只做 live 取证；**未碰 23333 / 共享核 4096 / 共享桥 8770 重启**；**未写 `public/` / `current-note.md` / 用户 `DECISION_SHEET.md` / `opencode/` / f26 madoka 写面 / 四锚正文**；未 git；未调用 question。CDP 只 read/drive 本实例 dev-45。
> **四锚已读（重入闸门）**：2026-11-08 逐份读原文 `spec.md` / `topology.md` / `tasks.md` / `checklist.md` + `note.md`（相关段）+ `ledger/w4m2_impl_brief.md` + `test_reports/f28/w4m2/**` + MDLT v2（手册 §B-增补15/16）+ F40 `test_reports/_harness/README.md` + `f35/ledger/debug_renderer_crash.md`。
> **叶 task_id**：主线程内联（未拉叶）。**非声明**：本 brief **不宣称** f28 / C3 / C5 / C6 整条闭合，不宣称任何产品 PASS 升格为签收；f28 仍不可签收。三值以证据原文为准。

---

## 〇、首屏结论（逐项；四值语义，附加 F40 包裹状态）

| 项 | 目标 | 本叶结论 | F40（唯一入口） | 证据 |
|---|---|---|---|---|
| **C3 / Q3** 生产 `map_error` 消费（错误语义化） | 真实 provider/核错误 → 用户可见 `{code,category,retryable,message}` 语义文案 + `internal` 保留 | **PASS（本叶 scope）**：not_found + server 两分型语义；internal 保留 404/500 与原始核文本 | `c3_green_final` PASS (3.75s)；RED `c3_red` FAIL(预期) | `c3_errors.json` |
| **C5 / Q5** 缓存回收 + home 路径 | malformed/TTL/删除话题回收；正常缓存保留；home 路径生效 | **PASS（本叶 scope）**：Layer A 精确函数 + Layer B 真实 reload 订阅回收均成立 | `c5_green_final` PASS (17.43s)；RED `c5_red` FAIL(预期) | `c5_cache.json` |
| **C6 / Q6** 内容哈希 + provider-model 键 + 跨进程锁 + 旧账本迁移 | live 重跑（旧 C6 live 已因键格式作废） | **PASS（本叶 scope）**：content-v2 键（含 provider-model）、编辑 part 改键、重复回放、跨进程目录锁互斥、旧键 tombstone 全 live | `c6_key/lock/migrate_green_final` PASS (9.04/5.29/1.11s)；三项 RED 均 FAIL(预期) | `c6_key.json` / `c6_lock.json` / `c6_migrate.json` |
| **8770 部署面** | 仅验证当前共享桥消费，不重启 | **BLOCKED / TK-6（部署面）**：8770 仍**旧码**（无 Q3 语义载荷）；按约束**未重启** | — | `8770_deploy_and_session_cleanup.json` |

**注**：F40 的 PASS/FAIL 是「子进程退出码」包裹状态；产品四值以本 brief 与 `w5/*.json` 的 `verdict` 为准。RED 运行的 F40 FAIL 是**预期红先证失败**（见 §四），非产品红。

---

## 一、C3 live（错误语义化 / provider 错误）

**DUT**：私有 U0 桥 `127.0.0.1:28778`（当轮源码，含 W4-M2 Q3）→ 共享核 4096。**8446≠本叶**：dev-45 渲染层对 eureka 能力的桥仍是共享 8770 旧码（见 §五），故 C3/Q6 新码 live 用私有桥（与既有 f28 C3/C6 私面取证同法）。

| Case | 触发（真实错误） | 用户可见（语义） | internal（保留） |
|---|---|---|---|
| 1 | `POST /api/session/<不存在>/revert` → 核真实 **404** | `code=not_found` / `category=not_found` / `retryable=false` / `message="目标资源不存在"`（桥 HTTP 502） | `name=KernelConnectionError` / `status=404` / `message` 含原始 `Session not found…` |
| 2 | 指挥档下 `POST summarize {providerID:"bogus",modelID:"bogus"}` → **provider/核 500** | `code=server` / `category=server` / `retryable=true` / `message="核服务端错误"` | `name=KernelConnectionError` / `status=500` / `message` 含原始 `Unexpected server error…ref:err_…` |

**判据（probe 内断言，全部成立）**：① 四字段齐 + `code==category`；② `retryable` 与分型语义一致；③ 用户 `message` == 语义文案；④ `internal` 保留原始核文本与状态；⑤ **不直出黑话**——用户可见字段不含 `Session not found` / `Unexpected server error` / `HTTP 404|500`。**`不直出黑话` = 通过**。

**观察 / 残余（不掩盖）**：`PATCH /api/session/<sid>`（title.update）空 body 由 handler 在 `_forward_capability` **之前** `raise ValueError`，返回**旧通用形** `{error:{name,message}}`（无 `category/retryable`）。即 **Q3 语义化覆盖面 = forward 路径异常**；pre-forward handler 的 ValueError（title 空 body、summarize 缺模型等）仍为旧形。登记残余（非本叶 provider-error oracle 项）。

证据：`test_reports/f28/w5/{c3_errors.json, f40/c3_green_final, f40/c3_red}`。

---

## 二、C5 live（缓存回收 + home 路径，真实渲染层 dev-45）

**DUT**：dev-45 渲染层（CDP 9378；当轮 cherry 源码含 W4-M2 Q5）。以**真实模块** `/src/hooks/useTopicState.ts`（Vite 服务、真实导出）+ **真实 localStorage** 运行；home 话题集取自**真实 `window.store.assistants`**（1 个 home topic `8375255d-…`）。

**Layer A（精确函数，权威）**：注入 6 类 fixture，调用真实 `readPersistedTopicState` / `reclaimTopicStateCache({validHomeTopicIds:<live>})` / `listPersistedTopicStateKeys`：
- malformed → 读为 null 且键被回收；expired（>7d）→ 读为 null 且回收；
- `reclaimTopicStateCache` removed = `[deleted-home-scope 键, expired-agent-scope 键]`；
- 保留：valid-home 键 + 存活 agent-scope 键（agent 只按 TTL，不因「不在 home 集」误删）；
- 结论：malformed / TTL / 删除话题回收 + 正常缓存保留 **成立**。

**Layer B（home 路径集成，真实 reload 订阅）**：先切 home 路由（`#/`，使 `pages/home/Tabs/index` 挂载 `useTopicState`）→ 注入 fixtures → `page.reload()`（器械自检：`timeOrigin` 变 + `nav_type=reload` + assistants 已载）→ 读回：
- deleted-home / malformed / expired **均被回收**；valid-home + agent-scope **保留**；`home_path_integration=true`。

**观察（如实）**：首次 `c5_green` 在 `#/agents` 直接 reload 时订阅未触发（该路由下 `useTopicState` 承载组件未挂载）→ Layer B 记 UNDECIDABLE；切 home 路由后 `c5_green2` / `c5_green_final` 观测到集成回收。即**home 路径的订阅回收需 home 挂载面**，本叶已在该面取证。

证据：`test_reports/f28/w5/{c5_cache.json, f40/c5_green2, f40/c5_green_final, f40/c5_red}`。

---

## 三、C6 live（内容哈希 + provider-model 键 + 跨进程锁 + 旧账本迁移）

**DUT**：私有 U0 桥 28778（当轮源码）→ 共享核 4096；真实会话 + 真实回合 + 真实 `summarize`（compact）。

### 3.1 内容哈希 + provider-model 键 + 编辑 part 改键 + 回放（`c6_key`）

| 步骤 | 观测（ledger 活跃键，逐字） |
|---|---|
| compact#1 | `cap.compact:<sid>:content-v2-2-8ec8747d614c83e3-Cherry-deepseek_deepseek-flash` |
| compact#2（同） | **无新增键**（回放；compaction 计数不变） |
| 编辑用户 text part → compact#3 | `content-v2-2-ba655c073e214275-Cherry-deepseek_deepseek-flash`（**hash 变** 8ec8→ba65） |
| 换模型 deepseek-v4-flash → compact#4 | `content-v2-2-ba655c073e214275-Cherry-deepseek_deepseek-v4-flash`（**model 段变**） |
| compact#5（同 v4） | **无新增键**（回放） |

判据全成立：键格式 `content-v2-<count>-<sha1[:16]>-<provider>_<model>`；内容哈希随 part 编辑改变；provider-model 入键；同键重复回放不产生重复副作用。**修 O3 盲区（编辑 part / 换模型改键）live 达成**。

### 3.2 跨进程目录锁（`c6_lock`；真实双进程 + 真实 FS）

- 子进程 A 持锁 1.5s；子进程 B 竞取同 key → B 仅在 A 释放后获得（**no_overlap=true**，无重叠持有）；
- 释放后锁目录消失；
- stale 锁目录（mtime 回拨 3600s）→ 以 `stale_s=60` **0.001s 回收并获取**。
- 残余：本叶以**双进程**证目录锁互斥 + stale 回收；**多桥极端并发最终一致性**与「超时降级为进程内锁」路径未覆盖（沿用 W4-M2 残余 R4）。

### 3.3 旧账本迁移（`c6_migrate`；桥启动期真实迁移 + 模块幂等）

- 私有桥启动前 seed：1 条 legacy compact 键 + 1 条 v2 键 + 1 条 fork 键；
- 桥 `main()` 启动 `migrate_legacy_compact_keys()` → **live**：legacy 键被 append-only tombstone（`reason=legacy_compact_key_migrated`），v2 与 fork 行保留活跃；
- 模块再跑：首次返回 `[legacy]`、二次返回 `[]`（幂等）；`lookup(legacy)=None`、`lookup(v2)≠None`。
- 语义：旧键 = **失效（tombstone）而非回放**（Q6=B 口径；如需保留旧回放另批）。

证据：`test_reports/f28/w5/{c6_key.json,c6_lock.json,c6_migrate.json, f40/{c6_key,c6_lock,c6_migrate}_green_final, f40/{c6_key,c6_lock,c6_migrate}_red}`。

---

## 四、红先证（两跑制，全部经 F40）

| 判据 | RED（反事实，期望 AssertionError） | RED 实际 | GREEN |
|---|---|---|---|
| C3 | 断言用户可见 `message` 含原始黑话 | `ASSERTION RED counterfactual: raw jargon NOT user-visible`（FAIL） | PASS |
| C5 | 断言删除话题键回收后**仍存在** | `ASSERTION RED counterfactual: deleted-home key was reclaimed`（FAIL） | PASS |
| C6-key | 断言编辑 part **不改键** | `ASSERTION RED counterfactual: part edit DID change key`（FAIL） | PASS |
| C6-lock | 断言 B 在 A 前获取（重叠） | `ASSERTION RED counterfactual: B did NOT acquire before A`（FAIL） | PASS |
| C6-migrate | 断言迁移后 legacy **仍活跃** | `ASSERTION RED counterfactual: legacy key NOT active after startup migration`（FAIL） | PASS |

五项 RED 均在**预期反事实断言**处 AssertionError 失败（非环境/器械误红）⇒ 判据非恒真。

---

## 五、8770 部署面（仅验证当前消费，不重启）

- 共享桥 8770 `healthz` 200（PID **24132**，与本叶前后一致）；共享核 4096 `api/health` 200（PID 9892）；人类 Cherry 23333（PID 16492）。
- `POST 8770/api/session/<不存在>/revert`（harmless，核真实 400）→ 8770 返回**旧通用形** `{error:{name:"KernelConnectionError",message:"…HTTP 400…"}}`，**无 `category/retryable`** ⇒ **8770 仍为 W4-M2 之前的旧码**。
- **结论**：W4-M2 Q3/Q6 新码**未在 8770 部署生效**；按约束**未重启**。部署 = **BLOCKED / TK-6（协同窗口）**，需联合窗口 + 各 owner ack（会连带 11-07 他车道变更）。dev-45 渲染层对 eureka 能力的桥仍走 8770 旧码（本叶未以其判 Q3/Q6 新码）。
- 证据：`test_reports/f28/w5/8770_deploy_and_session_cleanup.json`。

---

## 六、残余 / BLOCKED / UNDECIDABLE（显式三值）

| # | 项 | 三值 | 说明 |
|---|---|---|---|
| W5-R1 | C3 pre-forward handler 错误（title 空 body / summarize 缺模型等）仍旧形 `{name,message}` | **残余（Q3 覆盖面）** | Q3 仅覆盖 `_forward_capability` 异常；非 provider-error oracle 项 |
| W5-R2 | Q6 跨进程锁极端多桥竞争 / 超时降级 | **残余** | 本叶以双进程证互斥 + stale；极端并发未覆盖（承 W4-M2 R4） |
| W5-R3 | 旧账本迁移 = 失效（tombstone）非保留回放 | **按 Q6=B 语义** | 如需保留旧回放另批 |
| W5-R4 | 8770 部署面（新码未生效） | **BLOCKED / TK-6** | 未重启（人类约束）；协同窗口 |
| W5-R5 | madoka chat 态 503 的 UI 呈现 live | **未闭合（未跑）** | 属 W4-M2 R9，超本叶 C3/C5/C6 边界 |
| W5-R6 | C5 订阅回收需 home 挂载面 | **观测**（非缺陷） | `#/agents` 直 reload 不触发；home 路由下集成回收已取证 |
| W5-R7 | C6 空会话键 `content-v2-0-empty` 无 model 段 | **设计（非缺陷）** | 空内容无 model 维度；有内容时 provider-model 段成立（本叶 key1/3 证） |

**C7 / C8**：本轮未新取证（W4-M2 已有骨架/类型检查口径）；typecheck 仍按既有 BLOCKED(resource) 基线，本叶未改判。

---

## 七、改文件清单（本叶）

**新增**
- `test_reports/f28/w5/**`（probe/launcher/preflight/cleanup 脚本 + `bridge/` 私有桥目录 + `locktest/` + 各 `*.json` 结果 + `f40/**` 七组证据）
- `.trae/specs/f28-capability-fusion/ledger/w5_live_brief.md`（本文件）

**追加**
- `test_reports/instances/OFFSET_REGISTRY.md`（offset 45 领用 + 释放两行）

**实例运行产物（start_dev 生成，非本叶编辑）**
- `test_reports/runtime_ports_dev-45.json`

**未改（越界声明）**：`public/**`、`current-note.md`、`DECISION_SHEET.md`、`opencode/**`、f26 madoka 写面、f28 四锚正文、`cherry/**` 源码、共享核/桥进程。

---

## 八、清理（精确 PID / 端口；共享面前后一致）

- dev-45：按自身 launcher PID（32432）树 + 端口 owner（5218/9378/23378）精确终止；三口 **FREE**。
- 私有桥：按 PID 35304 + 端口 owner（28778）精确终止；**FREE**。其 mode token/state/audit/prompt-segment/ledger/sidecar 全在 `w5/bridge/**`（无共享写）。
- 测试会话：本叶私面 + 私有 ledger 引用的会话已 DELETE（`GET` 后 404；无 `f28 W5` 残留）。
- 共享面 owner **前后不变**：核 4096=**9892** / 桥 8770=**24132** / 人类 Cherry 23333=**16492**；`cleanup_w5.json` verdict=**PASS**。
- 说明：Q3/Q6 私有桥在取「指挥档」时触发 `_run_async(reload_config_light())`（共享核 `/config/reload`，**不重启**、f31 已证 no restart）；mode 持久化/审计/段写均经私有 env 落 `w5/bridge/**`，未改共享 active 段。

---

## 九、wall（F40 实际值；case≤120s / whole≤300s / stall 30s）

| 运行 | 证据 | 结果 | wall |
|---|---|---|---|
| C3 GREEN | `f40/c3_green_final` | PASS | 3.748s |
| C5 GREEN | `f40/c5_green_final` | PASS | 17.431s |
| C6 key GREEN | `f40/c6_key_green_final` | PASS | 9.044s |
| C6 lock GREEN | `f40/c6_lock_green_final` | PASS | 5.294s |
| C6 migrate GREEN | `f40/c6_migrate_green_final` | PASS | 1.107s |
| C3/C5/C6key/C6lock/C6migrate RED | `f40/*_red` | FAIL（预期反事实） | 0.59 / 2.73 / 7.42 / 4.82 / 0.58s |

- GREEN 合计 ≈ **36.6s**；全部单案 ≤120s、整轮 ≤300s、stall 30s；无超墙、无 STALL、无 TIMEOUT。
- 首跑 `c3_green`(2.13s) / `c6_*_green` / `c5_green`(14.2s) + `c5_green2`(16.9s) 为调试/修 Layer B 中间次；权威 = `*_green_final`。
- 私有桥 `summarize`（provider 500 路径）单请求 <1s；真实回合 ~2s（deepseek-flash）。

---

## 十、三段交接

- **(1) 工程过程**：读四锚 + brief + MDLT v2 + F40 README + f35 crash doc → 领用 offset 45 → 起 dev-45（+46.8s module-top，0 crash / 0 Redux timeout；仅预期 disk-cache fallback）→ preflight PASS → 起私有桥（新码，seed legacy+v2，启动迁移 live）→ C3 两分型错误 live → C6 key/lock/migrate live → C5 缓存回收 + home 路径 live（Layer A 精确 + Layer B 真实 reload 订阅）→ 五项 RED 反事实 → 8770 只读部署面 → 精确清理 + 释放 offset 45。
- **(2) 交接状态**：**本叶四案（C3/C5/C6-key/C6-lock/C6-migrate）live 取证达成（PASS 本叶 scope）**；**8770 部署面 = BLOCKED/TK-6**；残余 W5-R1~R7 如实登记。**f28 / C3 / C5 / C6 整条判据仍未闭合、不可签收**（需组级/GN-004/人类裁 + 8770 部署窗 + 残余处置）。
- **(3) 最终结果**：见 §〇 表 + §一~§五；证据根 = `test_reports/f28/w5/**`；共享面零重启、owner 前后不变；`public/current-note/opencode` 零改动。

**不宣称**：f28 签收闭合；C3/C5/C6 整条判据闭合；8770 生效；任何超本叶 scope 的产品 PASS。
