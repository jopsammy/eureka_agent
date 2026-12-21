# f37 drift / anchor-discovery · MDLT Readiness

> 叶：MDLT readiness 检查叶（只读检查；不做产品改动）
> 执行时刻：**2026-11-16T14:22:06+08:00 ~ 14:24:06+08:00**（全部探测单发、有界）
> 判定：**`BLOCKED(no_dev_instance)`** —— dev 实例不存在（无 Electron / 无 vite / 无 CDP），
> 而任务硬边界禁止本叶启动新 dev，故 **MDLT 未执行**。
> **本结论不是产品红/绿**：未发生任何注入动作 ⇒ 按四值判据只能是 `BLOCKED`，不得写成 FAIL/PASS。

---

## 0. 一句话结论

共享核、共享桥、Madoka 治理态、provider 配置**全部就绪**；唯一缺口是**没有 dev 渲染层实例**（三源对账后 5230/9390/23390 全 CLOSED、electron 进程数 = 0）。
MDLT 的定义要求「真实 UI 受控注入（textarea + Enter）驱动端到端行为链」，无渲染层即无从注入 ⇒ **BLOCKED**。
恢复条件：由**有权限的一方**按 §4.15 领用 offset、起 dev 实例（本叶不代起、不动共享核/桥）。

---

## 1. 前置门逐项检查

| # | 检查项 | 结果 | 证据 |
|---|---|---|---|
| 1 | dev 实例存在性 | ❌ **无** | 5173/5230/9333/9390/23333/23390 全 `CLOSED`；`electron` 进程数 = **0**；无 `start_dev` python 进程 |
| 2 | 端口三源一致 | ⚠️ **不一致（事实面无实例）** | 投影 `runtime_ports_dev-57.json` = vite 5230 / cdp 9390 / api 23390 / kernel 4096（asOf `2026-11-16T03:27:40.661Z` = 本地 11:27）；`OFFSET_REGISTRY` 末行 = `57 IN USE 11:27:29` **无 RELEASED 行**；**实际监听 = 三口全 CLOSED** ⇒ 事实面权威判「实例不存在」，计划面/投影均陈旧 |
| 3 | CDP `9333+N` 可连 | ❌ 不可连 | 9333、9390（及其余 9330–9410 全段）无 LISTEN |
| 4 | 桥 `/healthz` | ✅ 200 | pid 25864 / `EurekaU0Bridge/1.0` / uptime 4,251,387ms / `accepted=2, rejected=0, queueDepth=0` / listenBacklog=128 |
| 5 | 桥→核通道 | ✅ 可用（健康块自述保守） | `/healthz.kernel_backend` = `{backend: opencode, base_url: http://127.0.0.1:4096, source: lease, state: unknown}`、`kernelChannel:"unknown"`、`kernelCheckedAtMs:0`（首次未被触发检查，非故障）；**实测经桥读路由全部 200**（见 #6/#7） |
| 6 | eureka 状态（Madoka） | ✅ **enabled=true / phase=eureka** | `GET :8770/api/madoka/state` → `{enabled:true, mode:"eureka", phase:"eureka", revision:34, updated_at:"2026-11-15T21:15:44+08:00", actor:"ui"}`；capabilities **43/43 available（unavailable=0）** |
| 7 | 治理档位 | ✅ 在线 | `GET :8770/api/governance/mode` → `{tier:"sage", active:true, ec7_enabled:true, review_court_active:true, madoka_enabled:true, decision_source:"human_approved"}`（`mode` 中文标签被控制台编码损坏，未据以断言具体字面；以 `tier=sage` 为准） |
| 8 | 共享核 | ✅ 200 healthy | `GET :4096/api/health` → `{"healthy":true}`；lease `state=ready`、`pid=15880` **与实际 owner 一致**、`actualPort=4096`、`fallback.used=false`、`guardPid=19112`、`startedAt=2026-11-16T12:16:37+08:00` |
| 9 | 核侧 agent 注册 | ✅ | `/api/agent` → `build, plan, general, explore, compaction, title, summary, **eureka**, **GN-004**, **Geass**, **Homura**, *(三者 /prompt)*, Lelouch-discuss, Lelouch` |
| 10 | provider / model / apiKey | ⚠️ 就绪但**模型 ID 口径待确认** | 全局 `~/.config/opencode/opencode.json`：provider `Cherry-deepseek`（`baseURL=https://api.deepseek.com/v1`，apiKey **存在**，本文件不记录其值）；models = `deepseek-v4-flash` / `deepseek-v4-pro`；全局 default model = `Cherry-deepseek/deepseek-v4-flash`。**AGENTS §4.13 v47 规定测试用真实 provider 的模型 ID 固定 `deepseek-flash`，配置面不存在该名称** ⇒ 见 §4-风险 R1 |
| 11 | 实例内 model 绑定 | ⛔ 当前不可判定 | 实例 userData / per-instance DB 不存在（无 dev），无法核对该实例实际绑定 |
| 12 | 路由 `#/agents` | ⛔ 当前不可判定 | 需渲染层；无 Electron ⇒ 无法机判 |
| 13 | textarea / send enabled | ⛔ 当前不可判定 | 同上（MDLT 注入面本体缺失） |
| 14 | 资源门 | ✅ 通过 | FreePhysical **10,836.8MB**（≥6144）；Total 28,356.9MB；核 RSS 269.1MB、桥 RSS 38.1MB；**无实例 ⇒ 无实例 RSS 可断言**（<1GB 一项 N/A，非通过） |
| 15 | 端口可用性（恢复前置） | ✅ | 5231/9391/23391、5232/9392/23392 loopback bind 全部 OK（起实例前仍需按 §4.15 正式领用并登记） |
| 16 | 在飞会话 | info | `GET :8770/api/session/status` → `data: []`（无活跃会话） |

---

## 2. 最小提示词注入 MDLT

**未执行。** 不是省略，也不是「跑了但没结果」——是**前置门第 1/3/12/13 项不成立**，注入动作根本没有发生。
因此本文件不产出任何事件流 / 会话状态 / UI 断言，也不得据此判产品红绿。

| 计划中的最小 MDLT（待 dev 就绪后执行） | 当前状态 |
|---|---|
| ① 前置门机判落 `preflight.json`（实例归属 / 三源端口 / agent API / madoka / 路由 / 输入口 / 资源） | 阻塞（无实例） |
| ② 受控 textarea 原生 setter + `input` + `Enter` 注入 1 条最小提示词（**不跑 1e6**） | 阻塞 |
| ③ 动作-读回闭环：事件流行、会话状态迁移、UI 呈现（10s 无变化 = `step_timeout` 早停） | 阻塞 |
| ④ 器械自检（DOM 锚点命中 > 0、注入内容在核侧可检索）+ 红先证（反事实断言 → 期望 AssertionError） | 阻塞 |
| ⑤ 经 F40 唯一入口 `test_reports/_harness/test_entry_adapter.py` 运行（case ≤120s） | 阻塞 |

---

## 3. 为什么 BLOCKED（充分理由）

1. **MDLT 的判据对象是「真实 UI 端到端行为链」**（§4.13：受控 textarea setter + `input` + `Enter` → agent 行为 → 事件流/会话状态/UI 呈现逐环机判）。该链条的第一环（渲染层输入口）不存在，任何替代方案都不再是 MDLT：
   - 只调核 `POST /api/session` + `/prompt` = **核级 API 活测**，绕过了 Cherry 渲染层、桥的 UI 通路与 UI 呈现判据，**不能冒充 MDLT**；
   - 只做 `curl` 健康检查 = 静态就绪探针，本身不驱动行为。
2. **本叶硬边界明令「不启动新 dev」**。起 dev 属 §4.15 实例领用（需登记 offset、串行启动、启动峰值 ~2.9GB）且会引入新共享面写面，超出本叶权限。
3. **端口三源对账已否证实例存在**（不是「疑似/C 不可判定」，而是 `CLOSED` × 6 口 + electron 计数 0）：事实面权威，投影面（`runtime_ports_dev-57.json`）与计划面（`OFFSET_REGISTRY` 末行 `IN USE`）都已陈旧。
4. 主进程侧 node 进程仅 4 个、各 1.2MB、启动于 11:41（工具/编辑器类，非 Cherry 栈），进一步排除「实例在跑但端口漂移」。

**需要人类/上级做的事（最小集）**：
- (a) 由其授权方按 §4.15 领用 offset（建议 **58**：vite 5231 / cdp 9391 / api 23391，已实测可绑；如撞号顺延 **59**：5232/9392/23392 亦可绑），`python start_dev.py --no-kill` 起浅隔离实例，并在 `OFFSET_REGISTRY.md` append 领用行；
- (b) 起后用真实 UI 把 Madoka 打开、进 `#/agents`（禁止直改 localStorage/store）；
- (c) 确认实例内 provider/model 绑定（见 R1 口径）；
- (d) 完成后通知本叶（或后继叶）执行 §2 的最小注入；
- (e) 收尾由起实例方登记 `RELEASED` 行并精确 PID 清理（本叶不代做）。

---

## 4. 风险与口径问题（不自行裁决）

| ID | 问题 | 影响 | 建议处置（由上级/人类定） |
|---|---|---|---|
| **R1** | **模型 ID 口径冲突**：AGENTS §4.13 v47 要求真实 provider 测试固定 `deepseek-flash`；配置面仅有 `deepseek-v4-flash` / `deepseek-v4-pro`，当前 default = `Cherry-deepseek/deepseek-v4-flash` | 若按字面「固定 `deepseek-flash`」则无可用模型 ID；若按配置实则模型口径与 v47 文本不符，注入证据可能被判口径违规 | **请上级明确**：`deepseek-v4-flash` 是否为 v47 `deepseek-flash` 的现名对应；未明确前不注入（本叶不改配置） |
| **R2** | `OFFSET_REGISTRY` 末行 `57 IN USE 11:27:29` 无 `RELEASED` 行，但三口已 CLOSED；且 13:0x 另有 `e4b_safe_20261116` 活动目录未见于登记 | 计划面失真，后续领用可能误判撞号 | 由该实例登记方补追认行（append，不删旧行）；本叶不改他人行 |
| **R3** | `runtime_ports_dev-57.json` / `runtime_ports.json`（dev-default，asOf 2026-10-30）均为**陈旧投影** | 若被误当事实面会误导寻址 | 事实面一律以「实际 LISTEN owner」为准；投影重启实例时自然刷新 |
| **R4** | `/healthz.kernelChannel="unknown"` + `kernelCheckedAtMs=0` | 不是故障（实测经桥读路由 200），但健康块本身不能单独作为桥↔核连通证据 | 判据须以「经桥的实际读路由 200」为准，不得只读 healthz 字段 |
| **R5** | 本叶未跑 F40 适配器 | 因未执行任何测试/探针，无 case 可跑；不构成纪律缺口 | 后续真实 MDLT 必须经 `test_entry_adapter.py`（case ≤120s / whole ≤300s） |

---

## 5. 器械自检与四值判定

- **器械自检（观测动作发生性）**：端口采样 `Get-NetTCPConnection` 正常返回（并集含 CLOSED 分支，非空结果）；进程枚举返回明确计数 0；HTTP 探针返回 200 及可解析 JSON。**观测动作确实发生**。
- **红先证**：本文件不含「绿判据」（未执行测试），故无可红先证之判据；§2 注入判据的 `RED`（反事实断言期望 `AssertionError`）/ `GREEN` 两跑制须在 dev 就绪后补做。
- **四值**：`BLOCKED(reason=no_dev_instance)`。**不是** `FAIL`（无失败判据）、**不是** `UNDECIDABLE`（不是观测未接通，而是被测对象缺席）、**不是** `PASS`。

---

## 6. 实际写过路径

| 路径 | 性质 |
|---|---|
| `test_reports/f37/drift/anchor-discovery/mdlt/READINESS.md` | 本文件（新建） |
| `test_reports/f37/drift/anchor-discovery/mdlt/readiness.json` | 机器可读快照（新建） |

**未写**：`public/**`、`.anchors/**`、`.eureka/**`、`modules/**`、`OFFSET_REGISTRY.md`、`runtime_ports*.json`、任何产品/契约文件。
**未做**：起 dev、重启/替换共享核(4096)或桥(8770)、pip、1e6、弹窗式装置。

---

## 7. dev 恢复后的接续入口

1. 复用资产（同支线现行做法，勿重造）：
   - 实例起停与清理样板 → `test_reports/f37/hsg/mdlt_20261103/{launch_dev25.py, cleanup_dev25.py, launch.json, cleanup.json}`
   - UI/DOM 探针样板 → 同目录 `dom_probe.py`、`chatbox_probe.py`、`probe_input.txt`
   - 红先证/器械自检样板 → 同目录 `redfirst_selfcheck.py` + `red_first_selfcheck.json`
   - F40 入口 → `test_reports/_harness/test_entry_adapter.py`（+ README §2/§3 证据契约）
2. 起实例后**先跑前置门**（§2-①），门过再注入；任何前置不满足即回 `BLOCKED`，**不得注入**。
3. 注入用最小提示词（单条、非 1e6），断言链：事件流行 → 会话状态迁移 → UI 呈现 → （涉治理时）治理事件/账本。
4. 收尾：起实例方按精确 PID 清理并 append `RELEASED`；本文件追加一节「执行结果」而不是覆盖原判定。
