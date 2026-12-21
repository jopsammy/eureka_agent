# leafB · 独立核验报告（只读）

- 核验对象：`.trae/documents/20261120_模块0_核健康检查延迟与桥探针失配.md`
- 核验窗口：2026-11-20 19:02:04 – 19:13（本机）
- 核验者：leafB（独立核验叶，未参与该文档撰写/修复）
- 声明：全程只读。未改代码、未重启/未杀任何进程、未动 `public/`、未启停共享核/桥。
  （19:05 前后观测到的桥连接被 reset，事后对照文档 §6.3 确认是**该文档执行叶受控 Stop-Process 24224**，非本叶行为，亦非桥缺陷。）
- 关键前提：核验期间文档被并发改写（183 行 → 274 行，新增 §六「实际结果」）。本报告同时区分
  「§一–§五 原始诊断断言」与「§六 追加的执行记录」。§一–§五 行号未变。
- 本文档是**独立取证**，不复用文档自述；下表每条均给出本叶自己的命令/读数。

---

## 一、断言 × 判定（6 组）

### 组 1 · §1.1 五行观测

| # | 文档断言 | 判定 | 独立证据 |
|---|---|---|---|
| 1 | `POST :8770/api/session {}` → **502**，body 为「显式 base 不健康…backend_state=down, fail-closed」 | **当时属实 / 现语义已变** | 18:22 源证据 `blocked_evidence.json.prereq_snapshot.forward_probe` 逐字含该文案（属实）。但 19:04 我实测同为 502，body 却是「核返回错误状态 POST /session: HTTP 400 {agent 缺失}」——**502 状态可复现，归因不可复现**（见组 6 与 §三-5） |
| 2 | `GET :8770/api/event` → **500**（同源） | **当时属实 / 现不可复现** | 18:19 `bridge_kernel_outage.json` 与 18:22 `blocked_evidence.json` 均记录 500 + 同一 fail-closed 文案。19:04 我实测为 SSE 长连接（86 s 后被 §6.3 的受控杀进程 reset），不是 500 |
| 3 | `/healthz`：`kernelChannel="unknown"`、`kernelCheckedAtMs=0`（从未成功探测） | **不属实** | 该文档自己引用的两份证据都写 `kernelChannel:"up"`、`checkedAt=1795156524485`（=11-20 14:35:24）：`bridge_kernel_outage.json`（18:19，桥 23188）、`blocked_evidence.json`（18:22）。我 19:04 实测（桥 24224）亦为 `up` + `1795172348571`。文档 §1.6 第 4 行自己也写「陈旧 ≈3.8 h」——与「0 / 从未成功」自相矛盾 |
| 4 | 核直连 `:23336/api/health` → 200，`ready=true`、`role=executor`、`pid=10508` | **属实** | 6 次实测全部 200，`ready=true`、`role=executor`、`pid=10508`、`instance_id=inst-10508`、`uptime_ms≈90.26e6` |
| 5 | 连续 6 次计时 `2083/2037/2045/2045/2048/2027 ms`（≈2.03 s 稳定） | **属实** | 我 6 次：**2074.9 / 2049.8 / 2022.4 / 2022.5 / 2039.1 / 2028.9 ms**（均值 2039.6）。文档的「≈2.03 s 稳定」成立 |

### 组 2 · §1.3 三个环节

| 断言 | 判定 | 独立证据 |
|---|---|---|
| ① 慢端点位置 = `session/execution.py:1308 healthz()` | **行号属实，归属不属实** | `execution.py` 第 1308 行确为 `def healthz(self)`。但 `:23336` 的 `/api/health` 由 **`router.py:1180 RouterService.healthz()`** 服务（`http_api.py:354/556/572` → `app.service.healthz()`；`server.py:89` 把 `RouterService` 注入 `app.service`）。`execution.py:1308` 是 **shard 进程（2926）** 的 healthz（`shard_worker.py:91`）。**响应形状即可证伪**：23336 的 body **无 `model` 键、counters 无 `model_*`、有 `scale_events_total` 与 `healthy`**，与 `execution.healthz` 返回结构（有 `model`、有 `model_calls_total`、无 `scale_events_total`）不同；我实测 2926 的 body 正是后者 |
| ② `_BACKEND_HEALTH_PROBE_TIMEOUT_S` 在 `u0_kernel_adapter.py`、env=`EUREKA_KERNEL_BACKEND_PROBE_TIMEOUT_S`、默认 `"1.5"` | **名/位置/env 属实；默认值不属实** | 常量在 **第 190 行**，env 名逐字一致。但当前值为 **`"5.0"`**，且第 189 行新增注释「2026-11-20：核 /api/health 实测 ≈2.03s，1.5s 必超时 → 5.0s（见本文档）」。即**方案 A 已落地**（与追加的 §6.1 diff、sha 前/后一致）。`git status` 显示该文件与文档均 `??`（未被版本库跟踪），无法用 VCS 复核 1.5→5.0 的时点 |
| ③ `_ensure_strict_ready()` / `_async_base_health_ok()` 确有「超时→down→fail-closed→缓存」 | **属实** | 读码：`_ensure_strict_ready`（1006-1035）：`_health_cached()` 返回 `False` → 直接 `raise KernelConnectionError`；否则 `_async_base_health_ok()`（994-1003，`httpx` 短超时探测 2xx，异常→False）→ `_set_backend_health(base, ok)`；`ok=False` → 再 `raise`。缓存由 `_health_cached`（263-271，TTL=`_BACKEND_HEALTH_TTL_S`=5.0 s）实现。桥侧 `error_status`（`u0_http_bridge.py:3409-3428`）把 `KernelConnectionError` 映射 **502**。行为链与文档描述一致 |

### 组 3 · §1.3「桥重启不能修好」与监督链

| 断言 | 判定 | 独立证据 |
|---|---|---|
| 桥由 `start_dev.py --no-kill` 监督、子进程用默认 env、手工改 env 重启会被覆盖 | **机制属实** | `start_dev.py` 确有桥监督/侧车/`bridge_health_ok` 逻辑；实测桥 24224 父进程=24292（`start_dev.py --no-kill`），24224 被杀后由监督循环拉起（§6.3）。默认 env 覆盖的机制成立 |
| 监督者 PID = 24292；`/healthz.pid` 指向 **39480**（父 24292） | **具体 PID 已不属实/当前不可判定** | 现在：24292 仍活（start 11-19 17:58:35）但**无桥子进程**；39480 **不存在**；8770 当前桥=**19800**，父=**27316**（`start_dev.py --no-kill --legacy-kernel --foreground`，start 11-20 13:00:47）。另观测到桥 pid 序列 23188(18:19)→24224(18:59)→19800(19:06)。「18:40 时是 39480」无独立证据，故只判「当前不可判定」 |
| `/healthz.pid` 文件 | **不存在** | 全仓 `**/healthz.pid` 无匹配；文档所指应是 `/healthz` 响应中的 `data.pid`。建议文档统一措辞 |

### 组 4 · §1.4 四条已排除假设

| 断言 | 判定 | 独立证据 |
|---|---|---|
| `/settings` 2–6 ms、`/telemetry` 2–21 ms；只有健康端点慢 | **基本属实** | `/settings` 3 次：**2.1 / 2.3 / 23.5 ms**（有一条 23.5 越出「2–6」区间）；`/telemetry`：**2.9 / 2.7 / 2.1 ms**。另 `/aep/scale-events` 2.4 ms、`GET /session` 3.0 ms —— 非网关路径确为 ms 级 |
| `truth_eureka.db` 6.01 MB、`event` 表 3,049 行、`count(*)` 0 ms | **属实（口径需注明）** | 6,012,928 B（=6.01 MB 十进制 / 5.73 MiB）；`count(*)=3049`，耗时 **1.43 ms**（「0 ms」为取整） |
| `aep/pool.py:33` 是 ctypes `OpenProcess`+`GetProcessMemoryInfo`，非 WMI/子进程 | **属实** | `pool.py:33 def read_rss_bytes`，40-66 行 `import ctypes`、`kernel32.OpenProcess`、`psapi.GetProcessMemoryInfo` |
| 桥代码本身无缺陷（路由/转发写错） | **部分属实；作为「排除桥侧」不充分** | 未发现路由写错。但 `error_status` 把核 4xx 一律并成 502（`u0_http_bridge.py:3426`），使「502」**无法区分 down 与 400**——文档 §6.4 已自认。此点不构成路由缺陷，但**构成判据缺陷**（详见 §三-5） |
| canonical 4096 本来就没起；prokaryon 模式禁止回落 4096 | **属实** | 4096 无监听（`Get-NetTCPConnection -LocalPort 4096` 空；直连 refused）。但注意：**现桥 19800 已指向 4096**（`kernelBaseUrl=4096`、`backend=opencode`、`strict=false`），即当前 8770 不是 prokaryon 通道 |

### 组 5 · §1.6 时间线

| 时点/断言 | 判定 | 独立证据 |
|---|---|---|
| 11-19 17:57 核进程（pid 10508, 23336）启动 | **属实** | `CreationDate=1795082267172` → **2026-11-19 17:57:47**；`uptime_ms` 与之一致 |
| 11-20 14:29–14:32 WP-2.2 五案真实注入 + 核侧 needle 命中 | **属实（区间应为 14:30–14:32）** | `ledger.jsonl`：W22-C1 14:30:14、C2 14:30:57、C3 14:31:26、C4 14:31:55、C5 14:32:37，全 `adapter_status=PASS / case_verdict=PASS`，`action_observed=true`、`injection_ring=true`、`provider_model_ok=true`；文件 mtime 14:36:10。首案在 14:30 而非 14:29（injection_id 含 142958） |
| 18:17 首次 502 | **属实** | `blocked_evidence.json` 引用 `evidence/regress76/run-20261120T181731Z/`；`bridge_kernel_outage.json` 生成 18:19:22 |
| 18:22 `kernelCheckedAtMs` 陈旧 ≈3.8 h | **属实** | `kernelCheckedAge_ms=13,644,379` = **3.79 h**；`kernelCheckedAtMs=1795156524485`=14:35:24 |
| 18:40 直连 `/api/health` ≈2.03 s（稳定 6 次） | **属实** | 见组 1-5 |

### 组 6 · §2.1 与 §五 可复算

| 断言 | 判定 | 独立证据 |
|---|---|---|
| 方案 A 位置/常量名/改法准确 | **属实（但已执行，非待执行）** | 第 190 行常量名、env、`_env_float` 形式与 §2.1 逐字一致；diff 已按 §6.1 应用，值=5.0。文档 §三仍写「待人类批准后执行」，与工作树/§6.1 冲突 |
| §五 命令可直接跑通 | **属实** | 原样执行文档那条 `python -c` 计时命令，得到 **2087 / 2026 / 2025 / 2020 / 2034 ms**，无语法/连接错误 |

---

## 二、独立定责：那 2 秒到底是什么

**结论：2 s 不是「健康端点自身退化」，而是「同步访问一个已死的本地依赖」的失败连接耗时；具体是内核进程内的内联事件网关 `127.0.0.1:8823` 不再服务。**

证据链（全部为本叶实测，19:0x）：

1. `router.healthz()` 第 1183 行同步调 `self.port.counters()`；`GatewayEventPort.counters()`（`event_port.py:336-341`）→ `_get("/internal/counters")` → 打 `self.base_url`。
2. 该 base_url 是内核内联网关口：`netstat` 显示 **10508 监听 8823 与 23336**（`server.py` 未给 `EUREKA_GATEWAY_WRITE_URL` → 走 `_start_inline_gateway`）。
3. 直连 8823：**3/3 拒绝**，耗时 **2051.7 / 2033.0 / 2032.9 ms**（`WinError 10061`）。
4. 交叉验证「2 s 是失败连接延迟，不是超时配置」：对**完全没监听**的 4096 直连同样 **2034.1 / 2045.8 / 2029.7 ms** 拒绝。⇒ 本机任何死口 connect 约 **2.03 s** 才返回。
5. 交叉验证「只有网关腿慢」：`GET /aep/leases`（走 `port.list_leases()` → 网关）**2038.3 ms**，`409 EUREKA_SHARD_DOWN {\"message\":\"写通道不可达…\",\"details\":{\"path\":\"/internal/lease/list\"}}`；而同进程 `GET /aep/scale-events` 2.4 ms、`GET /session` 3.0 ms、`/telemetry` 2.1 ms。
6. 两个 healthz 都慢且都是同一原因：`execution.healthz`（shard 2926）亦 **2081.9 / 2050.6 / 2046.8 ms**，其 `counters` 里网关来源字段全 0，而本地 `model_calls_total=103` 正常。
7. 旁证：两处 healthz 的 `counters` 中网关来源字段全 0（`events_appended_total=0` 等），而 DB 里已有 **3049** 条事件——计数器不可能真是 0，只能是「取不到网关计数器」。

⇒ 真正的降级事件是 **内联网关在进程内死亡**（时间窗：14:35 最后一次成功探测 → 18:17 首次失败之间）；网关一死，`counters()` 每次付 2.03 s 再吞异常返回 `{}`，healthz 于是恒 2 s。

对照文档的三个候选：
- **C2 命中（调用点）**：确为 `port.counters()`，文档方向正确。
- **C2 的理由错误**：文档写「若实际 timeout 配置为 2 s，则恰好 2 s」——不成立。`GatewayEventPort.__init__` 默认 `timeout=10.0`（`event_port.py:218`），构造处取 `EUREKA_WRITE_TIMEOUT_S` 默认 `"10"`（`event_port.py:454/462`）。2 s 既不是 10 s 也不是任何配置超时，而是**连接被拒的 OS 级耗时**。因此「修 counters() 的超时」不会生效（除非把 connect 超时压到 <2 s）。
- **C1/C3 未被指向**：`pool.snapshot()` 与 `_model_status()` 不是本 2 s 的来源；23336 的 healthz 甚至**没有 `model` 键**（不是 `execution.healthz`）。

---

## 三、文档「不属实 / 站不住」清单（含行号与原文）

1. **L32（§1.1 第 3 行）**：「`kernelChannel=\"unknown\"`、`kernelCheckedAtMs=0`（从未成功探测）」——与其引用的 `bridge_kernel_outage.json`(18:19)、`blocked_evidence.json`(18:22) 直接冲突（两份均为 `up` + `1795156524485`），也与本文 L92「陈旧 ≈3.8 h」自相矛盾。**不属实**。
2. **L50（§1.3 表格 ①）**：「核健康端点耗时 … `session/execution.py:1308 healthz()`」——行号对，但**不是桥所探的端点**；23336 由 `router.py:1180` 服务。可由响应形状（无 `model`、有 `scale_events_total`/`healthy`）直接证伪。**归属不属实**。
3. **L51（§1.3 表格 ②）**：「默认 **1.5 s**」——当前源码 L190 为 `"5.0"`，方案 A 已落地。作为「现状断言」**不属实**（作为历史值，无 VCS 可证）。
4. **L56（§1.3）**：「**为什么「桥重启」不能修好**」——被其自身 §6.3/§6.4 反证：改默认值后受控重启，第一轮通道即 `up`（`checkedAt=startedAt+4.25 s`）。正确表述应是「在默认值仍为 1.5 s 时，手工改 env 重启会被监督进程以默认 env 覆盖」——机制对，结论「不能修好」错。
5. **L77（§1.5 C2）**：「若实际 timeout 配置为 2 s，则恰好 2 s 且无报错」——`timeout` 实为 10 s；2 s 是 connect-refused 延迟。**假设的理由站不住**（结论方向对）。
6. **L52（§1.3 ③）**：「结论**缓存** → 后续请求继续 502」——缓存 TTL 仅 **5 s**（`_BACKEND_HEALTH_TTL_S=5.0`）。闲置 >5 s 后每个请求都会重探并再次失败；缓存只解释 5 s 内的快速失败，不是「永久 502」的成因。**表述强度过高**。
7. **L89–L95（§1.6 推论）**：「同一进程内的健康端点从「**<1.5 s**」退化到「≈2.03 s」」→ 证据只支持「14:35 时探针能在 1.5 s 内成功」，**不支持「以前毫秒级」**。L95 的「毫秒级」在 L85 标题与 §1.4 中均无实测支撑（WP-2.2 PASS 不能测出 ms 级）。
8. **L226–L227（§6.3）**：第二轮新桥「19800 / 27316」——属实（我已独立复核）；但这也**证伪**了 L56 把监督者钉死为 24292 的叙述（现行桥属 legacy 栈）。
9. **§1.4 末行「桥代码本身无缺陷」**：作为「已排除」过强。400→502 映射（`error_status`）使「502」不能作为 down 的证据，这正是 §6.5 未闭合①的根；把它归入「已排除」与 §6.5 冲突。

---

## 四、结构性缺陷

1. **把触发阈值当根因**：标题与 §1.3 断言「根因 = 一对常量失配 + fail-closed 缓存」，但 §1.5 自承「为什么恰好 ≈2.0 s 尚未定位」。在一个关键未知（2 s 来源）未定位时给出「根因」定论，属于**结论强度 > 证据**。实测表明常量失配只是**放大器/触发器**；根因是内联网关死亡（§二）。
2. **证据链断点（决定性字段被截断）**：`bridge_kernel_outage.json` 里 23336 的 body 只存了 **400 字符**（实测 `len=400`），`counters`/`model` 全被截掉——恰好丢掉能直接定责的信号。这解释了为何文档没看见「counters 全 0」。
3. **判据不可判别**：用 `POST /api/session {}` 作为通道探针，而桥对核非 2xx 恒 502 ⇒ **健康态与 down 态都返回 502**。§4.1 的验收「返回 2xx/4xx（非 502）」在该映射下**不可能达成**；`blocked_evidence.unfreeze_condition` 同病。§6.4/§6.5 已发现，但 §1.1/§4.1 未回改，文档内部口径不统一。
4. **自证矛盾未清理**：L32（unknown/0）↔ L92（陈旧 3.8 h）↔ 两份源证据（up/14:35）；L56（重启不能修好）↔ §6.4（重启后 up）。追加 §六 后未回改 §一，读者会得到互相打架的两套事实。
5. **端点归属错位**：把 shard 的 `execution.healthz` 当成桥探针目标，导致「读码定位」看似完成、实际定位到另一进程的端点；同时也掩盖了「router 与 shard 两处 healthz 同病（同一死网关）」这一更强证据。
6. **状态字段混用**：`kernelChannel="up"`（通道快照）与 `kernel_backend.state="down"/"unknown"`（探针状态）并存且可相反（我 19:04 实测：`kernelChannel=up` 而 `kernel_backend.state=unknown`）。文档只引用其中一个，未交代二者关系。

---

## 五、可采信的部分（精确）

- **2.03 s 的稳定性与量级**：完全成立（我 6 次复现 2.02–2.07 s）。
- **非健康端点 ms 级**：`settings`/`telemetry`/`aep/scale-events`/`session` 均 2–24 ms，「只有健康端点慢」成立（更准确：**只有触网关的端点慢**）。
- **DB 数字**：6,012,928 B、`event=3049`、`count(*)≈1.4 ms` 全部吻合。
- **`pool.py:33` 为 ctypes**：属实，WMI 假设排除正确。
- **4096 未启动**：属实。
- **时间线**：17:57:47 / 14:30–14:32 / 18:17 / 18:22(3.79 h) / 18:40 全部对得上。
- **§1.3③ 的 fail-closed 行为链**：读码逐条成立（含 TTL=5 s、`error_status→502`）。
- **方案 A 的常量名/位置/env**：完全准确。
- **§五 复算命令**：可直接跑通。
- **§6.1 / §6.2 / §6.3 / §6.4 / §6.6 的执行记录**：与我独立取证逐项吻合（`checkedAt=1795172348571`、24224→19800、19800 父 27316、4096 未起、270 秒级 respawn、`POST {}` 的 400→502 机理）。这部分**可信**，且 §6.4 对 400→502 的解释是正确的。

---

## 六、复算命令（本报告用过的）

```python
# 1) 死口 connect 延迟（关键：8823 与 4096 同为 ~2.03s）
python -c "import socket,time;[ (lambda t0: (lambda s: (s.close(), print(p, round((time.perf_counter()-t0)*1000,1)))[1])(socket.create_connection(('127.0.0.1',p),timeout=6)) if True else None)(time.perf_counter()) for p in (8823,4096,23336) ]"
# 2) 网关腿 vs 非网关腿
#    GET http://127.0.0.1:23336/aep/leases      -> ~2038ms / 409 写通道不可达
#    GET http://127.0.0.1:23336/aep/scale-events-> ~2.4ms / 200
# 3) 两个 healthz 的形状差异（23336 无 model 键；2926 有）
#    GET http://127.0.0.1:23336/api/health
#    GET http://127.0.0.1:2926/healthz
# 4) 判定归属
#    grep -n "def healthz" modules/模块i_EurekaProkaryon/session/{execution,router}.py
```

---

## 七、未闭合 / 边界

- 内联网关**为何死亡**（8823 仍在 LISTENING 但不 accept）未定位——需网关侧日志/线程栈，超出只读核验面。
- 「18:40 时桥 pid=39480」无法证实（无该时刻快照，当前 39480 不存在）→ 当前不可判定。
- 文档在我核验期间仍在被改写；本报告判定对应 **19:02–19:13 的 274 行版本**（§一–§五与 183 行版一致）。
- 未创建任何会话（避免污染 4096/23336 账本）；`POST {}` 仅复现 502 语义，未产生 side effect。
