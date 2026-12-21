# f35 W4-P4 · 音景实现叶简报（D1–D5 产品面）

> **批次**：W4-P4（X-F35 实现段）｜**日期**：2026-11-08｜**角色**：f35 实现叶（W4-P4）
> **边界**：只做实现 + 静态/单元验证；**不跑 live、不取得人类听感签收、不改 `public/` / `current-note.md` / 用户 `DECISION_SHEET.md`**；**不宣称 F35 闭合、不代人类审批**。
> **cherry 写面**：TK-1 单写窗口（人类 2026-11-08 授权）；逐文件表已登记至 `cherry-write-surface.md` M 组。
> **测试入口**：`test_reports/_harness/test_entry_adapter.py`（F40）；未直跑 vitest。
> **wall**：单次测试 ≤120s；无 live；无 dev/核/桥/浏览器；无会话注入。

---

## 一、逐项状态（D1–D5）

| 项 | 状态 | 落点 | 说明 |
|---|---|---|---|
| **D1 20 音资产** | **已实现** | `assets/audio/f35/*.wav` + `manifest.json` + `scripts/f35/gen_soundscape.py` | pytheory 0.57.13（构建期，MIT）+ numpy/scipy；运行时零 pytheory、零新增 npm 音频依赖；两跑 SHA-256 20/20 一致。 |
| **D2 settings** | **已实现** | `store/settings.ts` / `store/index.ts` / `store/migrate.ts` / `services/soundscape/{types,settings}.ts` / `SoundscapeSettingsPanel.tsx` / `GeneralSettings.tsx` | 总/分类/事件 + chatbox + focusPolicy；默认 100% 全开；redux-persist + 211 迁移；读取失败 fail-safe 静音；面板可调、可持久、可恢复默认、可试听。 |
| **D3 17 项 / 20 音** | **已实现（静态/单测）** | `services/soundscape/{catalog,gate,policy,bridge,adapters}.ts` | 20 个 `SoundEventId`，17 个 inventory ID 双向覆盖；逐音默认 100%；触发见 §三。**人类逐音审批未做（W9）**。 |
| **D4 OS 静音** | **已实现** | `main/services/NotificationService.ts` + `utils/userConfirmation.ts` | Notification `silent` 透传；eureka 工具审批通知 payload `silent:true`；f35 自有 WAV。 |
| **D5 chatbox 两音** | **已实现（静态/单测）** | `gate.ts` + `adapters.ts` | gate = `!madokaEnabled && phase==='idle'`；只放行 P-01/P-04 语义；其余 18 ID `suppressed:layer`；chatbox 工具错误折叠为「异常」（P-04 资产）。 |

---

## 二、资产清单（20 WAV）

- 格式：WAV / PCM 16-bit / 单声道 / 44.1kHz。
- 总量：20 WAV **490,390 B（≈479 KB）**；manifest 12,758 B；notices 341 B；**总 503,489 B**（预算 ≤600KB / dist ≤700KB）。
- 响度：先按分类 RMS 目标校准（操作 -24 / 提示 -20 / 错误 -18 dBFS），再以分类 peak 上限封顶；实测 RMS 与目标差 ≤0.6dB。
- 复现：固定 pytheory 0.57.13 + numpy 2.3.1 + scipy 1.16.0 + 固定参数；两跑 SHA-256 **20/20 一致**。
- 许可：资产由 pytheory（MIT）生成，无第三方采样；`THIRD_PARTY_NOTICES.md` 记录归属；**不分发 pytheory 代码**。
- 打包：`catalog.ts` 使用 Vite `?url` **静态导入** 20 个 WAV（构建期发射到 dist），不使用运行时模板 URL；`manifest.json` 仍作为哈希/参数证据随资产目录保留。

| sound_id | 清单 | 类 | dur(ms) | peak(dBFS) | RMS(dBFS) | SHA-256 |
|---|---|---|---|---|---|---|
| madoka_engage | O-01 | operation | 320.00 | -15.63 | -24.39 | C333068956D7281FEB88F9CAF6A63E0CB10D3D64FA14B4E3DB4867B0B1111092 |
| madoka_disengage | O-02 | operation | 300.00 | -14.75 | -24.12 | 3C2D48D55D11E81B5E7C156932D089967BA779A980939EF8A7AC38C4B1290330 |
| message_send | O-03 | operation | 80.00 | -14.62 | -24.12 | B4A1B01CC62AB7E33D306E2AF446F687F5737AD6F7DFED7BF86808F9E5F385A6 |
| ide_ref_dropped | O-04 | operation | 120.00 | -17.48 | -24.48 | 4CA286CBE1AA01B53543E0A738ED7E922105A89F82BE195037F7EBD53EB10D28 |
| ide_drag_start | O-05 | operation | 60.00 | -16.43 | -25.10 | F4CB0BE94EF4D19382BA47FF43DE2F0C6BFD4B706E756306704F44AEE096DD66 |
| ide_panel_toggle | O-06 | operation | 90.00 | -13.15 | -24.62 | 6056614B990DC3EC09F8BE32D6FD2551870C72D5FFF1497F75F1D721D46284E2 |
| decision_submitted | O-07 | operation | 180.00 | -17.09 | -24.52 | E626BD0F4D7C8AADF86B0ACA6EAA33D4E0F76F4FE9CBF35C040247E9DC319FCC |
| tool_permission_granted | O-08 | operation | 120.00 | -16.28 | -24.24 | B0B40CA72149500A31F67A461CAA482B34D492B4D77B16D38FFDAC69259FB4B8 |
| tool_permission_denied | O-08 | operation | 140.00 | -15.83 | -24.29 | 7D94725AC85F00625EC1AE065D176997EF05FA22B262EAA971EE9CBB80362452 |
| action_success | O-09 | operation | 90.00 | -19.40 | -24.53 | B6C80734BA3AE0C64D1114422CA522E626670B2B869F0CD5899ED37D04B06ACE |
| turn_complete | P-01 | notification | 400.00 | -11.17 | -20.78 | EE5B3B77D5D8F4A6836CF6E220BDE95A7478DAD9D6DF15C82F86F34D6410DB62 |
| decision_required | P-02 | notification | 500.00 | -11.55 | -20.84 | CBCAD1E63DA6DCB5C4EE447D9387A56F4DB7F7309A7E8F62B0542B3A27E3C143 |
| tool_rejected | P-03 | error | 350.00 | -9.57 | -19.09 | 2F9A0740AC0C74293E6F1FCC3999A6AFDA2D97D72E041F75A76F4C9DF5055993 |
| tool_failed | P-03 | error | 200.00 | -7.70 | -18.52 | DBF6FCEED39593D1627191B6E8C602BCD984E5E61ACBC53E8859EC2353DCE2D6 |
| turn_failed | P-04 | error | 500.00 | -8.67 | -18.08 | 4F1D058A5428FE35D642ED2DD8DABBB7461143CBE58EA22E6D8461AC7D396CFF |
| connection_lost | P-05 | notification | 450.00 | -10.28 | -21.09 | 212762951E215C92CD7881CD7CB975D9EAF68527505348FEBA5A50F72921B1C1 |
| connection_restored | P-05 | notification | 450.00 | -10.50 | -21.10 | AB9BE2A6744A74875CB8D081151CCE6313FD773AC484B770A8DDEB4A1E75068B |
| subagent_terminal | P-06 | notification | 250.00 | -12.44 | -21.18 | D08DF38FD34662F861CD9F6BA91C33CC2A224AEA8BA4A96B70C43FB6C0B11AFB |
| bringup_done | P-07 | notification | 600.00 | -12.05 | -20.43 | EFAE9A8272ED6DDF67513E7B7E8B2E875623B36B7C7F9CDF3F81FC75D1789F3F |
| awaiting_elsewhere | P-08 | notification | 350.00 | -12.69 | -20.81 | 588CD6F768C96B0DE95D3B27088300980A19813D6E22572AA8F2918998672A66 |

**D1/D6 实现偏差登记（不改变语义/契约）**：pytheory 的 `Envelope.BELL/PLUCK` 对短音（release 时长 > 音符时长）会退化为「仅 attack 瞬态」，SINE/FM 长尾实测 RMS 过低。故生成器改用 **`Envelope.NONE` 原始波形 + 项目自有 ADSR/指数衰减**（`ENV_SHAPE`），pytheory 仍只提供音高与音色（SINE/TRIANGLE/MARIMBA/FM）。此为实现口径调整，不改 20 音语义、settings 契约与测试计划；W9 听感可再校准。

---

## 三、17 项触发实现（只读适配，不改他支线触发文件）

适配器均为 `services/soundscape/adapters.ts` 内的**只读订阅**（Redux slice / DOM anchor / 动作总线），不修改 `messageThunk` / `useMadokaMode` / `toolCallbacks` / U6 / IDE 等文件。

| 清单 | 声音 | 触发路径（实现口径） |
|---|---|---|
| O-01 | madoka_engage | `runtime.madoka.phase` → `engaging` |
| O-02 | madoka_disengage | `runtime.madoka.phase` → `leaving` |
| O-03 | message_send | `newMessages/addMessage` 动作且 `message.role==='user'`（历史载入走 `messagesReceived`，不会误响） |
| O-04 | ide_ref_dropped | window `drop` 且 `dataTransfer.types` 含 `application/x-ide-ref` |
| O-05 | ide_drag_start | window `dragstart` 且含同一 MIME |
| O-06 | ide_panel_toggle | capture 点击 `[data-testid="ide-panel-toggle"]` / `[data-testid="ide-panel-width-stage"]` |
| O-07 | decision_submitted | `u6Adjudication.byQuestionId[q].decision` 由空→有 |
| O-08 | tool_permission_granted / denied | `toolPermissions.requests[r].status` → `submitting-allow` / `submitting-deny` |
| O-09 | action_success | 包装 `window.toast.success`（设计指定的单一成功出口）；有界重试等待 toast 初始化（20×250ms） |
| P-01 | turn_complete | `messages.loadingByTopic[t]` true→false，且该 topic 有本适配器观测到的用户发送（避免其它 `setTopicLoading(false)` 路径假完成）；error/abort 后 1.5s 内抑制 |
| P-02 | decision_required | `u6Signal.questionCards` 新增 signal_id（store 已按 signal_id 幂等） |
| P-03 | tool_rejected / tool_failed | `messageBlocks` 中 `type==='tool'` → `error`；2s 内有权限拒绝记录 → `tool_rejected`，否则 `tool_failed` |
| P-04 | turn_failed | `messageBlocks` 中 `type==='error'` → `error`（abort 为 `paused`，不出声） |
| P-05 | connection_lost / restored | DOM `[data-recovery-bar]` 出现 / 消失（MutationObserver） |
| P-06 | subagent_terminal | `messageBlocks` 中 `type==='subagent'` → done/failed/cancelled；500ms 聚合窗口只响 1 次 |
| P-07 | bringup_done | `[data-blackbox="bringup"]` 出现→移除（启动演出完成） |
| P-08 | awaiting_elsewhere | `u6Signal.awaitingHuman` 新增 signal_id |

**防骚扰**：同 dedupeKey 2s（LRU 256） / 同 ID 800ms / 分类冷却 op 120ms、notification 300ms、error 1500ms / 全局最小间隔 100ms / 最大并发 3（高优先级抢占低优先级）；缺 dedupeKey 允许播放并 debug 记录。

**观测面**：`window.__f35_soundlog`（定长 128，`{id,inventoryId,dedupeKey,at,decision,preview?}`）、`window.__f35_gate`（enabled/master/classGain/eventGain/contextState/focusPolicy/madokaEnabled/phase）。

---

## 四、settings（D2）与 UI

- 契约：`settings.soundscape = { version:1, enabled, masterVolume, classes{operation,notification,error}{enabled,gain}, events[20]{enabled,gain}, focusPolicy, chatbox{enabled,masterVolume,events{turn_complete,error}{enabled,gain}} }`。
- 默认：全部 `true` / `100`；`focusPolicy='always'`；`enabled=true`。
- 层级：总开关 > 分类开关 > 事件开关；音量 = master × class × event；任一层 0 即静音。
- 持久化：`redux-persist` 既有 `settings` 切片；`store/index.ts` version 210→**211**；`store/migrate.ts` 211 仅补缺失 `soundscape`（不改已有用户值）。
- 读取失败：`readSoundscapeSettings` 缺切片/非对象 → 内存态 `enabled=false`（fail-safe 静音），不写坏持久化；正常读取 100%。
- UI：`GeneralSettings` 新增「声音反馈」分组（`SoundscapeSettingsPanel`）：总开关/总音量、三类开关/音量、焦点策略、chatbox 两音开关/音量、20 事件开关/音量/试听、恢复默认（100%）。
- 试听：`previewSoundscape` 绕过冷却/去重/层门控，但遵守总/分类/事件（chatbox 遵守 chatbox 音量）真实电平。

---

## 五、D4 / D5

### D4 OS 静音
- `NotificationService.sendNotification`：`new ElectronNotification({ ..., silent: notification.silent ?? false })`（仅透传，不新增通道）。
- `userConfirmation.flushToolApprovalNotification`：payload 增加 `silent: true`。
- 非 eureka 通知（backup/update）不强制，保留原行为。
- **残余**：`baseCallbacks.ts` 的 assistant 错误通知仍显式 `silent:false`（该文件不在 f35 cherry 写面）；W4-P4-T/B9 若判定为双响，需另取 token 或由 NotificationService 统一策略，另行登记。

### D5 chatbox 两音
- gate：`!settings.madokaEnabled && runtime.madoka.phase === 'idle'`。
- 放行：`turn_complete`（P-01 资产）、`turn_failed`（P-04 资产）；chatbox 工具错误由适配器折叠为 `turn_failed`。
- 其余 18 ID：`suppressed:layer`；总开关关闭 → chatbox 两音也静音。
- 设置入口保留可达；eureka 音效标注「仅在 eureka 模式生效」。

---

## 六、改动文件清单

**新增（cherry）**
- `cherry-studio-v1.9/scripts/f35/gen_soundscape.py`
- `cherry-studio-v1.9/scripts/f35/requirements-f35.txt`
- `cherry-studio-v1.9/scripts/f35/vitest.f35.config.ts`
- `cherry-studio-v1.9/scripts/f35/tsconfig.soundscape.json`
- `cherry-studio-v1.9/scripts/f35/tsconfig.f35.json`
- `cherry-studio-v1.9/scripts/f35/tsconfig.integration.json`
- `cherry-studio-v1.9/scripts/f35/tsconfig.ui.json`
- `cherry-studio-v1.9/src/renderer/src/assets/audio/f35/f35_*.wav`（20）
- `.../assets/audio/f35/manifest.json`
- `.../assets/audio/f35/THIRD_PARTY_NOTICES.md`
- `cherry-studio-v1.9/src/renderer/src/services/soundscape/{types,catalog,settings,gate,policy,bridge,adapters,actionBus,index}.ts`
- `.../services/soundscape/SoundscapeSettingsPanel.tsx`
- `.../services/soundscape/__tests__/{catalog,settings,gate,policy,bridge,adapters,storeSettings}.test.ts`

**修改（cherry token）**
- `cherry-studio-v1.9/src/main/services/NotificationService.ts`
- `cherry-studio-v1.9/src/renderer/src/utils/userConfirmation.ts`
- `cherry-studio-v1.9/src/renderer/src/store/settings.ts`
- `cherry-studio-v1.9/src/renderer/src/store/index.ts`
- `cherry-studio-v1.9/src/renderer/src/store/migrate.ts`
- `cherry-studio-v1.9/src/renderer/src/pages/settings/GeneralSettings.tsx`

**测试装置 / 证据**
- `test_reports/f35/w4p4/run_vitest.py`
- `test_reports/f35/w4p4/run_pnpm.py`
- `test_reports/f35/w4p4/f40_run10/**`（单元测试证据）
- `test_reports/f35/w4p4/f40_typecheck15/**`（核心 soundscape 静态类型）
- `test_reports/f35/w4p4/f40_typecheck6/7/9/**`（integration/UI 尝试，BLOCKED(resource)）
- 本文件 + 四锚 append + `cherry-write-surface.md` M 组。

**未触碰**：`public/**`、`current-note.md`、`DECISION_SHEET.md`、`CodeToolsService.run()`、claudecode、23333、`.trae/rules` / `.opencode/rules` / 根 `AGENTS.md`。

---

## 七、测试（F40 唯一入口）

| 执行 | 命令（经 F40） | 结果 |
|---|---|---|
| 单元测试 | `test_reports/_harness/test_entry_adapter.py --script test_reports/f35/w4p4/run_vitest.py --script-arg run --script-arg --config --script-arg scripts/f35/vitest.f35.config.ts --script-arg --reporter=verbose --case-timeout-s 120 --whole-timeout-s 120` | **PASS**：7 files / **33 tests**；证据 `test_reports/f35/w4p4/f40_run10/**`。覆盖：catalog 20/17 双向、settings 默认 100%/归一/失败静音、gate 三层+chatbox+焦点+试听、policy 冷却/去重/聚合、bridge 播放/静音/去重/chatbox/解码失败/上下文失败、adapter phase/question/user-send/turn-complete、settings slice round-trip。 |
| 核心静态类型 | `run_pnpm.py tsgo --noEmit -p scripts/f35/tsconfig.soundscape.json` | **PASS**（1.1s）；证据 `f40_typecheck15/**`（此前 `f40_typecheck5/8` 同结论）。 |
| 集成文件静态类型 | `tsconfig.integration.json`（store/settings/migrate/userConfirmation/NotificationService） | **BLOCKED(resource)**：tsgo RSS 持续 >1024MB（1536MB 仍超）；**未取得类型结论**，不得写成 PASS。 |
| UI 组件静态类型 | `tsconfig.ui.json`（SoundscapeSettingsPanel） | **BLOCKED(resource)**：同上；**未取得类型结论**。 |
| 全量 `typecheck:web` | — | 未跑：预计 RSS 远超 F40 1536MB 上限；按纪律不越权加高。 |

**未执行**：`W4-P4-T` 双通道（通道 A 自动化 + MDLT B1–B11）、live、人类听感、GN-004、逐音审批。**本波不宣称 F35 闭合。**

---

## 八、未落 / 残余（供 W4-P4-T / W9 / 后续 token）

| # | 项 | 三值 | 说明 / 接续 |
|---|---|---|---|
| N1 | 双通道执行（A1–A10 + B1–B11） | 未开始 | W4-P4-T；F40；live 需人类窗口 |
| N2 | 20 音人类逐音审批 + chatbox 两音语义 | 未开始 | W9-H；**执行者不代批** |
| N3 | P-01 触发精确性 | 未闭合（待 live） | 采用「观测到用户发送 + loading true→false」；B1 若发现假完成/漏完成，需申请 `messageThunk.ts` 触发区段 token |
| N4 | P-06 聚合时机 | 未闭合（待 live） | 当前首个终态立即响、同窗后续只抑制；B7 可判定是否需 500ms 延迟 flush |
| N5 | P-07 启动演出 | 未闭合（待 live） | 仅观测全局 bringup anchor 一次；engage 重放演出（G-B）未覆盖 |
| N6 | O-09 单一出口 | 未闭合（待 live） | `toast.success` 包装；需 B11 验证不误报/不漏报 |
| N7 | D4 baseCallbacks 通知 | 残余 | 该文件不在 f35 token；若 B9 判定双响，另取 token |
| N8 | 资产听感/响度 | 未闭合（W9） | RMS 已对齐；peak 因 RMS 优先而低于上限；W9 可要求更响/更轻 |
| N9 | pytheory 短音包络偏差 | 已登记 | 项目自有 ADSR；W9 听感决定是否保留 |
| N10 | 全量 typecheck | BLOCKED(resource) | 非 PASS；后续可用人类批准的更高资源窗口或分片方案 |
| N11 | i18n | 未做 | 面板用中文 literal；如需多语言，另取 i18n 区段 token |
| N12 | 锚点编码事故（已恢复） | 已处理 | PowerShell 5.1 `Get-Content/Set-Content` 往返曾损坏本简报 + `note/topology/checklist` 中文；已按原文重建并做坏字符校验（U+FFFD/PUA = 0）。后续中文文件改写一律用 UTF-8 显式读写或 `edit` 工具。 |

---

## 九、人类审批清单（W9 · 不代批）

1. **20 音逐音听感**：`id / 清单 / 语义可辨 / 默认 100% 是否过响 / 是否惊吓 / 通过或修改 / 备注`。
2. **chatbox 两音语义确认**：完成/异常是否像「基础反馈」而非 eureka 残留；是否需要中性变体。
3. **focusPolicy 默认**：`always` 是否合适（可改 `unfocused-only-for-notification`）。
4. **D4 严格口径**：eureka 通知是否一律 `silent:true`；是否要求 f35 关闭时恢复 OS 音（当前不恢复）。
5. **资产响度**：操作 -24 / 提示 -20 / 错误 -18 dBFS RMS 是否符合听感；peak 封顶是否需要调整。
6. **O-09 触发面**：所有 success toast 都响是否可接受，还是只限复制/保存/导出。
7. **P-07/P-06 频率**：启动演出与子代理终态是否过于频繁。

---

## 十、三段交接

- **(1) 工程过程**：读 f35 四锚 + `w3f_design_brief.md` + `pytheory_probe.md` + `cherry-write-surface.md` → 生成 20 WAV + manifest（两跑哈希）→ 实现 settings/桥/门控/策略/适配器/面板 → 接线 store（version 211 + 安装 + 动作总线）→ D4 透传 → 写单测 → F40 跑 33 测试 PASS + 核心 tsgo PASS → 登记写面/证据。
- **(2) 交接状态**：**实现面已交付（未闭合）**。D1–D5 产品码已落；单测 33/33 PASS；核心静态类型 PASS；集成/UI 类型 BLOCKED(resource)；live/双通道/人类听感/逐音审批未做；**F35 支线未闭合**。
- **(3) 最终结果**：20 WAV（490,390 B）+ manifest + notices；`settings.soundscape` 默认 100% 全开 + 211 迁移 + 面板；单 `AudioContext`/单播放出口 + gate/cooldown/dedupe/concurrency；17 项触发只读适配；chatbox 两音；Notification `silent` 透传。**未做**：live、F40 通道 B、人类听感、W9 审批、GN-004、全量 typecheck。
