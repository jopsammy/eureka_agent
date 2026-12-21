# f35 B0 · 双通道测试计划（通道 A + 通道 B）

> **性质**：计划面（B0 不执行任何测试）。本文件是 B3 的执行蓝图，**两通道缺一不得进入人类听感验收**（`AGENTS.md §4.10 / §4.13`）。
> **铁律**：通道 B **不得只做 UI 点选**——凡行为系统（会话/治理/裁决/工具）必须走**提示词注入 → 端到端行为链 → 逐环机判**；纯 UI 形态（启闭拨动、面板拖拽）才允许以 UI 手法为主，但仍须有事件观测与器械自检。

## 〇、共同纪律（两通道强制）

| # | 纪律 | 落点 |
|---|---|---|
| 1 | **器械自检先于结论**：每案先证明「观测动作确实发生」，否则只能判「当前不可判定」，不得报产品红/绿 | §五 |
| 2 | **红先证两跑制**：新增/修改判据必须先证明能红（反事实断言 → `AssertionError`），再跑绿 | §五 |
| 3 | **单次 ≤5 分钟**；禁止无界循环/长 `sleep`；脚本内建 deadline + 资源断言 | `AGENTS.md §4.16` |
| 4 | 多实例用 `EUREKA_SPECTRUM_OFFSET`，CDP 只连本实例口；共享核/桥不重启 | `AGENTS.md §4.15` |
| 5 | 不把「视觉通过」当音效通过；不把「日志有一行」当音效通过（须同时满足事件 + 播放记录 + 门控） | 本文件 |

### 0.1 必备观测面（B2 需先提供，B3 才能观测）

| 观测面 | 形式（建议） | 用途 | 备注 |
|---|---|---|---|
| **事件日志环** | `window.__f35_soundlog`（定长 128，记录 `{id, dedupeKey, at, decision:'played'\|'suppressed:cooldown'\|'suppressed:muted'\|'suppressed:focus'\|'error'}`） | 机判「事件是否发生、是否被节流、为何不响」 | 仅 dev/test 构建暴露；生产不挂 |
| **播放事实** | 对 `AudioBufferSourceNode.prototype.start` / `AudioContext.resume` 的探针包装（CDP 注入） | 机判「确实发声」而非仅事件 | 探针必须自证被调用次数 > 0 |
| **门控状态** | `window.__f35_gate`（`{enabled, masterVolume, classGain, contextState, focusPolicy}`） | 机判静音/焦点分支 | 只读快照 |
| **视觉对账锚** | 既有 DOM：`[data-madoka-visual]`、`[data-agent-working]`、`[data-recovery-bar]`、`[data-cluster-stat-completed]`、工具块 ERROR 态 | 逐环对账（声音 ↔ 视觉同源） | 复用既有锚，勿新造 |

> **器械自检（元）**：上述三面若任一不可用（`undefined`），B3 **不得**评价音效，判「当前不可判定」并上报。

---

## 一、通道 A：过饱和机械化测试（受控环境）

### A1 · 事件契约完整性（静态 + 单测）

**断言**：`SoundEventId` 枚举 ⊆ 映射表；映射表 ⊆ 枚举（双向相等）；每个 id 有 `class / priority / asset / defaultGain`；`event_inventory.md` 的 MVP 9 项**全部**在枚举内。

- RED：故意从映射表删一条 → 断言失败。
- GREEN：全量映射 → 通过。
- 判据形态：集合相等（不是「包含」）。

### A2 · 播放引擎单测（mock `AudioContext`）

| 用例 | 期望 |
|---|---|
| 总静音 | 不创建/不 `resume` 上下文；`play` 调用数 = 0 |
| 分类静音 | 该类 `play` = 0，其余类正常 |
| 同类冷却 | 两次同 id 间隔 < 800ms → 第二次 `suppressed:cooldown`，`play` = 1 |
| 全局最小间隔 | 不同事件间隔 < 100ms → 后者被推迟或丢弃（策略二选一须在实现中钉死） |
| 并发上限 | 第 4 个并发 → 最低优先级被 `stop()`，高优先级存活 |
| 优先级抢占 | P0 到来时 P2 停止，P0 播放 |
| dedupeKey 2s | 同 key 二次事件 → suppressed；不同 key → 播放 |
| 缺 key | 仍播放，不抛错 |
| 解码失败 | 静默 + warn，不抛错 |
| `AudioContext` 构建失败 | 全局禁用，不冒泡 |

- **RED 先证**：每个用例先写反事实断言（如「期望 play=1 而实际 0」）确认能红。

### A3 · 单点纪律（静态断言）

- 全仓（renderer）`new Audio(` / `new AudioContext(` / `AudioContext(` 命中数 **= 1 处**（SoundBridge 内）。
- 组件目录（`pages/**`、`components/**`）**零**直接播放调用；只允许 `emitSoundEvent`。
- `package.json` 依赖列表**无新增**音频包（对比改前快照）。
- 映射表**唯一**：`SoundEventId → asset` 只有一份定义。

### A4 · 设置契约测试

- `settings.soundscape` 结构符合 schema（enabled / masterVolume / classes / focusPolicy）；
- 默认值存在且**明确**（不依赖 `undefined` 兜底）；
- 持久化 round-trip：写入 → 重载 → 读回一致；
- 迁移：旧设置（无 `soundscape` 字段）→ 补默认值，不崩。

### A5 · 资产完整性（静态 + 数值）

- 9 个 MVP 资产存在；`manifest.json` 与文件一一对应；SHA-256 匹配；
- 时长 / 峰值 / 采样率符合 `design.md §3.2`（峰值 ≤ -1 dBFS；操作音 ≤ 200ms）；
- 无静音文件（RMS > 阈值，防「生成了空文件」假绿）；
- 许可登记完整（全部为项目自生成，无第三方采样）。

### A6 · 启闭门控（逻辑单测，不启实例）

- `madokaEnabled=false` 且 `phase=idle` → 所有 eureka 事件 `suppressed:muted`；
- 点击开启瞬间（`enabled` 尚未翻转）→ O-01 **允许**播放；
- `leave` 过渡结束 → disarm；过渡期间 O-02 允许一次；
- `phase != idle` 时重复点击 → 无第二次发声（过渡锁）。

### A7 · 包体与性能预算

- dist 增量 ≤ 300KB；
- 空闲 60s 内 `SoundBridge` 无定时器轮询（无 CPU 占用）；
- 预解码在首个用户手势后一次性完成，不阻塞输入。

### A8 · 红先证留痕

每个新增判据必须有两跑记录：RED（反事实 → AssertionError）+ GREEN（正向 → 通过），落 `test_reports/f35/b3/channelA/`。

---

## 二、通道 B：机械活测（MDLT · 真实运行路径）

> **通过标准**：提示词注入驱动真实 eureka 行为 → 行为链各环（事件发生 / 门控 / 播放 / 视觉）逐环机判一致。

### B1 · 回合完成（P-01）

| 项 | 内容 |
|---|---|
| 触发路径 | 打开 eureka 会话，向输入框注入一条短提示词（原生 setter + `input` + `Enter`；沿用既有注入配方），等待回合收敛 |
| 逐环机判 | ① 注入内容在核侧可检索（注入自检）；② `[data-agent-working]` 由存在 → 消失；③ `__f35_soundlog` 出现 `turn_complete` 且 `decision='played'`；④ 播放探针 `start` 调用 +1；⑤ 时序：声音事件时间 ≥ 工作指示器消失时间 − 200ms 且 ≤ +1500ms |
| 反例保护 | 中途 abort 不算完成：若为 abort，应走 P-04 或静默，**不得**出现 `turn_complete` |
| 器械自检 | 注入文本可在核消息中查到；`__f35_soundlog` 非 `undefined`；探针 `start` 计数可读 |

### B2 · 提呈裁决（P-02，**最关键**）

| 项 | 内容 |
|---|---|
| 触发路径 | 注入需要人类裁决的提示词（如触发 `governance_submit` / 请示卡），或复用既有 U6 探针制造 question_card |
| 逐环机判 | ① 核/桥证据显示请示已挂起；② UI 出现 `U6QuestionCard`（DOM 命中 > 0）；③ `__f35_soundlog` 中 `decision_required` 恰好 **1 次**（`dedupeKey=question:{signal_id}`）；④ **补拉重放**（切会话/刷新）**不得**再次发声；⑤ 播放探针 +1 |
| 反例保护 | 重复补拉、页面重挂载、`awaitingReconciled` 重放 → 仍为 1 次 |
| 器械自检 | card 锚点命中 > 0（**若为 0，不得报「缺音效」**，先判面板未挂载/数据断链） |

### B3 · 工具拒绝 / 治理拦截（P-03）

| 项 | 内容 |
|---|---|
| 触发路径 | 注入让 agent 写受保护路径（如 `public/` 或沙箱受保护文件）的提示词 → 触发 A3 deny |
| 逐环机判 | ① 核日志出现 `action.action=deny`（或 U1 `decision=deny`）；② 工具块呈现 ERROR 态；③ `__f35_soundlog` 出现 `tool_rejected` **1 次**；④ 目标文件 MD5 不变（未被写）；⑤ 播放探针 +1 |
| 反例保护 | 同回合若随后流错误，错误抑制窗口内只允许一条最高优先级；不得 P-03 + P-04 双响 |
| 器械自检 | deny 证据可查；工具块锚点命中 > 0；`__f35_soundlog` 可读 |

### B4 · 流错误 / 超时（P-04）

| 项 | 内容 |
|---|---|
| 触发路径 | 注入触发模型/流失败的场景（可用已知失败 provider 或中断桥接，按既有故障注入手法） |
| 逐环机判 | ① 错误块出现；② `__f35_soundlog` 出现 `turn_failed` 1 次；③ **不得**同时出现 `turn_complete`；④ 播放探针 +1 |
| 反例保护 | abort 与 error 必须区分（`isAbortError` 分支） |
| 器械自检 | 错误块锚点命中 > 0 |

### B5 · IDE 拖拽落位（O-04，纯 UI 形态 + 事件观测）

| 项 | 内容 |
|---|---|
| 触发路径 | 在 IDE 文件树节点派发 `dragstart`（携带 `application/x-ide-ref`）→ 在引用条派发 `drop`（或 CDP 真实拖拽） |
| 逐环机判 | ① chip 出现（DOM 命中 +1）；② `__f35_soundlog` 出现 `ide_ref_dropped` 1 次；③ 播放探针 +1 |
| 反例保护 | 仅 `dragstart` 不 `drop` → **不得**发声（O-05 为后续项） |
| 器械自检 | 文件树节点锚点命中 > 0；chip 容器锚点命中 > 0 |

### B6 · Madoka 启闭 + 静音 + 焦点（O-01 / O-02 / 门控）

| 项 | 内容 |
|---|---|
| 触发路径 | 点击 `MadokaSwitch` 开启 → 观察；再点击关闭；然后在设置中总静音，重复开启 |
| 逐环机判 | ① 开启：`[data-madoka-visual]` 由 `engaging`→`arriving`→`eureka`；`__f35_soundlog` `madoka_engage` 1 次；② 关闭：`leaving`→`searching`→`to-chatbox`→`chatbox`；`madoka_disengage` 1 次；③ 过渡期内重复点击 → **无**第二次事件（`decideToggle=locked`）；④ 静音后开启 → `suppressed:muted`，播放探针 **0** 增量；⑤ 失焦（`document.hasFocus()=false`）→ 按 `focusPolicy` 分支判定 |
| 反例保护 | 关闭后 chatbox 态触发发送消息 → **不得**有 eureka 音（D5-A/B 口径） |
| 器械自检 | `[data-madoka-visual]` 命中 > 0（**命中 0 = 观测动作未发生，禁止判产品缺陷**）；`__f35_gate.contextState` 可读 |

### B7 · 长任务 / 子代理（P-06，后续项 · 覆盖预留）

| 项 | 内容 |
|---|---|
| 触发路径 | 注入触发 subagent 委派的提示词 → 等待终态 |
| 逐环机判 | ① 委派行/集群树统计变化；② 若启用 P-06：同窗口内 N 个子代理终态聚合为 **1 次**；③ 不与 `turn_complete` 同帧双响 |
| 反例保护 | N=3 子代理 → 事件数 ≤ 1（聚合） |
| 器械自检 | 集群统计锚点命中 > 0 |

### B8 · 回归：不误报（静默路径）

| 场景 | 期望 |
|---|---|
| 纯 chatbox（Madoka 关）日常对话 | eureka 音 0 次 |
| 设置页来回切换（非说话） | 0 次 |
| 轮次进行中（长回答） | 不得提前 `turn_complete` |
| 页面刷新 / 会话切换 / 补拉 | `decision_required` 不重复 |

---

## 三、逐环判据表（机判，禁止开放描述）

| 环 | 判据形式 | 反例 |
|---|---|---|
| 注入发生 | 注入文本在核消息/DB 可检索 | 文本缺失 = 注入未发生 |
| 行为发生 | 核事件 / 工具块 / 会话状态变化 | 仅 UI 动画 = 不算 |
| 事件发生 | `__f35_soundlog` 有对应 id | 仅视觉变化 = 不算 |
| 门控正确 | `decision` ∈ `{played, suppressed:*}` 且与设置/焦点一致 | `played` 但静音 = 缺陷 |
| 真实发声 | 探针 `start` 计数增量 = 1 | 计数不可读 = 不可判定 |
| 去重 | 同 key 2s 内计数 = 1 | 2 次 = 缺陷 |
| 节流 | 高频触发 10 次 → 播放 ≤ 2 | 10 次全播 = 缺陷 |
| 视觉对账 | 声音时刻与视觉变化同回合（时序窗） | 隔回合 = 缺陷 |

---

## 四、已知陷阱清单（B3 必读）

| # | 陷阱 | 判法 / 规避 |
|---|---|---|
| 1 | **自动播放策略**：`AudioContext` 初始 `suspended`，无用户手势则永不发声 | 器械自检读 `contextState`；若 `suspended`，先派发真实点击再测 |
| 2 | **OS 通知双响**：Electron `Notification` 未传 `silent`（`main/services/NotificationService.ts:7-20`） | 测 P-03 时同时观察系统音；按 D4 裁决结论判定 |
| 3 | **补拉重放**：`useU6AwaitingPull` 每次挂载都会补拉（`:79-92`）→ 天然重音源 | 必须用 `signal_id` 去重；B2 专测 |
| 4 | **多 `setTopicLoading(false)`**：`messageThunk.ts:321/1663/1860/2888` 均置 false | 只认流的 `finally`（`:1663`）；误挂其它点会假完成 |
| 5 | **主进程 bundle 不热加载** | 若 D4-A 改主进程，必须重启 dev 再测（`AGENTS.md §4.13` 陷阱⑤） |
| 6 | **DOM 锚点 0 命中** | 先判「观测动作未发生」，不得直接报「音效缺失」（D-B5-1 前科） |
| 7 | **`prefers-reduced-motion` ≠ 静音** | 不得把 reduced-motion 当静音判据；用独立静音开关 |
| 8 | **窗口失焦节流** | 渲染层 rAF 可能 ~1Hz；音效判定改用 `__f35_soundlog` 时间戳，不依赖动画帧 |
| 9 | **CDP 注入 Enter 被 busy 吞掉**（OB-8） | 优先走桥接 prompt 通路；注入后先验证文本已入会话 |
| 10 | **资产 404（offset 构建）**：静态资源路径可能随 outDir 变化 | 先断言 `fetch(asset).ok`，再做音效判定 |
| 11 | **HMR 重建 SoundBridge**：可能产生第二个 `AudioContext` | 自检 `AudioContext` 实例计数 = 1 |
| 12 | **多窗口**：若同时开多个 renderer → 重复发声 | 只允许主窗口 armed；自检 `armed windows = 1` |

---

## 五、器械自检 + 红先证（每案必填）

### 5.1 器械自检模板

```yaml
case: B2
observation_actions:
  - inject: "文本在核 session message 中命中: true/false"
  - dom: "U6QuestionCard 命中数: N (>0 才成立)"
  - soundlog: "window.__f35_soundlog 类型: array/undefined"
  - probe: "AudioBufferSourceNode.start 计数: N (可读?)"
verdict_if_any_false: "当前不可判定（不得报产品红/绿）"
```

### 5.2 红先证两跑模板

```yaml
judge: "decision_required 恰好 1 次"
RED:  "断言 count == 2（反事实）→ 期望 AssertionError，实际: <粘贴>"
GREEN:"断言 count == 1 → 期望 PASS，实际: <粘贴>"
conclusion: "判据非恒真（能红）；可用于判绿"
```

> **未完成红先证的判据不得用于报绿**（`AGENTS.md §4.13` 红先证全案强制）。

---

## 六、执行边界（B3 前置）

1. **B2 必须先交付观测面**（`__f35_soundlog` / `__f35_gate` / 探针点），否则 B3 无法机判。
2. **B3 不得在 B0/B1 未闭合时启动**；不得以「先听听看」代替机判。
3. 人类听感终验 `[V]` 只做机器不可替代部分（音色是否悦耳、是否惊吓、品牌感）；**功能性问题不得推给人类重复手测**。
4. 单轮 ≤ 5 分钟；超时拆分为多轮独立跑；不得为「等窗口」放行。
