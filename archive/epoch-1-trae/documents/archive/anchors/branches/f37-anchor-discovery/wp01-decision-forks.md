# WP-01 四决策呈裁（契约冻结前）

- 日期：2026-11-13
- 状态：**待人类裁决**（未裁决前，五类契约保持草案，不得宣称冻结）
- 任务：f37-anchor-discovery · WP-01 契约冻结
- 上游证据：`wp01/S0601_DRAFT.md`、`wp01/contracts/CHANGELOG.draft.md`、`wp01/contracts/**`、`wp01/evidence/**`、GN-004 `ses_e2af571b0ffer0fRD3gNNpYUt6`（CAUTION-PASS，HARD=0 / SOFT_BLOCK=0）
- 推荐组合：**1A / 2A / 3A / 4A**

---

## 0. 一页结论

| # | 决策 | 推荐 | 一句话 |
|---|---|---|---|
| 1 | 五类契约落位路径 | **A 独立族 `public/schema/anchor_discovery/`** | 新规则单独一本手册，不塞进已冻结的旧手册 |
| 2 | 草案自拟枚举是否冻结 | **A 按草案冻结** | 状态词用固定门牌号，机器能判；后续新增走 MINOR |
| 3 | `content_oid` 是否可空 | **A 保留可空** | 目录卡允许写「内容暂缺」，但卡本身不能消失 |
| 4 | O-7 四项派生字段是否入 1.0.0 | **A 四项全纳入** | 对账单一次写全：错误码、已完成片数、总数、纳入数 |

**为什么不自行拍板**：这四项都落在 `public/schema/`，是公共契约；一旦 Geass 写入并经人类门冻结，后续修改要走 MINOR/MAJOR，成本和影响面都会放大。它们又不是纯实现细节，而是「契约长什么样、消费者怎么机判」的设计意图选择，所以必须呈裁。

---

## 1. 背景：这四件事为什么现在必须定

WP-01 是 Homura's Gun 落地的**第一道门**。它要把五类跨层契约冻结到 `public/schema/`：

- `ChangeRecord`：CUI 与 HTM1 唯一的「变更词表」；
- `AnchorRecord`：HTM1 索引行（身份与元数据分离）；
- `InjectionSegment`：注入段的唯一格式；
- `PendingCandidate`：Homura 降级时的持久候选；
- `ShardManifest` / `Readiness`：reader 的「未就绪」契约。

这五类契约是后续 WP-02..WP-08 的共同地基。地基的「形状」一旦冻结，后面所有实现、测试、对账都按它来。现在不定，WP-02..WP-08 就不能开工；现在定错，后面就要用 MINOR/MAJOR 反复补口，正是我们想避免的「边做边改契约」。

草案、44 案合法/非法测试、双喂测试、GN-004 审查都已完成。剩下的是四个**spec 没有逐字写死、但会影响公共契约形状**的选择。下面逐项解释。

---

## 2. 分叉 1：五类契约放哪个目录

### 背景

现有 `public/schema/anchor/` 已经冻结了一族锚点契约（`anchor.schema.json`、`anchor_header.schema.json`、`anchor_adapter.interface.json` 等），有独立的 `$id` 命名空间和 CHANGELOG。WP-01 新增的五类是**锚点发现层**的契约，和现有 `anchor/` 有语义关联，但不是同一族。

### 关键

这个决定控制三件事：

1. 新契约的 `$id` 命名空间；
2. CHANGELOG 与版本节奏是否和 `anchor/` 混在一起；
3. 以后改新契约时，会不会误碰已冻结的 `anchor/**`。

### 选项

**A. 独立族 `public/schema/anchor_discovery/`（推荐）**

- 5 个文件：`change_record.schema.json`、`anchor_record.schema.json`、`injection_segment.schema.json`、`pending_candidate.schema.json`、`shard_manifest.schema.json`。
- `$id` 前缀：`urn:eureka:anchor-discovery:*`。
- 新增 `public/schema/anchor_discovery/CHANGELOG.md`，并在 `public/schema/CHANGELOG.md` 加一行族索引。
- 不动 `public/schema/anchor/**`。

**B. 挂 `public/schema/anchor/`**

- 五类文件直接放进现有 `anchor/` 族。
- `$id` 需要扩展现有命名空间。
- CHANGELOG 与 `anchor/` 共用。

### 权衡

| 维度 | A 独立族 | B 挂 anchor/ |
|---|---|---|
| 变更隔离 | 强：新族独立版本线 | 弱：两族节奏混同 |
| 误碰已冻结契约的风险 | 低 | 中高 |
| 目录数量 | 多一个 | 少一个 |
| 消费者查找 | 按族查找，边界清晰 | 一个目录里混两类语义 |
| 后续 MINOR/MAJOR | 只动新族 | 可能连带旧族 |
| 与现有约定的一致性 | 与 `anchor/` 分族一致 | 需要解释「为什么这次不独立」 |

### 通俗解释

把 `public/schema/` 想成图书馆的规则手册架。`anchor/` 是已经装订好、盖过章的一本旧手册。WP-01 的新规则是另一套规则：是**单独装订一本新手册**（A），还是**把新页塞进旧手册**（B）。单独一本，旧手册不受影响，新手册可以自己迭代；塞进旧手册，每次改新页都可能要重新装订整本旧书。

### 推荐与理由

**A**。理由：新五类是发现层契约，生命周期和 `anchor/` 不同；独立族能把「冻结」和「演进」隔开，回退也只需删新族，不动旧族。GN-004 的独立复算也按 A 的口径验证过。

### 若选 B 的影响

- 需要把 5 个 `$id` 并入 `anchor/` 命名空间；
- `anchor/CHANGELOG.md` 要混写两类变更；
- 后续任何新族变更都可能触发对已冻结 `anchor/**` 的复核；
- 回退时不能整族删除，只能逐文件回退，风险更高。

### 回退

A 的回退：删除 `public/schema/anchor_discovery/**` + 撤销族索引行；不碰 `anchor/**`。
B 的回退：逐文件撤销，且要确认没有误改 `anchor/**`。

---

## 3. 分叉 2：草案自拟的枚举要不要现在冻结

### 背景

spec 对三个枚举只给了部分值：

- `PendingCandidate.pending_reason`：spec 只显式给了 `queue_full`；
- `PendingCandidate.state`：spec 只显式给了 `ESCALATED`；
- `Readiness.not_ready.reason`：spec 只规定了 `not_ready(reason)` 的形态，没有列 reason 值。

草案补全为：

- `pending_reason ∈ {homura_unavailable, queue_full, awaiting_human, preflight_pending, other}`
- `state ∈ {pending, escalated, formalized, expired, dropped}`
- `Readiness.reason ∈ {partial, pending, building, missing_manifest, no_checkpoint}`

### 关键

这个决定控制「消费者能不能机判」。枚举固定，消费方可以写 `if reason == "queue_full"`；自由字符串，消费方只能做模糊匹配，契约就弱了。

### 选项

**A. 按草案冻结（推荐）**

- 三个枚举一次定死；
- 未来新增值走 MINOR（新增可选值），消费方按「未知值降级」处理。

**B. 本批收敛为 `minLength:1` 自由字符串，WP-05 再冻结**

- 1.0.0 不约束具体值；
- WP-05 实现四值/降级时再定枚举，届时走 MINOR。

**C. 你逐项指定值**

- 你给三组具体值，我按你的值改 schema 和测试。

### 权衡

| 维度 | A 冻结 | B 自由字符串 | C 你指定 |
|---|---|---|---|
| 消费者机判 | 强 | 弱 | 取决于你给的值 |
| 1.0.0 契约稳定性 | 高 | 低（后续必改） | 高 |
| 实现灵活度 | 中（新增走 MINOR） | 高 | 中 |
| 测试强度 | 强（非法值拒绝） | 弱（只拒空串） | 强 |
| 返工风险 | 低 | 高（WP-05 必改契约） | 低 |

### 通俗解释

枚举就像门牌号。固定枚举 = 每条街的门牌号是规定好的，邮递员（消费者）一眼能找到；自由字符串 = 每家门口自己手写一个词，人能猜，机器容易送错。B 的意思是「先不装门牌，等 WP-05 再装」，那这段时间消费者只能靠猜。

### 推荐与理由

**A**。理由：这三个枚举是状态机的对外词表，越早固定，WP-05/06 的实现和测试越稳；新增值走 MINOR 的成本很低，不需要现在留一个「自由字符串」的过渡态。草案的值已经覆盖 spec 语义，GN-004 也按这套值做了测试。

### 若选 B 的影响

- `PendingCandidate` / `Readiness` 的非法值测试要放宽为「只拒空串」；
- WP-05 必须再走一次 MINOR 补枚举；
- 消费方在 WP-05 前不能依赖具体值，只能做字符串透传。

### 若选 C

请给出三组值；我会同步改 schema、CHANGELOG、44 案测试，并重新跑红先证与双喂。

---

## 4. 分叉 3：`content_oid` 是否允许为空

### 背景

`AnchorRecord` 和 `PendingCandidate` 都有 `content_oid`。当 D2 只读到头部、内容不可达（CAS 缺失、权限、跨卷）时，索引行仍然应该存在，但内容指纹可能拿不到。

### 关键

这个决定控制「索引行能不能在内容不可达时存在」。可空 = 先登记身份，内容指纹后补；非空 = 必须先拿到内容指纹才能登记，或者另设一个「内容不可用」标记。

### 选项

**A. 保留可空（推荐）**

- `content_oid` 允许 `null`；
- 非 null 时，消费方负责核对「与内容层一致」；
- 内容不可达时，索引行仍存在，`source_state` / `origin` 表达可信度。

**B. 收紧为非空 + 另设 `content_unavailable` 标记**

- `content_oid` 必须非空；
- 内容不可达时，写 `content_unavailable=true` 或类似标记，但仍要有一个占位值。

### 权衡

| 维度 | A 可空 | B 非空+标记 |
|---|---|---|
| 内容不可达时能否登记 | 能 | 需要额外标记/占位 |
| 消费方复杂度 | 中（判 null） | 中（判标记） |
| 契约强度 | 中 | 强（强制有值） |
| 与 D2/CAS 缺失场景的贴合 | 高 | 低（可能落不下去） |
| 误用风险 | 低（null 语义明确） | 中（占位值可能被误当真实指纹） |

### 通俗解释

目录卡上有一栏「内容指纹」。A 允许写「暂缺」，卡还在，读者知道这本书暂时找不到内容；B 要求必须写一个指纹，找不到就写「内容不可用」并盖个章。A 更贴合「先登记、后补内容」的真实情况；B 更严格，但在内容仓库缺页时容易把「没有指纹」变成「必须编一个占位指纹」，反而增加误判。

### 推荐与理由

**A**。理由：发现层的职责是「先发现声明、登记身份」，内容真值归 CUI/CAS；内容不可达是正常状态，不应阻止索引行存在。`source_state` 已经能表达可信度，`content_oid=null` 的语义清晰，消费方只需在非 null 时核对。

### 若选 B 的影响

- `AnchorRecord` / `PendingCandidate` 的 `content_oid` 改为 `minLength:1`；
- 需要新增 `content_unavailable` 字段并定义其与 `content_oid` 的互斥/共存规则；
- 44 案测试要增加「内容不可达」的合法/非法用例；
- 可能与 PRE-F4 的 `partial` 读闸和 CAS 缺失场景冲突，需要额外适配。

---

## 5. 分叉 4：O-7 四项派生字段是否纳入 1.0.0

### 背景

GN-004 指出草案比 spec 字面多了四个字段，它们都能从 spec 语义推出来，但 spec 没有逐字列名：

| 字段 | 来源 | 作用 |
|---|---|---|
| `ShardManifest.error_code` | `Readiness.failed(error_code)` 派生 | 片失败时带错误码，便于对账/告警 |
| `InjectionSegment.coverage.complete_shard_count` | spec I-7「complete_shard_count」 | 已完成片数，判断覆盖度 |
| `InjectionSegment.coverage.k_total` | spec「k_truncated=true + 计数」 | 截断前的候选总数 |
| `InjectionSegment.coverage.k_included` | spec「k_truncated=true + 计数」 | 实际纳入数 |

### 关键

这个决定控制「对账/截断信息是否在 1.0.0 就有地方落」。不纳入，`failed` 和 `k_truncated` 的语义就不完整，后面要靠 MINOR 补；纳入，1.0.0 一次到位，但字段比 spec 字面多。

### 选项

**A. 四项全纳入 1.0.0（推荐）**

- `ShardManifest.error_code`：`failed` 时必填；
- `InjectionSegment.coverage.complete_shard_count`：complete 时可用于对账；
- `coverage.k_total` / `k_included`：`k_truncated=true` 时必填。

**B. 全部不纳入，后续 MINOR 补**

- 1.0.0 严格按 spec 字面；
- `failed` 的 manifest 不带错误码；`k_truncated` 只有布尔，没有计数。

**C. 只纳入 `error_code` + `k_total` + `k_included`**

- `complete_shard_count` 留到 WP-06（冷启动分片/manifest 实现时再补）。

### 权衡

| 维度 | A 全纳入 | B 不纳入 | C 三项 |
|---|---|---|---|
| `failed` 可诊断性 | 强 | 弱 | 强 |
| 截断可解释性 | 强 | 弱 | 强 |
| 覆盖度可对账 | 强 | 弱 | 中（缺 complete 片数） |
| 1.0.0 与 spec 字面一致 | 略超（但可推导） | 完全一致 | 略超 |
| 后续 MINOR 次数 | 0 | 至少 1 次 | 1 次（补 complete_shard_count） |
| 实现/测试工作量 | 中 | 低 | 中 |

### 通俗解释

对账单上要不要多写四栏：错误码、已完成片数、候选总数、实际纳入数。不写（B），出了问题只能看到「失败/截断」四个字，不知道失败在哪、截断了多少；写全（A），一眼能对账。C 是写三栏，少写「已完成片数」，冷启动分片时再补。

### 推荐与理由

**A**。理由：这四个字段不是新语义，是 spec 已有语义的落点；`failed` 没有 `error_code`、`k_truncated` 没有计数，契约就是「半句话」，消费方无法对账。1.0.0 一次写全，避免 MINOR 补口；GN-004 也按这四项做了测试。

### 若选 B 的影响

- 从 5 个 schema 删除四个字段；
- 44 案测试中「`failed` 缺 `error_code` 拒绝」「`k_truncated` 缺计数拒绝」等用例要删除或改为「未来 MINOR」；
- WP-08 对账时无法从 manifest/segment 直接拿到错误码和截断计数。

### 若选 C

- 保留 `error_code`、`k_total`、`k_included`；
- 删除 `complete_shard_count`；
- WP-06 再走 MINOR 补；
- 测试同步调整。

---

## 6. 推荐组合与影响

推荐：**1A + 2A + 3A + 4A**。

| 组合 | 结果 |
|---|---|
| 全 A | 契约一次冻结，独立族、枚举可机判、内容不可达可登记、对账字段完整；WP-02..08 可直接开工 |
| 1B | 需要并入 `anchor/` 命名空间，后续变更可能连带旧族 |
| 2B | 消费者暂时不能机判枚举，WP-05 必再改契约 |
| 3B | 内容不可达时索引行可能落不下去，需额外标记/占位 |
| 4B | `failed`/`k_truncated` 语义不完整，WP-08 对账缺字段 |
| 4C | `complete_shard_count` 留到 WP-06，届时再走 MINOR |

---

## 7. 裁决表（请勾选）

| # | 决策 | 你的选择 |
|---|---|---|
| 1 | 落位路径 | [ ] A 独立族 `anchor_discovery/`　[ ] B 挂 `anchor/` |
| 2 | 枚举 | [ ] A 按草案冻结　[ ] B 先自由字符串　[ ] C 逐项指定：______ |
| 3 | `content_oid` | [ ] A 保留可空　[ ] B 收紧非空 + `content_unavailable` |
| 4 | O-7 四项 | [ ] A 全纳入　[ ] B 全不纳入　[ ] C 只纳入三项 |

备注：________________________________________________

---

## 8. 裁决后的动作（不改变推荐也能执行）

1. 主线程先修正 O-1/O-2 台账：`tasks.md` / `note.md` 的 F-7/F-8 状态同步；把 `[P2] WP-02∥03∥04` 改为 F-7 的 **6 波**排程（`W1 WP-01 → W2 {02,04} → W3 03 → W4 {05,07} → W5 06 → W6 08`）。
2. 按裁决结果改五类 schema、CHANGELOG、44 案测试，重跑红先证/双喂。
3. 走 **s0601 MINOR + Geass + 人类门**，Geass 写 `public/schema/`；写入前不改任何 `public/**`。
4. 契约门通过后，进入 L1：`WP-02 ∥ WP-04`（F-7 的 W2），再 `WP-03`（W3）；不按旧 `[P2]` 三并行。

---

## 9. 证据指针

- 草案与选项：`wp01/S0601_DRAFT.md` §六；`wp01/contracts/CHANGELOG.draft.md` §2–§4。
- 五类 schema：`wp01/contracts/*.schema.json`（sha256 见 `wp01/contracts/artifacts/wp01_schema_digests.json`）。
- 测试：`wp01/evidence/**`；F40 `run_id=20261113T130602Z_12248`；44 案（20 合法 / 24 非法）；双喂 3 对差异 0。
- GN-004：`ses_e2af571b0ffer0fRD3gNNpYUt6`（CAUTION-PASS，HARD=0 / SOFT_BLOCK=0）。
- F-7：`wp01/f7/wave_derive.py` + `f7_waves.txt`（6 波最优，含反例）。
- F-8：`topology.md §10.1–§10.6`。

---

## 10. 裁决结果（2026-11-13，人类）

| # | 决策 | 人类选择 | 对草案/落地的影响 |
|---|---|---|---|
| 1 | 落位路径 | **B 挂 `public/schema/anchor/`** | 五类并入现有 `anchor/` 族；`$id` 对齐族内约定（`urn:eureka:anchor-<kebab>:v1`）；CHANGELOG 写入 `public/schema/anchor/CHANGELOG.md`；**不新建 `anchor_discovery/` 族**；不改既有 `anchor/*.schema.json` 结构 |
| 2 | 枚举 | **A 按草案冻结** | `pending_reason` / `state` / `Readiness.reason` 按草案值冻结；后续新增值走 MINOR |
| 3 | `content_oid` | **A 保留可空** | `AnchorRecord` / `PendingCandidate` 的 `content_oid` 允许 `null`；非 null 时消费方核对内容层 |
| 4 | O-7 四项 | **A 四项全纳入 1.0.0** | `ShardManifest.error_code`、`InjectionSegment.coverage.complete_shard_count`、`k_total`、`k_included` 全部纳入；`failed` / `k_truncated` 语义闭环 |
| 5 | `Readiness.not_ready.shard_id` | **放宽为可选** | 保留 `properties.shard_id` 但移出 `required`；有值时仍校验字符串；per-shard 时建议携带；spec 字面 `not_ready(reason)` 仍合法 |

**执行口径**：L0-B2/B3 叶已按 1B/2A/3A/4A + 第 5 项改五类 schema、CHANGELOG 草案、s0601 草案；**52 案（23 合法 / 29 非法）** + 双喂 3 对差异 0 + 红先证 52/52 + 族内共存 S6/S7 PASS；**仍不写 `public/**`**。随后走 s0601 + Geass + 人类门，Geass 落 `public/schema/anchor/`。契约门通过后按 F-7 的 6 波进入 L1（W2 = WP-02 ∥ WP-04）。
