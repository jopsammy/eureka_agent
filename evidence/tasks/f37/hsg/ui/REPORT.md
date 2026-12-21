# F37-UI 离线推进 · REPORT（三段交接）

> **性质**：离线推进 + 闸门包。**未写 cherry host、未启 dev/live、未改产品代码**。
> **写面**：`test_reports/f37/hsg/ui/**` + `.trae/documents/20261102_模块0_F37_UI离线推进与CHHSG2送审.md`（本轮变更档）。

---

## 一、工程过程

1. 读 `ui/react/src/{types.ts,snapshot.ts}`（契约类型 + `assertSnapshot` 规则）、`ui/live_snapshot.py`（归档生产者）、H-13d 产品记录、H-14 的 44 篇真实文档与 `h14/e/snapshot.json`。
2. 评估可离线面：**数据契约侧可做，host 挂载侧不可做**（写权闸门）。
3. 写离线生产者 `ui/producer/build_h14_snapshot.py`：44 篇 → `hsg-ui-snapshot/v1`（`source=live`、`counts 44/0/44`、五视图 + push card）。
4. 写镜像校验（按 `snapshot.ts:156-210` 逐条复刻）+ 3 组反事实红先证。
5. 出闸门包（`ASSESSMENT.md §四`）：精确路径 + 5 个候选写点 + 4 个选项。

## 二、交接状态

- **F37-UI 数据契约侧（离线）：已闭合**（本 lane 产出边界内）。
- **F37-UI 产品挂载侧：未闭合**——闸门包已备，未写 host。
- **F37-UI 验收：未发生**（人类观感 + 浏览器级验收）。
- 三值：离线产物 = 已闭合；产品集成 = 未闭合；人类验收 = 未发生。

## 三、最终结果

| 项 | 结果 |
|---|---|
| 真实语料快照 | `ui/snapshots/h14_live_snapshot.json`：44 active / 5 views / **284 nodes, 318 edges** / 无 `legacy.` id |
| 镜像契约 | PASS（schema/source/generated_at/seq/counts 求和/五视图/push/archive 规则） |
| 逐视图形状 | constellation 46/44、task 47/46、evidence 98/140、time 45/44、responsibility 48/44（nodes/edges） |
| 红先证 | 3/3（active=0 无 archive / 缺视图 / counts 求和不符 均被检出） |
| 器械自检 | 解析 44 篇、5 视图、284 nodes、318 edges |
| 闸门包 | `ASSESSMENT.md §四`（G-1~G-5 精确路径 + A/B/C/D 选项） |

## 四、未闭合 / 残余

| # | 残余 | 处置入口 |
|---|---|---|
| R-UI-1 | 镜像 ≠ 真实渲染（未跑浏览器 harness / 产品 dev） | 人类窗口或 `file://` harness（另批） |
| R-UI-2 | 产品 host 未消费 h14 语料 | 闸门包 G-1/G-5（呈裁） |
| R-UI-3 | `hsg-ui-snapshot/v1` 未契约化 | 另立 CH（不夹带进 CH-HSG-2） |
| R-UI-4 | 组件库未回归 | 改库或改数据契约后必跑 |

## 五、产物

```
test_reports/f37/hsg/ui/
├── ASSESSMENT.md          # 可推进面 + 差距 + 闸门包（G-1~G-5 / A~D）
├── REPORT.md              # 本文件
├── producer/build_h14_snapshot.py
├── snapshots/{h14_live_snapshot.json,README.md}
└── verify/mirror_check.json
```

---

## 六、Round 2（2026-11-03）：G-5 产品化落地（模块13 侧，host 仍未写）

| 项 | 结果 |
|---|---|
| 产品生产者 | `modules/模块13…/ui/h14_snapshot.py`（新增，自包含）：`--selfcheck` PASS、`--red` **4/4**（active0 无 archive / 缺视图 / counts 求和 / push.ok 类型） |
| 组件库改造 | `ui/react/src/components/HsgEntry.tsx` 新增**可选** `snapshot` / `loader` prop 并转发 `HsgOverlay`（向后兼容，缺省 = bundled archive） |
| 构建与测试 | `tsc --noEmit` **0**；`vite build` **0**；`vitest` **36/36**（5 文件） |
| dist | 已重建（含新 prop 类型） |
| 差分验证 | 产品生产者 vs 独立原型 **0 差异**（忽略 `generated_at`/`provenance`/`push.at`）；红先证（43 篇语料 → 必不相等）成立 → `ui/verify/differential.json` PASS |
| 集成叶片段 | `ui/handoff/INTEGRATION_FRAGMENT.md`：G-2 三选一（推荐 A 静态注入）；G-1/G-3/G-4 **确认无需改动** |
| 证据快照 | `ui/snapshots/h14_live_snapshot.json`（产品生产者产出）+ `.prototype.json`（独立原型，供差分） |

**仍未做**：cherry 挂载（G-2，写权在集成叶）、产品 dev 复验、浏览器真实渲染（镜像仅代理）。
