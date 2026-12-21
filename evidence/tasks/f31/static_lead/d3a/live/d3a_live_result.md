# f31 D3-A · S2 全局配置 seed 运行期验证结果（d3a_live_result.md）

> **锚位**：f31 静态语义层 · D3-A 执行批（人类 2026-10-20 裁定 S2 + 授权凭据 seed）。
> **实例**：offset 12，tag `dev-12-d3a`（vite 5185 / cdp 9345 / api 23345；attach 共享核 4096 + 共享桥 8770）。
> **结论**：**部分通过**——S2 seed 写→消费→store→核 provider 全链成立，V8 端到端在第二跑（桥恢复后）**PASS**；**唯一未解缺口 = eureka agent 自动绑定（seed-only 为空，需产品 UI 绑定或 B2 修复）**。
> **安全**：全程未输出任何凭据值；证据只含布尔/计数/路径/模型 ID。

---

## 〇、三段交接

| 段 | 内容 |
|---|---|
| (1) 工程过程 | 端口/内存前置检查 → S2 seed 写入 → 无窗分离启动 → 就绪轮询 → V1~V5/V7 → Madoka 开关 → 模型选择（产品 UI）→ V6/V8 注入 → seed 删除断言 → 按自起 PID 树清理 → 凭据卫生扫描（含 3 处产品日志 token 就地脱敏）。 |
| (2) 交接状态 | **S2 seed 写/消费/store/核 provider = 已验证**；**agent 模型绑定 = seed-only 失败（需产品 UI 绑定或 B2 修复）**；**V8 端到端 = 已验证（第二跑，桥恢复后）**。 |
| (3) 最终结果 | V1 PASS / V2 PASS / V3 PASS / V4 PASS / V5 seed-only FAIL（UI 绑定后 PASS）/ V6 PASS / V7 PASS / **V8 PASS（第二跑）** / V9 PASS；两次实例收尾均 CLEAN，共享面仍 LISTEN。 |

---

## 一、执行时间线与关键事实

| 时刻（本地） | 事件 | 证据 |
|---|---|---|
| 16:55:48 | 领用 offset 12（登记表） | `OFFSET_REGISTRY.md` |
| 16:55:5x | seed 写入 target userData | `seed_receipt.json`（1241 B / sha256_16 `459d4c68206081b0`） |
| 16:55:58 | 实例 runtime ports 落盘（vite/cdp/api = 5185/9345/23345；**kernel 投影 4097**） | `ready.json` |
| 16:56:08 | 主进程 bootstrap 读 Redux store **超时** → eureka agent 行以 `model=""` 创建 | 实例 `app.2026-10-20.log:88` + `app-error.*`（Redux ready timeout） |
| 16:56:18 | 主进程读取并删除 seed | 实例 `app.2026-10-20.log:429` |
| 16:56:4x | 渲染层 store 就绪（seed 已应用） | `verify_ready.json` V4 |
| 17:02 | chatbox（非核）回合成功回复 `OK` | 证明 provider 凭据可用（非 eureka 路径） |
| 17:07:29 | 产品 UI 绑定模型 `deepseek:deepseek-flash` | `bind_model.json` + 实例日志 Patch payload |
| 17:07:47 | eureka 回合 `fetch failed` | 实例日志 `Eureka invocation failed` |
| 17:13–17:23 | 共享桥 8770 交替 timeout / connection refused | `incident_shared_bridge.md` |
| 17:23 | 第一跑收尾：自起 PID 树 24236 终止；三口 closed；共享面 LISTEN | `run1/cleanup.json` |
| 17:26 | 桥 `/healthz` 恢复 200（`kernelChannel=up`；uptime 16h → 未重启，属瞬时过载） | 只读探测 |
| 17:26–17:29 | **第二跑**（同 tag，无 seed；复用已持久化的 provider + UI 绑定模型）：就绪 22.6s → 注入 eureka → **assistant「OK」** | `run2_inject_v8.json` |
| 17:30 | 第二跑收尾：PID 树 16688 终止；三口 closed；共享面 LISTEN | `cleanup.json` |

---

## 二、V1~V9 逐项判定

| 判据 | 结果 | 证据（计数/结构，无凭据） |
|---|---|---|
| **V1 seed 结构** | **PASS** | `schemaVersion=1`；providers=1；`enabledWithKey=1`；models=3；target=`deepseek-flash`；`has_key=true`；`key_len=35`；baseURL present |
| **V2 seed 路径** | **PASS** | 路径 == `test_reports/instances/dev-12-d3a/userData/eureka_config_seed.json` |
| **V3 seed 消费** | **PASS** | 首启后 seed 文件不存在；主日志「配置 seed 已读取并删除（单向一次性导入）」×1 |
| **V4 store provider** | **PASS** | store：total=1 / enabled=1 / enabledWithKey=1 / enabledIds=[deepseek]；models 3；apiHost 为 provider 域名；`defaultModel=deepseek:deepseek-flash` |
| **V5 agent 模型** | **seed-only FAIL**；UI 绑定后 PASS | seed-only：eureka 行 `model=""`（bootstrap 早于 seed 10s）；产品 UI 选模型后：`deepseek:deepseek-flash` |
| **V6 同步日志** | **PASS** | 回合后增量：`already synced` +1；`no bound model` +0；`No syncable providers` +0 |
| **V7 核侧配置** | **PASS** | 核 `/config`（实际口 **4096**）：provider keys=[`Cherry-deepseek`]；models 3；`model=Cherry-deepseek/deepseek-flash` |
| **V8 端到端注入** | **PASS（第二跑）** | 注入链器械自检 PASS；核会话 `ses_ea75cc17…`：model=`{"id":"deepseek-flash","providerID":"Cherry-deepseek"}`；assistant 文本 **「OK」**（role-correct）；第一跑因桥故障 `fetch failed`（已保留 `run1/inject_v8.json`） |
| **V9 密钥卫生** | **PASS** | 34 文件扫描：目标 key 精确命中 **0**；`sk-*` 形态命中 **0**（3 处产品日志 token 已就地脱敏，见 §五） |

### 2.1 V5 缺口证据链（关键）

1. 主进程 `bootstrapBuiltinAgents()` 于 16:56:08 调 `modelsService.getModels()`；`reduxService.select('state.llm.providers')` **超时**（渲染层尚未 rehydrate）。
2. `getAvailableProviders` 失败关闭 → `initEurekaAgent` 捕获 → 但 `initEurekaAgent` 在**同一次调用内**以 `model=""` 建行并返回 agentId（`app.2026-10-20.log:88`），`handleInitResult` 因 agentId 非空**清除重试**。
3. 16:56:18 seed 才被读取并应用 → store 正确（V4 PASS），但 agent 行已固化空绑定。
4. 结论：**S2 seed 本身工作正常；缺口在"bootstrap 早于 seed 消费"的时序 + 空绑定不重试**（与 D3 计划 H2/H3 一致，且比 H4 更具体：不是"没注入"，而是"注入晚于建行"）。
5. UI 绑定模型后（产品路径）V5/V6/V7 全通——说明 seed 提供的 provider 元数据与 key 足以支撑绑定；缺口只需一次绑定或 B2 修复。

---

## 三、判定汇总

| 维度 | 判定 |
|---|---|
| seed 写入 / 路径 / 结构 | **PASS** |
| seed 首启消费与删除 | **PASS** |
| 渲染层 provider store | **PASS** |
| 核侧 provider/model 可解析 | **PASS** |
| eureka agent 自动绑定 | **FAIL（seed-only）** |
| 回合同步日志 | **PASS**（UI 绑定后） |
| 端到端 eureka 回合 | **PASS（第二跑；桥恢复后）** |
| 凭据卫生 | **PASS** |
| 实例收尾 | **PASS ×2（三口 closed，共享面 LISTEN）** |

**S2 总体 = 部分通过**：seed→store→核 provider→端到端全链成立；**唯一未解 = eureka agent 自动绑定**（bootstrap 早于 seed 消费；需产品 UI 绑定或 B2 修复）。

---

## 四、未闭合项

| # | 项 | 性质 | 处置 |
|---|---|---|---|
| U1 | eureka agent 空绑定（bootstrap 早于 seed 消费） | 产品时序缺口 | B2 修复（空绑定可重试 / seed 先于 bootstrap）或 MDLT 显式 UI 绑定步骤 |
| U2 | ~~V8 端到端未判定~~ → **已闭合（第二跑 PASS）** | 共享桥瞬时过载 | 已完成；`run2_inject_v8.json` |
| U3 | runtime_ports 投影 kernel=4097 vs 实际 4096 | 观测不一致（D-B 同类） | 以实际 owner 为准；登记 |
| U4 | 共享核 4096 owner 变更为 10012（前次 21676） | 外部重启观测 | 非本组动作；登记 |
| U5 | 3 处产品日志含本地 API token（已脱敏） | 既有 P1 泄漏面 | 已脱敏并登记；根因归 secret_persistence_scan |

---

## 五、合规披露

| # | 事项 | 性质 | 处置 |
|---|---|---|---|
| D-A | 三跑各对 `launcher_stdout.log` / `start_dev_dev-12-d3a*.log` / 实例 `app.*.log` 的 `sk-*` 形态 token 就地脱敏（`***REDACTED***`），合计 **9 处**（每次 1~2 处） | 本组生成的证据日志含产品打印的本地 API token；**目标 provider key 精确命中 0** | 已脱敏；`secret_scan.json`（51 文件）复扫 = 0；根因归既有 P1 泄漏面 |
| D-B | 领用登记表因工具误写产生 1 条重复「在用」行 | 登记噪声 | 已就地删除重复行并追加「已释放」行（`_registry_fix.py`）；未改写历史结论 |
| D-C | 一次超时扫描（误对 `test_reports/**` 全树做凭据扫描） | 流程（≤5min 纪律） | 已停；改为仅 live + 实例日志 + start 日志（37 文件） |
| D-D | 两次跑；`launcher.json` / `ready.json` / `inject_v8.json` / `cleanup.json` 被第二跑覆盖 | 证据覆盖 | 第一跑已保留副本 `run1/`；第二跑副本 `run2_*`；时间线两跑分列 |

---

## 六、证据索引

| 文件 | 内容 |
|---|---|
| `seed_receipt.json` | seed 结构 meta + bytes + sha16（无值） |
| `ready.json` | 就绪、runtime ports、CDP |
| `verify_ready.json` | V1/V2/V3/V4/V5/V6/V7 |
| `bind_model.json` | UI 绑定模型结果 |
| `inject_v8.json` | 注入、日志增量、V6/V8 判定 |
| `cleanup.json` | PID 树终止、端口/owner 回执 |
| `secret_scan.json` / `redaction.json` | 凭据卫生（计数） |
| `incident_shared_bridge.md` | 共享桥故障时间线与边界 |
| `launcher.json` / `launcher_stdout.log` / `launcher_stderr.log` | 起栈记录 |

---

## 七、自动绑定缺口修复（2026-10-20 收口批）

| 项 | 内容 |
|---|---|
| 根因（复核） | main bootstrap 早于渲染层 seed 10s（Redux ready timeout）→ eureka agent 行 `model=""`；`handleInitResult` 见 agentId 即清重试；`syncKernelProvider` 空绑定只 warn 返回 null。 |
| 修复 | `EurekaAgentService.ensureSessionModel()`：每回合前置、仅空绑定时，从已启用且带 key 的 provider 取首个模型 patch 当前会话（不改 agent 行/产品配置/核）；fail-open；幂等。 |
| 证据 | `.trae/documents/20261020_模块31_D3A自动绑定修复.md`；`test_reports/f31/d3a/fix/unit_selfheal.txt`（6/6，含 `it.fails` 反事实）；`regression_adjacent.txt`（48/48）；`tsgo -p tsconfig.node.json --noEmit` RC=0。 |
| live 复验（第一次） | **未完成**：`dev-12-d3a2` 回合被「共享核不可用（lease 不可解析）」拦截（外部面）。 |
| **live 复验（第二次，lease 恢复后）** | **PASS（会话级）**：`dev-12-d3a3`（offset 12）**未做 UI 绑定**，注入 eureka 后：日志 `Eureka session model self-healed from available providers`（provider=deepseek / model=deepseek-flash）；`already synced` +1；`no bound model` +0；核会话 model=`{id:deepseek-flash, providerID:Cherry-deepseek}`；assistant「好的」。证据 `test_reports/f31/d3a/fix/live_selfheal{,_inject}.json`。 |
| 残留缺口 | ① **agent 行仍为空**（`agents.db` eureka model=`""`；UI 仍显示「未绑定模型」）→ agent 行面需 `AgentService`/`BuiltinAgentBootstrap` 授权修复；② 共享桥 8770 仍间歇不可用（外部）；③ MDLT 替代步骤 `live/bind_model.py` 仍可用（UI 绑定后全通）。 |

**D3-A 最终三值**：S2 seed 机制 = **已闭合（运行期验证）**；自动绑定 = **部分闭合（会话级修复已 live 验证 + UI 绑定替代；agent 行面未闭合）**；端到端 = **已闭合（第二跑 + 第三次自愈跑均 PASS）**。
