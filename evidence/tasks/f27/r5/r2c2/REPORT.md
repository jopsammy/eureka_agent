# R2 功能组 C2 执行报告（详情卡 / 紧凑·全屏 / 单一详情 / 最后工具 / 空态 / 密度 / 入场）

- 日期：2026-10-25
- Owner：R2 功能组 C2（唯一 owner：模块12 view 的 Card / Review / NodeDetailCard / CardModel + 相关测试）
- 范围：R5-08 / R5-09 / R5-10（UI 消费）/ R5-20 / R5-24 / R5-25
- 边界遵守：**未触碰** Panel / Canvas / Label / HUD / Termination / Receipt / actions；**未改** `public/`；**未启动** dev / 核 / 桥；**未改** `current-note.md`。
- 变更档：`.trae/documents/20261025_模块12_R5功能组C2详情卡.md`

## 一、ID 逐条状态

| ID | 状态 | 实现 | 证据 |
|---|---|---|---|
| R5-08 | 已实现（通道 A 绿） | `detailMode=compact|full`（宿主显式优先，缺省跟随全屏商店）：compact = 右下 **288px** 浮块（圆角 10，字号 9.5）；full = 右侧 **360px** 详情列（top/bottom 40，圆角 0，字号 10.5，任务/汇报全文内联）。不是同列缩放。 | `R4CardJump` R5-08 2 案（288/360、top/right/bottom、full 内联、compact 抽屉；显式模式与商店回落） |
| R5-09 | 已实现（通道 A 绿） | 删除两条 `<details>` 收纳摘要条；卡片内**恰一个** `详情` 按钮（文案只「详情」）→ 右侧抽屉，任务/汇报分区；full 列即详情（`[data-card-detail="inline"]` + 「详情」分区标题）。 | `R4CardJump` R5-09 3 案：入口数=1、文案=详情、`[data-panel]=0`、`<details>=0`、抽屉两侧 Markdown、XSS 不产元素 |
| R5-10 | 已实现（UI；数据侧 A 组） | `最后工具` 恒单行（`white-space:nowrap` + `text-overflow:ellipsis` + `overflow:hidden`）；`running/spawning → data-last-tool-live="true"`（动态重读由 A 组 hook 2s 驱动），其余静态；无 `lastTool` 整行省略（不伪造）。 | `R4CardJump` R5-10 1 案（单行/省略号/动态锚/静态/无工具） |
| R5-20 | 已实现（通道 A 绿） | 卡片进场 180ms 淡入 + `translateY(6px)/scale(.985)`（full 从右 10px 滑入），`prefers-reduced-motion: reduce` 关闭；切换节点原位替换，单卡不叠加。 | `R4CardJump` R5-20 1 案（animationName≠none、≤0.3s、单卡、切换节点仍 1 卡） |
| R5-24 | 已实现（通道 A 绿） | running/spawning 空态 =「正在链接拟态神经网络集群…」（抽屉与 full 内联一致）；非运行保留「数据未接入」/「执行失败，无最终汇报」。 | `R4CardJump` R5-24 2 案（running/spawning 正例 + completed/failed 诚实空态；反事实） |
| R5-25 | 已实现（通道 A 绿） | compact 9.5px / 行距 3px；full 10.5px / 内边距 ≤12 / 正文 ≥10 / 行距 ≤1.6×；详情分区只留 8px；两列网格消除逐行大留白。 | `R4CardJump` R5-25 1 案（字号/行距/内边距/正文） |

## 二、改动文件

模块12（`modules/模块12_集群树可视化`）：

| 文件 | 改动 |
|---|---|
| `src/view/ClusterTreeCardModel.ts` | 新增 `NodeDetailMode` / `resolveDetailMode` / `isLiveToolState` / `detailEmptyTextOf` / `lastToolOf`（纯函数） |
| `src/view/NodeDetailCard.tsx` | compact/full 两种布局；单一 `详情` 入口；`最后工具` 行；R5-24 空态；进场动画；密度；`data-output-kind` 上移卡片根；全屏内联任务/汇报（逐分区 `data-detail-source`） |
| `src/view/ClusterTreeReviewDrawer.tsx` | `emptyText` + `taskSource/reportSource` 逐分区来源（`data-detail-source`）；`data-review-density="dense"`；字号/间距收紧 |
| `src/__tests__/cardModel.r2c2.test.ts` | 新增 4 案（mode / live / lastTool / emptyText，含反事实） |

测试（cherry 渲染层，测试口径同步）：

| 文件 | 改动 |
|---|---|
| `.../__tests__/R4CardJump.r4.test.tsx` | 重写详情相关断言；新增 R5-08/09/10/20/24/25 共 10 案；卡内 kind 锚点改卡片根 |
| `.../__tests__/ClusterTreePanel.f27b1.test.tsx` | 「开卡」锚点 `[data-panel="input"]` → `[data-cluster-card]` |
| `.../__tests__/R0RedF2ClickV103.r0red.test.tsx` | 同上（3 处） |
| `.../__tests__/R4CameraLayout.r4.test.tsx` | 同上 |
| `.../__tests__/R5VisualFidelity.r5.test.tsx` | 同上 |
| `.../__tests__/R4Integration.r4.test.tsx` | 同上 |

> 说明：`[data-panel="input|output"]` 是 R5-09 前的两条收纳条机判锚，已随结构合并退役；「卡片已打开」统一由 `[data-cluster-card]` 断言。未改任何产品级 Panel/Canvas/Label/HUD/actions。

## 三、测试执行（Python subprocess → node.exe；creationflags=0x08000000；≤300s/轮；未启 dev）

| # | 轮次 | 项目 | rc | 计数 | 日志 |
|---|---|---|---|---|---|
| 1 | module12 全量 | `module12-cluster-tree` | 0 | **7 files / 86 tests passed**（原 82 + 新 4） | `logs/r2c2_module12_all.log` |
| 2 | R4CardJump（含新增 R5 案） | `renderer-browser` | 0 | **1 file / 34 tests passed** | `logs/r2c2_card_jump_final.log` |
| 3 | R4Integration | `renderer-browser` | 0 | **1 file / 6 tests passed** | `logs/r2c2_integration.log` |
| 4 | R5bChrome | `renderer-browser` | 0 | **1 file / 4 tests passed** | `logs/r2c2_chrome.log` |
| 5 | R5bTerminationPortal | `renderer-browser` | 0 | **1 file / 5 tests passed** | `logs/r2c2_termportal.log` |
| 6 | ClusterTreeDetail | `renderer` | 0 | **1 file / 9 tests passed** | `logs/r2c2_detail.log` |
| 7 | 锚点回归（Panel.f27b1 / R0RedF2Click / R4CameraLayout / R5VisualFidelity） | `renderer-browser` | 0 | **4 files / 39 tests passed** | `logs/r2c2_anchor_reg.log` |
| 8 | typecheck web | `tsgo -p tsconfig.web.json` | 2 | **本组文件 0 error**；唯一报错来自并发 C1 在飞文件 `R2C1DetailSafe.r2c1.test.tsx(83) TS2741`（非本组写面；另一轮曾捕获其 `ClusterTreeCanvas.tsx` 瞬时语法错，复跑已消失） | `logs/r2c2_typecheck_web3.log` / `logs/r2c2_typecheck_web_final2.log` |

> typecheck 口径：全量 web 检查已编译到本组全部文件，多轮输出中**没有本组文件的任何 TS 错误**（此前 `previewOf` 未使用已删除）；报错仅为并发 C1 在飞文件，按「跨线不私改」纪律留待其 owner 收口。C1 收口后应复跑一次全量确认 0 error。

## 四、关键判定与证据

1. **两种布局不是缩放**：compact `width=288px, right=8px, bottom=48px, border-radius=10px`；full `width=360px, top/bottom=40px, right=0px, border-radius=0px`（浏览器 computed 断言 + 反事实）。
2. **单一详情入口**：`document.querySelectorAll('[data-review-open]').length === 1`；卡片内 `[data-panel]` 与 `<details>` 均为 0；抽屉 `[data-review-section]` 依次 task/report，两侧各一个 `[data-review-md]`。
3. **最后工具纪律**：仅 `childDetail.lastTool`；trim 后为空 ⇒ `null`（无行）；running/spawning 才带 live 锚；单行 ellipsis 由 computed style 钉死。
4. **空态分档**：`detailEmptyTextOf` 纯函数 5 案 + 渲染 2 案；running/spawning 不出现「数据未接入」，completed/failed 不出现链接文案。
5. **入场动效**：`animationName != none`、`animationDuration ≤ 0.3s`；CSS `prefers-reduced-motion: reduce { animation: none }`。
6. **不双开**：同节点单卡；切换节点后 `[data-cluster-card]` 仍为 1 且 id 更新。
7. **数据真实性**：任务/汇报保留「显式宿主 > 子会话消息 > 委派块兜底」优先级，并按分区标注 `data-detail-source=message|block`；终止/失败文案仍按既有事实渲染。

## 五、未决 / 已知边界

- **Panel 未传 `detailMode`**：本组按 R0 契约允许的回落读取模块内全屏商店（`useBodyFullscreen`），因此生产上 compact ↔ full 已随「全屏/紧凑」按钮切换；S 组后续接线显式传入时**显式值优先**，无需再改 Card。
- **full 无 `详情` 按钮**：详情列本身即完整详情（含「详情」分区标题），避免与抽屉重复；R5-09 的「单一入口」在 compact 成立，full 为已展开态。
- **通道 B（MDLT）未执行**：按任务书不启动 dev；compact/full 的真实观感、动效手感需 R4 活测车道确认。
- **R5-24 边界**：仅 `running/spawning` 用链接文案；`settling/requested/blocked/unknown`（output kind 为 running）仍用「数据未接入」，与 R5-24 原文口径一致。
- **并发外部件**：`R2C1DetailSafe.r2c1.test.tsx` 与 `ClusterTreeCanvas.tsx` 本轮由 C1 组在飞（mtime 04:17–04:18），typecheck 的外部报错归其收口；本组未触碰。

## 六、风险

1. `[data-panel]` 机判锚退役属**测试口径变更**；若其他在飞测试仍引用该锚点，需按本报告同步为 `[data-cluster-card]`（已全仓检索：cherry `src` 内 0 残留）。
2. compact 宽 288 在 380px 视口下有 `max-width: calc(100% - 16px)` 兜底；仍保留「380 不横向溢出」回归。
3. full 列的 360px 与 Panel 安全区 insets（`right: fullDetail ? 360 : 0`）由 S 组接线；本组只负责卡片自身宽度。
4. 终止理由在 compact 下需点 `详情` 查看（两条摘要条已合并）；full 内联直接可见。若人类希望卡面直接显示终止理由，可作为后续小增量。

## 七、下一步

1. S 组接线 Panel `detailMode`（显式）与 insets right=360；R3 集成切 dist 后跑全量回归。
2. R4 通道 B（MDLT）：实测 compact/full 切换、详情抽屉、最后工具 running 刷新、入场动效（reduced 关闭）。
3. C1 收口后重跑全量 `typecheck web`，确认 0 error。
