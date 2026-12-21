# f37 WP-01 落位报告 —— `public/schema/anchor/` 五类发现层契约（landed 2026-11-13）

> **状态：LANDED / 落位后回归 PASS。** 执行 = Geass（`public/**` 唯一授权写者）。
> 授权链：人类 2026-11-13 裁决 **1B / 2A / 3A / 4A** + 追加裁决（`Readiness.not_ready.shard_id` 可选）→ `wp01/S0601_DRAFT.md`（s0601 草案）→ 人类批准 → Geass 落位。
> **拉起路径偏差（如实登记，仅本批）**：因 governance 通道不可达，人类显式授权**直拉 Geass**（非 `governance_submit` contract 型通道）；授权不泛化。已写入族/全局 CHANGELOG。
> 本报告与 `final_manifest.json` / `pre_snapshot.json` / `artifacts/**` / `evidence/**` 同目录，构成落位自证。

---

## 1. 写入文件清单 + sha256

| # | 路径 | 类型 | 版本 | sha256 | bytes |
|---|---|---|---|---|---|
| 1 | `public/schema/anchor/change_record.schema.json` | 新增 | 1.0.0 | `aef80faecedbfb638242c0cd7799bb5d84af92400e81ec6d2db8ee9d881986e0` | 6229 |
| 2 | `public/schema/anchor/anchor_record.schema.json` | 新增 | 1.0.0 | `3907496128802bc5762140bf40458ee06980ee26d0beccea1ffcd631b9558e02` | 4906 |
| 3 | `public/schema/anchor/injection_segment.schema.json` | 新增 | 1.0.0 | `857686019ee25ec499cb89b652ad467c403850111ecfe64b5b5b3f13cfaac620` | 8746 |
| 4 | `public/schema/anchor/pending_candidate.schema.json` | 新增 | 1.0.0 | `d466fe54ddc559d553c6f2d5be62416dd3062bfc8d28263cdc5ba34fbcc0ce41` | 7024 |
| 5 | `public/schema/anchor/shard_manifest.schema.json` | 新增 | 1.0.0 | `54e70382e3264732850c2f0a32b03d31fdd6099599292e0f15629dbd4dba5d70` | 7461 |
| 6 | `public/schema/anchor/CHANGELOG.md` | 追加 | — | `c2895944a4ea8083344a56a0e4b79ac592b48cd60f04f4c90e8c6040f03008a0` | 11125 |
| 7 | `public/schema/CHANGELOG.md` | 追加 | — | `28c70d19ab7b86a0f54c13edad9703c3f2d7c75df633371691bdbdafe2e2aba1` | 75910 |

**M5 landed 形态**：五文件顶层 `$comment` 均含 `已落位（landed 2026-11-13）in public/schema/anchor/` + 授权链（1B/2A/3A/4A + `shard_id` 可选 + 直拉 Geass 仅本批）；均不含字面 `test_reports/**`；`$id` 为 `urn:eureka:anchor-<kebab>:v1`，与既有 7 项零重名。

**零结构改动**：与 staged 源逐字段比对，差异仅在 `$comment`（五文件顶层 + `anchor_record`/`pending_candidate` 的 `content_oid` 注释 + `shard_manifest.definitions.readiness` 的 required 集合陈述）；字段/枚举/可空/`required`/`additionalProperties` 未变。

**既有 7 文件**：`anchor.schema.json` / `anchor_header.schema.json` / `anchor_adapter.interface.json` / `anchor_evidence.schema.json` / `anchor_scope.schema.json` / `inconsistency.schema.json` / `signal.schema.json` 均未写入；6 个 `*.schema.json` 的 sha256 与 `pre_snapshot.json` 逐一相同，`anchor_adapter.interface.json` 见 §8 证据缺口（未打开该文件，`$id` 经 S6 基线校验未变）。

---

## 2. 族 / 全局 CHANGELOG 实际落点

- 族：`public/schema/anchor/CHANGELOG.md` 第 6–24 行（`## 2026-11-13 —— f37 WP-01：anchor 族新增五类发现层契约 1.0.0（1B/2A/3A/4A，经 s0601，**人类批准**）`），含：五文件表（版本/变更/原因/影响）、族内共存声明、52 案回归说明、回滚、**直拉 Geass 偏差留痕**（第 9 行）。
- 全局：`public/schema/CHANGELOG.md` 第 5–16 行（`## 2026-11-13 —— f37 WP-01 anchor 族新增五类发现层契约（1.0.0，经 s0601，**人类批准**）`），含索引表、回归说明、回滚、**直拉 Geass 偏差留痕**（第 8 行）。

---

## 3. 落位后回归（经 F40 唯一入口）

- 入口：`test_reports/_harness/test_entry_adapter.py`
- 被跑脚本：`wp01/landing/run_landed_regression.py`（复用原 oracle，仅做 landed 视图适配；原 `wp01/contracts/run_wp01_contract_tests.py` 只读未改）
- `run_id`：`20261113T161303Z_7436`
- 适配器六值：`{PASS:1, FAIL:0, BLOCKED:0, UNDECIDABLE:0, STALL:0, TIMEOUT:0}`，`exit_code=0`
- 时间墙：`wall_actual_total=0.542s`；case 120s / whole 120s；`wall_violation=false`
- 资源 / 孤儿：`avail_before=10795.4MB`，`avail_min=10771.7MB`（floor 6144）；adapter RSS max 27.539MB / child 12.23MB；`orphans=[]`
- 证据：`wp01/landing/evidence/20261113T161303Z/**`（`summary.json` + 九件套）
- 证据保留：`evidence/20261113T161303Z` = 官方 run；`evidence/20261113T160918Z` = CHANGELOG 用词修正前的 PASS（已取代）；`evidence/20261113T160900Z` = D-T2 器械失败（非产品红，保留）

| 判据 | 结果 |
|---|---|
| 52 案（23 合法 / 29 非法） | 52/52 符合期望（23 accepted + 29 rejected） |
| 双喂 3 对 | 3 对，`total_field_diff=0`（ChangeRecord / AnchorRecord 逐字段一致） |
| 红先证（两跑制） | 52/52 `RED_OK`（每条判据反向期望均抛 `AssertionError`） |
| S1 landed marker（五文件） | 5/5 `PASS`，`state=landed` |
| S2 Readiness 五值 | `PASS`（5 变体，required 集合两两不同） |
| S4 幂等键不含 path | `PASS` |
| S5 items==0 三向分类 | `PASS` |
| S6 族内共存 | `PASS`（5 新 `$id` 唯一 + 与既有 7 项无冲突 + 既有 `$id` 基线未漂移） |
| S7 族/全局 CHANGELOG 识别 | `PASS`（两处均识别五文件名） |
| S8 `not_ready.shard_id` 可选 | `PASS`（缺省合法、携带合法、非字符串拒绝） |
| 红先证结构 S3/S6/S7/S1-draft/S1-landed/S8 | 全 `RED_OK` |

> S1 红先证说明：landed 基线下原 draft-only 反向分支不适用，已按 M5 两态参数化——`S1-draft` 用合成 draft 载荷验证 draft marker 敏感性，`S1-landed` 用实际 landed 载荷移除 `已落位/landed` 验证 landed marker 敏感性。

---

## 4. 回滚步骤（回归红或后续裁决时）

1. 删除五个新增文件：`public/schema/anchor/{change_record,anchor_record,injection_segment,pending_candidate,shard_manifest}.schema.json`。
2. 撤销 `public/schema/anchor/CHANGELOG.md` 的 2026-11-13 f37 WP-01 条目（第 6–24 行）。
3. 撤销 `public/schema/CHANGELOG.md` 的 2026-11-13 f37 WP-01 索引条目（第 5–16 行）。
4. **不还原**既有 `anchor/**`（本批未改结构；改前 sha256 见 `pre_snapshot.json`）。
5. 证据保留：`landing/**` 不删（partial / 红证据按纪律保留）。

版本 pin：五类均 1.0.0 首发、无历史消费者；回退后下游按 MAJOR 拒绝 1.0.0 载荷即可。

---

## 5. 偏差留痕位置

| 偏差 | 留痕 |
|---|---|
| 直拉 Geass（非 governance_submit） | 族 CHANGELOG 第 9 行 + 全局 CHANGELOG 第 8 行 + 本报告首段 + `final_manifest.json.authorization.direct_geass_pull` |
| 首跑器械缺陷（wrapper 未解析 `--mode`，D-T2） | `evidence/20261113T160900Z/**`（保留 partial）+ §8 + `final_manifest.json.evidence_gaps` |
| `anchor_adapter.interface.json` 无本批改前哈希（D-T3 证据缺口） | §8 + `final_manifest.json.evidence_gaps` |

---

## 6. 冲突 / 闸门包

**无。** staged 五文件与既有族：`$id` 零重名、无结构覆盖、既有文件未改；无需返回闸门包。

> 审查口径：本批因 governance 通道不可达经人类授权直拉 Geass，**未执行 GN-004 独立审查**（通道不可用）；落位验证以 F40 唯一入口的独立进程回归 + 52/52 红先证为证据，未宣称 GN-004 已跑。

---

## 7. 实际写过路径（自证）

```
public/schema/anchor/change_record.schema.json            (new)
public/schema/anchor/anchor_record.schema.json            (new)
public/schema/anchor/injection_segment.schema.json        (new)
public/schema/anchor/pending_candidate.schema.json        (new)
public/schema/anchor/shard_manifest.schema.json           (new)
public/schema/anchor/CHANGELOG.md                         (append)
public/schema/CHANGELOG.md                                (append)
test_reports/f37/drift/anchor-discovery/wp01/landing/**   (report + manifest + wrapper + artifacts + evidence)
```

未写：既有 7 个 anchor 契约、`.eureka/**`、`.anchors/**`、`modules/**`、cherry、`.trae/rules/**`、根 `AGENTS.md`、`current-note.md`、`.trae/documents/**`、`.trae/specs/**`；未跑 dev/live，未重启核/桥，未 pip，未弹窗。

---

## 8. 证据缺口与器械缺陷（如实登记）

1. **D-T2（首跑 FAIL）**：`evidence/20261113T160900Z` 因 wrapper 只取 `sys.argv[1]` 未解析 `--mode` → `bad mode: --mode`；属器械缺陷，非产品红。已修 wrapper（argparse）并重跑；失败证据保留，不计入产品结论。
2. **D-T3（adapter 改前哈希缺口）**：`pre_snapshot.json` 的 glob 为 `*.schema.json`，未覆盖 `anchor_adapter.interface.json`（`.interface.json`），故缺本批改前 sha256。本批写脚本的目标仅为五文件 + 两 CHANGELOG，未打开该文件；其 `$id = urn:eureka:anchor-adapter:v1` 经 S6 基线校验未变。当前 sha256 = `7e9122daa1461f6e3bc22630b422ebb5b30fb3ad92664b0bbc0d41f63f84c431`（3639 bytes）。

---

## 9. 域界

本报告止于落位登记与回归。下游适配（模块0/2/13/14、WP-02/03/05/06/08 的同步顺序/阻断项/回退锚点）不在 Geass 域，按 `G1-geass-contract-forge` 变更适配卡由下游承接。
