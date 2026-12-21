# CH-HSG-1 · 1.1.0 送审包（`governance_event_log`）

> **性质**：可直接送审（s0601：Geass 写入 + GN-004 + 人类）。**本 lane 未写 `public/`**。
> **目标路径（建议）**：`public/schema/governance_event_log/governance_event_log.schema.json`（家族子目录）。
> **判词**：`validation.json` = **PASS**（schema 自校验；fixture 合法 4/4、非法 7/7 精确 pointer；**真账本 10,311/10,311 通过**；红先证 2/2）。迁移侧红先证 3/3 + post-check 自检 2/2 另附。

---

## 一、`what`

| 项 | 内容 |
|---|---|
| 契约 | `governance_event_log` 1.0.0 → **1.1.0** |
| 变更 1 | 新增**可选** `ref_kind ∈ {checkpoint, annotation, none}` + 三条条件约束（checkpoint ⇒ 非空且非 `per_*`；none ⇒ 必须空；annotation ⇒ 允许 `per_*`/空）；**不声明 default** |
| 变更 2 | `id` **新增** `format: uuid`（1.0.0 只有 `type: string`，故这是**收紧**） |
| 变更 3 | `$id` 由文件名改为 URN `urn:eureka:governance-event-log:1.1.0` |
| 不变 | `event_type` / `source` / `closure_status` 枚举、必填集、`additionalProperties:false` |
| 同批数据动作 | **928 行 id 迁移**（uuid5 确定性映射；sidecar `MAPPING.applied.json`）；**manifest 同窗口重建**（generation 203→**204**） |

## 二、`why`

1. `per_*` 被当作 `checkpoint_ref` 写入（940 非锚点 ref 中 **205** 条）→ 语义污染。
2. 空 `checkpoint_ref` 语义不明（**1,032** = 995 状态_标注 + 37 审查_结论）→ 无法区分「不指向」与「注记」。
3. 生产 `id` 长期存在 32hex（915）/ `evt_*`（13）形态，与 1.0.0 声明的 uuid 语义不符；人类裁「严格 uuid + 迁移」。
4. 契约是公共真相源（§4.12），长期停留在草案会导致 U1/U3/U2 各自解释。

## 三、`excluded_alternatives`

| 备选 | 否决理由 |
|---|---|
| 放宽 `id` 为 anyOf 三形态 | 人类已裁「严格 uuid + 迁移」；放宽会让契约永存脏数据 |
| 禁止空 `checkpoint_ref`（MAJOR） | 1,032 条历史行立刻非法，需迁移/豁免；本波用 `ref_kind` 语义化 + 写侧强制 |
| 只改 schema 不迁移 | 迁移前 928 行非法，B7/U1 会 fail-closed |
| 迁移不重建 manifest | `validate_manifest` 失败 → B7/U1 fail-closed（GN-004 阻断点） |
| 与 CH-HSG-2 合并提交 | 不同 schema / 不同消费者，建议独立 CH |

## 四、`impact`

| 面 | 影响 | 适配 |
|---|---|---|
| `public/schema/governance_event_log/**` | 新增家族子目录 + 1.1.0 | Geass 写入 + CHANGELOG |
| **U1 manifest** | `schema_sha` 随 public schema 变化 | **落 public 后必须再重建一次 manifest**（`generation+1`） |
| **B7 完整性闸门** | manifest 未重建 → `validate_manifest` 失败 → fail-closed | 迁移已完成：`_integrity_gate = ("ok","")` |
| **U1 strict 读取** | `schema_drift` fail-closed | 当前 `manifest.schema_sha == public 1.0.0 sha`（迁移后已对齐） |
| U1 写入器 | 新事件需带 `ref_kind` + 合法 uuid | 按类型赋值（`per_*` → annotation；空 → none；否则 checkpoint） |
| U3 | 停止把 `per_*` 写进 `checkpoint_ref` | 写侧检查 + 单测 |
| U2 | 按 `ref_kind` 分流 | 投影过滤 |
| 历史 | 928 行 id 已迁移；其余逐字节不变 | 无回写（除 id） |

## 五、`changelog`（粘贴用）

见 `CHANGELOG_ENTRY.md`（含「`ref_kind` add-only + `id` 收紧 + 同批迁移 + manifest 重建」）。

## 六、证据与复算

```text
test_reports/f37/hsg/ch1/submission/
├── schema/governance_event_log.schema.json   # 1.1.0 定稿
├── fixtures/                                  # 4 合法 + 7 非法
├── manifest.json                              # 目标路径 / sha256 / 版本
├── validation.json                            # fixture + 真账本 10,311/10,311
└── red_first.json                             # 契约红先证 2/2（迁移 3/3 见 migration/）
```

复算：`python test_reports/f37/hsg/ch1/submission/tools/build_submission.py`

## 七、未做 / 边界

1. **未写 `public/`**；未签契约；未改 `CHANGELOG.md`。
2. 1.1.0 落 public 后：`manifest.schema_sha` 会与 public 1.0.0 不一致 → **必须再重建 manifest**；否则 B7/U1 fail-closed。
3. `rollback --backup` 仍不能防「选错备份」（建议后续加 `--expect-sha`）。
4. 迁移已完成（见 `../migration/EXECUTION.json`）：10,311 行、928 改、manifest gen 204、`_integrity_gate=ok`。
