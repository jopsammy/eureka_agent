# f35 W3-F · 设计简报（D1–D5 裁决对齐 + 四锚补齐）

> **一句话**：按人类 2026-11-04/05 F35 D1–D5 裁决，把 f35 从「B0 设计草案」推进到「四锚齐 + 可执行设计」——**D1 核实 pytheory 可用但仅限资产生成期**；**D2 默认 100% 全开 + 总/分类/事件可调可持久**；**D3 17 项全做 + 20 个可播声音逐音审批**；**D4 屏蔽 OS 音、eureka 声=自有声音**；**D5 chatbox 只留「输出完成/异常」两音**。**本波不写产品码、不跑 live、不做人类听感签收。**

---

## 〇、元信息

| 项 | 值 |
|---|---|
| 批次 | **W3-F**（f35 四锚 + 设计叶；S5_REPLAN_v2 §五） |
| 日期 | 2026-11-08 |
| 角色 | f35 设计叶（主线程内联执行；未拉起 subagent） |
| 上游裁决 | `DECISION_ALIGNMENT.md` 03 卷 f35-D1~D5；`volume_03_alignment.md` §二 f35-D1~D5；`S5_REPLAN_v2.md` §五 W3-F / §九 X-F35；`_shared_brief.md` §13 |
| 上游设计 | `test_reports/f35/b0/{package,event_inventory,design,test_plan}.md` |
| 上游代码事实 | cherry 1.9.13 定向改造区 + `modules/模块8_IDE协同面` 只读普查（2026-11-08 复核行号） |
| 唯一写面 | `.trae/specs/f35-ux-soundscape/**`（四锚 + `ledger/w3f_design_brief.md`）+ `test_reports/f35/w3f/**`（证据） |
| 未触碰 | `current-note.md`、`public/**`、用户 `DECISION_SHEET.md`、`.opencode/rules/**`、`.eureka/**`、cherry/modules 产品码、其它支线四锚 |
| 三值总标 | **未闭合**（设计面 = 已闭合；验证面 = 未闭合；人类听感/逐音审批 = 未开始） |
| wall | **静态设计 + 离线探针**；未启 dev/核/桥/浏览器；未注入会话；单次探针 ≤60s；无 live；无产品码 |

---

## 一、四锚缺口与本波补齐

### 1.1 缺口（W3-F 开工前）

| 锚 | 状态 | 说明 |
|---|---|---|
| `spec.md` | 有（v1） | 立项目的/内容/判据草；未吸收 D1–D5 |
| `topology.md` | **缺** | 无工作图/点级矩阵/冲突图/独立集/委派/调度 |
| `tasks.md` | 有 | B0–B4 批次 + 台账；B0 三值仍写「未开始」 |
| `checklist.md` | **缺** | 无判据→证据映射/检查点/双通道要点 |
| `note.md` | 有（B0 段） | 已登记 B0 设计交付；未登记 D1–D5 裁决与四锚补齐 |

### 1.2 本波动作

| 动作 | 落点 | 性质 |
|---|---|---|
| 新建 `topology.md` | f35 目录 | 结构面：W3-F 设计点 / W4-P4 实现点 / W9 人类审批点的依赖与冲突 |
| 新建 `checklist.md` | f35 目录 | 证据面：FC1–FC14 判据→独立证据映射、CP0–CP2、双通道要点 |
| `spec.md` 追加 §六 | f35 目录 | **append-only**：D1–D5 裁决对齐 + 17 项范围 + 关键边界；不改原文 |
| `tasks.md` 追加 §四 | f35 目录 | **append-only**：W3-F 批次、B0 状态校正、B1 门说明、W4/W9 排期 |
| `note.md` 追加 §六 | f35 目录 | **append-only**：W3-F 交接、决策、未闭合项 |
| 本简报 | `ledger/w3f_design_brief.md` | 可执行设计正文 |
| pytheory 证据 | `test_reports/f35/w3f/pytheory_probe.md` | D1 实证 |

> **不改实质**：`spec.md` 原有目的/工作内容/判据草原文保留；D1–D5 以追加段登记，不覆盖。

---

## 二、D1 · pytheory 核实结论（有证据，不凭空假设）

### 2.1 直接结论

| 问题 | 结论 |
|---|---|
| pytheory 是 JS/TS 包吗？ | **不是**。npm registry `GET /pytheory` 实测 **404**；无同名 npm 包。 |
| pytheory 是 Python 包吗？ | **是**。PyPI `pytheory`，最新 `0.57.13`，作者 Kenneth Reitz，`Music Theory for Humans`。 |
| 许可 | **MIT**（wheel 内附 `LICENSE`，Copyright (c) 2026 Kenneth Reitz）。 |
| 打包 | `pytheory-0.57.13-py3-none-any.whl`（298,536 B，**pure-python wheel**）；`Requires-Python >=3.10`。 |
| 依赖 | `sounddevice`、`scipy`、`rich>=14.3.3`；extras `live`/`link`/`diagrams`。 |
| 能否离线生成 WAV？ | **能**。`pytheory.play.save()` 走 `scipy.io.wavfile`，`sounddevice` 懒导入（实测 `import pytheory` 后 `'sounddevice' in sys.modules == False`）。 |
| 确定性？ | **能**。SINE/PLUCK/MARIMBA 两跑 SHA-256 完全一致（RNG 以音高确定性播种）。 |
| Electron 运行时可兼容？ | **不需要也不允许**。它是 Python 库，不能进 Electron 渲染层/主进程；**只在资产生成期使用**。 |
| 是否满足「原创直接合成」？ | **是**。pytheory 提供音高/音程/和声关系 + 内置合成器（sine/saw/triangle/square/FM/pluck/marimba…）+ ADSR 包络；资产由项目脚本按项目参数生成，无第三方采样。 |

> 完整命令、输出、哈希 → `test_reports/f35/w3f/pytheory_probe.md`。

### 2.2 采用方式（关键边界）

```
构建期（dev，一次性/可复跑）
  pytheory 0.57.13 + numpy + scipy
    → scripts/f35/gen_soundscape.py
    → 20 个 WAV + manifest.json + SHA-256
    → 资产入库（cherry renderer assets）
产品运行时（Electron，零 pytheory）
  cherry renderer → Web Audio API → 解码 WAV → GainNode → destination
```

- **运行时零新增 npm 依赖**（I5 保持）；pytheory 不进 `package.json`、不进 Electron 包。
- **资产可复现**：钉 `pytheory==0.57.13`、`numpy==2.3.1`、`scipy==1.16.0`（以生成器 requirements 锁）；manifest 记录生成器版本、参数、哈希。`sounddevice` 不装（仅播放）；`rich` 源码无 top-level import（仅 CLI），生成器可先不装，导入失败再补。
- **许可合规**：不分发 pytheory 代码；`THIRD_PARTY_NOTICES.md` 记录“资产由 pytheory 0.57.13（MIT）生成”+ MIT 文本；音频产物按项目自有资产。
- **风险登记**：pytheory classifier = Alpha；`numpy` 未在 Requires-Dist 直接声明（靠 scipy/sounddevice 传递）；`save()` 默认峰值 ≈0 dBFS。对应处置：钉版本、生成器显式钉 numpy、强制后处理。

### 2.3 替代方案（仅当 B2 复核推翻）

| 方案 | 说明 | 触发条件 |
|---|---|---|
| **A. 纯 numpy/scipy 自写合成器** | 正弦/三角/FM + ADSR + 包络；不依赖 pytheory | pytheory 安装/许可/复现任一不成立 |
| **B. Node/Chromium `OfflineAudioContext`** | 用 Chromium 离线渲染 WAV，与运行时 Web Audio 同源 | 需要渲染层完全同源时 |
| **C. 手写 PCM** | numpy 直接写 16-bit PCM | 仅兜底 |

> 三方案**不改变** 17 项语义、settings 契约、门控与测试计划，只换生成器；按 f35-D1 备注，**不改变设计语义 → 不升 R**，登记即可。

---

## 三、原创合成方案（音色 / 包络 / 资产管线）

### 3.1 声音设计原则

1. **信息性优先**：每条音对应一个「人类可能错过」的事态；已有视觉信号者做冗余增强，不替代视觉。
2. **单一声乐词汇**：E/A 音高族 + 三族音色（操作/提示/错误）；母题只用于启闭与回合完成，不到处是主题曲。
3. **操作音短**：瞬时操作 60–180ms；启闭母题 300–320ms（与 engage/leave 过渡同拍，不拖慢手感）；提示音 250–600ms；错误音 180–500ms。
4. **不惊吓**：错误音用低频 + 软起音，不用高频 jump-scare；默认 100% 也要靠资产响度校准，不靠用户调小。
5. **静音不丢信息**：17 项均有视觉信号（B0 普查已确认）；chatbox 两音也有视觉。

### 3.2 母题与音高关系

| 语义 | 音高关系 | 说明 |
|---|---|---|
| 开启 eureka | **E4 → A4 → E5**（上行，P4/P5） | f30 品牌「E/A 双色信号」可听化；仅 O-01 |
| 关闭 eureka | **E5 → A4 → E4**（下行，P5/P4） | O-01 的逆行；仅 O-02 |
| 回合完成 | **E5 → A5**（上行 P4） | 完成/确认；P-01 |
| 裁决到达 | **A5 → E6**（上行 P5） | 高优先、清晰但不刺耳；P-02 |
| 错误 | **E3 / A3 / C4**（低频，下行） | 与提示音音域分离；P-03/P-04 |
| 操作点击 | **E5 / A5**（高频，单音） | 短促、轻；O-03~O-06/O-09 |
| 连接 | **E4 → A3 → E3**（断）/ **A3 → E4 → A4**（恢复） | P-05 两变体 |
| 启动演出 | **E4 → A4 → E5**（PAD，长尾） | P-07；与 O-01 2s 内重叠则抑制 |

### 3.3 合成器与包络（pytheory 实测可用项）

| 用途 | Synth | Envelope | 备注 |
|---|---|---|---|
| 操作点击 | `SINE` / `TRIANGLE` | `STACCATO` / `PLUCK` | 短、干净 |
| 完成/提交 | `MARIMBA` | `MALLET` | 木质、圆润 |
| 裁决到达 | `FM` | `BELL` | 金属钟感、可辨识 |
| 错误 | `FM` / `PLUCK` | `MALLET` / `PLUCK` | 低频、暗 |
| 启闭母题 | `SINE` / `TRIANGLE` | `PLUCK` | 硬起音 + 圆润衰减 |
| 启动演出 | `SINE` | `PAD` | 长尾、不拖尾 |

> 以上均为 pytheory `Synth` / `Envelope` 枚举实测存在的值；B2 对**实际使用的每个组合**做两跑哈希（R6）。

### 3.4 参考生成管线（可执行）

```text
for each sound in manifest_source:
  if single_note:
     save(Tone.from_string(pitch), tmp.wav, synth=..., t=ms, envelope=...)
  if multi_note:
     for each note: save(...) → read PCM → apply per-note gain
     concatenate (0 gap, 3ms crossfade) → mono float32
  post_process:
     1) trim leading/trailing silence (< -60 dBFS), keep 2ms pre-roll / 10ms tail
     2) fade-in 2ms / fade-out 10–30ms (防 click)
     3) optional one-pole highpass 80Hz (去 DC)
     4) peak normalize to class target (operation -7 / notification -4 / error -3 dBFS)
     5) short-term RMS check (±2 dB target; 只调一次，不超 peak 上限)
     6) optional one-pole lowpass 3kHz for error (防刺耳)
     7) 16-bit PCM mono 44.1kHz
  write final wav + manifest row (SHA-256)
```

- **单音**用 `save()`（实测可用）；**多音/动机**用 `Score` + `render_score()`（实测 22050×2 float32、0.5s）或 `save()` 逐音拼接；两种都公开、确定性成立。
- **后处理必须**：`save()` 默认峰值 ≈0 dBFS、RMS ≈-11 dBFS（实测 A4：-0.1 / -11.29），直接使用会偏响；后处理是设计的一部分，不是可选优化。
- **确定性**：固定版本 + 固定参数 + 固定后处理；每次生成后写 manifest 哈希；B2 两跑比对。

### 3.5 资产预算

| 项 | 预算 |
|---|---|
| 20 个 WAV（60–600ms，单声道 16-bit 44.1kHz） | **≈ 490KB**（估算；上限 **≤ 600KB**） |
| `manifest.json` + `THIRD_PARTY_NOTICES.md` | < 10KB |
| 运行时代码（bridge + adapters + settings + UI） | < 30KB（未压缩） |
| **新增 npm 依赖** | **0** |
| **dist 增量** | **≤ 700KB** |

> 若后续需要压缩，可切 Opus/WebM（Chromium 原生支持）；但本项目 20 个短音 WAV 总量 < 0.6MB，压缩收益不足以换解码差异，**默认 WAV**。

---

## 四、D2 · settings 契约（默认 100% 全开，可调可持久，不锁死）

### 4.1 契约（TypeScript 投影）

```ts
// settings.soundscape —— 单一配置源；运行时只读镜像
export interface SoundscapeSettings {
  version: 1
  enabled: boolean                 // 总开关；默认 true
  masterVolume: number             // 0..100；默认 100
  classes: {
    operation:    { enabled: boolean; gain: number }   // 默认 true / 100
    notification: { enabled: boolean; gain: number }   // 默认 true / 100
    error:        { enabled: boolean; gain: number }   // 默认 true / 100
  }
  events: Record<SoundEventId, { enabled: boolean; gain: number }>  // 20 个声音 ID；默认 true / 100
  focusPolicy: 'always' | 'unfocused-only-for-notification'          // 默认 'always'
  chatbox: {
    enabled: boolean               // 默认 true（D5 两音）
    masterVolume: number           // 默认 100
    events: {
      turn_complete: { enabled: boolean; gain: number }  // 默认 true / 100
      error:         { enabled: boolean; gain: number }  // 默认 true / 100
    }
  }
}
```

**层级**：`enabled`（总）> `classes[class].enabled` > `events[id].enabled`；音量 = `masterVolume × class.gain × event.gain`（0..100 → 0..1），任一层 0 即静音。**默认全部 100% / 全开**（D2 逐字）。

> **落位说明**：`settings.soundscape` 是**产品内部配置**（redux-persist），不落 `public/schema/`；若未来被提升为跨模块公共契约，另走 s0601，不在本波范围。

### 4.2 默认值（D2 硬要求）

| 字段 | 默认 |
|---|---|
| `enabled` | `true` |
| `masterVolume` | `100` |
| `classes.*.enabled` | `true` |
| `classes.*.gain` | `100` |
| `events[*].enabled` | `true` |
| `events[*].gain` | `100` |
| `chatbox.enabled` | `true` |
| `chatbox.masterVolume` | `100` |
| `chatbox.events.*` | `true / 100` |
| `focusPolicy` | `'always'`（D5 子项未答；按「全开 + 反馈感」内定，人类听感 H 可改） |

> 默认 100% 不等于「资产 0 dBFS」；资产按类做响度校准（§3.4），所以 100% 是**可听的正常音量**，不是最大爆音。

### 4.3 持久化与迁移

- **单一源**：`store/settings.ts` 的 `settingsSlice` 新增 `soundscape`；复用 redux-persist（`store/index.ts` 已持久化 `settings`，`runtime` 等 blacklist 不受影响）。
- **迁移**：`store/migrate.ts` 新增 **211** 迁移：若 `state.settings.soundscape === undefined` 则填默认 100% 全开；`store/index.ts` persist `version` 210 → **211**。（`soundscape.version: 1` 是子 schema 版本，不是 redux-persist 版本；两者分开记。）
- **读取失败**：**fail-safe = 静音**（内存态 `enabled=false`），不写坏持久化；**正常读取 = 100%**（两者不冲突，按 D2 对齐段执行）。
- **不锁死**：所有总/分类/事件音量与开关均在设置面板可改；提供「恢复默认（100%）」按钮。

### 4.4 设置面板（UI）

- **挂点**：`pages/settings/GeneralSettings.tsx` 既有「通知」分组邻域新增「声音」分组（或独立 Settings 子页，B2 定；建议 GeneralSettings 分组，减少路由改动）。
- **控件**：
  - 总开关 + 总音量滑杆（0–100，默认 100）。
  - 分类三行：操作 / 提示 / 错误：开关 + 滑杆（默认 100）。
  - 事件 17 行（O-08/P-03/P-05 展开为子音）：开关 + 滑杆 + 「试听」。
  - chatbox 两音：开关 + 滑杆 + 「试听」。
  - 焦点策略：始终播 / 仅失焦播提示音（默认始终播）。
  - 「恢复默认（100%）」。
- **试听**：调用 `emitSoundEvent({ id, preview: true })`；**绕过冷却/去重/Madoka 门控**，但**遵守总/分类/事件音量**（让用户听到真实电平）；preview 记录 `__f35_soundlog` 但标记 `preview:true`，测试判据过滤 preview。
- **无障碍**：键盘可达、label 明确、不把声音作为唯一信号；不跟随 `prefers-reduced-motion`（该偏好不等于静音），但提供独立总开关。

### 4.5 与 B0 设计的差异

- B0 的 `focusPolicy` 默认未定；本设计定 **`always`**（D2 全开语义），人类听感 H 可改。
- B0 的 `settings.soundscape` 只有 3 类；本设计增加 **20 个事件级开关/增益** + **chatbox 子块** + **version**。
- B0 的默认值「待裁」；本设计按 D2 定 **100% 全开**。

---

## 五、D3 · 17 项音效逐音清单（全做；人类逐音审批）

### 5.1 语义清单（17 项 = MVP 9 + 后续 8）

> 触发行号为 **2026-11-08 复核快照**；B2 落码前必须再核对（B0 的 `useMadokaMode.ts:60/93` 已漂移到 `:97/:121`）。

| # | 清单 ID | 语义 | 类 | 优先级 | 触发（当前锚点） | 默认音量 | 声音 ID（可播） | 审批状态 |
|---|---|---|---|---|---|---|---|---|
| 1 | **O-01** | 开启 eureka（Madoka engage） | 操作 | P1 | `hooks/useMadokaMode.ts` `enter()` `:97`（engaging）/`:105`（enabled） | **100%** | `madoka_engage` | 待 W9 |
| 2 | **O-02** | 关闭 eureka（Madoka leave） | 操作 | P1 | `hooks/useMadokaMode.ts` `leave()` `:121-124` | **100%** | `madoka_disengage` | 待 W9 |
| 3 | **O-03** | 用户发送消息 | 操作 | P2 | `pages/agents/components/AgentSessionInputbar.tsx:528`（`dispatchSendMessage`） | **100%** | `message_send` | 待 W9 |
| 4 | **O-04** | IDE 文件拖入引用条（drop 落位） | 操作 | P2 | `modules/模块8_IDE协同面/src/RefChipsBar.tsx:67`（`handleIdeRefDrop`） | **100%** | `ide_ref_dropped` | 待 W9 |
| 5 | **O-05** | IDE 文件拖拽开始 | 操作 | P3 | `modules/模块8_IDE协同面/src/IdeFileTree.tsx` `onDragStart`（B0 :279-280） | **100%** | `ide_drag_start` | 待 W9 |
| 6 | **O-06** | IDE 面板展开/收起/宽度档 | 操作 | P3 | `modules/模块8_IDE协同面/src/IdePanelDock.tsx:69/75-78` | **100%** | `ide_panel_toggle` | 待 W9 |
| 7 | **O-07** | 裁决提交（人类点选并提交） | 操作 | P1 | `pages/agents/components/u6/U6QuestionCard.tsx:60-81`（`:197` onClick） | **100%** | `decision_submitted` | 待 W9 |
| 8 | **O-08** | 工具权限人工批准/拒绝 | 操作 | P2 | `pages/home/Messages/Tools/AskUserQuestionCard.tsx:398/436/461` | **100%** | `tool_permission_granted` / `tool_permission_denied` | 待 W9（2 音） |
| 9 | **O-09** | 复制/保存/导出成功 | 操作 | P3 | `components/ActionTools/hooks/useImageTools.tsx:207`（copy）/`:214`（copy success toast）；B2 收敛到单一 toast 成功出口（B0 的 `:217/:247` 为错误路径） | **100%** | `action_success` | 待 W9 |
| 10 | **P-01** | 主线程回合完成 | 提示 | P1 | `store/thunk/messageThunk.ts:1663`（流 `finally`；**只认此处**） | **100%** | `turn_complete` | 待 W9 |
| 11 | **P-02** | 提呈裁决到达（question_card） | 提示 | P0 | `pages/agents/components/u6/useU6AwaitingPull.ts:71`（`onU6AwaitingPublished`） | **100%** | `decision_required` | 待 W9 |
| 12 | **P-03** | 工具拒绝/失败（含 A3 deny） | 错误 | P0 | `services/messageStreaming/callbacks/toolCallbacks.ts:150`（`finalStatus=ERROR`）；治理拒绝经工具响应/U1 识别 | **100%** | `tool_rejected` / `tool_failed` | 待 W9（2 音） |
| 13 | **P-04** | 流错误/异常/超时 | 错误 | P0 | `services/messageStreaming/callbacks/baseCallbacks.ts:142`（`onError`；`isAbortError` 排除） | **100%** | `turn_failed` | 待 W9 |
| 14 | **P-05** | 连接断开/重连 | 提示 | P2 | `pages/agents/components/ConnectionRecoveryBar.tsx:52-70` | **100%** | `connection_lost` / `connection_restored` | 待 W9（2 音） |
| 15 | **P-06** | 长任务（子代理）终态 | 提示 | P3 | `services/messageStreaming/callbacks/subagentCallbacks.ts:400/414`；`services/subagent/subagentTerminal.ts:44-46` | **100%** | `subagent_terminal` | 待 W9 |
| 16 | **P-07** | 启动演出完成（bringup done） | 提示 | P3 | `hooks/useBlackboxBringupWatch.ts:18-52`（`finish('show-done')`） | **100%** | `bringup_done` | 待 W9 |
| 17 | **P-08** | 跨会话挂起/治理等待横幅 | 提示 | P3 | `pages/agents/components/u6/AwaitingElsewhereBanner.tsx:84-101` | **100%** | `awaiting_elsewhere` | 待 W9 |

**计数**：17 项（9 操作 + 8 提示）；**20 个可播声音 ID**（O-08、P-03、P-05 各 2 变体）；**20 个 WAV 文件**。**不适用 4 项**（O-10/P-09/P-10/P-11）不实现。

### 5.2 20 个可播声音（逐音参数）

> 所有音高以 `Tone.from_string` 记；`ms` 为单音渲染时长；`gain` 为单音相对增益（后处理前的音乐动态）；`dur` 为最终资产时长（含 10–20ms 尾）。**默认音量全部 100%**；响度由资产级 peak/RMS 目标校准。

| 声音 ID | 清单 | 音高序列（ms / gain / synth / env） | dur | 类 | peak / RMS 目标 |
|---|---|---|---|---|---|
| `madoka_engage` | O-01 | E4 60/0.85/SINE/PLUCK → A4 60/0.90 → E5 180/1.0/TRIANGLE/PLUCK | 320ms | 操作 | -7 / -24 dBFS |
| `madoka_disengage` | O-02 | E5 70/0.90/TRIANGLE/PLUCK → A4 70/0.85 → E4 160/0.80 | 300ms | 操作 | -7 / -24 |
| `message_send` | O-03 | E5 80/1.0/SINE/STACCATO | 80ms | 操作 | -9 / -26 |
| `ide_ref_dropped` | O-04 | A4 50/0.90/MARIMBA/MALLET → E5 70/1.0 | 120ms | 操作 | -8 / -25 |
| `ide_drag_start` | O-05 | E5 50/0.80/SINE/STACCATO | 60ms | 操作 | -11 / -28 |
| `ide_panel_toggle` | O-06 | A4 80/0.90/TRIANGLE/STACCATO | 90ms | 操作 | -10 / -27 |
| `decision_submitted` | O-07 | E5 70/0.95/MARIMBA/MALLET → A5 100/1.0 | 180ms | 操作 | -7 / -24 |
| `tool_permission_granted` | O-08a | E5 120/1.0/MARIMBA/MALLET | 120ms | 操作 | -8 / -25 |
| `tool_permission_denied` | O-08b | E5 60/0.80/TRIANGLE/PLUCK → C5 80/0.70 | 140ms | 操作 | -9 / -26 |
| `action_success` | O-09 | E6 90/0.80/SINE/BELL | 90ms | 操作 | -11 / -28 |
| `turn_complete` | P-01 | E5 120/0.95/MARIMBA/MALLET → A5 220/1.0 | 400ms | 提示 | -4 / -20 |
| `decision_required` | P-02 | A5 180/1.0/FM/BELL → E6 240/0.90 | 500ms | 提示 | -3 / -19 |
| `tool_rejected` | P-03a | A3 120/1.0/FM/MALLET → E3 160/0.90 | 350ms | 错误 | -3 / -18 |
| `tool_failed` | P-03b | E3 180/1.0/FM/PLUCK | 200ms | 错误 | -3 / -18 |
| `turn_failed` | P-04 | E3 160/1.0/FM/MALLET → A3 160/0.90 → E3 180/0.80 | 500ms | 错误 | -3 / -18 |
| `connection_lost` | P-05a | E4 120/0.90/TRIANGLE/PLUCK → A3 120/0.80 → E3 120/0.70 | 450ms | 提示 | -5 / -21 |
| `connection_restored` | P-05b | A3 120/0.80 → E4 120/0.90 → A4 120/1.0 | 450ms | 提示 | -5 / -21 |
| `subagent_terminal` | P-06 | E5 80/0.90/MARIMBA/MALLET → A5 120/1.0 | 250ms | 提示 | -5 / -21 |
| `bringup_done` | P-07 | E4 150/0.80/SINE/PAD → A4 150/0.85 → E5 250/0.90 | 600ms | 提示 | -5 / -21 |
| `awaiting_elsewhere` | P-08 | A4 120/0.80/BELL → E5 180/0.85 | 350ms | 提示 | -5 / -21 |

**资产命名**：`f35_<sound_id>.wav`（如 `f35_madoka_engage.wav`）。

**枚举（可直接落 TS）**：

```ts
export type SoundEventId =
  | 'madoka_engage' | 'madoka_disengage' | 'message_send' | 'ide_ref_dropped'
  | 'ide_drag_start' | 'ide_panel_toggle' | 'decision_submitted'
  | 'tool_permission_granted' | 'tool_permission_denied' | 'action_success'
  | 'turn_complete' | 'decision_required' | 'tool_rejected' | 'tool_failed'
  | 'turn_failed' | 'connection_lost' | 'connection_restored'
  | 'subagent_terminal' | 'bringup_done' | 'awaiting_elsewhere'
```

### 5.3 逐音审批（W9）

- **审批单位 = 20 个声音**（不是 17 行语义）；每音一条记录：`sound_id / 清单 ID / 试听日期 / 人类 / 环境 / 默认 100% 是否过响 / 语义是否可辨 / 是否惊吓 / 通过或修改 / 备注`。
- **执行者不代批**；W9 之前所有音为「待审批」。
- **修改回路**：某音不通过 → B2 调整参数/响度 → 重新生成 → 重新审批该音；不得批量代签。
- **17 项语义确认**与 **20 音听感审批**分开记录：前者确认“该事态该不该响”，后者确认“这个声音好不好”。

---

## 六、D4 · 屏蔽 OS 音（eureka 声音 = 自有声音）

### 6.1 现状（已核实）

- `cherry-studio-v1.9/src/main/services/NotificationService.ts` 使用 Electron `Notification`，**未传 `silent`** → Windows 会播系统提示音。
- `types/notification.ts` 已有 `silent?: boolean` 字段，但主进程未透传。
- 全仓未发现 `shell.beep` / `MessageBeep` / 渲染层 `new Notification` / 其他 OS 音源（搜索结论）；OS 通知是唯一系统音入口。

### 6.2 设计

1. **主进程**：`NotificationService.sendNotification()` 透传 `silent`：
   ```ts
   const electronNotification = new ElectronNotification({
     title: notification.title,
     body: notification.message,
     silent: notification.silent ?? false
   })
   ```
2. **渲染层**：eureka agent 相关通知的构造点设置 `silent: true`（`utils/userConfirmation.ts` / `ipc.ts` 调用前的 payload）。**非 eureka 通知**（backup/update 等）不强制，保留原行为。
3. **严格口径**：eureka 相关通知**一律 `silent:true`**（无论 f35 总开关是否开启）——这是 D4「屏蔽 OS」的严格读法；若人类希望「f35 关时恢复 OS 音」，属 B2 可调实现细节，不改变 D4 语义。
4. **不新增第二套通知通道**：f35 只做声音，不接管通知 UI/点击行为。

### 6.3 cherry 受控写面 token（§4.2.1）

D4 需要改 cherry 主进程；按 §4.2.1 **逐文件列名**申请 token（**本波不写**，仅登记）：

| 文件 | 改动 | 归属 |
|---|---|---|
| `cherry-studio-v1.9/src/main/services/NotificationService.ts` | `silent` 透传 | f35（cherry token） |
| `cherry-studio-v1.9/src/renderer/src/utils/userConfirmation.ts` | `flushToolApprovalNotification` 的 `source:'assistant'` payload 加 `silent:true` | f35（cherry token） |
| `cherry-studio-v1.9/src/renderer/src/store/settings.ts` | `soundscape` 字段 + 默认值 + action | f35（cherry token） |
| `cherry-studio-v1.9/src/renderer/src/store/index.ts` | persist version 211 | f35（cherry token） |
| `cherry-studio-v1.9/src/renderer/src/store/migrate.ts` | 211 迁移 | f35（cherry token） |
| `cherry-studio-v1.9/src/renderer/src/pages/settings/GeneralSettings.tsx` | 声音设置分组 | f35（cherry token） |
| `cherry-studio-v1.9/src/renderer/src/services/soundscape/**` | SoundBridge + adapters（新增） | f35（cherry token） |
| `cherry-studio-v1.9/src/renderer/src/assets/audio/f35/**` | 20 WAV + manifest（新增） | f35（cherry token） |
| `cherry-studio-v1.9/scripts/f35/**` | 生成器 + requirements（新增，dev-only） | f35（cherry token） |

> 以上为**建议清单**；B2 开工前须把逐文件表并入 `cherry-write-surface.md` 并取得 token。未列名文件一律不写。

### 6.4 验收

- 主进程收到 `silent:true` 时，Electron `Notification` 不再播系统音（可用 Notification 选项断言 + 人工听感双证）。
- eureka 通知触发时，只有 f35 自有声音；无双响。
- 非 eureka 通知（backup/update）行为不变。

---

## 七、D5 · chatbox 两音与 Q8 接口边界

### 7.1 Gate（唯一判据）

```ts
const isChatbox = !settings.madokaEnabled && runtime.madoka.phase === 'idle'
```

- `isChatbox === true` → 只允许 `chatbox.turn_complete` / `chatbox.error`；其余 18 个 eureka 声音 ID **`suppressed:layer`**。
- `isChatbox === false` → 17 项 eureka 声音按 §五 正常。
- **总开关仍生效**：chatbox 两音也受 `soundscape.enabled`（总开关）约束；`chatbox.enabled` 是它的子开关；`chatbox.masterVolume × chatbox.events.*.gain` 决定实际音量。总开关关闭时，两态全部静默。
- **过渡期**：点击开启（`engaging`）→ arm，O-01 允许；点击关闭（`leaving`→…→`idle`）→ O-02 允许一次；过渡结束 disarm；**不得**在 chatbox idle 播 eureka 音。

### 7.2 chatbox 两音定义

| 语义 | 复用资产 | 触发 | 默认音量 | 说明 |
|---|---|---|---|---|
| **输出完成** | `turn_complete`（P-01 资产） | `messageThunk.ts:1663` 流 `finally`，且 `isChatbox` | **100%**（`chatbox.events.turn_complete`） | 基础反馈：普通聊天回合完成 |
| **异常** | `turn_failed`（P-04 资产；P-03 工具错误在 chatbox 也归此） | `baseCallbacks.ts:142` 流错误；`toolCallbacks.ts:150` 工具错误 | **100%**（`chatbox.events.error`） | 基础反馈：普通聊天/工具异常 |

> **复用同一资产**：保持单一声乐词汇；chatbox 语义是「基础反馈」，不是 eureka 能力。若人类听感认为品牌母题泄漏到 chatbox，可在 B2 切「中性变体」（不改变语义/契约），登记为听感修订，不升 R。

### 7.3 与 Q8「关 = 纯 chatbox」的接口边界

| Q8 要求 | f35 的边界 |
|---|---|
| 关 eureka = 关 Madoka = 一切关掉 | **eureka 特有的 18 个声音 ID 全部静默**；不播 O-01/O-02（除过渡瞬间）、O-04 IDE、O-07 裁决提交、P-02 裁决到达等 |
| UI 特有按钮/内部机制/核能力不可达 | chatbox 两音**不引入任何 eureka UI/机制**；只消费普通聊天回合完成/异常 |
| 纯 chatbox | 两音定义为**基础反馈层**（任何 chat 应用都有的完成/异常提示），**不是** eureka 能力；不改变 chatbox 的可用面 |
| 设置入口 | 按 D2「用户可自主调节」保留可达；eureka 声音设置显示但标注「仅在 eureka 模式生效」；chatbox 两音设置始终可用 |

> **一句话**：chatbox 两音 = 基础反馈，不是 Madoka 子部分；它们的存在不证明 eureka 开启，也不提供 eureka 能力。

### 7.4 验收

- chatbox 注入普通提示词 → `turn_complete` 恰好 1 次；其余 18 ID 0 次。
- chatbox 注入错误 → `turn_failed` 恰好 1 次；`turn_complete` 0 次；其余 18 ID 0 次。
- eureka 模式下 → 17 项按清单；chatbox 专属 gate 不吞 eureka 事件。
- 设置面板在 chatbox 态可达；改 chatbox 音量后持久化。

---

## 八、冷却 / 去重 / 并发 / 聚合

| 参数 | 值 | 说明 |
|---|---|---|
| 同 `dedupeKey` 去重 | **2s**（LRU 256） | P-02 补拉/刷新必须只响 1 次 |
| 同声音 ID 冷却 | **800ms** | 同一事件短时间重复不重播 |
| 分类冷却 | operation **120ms** / notification **300ms** / error **1500ms** | 快速操作不连发；错误不轰炸 |
| 全局最小间隔 | **100ms** | 任意两音之间留缝 |
| 突发聚合窗口 | **500ms** | P-06 N 个子代理终态 → 1 次；P-05 抖动 → 1 次；P-08 重复 → 1 次 |
| 最大并发声部 | **3** | 超出按优先级淘汰最低者（20ms 淡出） |
| 错误抑制窗口 | **1500ms** | 同回合 P-03/P-04 只响最高优先级一次 |
| 重叠抑制 | P-07 vs O-01 **2s**；P-08 vs P-02 同 `signal_id`/`question_id` | 防双响 |

**优先级**：`P0（裁决/拒绝/错误） > P1（完成/启闭/提交） > P2（操作/连接） > P3（环境/后续）`。高优先级不被低优先级冷却吞掉；跨类不互相抑制（除错误抑制窗口）。

**dedupeKey 建议**：

| 声音 | dedupeKey |
|---|---|
| `turn_complete` / chatbox 完成 | `turn:{topicId}:{lastMessageId}` |
| `decision_required` | `question:{signal_id}`（无则 `question_id`） |
| `tool_rejected` / `tool_failed` | `tool:{toolCallId}` |
| `turn_failed` | `stream:{topicId}:{turnSeq}` |
| `madoka_engage` / `madoka_disengage` | `madoka:{phase-transition}` |
| `decision_submitted` | `decision:{question_id}` |
| `subagent_terminal` | `subagent-batch:{windowStart}`（聚合键） |
| `connection_lost` / `connection_restored` | `conn:{phase}:{timestampBucket}` |
| `bringup_done` | `bringup:{sessionId}` |
| `awaiting_elsewhere` | `awaiting:{signal_id}` |

**缺 key**：允许播放 + debug 日志，不因缺 key 丢事件（fail-open for feedback, 不 fail-noisy）。

---

## 九、失败降级（fail-safe，不 fail-noisy）

| 失败 | 行为 | 判据 |
|---|---|---|
| 资产 404 / 解码失败 | 该声音静默 + warn；不抛错、不影响主流程 | UI 不受影响 |
| `AudioContext` 创建失败 | 全局禁用（内存态）；设置页显示不可用原因 | 无异常冒泡 |
| `AudioContext` 长期 `suspended` | 首次用户手势后 `resume()`；仍失败则静默，不重试轰炸 | 不反复重试 |
| 设置读取失败 | 内存默认 `enabled=false`（静音，保守）；不写坏持久化 | 正常读取 = 100% |
| 缺 `dedupeKey` | 允许播放 + debug 日志 | 不丢事件 |
| 多窗口 | 仅主窗口 armed；其余窗口静默 | 同一事件不 N 次发声 |
| 静态资源路径漂移（offset 构建） | 启动前 `fetch` 断言；失败则整类静默 | 不报错到 UI |
| 生成器失败（构建期） | 资产批失败即停；不产出半套资产 | manifest/哈希不齐即不合格 |
| 设置迁移失败 | 保留旧状态 + 内存默认；不阻塞启动 | 迁移 211 可回退 |

---

## 十、测试计划（通道 A + 通道 B MDLT + F40 适配器）

### 10.1 必备观测面（B2 先交付，B3 才能观测）

| 观测面 | 形式 | 用途 |
|---|---|---|
| 事件日志环 | `window.__f35_soundlog`（定长 128，`{id, inventoryId, dedupeKey, at, decision, preview?}`；decision ∈ {played, suppressed:cooldown, suppressed:muted, suppressed:layer, suppressed:focus, error}） | 机判事件/门控/原因 |
| 播放事实 | 探针包装 `AudioBufferSourceNode.prototype.start` / `AudioContext.resume` | 机判“确实发声”，非仅事件 |
| 门控状态 | `window.__f35_gate`（`{enabled, masterVolume, classGain, eventGain, contextState, focusPolicy, madokaEnabled, phase}`） | 机判静音/焦点/层 |
| 视觉对账锚 | 既有 DOM：`[data-madoka-visual]`、`[data-agent-working]`、`[data-recovery-bar]`、`[data-cluster-stat-completed]`、工具块 ERROR 态、`U6QuestionCard` | 声音 ↔ 视觉同源 |
| OS 静音断言 | 主进程 Notification 选项日志/探针（`silent` 值） | D4 机判 |

> **器械自检（元）**：上述任一不可用（`undefined`/0 命中）→ 该案判 `UNDECIDABLE`，不得报产品红/绿。

### 10.2 通道 A（过饱和机械化测试）

| 用例 | 断言 | 红先证 |
|---|---|---|
| **A1 契约完整性** | 20 个 `SoundEventId` ↔ 17 项清单**双向覆盖**；每个 ID 有 `inventoryId/class/priority/asset/defaultGain`；无孤立 ID、无漏项 | 删一条映射 → 集合相等断言失败 |
| **A2 播放引擎单测** | mock `AudioContext`：总静音/分类静音/事件静音 → play=0；同 ID 800ms 内第二次 suppressed；dedupeKey 2s；并发 3；P0 抢占 P2；缺 key 仍播放；解码失败静默；AudioContext 失败禁用 | 每用例反事实断言 |
| **A3 单点纪律** | renderer 内 `new Audio(`/`new AudioContext(` 命中 **=1 处**（SoundBridge）；组件目录零直接播放；`package.json` 无新增音频包；映射表唯一 | 故意加第二处 → 断言失败 |
| **A4 settings 契约** | schema 字段齐；默认 100% 全开；round-trip 持久化；迁移 210→211（旧无 `soundscape` → 补默认）；读取失败 → 静音 | 把默认改 30% → 断言失败 |
| **A5 资产完整性** | 20 WAV 存在；manifest 一一对应；SHA-256 匹配；时长/峰值/RMS 符合 §5.2；无静音文件（RMS > 阈值）；许可登记完整 | 改一字节 → 哈希失败 |
| **A6 Madoka 门控** | chatbox idle → eureka 18 ID `suppressed:layer`；engage 瞬间 O-01 允许；leave 过渡 O-02 一次；过渡重复点击无第二次 | 反事实断言 |
| **A7 chatbox 门控** | chatbox 只允许 2 语义（映射 P-01/P-04）；其余 18 ID 0；错误聚合 1500ms 只 1 次；总开关关闭 → chatbox 2 音也 0 | 反事实断言 |
| **A8 OS 静音契约** | `NotificationService` 透传 `silent`；eureka 通知 payload `silent===true`；无 `shell.beep`/`MessageBeep`/renderer `new Notification` | 静态断言 + 反事实 |
| **A9 预算/性能** | dist 增量 ≤700KB；空闲 60s 无定时器轮询；首手势后预解码一次，不阻塞输入 | 预算快照对比 |
| **A10 红先证留痕** | 每个新增判据两跑：RED 反事实 → `AssertionError`；GREEN 正向 → PASS；落 `test_reports/f35/b3/channelA/` | 必填 |

### 10.3 通道 B（MDLT · 真实运行路径）

**前置门（不过门不注入，AGENTS §4.13 v2）**：

1. 实例归属（OFFSET_REGISTRY + `runtime_ports` + 实际 owner 一致）。
2. 端口三源对账（`runtime_ports` == 渲染层实际口 == 主进程 `getStatus.config_port` == 实际 LISTEN owner）。
3. agent API 200。
4. eureka 状态：`madokaEnabled=true`（**用真实 UI 开关**，不直改 localStorage/store）。
5. 路由 `#/agents`；provider/model/apiKey 就绪。
6. 输入口：textarea > 0 / send enabled。
7. 资源：free ≥ 6144MB；本实例 RSS < 1GB。
8. 任一不满足 → `BLOCKED(<reason>)`，**不得注入**；前置失败也必须清理并落证据。

| 用例 | 触发路径 | 逐环机判 | 反例/器械自检 |
|---|---|---|---|
| **B1 回合完成（P-01）** | 真实 UI 打开 eureka 会话 → 注入短提示词（原生 setter + input + Enter）→ 等收敛 | ① 注入文本在核可检索；② `[data-agent-working]` 存在→消失；③ `__f35_soundlog` `turn_complete` 1 次 `played`；④ 探针 `start` +1；⑤ 声音时刻 ∈ [视觉消失-200ms, +1500ms] | abort 不得出 `turn_complete`；soundlog 非 undefined |
| **B2 裁决到达（P-02，最关键）** | 注入触发 `governance_submit`/请示卡的提示词，或复用 U6 探针 | ① 核/桥显示请示挂起；② `U6QuestionCard` DOM >0；③ `decision_required` **恰好 1 次**；④ 切会话/刷新/补拉**不得**再响；⑤ 探针 +1 | 补拉重放仍 1 次；DOM 0 命中 → `UNDECIDABLE`，不得报缺音效 |
| **B3 工具拒绝（P-03）** | 注入让 agent 写受保护路径 → A3 deny | ① 核日志 `action.action=deny` / U1 `decision=deny`；② 工具块 ERROR；③ `tool_rejected` 1 次；④ 目标文件 MD5 不变；⑤ 探针 +1 | 同回合 P-04 抑制窗口内只响 1 条最高优先级 |
| **B4 流错误（P-04）** | 注入触发流失败/超时（已知失败 provider/中断桥接） | ① 错误块；② `turn_failed` 1 次；③ **不得**同时 `turn_complete`；④ 探针 +1 | abort 与 error 区分 |
| **B5 IDE 拖拽（O-04）** | 文件树派发 `dragstart`（`application/x-ide-ref`）→ 引用条 `drop` | ① chip +1；② `ide_ref_dropped` 1 次；③ 探针 +1 | 仅 dragstart 不 drop → 不响 |
| **B6 启闭+静音+焦点（O-01/O-02）** | 真实点击 Madoka 开关开→关；设置总静音后再开 | ① `[data-madoka-visual]` `engaging`→`arriving`→`eureka`；`madoka_engage` 1 次；② `leaving`→…→`chatbox`；`madoka_disengage` 1 次；③ 过渡重复点击无第二次；④ 静音后 `suppressed:muted`、探针 0；⑤ 失焦按 `focusPolicy` | `[data-madoka-visual]` 0 命中 → `UNDECIDABLE` |
| **B7 子代理终态（P-06）** | 注入触发 subagent 委派 | ① 委派行/集群树统计变化；② N 个终态聚合 **1 次**；③ 不与 `turn_complete` 同帧双响 | N=3 → 事件 ≤1 |
| **B8 chatbox 两音+其余静默（D5）** | 真实 UI 关 eureka（chatbox）→ 注入普通提示词；再注入错误 | ① 完成：`turn_complete` 1 次；② 异常：`turn_failed` 1 次、`turn_complete` 0；③ 其余 18 ID 0；④ 设置入口可达；⑤ eureka 特有 UI 不可达 | 任一 eureka 音 → 缺陷 |
| **B9 OS 通知静音（D4）** | 触发 eureka 通知（工具审批等） | ① Notification 选项 `silent===true`（机判）；② f35 自有声音 1 次；③ 无第二套通知通道；④ 系统音本身 → 人工听感辅助 | 主进程 bundle 不热加载：改主进程须重启 dev 再测 |
| **B10 设置持久化（D2）** | 真实 UI 改总/分类/事件音量与开关 → 刷新 → 读回 | ① 滑块/开关真实动作；② 重载后值一致；③ `__f35_gate` 一致；④ 无直写 localStorage | 直改 store/localStorage = 器械缺陷 |
| **B11 回归不误报** | 纯 chatbox 日常对话；长回答；页面刷新；会话切换；补拉 | ① eureka 音 0（chatbox）；② 长回答中不得提前 `turn_complete`；③ 刷新/切换/补拉 `decision_required` 不重复；④ 设置页切换 0 音 | 逐项机判 |

### 10.4 器械自检 + 红先证（每案必填）

```yaml
case: B2
observation_actions:
  inject: "注入文本在核 session message 命中: true/false"
  dom: "U6QuestionCard 命中数: N (>0 才成立)"
  soundlog: "window.__f35_soundlog 类型: array/undefined"
  probe: "AudioBufferSourceNode.start 计数: N (可读?)"
verdict_if_any_false: "UNDECIDABLE（不得报产品红/绿）"

judge: "decision_required 恰好 1 次"
RED:  "断言 count == 2（反事实）→ 期望 AssertionError，实际: <粘贴>"
GREEN:"断言 count == 1 → 期望 PASS，实际: <粘贴>"
conclusion: "判据非恒真（能红）；可用于判绿"
```

### 10.5 F40 唯一测试入口（强制）

- 一切通道 A/B/RT 执行必须经 `test_reports/_harness/test_entry_adapter.py`；**禁止直跑 vitest / playwright / 探针**。
- 默认墙：`case=120s / whole=300s / step=30s / stall=30s`；`>120s ≤300s` 需 `--approved-overrun --approval-ref`；`>300s` 需 `--human-approved --approval-ref`；`>5min` 仍需人类对该轮显式授权。
- 每案证据：`result.json / time_wall.json / preflight.json / cmd.json / stdout.log / stderr.log / progress.txt / resources.json / orphans.json`；缺证据不得 PASS。
- 六值：`PASS / FAIL / BLOCKED / UNDECIDABLE / STALL / TIMEOUT`；`BLOCKED`/`UNDECIDABLE` 不得写成产品红/绿。
- 清理：只按适配器记录的 PID 树 `taskkill /PID <pid> /T /F`；禁止按进程名/端口/路径模糊杀；不得触碰 dev 实例/共享核/桥/人类 Cherry。
- 重载测试（renderer-browser/web typecheck）若 RSS >1024MB 被 `BLOCKED(resource)`，可按 §4.13 F40 例外经审批用 `--rss-limit-mb 1536` 复跑；不得再高。

### 10.6 四值判据

| 值 | 条件 |
|---|---|
| `PASS` | 前置 PASS + 器械自检 PASS + 逐环判据满足 |
| `FAIL` | 器械自检成立，逐环判据失败 |
| `BLOCKED` | 前置/实例/资源不满足，未注入 |
| `UNDECIDABLE` | 观测动作未发生/未接通/锚点 0 命中 |
| `STALL` | 30s 无可观测进展 |
| `TIMEOUT` | 超过代码级墙 |

---

## 十一、人类听感清单（W9 · 逐音审批）

> **本波不执行**；以下为 W9 排期与记录模板。执行者不代批。

### 11.1 全局检查（每轮 W9 先做）

- [ ] 默认 100% 全开下，整体是否过响/过吵（D2 H 子项）。
- [ ] 是否有任何声音削波/爆音/刺耳高频/惊吓（jump-scare）。
- [ ] 操作音是否 ≤180ms、是否拖慢手感。
- [ ] 提示音是否能从错误音中区分（音域/音色）。
- [ ] 母题（E-A-E）是否可辨、是否到处滥用。
- [ ] chatbox 两音是否像「基础反馈」而非 eureka 残留（D5 H 子项）。
- [ ] 静音后是否完全不响、无后台空转。
- [ ] 设置面板是否可键盘操作、试听是否遵守音量。

### 11.2 逐音审批表（20 行）

| # | 声音 ID | 清单 | 听感语义 | 默认 100% 是否合适 | 是否通过 | 备注 |
|---|---|---|---|---|---|---|
| 1 | `madoka_engage` | O-01 | 开启/进入 | 待 W9 | 待 W9 | — |
| 2 | `madoka_disengage` | O-02 | 关闭/退出 | 待 W9 | 待 W9 | — |
| 3 | `message_send` | O-03 | 发送 | 待 W9 | 待 W9 | — |
| 4 | `ide_ref_dropped` | O-04 | 引用落位 | 待 W9 | 待 W9 | — |
| 5 | `ide_drag_start` | O-05 | 拖拽起手 | 待 W9 | 待 W9 | — |
| 6 | `ide_panel_toggle` | O-06 | 面板形态 | 待 W9 | 待 W9 | — |
| 7 | `decision_submitted` | O-07 | 裁决提交 | 待 W9 | 待 W9 | — |
| 8 | `tool_permission_granted` | O-08a | 权限批准 | 待 W9 | 待 W9 | — |
| 9 | `tool_permission_denied` | O-08b | 权限拒绝 | 待 W9 | 待 W9 | — |
| 10 | `action_success` | O-09 | 复制/保存成功 | 待 W9 | 待 W9 | — |
| 11 | `turn_complete` | P-01 | 回合完成 | 待 W9 | 待 W9 | — |
| 12 | `decision_required` | P-02 | 裁决到达 | 待 W9 | 待 W9 | — |
| 13 | `tool_rejected` | P-03a | 治理拒绝 | 待 W9 | 待 W9 | — |
| 14 | `tool_failed` | P-03b | 普通工具失败 | 待 W9 | 待 W9 | — |
| 15 | `turn_failed` | P-04 | 流错误/超时 | 待 W9 | 待 W9 | — |
| 16 | `connection_lost` | P-05a | 连接断开 | 待 W9 | 待 W9 | — |
| 17 | `connection_restored` | P-05b | 连接恢复 | 待 W9 | 待 W9 | — |
| 18 | `subagent_terminal` | P-06 | 子代理终态 | 待 W9 | 待 W9 | — |
| 19 | `bringup_done` | P-07 | 启动演出完成 | 待 W9 | 待 W9 | — |
| 20 | `awaiting_elsewhere` | P-08 | 跨会话挂起 | 待 W9 | 待 W9 | — |

**记录字段**：日期 / 人类 / 环境（耳机/音箱）/ 音量（默认 100% + 实际）/ 语义是否可辨 / 是否过响 / 是否惊吓 / 结论（通过/修改）/ 修改要求。

---

## 十二、未决 / 待确认项（不自行裁决）

| # | 项 | 本设计建议 | 性质 |
|---|---|---|---|
| U1 | `focusPolicy` 默认 | `always`（D2 全开语义） | 听感 H；W9 可改 |
| U2 | O-08/P-03/P-05 是否各要 2 变体 | 是（20 音） | 设计建议；W9 可合并，但 P-03 必须区分（D3） |
| U3 | chatbox 是否复用 P-01/P-04 资产 | 复用（单一声乐词汇） | 听感 H；若品牌泄漏 → B2 中性变体，不升 R |
| U4 | D4 严格口径：f35 关时是否恢复 OS 音 | 建议 eureka 通知始终 `silent:true` | B2 实现细节；如人类要求恢复，按 D4 语义微调 |
| U5 | settings UI 挂点：GeneralSettings 分组 vs 独立子页 | GeneralSettings「声音」分组 | 实现细节 |
| U6 | 资产后处理响度目标 | 操作 -24 / 提示 -20 / 错误 -18 dBFS RMS | 听感 H；W9 校准 |
| U7 | 资源打包：Vite import `?url` vs publicDir | `src/renderer/src/assets/audio/f35/` + import | 实现细节；需验证 offset 构建 |
| U8 | cherry token 逐文件表并入 §4.2.1 | B2 开工前完成 | 未闭合（流程） |
| U9 | pytheory 是否在 B2 复核时仍可用 | 当前 0.57.13 可用；B2 重跑探针 | 未闭合（版本漂移） |
| U10 | O-09「复制/保存/成功」的单一触发出口 | 收敛到 toast 成功出口 | B2 复核 |

---

## 十三、证据登记

| 证据 | 路径 | 状态 |
|---|---|---|
| pytheory 可用性探针 | `test_reports/f35/w3f/pytheory_probe.md` | 已产出（离线） |
| B0 事件普查 | `test_reports/f35/b0/event_inventory.md` | 已有 |
| B0 设计基线 | `test_reports/f35/b0/design.md` | 已有 |
| B0 双通道计划 | `test_reports/f35/b0/test_plan.md` | 已有 |
| B0 组级包 | `test_reports/f35/b0/package.md` | 已有 |
| 本设计简报 | `.trae/specs/f35-ux-soundscape/ledger/w3f_design_brief.md` | 已产出 |
| 四锚 | `.trae/specs/f35-ux-soundscape/{spec,topology,tasks,checklist}.md` + `note.md` | 本波补齐 |
| 通道 A/B 证据 | `test_reports/f35/b3/**` | **未产出**（W4/B3） |
| 人类逐音审批 | W9 记录 | **未产出**（W9） |

---

## 十四、Wall（本波）

- **类型**：静态设计 + 离线探针；**无 live**、无 dev/核/桥/浏览器、无会话注入、无产品码。
- **耗时**：文档 + 探针；单次探针 ≤60s；总探针 <2min；无长轮询。
- **未执行**：通道 A/B、GN-004、question、人类听感、逐音审批、产品实现。
- **未触碰**：`current-note.md`、`public/**`、`DECISION_SHEET.md`、rules、AGENTS、cherry/modules 产品码、其它支线四锚。
- **闭合口径**：本波只能宣称「设计面已闭合 / 四锚齐 / pytheory 可用性有证据」；**不得**宣称 f35 支线闭合、17 音验收通过、D2/D3/D5 听感通过。

---

## 十五、三段交接（强制）

- **(1) 工程过程**：读 `DECISION_ALIGNMENT.md` 03 卷 / `volume_03_alignment.md` f35-D1~D5 / `S5_REPLAN_v2.md` W3-F / `_shared_brief.md` §13 / `branch_gap_audit.md` → 读 f35 `spec/tasks/note` + `test_reports/f35/b0/**` → 只读复核 cherry 事件锚点、settings/settings 持久化、NotificationService、madoka 启闭、U6/工具/IDE 回调 → PyPI/npm/wheel 元数据核实 + 离线导入/渲染/确定性探针 → 写 `w3f_design_brief.md` + `pytheory_probe.md` → 补 `topology.md` / `checklist.md`，append `spec.md` / `tasks.md` / `note.md`。
- **(2) 交接状态**：**`未闭合`**。设计面 = 已闭合；四锚 = 齐；验证面 = 未闭合（无测试）；人类听感/逐音审批 = 未开始；cherry token = 未批；B2 实现 = 未开始。
- **(3) 最终结果**：D1 = pytheory 可用（Python/MIT/pure-python/离线/确定性），**仅资产生成期**，运行时零依赖；D2 = settings 契约（默认 100% 全开，总/分类/事件可调可持久，迁移 211）；D3 = 17 项 / 20 音逐音清单 + W9 审批模板；D4 = `NotificationService` `silent:true` + cherry token 清单；D5 = chatbox 两音 + Q8 接口边界；测试 = 通道 A（A1–A10）+ 通道 B（B1–B11，含前置门/器械自检/红先证）+ F40 适配器 + 人类听感清单。**未做**：产品码、live、测试执行、GN-004、人类签收。
