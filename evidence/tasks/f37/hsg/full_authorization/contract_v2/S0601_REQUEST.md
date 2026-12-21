# S0601 REQUEST — anchor-header/v2 + relation sub-schema + ChangeRecord source

> **本文件是 s0601 提交请求草案，不是已执行变更。** 本叶**未写 `public/**`**、未改 44 篇、未启动迁移、未改 `.eureka/**`。落位必须由 **Geass** 在 s0601（常规/指挥档另需人类 `[V]`）批准后执行。
> 提交者：`test_reports/f37/hsg/full_authorization/contract_v2/`（v2 契约包实现叶，lelouch/Zero 全面授权支线）。
> 依据：`04_full_authorization_plan.md` §3.2 W0 / §5；`01` §7；`03` §4。

---

## 1. 提交目标（Geass 写入面）

| # | 目标文件（public） | 动作 | `$id` | 版本 |
|---|---|---|---|---|
| 1 | `public/schema/anchor/anchor_header_v2.schema.json` | **新增** | `urn:eureka:anchor-header:v2` | 新格式 v2（draft 0.1.0 → 落位 1.0.0） |
| 2 | `public/schema/anchor/anchor_relations.schema.json` | **新增** | `urn:eureka:anchor-relation:v2` | 新文件 1.0.0 |
| 3 | `public/schema/anchor/change_record.schema.json` | **原地替换（MINOR）** | `urn:eureka:anchor-change-record:v1`（不变） | `1.0.0 → 1.1.0` |

- 候选内容 = 本目录同名文件：`anchor_header_v2.schema.json` / `anchor_relations.schema.json` / `change_record_v2.schema.json`（落位时去掉 `[DRAFT]`/draft `$comment`，版本标为正式）。
- **v1 文件 `anchor_header.schema.json` 字节零改动。**
- `signal.schema.json` / `pending_candidate` / `anchor_record` / `anchor_adapter.interface.json` **本批不改**。

---

## 2. 变更原因

1. 现有 44 篇机械头**无任何真实对象关系**（`relations[]` absent 44/44；`supersedes` 44/44 为 self no-op）；V3.2 的"关系"仅来自 `relations_demo.json`（`demo:true`），不可当真。
2. 要表达 claim→claim 的真实结构关系（前代/细化/依赖/支撑/矛盾/实现），需要一个**受限、可校验、方向固定**的 v2 载体，而不是在 UI 或正文里自由叙事。
3. Prokaryon `tool.call/tool.result` 是 D2 变更的真实来源，现有 `source` 五值无对应；不扩枚举则 W1 的 D2 写入被阻断（`04` §5.6）。
4. 遵循"v1 冻结、并行 v2 + 双读"：不在 v1 内放宽 `additionalProperties`，使 44 篇历史与回滚基线不受损。

---

## 3. 兼容与版本论证

- **anchor-header**：v2 是**新载体格式**（`schema` const 不同、新 `$id`），按"v1 冻结 + 并行 v2 + 双读"处理；族 CHANGELOG 记为"新增并行格式"，**不得**写成"v1 的 MINOR 加宽"。
- **clade 层面**：v1 claim 的 14 必填字段在 v2 **逐字段同构**，`relations` 为唯一新增且**可选**；因此 v1 文档在语义上仍是 v2 的子集（读取需按 `schema` 分派，非同一 schema 接受）。
- **change_record**：`source` 仅**新增一个枚举值**，旧五源载荷仍合法 → **MINOR 1.1.0**，`$id` 稳定，原地升级。
- `[gate G-VER]`：最终"新文件 MAJOR 语义 vs 族 MINOR 记法"的定名由 **Geass 落盘时 + 人类**裁定；本包推荐：**新文件/新 `$id` + 族记法"新增并行格式"**。

---

## 4. 影响面

- **新增/变更契约**：3 个文件（2 新增 + 1 MINOR 原地）。
- **下游适配（不随本批自动完成）**：
  - 模块13：extractor/validator 双读 + relation 语义检查（self / duplicate supersedes / max8）；producer `make_leaf` 当前丢弃 claim payload，需先修投影链（最大实现缺口）。
  - 模块0：`u0_hsg_signal` header 双读；`u0_anchor_d2` 必须补 `source/version/ts`（并新增 `prokaryon_tool`）；`u0_anchor_index`/`u0_injection_formatter` 本批不动。
  - 模块2 Homura prompt（W4）：六类关系/方向/target claim id/max8/unresolved/机械名保留。
  - 模块14 CUI、Cherry UI：不因本批自动接线；demo/real 必须分列。
- **哈希/根/oracle/state44**：本批**不改 44 篇**，故不触发漂移；一旦迁移 B0/B1 才触发，另走独立审计 + 整批回滚（`03` §4.2/§5）。
- **`signal.schema.json`**：不改（relations 不进 push）。

---

## 5. 测试（已执行，draft 包级）

- 经 **F40 唯一入口** `test_reports/_harness/test_entry_adapter.py` 运行 `contract_v2_test.py` 两个 case：
  - `contract-v2-green`：**40/40 PASS**
  - `contract-v2-red-first`：**40/40 全部 `AssertionError`**（红先证，判据非恒真）
  - adapter `counts={PASS:2, FAIL:0, ...}`，`exit_code=0`，`total_wall≈1.07s`
- 证据：`evidence/contract_v2_green.json`、`evidence/contract_v2_red_first.json`、`evidence/adapter_run/**`（含 `summary.json`/`time_wall.json`/`result.json`/`resources.json`/`orphans.json` 等九件套）。
- 覆盖摘要见 `CONTRACT_DIFF.md` §6。
- **边界**：本测试只证明 draft 契约判据可区分，不证明生产消费、不证明 44 篇迁移、不证明契约已冻结。落位后须由 Geass/owner 在 `public/` 上用 landed 文件**重跑**同一 oracle 并留新证据。

---

## 6. 回滚

- 未落位：弃用本目录，无产品影响。
- 已落位（若回归红或人类否决）：
  1. 删除新增 `anchor_header_v2.schema.json` + `anchor_relations.schema.json`；
  2. `change_record.schema.json` 按落位前快照 sha256 恢复 1.0.0 字节；
  3. 撤销族 `CHANGELOG.md` 本条 + 全局 `public/schema/CHANGELOG.md` 同日索引（如已写）；
  4. 保留历史 CHANGELOG 条目不删；**不回滚 v1 文件**（本批未改）。
- 迁移回滚另见 `03` §5。

---

## 7. 需人类 `[V]` 的 gate 登记

| gate | 内容 | 本包立场 |
|---|---|---|
| `G-VER` | v2 定名/版本（新文件 MAJOR vs 族 MINOR 记法） | 推荐新文件/新 `$id` + 族记法"新增并行格式" |
| `G-SOURCE` | `source` 新值名 `prokaryon_tool`（推荐）或 `prokaryon`；不采用 `a1`/`reconcile` 伪装 | 见 `SOURCE_DECISION.md` §2 |
| `G-RENAME` | v2 **保留** `evidence`/`claim_type=evidence`，不改名 | 保留（UI 仅文案映射） |
| `G-MIG` | 本批**不迁移 44 篇**；迁移另立 B0/B1 + 独立审计 + 整批回滚 | 不启动迁移 |
| `G-REL` | 六类关系、方向固定、target claim id、max8、unresolved；禁止自动推断/demo 关系 | 已由 schema + 测试钉住 |
| `G-NOTE` | relation 内**不含** `note`/自由叙事（本轮口径；`03` 旧建议的 `note` 未采纳） | 不含 |

---

## 8. 提交纪律声明

- 本叶**未**修改 `public/**`、`.eureka/**`、44 篇、Homura prompt、core/validator/producer/UI/Cherry。
- 本包**不是冻结契约**；在 Geass 落位 + CHANGELOG + 人类裁决前，一切 v2/relations/source 新值均为 **DRAFT**。
- 落位后必须：双读先行 → 生产消费者适配 → 迁移前机器门全部 PASS 才可进入 B0/B1（`02` §7、`04` §三）。
