# f37 漂移修复 · WP6 契约落位报告（CH-DRIFT-1/2/3）

> **执行**：Geass（契约管理者）。**授权**：人类 `[V]-1` 批准 CH-DRIFT-1/2/3 落位（本条为逐项授权）。
> **拉起路径偏差（如实登记）**：本批经 `task` 直拉 Geass，**非** `governance_submit`（contract 型）上交通道；人类批准仅覆盖本批，不泛化。
> **写面自证**：仅 `public/schema/anchor/**` + `test_reports/f37/drift/wp6/**`（清单见 §八）。未写其它 `public/**`、`.eureka/**`、`.anchors/**`、`modules/**`、`.trae/**`、cherry、根 `AGENTS.md`、`current-note.md`。
> **未跑**：dev / live / 共享核 / 桥 / git。

---

## (1) 工程过程

1. 读输入：`spec.md` §2.2/§2.4/§2.5/§4.3/§六 D-15；`checklist.md` D-15 / A-D15-01 / A-D1；WP1 草案 `test_reports/f37/drift/schema/anchor_header.schema.json`（+ 其 `fixtures/` 9 件）；既有 `public/schema/anchor/{anchor.schema.json,anchor_adapter.interface.json}`；`public/schema/CHANGELOG.md`（先例：族内 CHANGELOG）。
2. 加载点名 skill `G1-geass-contract-forge`（契约格式卡/变更适配卡口径：唯一真相源 + 版本化 + 遵从校验 + 正式流程）。
3. 改前快照：`wp6/pre/`（2 份被改文件）+ `pre_snapshot.json`（sha256 基线）→ 用于回滚与 diff 对照。
4. 落位：
   - CH-DRIFT-1：由 WP1 草案**程序化生成** `anchor_header.schema.json`（仅替换 `$comment`），脚本 = `wp6/land_chdrift1_schema.py`，产物 `landing_result.json`；
   - CH-DRIFT-3：`anchor_adapter.interface.json` 的 `input_kind` 末尾追加新值 + `$comment` `@version` → 1.1.0；
   - CH-DRIFT-2：`anchor.schema.json` 仅 `$comment` 追加 `@deprecated 2026-11-11（新件禁用；archive 豁免沿用）`。
5. 版本记录：新增 `public/schema/anchor/CHANGELOG.md`（族内逐变更件，沿用 `schema/subagent/CHANGELOG.md` / `schema/undo/CHANGELOG.md` 先例）。
6. 契约测试 + 红先证：`wp6/wp6_contract_test.py`，经 **F40 唯一入口** `test_reports/_harness/test_entry_adapter.py` 执行（`--mode all` = 先 red 后 green）。
7. 证据：diff（`make_diff.py` → `diff_report.md` / `diff_summary.json`）、测试（`wp6_result.json` / `wp6_red_first.json`）、影响面扫描（`adapter_consumers.json`）、适配器证据（`adapter_final/**`）。

## (2) 交接状态

- **落位已完成；契约测试全绿；红先证成立。** 交接状态 = **已闭合（本批范围内）**。
- 未闭合：① 全局索引行（`public/schema/CHANGELOG.md`）未写（写面外）；② 下游实现适配（模块13 捕获/校验、模块0 注入、Homura 提示词、迁移批）**不在本批**，按 §五影响登记交下游；③ GN-004 独立审查**未在本批发起**（本批为「已批落位 + 契约测试自证」，是否需独立复核由上游决定）。
- 未发生：任何 dev/live、任何 `.anchors/**` 写入、任何删除/移动。

## (3) 最终结果

- 三份契约落地 + 族内版本记录，结构与草案**深度相等**（仅 `$comment`），`anchor/v1` 除 `$comment` 外**逐结构零改动**，adapter 仅**新增 1 个枚举值**（旧 7 值全保留）。
- 契约测试 13 案 + 6 项结构判据全绿；红先证 13 案 + 3 项结构判据 RED_OK（S1 meta 校验属库保证，不参与两跑制）。
- 适配器终态：`PASS`，`wall_actual=7.852s`（限 120s），`avail=11589MB`，`child_rss_max=42.6MB`。

---

## 一、文件清单与最终指纹

| 文件 | 变更 | 版本 | bytes | sha256 |
|---|---|---|---|---|
| `public/schema/anchor/anchor_header.schema.json` | **新增**（CH-DRIFT-1） | 1.0.0 | 10740 | `70303af298a258dedace859544d927c01636fad3e04b17e31a396104fc46f293` |
| `public/schema/anchor/anchor_adapter.interface.json` | 修改（CH-DRIFT-3，MINOR） | 1.0.0 → **1.1.0** | 3391 → 3639 | `8ba78fe8dd4b4782d0ff7ac471f897aa04bd48ab2d3fbab65c1917c35505a738` → `7e9122daa1461f6e3bc22630b422ebb5b30fb3ad92664b0bbc0d41f63f84c431` |
| `public/schema/anchor/anchor.schema.json` | 修改（CH-DRIFT-2，注释级） | 1.0.0（结构不变） | 9832 → 10117 | `d4af5c6e7829846e6d4db41dae545ba9a3be96b0bd85597468c1e976c5cf528c` → `dbc573f8b6d7666d9a54590d2e153abc18a951c52856e792fa6b1ff755762560` |
| `public/schema/anchor/CHANGELOG.md` | **新增**（族内版本记录） | — | 5464 | `2d436300b887735f5bb3c1b23a0844554680e1df467adaa399f00216159e2e52` |

**未触及（零改动，sha256 见 `diff_report.md` §untouched）**：`anchor_evidence.schema.json` / `anchor_scope.schema.json` / `inconsistency.schema.json` / `signal.schema.json`；全局 `public/schema/CHANGELOG.md`（`c065e1c4…8309b77` 与改前基线一致）。

### 1.1 diff 摘要（原文见 `diff_report.md`）

```diff
# anchor.schema.json（仅 1 行 $comment 变更，其余零改动）
-  "$comment": "@version 1.0.0 (CH-HSG-2). … Structurally identical to the H-01 draft schema (only $id/title/$comment differ).",
+  "$comment": "@version 1.0.0 (CH-HSG-2). … (only $id/title/$comment differ). @deprecated 2026-11-11（新件禁用；archive 豁免沿用） Carriers: kept in place for archive-exempt documents only; new documents MUST declare via anchor-header/v1 (CH-DRIFT-1/2/3 landed 2026-11-12). Structure, required fields and enums unchanged by the deprecation annotation.",

# anchor_adapter.interface.json（$comment + enum 新增 1 值）
-  "$comment": "@version 1.0.0 (CH-HSG-2). …
+  "$comment": "@version 1.1.0 (CH-HSG-2; CH-DRIFT-3 MINOR 2026-11-12: input_kind += markdown_anchor_header_block, additive/backward-compatible, old enum values retained). … Consumers that do exhaustive enumeration of input_kind must add the new value.
       "enum": [
         "markdown_anchor_block",
+        "markdown_anchor_header_block",
         "table", …
```

`changed_lines`：`anchor.schema.json` = 2（1 增 1 删）；`anchor_adapter.interface.json` = 3（2 增 1 删）。

---

## 二、schema / adapter / deprecated 变更要点

### 2.1 `anchor_header.schema.json`（1.0.0，新增）

- 顶层**仅** `schema/scope/claims`，`additionalProperties:false`、`required = [schema, scope, claims]`；
- `schema` = `const "anchor-header/v1"`（`$id` 保持 `urn:eureka:anchor-header:v1`）；
- `claims[]` 与 `anchor/v1` claim **完全同构**：14 必填 `id / subject / claim_type / asserted_status / asserted_by / asserted_at / generation / supersedes / status / body_hash / evidence / authority / valid_until / provenance`；notary 派生字段（`basis_key / content_hash / created_at / updated_at / closed_at / anchor root`）由 `additionalProperties:false` 拒绝；
- **不新增**摘要/指针字段（人类裁决②：头 = 块、单一载体）；
- 位置语义（AH-POS 五条）**不进 schema**，属工具判定（AH-POSITION）；
- 与 WP1 草案**结构深度相等**：`strip($id,$comment)` 后逐键相等（`WP6-S2` PASS）；落地差异键集合 = `["$comment"]`（`landing_result.json`）。

### 2.2 `anchor_adapter.interface.json`（1.0.0 → 1.1.0，MINOR）

- `input_kind.enum` 新增 `"markdown_anchor_header_block"`（位置：`markdown_anchor_block` 之后）；
- 旧 7 值**全部保留**（`removed = []`），`required` / `additionalProperties:false` / 两条 `allOf` 均未变（`WP6-S4` PASS：除 `$comment` 与 `input_kind.enum` 外深度相等）；
- 语义：**新增枚举，不代表所有消费者无感**——对 `input_kind` 做 exhaustive 枚举校验者必须同步（O-2 / P1-14）。

### 2.3 `anchor.schema.json`（1.0.0，仅 `@deprecated` 注释）

- 只改 `$comment`；`required` 14 项、全部枚举、`additionalProperties:false`、`definitions` **逐结构未变**（`WP6-S3`：pre vs landed 去 `$comment` 后深度相等）；
- 载体语义：活跃文档退役 `anchor`；**archive 豁免文档沿用**（人类裁决 V-DRIFT-3 = A）；新件一律 `anchor-header/v1`。

---

## 三、契约测试（通道 A，经 F40 唯一入口）

命令（可复算）：

```powershell
python test_reports/_harness/test_entry_adapter.py `
  --script test_reports/f37/drift/wp6/wp6_contract_test.py `
  --script-arg --mode --script-arg all `
  --case-id wp6-contract-tests-final `
  --case-timeout-s 120 --whole-timeout-s 120 `
  --cwd "D:\eureka_agent" `
  --evidence-dir "test_reports/f37/drift/wp6/adapter_final"
```

**原始输出（`adapter_final/wp6-contract-tests-final/stdout.log`，逐字）**：

```text
PROGRESS {"kind": "schemas_loaded", "t": 0.002, "header": 14, "input_kind_count": 8}
PROGRESS {"kind": "red_done", "t": 0.011, "cases": 13, "struct": 4}
PROGRESS {"kind": "consumer_scan", "t": 0.954, "scanned": 500, "hits": 0}
PROGRESS {"kind": "consumer_scan", "t": 5.488, "scanned": 1000, "hits": 0}
PROGRESS {"kind": "green_done", "t": 7.572, "cases": 13, "struct": 6, "hits": 2}
{
  "status": "PASS",
  "modes": [
    "red",
    "green"
  ],
  "elapsed_s": 7.573
}
```

**适配器终态（`adapter_final/summary.json` / `.../result.json`）**：`status=PASS`、`exit_code=0`、`wall_actual=7.852s`（`wall_limit=120s`、`wall_violation=false`、`wall_trigger=natural_exit`）、`counts={PASS:1,FAIL:0,BLOCKED:0,UNDECIDABLE:0,STALL:0,TIMEOUT:0}`、`avail_mb=11589.2`（floor 6144）、`child_rss_max=42.6MB`（limit 1024）。

### 3.1 用例矩阵（`wp6_result.json`，全 PASS）

| ID | 类 | 期望 | 实测 | 依据 |
|---|---|---|---|---|
| WP6-D1-01 | header 合法 | 通过 | 通过（0 error） | WP1 正例样张（14 必填齐全） |
| WP6-D1-02 | header 合法 | 通过 | 通过（0 error） | 同族多 claim（same scope + same body_hash） |
| WP6-D1-03 | header 非法 | 拒绝 | 拒绝：`claims/0: Additional properties are not allowed ('content_hash' was unexpected)` | notary 派生字段 |
| WP6-D1-04 | header 非法 | 拒绝 | 拒绝：`claims/0: 'asserted_at' is a required property` | 缺必填 |
| WP6-D1-05 | header 非法 | 拒绝 | 拒绝：`schema: 'anchor-header/v1' was expected` | `schema` 值写成 `anchor/v1`（AH-SCHEMA 类） |
| WP6-D1-06 | header 非法 | 拒绝 | 拒绝：`<root>: Additional properties are not allowed ('anchor_root' was unexpected)` | 顶层多余键 |
| WP6-D2-01 | anchor/v1 回归 | 通过 | 通过 | 既有正例不破 |
| WP6-D2-02 | anchor/v1 回归 | 拒绝 | 拒绝：`('content_hash' was unexpected)` | 既有 notary 拒绝不破 |
| WP6-D2-03 | anchor/v1 回归 | 拒绝 | 拒绝：`('anchor_root' was unexpected)` | 既有顶层拒绝不破 |
| WP6-D3-01 | adapter enum | 通过 | 通过 | 新值 `markdown_anchor_header_block` 命中 |
| WP6-D3-02 | adapter enum | 通过 | 通过 | 旧值 `markdown_anchor_block` 仍命中 |
| WP6-D3-03 | adapter enum | 拒绝 | 拒绝：`'markdown_anchor_header' is not one of ['markdown_anchor_block', 'markdown_anchor_header_block', 'table', 'json', 'checklist', 'schema', 'regex_pattern', 'llm_text']` | 未知值精确拒绝（A-D15-01 红先证对象） |
| WP6-D3-04 | adapter 结构 | 拒绝 | 拒绝：`('extra_prop' was unexpected)` | `additionalProperties:false` 未放宽 |

结构判据：`WP6-S1-{header,anchor,adapter}` = Draft-07 meta PASS；`WP6-S2` = 与 WP1 草案结构深度相等 PASS；`WP6-S3` = `anchor/v1` 除 `$comment` 外零结构改动 PASS；`WP6-S4` = 仅新增 1 枚举值、旧 7 值保留 PASS。

> 口径说明：`WP6-D1-05` 的 needle 用 `anchor-header/v1`（jsonschema 的 const 报错只引用期望值，不回显错误值）；`run_2` 曾因 needle 过严致 FAIL，已留证 `wp6_fail_all.json`（未删除，见 §七）。

---

## 四、红先证（两跑制，RED 通过后 GREEN 通过）

机制：同一组判据以**反向期望**运行，**必须抛 `AssertionError`**（证判据非恒真）；结构判据以**变异副本**施加原判据，必须判「不等」。

- 用例级：13/13 案 `RED_OK`（`wp6_red_first.json`）。
- 结构级：`WP6-S2`（改 `maxLength` 后被捕获）、`WP6-S3`（改 `required` 后被捕获）、`WP6-S4`（把新枚举值改名后「added == 预期新值」失败）= 3/3 `RED_OK`；`WP6-S1` 标 `SKIPPED_RED`，理由：Draft-07 meta 校验的敏感度由 `jsonschema` 库抛 `SchemaError` 保证，不属本项目判据的两跑制范围（不冒充红先证）。
- 结论：判据非恒真（能红）；正向运行全绿（能绿）。

---

## 五、影响面登记（按信封闭包口径，不扩展分析）

| 受影响资产类型 | 具体对象 | 分级 |
|---|---|---|
| 契约族（新增真相源） | `anchor_header.schema.json` 1.0.0 | **必须同步更新**：模块13 捕获（`extractors/**`）+ 校验（`anchor_validate.py` AH-* 七码 + `--carrier`）必须以本契约为准；迁移批（目标 135 header） |
| 契约族（枚举 MINOR） | `anchor_adapter.interface.json` 1.1.0 | **必须立即阻断**：凡对 `input_kind` 做 exhaustive 枚举校验的消费者（当前代码面 **0 处**，扫描 1262 文件，见 `adapter_consumers.json`）；新增消费者必须接受新值 |
| 契约族（注释级 deprecation） | `anchor.schema.json` `@deprecated` | **可延后复核**：既有 `anchor/v1` 解析/校验零结构变化；warn 档 `legacy_carrier` 语义与 archive 豁免沿用不受影响 |
| 规则模板 / 实现分支 | Homura 提示词（rule 1/10 增补 + 小节头）、模块0 声明头注入（`u0_hsg_signal.py`） | **必须同步更新**（属 WP3/WP5，不在本批） |
| 测试入口 / 证据 | `wp6_contract_test.py`（A-D15-01 / A-D1 面）+ `adapter_final/**` | **必须同步更新**：后续契约变更须在本用例集上重跑并对增量补红先证 |
| 替身/桩 | 无（本批未新增替身） | — |

---

## 六、版本记录

- 族内逐变更件：`public/schema/anchor/CHANGELOG.md`（2026-11-12 条 → CH-DRIFT-1/2/3，含 semver、变更内容、原因、影响面、契约测试、回滚）。
- 契约头部：`anchor_header.schema.json` `@version 1.0.0 (CH-DRIFT-1; landed …)`；`anchor_adapter.interface.json` `@version 1.1.0`；`anchor.schema.json` `@version 1.0.0` + `@deprecated 2026-11-11`。
- 全局 `public/schema/CHANGELOG.md` **未写**（写面外），已在族内件标注索引待办。

---

## 七、未闭合项

1. **全局索引行缺失**：`public/schema/CHANGELOG.md` 无本批索引条目（写面限制）；待后续授权批次补登（不改变契约事实）。
2. **下游适配未执行**：模块13 捕获/校验、模块0 注入、Homura 提示词、生成器、迁移批（135 header / 87 archive / 0 retired）均不在本批；契约已可被引用，但「实装生效」仍需下游批次。
3. **GN-004 独立审查未发起**：本批证据为「契约测试 + 红先证 + diff 自证」；若上游要求独立复核，建议以 `submission_type=GN-004` 拉 GN-004 复核 `wp6/**`。
4. **中间失败证据保留**：`wp6_fail_all.json`（`adapter_run_2`，needle 过严致 FAIL）按 append-only 保留，不删除；`adapter_run_1`（整轮墙 300s 缺特批 → BLOCKED，未 spawn）、`adapter_run_3`（消费者全仓扫描触发 stall，已改为剪枝 + 心跳）同为过程证据。
5. **hash 链提示（下游必读）**：WP1 `fixtures/valid_header.md` 与 `invalid_notary_field.md` 的 `evidence[].hash` 指向 **WP1 草案**文件；落地版 `$comment` 变了，故按 L-03 口径这些 hash 会显「陈旧」——这是**预期**（schema 校验不查 evidence hash；L-03 是校验器职责），不得据此伪报契约缺陷。

---

## 八、实际写过的路径（全量）

**契约（4）**

- `public/schema/anchor/anchor_header.schema.json`（新增）
- `public/schema/anchor/anchor_adapter.interface.json`（改 2 处）
- `public/schema/anchor/anchor.schema.json`（改 1 处 `$comment`）
- `public/schema/anchor/CHANGELOG.md`（新增）

**证据（`test_reports/f37/drift/wp6/**`）**

- `pre/anchor.schema.json`、`pre/anchor_adapter.interface.json`（改前快照）
- `pre_snapshot.json`、`landing_result.json`、`diff_summary.json`、`diff_report.md`
- `land_chdrift1_schema.py`、`wp6_contract_test.py`、`make_diff.py`
- `wp6_result.json`、`wp6_red_first.json`、`wp6_fail_all.json`、`adapter_consumers.json`
- `adapter_run_1/**`（BLOCKED：整轮墙缺特批，未 spawn）、`adapter_run_2/**`（FAIL：needle）、`adapter_run_3/**`（STALL：全仓扫描）、`adapter_run_4/**`（PASS 预跑）、`adapter_final/**`（**终态证据**）
- 本文件 `REPORT.md`

---

## 九、时间墙 / 资源 / 清理

- 适配器代码级墙：`case=120s` / `whole=120s` / `step=30s` / `stall=30s`，全部在免审批区间（未用 `--approved-overrun`）；单案实际 7.852s。
- 脚本内墙：`wp6_contract_test.py` 末尾断言 `elapsed <= 100s`；`land_chdrift1_schema.py` 断言 `<= 60s`；无固定 sleep / 无长轮询；大仓扫描每 500 文件写一次 `PROGRESS` 心跳（`consumer_scan`）。
- 资源：`avail_min=11515.4MB`（floor 6144）、`child_rss_max=42.6MB`（limit 1024）、无 orphan（`orphans.json`）。
- 单命令均 ≤120s；本批无 >5min 单次执行。
