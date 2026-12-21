# R8 速度独立对账（背景 vs 人类可见）

> 结论先说：**没有发现后台 spawn/终止系统性异常**；人类感觉“启动慢”主要来自两个不同语义的时间被混在一起：
> ① child 会话几毫秒内创建（后台）；② 人类看到 **首条 child 文本** 要等模型生成 13–306 秒。
> 此外 **block.createdAt 不是 child 起点**（可早 13.9s / 晚 122.7s），不能拿它当“启动时间”；集群树/详情应以 child `created_at` 为准。

## 1. 同轮样本（历史真实数据 + 只读反查）

时间单位：毫秒；`card_ms` = UI `SUBAGENT` 块 `createdAt`，`kernel_ms` = 核 `session.time.created`，`db_ms` = cherry `sessions.created_at`（集群树 child 来源），`first_text_ms` = 子会话首条 assistant text part 的 `time.start`。

| child / 任务 | card→kernel | kernel→db | kernel→首条文本 | card→首条文本 | 说明 |
|---|---:|---:|---:|---:|---|
| `op6rg720u` / 并行 A | **-13,908** | **+33** | **+36,673** | **+50,581** | 卡片早于 child 13.9s；首字等待 36.7s |
| `k6764vlta` / 并行 D（中层） | +119 | +51 | +305,737 | +305,618 | 中层等 4 个子代，不是启动延迟 |
| `08hesyz0b` / 汇报名字 | +59,810 | +50 | +66,015 | +6,205 | 卡片在 child 之后 59.8s（块时间不可作起点） |
| `o5d7m0peb` / sleep 叶 | +57,627 | +43 | +246,926 | +189,299 | 同上；首字是 sleep 结束后 |
| `ral13r9q9` / 重激活后长文 | +122,688 | +127 | +154,742 | +32,054 | 旧块时间 vs 新 run，块时间跨 run 不可比 |
| `1wln91q18` / 延时叶 | +1,945 | **+1,650** | +50,779 | +48,834 | 树/DB 腿最慢样本 1.65s；首字仍由模型生成主导 |

样本汇总（N=21）：`kernel→db` p50 **94ms** / min 30ms / max 1,650ms；`kernel→首条文本` p50 **50,779ms** / min 12,971ms / max 305,737ms。

## 2. 裸 API / 委派 / 终止

| 通道 | 测量 | 结果 |
|---|---|---|
| 裸 API `POST /session`（3 次，无模型） | p50 / min / max | **41.7 / 39.8 / 69.4ms** |
| 委派 child 创建（kernel） | 同表 `kernel→db` | 30–1,650ms；p50 94ms |
| 终止 confirmed→终态（R7 基线） | 342ms（核段 24ms） | 无系统性异常；请求→confirmed 仍缺请求时刻，标不可判定 |
| 首条文本（模型生成） | p50 50.8s | **这是人类“感觉启动慢”的主因，不是 spawn 慢** |

## 3. 人类可见 vs 后台的真实差距

1. **后台 child 创建很快**：kernel 创建后 cherry 行/树节点 p50 94ms；没有“后台响应慢”。
2. **首字晚**：子会话首条文本 p50 50.8s（模型生成），其中 `o5d` 因 sleep 246.9s；这是**任务工作量**，不是启动异常。
3. **UI 块时间语义混乱**：`block.createdAt` 可早于/晚于 child 数十秒到 2 分钟（不同 run/restore/父消息块），不能直接当“子会话启动时间”；详情/树的 `createdAt` 应优先 child DB 时间，旧块应标历史。
4. **重启后旧 run**：旧 terminal fact 被启动重发帧复活（4/4），已由 R8 修正 live start replay 判定；该修复前会让人误以为“启动/终止状态不符”。
5. **日志洪泛**：`ApiServer isRunning check` 2Hz + `F20-MIRROR-DIAG` 15s，当前增长约 **850 B/s**；未观测到与 UI 首字/树时间的因果，不能把观感归因于日志。早前 2.3GB 是异常采样/残留，不作为常态。

## 4. 判定

- **后台响应异常：未发现**（API / spawn / terminate 均在百毫秒级；p50 94ms 树登记）。
- **人类可见与响应不一致：存在，且可解释**：首字等待 + 块时间跨 run/回放语义 + 旧 terminal fact 复活；不是同一个“启动时间”。
- **当前不可判定**：T0 用户发送→父模型首个 tool call 的真实分解（历史数据无 T0；需新 UI 探针）；request→confirmed terminate 的请求时刻。
- **建议验收**：人类复测时以“提交 → 树节点出现 → 首字出现”三段看，而不是拿裸 API ack 与首字比。

原始数据：`test_reports/f27/r8/speed_join.json`；API 探针 41.7ms 见本轮命令输出。
