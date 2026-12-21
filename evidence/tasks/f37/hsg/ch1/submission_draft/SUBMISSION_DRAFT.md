# CH-HSG-1 草案 · `checkpoint_ref` / `per_*` 写入收敛（1.1.0-draft）

> **性质**：**次波草案**（未送审、未写 `public/`）。正式流程 = s0601（Geass 写入 + GN-004 + 人类）。
> **基线**：`public/schema/governance_event_log.schema.json` @1.0.0（只读）；f37 `tasks.md §二 CH-HSG-1`；spec §十；H-05 只读归类。
> **判词**：`validation.json` = **PASS**（schema 自校验 / 4 合法 + 7 非法精确 pointer / 迁移前 928 非法（全 `/id`）→ 迁移副本 0 非法 / 红先证 2/2+3/3）。

---

## 一、要解决的问题（两条，都来自真实数据）

| # | 问题 | 现状证据 |
|---|---|---|
| P1 | `per_*` 被当作 `checkpoint_ref` 写入 | 940 条非锚点 ref 中 **per_ 205**（`per_* > submission* > probe* > other` 分级：205 / 394 / 1 / 340） |
| P2 | 空 `checkpoint_ref` 语义不明 | **1,032** 条空 ref = `状态_标注` **995** + `审查_结论` **37**；1.0.0 下合法但无法区分「不指向任何 checkpoint」与「注记类引用」 |

**约束**：H-05 的 **6,486 行**历史注记**不回写**、只做折算登记（见 `MIGRATION_REGISTER.md`）；不碰 `.anchors/**`。

---

## 二、方案（1.1.0：`ref_kind` 为 add-only；`id` 为收紧 + 同批迁移）

新增**可选**字段 `ref_kind ∈ {checkpoint, annotation, none}`，只在其存在时施加条件约束：

| `ref_kind` | 约束 | 语义 |
|---|---|---|
| `checkpoint` | `checkpoint_ref` 非空 且 **不得** `^per_` | 指向真实 checkpoint id |
| `annotation` | 不额外约束（允许 `per_*` / 空） | 历史注记 / 派生键 |
| `none` | `checkpoint_ref` 必须为 `""` | 明确不指向任何 checkpoint |
| 缺省（不写） | 无约束 | **旧条目保持 1.0.0 行为**（`ref_kind` 维度行为零变化） |

> **注意**：1.1.0 同时**新增 `id: format: uuid`（收紧）**——迁移前 928 行非法，迁移后归零。因此「整体向后兼容」不成立：`ref_kind` 是 add-only，`id` 是收紧 + 同批数据迁移。

**为什么不用「禁止空」**：1,032 条历史空 ref 会立刻非法，需要迁移/豁免；本波不重写历史。语义化 + 写侧强制是更小的切口。

### 2.1 写侧收敛矩阵（真正的收敛点，schema 只兜底）

| 端 | 现行为 | 1.1.0 收敛后 |
|---|---|---|
| **U1（模块1 写入）** | 空 ref 合法；不区分语义 | 新事件**必须**写 `ref_kind`；`none` 只允许空 ref；`checkpoint` 只允许真实 checkpoint id |
| **U3（模块3 控制面）** | 可能把 `per_*` 当 `checkpoint_ref` | **停止写 `per_*`** 到 `checkpoint_ref`；如需保留出处 → `ref_kind=annotation` 且不进 active 集 |
| **U2（模块2 投影）** | 直接读 `checkpoint_ref` | 按 `ref_kind` 分流：`checkpoint` 参与投影；`annotation/none` 只计数/归档，不计入 CSP 引用 |
| **U4/U5/U6** | 只读 | 无需改（`ref_kind` 可选） |

---

## 三、`id` 格式：人类裁定「严格 uuid + 迁移」（2026-11-03）

**裁定**：1.1.0 **新增** `id: format=uuid`（相对 1.0.0 的**收紧**；1.0.0 只有 `type:string`），**不引入 anyOf**；928 条非 uuid 历史行**迁移**（方案见 `../migration/dry_run/PLAN.md`）。

| 形态 | 行数（as-of 03:00，10,258 行） | 迁移动作 |
|---|---:|---|
| 标准 uuid（带连字符） | 9,330 | **不动**（逐字节保留） |
| 32 位十六进制（无连字符） | 915 | 改写为 uuid5（确定性） |
| `evt_<epoch>_<suffix>` | 13 | 改写为 uuid5（确定性） |
| 合计待迁移 | **928** | 只改 `id` 字面量；引用悬空 0 |

- 映射：`uuid5(NAMESPACE_URL, "eureka/event/" + old_id)`，sidecar `MAPPING.json`（不加 `legacy_id` 字段，因 `additionalProperties:false`）。
- 迁移是**独立执行步骤**（不属于 1.1.0 契约落位本身）；执行后账本补齐到「执行时快照」行数（方案期为 10,258，仍在增长）。
- dry-run：**928 改 / 9,330 不变 / 迁移后 0 非法 / 引用悬空 0 / manifest 重建 ok / 红先证 3/3**（`../migration/dry_run/DRY_RUN.json`）。

---

## 四、影响面与下游适配

| 面 | 影响 | 适配 |
|---|---|---|
| `public/schema/governance_event_log.schema.json` | 1.0.0 → **1.1.0**（新增可选 `ref_kind` + 三条条件；**`id` 新增 `format: uuid` 收紧**；`$id` 改 URN） | s0601 + Geass 写入 + CHANGELOG |
| **U1 manifest 侧车** | **`events.manifest.json` 必须同窗口重建**（`generation+1`；`schema_sha` 随 schema） | `build_manifest` 全量重扫 → `_atomic_write_manifest` → `validate_manifest` |
| **B7 完整性闸门** | manifest 不重建 → `validate_manifest` 失败 → B7 **fail-closed** | 迁移后立即重建并校验（`b7_worker._integrity_gate` 期望 `ok`） |
| **U1 strict 读取** | manifest `schema_sha` 与 public schema 不一致 → `schema_drift` fail-closed | 1.1.0 落 public 后**再重建一次** manifest |
| U1 写入器（模块1） | 新事件需带 `ref_kind` | 小改：写入前按类型赋值（`per_*` → annotation；空 → none；否则 checkpoint） |
| U3（模块3） | 停止把 `per_*` 当 checkpoint_ref | 写侧检查 + 单测 |
| U2（模块2） | 按 `ref_kind` 分流 | 投影过滤，计数口径写进 note |
| 历史数据（`checkpoint_ref`/注记） | **0 回写** | 只做折算登记（`MIGRATION_REGISTER.md`） |
| 历史数据（`id`） | **928 行迁移** | uuid5 + sidecar 映射；字节级只改 id |
| `.anchors/**` | **不碰** | — |

**回滚**：schema 回 1.0.0（删除 `ref_kind` 与 allOf 三层；`id` 的 `format: uuid` 是 1.1.0 **新增**约束，1.0.0 本无该关键字）；U1/U3 写入回切；账本按备份还原或反向映射；**manifest 同窗口重建/还原**（见 `../migration/dry_run/ROLLBACK.md`）。

---

## 五、验收（机器判据）

| # | 判据 | 期望 | 实测 |
|---|---|---|---|
| A-1 | draft schema 自校验 | PASS | PASS |
| A-2 | 合法 fixture（legacy 无 ref_kind / checkpoint / annotation / none） | 4/4 | **4/4** |
| A-3 | 非法 fixture（checkpoint+per_、checkpoint+空、none+非空、坏 ref_kind、坏 source、**hex32 id**、**evt_* id**） | 7/7 精确 pointer | **7/7** |
| A-4 | **迁移前**真账本（严格 uuid） | 恰好 928 非法，全部 `/id` | **928（全 `/id`）** |
| A-5 | **迁移后**副本/执行 | 0 非法 | **0** |
| A-6 | 迁移改写面 | 928 改 / 其余逐字节不变 / 仅 id 变化 | **928 / 9,330 / 928** |
| A-7 | 引用悬空 | 0 | **0** |
| A-8 | 红先证（ref_kind 约束 / 收紧 minLength） | 2/2 | **2/2** |
| A-9 | 迁移红先证（非法 id 拒 / 还原旧 id 拒 / 迁移后通过） | 3/3 | **3/3** |
| A-10 | **manifest 重建 + 校验**（`validate_manifest.ok`） | true | **true（dry-run probe，generation 151）** |
| A-11 | 器械自检 | fixture 11 / schema >0 / pre+post 行数一致 | **通过** |

复算：
- `python test_reports/f37/hsg/ch1/submission_draft/tools/validate_draft.py`
- `python test_reports/f37/hsg/ch1/migration/tools/plan_migration.py`（只读真账本，写副本）

---

## 六、未决 / 需要人类裁定

1. ~~`id` 是否放宽~~ → **已裁：严格 uuid + 迁移**（2026-11-03）。
2. **迁移执行窗口**：需冻结 U1/U3 写入 + 重新快照（方案期 10,258 行；**执行时以重新盘点为准**，账本仍在增长）。
3. **U1 写入器**：迁移前必须保证新事件只产生合法 uuid，否则迁移后复发。
4. **`ref_kind` 何时变必填**（2.0.0）：依赖 U1/U3 全部切换，本草案不设时间。
5. **6,486 行只读折算**的口径确认（见 `MIGRATION_REGISTER.md` §三）。
6. 是否与 CH-HSG-2 合并提交（建议独立）。
