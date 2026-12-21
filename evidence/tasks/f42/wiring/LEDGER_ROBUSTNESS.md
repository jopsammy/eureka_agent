# f42 7G-2 · 事件账本重复序列鲁棒性 — 报告

> 支线：f42 7G-2（叶）。设计/实现/单测。变更档：`.trae/documents/20261127_模块3_事件账本重复序列鲁棒性.md`。
> 证据目录：`test_reports/f42/wiring/evidence/ledger_robustness/`。
> 约束遵守：未改真账本、未重启 8770、未改 TUI、未改 `public/` 契约、未打印密钥。

## 1. 一句话结论

同 seq 重复不再让桥启动崩溃：账本加载改为**确定性折叠**（终态优先 / 末次写入），被取代事件写独立修复日志（幂等），加载/恢复失败**降级启动**并在 `/healthz.governance` 可见；对真账本修复前备份的折叠结果与 7G-1 手工删除 L4279 的结果**逐 submission 全等**。

## 2. 判定表（4 情形 × 取谁 × 留痕）

| # | 情形 | 取谁 / 判定 | 动作 | 留痕 kind |
|---|------|-------------|------|-----------|
| a | 同 submission 同 seq 多事件 | **终态优先**；同类**最后写入**（行号最大） | 只应用权威事件；其余不删除、写入修复日志 | `duplicate_sequence` |
| b | seq 跳号（expected N，observed > N） | 不伪造缺失事件；按账本自报 seq **吸收**（`version=observed`），迁移合法才应用 | 应用（合法时）/ 保留原状态 | `sequence_gap`（+ 必要时 `illegal_transition`） |
| c | 终态后再出现非终态 | **终态权威、不可逆** | 丢弃该事件，状态保持终态 | `terminal_regression` |
| d | 未知事件类型 | 不解释语义、不改状态 | 仅吸收 seq 以保持后续连续 | `unknown_event_type` |
| e | 坏 JSON / 缺关键字段（补充） | 无法解析 | 跳过该行，后续继续 | `corrupt_json` / `malformed_event` |

- 终态事件集合 = 转移表中目标状态 ∈ `_TERMINAL = {rejected, execution_succeeded, execution_failed}` 的事件类型
  （`human_rejected` / `execution_succeeded` / `execution_failed`）。**以代码既有状态机为准**；
  `accepted` 在本状态机目标是 `submitted`（非终态），故不属终态事件（与任务示例的差异已显式登记于变更档）。
- **幂等键** = `ledger_sha256 + line + kind`。同一账本重复加载：投影一致、修复日志不重复追加。
- **降级语义**：加载失败 / 恢复失败 / 修复日志写失败 → `governance.degraded=true` + `reason`；
  折叠成功但存在修复 → `status=ok`，`repairs` / `repairKinds` 可见（不静默）。

## 3. 改动文件与行数

| 文件 | 行数（改后） | 变更 |
|------|-------------|------|
| `modules/模块3_控制面闸门/submission_store.py` | 571（原 348） | +223：容错加载、折叠、终态集合、修复日志、`load_report`、`strict` 开关 |
| `modules/模块3_控制面闸门/test_submission_store_robustness.py` | 306（新增） | 9 个用例（4 情形 + 坏 JSON + 幂等 + 真账本交叉 + fail-soft） |
| `modules/模块0_核适配层/u0_governance_consumer.py` | 3500（原 3401） | +99：账本健康态、`_submission_store()` fail-soft、恢复逐事务容错 |
| `modules/模块0_核适配层/u0_http_bridge.py` | 10298（原 10273） | +25：启动收口 try/except、`/healthz.governance`（add-only） |
| `modules/模块0_核适配层/test_u0_blackbox.py` | 389（原 384） | +5：healthz add-only 白名单/形状断言 |
| `test_reports/f42/wiring/ledger_robustness_probe.py` | 90（新增） | 交叉校验证据探针（时间墙 40s） |
| `test_reports/f42/wiring/healthz_governance_probe.py` | —（新增） | healthz 折叠/降级证据探针（时间墙 60s） |

不改：账本本体、状态机迁移表、`public/`、8770、TUI。

## 4. 单测与红先证（两跑）

命令（workdir `D:\eureka_agent\modules`）：

```
python -m unittest 模块3_控制面闸门.test_submission_store_robustness -v   → 9 tests OK
python -m unittest 模块3_控制面闸门.test_submission_store 模块3_控制面闸门.test_s3a_e2e_submission 模块3_控制面闸门.test_e22_advisory_routing → 27 tests OK (skip=1)
python -m unittest 模块0_核适配层.test_u0_p4_process_state → 7 tests OK
python -m unittest 模块0_核适配层.test_u0_blackbox → 17 tests OK
python -m unittest 模块0_核适配层.test_u0_governance_submission → 57 tests OK
```

**红先证**（同一重复 seq fixture）：
- RED：`SubmissionStore(path, strict=True)`（与旧 `_load` 同逻辑）→ `SubmissionStoreError: 事件序列不连续: gn004-prokaryon-lease-heartbeat-20261127-01`
- GREEN：默认 tolerant 加载成功，目标事务 `execution_succeeded@v6`，`repairs=1 / duplicate_sequence=1`

## 5. 与 7G-1 手工修复的交叉校验

7G-1 于 2026-11-27 17:58:24 手工删除 L4279，并留下修复前备份
`submission_events.jsonl.bak_20261127_pre_repair`。

| 对象 | bytes | sha256 |
|------|-------|--------|
| 当前真账本（已手工修复） | 2,647,212 | `3fee7dbf93c65c047e7a490244b0e5dc46ea7ea70a3f2b4f17648f42b8412a97` |
| 修复前备份（含重复 seq） | 2,647,488 | `2d39becb9e9818c9f479e46eb0e39c8d313418e3211904eb96e4206ae2b57453` |

只读副本交叉校验（`ledger_robustness_probe.py` → `evidence/ledger_robustness/probe.json`）：

- 修复前副本用 tolerant 折叠：`lines_read=4334`、`events_applied=4333`、`submissions=971`、`repairs=1`；
- 当前真账本直接 strict 加载成功；
- **`folded._projection == manual._projection` → true**（971 个 submission 全等）；
- 目标事务：`status=execution_succeeded`、`version=6`；
- 修复日志：`line=4279 / sequence=6 / kind=duplicate_sequence`，detail = 「被 L4303 的 execution_succeeded（seq=6）取代：终态优先，同类取最后写入」；
- 幂等：二次加载 `projection` 一致、修复条数不变。

healthz / 可用性证据（`healthz_governance_probe.py` → `evidence/ledger_robustness/healthz_probe.json`）：

- 折叠后：`/healthz` HTTP 200，`data.governance = {status:"ok", degraded:false, repairs:1, repairKinds:{duplicate_sequence:1}}`；
- 强制账本不可用后：`/healthz` 仍 **HTTP 200**，`data.governance = {status:"degraded", degraded:true, reason:"submission ledger unavailable: …"}`；
- 降级后再次请求 `/healthz` 仍 200 → **HTTP 服务未终止**。

## 6. 残余风险

1. **fail-soft 可能掩盖真实损坏（首要风险）**：降级路径只保证「桥不死」；治理写操作会显式 500（不返回假绿），但若消费方只读 `kernelChannel` 不读 `governance.degraded`，仍可能误判健康。缓解：healthz 明确字段 + 折叠计数；建议后续把 `governance.degraded` 纳入 start_dev / guardian 健康判据（**未在本批实施**，避免跨支线改共享判活逻辑）。
2. **gap 吸收不重建缺失事件**：丢失的中间事件不会补，可能把「实际成功」的事务留成非终态，随后被 `recover_unconfirmed` 按失败关闭结算；修复日志与 `sequence_gap` 计数可追溯，但**无法还原真实结果**。
3. **未知事件类型只吸收 seq、不解释语义**：若上游新增事件类型且本模块未升级，状态投影可能落后；`unknown_event_type` 在 healthz 可见。
4. **修复日志写入失败**：加载继续（可用性优先），但 `repair_log_error` 会使 `degraded=true`；此时折叠痕迹只在进程内 `load_report`，重启后可能无法回溯（账本 sha 不变则下次加载会重试写入）。
5. **默认从 strict 改为 tolerant**：任何此前依赖「坏账本启动即失败」的运维假设需更新；`strict=True` 可恢复旧行为。本次未发现依赖该行为的测试。
6. **交叉校验依赖 7G-1 备份**：若备份被清理，测试退化为从当前账本重建重复行（已实现 fallback），但证据强度下降。

## 7. 复算入口

```
cd D:\eureka_agent
python test_reports\f42\wiring\ledger_robustness_probe.py
python test_reports\f42\wiring\healthz_governance_probe.py
cd modules; python -m unittest 模块3_控制面闸门.test_submission_store_robustness -v
```
