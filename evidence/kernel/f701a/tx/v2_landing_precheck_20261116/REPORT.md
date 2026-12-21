# V2-02 落盘前校验包（只读叶）

- 角色：**V2-02 落盘前校验叶**（read-only），向 **F701-a-PL** 汇报
- 日期：2026-11-16
- 技能：`G0-zero-mask-meta-discipline-ritual`（leaf ref）+ `popper-sword` + `popper-sword-coding`（每节点显式召回）
- 写面：仅 `test_reports/f701a/tx/v2_landing_precheck_20261116/**`
- 可复算入口：`python test_reports/f701a/tx/v2_landing_precheck_20261116/precheck_manifest.py`（输出 `sha256_manifest.json`）

> 本包**不写 public、不提交治理、不拉起 Geass、不改草案/payload/锚点**；结论只覆盖“落盘前可离线核对的部分”。

---

## 一、哈希清单（逐文件 sha256 / size / 行数）+ 与包记录一致性

| # | 草案（证据域） | 目标公共路径 | sha256 | bytes | 行数 |
|---|---|---|---|---|---|
| 1 | `schema/termination_request.schema.json` | `public/schema/terminal/termination_request.schema.json` | `7be21955ba66992a4f39c948af2f9722fb58c36cdd00b79a118d10c3e63a5cc5` | 9439 | 369 |
| 2 | `schema/terminal_transaction.schema.json` | `public/schema/terminal/terminal_transaction.schema.json` | `e2f726d6bbe838d04503f33e765042acee7362a131c1e3e91f421e433b45a263` | 16773 | 686 |
| 3 | `schema/terminal_event.schema.json` | `public/schema/terminal/terminal_event.schema.json` | `7e7ba99a3779b40d84f9ad591ce93937203e1b6b4dadcbea48dcd1809b71429a` | 7008 | 281 |
| 4 | `schema/terminal_view.schema.json` | `public/schema/terminal/terminal_view.schema.json` | `973ff000ad7d190c10f815add82712e20de5358f7c5e7ecddd66ab597c1d6311` | 17341 | 741 |
| 5 | `schema/session_state_view.schema.json` | `public/schema/terminal/session_state_view.schema.json` | `95c124165253a6557bf3bb777a4800a92c562d4fb3df79964321e3e40f0037c6` | 8874 | 379 |
| 6 | `schema/terminal_error.schema.json` | `public/schema/terminal/terminal_error.schema.json` | `fbe5d15989b0266e809e639ef4603096b89add6c075ab756a3c4741b9328c3ce` | 6469 | 263 |
| 7 | `schema/terminal_error_codes.schema.json` | `public/schema/terminal/terminal_error_codes.schema.json` | `6027334616c034c95c10af8e7f7a1a524467d187598002bb2cbbfc815cbe27d5` | 1869 | 68 |
| 8 | `error_codes.json`（落盘改名） | `public/schema/terminal/terminal_error_codes.json` | `07fc639b9c2751900c9dac6c2ff19e6c613b6b2340f205b31f03e0bc883f8f81` | 4535 | 147 |
| 9 | `validate_contract.py` | `public/schema/terminal/validate_contract.py` | `95db8a9c5726ea793e328c4da3dbafdadff317a08b70cba8c067b30a34ebf331` | 9072 | 209 |
| 10 | `pyi_diff_proposal.md`（提案，非成品） | `public/interface_stub/U0_kernel_adapter.pyi`（2.1.0） | `fb0abd347fc41932925a1825d39306c1e9c283465745d0347da589c3a632d04c` | 11342 | 286 |
| 11 | `CHANGELOG_entry_proposal.md`（追加文本） | `public/schema/CHANGELOG.md`（追加一条） | `9e14f3effff46f601d4fec87a037a894f71a0afc9703aea01d14b2f0dcf85bbd` | 4923 | 29 |
| — | **无草案** | `public/schema/terminal/CHANGELOG.md`（S0601 item 10） | **缺失** | — | — |

**一致性结果**（基线 = `evidence/TX1-E9-01/TX1-E9-01/fixture.json`）：

- **67 条记录逐项比对，0 内容不匹配**（7 schema + `error_codes` + 11 examples + 33 invalid + 3 c1 + 4 v2 + 8 semantic；invalid 中 3 条按测试同规则从 `fixtures/v2` 解析）。
- `terminal_event` 与 **pre-E9 记录**（`ade652d7…` / 6603 B / 273 L）不同是**已声明的 E-9 变更**，非漂移；当前值 = E-9 证据记录值。
- `pyi_diff_proposal.md` / `CHANGELOG_entry_proposal.md` **在包内无 sha256 基线**（E9 fixture 不含它们）⇒ 只能报当前值，不能做“记录比对”。
- **payload 记录不一致**：本地 `V2_SUBMIT_PAYLOAD_DRAFT_02.json` raw sha = `5486b99f…fa462`，**不等于**治理 content_hash `7546951777…6c26`；逐字段有 **6 处差异**（`initiator` / `target` / `what` / `why` / `excluded_alternatives` / `contract.*`），本地另有 5 个治理侧不存在的键（`status`/`submitted`/`evidence_refs`/`relation_to_previous`/`notes`）。**治理 content_hash 已由 `governance_query` 原样回读确认**；结论：content_hash 权威在治理层，本地草案不是提交内容的字节副本。

---

## 二、public 目标路径表 + 当前状态

| 目标 | 动作 | 当前状态 | 观测 |
|---|---|---|---|
| `public/schema/terminal/` | 新建目录 | **不存在（零写入）** | `glob public/schema/terminal/**` = 0；`read` = File not found |
| `public/schema/terminal/*.schema.json`（7） | 新增 1.0.0 | 不存在 | 同上 |
| `public/schema/terminal/terminal_error_codes.json` | 新增（源 `error_codes.json` 改名） | 不存在 | 同上 |
| `public/schema/terminal/validate_contract.py` | 新增 | 不存在 | 同上；**注意 SCHEMA_DIR 布局缺陷（见 §六 D-T5-1）** |
| `public/schema/terminal/CHANGELOG.md` | 新增 1.0.0 | **无草案可落** | 见 §一 末行 |
| `public/schema/CHANGELOG.md` | 追加一条 | 存在；顶端为 2026-11-13，**无 terminal 条目** | read-only 读取确认 |
| `public/interface_stub/U0_kernel_adapter.pyi` | 追加 → 2.1.0 MINOR | 存在；`# @version 2.0.0`；311 行；无 `request_termination` / `TerminationError` 等新符号（无撞名） | 内容可读；**sha256/size 观测受限**（bash 对 `public/**` deny），须由 Geass 落盘前采集快照 |

---

## 三、s0601 清单对齐（与 `-02` payload 的 `contract` 字段逐条）

| 项 | `-02` payload（治理记录） | S0601 / 落盘文档 | 对齐 |
|---|---|---|---|
| submission_id | `f701a-v2-terminal-20261115-02` | `S0601_PACKAGE.md` 仍 `…-01`；`v2_landing_check.py` 亦断言 `-01` | ✗ 不一致 |
| schema semver | `1.0.0` | 7 schema 1.0.0（未发布草案内修正） | ✓ |
| pyi semver | payload `contract.semver` 仅写 `1.0.0`，**未写 pyi 版本** | S0601：2.0.0 → **2.1.0（MINOR）** | ⚠ 部分（payload 缺 pyi 版本字段） |
| 文件范围 | `target` 仅 `terminal_event.schema.json (+ pyi proposal)` | S0601：7 schema + `terminal_error_codes.json` + `validate_contract.py` + 族 CHANGELOG + root CHANGELOG + pyi（10+2） | ✗ 范围不一致（-02 是修正候选，整体范围承自 -01） |
| 影响面 | TX-2/3、BP、INT、既有 -01 | S0601 §三：U0（4 函数 + `TerminationError`）、BP、IS、INT、f39 | ⚠ payload 未覆盖 U0/IS/f39 |
| E-9 语义 | null 合法、required 保留、空串拒 | S0601/V2_PACKAGE/CHANGELOG 草案**均未提及 E-9**（CHANGELOG 计数亦为旧值） | ✗ 未同步 |
| changelog 文本 | E-9 修正一条 | `CHANGELOG_entry_proposal.md` 仍是 pre-E-9 文本（10 示例 / 32 非法 / RED 11 / GREEN 21；“新增 8 文件”、回滚“7 文件”） | ✗ 陈旧 |
| 回滚 | payload **无 rollback 字段** | S0601 §四：删 10 文件 + pyi 还原 2.0.0 + 撤销根 CHANGELOG；数量与“7 文件”表述不一致 | ⚠ 部分/数量不一致 |
| 验证计数 | — | S0601 §五/§六、README、`V2_LANDING_CHECK.json`、`v2_landing_check.py` 均写 RED 14 / GREEN 21 | ✗ 现行为 RED 17 / GREEN 22 |

---

## 四、落盘后应跑的离线校验（可直接复制；**本叶未执行落盘**）

### 4.1 契约套件（通道 A，F40 唯一入口；离线、无 dev/核/桥）

```powershell
python test_reports\_harness\test_entry_adapter.py `
  --script test_reports\f701a\tx\contract\tests\tx1_contract_redgreen.py `
  --script-arg --out --script-arg test_reports\f701a\tx\v2_landing_precheck_20261116\runs\TX1-LANDING\TX1-LANDING `
  --case-id TX1-LANDING --evidence-dir test_reports\f701a\tx\v2_landing_precheck_20261116\runs\TX1-LANDING `
  --case-timeout-s 120 --whole-timeout-s 120 --step-timeout-s 30 --stall-s 30
```

期望：exit `0`；stdout
`{"verdict":"PASS","counts":{"red_total":17,"red_hit":17,"green_total":22,"green_pass":22},"instrument_ok":true}`；
`red_green.json` = RED 17/17 + GREEN 22/22；`assertions.json` 的 `instrument_self_check` SC-1..SC-3 全 true，SC-3 明细 `{"schemas":7,"examples":11,"invalid":33,"c1":3,"v2":4,"oracle_pairs":25}`。
（该套件按 `tests/..` 的 ROOT 固定读**草案**；落盘文件一致性靠 4.2 的哈希比对，不靠它。）

### 4.2 落盘哈希比对（Geass 落盘后，逐文件；值取自 §一）

```powershell
$pairs = @(
  @("public\schema\terminal\termination_request.schema.json",  "7be21955ba66992a4f39c948af2f9722fb58c36cdd00b79a118d10c3e63a5cc5"),
  @("public\schema\terminal\terminal_transaction.schema.json", "e2f726d6bbe838d04503f33e765042acee7362a131c1e3e91f421e433b45a263"),
  @("public\schema\terminal\terminal_event.schema.json",       "7e7ba99a3779b40d84f9ad591ce93937203e1b6b4dadcbea48dcd1809b71429a"),
  @("public\schema\terminal\terminal_view.schema.json",        "973ff000ad7d190c10f815add82712e20de5358f7c5e7ecddd66ab597c1d6311"),
  @("public\schema\terminal\session_state_view.schema.json",   "95c124165253a6557bf3bb777a4800a92c562d4fb3df79964321e3e40f0037c6"),
  @("public\schema\terminal\terminal_error.schema.json",       "fbe5d15989b0266e809e639ef4603096b89add6c075ab756a3c4741b9328c3ce"),
  @("public\schema\terminal\terminal_error_codes.schema.json", "6027334616c034c95c10af8e7f7a1a524467d187598002bb2cbbfc815cbe27d5"),
  @("public\schema\terminal\terminal_error_codes.json",        "07fc639b9c2751900c9dac6c2ff19e6c613b6b2340f205b31f03e0bc883f8f81"),
  @("public\schema\terminal\validate_contract.py",             "95db8a9c5726ea793e328c4da3dbafdadff317a08b70cba8c067b30a34ebf331")
)
foreach ($p in $pairs) {
  $h = (Get-FileHash -Algorithm SHA256 -LiteralPath $p[0]).Hash.ToLower()
  if ($h -eq $p[1]) { "MATCH $($p[0])" } else { "MISMATCH $($p[0]) $h" }
}
```

期望：9 行 `MATCH`。**例外**：`U0_kernel_adapter.pyi` 与 root CHANGELOG **不能**按草案哈希比对——pyi 是“2.0.0 + 追加段”的组装件，CHANGELOG 是追加文本；须改为“快照 diff 仅新增、无删除”的断言，并断言 pyi 头 `# @version 2.1.0`。

### 4.3 规范性校验器（前置：先解决 §六 D-T5-1 的 `SCHEMA_DIR` 布局）

```powershell
python public\schema\terminal\validate_contract.py --kind event --file test_reports\f701a\tx\contract\examples\parent_terminal_event.json
# 期望：{"ok": true, "errors": []}，exit 0

python public\schema\terminal\validate_contract.py --kind event --file test_reports\f701a\tx\contract\examples\terminal_event_null_causation.json
# 期望：{"ok": true, "errors": []}，exit 0（E-9 null 合法）

python public\schema\terminal\validate_contract.py --kind event --file test_reports\f701a\tx\contract\fixtures\invalid\event_empty_causation.json
# 期望：ok=false，errors 含 causation_id 的 minLength 拒绝，exit 1
```

### 4.4 草案基线落账检查（**不是 -02/public 的门**）

```powershell
python test_reports\f701a\tx\contract\v2_landing_check.py
# 期望（现状）：total=25, failed=0, verdict=PASS
# 注意：脚本硬编码草案根 + 断言 -01 + 14/21；不能验证 -02 或 public（见 §六 D-T5-6）
```

### 4.5 schema meta 自检（7/7）

```powershell
python -c "import glob,json,jsonschema;[jsonschema.Draft7Validator.check_schema(json.load(open(p,encoding='utf-8'))) for p in glob.glob(r'public/schema/terminal/*.schema.json')];print('meta ok: 7/7')"
# 期望：meta ok: 7/7
```

> 33 非法全拒 / 11 合法全过由 4.1 的 G4/G3 承载（基于同一批草案字节；§一已证明这些字节与 E9 证据记录逐一致）。

---

## 五、前置门 G-1..G-5

| 门 | 状态 | 依据 | 谁解 |
|---|---|---|---|
| **G-1 人类裁决状态** | **未通过** | `governance_query`：`-02` `status=awaiting_human`、`version=2`、`updated_at 2026-11-16T00:04:39+08:00`；`-01` 亦 `awaiting_human` | 人类 / 主线程 |
| **G-2 Geass 可达性** | **只读查询 PASS**（未提交） | 治理查询成功返回 `-02` payload/status；`-01` 全量 hash 亦读到；本叶未调用 `governance_submit`、未拉起 Geass | 主线程（裁决后派 Geass） |
| **G-3 public 零写入** | **PASS** | 无 `public/schema/terminal/`；pyi `@version 2.0.0`；root CHANGELOG 无 terminal 条目 | Geass（唯一 public 写者） |
| **G-4 哈希一致性** | **部分通过** | 草案侧 67/67 记录 0 不匹配；payload 本地草稿 ≠ 提交内容（6 字段差，content_hash 以治理为准）；pyi/CHANGELOG 无基线；pyi/public 快照观测受限 | TX-lead 补基线 + Geass 采快照 |
| **G-5 回滚可执行** | **未通过** | 步骤存在，但：(a) 文件数 7 vs 10 表述冲突；(b) 尚无 `pre_snapshot`；(c) `validate_contract` 布局未定；(d) 族 CHANGELOG 草案缺失 | Geass + PL |

---

## 六、风险与建议（不代裁）

| # | 风险 | 建议（供 PL/人类裁） |
|---|---|---|
| R-1 | **`-01` 与 `-02` 并存**：两条同族 `contract` 均 `awaiting_human`；双批准会导致双次落盘/范围歧义 | 人类显式二选一：“-02 替换 -01”或“叠加”；未裁前不得落盘。**不要**改 `-01` payload/哈希（反模式） |
| R-2 | **哈希不一致风险**：pyi 是组装件、CHANGELOG 是追加文本，均无草案哈希；若为修 `SCHEMA_DIR` 打补丁，`validate_contract.py` 哈希将偏离 §一 | 落盘前由 Geass 采 `pre_snapshot.json`；落盘后按 §4.2 断言；对 pyi/CHANGELOG 用“仅新增、无删除”diff 断言；补丁须留痕（规则：先文档后代码） |
| R-3 | **CHANGELOG 双条目**：root 条目 + 族内条目；族内**无草案**，root 条目仍是旧计数/占位日期 `2026-11-DD` | 落盘前补齐族 CHANGELOG 草案；root 条目改为 E-9 计数（17/22、11 示例、33 非法）+ 实际日期 + `-02` id；两条目互相引用 |
| R-4 | **`validate_contract.py` 布局缺陷（新发现）**：`SCHEMA_DIR = HERE/'schema'`，而目标为扁平 `public/schema/terminal/*.schema.json` | 二选一并写清：① 扁平 + 改 `SCHEMA_DIR = HERE`（哈希变化，须留痕）；② 落成 `public/schema/terminal/schema/*.json`（目标路径表须同步改）。未决则 G-5 不过 |
| R-5 | **文档/检查器陈旧**：S0601、README、CHANGELOG 草案、`V2_LANDING_CHECK.json`、`v2_landing_check.py` 均写 RED 14/GREEN 21、10 示例、32 非法、`-01` | 落盘前统一到 E-9 口径（17/22、11、33、`-02`）；否则落盘证据自相矛盾（D-T5） |
| R-6 | **payload 草稿漂移**：本地 `V2_SUBMIT_PAYLOAD_DRAFT_02.json` 非提交内容副本 | 落盘授权只引治理 payload（content_hash `7546…`）；本地草案标注“非提交副本”，或按治理内容同步 |
| R-7 | **pyi 提案内部歧义**：§一 `TerminationCascade.on_missing` 仍含 `best_effort`，§五（V2=A）已去 | 组装 final pyi 时以 §五 为准；建议在 §一 标注“被 §五 覆盖”，防 Geass 误抄 |
| R-8 | **改名风险**：`error_codes.json` → `terminal_error_codes.json` | 落盘时同步所有引用；当前无 public 消费者，代价低 |
| R-9 | `-01` 全量 content_hash 原“当前不可判定” | **已可解**：治理查询读到 `8692cd9738903cda61fd2530d19d3ae1663863b460c5f086c4bca21e6fde2dbd`，与截断值 `8692cd97…2dbd` 一致 |

---

## 七、task_id 链（逐字）

- 本叶 `task_id`：**未由拉起方回传，本会话不可观测**（不猜测；请 F701-a-PL 从 `task` 工具返回结果逐字捕获并落盘）。
- 本叶未拉起任何 subagent ⇒ **无下级 task_id**。
- 未把 `submission_id`（`f701a-v2-terminal-20261115-01/02`）当作 task_id。

---

## 八、明确声明

- **未写 `public/**`**（仅只读；pyi 哈希观测受限已注明）。
- **未提交治理**（仅 `governance_query` 只读查询两次：`-02`、`-01`）。
- **未假称 Geass 已执行**（Geass 未拉起）。
- **V2 仍 `awaiting_human`**；**F701-a 未闭合**；**R14 未跑**（本叶未做任何外部 R14 判定）。
- 本包不主张 V2 已修正生效、不主张 TX-1 冻结。
