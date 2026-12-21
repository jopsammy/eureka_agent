# f27 R5 / R2 功能组 C1 — 安全区 / 紧凑-全屏缩略 / 新节点生长 报告

- 日期：2026-10-25
- Owner：R2 功能组 C1（唯一 owner）
- 范围：**R5-03**（安全区）/ **R5-08**（compact / full 两档缩略）/ **R5-23**（新节点「长出来」）
- 写面：`modules/模块12_集群树可视化/src/view/` 的 `ClusterTreePanel` / `ClusterTreeIso` /
  `ClusterTreeCanvas` / `ClusterTreeArchive`（`ClusterTreeViewport` / `CubeNode` 本轮无需改）
- 边界遵守：**未触碰** Card（NodeDetailCard/NodeActionPanel）/ Review / Label（LabelLayer）/
  HUD / Termination；**未改** `public/`；**未启动** dev / 核 / 桥；**未改** `current-note.md`。
  `CubeNode.tsx`（mtime 03:06）与 `ClusterTreeViewport.tsx`（03:11）保持原样。

---

## 一、ID 逐条状态

| ID | 状态 | 一句话 | 证据 |
|---|---|---|---|
| R5-03 | 已闭合（通道 A） | 全屏且卡片打开 ⇒ 右侧详情列 360px；fit 的宽/中心、focus 聚点、标签可用宽都扣；compact 不扣；短边夹取（≥220px 可视宽）不裁节点 | `R2C1-01` 3 案（含红先证）+ `R5VisualFidelity` 11 案 + `R4CameraLayout` 8 案 |
| R5-08 | 已闭合（通道 A） | `detailMode=compact/full` 两档缩略：compact = M0/M1 短预览（148×46 / 176×62）+ M0 单行；full = 长预览（196×66 / 240×104）+ 完整 M2；同一历史行两态呈现不同 | `R2C1-02`（含红先证）+ `R4ArchiveGovernance` 16 案 |
| R5-23 | 已闭合（通道 A） | 运行中新增 delegated 节点：新 id 集合 700ms 内带 `data-cluster-growth` / `data-fresh` / `data-cluster-fresh`，入边 `data-cluster-rail-fresh` 描边生长；超时清除；**不改**布局常量 1.92 / 3.25、不改状态语义 | `R2C1-03`（含红先证 + 常量断言） |
| R5-21 | 只做**计数记录**（不改） | Canvas 并未向 LabelLayer 传 viewport 计数；真实计数由 LabelLayer 自测（window 预算 + overlay 宽）。本轮实测：1600×980 全屏 **8**（forced 8，budget 8/24）；1100×760 全屏 **7**（budget 8/18）；6-child 扁平树 ≤6。hover/标签仍归 D 组 | `logs/reg_rest_3.log`（`[r4-3] … rendered=`） |

- 通道 B（MDLT 真机）**本轮未跑**（按任务书：不启动 dev）。
- 发现并修复一个**潜在缺陷**（非 R5 新增需求）：ResizeObserver 的**初始回调**被当作尺寸变化，
  会在「全屏开卡」后把聚焦相机覆盖回整图 fit（实测 `1280×817 → 1280×817` 的伪变化）。
  R5-03 落地时必须先修，否则安全区焦点必然被抢；修复同时消除了 R5-VIS-08 的偶发抖动
  （全屏切换多出一次 320ms 动画 fit，标签/立方体测量落在动画中间帧）。

---

## 二、改动文件

模块12 view（`modules/模块12_集群树可视化/src/view/`）：

| 文件 | 改动 |
|---|---|
| `ClusterTreePanel.tsx` | 计算 `detailMode = fs ? 'full' : 'compact'`、`detailColumnOpen = fs && 卡片打开 && 非回放 && 当前场景`、`safeRight = detailColumnOpen ? 360 : 0`；根节点写出机判锚 `data-detail-mode` / `data-cluster-card-open` / `data-cluster-safe-right` / `data-cluster-detail-column`；把 `safeRight` / `detailMode` 下传 Iso。 |
| `ClusterTreeIso.tsx` | 新 props `safeRight?` / `detailMode?`；下传 Canvas（`safeRight`）与 `ClusterTreeArchiveView`（`detailMode`）；5 个场景分支统一写 `data-stage-safe-right` / `data-cluster-detail-mode`；回放 Canvas 传 `reserveDetailColumn={false}`。 |
| `ClusterTreeCanvas.tsx` | **安全区**：新增 `CLUSTER_DETAIL_COLUMN_WIDTH=360` / `CLUSTER_MIN_SAFE_WIDTH=220` / `resolveClusterSafeRight()`；fit 的可用宽与中心、focus 的 kfit 与聚点、`zoomAt` 默认锚点都改走安全区；新 prop `safeRight` / `reserveDetailColumn`；`LabelSafeRegion` 容器把标签层可用宽扣到详情列之外（不改 `LabelLayer.tsx`）。**生长**：新 id 集合 + `CLUSTER_GROWTH_MS=700`，节点带 `data-cluster-growth` / `data-fresh` / `data-cluster-fresh`，入边带 `data-cluster-rail-fresh` + `pathLength=1` 描边生长；Stage 写 `data-cluster-fresh-count` / `data-cluster-growth-ms`。**缺陷修复**：ResizeObserver 初始回调/伪变化不再重排，且聚焦相机不被尺寸微变覆盖。 |
| `ClusterTreeArchive.tsx` | 新增 `ClusterDetailMode = 'compact' \| 'full'`、`THUMB_SPECS_COMPACT`（M0 148×46 / M1 176×62 / M2 保持完整 560×280）、`thumbSpecsOf()`；`layoutArchiveThumb()` 增可选第 4 参（缺省 `full`，既有调用零变化）；`ArchiveThumb` 增 `detailMode` + `data-thumb-tier`；`ClusterTreeArchiveView` 增 `detailMode`（缺省 `full`）；compact 的 M0 改单行、M1 行更紧、M2 容器裁切（完整 M2 只在 full）。 |

测试 / 证据侧（不入产品注册面）：

| 文件 | 说明 |
|---|---|
| `cherry-studio-v1.9/src/renderer/src/pages/agents/components/__tests__/R2C1DetailSafe.r2c1.test.tsx` | 新增 5 案证据用例（R5-03 ×3 / R5-08 ×1 / R5-23 ×1，均含器械自检 + 红先证）。 |
| `test_reports/f27/r5/r2c1/vitest.r2c1.config.ts` | 证据侧包装 config（仅把上述 1 个文件追加进 renderer-browser include；**不改** cherry 的 `vitest.config.ts` 注册点，避免与其它组冲突）。 |
| `test_reports/f27/r5/r2c1/run_vitest.py` / `run_typecheck.py` | Python subprocess → `node.exe`（`creationflags=0x08000000` 无窗；单轮 280s deadline）。 |

---

## 三、关键设计 / 口径

### 3.1 安全区（R5-03）

```
detailMode      = fs ? 'full' : 'compact'                  // 详情形态（R5-08 同源）
detailColumnOpen= fs && 卡片打开 && 非回放 && scene=current
safeRight       = detailColumnOpen ? 360 : 0                // Panel → Iso → Canvas
effectiveRight  = resolveClusterSafeRight(stageWidth, safeRight)
                = min(safeRight, max(0, stageWidth - 220)) // 短边优先保节点
safeWidth       = stageWidth - effectiveRight
```

- **fit**：`k = min(maxK, max(0.6, min((safeWidth-2p)*.88/spanX, (height-2p)*.88/spanY)))`，
  `tx = safeWidth/2 - centerX*k`（中心也扣）。
- **focus**：点击在全屏下**同时开卡**，所以按「开卡后」的安全区算：`right = max(当前 safeRight, 360)`；
  `kfit` 用 `safeWidth`，`tx = safeWidth/2 - cx*k`。实测 1280×900 全屏点击 `w4` 后
  节点屏幕中心 = 459.8px，安全区中心 = 460.0px（差 0.2px）。
- **标签**：`LabelSafeRegion`（`position:absolute; inset:0; right:effectiveRight`）包住标签层——
  LabelLayer 自身测得 overlay 宽 = 安全区宽，其求解/浮层避让全部落在安全区内。
  **接口冻结（交 D 组）**：若后续改为 prop，语义固定为
  `ClusterLabelLayerProps.safeRight?: number`（可用宽 = stage 宽 − safeRight；0 = 不扣）；
  当前实现**不需要改 `LabelLayer.tsx`**，机判锚 `[data-label-safe-region]`。
- **短边**：380×760 全屏开卡 ⇒ 请求 360 被夹到 160（`380-220`），节点仍在画布内。

### 3.2 两档缩略（R5-08）

| 档 | M0 | M1 | M2 |
|---|---|---|---|
| compact | 148×46（单行：kicker + 标题 + 计数 + 短预览） | 176×62（行内更紧） | 保持 560×280，由容器裁切 |
| full | 196×66 | 240×104 | 560×280 完整可见 |

- **为什么 M2 不在 compact 缩尺寸**：M2 是历史回合拓扑的唯一完整呈现面，压缩/缩放会误导
  「回合里有什么」；既有生产消费契约（R4-8-B2：`[data-archive-m2]` 内 M2 `viewBox=0 0 560 280`）
  亦以此为准。compact 的差异落在 M0/M1 与行密度，full 额外给完整 M2。
- `detailMode` 缺省 `full` ⇒ 既有独立归档/回放调用（`<ClusterTreeArchiveView … />`）零变化。
- 机判锚：`[data-cluster-archive][data-detail-mode]`、`[data-thumb][data-thumb-tier]`。

### 3.3 新节点生长（R5-23）

- 以 **id 集合差分**判定「新增」：首帧不计（既有节点不整树一起动）；同一批新增共享一个 700ms 定时器；
  定时器到期清空 fresh 集合（连续新增会顺延）。
- 视觉：立方体 `scale(.62) → 1` + 轻微上浮（以接地底心为原点，**只动 `> svg`**，标签/动作面板不缩放）；
  入边 `pathLength=1` + `stroke-dashoffset 1 → 0` 描边生长。`prefers-reduced-motion` 由 Stage
  既有媒体查询全停（标记仍保留，便于机判）。
- **不改** `ISO_SLOT_FACTOR=1.92` / `ISO_DEPTH_FACTOR=3.25` / `worldL` / fit 公式；
  不改 state / bucket / arbitration 语义（用例内断言 `data-cluster-state` 仍为真实状态）。

---

## 四、测试执行（通道 A）

> 全部经 Python `subprocess` 调 `node.exe`（`creationflags=0x08000000`，无可见窗）；单轮 ≤280s；未启 dev。
> 日志：`test_reports/f27/r5/r2c1/logs/`。

| # | 轮次 | 命令目标 | rc | 结果 | 日志 |
|---|---|---|---|---|---|
| 1 | typecheck web | `tsgo --noEmit -p tsconfig.web.json --composite false` | 0 | **0 errors** | `typecheck_web_3.log` |
| 2 | R5VisualFidelity + 证据用例 | `--project renderer-browser` 2 files | 0 | **16 passed**（11 + 5） | `r5vis_2.log` |
| 3 | R4CameraLayout / R4Integration / R4ArchiveGovernance / R4LabelMotion / R4Hud | 5 files | 0 | **52 passed**（8/6/16/11/11） | `reg_rest_3.log` |
| 4 | 证据用例（终态复跑） | `R2C1DetailSafe.r2c1` 5 案 | 0 | **5 passed** | `r2c1_evidence_6.log` |
| 5 | 扩展回归（Canvas/Cube 相邻面） | R5bChrome / R5bBackground / R4CubeGrammar / ClusterTreeDetail | 0 | **35 passed**（4/3/19/9） | `extra_reg_1.log` |

- 定向合计：**必需 6 套 = 63 passed**（R5VisualFidelity 11 / R4CameraLayout 8 / R4Integration 6 /
  R4ArchiveGovernance 16 / R4LabelMotion 11 / R4Hud 11）+ 证据 5 = **68 passed，0 failed**。
- 器械自检：每案先断言目标锚点命中 > 0（节点/stage/thumb/archive 根）；红先证逐案附反事实断言
  （如「未扣安全区 ⇒ 节点落在整幅中心」「compact 若也用 240×104」「新增后 fresh-count 仍 0」均期望抛错）。
- 过程中出现过的**外部瞬态**（非本组）：`typecheck_web_1.log` 曾报 `NodeDetailCard.tsx` 三个
  TS6133（C 组同期在改该文件，未用变量）；下一轮 `typecheck_web_2/3` 已消失，终态 0 errors。
  同理一次证据运行曾遇 `InlineGroupTitle is not defined`（NodeDetailCard 同刻编辑中）；
  与本组改动无因果关系，后续复跑全绿。

---

## 五、风险 / 待确认

1. **ResizeObserver 口径收紧**（本组修复）：尺寸**真实变化**且当前是「整图 fit」时才重排；
   聚焦相机不被尺寸微变覆盖（此前聚焦后拖拽侧栏会整图重排）。若产品希望「窗口缩放时保持聚焦相对位置」，
   需要另立相机重投影规则（当前保持像素位置）。现有 R4/R5 相机用例全绿。
2. **详情列 360 由 C 组渲染**：本组只产出 `safeRight` 与机判锚（`data-detail-mode` /
   `data-cluster-card-open` / `data-cluster-safe-right` / `data-cluster-detail-column`）。
   C 组当前 `NodeDetailCard` 的 `$mode='full'` 已是 `right:0; width:360`，与本组安全区一致；
   若 C 组改宽度，须同步 `CLUSTER_DETAIL_COLUMN_WIDTH`（单点常量在 Canvas）。
3. **compact 的 M2 仍存在（容器裁切）**：为不破坏 R4-8-B2 的生产消费契约与「历史拓扑不压缩」诚实性。
   若人类希望 compact 完全隐藏 M2，需要同时修改该契约测试（跨组）。
4. **R5-21 计数**：本组只记录真实计数（1600→8 / 1100→7），未硬改；5/7 的解释与 hover 卡仍归 D 组。
5. **通道 B（MDLT）未跑**：按任务书未启动 dev；安全区/缩略/生长的真实观感需 R4 活测车道补验
   （探针可直接读 `data-cluster-safe-right` / `data-thumb-tier` / `data-cluster-growth`）。
6. **生长动效的语义边界**：仅「新增 id」触发；节点状态迁移（spawning→running）仍走 `Cube` 既有
   `data-fresh` 一次性动画；两者叠加时以 wrapper 生长为准（不改变状态语义）。

---

## 六、下一步

1. R3/R4 集成：把 `R2C1DetailSafe.r2c1.test.tsx` 注册进 cherry `vitest.config.ts`（由注册点 owner 统一改），
   并跑通道 B（真实 dev）：全屏开卡看右侧列 360 + 节点居中；archive tab 紧凑/全屏两档缩略；
   运行中委派子任务出现时看 700ms 生长。
2. C 组对齐：`NodeDetailCard` full 列宽固定 360（或用 Panel 的 `data-cluster-safe-right` 跟随）。
3. D 组对齐：若要把标签安全区改为显式 prop，按 §3.1 冻结签名实现，`LabelSafeRegion` 可退回普通容器。
