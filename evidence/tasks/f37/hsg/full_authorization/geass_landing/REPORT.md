# Geass 落盘报告 —— f37 HSG contract_v2（anchor-header/v2 + relation + ChangeRecord 1.1.0）

> 角色：Geass 契约管理者（唯一 `public/**` 写者）。性质：**s0601 落盘执行**，非首轮冻结。
> 日期：2026-11-19。本报告只记录本批落盘事实与证据；**不宣称 HSG 产品闭合**。

## 一、授权与输入

| 项 | 内容 |
|---|---|
| 人类授权（EC-7 前置） | 用户 2026-11-19 直接授权：「直接授权，直接拉起 geass 落盘契约。」允许写 `public/**`；限定不改 v1 既有语义之外的内容。 |
| 拉起路径 | 用户显式授权**直拉 Geass**（非 `governance_submit` contract 型通道）；仅本批、不泛化（与 2026-11-13 WP-01 / 2026-11-12 WP6 同类登记）。 |
| 输入契约包 | `test_reports/f37/hsg/full_authorization/contract_v2/`：`S0601_REQUEST.md` / `CONTRACT_DIFF.md` / `SOURCE_DECISION.md` / 三份 draft schema / fixtures / 既有 green+red-first 证据（draft 40/40）。 |
| 决策依据 | v1 顶层与 claim 均 `additionalProperties:false`，不可就地放宽 `relations` → 并行 v2 + 双读；`source` 是 `$id` 内既有字段的新增枚举 → 原地 MINOR 1.1.0；44 篇不迁移（迁移会触发全文件 SHA/Merkle/oracle/state44 漂移，另立 B0/B1）。 |
| 排除的替代方案 | ① v1 MINOR 加宽 `relations`（改 v1 字节/语义，否决）；② 新建 change-record `$id` + MAJOR（消费者改读新 id，成本高且无必要，否决）；③ Prokaryon 变更伪装为 `a1`/`reconcile`（伪造 provenance，否决）；④ 不扩枚举（阻断 W1 D2 写入，不满足目标，否决）；⑤ 本批迁移 44 篇（无独立审计/整批回滚，否决）。 |

## 二、落盘清单（public）

| # | 路径 | 动作 | 版本 | `$id` | 落盘后 SHA256 |
|---|---|---|---|---|---|
| 1 | `public/schema/anchor/anchor_header_v2.schema.json` | 新增 | 1.0.0（并行格式） | `urn:eureka:anchor-header:v2` | `a9d2c8e0a2918132f3d5deb91a032963d3b8c93c093f754e7d00184dbcf9c47d` |
| 2 | `public/schema/anchor/anchor_relations.schema.json` | 新增 | 1.0.0 | `urn:eureka:anchor-relation:v2` | `a6e738993cc9cc51e8f62835cf66890708e225bc9c88b9261faa1d28a679d5b9` |
| 3 | `public/schema/anchor/change_record.schema.json` | 原地 MINOR | 1.0.0 → 1.1.0 | `urn:eureka:anchor-change-record:v1`（不变） | `5fe0c593fd76f2cdff386396653f44bec6a19fa79acfd2d4a990c16c40e63b74` |
| 4 | `public/schema/anchor/CHANGELOG.md` | 追加条目 | — | — | `3b8038da26d1f5ac6ee75a17dc53e7e4334a2ea1792c3d6f4852e1d9719fa479` |
| 5 | `public/schema/CHANGELOG.md` | 追加全局索引条目 | — | — | `95b899e03097a26bb4786a373fbdee9a88010770a5a01fd8ebaef050f0d5d979` |

**v1 冻结校验**：`anchor_header.schema.json` 落盘前后 SHA256 均为 `70303af298a258dedace859544d927c01636fad3e04b17e31a396104fc46f293`，**字节零改动**。

**change_record 差异面**：相对 1.0.0 仅有 3 个节点变化（契约测试 `INV-change-diff-confined` 钉住）：
`/$comment`、`/properties/source/enum`（+`prokaryon_tool`）、`/properties/source/$comment`。`required`、`additionalProperties:false`、其余字段全部不变。完整 diff：`change_record_1.0.0_to_1.1.0.diff`。

**draft ↔ landed 结构等价**（忽略 `$comment` 与 `title`）：三份文件均 `true`（见 `landing_summary.json`），即落盘未引入评审草案之外的结构漂移。

## 三、验证结果（落位后重跑，F40 唯一入口）

| 项 | 结果 |
|---|---|
| 入口 | `test_reports/_harness/test_entry_adapter.py`（run_id `20261119T035752Z_29084`） |
| green | **60/60 PASS**（`landed_green.json`，wall 0.111s） |
| red-first | **60/60 全部 `AssertionError`**，`red_failures=[]`（判据非恒真） |
| adapter | `counts={PASS:2, FAIL:0, BLOCKED:0, UNDECIDABLE:0, STALL:0, TIMEOUT:0}`，`exit_code=0`，`total_wall=1.085s`；`avail_mb≈14036` |
| Draft-07 meta | 4/4 schema valid |
| 合法/非法双向 | v2 合法 3 例通过；非法 relation 9 类拒绝（type/target path/max8/note/source/evidence/unresolved type/missing target + self、duplicate supersedes 语义）；独立 relation item 正 1 反 7；v1 正例通过、v1 带 relations 拒绝、v2 文档被 v1 拒绝；双读 v1+v2 均接受 |
| ChangeRecord | landed 1.1.0：`prokaryon_tool` 通过、旧五源通过、非法 source 拒绝；pre 1.0.0：旧源通过、`prokaryon_tool` **拒绝**（证明新增枚举确为必要 MINOR） |
| 反漂移 | header 内联 `definitions.relation` 与 `anchor_relations.schema.json` 结构相等 |
| 机名保留 | `evidence` 未改 `sources`；`claim_type=evidence` 未改 `support` |
| 无 draft 标记 | 三份落盘文件均无 `[DRAFT]` / `NOT LANDED` / `0.1.0-draft` 等残留 |

证据目录：`test_reports/f37/hsg/full_authorization/geass_landing/`
- `pre_snapshot.json` / `landing_summary.json`（落盘前后 SHA256、结构等价、CHANGELOG 命中）
- `pre/`（change_record 1.0.0、两份 CHANGELOG、v1 header 快照）
- `change_record_1.0.0_to_1.1.0.diff`
- `landed_contract_test.py`（landed oracle）
- `evidence/{landed_green.json, landed_red_first.json, adapter_run/**}`

## 四、影响登记（下游适配提示；不随本批执行）

| 级别 | 对象 | 说明 |
|---|---|---|
| 必须同步更新 | 模块13 extractor / validator | 按 `schema` 分派双读 v1/v2；relation 语义检查（self / duplicate supersedes / max8） |
| 必须同步更新 | 模块13 producer `make_leaf` | 当前丢弃 claim payload，关系可见前须先修投影链（最大实现缺口） |
| 必须同步更新 | 模块0 `u0_anchor_d2.py` | 补 `source="prokaryon_tool"`、`version="1.1.0"`、`ts`、非 null `seq`，否则 ChangeRecord 无法通过 1.1.0 |
| 必须同步更新 | 模块0 `u0_hsg_signal` | header 双读 |
| 必须立即阻断 | 44 篇迁移（B0/B1） | 未完成双读 + 独立审计 + 整批回滚前不得启动；本批不迁移 |
| 可延后复核 | 模块2 Homura prompt、模块14 CUI、Cherry UI、TS 类型投影 | 六类/方向/max8/unresolved、demo/real 分列、契约投影一致性 |

## 五、明确未做 / 未宣称

- 未修改 `anchor_header.schema.json` v1；未改 44 篇锚点；未启动迁移。
- 未改 `signal.schema.json` / `pending_candidate` / `anchor_record` / `anchor_adapter.interface.json`。
- 未改 `prompt` / UI / Cherry / `.eureka/.anchors` / 其他 `public/**`。
- 本批不证明生产消费、不证明迁移安全、**不宣称整个 HSG 产品闭合**。

## 六、回滚

1. 删除新增 `anchor_header_v2.schema.json` + `anchor_relations.schema.json`；
2. `change_record.schema.json` 按 `pre/change_record.schema.json.1.0.0`（SHA256 `aef80faecedbfb638242c0cd7799bb5d84af92400e81ec6d2db8ee9d881986e0`）恢复；
3. 撤销族 `CHANGELOG.md` 本条与全局 `public/schema/CHANGELOG.md` 同日索引条目；
4. 不删除历史 CHANGELOG 条目；不回滚 v1 文件（本批未改）。
