# v8-steady · F1 稳态融合（Steady Merge）

> 日期：2026-10-22　性质：**样张**（只写 `test_reports/f27/redesign/v8-steady/`）。
> 未修改生产代码、未改 `public/`、未启动 dev / 核 / 桥。
> 施工依据：`design/baseline.md`（D-01~D-18）、`design/variants.md §2 F1`、`geometry.md`、`motion-labels.md`、`interaction.md`、`acceptance.md`、人类反馈 `20261022_模块0_f27集群树视觉交互重构.md §七`。
> 本轮补齐：人类第二轮「图例两者都要重做」→ L1 状态语法托盘 + L3 状态镜；默认不常驻色块图例条，托盘 / 镜面与主树共用立方体几何。

---

## 0. 一句话

**以 A 的工程晶体为骨、B 的根/缩略扩补图为辅、C 的 LOD 与标签预算为底**：一稿可以天天开着；1600 全屏 96 节点只常驻 **22 个标签（预算 24，永不 35+）**；异常、焦点、祖先链、分支根永远先被看见。

---

## 1. 融合点（逐项可查）

### 1.1 骨架（A · 工程晶体）

- **真等轴测实心立方体 G1**：顶面 + 左/右竖直面 + 3 条倒角（full）/ 1 条（compact）/ 0（tiny）；30° 正交，顶面宽高比 1.732；节点内 `<rect>` = 0；无白描边、无药丸、无卡片投影。几何以 D1 参考图的 30° 正交实心立方体为参照；标签**不照搬** D1 的深色小卡，按人类 §7 用贴地墨字 + 短引线。
- **9 态 → 6 桶守恒**：`requested` 空心（面 α .22 + `core-outline` + 虚线接地环）→ `spawning/running/settling` 内芯三态 → `blocked` 双半芯 + 缺口环 → `succeeded` 实心无核 → `failed` 裂（fracture + chip）/ `cancelled` 切（shear）→ `unknown` 右面缺失。
- **D2 动效预算收紧**：running 呼吸 ≤16、流动边 ≤24；blocked 进入时一次性双拍；其余静止；idle 0 循环 / 0 rAF。
- 镜头 320ms 聚焦 / 280ms 回退 / 320ms 适配；选中落在安全区（55%, 50%）；节点卡内「跳转会话 →」，**没有「聚焦」按钮**。
- ribbon 7 段 + 底栏状态句、终止弹窗（范围 / 理由 / 后果预览）、回执抽屉（A/B 完成 + C 终止并存）、按日归档、只读回放、双主题同布局。

### 1.2 温度（B · 暖砂苗圃，仅根部）

- **G3 只给主根 + 分支根（当前 4 / 大样本 5，`G3_MAX=5`）**：插槽（菱形凹）+ 土痕（两层暖褐椭圆）+ 2 条短根须；`β` 随生命周期 0.40→0.55→0.75→1.00（blocked .85，终止保留停止高度），**高度只表达生命周期，不表达优先级**。
- 普通叶子仍为 G1/G2；不做全树生长、不做芽点、不做粒子。
- 标签取 B 的柔（halo 3.5px、引线 0.6px / α .22 / ≤22px），字号仍按 A（11.5 / 11 / 10.5）。

### 1.3 底座（C · 仪表密林，只取 LOD 与预算）

- LOD：`L≥22` G1 full → `17–22` G1 compact → `13–17` G2 tiny → `<13` 聚合 completed 叶（异常 / running / requested 永不聚合）。
- 标签唯一公式（`motion-labels §5.5 computeBudget`）**maxFull=24**；A/B 层常驻，**C 层仅 `k>1.2`** 且为 ≤6 字短名。
- 全屏异常 HUD `异常 +N`；底栏 `标签 N/预算 · 聚合 +N`。
- M0/M1 结构指纹 + 分支字母 + 1px 暖褐基线（B 的「地」，不画土痕）；M2 分支字母 + 异常编号 1–8 + 补注列表。

---

## 2. 关键实测（`evidence/preflight.json`）

> Playwright headless，`file://`，20 次运行 = 5 场景 × 4 视口；1 条 `fullscreen@380` NA（面板无全屏面）。

| 项 | 实测 |
|---|---|
| 总判定 | **19 PASS / 0 FAIL / 0 UNDECIDABLE / 1 NA**，`playable: true` |
| 1600×980 大样本全屏 | **标签 22 / 预算 24**（forced 18，异常溢出 +4，C 层 1 个，k=1.31，墨迹 2.07%） |
| 1280×900 大样本全屏 | 标签 21 / 预算 21 |
| 1100×760 大样本全屏 | 标签 18 / 预算 18 |
| G3 数量 | 当前 4（根+A/B/C）/ 大样本 5（根+A/B/C/D），≤5 |
| LOD 三档 | `full` / `compact` / `tiny` 均在样张中出现（1600 full、1100 compact、380 tiny；current 滚轮缩放过程可连续跨越三档） |
| 聚合 | 380 large `聚合 +70`；380 current `+5`；1600/1100 large 因 L≥13 不聚合（`+0`，如实显示） |
| idle | 无限动画 0 / rAF500ms 0 / 标签 0 / 呼吸 0 / 边流 0 |
| 溢出 | 1600×980、1100×760 全场景 `docOverflow=false` |
| 错误 | console 0 / pageerror 0 / externalRequests 0 |
| 节点结构 | `[data-node] rect = 0`；顶面比例最大偏差 ≤2%；`data-z` 逆序 0；body-ratio 地板通过 |
| 标签 | 标签/标签、标签/节点、出界均为 0；`pointer-events:none`；hover 增量恰好 3 字段（卡高 88.5px） |
| 状态语法 | L1 托盘 **9 态 / 6 桶**（每项 22px 立方体、定义 8–9 字，`swatches=0`、`geom=f27-cube-1`）；点选 `running` 过滤 17/23、再点归零、Esc 关闭；L3 状态镜在 hover 卡与节点卡均出现（同桶兄弟 3、6 桶归属 6、当前桶 1）；1600 与 1100 开托盘均 `docOverflow=false` |
| 全屏退出 | 200ms 内标签 0；镜头回到进入前（k 1.29 → 1.29） |
| 缩略图 | `[data-thumb] [data-node] = 0`；`[data-thumb] [data-label] = 0`；M0/M1/M2 齐全；历史只读 |
| 治理 | 主画布 `[data-gov-node] = 0`；dock 4 字段 / 3 族；业务与治理计数分列 |
| 终止（有理由） | 回执 2×task_result（A/B completed）+ 1×task_terminated（C cancelled）；`user_messages_added=0`、`parent_interrupted=false`、`promptCalls=0`、`parentUserMsgDiff=0`、`userBubbles=0` |
| 终止（无理由） | `reason_code=null`、`reason_text=null`、`confirmed_at` 存在、`evidence=2`；同样 0 user message |
| 跳转 | `NAVIGATE_SUBAGENT` 计数 1；路径 R / A / A1 / A1a；返回相机差 0.0 |
| 自动聚焦 | 点击后 340ms 采样：cam 已变化、卡已开、无 focus 按钮；选中点 (55.4%, 49.8%) |

复算：

```powershell
cd D:\eureka_agent\test_reports\f27\redesign\v8-steady
python evidence\preflight_runner.py
```

输出 `evidence/preflight.json` 与 `evidence/shots/*.png`；单轮总耗时 < 5 分钟。

---

## 3. 偏离基线的取值（全部显式登记）

| 项 | 基线 / 配方 | 本稿 | 理由 |
|---|---|---|---|
| 全屏标签上限 | baseline §9 F1 `maxFull=48`；motion-labels 默认 48 | **24** | 人类 2026-10-22 明确「1600 大样本 ≤24，动态预算可更低，绝不 35+」。以人类最新指令覆盖配方上限；实测 22/24。 |
| 标签引线 | baseline D-17 0.75px / ≤26px | **0.6px / α .22 / ≤22px** | F1 取 B 的柔；更克制、少噪声。 |
| C 层 | v5 仅 A/B | **A/B 常驻 + C 仅 k>1.2（≤6 字）** | F1 配方要求；实测 1600 fullscreen k=1.31 出现 1 个 C。 |
| G3 范围 | baseline 允许 ≤9；A 仅主根 | **根 + 分支根，≤5** | F1 明确 5 个；当前 4、大样本 5。 |
| G3 blocked β | baseline 0.85；v5 落 1.00 | **0.85** | 与 9 态表一致，避免 blocked 被读成「完成高度」。 |
| 缩略图 | baseline M0/M1 无字母 | **M0/M1 分支字母 ≤4 + 1px 暖褐基线** | F1 配方「结构指纹 + 分支字母 + B 的 1px 地线」。 |
| 分支根标签 | baseline 仅 64000 分排序 | **全屏强制保留** | 人类本轮明确「异常/焦点/祖先/分支根强留」；`forced` 18 仍 ≤24。 |
| 380 面板全屏 | 无定义 | **`innerWidth<600` 拒绝进入，提示用 1600/1280/1100** | 对齐 `acceptance.md` 的 `fullscreen@380 = NA`（面板无全屏面）。 |
| `<13px` 聚合 | baseline D-13 | **completed 叶按 L<13 聚合；异常/running/requested 不聚合** | C 的 LOD 底座；聚合数进入底栏 `聚合 +N`。 |

---

## 4. 机判锚点：做了 / 没做

### 已做（可在 DOM 直接查）

- 节点：`[data-node]`、`data-state`(9)、`data-bucket`(6)、`data-geom`、`data-geom-version=f27-cube-1`、`data-lod`(full/compact/tiny)、`data-body-ratio`、`data-z`、`data-terrace`、`data-depth`、`data-branch`、`data-turn-key`、`aria-label`。
- 面：`data-face=top/left/right/bevel-nw/bevel-ne/bevel-front/core-top/core-side/cut/chip`、`[data-face^=core]`、`[data-role=contact]`；`[data-role=slot|slot-deep|soil|soil-front|roothair]`（G3）。
- 标签：`[data-label]`、`data-label-count`、`data-label-budget`、`data-label-tier=A/B/C`、`data-label-forced`、`data-label-overflow`、`data-label-ink-ratio`、`data-hover-field`（恰好 3）、`data-label-pinned`。
- 状态语法（L2 / L1 / L3）：底栏只保留状态句与计数，每个数字前是 12px 同源立方体，**没有色块 / 色点 / 胶囊图例**；新增「立方体 glyph + ?」入口 `[data-role=state-tray-trigger]`（不是「图例」二字），点开 L1 状态托盘：`[data-tray-item]` ×9、`[data-tray-group]` ×6、22px 立方体 + 名称 + 计数 + ≤18 字人话定义，点选筛选 / 再点取消 / Esc 关闭；hover 与点击节点时，悬浮卡和节点卡内出现 L3 状态镜 `[data-state-mirror]`（当前态 + 同桶兄弟态 + 6 桶归属）。L1/L3 与主树共用 `cubeGlyphSVG` 与 `data-geom-version=f27-cube-1`，不另画菱形/圆点/胶囊。`[data-role=swatch] = 0`；`[data-legend-item]` 仅作为底栏状态句的筛选项保留。
- 缩略图：`[data-thumb]`、`data-thumb-tier=M0/M1/M2`、`data-thumb-nodes`、`data-thumb-anomalies`、`data-thumb-omitted`、`[data-anomaly-index]`；`.thumb-letter` / `.thumb-baseline`；`[data-thumb] [data-node] = 0`。
- 镜头：`[data-cam-world]`、`data-cam-k/tx/ty`（body / stage / world 三处同源）。
- 动作：`data-node-card`、`data-jump-session`、`data-detail`、`data-terminate`、`data-nav-path`、`data-return-cluster`。
- 终止：`[data-term-modal]`、`[data-term-scope]`、`[data-term-reason]`、`[data-term-consequence]`、`#termConfirm`。
- 回执：`[data-receipt-kind="task_terminated"]`、`data-receipt-delivery`、`[data-receipt-badge]`、`data-user-messages-added`、`data-parent-interrupted`、`data-prompt-calls`。
- 治理：`[data-gov-dock]`、`[data-gov-field]`（4）、`[data-gov-family]`（3）、`[data-gov-member]`；`[data-gov-node] = 0`；`[data-gov-anchor] = 0`。
- 回合：`[data-turn-key]`、`[data-readonly]`、`[data-unassigned-count]`。
- 运动：`data-fs`、`data-motion-active/breathing/flow/particles`、`data-idle-static`。
- 其他：`[data-role=stage-frame] = 0`；`filter` 不含 `drop-shadow`。

### 没做（如实登记，不冒充通过）

| 锚点 | 状态 | 说明 |
|---|---|---|
| `[data-term-unconfirmed]` | **未做** | 样张固定 `confirmed_at` 存在；没有 `confirmed_at=null` 的 R-5 分支。 |
| `parent.turn_state='not_active'` | **未做** | 回执固定 `continued`；没有父回合已结束分支。 |
| requested 缺会话时禁用跳转 | **部分** | 逻辑有 `!n.session` 判断，但 mock 数据给所有节点都生成了 session，故样张中 requested 仍可跳。 |
| 全屏恢复 `govOpen` | **未做** | 退出全屏恢复相机 / 选中 / 主题；gov 开合未纳入快照。 |
| 归档「只读跳转会话」 | **未做** | 按 baseline 本轮禁用（`aria-disabled=true`）。 |
| 真实 API 全屏 | **部分** | 调用 `requestFullscreen()`；headless 会回退到 `data-fs=true`，预闸记录 `nativeFallback`。 |
| R-1/R-2 状态真值（生产） | **不在样张范围** | 样张只证明视觉/交互结构；生产 `running` 与 `completed` 的同色缺陷仍待生产修复。 |
| settling 稳定性 | **未验证** | 样张包含 settling 夹具；真实链路可能 300ms 内跳过（D-11 允许不出现）。 |

---

### 4.1 图例 / 状态语法（本轮重做）

- **默认**：不出现独立色块图例条；底栏只保留状态句与计数（每个数字前是 12px 同源立方体），没有 `[data-role=swatch]`。
- **L1 状态托盘**：底栏「立方体 glyph + ?」入口（`[data-role=state-tray-trigger]`，不是「图例」二字）→ 9 态 / 6 桶；每项 22px 立方体 + 名称 + 计数 + ≤18 字人话定义；点状态筛选、再点取消、Esc 关闭。
- **L3 状态镜**：hover 节点 220ms 后，悬浮卡内出现 `[data-state-mirror]`（当前态 + 同桶兄弟态 + 6 桶归属）；点击节点后同一镜面也出现在节点卡内。镜面只展开当前桶，不并列 9 态，避免成为第二套大图例。
- **同一几何**：底栏 / 托盘 / 镜面全部由 `cubeGlyphSVG` 绘制，与主树共用 `data-geom-version=f27-cube-1`、`data-face` 三面与九态 core/cut；不是色块、药丸或第二套菱形。
- **实测**（`evidence/preflight.json`）：托盘 9 项 / 6 组、最小面数 6、`swatches=0`、定义最长 9 字；`running` 筛选 17/23 → 再点归零 → Esc 关闭；hover 与节点卡镜面均出现；1600 / 1100 开托盘 `docOverflow=false`。

## 5. 已知不足 / 风险（自列）

1. **24 上限是人为收敛，不是公式自然值**：baseline 的 F1 配方写 48；本稿按人类最新指令压到 24。若后续认为“太少”，应先确认是否放宽人类口径，不得在样张里偷改预算。实测 1600 大样本 22（2 个候选因碰撞落不下），不是“被裁到 22”。
2. **G3 的根/土痕是“辅”**：沙色下插槽/土痕偏淡，深色下更弱；只给 5 个节点，普通叶子没有插槽。若人类希望「一眼看出这是根」，需要加强土痕或给分支根加短码，但那会增加装饰，需另行裁决。
3. **380 面板大样本仍有轻微水平裁切**：96 节点压缩到 26 个代表节点 + `聚合 +70`，最外侧节点可能贴着舞台边缘；面板不做全屏，不承担“全图审阅”。
4. **全屏异常溢出是 HUD 数字**：1600 大样本有 4 个深层异常没有画布标签（`异常 +4`）；点 chip 可切到“只看异常节点”，不做“逐条钉住”。这符合基线“不静默丢失”，但深层异常仍需 hover / 筛选才能定位。
5. **归档是静态 mock**：回放用快照 VM，不模拟 live 事件到达；历史只读、缩略图隔离是结构性的，不是真实数据链路。
6. **全屏退出不恢复治理开合**：只恢复相机 / 选中 / 主题；`govOpen` 未入快照（见 §4）。
7. **深色主题的分支根土痕对比低**：`ink` 下 slot/soil 用暖褐，仍可能被读成阴影；沙色更清楚。
8. **C 层只在 `k>1.2` 出现**：1600 大样本全屏 k≈1.31 时有 1 个 C；若人类缩放更大，C 会增多但仍受 24 总预算约束。
9. **无二次确认**：终止靠“理由未选禁用 + 后果预览 + 提交中禁用”，不是二次弹窗；误点风险由禁用态承担。
10. **样张不等于生产**：R1 状态真相 / R2 终止语义 / R3 回合 / R4 视觉仍按 `interaction.md §9.4` 分开验收；本稿不声明 f27 闭合。
11. **状态镜只展开当前桶**：为避免变成第二套大图例，L3 只显示「当前态 + 同桶兄弟态 + 6 桶归属」，不并列全部 9 态；完整 9 态在 L1 托盘里按需查看。
12. **托盘筛选是样张视觉筛选**：点状态只改节点透明度（`.filtered`），不改 VM、计数与底栏总量；底栏计数始终是本回合全量。若要生产可用，需接真实筛选器并补契约测试。
13. **托盘的可发现性依赖底栏 glyph 入口**：默认不常驻 9 态名称，第一次使用需要先点 glyph + ?；这是对「所有图例都不好」的克制取舍，若人类认为入口太弱，可提高入口对比度而不恢复常驻图例条。

---

## 6. 人类试玩建议（只看机器不可替代的部分）

1. **1600 当前回合**：立方体是否“立得住”；root/A/B/C 的 G3 插槽与土痕是否可接受；异常（C 分支 blocked/failed/cancelled）是否第一眼可见。
2. **1600 大样本全屏**：22/24 个标签是否“既不满也不空”；异常 +4 的 HUD 是否够用；C 层短名是否抢戏。
3. **1100 大样本**：compact 立方体是否仍读得动；标签 18/18 是否过密。
4. **380 当前 / 大样本**：聚合 +5 / +70 是否可接受；面板 hover 单标签是否够用。
5. **终止**：C 分支终止后，A/B 完成 + C 终止三张回执是否清楚；父线程“无 user 气泡”是否可信。
6. **跳转**：节点卡「跳转会话 →」是否比“聚焦按钮”自然；返回是否无跳变。
7. **归档**：M0 → M1 → M2 是否保留了 V4 的“缩略扩补图”价值；分支字母/基线是否过多。
8. **idle**：是否真的完全静止；治理 dock 是否只回答数量/深度/状态。
9. **状态语法**：底栏 glyph + ? 入口是否可发现；L1 托盘的 9 态定义是否像「材料样本板」而不是图例；L3 状态镜是否帮助理解当前节点而不喧宾夺主。

---

## 7. 文件

| 文件 | 内容 |
|---|---|
| `index.html` | 单文件样张（无 CDN / 无构建 / 无外部图片字体） |
| `NOTES.md` | 本文件 |
| `evidence/preflight.json` | 20 次运行 + 8 条交互流（含状态托盘 / 状态镜 / 1100 托盘 / 无粒子边界）+ RED/GREEN 记录 |
| `evidence/shots/*.png` | 各场景/视口与交互流截图（含 1600 全屏、当前根部特写、终止、归档 M2、跳转） |
| `evidence/preflight_runner.py` | 可复算预闸（Playwright headless） |

> 本稿不修改生产代码；所有结论仅对 `v8-steady/index.html` 成立。
