# F34 B guard_window 最终复跑（offset 306）· G6 独立验证报告

- 时间：2026-12-03 03:03（断面）
- 角色：G6 中层独立验证（≠实现者）；只读 + 跑测试/装置；**未改产品代码/probe/manifest/锚点/current-note**
- 召回：`G0-zero-mask-meta-discipline-ritual`（Zero/lelouch）逐节点显式加载
- 授权：`--human-approved --approval-ref "user-2026-12-03-f34-15min-special"`
- 隔离：仅 full offset **306**（vite 5479 / cdp 9639 / api 23639(+1 23640) / kernel 23642 / bridge 9076 / hsg 9085；实测全 FREE）
- 额外 env：`EUREKA_F34_MIN_AVAIL_MB=0`、`EUREKA_F34_RSS_LIMIT_MB=0`（测试禁自停）

## 0. 前置核验（PASS）
- guard args：`--window-ms 900000`、`--min-avail-mb 0`、`--rss-limit-mb 2000000000`（自停禁用）。
- heartbeat：`windowMs=900000`、tick 5000、kernelBaseUrl=23642；`eurekaRootIds` 含本跑 root。
- madoka：`/api/madoka/state` = `enabled=true / mode=eureka / 43 caps`（本次无需切换，全局已是 eureka）。

## 1. B 四值：**UNDECIDABLE（formal） / 产品断言 FAIL（TX_STOP_TIMEOUT）**——不写 PASS

### 1.1 run1（备跑）：provider_contract_model_missing（未执行）
- 症状：child `ses_ybjy…` 0 parts、`terminal cause=provider_contract_model_missing`。
- 根因：opencode 配置模型键 = `deepseek-flash`，但**内核 provider 契约键 = `deepseek-v4-flash`**（`modules/模块i_EurekaProkaryon/contracts/provider_contract.json: {deepseek-v4-flash: deepseek-flash}`）。探针 direct-to-kernel 建会话，绕过桥的 provider 映射 → model turn 找不到 `deepseek-flash`。
- G6 处理（测试 set-up，非产品改动）：向**隔离实例** `test_reports/instances/dev-306/userData/eureka_config_seed.json` 写 `llm.defaultModel={provider:Cherry-deepseek, model:deepseek-v4-flash}`（仅本实例；全局配置与内核契约未改）。复验 preflight `provider_model.model_id=deepseek-v4-flash`（source=seed.llm.defaultModel）。

### 1.2 run2（唯一 retry）：DUT 实跑，守卫 ~900.8s 终止，但 terminal=TX_STOP_TIMEOUT
证据：`G6_final/long_wall_306/guard_window_run2/evidence/guard_window.json` + truth DB + `instances/dev-306/f34/{time_wall_grants.jsonl,events.jsonl}` + `instances/dev-306/bash_kills.jsonl`。

| 项 | 实测 |
|---|---|
| DUT 是否执行 | **是**：child `ses_uahyrd2o274q25ng7ads6tpe` tool_call `bash python -c "import time; time.sleep(1200)"` |
| grant consumed | **是**：issued `e47c23a4…` → `consumed@18:46:44.804`（digest `0a5a1896…`=1200s）；之前有 3 次 consume_miss（模型前置勘察命令，非本命令） |
| 前置延迟 | 模型先做大量勘察（加载 G0 skill、grep、list、写 `.eureka/documents/…`）约 **247s** 才起 1200s 命令 |
| 守卫窗口触发 | **~900.8s（命令起始后）**：`bash_kills.jsonl ts=19:01:45.599`、`session.terminal accepted=19:01:45.604`（consumed 18:46:44.804 + 900.8s） |
| **terminal** | **`TX_STOP_TIMEOUT` / `failed` / `interrupt_id=null`**（**非 `interrupted`**） |
| cancelReason | **无**（非 `source=arbiter`） |
| kill_method / tree_kill / orphan | **job_object / true / 0** |
| PIDs | bash_kills `pids=[19704,26856,17616]` 全 GONE；无 sleep(1200) 残留 |
| silenceMs | probe 未捕获（见下）；独立时序 = **900.8s** |
| guard arbitration 事件 | **无**（`events.jsonl` 仅 `started`；heartbeat `events_emitted=1`） |
| probe 四值 | **UNDECIDABLE**（`guard_window_no_termination_observed`）——probe 的 guard_window 循环硬上限 `min(1050,1000)=1000s` 于 18:59:29 到期，比守卫实际触发（19:01:45）**早 ~136s**，故未观测到 |

**结论**：守卫窗口**行为本身生效**（命令起始后 ~900.8s 触发、job_object 清树、orphan 0、PIDs gone），但：
- 核终态是 **`TX_STOP_TIMEOUT`/failed**（stop 事务未确认），**不是 `interrupted`**；
- 无 `cancelReason.source=arbiter`；
- 无 arbitration 事件。
⇒ 任务断言「terminal=interrupted（非 TX_STOP_TIMEOUT）」**未满足**；**G3 的 bash halt ~21ms 修复未消除 TX_STOP_TIMEOUT**。
（探针 formal 四值 UNDECIDABLE 系其 1000s 循环上限 + DUT 前置 ~247s 延迟所致，非守卫未触发。）

## 2. 残余 / 建议
1. **TX_STOP_TIMEOUT 仍在**（核心残余）：guard 900s 仲裁已触发且进程树干净，但核 stop 事务超时→`failed`/无 arbiter。需 G3/核侧继续定位「stop 确认超时」根因（不是 bash halt 21ms 能覆盖的路径，疑 confirm/join 或 V2 stop 事务超时）。
2. **探针 guard_window 1000s 上限过短**：DUT 前置延迟（本次 ~247s）+ 900s 窗口 > 1000s → probe 必在守卫触发前退出，导致 formal 永远 UNDECIDABLE。建议把 guard_window 循环 deadline 抬到 ≥ (DUT 延迟上界 + window + margin) 或让 probe 在退出后继续观察该 session。
3. **provider 契约/配置键漂移**：opencode 配置 `deepseek-flash` vs 内核契约 `deepseek-v4-flash`；探针 direct-to-kernel 绕过映射 → provider_contract_model_missing。产品桥路径或有映射，但建议统一 key 或让探针走映射。
4. **DUT 前置勘察过长**：强授权提示下模型仍先加载 skill/勘察/写留痕 ~247s 才执行；加剧 2。
5. dev renderer 运行期退出非零（stop 时 vite/api/hsg 已 down）；kernel/bridge 正常收口。

## 3. 收口 / 清理
- `start_dev --stop`：ports_released=true；guard_stops kernel/bridge/f34 全 rc0。
- 7 口 5479/9639/23639/23640/23642/9076/9085 **全 FREE**。
- 共享 **23336(25248)/8770(26840) owner 未变**；8779/23333/9333 FREE。
- 无 sleep(1200/600)/dev-306/f34-23642 残留；avail≈12GB。
- registry 306：IN USE → **RELEASED**。

---

*G6 只读独立验证；不改产品代码/probe/manifest/锚点/current-note。*
