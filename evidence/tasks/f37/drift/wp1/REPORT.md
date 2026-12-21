# f37 漂移修复 · WP1 契约与策略层 · 交付与证据（REPORT）

> **角色**：叶 P1（WP1，契约与策略层）。**上游**：人类已批准 `[V]-1`（V-DRIFT-1..6 全 A）。
> **性质**：只做本 WP；不改既有契约、不迁移语料、不跑 dev/live。
> **状态**：WP1 交付物已落、通道 A 三案经 F40 适配器 PASS；**本叶不宣称 WP1 全局闭合**（未闭合项见 §八，含一项越界冲突需上级裁决）。

---

## 〇、三段交接

### (1) 工程过程

1. 逐份读四锚原文（`spec.md` 425 行 / `topology.md` 221 / `tasks.md` 215 / `checklist.md` 282）+ 结构基线 `public/schema/anchor/anchor.schema.json`（Read 工具只读）+ `core/scopes.yaml`（只读）。
2. 落 schema 草案 → 落 `header_policy.py` / `ah_codes.py` → 落 10 份 fixture（1 合法 + 9 非法）→ 幂等回填 `body_hash` / `evidence.hash`。
3. 写主探针（19 检查）+ 红先证（7 对两跑）。
4. 直跑调试两轮（发现并修正：同构注释差异、`also` 期望笔误、`main_set` 过滤、`off` 单元格判据、jsonschema 版本弃用告警、evidence 哈希陈旧）。
5. 经 `test_entry_adapter.py` 正式执行：首次 `BLOCKED(approval_required)`（whole 300s 无特批，未 spawn）→ 改 120/120 墙 → 3/3 PASS。

### (2) 交接状态

| 项 | 状态 |
|---|---|
| schema 草案 `anchor-header/v1`（1.0.0） | **已落**（草案位，非 `public/`） |
| `core/header_policy.py`（`EUREKA_HSG_HEADER` 单点） | **已落** |
| AH 码表（7 主码 + 2 信息级） | **已落**（`core/ah_codes.py`） |
| 正反 fixture（1 合法 + 9 非法） | **已落** |
| 通道 A（schema/policy/码表/红先证/单点 grep） | **PASS（适配器 3/3，`adapter_final`）** |
| `core/retired_carriers.py`（`tasks.md` WP1 列项） | **未落（越界冲突，见 §八-1）→ 交给上级裁决** |
| 9 格策略矩阵的**行为**验证 | **未执行**（属 WP2/WP7；本叶只给期望契约） |
| `public/` 落位（CH-DRIFT-1） | **未启动**（WP6/Geass + s0601 + 人类） |

### (3) 最终结果

- 19/19 机器检查通过；10/10 fixture 判定符合期望；7/7 红先证对成立；`EUREKA_HSG_HEADER` 全生产面唯一读取点 = `core/header_policy.py`。
- 未写 `public/**`、`.eureka/**`、`.anchors/**`、`cherry/**`、`.trae/**`、`modules/模块0|模块2/**`、`extractors/**`、`validators/**`、`templates/**`。

---

## 一、交付物（路径 + 作用）

| # | 路径 | 作用 |
|---|---|---|
| 1 | `test_reports/f37/drift/schema/anchor_header.schema.json` | `anchor-header/v1` 草案 1.0.0：顶层仅 `schema/scope/claims`（`additionalProperties:false`）、`schema` const `anchor-header/v1`、`claims` 与 `anchor/v1` **结构同构**（14 必填）、notary 派生字段由闭包拒绝、**无任何摘要/指针字段** |
| 2 | `modules/模块13_Homura-s-gun锚点契约/core/header_policy.py` | 策略**单点**：唯一读取 `EUREKA_HSG_HEADER`（`off|warn|enforce`，缺省 `warn`）；导出 `policy()` / `resolve()` / `raw_value()` / `describe()` / 三值常量 |
| 3 | `modules/模块13_Homura-s-gun锚点契约/core/ah_codes.py` | AH 码表：7 主码（SCHEMA/MISSING/POSITION/DUAL/RETIRED/MULTI/BODYHASH）+ 2 信息级（`legacy_carrier` / `AH-RETIRED-MANIFEST`）；逐档 severity；主码优先级 `PRIMARY_PRIORITY`；`off` 下请求 severity 直接 `ValueError`（`off` 不产出 AH 码） |
| 4 | `test_reports/f37/drift/schema/fixtures/**`（10 份 `.md`） | 1 合法 + 9 非法（缺字段 / notary 字段 / schema 值错 / 双载体 / 多 header / 位置错 / 顶层摘要字段 / 仅旧载体 / 无载体） |
| 5 | `test_reports/f37/drift/wp1/wp1_probe.py` | 通道 A 主探针（19 检查；含 fixture 判定 oracle、schema 同构、policy 六态、码表冻结、9 格矩阵、单点 grep） |
| 6 | `test_reports/f37/drift/wp1/wp1_red_first.py` | 红先证两跑制 7 对 |
| 7 | `test_reports/f37/drift/wp1/set_fixture_hashes.py` | fixture `body_hash` / `evidence.hash` 幂等回填（第二次运行 0 变化） |
| 8 | `test_reports/f37/drift/wp1/{wp1_result,red_first_result,fixture_hashes,policy_matrix,rollback_off}.json` | 机器证据（检查明细 / 红先证 / fixture 哈希 / 9 格期望矩阵 / `off` 行） |
| 9 | `test_reports/f37/drift/wp1/adapter_final/**` | **正式执行证据**（F40 唯一入口，3 case PASS） |
| 10 | `test_reports/f37/drift/wp1/{REPORT.md,commands.md}` | 本报告 + 命令与原始输出 |

**本叶没有**产出 `core/retired_carriers.py`（理由见 §八-1）。

---

## 二、验收对照（机判）

| 验收项（任务书） | 判据 | 证据 | 结论 |
|---|---|---|---|
| schema：合法 fixture 通过 | 合法件 0 错误、`primary=None`、`body_hash` 复算一致 | `wp1_result.json` `fixtures.valid_passes` | **PASS** |
| schema：每个非法 fixture 精确拒绝（错误字段/路径可读出） | 逐件 `primary` 命中期望 + 错误 `path`/`validator`/`message` 可读 | `fixtures.verdicts`（10/10）；§三 表 | **PASS** |
| policy：`off/warn/enforce` 三值 + 缺省 `warn` 可复算 | 6 态（unset/blank/off/warn/enforce/unknown）+ 2 变体（大写、前后空格）逐态 `effective/reason` | `policy.three_values_and_default`、`policy.env_read_back` | **PASS** |
| policy：`EUREKA_HSG_HEADER` 全仓仅此一处读取 | 生产代码面 111 文件扫描 → 唯一命中 + `os.environ` 访问数 1；独立 Grep 工具四根复核 | `grep.single_read_point`；§七 | **PASS** |
| 红先证 ≥2 条（两跑制） | 7 对「RED 必败 + GREEN 必过」 | `red_first_result.json`（7/7） | **PASS** |
| 器械自检（fixture 读入 / schema 解析 / policy 三档实读） | 见 §六 | `schema.parsed`、`fixtures.read_in`、`policy.*` | **PASS** |
| 正式测试经 F40 唯一入口 | 适配器 `summary.json` 3/3 PASS、exit 0 | `adapter_final/summary.json`（`run_id=20261111T114944Z_35680`） | **PASS** |
| 时间墙 | 单 case ≤120s / whole ≤120s；脚本内 `time.monotonic` 硬 deadline；无可见窗 | 适配器 `time_wall.json`；探针 `DEADLINE` | **PASS** |

---

## 三、fixture 判定（10/10 符合期望）

| fixture | header 块 | anchor 块 | 主码 | `also[]` | 位置 | body_hash | 期望细节可读性 |
|---|---:|---:|---|---|---|---|---|
| `valid_header.md` | 1 | 0 | —（通过） | — | ok | ok | — |
| `invalid_missing_asserted_at.md` | 1 | 0 | `AH-SCHEMA` | — | ok | ok | `/claims/0 … 'asserted_at' is a required property` |
| `invalid_notary_field.md` | 1 | 0 | `AH-SCHEMA` | — | ok | ok | `/claims/0 … ('content_hash' was unexpected)` |
| `invalid_schema_value.md` | 1 | 0 | `AH-SCHEMA` | — | ok | ok | `/schema const: 'anchor-header/v1' was expected` |
| `invalid_extra_top_level.md` | 1 | 0 | `AH-SCHEMA` | — | ok | ok | `/: ('summary' was unexpected)` |
| `invalid_dual_carrier.md` | 1 | 1 | `AH-DUAL` | — | ok | ok | 载体层 |
| `invalid_multi_header.md` | 2 | 0 | `AH-MULTI` | — | ok | ok | 载体层 |
| `invalid_position.md` | 1 | 0 | `AH-POSITION` | — | **fail**（期望 3 行 vs 实际 7 行起） | ok | 位置层 |
| `invalid_retired_only.md` | 0 | 1 | `AH-RETIRED` | `AH-MISSING` | n/a | n/a（旧载体属 L-03 域） | 主码优先级抑制 MISSING |
| `invalid_missing_header.md` | 0 | 0 | `AH-MISSING` | — | n/a | n/a | 无载体 |

- **主码唯一**：按 `ah_codes.PRIMARY_PRIORITY` 取首个命中；`invalid_retired_only` 的 `AH-MISSING` 只进 `also[]`（与 spec 2.5 / A-D2-08 一致）。
- **位置判据**是**测试侧参照实现**（spec §2.1 AH-POS-2/3 逐字转写，仅用于 fixture 判定）；**产品捕获器/校验器归 WP2**，本叶不代其定案。
- `body_hash` 口径：LF 归一化 → 剔除**全部声明块**（header 与旧 anchor 的 fence 行含在内）→ 剩余行原序拼接 → `sha256:`。单块文档下与既有 `anchor_validate.body_hash_of`（单块版本）等价；多块 fixture 用「全部声明块」口径以保持自洽（spec 2.3 P1 原文即「剔除全部声明块」）。

---

## 四、策略单点与 9 格矩阵

### 4.1 单点实现（`core/header_policy.py`）

| 出口 | 语义 |
|---|---|
| `ENV_VAR` / `POLICIES` / `DEFAULT_POLICY` | `EUREKA_HSG_HEADER` / `("off","warn","enforce")` / `"warn"` |
| `raw_value()` | **全仓唯一**环境读取（`os.environ.get(ENV_VAR)`） |
| `resolve(raw=None)` | 纯归一化：返回 `(effective, reason)`；`reason ∈ {None, "unset", "invalid:<raw>"}` |
| `policy()` | 生效档位（三值之一） |
| `is_enforcing()` / `describe()` | 便捷判定 / 证据快照（含 raw 回读） |

- **未知值不升级**：`loud` → `warn`（`invalid:loud`）；空串/未设 → `warn`（`unset`）；大小写与前后空格容忍（`"  ENFORCE "` → `enforce`），不会出现「`OFF` 被当成 warn」的意外。
- **`off` 不产出 AH 码**：`ah_codes.severity(code, "off")` 一律 `ValueError`（显式，不静默）。

### 4.2 9 格矩阵（`policy_matrix.json`，`status=expected_contract_only`）

| `EUREKA_HSG_HEADER` | ① 仅旧 `anchor`（活跃） | ② header 正确 | ③ header 错位 |
|---|---|---|---|
| `off` | PASS（旧路径解析） | REJECT `DOC-UNIQUE`（旧校验器；UI `DRAFT_BLOCK_MISMATCH`） | REJECT 同上 |
| `warn` | `AH-RETIRED` **warn** + `legacy_carrier` info | PASS | `AH-POSITION` **block** |
| `enforce` | `AH-RETIRED` **block** + `legacy_carrier` info | PASS | `AH-POSITION` **block** |

每格已机器校验「期望 severity 与 `ah_codes` 冻结表一致」（`codes.policy_matrix_consistent`）。
**行为侧未执行**：`off` 行落 `rollback_off.json`（`executed=false`，理由：`off` 路径的产品实现属 WP2）；本叶不把「期望契约」写成「已闭合的 D-5 / D-11a」。

---

## 五、红先证（两跑制，7/7）

| # | RED（故意断言错期望，必须 `AssertionError`） | GREEN（正向断言，必须通过） |
|---|---|---|
| R1 | 断言「删 `asserted_at` 的 claim 被接受」→ 必败 | 错误含 `asserted_at`，`/claims/0` required |
| R2 | 断言「`schema=anchor/v1` 被接受」→ 必败 | 错误 `'anchor-header/v1' was expected`（`/schema` const） |
| R3 | 断言「claim 内 `content_hash` 被接受」→ 必败 | 错误 `'content_hash' was unexpected` |
| R4a | 断言「env=off 解析为 enforce」→ 必败 | `policy()=="off"` |
| R4b | 断言「未设 env 默认 enforce」→ 必败 | `policy()=="warn"` |
| R5 | 断言「错位 header 无主码（通过）」→ 必败 | 主码 `AH-POSITION` |
| R6 | 断言「`AH-RETIRED` 在 warn 档为 block」→ 必败 | 实为 `warn` |

证据：`red_first_result.json`（每对含 `red_raised_assertion` / `red_error` / `green_ok` / `green_detail`）。

---

## 六、器械自检（观测动作发生性）

| 观测类型 | 自检项 | 实测 |
|---|---|---|
| 文件类 | fixture 实际读入、字节 > 0 | 10 份，最小 419 B / 最大 2392 B（逐件尺寸见 `fixtures.read_in`） |
| 解析类 | schema 实际被解析并做元校验 | `json.loads` OK + `Draft7Validator.check_schema` = **PASS**；jsonschema 4.25.1；文件 10558 B / `sha256:9a586cbf…7b9f2` |
| 同构类 | `claims` 结构同构于 `anchor/v1` | 去 `$comment` 后 **深度相等 = true**；注释级差异仅 `1` 处（`/definitions/claim/properties/body_hash/$comment`，为「声明块」措辞对齐，非结构差异） |
| policy 类 | 三档值确实从环境读出（非常量硬编码） | 6 态 + 2 变体逐态 `raw_read_back` 与设定值一致；`ENV_VAR` = `EUREKA_HSG_HEADER` |
| 码表类 | 7 主码 + 2 信息级、逐档 severity、优先级 | `codes.*` 5 项全绿 |
| 扫描类 | 单点 grep 实扫 | 111 文件 / 1,217,140 B / 唯一命中 + `environ_accesses=1` |

### 产物哈希（`sha256`）

| 文件 | bytes | sha256 |
|---|---:|---|
| `test_reports/f37/drift/schema/anchor_header.schema.json` | 10558 | `9a586cbf928ee62dbf0b40d7174b470d21a8c003c522834d6813c3a002f7b9f2` |
| `modules/…/core/header_policy.py` | 2680 | `b52db43dd1a2ce1fb29043d74aaf7ca6cbc9ac773f0f56a28b8de0b4baaad9a6` |
| `modules/…/core/ah_codes.py` | 4974 | `8ab0c216f7dfea537be99f2d25cc1316cb79bdba1eb38c664fce33b7d27797ad` |
| `test_reports/f37/drift/wp1/wp1_probe.py` | 29199 | `756cb1fda83ba3e0c67f36af4377ea5cf0e08e05012847ec0407759ccd6a9eee` |
| `test_reports/f37/drift/wp1/wp1_red_first.py` | 7475 | `18a8acd1f984254ea512e1cee1d93c07a17881a9be547f68040f43aaf7d19fdc` |
| `test_reports/f37/drift/wp1/set_fixture_hashes.py` | 6541 | `321919f4bdca1aaced9e8b8dc186345ef163d71a7dafd8fd14e540c37479937c` |

fixture 逐件哈希见 `fixture_hashes.json`（含每件 `body_hash` 与字节数）。

---

## 七、单点 grep 证据（双来源）

1. **机器扫描**（`wp1_probe.py` → `grep.single_read_point`）：roots = `modules/` + `.opencode/` + `.eureka/`，代码后缀 `.py/.ts/.tsx/.js/.jsx`，跳过 `node_modules/.git/__pycache__/.venv/dist/build/out`。
   结果：`modules/模块13_Homura-s-gun锚点契约/core/header_policy.py` 为**唯一**提及文件（2 次：docstring + 常量定义），`os.environ` 访问 **1** 次；`ah_codes.py` 提及 **0** 次。
2. **独立 Grep 工具**（不经 bash）：`modules` 仅上述文件；`.opencode` / `.eureka` / `public` 均 `No files found`。

**排除面（显式登记，不静默）**：`test_reports/**`（测试与证据，按任务书排除）、`.trae/**`（四锚与变更档，文档）、`public/**`（契约无代码，已用专用 Grep 复核 0 命中）、`cherry-studio-v1.9/**`、`opencode/**`、`vscode/**`（参考仓，基线零改动，未扫）。**未扫 ≠ 已证 0**，此处不冒充「全仓不含」的绝对断言。

---

## 八、解释性口径与未闭合项

1. **`core/retired_carriers.py` 越界冲突（需上级裁决）**：`tasks.md` WP1 与 `topology.md` §三 都把该文件列为叶 P1 交付（`RETIRED_CARRIERS` 单 owner），但本叶**收到的人类/上级指令**把唯一写面限为 `core/header_policy.py`（+ 可选 `ah_codes.py`）、`test_reports/f37/drift/schema/**`、`test_reports/f37/drift/wp1/**`，并明确禁写 `modules/模块0/**`、`modules/模块2/**` 等。两者冲突时按「逐级请示、不静默选边」处理：**本叶未创建该文件**，登记为 WP1 未落项，由上级决定是补授权、转派还是并入 WP2b。
2. **`AH-SCHEMA` 归类解释**：spec §2.5 把 `AH-SCHEMA` 描述为「`schema` 值 ≠ `anchor-header/v1`」；本叶把**所有** `anchor-header/v1` 结构失败（缺必填、额外字段、notary 字段、顶层多余键）也归入 `AH-SCHEMA`，因为 AH 域只有 7 码、无第二码承载结构失败，且 A-D1-02/03 只要求「拒绝 + 字段可读」。**建议 WP2 确认**该归类，若要细分应在码表变更时统一（不得由 WP2 私自新增第 8 码）。
3. **9 格矩阵行为未验证**：`policy_matrix.json` = 期望契约（`status=expected_contract_only`）；`rollback_off.json` = `executed:false`。D-5 / D-11a **不得**据此判闭合。
4. **`public/` 未落位**：草案位在 `test_reports/f37/drift/schema/`；CH-DRIFT-1 属 WP6（s0601 + Geass + 人类）。
5. **同构基线来源**：结构对拍对象是 `test_reports/f37/hsg/ch2/landing/sim_public/schema/anchor/anchor.schema.json`（`sha256=D4AF5C6E…528C`，与 `ch2/submission/schema/`、`f28` 沙箱副本同哈希，内容与 Read 到的 `public/schema/anchor/anchor.schema.json` 逐行一致）。本环境 bash 权限门**拒绝** `public/**` 路径（含只读命令），故由独立核验（WP7 叶 V1）对**活的** `public/` 字节再对拍一次为宜。
6. **`__pycache__`**：`py_compile` 与 import 在 `modules/…/core/__pycache__/`、`drift/wp1/__pycache__/` 生成 `.pyc`（该目录原本已存在其他模块的 `.pyc`，未删除任何既有文件）。
7. **未跑**：dev / live / MDLT / 共享核 / 桥 / git；本叶无 B 通道内容。

---

## 九、写面自证（本叶实际写过的路径）

```text
modules/模块13_Homura-s-gun锚点契约/core/header_policy.py
modules/模块13_Homura-s-gun锚点契约/core/ah_codes.py
test_reports/f37/drift/schema/anchor_header.schema.json
test_reports/f37/drift/schema/fixtures/valid_header.md
test_reports/f37/drift/schema/fixtures/invalid_missing_asserted_at.md
test_reports/f37/drift/schema/fixtures/invalid_notary_field.md
test_reports/f37/drift/schema/fixtures/invalid_schema_value.md
test_reports/f37/drift/schema/fixtures/invalid_extra_top_level.md
test_reports/f37/drift/schema/fixtures/invalid_dual_carrier.md
test_reports/f37/drift/schema/fixtures/invalid_multi_header.md
test_reports/f37/drift/schema/fixtures/invalid_position.md
test_reports/f37/drift/schema/fixtures/invalid_retired_only.md
test_reports/f37/drift/schema/fixtures/invalid_missing_header.md
test_reports/f37/drift/wp1/set_fixture_hashes.py
test_reports/f37/drift/wp1/wp1_probe.py
test_reports/f37/drift/wp1/wp1_red_first.py
test_reports/f37/drift/wp1/fixture_hashes.json
test_reports/f37/drift/wp1/wp1_result.json
test_reports/f37/drift/wp1/red_first_result.json
test_reports/f37/drift/wp1/policy_matrix.json
test_reports/f37/drift/wp1/rollback_off.json
test_reports/f37/drift/wp1/commands.md
test_reports/f37/drift/wp1/REPORT.md
test_reports/f37/drift/wp1/adapter/**            （首次全绿运行证据，run_id=20261111T114544Z_36868）
test_reports/f37/drift/wp1/adapter_final/**      （权威证据，run_id=20261111T114944Z_35680）
<pycache> 由 py_compile / import 产生（见 §八-6）
```

**未写**：`public/**`、`.eureka/**`、`.anchors/**`、`cherry-studio-v1.9/**`、`.trae/**`（含四锚与变更档）、`modules/模块2/**`、`modules/模块0/**`、`extractors/**`、`validators/**`、`templates/**`、`core/scopes.yaml`、`public/schema/anchor/anchor.schema.json`。

---

## 十、回退

- **代码级**：删除 `header_policy.py` + `ah_codes.py` 即回到 WP1 前状态（无既有面改动；`core/__init__.py` 未改）。
- **证据级**：`drift/schema/**`、`drift/wp1/**` 均为新增文件，删除即回到空。
- **不留半态**：schema 草案与 fixture 互相自洽（`set_fixture_hashes.py` 二次运行 0 变化）；无临时占位符残留（`placeholder_left=0`）。
