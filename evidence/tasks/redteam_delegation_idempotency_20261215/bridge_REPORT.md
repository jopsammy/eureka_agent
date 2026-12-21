# 桥 / 核 / 契约层状态读取与四轴投影幂等红队报告（`bridge_REPORT`）

> 时间：2026-12-15（本地）
> 角色：桥/核契约红队验证叶（只读生产代码；仅新增红队测试文件与本报）
> 剧本：`.trae/documents/20261215_模块8_委派条状态幂等红队剧本.md` §三 `R-D`
> 变更档：`.trae/documents/20261215_模块8_委派运行条运行态与UX增强.md`（schema 1.3.0）
> 写面：`cherry-write-surface.md` BB 行（桥测试 + `bridge_REPORT.md`）
> 结论（红队时）：**0 个 BLOCKED；4 个本轮新发现 GAP（均非 1.3.0/W1a 本轮引入）；28 条 PASS；既有失败 2 项未变。**
> 加固后（2026-12-15 后续，见 §八）：**B01/B02/B03 已修；B04 adapter 侧已修，schema/validate_contract 侧仍留残余（xfail）；红队套件 32 passed + 1 xfailed + 0 failed。**

---

## 一、执行命令与结果

### 1. 红队新增套件

```powershell
python -m pytest modules/模块0_核适配层/test_state_idempotency_redteam.py -q
```

- 收集：**32 tests**
- 结果：**28 passed / 4 failed（GAP） / 0 BLOCKED**
- 耗时：约 1.1–1.7s
- 4 个失败全部是**保留的红灯 GAP 用例**（不 xfail、不删除、不弱化）：
  - `test_gap_rd08_compat_session_id_mismatch_not_fail_closed`
  - `test_gap_rd02_compat_numeric_fields_not_fail_closed`
  - `test_gap_rd05_validate_state_view_misses_core_field_types`
  - `test_gap_rd05_run_id_trailing_newline_pattern_bypass`

### 2. 相关既有套件对照（未修改）

| 套件 | 命令 / 入口 | 结果 |
|---|---|---|
| `test_u0_compat_state_axes_passthrough.py` + `test_u0_terminal_failed_tolerance.py` + `test_u0_bridge_run_start_seq.py` + 两侧 `test_activation_handshake*.py` | `python -m pytest ... -q` | **35 passed**（5.91s） |
| `test_u0_bridge_terminal_routes.py` | `python -m pytest ... -q` | **32 passed / 1 failed（既有）**：`test_green_no_bridge_aggregation_or_aep`（`/api/session` 期望 404，实得 200） |
| `test_u0_terminal_consumer_contract.py` | F40 唯一入口（脚本模式） | **FAIL rc=1**：red **6/7**、green **4/5**（2 项既有内部断言，见 §五） |
| `test_u0_terminal_adapter.py` | F40 唯一入口（脚本模式，`--out` 临时目录） | **PASS rc=0**（1.11s） |

F40 命令（脚本证据落 `%TEMP%\opencode\...`，不写入仓库）：

```powershell
python test_reports/_harness/test_entry_adapter.py `
  --script modules/模块0_核适配层/test_u0_terminal_adapter.py `
  --script-arg --out --script-arg <TEMP>\redteam_terminal_adapter_out_20261215b `
  --case-id RT-TERMINAL-ADAPTER `
  --evidence-dir <TEMP>\redteam_terminal_adapter_evidence_20261215b `
  --case-timeout-s 110 --whole-timeout-s 115 --step-timeout-s 30 --stall-s 30 --mdlt-gate off
```

> 未启停任何 eureka dev / 共享核 / 共享桥；未碰真实 DB。既有 handshake 测试自带的进程内 ephemeral server 除外。

---

## 二、剧本表（R-D01–R-D10 + 发散场景）

| 剧本 | 判定 | 覆盖测试 / 说明 |
|---|---|---|
| **R-D01** 纯函数幂等 / 入参不变 / 并发 / 无全局脏状态 | **PASS** | `test_rd01_compat_projection_repeat_idempotent_and_input_immutable`；`test_rd01_compat_concurrent_calls_same_body_stable`（16 并发）；`test_rd01_compat_deep_unknown_body_key_ignored`；`test_rd01_terminal_event_read_timeout_truncation_and_missing` |
| **R-D02a** 状态映射 / 6 轴透传 / 非法枚举 fail-closed | **PASS** | `test_rd02_compat_state_mapping_and_fail_closed`、`test_rd02_compat_axes_passthrough_missing_null_no_fabrication`、`test_rd02_compat_axes_invalid_rejected_stable` |
| **R-D02b** 数值字段（version / fencing_token）类型注入 | **GAP** | `test_gap_rd02_compat_numeric_fields_not_fail_closed` |
| **R-D03** compat body 未知额外键不泄漏、view 校验严格 | **PASS** | `test_rd03_compat_unknown_extra_body_key_not_leaked_view_stays_strict`（body 未知键忽略；view 未知键拒绝；反事实：未污染 view 通过） |
| **R-D04** lifecycle/liveness/suspend_kind/terminal_resumable/resumable 同步四轴 | **PASS** | `test_rd04_terminal_interrupted_resumable_matrix`（true/false/null）；`test_rd04_running_liveness_suspend_kind_matrix` |
| **R-D05a** schema 1.3.0 严格校验 / 旧 1.2.0 兼容 / `$ref` | **PASS** | `test_rd05_validate_state_view_axes_valid_and_invalid`、`test_rd05_validate_state_view_unknown_and_missing_required`、`test_rd05_validate_state_view_cross_axis_not_imposed_boundary`、`test_rd05_validate_state_view_failed_code_normalization_idempotent`、`test_rd05_schema_1_3_0_optional_keys_accept`、`test_rd05_schema_1_3_0_invalid_rejected`、`test_rd05_schema_backward_compat_1_2_0_shape`、`test_rd05_changelog_1_3_0_documents_six_axes`、`test_rd05_schema_terminal_ref_resolvable` |
| **R-D05b** adapter 校验器核心字段严格性 | **GAP** | `test_gap_rd05_validate_state_view_misses_core_field_types` |
| **R-D05c** `run_id` 词法边界（尾随换行） | **GAP** | `test_gap_rd05_run_id_trailing_newline_pattern_bypass` |
| **R-D06** 版本 pin / handshake | **PASS** | `test_rd06_version_pins_and_handshake_blocks`（bridge / activation / schema `$id` 三方一致；既有 handshake 端点套件 7 passed） |
| **R-D07** `run_start_seq` / `run_id` 关系与不一致边界 | **PASS** | `test_rd07_run_start_seq_run_id_passthrough_and_mismatch_boundary`（跨字段不一致未强加校验为契约边界；不改写输入） |
| **R-D08a** 重复 GET `/state` 幂等 / 不写 / 错误路径稳定 | **PASS** | `test_rd08_fetch_state_repeat_idempotent_read_only`、`test_rd08_fetch_state_terminal_repeat_idempotent`、`test_rd08_fetch_state_error_paths_stable`、`test_rd08_native_session_id_mismatch_fails_closed` |
| **R-D08b** compat 跨会话身份（body.session_id 与请求 sid） | **GAP** | `test_gap_rd08_compat_session_id_mismatch_not_fail_closed` |
| **R-D09** 核 execution/router 读面与桥投影一致 | **PASS** | `test_rd09_kernel_execution_frame_projection_consistent`（idle/busy/terminal）；`test_rd09_router_frame_missing_optional_axes_not_fabricated`（null/缺失不臆造） |
| **R-D10** 既有失败边界区分 | **PASS（记录完成）** | 既有失败 2 项见 §五；与本轮新增文件/1.3.0 无关 |
| **R-F01** oracle 可分辨 | **PASS** | `test_rf01_oracle_discriminates_state_and_run_changes`（状态 / run 变化必须被检测） |

### 新增发散场景组（12 组，超出原 R-D 表）

1. 数值类型注入 / 静默强转（version / fencing_token）→ **GAP**
2. compat vs native 的 `session_id` 身份不一致 → **GAP**
3. adapter view 校验器 vs schema 核心字段严格性分叉 → **GAP**
4. `run_id` 尾随换行（Python `$` vs ECMA-262）→ **GAP**
5. 200 层超深未知 body 键（不递归、不泄漏、不变入参）
6. 16 路并发纯函数（同输入输出等价、无共享脏状态）
7. Unicode / 大小写 / 空串 / None 的枚举与 pattern 注入
8. terminal 事件读取超时 / 截断 / 读不到 / 错误 aggregate_id
9. schema 1.2.0 旧形状向后兼容（含/不含 `run_start_seq`）
10. CHANGELOG 1.3.0 六轴登记一致性
11. execution / router 两种核 frame 与桥投影交叉核对
12. 兼容 terminal `/state` 连续 3 次读取幂等 + JSON schema 双通过

---

## 三、GAP 汇总（4 项，均为既有实现缺口，非本轮引入）

> 下表为**红队发现时**状态；加固后的转绿/残余见 **§八**。

### GAP-1（高）compat 分支不校验 body.session_id 与请求 sid 一致

- **file:line**：`modules/模块0_核适配层/u0_kernel_adapter.py:5146`（`"session_id": session_id`）；对照 native 分支 `:5450-5451`（不一致即 `TX_UNAVAILABLE`）。
- **最小复现**：
  ```python
  await _tx_state_from_compat("A", {
      "session_id": "B", "state": "idle", "version": 1, "seq": 1, "fencing_token": 1,
  })
  # 实际：返回 view["session_id"] == "A"（静默重标 B 的状态为 A）
  # 期望：TerminationError("TX_UNAVAILABLE")，与 native 分支一致
  ```
- **判定证据**：`test_gap_rd08_compat_session_id_mismatch_not_fail_closed` → `DID NOT RAISE`；同测试先证明 native 分支对同形不一致确实 `TX_UNAVAILABLE`。
- **影响**：核 compat body 若因路由 / 缓存 / 代际错配携带了另一 session 的状态，桥会把 B 的状态显示为 A；破坏「读幂等 + 每会话身份」底线。
- **修法建议**：在 `_tx_state_from_compat` 组装 view 后、返回前，若 `"session_id" in body` 且 `body["session_id"] != session_id`（或非非空字符串）→ raise `TerminationError("TX_UNAVAILABLE", "...")`；补同形回归用例。

### GAP-2（中）compat 数值字段未 fail-closed：静默强转 + 非 typed 异常

- **file:line**：`u0_kernel_adapter.py:5147`（`int(body.get("version") or 0)`）；`:5157`（`max(1, int(body.get("fencing_token") or 1))`）。
- **最小复现 / 实际**：
  - `version=1.9` → `state_seq=1`；`version=True` → `1`；`version="3"` → `3`；
  - `fencing_token=0` / `-5` → `1`（把非法输入改写成合法值）；
  - `version="abc"` / `fencing_token="abc"` → 原生 `ValueError`（bridge 映射 400），不是其它非法输入统一的 `TX_UNAVAILABLE`；
  - `version=[]` → 原生 `TypeError`。
- **判定证据**：`test_gap_rd02_compat_numeric_fields_not_fail_closed` 输出全部被接受 / 非 typed 异常。
- **影响**：核形状漂移被静默归一成“看起来合法”的 `state_seq/fencing_token`，违反不臆造 / fail-closed；错误路径间歇性变成 400 或 500，破坏读面错误一致性。
- **修法建议**：先做类型/值域校验：`version` 必须 `int`（非 bool）且 `>=0`，`fencing_token` 必须 `int`（非 bool）且 `>=1`；非法一律 `TerminationError("TX_UNAVAILABLE")`（或统一 `TX_SCHEMA_UNSUPPORTED`，但需与既有错误码语义对齐）。不要用 `or` 把 0 / 负数吞掉。

### GAP-3（中）adapter view 校验漏掉 schema 的 `session_id` / `lease_valid` 类型约束

- **file:line**：`u0_kernel_adapter.py:4967-5110`（`_tx_validate_state_view` 未校验 `session_id` 类型/非空、未校验 `lease_valid` 为 bool）；schema：`public/schema/terminal/session_state_view.schema.json:32-35`（`session_id` string minLength 1）、`:190-192`（`lease_valid` boolean）；bridge 消费校验 `u0_http_bridge.py:5269-5311` 同样未覆盖。
- **最小复现**：以合法 idle view 为基，分别置 `session_id=""`、`session_id=123`、`lease_valid="yes"`、`lease_valid=1`。
  - `validate_contract.validate_payload("state", view)` → 均非空错误（schema 正确拒绝）；
  - `_tx_validate_state_view(view)` → `[]`（adapter 放行）。
- **判定证据**：`test_gap_rd05_validate_state_view_misses_core_field_types` 输出 4 项 adapter 放行 / schema 拒绝。
- **影响**：native `/state` 分支在 `fetch_session_state:5446-5449` 信任 adapter 校验器；畸形 native view 可被当作有效返回。bridge `_bp2_state_view_problem` 只做最小不变量，也不检查二者类型，最终可能 200 输出契约不成立的 view。
- **修法建议**：在 `_tx_validate_state_view` 增加 `session_id` 非空 string、`lease_valid` bool 校验；bridge 消费校验同步对齐（或直接调用规范校验器 / 按 schema 投影生成检查）。补正负例。

### GAP-4（低）`run_id` 尾随换行绕过 `^rs[0-9]+$`

- **file:line**：`u0_kernel_adapter.py:4024`（`_TERMINAL_RUN_ID_RE = _re.compile(r"^rs[0-9]+$")`）；`:4994-4999`（`.match`）；schema `session_state_view.schema.json:97-104`（`pattern: "^rs[0-9]+$"`）。
- **最小复现**：`run_id="rs3\n"`。
  - 实际：adapter `_tx_validate_state_view` 放行；规范性 `validate_contract.validate_payload("state", view)` 也放行（`accepted_by=['adapter','schema(validate_contract)']`）。
  - 期望：按 JSON Schema / ECMA-262，`$` 只匹配输入末尾，不应接受尾随换行；应拒绝。
- **判定证据**：`test_gap_rd05_run_id_trailing_newline_pattern_bypass` 输出 `accepted_by=['adapter','schema(validate_contract)']`。
- **影响**：run 身份字符串可携带换行，污染日志 / 对账 / 精确比较；属词法 fail-open（低概率但契约边界）。
- **修法建议**：adapter 改用 `fullmatch` 或 `\Z`；规范性校验器（`validate_contract.py` 使用 jsonschema 的 Python `re.search`）需补一个 `fullmatch` 边界检查或自定义 format/validator；不要在投影层静默 strip（会掩盖形状漂移）。

---

## 四、PASS 判据要点（红先证）

- **R-D01**：同 body 连续 3 次 / 16 路并发，稳定投影逐字段等价；body / raw terminal event 深拷贝前后逐字段相等；反事实：改 `version` / `run_start_seq` / `run_id` 后 oracle 必须能分辨。
- **R-D02**：idle/busy/terminal 映射正确；6 轴合法值透传、缺失不新增、显式 null 保留；所有非法枚举 / case / Unicode / 空串 / bool 数字拒绝且重复调用错误文案稳定；反事实：若非法状态被当 idle，`pytest.raises` 失败。
- **R-D03**：compat body 未知键不进入 view；把未知键加入 view 后 `_tx_validate_state_view` 必须报「未知键」；未污染 view 必须通过（判据非恒真）。
- **R-D04**：`lifecycle=interrupted` + `terminal_resumable` true/false/null 三态；running × liveness × suspend_kind 全矩阵；缺失不伪造 `resumable/terminal_resumable`；非法 liveness 拒绝。
- **R-D05**：schema 1.3.0 含/不含 6 键、全 null、各枚举、pattern、bool 0/1、未知键、required 缺失全部双向验证；旧 1.2.0 形状（无 6 键）仍通过；`terminal_view` `$ref 1.2.0` 可解析；CHANGELOG 登记六轴。
- **R-D06**：`BRIDGE_TERMINAL_CONTRACTS == activation.TERMINAL_CONTRACTS ==` 各 schema `$id` 版本；handshake 块 `contract_version/contracts/build` 一致；无 1.2.0 残留 pin。
- **R-D07**：`run_start_seq` 0/3/123/null 合法，bool/-1/1.5/string/list 拒绝；`run_id` 与 `run_start_seq` 不一致时**不改写输入**，且 1.3.0 不将其强加为校验错误（CHANGELOG 明示的边界）。
- **R-D08**：compat / native / terminal 连续 3 次读取稳定投影 deepEqual；只发 `GET /state`；body 不变；404/500/非 object/矛盾 native/未知 compat state 错误码稳定；native `session_id` 不一致 fail-closed。
- **R-D09**：`execution.SessionState.frame()` 的 idle→starting、busy→running、terminal/interrupted→`terminal_resumable/resumable=true` 与桥投影一致且 schema 通过；`router.SessionMeta.frame()` 缺失 `run_id/liveness/suspend_kind` 时桥不臆造，`lifecycle=None` 不误当 `starting`。
- **R-F01**：同状态同 run 的投影相等；状态 / seq / run 起点 / runId 任一变化则 oracle 报差异。

---

## 五、既有失败（非本轮引入，未修改）

| 套件 / 测试 | 既有失败表现 | 归因 |
|---|---|---|
| `test_u0_terminal_consumer_contract.py::test_tx7_consumer_contract` | red **6/7**、green **4/5**；`R-failed_without_code_accepted` 与 `G-is_dont_fabricate_confirmed` 两项内部断言不成立 | adapter `_tx_validate_terminal_view` 对 `status=failed` 且 `error_code=null` 做既有 `TX_UNAVAILABLE` 归一化（`u0_kernel_adapter.py:4436-4451`），导致 RED 反事实与 GREEN 期望与既有语义不一致；与 1.3.0/W1a 无关 |
| `test_u0_bridge_terminal_routes.py::test_green_no_bridge_aggregation_or_aep` | `/api/session` 期望 404，实得 200（`{"sessions":[]...}`）；`/aep/leases` 仍 404 | 陈旧断言：`/api/session` 已由后续 GB2 列表实现提供；与本轮变更无关（该套件 32 passed / 1 failed） |

> **区分**：本轮引入 GAP = **0**；本轮新发现既有实现 GAP = **4**（§三）；既有失败 = **2**（本表）。

---

## 六、残余 / 边界

1. **`observed_at` 是读时刻元数据**：顶层与内嵌 `terminal` view 的 `observed_at` 每次读都会前进；本报告幂等口径 = 稳定状态 / 四轴逐字段等价（已递归剔除 `observed_at`）。若要求字面 deepEqual（含 `observed_at`），那是契约语义变更，不是当前实现的缺陷。测试同时断言 `observed_at` 为合法 RFC3339。
2. **failed 缺 error_code 的就地归一化**：`_tx_validate_state_view` 会经 `_tx_validate_terminal_view` 把 `status=failed,error_code=null` 改成 `TX_UNAVAILABLE`（既有 `test_u0_terminal_failed_tolerance` 锁定）。该校验器对 failed 视图不是纯函数；重复校验幂等（首次归一后稳定），本报告已测，**不判 GAP**。
3. **跨轴不变量未强加**：1.3.0 只做单轴值域校验，`idle + lifecycle=completed`、`run_id != rs<run_start_seq>` 等不会被拒；CHANGELOG 明示 add-only 未加 `allOf`。本报告按边界 PASS，不判 GAP；若产品要求跨轴一致，需另走 s0601。
4. **compat body 额外键**：`_tx_state_from_compat` 忽略 body 未知键（正常核 frame 含大量 view 外字段），但 view 未知键严格拒绝；本报告按「不泄漏 + view 严格」判 PASS。若 R-D03 原意是「body 未知键也拒」，需先澄清（否则正常 compat frame 全拒）。
5. **未做的活测**：未启动 eureka / 核 / 桥 / CDP，未跑真实 DB / 真实模型 / 前端 UI；本报告覆盖桥/适配/契约层的纯函数与 mock 读面。handshake 端点由既有两侧套件覆盖（7 passed），本报告只补纯块与 pin 对账。
6. **GAP-3 的 bridge 消费面**：`_bp2_state_view_problem` 仅最小不变量；修 GAP-3 时应同时补 adapter 校验与 bridge 消费校验，或统一走规范校验器。
7. **GAP-4 的规范性校验器**：`validate_contract.py` 依赖 jsonschema 的 Python `re` 行为；仅改 adapter 的 `fullmatch` 不能修复 schema 侧。需在规范校验器增加边界检查（s0601 范围外的测试层修复可先行），避免「adapter 拒绝、schema 接受」的新分叉。
8. **测试资产**：新增测试 32 条全部留在 `modules/模块0_核适配层/test_state_idempotency_redteam.py`；4 条 GAP 红灯保留，供加固波转绿。未改任何生产代码 / 既有测试 / `public/**`；未写真实 DB。

---

## 七、证据索引

- 红队测试：`modules/模块0_核适配层/test_state_idempotency_redteam.py`（加固后 33 tests；GAP/残余用例行 933/966/1009/1034/1054）
- 生产证据（加固后行号见 §8.2）：
  - `u0_kernel_adapter.py:4025,4978-5004,5130-5215,5470-5478`
  - `public/schema/terminal/session_state_view.schema.json:3,7-27,32-35,97-104,190-192,231-234`
  - `u0_http_bridge.py:4513-4519,5269-5311,9272-9325`
  - `modules/模块i_EurekaProkaryon/session/activation.py:27-33,117-123`
  - `execution.py:1203-1257,1281-1297`；`router.py:378-423`
- 对照套件结果：见 §一表格。

---

## 八、加固结果（2026-12-15 后续；桥/适配层幂等缺口加固执行叶）

> 授权：人类 2026-12-15 追加红队后进入加固批；写面 = `u0_kernel_adapter.py` 相关校验/兼容投影区段 + 红队测试（最小夹具修复，不删不弱化判据）+ 本报。
> 未改 `public/**`、kernel、cherry、`u0_http_bridge.py`；未启停实例；未碰真实 DB。

### 8.1 转绿统计

```powershell
python -m pytest modules/模块0_核适配层/test_state_idempotency_redteam.py -q
```

- **33 tests = 32 passed + 1 xfailed + 0 failed**（约 2.5s）
- 原有 4 个 GAP：
  - **B01 / B02 / B03：已修（转 GREEN）**
  - **B04：adapter 侧已修（转 GREEN）；schema/`validate_contract` 侧仍开 → 残余 xfail**（`test_residual_rd05_schema_validator_run_id_trailing_newline`）
- 测试文件变更（仅最小夹具/新增断言，不删除任何 GAP 判据）：
  - `test_gap_rd08_compat_session_id_mismatch_not_fail_closed`：改为断言 mismatch / 空串 / 非字符串 / 缺失均 `TX_UNAVAILABLE`，匹配时正常投影（原“当前实现静默重标”断言已不再成立）。
  - `test_gap_rd02_compat_numeric_fields_not_fail_closed`：改为断言全部非法输入抛 typed `TX_UNAVAILABLE`（旧夹具把 `TerminationError` 误计为 accepted，已修正判据逻辑），并补合法 `version 0/3`、`fencing_token 1/7` 保持既有投影。
  - `test_gap_rd05_run_id_trailing_newline_pattern_bypass`：adapter 必须拒绝 + schema pattern 按 fullmatch 语义拒绝；schema 规范校验器的残余另立 xfail 用例。
  - 其余 PASS 用例与既有 32 条覆盖保持不变。

### 8.2 生产改动摘要

| GAP | file:line（加固后） | 改动 |
|---|---|---|
| **B01** | `modules/模块0_核适配层/u0_kernel_adapter.py:5150-5155` | `_tx_state_from_compat` 校验 `body.session_id` 必须为非空字符串且等于请求 `session_id`；缺失 / 非法 / 不一致 → `TerminationError("TX_UNAVAILABLE", ...)`，与 native 分支 `:5474-5475` 同语义。经代码核对：核 `/state` compat body 字段为 `session_id`（`execution.py:1205`、`router.py:394`），未发现 `/state` compat 使用 `sessionID`；既有 compat 夹具均带 `session_id`，无缺省放行需求。 |
| **B02** | `u0_kernel_adapter.py:5156-5166`、`:5171`、`:5181` | `version` 必须 int（非 bool）且 `>=0`；`fencing_token` 必须 int（非 bool）且 `>=1`；非法 → 稳定 `TX_UNAVAILABLE`，不再 `int()` 静默截断 / `max(1, ...)` 吞掉 0/负数，也不泄漏 `ValueError/TypeError`。缺失键仍保持旧默认（`version=0` / `fencing_token=1`），有效兼容旧 compat 帧。 |
| **B03** | `u0_kernel_adapter.py:4978-4983` | `_tx_validate_state_view` 增加：`session_id` 非空 string；`lease_valid` bool。与 `public/schema/terminal/session_state_view.schema.json:32-35,190-192` 对齐。 |
| **B04（adapter×schema）** | `u0_kernel_adapter.py:4025`、`:5004` | `_TERMINAL_RUN_ID_RE` 改为 `rs[0-9]+\Z`，校验改用 `fullmatch`；`run_id="rs3\n"` 被 adapter 拒绝。schema pattern 文本本身按 fullmatch 语义也拒绝尾随换行。 |

### 8.3 回归结果（不跑全量）

| 套件 | 结果 |
|---|---|
| 红队套件 | **32 passed / 1 xfailed / 0 failed** |
| `test_u0_compat_state_axes_passthrough.py`（9）+ `test_u0_terminal_failed_tolerance.py`（13）+ `test_u0_bridge_run_start_seq.py`（6）+ 两侧 handshake（7）+ `test_u0_fetch_busy_shape_drift.py`（19） | **54 passed**（5.71s） |
| `test_u0_bridge_terminal_routes.py` | **32 passed / 1 failed（既有不变）**：`test_green_no_bridge_aggregation_or_aep` |
| `test_u0_bridge_compat_reconcile.py` | **39 passed** |
| `test_u0_terminal_adapter.py`（F40，`--out` 临时目录） | **PASS rc=0**（1.667s） |
| `test_u0_terminal_consumer_contract.py`（F40） | **FAIL rc=1**：red **6/7**、green **4/5**（既有失败，与加固前一致；direct pytest 复核一致） |
| 额外观察：`test_u0_bridge_terminal_projection.py` 全文件顺序跑 | 22 passed / **2 failed**（`test_green_post_terminal_not_projected`、`test_red_duplicate_terminal_double_idle`）；同文件 `-k "post_terminal_not_projected or duplicate_terminal"` **3 passed**。该套件不在指定回归清单；失败集中在 SSE 投影/测试顺序状态，未见与本次 B01–B04 改动路径的直接依赖，按**既有测试隔离观察**登记，建议后续单独归因。 |

### 8.4 残余（加固后）

1. **B04 schema 侧仍开**：`public/schema/terminal/session_state_view.schema.json:97-104` 的 `pattern: "^rs[0-9]+$"` 未改；`validate_contract.validate_payload`（jsonschema Python `re.search`）仍接受 `run_id="rs3\n"`。adapter 网关已拒绝，故红队 xfail 记录此边界。
   - **建议**：如需 schema 侧同语义，走 **Geass s0601**；JSON Schema pattern 是 ECMA-262，不能直接写 `\Z`，建议在 `validate_contract.py` 增加 `re.fullmatch` 的边界后置检查（或自定义 format/validator），而非只改 pattern 文本。**本批未改 `public/**`。**
2. **`_bp2_state_view_problem` 消费面**：bridge 侧最小校验仍不检查 `session_id`/`lease_valid` 类型；adapter 已在上游拒绝 native/compat 非法 view，但若未来有路径绕过 adapter / mock 注入，bridge 仍可能放行。bridge 不在本批写面，登记为后续加固项。
3. **compat 缺键策略**：`version` / `fencing_token` 仅在**键缺失**时保留旧默认；键存在但为 `None`/非法类型一律拒绝。若存在遗留 compat 帧显式发送 `None`，需以核真实 body 为准再评估（当前核 frame 为 int）。
4. **既有失败不变**：`test_u0_terminal_consumer_contract.py` 2 项内部断言、`test_u0_bridge_terminal_routes.py` 1 项陈旧 404 断言，均未在本批触碰。
5. **额外观察**：`test_u0_bridge_terminal_projection.py` 全文件顺序 2 failed（隔离通过），见 §8.3；不属本批 GAP，建议独立归因。
6. **未做活测**：无真实核/桥/CDP/DB/模型；本批仅 adapter 纯函数/契约层 + mock 回归。

