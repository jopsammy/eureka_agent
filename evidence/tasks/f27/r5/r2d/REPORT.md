# f27 R5 · R2-D 报告：全局悬停统一 / 标签动效 / 全屏标签数审计

> 2026-10-25 · owner = R2 功能组 D（唯一写面：`modules/模块12_集群树可视化/src/view/LabelLayer.tsx`）
> 证据目录：`test_reports/f27/r5/r2d/`（本报告 + logs + audit 原始 JSON 行）
> 未改 `public/`、未启 dev、未改 `current-note.md`。

## 1. 改动

| 文件 | 改动 |
|---|---|
| `modules/模块12_集群树可视化/src/view/LabelLayer.tsx` | R5-18 去原生 `title` + 悬停时隐藏自身标签；R5-19 hover 卡进入/退出 150ms 动效（reduced 关闭、退出延迟卸载）；R5-21 增加 `body[data-label-members]` / `body[data-label-skipped]` 审计锚点 |
| `cherry-studio-v1.9/src/renderer/src/pages/agents/components/__tests__/R5LabelHoverAudit.r2d.test.tsx` | **证据侧**浏览器测试（R5-18/19 验证 + R5-21 DOM 审计），经 `test_reports/f27/r5/r2d/vitest.r2d.config.ts` 注册；未改 cherry 主注册 `vitest.config.ts` |
| `test_reports/f27/r5/r2d/` | `REPORT.md` / `run_vitest.py` / `run_typecheck.py` / `vitest.r2d.config.ts` / `logs/*` |
| `.trae/documents/20261025_模块12_R5功能组D全局悬停统一.md` | rules-6 变更档 |

未改 Canvas / Card / Panel / HUD / CubeNode；未改 hover 源与标签数据语义；标签成员/避让/预算逻辑保持原样。

## 2. R5-18 全局悬停统一

- **移除原生 title**：标签不再输出 `title`（白底黑边浏览器提示消失）。`data-label` 锚点与文本布局不变。
- **悬停隐藏自身标签**：当该节点的自定义 hover 卡显示（`cardId === node.id`）时，标签 `opacity: 0`（`data-label-hover-hidden="1"`）。保留布局框与命中区，避免「从立方体移到标签」时 hover 链断裂 / 标签闪烁；不改变标签成员、层级、避让与预算。
- **单一自定义卡**：只保留 `[data-hover-card]` 一张，字段 = 名称 / 状态 / 上级 / 分支；仅真实字段出现（depth=1 无分支行；无源字段整行不出现，不出现 `—`）。
- **不遮挡/不重复**：卡片锚在标签下方 18px；卡片显示时自身标签已隐藏，视觉上不再出现「标签 + 卡片」重复。

证据（`R5LabelHoverAudit.r2d.test.tsx` R5-18 案，9/9 通过）：

- `[data-label="b0-l0"]` 的 `title` = `null`；
- 卡片显示后该标签 `data-label-hover-hidden="1"`，`getComputedStyle(...).opacity === 0`；
- 卡片 `data-hover-field="parent"` = `分支 0`、`data-hover-field="branch"` = `分支 0`；
- 反事实断言（若仍有 title）期望抛错并通过。

## 3. R5-19 hover 卡短动效

- 进入：`150ms` keyframes（`opacity 0→1` + `translateY(-3px)→0` + `scale .985→1`）。
- 退出：`150ms` `opacity/transform` 过渡；先置 `data-hover-card-state="leaving"`，延迟 `150ms` 再卸载（不瞬断）。退出期再次 hover 会取消退出。
- `reduced`：动画 `none`、过渡 `none`，关闭时立即卸载。
- 时序：Canvas hover 清空保持 `140ms` + 卡片退出 `150ms` ≈ `290ms` 后消失；出现仍为既有 `220ms` hover 保持。

证据（同文件 R5-19 案）：

- 卡片出现后 `data-hover-card-state="visible"`；
- `mouseLeave` 后 200ms 卡片仍在且状态为 `leaving`，计算样式含 `opacity` 过渡；
- 600ms 内卸载；反事实断言（若瞬断）期望抛错并通过。

## 4. R5-21 全屏标签真实 DOM 审计（5 vs 7）

### 4.1 方法

真实 Chromium（renderer-browser）+ `ClusterTreePanelShell` 全屏；读取：

- `[data-label]` 真实 DOM 计数；
- `body[data-label-members]`（成员）与 `body[data-label-forced]`（强制数）；
- `body[data-label-skipped]`（成员 − 已渲染，R2-D 新增审计锚点）；
- 每个标签的 `getBoundingClientRect`、`opacity`、`visibility`、是否在 stage 内、是否压节点 silhouette、是否压 overlay、`elementFromPoint` 中心点命中；
- 对 skipped 成员按 `labelSolver` 同口径复算 8 向候选位与 rail（≤260px）判定原因。

### 4.2 实测结果（`logs/r2d_audit_final.log`）

| 场景 | viewport | members | forced | DOM 标签 | 可见 | skipped | 节点遮挡 | overlay 遮挡 | 中心被盖 |
|---|---|---:|---:|---:|---:|---|---:|---:|---:|
| flat7 | 1600×980 | 7 | 7 | 7 | 7 | — | 0 | 0 | 0 |
| branch7×3 | 1600×980 | 7 | 7 | 7 | 7 | — | 0 | 0 | 0 |
| flat7 | 962×601 | 7 | 7 | 7 | 7 | — | 0 | 0 | 0 |
| branch7×3 | 962×601 | 7 | 7 | 7 | 7 | — | 0 | 0 | 0 |
| **long7×3** | 1600×980 | 7 | 7 | 7 | 7 | — | 0 | 0 | 0 |
| **long7×3** | **962×601** | **7** | **7** | **5** | **5** | **b2, b4** | 0 | 0 | 0 |
| long7×6（密集） | 962×601 | 7 | 7 | 7 | 7 | — | 0 | 0 | 0 |

- `members` 与 `forced` **差异 = 0**（当前实现两者同源同集）；真正的差异是 **members(7) vs rendered(5)**。
- 5 的复现条件：**962×601 + 7 个长名称分支**。两张标签（`b2` / `b4`）不是被遮挡，而是**根本没有被放置**：
  - 8 向候选位全部失败（主要为 `node` 碰撞，部分 `label` 碰撞）；
  - rail 回落最近可行距离 `294px`，超过既有 `LABEL_RAIL_MAX_DISTANCE = 260px`，因此不落；
  - 已渲染的 5 张标签：全部 `insideStage`、`opacity=1`、无节点/浮层遮挡、中心 `elementFromPoint` 命中自身。
- 详细 per-id 原始证据：`test_reports/f27/r5/r2d/audit_lines_final.txt`（`long7x3@962x601` 条目含 `bestRail=294` 与每个候选位的失败原因）。

### 4.3 结论

**5 是真实的、合理的计数，保留 5，不硬凑 7。** 原因不是渲染缺失或遮挡，而是既有「不压立方体 / 不压已放标签 / rail ≤260px」避让纪律在窄屏 + 长名称下无法为 7 个分支根都找到合法位置。要凑满 7 只能放松避让/rail 约束，属于产品语义变更，不在本次范围。

## 5. 验证

| 项目 | 结果 | 日志 |
|---|---|---|
| R4LabelMotion（定向） | **11/11 passed, exit 0** | `logs/r4label_final1.log` |
| R5bChrome（定向） | **4/4 passed, exit 0** | `logs/r5bchrome_final1.log` |
| R5VisualFidelity（定向） | **11/11 passed, exit 0** | `logs/r5visual_final1.log` |
| R4Integration（定向） | **6/6 passed, exit 0** | `logs/r4integration_final2.log` |
| R2-D hover + 审计（证据侧） | **9/9 passed, exit 0** | `logs/r2d_audit_final.log` |
| typecheck web（tsgo） | **未达 0**：非 D 文件 `__tests__/R2C1DetailSafe.r2c1.test.tsx(83,6)` 缺 `actions` prop（见 §6） | `logs/typecheck_web_final.log` |

- 运行命令：`python test_reports/f27/r5/r2d/run_vitest.py <out> <test-file>`；`python test_reports/f27/r5/r2d/run_typecheck.py web <out>`。
- 单次测试均 ≤5min；无 dev/可见窗。

## 6. 风险与残留

1. **typecheck web 仍有 1 条非 D 文件错误**：`cherry-studio-v1.9/src/renderer/src/pages/agents/components/__tests__/R2C1DetailSafe.r2c1.test.tsx:83` 的 `ClusterTreePanelShell` 缺 `actions` prop（其他 owner 证据侧测试）。`LabelLayer.tsx` 与本轮 R2-D 证据测试均无报错；全量 web 门需该 owner 补齐后归零。验证期间还先后出现 Canvas/Panel 并发编辑导致的临时 `LabelSafeRegion is not defined`、`NodeDetailCard.tsx previewOf 未使用`，其 owner 修复后 R4Integration 复跑 6/6 通过。
2. **立方体仍有原生 title**：`ClusterTreeCanvas.tsx:238` 的节点 `title` 不在 D 写面（明确禁改 Canvas）。悬停立方体时浏览器仍可能弹一次白框；标签自身的 `title` 已移除。若要彻底消除白框，需 Canvas/V 画布 owner 同步移除节点 title（建议与 R5-18 同口径处理）。
3. **退出延迟**：卡片完全消失 ≈ 290ms（140ms hover 保持 + 150ms 退出）。符合「短动效」要求，但若人类体感偏慢，可只调 `HOVER_CARD_EXIT_MS`（120–180ms 区间内）。
4. **审计复算口径**：skipped 原因用 DOM silhouette + 相机 k（2 位小数）复算，属近似归因；真实决定值仍以组件的 `data-label-skipped` 与 DOM 计数为准，两者在本轮一致（5/5）。
5. **并发写面**：验证期间 Canvas/Panel/Card 由其他 owner 高频改动，最终四次定向测试均在最后一次稳定态通过；若后续这些文件继续变更，需重跑定向四件。
