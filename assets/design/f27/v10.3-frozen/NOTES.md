# v10-converged · 砂色收敛样张（立方体状态语法 + 标签跟手）

> 日期：2026-10-22　性质：**样张**（只写 `test_reports/f27/redesign/v10-converged/`）
> **未修改生产代码**、未改 `public/`、未启动 dev / 核 / 桥。
> 最高约束：`design/v10-converged.md`；基底：`v8-steady/`；吸收：V6 点击聚焦与微升起、V9 线粒子、V3 环绕弧。
> 复算：`python evidence/preflight_runner.py`（Playwright headless，`file://`，单轮 < 5 分钟）。

---

## 0. 一句话

**V8 的骨 + V10 的约束**：只留砂色；删除全部图例/托盘/状态镜与立方体符号；状态只用材质、几何、光照、接地影和动效表达；全屏标签与节点在**同一帧**跟手（实测最大误差 **0.008px**）；两条原始任务 / 汇报收纳条常驻节点卡。

---

## 1. 实际删除了什么（对照 V8）

| 删除项 | V8 原形 | V10 处理 |
|---|---|---|
| 墨色 / 暮色主题 | `body[data-theme="ink"]` + 顶栏「砂 / 墨」切换 + 全屏自动切 ink | CSS 与按钮全部删除；全屏保持砂色 |
| 独立图例 | 底栏 `#legendItems`（6 个立方体 glyph + 名称 + 计数） | 删除；改为**纯文字状态计数 + 筛选按钮** `[data-status-count]`（统计/控件，不是图例） |
| 状态语法托盘 L1 | `#stateTray`、`[data-role=state-tray-trigger]`、9 态 / 6 桶样本板 | 整块删除（DOM + CSS + JS） |
| 状态镜 L3 | hover / 节点卡内 `[data-state-mirror]` | 整块删除 |
| 立方体状态符号 | 顶面圆点、双竖条、菱点、短横线、字母/勾叉类标记 | 全部删除；`[data-status-icon] = 0` |
| 内芯 `core-*` | running/spawning/settling/blocked 的琥珀内芯、split core | 删除；状态改由材质 + 光照 + 弧 + 呼吸承担 |
| 节点卡噪声字段 | 父线程、证据、结构签名、receipt 细节、会话 id | 从节点卡删除；只保留名称 / 上级 / 分支 / 耗时 / 工具量 / 最后命令 / 一个状态词 / 跳转会话 |
| 业务「详情」按钮与详情抽屉 | `[data-detail]` + 旧 `openDetail()` 的父线程/证据/签名 | 删除业务路径；抽屉仅保留治理成员只读详情（且去掉证据字段） |
| 标签淡出 + 190ms 重算 | 拖拽/缩放时 `labelLayer.style.opacity='.35'`，停手 190ms 后重建 | 彻底删除淡出；标签在同一 camera transform / 同一 tick 更新，停手 160–190ms 只重解**成员** |

> 底栏状态计数与左下筛选保留：它们是统计与筛选控件，不绘制任何状态色块/图标。

---

## 2. 立方体状态编码（`data-state-grammar="material"`）

每个节点仍只用 `polygon / path / ellipse`；**节点内 `<rect>` = 0**；无状态图标、无字母徽标、无白框。

| 状态 | 材质 / 几何 / 光照 / 接地影 | 机判锚点 |
|---|---|---|
| `requested` | 低透明度空壳 + 顶面/侧面虚线边 + 虚线接地环 | `data-edge-style="dashed"` |
| `spawning` | 一次性升起（`riseIn` 620ms，结束不循环）+ 面透明度 0.55 | `data-fresh="1"` |
| `running` | 实心 + 右侧面移动高光带（3.2s）+ 外侧单弧（6.2s 一圈，`pathLength=360` 闭环，单段 90°）+ 右侧面呼吸（3.2s） | `[data-highlight-sweep]`、`[data-orbit-arc]` |
| `settling` | 高光收束 + 弧渐隐（各 620ms，一次性） | 同上，动画只播一次 |
| `blocked` | 半透明琥珀磨砂 + 柔边 blur + 大散影；无点纹/斜纹/描边 | `.mat-frost` + blur |
| `completed` | 实心、哑光、稳定；无扫光、无弧、无符号 | 循环高光/弧数量为 0 |
| `failed` | 去饱和石质 + **真实缺角**（顶面与左面一起切掉，非贴片）+ 断影 | `[data-state="failed"]` |
| `cancelled` | 褪色旧纸 + **真实剪切缺角**（顶面与右面一起切掉）+ 一次性沉降 | `[data-state="cancelled"]` |
| `unknown` | 右面缺失 + 虚线上/侧边 + 断影（不是灰药丸） | `data-edge-style="dashed"` |

- 6 桶计数守恒（requested/running/blocked/completed/terminated/unknown）。
- `failed` 与 `cancelled` 是两种物理叙事：去饱和石质缺角（左上前角） vs 褪色旧纸剪切（右上角）；两者都切掉顶面+相邻侧面，不再是贴片。
- 所有立方体删除顶面内缩 bevel 与描边，只保留面与面之间的体块衔接（requested/unknown 的虚线仍表示状态几何）。
- `betaFor()` 恒为 `1`：立方体高度不随缩放/LOD/状态变化；此前 G2=.52、G1=.85、G3 状态=.40–.75 会让远景立方体变扁。
- 所有一次性动画均只播一次；`prefers-reduced-motion` 下全部 `animation:none`，并**不生成** SMIL 粒子/扫光动画。

---

## 3. 标签跟手（本轮核心修复）

### 3.1 机制

- 标签求解后记录每个标签相对节点锚点的**屏幕偏移** `data-follow-dx/dy`。
- `applyCam()` 在设置 world transform 的同一 tick 调用 `updateLabelPositions()`：
  - 标签 `translate3d` 与节点同一 camera transform 重投影；
  - 引线、端点、标签中心同步更新；
  - 无 opacity 过渡、无淡出、无 190ms 空窗。
- 拖拽 / 滚轮期间**不改变成员**；停手 160ms 后允许 `renderTree/solveLabels` 重解成员（LOD 可变化）。已有标签在运动中始终贴住自己的节点锚点。
- 标签仍为裸字 + 同底色 halo + 短引线；无底板、无白框、`pointer-events:none`。

### 3.2 实测

| 项 | 结果 |
|---|---|
| 1600 大样本全屏 | **22 / 预算 24**（forced 22，pinned 0，异常溢出 0，最长引线 20.93px） |
| 1100 全屏 | **13 / 预算 18**（pinned 3，异常溢出 +4 进入 HUD，最长引线 147.14px） |
| 标签/标签、标签/节点、出界 | 1600：0 / 0 / 0；1100：0 / 0 / 0 |
| 跟手采样 | 拖拽 3 点 + 缩放 3 点，**max error = 0.008px**（≤2px） |
| 全屏退出 | 200ms 内常驻标签归 0（V8 基线保留） |
| 非全屏 | 默认 0 常驻；hover/选中聚焦链 ≤4 |

> 标签与立方体间隙由 6px 扩到 10px 后，1600 为 **22/24 且 0 条 pinned**（最长引线 20.93px）；1100 为 **13/18、3 条近场 pinned**（最长引线 147.14px，4 个深层异常进 `异常 +4` HUD）。不再为了凑数把标签钉到远端。见 §7 已知不足。

- **环绕弧不再随镜头重置**：`orbit` 的 `animation-delay` 由 `performance.now()` + 节点 id 哈希计算；`renderTree` 重建后仍落在同一相位，同时每个节点的起始相位不同（自然乱序）。

---

## 4. 线粒子 / 高光弧 / 背景

| 项 | 实现 | 实测 |
|---|---|---|
| running 边粒子 | 父→子方向；每条流动边 **1 个**粒子；速度按屏幕像素恒定（`screenLen / 18 px·s⁻¹`） | current **8 条 / 8 粒**（总边 22，非全图流动）；large **16 / 95**；速度 18.0–18.1 px/s |
| 线 dash | `stroke-dasharray:4 8`，dashoffset 0.95s 走 12px（比原 2s 快） | 连续流动；不是满图 |
| 高光扫亮 | 右侧面 `linearGradient` 的 x1/x2 在 3.2s 内往返；不改变节点 bbox | running 5 个均有侧高光 |
| 环绕细弧 | 立方体外侧单弧，无轨道；`pathLength=360` + `dashoffset:-360`，6.2s 完整闭环，单段 90°；每节点按 id 哈希得到随机起始相位 | running 5 个均有弧；completed 0 |
| 背景 | 20 个远距微立方（随机弧线漂移 + 渐隐）+ 3 条极淡等高线；footprint 6–26px、漂移 90–350px、速度 14–80s；侧面高度 = 1 个边长（原 0.5 导致扁平） | current/large live 20；idle 0；reduced 0 |
| 停止 | idle / archive / replay / reduced 无 flow、无 bg、无循环 | idle `infinite=0`，bg=0，flow=0 |

曲线长度用 12 段数值积分换算屏幕像素，避免短边被 clamp 后速度失真。

---

## 5. 详情卡：信息重排 + 两条收纳条

节点卡（点击节点后 320ms 聚焦到位再开）为**砂色浅卡**，与整页同一体系；只显示：

- 名称 + **一个状态词**；
- 上级（父节点名 / 人类主会话）、分支、耗时、工具量；
- 最后命令；
- `[data-panel="input"]`：**原始任务**（父级交办的原文，Markdown 渲染；默认折叠，1 行预览）；
- `[data-panel="output"]`：**给父级的汇报**（Markdown；默认折叠）；
  - running / spawning / settling / requested / blocked / unknown → `工作中…`；
  - completed → 最终汇报；
  - human terminated（有理由）→ 人类理由 + `human_terminated` 类型；
  - 无理由 → **`人类终止（无理由）`** + `reason_code = null`；
  - failed → 执行失败，无最终汇报；
- 跳转会话；可终止时显示终止按钮。

已删除：会话 id、父线程、证据、结构签名、receipt 细节。治理 dock 的只读详情也不再显示证据字段。

实测（`evidence/preflight.json` → `flows.focusCardPanelsFilter`）：

- 两张面板始终存在、默认 `open=false`；
- 展开 input：`h4=1`、`li=3`，为 Markdown 结构；
- 展开 output（completed）：`h4=1`，含耗时 / 工具 / 结论；
- running：`data-output-kind="running"`，正文 `工作中…`；
- C2（预置人类终止）：`terminated` + `方向不对了`；
- 终止后无理由：`terminated` + `人类终止（无理由）`；
- 卡片内 `父线程|证据|签名` 命中 = 0。

---

## 6. 终止 / 回执 / 归档 / 治理 / 筛选

- 终止预设：方向不对了 / 证据不够，没法确认 / 我不需要了，计划变了 / 其他原因（≤120 字）/ 不提供理由；范围 = 含下级（默认）/ 仅当前。
- 回执：A、B 两条 `task_result completed` + C 一条 `task_terminated`；`delivery=tool_result`、`renderer_visibility=hidden`、`user_messages_added=0`、`parent_interrupted=false`、`promptCalls=0`、`parentUserMsgDiff=0`；无理由时 `reason_code=null`、`reason_text=null`。
- 回合归档：今天 / 昨天 / 10-20 / 10-19；当前回合钉住卡；M0（钉住卡）/ M1（行展开）/ M2（回合拓扑图）；`[data-thumb] [data-node]=0`、`[data-thumb] [data-label]=0`；历史只读。
- 治理 dock：4 字段（治理 / 运行 / 阻塞 / 最深）、3 族（Geass / Homura / GN-004）、9 成员；主画布 `[data-gov-node]=0`。
- 筛选：底栏保留 **“筛选”** 标 + 6 个纯文字计数按钮（completed 过滤 13 节点、再点归零）；无图例 glyph。

### 6.1 M0 / M1 / M2 是什么（不是错别字）

| 代号 | 含义 | 出现位置 |
|---|---|---|
| M0 | 当前回合钉住卡的**缩略拓扑** | 归档顶部当前回合卡 |
| M1 | 历史回合行展开后的**缩略拓扑** | 每个历史回合行 |
| M2 | **回合拓扑图**（完整只读图幅） | “回合拓扑图”按钮 / 弹窗 |

- 早期文档里的“缩略扩补图”是旧称，已统一改为“缩略拓扑图 / 回合拓扑图”；M2 不是错别字，也不是“扩补”缩写。
- M2 只读：无节点交互、无标签、无缩放/拖拽、无终止；只表达该回合的拓扑与异常位置。

### 6.2 生产跳转硬约束（务必保留）

- “跳转会话”在生产中必须打开**真实的 eureka 子会话**（真实 `session_id` / 真实会话路由），**不得**创建或打开一个“集群树里的映射会话”。
- 样张中的 `NAVIGATE_SUBAGENT` 只是交互模拟；生产实现必须以真实子会话为唯一目标；若目标会话不可用，则禁用并说明，不得用映射页顶替。

---

## 7. 机器预闸（`evidence/preflight.json`）

- **10 runs：10 PASS / 0 FAIL / 0 UNDECIDABLE**；`playable: true`。
- 1600×980 / 1100×760 ×（current / archive / idle / large / fullscreen）：`docOverflow=false`；`console=0`、`pageerror=0`、`externalRequests=0`。
- 节点：`rect=0`、`statusIcons=0`、`data-state-grammar=material`；running sweep/arc 5，completed sweep/arc 0；unknown/requested 虚线命中。
- 检查：**22/22** 机械断言为真（含 1600 全屏 22/24 近场标签、1100 13/18、≤2px 跟手、父→子粒子方向、输入/输出条、running 工作中、无理由终止文案、A/B+C 回执、零父线程副作用、无图例/主题切换、idle 静止、reduced 零循环/零粒子/零 SMIL、无溢出、无错误）。
- 重点截图：`evidence/shots/current_1600x980.png`、`fullscreen_1600x980.png`、`fullscreen_1100x760.png`、`flow_detail_panels.png`、`flow_labels_follow.png`、`flow_termination_receipt.png`、`flow_archive_m2.png`。

复算：

```powershell
cd D:\eureka_agent\test_reports\f27\redesign\v10-converged
python evidence\preflight_runner.py
```

---

## 8. 已知不足（如实登记，不冒充通过）

1. **近场标签取舍**：1600 全屏 22 条、0 条 pinned、最长引线 20.93px；1100 全屏 13 条、3 条近场 pinned（最长引线 147.14px），4 个深层异常只进入 `异常 +4` HUD。选择“少而近”而不是“凑满远端”。
2. **1100 预算 18**：由面积/占用公式得出；异常强留只能容纳 15 条。若要求 1100 也全部强留，需要扩大画布或接受更密标签。
3. **输入 / 输出是 mock 原文**：由节点字段生成 Markdown，不是真实核/桥 payload；生产接入需要 task prompt / final report 的真实字段。终止回执的 `confirmed_at` 也是固定样张值。
4. **全屏是 `data-fs` 模拟**：headless 下 `requestFullscreen()` 由浏览器回退，预闸以 `data-fs=true` 与 `docOverflow` 判定；未在真实桌面全屏窗口复测。
5. **全部终态**：逻辑上 `updateBgFx` 以「存在 running」为 live 条件，全部 completed 会停；样张只提供 idle（1 个 completed）作为静止场景，没有单独的全终态夹具。
6. **粒子速度验收**：以 `getTotalLength()*k / dur` 复算，current 为 18.0–18.1 px/s（已从 58 降至 18；每条边仅 1 粒）；不同曲线长度用 12 段积分，仍有 <1% 数值误差。
7. **preflight 的 “RED/GREEN” 是机械断言集**，不是每条都留了 `AssertionError` 栈的完整红先证套件；生产闭合需按 §4.13 另立红先证记录。
8. **380 面板未纳入本轮预闸**：任务要求覆盖 1600×980 / 1100×760；380 下样张可打开（V8 基线），但本稿未重新测量聚合与标签。
9. **归档 / 回放是静态 mock**：缩略图结构指纹与只读隔离是结构性的；不模拟真实 live 事件到达。
10. **状态语法没有第二套图例**：因此 9 态语义只能从立方体本体 + 悬浮卡状态词读取；如果人类需要“教学式”解释，只能另行裁决，不再加回托盘/镜面。

---

## 9. 文件

| 文件 | 内容 |
|---|---|
| `index.html` | 单文件样张；无 CDN、无构建、无外部图片/字体 |
| `NOTES.md` | 本文件 |
| `evidence/preflight.json` | 10 runs + 6 交互流 + 22 条机械断言 |
| `evidence/preflight_runner.py` | 可复算预闸（Playwright headless） |
| `evidence/shots/*.png` | 关键场景与交互流截图 |

> 本稿不修改生产代码；所有结论仅对 `v10-converged/index.html` 成立。
