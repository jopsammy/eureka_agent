# RED-G8 / GREEN G8 证据摘录（f24 GB-A1 · L2-d-1）

> 叶2（模块2/3/5 + cherry 测试 owner）落盘。用途：补充 `evidence/L2-d-1_dt5red` 的
> 逐条错误文本可回溯性——`test_reports/f24gb/channelA/static/L2_gb/L2-d-1.txt`
> 是 run_l2_gb 的**单文件复用产物**，随 GREEN（dt5leaf）复跑被覆盖；RED 当时的逐条
> 错误文本在此按原文保留（采集时间 = RED 运行结束后、GREEN 运行之前）。

## 1. RED（改 TS 前，evidence-tag=dt5red）

- 入口：`run_static_shards.py --execute L2-d-1 --evidence-tag dt5red --vitest-max-threads 1 --approval-ref GB-A1-DT5-20261116`
- 结果：adapter verdict = **FAIL**（`nonzero_exit:1`），case wall_actual = **8.877s**，外层 wrapper wall = **10.011s**
- 证据：`test_reports/f24gb/gb1_static_20261116/channelA_static/evidence/L2-d-1_dt5red/`
  - `L2-d-1/result.json`（FAIL / exit_code 1）
  - `inner_results.json`（`Test Files  1 failed | 3 passed (4)`；`Tests  2 failed | 70 passed (72)`）
  - `L2-d-1/stdout.log`（`[run_l2] L2-d-1 status=red ...`）

### 1.1 逐条错误原文（自 RED 运行 artifact 摘录，原文保真）

```text
 ❯ main  src/main/services/agents/services/channels/__tests__/sessionStreamIpc.r17d5.test.ts (2 tests | 2 failed) 65ms
   × F21 R17 D5 / K3：登记面已更新信号 → 列表变更广播（AgentSession_ListChanged） > 【红侧】registerSessionStreamIpc 订阅 K 口：登记新增 ⇒ 全量列表变更广播 62ms
     → [vitest] No "onTerminalRecordProduced" export is defined on the "../../EurekaAgentService" mock. Did you forget to return it from "vi.mock"?
 If you need to partially mock a module, you can use "importOriginal" helper inside:

   × F21 R17 D5 / K3：登记面已更新信号 → 列表变更广播（AgentSession_ListChanged） > broadcastSessionsListChanged(agentId) 定向透传（创建点用） 1ms
     → [vitest] No "onTerminalRecordProduced" export is defined on the "../../EurekaAgentService" mock. Did you forget to return it from "vi.mock"?

 Test Files  1 failed | 3 passed (4)
      Tests  2 failed | 70 passed (72)
```

## 2. GREEN（改 TS 后，evidence-tag=dt5leaf）

- 入口：`run_static_shards.py --execute L2-d-1 --evidence-tag dt5leaf --vitest-max-threads 1 --approval-ref GB-A1-DT5-20261116`
- 结果：adapter verdict = **PASS**（`completed_exit_0`），case wall_actual = **8.838s**
- 内层：`Test Files  4 passed (4)`；`Tests  72 passed (72)`（sessionStreamIpc.r17d5 2/2 通过）
- 证据：`test_reports/f24gb/gb1_static_20261116/channelA_static/evidence/L2-d-1_dt5leaf/summary.json`

## 3. 自检口径

- 观测动作发生性：RED 内层 `Tests 2 failed` 且失败项点名 `sessionStreamIpc.r17d5.test.ts`
  的两条用例（不是 collect 期零命中）；GREEN 内层 `72 passed`，且本文件用例由 2 failed → 0 failed。
- 器械非空转：GREEN 期新增 `expect(hoisted.onTerminalRecordProduced).toHaveBeenCalled()`
  在首个动态 import 后断言模块加载期确实注册了终止记录推送。
