# topology · IDE 面板编辑器/终端全屏按钮（fs1）

> 组级中层（group lead）拓扑。按 `rules-7-b` §三 / §4.17 五要点。
> 基线冻结：spec.md §三。

## 一、工作图

```
[组 lead（本中层）]
  ├─ 组级产物：四锚+note / 契约冻结 / 变更档 / MDLT 案卷汇总 / 整合验收 / 残差
  │
  ├─ 叶 A（实现 + 通道 A）─────────────┐
  │    红先证 → 实现 → 绿 → 回归 → typecheck → build dist
  │    写出：IdePanel.tsx / IdeEditorPane.tsx / fs1Fullscreen.test.tsx / dist/
  │    组级包 owner：无（叶自闭合，产出 dist 基线 + red_first + 测试输出）
  │
  ├─ 叶 B（独立验收，依赖 A）───────────┤  不改产品代码
  │    独立重跑新测试+关键回归+typecheck+构建核对；独立核红先证；给四值
  │    组级包 owner：无（独立验收包：结论 + 证据路径）
  │
  ├─ 叶 C（MDLT 装置，与 A 并行）───────┤
  │    注册 recipe/manifest、真实 CDP driver、P0–P3 证据结构、红对照、时间墙
  │    先完成装置不跑 live（等 A 的 dist 基线）
  │    组级包 owner：MDLT 装置包（recipe_id/version/manifest/driver 路径）
  │
  └─ 叶 D（MDLT 独立执行，依赖 A+C）────┘  不改 C 的 driver
       用 C 装置隔离实例真实执行 P0–P3，独立判四值，run-scoped 证据，清理
       组级包 owner：无（独立执行包：四值 + 证据路径 + owner 核对）
```

## 二、点级矩阵

| 点 | 角色 | 写面 | 依赖 | 交付物 | 验收 |
|---|---|---|---|---|---|
| A | 叶（实现） | `modules/模块8_IDE协同面/src/{IdePanel.tsx,IdeEditorPane.tsx}`, `src/__tests__/fs1Fullscreen.test.tsx`, `dist/` | 无（spec 冻结基线） | 测试/red_first/dist sha256+mtime | 叶 A 自测 + 叶 B 独立验收 |
| B | 叶（独立验收） | **只读产品代码**；可写 `test_reports/ide_panel_fullscreen/verify_B/**` | A | 四值结论 + 证据 | 组 lead 整合 |
| C | 叶（MDLT 装置） | `.opencode/skills/mdlt-machinery/references/recipes.yaml`（只追加）、`.../manifests/ide_panel_fullscreen.md`、`test_reports/ide_panel_fullscreen/mdlt/{scripts,manifests}/**` | 无（可与 A 并行） | recipe id/version + manifest + driver | 叶 D 独立执行 |
| D | 叶（MDLT 执行） | `test_reports/ide_panel_fullscreen/mdlt/runs/**`；OFFSET_REGISTRY 追加 | A + C | run-scoped 证据 + 四值 + 清理核对 | 组 lead 整合 |

## 三、冲突图 / 独立集

- **A 与 C 无写面重叠**（A 写模块8 src/dist；C 写 mdlt skill 注册与 test_reports）→ 并行独立集 {A, C}。
- **B 依赖 A**（需要 A 的 dist 与新测试），**D 依赖 A+C**。
- **B 与 D 无写面重叠**（B 写 verify_B；D 写 mdlt/runs）→ 可在 A+C 完成后并行。
- **叶 D 若与 C 同时写 `recipes.yaml`/manifest → 冲突**：C 先完成装置并冻结，D 只读并执行；D 不改 driver/manifest/recipe。

## 四、调度（串并行 / 宽度 / 深度）

- 波次 1（并行宽度=2）：A ∥ C。
- 波次 2（A 完成后，宽度=1）：B；同时 D 在 C 完成后可启动，必要时 B ∥ D（宽度=2）。
- 深度：不需要下级中层（4 叶无组级共享产物需要再建层；组 lead 持有组级契约）。理由：共享产物仅为 spec 冻结基线（已由本中层持有），叶各自独立闭包。
- **MVP 串行兜底**：资源不足或无叶可并行时，退化为 A→B→C→D 串行，不删除语义层。

## 五、委派契约（每叶）

- 角色 / 边界、交付物、消费者、验收、失败回退、拓扑依赖、成本窗口 → 见 `tasks.md` 台账 + 各叶 prompt。
- 每个叶 prompt **逐字包含强制召回块**（G0 + task_id 回填 + 子代理不得 question + 闸门包）。

## 六、回退点

- A 失败（测试/实现/构建）：回退到 A 开工前（改前代码 + 旧 dist）；B 可重跑旧态确认基线。
- B 判 FAIL：回 A 修复（同一 task_id 续接叶 A），重跑 B。
- C 装置失败：D 不启动；C 迭代装置（装置不通过 = BLOCKED，不得伪造 live）。
- D 判 FAIL/BLOCKED/UNDECIDABLE：登记残差，组 lead 决定是否回 C 修装置或回 A 修产品（不自行放行）。
- 设计分叉 / 需人类裁决 / 超墙 → 组 lead 返回闸门包给主线程。

## 七、拓扑复核记录

- 2026-12-04 建组：[A∥C]→[B∥D]，深度 0（无下级中层），宽度 2。理由：4 叶独立闭包，共享仅为冻结基线。
- 新信息到达时（A 完成后 / C 完成后 / 资源变化）→ 组 lead 显式复核，变更留痕于 note。
