# E-1 上游 fence 只读审计（TX W2 前置 · **只读，未改任何产品文件**）

> **裁决前提**：人类 E-1 = **A**「先修上游 fence（静默跳过 / claim 无条件覆盖），再 TX-2；未修完不得进 TX-3」。
> **本文件边界**：只做定位 + 影响 + 补丁方案 + 验证方案 + 文件级写面提案。**未修改任何 `opencode/**` 或 `modules/**` 文件。**
> **方法**：popper-sword-coding 步骤③（先假设、后证据、file:line，不臆造）；只读源码 + 现有测试文件清单。
> **日期**：2026-11-15。

## 一、结论先行（两句话）

1. **缺陷在 opencode 基线（legacy 真相面），不在新核 `modules/模块i_EurekaProkaryon`**：新核 `EventStore.append` 的 fence 门是**显式失败**（`EUREKA_FENCING_STALE`），并有 terminal-once 唯一索引兜底。
2. 因此 E-1 的修复面取决于 **TX-2 的写入路径归属**：走新核 → **无需改 opencode**（只需把"显式失败"锁成回归）；仍走 opencode → 必须补 3 处（owner 静默 return / claim 无条件覆盖 / remove 硬删）。

## 二、缺陷清单（file:line + 原文）

### F-1 `HARD` · owner 不匹配时**静默 return**（fencing 静默跳过）

`opencode/packages/core/src/event.ts:291-293`

```ts
if (input && row?.ownerID && row.ownerID !== input.ownerID) {
  return
}
```

- 语义：append 被**静默丢弃**，调用方收到"成功/无异常"，账本无行。
- 后果：旧 holder 在被接管后仍"写成功"→ 假成功、split-brain 不可观测、exactly-once 不可证。
- 调用链：`EventV2.append`（同上，位于 `replay`/`append` 事务体）→ 被 session 事件发布路径调用（`packages/core/src/session/*`）。

### F-2 `HARD` · `claim()` **无条件覆盖** owner

`opencode/packages/core/src/event.ts:525-532`

```ts
function claim(aggregateID: string, ownerID: string) {
  return db
    .update(EventSequenceTable)
    .set({ owner_id: ownerID })
    .where(eq(EventSequenceTable.aggregate_id, aggregateID))
    .run()
    .pipe(Effect.orDie)
}
```

- 语义：无 `expectedOwnerID` / 无 CAS / 无 token 比较；两个 holder 并发 claim，**后写者无条件胜**。
- 后果：接管不单调、旧 holder 保有权可被"抢回"、fencing 语义退化为最后写入者。

### F-3 `MEDIUM` · `remove()` **硬删两表**（终态可被抹除）

`opencode/packages/core/src/event.ts:514-523`；调用点 `opencode/packages/opencode/src/session/session.ts:626,630`（`remove(child.id)` / `events.remove(sessionID)`）。

- 与 F701 §7.1「真相热面 append-only、不得硬删」冲突；terminal 是不可变事实，若被 remove 则 replay/对账出现空洞。
- 与 TX 的 `TX_REPLAY_GAP` / decided-once 判定直接相关（FC-TX-5）。

### F-4 `对照项（无缺陷，新核）` · 显式 fence 门

| 位置 | 内容 |
|---|---|
| `modules/模块i_EurekaProkaryon/event/store.py:396-397` | `# step 3: fencing 门（显式失败，禁止静默）` → `self._assert_lease_active(...)` |
| `event/store.py:786-803` | `_assert_lease_active`：`row is None or state != "active" or actual_token != token` → `raise EventStoreError("EUREKA_FENCING_STALE", ...)`（带 `expected/actual/lease_state`） |
| `event/store.py:390-394` | 整个 append 在 `BEGIN IMMEDIATE` + `RLock` 内（同库单写者） |
| `event/store.py:421-427` | terminal 已存在 → `EUREKA_SESSION_TERMINAL`（拒绝一切后续 append） |
| `event/store.py:543-600` | `terminal(...)` 不绕过 append（走同一 fence 门） |
| `event/lease.py:73-116` | `acquire`：他人持有 → `EUREKA_LEASE_HELD`；同 holder 续租 token **+1** |
| `event/lease.py:122-148` | `renew`：旧 token 立即失效（`_assert_holder_token` 后 +1） |
| `event/lease.py:150-183` | `release`：token 匹配校验；重复 release 幂等 |
| `event/gateway.py:339-346` | 唯一写通道 `_op_append` → `store.append`（无第二条写路） |
| `event/ddl.sql:33-34` | `UNIQUE INDEX event_session_terminal_once ON event(aggregate_id) WHERE type='session.terminal'` |

> **审计判定**：新核**不存在**"fence 静默跳过 / claim 无条件覆盖"；`owner` 概念在 `event/store.py` 中零命中（grep `owner` = 0）。

### F-5 `INFO` · 需 PL 确认的归属问题（不改代码，只登记）

- 若 U0/桥仍以 opencode 事件面为「核真相」，则 F-1/F-2/F-3 直接落在 TX 取证链上（TX-2/3/5 判据不可兑现）。
- 若 TX-2 明确写新核 `EventWritePort.append`（推荐路径），则 F-1..F-3 属 **legacy 面**：不得以"先跑通再补"进入 TX-3；但也不应顺手改（AGENTS §4.2 基线零改动 + 人类裁决）。

## 三、对 TX 判据的影响

| TX 判据 | 走新核 | 走 opencode legacy |
|---|---|---|
| FC-TX-2.1 `terminal_count==1` | 可兑现（唯一索引 + 一次 append） | **不可兑现**（F-1 静默丢写/假成功） |
| FC-TX-2.2 无 post-terminal | 可兑现（`EUREKA_SESSION_TERMINAL`） | 部分（terminal 后 append 走 F-1 静默 return，表面"无 post-terminal"但实为**假绿**） |
| FC-TX-6.1 split-brain=0 | 可兑现（token 显式 + 单调） | **不可兑现**（F-2 无条件覆盖） |
| FC-TX-5.1 replay 无空洞 | 可兑现 | **不可兑现**（F-3 硬删） |

> **关键**：F-1 让"无 post-terminal"变成**假绿通道**——表面 0 条，实际是写被吞。因此 TX 的 live/并发取证必须同时断言"写入返回码 ∈ 成功集"与"账本行数"，不能只看计数为 0。

## 四、补丁方案

### 方案 A（推荐，若 TX 走新核）：**不补 opencode，锁新核回归 + 冻结 legacy**

1. 不改 `opencode/**`（符合 AGENTS §4.2 基线零改动）。
2. 在 `modules/模块i_EurekaProkaryon/event/test_event.py` **追加**回归用例（不新增写面文件）：
   - `A-1` 旧 token append → `EUREKA_FENCING_STALE`（反事实：断言成功必须红）。
   - `A-2` lease `released`/`draining` 时 append → `EUREKA_FENCING_STALE`。
   - `A-3` terminal 后 append → `EUREKA_SESSION_TERMINAL`（且计数不变）。
   - `A-4` 16 并发 append（同 token）→ 全部成功或明确 stale，无静默丢写（`deduped=false` 计数 + DB 行数一致）。
3. TX-2 在 `EventWritePort.append` 之上实现，**repo 内不留第二条写路径**（禁止直连 sqlite 或 opencode 事件面）。

### 方案 B（若 opencode 仍是 TX 写路径）：**最小改动 3 处**

| # | 文件 / 区段 | 最小改动 | 失败语义 |
|---|---|---|---|
| B-1 | `opencode/packages/core/src/event.ts:291-293` | `return` → `yield* Effect.die(new InvalidDurableEventError({type, message: "fenced: owner mismatch (expected X, actual Y)"}))`（或专用 `FencedEventError`） | 显式失败（禁止静默） |
| B-2 | `event.ts:525-532` `claim()` | 增加 `expectedOwnerID?: string \| null`；SQL 加 `.where(and(eq(aggregate_id), expectedOwnerID === null ? isNull(owner_id) : eq(owner_id, expectedOwnerID)))`；`changes === 0` → 显式 `FencingConflictError` | CAS；旧 holder 失败 |
| B-3 | `event.ts:514-523` `remove()` + `session.ts:626,630` | 默认 **deny**（terminal 已存在时抛 `InvalidDurableEventError`），或改为 tombstone（`deleted_at`，不删行） | 终态不可抹除 |
| B-4 | `opencode/packages/core/test/event.test.ts` | 新增 fenced/CAS/remove 三组用例（正例 + 反例） | 回归资产 |

> **B-2 的风险**：`claim()` 调用点需逐个核对（现有调用方可能依赖"无条件成功"）。**必须先把全部调用点列出再改**，否则会把"抢占"变成"启动失败"。写前须 PL 登记逐文件区段。

## 五、验证方案（两跑制 + 反事实）

| 用例 | 注入 | 断言（GREEN） | 反事实（RED 必红） |
|---|---|---|---|
| `V-F1` | 持有 token A 写入成功后，用旧 token 写入 | 返回 `FENCED/EUREKA_FENCING_STALE`；**DB 行数 +0**；返回码 ∉ `{200, success}` | `assert resp.ok is True` → 必须 `AssertionError` |
| `V-F2` | 16 并发 claim/append（两 holder 交错） | 恰好一个 holder 成功；另一侧显式失败；`split_brain == 0` | `assert success_count == 2` → 必红 |
| `V-F3` | terminal 后 append（含迟到 tool.result） | `EUREKA_SESSION_TERMINAL`/`TX_POST_TERMINAL_REJECTED`；`terminal_count == 1`；行数不变 | `assert post_terminal_count >= 1` → 必红 |
| `V-F4` | kill 旧 holder 进程后由新 holder 接管再写 | 接管 token 单调；旧 holder 进程回来写 → 显式失败；`terminal_count == 1` | `assert stale_write_ok` → 必红 |
| `V-F5` | `remove()` 调用（方案 B 下） | 拒绝或 tombstone；`replay` 无空洞（`seq` 连续） | `assert replay_gap == 0` 在删除后应红 |
| 器械自检 | — | 每案先证明"观测动作发生"：目标 PID/端口 owner、DB 连接确实打开、写入返回码被读取 | 自检不成立 → `UNDECIDABLE` |

- 时间墙：单案 ≤120s / 片 ≤300s / stall 30s / RSS ≤1024MB / avail ≥6144MB；经 F40 唯一入口。
- 并发/注入必须结构性（Popper 手法 #1/#2/#3），禁止 sleep 撞概率。
- 红归因锚三件套：缺陷栈（产品 file:line）+ 日志行（gateway counters / DB 行）+ 状态快照（前后账本计数、lease 行）。

## 六、文件级写面提案（**待 PL 登记后才可写**，本轮零写入）

### 方案 A（推荐）
| 文件 | 区段 | 动作 |
|---|---|---|
| `modules/模块i_EurekaProkaryon/event/test_event.py` | 文件末尾追加 4 个测试函数 | 只增测试 |
| （无产品文件改动） | — | — |

### 方案 B（若 opencode 为写路径）
| 文件 | 区段 | 动作 |
|---|---|---|
| `opencode/packages/core/src/event.ts` | L291-293（owner 分支） | 静默 return → 显式 error |
| `opencode/packages/core/src/event.ts` | L525-532（`claim`） | 增 `expectedOwnerID` CAS |
| `opencode/packages/core/src/event.ts` | L514-523（`remove`） | 拒绝硬删 / tombstone |
| `opencode/packages/opencode/src/session/session.ts` | L626、L630 | 适配 remove 新语义（或改 tombstone 调用） |
| `opencode/packages/core/src/event/sql.ts` | 若需索引支持 CAS（`owner_id` 读） | **仅当** B-2 需要一致性读时评估 |
| `opencode/packages/core/test/event.test.ts` | 追加用例 | 回归资产 |

> **红线**：`opencode/**` 属基线零改动区（AGENTS §4.2）。方案 B **必须先经人类裁决扩权**（现有唯一例外是 `tool/edit.ts`、`tool/write.ts` 的 S1 定向修复）。

## 七、风险与回退

| 风险 | 缓解 |
|---|---|
| 方案 B 改 claim 语义导致启动期抢占失败连锁 | 先列全调用点 + 灰度开关（默认严格）；回退 = 恢复无条件覆盖（保留显式错误日志） |
| 方案 A 下有人绕过 `EventWritePort` 直写 | 代码审计（grep sqlite/event 表直写）+ 静态断言；发现即阻断 |
| F-1 造成历史"假绿"证据 | 历史证据按 `evidence_annotations` 口径标注；新证据必须双源（返回码 + 行数） |
| 阻塞 TX 进度 | 方案 A 无需等待 opencode 裁决：TX-2 可直接基于新核推进（**但仍需人类确认 TX-2 写路径 = 新核**） |

## 八、给 PL 的待决项（选择题）

1. **TX-2 写路径**：① 新核 `EventWritePort`（推荐；方案 A，无需改 opencode）② opencode 事件面（方案 B，需人类扩权改基线）③ 双写（**否决**：第二真相）。
2. **remove() 处理**：① 拒绝硬删 ② tombstone ③ 维持现状并登记为已知风险（不推荐）。
3. **写面登记**：方案 A 仅 `test_event.py` 追加 → 轻量登记即可；方案 B 需逐文件区段登记 + 人类扩权。

---

## 九、执行回填（2026-11-15 · PL 裁决 E-1=A → 方案 A）

### 9.1 路径裁决（PL）

**TX-2 写路径 = 新核 `EventWritePort`（单一写路径）；`opencode/**` 零改动；缺陷面用回归锁死。**
⇒ F-1/F-2/F-3（opencode 基线）**本轮不修、不改**，仅登记为 legacy 面已知缺陷；TX 不依赖该路径。

### 9.2 已完成（方案 A）

| 项 | 内容 | 证据 |
|---|---|---|
| A-1 | 经 `EventWritePort` 用旧 token 追加 → `EUREKA_FENCING_STALE`，行数不变；新 token 可写 | `event/test_event.py::test_a1_port_append_with_stale_token_is_explicit`；`tx/tx2/evidence/E1-REGRESSION-LOCK/a1_a4_green.log` |
| A-2 | **过期但 state=active** 的租约（token 匹配）→ 显式拒绝 | 同上 `test_a2_expired_active_lease_is_rejected`；RED=`a2_red.log`（`DID NOT RAISE`） |
| A-3 | 经 HTTP 写通道，terminal 后追加 → **409 + `EUREKA_SESSION_TERMINAL`**，行数不变 | 同上 `test_a3_gateway_post_terminal_append_is_409` |
| A-4 | 16 并发同 token 追加 → 成功条数 == 落账行数（无静默丢写） | 同上 `test_a4_16_concurrent_appends_no_silent_loss` |
| 缺陷修复 | `store._assert_lease_active` 增 `expires_at_ms` 判定（`lease_state="expired"`），失败显式 | `modules/模块i_EurekaProkaryon/event/store.py:788-808`；RED→GREEN 见 `a2_red.log` / `a1_a4_green.log` |

> **A-2 是审计初版漏掉的真实缺陷**：改前只查 `state/token`，**不查过期** ⇒ 过期旧 holder 仍可写。
> 修复经"写测试 → 先红（`DID NOT RAISE`）→ 改 `expires_at_ms` 判定 → 转绿"闭环；根因归因 = 缺过期比较，非测试缺陷。

### 9.3 非恒真证明（消融，由独立复核叶 D 执行）

| 用例 | 消融动作 | 结果 |
|---|---|---|
| A-1 | fence 门改为静默 return | `DID NOT RAISE` |
| A-2 | 移除过期判定 | `DID NOT RAISE` |
| A-3 | 移除 terminal 守卫 | late append 返回 200 |
| A-4 | 改为静默丢写 | 成功 16 / 落账 15 |

（证据：`tx/review/D/VERDICT.md`；本仓 git 无 commit，归属以 mtime + 消融为准。）

### 9.4 仍未闭合

- **opencode 基线 F-1/F-2/F-3 未修**（按裁决不动）；若未来切换写路径 → 重开 E-1 走方案 B（需人类扩权）。
- `remove()` 硬删语义仍在 legacy 面（`event.ts:514-523`）；TX replay 判据走新核路径，不受其影响。
- "上游已修"**不成立**：准确表述 = "TX 不依赖该上游缺陷面 + 新核侧 fence 显式失败已锁"。
