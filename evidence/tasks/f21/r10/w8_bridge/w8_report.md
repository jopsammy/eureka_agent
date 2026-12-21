# F21 R10 / W8 桥 SSE 池缺陷修复 —— 证据索引与数字（2026-10-08）

> 变更档：`.trae/documents/20261008_模块0_桥SSE池缺陷修复.md`（结论源）。
> 立案：F21 五轮不通过 #1（「点了半天不给反应」）W1 终判近端机制（`test_reports/f21/r10/w1_attribution/`：池上限 32 被僵尸连接撑满 + CLOSE_WAIT 泄漏 + 超时语义误标；复现配方 A：>32 并发 /api/event → 100% 池饱和后 30s 超时 500）。
> 纪律：不扰 live（桥/核当时下线；全程 mock/单测）；subprocess 带 `creationflags=0x08000000`；PowerShell 5.1。

## 一、泄漏点定位与修复要点（读码 + 实证）

| # | 缺陷（修复前） | 代码位置 | 修复 | 验证 |
|---|---|---|---|---|
| ①a | 就绪屏障窗口内客户端异常 abort（RST/ConnectionAborted）：`_sse_flow` 已建核订阅（`connect_event_stream`）但 200 头写出抛 `OSError` 上抛 `_dispatch` 被静默吞——**`handle.aclose()` 被跳过，核订阅连接永久占用（池槽不复还）** | `u0_http_bridge._sse_flow` | 句柄建立后一切路径经 `finally: handle.aclose()`；窗口内先 `_client_closed()` 探测（断开即偿还不发 200）；写头异常吞并前先偿还 | R1（集成复现红）：修前 `sse_active=1` 滞留；修后 0。R5a/R5b（单元） |
| ①b | 重连窗口（退避睡眠+建连）内客户端断开：需等首事件/探测周期才回收 | `_stream_events_with_reconnect` | 重连成功后立即 `_client_closed()`，断开即偿还新订阅 | 回归钉（timing T-17 继续全绿） |
| ②a | 静默流无写侧探测：客户端半开/停读时写侧永不探测（修复前仅在有核事件时才写） | `_stream_events` / 新 `_sse_heartbeat` | 静默窗（15s 周期）写 SSE 注释帧 `:hb`（客户端解析忽略）；写失败=不可写→回收核订阅 | R3（集成红：修前无 `:hb`）；R6（单元：修前 heartbeat_calls=0） |
| ②b | 阻塞写无上限：客户端停读时 `wfile.write` 可无限冻结全局 loop（放大系统性延迟） | `_sse_flow` / 新 `SSE_SEND_TIMEOUT_S` | 流前 `connection.settimeout()`（env `EUREKA_BRIDGE_SSE_SEND_TIMEOUT_S`，缺省 15s；0=禁用）；超时按不可写走回收 | 结构性（有界化）；回归全绿 |
| ③ | 池等待超时误标：`httpx.PoolTimeout`（`TimeoutException` 子类）被统一映射「SSE 连接/首帧超时」，同刻核首帧 0.018s | `u0_kernel_adapter.connect_event_stream`（两处）+ 桥 500 错误体 | `PoolTimeout` 独立分支 → `KernelTimeoutError` + `error.code=SSE_POOL_TIMEOUT` + 文案「连接池等待超时…非核首帧」；其余超时 `SSE_CONNECT_TIMEOUT`；桥失败体改 `_error_payload`（带 code） | R2（集成红：修前无 code 且误标文案） |
| ④ | `_client_closed` 对已关闭套接字的 `select` 可能抛异常未防护 | `_client_closed` | `select` 包 `(OSError, ValueError)` → 视为断开 | 回归全绿 |

**非修复（评估留建议）**：fan-out（单上游广播）为架构级改造，见 §七。

## 二、终版 SHA256（`sha256_final.json`）与改前快照

| 文件 | 改前 SHA256（`sha256_pre.json` / `pre_snapshot/`） | 终版 SHA256 |
|---|---|---|
| u0_http_bridge.py | `AD4A834314029BD2FDC743E4DD1B763CFD878F604EAE6A0FCACC17CFD486352D` | `3545BE78FFB44A4DAE79B34724DAB48B3408957F3719D282D0D0510BB64632A0` |
| u0_kernel_adapter.py | `2E1FC7DBA88810F32A940629688B37D3F7813D630EAA5871EFEB40E840D279FE` | `6F86A0770404E8E152C2E657977EF91AEA7B97B84FE4F4B3489F2BD5F9B3283B` |
| test_u0_bridge_sse_pool.py（新增） | — | `520ABDC7419D65EBEC6782ED553654A8DC4B178895B0B0647ABC377C2DF5E305` |
| test_u0_http_bridge.py（假件适配 W8 心跳契约） | （red_env 原版） | `1DF85D1FA0B177CBE61BF37AA80100CC8B4504C504669FF04DE7023B8AB3BBE4` |
| test_u0_timing.py（假件适配 W8 心跳契约） | （red_env 原版） | `8FD42BD973ACF7FE4605895B6DEFB545E11645CE5904A7618E508049DB0C0ACB` |

改前快照 = `pre_snapshot/`（两模块原文）；RED 环境 = `red_env/`（快照模块全量副本 + `public` 契约只读副本 0.41MB；`u0_http_bridge.py` 实拷 SHA256 与快照一致）。diff：`logs/diff_*.txt`（桥 +89/-15；适配层 +31/-3，**重锚逻辑零改动**）。

## 三、通道 A：红先证两跑（核心数字）

| 轮 | 环境 | 命令（cwd） | 数字 |
|---|---|---|---|
| **RED（复现）** | `red_env`（改前代码，SHA256 钉死） | `python -m pytest modules/模块0_核适配层/test_u0_bridge_sse_pool.py -v` | **6 failed / 1 passed**（`logs/red_repro.txt`）：R1=泄漏 `sse_active=1`；R2=`'SSE 连接/首帧超时'` 无 code；R3=无 `:hb`；R5a/R5b=异常上抛且句柄未偿还；R6=`heartbeat_calls=0`；R4（FIN 回收回归钉）=通过（修前亦应通过，符合设计） |
| **GREEN（修复）** | 产线 `modules/模块0_核适配层` | 同命令 | **7 passed**（`logs/green_sse_pool.txt` 10.02s；`logs/green_final.txt` 10.46s 复跑） |
| **反事实轮** | 产线（修复后） | `python scripts/counterfactual_check.py` | **5/5 RED-OK**（`logs/counterfactual.txt`）：对修复后代码故意断言旧行为，全部如期抛 `AssertionError` ⇒ 判据非恒真 |
| **器械自检（I7，内嵌各案）** | — | 每案断言观测动作发生 | mock 核侧真实 TCP 计数增量（订阅在场）/ 收帧 / 对照组（桥常规端点 200 + 核直连 `/ping` 200 且 <1s）；R2 另验第 3 请求经历池等待（≥0.8s，补丁 pool=1s），修前对照组与红侧同时成立 |

判据要点（红侧可复算）：
- R1：客户端在核订阅就绪窗口（mock 核响应头延迟 1s）内 RST → 桥须偿还上游订阅（mock `sse_active` 回落 0）；修前 =1（池槽泄漏）。
- R2：SSE 池补丁为 2 连接 + 池等待 1s → 第 3 个 `/api/event` 500 + `error.code=SSE_POOL_TIMEOUT` + 文案含「池」且不含「首帧超时」；对照组核直连/桥常规端点 200。
- R3/R6：静默流每探测周期产 `:hb` 注释帧；心跳写失败（wfile 抛 OSError）→ 流回收 + 句柄偿还。

## 四、回归矩阵（修复后，逐文件跑，数字为实测）

| 套件 | 数字 | 日志 |
|---|---|---|
| test_u0_bridge_sse_pool.py（新增） | 7 passed | `green_final.txt` |
| test_u0_http_bridge.py（-k not kernel_unreachable） | **53 passed, 2 deselected**（43.05s） | `regress_http_bridge_fixed.txt` |
| test_u0_timing.py（含 T-17 断流重连 + 假件适配复验） | 16 passed（1.45s） | `regress_timing.txt` |
| test_u0_connection_pool_limits.py | 3 passed（9.39s） | `regress_pool_limits.txt` |
| test_u0_bridge_errors.py（R9 时曾 flaky） | 7 passed（23.83s） | `regress_bridge_errors.txt` |
| overload + kernel_reanchor + blackbox | 32 passed / 1 failed（healthz 既有陈旧断言，见 §六） | `regress_overload_reanchor_blackbox.txt` |
| test_u0.py + identity_passthrough + task_subagent_synthesizer | 99 passed + 14 subtests（1.10s） | `regress_core_a.txt` |
| gov_recall + p4_process_state + e22 + subagent×5 | 136 passed（6.87s） | `regress_core_b.txt` |
| governance_consumer + governance_submission | 82 passed（7.58s） | `regress_gov_heavy.txt` |
| 停滞前缀复跑（http_bridge+timing+pool_limits 同进程） | **72 passed, 2 deselected**（76.64s） | `recheck_stall_prefix.txt` |

**异常登记（如实）**：首轮 7 文件合并跑（`regression_bridge_family.txt`）在 ~72 测试后停滞至超时被杀；彼时正值 F17 live 链 P4 阶段（P4SMK 02:57 起 / P4A1 / P4O1 / P4X1 至 03:45，见 `P4_RUNS_STATUS.md`）——登记为 **F17-live 同机竞争瞬态**；同前缀与各文件独立复跑全绿（上表），无确定性 hang。

## 五、环境归因交叉证（2 项 deselected 测试）

`test_kernel_unreachable_maps_502` / `test_sse_kernel_unreachable_returns_500` 的语义假设「无任何可发现活核」，但 F21 Wave3 重锚自愈（连接失败 → 扫核口族 4096..4116 → 活口重试）在 **F17 live 内核占 4100**（2026-10-08 03:4x 实测 `/api/health` 200，owner=其 live 进程）时把请求自愈到活核 → 断言失败（`200 != 502` / SSE 读取超时）。

- 受控交叉证（`scripts/env_cond_unreachable_check.py`）：以随机口伪活核 + `EUREKA_RUNTIME_PORTS_FILE` 指向它，复跑 `test_kernel_unreachable_maps_502`——**修复后与修复前（red_env）同样失败**（各 `1 failed`，`env_cond_fixed.txt` / `env_cond_red.txt`）⇒ 环境/既有重锚行为所致，与 W8 变更无关（且重锚代码零改动，见 §二 diff）。
- 无活核可发现时该两测试通过（red_env 03:4x 实测 `2 passed`，`red_env_unreachable_env.pdf.txt`）。

## 六、既有陈旧断言（非 W8；登记不改）

`test_u0_blackbox.py::TestN1Healthz::test_healthz_returns_contract_fields` 期望 `/healthz` 恰 4 字段，而 F21 Wave3 F1（2026-10-07）已增补 `kernelChannel/kernelBaseUrl/kernelCheckedAtMs`（端点 docstring 自证）→ 该断言自 Wave3 起陈旧。**修复前代码上同样失败**（`red_env_healthz.txt`，`1 failed`）⇒ 预存在缺陷、非 W8 回归。建议：W7 收口批按 Wave3 变更补正期望字段（或改为超集断言）——本批不越界代改。

## 七、fan-out（单上游广播）评估 —— 架构级，仅建议

现形态 = **每客户端各自 `connect_event_stream`（各自核订阅）**，桥侧无共享上游。W1 风暴（30+ 订阅）与池上限 32 的交叠即此形态的容量学后果。改单上游广播（1 条核订阅 + N 客户端扇出）需：
1. 共享订阅生命周期（首个客户端建连 / 末个断开拆连 + 迟到订阅者接管）；
2. 每客户端独立背压队列 + 慢客户端剔除策略（现 dropping 队列语义按流独立）；
3. 与 `_active_sse_sinks` 治理注入面、`_stream_events_with_reconnect` 重连语义合并重构；
4. 背压/丢帧计数口径变化需契约回归（blackbox 指标面）。
触面 = 桥 SSE 全生命周期 + GES 多发/重连语义耦合。**建议**：归 W7 后架构批或独立 task；本批以「泄漏根治 + 回收 + 有界写 + 语义修正」把池饱和从**必然复发**降为**负载回归**（治理注入面与多客户端仍受池上限约束，容量规划见下）。
容量现状（修复后）：SSE 池 32 ≥ bridge worker 16 ⇒ 单桥进程理论并发 SSE 上限 = 16（worker 决定），池留 2× 余量；**新增风险点**=同一桥被多实例共享时每实例 GES 占 1 订阅，多开可线性占满 16 worker——W7 可评估「worker 数 vs SSE 期望并发」的参数化（env 已可调：`EUREKA_BRIDGE_MAX_WORKERS`）。

## 八、通道 B（MDLT 真实核复验）显式延后 W7

延后理由（硬约束生效）：当前机器静默窗口由 F17 live 链占用（P4 阶段在飞）；核 4096 与桥 8770 均已下线，且指令禁止 spawn/拉起核/桥大负载与 kill 任何进程——真实核复验（配方 A：>32 并发订阅 → 修复后 /api/event 稳定 200 + 连接数回落）**无法在本批执行**。W7 收口批在环境恢复后按 `w1_attribution/repro.md` 配方 A 于隔离环境复验，判据：并发订阅后 `/api/event` 全 200 且首帧 <1s；客户端关闭后桥→核连接数回落基线（≤实例数）；对照组（核直连）恒 200。

## 九、残余 / 不可判定

1. **通道 B 未执行**（§八）——W8 单元/集成层结论不等于真实核+真实 GES 全链路结论；W7 补齐前，本批状态 = 「通道 A 已闭合，通道 B 显式延后」。
2. 窗口期（00:20-01:05）分钟级投递延迟的**精确一跳**仍为 W1 开放项（核队列 vs 桥线程饥饿 vs 背压）——本批仅覆盖其近端机制（池饱和/泄漏/写侧无界），不宣称复现窗口全部成因。
3. ②b 写超时缺省 15s 为工程折衷（与探测周期对齐）；重负载下「客户端停读 ≥15s 即拆流」的观感影响留 W7 活测观察。
4. F17-live 同机竞争的合并跑停滞为一次性瞬态（§四）；无确定性复现。
5. 既有陈旧断言 1 项（§六）与 2 项环境条件测试（§五）已归因、未代改。

## 十、证据文件清单（本目录）

- `w8_report.md`（本文）· `sha256_pre.json` / `sha256_final.json` · `pre_snapshot/`（改前快照）· `red_env/`（RED 环境：快照模块全量副本 + `public` 契约只读副本）
- `scripts/`：`counterfactual_check.py`（反事实 5 项）· `env_cond_unreachable_check.py`（环境归因交叉证）· `make_evidence.py`（diff+SHA256）
- `logs/`：`red_repro.txt` · `green_sse_pool.txt` / `green_final.txt` · `counterfactual.txt` · `diff_*.txt`（4）· `regress_*.txt`（9）· `recheck_stall_prefix.txt` · `env_cond_*.txt` · `red_env_healthz.txt` · `red_env_unreachable_env.pdf.txt` · `regression_bridge_family.txt`（瞬态登记）
