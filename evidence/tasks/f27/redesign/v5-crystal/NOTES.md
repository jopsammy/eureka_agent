# v5-crystal · A 工程晶体 / 克制驾驶舱

> 产物：`test_reports/f27/redesign/v5-crystal/index.html`（单文件、`file://` 双击可开，无 CDN / 无构建 / 无外部资源）
> 本说明：`test_reports/f27/redesign/v5-crystal/NOTES.md`
> 证据：`evidence/preflight.json`（20 条 run + 交互流程 + RED/GREEN 记录）与 `evidence/shots/`
> 日期：2026-10-22　配方：A（`design/variants.md §1 A`）
> 性质：**只读样张**。未修改生产代码、未修改 `public/`、未启动 dev / 核 / 桥；所有语义为固定 mock，不是生产契约。

---

## 0. 一句话

**树是仪表盘，不是舞台**：G1 实心等轴测立方体承担九态语法，动效收紧到 running 呼吸 + 父→子边流，非全屏默认零标签，全屏按视野/密度/碰撞实时求解 A/B 标签；点击自动 320ms 聚焦 + 节点卡，卡内跳转会话 / 详情 / 终止；终止只产生结构化 tool-result 回执，父线程不出现 user message。

---

## 1. 核心视觉决策

### 1.1 实心等轴测立方体（不是药丸 / 卡片 / 白框）

- 正交等轴测（θ=30°）：`sx=(X−Z)·cos30°`、`sy=(X+Z)·sin30°−Y`；**顶面菱形 1.732:1**，左右竖直棱严格同 x。
- 顶面 + 左/右竖直侧面 + 三条倒角（full）/ 一条前倒角（compact）；节点内 **0 个 `<rect>`**，全部 `polygon / path / ellipse`。
- 两层接地影：紧影 `1.05L×0.55L` + 散影 `2.0L×1.0L`；无 `drop-shadow`、无整组卡片投影。
- G1 full 为主体（β=0.85）；13–17px 用 G2 tiny（β=0.52）；**G3 只给主根**（插槽 + 两条短根须，β 随生命周期 0.75 / 1.0）。
- 材质：哑光矿物，顶/左/右三面明暗差，浅色主题使用暖墨语义描边；无纯白硬框。

### 1.2 九态语法（四通道 + 符号/环/影）

| 状态 | 一眼读法 |
|---|---|
| requested | 22% 半透空壳 + 虚线核心 + 虚线接地环，**不实心** |
| spawning | 小核心（rising）+ 60% 面 + 呼吸前的一次性成长语义 |
| running | 实心体 + 琥珀内芯 + 实心点 + 呼吸 |
| blocked | 实心体 + 紫 split 内芯（中缝 ≥1.5px）+ 双竖条 + 缺口环 |
| settling | 实心体 + 收缩内芯 + 收束点 |
| succeeded | 实心体 + 无内芯 + 短横 + 实心影 |
| failed | 实心体 + 裂缝（fracture）+ chip + 断环 |
| cancelled | 实心体 + 竖直切面（shear）+ 断环 |
| unknown | 缺右面 + 30% 面 + open 上缘 + 断影 |

当前场景 23 节点：九态各至少 1 个；6 桶计数守恒（`running 6 = spawning 1 + running 4 + settling 1`）。终端节点仍保留体量，终止由切/裂承担。

### 1.3 动效（D2 收紧）

- running 呼吸≤16（实际 1600 当前 4、96 节点 8），3.2s；`prefers-reduced-motion` 下强制 0 循环。
- 父→子边流≤24（实际 1600 当前 3、96 节点 8），2.0s / 12px；仅 running 子节点边流动。
- blocked 进入时一次性双拍（240ms）后静止；不持续循环。
- 无粒子（`data-motion-particles=0`）；根光池静态；空闲零 rAF、零无限动画（idle 实测 `infinite=0`、`rAF500ms=0`）。

### 1.4 标签（A/B 两层，C 层关闭）

- 非全屏默认 **0 标签**；hover 出 1 条 + 3 个增量字段（运行时长 / 工具量 / 最后命令）；选中/focus 才显示 focus + 祖先链（≤4）。
- 全屏按 `motion-labels §5.5` 公式实时求解；`maxFull=40`，C 层关闭。1600×980 / 96 节点：**33/40**；1100×760：**23/29**；全部零碰撞、零压节点、零出界。
- 强制集：hover / selected / focus + 祖先链；depth≤2 的 blocked/failed/cancelled 全保留；depth>2 前 12，溢出显示 `异常 +N`（当前大样本 `+4`）。
- 视觉：贴地墨字无底板、无白框；3px 同舞台底色 halo；0.75px 引线、端点 1.5px，长度 ≤26px；`pointer-events:none`。
- 极少数无法就近落位的强制异常会被 **pinned** 到顶/底边条（`data-label-pinned=1`），不静默丢失；pinned 项不画引线（避免制造“已连到节点”的假象）。最终 1600 全屏 4 条、1100 全屏 2 条，其余标签均贴节点。

### 1.5 交互

- 单击节点 = 选中 + **自动 320ms 聚焦** + 节点卡；无「聚焦」按钮。
- 聚焦取景：子树 bbox 占安全区 72%，选中节点落在 (55%, 50%)；`k` 优先 1.35–1.8，必要时回落；非焦点 0.28 / 祖先 0.72 / 边 0.18。
- 节点卡：`跳转会话 →`（模拟 `NAVIGATE_SUBAGENT`，历史只读禁用）、`详情`、`终止`；按钮均 `stopPropagation`。
- 双击节点 = 聚焦整棵分支；空白 = 关卡拉回一级；Esc 按层级关闭；滚轮缩放 / 拖拽平移；拖拽后 250ms 内点击只选中。
- 跳转后 `← 返回集群树` 恢复 camera / selected，不重跑聚焦动画；实测 `camDelta=0.0`。

### 1.6 终止 / 回执

- 范围：`subtree` 默认（含全部下级）/ `node`（仅当前，叶子自动隐藏范围选择）。
- 理由：3 个预设（方向不对了 / 证据不够，没法确认 / 我不需要了 / 计划变了）+ 自定义（≤120 字）+ **不提供理由（人类终止）**；无二次确认，理由未选 / 自定义为空时确认禁用。
- 确认后：A/B 完成回执 + C 终止回执 **三条并存**；A/B 仍 completed，C 变 cancelled；父线程 `user_messages_added=0`、`parent_interrupted=false`、`promptCalls=0`。
- 无理由：`reason_code=null`、`reason_text=null`、`confirmed_at` 非空、`evidence=2`；UI 明示「人类终止（无理由）」「已确证 ≠ timeout / ≠ error」。
- 回执抽屉展示 tool-result 徽标、父会话只读投影（无 user 气泡）、事件流白名单、原始 JSON。**没有把终止显示成父会话 user message**。

### 1.7 回合归档 / 缩略扩补图

- 一次发送 = 一回合：`data-turn-key`（如 `ses_root187#round_msg_2041`）；节点 id 前后缀按回合命名空间（如 `C_187`），避免跨回合 id 交集；UI 去掉后缀显示。
- 归档：当前回合钉住卡（LIVE / #187 / 标题 / 提示词摘要 / 计数 / M0）→ 日期组（今天展开，昨天 / 10-20 / 10-19 折叠）→ 历史行展开（M1 + 分支完成度 + 治理摘要 + 载入只读回放）。
- M0 196×66 / M1 240×104 / M2 560×280；**`[data-thumb] [data-node] = 0`、无 `[data-label]`、无缩放 / 拖拽 / 终止 / 跳转**；M2 仅异常编号 1–8 可读。
- 历史只读：无终止入口；跳转按钮在回放中 `aria-disabled=true`；回放快照 64 节点，live 不改变回放 DOM。

### 1.8 治理

- 主树画布 **0 治理节点**；右下 dock 折叠 4 字段：`治理 9 · 运行 3 · 阻塞 1 · 最深 3`。
- 展开按 Geass → Homura → GN-004 三族、9 个成员；点击成员只读详情，默认不发 `NAVIGATE_SUBAGENT`；「定位业务父节点」回主树。
- 业务 / 治理计数分列；全屏隐藏 dock，只留底栏 `治理 9` chip，点开只读 sheet。

### 1.9 主题 / 场景

- `sand` 默认；`ink` 全屏自动切换，退出恢复原主题；两主题同 DOM、同布局，只换 token。
- 场景：当前 / 归档 / 非集群 / 大宽度 / 全屏（按钮）。`idle` 完全静止（0 循环、0 rAF、0 标签）；`large` 96 节点自适应 fit；380 面板 large 聚合 `+70` 为 26 个代表节点，底栏显式标注。

---

## 2. 与基线 / 配方的取值对照

| 项 | 基线 | 配方 A | 本样张 |
|---|---|---|---|
| 主体几何 | G1 主体，G2 tiny，G3 根/分支根/焦点链 ≤9 | G3 仅主根 | G1 主体；G2 仅 LOD tiny；**G3 仅主根 1 个** |
| 呼吸 / 流动 | ≤24 / ≤32 | ≤16 / ≤24 | ≤16 / ≤24（实测 8 / 8 上限） |
| 标签上限 | 48 | 40 | 40 |
| C 层 | k>1.2 | 关闭（1.6 才开） | **关闭** |
| 默认主题 | sand | sand / ink 全屏或夜间 | sand 默认；全屏自动 ink |
| 无粒子 | 必须 | 必须 | `particles=0` |
| 标签视觉 | 无底板、同底色 halo、短引线 | 同基线 | 同基线（3px halo / 0.75px 引线 / ≤26px） |

**偏离基线的取值（配方 A 允许）**：呼吸/流动预算收紧；`maxFull=40`；C 层关闭；G3 仅主根。未偏离 §11 红线、D-09、D-17、D-18 与投影数学。

---

## 3. 机判锚点（已做 / 未做）

### 已做

- 节点：`[data-node]`、`data-state`(9)、`data-bucket`(6)、`data-geom`、`data-geom-version="f27-cube-1"`、`data-lod`、`data-body-ratio`、`data-z`、`data-terrace`、`data-depth`、`data-branch`、`data-turn-key`、`aria-label`。
- 面：`top / left / right / bevel-nw / bevel-ne / bevel-front / core-top / core-side / chip / cut`、`[data-face^=core]`、`[data-role=contact]`；节点内 `rect=0`。
- 标签：`[data-label]`、`data-label-count`、`data-label-budget`、`data-label-tier`(A/B)、`data-label-forced`、`data-label-pinned`、`data-label-overflow`、`data-label-ink-ratio`、`data-leader-max`、`[data-hover-field]`（恰好 3）。
- 图例：6 个 `[data-legend-item]`，每项内置 3 面立方体 glyph；`[data-role=swatch]=0`；`aria-pressed` 可切换筛选。
- 缩略图：`[data-thumb]`、`data-thumb-tier`(M0/M1/M2)、`data-thumb-nodes`、`data-thumb-anomalies`、`data-thumb-omitted`、`[data-anomaly-index]`、`data-readonly`。
- 镜头：`[data-cam-world]` transform、`data-cam-k/tx/ty`（body + stage）。
- 动作：`[data-node-card]`、`[data-jump-session]`、`[data-detail]`、`[data-terminate]`、`[data-nav-path]`、`[data-return-cluster]`。
- 终止：`[data-term-modal]`、`[data-term-scope]`、`[data-term-reason]`、`[data-term-consequence]`、`#termConfirm`。
- 回执：`[data-receipt-kind="task_terminated"]`、`data-receipt-delivery`、`[data-receipt-badge]`（回执抽屉徽标）。
- 治理：`[data-gov-dock]`、`[data-gov-field]`（4）、`[data-gov-family]`（3）、`[data-gov-member]`（9）、`[data-gov-node]`（0）。
- 回合：`[data-turn-key]`、`[data-readonly]`、`[data-unassigned-count]`。
- 全屏 / 运动：`data-fs`、`data-motion-active`、`data-motion-breathing`、`data-motion-flow`、`data-motion-particles`、`data-idle-static`、`data-aggregated-count`。

### 未做 / 已知不足（如实登记）

1. **未实现 `[data-term-unconfirmed]` mock 分支**：样张只演示 `confirmed_at` 已确证的终止；未确证时「节点保持原状态 + 未确证 overlay」的 UI 没有专门入口。回执字段与语义已在 NOTES / 代码里保留。
2. **未实现 `data-label-revision` / 140ms 成员冻结的显式读数**：求解器在缩放/平移停止 190ms 后重建，标签层在移动中降透明；但没有暴露 revision 计数、成员冻结窗口的独立锚点，也没有做“同输入 10 次求解对称差”的机测。
3. **spawning / settling / failed / succeeded 的一次性动效只做静态形态**：没有 700/420/240ms 的入场动画；状态由面透明度 / 内芯尺寸 / 切口 / 短横区分，符合“没有动效也能读”但未演一次性动效。
4. **全屏标签不总填满预算**：1600 大样本 33/40、1100 23/29；原因是 completed（非分支根）按基线不进入常驻池，且极少数强制异常被 pinned。这是设计取舍，不是求解失败；`label.count ≤ budget` 成立。
5. **380px 面板 large 为聚合总览**：`data-node=26`、`aggregated=70`，保留根/分支根/异常/running/requested；隐藏节点不伪造、底栏显式标注。380 面板不是主要试玩视口。
6. **380px 面板 current 保持 23 个 tiny 节点**（未在 L<13 时聚合完成叶），以确保九态在当前场景仍可逐一看清；如需严格 D-13，应改为聚合完成叶并牺牲部分状态可见性。
7. **父线程回执为 mock**：`user_messages_added=0`、`parent_interrupted=false`、`promptCalls=0` 是样张内模拟值，不是对真实核 / Cherry / 桥的实测；原始 JSON 仅用于样张演示。
8. **治理成员 / 回合历史为固定 mock**：9 个治理成员、8 条历史回合、M0/M1/M2 指纹均由固定数据生成；不接 registry，不代表生产 `turnKey` / `governance_type` 已实现。
9. **回放为合成快照**：`载入只读回放` 用 seed 生成 64 节点快照，不是从真实历史回合还原；只用来说明只读边界。
10. **无 D1 / D3 显式切换 UI**：样张默认 D2；`prefers-reduced-motion` 自动回退 D1；D3 粒子按配方 A **不做**，没有开关。
11. **全屏 API**：优先调用 `requestFullscreen()`，失败时以 `data-fs=true` 的固定覆盖层模拟；headless 预闸记录 `nativeFallback`。
12. **图例筛选**：点击底栏六桶会做视觉筛选（透明度），不改变 VM / 计数；不是生产筛选器。

---

## 4. 机器预闸结果

运行：

```powershell
python D:\eureka_agent\test_reports\f27\redesign\v5-crystal\evidence\preflight_runner.py
```

结果（`evidence/preflight.json`）：

- 20 runs：**19 PASS / 0 FAIL / 0 UNDECIDABLE / 1 NA**（`fullscreen@380`，`panel-viewport: no fullscreen surface`）
- `playable: true`
- 1600×980 / 1100×760 五场景均 `docOverflow=false`；`console=0`、`pageerror=0`、`externalRequests=0`
- 全屏标签：1600 大样本 33/40（墨迹 2.9%）、1280 28/35（3.6%）、1100 23/29（4.2%）；标签两两碰撞 / 压节点 / 出界均为 0；`pointer-events:none`
- 当前 1600：23 节点、9 态、6 桶守恒、`rect=0`、`isoRatioMaxDev≈0`、非 G3 body ratio ≥0.85、G3=0.75
- 归档：M0 present、`[data-thumb] [data-node]=0`、thumb labels=0、readonly=true；M2 `anomaly-indexed=4`、`omitted=0`
- idle：1 节点、0 循环动画、0 标签、0 rAF
- 380 large：26 个代表节点 + `aggregated=70`；面板标签 0
- 运动：1600 当前 `breathing=4 / flowing=3`；96 节点 `breathing=8 / flowing=8`；`particles=0`

交互流程（同 JSON `flows`）：

- 终止（有理由）：3 条回执；A/B completed、C cancelled；`user_messages_added=0`、`parent_interrupted=false`、`promptCalls=0`、`parentUserMsgDiff=0`、`userBubbles=0`。
- 终止（无理由）：`reason_code=null`、`reason_text=null`、`confirmed_at` 非空、`evidence=2`；UI 含「人类终止（无理由）」。
- 跳转：`NAVIGATE_SUBAGENT` 模拟 1 次；path `R / A / A1 / A1a`；返回 `camDelta=0.0`，不重跑聚焦动画。
- 归档：M1 展开、M2 打开、`[data-thumb] [data-node]=0`、无终止、readonly=true。

RED/GREEN（`redGreen`）：running≠completed、requested≠completed、节点 rect=0、缩略图隔离、idle 静止 五项均先验“反事实应失败”，再验正向成立。

> 机器绿 ≠ 人类批准；样张绿 ≠ 生产绿。R1 状态真相 / R2 终止语义 / R3 回合 / R4 视觉仍未因本样张闭合。

---

## 5. 人类试玩建议（按关注点）

1. **立方体是否立得住**：1600 当前 / 1100 当前；看顶面菱形、竖直侧面、接地影，而不是“厚卡片”。
2. **异常是否第一眼**：当前场景右侧 C 分支（blocked / failed / cancelled），全屏大样本的异常强制标签与 `异常 +4`。
3. **克制是否可接受**：非全屏默认 0 标签；hover 任意节点出现 1 条标签 + 3 字段；全屏 33/40 是否偏空 / 偏密。
4. **自动聚焦**：点 C 分支根（3 秒内镜头到位、节点卡出现）；点「跳转会话」→ 返回，镜头不应再动一次。
5. **终止语义**：点 C / 任意 running，终止 → 选「不提供理由」→ 看三条回执；确认父线程没有 user 气泡。
6. **归档 / 缩略图**：归档 → 展开 #186 → 点 M1 → 看 M2 的异常编号与右侧列表；确认缩略图内没有可操作节点。
7. **非集群**：切换“非集群”后画面完全静止、0 委派 / 0 治理 / 0 回执；全屏按钮对非集群会提示不进入。
8. **治理**：右下 dock 折叠四字段 → 展开三族 → 点成员只读详情 → 定位业务父节点。
9. **双主题 / 全屏**：全屏自动 ink；退出回 sand，镜头与标签恢复；无白框 / 无药丸 / 无独立色块图例。

---

## 6. 文件与边界

- `index.html`：单文件自包含；无外部图片、字体、CDN、fetch。
- `NOTES.md`：本文件。
- `evidence/preflight.json`：20 runs + flows + redGreen；`evidence/shots/` 为对应截图与关键流程截图（含 hover、卡片、终止、回执、M2、回放）。
- `evidence/preflight_runner.py`：预闸复算脚本（Playwright，`file://`，headless）。
- 未改动：生产代码、`public/`、`.trae/rules/`、模块目录、参考仓。

**一句话边界**：这是 A 配方的可试玩样张，用来裁决“立方体是否可信、全屏标签是否克制、终止语义是否读得懂”；不是 f27 生产实现，也不是 R1–R4 的闭合证据。
