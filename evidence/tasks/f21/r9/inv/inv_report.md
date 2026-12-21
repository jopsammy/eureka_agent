# F21 R9-2α 调查批报告：多开/自迭代实例「发送命令无法运行」+ blackbox 桥 unknown

- 时点：2026-10-07 14:40 ~ 15:05（本地）
- 执行：F21 R9-2α 调查批 subagent（popper-sword-coding 方法论，investigation only，未改任何产品代码、未 kill/重启任何进程）
- 原始证据：本目录 `*.json` / `*.py` + 文中引用的日志/db 路径

---

## 〇、执行摘要（根因链）

**三因叠加，桥未死、核未死，人类回合在核上全部成功；坏的是「事件回传」与「观察面」：**

```
[R1 主根因·共享桥 8770 过载 → SSE 事件透传饿死]
  3 实例(bl/dev-100/dev-200) 共享一座 python 桥(3160, 13:57:11 起)
  + blackbox units/touch 25.4次/s(峰值) + guardian healthz 17.3次/s
  + 每请求同步写日志(modules/模块0_核适配层/data/logs/bridge.log = 460MB/累积, 14时段 61256 行/小时)
  ⇒ 桥事件循环/协程持续饿死：
     · SSE 透传 0 帧——110s 观测窗内核 /event 流出 20390 帧(含 11 次心跳)，
       桥 /api/event 出口仅 1 帧(server.connected)   [h3_sse_compare/h3_inject_result_v2]
     · 代理延迟 645~2406ms——kernel-busy 探测(1s 超时 race)被击穿
       ⇒ gateState fail-closed(14:19:51 起 113 次 WARN) ⇒ 面板锁
     · GES 每 5min idle 断连(connected+5min08s 精确吻合 idle——连 10s/帧的核心跳都未透传)
  ⇒ 渲染层收不到任何核事件 ⇒ 人类回合在核 db 完整成功(user→assistant 3×bash→9s 完成)
     而 UI 0 呈现，15s 兜底自报「回合中断：内核已收口但渲染侧未收到终态」

[R2 自迭代实例独立根因·核 24096 依赖安装失败]
  opencode serve(24096) 启动时 background dependency install:
  NpmInstallFailedError: @opencode-ai/plugin@0.0.0-dev-202609241655 在 npm registry 不存在
  ⇒ 两回合 prompt_async failed cause="Cause([Die(UnknownError: UnknownError)])"
     (06:18:41 / 06:19:35, prompt 提交后 1ms 内即 Die)  [自迭代核日志]

[R3 观察面失明·blackbox 桥 unknown ≠ 桥死]
  shared attach 实例(dev-100/200)无 bridge sidecar(bridge_instance.json 全 MISSING)
  ⇒ blackbox 探针 runtime.bridgeActualBase=null → not_instrumented → UNKNOWN(fail-closed)
  ⇒ 人类在 blackbox 看到「桥 unknown」，与桥实际健康(代理链通)相反——误导归因
```

---

## 一、五假设逐一定谳

### H1 自迭代桥 28770 未监听 —— 证伪（真根因另在核侧）

| 证据 | 内容 |
|---|---|
| 端口实测(14:41) | `28770 LISTENING pid=13416 python`（IPv4 全栈） |
| 进程身份 | `python -m 模块0_核适配层.u0_http_bridge`，启动 13:57:55（随实例脚本拉起） |
| sidecar | `.eureka-self-iteration\self-iteration-20000\logs\bridge_instance.json`：ready=true, pid=13416, bridgePort=28770, **kernelBaseUrl=http://127.0.0.1:24096** |
| 实例日志 | 13:57:55「桥 sidecar 接力成功（实际端口 28770，pid 13416）」；13:58:26「桥健康检查：OK」 |
| HTTP 实测 | 28770 /healthz 200（pid=13416 与 owner 一致）；/api/session/status 200 `{"data":[]}`（58~79ms，代理链通） |
| 回合真相 | 核日志 06:18:41.200 / 06:19:35.284 两次 `prompt_async failed cause="Cause([Die(UnknownError: UnknownError)])"`；启动 WARN 06:00:00.379 `background dependency install failed ... NpmInstallFailedError (cause: @opencode-ai/plugin: No matching version found for @opencode-ai/plugin@0.0.0-dev-202609241655.)` |

**结论**：桥 28770 从未死（「实测未监听」为瞬态误读或时点差）；自迭代「发命令立即失败」的根因 = **核 24096 的 opencode dev 版本号 `0.0.0-dev-202609241655` 依赖包在 npm registry 不存在 → 安装失败 → 所有 prompt 立即 Die(UnknownError)**。
**置信度**：高（核日志原文 + 桥三重健康证据 + sidecar kernelBaseUrl 指向正确）。

### H2 共享桥 8770 上游核引用陈旧 —— 证伪

| 证据 | 内容 |
|---|---|
| 桥 3160 启动 | 13:57:11（**晚于**核 8412 的 13:28:38——不存在「先起桥后核重启」的陈旧窗口） |
| 代理对照(14:44) | 8770 `/api/session/status` 返回 4 个 busy 会话 = 4096 直连 `/session/status` 的同集投影 ⇒ 上游 = 4096 ✓ |
| 首启方逻辑 | start_dev.py:398-420——dev-100 启动时 probe_shared_bridge 未探到健康桥 ⇒ 3160 为共享桥首启方（13:26 baseline 重启后的旧桥在 13:57 前已不在，但这只造成 30min 空窗，不是当前故障源） |

**结论**：桥 3160 上游引用不陈旧，代理链通。
**置信度**：高。

### H3 实例内回合断点 —— 定谳（本批最重证据，翻案 + 机制闭环）

**翻案**：人类回合在核上**全部成功**，坏的是回传。

| 环节 | 证据 |
|---|---|
| 渲染层发消息 | dev-100 日志 14:19:45 `Creating streaming message` |
| api→桥→核 | 14:19:47 `Eureka kernel session created ses_eeafb5f27ffe`；14:19:52 `Eureka prompt submitted` |
| **核执行** | 默认 db：ses_eeafb5f27ffe msgs=3——user(14:19:52)「随便开一下终端…」→ assistant(14:19:52, **3×bash 工具调用**)「终端开好了…」→ assistant(14:20:01)「终端都开好了。效果如下：终端1·系统信息…PowerShell 5.1.26100.9444…」——**9 秒完整回合** |
| **渲染层 0 呈现** | CDP 9433 实测：UI 全文含 user 消息(Tokens:45)但 **bodyHasAssistantResp=false**（「终端都开好/PowerShell/系统信息」全文不存在）[h3_observe.json] |
| UI 自报病因 | 14:32 会话错误横幅原文：「**回合中断：内核已收口但渲染侧未收到终态（持续 15s 以上），已按中断结算。可重试。**」 |
| **事件流对照（决定性）** | 110s 同窗双订阅：核 `/event` **20390 帧**（message.part.delta×20323 + 心跳×11 + …）vs 桥 `/api/event` **1 帧**(server.connected) [h3_sse_compare] |
| 连接层 | netstat：桥 3160↔核 8412 **6 条 ESTABLISHED**（订阅物理存在）；8770 下游 4 客户端在线——**链路全通而 0 透传** |
| 红先证 | RED 成立：反事实断言「UI 含 14:19 响应文本」AssertionError（db 有/UI 无 = 判据有区分力）[h3_inject_result_v2.json red 字段] |
| 注入活测 | v2 注入（发消息上屏成功）触发 `MessageThunk fetchAndProcessAgentResponseImpl: {"error":{"message":"Validation failed","type":"validation_error"}}`——注入路径（无活动会话上下文）与人类路径结构不同，登记为**器械局限**不据此判人类发送链；人类路径以 db 为准（成功） |

**结论**：回合断点不在核、不在发送链，在**桥的 SSE 事件透传**——核订阅连接活着（6 条 ESTABLISHED、欢迎帧能透传），但持续帧读取/写入协程被饿死，连 10s/帧的核心跳都从未透传（GES 首断 = connected(13:57:39)+5min08s 精确 idle 断连；此后 14:02:47/14:07:59/14:13:07 每 5min 一循环）。
**置信度**：高（三路证据互证：db 终态 / UI 呈现缺失 / SSE 双通道计数对照 + TCP 层连接存在）。

### H4 kernel-busy 探测路径 —— 定谳

| 证据 | 内容 |
|---|---|
| 探测 URL 构造 | `EurekaAgentService.ts:3041` `fetch(${resolveBridgeBaseUrl()}/api/session/status)`——**经桥代理**，非核直连 |
| 超时 | `gateState.ts:48` `GATE_QUERY_TIMEOUT_MS=1000`；:419-437 单次 1s race 超时 → fail-closed `kernel-busy-status-unreachable` |
| 实测延迟 | 8770 `/api/session/status`：1053/1277/1335/1097/1053 → 复测 1740/645/909 → busy 清空后仍 2406/1790/763 ms |
| 对照组 | 核 4096 直连同端点 58~68ms；自迭代桥 28770 同端点 58~79ms |
| 桥自身 | 8770 `/healthz`（纯进程内应答）也要 101~338ms ⇒ 慢在桥进程内部（负载+日志 IO），非核、非网络 |
| 报警时点 | dev-100 首报 14:19:51（此前 22min 无报警）——与 f20b63 批(14:14:55 起)核负载 + 三实例 touch 叠加把延迟推过 1s 线的时序吻合；14:19:51~14:44 计 113 次 |

**结论**：探测路径本身逻辑正确（fail-closed 是设计行为），**被打穿的是标定**——1s 超时按单实例轻载桥标定，共享桥过载后代理延迟常态跨 1s ⇒ 间歇性 fail-closed ⇒ E17 门控锁定。
**置信度**：高。

### H5 对照 d1live 成功样本 —— 定谳（最小差异 = 桥独占→共享 + blackbox 高频上报叠加）

| 证据 | 内容 |
|---|---|
| 桥日志按小时统计（460MB 文件流式扫描） | **07~12 时段零行**（共享桥 8770 上午无任何流量——d1live 走各自独占桥）；13 时段 touch 907 次(0.3/s)；14 时段 touch 26856 次(均值 7.5/s，**尾部实测 25.4/s**)+healthz 17.3/s+日志 61256 行/小时 |
| 端口档案 | 旧 dev-100（d1live 时）独占核；现 dev-100 kernel=4096 共享、bridge=null（attach 8770） |
| R8-1b/R8-2b | port_spectrum.json「R8-2b 更新（2026-10-07）：shared 模式下 kernel 亦不再随 offset」——核共享今日刚落地 |

**结论**：上午成功/下午失败的最小差异 = ①桥从每实例独占 → 三实例共享一座 python 桥；②blackbox 观测层（units/touch）+ 多实例 guardian（healthz）高频上报叠加（0.3/s→25/s）；③桥每请求同步写日志（460MB）。三者叠加把桥压过 SSE 协程存活的阈值。核共享本身（4096 上多实例回合）**不是**失败原因——核上回合全部成功。
**置信度**：高（小时级流量对照 + 时序吻合）。

---

## 二、附带发现（独立缺陷面，非本次主因）

1. **4096 busy 残留（已自愈）**：14:44 时 4 会话卡 busy = f20b63 测试残留（nest-a/sleep-b/执行任务U + Child session×2），14:46 报 `error=Aborted`×3，15:03 已清空（`{"data":[]}`）。busy 期间会把对应面板会话标 running（gate 锁定的另一半来源）。
2. **dev-100 渲染层 GES 每 5min `terminated` 断连循环**（14:02:47/14:07:59/14:13:07…）——R1 的下游表征。
3. **模型 ID 过期史**：10-06 起核日志 `ProviderModelNotFoundError: Cherry-deepseek/deepseek-flash → deepseek-v4-flash` ×34（10-06）；10-07 现会话模型已是 deepseek-v4-flash（该问题已随 provider 同步修复，非今日根因，登记防复发）。
4. **blackbox errsem 探针噪声**：自迭代核日志大量 `Expected a string starting with "ses", got "e35-errsem-invalid"`——blackbox E35 探针预期行为，非产品缺陷。
5. **I18N Missing key**（agent.instanceBadge.* / eureka.quickStart.button）——纯呈现层缺陷。
6. **start_dev baseline 日志缺位**：`test_reports/start_dev.log` 不存在（baseline 日志路径与任务描述不符，实际在 start_dev_latest.log / start_dev_stdout.log——未深究）。

---

## 三、器械自检与红先证记录（合规档）

| 案 | 自检项 | 结果 |
|---|---|---|
| 端口/进程全谱 | netstat 全栈 owner 去重 + healthz 报文 pid 与 owner PID 交叉（8770→3160 ✓、28770→13416 ✓） | 通过 |
| CDP 观测 | rootHits=1、navType=navigate、page url 含 5273 | 通过 |
| SSE 对照 | 两通道 connected=true + 首帧到达（观测动作发生） | 通过 |
| 注入 v1 | **假绿被 db 反查揭穿**（hasRecv 匹配旧文本；MARK 未入核）——判据污染教训已登记 | 自检发挥作用 |
| 注入 v2 | textarea 命中>0 + 消息上屏（mark_at=0.0s）+ Enter→改发送按钮点击；db 反查 inject_parts 为空判定为注入路径 validation_error（器械局限，非人类路径） | 如实登记 |
| 红先证 | RED：反事实断言「UI 含 14:19 assistant 文本」→ AssertionError 成立（判据非恒真）；GREEN：核 db 3 消息完整 + SSE 双通道计数 20390 vs 1 | 两跑成立 |

---

## 四、修复方案建议（供 R9-2β 执行；文件级）

**P0-1 桥去饿死（主根因）** `modules/模块0_核适配层/u0_http_bridge.py`
- a. 访问日志分级：`/healthz` 与 `/api/blackbox/units/touch` 的请求行降为 DEBUG 或不落盘（当前每行同步 append 是 460MB 与 loop 占用的直接来源）；日志写盘改异步队列（buffered writer 线程）。
- b. SSE 透传与治理消费解耦：`_stream_events` 中 `feed_kernel_event(event)`（L1645，含 U1 同步落盘）移出读循环——投队列由独立线程消费；SSE 写协程 `_drain` 的调度不应与 touch/healthz 处理共享饥饿面。
- c. touch 端点聚合节流：单实例 touch 合并窗口（如 1s 批量 ack）或直接丢弃式 200（touch 语义只需「活跃」信号）。

**P0-2 touch 调用方降频**（blackbox 观测层上报间隔 1s→30s 或批量；调用方落点未在本批定位——cherry src 无 `units/touch` 字面调用，疑似经 IPC→主进程→桥或探针脚本直打，R9-2β 需先定位：抓 8770 上 touch 短连接的源 PID）

**P0-3 kernel-busy 探测重标定** `cherry-studio-v1.9/src/main/services/idepanel/gateState.ts:48`
- `GATE_QUERY_TIMEOUT_MS=1000` 按共享桥实测最坏延迟重标定（实测 2.4s ⇒ 建议 ≥3500ms 并注释标定算式）；或该端点在桥侧提优先级（绕过负载队列）。注意 busy 腿故意不缓存（特权操作防 fail-open）——不得以缓存代替重标定。

**P0-4 自迭代核依赖预置**（核 spawn 侧）`cherry-studio-v1.9/src/main/services/OpenCodeKernelManager.ts`
- spawn 前在 config 目录预置 `@opencode-ai/plugin`（本地 copy/离线 npm 源/或核构建版本号对齐 registry）；失败时 fail-loud 上报（当前 UnknownError 吞因）。

**P1-5 blackbox 桥观察面修复** `cherry-studio-v1.9/src/main/services/blackbox/index.ts`（not_instrumented→UNKNOWN 路径）
- sidecar 缺席时回退 env `EUREKA_BRIDGE_BASE_URL`（start_dev 已注入，双保险语义），否则 shared attach 实例永远显示 UNKNOWN，误导人类归因。

**P1-6 旧共享桥空窗治理** `start_dev.py`（shared 首启方探测）
- baseline 13:26 重启后 8770 空窗 30min（13:27~13:57）期间 baseline 自身 GES 失明——baseline 重启时其脚本未起桥/旧桥未存活，建议 baseline 启动路径同样强制「桥就绪屏障」。

---

## 五、证据清单

| # | 证据 | 路径 |
|---|---|---|
| 1 | CDP 观测（UI 呈现缺失+console+GES） | `test_reports/f21/r9/inv/h3_observe.json` / `h3_observe.py` |
| 2 | SSE 双通道对照（20390 vs 1 帧） | `test_reports/f21/r9/inv/h3_sse_compare.json` / `h3_sse_compare.py` |
| 3 | UI 探测（输入框/会话列表结构） | `test_reports/f21/r9/inv/h3_ui_probe.json` |
| 4 | 注入活测 v2（红先证+db 反查） | `test_reports/f21/r9/inv/h3_inject_result_v2.json` |
| 5 | 注入活测 v1（假绿教训） | `test_reports/f21/r9/inv/h3_inject_result.json` |
| 6 | 桥日志（460MB，小时级流量统计） | `modules/模块0_核适配层/data/logs/bridge.log`（本报告统计脚本见 `$TEMP/opencode/q5.py` 逻辑，可复算） |
| 7 | 自迭代核日志（npm 失败+Die） | `.eureka-self-iteration/self-iteration-20000/opencode-data/opencode/log/opencode.log` |
| 8 | 自迭代桥日志/sidecar | `.eureka-self-iteration/self-iteration-20000/logs/bridge.log`、`.../bridge_instance.json`、`.../bridge_stderr.log` |
| 9 | dev-100 实例日志 | `test_reports/start_dev_dev-100.log`（kernel-busy WARN 113 次、GES terminated 循环、MessageThunk validation_error） |
| 10 | self-iteration 实例日志 | `test_reports/start_dev_self-iteration-20000.log`（桥接力成功/健康 OK/prompt submitted→1ms session.error） |
| 11 | 核 db（回合成功铁证） | `~/.local/share/opencode/opencode-dev.db`（ses_eeafb5f27ffe / ses_eeaf586b2ffe 完整回合） |
| 12 | baseline 核日志 | `~/.local/share/opencode/log/opencode.log`（10-06 ProviderModelNotFound ×34；10-07 无 prompt_async failed） |
| 13 | 端口档案四件 | `test_reports/runtime_ports.json`（13:27）、`runtime_ports_dev-100.json`、`runtime_ports_self-iteration-20000.json`、`runtime_ports_dev-200.json` |
| 14 | 代码锚点 | `gateState.ts:48,419-437`；`EurekaAgentService.ts:3040-3053`；`portSpectrum.ts:452-469`；`u0_http_bridge.py:1520-1670,189-250`；`u0_kernel_adapter.py:779-870`；`start_dev.py:395-504`；`opencode .../httpapi/handlers/event.ts:25-86` |

## 六、craft 候选（只列不改）

1. `Get-NetTCPConnection` 本机 >120s 超时——netstat -ano 为快速路径（进程类自检）。
2. PowerShell 双引号内 `$tag:` 被解析为 drive 限定变量——须 `${tag}:`。
3. 文本判据污染：全文 `includes('收到')` 匹配旧文本致假绿——判据须绑定唯一标记 + db 反查双重确认（本批 v1 假绿实录）。
4. `time.time()` 与 `time.monotonic()` 混用 → playwright `wait_for_timeout` 32-bit overflow。
5. SSE 采样：`resp.read1` + socket timeout 空转 continue，可实现纯标准库长窗采样。
6. 桥 `/healthz` 应答自带 `pid` 字段——端口 owner↔进程身份自检闭环探针。
7. 超大日志（460MB）按小时流式统计法（python 单遍扫描 Counter）。
8. CDP 注入消息遇列表页无会话上下文时 api 报 validation_error——注入活测须先进入具体会话（人类路径 ≠ 注入路径，db 反查为终判）。
