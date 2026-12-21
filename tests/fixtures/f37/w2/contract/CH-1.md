# CH-1 草案记录（W2-08）

> 状态：**草案最终版（可提交 Geass）；s0601 待提交；`public/` 0 改动。** 本目录只放草案与测试，不写 public。
> U1 实现侧已由 W1 落地 `replay_fold` / `watermark`；本版草案与实现逐字对齐（见 §3）。

## 1. 变更内容（提交 Geass 的目标）

- **目标文件**：`public/interface_stub/U1_governance_ledger.pyi`
- **版本**：`1.0.0 → 1.1.0`（MINOR，add-only）
- **新增接口**：
  - `replay_fold(checkpoint_ref: str) -> FoldSnapshot`
  - `watermark() -> Watermark`
- **新增类型**（TypedDict）：
  - `FoldSnapshot`：`ref, last_seq, support_mask, gn004_argmax, anchor_hash, policy_version, event_count`
  - `Watermark`：`ledger_path, ledger_size, committed_bytes, last_seq, generation`
- **不变**：`GovernanceEvent` 8 字段、`append(event)` / `replay(checkpoint_ref)` 签名、三个异常类。
- **不写入**：`manifest_status()` 为可选附加、非本期必需，**不在草案内**（不得当成已批准）。
- 草案文件：`test_reports/f37/w2/contract/U1_governance_ledger.pyi.draft`（UTF-8，无替换字符/CR）。

## 2. 流程状态

| 项 | 状态 |
|---|---|
| 人类裁决 CH-1 | 已裁（`.pyi` MINOR，人类裁决 4） |
| 草案 | **最终版**（本目录） |
| U1 实现（W1） | 已落地 `replay_fold` / `watermark`（`u1_governance_ledger.py`） |
| s0601 提交 | **待提交** |
| Geass 写入 public | **未发生** |
| public 指纹 | **0 改动**（W2 写面不含 public） |

## 3. 契约测试（双通过 / 双拒绝）

测试位置：
- `modules/模块0_核适配层/test_b7_readmodel.py::TestCH1Draft`（W2 侧）
- `modules/模块1_治理事件日志/test_u1_ch1.py`（U1/W1 侧，含 959 refs 9-bit 同一性）

- **双通过**
  1. 草案 AST 校验：旧签名保留 + 两个 add-only 签名/返回类型正确；`GovernanceEvent` / `FoldSnapshot` / `Watermark` 字段与 **U1 实现** 逐字、逐序一致（`test_draft_matches_u1_implementation_verbatim`）。
  2. 实际导入 U1 公开 `replay_fold` / `watermark`，在临时账本（9 组合 + 2 非证据事件）上验证返回字段集/类型与草案一致，并与 W2 `fold_events` / `ReadModel` 的 9-bit 编码及水位逐项相等（`test_u1_public_api_on_temp_ledger_matches_draft_and_w2`）。
- **双拒绝**
  1. 缺少 `watermark()` 的变体草案 → 校验拒绝。
  2. `replay_fold` 返回类型不是 `FoldSnapshot`（如 `list[dict]`）的变体草案 → 校验拒绝。
- 附加：草案干净 UTF-8 / 无替换字符 / 无 CR；`def manifest_status` 不存在。

## 4. 影响

- **纯新增**：现有消费者（`append` / `replay`）签名与 `GovernanceEvent` 不变，不破坏。
- W2 读模型 / W3 worker / W4 折叠消费可用正式接口，不必读 `_DATA_FILE` 私有路径。
- `FoldSnapshot.gn004_argmax` 可空、G1-C 下恒空；`anchor_hash` 由 U1 侧恒 `None`（U1 不读锚点目录），W2 读模型在 scan 后回填。
- `Watermark.generation` U1 取 manifest 侧车；侧车缺失/损坏为 `0`（不报错）。

## 5. 回退

- **合入前**：F9-b（`b7_readmodel.F9bLedgerView`，内部暴露 `replay_fold/watermark` 或索引化 replay）；登记「内部实现/存储细节暴露」偏差；1M 高事件率 O(M) 为已知边界。
- **合入后**：若需回退，保留 U1 内部实现与 F9-b 适配；`public/` 仅由 Geass 按 s0601 管理，不得直改。
- 账本永不回写；DB/读模型可弃重建。

## 6. 提交所需字段建议（Geass / s0601）

| 字段 | 建议值 |
|---|---|
| `semver` | `1.0.0 -> 1.1.0`（MINOR） |
| `impact` | U1 接口纯新增 `replay_fold` / `watermark` 与 `FoldSnapshot` / `Watermark` 类型；现有 `append` / `replay` / `GovernanceEvent` 不变；W2/W3/W4 可直接消费，现有消费者无需改动。 |
| `changelog` | 「CH-1（f37 W2-08）：U1 `.pyi` add-only 新增 `replay_fold(checkpoint_ref) -> FoldSnapshot`、`watermark() -> Watermark`；`FoldSnapshot` 七字段 / `Watermark` 五字段；无删除、无签名变更；`manifest_status()` 未纳入。」 |
| `target` | `public/interface_stub/U1_governance_ledger.pyi` |
| `evidence` | `test_reports/f37/w2/contract/U1_governance_ledger.pyi.draft`；W2 42 passed + U1 CH1 7 passed（联跑 49 passed）；959 refs 9-bit 同一性（W1 `test_u1_ch1.py`）。 |

## 7. 切换条件

- CH-1 经 s0601 由 Geass 写入 `public/` 后：W2 读模型可改为消费契约接口，F9-b 降级为测试替身。
- 在此之前：W2 产品路径使用 `b7_readmodel.ReadModel`（自持 SQLite 派生）；W3/W4 若需 U1 入口，使用 F9-b 并登记偏差。
