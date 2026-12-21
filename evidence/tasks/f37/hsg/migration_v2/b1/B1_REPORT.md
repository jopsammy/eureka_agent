# B1_REPORT — H-14 44 篇 header 真相对齐（staging）

> **范围**：`test_reports/f37/hsg/migration_v2/b1/**`。
> **未写**：`h14/documents/**`、`.trae/**`、`public/**`、`prompt/UI/Cherry/.anchors/**`、其他 44 篇以外文档。
> **未发布、未 pin oracle/root、未调用 Homura。**

## 1. 判定

**PASS — 44 篇 v2 staging 已完成真相对齐，可提交下一层独立验证；但尚未发布到 H-14。**

| 验收项 | 结果 |
|---|---|
| truth map | 44/44 行；**UNDECIDABLE = 0**；owner 未确认 1（f31） |
| `asserted_status` 恢复 H-14a 原文 | 44/44（当前 v1 全部为规范化值） |
| `status` 按 `status_bucket_derived` 映射 | 44/44；两处纠正 `f37-homura-s-gun` open→declared、`popper-sword` partial→declared |
| `generation` / `supersedes` | 44/44 = `1` / `null`；**self-supersedes = 0** |
| `claim_type` / `authority` | 44/44 按 H-14b / H-14a 显式映射；**未伪造 human/gn004** |
| staging 文件集 | 44/44；仅 header 改动 |
| `body_hash` | 44/44 declared == recomputed == source |
| 正文 body 字节 | 44/44 与源完全相同 |
| UTF-8 | 44/44 严格 UTF-8；BOM=0、U+FFFD=0、CRLF=0 |
| evidence | 184/184 全部为当前源字节；f31 一处漂移已按当前 hash 修正（owner 未确认） |
| relations | 总计 **3** 条，仅 `s3a-power-control`；无 self / 派生 / demo / >8 |
| schema | 44/44 `anchor-header/v2`；v1 源双读 44/44 可解析 |
| 源 SHA 不变 | 44/44（`baseline.json` 前后一致） |
| Merkle root | before `874ec35b…` == pin；after `274da420…`（已变，未 pin） |
| 独立审计 | 44/44 通过；字段 mismatch **0**；红先证 **8/8** |
| F40 正式执行 | **6/6 PASS**（run `20261119T075423Z_432`，wall 8.36s / 120s） |

## 2. 用户裁决的落地

“这 44 篇是之前演示的锚点样张；直接让他们对齐现实，让机械头对齐真相。”

本批不再保留当前 v1 header 的三类样张表象：

1. **状态被规范化**：44/44 `asserted_status` 原本写成 `已闭合` / `pending` / `unverified`，与 H-14a `status_raw.value` 原文全部不同 → 全部恢复原文。
2. **生命周期与源 bucket 不一致**：`f37-homura-s-gun`（源 open）与 `popper-sword`（源 partial）当前 header 写成 `closed` → 按源 bucket 改为 `declared`。
3. **无记录的 generation bump / self-supersedes**：42 篇 gen3、2 篇 gen4，`supersedes` 全部指向自身；正文 §五与 H-14c 生成器均声明 `generation=1 / supersedes=null`，且 h14/a/b/d/g 无 2026-11-16 bump 记录 → 全部回到 `1 / null`，不保留 self。

## 3. Truth map

`B1_TRUTH_MAP.md` / `truth_map.json`：44 行，逐篇记录 `source_status / source_bucket / current_header / target decision / 依据 / UNDECIDABLE`。

### 3.1 状态映射表（唯一）

| `status_bucket_derived` | `claim.status` | 篇数 |
|---|---|---|
| `closed` | `closed` | 30 |
| `terminal-dispatch` | `closed` | 3（`s3b-idempotency-branch`、`s3b-independent-review`、`converge-s45-render-alignment`） |
| `open` | `declared` | 11（含纠正 `f37-homura-s-gun`） |
| `partial` | `declared` | 2（`s5-finalization`、`unfreeze…`；含纠正 `popper-sword`） |
| `not-started` | `unverified` | 1（`f24-beta-final-freeze`） |

> 纠正后的分布：`closed 30 / declared 13 / unverified 1`。

### 3.2 deferred / claim_type

`f24-beta-final-freeze`：H-14b `kind=deferred`、`claim_type=evidence`、bucket `not-started` → `status=unverified`。按 classification 显式映射，不伪造 closure。

### 3.3 权威

`authority_raw` 原样映射：`human+gn004` / `human` → `kind=human`；`gn004` → `kind=gn004`；`none` → `kind=none`（`f35-ux-soundscape` 保持 `none/none`）。`decided_at` 保留原值。

### 3.4 逐篇依据

见 `B1_TRUTH_MAP.md` §2：每篇记录 status 证据行、bucket、正文 generation 行、classification claim_type、authority 来源、evidence 复算、relations 依据。

## 4. Staging 与机械校验

- staging：`migration_v2/b1/staging/*.md`（44 篇）。
- 只替换顶部唯一 `anchor-header` fence；正文未动。
- `body_hash`：44/44 declared == recomputed == source；正文去 fence 后字节 44/44 与源完全相同。
- 源文件 SHA：44/44 与 `baseline.json` before 一致；且 44/44 与 `test_reports/f37/anchor_audit/full44/state44.json` 的 2026-11-16 `document_bytes_sha256` 完全一致（0 mismatch）。本批**未写** `h14/documents/**`。
- UTF-8：源 44 + staging 44 全部严格 UTF-8，BOM=0、U+FFFD=0、CRLF=0。
- schema：44/44 `anchor-header/v2`；`anchor_validate` staging：**files=44 / claims=44 / violations=0 / hash_recomputations=184 / verdict=PASS**。
- v1 双读：源 44 仍按 `anchor-header/v1` 解析通过；源的 `anchor_validate` 恰有 **1** 个预期 L-03（f31 `note.md` 证据 hash 漂移），已在 staging 修正。

### 4.1 f31 证据漂移

- `.trae/specs/f31-architecture-audit/note.md`
- 旧声明：`sha256:4c58c8e56090c4bf45e3aed7e294d4ec87a3afb6f917d4633ed9558a6d7b930a`
- 当前源：`sha256:62c3b9a125c6a6134a38ea2157264d5710de48cc3b57b7383c99effdcc8fcb07`
- staging 采用当前 hash，同时 `valid_until.dependency` 同步为当前 hash；**owner 未确认**（`owner_unconfirmed=true`）。
- 正文是冻结字节，仍保留历史 hash 文本；机器可读声明以 header 为准。

## 5. Relations

- 仅 `s3a-power-control`：3 条 `depends_on`
  - `h14.task.s1-activation`
  - `h14.task.s2-b-delegation`
  - `h14.task.s2-continuity`
- 依据：`.trae/specs/s3a-power-control/spec.md:31` 明列 `S1 / S2 / S2-b` 为上游依赖；S2 = `s2-continuity`（标题 `S2「不忘」——施工 spec`）。
- 其余 43 篇 `relations=[]`。
- 无 V3 demo 边、无 self、无派生边、无 `supersedes` 重复边；最大 3 ≤ 8。

> **未纳入**：`converge-s45-unified`、`s2-continuity`、`s3b-independent-review`、`unfreeze-tune-anchor-purification` 等 spec 也含文本性“上游依赖”表述，但本批未对它们做逐条 relation curation，故不建边；不在时间/标题/demo 上推断。若后续要纳入，需另行 curation + owner 确认。

## 6. root / oracle 变更预期（不自动 pin）

- root before：`sha256:874ec35b5d2330d410c391aa4cf0f785c001a90da2194447c5c03c4aa2d309a8`（独立复算 == pin）。
- root after：`sha256:274da4206e5317508a429812d496017331828b38c33a06b0ef4f0818c9640e31`（独立复算一致）。
- `oracle_frozen.json` **未改写、未重新 pin**。

| 字段 | before | after（预期） |
|---|---|---|
| status | closed 32 / declared 11 / unverified 1 | **closed 30 / declared 13 / unverified 1** |
| settled | settled 32 / open 11 / unknown 1 / conflict 0 | **settled 30 / open 13 / unknown 1 / conflict 0** |
| claim_type | closure 30 / evidence 14 | 不变 |
| authority | human 35 / gn004 8 / none 1 | 不变 |
| families | state 36 / craft 5 / structural 3 | 不变 |
| root | `874ec35b…` | `274da420…` |

- `state` / `state_counts` / `clusters` / `views` 预期会变（self-supersedes 移除 + 3 条 depends_on 加入），但本叶**未运行 v2-aware producer/fold projection**，故不给出精确 after 值，也不 pin。
- 机器可读：`oracle_expected.json`。

## 7. 独立审计（与 producer 分离）

- 独立审计叶：`general`，`task_id = ses_e0d4cf935ffei1MCXc0g5sQiHr`。
- 方法：从 inventory/classification/生成器规则/当前 v1 源字节**独立推导 44 行期望**；`truth_map` 仅事后交叉对照。
- 结果：
  - 44/44 独立通过；字段 mismatch **0**；UNDECIDABLE **0**。
  - body_hash 44/44；body 字节 44/44；evidence 184/184；UTF-8 源 44 + staging 44 全清。
  - root before == pin；root after == `274da420…`（独立 Merkle 实现）。
  - 红先证 **8/8**；未变异 staging 判 PASS。
  - `audit_generator` v1 源 44 = PASS；v1 对 v2 staging = UNDECIDABLE + `v2_semantics_not_implemented`（预期限制）。
  - `anchor_validate` staging = PASS（44/44/0）。
- 证据：`b1/independent/**`（`B1_INDEPENDENT.json`、`B1_INDEPENDENT.md`、`independent_check.py`、`B1_INDEPENDENT_REDGREEN.json`、`adapter_runs/**`）。

## 8. F40 正式执行

- 入口：`test_reports/_harness/test_entry_adapter.py`
- run id：`20261119T075423Z_432`
- cases：`b1_validate`、`b1_redgreen`、`b1_source_baseline`、`b1_v1_audit`、`b1_oracle_expected`、`anchor_staging`
- counts：**PASS 6 / FAIL 0 / BLOCKED 0 / UNDECIDABLE 0 / STALL 0 / TIMEOUT 0**；whole wall 8.36s（≤120s）。
- 证据：`b1/adapter_runs/official_final3/**`（每 case 的 `result.json` / `time_wall.json` / `preflight.json` / `cmd.json` / `stdout.log` / `stderr.log` / `progress.txt` / `resources.json` / `orphans.json`）。
- 生产侧红先证：`B1_REDGREEN.json`（12/12 red + 2/2 green；含 body/UTF-8/evidence/relations/schema/authority/claim_type/status/generation）。
- 独立侧红先证：`B1_INDEPENDENT_REDGREEN.json`（8/8）。

## 9. 残余 / 限制（显式，不静默）

1. **f31 owner 未确认**：证据 hash 已按当前源修正；owner 复核仍待。
2. **v1 audit_generator 不能判 v2**：固定 `v2_semantics_not_implemented`；v2 判定由 `B1_VALIDATE.json` + 独立 v2 diff 承担。
3. **root/oracle 未 pin**：after root 为期望值；state/views 精确 after 未计算；re-pin 需独立验证 + 人类批准。
4. **未发布**：本叶不写 `h14/documents/**`；发布由 Homura/授权 writer 在独立验证后另批。
5. **relations 仅 s3a**：其他 spec 的文本性上游依赖未纳入；需另批 curation + owner 确认。
6. **正文冻结**：f31 正文仍保留历史 hash 文本；header 为机器真相；若要求正文同步，属另一次显式正文变更（会改 body_hash）。
7. **两项 status 纠正**使 oracle 计数变化（closed 32→30 / declared 11→13）；这是真相对齐的预期结果，不是回归。

## 10. 决定

**Yes — 可提交下一层独立验证 / Homura 只读正式化。**
输入：`b1/staging/`、`b1/manifest.json`、`b1/baseline.json`、`b1/B1_VALIDATE.json`、`b1/B1_REDGREEN.json`、`b1/B1_V1_AUDIT.json`、`b1/B1_SOURCE_BASELINE.json`、`b1/oracle_expected.json`、`b1/independent/**`。

**不在本叶发布**；不得把 staging 当作已发布 H-14 正式态。
