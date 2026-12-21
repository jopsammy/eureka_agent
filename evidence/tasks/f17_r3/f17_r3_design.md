# F17 R3 —— E4 四兜底候选设计稿（Task 4.1）

> 支线：F17（核-渲染一致性）；轮次：R3（spec §五 R3 行；主未知量 = 四兜底候选哪个使注入场景收敛）。
> 输入：R2 优先级（K-d > K-c > K-a/K-b）+ E2 对标清单（A-1~A-11/N-1~N-8）+ R1/R3 注入实测。
> 性质：**设计 + 离线判据验证**（零产品码改动；实施 = R4，须人类 [V] 授权）。
> 判据纪律：全部**可机判**（阈值/窗口/计数），每阈值附标定算式与实测出处（popper-sword 窗口化标定纪律三条）。

---

## 〇、候选总览与优先级（R2 结论 × R3 注入实证）

| 候选 | 机制一句话 | R2 病灶对应 | R3 优先级 | 判据区分力（检出器实测，§四） |
|---|---|---|---|---|
| **K-d 超时收敛** | 渲染侧悬挂检测 + 收敛呈现（状态未知/中断终态） | A5-r4 176.2s 分叉、mt4 ≥6min、**X1/X2 注入复现（核已终态 vs 渲染 processing 256.7s+）** | **主案** | 注入轮 3/3 检出（D-div/D-self），正常轮 0/89 误报（D-ack 口径见 §一.2） |
| **K-c 帧预算哨兵** | 翻涌/塌缩检测 + 降频/强制送显 | 饱和动画翻涌（帧量 8~25× 事件量、100-120fps）+ 流式粒度塌缩（57 deltas→1 送显） | **副案** | F1 翻涌窗：B/Y 臂翻涌轮全检出、A 臂 0 误报；F2 塌缩：8/75 轮复现 R2 原判 |
| K-a 投影版本号+对账重放 | 桥层合成 touched/版本语义 + 渲染层对账 | SP3 全量 REPLACE 无版本号（**本批 lt=0 无阻塞实证**） | 降级保留 | 本批无对应注入场景（登记，R4+ 有实证再升级） |
| K-b 幂等 REPLACE | REPLACE 前 id 差集 + 逐条幂等 | SP3 重复渲染（**本批无双渲染症状样本**） | 降级保留 | 同上 |

**优先级依据**（R2 §3.3 + R3 注入）：时序长尾（通道断连→悬挂）是**已实证且高危害**形态（用户侧 = 永久 spinner + 不可恢复）；节流形态（翻涌/塌缩）是**分布广但低危害**（过程观感）。K-d 直击前者；K-c 治后者；K-a/K-b 的靶症状（REPLACE 阻塞/双渲染）在 R1+R2+R3 全部 95 轮中零出现 ⇒ 降级。

---

## 一、K-d 超时收敛（主案）

### 1.1 机制（映射 E2 对标）

- **A-8/A-9（渲染后效应回路 + 持续校正）**：opencode 的「渲染成功」是**持续回路而非一次性事件**（onSizeChange→measureElement 修正、prepend 锚定 rAF 循环稳定 30 帧才停，`message-timeline.tsx:351-409/:1313-1317`）。K-d 沿此范式：悬挂检测 = 持续哨兵（不是发后即忘），触发后收敛呈现 + 可重试入口。
- **A-1 的 missing 语义（`server-session-v2-reducer.ts:35`）**：「该到的没到」显式标记而非静默——K-d 收敛态用「状态未知/中断」终态（不谎报 success 也不吞错），对齐 fail-closed 纪律。
- 三选一不变量归属：K-d 使系统从「悬挂（静默永久错误 = FAIL 分支）」转为「失败关闭分支 (b)」——显式失败 + 语义化状态 + 无泄漏。

### 1.2 触发判据（全部可机判；检出器已实现 = `f17_r3_detector.py`）

**D-ack 受理死窗哨兵**（针对 A5-r4 自然形态第一段：prompt 丢失型）：

```
D_ack(trigger) ⇔ fire 后 T_ack 秒内，渲染侧零受理迹象
  受理迹象（任一即算）= SNAP.n 较 fire 时刻增加 ∨ SNAP.lastStatus 发生转变
  T_ack = 90s
  标定算式：实测 fire→核受理 max=59.6s（A5-r3，R2 §1.1）× 1.5 安全系数 ≈ 90s
  实测区分力：R1+R3 全部正常轮 fire→受理 p50=3.55s/p90=4.3s << 90s（0 误报）；
            A5-r4 死窗 123.8s > 90s（必报）。
```

**D-div 核-idle 分叉哨兵**（针对分叉段：核已终态/无活动 vs 渲染 processing——X1/X2 注入形态）：

```
D_div(trigger) ⇔ 存在时刻 t：E_idle(t) ∧ processing_hang(t) 持续 ≥ T_div
  E_idle(t)   = 桥时间线存在该会话的 session idle 证据（session.status idle 事件）
                且其后无该会话任何 message/step 事件
  processing_hang(t) = SNAP.lastStatus == 'processing'（该会话末条 assistant）
  T_div = 15s
  标定算式：正常轮「核终态→渲染收敛」lag p90=1.086s（R2 §1.1，n=77）× 10 ≈ 11s，
            上取整 15s（> 10×p90；远 < 实测病灶 176.2s/256.7s）
  实测区分力：X1 r4 悬挂 256.7s（必报）；正常轮收敛 lag p90=1.1s < 15s（0 误报）。
```

**D-self 重连自愈哨兵**（针对注入恢复段：GES 重连后旧回合终态永不来）：

```
D_self(trigger) ⇔ GES 重连证据（桥时间线 server.connected）在场后 T_self 秒内，
                该会话未收到任何 message 事件 ∧ SNAP.lastStatus=='processing'
  T_self = 15s（标定同 D_div：重连后事件回补应在秒级——A5-r4 重连后仍有 176.2s 悬挂）
  实测区分力：X1 r4 恢复后 256.7s processing（必报）；正常轮无重连或重连后秒级收敛。
```

### 1.3 作用点（file:line 建议；R4 实施前须细勘 + 与 F19 文件级串行）

| 环节 | 落点 | 说明 |
|---|---|---|
| 悬挂状态读点 | `src/renderer/src/store/thunk/messageThunk.ts:2292-2306`（reuseActiveAssistant 的活跃 assistant 判定） | processing/pending/searching = 活动态——哨兵计时器挂此状态机；**收敛动作（终态化）必须同步 F19 E4 的复用 guard**（否则收敛后消息被下轮复用续写） |
| 终态帧到达观测 | `src/renderer/src/services/messageStreaming/BlockManager.ts:126-135`（raw message.updated 观测点） | 终态帧到达即清零哨兵计时（防误伤慢回合） |
| 核 idle 证据源 | 主进程 GES（session.status idle 事件转发链）+ 桥 `/api/session/status`（busy id 全集，`u0_http_bridge.py:1041-1052`） | 渲染层可轮询核真相（D-div 证据），**不依赖桥事件单向流** |
| 收敛呈现 | 消息块终态组件（AgentSessionMessages 消息状态呈现位） | 「状态未知/中断」终态 + 重试按钮；不谎报 success |

### 1.4 误伤面

- **慢回合**（LLM 长思考无流输出）：lastStatus=processing 但核侧**有活动证据**（busy/事件流活跃）→ D-div 的 E_idle 条件不满足 → 不误伤。D-ack 阈值 90s 已 > 实测最坏受理 59.6s×1.5。
- **委派长回合**（subagent 运行中父回合 processing）：核 busy + subagent 事件活跃 → 不满足 E_idle → 不误伤。
- **G1/G3 缺口的影响**：渲染侧无事件级计数探针时，D-div/D-self 的「无事件」条件以桥时间线 + SNAP.n 不变为代理（R3 检出器即此口径）；R4 若落地 U-1 的计数探针可收紧。

### 1.5 与 R2/R3 病灶对应关系

- A5-r4 第二段（重连后核 idle 已知、渲染 processing 悬挂 176.2s）→ **D-div 直击**。
- mt4 强形态（session.error→≥6min 悬挂）→ error 帧到达即应终态化（现有管线应有但未收敛——R4 细勘）；D-div 兜底覆盖「连 error 帧都丢失」的更坏形态。
- **X1/X2 注入复现**（本报告 §二）：消息对在桥恢复后出现（43.6s）但 processing 悬挂至 300s 超时 → **D-self + D-div 双触发**（server.connected 在场 + 核 idle + processing）。

### 1.6 R4 红先证计划（消融回红）

- 红：注入场景（kill 桥）下无 K-d → 轮 300s 超时 + snap_hist 全 processing（**已由 R3 X1/X2 实测坐实**——R4 直接复用为 pre-fix 红证据）。
- 绿：K-d 实施后同场景 → 悬挂 ≤ T_div+ε 收敛为「中断/未知」终态，可重试。
- 消融回红：摘除哨兵 → 回红（同场景复挂）。
- F16 复核：收敛帧送显时序（e3_onscreen_criterion 口径）。

---

## 二、K-c 帧预算哨兵（副案）

### 2.1 机制（映射 E2 对标）

- **A-6 洪峰抑制窗**（`server-sync.tsx:536` 启动 1.5s 吞 refresh）+ **A-7 队列限速让出**（`queue.ts:50-73` take(2)+tick）：K-c 的翻涌处置 = **限制单位时间动画重绘预算**，不是加快投影。
- **A-5 先绘后填**（`bootstrap.ts:59-76` waitForPaint）：塌缩处置方向 = 强制周期送显保过程可见。
- 预算双口径（spec §六附 CP5 实值）：送显帧预算 8.33ms@120Hz（F16.E1 实测）；面板帧预算 500ms（`cadence.ts:21` PANEL_SAMPLE_INTERVAL_MS，参照口径）。

### 2.2 触发判据（检出器已实现）

**F1 翻涌窗判据**（治饱和动画翻涌）：

```
F1(trigger) ⇔ 连续 ≥2 个翻涌窗
  翻涌窗 = 滑窗 W=2s 内送显帧数 ≥ F_hi
  F_hi = 200 帧/2s（=100fps）
  标定算式：120Hz 物理上限 240 帧/2s × 0.83；R2 实测翻涌段 = 100~120fps 持续
            （B2/B4/B5 委派后 r3-r8 段）；正常轮 P1 有效帧率 p50=22.7fps、
            A 臂全轮帧量 259-299/轮（≈13-19fps 均值）——200/2s 高于一切正常实测。
  处置（设计）：触发后无内容动画（spinner/指示器）降频至 ≤30fps 或暂停，
                内容帧不受限（content-aware 降频）。
```

**F2 塌缩窗判据**（治流式粒度塌缩）：

```
F2(trigger) ⇔ 生成相位 frames_per_delta < 0.5 ∧ 该相位 text.delta 数 ≥ 10
  标定：fpd<0.5 = R2 §3.1 原判线（8/75 轮，极值 57 deltas→1 送显）；
        deltas≥10 排除短回合噪声（R2 实测塌缩轮 deltas 12~57）。
  处置（设计）：强制周期送显——每 M=5 个 delta 或每 X=500ms 提交一次渲染 commit
                （opencode event-reducer 的 delta 追加 + 侧表范式，A-3）。
```

### 2.3 作用点

| 环节 | 落点 |
|---|---|
| 翻涌源（动画驱动） | spinner/指示器组件（SubagentBlock/消息进行态指示）——R2 U-1 探针 4（rAF 触发源采样）R4 前先行定位驱动元素 |
| 帧预算观测 | F16.E1 口径（`e1_tracing_frames.py` 送显帧序列）；产品内等效 = rAF 节拍计数器（渲染层 hook） |
| 塌缩归因（前置） | **G1 缺口未闭合**：塌缩在桥 flush 还是渲染批处理未定——R4 须先落 U-1 计数探针定归因，再选作用点（桥 SSE flush 节奏 or React commit 批处理） |

### 2.4 误伤面

- F1：正常快速滚动/用户交互驱动的瞬时高帧率——限 2 个连续翻涌窗（4s 持续）+ content-aware（内容帧不限）→ 交互瞬态不误伤。
- F2：低频 delta 本来就该 1:1 送显的回合（deltas<10）不触发。

### 2.5 与 R2 病灶对应

- B 臂 r3 后 100~120fps 持续翻涌（帧量 8~25× 事件量）→ F1。
- 8/75 轮 57 deltas→1 送显（过程被抹平）→ F2。
- **X1 r4 的 5211 帧悬挂 spinner（15.8fps 均值）不触发 F1**（它不是翻涌而是悬挂动画）——F1 与 K-d 正交，佐证两候选分工。

---

## 三、K-a / K-b（降级保留案）

### 3.1 降级理由（R2/R3 实证）

- R1 79 轮 + R2 分析 + R3 18 轮（X1/X2/Y1/Y2 各 6 轮中已完成部分）：**SP4 长任务 lt=0 全批**（无全量重解析阻塞）、**无双渲染/重复块症状样本**、委派链路段C 60~310ms（快）。K-a/K-b 的靶症状（REPLACE 阻塞、双渲染竞态）零实证。
- E2 结论（§五.1）：SP3 病灶在 opencode 无对应物——若未来显形，最低成本路径 = **REPLACE 前差集化 + id 级幂等**（A-3/A-4/A-10），无需版本号协议。

### 3.2 保留设计（要点）

- **K-a**：桥层合成 touched/版本语义（A-1，`EurekaAgentService.ts:3579-3582` restored 打标扩展）→ 渲染层 `AgentMessageDataSource.ts:347-376` 对账桥消费；或渲染层行对账（A-2，key+深比较复用引用，React 侧 = 稳定 id + React.memo 粒度对齐块 id，`messageThunk.ts:1175` messagesReceived 前后 id diff）。
- **K-b**：`AgentMessageDataSource.ts:290-338` existingBlockIds 去重雏形升级为逐条 id 幂等（A-4）+ 鲜度门控 sync（A-10，15s 内新鲜不 force 重拉）。
- **升级条件**：出现 ≥1 例 REPLACE 阻塞实证（lt>0 且归因 SP4）或双渲染症状样本 → 升主案。

---

## 四、判据区分力实测（检出器 = `f17_r3_detector.py`；红先证 = `f17_r3_redfirst.md`）

> 检出器 = **离线原型**（读 run json + snap_hist + 桥时间线），验证设计判据可机判与区分力；**非产品实现**。

终值（104 轮 = R1 79 + R3 25）：

| 判据 | 区分力 |
|---|---|
| K-d（D_ack/D_div/D_self 汇总） | 注入轮 **2/2 检出**（D_ack+D_self）；自然悬挂轮 A5-r4 检出（降级口径）；正常轮 **0/101 误报**；子判据形态分工：D_self = 终态事件丢失型主判据（X 型）、D_div = idle 补发在场型（A5-r4 型，X 型正确不触发——idle 证据本身丢失）、D_ack = 可见证据死窗 |
| K-c F1 | 翻涌窗 21 轮触发（R2 已知 18 + Y 新增 3）；A1-A3 全轮零触发；**注入悬挂轮不触发（正交实证）**；窗级语义边界：轮均帧量高 ≠ 触发（须窗峰 ≥200/2s ×连续 2 窗） |
| K-c F2 | R1 双源对齐 **8/8**（=R2 独立结论）；R3 Y 轮不可评估（delta 抑制聚合，G1 缺口维持） |
| 红先证 | RED（反事实 4 断言）全按期望失败 ✓ / GREEN（正向 6 断言）全过 ✓；首跑抓到 D_ack v1 假红 1 例（X1-r5 快轮，v2 修正归零——工艺案例入册候选） |

---

## 五、R4 授权门需求（不实施）

| 项 | 是否触 | 说明 |
|---|---|---|
| 产品码改动 | **是**（K-d 主案） | 渲染层 messageThunk.ts / BlockManager.ts / 消息状态组件 + 可能主进程 GES 转发 |
| `public/**` 契约 | **否**（K-d/K-c 均渲染层内部）；K-a 若走桥层合成 touched 语义**可能触**（事件帧契约 → s0601） | K-d 触发条件不新增事件类型（消费既有 session.status idle + message.updated），不动契约 |
| 文件级冲突 | **messageThunk.ts 与 F19 写面重叠** → R4 须与 F19 串行（spec §7.3 预判命中，2026-10-05 F19 E4/E5 当日仍在改此文件） | 人类指挥排序 |
| 授权 | `[V]` 人类显式授权（Task 4.3） | Q-F17-3 |
