# R4-0 组件纯结构拆分（W1-β / G4 独立叶）

> **性质**：纯结构重构，行为/视觉零变化；为 R4-1~R4-6 的**文件级并行**准备隔离写面。
> **不宣称** W1-β 闭合，不实现 V10.3 新视觉（立方体状态语法/标签预算/归档/治理 dock 等归 R4-1~R4-6）。
> **日期**：2026-10-23
> **写面**：`pages/agents/components/`（新文件 + 薄壳）、`services/subagent/`（拆分 + barrel）、`test_reports/f27/r1/r4-0/`。
> **未触碰**：`public/**`、内核、共享核/桥/dev、`.trae/specs/**`、`AGENTS.md`、`current-note.md`、`vitest.config.ts`、`ClusterTreePanel.tsx`、`ClusterTreeTrigger.tsx`。未跑 MDLT/CDP。
> **状态**：拆分完成；既有 7 文件 / 45 测试同集合同通过；`typecheck:web` rc=0。

---

## 一、器械自检（先证「观测动作确实发生」）

| 观测 | 器械 | 自检证据 | 结论 |
|---|---|---|---|
| vitest | `node.exe node_modules/vitest/vitest.mjs run --project renderer-browser --reporter=verbose --no-color <7 文件>` | 基线 rc=0 / 7 files / 45 tests；改后同 | 观测发生（有 45 条 `✓` 明细日志） |
| vitest 判据可红 | 同上（R0Red 文件不在本批范围） | 基线/改后均无 skip/无 `todo`；日志 `Tests 45 passed (45)` | 非空跑 |
| typecheck | `node_modules/.bin/tsgo.cmd --noEmit -p tsconfig.web.json --composite false` | rc=0，空输出；`--listFiles` 共 **7149** 文件，12 个相关文件全部在列 | 观测发生 |
| typecheck 可红 | `tsgo --noEmit --ignoreConfig --strict <temp bad.ts>` | **rc=2**，`TS2322: Type 'string' is not assignable to type 'number'` | 判据有区分力 |
| 无可见窗 | 所有 spawn 带 `creationflags=0x08000000` | 见 `r4_0_harness.py` | 满足 |
| 单次 ≤5min | 每轮 vitest/typecheck 独立超时 300s | 实际墙钟 3.2–9.5s | 满足 |

命令与日志（均在 `test_reports/f27/r1/r4-0/`）：

| 轮次 | 命令 | exit | 结果 | 墙钟 | 日志 |
|---|---|---|---|---|---|
| 基线 | vitest（7 文件） | 0 | 7 files / **45 passed** | 9.5s | `vitest-baseline.log` |
| clusterIso 拆分后 | vitest（7 文件） | 0 | 7 / 45 passed | 7.3s | `vitest-after-iso.log` |
| 组件拆分后 | vitest（7 文件） | 0 | 7 / 45 passed | 8.3s | `vitest-after-split.log` |
| 终态复跑 | vitest（7 文件） | 0 | 7 / **45 passed** | 8.4s | `vitest-final2.log` |
| 基线 typecheck | tsgo web | 0 | 无诊断 | 4.3s | `typecheck-baseline.log` |
| 终态 typecheck | tsgo web | 0 | 无诊断（`--listFiles` 7149，含全部新文件） | 4.9s | `typecheck-final2.log` |

> 早期日志 `vitest-final.log` / `typecheck-final.log` 为「空态 Header 提示修正前」轮次，已被 `final2` 取代，保留作过程留痕。

### 1.1 测试身份一致性（不是只看计数）

对 `vitest-baseline.log` 与 `vitest-final2.log` 的 45 条 `✓` 用例名做集合比对：

- 基线 45 条 / 改后 45 条；**用例名集合完全相同**（`only baseline = []`，`only final = []`）。
- 浏览器模式并行完成顺序不同导致行序不同，集合一致即可排除「少跑/换跑/静默跳过」。

---

## 二、文件树（拆分前 → 拆分后）

### 2.1 拆分前

```
cherry-studio-v1.9/src/renderer/src/
├─ pages/agents/components/
│  ├─ ClusterTreeIso.tsx          (969 行：全部组件 + 全部 styled + 节点状态机)
│  ├─ ClusterTreePanel.tsx        (未改)
│  └─ ClusterTreeTrigger.tsx      (未改)
└─ services/subagent/
   └─ clusterIso.ts               (172 行：常量/类型/几何/标签求解/汇总)
```

### 2.2 拆分后

```
cherry-studio-v1.9/src/renderer/src/
├─ pages/agents/components/
│  ├─ ClusterTreeIso.tsx          (109 行 · 薄壳：状态编排 + 分支选择 + 默认/命名导出)
│  ├─ ClusterTreeCanvas.tsx       (344 行 · 画布：Stage/Canvas/SVG 轨道/IsoNode 组装/终止状态机)
│  ├─ CubeNode.tsx                (104 行 · 单节点立方体 + SolverRing)
│  ├─ LabelLayer.tsx              (194 行 · 标签层：名称/角色/状态点/深度/仲裁徽标/终止按钮)
│  ├─ ClusterTreeCard.tsx         (204 行 · 节点详情/输入收纳：终止确认条 + 错误/通知反馈)
│  ├─ ClusterTreeArchive.tsx      ( 71 行 · 归档/缩略：大 N 行视口回退 + 空态)
│  ├─ GovernanceDock.tsx          ( 52 行 · 治理叠加：仲裁语气色/文案/徽标)
│  ├─ ClusterTreeHud.tsx          (165 行 · 上下栏：标题/6 桶统计/图例方块/底部折叠)
│  ├─ ClusterTreePanel.tsx        (未改；`import ClusterTreeIso from './ClusterTreeIso'` 语义不变)
│  └─ ClusterTreeTrigger.tsx      (未改)
└─ services/subagent/
   ├─ clusterIso.ts               ( 24 行 · barrel re-export)
   ├─ clusterIsoGeometry.ts       (129 行 · 常量/类型/树坐标投影/障碍盒)
   ├─ clusterIsoLayout.ts         ( 46 行 · 布局编排 + 宽高汇总)
   └─ labelSolver.ts              ( 70 行 · 标签候选位碰撞求解)
```

---

## 三、每个新文件的职责（严格按现有实现搬运，不新增视觉/文案）

| 文件 | 承载的现有实现 | 后续 owner |
|---|---|---|
| `ClusterTreeCanvas.tsx` | `Stage`/`Canvas`/`Rails` + 轨道计算 + `IsoNode`（终止状态机全量） | R4-2 相机/全屏；R2-3 终止 UI 接入 |
| `CubeNode.tsx` | `Cube`（三面等轴测）+ `CubeSvg` 状态 CSS + `SolverRing` | R4-1 9 态语法 |
| `LabelLayer.tsx` | `Label`/`LabelMain`/`LabelText`/`RoleTag`/`LabelSub`/`StateDot`/`ActionButton` + `stateLabelOf` | R4-3 标签预算/跟手；R4-4 卡片入口 |
| `ClusterTreeCard.tsx` | 现有「终止确认条 + 留言输入 + 错误/通知反馈」即当前节点详情/输入收纳形态（**非** V10.3 卡片）+ `errorMessageOf` | R4-4 真节点卡；R2-3 终止交互 |
| `ClusterTreeArchive.tsx` | 现有大 N **行视口回退（缩略行视图）** + 空态（**非** V10.3 归档 M0/M1/M2） | R4-5 归档 |
| `GovernanceDock.tsx` | 现有治理语义呈现：仲裁徽标 + 语气色 + 文案（**非** V10.3 三族 dock） | R4-5 治理 dock |
| `ClusterTreeHud.tsx` | 标题栏/6 桶文本计数/`LegendCube` 图例/底部折叠开关 | R4-6 无图例 HUD/筛选 |
| `clusterIsoGeometry.ts` | 全部 `DEFAULT_ISO_*`/`ISO_LABEL_HEIGHT`、`ClusterIsoPoint`/`ClusterIsoLayout`、tidy-tree 投影、障碍盒 | R4-2 布局 |
| `labelSolver.ts` | 6 候选位 + 有界 24 次兜底的标签碰撞求解 | R4-3 标签求解 |
| `clusterIsoLayout.ts` | `layoutClusterIso` 编排：投影 → 求解 → maxDepth/width/height | R4-2/R4-3 |
| `clusterIso.ts` | barrel：既有符号全部 re-export（导入面不动） | — |

> **未删除**：`LegendCube`、`StateDot`、SolverRing、仲裁徽标、图例方块、全部 `data-*` 锚点均保留（删除/改造是 R4-1 的活）。

---

## 四、导入面保持方式

1. `ClusterTreePanel.tsx` 仍 `import ClusterTreeIso from './ClusterTreeIso'`：薄壳保留 **default export** 与 **named export** `ClusterTreeIso`、`ClusterTreeIsoProps`；`ClusterTreePanel.tsx` / `ClusterTreeTrigger.tsx` 的 SHA256 与改前快照**完全相同**（见 §七）。
2. `clusterIso.test.ts` 仍 `import { layoutClusterIso, ISO_LABEL_HEIGHT } from '../clusterIso'`：barrel 继续导出 `layoutClusterIso`、`ISO_LABEL_HEIGHT`，并保留 `ClusterIsoPoint` / `ClusterIsoLayout` / 全部 `DEFAULT_ISO_*`；另透出 `ClusterIsoBox` / `ClusterIsoRawPoint` / `ClusterIsoProjection`（纯类型新增，不影响既有消费方）。
3. 组件内部符号（`Cube`/`NodeLabel`/`NodeActionPanel`/HUD）只被新文件消费，未改变任何测试导入面。
4. 无新增依赖；未改 `vitest.config.ts` / `tsconfig*.json` / 样式体系。

---

## 五、零行为 diff 说明（证据）

| 证据 | 结果 |
|---|---|
| 既有 7 文件 / 45 用例 | 改前/改后 **同集合、同通过、0 失败**（§1.1） |
| 静态 DOM 锚点覆盖 | 改前唯一 `data-*` 记号 **66 / 66** 全部在改后文件中出现（缺失 0） |
| 静态文案覆盖 | 改前中文/可见文案 **75** 条 → 改后全部存在（缺失 0） |
| 静态 CSS 覆盖 | 改前 CSS 声明 **154** 条 → 改后同多重集（154/154，缺失 0） |
| 算法常量 | `DEFAULT_ISO_LEAF_GAP=40` / `DEPTH_GAP=74` / `TOP=64` / `LEFT=36` / `LABEL_WIDTH=164` / `LEFT_LABEL_WIDTH=130` / `ISO_LABEL_HEIGHT=38` 全部逐字不变 |
| 阈值 | `ISO_MAX_NODES=160`（迁为 `CLUSTER_ISO_MAX_NODES`）、`windowLimit=24`、`height=320`、Stage `420/260`、画布 `380` 全部不变 |
| 事件语义 | `onActivate` / `onNavigate` / 终止/留言/取消/键盘 Enter·Space 逻辑逐字搬运；未新增 IPC |
| 不涉及分支 | 未改样式尺寸/阈值/算法/文案；未动 V10.3 视觉 |

> **过程发现并修复的 1 处真实差异**：首版拆分把「空态 Header」也渲染了 `HeaderHint`（原实现空态无提示）。已改为 `mode: 'iso' | 'large' | 'empty'`，空态不渲染 Hint；`vitest-final2` 为修正后终态。

### 5.1 无法执行「旧/新组件 DOM 逐字渲染对比」的原因（残余）

尝试用临时测试（旧快照组件 vs 新薄壳，class 归一后 `innerHTML` 比对）做渲染级 diff，但 `renderer-browser` 的 `include` 是**显式白名单**（见 `vitest.config.ts`），新临时测试文件不在白名单内 → `No test files found`（日志 `vitest-domdiff.log`）。本叶**不得改 `vitest.config.ts`**（G1 lead 单点登记），故未推进；临时文件已删除（`__tests__/__r40_domdiff.test.tsx`、`__r40_old_ClusterTreeIso.tsx` 均不存在）。零行为 diff 以 §五 的测试同集合 + 静态覆盖证据为准。

---

## 六、类型检查

- 命令：`node_modules/.bin/tsgo.cmd --noEmit -p tsconfig.web.json --composite false`（Python `subprocess` 调用，cwd = `D:\eureka_agent\cherry-studio-v1.9`，无窗）
- 终态：**exit 0，无诊断**（`typecheck-final2.log`）
- 覆盖证明：`--listFiles` 共 **7149** 文件；`ClusterTreeIso/Canvas/CubeNode/LabelLayer/Card/Archive/GovernanceDock/Hud`、`clusterIso/Geometry/Layout/labelSolver` **12/12 全部 included**
- 可红自检：临时坏文件 `--strict` → exit 2 + `TS2322`（§一）

---

## 七、回退点

| 项 | 值 |
|---|---|
| 快照目录 | `test_reports/f27/r1/snapshots/pre/r4-0/`（保留相对路径） |
| 清单 | `snapshots/pre/r4-0/MANIFEST.json`（每条 `path` + `sha256` + `bytes` + 采集时间） |
| 覆盖文件 | `ClusterTreeIso.tsx`（`df631c9e…`）、`clusterIso.ts`（`efc9afe2…`）、`ClusterTreePanel.tsx`（`bcf6a167…`）、`ClusterTreeTrigger.tsx`（`2e8edc3f…`） |
| 未改证明 | `Panel` / `Trigger` 当前 SHA256 与快照**逐字相同** |
| 回退动作 | 将快照两文件复制回 `components/ClusterTreeIso.tsx`、`services/subagent/clusterIso.ts`，并删除 10 个新增文件（7 个组件新文件：Canvas/CubeNode/LabelLayer/Card/Archive/GovernanceDock/Hud + 3 个 service 新文件：clusterIsoGeometry/clusterIsoLayout/labelSolver） |

回退后必须复跑同一 vitest 批 + typecheck，预期 7/45 + rc 0。

---

## 八、未闭合项 / 残余（显式登记）

1. **R4-0 自身闭合范围**：仅「纯结构拆分 + 既有测试零行为 diff」。不覆盖 V10.3 视觉；`ClusterTreeCard` / `ClusterTreeArchive` / `GovernanceDock` 当前只是**现有形态的落点**（终止确认面板 / 缩略行回退 / 仲裁徽标），不是 V10.3 目标组件——R4-4/R4-5 必须替换其内容。
2. **渲染级 DOM diff 未执行**（§5.1 白名单限制）；已用同集合测试 + 静态覆盖替代，未擅自改 `vitest.config.ts`。
3. **W1-β 未闭合**：本叶不宣称任何波次/集群闭合；R4-1~R4-7 仍待执行。
4. 未跑 lint/format（任务只要求 vitest + typecheck；且格式化会扩大 diff 面）。`ClusterTreeCard.tsx` 内 `ConfirmBar` 子元素缩进未重排（纯格式，无语义）。
5. 未跑 MDLT/CDP、未重启 dev/核/桥、未触碰 `public/**`。

---

## 九、复算命令（可独立重放）

```powershell
# 1) 基线/改后 vitest（Python subprocess 包 node.exe，无窗）
python -X utf8 C:\Users\jopsa\AppData\Local\Temp\opencode\r4_0_harness.py vitest final2
# 2) typecheck
python -X utf8 C:\Users\jopsa\AppData\Local\Temp\opencode\r4_0_harness.py typecheck final2
# 3) 静态等价探针（data-*/文案/CSS/常量）
python -X utf8 C:\Users\jopsa\AppData\Local\Temp\opencode\r4_0_static_equiv.py
```

> 探针脚本位于临时目录（不入仓）；判定口径与输出已完整摘录于 §一/§五。
