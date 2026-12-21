> **???2026-10-26 speed2?**????????????T0?T5 ????? 3 ? live ??? `test_reports/f27/r8/speed2/T0_T5_REPORT.md`????????

# R8 速度问题独立研究结论

> 研究问题：**从子会话、UI、集群树看到的启动/响应时间，与裸 API、委派响应、终止响应，是否对得上？**
>
> 结论先行：**没有证据表明 child 创建/登记/终态链路存在系统性慢响应；人类“启动慢”的观感主要被三个问题混在一起：**
> ① **首条文本的模型生成时间**（p50 约 50.8s，max 305.7s）；
> ② **UI 的 `block.createdAt` 不是 child 启动时间**（可早 13.9s / 晚 122.7s）；
> ③ **T0→child 的 18.1s 黑箱尚未分解**（不能归因为父模型，也不能归因为 spawn）。
>
> 以人类交互语义，应该分开看：
> **T0 提交 → 树节点出现（启动）**，和 **T0 → 首条子会话文本（出结果）**。
> 之前把“API ack 几十毫秒”与“首字 50–70 秒”直接相比，必然产生“对不上”的直观。

---

## 一、测量口径

| 时间点 | 含义 | 本次取值来源 |
|---|---|---|
| T0 | 用户在 UI 发送 | renderer `Date.now()`（本轮 live 探针） |
| T1 | 委派卡/父 assistant 块出现 | `SUBAGENT` block `createdAt`（**不是 child 起点**） |
| T2 | child 会话创建 | 核 `session.time.created` |
| T3 | child 登记/树可见（代理） | cherry `sessions.created_at`（树节点 child 时间来源） |
| T4 | 首条 child 文本 | 核 assistant `text` part `time.start` |
| T5 | 终态 | record `confirmedAt` / terminal fact `endedAt` |

**关键定义修正**：`block.createdAt` 是父消息/委派块的生命周期时间，不是 child spawn 时间。**集群树/详情应以 T3 为“child 出现”，UI 卡应以 T1 为“委派入口出现”**。把两者混用，会得到互相矛盾的“启动时间”。

---

## 二、实测结果

### 2.1 本轮 live（T0 可测）

场景：UI 发送 → 只委派 1 个 `general` → child 执行 `python -c "print('OK')"` → 回报 `OK`。

| 指标 | 实测 |
|---|---:|
| T0 → child kernel/DB 创建 | **18,077ms** |
| T0 → 首条 child 文本 | **71,348ms** |
| 委派块 `createdAt` − T0 | **−106ms**（块时间早于 T0，语义不可比） |
| child 文本内容 | `OK`（核库独立反查） |

- 这 71.3s 中，约 **53.3s** 发生在 child 创建之后，是 child 的模型生成时间。
- **18.1s 的内部构成当前不可判定**：核库里父会话 `task` tool part 的 `state.time.start` 记录为 **+23.2s**，晚于 child 创建；因此不能写成“父模型生成 task 调用用了 18s”。这是本轮最重要的研究缺口。
- 原始：`test_reports/f27/r8/live_speed_t0.json`。

### 2.2 历史真实样本（只读 join）

样本：旧根会话的 21 个 child；时间来自 `agents.db` + 核 `/session` + `/session/{id}/message` + store block 快照。

| child / 场景 | block→kernel（诊断） | kernel→DB（登记） | kernel→首条文本 | 说明 |
|---|---:|---:|---:|---|
| `op6rg720u` / 并行 A | **−13,908ms** | **+33ms** | **+36,673ms** | 块早于 child 13.9s；首字 36.7s |
| `1wln91q18` / 延时叶 | +1,945ms | **+1,650ms** | +50,779ms | 登记腿最慢样本 1.65s |
| `08hesyz0b` / 汇报名字 | **+59,810ms** | +50ms | +66,015ms | 块在 child 后 59.8s，块时间不可作启动 |
| `o5d7m0peb` / sleep 叶 | **+57,627ms** | +43ms | +246,926ms | 首字在 sleep 结束后 |
| `k6764vlta` / 中层 | +119ms | +51ms | +305,737ms | 中层等 4 个后代，不是启动慢 |
| `ral13r9q9` / 重激活长文 | **+122,688ms** | +127ms | +154,742ms | 旧块时间跨 run，不可比 |

汇总：

| 腿 | p50 | min | max | N |
|---|---:|---:|---:|---:|
| kernel→DB（树登记） | **94ms** | 30ms | 1,650ms | 34 |
| kernel→首条文本 | **50,779ms** | 12,971ms | 305,737ms | 21 |

> 注意：`block→kernel` 列只用于证明“块时间不可当启动时间”，**不构成启动耗时统计**。
> 上表 N 不同：DB 腿 34 个 child，首字腿 21 个有文本样本；不能用一个 N 概括全部。

### 2.3 裸 API

| 通道 | 实测 | 备注 |
|---|---:|---|
| `POST /session` 创建（本轮 3 次） | 69.4 / 39.8 / 41.7ms，p50 **41.7ms** | 单次探针，未落独立 JSON |
| 另一次 `GET /session` 基线（项目已有） | p50 **36.52ms**，max 67.52ms | `speed/api_baseline.json`；**不是同一端点/同一轮** |
| bridge `/healthz` | p50 **70.14ms**，max 111.25ms | 未进入主报告，补录 |

结论：**API/桥 ack 是几十毫秒级**；把它当“人类看到响应”的时间基准，会严重低估端到端体感。

### 2.4 终止

- R7 基线：confirmed→终态 **342ms**；核段约 24ms。
- R8 本轮未重新测终止请求→confirmed；**请求→confirmed 仍不可判定**（缺请求时刻）。
- 不能把 R7 的 342ms 直接当成 R8 的终止 SLA。

### 2.5 日志噪声

- `ApiServer isRunning check` 约 2Hz；`F20-MIRROR-DIAG` 约 15s 一次。
- 当前日志增长约 **680–850 B/s**；未观测到与首字/树节点时间的因果。
- 早前出现的 2.3GB 日志应作为**异常采样/残留**单独调查，不应作为常态解释。
- **删日志不能解决 18s/50s 的体感问题**；它最多是 IO 噪声，不是主因。

---

## 三、为什么“感觉与直观不符”

### 3.1 比较对象错了

- 后台的“响应”是 **API/POST ack 40ms、child 登记 94ms**。
- 人类实际看到的是 **委派卡出现**、**树节点出现**、**首条文本出现**；这三者不是同一个事件。
- 首条文本 p50 50.8s 主要由 **模型生成** 构成；拿它跟 API ack 比，必然“对不上”。

### 3.2 UI 时间语义不一致

`block.createdAt` 在不同路径下可能是：

- 父 assistant 消息建立时刻（可早于 child 十几秒）；
- 委派卡重放/恢复时刻（可晚于 child 几十秒）；
- 同一 child 新 run 的复用块（可晚 2 分钟，跨 run）。

所以“UI 显示的开始”有时不是“child 的开始”。**这是 UI 语义缺陷，不是后端延迟**。

### 3.3 树节点出现依赖 child 登记

集群树的 child 时间取 `sessions.created_at`；child 真正创建后，p50 94ms 登记完成，通常很快。但 **T0→child 的 18s** 发生在 child 创建之前，用户在这段时间只看到父消息/委派卡，树还没节点，主观上就是“点了没启动”。

### 3.4 首字等待是模型行为

- p50 50.8s，max 305.7s（含 sleep/长任务）。
- 这是“出结果”而不是“启动”；但在没有中间反馈时，人类会把整段等待都归为“启动慢”。

### 3.5 旧状态复活放大错觉

R8 叶 R 首版曾把宿主重启后的 live start 当新 run，导致 **4/4 旧 cancelled 复活为 writing/4 running**。这会让“启动/终止时间”看起来完全混乱。已加 replay 门修复；重启后当前 **35 nodes / 0 running / 0 writing**（`restart_after_replay_guard.json`）。但“同 task 真重激活”仍未被 live 证明。

---

## 四、判定

| 问题 | 判定 |
|---|---|
| child kernel→DB 登记有系统性异常？ | **未发现**；p50 94ms，max 1,650ms 是需关注的离群点 |
| 裸 API / 委派 ack 异常？ | **未发现**；几十毫秒级 |
| 终止链路异常？ | **本轮未复测**；R7 342ms 仅参考，请求→confirmed 不可判定 |
| 人类观感与后台响应对不上？ | **是，且可解释**：首字生成 + 块时间语义 + T0→child 黑箱 |
| T0→child 18s 是父模型吗？ | **不可判定**；父 task part 时间晚于 child，不能这样归因 |
| 日志是主因吗？ | **无证据**；当前 850 B/s，不能解释 18s/50s |
| 首字慢是异常吗？ | **不能一概判异常**；p50 50.8s 是模型生成；需按任务类型/模型基线判断 |

---

## 五、下一步测量（建议）

1. **T0→父 tool call**：在核事件 `session.next.tool.called` 上打点；当前 18s 内部必须拆成“父模型思考/工具调用/桥/IPC/child spawn”。
2. **UI 首卡 vs 树节点**：分别记录 `SUBAGENT` 块首次挂载、`data-cluster-node` 首次命中；不要用块 `createdAt`。
3. **首字**：记录 assistant text part 首次 `start`，并区分“首 token”与“完整回复”。
4. **多轮**：简单 echo ×5、真实短任务 ×5、subtree 终止 ×3；报 p50/p95/max，不只平均值。
5. **终止**：记录请求进入/返回、record.requestedAt/confirmedAt、UI terminal fact 写入的四个点。
6. **验收阈值**：先标定本机底噪，再定；不要拍脑袋给 5s/10s。

建议的人类复测只做三段：

> **提交 → 树节点出现 → 首字出现**；不要拿 API ack 与首字比。

---

## 六、证据与限制

- 原始：`test_reports/f27/r8/live_speed_t0.json`、`speed_join.json`、`speed/api_baseline.json`、`restart_after_replay_guard.json`。
- 历史样本来自旧根会话；n=21/34，非全量；模型/任务类型会显著影响首字。
- 本轮 live 只有 1 轮简单 echo；未做 5 轮分位数。
- API 41.7ms 是单次 3 连测，未落独立 JSON；`GET /session` 36.52ms 是另一端点，不能混用。
- T0→child 的 18s 归因未定；**本报告不把它写成“父模型慢”或“spawn 慢”**。
- 树节点首现的 DOM 观测在本次 live 中因面板节点过滤未命中；T3 用 DB `created_at` 作代理，非直接 DOM 时间。
- 终止本轮未复测，R7 342ms 仅历史参照。
