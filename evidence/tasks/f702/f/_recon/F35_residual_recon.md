# F35 保留残差（accepted residual）只读调研

> 角色：面-E 只读调研叶 ｜ 日期：2026-11-26 ｜ 性质：**只调查、只报告，不裁决、不写产品**
> 问题源自人类原话：「F35 那个 runtime 缺口（root_pacing 无生产者）是什么意思？是 F35 某个语义的音效缺失了吗？不是应该每一个语义都有一个可复现的 .py（音效文件）吗？」
> 唯一写入 = 本文件。未 spawn/停进程、未跑 pytest/vitest/探针、未连端口、未改 `.eureka/specs/**` 与 `test_reports/f702/residual/**`、未写产品。

## 〇、来源清单（只读）

| 来源 | 用途 |
|---|---|
| `.trae/specs/f35-ux-soundscape/spec.md` §六/§七/§十/§十一 | 定形面、D1–D5、范围计数、现状 |
| `.trae/specs/f35-ux-soundscape/note.md` §十四/§十五/§十六 | W4-P10/P11 接线、root_pacing 历史 |
| `.trae/specs/f35-ux-soundscape/tasks.md` §十一/§十二 | root_pacing 闸门包 → 跨支线接线 |
| `.trae/specs/f35-ux-soundscape/checklist.md` §十五/§十六 | root_pacing 触发器 BLOCKED→接线证据 |
| `.trae/specs/f35-ux-soundscape/ledger/w4p11_root_pacing_wiring_brief.md` | 触发链三段 + 部署状态 |
| `.eureka/specs/F702-kernel-potential-release/spec.md` §十三-3（L291/L372）、§十三-8（L467） | F35 定性 = accepted residual |
| `.eureka/specs/F702-kernel-potential-release/zhongda/05-acceptance-release/face-spec.md` INV-E-2 | 验收面定性 |
| `current-note.md` L43（B4）/L109（活跃支线路由） | 全局现状 |
| 实证：`cherry-studio-v1.9/src/renderer/src/services/soundscape/{catalog,adapters,types}.ts`、`modules/模块15_音景资产/assets/audio/v4/*`、`modules/模块15_音景资产/scripts/sounds_v4/*`、`modules/模块0_核适配层/{f34_eureka_guard,u0_http_bridge}.py` | 代码/资产实证 |

## 一、F35 一句话语义

F35 = **eureka 关键行为音效系统（反馈音景）**：把「关键行动/行为/事态」（操作、提示、成功、警示、错误）转译为可听反馈音；属 **Madoka 抽象层的「人机反馈面」子部分**，产品体验支线，非治理机制。人类 2026-10-18 立项：「给关键『情况』配音……让人类有『反馈』」。

- 定形盘点：**17 项原语义 / 20 音** → V4 后追加 `question_asked`、`root_pacing` → **19 项 inventory 语义 / 22 个可播声音（22 WAV）**。
- 运行资产：V4 全冻结（人类 2026-11-09 全量批准 22 音）；catalog 22 音全指 `assets/audio/v4/`。
- 口径：F702 §十三-3/§十三-8 + INV-E-2 = **F35「accepted residual 闭合」**（**音频资产 V4 已验收冻结**；但 **runtime `root_pacing` 生产者缺位**为保留残差，原值保留、**不宣称技术全绿**；不计 36 核心/29 缺陷）。

## 二、catalog 语义清单 + 资产实证（22 音 / 19 inventory 语义）

> 实证口径：`catalog.ts` 的 `SOUND_CATALOG` 共 22 个 `id`，每条 `asset:` 均 import 自真实 `f35_*.wav?url`；磁盘 `assets/audio/v4/` 实有 22 个 `.wav`；`scripts/sounds_v4/` 实有 22 个 `gen_<id>.py`（可复现）。

| # | sound id | inventoryId | 语义 | 资产文件（v4） | WAV 存在 | 可复现 gen.py |
|---|---|---|---|---|---|---|
| 1 | madoka_engage | O-01 | 开启 eureka | f35_madoka_engage.wav | 有 | gen_madoka_engage.py |
| 2 | madoka_disengage | O-02 | 关闭 eureka | f35_madoka_disengage.wav | 有 | gen_madoka_disengage.py |
| 3 | message_send | O-03 | 用户发送消息 | f35_message_send.wav | 有 | gen_message_send.py |
| 4 | ide_ref_dropped | O-04 | IDE 引用落位 | f35_ide_ref_dropped.wav | 有 | gen_ide_ref_dropped.py |
| 5 | ide_drag_start | O-05 | IDE 拖拽起手 | f35_ide_drag_start.wav | 有 | gen_ide_drag_start.py |
| 6 | ide_panel_toggle | O-06 | IDE 面板形态 | f35_ide_panel_toggle.wav | 有 | gen_ide_panel_toggle.py |
| 7 | decision_submitted | O-07 | 裁决提交 | f35_decision_submitted.wav | 有 | gen_decision_submitted.py |
| 8 | tool_permission_granted | O-08 | 工具权限批准 | f35_tool_permission_granted.wav | 有 | gen_tool_permission_granted.py |
| 9 | tool_permission_denied | O-08 | 工具权限拒绝 | f35_tool_permission_denied.wav | 有 | gen_tool_permission_denied.py |
| 10 | action_success | O-09 | 操作成功 | f35_action_success.wav | 有 | gen_action_success.py |
| 11 | turn_complete | P-01 | 主线程回合完成 | f35_turn_complete.wav | 有 | gen_turn_complete.py |
| 12 | decision_required | P-02 | 提呈裁决到达 | f35_decision_required.wav | 有 | gen_decision_required.py |
| 13 | question_asked | P-02Q | 提问/请示（需回应） | f35_question_asked.wav | 有 | gen_question_asked.py |
| 14 | tool_rejected | P-03 | 工具/治理拒绝 | f35_tool_rejected.wav | 有 | gen_tool_rejected.py |
| 15 | tool_failed | P-03 | 普通工具失败 | f35_tool_failed.wav | 有 | gen_tool_failed.py |
| 16 | turn_failed | P-04 | 流错误/异常/超时 | f35_turn_failed.wav | 有 | gen_turn_failed.py |
| 17 | connection_lost | P-05 | 连接断开 | f35_connection_lost.wav | 有 | gen_connection_lost.py |
| 18 | connection_restored | P-05 | 连接恢复 | f35_connection_restored.wav | 有 | gen_connection_restored.py |
| 19 | subagent_terminal | P-06 | 子代理终态 | f35_subagent_terminal.wav | 有 | gen_subagent_terminal.py |
| 20 | bringup_done | P-07 | 启动演出完成 | f35_bringup_done.wav | 有 | gen_bringup_done.py |
| 21 | awaiting_elsewhere | P-08 | 跨会话挂起 | f35_awaiting_elsewhere.wav | 有 | gen_awaiting_elsewhere.py |
| 22 | **root_pacing** | **P-12** | **主线程起搏（卡死恢复/续跑）** | **f35_root_pacing.wav** | **有** | **gen_root_pacing.py** |

**计数核对**：22 个 sound id ↔ 19 个 inventory 语义（O-08/P-03/P-05 各 2 变体；P-02 与 P-02Q 并列）。无论按「sound id（22）」还是「inventory 语义（19）」计，**每一个都对应一个真实 WAV + 一个可复现 gen py**；`manifest_v4.json` 亦登记 `root_pacing`（`asset: f35_root_pacing.wav`）。

## 三、root_pacing 的准确性质 + 「生产者缺位」字面含义

### 3.1 它是什么？——**既是音效语义，又由运行时信号触发**

- **是音效语义**：catalog 第 22 条 `root_pacing`（inventoryId `P-12`，语义「主线程起搏（卡死恢复/续跑）」），**有独立 WAV（f35_root_pacing.wav）+ 可复现 gen_root_pacing.py**，属 V4 冻结、人类 2026-11-09 全量批准 22 音之一。→ **它不是「缺音效文件」。**
- **触发源是运行时节奏信号**：该音的触发不来自 UI 事件，而来自 **F34-E 根起搏守护**在「根卡死 → 自动续跑（root_repacing）成功」时发出的一枚 `root_pacing` 信号。

### 3.2 触发链（代码级已闭合，实证）

```
F34-E guard (f34_eureka_guard.py) 检测根卡死 → _attempt_root_repacing → delivered=true
  → _publish_root_pacing_signal(root_id, attempts, at_ms)          [guard L1360-1361 / L1234]
  → POST /api/u6/signal（桥白名单：notification + payload.kind==='root_pacing' + mode token）  [u0_http_bridge.py L3376/L7899+]
  → _sse_bus_publish_sync → u6_signal.v2.published
  → 主进程 SSE → renderer → u6Signal.notifications
  → adapters.ts：通知差分 + payload.kind==='root_pacing' → emit('root_pacing', 'root-pacing:<signal_id>')  [adapters.ts L203-212]
  → SoundBridge 播 f35_root_pacing.wav
```

### 3.3 「生产者缺位」的**字面含义**

> **缺的不是音效文件，也不是 emit 代码，而是「运行态下活着的信号生产者」+「真实起搏场景的被诱发」。**

- **不是缺文件**：`f35_root_pacing.wav` + `gen_root_pacing.py` 均在盘、可复现、已冻结。
- **不是缺 emit 代码**：guard 发布函数、桥路由、渲染层 emit 三段代码**均已落地**且有 F40 单测：桥 7 新用例 + 79 回归 PASS、guard 4 用例 PASS、vitest 47/47 PASS（`w4p11` brief §三）。
- **缺的是生产者进程 + 触发源**：spec §十一 / note §十五-§十六 / tasks §十二 L355 / current-note L109 一致记载——**`F34-E guard` 仍未运行（heartbeat 陈旧）→ root_pacing 生产者缺位**。即：文档最后实测时点（2026-11-09）后整机重启，共享桥/核已由他方恢复，但 **F34-E guard 进程未再拉起**；无进程发信号 → 该音在真实运行中永不触发。
- **叠加缺口：真实起搏+发音未诱发**：即便 W4-P11 曾短暂拉起 guard（PID 25800）并验证「运行中/0 动作/无 blind」，**「真实根卡死→续跑→出声」这条端到端场景从未被诱发**（`w4p11` §七「真实起搏+发音未人为诱发」/ §八「真实起搏出声未诱发」；spec §十一「root_pacing 真实起搏+发音（未诱发）」）。

**一句话**：root_pacing 的「声音」和「发声代码」都齐；缺的是「该出声的运行时场景（根起搏）没有活的生产者去触发它，且真实场景从未诱发验证」——所以它被登记为「保留残差（原值保留、不宣称技术全绿）」。

## 四、直接回答人类疑问

**Q：是 F35 某个语义的音效缺失了吗？**

**A：不是。** 不是任何语义的音效文件缺失。22 个 sound id 的音效全部在盘、V4 已冻结、人类已全量批准。

**Q：「每一个语义都有一个可复现的 .py（音效文件）」这个前提成立吗？**

**A：成立（据实况）。** 22/22 sound id 各自都有：① 对应 WAV（`assets/audio/v4/f35_*.wav`）；② 可复现生成脚本（`scripts/sounds_v4/gen_<id>.py`）；③ catalog 资产映射与 `manifest_v4.json` 登记。`root_pacing` 也不例外（`f35_root_pacing.wav` + `gen_root_pacing.py`）。

**Q：那「root_pacing 无生产者」到底缺什么？**

**A：缺「运行时触发」。** `root_pacing` 这一语义的声音是被一个**运行时信号**（F34-E 根起搏守护在根卡死续跑成功时发出的 `root_pacing` 通知）触发的。当前缺的是：
1. **活的生产者进程**——F34-E guard 未在运行态常驻（文档口径：heartbeat 陈旧 / 未运行），故无人发信号；
2. **真实场景诱发**——「根卡死→续跑→出声」端到端从未被真实诱发验证。
两者是「生产者缺位」的字面所指；**与音效资产、与 emit 代码无关**（后者已就绪、有单测）。

## 五、结论候选 + 关键不确定点

**结论候选（供面-E leader 采用，本叶不裁决）**：
- F35 的 accepted residual **不是音效资产缺失**，而是 **`root_pacing`（P-12）这一语义的「运行时触发链」在真实运行态下未被激活**（F34-E guard 未常驻 + 真实起搏场景未诱发）；资产/代码均就绪并冻结。
- 因此「每个语义都有可复现音效」成立；残差是「运行时触发/验证缺口」，属「原值保留、不宣称技术全绿」的诚实登记，非功能缺陷。

**关键不确定点（资料不足则明写）**：
1. **guard 当前运行态未知**：本叶严格只读、未连端口/未起进程，无法确认「此刻」F34-E guard 是否已运行。文档口径（11-09 及 current-note 2026-11-24 断面）称未运行/缺位，但**未在 2026-11-24 重新实测**，故「缺位是否仍成立」属 `[当前不可判定]`。
2. **「生产者缺位」未拆分主因**：文档将「guard 进程未运行」（生产者进程缺）与「真实起搏+发音未诱发」（场景未诱发）并列为同一措辞，未拆谁为阻塞主因；若修复，二者需分别验。
3. **「生产者」有两处口径**：① 运行态生产者 = F34-E guard 进程；② 跨支线事件通道 = 桥路由 + guard 发布代码（W4-P11 已闭合）。「缺位」精确指①进程；若后续分账需明确区分「进程缺位」与「场景未诱发」。
4. **W9 为「全量批准」而非逐音留痕**：spec §十/note §十四-14.2 记为「人类全量批准 22 音并冻结（全量，非逐音记录）」；本叶据其判定资产已冻结，但**逐音听感签收未逐项留痕**，且本叶未听（只读）。
5. **未见 root_pacing 的 live/MDLT 端到端证据**：spec §十一、tasks L355 明确 live/MDLT 未做；本只读调研**未发现 2026-11-09 之后补做了 root_pacing 实证**的记录——若存在新证据，需主线程/面-E 另查覆盖。

## 六、证据锚点（file:line）

- `cherry-studio-v1.9/src/renderer/src/services/soundscape/catalog.ts:227-235`（root_pacing P-12 条目）、`:32`（asset import）
- `cherry-studio-v1.9/src/renderer/src/services/soundscape/adapters.ts:203-212`（kind==='root_pacing' → emit）
- `cherry-studio-v1.9/src/renderer/src/services/soundscape/types.ts:30`（'root_pacing'）
- `modules/模块0_核适配层/f34_eureka_guard.py:1234-1268`（_publish_root_pacing_signal）、`:1360-1361`（delivered 时发布）
- `modules/模块0_核适配层/u0_http_bridge.py:3376,7899-7937`（POST /api/u6/signal 白名单）
- `modules/模块15_音景资产/assets/audio/v4/f35_root_pacing.wav` + `manifest_v4.json:2116-2120`
- `modules/模块15_音景资产/scripts/sounds_v4/gen_root_pacing.py`
- `.trae/specs/f35-ux-soundscape/spec.md:100-106`（现状对齐）、`ledger/w4p11_root_pacing_wiring_brief.md:15-91`
- `.eureka/specs/F702-kernel-potential-release/spec.md:291,372,467`；`zhongda/05-acceptance-release/face-spec.md:20`（INV-E-2）
- `current-note.md:43,109`
