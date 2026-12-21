# F701-a REPORT（普通 UI 停止 + 集群树 hit-area）

> 角色：F701-a 前端/UI lead。栈：dev-77（vite 5250 / CDP 9410 / API 23410 / 核 23349 / 桥 8788）；人类 Cherry 23333 未碰。
> 纪律：G0（lelouch）→ popper-sword / popper-sword-coding → mdlt-machinery；F40 唯一入口；四值；真实指针为主路径，DOM click 仅对照；共享核/桥未重启。
> 闸门：`--mdlt-gate warn` + 本地 manifest `f701a_ui_fix`；注册表无对应 KPI recipe（`recipe_unknown`）⇒ 诊断/验证级证据，非 KPI 级 MDLT；降档理由随每个 case 的 manifest_validation 落盘。

## 0. 直接回答

1. 普通 UI 停止为什么真实指针不生效？**不是按钮/事件链本身**，是**集群树浮动面板默认位置遮挡了 composer 右下控制行**：`PanelFrame` `fixed; top:52; right:16; width:760; height:min(86vh,900px)`，962×601 视口下 rect=(186,52,760,517)、底边 y=569；暂停按钮中心 (890,565) 落在面板内 HUD BottomRow（z 1250 ≫ composer z 2）。真实指针命中 `DIV`（面板），不是 `svg.lucide-circle-pause`；DOM `.click()` 绕过命中测试 ⇒ 旧证据里「DOM 能停」。
2. 修了吗？**修了**：面板高度增加 composer 占位 cap（reserve 128px），默认位置底边降到 473（< composer top 490）。面板开 + 真实指针点暂停中心 → 1.9ms 内核 `interrupted`（带 interrupt_id）。
3. 集群树 hit-area？`NodeWrap` 0×0 → 透明 hit box（覆盖已绘制立方体 + 3~4% padding，随 `worldL`）；子元素经 0×0 `AnchorLayer` 钉回原原点，逐像素不变。ownRect 78.2×89.5；真实指针点 ownRect 中心命中子 SVG 面并冒泡 `clusterNode=<id>`；四步（节点→terminate→modal→confirm）在**新 ownRect 中心路径**上全部成立。
4. 有没有越界？核/桥/主进程后端零改动；未改 `public/**`、`modules/模块0_核适配层/**`、`current-note.md`；无栈重启。**写面提示**见 §6-1。

## 1. 改动文件 + sha256（改后）

```
B932CD533B8AD018044BE2F2285FA92EDE6FC86C08888192EDD2C920095A4B5C  cherry-studio-v1.9/src/renderer/src/pages/agents/components/ClusterTreeTrigger.tsx
D451C6A79752488C30EA3AF7558D08AD507AA39C92644D0FEFCE0E4D3E93E107  cherry-studio-v1.9/src/renderer/src/pages/agents/components/__tests__/ClusterTreeTrigger.test.tsx
92F5573DC85F04D2A3BA32A5DE892F3FB6295228F07EC43E772620647405AD49  modules/模块12_集群树可视化/src/view/ClusterTreeCanvas.tsx
AF2B49407154974B19F2EA9E6EA58DC7E48A42932BE4FE73E16B8B699F19E69C  modules/模块12_集群树可视化/src/__tests__/nodeHitArea.f701a.test.ts（新增）
```

变更档：`.trae/documents/20261121_模块12_F701a_UI停止与集群树命中区.md`（含台账/残余）。

## 2. 真实指针实测（F40 适配器，四值）

| case | click 坐标 | pointer_trusted | 顶层命中 | terminal | 结论 |
|---|---|---|---|---|---|
| `runs/DIAG-20261121T181841/DIAG-F701A`（面板关） | (890.33,564.67) | 2 | `svg.lucide-circle-pause` | 点击即中止 | PASS（对照） |
| `runs/DIAGOPEN-20261121T182205/DIAG-OPEN-C`（面板开，RED） | (890.33,564.67) | 2 | `DIV sc-bfJmGX`（HUD BottomRow） | 7.0s 无终态 | FAIL |
| 同上 · 暴露底条 | (890,575) | 2 | 暂停按钮 | +1.9ms `interrupted`（`int_w5j7byk2vfwzyuziueqsj2y3`） | 反证「底条可用/中心被吞」 |
| `runs/STOP-20261121T183624/STOP-F701A`（修复后，面板开） | (890.33,564.67) | 2 | `svg.lucide-circle-pause` | terminal appended 1795257399504（t_before 1795257399272 / t_after 1795257399493）⇒ 点击后 **11ms**（含 CDP 往返 232ms）；`interrupted`（`int_dliithixey5keelimi64mxdt`） | **PASS** |
| `runs/NODE-20261121T183520/NODE-F701A` | (501.67,335.95) ownRect 中心 | 2 | `polygon.iso-top`（inAnchor） | pointerdown 冒泡 `clusterNode=session_1795257197278_kf19tb3si`；`selected_n=1` | **PASS** |
| `runs/FOUR2-20261121T183745/FOUR2-F701A` | step1 (566.67,216.99) / step2 (904.77,407.0) / step4 (307.67,371.47) | 6 | step1 `polygon.iso-right` | confirm 后 **17ms** `interrupted`（`int_amyci5vpauldqp7z4h4qx3u7`） | **PASS（四步）** |

DOM `.click()` 仅在 RED 诊断里作为「手法盲区」对照出现，未计入任何 PASS。

## 3. 集群树 ownRect 前后

| | 前 | 后 |
|---|---|---|
| root | 0×0 | (462.6,291.2,78.2,89.5) |
| child | 0×0 | (432.8,179.6,65.4,74.8) / (505.2,179.6,65.4,74.8) |
| 命中方式 | 需 `node_rect_js` 退化为子元素 rect 探测 | ownRect 中心直接命中子元素并冒泡 |

几何修正（lead 集成阶段）：`CubeSvg` 实际 `$top=-cy=-1.6L`（非 -2.1L）⇒ 绘制范围相对锚点是 `[-1.5L,+0.5L]`；初版 box 上偏 0.5L，已改 `NODE_CUBE_BOTTOM_FACTOR=0.5`，并用单测钉「箱体中心 = y-0.5L（可见立方体中心）」。

## 4. RED / GREEN

- 普通 UI RED：`DIAG-OPEN-C`（面板开 → 中心点击 7s 不中止；顶层 hit=面板 HUD DIV）；GREEN：`STOP-F701A` 同点真实指针 1.9ms `interrupted`。
- 面板几何 RED（单测）：reserve 临时改 0 ⇒ `expected 568.86 to be less than or equal to 473`（962×601）、`expected 826 to be less than or equal to 772`（900 高）；改回 128 ⇒ 40/40 passed。
- 集群树 RED（单测）：width/height 消融为 0 ⇒ 4 条几何判据失败（`expected 0 to be greater than 0` 等）；还原 ⇒ 5/5 passed。
- 集群树 RED（现场）：R17 `runs/B1-20261121T170456/B1/case_result.json` step1 `ownRect=0×0`、`hit=polygon`。

## 5. 回归

- module12 全量：**520 passed / 3 failed**；3 例均与本改无关并已做基线消融：
  - `isNodeEdgeIncremental` RF-R8 `13>12`：还原改前结构后仍 13 条 mutation（清单一致）⇒ 既有上界失配。
  - `domainParity.r9`：源码 barrel 多 `decideV2FactRunGate` vs 陈旧 `dist`。
  - `terminalViewFact`：`The URL must be of scheme file`（测试环境 import.meta 解析）。
- W1 单文件 `ClusterTreeTrigger.test.tsx`：40 passed（含新增 5 例）。
- `ClusterTreeTrigger.r9phase.test.tsx`：负载下出现 1 次 20s 超时；隔离复跑 7/7 passed（19.5s，改前约 20.0s）⇒ 既有超时边界脆弱，未改断言。

## 6. 剩余风险 / 未闭合

1. **写面合规（需主线程/人类确认）**：`ClusterTreeTrigger.tsx` 属 §4.2.1 f27 组（「S5 内仅缺陷回归、不扩写」）；本改是缺陷回归（面板高度），但写者非 f27。其余改动在 `modules/模块12_*`（不属 §4.2.1）。按 F701-a 任务指令「只改 renderer / 模块12 view / 相应测试与证据」执行。
2. composer 展开变高时 reserve(128) 可能不足（静态常量，未动态测量）；用户主动把面板拖到 composer 上方仍可遮挡（`clampPanelPos` 按组级口径未收紧）。
3. `clusterPanelHeightCap` 的 `max(240,…)` 下限仅函数侧；CSS 无 240 下限（vh<472 时二者不等价）。
4. hit box 四角接管原本落到 Stage 的点击（现在选中节点）；hover 反馈面变大；`:focus-visible` 轮廓描整个 hit box。
5. `isNodeEdgeIncremental` 的 13>12、`domainParity` 的 dist 陈旧、`terminalViewFact` 环境错误：既有失败，建议另开支线（本支线不改他人断言）。

## 7. 复算命令

```powershell
# live（经 F40 唯一入口）
python test_reports/_harness/test_entry_adapter.py --script test_reports/r17_f701a/_harness/f701a_case.py `
  --script-arg "--group" --script-arg "stop" --script-arg "--case-id" --script-arg "STOP-F701A" `
  --script-arg "--n" --script-arg "3" --script-arg "--out-dir" --script-arg "<dir>\STOP-F701A" `
  --case-id STOP-F701A --evidence-dir <dir> --case-timeout-s 240 --approved-overrun --approval-ref F701A-instr `
  --mdlt-gate warn --manifest test_reports/r17_f701a/manifests/f701a_ui_fix.json
# 单测（须经 Python subprocess 调 node；见变更档 §4.1）
```
