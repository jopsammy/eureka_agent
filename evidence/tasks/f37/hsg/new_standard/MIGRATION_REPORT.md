# FINAL · legacy 86 新标准迁移报告（MIGRATION_REPORT.md）

> **状态：迁移产物已生成并通过独立校验；真实归档/封存未 apply；人类/GN-004 签收未做；F37 / W6 未闭合。**
> 写面：仅 `test_reports/f37/hsg/new_standard/**`。未写 `.anchors/**`、`public/**`、共享核/桥、共享 `b7`、真实 U1 账本、`.trae/documents/archive/anchors/**`；未启动 dev/核/桥；未弹可见窗。

---

## 〇、三段交接

### (1) 工程过程

1. 读 spec §10/§11/§12、§5.2 legacy 归档口径、§6.2 L-04/L-08 归档豁免；读 H-05（分类/草案/归档方案）、H-12（迁移 dry-run）、H-01 schema/checker、H-02 validator、H-13 旧投影。
2. 以 H-05 `legacy-86.anchor.draft.md` 的 86 条 claim 为**逐字输入**，重写文档头为 FINAL，生成 `legacy-86.anchor.md`。
3. 用 H-01 `--fix-body-hash` 重算全部 86 条 `body_hash`；旧 draft body_hash `sha256:2c03…` → 新 `sha256:eee9…`（已变更）。
4. 生成 `legacy_classification.json`（含 claim/evidence 映射）、`legacy_bucket_map.json`、`claims_manifest.json`、`snapshot.json`（新标准 archive 投影，单一 cluster）。
5. 独立复核：H-01 strict、H-02 validator、逐条 evidence hash 直接复算、snapshot 不变量、保护面 before/after；再跑 4 条红先证（RED 必须失败 / GREEN 通过）。
6. 写本报告。未做任何真实应用动作。

### (2) 交接状态

- **迁移产物 = 已生成（86/86 已验证）**。
- **真实应用 = 未闭合**：`.anchors` 归档/封存、tombstone U1 单写、`.trae/documents/archive/anchors/` 落位、人类/GN-004 签收均未发生。
- **F37 / W6 = 未闭合**；不得以本报告宣称闭合。
- 下一接续：主线程验收 → 人类/GN-004 签收 → 人类窗口内 apply（见 §六）。

### (3) 最终结果

| 项 | 值 |
|---|---|
| 文档 | `test_reports/f37/hsg/new_standard/legacy-86.anchor.md` |
| 文档 SHA256 | `sha256:df1d9caa0556dd8b6df09614f88a613364de94da89159190115030f8a424a59b`（81,089 B） |
| `body_hash` | `sha256:eee92cc714feddaf620d3f61eb40561f800b311c2c9bd2cdd49fad27cf16f377`（86 条一致） |
| claims | **86 / 86**，`schema=anchor/v1`，`scope=f37/b7`，唯一 anchor 块 |
| H-01 strict | 86 claims，**0 violations**（rc=0） |
| H-02 validator | 86/86 合法，**0 violations**，`hash_recomputations=86`，verdict PASS |
| evidence hash | 86/86 与 `.anchors` 实际字节 SHA256 一致 |
| snapshot | `source=archive`，`active=0`，`archived=86`，`total=86`；**clusters 恰好 1 个**（`f37/b7::closure`） |
| 红先证 | **4/4**：RED 4 次均失败，GREEN 4 次均通过 |
| 保护面 | `.anchors` 87 文件树 SHA256 前后一致；真实 U1 账本 SHA256 前后一致 |
| 真实 apply | **未执行** |
| 人类/GN-004 签收 | **未发生** |

---

## 一、最终文档：86/86 已按新标准改造

### 1.1 文档头（显式 FINAL）

文档头显著标注：`FINAL · legacy 86 新标准归档数组 · 86/86 已验证`；全文无 draft 口吻、无 `pending`、无 claim 级 `bucket` / `note` / `legacy` 字段。

### 1.2 每一条 claim 的形状

86 条全部满足（逐条机检，`validation/verify_final.json`）：

| 字段 | 值 |
|---|---|
| `id` | `legacy.<legacy id>`（86 个唯一） |
| `subject` | `{kind:artifact, id:<legacy id>}` |
| `claim_type` | `closure`（86/86） |
| `asserted_status` | 74 `当前不可判定` / 8 `未闭合` / 4 `已闭合` |
| `asserted_by` | `{kind:agent, actor:legacy-import}` |
| `asserted_at` | `2026-10-30T09:40:27+08:00`（H-05 只读分类 `taken_at`） |
| `generation` | `1` |
| `supersedes` | `null` |
| `status` | `archived`（86/86） |
| `body_hash` | `sha256:eee9…`（86 条一致；剔除 anchor 块后的正文真实哈希） |
| `evidence` | `[{kind:file, ref:.anchors/<file>, hash:sha256:<real>}]`（每条 1 项） |
| `authority` | `{kind:none, actor:none, decided_at:2026-10-30T09:40:27+08:00}`（86/86） |
| `valid_until` | `{dependency:<该条 evidence hash>}` |
| `provenance` | `structured` |

- **无伪造 human / GN-004**：`authority.kind=none` 86/86，`authority_none=86`。
- **无 SUPPORTED**：`authority none + archived + 无 witness` ⇒ snapshot `supported=0`。
- **body_hash 重算证据**：`generation_summary.json` 记录旧值 `2c03…` → 新值 `eee9…`，`body_hash_changed=true`；`--fix-body-hash` 输出见构建日志。

### 1.3 归档豁免的边界

86 条 claim 均同时满足 `claim_type=closure`、`status=archived`、`provenance=structured`、`authority.kind=none`、`evidence.kind=file` 且 `ref` 指向 `.anchors/`，因此仅 L-04 / L-08 享受 spec §6.2 的 legacy 归档豁免；**活跃 claim 未放宽**（红先证 R2/R3 证明：改成 active 或 human 后立即失败）。

---

## 二、旧桶 → 新标准映射（provenance metadata，不进 anchor 块）

| 旧桶 | 数量 | 旧 status | 新标准落点 |
|---|---|---|---|
| `legacy_placeholder` | 62 | 当前不可判定 62 | 86 条同一 `anchor/v1` claim：`status=archived`、`authority=none`、`provenance=structured`；桶名只进 `legacy_bucket` 元数据 |
| `legacy_unbacked` | 12 | 当前不可判定 12 | 同上；`evidence` 仍绑定真实 `.anchors` 文件哈希 |
| `legacy_open` | 12 | 未闭合 8 + 已闭合 4 | 同上；历史断言保留在 `asserted_status`，不升级为活跃闭合 |
| **合计** | **86** | **74 / 8 / 4** | **86 claims，0 active，0 supported** |

守恒证明（`legacy_classification.json.conservation`）：

- `62 + 12 + 12 = 86`（`bucket_sum=86`，与 H-05 完全一致）；
- `74 + 8 + 4 = 86`（`status_sum=86`）；
- `buckets_ok=true`、`status_ok=true`、`bucket_equals_86=true`、`status_equals_74_8_4=true`。

映射产物：

- `legacy_bucket_map.json`：三桶 → claim id / source file 全量清单；
- `claims_manifest.json`：86 条逐条 `claim id / subject id / status / generation / body_hash / evidence ref+hash / source_file / legacy_bucket`；
- `snapshot.json`：桶只出现在 `claims[].legacy_bucket`，**不作为 cluster，不构成第二 topology**。

---

## 三、新标准 UI 快照（非旧 bucket 图）

`snapshot.json`：

```json
{
  "source": "archive",
  "counts": {"active": 0, "archived": 86, "total": 86},
  "clusters": [{
    "key": "f37/b7::closure",
    "scope": "f37/b7",
    "claim_type": "closure",
    "members": 86,
    "status_counts": {"当前不可判定": 74, "未闭合": 8, "已闭合": 4},
    "evidence_present": 86,
    "authority_none": 86,
    "supported": 0
  }],
  "claims": "86 条新标准字段 + legacy_bucket provenance"
}
```

- **clusters 长度机检 = 1**；无第二个 cluster。
- 不含 active claims；per-claim `supported=false` 且 `support_basis=authority.kind=none; archived; no witness`，**不伪造支持**。
- 与 H-13 旧投影的差异：旧投影把 `.anchors` 当 archive 视图并保留桶分组；本快照以 `anchor/v1` claim 为唯一成员来源，桶降为 provenance。

---

## 四、独立校验证据

| 校验 | 结果 | 证据 |
|---|---|---|
| H-01 strict | 86 claims，0 violations，rc=0 | `validation/h01_final_r1.json` |
| H-02 validator | 86/86 合法，0 violations，hash_recomputations=86，PASS | `validation/h02_final_r1.json`、`h02_timing.json` |
| 逐条 evidence hash 复算 | 86/86 match，0 mismatch | `validation/evidence_hashes_final_r1.json` |
| 文档形状 / 字段 / archived 不变量 | 全部 OK | `validation/verify_final.json` |
| snapshot 不变量 | 全部 OK（1 cluster、74/8/4、supported=0） | `validation/verify_final.json` |
| 总判定 | **PASS**（无 failed checks） | `validation/verify_summary.json` |

### 4.1 红先证（4 条，RED 真失败 / GREEN 真通过）

| # | 变异 | 期望失败检查 | RED | GREEN |
|---|---|---|---|---|
| R1 | 删除 1 条 claim（86→85） | `claims_count_86` | 失败 ✅ | 通过 ✅ |
| R2 | 第 1 条 `status=active` | `h01_strict_86_zero`（L-04/L-08） | 失败 ✅ | 通过 ✅ |
| R3 | 第 1 条 `authority=human` 但无权威证据 | `claim_archive_invariants`（并触发 L-08） | 失败 ✅ | 通过 ✅ |
| R4 | 伪造第 1 条 evidence hash 为全 0 | `h02_validator_86_legal`（L-03） | 失败 ✅ | 通过 ✅ |

日志：`red_first/red_first.json`、`red_first/RED_*.md`、`red_first/RED_*.txt`；逐案 GREEN/RED 明细在 `validation/green_*` / `validation/red_*`。**每条 RED 都是对真实迁移文档的等值变异，GREEN 是未变异原文档。**

### 4.2 保护面（未触碰）

| 对象 | before | after | 结论 |
|---|---|---|---|
| `.anchors` 文件数 | 87 | 87 | 不变 |
| `.anchors` 树 SHA256 | `sha256:e0d5f8973d4316ea94b88689a52d179c237e14043b5b57cfa95d763790b1c172` | 同左 | 不变 |
| 真实 U1 账本 SHA256 | `sha256:5ec3fe60fcb31e4b12744afced06a81d5aa8065c4b45df5b82131cc5e40be011` | 同左 | 不变 |

证据：`validation/integrity_before.json`、`validation/integrity_after.json`、`validation/protection.json`。命令口径：Python `hashlib.sha256` 对 87 个 `.anchors` 文件逐个取哈希后按文件名排序做树摘要；账本直接整文件 SHA256。

---

## 五、H-01 与 H-02 的口径差异（无冲突）

- 两者对同一字段**未发现冲突**；本次以 **H-01 schema + spec** 为准，未静默放宽。
- H-01 负责：schema、DOC-UNIQUE、L-02、L-04、L-05、L-07、L-08、body_hash。
- H-02 负责更严格：额外实现 **L-03（证据存在 + 真实 hash）** 与 **L-06（跨文档 generation）**；`hash_scope=all` 下 86/86 证据哈希复算。
- 红先证 R4 证明：伪造 evidence hash 在 H-01 不报、在 H-02 报 **L-03**——这是职责差异，不是冲突。
- L-04/L-08 的归档豁免由两工具**同一显式谓词**判定（closure/evidence + archived + structured + authority none + `.anchors/` file ref）；活跃 claim 不放宽。

---

## 六、仍未 apply / 未签收（主线程下一步）

以下**均未执行**，本报告不声称完成：

1. **真实 `.anchors` 归档/封存**：未移动、未删除、未改只读 ACL。
2. **U1 tombstone 单写**：86 条 `anchor.archived` 未写入真实账本；仅 H-12 dry-run 在临时副本演练过。
3. **`.trae/documents/archive/anchors/legacy-86.anchor.md` 落位**：**已由主线程字节级复制完成**（见 §6.0；source/target SHA256 相同）。
4. **真实 seal `--apply`**：未执行；`seal_anchors.py` 未加 `--apply` / 未用人类 token。
5. **人类复核分类表 / GN-004 独立审查 / 最终签收**：未发生。
6. **F37 / W6**：未闭合。

### 6.0 主线程应用记录（2026-10-31）

- **已落位**：`.trae/documents/archive/anchors/legacy-86.anchor.md`。
- 方式：从 `test_reports/f37/hsg/new_standard/legacy-86.anchor.md` 字节级复制；源/目标 SHA256 均为 `sha256:df1d9caa0556dd8b6df09614f88a613364de94da89159190115030f8a424a59b`，`byte_identical=true`。
- 记录：`test_reports/f37/hsg/new_standard/ARCHIVE_PLACEMENT.json`。
- **仍未 apply**：`.anchors` 只读封存 / U1 `anchor.archived` tombstone 单写 / 人类与 GN-004 签收。归档文档落位不等于封存完成。

### 6.1 建议的应用顺序（主线程）

1. 验收本目录：`legacy-86.anchor.md` + 3 个 JSON + `validation/verify_summary.json` + `red_first/red_first.json`。
2. 确认文档 SHA256 仍为 `sha256:df1d9caa…`；如改动正文，必须重跑 `--fix-body-hash` 并重新校验。
3. 人类复核分类守恒（62/12/12、74/8/4）并签收；GN-004 独立审查同一产物。
4. 签收后，将文档**字节级复制**到 `.trae/documents/archive/anchors/legacy-86.anchor.md`（复制后再跑 H-01/H-02，body_hash 不应变化）。
5. 人类授权窗口内，以 H-05 `seal_anchors.py` 生成 86 条 tombstone，由 U1 单写追加；**不删除** `.anchors` 文件。
6. 施加 `.anchors` 只读封存；记录封存前后快照；保留 `anchor.reopened` + 新 generation + 新证据 + human/gn004 权威作为唯一恢复路径（复用 `.anchors` 历史证据不得直接回活跃集）。
7. 以 `snapshot.json` 作为 UI archive 投影输入；桶只作 provenance，不得渲染为 cluster。

---

## 七、复跑命令（均 < 5 分钟，无可见窗）

```powershell
python test_reports/f37/hsg/new_standard/tools/build_new_standard.py
python test_reports/f37/hsg/new_standard/tools/verify_final.py
```

---

## 八、产物清单

| 文件 | 内容 |
|---|---|
| `legacy-86.anchor.md` | FINAL 文档级 `anchor/v1` 块，86 claims |
| `legacy_classification.json` | 分类 + claim/evidence 映射 + 守恒证明 |
| `legacy_bucket_map.json` | 三桶 → claim id / source file（provenance only） |
| `claims_manifest.json` | 86 条逐条可审计清单 |
| `snapshot.json` | 新标准 archive UI 快照（1 cluster，active=0） |
| `generation_summary.json` | 生成摘要（含 body_hash 新旧值） |
| `validation/*` | H-01/H-02、evidence、snapshot、保护面、红先证日志 |
| `red_first/*` | RED 变异文档与红先证汇总 |
| `tools/*` | 可复跑生成与校验脚本 |
