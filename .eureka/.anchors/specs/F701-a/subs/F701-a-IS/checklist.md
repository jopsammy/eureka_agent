# F701-a-IS · 证据面（checklist.md）

> **共用** `../../note.md` / `../../topology.md`。
> **纪律**：判据无独立证据 = 未定义；勾选至多表示动作完成，闭合须证据。
> **不变量**：主 FC4 / `FC-IS-1..7` / `IS-1..7` 编号与语义不变；本文件只增补子判据、证据矩阵与红先证/停手条件。
> **R14**：F34 R14 只读引用；未跑不得写全局闭合；R14 尾巴归 F701-a FC6/TAIL。

## 一、判据 → 工作包 → 独立证据映射（双向覆盖）

| 判据 | 工作包 | 独立证据（可复算） | 复算方式 |
|---|---|---|---|
| **FC-IS-1** | IS-1 | 七类对象 key/字段/版本/owner/生命周期表；键函数；独立提交矩阵；状态-only 传播表；单测 | 静态断言 + 纯函数单测 + 对象表逐项核对 |
| FC-IS-1.a | IS-1 | 对象总表（Node/Edge/Label/Camera/Animation/Selection/Terminal + Stats） | 表项与代码类型一一对应 |
| FC-IS-1.b | IS-1/2 | `structuralKeyOf/stateKeyOf/labelPlacementKeyOf/...` 纯函数 | 同输入同输出；不抛；无 I/O |
| FC-IS-1.c | IS-1 | 独立提交矩阵 | 七类对象逐项；与 §四.6 一致 |
| FC-IS-1.d | IS-1/2 | 状态-only 传播表 | 逐对象“变化/复用”字段可复算 |
| FC-IS-1.e | IS-1 | 模型单测 + 红先证 | RED/GREEN 两跑 |
| **FC-IS-2** | IS-2 | 事件→脏集合；批处理；预算；R1–R10；差分 | 脏集合日志 + 对象身份集合 + 引用比较 |
| FC-IS-2.a | IS-2 | 分类确定性表 | 固定 delta 输入 → 固定脏集合 |
| FC-IS-2.b | IS-2 | 同 tick 合并、不跨步 | sourceSeq/时间线；终止不等待 |
| FC-IS-2.c | IS-2 | 预算/优先通道 | P0/P1/P2/P3 计数；超预算不丢 |
| FC-IS-2.d | IS-2 | R1–R10 全过 | 见 §五 |
| FC-IS-2.e | IS-2 | 全量重建反例 RED | 反事实断言必须 AssertionError |
| FC-IS-2.f | IS-2 | 非终止状态更新同样通过 | 用 running→completed 复跑 R1–R10 |
| **FC-IS-3** | IS-3 | 节点/边增量；引用复用；渲染体计数 | 对象身份 diff；rails 字符串；探针计数 |
| FC-IS-3.a | IS-3 | 未变化节点对象复用 | `prev.nodes[id] === next.nodes[id]` 计数 |
| FC-IS-3.b | IS-3 | 未变化边几何复用 | `d` 字符串逐字；railGeometry 引用 |
| FC-IS-3.c | IS-3 | 状态-only 只改 class/属性 | DOM 属性 diff；无 geometry 变更 |
| FC-IS-3.d | IS-3 | 结构变更分阶段 | 只在 structuralKey 变化时 layout/iso |
| FC-IS-3.e | IS-3 | 渲染体计数 ≤ 脏节点 + chrome | 测试计数器 |
| FC-IS-3.f | IS-3 | 无全量 `iso.nodes.map` 重建证据 | Profiler/探针 |
| **FC-IS-4** | IS-4 | 标签/相机独立；placement/state 分离 | placement key；cameraV；fit 调用；bail 计数 |
| FC-IS-4.a | IS-4 | placement key 不含 state | 键成分静态断言 |
| FC-IS-4.b | IS-4 | 状态-only 重解数 = 0 | 缓存命中/reused=true |
| FC-IS-4.c | IS-4 | cameraV 触发条件 | 版本计数；状态-only 不变 |
| FC-IS-4.d | IS-4 | 状态-only fit=0 | 探针计数 |
| FC-IS-4.e | IS-4 | 相机变更不触发 tree commit | 节点渲染体计数=0 |
| FC-IS-4.f | IS-4 | per-label bail 可计数 | 值比较计数 |
| **FC-IS-5** | IS-5 | 最小终态优先；顺序；级联 | marks + MutationObserver |
| FC-IS-5.a | IS-5 | 只用 confirmed terminal | terminal facts 源断言；无乐观 |
| FC-IS-5.b | IS-5 | `t_terminal_commit < t_retree_commit` | 时间戳顺序 |
| FC-IS-5.c | IS-5 | 级联逐节点 | scope/cascade 每节点记录 |
| FC-IS-5.d | IS-5 | 预终止 overlay 不满足 | 入口标志/时间线 |
| FC-IS-5.e | IS-5 | 不触发全量 label 重解/fit | placement reused；fit=0 |
| FC-IS-5.f | IS-5 | 顺序断言可复算 | 脚本复算 |
| **FC-IS-6** | IS-6 | N 六档；FPS/long task/commit/label/camera/terminal；路径；V4 | F40 证据 + 统计脚本 |
| FC-IS-6.a | IS-6 | 每档 ≥21 有效样本或不可判定 | 样本台账 |
| FC-IS-6.b | IS-6 | 路径记录 iso/fallback | `data-cluster-iso` / `window-count` |
| FC-IS-6.c | IS-6 | 六类指标齐全 | `N_SLO.json` |
| FC-IS-6.d | IS-6 | V4 阈值指纹在案 | 阈值文件 SHA256 + 记录 |
| FC-IS-6.e | IS-6 | 未达 `NOT_MET` | 不修改判据 |
| FC-IS-6.f | IS-6 | 大 N 决策路径 | 分层/窗口/底座记录 |
| **FC-IS-7** | IS-7 | 视觉/交互/a11y 回归；ON/OFF parity | 测试 + 截图/结构对比 |
| FC-IS-7.a | IS-7 | DOM 锚点 parity | 选择器清单对比 |
| FC-IS-7.b | IS-7 | 键盘/焦点/aria | 交互测试 |
| FC-IS-7.c | IS-7 | hover/选中/终止/回放/归档 | 场景测试 |
| FC-IS-7.d | IS-7 | 标签预算/避让/leader | DOM/几何断言 |
| FC-IS-7.e | IS-7 | reduced-motion | media emulation |
| FC-IS-7.f | IS-7 | 视觉基线 | 截图/结构 diff |

## 二、逐叶闭合信号（三值）

| 点 | 闭合信号（可机判/可复算） | 三值 | 证据 |
|---|---|---|---|
| IS-1 | 对象模型齐；键纯；生命周期/独立提交矩阵完整；单测+红先证 | `未闭合` | `model/**` |
| IS-2 | R1–R10 全过；非终止同样；全量反例 RED；ON/OFF 等价 | `未闭合` | `diff/**` |
| IS-3 | 节点/边引用复用；rails 字符串；渲染体计数；结构分阶段 | `未闭合` | `node_edge/**` |
| IS-4 | placement 不重解；cameraV 不变；fit=0；相机不触发 tree commit | `未闭合` | `label_camera/**` |
| IS-5 | confirmed；最小终态先于重树；级联；预终止不冒充 | `未闭合` | `terminal_ui/**` |
| IS-6 | 六档 ≥21；路径记录；V4 指纹；未达 NOT_MET | `未闭合` | `n_slo/**` |
| IS-7 | 无视觉/交互/a11y 回归；OFF 逐字 | `未闭合` | `regression/**` |

> 任一点证据缺失或器械自检不成立 → `当前不可判定`，不得降级为“默认完成”。
> 同一检查点连续 2 次仍不可判定 → 按 rules-5 §2.4 升级请示。

## 三、检查点（三值）

| 检查点 | 判据 | 状态 |
|---|---|---|
| **IS-CP1** | IS-1 + IS-2/3 设计/测试桩完成；对象模型/键/脏集合可审；**IS-P0 无产品码** | `未闭合` |
| **IS-CP1b / V4** | 对象模型冻结 + N 档位 + SLO 阈值 + 路径 + 采样数；GN-004 + 人类 `[V]`；**未过不得进入 IS-P1 产品码** | `未闭合` |
| **IS-CP2** | IS-4/5 产品码完成；FC-IS-4/5 首版证据；非终止状态更新仍过 R1–R10 | `未闭合` |
| **IS-CP3** | IS-6/7 完成；FC-IS-6/7 证据；IS 可进 INT | `未闭合` |

## 四、逐叶验收清单（执行时逐项勾）

### IS-1 对象模型

- [ ] 七类对象 + Stats 的 key/身份/字段/版本/owner/生命周期表齐（FC-IS-1.a）
- [ ] `structuralKeyOf` 只含 root/order/parent/children/depth；不混 state/display（1.b）
- [ ] `stateKeyOf` 只作快速拒绝；叠加 `nodeValueEqual/clusterTreeValueEqual` 安全网（1.b）
- [ ] `labelPlacementKeyOf` 不含 `node.state`；含相机/viewport/成员/选中/points/overlay/名称（1.b）
- [ ] `cameraV/selectionV/terminalV/statsKey` 触发条件明确（1.b）
- [ ] 独立提交矩阵覆盖七类对象；结构变更不可伪装状态-only（1.c）
- [ ] 状态-only 传播表逐对象给出“变化/复用”字段（1.d）
- [ ] 单测：同输入同输出、异常输入不抛、无跨会话复用（1.e）
- [ ] 红先证：错误键（如把 state 混入 structuralKey）必须 RED（1.e）

### IS-2 增量 VM

- [ ] `IsDelta` 归一字段齐：kind/id/fieldMask/sourceSeq/confirmed（2.a）
- [ ] 分类确定性：固定 delta → 固定脏集合；stale seq 丢弃（2.a）
- [ ] 同 tick 批处理；不跨可见步合并；终止不等待（2.b）
- [ ] P0/P1/P2/P3 预算表；超预算只延后不丢（2.c）
- [ ] R1 `structuralKey` 不变（2.d）
- [ ] R2 新建节点对象数 ≤ 脏节点 + 1（2.d）
- [ ] R3 layout 引用不变（2.d）
- [ ] R4 iso/points 引用不变（2.d）
- [ ] R5 railGeometry 引用不变、`d` 逐字（2.d）
- [ ] R6 labelPlacementKey 不变；未受影响 label props 相等（2.d）
- [ ] R7 cameraV 不变、fit=0、applyCamera=0（2.d）
- [ ] R8 commit touched ⊆ 脏 ∪ 祖先 stats；DOM mutation 有界（2.d）
- [ ] R9 IsoNode 渲染体计数 ≤ 脏 + chrome（2.d）
- [ ] R10 非终止状态更新无 terminal 参与（2.d）
- [ ] ON/OFF 同事件序列最终 VM/DOM 等价（2.e）
- [ ] 全量重建反例 RED（2.e）
- [ ] 非终止状态更新（running→completed）复跑 R1–R10 通过（2.f）

### IS-3 节点/边

- [ ] 未变化节点对象引用复用计数 = 未脏节点数（3.a）
- [ ] 未变化 railGeometry 引用复用；`d` 字符串逐字（3.b）
- [ ] 状态-only 只改 `data-*`/class/bucket；无 path/transform 变更（3.c）
- [ ] 结构变更只在 `structuralKey` 变化时 layout/iso；状态-only 不进入（3.d）
- [ ] 节点渲染体计数 ≤ 脏节点 + 可见 chrome（3.e）
- [ ] 无全量 `iso.nodes.map` 重建证据（3.f）
- [ ] 边端点跟随绘制尺寸；换根不复用旧树对象（3.b）
- [ ] 新增/删除/reparen 时边/标签/选中引用清理（3.d）

### IS-4 标签/相机

- [ ] placement key 不含 `node.state`（4.a）
- [ ] 状态-only：placement reused=true；重解数=0（4.b）
- [ ] cameraV 只在结构 bounds/fit/resize/focus/user 变化时递增（4.c）
- [ ] 状态-only：fit 调用=0；applyCamera=0（4.d）
- [ ] 相机变更：节点子树渲染体=0；世界 transform+label 坐标同帧（4.e）
- [ ] per-label 值比较 bail 计数可复算（4.f）
- [ ] 标签预算/避让/leader/`data-follow-*` parity（4.f + FC-IS-7.d）
- [ ] hover 保持/退出卡无闪烁；reduced 关闭动效（4.f）

### IS-5 最小终态

- [ ] 只接受 confirmed `TerminalView`；无乐观终止（5.a）
- [ ] `t_terminal_commit < t_retree_commit`（5.b）
- [ ] 目标 DOM flip 早于 layout commit（5.b）
- [ ] 级联：目标 → 祖先 stats → 后代；逐节点最小反馈（5.c）
- [ ] `preTerminationOverlay` entry 不满足本判据（5.d）
- [ ] 最小终态不触发全量 label 重解/fit（5.e）
- [ ] 顺序断言脚本可复算（5.f）
- [ ] 终止后选中/详情卡仍可读终态；无 post-terminal（5.a）

### IS-6 N SLO

- [ ] N=10/20/50/100/160/200 六档设计在案（6.a）
- [ ] 每档 ≥21 有效样本，或显式 `当前不可判定`（6.a）
- [ ] 实际路径记录：iso/fallback/window（6.b）
- [ ] FPS/long task/D_commit/label/camera/terminal 六类齐全（6.c）
- [ ] V4 阈值指纹（SHA256）在案（6.d）
- [ ] 未达写 `NOT_MET`；不改判据/采样/路径（6.e）
- [ ] 大 N 决策：保持 iso → 预算/裁剪 → 窗口/分层 → WebGL 评估（6.f）
- [ ] 200 档必须 fallback；不静默丢节点（6.b/6.f）
- [ ] 不把 fallback 数据冒充 iso；不混算（6.b）

### IS-7 回归

- [ ] DOM 锚点 parity：`data-cluster-*`/`data-label-*`/`data-camera-*`（7.a）
- [ ] 键盘/焦点/aria 可达；Esc/关闭/选择（7.b）
- [ ] hover/选中/终止/回放/归档/治理 dock（7.c）
- [ ] 标签预算/避让/leader/`data-follow-error`（7.d）
- [ ] reduced-motion：动画关闭（7.e）
- [ ] 视觉基线：截图/结构 diff 无未解释变化（7.f）
- [ ] master OFF：旧路径逐字；无残留开关副作用（7.a–f）
- [ ] 无删功能换性能（7.c）

## 五、红先证矩阵（新增/修改判据必须先证能红）

| # | 判据 | RED（反事实，期望 AssertionError） | GREEN（正向） | 复算 |
|---|---|---|---|---|
| RF-1 | structuralKey 不含 state | 故意把 state 混入键 → 状态变化仍相等（应失败） | 状态-only 键相等 | 纯函数 |
| RF-2 | 状态-only 不重建全 VM | 断言“新建节点数 = N”（应失败） | 新建 ≤ 脏+1 | 对象身份集合 |
| RF-3 | layout 不重算 | 断言 `prev.layout !== next.layout`（应失败） | `===` | 引用 |
| RF-4 | iso/points 不重算 | 断言 points 新 Map（应失败） | 引用相同 | 引用 |
| RF-5 | rails 几何不重建 | 断言 `d` 变化（应失败） | 逐字相同 | 字符串 |
| RF-6 | placement 不重解 | 断言 reused=false（应失败） | reused=true | 缓存 |
| RF-7 | 相机不被 tick 重置 | 断言 cameraV 递增（应失败） | 不变；fit=0 | 计数 |
| RF-8 | 最小终态先于重树 | 断言 `t_retree < t_terminal`（应失败） | 终态早 | marks |
| RF-9 | 预终止不冒充终态 | 用 overlay entry 断言 terminated（应失败） | 仍非终态 | store |
| RF-10 | 非终止也走增量 | 只让终止过 R1–R10（应失败） | 状态更新也过 | 复跑 |
| RF-11 | 大 N 路径 | 把 fallback 当 iso（应失败） | 路径记录一致 | DOM 属性 |
| RF-12 | 无功能删减 | 假设 label 数少于基线（应失败） | parity | DOM/计数 |

> 两跑制：RED 必须 `AssertionError`；GREEN 必须通过；两者同时成立才算判据非恒真。红先证记录为案卷必填项。

## 六、F40 证据契约与器械自检

- 唯一入口：`test_reports/_harness/test_entry_adapter.py`；禁止直跑 vitest/playwright/探针产生闭合证据。
- 每 case 九件套：`result.json` / `time_wall.json` / `preflight.json` / `cmd.json` / `stdout.log` / `stderr.log` / `progress.txt` / `resources.json` / `orphans.json`；缺一不得 PASS。
- 六值状态：`PASS / FAIL / BLOCKED / UNDECIDABLE / STALL / TIMEOUT`；超时不得写空/False。
- 代码级墙：case ≤120s / whole ≤300s / step ≤30s / stall ≤30s；>120s 审批，>300s 人类审批，>5min 人类该轮显式授权。
- 资源门：avail ≥6144MB；本进程 RSS ≤1GB（重载运行器按审批例外）；finally 精确清理。
- 器械自检：reload（timeOrigin/nav_type）、DOM（锚点命中>0）、注入（核侧可检索）、进程/端口（PID/owner 一致，IPv4/IPv6 去重）。
- 自检不成立 → `UNDECIDABLE`；不得报产品红/绿。
- 真实 provider 模型 ID 固定 `deepseek-flash`；密钥只读、不落盘。

## 七、N 扫描设计矩阵

| N | 路径 | 样本 | idle FPS | burst long task | D_commit | label | camera | terminal |
|---|---|---|---|---|---|---|---|---|
| 10 | iso | ≥21 | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| 20 | iso | ≥21 | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| 50 | iso | ≥21 | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| 100 | iso | ≥21 | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| 160 | iso 边界 | ≥21 | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| 200 | fallback 24 行 | ≥21 | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |

每档必记：

- `data-cluster-iso`（true/false/fallback-large/empty）；
- `data-cluster-window-count` / `data-cluster-window-total` / `data-cluster-omitted`；
- `__eureka_is_force_path` 是否使用（测试强制必须标注，不能冒充真实 n）；
- 环境：offset、端口、核/桥、avail、RSS；
- 结果：p50/p95/max；异常样本单列，不得过滤；未达 `NOT_MET`。

## 八、回归矩阵

| 面 | 必测 | 判据 |
|---|---|---|
| DOM 锚点 | `data-cluster-*`、`data-label-*`、`data-camera-*`、`data-hover-card`、`data-review-drawer` | ON/OFF parity；无静默删除 |
| 键盘/焦点 | Tab/Esc/Enter/方向；焦点可见 | 可达、不跳 |
| 选中/hover | 点击选中、hover 链、标签 hover 保持、卡片 | 无闪烁；详情正确 |
| 终止 | 确认、预终止 overlay、最小终态、级联、详情卡终态 | F6；顺序；无 post-terminal |
| 回放/归档 | 打开/退出回放；归档 tab；历史快照只读 | 不误用 live VM |
| 标签 | 预算 cap、避让、leader、forced、overflow | 数值/属性 parity |
| 动效 | growth/breath/flow；reduced-motion | reduced 关闭；不阻塞交互 |
| 相机 | fit/focus/pan/zoom/resize；状态-only 不 fit | cameraV/fit 计数 |
| 可访问性 | aria/role/tooltip/键盘 | 无回归 |

## 九、重开 / 停手条件

| 触发 | 动作 |
|---|---|
| MB N 扫描推翻假设 | 重评 N 目标/底座；回 IS 场景 P0 |
| BP 接口变更 | 重开 IS-5；原生部分标 `当前不可判定` |
| 对象模型与 BP 冲突 | 停手；闸门包给 F701-a-PL/人类 |
| 视觉/交互/可访问性回归 | 回退 IS 场景 P0；不得以“新更好”跳过 |
| 大 N SLO 不达标 | 按 §7.5 分层/窗口/底座；不直接 WebGL |
| SLO 与 feature parity 冲突 | 停手呈裁；不得删功能 |
| 连续 2 检查点不可判定 | 升级请示 |
| 共享核/桥/dev 资源冲突 | §4.15 协同；不单方重启 |
| 写面未授权 / cherry 未授权 | 停手；不得先写后补 |
| R14 被要求塞入 | 拒绝；R14 归 FC6/TAIL |

## 十、人类汇报模板（IS 完成后）

```markdown
# F701-a-IS 汇报（不宣称全局闭合）

## 1. 改动摘要
- 文件 / 开关默认 / 路径（iso/fallback）/ cherry 授权编号

## 2. 判据状态
| 判据 | 状态 | 证据 |
|---|---|---|
| FC-IS-1 | PASS/FAIL/BLOCKED/UNDECIDABLE | ... |
| ... | ... | ... |

## 3. N 表
| N | 路径 | 样本 | FPS p50/p95 | long task | D_commit p95 | label p50 | camera | terminal p50 |
|---|---|---|---|---|---|---|---|---|
| 10 | iso | ... | ... | ... | ... | ... | fit=0 | ... |
| ... | ... | ... | ... | ... | ... | ... | ... | ... |

## 4. 关键模型/算法
- 对象/版本/脏集合/批处理/预算/最小终态
- 与基线差异

## 5. 回归
- 视觉/交互/a11y；ON/OFF parity；OFF 回退

## 6. 未证明项
- `未证明` / `当前不可判定` + 原因

## 7. 残余风险
- 大 N / 慢模式 / paint / fallback / 授权 / 共享资源

## 8. 回退
- master OFF；子开关；数据/证据保留

## 9. 边界
- IS 子支线状态 ≠ F701-a 全局闭合；R14 未跑；下一步 INT/TAIL
```

**标记纪律**：

- 无证据 = `未证明`；证据缺口 = `当前不可判定`；证据相反 = `FAIL`/`NOT_MET`。
- 只有“前置 PASS + 器械自检 PASS + 逐环判据满足”才 `PASS`。
- 禁止“基本通过/应该可以/代码已写/单测绿”替代对象级增量证据。
- 未经 GN-004 不得自批闭合；未经 V4 不得写 SLO 通过/失败。

## 十一、交接（三段）

- **(1) 工程过程**：已建主/子判据映射、检查点、逐叶验收、红先证、F40、N 矩阵、回归、停手、汇报模板。
- **(2) 交接状态**：IS 证据面 `未闭合（草案）`；V4 未冻结；IS-P0 未启动。
- **(3) 最终结果**：本文件与 `spec.md`/`tasks.md` 构成 IS 三件；未闭合项 = V4/CP1b、模型冻结、实现、N SLO、回归、R14（外部）；不得宣称闭合。
