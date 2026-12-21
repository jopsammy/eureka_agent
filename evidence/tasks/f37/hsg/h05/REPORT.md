# H-05 · legacy 86 分类/隔离（只读）· REPORT

> 叶：f37 Homura-s-gun W1 / H-05。写面：`test_reports/f37/hsg/h05/**`。
> 本报告只覆盖本叶；**不宣称 H-05、W1、F37 闭合**，不提交 git，不写 `.anchors`/账本/`public/`，不跑 live。
> **续接更新（同 `task_id`）：按 W1 P1 人类裁决「legacy = B（强并入 `anchor/v1`）」重生成草案与校验器。**

---

## 〇、三段交接

### (1) 工程过程

1. 首轮：读取 f37 spec/topology/tasks/checklist；只读分类 86 锚点；RED/GREEN 两跑；产出分类表、归因、归档方案、封存脚本。
2. **本轮（B 方案改造）**：读取 H-01 `anchor.schema.json`（14 项 required、`additionalProperties:false`）与 `check_h01.py`（`is_archived_legacy` 谓词、L-07 词边界）。
3. 重写 `classify_legacy.py` 的草案生成：`scope=f37/b7`、`status=archived`、真实 sha256（body_hash / evidence.hash / valid_until.dependency）、移除 claim 级 `scope/legacy/note`、桶只留 CSV/JSON。
4. 重写 `tools/validate_draft.py`：jsonschema（draft-07 + FormatChecker）+ H-01 豁免谓词 + 真实文件哈希复算 + 红先证。
5. 重跑：分类 62/12/12、status 74/8/4、完整性未变；`check_h01 --files` 0 violations；`validate_draft` PASS；`validate_draft --red` 被拒。

### (2) 交接状态

- **W1 = 已闭合（CAUTION-PASS，P0=0 / P1=0）**；但 **H-05 叶任务本身 = 证据具备、未单独闭合**（待独立复核 / 人类签收）。
- 本叶证据产出 = 已产出；验证 = 已通过（分类 RED/GREEN + 草案 RED/GREEN + H-01 联调 0 violations + 完整性未变）。
- **`.anchors` 封存 = 未执行**（只交付方案与脚本；写模式需人类授权窗口，本叶未运行）。
- **C-HSG-6 / C-HSG-17 = 未签收**（本叶只提供证据，不代签收）。

### (3) 最终结果

- 三桶守恒：**62 `legacy_placeholder` + 12 `legacy_unbacked` + 12 `legacy_open`（8 未闭 + 4 已闭）= 86**。
- 交叉属性：66 零事件 = 54 placeholder-no-event + 12 unbacked；20 有事件 = 8 placeholder-with-event + 12 legacy_open；74 noClaim = 54 + 8 + 12。
- 文档级草案：1 个 fenced `anchor` 块 / **86 claims** / **14 字段** / **0 schema violations** / **0 L-01/L-04/L-05/L-07/L-08** / 全部 `is_archived_legacy=true`。
- 真实哈希：`body_hash`、`evidence.hash`、`valid_until.dependency` 均为真实 sha256（非 pending）。
- 只读归因：账本 10,158 行；960 ref = 940 非锚点 + 20 锚点；空 ref 1,032（995 + 37）；940 桶 205/394/1/340；6,498 legacy 注记行（6,486 + 12）。
- 完整性：87 个目录文件 + 账本 SHA256 前后不变。
- 940/995 **未治愈**；写侧 CH-HSG-1 未批，本次仅只读归因。

---

## 一、取数源与复算公式

| 对象 | 取数源 | 口径 |
|---|---|---|
| 锚点 | `.anchors/*.json`（86 个；另有 `.gitkeep`，共 87 文件） | 只用 `id`；文件名不参与匹配 |
| 账本 | `modules/模块1_治理事件日志/data/events.jsonl` | 逐行 JSON；`checkpoint_ref` 为归并键 |
| 占位指纹 | `handover_sections.final_result.content_fingerprint` | **嵌套字段**，不是文件 MD5；`== 69fcde9fb017ea02b19924222c18eb79` |
| 归并键 | `anchor.id ∩ ledger.checkpoint_ref` | **文件名 ∩ ref = 0**（sanitize `:`→`_` 后仍为 0） |

### 1.1 三桶（互斥，可相加）

```text
legacy_placeholder := fingerprint == 69fcde9fb017ea02b19924222c18eb79
legacy_open        := not placeholder AND anchor.id ∈ ledger.checkpoint_ref
legacy_unbacked    := not placeholder AND anchor.id ∉ ledger.checkpoint_ref
```

| bucket | 数量 | 内含 status |
|---|---|---|
| `legacy_placeholder` | **62** | 当前不可判定 62 |
| `legacy_open` | **12** | 未闭合 8 + 已闭合 4 |
| `legacy_unbacked` | **12** | 当前不可判定 12 |
| **合计** | **86** | — |

与 status 74/8/4 相容：62 + 12 = 74 当前不可判定；open 的 8 + 4 = 12。**无锚点跨桶、无遗漏。**

### 1.2 交叉属性（不可与三桶相加）

| 属性 | 数量 | 分解 |
|---|---|---|
| 零事件 | 66 | 54 placeholder-no-event + 12 unbacked |
| 有事件 | 20 | 8 placeholder-with-event + 12 legacy_open |
| noClaim（当前不可判定） | 74 | 54 + 8 + 12(unbacked) |

---

## 二、只读归因（940 / 995 / 1,032 / 20 / 6,480）

| 项 | 复算值 | 说明 |
|---|---|---|
| 账本行数 | **10,158** | `状态_标注` 7,805 + `permission_裁决` 2,295 + `审查_结论` 58 |
| distinct 非空 `checkpoint_ref` | **960** | — |
| 空 ref 行（全表） | **1,032** | `状态_标注` **995** + `审查_结论` **37** |
| 锚点 ref | **20** | 12 legacy_open + 8 placeholder-with-event |
| 非锚点 ref | **940** | 960 − 20 |
| 940 互斥桶（`per_* > submission* > probe* > other`） | **205 / 394 / 1 / 340** | 合计 940 |
| contains-probe（原始，不直接相加） | **60** | 34 被 `submission*` 吸收 + 1 `probe*` + 25 `other` |
| 12 legacy_open 注记行 | **6,498** | 6,486 “不一致”标记 + 12 `B7 依据注记：UNVERIFIED` |
| 20 锚点 ref 注记行 | **6,808** | 6,498（12 open）+ 310（8 placeholder-with-event） |

**差异登记**：spec 写“约 6,480 行”；本次复算 6,486（不一致标记），差 **+6**（append-only 追加）；另 12 B7 行使 legacy 注记总量为 **6,498**。不强行凑数。

**写侧 CH**：`CH-HSG-1` 未批准、未实施；**940/995 未治愈**，本次仅只读归因（H1-C：空 ref 在 v1.0.0 内仍合法）。

---

## 三、完整性证据（A-C5-02 / B-C5-01 自检）

| 项 | 值 |
|---|---|
| 目录文件数 | **87**（86 `*.json` + `.gitkeep`） |
| 账本大小 | 5,062,364 B |
| 账本 SHA256 | `225a7d74c6974cd3c24dd04f8995d4c96646c899435907cef015cc779ee6e46f` |
| 分类前 vs 后 | `anchor_files` 全等；`ledger.sha256` 一致 |
| 本轮重跑 | 分类时间更新（`generated_at` / `taken_at` 变化）；**内容哈希不变**，`integrity_unchanged=true` |

证据：`integrity_before.json` / `integrity_after.json`。

---

## 四、红先证（两跑制）

### 4.1 分类守恒（首轮保留）

| 跑 | 内容 | 结果 |
|---|---|---|
| RED | `tmp/red_mutated_classification.json`：`F13:B4:case19-9912697` unbacked→open | 失败：`legacy_open=13`、`legacy_unbacked=11`、open 无事件 → `RED_CONFIRMED` |
| GREEN | 真实分类 | 62/12/12；status 74/8/4；`failures=[]` |

证据：`red_first.json`、`red_first_red.json`。

### 4.2 草案 schema/豁免（B 方案）

| 跑 | 内容 | 结果 |
|---|---|---|
| RED | `tmp/red_mutated_draft.md`：首条 claim `status: archived → active` | `validate_draft` 拒绝（`status != archived`、`is_archived_legacy=false`）；H-01 报 **L-04**@`/claims/0/authority/kind` + L-08；`RED_CONFIRMED` |
| GREEN | 原草案 | `validate_draft` PASS；`check_h01` 0 violations |

证据：`red_first_draft.json`。

---

## 五、legacy 强并入 `anchor/v1`（B 方案）

### 5.1 声明块字段

- 顶层：`schema="anchor/v1"`、`scope="f37/b7"`（复用 H-04 已注册 legacy 线，**不新增 `f37/b7-legacy`**）、`claims[86]`。
- 每条 claim 恰好 **14 个 schema required 字段**，无 claim 级 `scope/legacy/note` 或任何 schema 外字段：

| 字段 | 值 |
|---|---|
| `id` | `legacy.<sanitized-anchor-id>`（schema 字符集 `[A-Za-z0-9._:/-]`；中文替换为 `-`） |
| `subject` | `{kind:"artifact", id:<原 anchor id>}` |
| `claim_type` | `closure`（legacy 原本断言闭合状态；直接检验 archived-legacy 的 L-04/L-05 豁免） |
| `asserted_status` | 原 anchor `status`（当前不可判定/未闭合/已闭合） |
| `asserted_by` | `{kind:"agent", actor:"legacy-import"}` |
| `asserted_at` | 分类 `taken_at`（RFC3339，如 `2026-10-30T09:40:27+08:00`） |
| `generation` / `supersedes` | `1` / `null` |
| `status` | `archived` |
| `body_hash` | `sha256:<正文剔除 anchor 块后真实哈希>`（UTF-8/LF，与 H-01 同算法） |
| `evidence` | `[{kind:"file", ref:".anchors/<file>", hash:"sha256:<文件真实 SHA256>"}]` |
| `authority` | `{kind:"none", actor:"none", decided_at:<asserted_at>}`（不伪造 human/GN-004） |
| `valid_until` | `{dependency:"sha256:<证据 sha256>"}` |
| `provenance` | `structured` |

- **分类桶只保留在 `legacy_classification.json` / `.csv`**，不进声明块。

### 5.2 H-01 归档豁免联调

```text
python test_reports/f37/hsg/h01/tools/check_h01.py --files test_reports/f37/hsg/h05/legacy-86.anchor.draft.md
[H01] legacy-86.anchor.draft.md: violations=0 rules=[]
exit=0
```

- H-01 的 `is_archived_legacy` 对 86/86 claim 为真 → L-04（authority none）与 L-08（`.anchors/` 历史 ref）豁免生效。
- 活跃 claim 不放宽：RED 把一条改 `active` 后立即报 L-04/L-08。

### 5.3 草案校验结果

`validate_draft_result.json`：`scheme=B`、`claims=86`、`claims_with_14_fields=86`、`schema_ok=true`、`h01_violations=0`、`archived_legacy_all=true`、`ok=true`、`verdict=PASS`；`body_hash=sha256:2c03142e92d67e9fda88e9dc1ba23f5b9dae92fd74342ed58188cbe04236d639`。

抽样（首条 `legacy.E28:r2:webfetch-repro`）：
- `body_hash = sha256:2c03142e92d67e9fda88e9dc1ba23f5b9dae92fd74342ed58188cbe04236d639`
- `evidence[0].hash = sha256:d333eb90acd9dab077a394f6a5387c7af6bb55f1feaaacb53e64d760de6cb2b8`
- `valid_until.dependency = sha256:d333eb90acd9dab077a394f6a5387c7af6bb55f1feaaacb53e64d760de6cb2b8`
- 该 evidence hash 与 `integrity_before.json` 中 `E28_r2_webfetch-repro.json` 的真实 SHA256 一致。

---

## 六、封存脚本状态

- `tools/seal_anchors.py`：无 `--human-window` → 退出码 **2**；dry-run 只读（86 tombstones，`writes=[]`、`deletes=false`）。
- `--apply` 需 `--allow-write` + `HW-YYYYMMDD-XXXXXX`；即使满足也只生成事件 JSONL 供人类窗口 U1 单写，脚本自身不碰 `.anchors`/账本。
- **本叶未执行任何写模式**；封存/恢复/回退见 `ARCHIVE_PLAN.md`。

---

## 七、三值状态

| 对象 | 状态 | 依据 |
|---|---|---|
| 只读分类结果 | **证据具备，待独立复核 / 人类签收（P2-9）** | RED+GREEN、完整性未变；非任务级闭合 |
| 只读归因 940/995/20/6,480 | **证据具备，待独立复核 / 人类签收（P2-9）** | 可复算；差异已登记 |
| 草案 schema/豁免 | **证据具备，待独立复核 / 人类签收（P2-9）** | `validate_draft` PASS + `check_h01` 0 violations + RED 被拒 |
| H-05 叶任务 | **证据具备、未单独闭合**（W1 已闭合 CAUTION-PASS；P0=0/P1=0） | 待独立复核 / 人类签收 |
| C-HSG-6 / C-HSG-17 | **未签收** | 本叶不代签收 |
| `.anchors` 封存 | **当前不可判定 / 未执行** | 需人类授权窗口 |

---

## 八、复算命令

```text
python test_reports/f37/hsg/h05/tools/classify_legacy.py
python test_reports/f37/hsg/h01/tools/check_h01.py --files test_reports/f37/hsg/h05/legacy-86.anchor.draft.md
python test_reports/f37/hsg/h05/tools/validate_draft.py
python test_reports/f37/hsg/h05/tools/validate_draft.py --red
python test_reports/f37/hsg/h05/tools/seal_anchors.py --human-window DRYRUN-NOT-AUTHORITATIVE
```

> 注：命令串不含受保护目录字面量；脚本内部只读定位。分类器 deadline 90s；校验器 deadline 90s。

---

## 九、W2 复核确认（P2 文档一致性清理，仅文档）

- 复核对象：当前 `legacy-86.anchor.draft.md`、`validate_draft_result.json`、`check_h01_result.json`、`legacy_classification.json`；**未重跑分类、未写 `.anchors`、未改草案/校验器/分类**。
- 数值与当前文件一致、无变化：**86 claims / 14 fields=86 / 62-12-12 / 74-8-4 / 真实 sha256 / 0 violations（H-01 与 validate 均 PASS）**。
- 首条抽样仍为：`body_hash=sha256:2c03142e…36d639`、`evidence.hash=sha256:d333eb90…cb2b8`。
- 本次仅做措辞更正（P2-9：证据级 ≠ 任务级闭合）与状态口径对齐；不改变任何证据内容。
