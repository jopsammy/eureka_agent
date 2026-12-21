---
timestamp: "2026-11-19 16:05:00"
issue_id: "模块i-20261119-01"
status: "已完成"
related_files:
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/server.py"
  - "d:/eureka_agent/test_reports/r17/arms/lease_wire/probe_lease_ttl.py"
  - "d:/eureka_agent/test_reports/r17/arms/lease_wire/probe_instance_ttl.py"
affected_modules: ["模块i"]
---

# 模块i · 内联网关 lease TTL 未接线（R17-A3/W10）

## 第一章：问题分析

### 1.1 问题现象

隔离实例注入 `EUREKA_LEASE_TTL_MS=180000` 后，`ExecConfig.lease_ttl_ms` 与
`AepController` 均已读到 180000，但真相库 `aep_lease` 行的
`expires_at_ms - acquired_at_ms` 仍为 30000ms（默认值），扩窗需求对**内联写网关**无效。

### 1.2 影响范围

- `session/server.py::_start_inline_gateway`（无外部 `EUREKA_GATEWAY_WRITE_URL` 时的内联网关路径）。
- 下游：W12 隔离实例依赖 `EUREKA_LEASE_TTL_MS` 扩窗；W13 报告。
- 不涉及 `event/lease.py` 默认值、`event/gateway.py` 语义、`public/**`、桥。

### 1.3 根因分析

1. `session/server.py:40-47` `_start_inline_gateway(db_path, token)` 调用
   `WriteGateway(path, token=token)`，**未传 `lease_ttl_ms`**。
2. `event/gateway.py:194` `WriteGateway.__init__(..., lease_ttl_ms: int = DEFAULT_LEASE_TTL_MS)`
   → `LeaseStore(store, ttl_ms=lease_ttl_ms, ...)`（`:216`）。
3. 因 `GatewayEventPort.acquire`（`session/event_port.py:267-273`）不把客户端 ttl 传到网关，
   **网关侧 LeaseStore 的 TTL 是唯一生效口径**；缺参即恒为 `DEFAULT_LEASE_TTL_MS = 30000`
   （`event/lease.py:35`）。
4. `session/server.py:88` 的 `AepController(..., lease_ttl_ms=config.lease_ttl_ms)` 虽已正确，
   但 acquire 经网关后 TTL 由网关决定，故该正确传参不足以覆盖内联网关路径。

## 第二章：修复方案

**最小 additive 接线**（不改默认、不改语义）：

- `_start_inline_gateway(db_path, token, lease_ttl_ms)`；
- `WriteGateway(path, token=token, lease_ttl_ms=lease_ttl_ms)`；
- `build_runtime` 调用处传 `config.lease_ttl_ms`。

### 替代方案与否决

- 改 `DEFAULT_LEASE_TTL_MS`：否决（改默认值，超出授权面）。
- 让 `GatewayEventPort.acquire` 透传 ttl：否决（改网关语义 / 契约面，超出授权面）。
- 内联网关自行读 env：否决（绕过 `ExecConfig` 单一配置入口，形成第二真相源）。

### 风险评估

默认 env 未设时 `config.lease_ttl_ms = 30000`，与改前逐字等价；显式传值与默认值相同，
无行为差。fencing / 持有冲突 / 过期语义均未触碰。

## 第三章：实现步骤

- [x] 1. `session/server.py` `_start_inline_gateway` 增加 `lease_ttl_ms` 形参并传入 `WriteGateway`。
- [x] 2. `build_runtime` 调用处传 `config.lease_ttl_ms`。
- [x] 3. 红先证（RED）→ 修复 → 绿（GREEN）。
- [x] 4. 既有测试回归（gateway / lease reclaim / fencing / capacity）。
- [x] 5. 隔离实例双口径（默认 30000 / 180000）真机验证。

## 第四章：预期效果

- **验证方式**：`aep_lease.expires_at_ms - acquired_at_ms` 在默认 env 下 = 30000，
  在 `EUREKA_LEASE_TTL_MS=180000` 下 = 180000；TTL=180000 时 busy 会话 35s 后不出现
  `lease_expired` 回收。
- **回滚方案**：单文件两处回退（形参与 `WriteGateway` 调用；`build_runtime` 传参）。

## 结果

- 红先证：`test_reports/r17/arms/lease_wire/redfirst/extended.json`
  （env=180000 / config=180000 而 `aep_lease` span=30000），F40 适配器 exit 1；
  同批 `default` 用例 PASS（对照，非器械恒假）。
- 绿证：`test_reports/r17/arms/lease_wire/green/extended.json`（span=180000），适配器 exit 0。
- 回归（均经 F40 适配器）：`event/test_gateway.py` 17 passed；`session/test_tx6_fencing.py`
  1 passed；`session/test_r15_e12_lease_reclaim.py` 8 passed；`aep/test_capacity.py`
  8 passed（合计 34 passed / 0 failed，未放宽断言）。
- 隔离实例：不设 env → span=30000，busy ~33s 后 `idle` + 1 条 `lease_expired`（基线）；
  `EUREKA_LEASE_TTL_MS=180000` → span=180000，busy ~33s 后仍 `busy` 且 0 条 `lease_expired`。
  自起实例按自身 PID 树 `taskkill /T` 清理，无残留；未触碰共享核/桥。
- fencing 语义未变：`lease.py` / `gateway.py` 零改动 + fencing/reclaim 回归全绿。
- 详细报告：`test_reports/r17/arms/lease_wire/REPORT.md`。
