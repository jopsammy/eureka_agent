# f27 样张机器预闸（人类试玩前）

> 日期：2026-10-22　性质：**验收设计**。不写样张、不改生产代码。
> 适用：`v5-crystal` / `v6-nursery` / `v7-dense` / `v8-steady` / `v9-immersive` 五稿。
> 权威：阈值来自 `baseline.md`（裁决 D-01~D-18）与 `motion-labels.params.json` / `geometry-spec.json`；本文件只把它落成"能跑、能复算、能判红"的预闸。
> 一句话：**每稿 5 场景 × 4 视口 = 20 次运行，每次输出一份 JSON；全部 PASS（或有理由的 NA）才允许交给人类试玩。**

---

## 0. 预闸纪律（先于任何断言）

1. **机器预闸 ≠ 人类批准**。样张绿 ≠ 生产绿（生产还有 R1 状态真相 / R2 终止 / R3 回合 / R4 视觉，见 `interaction.md §9.4`）。
2. **不得用整页截图代替 DOM 断言**；截图只做"观测确实发生"的辅助证据。
3. **不得以"碰撞 = 0"判密度合格**——V4 全屏 23/23 碰撞为 0 仍被判拥挤（`motion-labels.md:799`）。必须同时测预算与墨迹。
4. **不得以"有 class"判状态正确**——必须读 computed style 与几何结构（断环 / 裂纹 / 缺面）。
5. 单次运行 **≤5 分钟**（AGENTS §4.16）；探针循环必须有 deadline，禁无界；子进程必须无窗（py `creationflags=0x08000000` / node `windowsHide`）。
6. 每案先做**器械自检**（§5）；自检不成立 ⇒ `UNDECIDABLE`，不得报 PASS/FAIL。
7. 每案先跑 **RED 先证**（§6）；判据不能红过，不得用于判绿。

---

## 1. 运行矩阵（5 × 4 = 20）

| 场景 | 数据 | 1600×980 | 1280×900 | 1100×760 | 380×720 |
|---|---|---|---|---|---|
| `current` | 23 节点（22 业务 + 根） | 必跑 | 必跑 | 必跑 | 必跑 |
| `archive` | 8 历史 + 4 日期组 + 当前钉住 | 必跑 | 必跑 | 必跑 | 必跑 |
| `idle` | 1 节点（根），0 委派 | 必跑 | 必跑 | 必跑 | 必跑 |
| `large` | 96 节点（95 业务 + 根），深 6 / 宽 28 | 必跑 | 必跑 | 必跑 | 必跑 |
| `fullscreen` | **large 数据集全屏**（96 节点） | 必跑 | 必跑 | 必跑 | **NA**（面板无全屏） |

**NA 规则**：`fullscreen@380` 允许 `verdict:"NA"`，但必须写 `naReason:"panel-viewport: no fullscreen surface"`，并在样张 NOTES 登记。**除该条外任何 NA 都算未完成。**
**每稿 20 条记录**（含 1 条 NA 的也要有记录），汇总为 `evidence/preflight.json`。

视口定义：`w×h` 为 CSS px，`dpr` 记录实际值（headless 默认 1）。`380×720` 表示面板宽度下的布局（可用 CSS 容器查询或 `data-panel` 模拟，但 `innerWidth` 必须是 380）。

---

## 2. 每次运行必须输出的 JSON

```json
{
  "schema": "f27.preflight/1",
  "sample": "v5-crystal",
  "recipe": "A",
  "runId": "A:fullscreen:1600x980",
  "scene": "fullscreen",
  "viewport": { "w": 1600, "h": 980, "dpr": 1 },
  "env": {
    "url": "file:///D:/eureka_agent/test_reports/f27/redesign/v5-crystal/index.html",
    "timeOrigin": 1761111111111.5,
    "navType": "navigate",
    "fullscreenElement": true,
    "reducedMotion": false,
    "theme": "sand",
    "motionVariant": "D2"
  },
  "stage": { "w": 1600, "h": 980, "insetTop": 64, "insetBottom": 72, "pad": 10 },
  "node": {
    "count": 96,
    "states": { "requested": 9, "spawning": 0, "running": 10, "blocked": 9, "settling": 0,
                "succeeded": 57, "failed": 4, "cancelled": 6, "unknown": 1 },
    "buckets": { "requested": 9, "running": 10, "blocked": 9, "completed": 57, "terminated": 10, "unknown": 1 },
    "rectCount": 0,
    "zInversions": 0,
    "isoRatioMaxDev": 0.008,
    "bodyRatioMinNonG3": 0.52,
    "bodyRatioMinG3": 0.75,
    "bodyRatioFloorOk": true,
    "lodCounts": { "full": 40, "compact": 20, "tiny": 36 },
    "aggregated": 12
  },
  "label": {
    "count": 44, "budget": 48, "forced": 5, "overflowHud": 0,
    "inkRatio": 0.031, "tiers": { "A": 14, "B": 30, "C": 0 },
    "labelOverlaps": 0, "labelNodeOverlaps": 0, "outOfStage": 0,
    "leaderMaxPx": 24, "pointerEvents": "none",
    "hoverDelta": null
  },
  "overflow": { "scrollW": 1600, "innerW": 1600, "scrollH": 980, "innerH": 980, "docOverflow": false },
  "statusCounts": { "requested": 9, "running": 10, "blocked": 9, "completed": 57,
                    "terminated": 10, "unknown": 1, "total": 95, "sumCheck": true },
  "camera": { "k": 0.62, "kMin": 0.6, "kMax": 2.4, "focusMs": null, "focusInSafe": null, "camStackDepth": 0 },
  "receipt": {
    "present": false, "kind": null, "actor": null, "cause": null,
    "reasonCode": null, "reasonText": null, "confirmedAt": null, "evidence": 0,
    "delivery": null, "rendererVisibility": null,
    "parentUserMessagesAdded": null, "parentInterrupted": null,
    "abCompletedWithCTerminated": null, "promptCalls": null, "parentUserMsgIdDiff": null
  },
  "fullscreen": {
    "entered": true, "exitLabelCount": 0, "labelExitMs": 110,
    "cameraRestoreDeltaPx": 0.4, "nativeFallback": false
  },
  "thumb": {
    "present": true, "tier": "M0", "internalNodes": 0, "labels": 0,
    "zoomable": false, "draggable": false, "omitted": 12,
    "anomalyIndexed": 0, "anomalyOverflow": 0, "readonly": true, "navEvents": 0
  },
  "gov": {
    "dockFields": 4, "families": 3, "members": 9, "canvasGovNodes": 0, "anchors": 4,
    "businessCount": 95, "businessDepth": 6, "cameraChangedOnExpand": false
  },
  "motion": {
    "infinite": 10, "breathing": 10, "flowing": 22, "particles": 0,
    "rAF500ms": 0, "active": true
  },
  "errors": { "console": 0, "pageerror": 0, "externalRequests": 0 },
  "instrument": {
    "nodeHit": true, "fillParsed": true, "animationsEnumerable": true,
    "labelCountMatchesAttr": true, "navTypeIsReload": null, "screenshotVariance": 0.013
  },
  "verdict": "PASS",
  "naReason": null
}
```

### 2.1 字段来源（不许人工填写）

| 字段 | 来源 | 说明 |
|---|---|---|
| `node.count` / `states` / `buckets` | `document.querySelectorAll('[data-node]')` 的 `data-state` / `data-bucket` 计数 | 两者必须互相可推 |
| `node.rectCount` | `[data-node] rect` 计数 | 必须 0 |
| `node.zInversions` | 按 DOM 顺序读 `data-z`，计 `a[i] > a[i+1]` | 必须 0 |
| `node.isoRatioMaxDev` | 每个 `[data-face=top]` 解析 4 点算 `w/h`，取 `max(|r−1.732|/1.732)` | ≤0.02 |
| `node.lodCounts` | `[data-node][data-lod]` 分组计数 | 与 `L` 阈值一致 |
| `node.bodyRatioFloorOk` | 非 G3 节点 `data-body-ratio ≥0.45`；G3 节点 `≥0.40` | 任一不足 = false（红） |
| `label.count` | `[data-label]` 计数 | 必须等于 `data-label-count` |
| `label.budget` | 读 `data-label-budget`，并用 §2.3 公式重算 | 两者必须相等（±0） |
| `label.forced` | `[data-label][data-label-forced]` 计数 | — |
| `label.overflowHud` | `[data-label-overflow]` 的数值 / HUD 文案里的 `+N` | 异常溢出必须可见 |
| `label.inkRatio` | Σ(label rect 面积) / (stage.w × usableH) | ≤0.06（C 稿 ≤0.055） |
| `label.labelOverlaps` | 两两 `getBoundingClientRect` 相交（pad 0） | 0 |
| `label.labelNodeOverlaps` | 标签 vs 节点屏幕矩形（pad 0） | 0 |
| `label.outOfStage` | 标签矩形超安全区 | 0 |
| `label.hoverDelta` | hover 后 `[data-hover-field]` 计数 | 恰好 3（仅 hover 案） |
| `overflow.*` | `scrollWidth/scrollHeight` vs `innerWidth/innerHeight` | 四值相等 |
| `statusCounts` | 底栏状态句 / `data-label` 同源的 VM 计数 | `sum === total` |
| `camera.*` | `data-cam-k/tx/ty` 或 `[data-cam-world]` transform 反解 | k∈[0.6,2.4] |
| `fullscreen.*` | `document.fullscreenElement` / `data-fs` + 退出前后采样 | — |
| `thumb.*` | `[data-thumb]` 子树查询 | 见 §4 |
| `gov.*` | `[data-gov-dock]` 子树 | 见 §5 |
| `motion.*` | `document.getAnimations({subtree:true})` + rAF 探针 + `data-motion-*` | 见 §3 |
| `errors.*` | `console` / `pageerror` / `performance.getEntriesByType('resource')` | 全 0 |
| `instrument.*` | 自检探针 | 见 §5 |

### 2.2 `stage` 与 insets（可复算的前提）

页面必须暴露：`data-stage-w` / `data-stage-h` / `data-stage-inset-top` / `data-stage-inset-bottom`，且与 `stage` 字段一致。**预闸认定的标准 insets = top 64 / bottom 72**（对应 baseline §8.2 的安全区）。若样张用自己的 insets，必须写进 JSON 并按实际值重算预算（不得两边各算一套，D-04）。

### 2.3 预算复算（必须一致）

```
usableH = stage.h − insetTop − insetBottom
area    = stage.w × usableH
areaBudget = floor(area × 0.085 / 1680)
occBudget  = visible ≤ 32 ? visible : ceil(visible × 0.5)
cap        = clamp(24, round(48 × sqrt(area / 1312000)), 72)
B = min(cap, occBudget, areaBudget)
k<0.55 → B=min(B,12) ; k>1.6 → B=min(cap,B+4) ; B=max(4,B)
panel 模式 → B=0，budget=min(4,|forced|)（forced 按 hover>selected>focus>祖先链 截断到 4）
fullscreen → budget=max(B, forced)
```

标准 insets 下的参考值（96 可见节点）：1600×980 → **48**；1280×900 → **41**；1100×760 → **34**；380×720 面板 → **0**。
> `baseline.md §6.2` 的表格沿用 `motion-labels` 的可用高度假设（820/680），与本节按 64/72 实算略有差异；**以本节 `data-stage-*` 重算值为准**，两者偏差 >1 即判样张自相矛盾。

---

## 3. 全屏标签算法：最小验收（5 条，缺一即 FAIL）

| # | 断言 | 判据 | 例外 |
|---|---|---|---|
| **L-1** | 可见标签数 ≤ 动态预算 | `label.count ≤ label.budget`（`budget=max(B,forced)`） | `forced>B` 时允许突破，但必须有 `data-label-overflow` 记录且 `overflowHud` 与 `forced−B` 一致 |
| **L-2** | 异常 / 焦点 100% 保留 | hover、selected、focus、focus 祖先链、**depth≤2 的全部 blocked/failed/cancelled** 均有落点（画布或 `pinned`）；depth>2 异常前 12 有落点 | 用户显式关闭标签模式除外（本闸不测该模式） |
| **L-3** | 零重叠 / 零压节点 / 零出界 | `labelOverlaps===0 && labelNodeOverlaps===0 && outOfStage===0`；标签 `pointer-events:none` | 无 |
| **L-4** | hover 增量 ≤3 且强留 | `[data-hover-field]` 恰好 3（运行时长 / 工具量 / 最后命令），卡高 ≤96px；**预算已满时 hover 一个深层 completed 节点，其标签必须出现**（挤掉最低分） | 无 |
| **L-5** | 退出恢复 | `data-fs=false` 后 **200ms 内** `label.count → 0`（面板模式）；`camera` 与进入前差 ≤1px；`labelMode` / `selectedId` / `govOpen` 恢复 | 全屏退出不恢复已关抽屉（已知取舍，不计红） |

附加（只记录，不单独判红，除非越界）：

| 指标 | 阈值 |
|---|---|
| `label.inkRatio` | ≤0.06（C 稿 ≤0.055） |
| 求解耗时（纯函数） | 100 节点 ≤2ms、200 节点 ≤4ms、最坏 ≤8ms |
| 迟滞 | 输入不变连续 10 次求解，成员集合对称差 = 0；镜头停稳后 ≤1 |
| 成员冻结 | 镜头移动/缩放中（`now−lastCamAt<140ms`）不增删 |
| `revision` | 成员集合不变时不递增；同输入两次 `labels+budget` 序列化一致 |
| 层级 | A 层完整名、B 层 ≤10 字、C 层 ≤6 字且仅 `k>1.2`；D 层（完成非分支根）不常驻 |
| 全屏进入 | 400ms 内有子节点时 `label.count` 0→>0；镜头 fit 到 85% |

**操作序列（L-1~L-5 一次跑完）**：进入全屏 → 等 400ms → 采样 → 先把预算填满（fit 或缩小到 `k<1.0`）→ hover 深层 completed → 采样 → 移开 → 采样 → 退出全屏 → 200ms 后采样。

---

## 4. 缩略图验收（5 条）

| # | 断言 | 判据 |
|---|---|---|
| **T-1** | 不是小号主树 | `[data-thumb] [data-node]` 数 **= 0** |
| **T-2** | 无标签 | M0/M1：`[data-thumb] [data-label]` = 0；M2：只允许 `[data-anomaly-index]`（1~8），不得有 `[data-label]` |
| **T-3** | 无缩放 / 拖拽 / 导航 | 对缩略图派发 `wheel` 与 6px `pointermove` 后：缩略图 `transform` / `viewBox` 不变、主树 `cam` 不变；`[data-thumb]` 内点击不发 `NAVIGATE_SUBAGENT`（`navEvents=0`） |
| **T-4** | 异常优先 | M2 中异常节点数 ≥ `min(8, anomalyTotal)`；`anomalyIndexed` 与 `[data-anomaly-index]` 计数一致；M2 异常 >8 时图外显示 `+K 异常` |
| **T-5** | 省略诚实 | `[data-thumb-omitted]` = `totalNodes − drawnNodes`；图外 `+N` 与之一致；不得把省略节点画成 completed |

附加：
- 层级正确：M0/M1/M2 的 `data-thumb-tier` 与触发路径一致；M0 尺寸 196×66（≤1280 → 158×56）、M1 240×104、M2 ≤640×320。
- 密度硬约束：节点最小间距 M0≥4.5 / M1≥5 / M2≥7px；低于阈值必须聚合（`omitted>0`），**不得缩小节点硬塞**。
- 只读：archive/replay 下 `[data-readonly=true]`；`[data-terminate]` 数 = 0；`[data-jump-session]` 全部 `aria-disabled=true`。
- 全屏：全屏中**不常驻**缩略图（D-14）；归档抽屉内最多 M2，不随全屏放大。

---

## 5. 终止回执验收（5 条 + 证据链）

### 5.1 操作序列

1. 记录父会话 `GET /session/{parent}/message` 的 **message id 集合**（不是文本）。
2. 重置 `POST /api/session/*/prompt` 与 terminate IPC 的计数器（主进程 / Python guard 两侧）。
3. 点击节点 → 节点卡 → 「终止」→ 选范围（默认 subtree）→ 选理由 / 不提供理由 → 确认。
4. 等 `[data-receipt-kind="task_terminated"]` 出现。
5. 再拉父会话 message id 集合；读回执 JSON 与事件流；读 terminate IPC 次数。
6. 对同一目标再点一次确认（幂等测试），读 IPC / 回执计数。

### 5.2 判据

| # | 断言 | 判据 | 红线 |
|---|---|---|---|
| **R-1** | 父会话 user 消息差集 = 0 | `afterIds(role=user) − beforeIds(role=user)` 为空（按 id 集合，不按文本） | 差集非空 = 红 |
| **R-2** | prompt 调用 = 0 | 人类终止路径 `promptCalls === 0`；F34 兜底 / 根起搏不得落在此路径 | ≥1 = 红（`interaction.md §5.7`） |
| **R-3** | A/B 完成 + C 终止并存 | 回执 3 条：A `completed`、B `completed`、C `task_terminated`；C 不改 A/B 状态，不把整回合标 terminated | 互相覆盖 = 红 |
| **R-4** | 无理由可证 | `actor=human`、`cause=human_terminated`、`reason_code=null`、`reason_text=null`、`confirmed_at!=null`、`evidence≥2`；UI 含「已确证 ≠ timeout / ≠ error」 | 任一缺失 = 红 |
| **R-5** | 未确证不显示终态 | mock `confirmed_at=null` ⇒ 节点保持原状态 + `[data-term-unconfirmed]` 出现；**不得**出现「人类终止」文案 | 乐观更新 = 红 |

附加：
- **有理由**：`reason_code ∈ {direction_drift, insufficient_evidence, human_withdrawal, human_note}`；`reason_text` 为规范短标签（custom 为原文，trim 非空 ≤120 字）；弹窗内不出现 `EC-7`/`reason_code` 术语。
- **范围语义**：`subtree` 默认；`node` 时 `affected=[]` 且显示孤儿警告；`affected ⊆ subtree(target)`，不含 completed/blocked。
- **幂等**：双击/连点 ⇒ `terminate IPC === 1`、回执 === 1、第二次按钮 `disabled`。
- **事件流白名单**：`human.terminate.requested/confirmed`、`subagent.<t>.cascade`、`parent.receipt.delivered`、`parent.turn.continued`；**禁止** `user.message` / `prompt.injected` / `delivery=steer`。
- **父回合已结束**：`parent.turn_state='not_active'`，仍 `parent.interrupted=false`，**不得**假称 `continued`。

---

## 6. RED 先证（每案必做，两跑制）

| # | 案 | RED（必须 `AssertionError`） | GREEN |
|---|---|---|---|
| 1 | running ≠ completed | 断言两者签名相等 | 两者签名不等（core/琥珀/动画） |
| 2 | 全屏密度 | 断言 `labelCount === nodeCount`（96） | `≤48` 且 `inkRatio ≤0.06` |
| 3 | 380 面板 | 断言 `outOfStage > 0` | `0` 且 `labelOverlaps===0` |
| 4 | terminated 样式 | 断言 `termStyle === completedStyle` | 不等（cut + 断环 + 去饱和） |
| 5 | hover 强留 | 断言预算满时 `hoverLabel === null` | 标签出现且挤掉最低分 |
| 6 | 求解确定性 | 注入抖动后断言两次相等 | 无抖动时两次字节一致 |
| 7 | idle 静止 | 断言 `infinite > 0` | `infinite===0 && rAF500ms===0` |
| 8 | reduced-motion | 断言仍有无限动画 | 无限 0、粒子 0 |
| 9 | hover 增量 | 断言字段数 = 5 | 恰好 3 |
| 10 | 标签器械自检 | 断言 `labelCount === 0` | `>0` 且等于 `data-label-count` |
| 11 | 卡片回归 | 断言 `rectCount > 0` | `rectCount===0` 且无 `drop-shadow` |
| 12 | 等轴测真值 | 断言顶面比例 = 1 | 偏差 ≤2% 且竖直棱 `|Δx|≤0.5px` |
| 13 | 缩略图隔离 | 断言 `[data-thumb] [data-node] > 0` | `=0` 且 `navEvents===0` |
| 14 | 终止不注入 | 断言 `promptCalls > 0` | `=0` 且 user 差集 = 0 |
| 15 | 未确证 | 断言 `state === 'terminated'` | 原状态 + `[data-term-unconfirmed]` |
| 16 | 聚焦时序 | 断言点击后 `k` 不变 | 320±80ms 内变化且目标在 safe |

记录：`redGreen.json` 每条含 `case / redAssertion / stderr 摘要 / greenAssertion / 复算命令`。**RED 没红过 → 该判据不得用于判绿**（AGENTS §4.13）。

---

## 7. 器械自检（不成立 = UNDECIDABLE）

| 观测类型 | 必须成立 |
|---|---|
| DOM | `[data-node] > 0`；`getComputedStyle(face).fill` 非空且非 `none`；`labelCount === data-label-count` |
| 几何 | 顶面 4 点可解析为数字；`getBBox().width > 0` |
| 动效 | `getAnimations` 可枚举；非 reduced 下 running 节点至少 1 条动画；rAF 探针已安装 |
| 图例 | 折叠/展开各至少命中一次 `[data-legend-item]`（0 命中 ⇒ 不可判定，**不得**报"图例缺失"） |
| 注入 | hover 注入后 `data-hover-id` 确实等于目标 id，否则 hover 断言无效 |
| 全屏 | `document.fullscreenElement !== null` 或 `data-fs=true`；退出后确实为 null/false |
| reload | `timeOrigin` 已变 **且** `nav_type=reload`（本预闸默认不 reload；若做刷新恢复测试，必须两项都证） |
| 进程 | 需要时核对 PID / 端口 owner（IPv4/IPv6 双栈去重，**禁** `Select -First 1`） |
| 截图 | 非空像素方差 >0；记录 viewport / dpr / theme / scene |

---

## 8. 判定与汇总

| verdict | 条件 | 后果 |
|---|---|---|
| `PASS` | 该 run 所有适用断言通过，自检成立，RED 先证已留存 | 计入 20 条 |
| `FAIL` | 任一断言失败（自检成立） | 该稿不得交人类；修后整轮重跑受影响场景 |
| `UNDECIDABLE` | 自检不成立 / 选择器 0 命中 / 无法复算 | **不算通过**；修器械后重跑；连续两轮不可判定 ⇒ 上报（AGENTS rules-5 §2.4 精神） |
| `NA` | 仅 `fullscreen@380`，且有 `naReason` | 计入 20 条但不算绿 |

汇总规则（`evidence/preflight.json`）：

```json
{
  "schema": "f27.preflight.summary/1",
  "sample": "v5-crystal",
  "runs": 20,
  "pass": 19,
  "fail": 0,
  "undecidable": 0,
  "na": 1,
  "playable": true,
  "blockingIssues": [],
  "notes": "fullscreen@380 NA: no fullscreen surface"
}
```

`playable = (fail === 0 && undecidable === 0 && na ≤ 1)`。**`playable:true` 只代表"可以给人类试玩"，不代表方向被接受。**

---

## 9. 五稿的差异化阈值（同一预闸，不同上限）

| 稿 | `maxFull` | 墨迹上限 | 呼吸 / 流动上限 | 附加必测 |
|---|---|---|---|---|
| A `v5-crystal` | 40 | 0.06 | 16 / 24 | 无粒子（`particles===0`）；96 节点全屏 `label.count ≤40` |
| B `v6-nursery` | 44 | 0.06 | 24 / 32 | G3 节点 ≤9；粒子 ≤6 且 >60 节点时为 0；生长一次性 ≤8/批 |
| C `v7-dense` | 64 | **0.055** | 0（默认）/ 仅焦点 | `motion.active===0`（默认）；96 节点常规缩放 9 态可降为 6 桶但 `data-lod` 必须如实 |
| F1 `v8-steady` | 48 | 0.06 | 16 / 24 | G3 = 5 节点；`data-lod` 三档都出现；C 层仅 `k>1.2` |
| F2 `v9-immersive` | 44 | 0.06 | 20 / 24 | D3 默认关、开启后 ≤6 粒且终态无粒子；退出标签归零 |

> 除 `maxFull` / 墨迹 / 动效上限外，§3~§5 的断言对五稿完全相同——**分歧不许动摇红线**。

---

## 10. 交给人类的收口条件

1. 20 条 run 全部 `PASS`（或 1 条有理由的 `NA`），`blockingIssues` 为空。
2. `redGreen.json` 16 条齐全，RED 均拿到 `AssertionError`。
3. `NOTES.md` 逐条声明"锚点做了 / 没做"，与 `preflight.json` 一致；不一致 ⇒ 视为假绿。
4. 样张可 `file://` 直接双击打开，无外部请求、无 console error。
5. 满足以上 4 条才把 `index.html` + `NOTES.md` + `evidence/` 一起交给人类；人类只看"好不好"，不再替机器查功能。
