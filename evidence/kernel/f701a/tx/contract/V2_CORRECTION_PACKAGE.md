# V2 修正包（E-9 · 草案，**未提交**）

> **状态**：`草案完成（待人类裁 / 待提交）`。**未提交、未批准**；`public/` 零写入；已提交的 `f701a-v2-terminal-20261115-01` **未改动、未重提**。
> 日期：2026-11-15。范围：**仅 1/7 schema**（`terminal_event`）两字段的可空性；其余字段/语义一律不动。

## 一、变更摘要（1/7 schema + pyi 说明）

| # | 文件 / 区段 | 变更 | 不变 |
|---|---|---|---|
| 1 | `schema/terminal_event.schema.json` → `properties.causation_id` | `type: ["string","null"]`（原 `"string"`）；**保留 `minLength:1`** | `required` 仍含该键；`$id`/1.0.0 注释不变；无新增字段 |
| 2 | 同文件 → `properties.correlation_id` | 同上 | 同上 |
| 3 | `pyi_diff_proposal.md`（提案侧） | `Required[str]` → `Required[Optional[str]]`（键必须存在、值可为 null） | **未写 public pyi** |
| 4 | `examples/terminal_event_null_causation.json`（新） | 合法样例：两字段 `null` | — |
| 5 | `fixtures/invalid/event_empty_causation.json`（新） | 非法样例：`causation_id=""`（minLength 拒） | — |
| 6 | `tests/tx1_contract_redgreen.py`（**测试资产，纯加法**） | 映射 +2（新样例/新反例）；新增 `R15`（旧语义拒 null）/`R16`（空串拒）/`R17`（缺键拒）/`G22`（nullable 契约） | **删除 0 条**；既有断言/夹具不变（无放宽） |

**JSON Schema 语义确认**：`minLength` **仅对 string 生效**；`null` 不受 `minLength` 约束 ⇒ `["string","null"] + minLength:1` 同时满足"可为 null、空串仍拒"。

## 二、理由（E-9 事实 + 与核/BP 口径对齐）

1. **事件模型事实**：`causation_id` / `correlation_id` 在核事件契约中是"可选因果链"字段；根事件（无上游）必然没有因果上游，强行要求非空会迫使生产者**编造**一个假 id，污染因果图。
2. **与核/BP 对齐**：核侧事件（J3 契约族）允许 null 因果；BP 透传时若本契约强制 string，桥只能伪造或丢字段——两者都违反"字段不丢/不造假"。
3. **D5 口径不冲突**：D5 要求"键必须存在 + 可空字段显式 null"。本次正是把"值"放宽为可空，**键仍 required**，与 D5 一致（缺键仍拒）。
4. **不动其他语义**：D1(set 256)/D3(600000)/D6(`scope.targets[]` required)/错误码集/状态机/消费矩阵一律不变。

## 三、影响面

| 消费方 | 影响 | 需要做什么 |
|---|---|---|
| TX-2/3 实现 | 写终态时可传 `null` 因果（无上游时） | 无需改逻辑；可选：根事件省略因果值 |
| BP（桥投影） | 透传 null 不再因 schema 校验失败而丢字段 | 映射表确认 null 透传（不得转成 `""`） |
| IS（UI） | 不直接读该字段 | 无 |
| INT（对账） | 因果链为 null 时不得当作"缺数据"报错 | 对账规则：null=无上游（合法） |
| 既有 `f701a-v2-terminal-20261115-01` | **不受影响**（未提交落地；本包为其修正候选） | 待人类裁：是否以 `-02` 替换 |

## 四、semver 判定

**保持 `1.0.0`（不升版）**，理由：
1. `public/schema/terminal/**` **从未落盘**（`public/schema/terminal` 不存在）⇒ 1.0.0 仍是**未发布草案**；对未发布契约的字段放宽不构成对存量消费者的破坏。
2. 若未来 1.0.0 已发布后做同类变更：按 rules-3 §六，`type` 收窄/放宽属 **MAJOR**（读者可能依赖非空）——本次因"未发布"而不触发。
3. 已提交的 `-01` 记录不追改；本包若获批以 `-02` 提交，并在 CHANGELOG 注记"1.0.0 草案内 E-9 修正（未发布）"。

## 五、回滚

- 还原 `terminal_event.schema.json` 两字段为 `{"type":"string","minLength":1}`；
- 删除 `examples/terminal_event_null_causation.json` 与 `fixtures/invalid/event_empty_causation.json`；
- 还原 `pyi_diff_proposal.md` 两行为 `Required[str]`；
- 契约测试回退到 RED 14 / GREEN 21（本包新增 3 RED + 1 GREEN 一并撤销）。
- `public/` 无需回滚（零写入）。

## 六、与已提交 `-01` 的关系

| 项 | 值 |
|---|---|
| `-01` 状态 | `awaiting_human`（`content_hash 8692cd97…2dbd`），**本包未改动其任何内容** |
| 本包建议 | 以 **`f701a-v2-terminal-20261115-02`** 提交（同 `submission_type=contract`） |
| 提交前置 | 人类对"以 -02 替换/叠加 -01"给出显式裁决；**未获裁不提交** |
| 反模式声明 | 不修改 `-01` 的 payload、不重算其 content_hash、不声称 `-01` 已批准 |

## 七、验证证据索引

| 项 | 证据 | 结果 |
|---|---|---|
| 契约套件（含 E-9） | `test_reports/f701a/tx/contract/evidence/TX1-E9-01/**`、`TX1-E9-02/**` | PASS；**RED 17/17 + GREEN 22/22**（原 14/21 + 新增 R15/R16/R17 + G22） |
| 红先证（E-9） | 同上 `assertions.json` | R15 旧 schema 拒 null（反事实"接受"→`AssertionError`）；R16 空串拒；R17 缺键拒 |
| 合法示例扩容 | 同上 G3/G22 | 11 个合法示例全过（含 null 样例）；既有非 null 样例未误伤 |
| 非法 fixture | 同上 G4 | **33** 个非法 fixture 全拒（`fixtures/invalid` 30 + `v2` 3；含新增空串样例） |
| V2 落账未破 | `contract/V2_LANDING_CHECK.json`（复跑） | **25/25 PASS**（D5/D6/D1/D3/错误码/`$id` 均未变） |
| 两跑一致 | `TX1-E9-01` / `-02` | 均 PASS、计数一致 |

## 八、复核记录（叶 H，2026-11-15）

| 项 | 结论 |
|---|---|
| 最小性 | **成立**：6/6 非 event schema 逐字节未变；event schema 仅两字段块变化（字节级还原可精确命中 pre-E9 sha `ade652d7…`，6603B/273L） |
| 语义 | null 过 / 空串拒（`minLength`）/ 缺键拒（required）/ 旧语义拒 null（放宽承重）/ 消融变红 |
| 落账 | `v2_landing_check` **25/25 PASS**（D1/D3/D4/D5/D6/D7/C-1 独立重算，无放宽）；契约套件两跑 **RED 17/17 + GREEN 22/22** 且内容 sha 一致 |
| 边界 | `public/schema/terminal` 不存在；pyi 仍 2.0.0；草案 `status=draft/submitted=false`；`GOVERNANCE_SUBMIT_ATTEMPT.md` 仍 `BLOCKED` |
| **不可判定** | 已提交 `-01` 的**完整** `content_hash` 权威在治理层（读面外），仓内仅截断值 ⇒ 该项 `当前不可判定`（本包未改其任何内容） |
| 文档漂移（已修） | 复核指出 §一 原漏列 `tests/tx1_contract_redgreen.py`（纯加法）→ 已补为第 6 行 |

## 九、明确不主张

- **未提交、未批准**；`public/` 零写入；`-01` 未动、未重提；
- 不主张 V2 已修正生效（生效须人类裁 + 提交 + Geass 落盘）；
- 不主张 TX-1 冻结或 TX/F701-a 闭合；R14 未跑。

---

## 十、G-5 修复后对 `-02` 的影响（**结论：`-02` 可用，不出 `-03`**）

> 触发：落盘前校验判 **G-5 未过**（`v2_landing_precheck_20261116/REPORT.md`）。本批已修 R-4 + 陈旧文档 + 族 CHANGELOG + pyi 冲突。

### 10.1 G-5 修复清单与"是否触碰提交内容"

| # | 修复 | 改动面 | 是否改变 `-02` payload 语义 |
|---|---|---|---|
| 1 | `validate_contract.py` 支持扁平布局（`--schema-dir` / env / 同目录 / `./schema`） | **脚本实现**（落盘文件之一） | **否**：payload 的 `contract` 只声明 schema 族 semver/impact/changelog，**未哈希引用**该脚本；其哈希变化（`95db8a9c…` → `bc074033…`）由 `MANIFEST.json` 与落盘快照留痕 |
| 2 | S0601 全量更新（`-02`、10+2、E-9、17/22、回滚 10+2、影响面补 U0/IS/f39） | **文档** | 否（材料对齐，非 payload 字段） |
| 3 | 补 `terminal/CHANGELOG.md` 草案 | **新增落盘文件**（S0601 item 10） | 否：`-02` 的 `what` 是"E-9 修正（1/7 schema）"，整体落盘范围**承自 `-01`**（10+2）；补文档不改变修正语义 |
| 4 | pyi 提案 §一 `on_missing` 去 `best_effort` | **提案文本**（`-01/-02` 已声明 D2 关闭） | 否：与 §五（V2=A/D2）一致，属**消除自相矛盾** |
| 5 | E-9 计数同步（17/22、11、33） | **文档/证据指针** | 否 |

### 10.2 结论与理由

- **`-02` 可用**，不需要 `-03`：G-5 四项修复**全部落在落盘包 / 脚本 / 文档**，**未改变** `-02` 已提交 payload 的任何字段（`what`/`why`/`contract.semver`/`impact`/`changelog`）；E-9 语义（`-02` 的核心）未被修改。
- **边界**：若人类要求"payload 必须显式声明 10+2 全量范围"或"必须写 pyi 版本字段"，则需 `-03`（当前不建议：与 `-01` 叠加口径冲突，且 `-02` 定位是修正）。
- **不可回避的留痕**：`validate_contract.py` 的内容哈希变化必须在落盘报告与 `MANIFEST.json` 中显式登记（已做），不得声称"与 precheck §一 完全一致"。
- **不重提**：`-02` 的 `content_hash`（`75469517…06c26`）保持不变，作为落盘授权引用。

### 10.3 与既有 `-01` 的关系不变

`-01` 未动、未重提；若治理层要求"替换/叠加"由人类显式裁决（见 §六）。
