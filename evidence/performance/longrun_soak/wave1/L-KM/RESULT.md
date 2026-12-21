# L-KM 核内长会话/多会话内存增长 soak 结果（Wave 2a 叶）

> 隔离核执行面 soak（真实 durable write plane = sqlite WriteGateway；runner=None 合成回合路径）。
> **隔离实验，非正式 MDLT 证据**；本文件为叶内闭合产物，**不宣称全局闭合**。
> 叶角色：L-KM（核内长会话/多会话内存增长）。approval_ref=`human-20261205-longrun-soak`。

- pre-fix run_id: `full1`（pid 37616 / http 26480 / 63.9s）
- post-fix run_id: `full2_after`（pid 31700 / http 26480 / 64.0s）
- 装置：`session/server.py` 同源执行面（`ExecutionService` + `ExecutionApp` HTTP + 真实 sqlite 事件网关），
  **无 Electron / 无桥 / 无共享栈 / 不接真实模型**；单进程，PID 自管。
- 证据：`samples.jsonl`（含 pre+post 全量镜像）、`samples_pre_fix.jsonl`、`samples_post_fix.jsonl`、
  `result_pre_fix.json`、`result_post_fix.json`、`soak.log`（`run_*/soak.log`）、`RED.log`、`GREEN.log`、`pytest.log`、`cleanup.json`。

---

## 一、结论（三值 + 判定值）

**总体：严格判据 FAIL（单调线性未消除）——但其中 1 个真实无界热缓存已修并 RED→GREEN；主导项为设计级残差，未强改。**

| 判据 | 判定 | 数字 |
|---|---|---|
| `sess.prompts` 幂等缓存有界（本次修复项） | **PASS（修复后）** / pre-FAIL | pre：1→1000（+1/回合，无界）；post：单会话稳定封顶 **512**（默认 cap，env 可配；0=旧行为） |
| `sess.messages` 每回合不线性增长 | **FAIL（残差/设计级）** | +2/回合（2000 回合后 =4002 nodes）；活跃会话必要历史，单会话生命周期内无上限 |
| 暖机后 RSS 不线性增长 | **FAIL（单调线性）** / 时域换算 note | pre +3.71MB / post +3.66MB 每 1000 回合（turn100→1000）；≈ +3.7KB/回合 |
| 100 会话并发不线性膨胀 | **PASS（受会话数约束）** | 100 会话 ×10 回合=1000 回合，0 错误；会话数 102；RSS 47.1→53.9MB（含 100 会话常驻开销） |
| 会话数有界（max_sessions LRU） | **PASS** | 223 常驻 → 降到 max_sessions=20 后 **20 常驻**；`sessions_evicted_total`=223 |
| 关闭（终态）后条目回落 | **PASS（按 eviction 触发）/ FAIL（单独 close 不回落）** | 淘汰后 `messages/prompts` 条目 5124→**0**；但默认 max_sessions=2048 下单独关闭**不回收**（仅整会话 LRU 淘汰释放） |
| 关闭后 RSS 回落 | **UNDECIDABLE / note** | 淘汰后 RSS 55.64→55.62MB **未回落**（Python 分配器保留已释放页，未归还 OS；条目已回收） |
| 子会话/委派 | **PASS** | 1 父 + 20 子（parentID 链）全部 `parent_id` 正确；会话总数 123 |
| 隔离/清理/共享零触碰 | **PASS** | 仅本进程绑 26480；exit 后 26480 = TIME_WAIT（无 LISTEN、owner 0）；无子进程/孤儿；未触碰 23336/8770/8779/38252 |

> `rss` 判据的「%/h」说明：合成回合被压缩到秒级，%/h 与真实人类回合节奏不可直接等价。按每回合线性斜率
> ≈3.7KB/回合：若 1 回合/10s → ≈1.33MB/h（以 42MB 基座 ≈3.1%/h，<5%/h）；若 1 回合/s → ≈13MB/h（≈31%/h）。
> **本质问题是「随回合单调线性、无平台期」**，不是噪声。

---

## 二、场景关键数字（pre-fix）

| 场景 | 回合 | messages | prompts | parts | RSS | 线程 |
|---|---|---|---|---|---|---|
| 单会话 t0 | 0 | 2 | 1 | 2 | 42.2MB | 5 |
| 单会话 turn_500 | 500 | 1002 | 501 | 1002 | 45.7MB | 9 |
| 单会话 turn_1000 | 1000 | 2002 | 1001 | 2002 | 47.1MB | 9 |
| 100 会话 ×10 回合 | 1000 | 4002 | 2001 | 4002 | 53.9MB | 峰值≈150，稳态 29 |
| 子会话（1 父+20 子） | ~61 | 4124 | 2062 | 4124 | 54.0MB | 32 |
| reclaim 加载后（223 会话） | +500 | 5124 | 2562 | 5124 | 55.6MB | 30 |
| reclaim 淘汰后（20 会话） | — | **0** | **0** | **0** | 55.6MB | 29 |

线性斜率（turn100→1000，最小二乘）：`messages +2.0/回合`、`prompts +1.0/回合`、`RSS +3.707MB/1000 回合`。

## 三、修复后（post-fix）对比

| 指标 | pre-fix | post-fix |
|---|---|---|
| 单会话 prompts（1000 回合） | 1000（线性） | **512（封顶）** |
| 单会话 prompts 斜率 | +1.0/回合 | ≈0（达 cap 后平台，总斜率含 +1 selfcheck 会话） |
| 单会话 messages | 2002（线性） | 2002（线性，未变——残差） |
| 单会话 RSS（turn100→1000） | 43.39→47.14MB | 43.37→47.04MB |
| multi prompts 总量 | 2001 | 1513（各会话 10 回合未达 cap；但单会话已达 cap=512） |
| 用例错误数 | 0 | 0 |

> prompts 封顶对 RSS 的直接贡献很小（≈0.05MB/1000 回合）——**主导增长来自 `messages` 历史节点**（含 parts 文本）。
> 这解释了为什么修 prompts 后 RSS 斜率几乎不变：该修正确实消除了一个无界缓存，但不是 RSS 斜率的主因。

---

## 四、缺陷与修复

### D-LKM-1（已修）`sess.prompts` 幂等缓存无界

- **file:line**：`modules/模块i_EurekaProkaryon/session/execution.py` 原 `:1643` 写入；全文件无 pop/裁剪（L-S F02）。
- **根因**：每条 user 消息写 `sess.prompts[message_id]={fingerprint,result}`，仅用于同 `message_id` 幂等重放；保留全量历史非语义必需。
- **修复**：
  - `session/config.py` 新增 `prompt_cache_max: int = 512`（env `EUREKA_PROMPT_CACHE_MAX`；0=无界=旧行为）。
  - `session/execution.py` 新增 `DEFAULT_PROMPT_CACHE_MAX=512` 与 `ExecutionService._remember_prompt_locked()`；
    `prompt()` 写入改为调用该 helper；超限按插入顺序 FIFO 淘汰最旧，**只动内存热缓存，durable 账本不动，历史读语义不变**。
  - 回退开关：`EUREKA_PROMPT_CACHE_MAX=0`（恢复无界）；原文件备份 `orig/execution.py.orig` / `orig/config.py.orig`。
- **RED→GREEN**：
  - RED（还原原 `execution.py`）：`test_lkm_prompt_cache_bound.py::test_prompts_bounded_by_config_cap`
    失败 —— `prompts cache exceeded cap: 20`（cap=8）；其余 4 用例通过。见 `RED.log`。
  - GREEN（修复后）：该文件 **5 passed**。见 `GREEN.log`。
  - 定向回归：`test_attachments.py` + `test_w6a2_prompt_async_location.py` + `test_execution.py`
    （`-k prompt/idempotent/attach/reopen/terminal`）= **30 passed, 13 deselected**。见 `pytest.log`。
- **显式代价**：幂等重放窗口收敛为最近 N 条（默认 512）；超过窗口的同 `message_id` 重试会作为新回合
  （durable 按 `event_id` 去重，不按 `correlation_id`）。默认覆盖绝大多数重试；需要旧行为设 0。

### D-LKM-2（未修·设计级残差）`sess.messages` 会话历史无上限

- **file:line**：`session/execution.py` `:1792`（append）、`:981`/`:3728`（rebuild 全量投影）。
- **实测**：+2 nodes/回合，1000 回合=2000 nodes、1000 回合 RSS +3.7MB；仅在**整会话 LRU 淘汰**时释放
  （默认 `max_sessions=2048`，单会话永不触发）。
- **为何不强改**：`messages` 同时服务模型回放 `_model_messages()` 与读面 `messages()`；直接裁剪会改变
  模型上下文与历史读取语义。正确修法 = **每会话热窗口 + durable 按需回读**（`messages()` 对 `seq<窗口`
  从账本回读、`_model_messages` 亦按需回读全量）。涉及恢复/契约语义，按 AGENTS §4.11 **只给方案不作本叶强改**。
- **门控建议**：作为独立支线 + s0601 评审；先以 env/配置开关（默认 OFF）灰度，RED/GREEN 钉「热窗口外历史仍可读 + 模型回放一致」。

### O-LKM-3（观测）终态会话不随单独关闭回收 / RSS 不归还 OS

- 默认 `max_sessions=2048` 下，终态会话保留在 `_sessions`（供读面/历史）直到全局 LRU 上限；单独“关闭”不触发回收。
- 触发淘汰后容器条目确被回收（5124→0），但 **RSS 不回落**（Python 分配器保留页）。属两类不同“回收”语义，勿混判。

---

## 五、器械自检（观测确实发生）

- http 内核自检（每 run）：`listening=true`、`healthz=200 ready`、`create=201`、`prompt=202`、
  `turn_terminal=true`、`GET /session/:id/message=200 count=2`。
- 回合计数：单会话 1000 回合 0 错误；multi 100 会话×10=1000 回合 0 错误；sub 1 父+20 子全 parent 链正确。
- 容器长度样本：`samples*.jsonl` 每 100 回合一行（messages/prompts/parts/sessions/threads/rss/db）。
- PID/端口 owner：`http_port=26480` 由本进程监听；退出后 `port_released=true`，26480 仅 TIME_WAIT（owner=0），
  本进程 PID 已退出，无子进程/孤儿。
- 共享栈零触碰：未连/未写 23336/8770/8779/38252；无 Electron/桥；DB 为本 run 目录内副本。

## 六、清理

`cleanup.json`：`actions=[http_server_stopped, gateway_stopped]`、`port=26480`、`port_released=true`、
`shared_touched=false`。只按本进程自身资源收尾（in-process，无外部 PID 需要 kill）。

## 七、复算命令

```powershell
# pre/post 装置（隔离核执行面；默认 max_sessions=2048）
& "D:\miniconda3\python.exe" "D:\eureka_agent\test_reports\longrun_soak\wave1\L-KM\soak.py" `
  --scenario all --turns 1000 --sessions 100 --turns-per-session 10 --sample-every 100 --run-id full3

# 定向 RED/GREEN
& "D:\miniconda3\python.exe" -m pytest `
  "D:\eureka_agent\modules\模块i_EurekaProkaryon\session\test_lkm_prompt_cache_bound.py" -q
```

## 八、残差 / 未闭合

1. **D-LKM-2**（messages 无上限）未修：设计级，需热窗口+durable 回读 + s0601（见上）。
2. **RSS 判据的时域换算**为合成加速跑，非自然 1h；已给每回合斜率与两种节奏换算，未宣称满 1h 稳态。
3. **multi 并发度**：100 会话常驻、25 路 driver 并发（非 100 同时 worker）；内存结论针对“常驻会话×历史”，非线程峰值。
4. **子会话**以 `parentID` 会话容器为代理（未走真实 `task` 工具委派执行链）。
5. 单进程 RSS 全程 42–56MB（≪800MB 目标）；avail 全程 7.1–7.4GB（>6144 硬门）。
