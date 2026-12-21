# B1 真相迁移 · 独立审计叶报告

- 角色：B1 真相迁移 **独立审计叶**（非 producer）
- 审计对象：`test_reports/f37/hsg/migration_v2/b1/staging/`（44 篇 v2） vs `test_reports/f37/hsg/h14/documents/`（44 篇 v1）
- 写面：仅 `test_reports/f37/hsg/migration_v2/b1/independent/**`（未改 staging / producer 脚本 / h14 / .trae / public / modules / .anchors）
- 判定来源：**独立复算**；未 import producer B1 代码，未复用 producer 判定；未使用 producer 的 truth_map 作为审计依据（仅事后交叉对照，见 §8）
- 生成时间：2026-11-19（UTC）

## 0. 结论（一句话）

**44/44 独立通过**：`mismatch = 0`、`UNDECIDABLE = 0`；root before/after 均独立复算命中 pin/baseline；8/8 红先证变异均被字段级判 FAIL；v1 审计器源 44 PASS；v2 staging 按预期 `UNDECIDABLE + v2_semantics_not_implemented`。

## 1. 总判定

| 项 | 结果 |
|---|---|
| 逐篇字段级 mismatch | **0 / 44** |
| UNDECIDABLE | **0 / 44** |
| root before（源 44） | `sha256:874ec35b5d2330d410c391aa4cf0f785c001a90da2194447c5c03c4aa2d309a8` = pin ✅ |
| root after（staging 44） | `sha256:274da4206e5317508a429812d496017331828b38c33a06b0ef4f0818c9640e31` = baseline ✅ |
| 独立检查器 verdict | `PASS` |
| 是否可提交下一层独立验证 | **可**（附 §12 两条已知限制） |

## 2. 独立推导的真相规则（逐条复算）

源事实：`h14/a/inventory.json`（48 行，其中 44 行对应文档）、`h14/b/classification.json`（44 篇）、`h14/c/tools/gen_documents.py`、44 篇 v1 当前 header 字节。

| # | 规则 | 独立复算结果 |
|---|---|---|
| 1 | `asserted_status` = H-14a `status_raw.value` 原文 | 44/44 staging 等于原文；44/44 与源 v1 header 的规范化值不同（如 `已闭合` → `S3a-runtime 已正式闭合（2026-08-21）`） |
| 2 | `status` = bucket 映射（closed/terminal-dispatch→closed；open/partial→declared；not-started→unverified） | 44/44 命中；显式核对两处纠正：`f37-homura-s-gun`（open→declared）、`popper-sword`（partial→declared） |
| 3 | `generation`=1、`supersedes`=null | 44/44；源 v1 的 gen3/4 + self-supersedes 未被保留；未发现 2026-11-16 bump 记录支持保留 |
| 4 | `claim_type` = H-14b；`authority.kind/actor` = authority_raw 映射 | 44/44；`human+gn004/human→human`、`gn004→gn004`、`none→none`，actor 保持原文；无伪造 human/gn004 |
| 5 | `evidence` = v1 header 真实 refs（序不变）＋当前字节复算 | 44/44 refs 一致；**184 条哈希全部为当前字节**；唯一源侧漂移 `f31` 已按当前值采用 |
| 6 | `relations`：仅 `s3a-power-control` 3 条 `depends_on`（S1 / S2-b / S2） | 吻合：`h14.task.s1-activation`、`h14.task.s2-b-delegation`、`h14.task.s2-continuity`；其余 43 篇 `[]`；无 self、无派生/demo 边、无 >8 |
| 7 | `body_hash` 只去 header 后不变；正文字节与源完全相同 | 44/44 body_hash 复算一致（源与 staging 双方）；44/44 body 字节逐字节相同 |
| 8 | `schema`=v2；v1 源仍按 v1 读通 | staging 44/44 `anchor-header/v2`；源 44/44 `anchor-header/v1` 可解析；v1 审计器源跑 PASS（§7） |

`valid_until.dependency`（非 1–8 明列，按生成器规则 `= evidence[0].hash` 复算）：44/44 = 当前首条证据哈希（其中 `f27`/`f31`/`f37` 相对 v1 发生更新，均与当前字节一致）。

### 字段级计数

| 检查 | 计数 |
|---|---|
| asserted_status 原文恢复 | 44/44 |
| status bucket 映射 | 44/44 |
| generation/supersedes | 44/44 |
| claim_type | 44/44 |
| authority | 44/44 |
| evidence 条目数 / 哈希当前 | 184 / 184（44/44 文档全绿） |
| body 字节一致 | 44/44 |
| body_hash 复算（源 / staging） | 44/44 · 44/44 |
| UTF-8 严格（无 BOM / 无 U+FFFD / 无 CRLF / 无解码错误） | 源 44 + staging 44 |
| schema v2 / 源 v1 可读 | 44/44 · 44/44 |
| relations 总数 / 非空文档数 | 3 / 1 |

## 3. Merkle root（独立实现）

- leaf payload：`(content_hash, generation, scope, status)`，`content_hash = sha256(全文件字节)`，排序键 `(anchor_id, generation)`。
- 交叉复算：源 44 → `874ec35b…`（= pin）；staging 44 → `274da420…`（= baseline）。

**编码约定透明说明**：本工程冻结的 interior 约定为
`SHA256(0x01 || ASCII("sha256:<hex>")_left || ASCII("sha256:<hex>")_right)`（带 `sha256:` 前缀的十六进制串直接拼接），它同时复现两个 pin。标准 RFC6962 的“原始 32 字节” interior 写法**不能**复现 pin：
- 源：`sha256:ad1242d7365f280f45c2f48e52c8aa6e4f6d07cf12a046a9ac63e5ac580cc1cb`
- staging：`sha256:e4dc196eb9bdff115024d9918c166b461e7e896226df0b23b3f1a651b3b946a2`

以上已作为 `roots.alternative_raw_byte_node` 记入 `B1_INDEPENDENT.json`，不是失败项。

## 4. 已知漂移（f31）

| 字段 | 值 |
|---|---|
| ref | `.trae/specs/f31-architecture-audit/note.md` |
| v1 声明（旧） | `sha256:4c58c8e56090c4bf45e3aed7e294d4ec87a3afb6f917d4633ed9558a6d7b930a` |
| 当前字节 | `sha256:62c3b9a125c6a6134a38ea2157264d5710de48cc3b57b7383c99effdcc8fcb07` |
| staging 采用 | 当前值（正确） |
| owner | **未确认**（源侧漂移，需 owner 对账；不阻断本次真相迁移的字节正确性） |

独立扫描未发现其它 evidence 漂移（源 v1 仅此 1 条；staging 184/184 全为当前字节）。

## 5. 关系（唯一非空）

`s3a-power-control` → 3 条 `depends_on`：`h14.task.s1-activation`、`h14.task.s2-b-delegation`、`h14.task.s2-continuity`。依据 `.trae/specs/s3a-power-control/spec.md:31` 明列 S1 / S2 / S2-b；三个目标 claim id 均存在。其余 43 篇 `[]`。

## 6. v2 staging 字段级对比

`B1_INDEPENDENT.json` 的 44 行逐篇记录 mismatch 列表；最终 `mismatch_count = 0`。输出文件内的写入字面量断言（`expected == actual`）覆盖：`id / subject / claim_type / asserted_status / asserted_by / asserted_at / generation / supersedes / status / body_hash / evidence / authority / valid_until / provenance / relations`。

## 7. 外部审计器结果（经 F40 唯一入口）

### 7.1 `audit_generator.py` · 源 44（`--schema v1`）

- verdict **PASS**，`fatal_reasons=[]`，`undecidable_reasons=[]`
- root `874ec35b…`（与 snapshot/oracle 一致）
- evidence 检查 184 条：183 ok + 1 已登记残余（f31，allowlist），未 allowlist 的漂移 **0**
- H-14a 交叉：`asserted_status_mismatch_count=44`、`lifecycle_canonical_mismatch_count=2`（f37 / popper-sword）

### 7.2 `audit_generator.py` · staging 44（`--schema auto`）—— 预期限制

- verdict **UNDECIDABLE**，`undecidable_reasons=["v2_semantics_not_implemented"]`
- 44 行均解析为 `anchor-header/v2`；root 复算 `274da420…`（与 §3 一致，构成独立交叉校验）
- 同时报 `fatal` 项（224 字段差异等）属 **v1 参考基准 vs v2 真相** 的预期差异；按判定优先级为 `UNDECIDABLE`，**不是产品红**

### 7.3 `anchor_validate.py` · staging

- verdict **PASS**：44 files / 44 claims / 0 violations / 0 block / 184 次哈希复算 / carrier `header=44`

## 8. 与 producer truth_map 的交叉对照（仅参考，非依据）

在完成自有推导后，只读比对：staging 44 篇 claim 与 `b1/truth_map.json` 的 `rows[].target` **逐字段 0 差异**。此为事后一致性交叉检查，**不构成**本报告的判定依据。

## 9. 红先证（8/8）

未变异 staging 判 `PASS`；每个变异（临时副本，源/staging 本体未改）均被判 `FAIL`，且失败字段与预期一致：

| 变异 | 检测 | 失败字段 |
|---|---|---|
| asserted_status_normalized | ✅ | `asserted_status` |
| status_bucket | ✅ | `status` |
| generation_self | ✅ | `generation`,`supersedes` |
| body_drift | ✅ | `body_bytes`,`body_hash` |
| stale_f31_evidence | ✅ | `evidence` |
| relation_self_or_over | ✅ | `relations`,`relations.target` |
| claim_type | ✅ | `claim_type` |
| authority_upgrade | ✅ | `authority` |

判定口径：红先证以**字段级 mismatch** 为“检出”，不依赖 root 变化；因此证明各字段判据有区分力（非恒真）。

## 10. 器械自检（观测动作确实发生）

- 文件集：源 44 / staging 44 / classification 44；slug 集三者完全一致；inventory 48 行含 4 行非文档。
- 哈希复算：本检查器证据 184 条；`audit_generator` 源 184 条；`anchor_validate` 184 条 —— 三路均报告 184。
- 编码扫描：源/staging 各 44 文件，`crlf=0 / bom=0 / replacement_char=0 / decode_error=0`。
- 适配器证据：30 个 case，每个 case 目录均含 `result.json`、`time_wall.json`、`preflight.json`、`cmd.json`、`stdout.log`、`stderr.log`、`progress.txt`、`resources.json`、`orphans.json`；全部 `wall_violation=false`，`wall_actual ≤ 0.6s`（上限 120s）。
- 无 UNDECIDABLE/BLOCKED/TIMEOUT/STALL。

> 置信边界：上述只证明**观测动作发生**且结论稳定；它不把 v1 审计器的 v2 语义缺口变成绿。

## 11. 复算命令（全部经 F40 唯一入口）

```powershell
# 1) 独立检查器（green）
python test_reports/_harness/test_entry_adapter.py `
  --script test_reports/f37/hsg/migration_v2/b1/independent/independent_check.py `
  --case-id b1-independent-green-final `
  --evidence-dir test_reports/f37/hsg/migration_v2/b1/independent/adapter_runs/green_final `
  --case-timeout-s 120 --whole-timeout-s 120

# 2) 红先证（8 变异，示例）
python test_reports/_harness/test_entry_adapter.py `
  --script test_reports/f37/hsg/migration_v2/b1/independent/independent_check.py `
  --script-arg --mutate --script-arg asserted_status_normalized `
  --case-id red-asserted_status_normalized `
  --evidence-dir test_reports/f37/hsg/migration_v2/b1/independent/adapter_runs/redgreen_final

# 3) v1 审计器 · 源 44（PASS）
python test_reports/_harness/test_entry_adapter.py `
  --script test_reports/f37/hsg/full_authorization/audit_generator/audit_generator.py `
  --script-arg audit --script-arg --schema --script-arg v1 ...（完整参数见 run_log.json）

# 4) v1 审计器 · staging 44（预期 UNDECIDABLE + v2_semantics_not_implemented）
python test_reports/_harness/test_entry_adapter.py `
  --script test_reports/f37/hsg/migration_v2/b1/independent/run_v2_undecidable.py

# 5) anchor_validate · staging（PASS）
python test_reports/_harness/test_entry_adapter.py `
  --script "modules/模块13_Homura-s-gun锚点契约/validators/anchor_validate.py" `
  --script-arg test_reports/f37/hsg/migration_v2/b1/staging ...
```

完整命令、run_id、时间、退出码、墙值见 `run_log.json`。

## 12. 已知限制 / 提交下一层的条件

1. **v1 审计器不能判 v2**：`audit_generator.py --schema auto` 对 v2 固定返回 `UNDECIDABLE + v2_semantics_not_implemented`。这是审计器能力缺口，不是 staging 缺陷；下一层若需要 v2 语义审计，必须另行实现（本叶不改它）。
2. **f31 owner 未确认**：证据哈希按当前字节正确采用，但源侧为何从 `4c58…` 漂移到 `62c3…` 需 owner 对账；不影响字节级真相。
3. 本叶**未**发布到 `h14/documents`、未写 `.anchors`、未 pin oracle/root；staging 原样未改。

在上述两条被显式继承的前提下，**可提交下一层独立验证**。

## 13. 证据清单

| 文件 | 内容 |
|---|---|
| `independent_check.py` | 独立检查器（stdlib-only；不 import producer） |
| `B1_INDEPENDENT.json` | 44 行 + 总判定 + mismatch + root before/after + 桶纠正 + 编码扫描 |
| `B1_INDEPENDENT.md` | 本报告 |
| `B1_INDEPENDENT_REDGREEN.json` | 8 变异汇总（字段级检出） |
| `redgreen/red_*.json` | 每变异的完整判定与 mismatch |
| `audit_v1_source/{state44_independent,diff,run_log}.json` | v1 审计器源 44 结果 |
| `audit_v1_staging/{…}.json` | v1 审计器 staging（预期 UNDECIDABLE） |
| `anchor_validate_staging.json` | v2 staging 合法性校验结果 |
| `adapter_runs/**` | 30 个 F40 适配器 case 证据（result/time_wall/preflight/…） |
| `run_log.json` | 实际命令 / run_id / 时间 / 退出码 / 墙值 |

---

> 规则召回：本节点已逐字召回并加载 `G0-zero-mask-meta-discipline-ritual`（Zero/lelouch）；继续向下传递本召回块。
