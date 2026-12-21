# f35 B0 · 技术设计（播放器 / 资产 / 节流 / 无障碍 / 品牌音）

> **性质**：设计基线，不是实施计划、不是证据。所有「建议」均标注替代项与否决理由；**默认值一律列为待裁**，不自行定死。
> **约束**：不新增重大依赖（优先系统 / WebAudio 轻量方案）；不写产品代码；不启动实例。

## 一、播放器选型

| 方案 | 依赖 | 延迟 | 音量/静音 | 品牌可控 | 结论 |
|---|---|---|---|---|---|
| **A. Web Audio API（`AudioContext` + `decodeAudioData` + `AudioBufferSourceNode`）** | **零依赖**（Chromium 内建） | 低（预解码后 ~ms 级） | 完全可控（`GainNode`、master/per-class） | 高（任意自合成资产） | **推荐** |
| B. `HTMLAudioElement` 池 | 零依赖 | 中（`play()` 复用有抖动，首次解码有毛刺） | 可控（`volume`） | 高 | 备选（实现更简，但节流后仍可能爆音/重叠，不做首选） |
| C. 主进程原生播放（Electron / OS API） | 零依赖但需 IPC | 高（往返 + 设备差异） | 需自建 | 低（多数只能播系统音） | 否决（事件源全在渲染层，跨进程只会增加失步） |
| D. 系统提示音（Windows `MessageBeep` / `shell.beep`） | 零依赖 | 低 | **不可控**（跟随系统音量/主题） | **无**（与 f30 品牌无关） | **仅作降级兜底**（资产加载失败时可选） |
| E. 第三方库（howler / tone / use-sound） | 新增包 | 低 | 可控 | 高 | 否决（B0 目标为轻量；本需求只需 play/stop/gain，自建 ~120 行足够） |

**选型建议（待裁 D1）**：A。理由：零依赖、与渲染层事件同线程、可控节流与优先级；`AudioContext` 在 Chromium/Electron 41 稳定可用。

### 1.1 发声位置（渲染层，不做主进程）

- 全部 MVP 事件源均在 renderer（见 `event_inventory.md`），主进程播放会引入 IPC 延迟与「视觉已变、声音未到」的失步。
- 唯一例外是「窗口最小化 / 失焦」时 Chromium 可能节流定时器；**但 `AudioContext` 播放不受定时器节流影响**（播放由音频线程驱动），故仍选渲染层。

## 二、架构：单一 SoundBridge（防多点漂移）

```
事件源（各既有 choke point）
  → emitSoundEvent({ id, class, priority, dedupeKey? })   // 纯事件，不直接播
  → SoundBridge（唯一播放器持有者）
      ├─ 门控：静音 / 音量 / 焦点 / Madoka 启闭 / 无障碍
      ├─ 去重：dedupeKey + 冷却 + 全局最小间隔
      ├─ 调度：优先级抢占 + 并发上限 + 突发聚合
      └─ 播放：AudioContext → GainNode → destination
```

**硬约束（对应 f26「单一状态源」纪律）**：

1. **唯一 `AudioContext` 实例**、唯一 `play` 出口；组件层**禁止**直接 `new Audio()` / `new AudioContext()`。
2. **唯一事件枚举**（`SoundEventId`）与**唯一 资产映射表**（id → 文件 + class + 默认增益）；新增事件必须同时改两处，并有契约测试（`test_plan.md A1`）。
3. **配置单一源**：`settings.soundscape`（持久化），运行时只读镜像；禁止组件各自维护静音态。

### 2.1 事件适配器（不改既有业务逻辑）

适配器只在既有 choke point 旁**追加一行 emit**，不改变原逻辑；每个事件附 `dedupeKey`：

| 事件 | 建议 dedupeKey |
|---|---|
| P-01 回合完成 | `turn:{topicId}:{lastMessageId}` |
| P-02 裁决到达 | `question:{signal_id}`（无则 `question_id`） |
| P-03 工具拒绝/失败 | `tool:{toolCallId}` |
| P-04 流错误 | `stream:{topicId}:{turnSeq}` |
| O-01 / O-02 启闭 | `madoka:{phase-transition}`（过渡期锁已由 `decideToggle` 保证） |
| O-07 裁决提交 | `decision:{question_id}` |

## 三、资产与许可

### 3.1 资产策略：**自合成，零外部素材**

- **理由**：① 无许可风险（不引入第三方音效库/采样）；② 与 f30 品牌一致（见 §8）；③ 可复现（脚本生成，哈希可钉）。
- **生成方式**：确定性合成脚本（Python `numpy` 或 Node `OfflineAudioContext`，**只在资产批运行，不进产品依赖**），产物入 `assets/audio/`，并保存 `manifest.json`（id / 文件名 / 时长 / 峰值 / 生成脚本版本 / SHA-256）。
- **生成脚本落点**：随实现批决定（建议 `scripts/gen_soundscape_assets.*`），**B0 不创建**。

### 3.2 格式与规格

| 项 | 规格 | 理由 |
|---|---|---|
| 容器/编码 | **WAV（PCM 16-bit 单声道 44.1kHz）** | 解码无歧义、时长极短时体积极小；避免 OGG/MP3 的编码器延迟 |
| 时长 | 操作音 80–180ms；提示音 250–700ms | 短促不拖尾（操作音 >200ms 会明显拖慢手感） |
| 峰值 | ≤ **-1 dBFS** | 防削波 |
| 响度 | 资产级目标 ≈ **-20 ~ -23 LUFS**（短音按 `EBU R128` 短时窗） | 与系统提示音并置不突兀 |
| 采样率 | 44.1kHz（不重采样） | 避免重采样引入预回声 |

> 若后续需要压缩包体，可切 **Opus/WebM**（Chromium 原生支持），但 B0 不建议：本项目 9 个短音的 WAV 合计预计 < 200KB，压缩收益不足以换取解码差异。

### 3.3 包体预算

| 项 | 预算 |
|---|---|
| 9 个 MVP 资产（WAV，平均 ~10–20KB） | **≤ 200KB** |
| `manifest.json` + 映射表 | < 5KB |
| 代码（bridge + adapters + settings + UI） | < 25KB（未压缩） |
| **新增 npm 依赖** | **0** |
| **dist 增量** | **≤ 300KB** |

## 四、去重 / 节流 / 优先级（防骚扰的核心）

### 4.1 参数（建议值，B3 可调）

| 参数 | 建议 | 说明 |
|---|---|---|
| 同类冷却（per event id） | 800ms | 同一事件短时间重复不重播 |
| 操作音冷却（per class） | 120ms | 快速点击不连发 |
| 全局最小间隔 | 100ms | 任意两音之间留缝，避免糊成一团 |
| 突发聚合窗口 | 500ms | 窗口内同类事件合并为一次（主要针对 P-06 后续项） |
| 最大并发声部 | 3 | 超出时按优先级淘汰最低者 |
| 同 dedupeKey 去重 | 2s | 防补拉/重放（P-02 必需） |
| 错误抑制窗口 | 1500ms | P-03/P-04 同回合只响一次最高优先级 |

### 4.2 优先级与抢占

`P0（裁决/拒绝/错误） > P1（完成/启闭） > P2（操作） > P3（环境）`

- 高优先级事件到来时：若已达并发上限，**停止最低优先级声部**（`source.stop()` + 短淡出 20ms，防爆音）。
- **禁止**：高优先级事件被冷却窗口吞掉（冷却只作用于同 id / 同类，跨类不抑制）。

### 4.3 去重键生命周期

- `dedupeKey` 只在**内存 LRU（上限 256）**中保留 2s，不持久化（重启归零）。
- **失败关闭**：key 生成失败（无 id）时**允许播放**但记 debug 日志，不因缺 key 而静默丢事件。

## 五、焦点 / 静音 / 音量

### 5.1 已有事实

- 焦点判定已存在：`utils/window.ts:1-3`（`document.hasFocus()`）。
- 设置面已有「通知」分组可挂载：`pages/settings/GeneralSettings.tsx:310-331`；持久化模式已有先例：`store/settings.ts:236-241` + 默认值 `:425-429`。

### 5.2 建议模型（待裁 D2 / D5）

```ts
settings.soundscape = {
  enabled: boolean,          // 总开关
  masterVolume: number,      // 0..1
  classes: {                 // 分类开关 + 增益
    operation: { enabled: boolean; gain: number },
    notification: { enabled: boolean; gain: number },
    error: { enabled: boolean; gain: number }
  },
  focusPolicy: 'always' | 'unfocused-only-for-notification'
}
```

- **总开关优先于分类**；分类优先于事件。
- **静音 = 不创建/不恢复 `AudioContext`**（而非音量为 0），避免后台空转。
- **音频上下文恢复**：Chromium 自动播放策略要求用户手势；`AudioContext` 初始可能为 `suspended`，必须在**首次用户交互**（点击开关/发送消息）时 `resume()`。这是本设计最容易失败的环节，测试计划单列（`test_plan.md B6`）。

### 5.3 与 OS 通知的关系（**必须处理的重复音源**）

- 现状：`main/services/NotificationService.ts:7-20` 使用 Electron `Notification`，**未传 `silent`** → Windows 会播放系统提示音。
- 若 f35 同时为工具审批播自定义音，会出现**双响**。
- 处置选项（待裁 D4）：① f35 启用时给 Electron 通知加 `silent: true`；② 保留系统音、f35 在窗口聚焦时不播；③ 接受重叠（不推荐）。
- **注意**：`types/notification.ts:22` 已有 `silent?: boolean` 字段，但主进程未透传——这是既有缺口，f35 若要方案①需改主进程一行（**属 B2 实现范围，B0 只登记**）。

## 六、Madoka 启闭联动

**原则：音景是 Madoka 的子部分**（`AGENTS.md §5.4`；`test_reports/t5/b0/f26.md §1.1`）。

| 状态 | 音景行为 |
|---|---|
| `phase = idle` 且 `madokaEnabled = false` | **完全静默**（chatbox 态无 eureka 音景；设置入口是否可见见待裁 D5） |
| 点击开启（`engaging`） | **armed**：播放 O-01 起手音（此时 `enabled` 尚未翻转，必须提前 arm） |
| `arriving` / `idle` 且 enabled | 正常：MVP 事件全部可用 |
| 点击关闭（`leaving`/`searching`/`to-chatbox`） | 播放 O-02；**过渡结束即 disarm** |
| `error`（engage 失败） | 播放 P-04 类错误音（复用 error 资产，不新增） |

- **不得**在 chatbox 态播放 eureka 语义音（否则破坏「关 = 纯 chatbox」的层语义）。
- **不得**因启闭而卸载音频引擎（会丢设置与已解码缓冲）；只 disarm 门控。
- **与 f26 的单一状态源一致**：音景只**读** `settings.madokaEnabled` + `runtime.madoka.phase`，不新增开关、不反写。

## 七、无障碍

1. **音效永不作为唯一信号**：普查已确认全部 MVP 事件均有视觉信号（`event_inventory.md §3.2`）→ 静音不丢信息。
2. **总开关 + 分类开关 + 音量**均在设置面可达、可用键盘操作；提供「试听」按钮（不依赖真实事件）。
3. **不跟随 `prefers-reduced-motion`**：该偏好表达**动效**意愿，不能推导为「不要声音」；但**必须**提供独立的静音开关（WCAG 1.4.2 的等价控制）。
4. **不使用长循环/持续底噪**（无 3s 以上循环音频），避免触发「音频控制」强制要求。
5. **紧急程度不靠音高/音量单独编码**：P0 与 P2 的区分同时体现在音色与视觉上（视觉已有），避免听障用户信息缺失。
6. **首次使用不惊吓**：默认音量保守（待裁 D2）；不使用突然的高频/jump-scare 类音色。

## 八、与 f30 品牌音的一致性（sonic tokens）

f30 已交付的品牌语义（只读引用）：`test_reports/f30/b2_logo/final/FINAL_README.md`、`test_reports/f30/b6_sidebar/D5b_animation_spec.md`。

| Sonic token | 取值（建议） | 对应 f30 品牌语义 |
|---|---|---|
| 音色族（timbre） | 正弦/三角基音 + 短噪声瞬态（软槌感） | 「E／A-sliced-e」几何、直角与圆弧并存 → 硬起音 + 圆润衰减 |
| 和声关系 | 开启 = 上行**纯五度**；关闭 = 下行**小三度**；完成 = 上行**大二度**双音 | 与 logo「双色信号」叙事一致（D5b §1.2） |
| 包络 | 操作音 attack 3–8ms / decay 80–150ms；提示音 attack 5–10ms / release 250–600ms | 与 D5b 过渡相位（engage 900/1050ms、leave 520/2540/700ms）**同拍但不拖尾** |
| 音高域 | 操作音 880–1320Hz；提示音 440–880Hz；错误 220–330Hz | 高=操作、中=提示、低=错误（跨事件一致） |
| 母题（motif） | 3 音短动机（E-A-E 音程关系）仅用于 O-01/O-02 与 P-01 | 「eureka」可听标识；其余事件只用单音/双音，避免到处是主题曲 |

**禁止**：使用外部影视/游戏音效采样；使用可识别为其他产品的提示音（如 Windows 默认音、Slack/微信提示音）。

## 九、降级与失败关闭（fail-safe，不 fail-noisy）

| 失败 | 行为 | 判据 |
|---|---|---|
| 资产 404 / 解码失败 | 该事件**静默**，记 warn；**不抛错、不影响主流程** | 主流程 UI 不受影响 |
| `AudioContext` 创建失败 | 全局禁用音景（内存态），设置页显示不可用原因 | 无异常冒泡 |
| `AudioContext` 长时间 `suspended` | 首次用户手势后尝试 `resume()`；仍失败则静默 | 不反复重试轰炸 |
| 设置读取失败 | 使用内存默认值（**默认静音**，保守） | 不写坏持久化 |
| 事件缺 `dedupeKey` | 允许播放 + debug 日志 | 不因去重信息缺失丢事件 |
| 多窗口（若存在） | **仅主窗口**启用 SoundBridge（其余窗口静默） | 防同一事件 N 次发声 |
| 资源/性能 | 单 `AudioContext`、预解码缓冲复用、无轮询定时器 | 空闲时无 CPU 占用 |

## 十、待裁点（呈主线程，选择题）

> 本叶**不自行拉起 question / GN-004**（纪律），仅登记。

**D1 · 播放器与依赖**
- A. **Web Audio API + 自合成 WAV（零依赖）**（推荐）
- B. `HTMLAudioElement` 池（实现更简，节流精度差）
- C. 系统提示音（`MessageBeep`，零资产但无品牌）
- D. 引入轻量库（howler / use-sound，新增依赖）

**D2 · 默认态与音量**
- A. 总开、音量 **40%**、操作音默认开（反馈最足，可能偏吵）
- B. 总开、音量 **30%**、**仅提示音默认开**（操作音默认关）（推荐：信息性优先）
- C. 默认全关，首次进入设置页时引导开启（最保守，可能无人发现）
- D. 总开、音量 40%、仅 P0 类（裁决/拒绝/错误）默认开

**D3 · MVP 范围**
- A. 9 项（本清单 MVP 全集）（推荐）
- B. 6 项（去掉 O-03 发送、O-04 IDE drop、O-07 提交；只留启闭 + 完成 + 裁决 + 拒绝/错误）
- C. 全量 17 项（含后续项，重音风险高）
- 子项（可单独裁）：P-03 是否区分 `tool_rejected`（治理拒绝）与 `tool_failed`（普通失败）为两种音色？

**D4 · 与 OS 通知音的关系**
- A. f35 启用时把 Electron 通知设 `silent: true`（单音源，需改主进程一行）
- B. 保留 OS 系统音；f35 仅在**窗口聚焦**时播自定义音（零主进程改动）
- C. 两套都开（不推荐：双响）

**D5 · 启闭联动与焦点策略**
- A. 音景随 Madoka 关**完全静默**（含设置入口隐藏）；提示音始终播（推荐，层语义最纯）
- B. 音景随 Madoka 关静默，但设置入口常驻（可预配置）
- C. 音景不受 Madoka 启闭影响（chatbox 也发声；**与「关 = 纯 chatbox」冲突，不推荐**）
- 子项：`focusPolicy` = 始终播 / 仅失焦播提示音（操作音始终播）
