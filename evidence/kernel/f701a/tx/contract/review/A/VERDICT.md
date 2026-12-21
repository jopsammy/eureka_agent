# F701-a-TX-1 契约 · 独立复核叶 A —— VERDICT

> 复核者：F701-a-TX-1 契约的独立复核叶 A（盲复算 + 复跑），由 TX lead 拉起。
> 复核日期：2026-11-15
> 只读草案与 spec；唯一写入 = `test_reports/f701a/tx/contract/review/A/**`。
> 本文件**不修改草案任何文件**，**不写 `public/`**，**不写 `.eureka/.anchors/**`**。

---

## 一、工程过程（做了什么，按序）

1. 读 spec 原文：`.eureka/.anchors/specs/F701-a/subs/F701-a-TX/spec.md` §4.2 转移表 / §4.4 非法转移 / §4.5 幂等 / §6.4 错误码 / §5.4 四时间（全文 956 行）。
2. **A1 独立转写（盲复算）**：在 `review/A/` 从 spec 逐行转写出两份 oracle，未复制草案 json：
   - `oracle_transitions_by_A.json`：5×5=25 对 allowed 矩阵，键名 `"from->to"`，布尔。
   - `oracle_error_codes_by_A.json`：20 条 `code -> {http, retryable}`，逐条覆盖 §6.4 全部行。
   随后读草案 `contract/state_machine.json`（由 `transitions[]` + `states[].allowed_next` 重建 25 对矩阵）与 `contract/error_codes.json`，产出结构化 `diff.json`。
3. **A2 独立复跑**：经 F40 唯一入口 `test_reports/_harness/test_entry_adapter.py`，case `TX1-REVIEW-A-01`，墙 case=120s / whole=120s / step=30s / stall=30s。核对 `result.json` / `red_green.json` / `assertions.json` 与九件套。
4. **A2 器械自检（独立探针）**：
   - Probe 1（观测动作确实发生）：把脚本 `--out` 指向一个已存在普通文件 → 脚本在 `out.mkdir` 处真实抛 `FileExistsError`（line 154），适配器 `FAIL/exit 1`。
   - Probe 2（判据有区分力，非恒真）：复制草案到 `review/A/selfcheck/sabotage_contract`，把 `schema/terminal_error_codes.schema.json` 的 `http` enum 删去 `409`（改坏 schema）→ 测试变红（G8 失败，green 11/12，verdict `FAIL`）；记录后删除副本。
5. 复算：用 A1 oracle 判定草案是否“同一判据”。

---

## 二、交接状态（三值）

- **A1 裁决：`MATCH`**。25 对转移矩阵与 20 条错误码（http/retryable）逐键一致，差异 0 条。
  - 仅草案有：0
  - 仅 A 转写有：0
  - 值不一致：0
  - 特别检查全部成立：
    - `accepted->confirmed`：草案视为合法（fast path）——与 spec §4.2 第2行一致；
    - `terminal_pending->aborted`：草案非法（`TX_INVALID_TRANSITION`）——与 spec §4.4 一致；
    - 终态（confirmed/aborted/failed）15 条出边全非法；
    - `TX_FENCED` = 409/retryable=true；`TX_LEASE_EXPIRED` = 409/retryable=true —— 与 spec 一致。
- **A2 复跑：六值 = `PASS`**（适配器 status `PASS`，exit_code `0`，case exit `0`，wall 0.529s，无墙违规）。
  - 九件套齐备：result / time_wall / preflight / cmd / stdout / stderr / progress / resources / orphans = 9/9；TX 追加 assertions / red_green / fixture = 3/3（共 12 文件）。
  - `red_green.json`：red hit **7/7**，green passed_count **12/12**，`non_tautological=true`，verdict `PASS`，oracle_hash 已登记。
  - `assertions.json` 的 `instrument_self_check`：SC-1 / SC-2 / SC-3 **全部 passed**；SC-3 detail = schemas 7 / examples 10 / invalid 12 / transitions 6 / oracle_pairs 25。
  - 器械自检独立探针：Probe 1 成立（脚本真实执行并报错）；Probe 2 成立（改坏 schema 后 G8 变红，判据非恒真）。
- **复算结论**：A1 = MATCH，故 A2 的 PASS 是针对**与 spec 一致之 oracle**的通过，而非仅“草案内部自洽”。

---

## 三、最终结果（三值 + 明确不主张）

### 3.1 三值结论

**`PASS`** —— 在“TX-1 契约草案的独立盲复算 + 离线红绿复跑”这一复核范围内成立。

理由：① A1 独立转写与草案逐键 `MATCH`（0 差异）；② A2 经唯一入口复跑 `PASS/exit 0`，red 7/7、green 12/12、non_tautological=true；③ 器械自检（脚本自检 3/3 + 独立探针 2/2）成立，观测动作确实发生且判据非恒真；④ 九件套与 TX 追加齐备。

### 3.2 边界与残余（不影响本复核范围内的 PASS，但必须显式登记）

- 本复核只覆盖 TX-1 契约的 **schema / 状态机 / 错误码 / 离线红先证**；**不覆盖** TX-2..7 的真实运行证据（exactly-once / confirmedAt / scope-cascade / replay / fencing）。
- 九件套中 **无 `reconcile.json`**（spec §9.4 列举的事件/DB//state 三方对账）——本离线契约校验不产生产品事件/DB//state，属 TX-2 活测范围，非本 review 缺失。
- 草案仍为**未冻结草案**（V2 未批）；本复核**不等于**契约冻结。

### 3.3 明确不主张（强制声明）

**本叶未宣称 TX-1 契约冻结，未宣称 TX 闭合，未宣称 F701-a 闭合。**

---

## 四、写入文件清单（全部绝对路径）

1. `D:\eureka_agent\test_reports\f701a\tx\contract\review\A\oracle_transitions_by_A.json`
2. `D:\eureka_agent\test_reports\f701a\tx\contract\review\A\oracle_error_codes_by_A.json`
3. `D:\eureka_agent\test_reports\f701a\tx\contract\review\A\diff.json`
4. `D:\eureka_agent\test_reports\f701a\tx\contract\review\A\rerun.json`
5. `D:\eureka_agent\test_reports\f701a\tx\contract\review\A\VERDICT.md`
6. `D:\eureka_agent\test_reports\f701a\tx\contract\review\A\selfcheck\not_a_dir_blocker`（Probe 1 阻塞目标文件）
7. 证据目录（适配器与脚本产出）：
   - `D:\eureka_agent\test_reports\f701a\tx\contract\review\A\evidence\TX1-REVIEW-A-01\**`（主复跑：summary/adapter.log + 12 件套）
   - `D:\eureka_agent\test_reports\f701a\tx\contract\review\A\evidence\TX1-REVIEW-A-SELFCHECK-BADOUT\**`（Probe 1）
   - `D:\eureka_agent\test_reports\f701a\tx\contract\review\A\evidence\TX1-REVIEW-A-SABOTAGE\**`（Probe 2；沙箱副本已删，红证据保留）

---

# 复核轮（round 2 · 针对独立审计叶 B 的 HARD 洞修订后）

> 触发：TX-1 草案已修订（反例 fixture 扩为 `fixtures/invalid/**` 24 个 + `fixtures/semantic/**` 3 个；测试脚本扩为 RED 9 / GREEN 16；schema 侧新增 payload 保留名、pending/completed、确认标志双向、scope_snapshot.oneOf、fast_path/cause 收窄、subtree+report_only、错误码状态与 retryable 绑定）。
> 写面不变；本节**保留上轮原文不改**。

## 五.1 过程（本轮做了什么）

1. 重读修订后的 `tests/tx1_contract_redgreen.py`、`error_codes.json`、`schema/terminal_error.schema.json`、`schema/terminal_event.schema.json`、`schema/session_state_view.schema.json`，并核对 fixture 数量（24 invalid + 3 semantic）。
2. 经 F40 唯一入口复跑：case `TX1-REVIEW-A-02`（墙 case=120s / whole=120s / step=30s / stall=30s）。
3. **A1 复核**：`oracle_transitions_by_A.json` / `oracle_error_codes_by_A.json` 未被改动，逐键对照修订后草案；并新增 `error_codes.json ↔ terminal_error.schema.json` 的 20/20 枚举一致性与 retryable 集合一致性核对。
4. **交叉验证新约束**：从零构造 3 个探测载荷（未使用草案 fixtures/examples），每个配 control 合法基线 + 单字段 mutation，经 F40 入口跑（case `TX1-REVIEW-A-PROBES`），记录拒绝 path/message。

## 五.2 状态（本轮交接）

- **A1 仍 `MATCH`**：25 对转移 0 差异（draft true=6）；20 条错误码 0 差异；`error_codes.json` 与信封 `code` 枚举 **20/20 set-equal**；catalog retryable=true 集合 = A 转写集合 = schema 绑定集合 = `{TX_COMMIT_FAILED, TX_FENCED, TX_LEASE_EXPIRED, TX_UNAVAILABLE}`。
- **A2 复跑六值 = `PASS`**：适配器 status `PASS`、exit_code `0`、case exit `0`、wall 0.533s、无墙违规。
  - red **9/9**、green **16/16**、`non_tautological=true`、verdict `PASS`；`oracle_hash = sha256:99028ace6e2938e87bc58e097043b8e2b707a5e28099eb1062cc3ef4642737f0`。
  - 九件套 9/9 + TX 追加 3/3（assertions / red_green / fixture）齐备。
  - 器械自检 SC-1 / SC-2 / SC-3 全 passed；新增 R8/R9（时间倒序）均命中 AssertionError、G13/G14/G15/G16 全通过 ⇒ 新增判据非恒真。
- **3 个探测载荷全部被拒（control 基线均合法）**：
  - (a) `TX_ACCEPTED + state=confirmed` → `['code']: 'TX_ACCEPTED' is not one of ['TX_IDEMPOTENT_REPLAY','TX_CONFLICT_TERMINAL_CONFIRMED']`；`['state']: 'accepted' was expected`。
  - (b) `state=stopping + terminal.confirmed=true` → `['state']: 'terminal' was expected`；`['terminal','confirmed']: False was expected`；`['terminal','status']: 'confirmed' should not be valid under {'const':'confirmed'}`；`['terminal_confirmed']: False was expected`。
  - (c) `event.payload={"confirmed":true}` → `['payload']: 'confirmed' should not be valid under {'enum': [...保留名...]}`。

## 五.3 结果（三值 + 明确不主张）

**`PASS`** —— 在“TX-1 契约修订草案的独立盲复算 + 离线红绿复跑 + 新约束静态交叉验证”范围内成立。

理由：① A1 仍 `MATCH`（0 差异，含新 retryable 绑定 20/20 一致）；② A2 `PASS/exit 0`，red 9/9、green 16/16、non_tautological=true；③ 器械自检成立且新增判据可红可绿（非恒真）；④ 九件套 + TX 追加齐备；⑤ 3 个独立构造的反例均被 schema 精确拒绝。

边界（同 round 1）：仅覆盖 TX-1 契约静态层；不覆盖 TX-2..7 活测；草案仍为未冻结草案（V2 未批）；`reconcile.json` 属 TX-2 范围。

**本叶未宣称 TX-1 契约冻结，未宣称 TX 闭合，未宣称 F701-a 闭合。**

## 五.4 本轮写入文件清单（绝对路径）

- `D:\eureka_agent\test_reports\f701a\tx\contract\review\A\diff.json`（更新：追加 round2 复核）
- `D:\eureka_agent\test_reports\f701a\tx\contract\review\A\rerun.json`（更新：round2 复跑 + 交叉验证）
- `D:\eureka_agent\test_reports\f701a\tx\contract\review\A\VERDICT.md`（追加本「复核轮」段）
- `D:\eureka_agent\test_reports\f701a\tx\contract\review\A\selfcheck\probe_payloads.py`（独立 3 探测载荷脚本）
- 证据目录：
  - `D:\eureka_agent\test_reports\f701a\tx\contract\review\A\evidence\TX1-REVIEW-A-02\**`（主复跑：九件套 + TX 追加）
  - `D:\eureka_agent\test_reports\f701a\tx\contract\review\A\evidence\TX1-REVIEW-A-PROBES\**`（交叉验证：适配器九件套 + `out\probe_out.json`）
- 未改动：`oracle_transitions_by_A.json` / `oracle_error_codes_by_A.json`（A1 智慧财产保持原样）。
