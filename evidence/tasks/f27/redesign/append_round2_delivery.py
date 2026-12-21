from pathlib import Path

p = Path(r"D:\eureka_agent\.trae\documents\20261022_模块0_f27集群树视觉交互重构.md")
s = p.read_text(encoding="utf-8")
add = """

## 八、第二轮：设计 → 三发散 → 两融合（2026-10-22，生产零改动）

### 8.1 设计基线

- `test_reports/f27/redesign/design/geometry.md`：真等轴测实心立方体 G1/G2/G3；节点内禁止 `<rect>`；九态由体量/内芯/切口/接地影承担；图例改为 L1 状态托盘 + L2 状态句 + L3 状态镜。
- `design/motion-labels.md`：D1 静态 / D2 呼吸+线流（默认）/ D3 粒子 opt-in；标签 = 视野预算 + 集群驾驶员优先级 + 碰撞 + 迟滞；异常/焦点强留。
- `design/interaction.md`：缩略扩补图 M0/M1/M2；点击自动 320ms 聚焦；跳转会话；终止 3 预设 + 自定义 + 无理由；父线程结构化 tool-result 回执。
- `design/baseline.md` + `design/variants.md` + `design/acceptance.md`：统一裁决、3 divergent + 2 fusion 配方、机器预闸。
- **终止理由理论落点**：方向漂移（EC-7 / SC-1）、证据不足（EC-1 / 三值「当前不可判定」）、人类撤回（SC-1 / H3）；回执保留 `actor/cause/reason_code/reason_text/confirmed_at/evidence`，弹窗标签说人话。

### 8.2 第二轮样张（5 份）

| 稿 | 定位 | 路径 | 关键差异 |
|---|---|---|---|
| V5 | 工程晶体 / 克制驾驶舱 | `test_reports/f27/redesign/v5-crystal/` | G1 立方体；D2 收紧；maxFull 40；无粒子 |
| V6 | 暖砂苗圃 / 生长叙事 | `v6-nursery/` | G1 叶 + G3 根/分支根/焦点链；D2 + 弱 D3；maxFull 44 |
| V7 | 仪表密林 / 高密度审阅 | `v7-dense/` | G2 矮实心立方；D1 零循环；maxFull 64；异常条 |
| V8 | 稳态融合 | `v8-steady/` | A 骨 + B 根 + C LOD；G3 ≤5；maxFull 24（1600 大样本实测 22/24） |
| V9 | 沉浸融合 | `v9-immersive/` | B 温度 + A 几何 + V3 信息思想；默认暮色暖褐；D3 显式开关；maxFull 20（实测 19/20） |

- 五稿均含：实心等轴测立方体、九态/六桶、回合归档 + 缩略扩补图、治理聚合、终止 3 预设 + 自定义 + 无理由、A/B 完成 + C 终止结构化回执、点击自动聚焦、跳转会话、全屏标签实时求解。
- V8/V9 已补 L1 状态托盘 + L3 状态镜；默认无独立色块图例条。
- 对照入口：`test_reports/f27/redesign/compare2.html`；截图在各自 `evidence/shots/`（V7 见 `shots/v7-dense-initial.png`）。
- 机器预闸：五稿均为 **19 PASS / 0 FAIL / 0 UNDECIDABLE / 1 NA**（`fullscreen@380` 面板无全屏面）；1600×980 与 1100×760 无溢出、无 pageerror/console.error；V8/V9 标签预算分别 22/24、19/20。

### 8.3 第二轮委派台账（task_id 逐字）

| 阶段 | subagent_type | actual agent id | 产物 | 状态 |
|---|---|---|---|---|
| 立方体/图例设计 | general | `ses_e9dc9db91ffenjOoZrG66OXbgl` | `design/geometry.md` | 完成 |
| 动效/标签设计 | general | `ses_e9dc9cadbffescJerOMUmliBma` | `design/motion-labels.md` | 完成 |
| 交互/终止设计 | general | `ses_e9dc9ba27ffehYRzXqG9hPElQj` | `design/interaction.md` | 完成 |
| 设计基线融合 | general | `ses_e9daf1a92ffeqcqJBj41xSRtDh` | `design/baseline.md` / `variants.md` / `acceptance.md` | 完成 |
| V5 样张 | general | `ses_e9da79764ffeSG1Njrp0NbQ9Pz` | `v5-crystal/` | 完成 |
| V6 样张 | general | `ses_e9da789ceffemHVzdGSIOwmdHj` | `v6-nursery/` | 完成 |
| V7 样张 | general | `ses_e9da77e32ffetmLLWsXvZNP17a` | `v7-dense/` | 完成 |
| V8 融合 | general | `ses_e9d3ff193ffej112aqgZBaVcks` | `v8-steady/` | 完成 |
| V9 融合 | general | `ses_e9d3fe456ffe2JS4UTi2LkKG5g` | `v9-immersive/` | 完成 |
| V8/V9 图例与差异精修 | general | `ses_e9d116503ffeWsYHi0bjanYg81` | V8/V9 托盘/状态镜/差异 | 完成 |

### 8.4 当前状态

- **未闭合**：五稿待人类试玩；W1-β 仍不批准闭合。
- **生产未改**：状态真相/终止语义/回合/治理/视觉 P0 仍未修复；待视觉方向冻结后按 `audit/merged_plan.md` 的 R1→R4 执行。
- **建议**：先看 `compare2.html`；主推 V8（日常稳态）与 V9（沉浸/夜间）二选一，V5/V6/V7 用于校准“工程/生长/密度”的取舍。
"""
p.write_text(s.rstrip() + add, encoding="utf-8")
print("doc updated")
