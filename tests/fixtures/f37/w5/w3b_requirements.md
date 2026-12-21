# f37 W5 · 桥接线需求单（交 W3B；W5 不修改 `u0_http_bridge.py`）

> 发起：W5（可观测 / guard / 日志 / telemetry）。接收：**W3B**（`u0_http_bridge.py` /
> `u0_governance_consumer.py` 唯一 owner，`topology.md §三`）。
> 对应任务：`tasks.md` W3B-05（healthz `b7` add-only 接线）、W3B-06（日志轮转接线）。
> 契约源：`test_reports/f37/w5/healthz.md`、`test_reports/f37/w5/trips.md`、
> `test_reports/f37/CONTRACT.md §5`。**本单不授权 W5 改桥，也不授权 W3B 改 `public/`。**

## 1. 目标

桥在不改变既有 `GET /healthz` 语义（N1 = 桥自身死活，恒 200）与热路径 O(1) 纪律的前提下：

1. 在 `healthz` body 增加 **add-only** `b7` 块（W3B-05）；
2. 把桥日志与 B7 日志改为**有界轮转、归档不删、物理分离**（W3B-06）；
3. 不写任何 B7 文件（`status/tick/outbox/trips/shard.lock` 均为 worker/桥提交器职责，
   桥只**读** `status.json`）。

## 2. R1–R5：healthz `b7` 块（W3B-05）

| # | 要求 | 判据 |
|---|---|---|
| R1 | `_handle_healthz`（当前约 `u0_http_bridge.py:2033`）在既有字段后追加 `payload["b7"]`；**不得**改既有字段/HTTP 状态；字段形状严格按 `w5/healthz.md §3`（11 字段） | JSON 双通过/双拒绝（`w5/fixtures/healthz_b7_*.json` + `test_u0_b7_guard_healthz.py`） |
| R2 | 每次请求现读 `b7/status.json`（`EUREKA_B7_DIR`，缺省 `<模块0>/data/b7`），**不缓存上一份成功应答** | 删除 status 文件后下一拍响应 `state=failed/integrity=failed/pid=0/startedAt=""`，不得回放旧值 |
| R3 | 读取上限 64 KiB；超限/损坏/缺失 ⇒ 输出 `failed` 块；**`/healthz` 仍 200**（不得 5xx） | 注入超限/坏 JSON 后 healthz 200 且块为 failed |
| R4 | 热路径纪律：**不跑 `reconcile_anchors`、不读整本账本、不跑 jsonschema**；单次 status 读 ≤5 ms 目标、healthz p99 <100 ms（A-L8-03） | 静态 grep + 压测采样（worker 满载） |
| R5 | `b7.pid` = **worker PID**（status 内值），**不得**填桥 `os.getpid()`；`queueDepth` 原样透传（0/1）；`persistentInconsistencies` / `supportedCount` 原样透传，**不解释、不重算** | 注入 status（pid=4321）→ healthz `b7.pid==4321`；计数与 status 逐字相等 |

- **禁止**桥写 `b7/status.json`（worker 单写）；**禁止**桥把 `b7` 块并入旧消费者必读字段。
- 参考读法（伪代码，非补丁）：

```python
b7_dir = os.environ.get("EUREKA_B7_DIR") or os.path.join(MODULE_DIR, "data", "b7")
block = read_capped_json(os.path.join(b7_dir, "status.json"), max_bytes=65536)
payload["b7"] = normalize_b7_block(block)  # 缺失/损坏 → failed 块（见 healthz.md §5）
```

## 3. R6–R8：日志轮转与独立日志（W3B-06）

| # | 要求 | 判据 |
|---|---|---|
| R6 | 桥日志 `bridge.log`：沿用 `_AsyncLogWriter`（`u0_http_bridge.py:3363`）异步批量落盘纪律（**请求线程零磁盘 IO**），在 **writer 线程**按批检查大小并调用 `u0_log_rotation.rotate_if_needed()`；策略 = 8 MiB / 保留 5 代 / 归档 `archive/` 不删 | 造 460 MB 级写入（沙箱小阈值等价）→ 活动 + 备份有界、归档只增、桥仍 200 |
| R7 | **B7 独立日志**：`b7.log`（W3A worker 应用日志）、`b7_guard.log`（W5 guard）、`b7_worker.log`（worker stdout/stderr）**不得**混入 `bridge.log`；桥侧如需写 B7 事件用 `u0_log_rotation.get_b7_logger(log_dir)`（`propagate=False`） | 写 B7 行 → 只出现在 `b7*.log`；`bridge.log` 无该行 |
| R8 | 禁止用「删除最旧备份」的标准 `RotatingFileHandler` 语义；**归档不删**；轮转对请求路径零阻塞（不得在 handler 线程做磁盘扫描/全量重写） | 归档清单单调不减；healthz p99 不劣化 |

- 环境：`EUREKA_BRIDGE_LOG_DIR` 已存在（现网落点），B7 日志目录 = `EUREKA_B7_LOG_DIR`
  或 `<b7_dir>/logs`；**单点定义**避免桥/worker 漂移。
- 现有 `_AsyncLogWriter` 的 drop-oldest 计数（`_dropped`）保留，不因轮转改动移除。

## 4. R9：验收（W3B 交付时随单提交）

1. `healthz` fixture **双通过 / 双拒绝**（复用 W5 语料；桥输出与 fixture 同形状）。
2. status 缺失/损坏/超限 → healthz **200** + `failed` 块（R2/R3）。
3. `b7.pid` 与 worker status pid 一致（R5）；计数逐字透传。
4. 日志轮转：有界 + 归档不删 + B7 独立（R6–R8）；`u0_log_rotation` 单测复用。
5. A-L8-03（healthz p99 <100 ms）/ B-B6（0 客户端 CPU <1%）在 P1/P2 集成窗口执行
   （**通道 B 须先过双通道闸门**，见 `checklist.md §三`）。
6. 静态 grep：桥模块内 `reconcile_anchors` 调用数为 0（C-f37-4 共用证据）。

## 5. 非目标与边界

- W5 **不**改 `u0_http_bridge.py` / `u0_governance_consumer.py`；W3B 也不改
  `u0_bridge_standalone.py` / `u0_log_rotation.py`（W5 单写）。
- 不改 `public/**`、`.anchors/**`、f37 四锚；不新增 `b7` public schema。
- 不解释 `reason_code`、不定义 `persistentInconsistencies` 计数规则（W4 所有）。
- 不做 live / 不启 dev（P0）；集成窗口由主线程统一开 SI 私面（24096/28770）。

## 6. 待 W3-0 冻结后确认的开放项（不阻塞本单主体）

1. `EUREKA_B7_DIR` 是否为协议唯一解析名（若 W3-0 另立名，以 W3-0 为准并回填本单）。
2. `status.json` 写入节拍/原子写窗口（影响 R2 的「不缓存」实现细节，不影响判据）。
3. `trips.jsonl` 轮转由 W3A worker 调用 `u0_log_rotation`（§3 契约），或由桥轻提交器统一写
   ——需 W3-0 冻结单写者，**不得双写**。

---

## 7. W5-05 接线核验差异项（2026-10-29；W5 只登记，不改桥）

> 核验方式：W5 以临时 `b7/status.json` 驱动桥 `b7_healthz_block()` 与真实 HTTP `/healthz`，
> 再用 W5-01 `validate_healthz`（消费方）回校生产者输出；日志用桥 `_b7_logger()` 与
> `_AsyncLogWriter`。**mtime/证据见 `test_reports/f37/w5/evidence/w5_05_wiring.json`。**
> 下列差异项由主线程路由 W3B；W5 未修改 `u0_http_bridge.py`。

### D1（低·线格式）`startedAt` 校验比 W5 契约宽松

- **字段/行为**：桥 `normalize_b7_status()` 用 `datetime.fromisoformat(startedAt.replace("Z","+00:00"))`
  校验，Python 接受**空格分隔**（`2026-10-29 10:00:00`）并**原样投影到 healthz 线格式**；
  W5 `healthz.md §6.6` 要求严格 ISO-8601（含 `T`），W5 语料
  `fixtures/healthz_b7_invalid_started_at.json`（空格）被判**拒绝**。
- **证据（复算）**：临时 status 写 `startedAt="2026-10-29 10:00:00"` →
  `bridge.b7_healthz_block()["startedAt"] == "2026-10-29 10:00:00"`；
  该块喂 W5 `validate_healthz` → `ValueError("startedAt 非 ISO-8601")`。
- **影响**：worker 正常写 `T...` 时无影响；异常/外部写入可产出 W5 契约拒收的线格式。
- **建议（W3B）**：与 W5 校验器同源（严格正则 + `T`），或拒绝非严格 ISO 并回落 failed 块。
  **W5 不自行放宽契约**；若 W3-0 确认允许空格形态，应由 W3-0 统一后 W5 再改契约。

### D2（中·语义显示）legacy / B7 关闭时 healthz 报 `failed` 而非 `off`

- **字段/行为**：`_handle_healthz` 无条件挂 `b7_healthz_block()`；`EUREKA_B7_ENGINE=legacy`
  或 B7 未启用且无 `status.json` 时，块为 `state=failed / integrity=failed / pid=0`。
  W5 `healthz.md §3/§4` 定义「B7 未启用」= `integrity="off"`，且 `b7` 可缺席（缺省投影 off）。
- **证据（复算）**：`EUREKA_B7_ENGINE=legacy` + 空 `EUREKA_B7_DIR` →
  `state=failed, integrity=failed, pid=0`。
- **影响**：回滚（C-f37-11 legacy）期间可观测面把「未启用」显示为「故障」；
  桥仍 200（不影响 N1），但仪表语义失真。
- **建议（W3B）**：legacy / worker host=off 且无 status 时输出 `off` 块（或省略 `b7`）；
  ldr 且应有 status 而缺失时才用 `failed`。若 W3-0 认定 legacy 也应为 failed，请回写 W5 契约。

### D3（非差异·澄清）status 可省 `supportedCount`，线格式仍 11 字段

- W3-0 `b7_protocol.STATUS_OPTIONAL_KEYS = ("supportedCount",)`；桥缺省填 `0`。
- 线格式仍含全部 11 字段，W5 校验器通过 → **不是线格式差异**；不按 D1/D2 处理。

### D4（非差异·澄清）healthz `b7` 附加 `outboxDepth` / `outboxError`

- add-only 扩展字段；W5 契约允许未知字段（消费者忽略）。核验：块喂 W5 校验器通过。
- 若未来 W4 需要把 `reason_code`/`evidence_state` 上到 healthz，**桥必须显式投影**
  （当前 `normalize_b7_status` 会丢弃 status 未知字段），届时由 W3B 与 W4 对齐后加。

### D5（协同确认·非差异）worker 宿主唯一性

- 桥默认 `EUREKA_B7_WORKER_HOST=bridge` 自行拉起；`EUREKA_B7_GUARD=1` 时桥自动让位
  （`b7_worker_host_mode()=="guard"`），由 W5 guard 拉起。两宿主互斥已核验（W3B-T7 用例 +
  W5 开关测试）；W5 guard 默认关闭。**不要同时置 `host=bridge` 与 `guard=1` 以外的双拉组合。**
- W5 侧修正：guard 拉起 worker 时注入 `EUREKA_B7_PARENT_PID=<guard pid>`（防 guard 死亡后
  worker 孤儿），已加测试 `test_g2_guard_spawn_injects_parent_pid`。
