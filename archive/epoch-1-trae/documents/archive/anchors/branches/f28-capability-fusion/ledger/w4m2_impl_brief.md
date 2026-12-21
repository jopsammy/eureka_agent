# f28 W4-M2 · madoka 令牌段 + 非核能力实现 · 实施 brief

> **角色**：W4-M2（f28 madoka 令牌 + 非核能力实现组 lead；S5_REPLAN_v2 §W4-M2「f28 madoka 令牌段 + 非核能力（WP1→WP5/WP7；Q3/Q5/Q6/Q7 代码）」）。
> **人类裁决**：Q3=B（生产 `map_error` 消费）/ Q5=B（缓存回收 + home 路径）/ Q6=B（内容哈希 + provider-model 入键 + 锁 + 旧账本迁移）/ Q7=投资补证（C7 授权台账 + C8 typecheck/smoke，不伪造）。
> **本波边界**：**不跑 live、不起 dev、不重启共享核 4096 / 共享桥 8770、不写 `public/` / `current-note` / 用户 `DECISION_SHEET`、不写 f26 未释放面、不 git、不调用 question**。madoka 写面 TK-2 `f26→f28` 已轮到 f28；本批只消费门控，不写 f26 madoka 写面。U0 TK-3 本支线使用。cherry 只写 f28 自有 H 组（`useTopicState.ts` / `useMessageOperations.ts` / i18n 未用），不写 f26 N 组、不写 `useTopic.ts`/`Sessions.tsx`/`AgentNavbar`。
> **四锚已读（重入闸门）**：2026-11-08 逐份读原文——`spec.md` / `topology.md` / `tasks.md` / `checklist.md` + `note.md`（至 URSL 段）；另读 `s5-finalization/ledger/decision_reconciliation/{DECISION_ALIGNMENT,S5_REPLAN_v2}.md`（W4 段 / 03 卷）、`s5-finalization/ledger/branch_gap_audit.md`（f28 行 / C10 行）、`f26/ledger/{w4m1_impl_brief,w4m1c_c5_brief}.md`、`f28/ledger/s_c3_package.md`、`f28` 现有代码、`test_reports/f28/closeout_package.md` Q1–Q7。
> **叶 task_id**：主线程内联（未拉叶；单线程可闭合，文件写面需 lead 自控）。**非声明**：本 brief **不宣称** f28 / C3 / C5 / C6 / C7 / C8 闭合，不宣称任何 live/产品 PASS；三值以证据原文为准。

---

## 〇、首屏结论（逐项）

| 项 | 目标 | 状态 | 证据 |
|---|---|---|---|
| **Q3 / C3** | 生产 handler 消费 `map_error`，用户可见错误语义化 + 保留内部错误码 | **代码+静态 GREEN（live 未跑）** | `py_green`（18P/4S）+ `py_red`（3F 预期） |
| **Q5 / C5** | 缓存回收 + home 路径 | **代码+静态 GREEN（live 未跑）** | `c5_green2`（20P）+ `c5_red2`（1F 预期）+ `c5_ops_green`（16P） |
| **Q6 / C6** | 内容哈希 + provider-model 入 compact 键 + 锁 + 旧账本迁移 | **代码+静态 GREEN（live 未跑；旧 live 证据作废）** | `py_green` + `py_regress`（58P/5S/35 sub） |
| **Q7 / C7** | C7 授权台账 | **补证骨架（C7 仍当前不可判定）** | `w4m2/c7_public_authorization_ledger.md` |
| **Q7 / C8** | typecheck/smoke | **smoke PASS；typecheck BLOCKED(resource)** | `import_smoke2` PASS；`typecheck_web/node` BLOCKED |
| **madoka 令牌消费** | f28 能力消费 f26 madoka 门控/令牌 | **代码+静态 GREEN** | `py_green`（madoka 3 用例） |

**public 越界 = 零**（未写 `public/`）；**无 s0601**。

---

## 一、Q3 · 生产 `map_error` 消费（错误语义化）

### 实现
- `u0_http_bridge.py`：
  - `_kernel_status_from_exc(exc)`：从 U0 异常 message 的 `HTTP <code>` 解析核状态。
  - `_capability_error_payload(exc, capability)`：调 `u0_session_capability_bridge.map_error(...)` 得到 `{category, retryable, message}`；**用户可见 `message` = 分型语义文案**（`body=None`，不把核原始 body 当用户文案）；**内部保留** `internal.{name,message,status,code}`（异常 `error_code` 保留）。
  - `_forward_capability` 捕获转发异常，按 `error_status(exc)` 发送语义载荷（不再抛通用 `{name,message}`）。
- 分型映射：ValueError→invalid；核 404→not_found；400/422→invalid；409→conflict；5xx→server(retryable)；连接失败无状态→network(retryable)；超时→server(retryable)。
- 保留边界：`map_error` 分型规则唯一来源仍在 `u0_session_capability_bridge`，桥层不复制。

### 证据
- `test_reports/f28/w4m2/py_green`（GREEN，18P/4S，2.10s）。
- `test_reports/f28/w4m2/py_red`（RED 预期，3F/19P，2.61s；含 `test_red_first_raw_message_leaked`）。
- 用例：语义 invalid/not_found/server/network、内部 code 保留、HTTP 状态解析、红先证。

### 未落
- **live 未跑**：真实核错误形状 / 渲染层 UI 呈现未取证（本波禁 live）。
- R1 `regenerate` 路由字面哨兵（C1 既有残余，本批未改，属文档/矩阵口径）。

---

## 二、Q5 · 缓存回收 + home 路径

### 实现（f28 自有 H 组）
- `hooks/useTopicState.ts`：
  - 缓存值版本化 `{v:2,state,ts,scope}`（兼容旧纯字符串）；`ts=0` 旧值视为不过期。
  - `readPersistedTopicState(topicId, now, ttl)`：非法/过期即顺手回收。
  - `reclaimTopicStateCache({validHomeTopicIds?, now?, ttlMs?})`：回收 malformed/过期；给出有效 home 集（非空）时回收**已删除 home 话题**的 home-scope 键；agent-scope 只按 TTL（不误删）。
  - `listPersistedTopicStateKeys()` / `EUREKA_TOPIC_STATE_CACHE_TTL_MS`（7 天）。
  - `useTopicState()` 订阅 `state.assistants.assistants`，topic 集合变化自动回收 home-scope 陈旧键（home 路径缓存回收）。
- `hooks/useMessageOperations.ts`：`writeTopicStateMarker` 按 `isAgentSessionTopicId` 标注 `scope`（home/agent）。

### 证据
- `test_reports/f28/w4m2/c5_green2`（PASS，20 passed，20.85s；`--no-file-parallelism --maxWorkers=1`）。
- `c5_red2`（RED 预期，1 failed，19.17s）；首跑 `c5_red` = BLOCKED(resource, D-T4)，复跑通过（如实登记）。
- `c5_ops_green`（`useMessageOperations.f28.test.ts` 16 passed，19.31s；格式升级后 raw 断言同步）。
- 用例：写读回环、legacy 兼容、已删除 home 回收、agent 不误删、TTL、malformed、clear、空集保护、红先证。

### 未落
- **live 未跑**：reload / topic 删除真实 UI 未取证（C5-2 live 仍待资源窗）。
- `useTopic.ts` 零改动（命名链归 f29）；`pages/home/Tabs/index.tsx` 未改（home 透传既有）。

---

## 三、Q6 · 内容哈希 + provider-model 入 compact 键 + 锁 + 旧账本迁移

### 实现
- `u0_http_bridge.py`：
  - `compact_boundary_targets(messages, model_ref=None)`：新格式 `content-v2-<count>-<sha1(id+parts内容)[:16]>-<provider>_<model|nomodel>`；**内容签名含 parts**（修 O3：编辑 part 改键）；**provider-model 维度**；仍排除 compaction 消息；空会话 `content-v2-0-empty`；键段 sanitize 去 `:`。
  - `_fetch_compact_boundary_targets(session_id, model_ref, fetch)`；`_handle_session_summarize` 传已解析 `{providerID, modelID}`。
- `u0_capability_ledger.py`：
  - `interprocess_key_lock(key)`：**目录锁**（`os.mkdir` 原子）+ stale 回收（默认 120s）+ 有界等待（默认 30s）；超时/异常**降级**为进程内锁并告警；`finally` 释放。`_forward_kernel` dedupe 路径与进程内 `_capability_key_lock` 叠加。
  - `is_legacy_compact_key` / `migrate_legacy_compact_keys`：旧格式 compact 活跃行 **append-only tombstone**（reason `legacy_compact_key_migrated`），幂等；**不伪造新键**（加载期无会话内容）。
- `main()` 启动时执行一次旧键迁移（失败不阻断启动）。

### 证据
- `test_reports/f28/w4m2/py_green`（Q6 用例：v2 格式/空/part-edit 改键/provider-model 改键/压缩稳定/legacy 检测/migrate tombstone/锁获取释放/stale 回收 + 红先证）。
- `py_regress`：cross-layer / ledger / bridge / routes = 58 passed / 5 skipped / 35 subtests。
- 旧测试同步：`test_f28_cross_layer_idempotency.py` 空会话断言 → `content-v2-0-empty`。

### 未落 / 残余（重要）
- **旧 live 证据作废**：键格式从 `content-<count>-<hash>` → `content-v2-...`，C6 既有 live PASS 不再适用；**必须 live 重跑**（本波禁 live）。
- **跨进程锁为目录锁**：异常/超时降级为进程内锁（可用性优先）；多桥/多进程极端竞争下的最终一致性**未 live 取证**，登记残余。
- **旧账本迁移 = 失效而非重写**：旧 compact 键被 tombstone（不回放旧摘要）；如人类要求「保留旧回放」需另批（需会话内容重算新键）。
- `_model_segment` 对 provider/model 做 sanitize；极短/极长模型名不影响唯一性（hash 仍含内容），未单独取证。

---

## 四、madoka 令牌消费

### 实现
- `_forward_capability` 前置 `_madoka_gate.is_madoka_enabled()`（消费 f26 单一状态源，不复制状态）：chat 态返回 **503** `{error:{code:"madoka_inactive", capability, message}}`，不转发、不构造请求；eureka 态正常。
- 与既有 `_handle_session_summarize` 的 `compaction_available` 组合门叠加（chat 态 403/503 一致不可达）。
- **令牌边界**：TK-2 madoka 写面已轮到 f28；本批**只消费门控**，未写 f26 `modules/模块3` madoka 写面；未重启共享桥（8770 部署面按静态设计/准备，见 §六）。

### 证据
- `py_green` madoka 3 用例：chat 态 503 `madoka_inactive` + capability 保留；eureka 态 build 错走 `map_error`；红先证（chat 态若仍转发则失败）。

### 未落
- chat 态 503 的 UI 呈现未 live 取证。
- **8770 部署面**：本批代码未在共享桥进程生效（未重启）；部署需 TK-6 协同窗口（s_c3_package §四 迁移包），本批只做静态设计/准备。

---

## 五、Q7 · C7 授权台账 + C8 typecheck/smoke

### C7（补证骨架，不伪造）
- `test_reports/f28/w4m2/c7_public_authorization_ledger.md`：public 变更 → CHANGELOG 授权链映射（f28 I4 / URSL / f39 / f34 / f37 / f26）；**逐文件 sha256 标 `待 Geass 独立复核`**（E-C7-1/E-C7-4）；**C7 仍当前不可判定**（无 pre-f28 字节基线；`opencode/` 零改动为弱闭合）。
- 不写 `public/`、无 s0601。

### C8
- **import smoke PASS**：`test_reports/f28/w4m2/import_smoke2`（8 checks：桥导入 + Q3/Q6/madoka 符号；1.06s）。
- **typecheck BLOCKED(resource)**（不伪造）：
  - `typecheck_web`：child RSS 1722.4MB > 1536（`typecheck_web/resources.json`），BLOCKED。
  - `typecheck_node`：child RSS 1532.2 + adapter ≈1559 > 1536，BLOCKED（`typecheck_node/resources.json`）。
  - 按 §4.13 重载运行器例外 **不得再高**；未改写成 PASS。
- 说明：cherry 另两个 f28 测试（C5/c5_ops）已在 1536 内 GREEN（1482 / 1410 / 1427 MB）。

### 未落
- typecheck 全绿未取得（资源门）；typecheck 基线归属仍按 f27/f34 owner / 人类裁。
- C7 逐文件哈希/授权确认须 Geass/人类提供。

---

## 六、8770 部署面（静态设计/准备，不重启）

- **不重启**：本批未触碰共享桥 8770 / 共享核 4096。
- 本批新增/改动若要进入生产桥，需 **TK-6 协同窗口**（`s_c3_package §四` 迁移包）：
  - Q3/Q6/madoka 代码在 `u0_http_bridge.py` / `u0_capability_ledger.py`；
  - 部署后需回归：`GET /api/capability/semantics` 200/12；compact 同边界回放 / 编辑 part 改键 / 换模型改键；同 key 同 child；madoka chat 态 503。
- **风险**：部署会连带 11-07 他车道变更（F3-A mode token/audit 等）；须联合窗口 + 各 owner ack（R-1）。**本批未执行**。

---

## 七、改文件清单

**新增**
- `modules/模块0_核适配层/test_f28_w4m2_q3_q6.py`
- `.trae/documents/20261108_模块0_f28W4M2_Q3Q5Q6Q7实现.md`
- `test_reports/f28/w4m2/import_smoke.py`
- `test_reports/f28/w4m2/c7_public_authorization_ledger.md`
- `.trae/specs/f28-capability-fusion/ledger/w4m2_impl_brief.md`（本文件）

**修改**
- `modules/模块0_核适配层/u0_http_bridge.py`（Q3 / Q6 / madoka / 启动迁移）
- `modules/模块0_核适配层/u0_capability_ledger.py`（Q6 锁 + 旧键迁移）
- `modules/模块0_核适配层/test_f28_cross_layer_idempotency.py`（空键格式同步）
- `cherry-studio-v1.9/src/renderer/src/hooks/useTopicState.ts`（Q5）
- `cherry-studio-v1.9/src/renderer/src/hooks/useMessageOperations.ts`（Q5 scope）
- `cherry-studio-v1.9/src/renderer/src/hooks/__tests__/useTopicState.f28.test.ts`（Q5 测试）
- `cherry-studio-v1.9/src/renderer/src/hooks/__tests__/useMessageOperations.f28.test.ts`（格式同步）
- `.trae/specs/f28-capability-fusion/{spec,tasks,checklist,note}.md`（append-only）

**未改（越界声明）**：`public/**`、`current-note.md`、`DECISION_SHEET.md`、`opencode/**`、f26 `modules/模块3` madoka 写面、f26 cherry N 组、`useTopic.ts`、`Sessions.tsx`、`AgentNavbar`、共享核/桥进程。

---

## 八、测试证据（全部经 F40 唯一入口）

| 运行 | evidence-dir | 结果 | wall |
|---|---|---|---|
| Python Q3/Q6/madoka GREEN | `test_reports/f28/w4m2/py_green` | PASS（18P/4S） | 2.10s |
| 同上 RED（`F28_W4M2_RED_FIRST=1`） | `py_red` | FAIL（预期红，3F/19P） | 2.61s |
| Python 回归 | `py_regress` | PASS（58P/5S/35 sub） | 2.10s |
| C5 cherry GREEN | `c5_green2` | PASS（20P） | 20.85s |
| C5 cherry RED | `c5_red2` | FAIL（预期红，1F） | 19.17s |
| C5 ops 回归 | `c5_ops_green` | PASS（16P） | 19.31s |
| import smoke | `import_smoke2` | PASS（8 checks） | 1.06s |
| typecheck:web | `typecheck_web` | BLOCKED(resource 1722.4MB) | 5.46s |
| typecheck:node | `typecheck_node` | BLOCKED(resource ≈1559MB) | 3.77s |

- **F40 参数**：Python `case=120/whole=120`；cherry `--rss-limit-mb 1536 --approval-ref W4-M2-f28-static-20261108` + `--no-file-parallelism --maxWorkers=1 --minWorkers=1`；typecheck `--rss-limit-mb 1536 --approval-ref W4-M2-f28-typecheck-20261108`。
- **红先证（两跑制）**：Python 3 反事实 failed / 19 passed；cherry 1 反事实 failed → 判据非恒真。
- **器械自检**：适配器记录 spawn argv / cwd / resources / orphans；F40 PASS/FAIL/BLOCKED 六值如实。
- **未跑**：live / dev / CDP / MDLT（通道 B）；typecheck 全绿（资源门）。

---

## 九、残余 / 依赖（显式三值）

| # | 残余 | 三值 | 归属 |
|---|---|---|---|
| R1 | Q3 live（真实核错误 + UI 呈现） | **未闭合（未跑）** | W5 live 窗 |
| R2 | Q5 live（reload / topic 删除真实 UI） | **未闭合（未跑）**；C5-2 仍待资源窗 | W5 live 窗 |
| R3 | Q6 live 重跑（键格式变更，旧 C6 live 作废） | **未闭合（必须重跑）** | W5 live 窗 |
| R4 | Q6 跨进程锁极端竞争最终一致性 | **残余（登记）** | 人类/后续批 |
| R5 | Q6 旧账本迁移=失效（非保留回放） | **已按 Q6=B 语义实现**（如需保留回放另批） | 人类/后续批 |
| R6 | 8770 部署面未生效（未重启） | **BLOCKED（协同窗口）** | TK-6 协同 |
| R7 | C7 逐文件 sha256 / 授权确认 | **当前不可判定（待 Geass/人类）** | Geass + 人类 |
| R8 | C8 typecheck 全绿 | **BLOCKED(resource)** | 归属方 / 资源窗 |
| R9 | madoka chat 态 503 UI 呈现 live | **未闭合（未跑）** | W5 live 窗 |

**不宣称**：C3 / C5 / C6 / C7 / C8 / f28 闭合、任何 live/产品 PASS、8770 生效、人类签收。

---

## 十、三段交接 + wall

- **(1) 工程过程**：读四锚 + 裁决对齐 + W4-M1/M1c + s_c3_package + closeout Q1–Q7 + 现有代码 → Q3 错误语义化 → Q6 键/锁/迁移 → madoka 门控 → Q5 缓存回收 → 测试（GREEN/RED）→ Q7 台账 + smoke/typecheck → brief + 四锚 append。
- **(2) 交接状态**：**未闭合（代码+静态证据达成；live/部署/typecheck 残余）**。Q3/Q5/Q6/madoka 代码 + 静态 GREEN；Q7 C7 骨架 + C8 smoke PASS / typecheck BLOCKED。
- **(3) 最终结果**：见 §七 改文件 + §八 证据；`public/` / `current-note` / f26 写面 / 共享面进程零改动。
- **wall**：F40 有效测试累计 ≈ 2.10 + 2.61 + 2.10 + 20.85 + 19.17 + 19.31 + 1.06 = **67.2s**；typecheck BLOCKED 5.46 + 3.77 = 9.23s（未 PASS）；加首跑 `c5_green`(4.58 BLOCKED) + `c5_red`(19.1 BLOCKED) + `typecheck` 复跑试次。**无 live / 无 dev / 无端口占用 / 无共享核桥触碰 / 无无界循环**；单次 ≤5min；全程经 F40。
