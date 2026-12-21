# 叶-2：桥的核地址解析 / fail-closed / 8770 争抢审计

> 只读审计。对象：`u0_http_bridge.py`（468KB）、`u0_kernel_adapter.py`（215KB）、`u0_capacity_params.py`、`test_f37_bridge_liveness.py` 及相关件。
> 纪律：未 kill / 未改码 / 未写 `modules/`；只读探测无长循环；结论均标证据等级。

## 三值状态

- **核地址解析优先级链：已闭合**（代码级完整，file:line 可证）。
- **lease 校验强度 / fail-closed / 8770 争抢 / 核死降级：已闭合**（代码级）。
- **本机具体栈为何锚到 `23336`、`37080` 与 sidecar `19076` 差异成因、`8823↔23336` 关系：当前不可判定**（需运行期 env / 进程表 / 端口转发取证，超出只读代码审计）。
- 整体：**代码结构层 PASS（结论已坐实）；具体实例归因 UNDECIDABLE**。

---

## 一、核地址解析优先级链（含伪代码 + file:line）

桥**自身不解析核地址**——它在模块加载时 `from . import u0_kernel_adapter as _kernel_cfg`（`u0_http_bridge.py:98`），此后只读 `_kernel_cfg.KERNEL_BASE_URL`（`u0_http_bridge.py:7347, 9203-9204`）。解析全部发生在 `u0_kernel_adapter`，入口是模块级 `KERNEL_BASE_URL: str = _resolve_initial_kernel_base()`（`u0_kernel_adapter.py:572`）。

### 1.1 完整优先级链【已证实 file:line】

`_resolve_initial_kernel_base()`（`u0_kernel_adapter.py:541-569`）：

```
def _resolve_initial_kernel_base():
    if backend == "prokaryon":                       # 541-551
        base = EUREKA_KERNEL_BASE_URL or ""          # 548-551
        _KERNEL_BASE_SOURCE = "explicit" if base else "absent"
        return base                                  # 无 lease/无 canonical 回落
    if EUREKA_SELF_ITERATION == "1":                 # 552-563
        _KERNEL_BASE_SOURCE = "canonical"
        if EUREKA_KERNEL_BASE_URL: return it          # 554-556（显式优先）
        return "http://127.0.0.1:" + (4096+offset)    # 558-563（自迭代族）
    port, source = resolve_shared_kernel_endpoint()  # 564
    _KERNEL_BASE_SOURCE = source
    if port: return "http://127.0.0.1:"+port          # 566-567
    return "http://127.0.0.1:4096"                    # 568-569（absent 仍锚 canonical 地址）
```

`resolve_shared_kernel_endpoint()`（`u0_kernel_adapter.py:501-534`）——shared（opencode）分支顺序：

1. **strict（prokaryon）**：仅认 `EUREKA_KERNEL_BASE_URL`，且 `_sync_base_health_ok`（5.0s 超时）须 2xx，否则 `(None,"absent")`（511-520）。**禁 lease / 禁 4096**。
2. **lease**：`lease_kernel_port()` 非空 **且** `_sync_health_ok(lease_port)` 2xx → `(port,"lease")`（521-523）。
3. **显式 env**：`EUREKA_KERNEL_BASE_URL` 的端口 + `_sync_health_ok` → `(port,"canonical")`（524-531，**source 标签写错**，见 P2-1）。
4. **canonical 兜底**：`_sync_health_ok(4096)` → `(4096,"canonical")`（532-533）。
5. **absent**：全败 → `(None,"absent")`（534），上层再回落到 `http://127.0.0.1:4096` 死地址（568-569）。

`lease_kernel_port()`（`u0_kernel_adapter.py:477-488`）：`state=="ready"` ∧ `actualPort` 为正 int ∧ `_pid_alive(pid)` 三项通过即返回端口（**健康由调用方** `_sync_health_ok` 补做）。

**`runtime_ports*.json` 是否读？** shared 路径**不读**（`_runtime_kernel_port()` 仅 self-iteration 读 `EUREKA_RUNTIME_PORTS_FILE`，`u0_kernel_adapter.py:808-816`）；canonical 4096 为兜底。已证实（模块注释 `u0_http_bridge.py:73-74`、`u0_kernel_adapter.py:164-165, 804`）。

### 1.2 哪个分支会命中陈旧 lease 而不报错【已证实 + 条件】

`lease_kernel_port` 只校验 `state=="ready"` + `actualPort` + **pid 活**，**不校验 `asOf` 时效、不校验 pid 是否端口 owner**（477-488）。因此命中陈旧 lease 且静默采用的**唯一条件**是：
- 陈旧 lease 的 `pid` **恰好被另一进程复用**（`psutil.pid_exists` 返回 True，463-474 不查 PID 归属），**且**
- 该 `actualPort` 的 `/api/health` 在 1.5s 内 2xx（`_sync_health_ok`，491-498）。

此时返回 `(陈旧port, "lease")`，**不报错**。若 pid 已死（本仓已知事实 `kernel_instance.json` pid=33776），则 `lease_kernel_port` 返回 None → 落 canonical 探测（不命中的保护成立）。**【推断：当前陈旧 lease 因 pid 死而被拦下】**

---

## 二、lease 校验强度（缺失点）

| 校验项 | 桥/适配层消费方 `lease_kernel_port` | guardian 生产方 `lease_is_valid` |
|---|---|---|
| `kind=="kernel_lease"` | ✅ `read_kernel_lease:458` | ✅ `kernel_guardian.py:1228` |
| `state=="ready"` | ✅ `:480` | ✅ `:1228` |
| `actualPort` 正 int | ✅ `:484` | ✅ `:1232` |
| 端口在 canonical 段内 | ❌ | ✅ `:1234-1235` |
| **pid 存活** | ✅ `_pid_alive:463-474` | ✅ `pid_alive_fn:1236` |
| **pid == 端口 owner** | ❌ | ✅ `:1240-1247` |
| **`asOf` 时效 / TTL** | ❌ | ❌（也无 TTL，但有 health 兜底） |
| **端口健康** | 由调用方 `_sync_health_ok` 补 | ✅ `health_fn:1248` |
| PID 复用防护 | ❌（仅 `pid_exists`） | 部分（owner 一致性） |

**结论【已证实 file:line】**：消费方校验强度显著低于生产方；`asOf` 在前后两侧**均未做时效判定**，陈旧判定完全依赖 pid 存活 + 单点健康探测。`read_kernel_lease`（451-460）只校验 `kind`，无签名/时效。

---

## 三、探针语义与 kernelChannel 置位

### 3.1 探什么 / 超时【已证实 file:line】
- 健康端点 = **`GET /api/health` 2xx**（`_sync_health_ok:491-498`、`_probe_kernel_port:847-875`）。
- 超时：`_sync_health_ok(timeout_s=1.5)`（默认 **1.5s**，`:491`）；`_sync_base_health_ok` 用 `_BACKEND_HEALTH_PROBE_TIMEOUT_S`=**5.0s**（`:190`，注释 `:189` 记「核 /api/health 实测 ≈2.03s，1.5s 必超时 → 5.0s」）；重锚探测 `REANCHOR_PROBE_TIMEOUT_S`=0.5s（`:645` 邻域 / `847-875`）。
- 身份探测 `_probe_backend_identity`：`/healthz` → `/api/health`，各 5.0s（`:334-379`）。

### 3.2 `kernelChannel` 如何置位【已证实 file:line】
- 初值 `unknown`（`KERNEL_CHANNEL_STATE:654-659`）。
- **置 up**：`mark_kernel_channel_up()`（`:672-675`，仅当非 up 时写，热路径不换 dict）——调用点两条：任意核请求 2xx（`_request_json:1293`）、SSE 建连成功（`connect_event_stream:2196`）。
- **置 down**：仅 `_channel_state("down")` 两处——strict 不重锚（`:917`）、**重锚失败**（`:961`）。
- **无周期性轮询**：没有任何线程定时探核更新该状态；down 也无 TTL 过期（一直保持到下一次 up）。

⇒ `kernelChannel` 是**反应式缓存**：一次成功=up，直到「某次 HTTPError 走过重锚且重锚失败」才 down。**半死（accept 停摆→读超时）路径根本不进入 down（见 §四）**。

---

## 四、fail-closed / TTL 缓存 / 假绿机制

### 4.1 错误映射【已证实 file:line】
`error_status()`（`u0_http_bridge.py:3409-3428`）：`ValueError`→400；`EUREKA_CAPABILITY_MISSING`→501；`http_status==501`→501；`KernelTimeoutError`→**504**；`KernelConnectionError/PermissionReplyError/QuestionReplyError/SubagentSpawnError`→**502**；其余→500。`_send_error`（`:6007-6008`）、`_dispatch` 兜底（`:6048-6051`）。

### 4.2 失败缓存 / TTL【已证实 file:line】
- 健康缓存 `_BACKEND_HEALTH` TTL = `_BACKEND_HEALTH_TTL_S`=**5.0s**（`:188, 263-277`）——**仅 strict backend 与 healthz refresh 使用**。
- opencode 通道的 `/healthz.kernelChannel` **不经此缓存**：直接读 `KERNEL_CHANNEL_STATE`（`:415-416` + `:7340-7348`），`refresh=False`，**不主动重探**。
- 因此「失败结果缓存」在 opencode 主路径上**不存在**——失败只体现在 channel 状态位，且该位不主动刷新。

### 4.3 核死 / 半死时表现：fail-open 假绿【已证实 file:line + 推断】
- **连接被拒（connect error）**：`_request_json` 捕 `httpx.HTTPError` → 先 `reanchor_kernel_base`（`:1261-1264`）→ 重锚失败置 down（`:961`）→ 最终 502。**此路径 fail-closed。**
- **半死 accept 停摆（读超时）**：`httpx.TimeoutException` → **直接** `raise KernelTimeoutError`（`:1259-1260`），**不 reanchor、不置 down、不探测**。⇒ channel 保持 `up`（旧值），healthz 仍绿。**【推断：本机知情的半死形态即此路径 → fail-open 假绿，必然】**
- **healthz 是否能暴露核不可用**：`kernelChannel` 是陈旧缓存（见上）；`bridgeCounters` 全部是**客户端↔桥**连接/槽位计数（`_BridgeServerMetrics` `:8347-8373`，`snapshot:8628-8680`），**不含核调用成功/失败计数**；唯一核相邻信号是 `terminalPump*`（`terminalPumpConnects/Reconnects/GaveUp`，`:8672-8674`）——仅当原生泵真正尝试连接核才非 0。⇒ **counters 全 0 而 kernelChannel 陈旧 up = 假绿**。

---

## 五、8770 绑定与争抢

【已证实 file:line】
- **可配非硬编码**：`BRIDGE_PORT = _env_int("EUREKA_BRIDGE_PORT", 8770)`（`u0_http_bridge.py:3039`）；`create_bridge_server` 亦读 env（`:9126`）；`_serve` 侧 `:3743`。
- **无 SO_REUSEADDR 静默抢占**：`allow_reuse_address = False`（`:8859`）；Windows 追加 `SO_EXCLUSIVEADDRUSE`（`server_bind:8861-8871`）→ 独占该口、不再静默劫持（注释 `:8851-8858` 实证）。
- **单例/顺延语义** `_bind_server_with_scan`（`:9053-9107`）：
  - `EUREKA_BRIDGE_BIND_MODE=strict`（`_strict_bind_enabled:9044-9050`）→ 期望口被占即 **fail-fast `OSError`**，禁扫描（`:9074-9085`）。
  - 非 strict → 自期望口起 `+1` 顺序探测至 `BRIDGE_SCAN_LIMIT`=20（`BRIDGE_SCAN_LIMIT:3043`，`:9086-9103`）；耗尽 → fail-loud（`:9104-9107`）。
  - 错口自杀哨（双保险）：`enforce_strict_bound_port`（`:9287-9301`，`run_bridge:9311`）。
- **两栈同时启动**：
  - 都 strict → 后者 `OSError` 退出（不覆盖、不双绑）。
  - 有一方非 strict → 后者顺延到 8771（实证日志 `data/logs/bridge.log:40121-40122`「期望口 8770 被占，顺延至 8771」）；**无双绑**（独占口），但会**写错口 sidecar**（见 §七）。

---

## 六、核死无再探 / 无降级 / 无告警

【已证实 file:line + 缺口】
- **无周期性核 liveness 检查**：桥内唯一周期线程是 `_sidecar_kernel_reconciler`（60s，`:9240-9265`），只比对 `KERNEL_BASE_URL == sidecar.kernelBaseUrl`，**不探核死活**。适配层无定时探核线程。
- **再探仅反应式**：SSE 建连失败（`connect_event_stream:2173-2186`）、普通请求连接失败（`_request_json:1261-1270`）触发 `reanchor_kernel_base`（`:895-964`，节流 `REANCHOR_THROTTLE_S`、预算 3s、候选 lease→4096）。**超时路径不触发**（见 §四）。
- **原生泵有界重连但无降级/告警**：`_NativeTerminalPump`（`:5248+`）带 backoff（1→30s，`:5280-5282`），计 `terminalPumpReconnects/GaveUp`，但**不更新 `KERNEL_CHANNEL_STATE`、不产生降级告警**。
- **`test_f37_bridge_liveness.py` 钉的什么**：D1 SSE 帧停滞（`:219/245/262/278`）、D2 有界完成轮询（`:347-449`）、D3 b7 pid/mtime 陈旧（`:533-578`）、D4 遗留 tick 归档（`:625-679`）。**均不覆盖「核进程死 / accept 停摆」场景**——即核心降级行为**无测试钉死**。

---

## 七、kernelBaseUrl 覆盖写竞争

【已证实 file:line + 实证】
- **写点**：`write_bridge_instance_sidecar()`（`u0_http_bridge.py:9174-9225`）原子写（tmp→`os.replace`，`:9212-9214`），`kernelBaseUrl` 取写时 `KERNEL_BASE_URL`（`:9203-9204`）。
- **默认路径共享**：`resolve_sidecar_path()` 缺省 = `<模块0>/data/logs/bridge_instance.json`（`:9165-9171`），**除非各栈注入 `EUREKA_BRIDGE_SIDECAR_PATH`/`EUREKA_BRIDGE_LOG_DIR`**。
- **无实例锁、后写覆盖**：写入无跨进程锁/无按 instanceTag 合并；**后启动者覆盖前者**。`_sidecar_kernel_reconciler` 在锚漂移时**再次整文件重写**（`:9259-9263`）。
- **独立看护钉回共享路径**：`u0_bridge_standalone` 强制 sidecar 回 dev-default 绝对路径（`u0_bridge_standalone.py:21-25`），与栈内桥可能同写。
- **实证不一致**：现 `bridge_instance.json` 记 `pid=19076, bridgePort=8770, kernelBaseUrl=http://127.0.0.1:23336, asOf=2026-11-19T07:16`（`data/logs/bridge_instance.json:5-14`），而本机桥实际 PID=**37080**（已知事实）⇒ **sidecar 已非当前桥**，即覆盖/陈旧竞争的直接证据。**【已证实：文件与已知进程不符】**
- **lease 侧**：`kernel_instance.json` 单写方 = guardian（`kernel_guardian.py:9, 60`），比 sidecar 更像单写主，但 guardian 停则 lease 陈旧残留（现 `pid=33776 / asOf=2026-11-17`）。

---

## 八、502 映射与 2s 白付

【已证实 file:line + 推断】
- **异常类**：`exceptions.py:10-56`（`KernelConnectionError:KernelTimeoutError:PermissionReplyError:QuestionReplyError:SubagentSpawnError`）。`http_status` 由 `_request_json` 挂载（`u0_kernel_adapter.py:1280`），桥 `error_status` 映射 502/504/501（`:3409-3428`）。
- **SSE 建连失败绕过映射**：`_sse_flow` 捕异常后**硬编码 500**（`u0_http_bridge.py:7958-7966`），未走 `error_status`（本应 502/504）——客户端无法按网关语义重试。**已证实**。
- **2s 白付来源**：核 `/api/health` 实测 ~2.03s（`u0_kernel_adapter.py:189` 注释），而 `_sync_health_ok` 默认 **1.5s**（`:491`）用于 `resolve_shared_kernel_endpoint`（`:522,530,532`）与 healthz refresh（`:419`）⇒ **每次探测白付 1.5s 且恒判不健康/超时**，形成「健康端点白付 + 误 down」。strict/身份探测已改 5.0s，**opencode 主路径仍是 1.5s**。
- **counters 全 0 假绿**：`_BridgeServerMetrics.snapshot()`（`:8628-8680`）只统计桥自身连接/槽位/SSE 写/泵计数；**无核调用成败计数**；泵未连接时 `terminalPump*` 也全 0 ⇒ 与陈旧 `kernelChannel=up` 组合即「假绿」（见 §四）。

---

## 九、根因级结构缺陷清单（P0/P1/P2 + file:line + 为什么必然）

| 级别 | 缺陷 | file:line | 为什么必然 |
|---|---|---|---|
| **P0-1** | `/healthz.kernelChannel` 仅读缓存状态，无主动探核、无 TTL 过期 | `u0_http_bridge.py:7340-7348`；`u0_kernel_adapter.py:415-416, 654-675` | 无请求时没有任何代码把 `up` 改 `down` ⇒ 核半死仍恒绿（必然假绿） |
| **P0-2** | 半死 accept 停摆 → 读超时分支 `KernelTimeoutError` **不 reanchor、不置 down** | `u0_kernel_adapter.py:1259-1260`（对比 `:1261-1270`） | timeout 与 connect-error 分支物理分离，超时直接 raise ⇒ 半死永不触发降级（必然） |
| **P0-3** | 健康探测默认 `1.5s` < 实测 `/api/health ~2.03s` ⇒ 恒超时 | `u0_kernel_adapter.py:491, 189, 522/530/532, 419` | 1.5 < 2.03，探测必然超时 ⇒ 白付 + 误判不健康（必然） |
| **P1-1** | lease 消费仅 `state+pid_exists`，无 `asOf`/TTL/PID 复用防护 | `u0_kernel_adapter.py:477-488, 463-474` | PID 复用 + 健康碰巧 2xx 即静默采用陈旧 lease（必然可发生） |
| **P1-2** | sidecar 默认共享路径、无实例锁，后写覆盖 | `u0_http_bridge.py:9165-9171, 9174-9225, 9259-9263`；`u0_bridge_standalone.py:21-25` | 两栈同写一文件且后写赢 ⇒ `kernelBaseUrl/pid/port` 互相覆盖（实证 pid 不符，必然） |
| **P1-3** | SSE 建连失败硬编码 500，绕过 `error_status` 502/504 | `u0_http_bridge.py:7958-7966` | 与网关语义不一致 ⇒ 客户端无法按 502 重试（代码路径必然） |
| **P1-4** | 无周期核 liveness / 降级 / 告警；原生泵重连不更新 channel 不告警 | `u0_http_bridge.py:9240-9265`；`:5248+, 8672-8674` | 降级只可能由请求被动触发，静默期无任何观测（必然） |
| **P2-1** | 显式 env 分支 source 误标 `"canonical"` | `u0_kernel_adapter.py:524-531` | 标签与实际来源不符，误导诊断（代码固定） |
| **P2-2** | absent 时仍锚 `canonical:4096` 地址继续用 | `u0_kernel_adapter.py:568-569` | 无活口时仍给死地址，只靠 channel 状态呈现（兜底风险） |
| **P2-3** | 活性测试未覆盖核死 / accept 停摆 | `test_f37_bridge_liveness.py`（D1–D4，`:219-679`） | 核心降级无测试钉死，回归无保护 |
| **P2-4** | 非 strict 多栈静默顺延占 8771 并写错口 sidecar | `u0_http_bridge.py:9096-9103`（日志 `bridge.log:40121-40122`） | 非严格模式无 fail-fast ⇒ 孤儿/错口 sidecar（必然） |

---

## 十、未闭合 / 当前不可判定

1. **本机栈为何锚到 `http://127.0.0.1:23336`**：代码链给出的是 lease→显式→4096；23336 不在 4096/谱 offset 常见值内，最可能来自运行期 `EUREKA_KERNEL_BASE_URL`。**当前不可判定**——只读审计未读取进程 env。
2. **`kernelBaseUrl=23336` 与核 10508 内联网关 `8823` 的关系**：是否端口转发/代理映射，超出代码，**当前不可判定**。
3. **`bridge_instance.json` pid=19076 与桥 PID=37080 的差异成因**：是「被后启动栈覆盖」还是「另有桥实例」——需要进程表 + sidecar 写者时间线，**当前不可判定**（已证实二者不符，机制指向 §七）。
4. **2.03s 健康延迟是否已在运行期被 5.0s 覆盖**：`_BACKEND_HEALTH_PROBE_TIMEOUT_S` 默认 5.0，但 `_sync_health_ok` 仍 1.5；是否被 env 覆盖需运行期确认，**当前不可判定**。
