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

## 十二、IS-P0 证据索引（append-only；2026-11-15，IS lead）

> **s0401 闸门**：路径归类 = `工程交接锚点`（`.eureka/specs/**` 白名单 + PL 授权第二落点）；动作 = append-only；格式 = 既有结构 + 三段交接；判定 = **ALLOWED（轻量）**。
> **纪律**：本节的 `PASS` 仅指 **P0 交付物齐全 + 桩级两跑制通过**；**不得**据此判 `FC-IS-1..5` PASS，也不得写「增量已证明」。

### 12.1 产物 → 证据映射

| 工作包 | 产物 | 证据（可复算） | 状态 |
|---|---|---|---|
| IS-1 | `model/object_model.md`、`model/keys_spec.md` | 表项逐条核对；`model/criteria.md` M-1..M-13 | 桩级 PASS / 未冻结 |
| IS-1 | `src/__tests__/isObjectModel.test.ts`（桩） | `runs/20261115_is_p0_stub_r3/vitest_isObjectModel.test_{green,red}.json` | GREEN 14/14；RED 命中 6 |
| IS-2 | `diff/delta_design.md` | `criteria` 内 R1–R10 表 + 反例；`isDelta.test.ts` | 设计 + 桩 |
| IS-2 | `src/__tests__/isDelta.test.ts`（桩） | `runs/.../vitest_isDelta.test_{green,red}.json` | GREEN 13/13；RED 命中 7 |
| IS-3 | `node_edge/design.md` + `isNodeEdge.test.ts` | `runs/.../vitest_isNodeEdge.test_{green,red}.json` | GREEN 6/6；RED 命中 2 |
| IS-4 | `label_camera/design.md` + `isLabelCamera.test.ts` | `runs/.../vitest_isLabelCamera.test_{green,red}.json` | GREEN 6/6；RED 命中 2 |
| IS-5 | `terminal_ui/design.md` + `isTerminalFirst.test.ts` | `runs/.../vitest_isTerminalFirst.test_{green,red}.json` | GREEN 6/6；RED 命中 2 |
| 基线 | `baseline/terminal_facts_baseline.md` | 只读 `test_reports/f34/r13_5c/analysis/summary_r135c.json` 字段 | 只读登记 |
| V4 | `v4/v4_decision_materials.md` | 5 个编号选择题 + 候选阈值（`judgement=pending`） | 待裁决 |

### 12.2 F40 执行与器械自检（最终证据）

| 项 | 值 |
|---|---|
| 唯一入口 | `test_reports/_harness/test_entry_adapter.py` |
| `run_id` | `20261115T075127Z_12452` |
| 结果 | `PASS`（`exit_code=0`；counts PASS=1） |
| 墙 | `case=120s / whole=120s / step=30s / stall=30s`；实际 `total_wall=17.502s` |
| 资源 | 峰值 RSS `223.2MB`（< 1024MB）；`avail` 门通过；无 orphan |
| 九件套 | `runs/20261115_is_p0_stub_r3/f40/is_p0_stub/{result,time_wall,preflight,cmd,stdout,stderr,progress,resources,orphans}` 齐 |
| 器械自检 | 用例数 13/13/6/6/6（非空跑）；`IS_IMPL` 翻转改变结果（开关生效）；`wall_actual≈1.7s`（非 0） |
| 类型 | module12 `tsc --noEmit` 经 Python→node，`rc=0` |
| 改前证据 | `runs/20261115_is_p0_stub/`（`run_id=20261115T073540Z_28940`）保留，**不作最终证据** |
| 独立审阅 V1 | `model/independent_audit_V1.md`；`task_id=ses_e21daa43dffeWN0ZPVy5P30qrh`；结论 `有阻断`；H（去重根因 3 条）已修（D-7/A-1/B-1/B-3），RED 覆盖度降级为残余 |
| 独立审阅 V2 | `diff/independent_audit_V2.md`；`task_id=ses_e21da8998ffe7A4SohYaFnIxmY`；结论 `有阻断`；H-1（证据指针）已修，M-2/M-8 已修/降级 |

### 12.3 判据状态（不得越级）

| 判据 | 当前三值 | 说明 |
|---|---|---|
| FC-IS-1.a/b/c/d | `未闭合` | 表/键/提交矩阵/传播表齐；**未冻结**（V4） |
| FC-IS-1.e | `未闭合` | 桩级红先证成立；**不等于**产品验收 |
| FC-IS-2.a–f | `未闭合` | 设计 + 桩；产品态 `未证明` |
| FC-IS-3.a–f / FC-IS-4.a–f / FC-IS-5.a–f | `未闭合` | 设计 + 桩；native/真实测量 `当前不可判定` |
| FC-IS-6 | `当前不可判定` | 未启动；V4 阈值未冻结 |
| FC-IS-7 | `未闭合` | 未启动 |

### 12.4 红先证记录（本案必填项）

| 反例 | 判据 | RED 实测 | GREEN 实测 |
|---|---|---|---|
| `M-2` | structuralKey 不含 state | 命中（AssertionError） | 通过 |
| `M-5` | placement 键不含 state | 命中 | 通过 |
| `M-7` | 分隔符不碰撞 | 命中 | 通过 |
| `M-8` | 数值规范化 | 命中 | 通过 |
| `M-9` | cameraV 同值不递增 | 命中 | 通过 |
| `M-10` | terminalV 仅 confirmed 且幂等 | 命中 | 通过 |
| `RF-R2..R7` + `RF-B3` | 对象复用 / layout / iso / rails / placement / camera / 批处理 | 命中 | 通过 |
| `RF-N1/N2` | 节点复用 / rails 几何 | 命中 | 通过 |
| `RF-L1/L2` | placement 不含 state / 状态-only 不 fit | 命中 | 通过 |
| `RF-T1/T2` | 只接受 confirmed / 终态先于重树 | 命中 | 通过 |

> **两跑制成立**：同一断言在 `IS_IMPL=bad` 下红、在 `good` 下绿 ⇒ 判据非恒真。

### 12.5 未证明 / 当前不可判定（随报告携带）

- 产品态对象级增量、状态-only 不重建全 VM：`未证明`。
- 终止最小终态先于重树（真实链路）：`当前不可判定`（BP `TerminalView` 未到）。
- N SLO：`当前不可判定`（V4 未冻结）。
- 全链分段收益：`未证明`（无测量）。
- 结构分片 / WebGL：`未启动` / 超出 IS-P1。
- R14：`未跑`（F34 归属）。

### 12.6 变更区（append-only）

> v1（2026-11-15，IS lead，W1/IS-P0）：新增 §十二 IS-P0 证据索引（产物映射、F40 执行、判据三值、红先证、未证明项）。**未改** 既有 §一–§十一 判据与语义。

## 十三、IS-P1 视图层证据索引（append-only；2026-11-15）

> **s0401 闸门**：`.eureka/specs/**`（工程交接锚点/白名单 + PL 授权第二落点）；append-only；判定 **ALLOWED（轻量）**。
> **口径**：本节 `已实测` 指「真实插桩计数 + 消融式红先证（旧路径必红）」；**不等于** SLO/收益/浏览器证据。

### 13.1 交付物 → 证据

| 工作包 | 交付物（产品） | 证据（可复算） | 状态 |
|---|---|---|---|
| IS-3 | `ClusterTreeCanvas`（类/属性增量 + rails 缓存门控）、`ClusterTreeIso`（iso/points 缓存门控）、`structureState` 探针 | `runs/20261115_is_p1_view_r4/`（`run_id=20261115T101228Z_14028`）；`view_probe/r1r10_good.json` | `未闭合`（jsdom 实测；真实渲染计数/结构分片未证） |
| IS-4 | `LabelLayer`（placement/per-label 门控）、`ClusterTreeCanvas`（camera 门控） | 同上 + `view_probe/README.md` §2 | `未闭合`（真实浏览器重解数未测） |
| IS-5 | `ClusterTreeCanvas.terminalFacts`（confirmed+verified+kernel 才接受）+ 时序标记 | 同上 + `T-6` 冻结规则断言 | `未闭合`（native 未接、级联未实现、HUD 祖先 stats 未覆盖） |
| IS-7 | `isRegression.test.tsx`（OFF/ON parity） | 同上 + 全量回归 `runs/20261115_is_p1_regression_r5/` | `未闭合`（结构 parity 通过；截图/键盘/aria 细项待补） |
| 开关/回退 | `__eureka_is_incremental`（默认 OFF）、`__eureka_is_terminal_priority`、`__eureka_is_probe` | `isRegression` RF-G0 + G1 | OFF 逐字（DOM parity 通过） |

### 13.2 R1–R10 在真实实现上的实测（摘要）

| # | 值 | 状态 |
|---|---|---|
| R1 | `structuralKeyEqual=true` | 已实测 |
| R2 / R3 | — | `not-applicable-at-view-layer`（host / 上游责任；域层覆盖） |
| R4 | `isoRefReused=true`、`pointsRefReused=true`、`rebuildDelta=0` | 已实测 |
| R5 | `railRebuildDelta=0`、`railTextEqual=true` | 已实测 |
| R6 | `labelSolveDelta=0`、`labelReuseDelta=1`；非空集合复用（L-6） | 已实测 |
| R7 | `cameraApplyDelta=0`、`fitDelta=0` | 已实测 |
| R8 | `changedNodeAttrs=1`；`domMutations=null` | **部分**（DOM mutation 上界 `未证明`） |
| R9 | `isoNodeRenderDelta=1` | 已实测 |
| R10 | — | `not-applicable-at-view-layer`（domain 有 `R10:terminal-in-state-only`） |

### 13.3 红先证登记（含 GREEN-only，防伪红）

| 判据 | RED | 备注 |
|---|---|---|
| RF-N1/N2/N3 | ✅ | 旧路径必红（全量重绘 / 重拼 rails / 重算 iso） |
| RF-N4 | ✅（归因限定） | 红来自同案「状态-only 不重建」；「结构变更必重建」半段 GREEN-only |
| RF-L1 / RF-L3 | ✅ | 旧路径重解 / 相机变更全量重绘 |
| RF-L2 | ⚪ GREEN-only | 旧路径 fit 受 deps 门控，BAD 不 refit ⇒ 无反事实（已登记） |
| RF-T1 / RF-T2 | ✅ | 通道关闭 ⇒ 无终态 / 无标记 |
| RF-G0 | ✅ | OFF 无 `data-is-incremental` |
| G1 parity | ⚪ GREEN-only | 以「换状态后快照必不同」反事实验证比较非恒真 |

### 13.4 F40 执行

| case | run_id | 结果 | 墙 | 峰值 RSS |
|---|---|---|---|---|
| `is_p1_domain`（域 6 文件） | `20261115T100028Z_10360` | PASS（25.075s） | 120/120/30/30 | ≤ 交互峰值 |
| `is_p1_view`（视图 4 文件） | `20261115T101228Z_14028` | PASS（37.571s） | 120/120/30/30 | ≤779.5MB |
| `is_p1_regression`（全量分片） | `20261115T101309Z_3488` | PASS（56.235s；47 files / 470 tests / 0 failed） | 120/120/30/30 | ≤940.9MB |

九件套：各 `.../f40/<case-id>/` 齐；无 orphan；`tsc --noEmit` rc=0。

### 13.5 GN-004 独立复核（不自批）

| 项 | 值 |
|---|---|
| task_id | `ses_e21552e00ffeNF5rwxHEV0D6G3` |
| 结论 | **警示放行**（CAUTION-PASS）；HARD 0 / SOFT 8 / INFO 6 |
| 报告 | `test_reports/f701a/is/gn004/gn004_is_p1_view_review.md` |
| SOFT 处置 | S-02 标签空真 → 新增 `L-6`（非空集合复用）；S-05 接受面 → 收紧为 `confirmed+verified+kernel` + `T-6`；S-03/S-04 登记缺口 → `view_probe/README.md §2` 明列 GREEN-only 与 RF-N4 归因限定；S-08 写面文档 → `cp1b/write_surface_registration.md §5` |
| 未处置 | IS-5 级联（TX scope/cascade）未实现；`terminalFacts` 无生产调用方；未做二次 GN-004 复审（HARD 0；变更点已在 §13.5 列出） |

### 13.6 判据三值

| 判据 | 三值 | 说明 |
|---|---|---|
| FC-IS-3.a–f | `未闭合` | 引用复用/rails/门控/渲染计数已实测；R8 DOM 上界与真实 Profiler `未证明` |
| FC-IS-4.a–f | `未闭合` | placement 分离/计数/相机门控已实测；真实浏览器重解数 `当前不可判定` |
| FC-IS-5.a–f | `未闭合` | 机制与顺序断言通过（旧 facts 形状）；native `当前不可判定`；级联未实现 |
| FC-IS-7.a–f | `未闭合` | OFF/ON 结构 parity + 全量回归绿；截图/键盘/aria 细项未覆盖 |
| FC-IS-6 | `当前不可判定` | N/SLO 未跑 |

### 13.7 残余（随报告携带）

- N/SLO 未测、无 live ⇒ 状态-only 收益 `未证明`（不得写「增量已证明」）。
- native 终止未接（BP 未就绪）⇒ IS-5 真实链路 `当前不可判定`；级联未实现。
- 祖先 stats（HUD）不在 Canvas ⇒ IS-5 最小终态**未覆盖 HUD**。
- R8 `domMutations` 未观测；R2/R3 在视图层 N/A。
- GN-004 SOFT 处置后未做二次复审。

### 13.8 变更区（append-only）

> v1（2026-11-15，IS lead，W1/IS-P1）：新增 §十三 IS-1 视图层证据索引（交付物/实测/红先证登记/F40/GN-004/三值/残余）。**未改** §一–§十二。

## 十四、R8 器械补齐 + IS-6 live（append-only；2026-11-15）

### 14.1 R8（DOM mutation 计数）：`已证明（测试窗口）`

| 项 | 值 |
|---|---|
| 器械 | 测试侧 `MutationObserver`（`{subtree, childList, attributes, characterData}`），**只读**，不进生产 |
| 用例 | `isNodeEdgeIncremental.test.tsx` → `RF-R8 DOM mutation 计数在界` |
| 实测 | `records.length > 0`（观测发生）；`data-cluster-state` 变更数 = **1**；受影响节点集 = `['child_a']`；总记录 ≤ **12** |
| 红先证（器械，非产品） | 同值重渲染 ⇒ `0` 条；`expect(0).toBeGreaterThan(0)` **必须抛 AssertionError**（已验证抛） |
| 局限（诚实） | React 按值 diff ⇒ **全量重建也不会产生大量 DOM mutation**；因此「全量重建必超上界」的反事实**不成立**，该反事实由 **render 计数**（RF-N1/R9）承担 |
| 状态 | `已证明（测试窗口）`；真实浏览器 DOM mutation 仍 `未证明`（需 IS-6 装置） |

### 14.2 IS-6 live N/SLO：`当前不可判定`（装置与前置双重阻断）

| 项 | 判定 | 证据 |
|---|---|---|
| N=10/20/50 实测（≥21 样本） | `undecidable(device_rejected_cross_instance_write)` | 唯一现成装置 `mb/n_scan/live/seed_sessions.py` **硬编码写 dev-52 DB**（8430→10），已拒绝并还原 |
| N=100/160/200 | `undecidable(rendered_capped_at_65)` | 参照实测 rendered=65（`MAX_SUBTREE_NODES=64` + root）；`path=true` |
| FPS 阈值比较 | `undecidable(display_refresh_coupling)` | 参照 110.5–118.8 Hz（非 60Hz 假设） |
| 状态-only R1–R10（live） | `undecidable(no_state_only_injection_surface)` | 装置样本自报 `state_only_injection=unavailable` |
| 终止最小终态（live） | `undecidable(no_confirmed_terminal)` | 共享桥未暴露已确认 terminal |
| dev-53 | boot PASS（23.9s）→ **CDP/API HTTP 超时（TCP 假就绪）** → cleanup PASS | `n_slo/dev/dev53_boot.json`；`n_slo/IS6_STATUS.md §6` |

**事故登记（已处置）**：MB 装置对 dev-53 调用时写入 dev-52 私有 DB；**已从装置自带 backup 还原**（sha256 `6b9d96…`，sessions 8430 复原）；共享 4096/8770/23333 owner 未变；**未修改 MB 装置文件**（缺陷交 PL/MB 授权后再修）。

### 14.3 判据三值（更新）

| 判据 | 三值 | 说明 |
|---|---|---|
| FC-IS-3.a–f | `未闭合` | R8 观测面补齐；R4/R5/R6/R7/R9 已实测（jsdom） |
| FC-IS-4.a–f | `未闭合` | 同前 |
| FC-IS-5.a–f | `未闭合` | native `当前不可判定` |
| FC-IS-6.a–f | `当前不可判定` | 见 14.2；**不得**写通过/失败 |
| FC-IS-7.a–f | `未闭合` | parity/回归绿；截图等未覆盖 |

### 14.5 GN-004 复审（轻量；不自批）

| 项 | 值 |
|---|---|
| task_id | `ses_e211d8ef3ffeX1ezrxJROmVS8s` |
| 结论 | **警示放行**（CAUTION-PASS）；HARD 0 / SOFT 3 / INFO 6 |
| 报告 | `test_reports/f701a/is/gn004/gn004_is6_r8_review.md` |
| SOFT 处置 | S-01：CDP 表述改判为「dry-run `wall_exceeded`（已落盘）为主因；单次 HTTP 超时未留痕 → `当前不可判定`」；S-02：`OFFSET_REGISTRY.md` 追加 **CORRECTION** 行（实际端口 5226/9386/23386 / 证据 `n_slo/dev/cleanup_52.json` / boot 日志字段沿用模板） |

> GN-004 独立复核确认：R8 器械只读且三项断言齐；IS-6 无误报「达标/N=200 已测」；dev-52 DB 已 bit-exact 还原（当前 sha == backup sha，8430 行）；MB 装置文件 mtime 早于本轮（未改）；共享面 owner 不变。

### 14.6 变更区（append-only）

> v1（2026-11-15，IS lead）：新增 §十四（R8 器械补齐 + IS-6 判定 + 装置事故登记 + 三值）。**未改** §一–§十三。

## 十五、IS-6 第二轮（offset 56）：`BLOCKED(instance_frozen_high_cpu)`（append-only；2026-11-15）

| 项 | 值 |
|---|---|
| 装置合规 | **已解除**：seed `--own-offset` 硬门 + `--runtime-ports` 三源校验（`resolve_targets`）；本叶只读复用 MB 原语，另写 `n_slo/live/run_is6_live.py` |
| dev-56 | boot **PASS**（23.8s）；20:04:56 CDP `/json/version` **200**、API `/` **200** |
| 冻结 | 20:06:24 日志止于 **10 条 `Kernel mirror session registered`**；随后 HTTP 15s 超时（TCP 仍 LISTEN）；`electron.exe 14836` **CPU 95.3% / RSS 707MB** |
| 样本 | **0 个有效样本**（不过门不采样） |
| 判定 | IS-6 = **`BLOCKED(instance_frozen_high_cpu)`**；N/SLO/探针全部 `undecidable`（理由见 `n_slo/IS6_STATUS_v3.md §2`） |
| P0 信号 | CPU 100% 持续 = §4.16 规则 7；假设 H1–H4 **未定因**，**不得**判产品红/绿 |
| 清理 | 5229/9389/23389 全 closed；14836 已退出；shared `4096/8770/23333` owner 不变；registry `RELEASED` |
| 证据 | `n_slo/IS6_STATUS_v3.md`、`n_slo/live/_smoke.json`（preflight）、`n_slo/dev/dev56_stdout.log` |

> **下一步（待 PL）**：先分诊冻结根因（H1–H4）；再以 `live/run_is6_live.py` 跑 3 档 × ON/OFF × 21 样本 + 3 封顶 case。live 探针计数需产品侧一行 `globalThis` 镜像（本叶禁改，待授权）。

### 15.1 变更区（append-only）

> v1（2026-11-15，IS lead）：新增 §十五（IS-6 第二轮：装置合规化、dev-56 冻结、0 样本、P0 信号、清理）。**未改** §一–§十四。

## 十六、N 口径裁决 + 采集界语义化（append-only；2026-11-15）

### 16.1 裁决落账

| 项 | 落点 |
|---|---|
| 人类 N 口径裁决 1–4（解锁 / 基线 160 / 160 语义 / FPS 帧时间） | `test_reports/f701a/is/v4/v4_record.md §8` |
| V4 r2 冻结（`n_levels=[10,20,50,100,160]`、`samples=21`、`out_of_scope=[200]`、FPS 帧时间口径、`path_policy` 注明 baseline） | `v4/v4_freeze.json`（r1 备份 = `v4_freeze_r1_backup.json`，旧文件不删） |
| 64 来源语义（非产品上限） | 符号 `DEFAULT_SUBTREE_COLLECT_LIMIT`（`MAX_SUBTREE_NODES` = deprecated 别名；**行号会漂移，以符号为准**）+ `20261006_模块0_F19R4嵌套呈现三缺口.md` R4b-1 + 2026-10-21 GN-004 |

### 16.2 代码（仅授权文件）

- `cherry-studio-v1.9/.../hooks/agents/useChildSessions.ts`：`DEFAULT_SUBTREE_COLLECT_LIMIT=256`（≥160；`resolveSubtreeCollectLimit()` 单点读取 + `globalThis` 覆盖）；`MAX_SUBTREE_NODES` `@deprecated` 且不再截断；BFS 增 `timeBudgetMs` / `truncatedReason` / `nextParents` / `visitedIds`；hook 透出 `truncatedReason`/`nextParents`。
- `.../subagent/__tests__/R3TruncationOrphan.r3.test.ts`：删除「=64」产品语义断言；65 行用例显式 `limit=64`（契约保留）；新增默认界/可配置/160 采集/时间预算/续采；混合 fixture 分页+续采。
- **越界 = 0**：其他 cherry 文件 0、`CodeToolsService.run()` 0、模块12 产品 0、`public/` 0。

### 16.3 证据

| 项 | 值 |
|---|---|
| case | `is_nfix`（renderer-browser） |
| run_id | `20261115T150756Z_21836` |
| 结果 | **PASS**，24/24 tests，4.183s（adapter） |
| 九件套 | `test_reports/f701a/is/n_fix/runs/20261115_nfix_r1/f40/is_nfix/` |
| 红先证 | ①`MAX_SUBTREE_NODES===64` 必 throw；②`truncated=false`（超限）必 throw；③不传 visited 续采重复必 throw —— 三条**实际 PASS** |
| N=160 | 受控 fixture 真实 BFS 采集 160（默认界） |
| N=200 | **未测**（`out_of_scope`） |
| typecheck | cherry web：62 个既有 `TS6307`，本次改动文件 **0 error**（不宣称全仓绿） |

### 16.4 三值 / 残余

- N 修正（采集界语义化 + 160 可达）：`未闭合`（静态证据 PASS；无 live）；
- IS-6：`BLOCKED(p0_unresolved)`（无 live）；
- 残余：UI「加载更多」未接；时间预算 2000ms 未 live 标定；N>160 `out_of_scope`；P0 冻结未定因。

### 16.5 变更区（append-only）

> v1（2026-11-15，IS lead）：新增 §十六（N 裁决落账、采集界语义化、证据、红先证、三值）。**未改** §一–§十五。

## 十七、独立复核 A–D 修（append-only；2026-11-15）

### 17.1 A：V4 r2 清残片（备份 `v4_freeze_r2_pre_cleanup.json`）

| # | before | after |
|---|---|---|
| A1 | `decision_scope` 含 `n-levels-10-20-50-100-160-200` | `n-levels-10-20-50-100-160` + `out-of-scope-200` |
| A2 | `slo[]` 含 `n:"200"`；每行 `fps_p50/fps_p95` | 删 200 行；`frame_time_p95_ms_max=16.7` / `frame_time_p99_ms_max=33.3`；FPS 旧值降 `fps_*_legacy{status:deprecated_diagnostic_only}`；`slo_judgement=pending` |
| A3 | `frozen_at=2026-11-15T09:10:52Z`（r1） | `frozen_at=r2_frozen_at=2026-11-15T15:28:34Z`；新增 `r1_frozen_at`；`revision/supersedes` 保持 |
| A4 | `v4_record.md §1/§4` 旧口径易误读 | 两节顶部标「历史（r1）」，现行 = §8/§8.1 + `v4_freeze.json r2`；新增 §9「r2 清理」 |

### 17.2 B/C 代码（仅授权文件）

- **B**：新增 `withQueryTimeout(promise, remainingMs)`（`Promise.race` + 清理 timer，不 reject）；**覆盖单个 `await list()`**；超时 ⇒ `queryTimeouts+1`、`truncatedReason='time_budget'`、当前父入 `deferredParents`（可续采），**不计** seen/omitted/orphans（守恒保持）。行循环每 64 行检查预算（超时记 deferred 父）。
- **C**：`resumeParents` **去重（Set）+ 上限 ≤ max(1,limit) + 稳定输入序**；`nextParents` 仍 `Set` 去重。

### 17.3 证据 / 红先证

| 项 | 值 |
|---|---|
| Node 探针（B/C 纯函数） | `run_id` 见 `n_fix/runs/debug_node2`；**PASS**（`-t "N 修正 B/C"`：2/2；文件收集 26） |
| 浏览器（全文件） | `run_id=20261115T152746Z_24580` → **`BLOCKED(resource_rss_high)`**（未重试、未降墙；与独立复核环境一致） |
| 上一轮浏览器基线 | `20261115T150756Z_21836` PASS 24/24（B/C 加入前；仅作历史对照，不替代本轮） |
| RED ① | `expect(() => expect(r.queryTimeouts).toBe(0)).toThrow()`（悬挂 list 必被预算打断）**PASS** |
| RED ② | `expect(() => expect(calls.length).toBeGreaterThan(3)).toThrow()` + `expect(...).toContain('zzz')`（去重/上限）**PASS** |
| GREEN | `queryTimeouts≥1`、`truncatedReason='time_budget'`、`nextParents` 含 `p-1`、守恒成立；resume 去重后按序 `p-1/a/b` |

### 17.4 D：行号口径

- 代码注释与 `subs/*` 已改为**符号**（`DEFAULT_SUBTREE_COLLECT_LIMIT` / deprecated `MAX_SUBTREE_NODES`），并注明「**行号会漂移，以符号为准**」。
- 独立复核报告与 `n_fix/verify_20261115/report.md` 为**第三方记录**，保留原文不改。

### 17.5 三值 / 残余

- N 修正（A–D 修后）：`未闭合`（Node 证据 PASS；浏览器本轮 `BLOCKED`）。
- IS-6：`BLOCKED(p0_unresolved)`；IS 子支线：`未闭合`。
- 残余：浏览器 24/26 全量证据缺（资源门）；`queryTimeouts` 未在 hook 暴露（仅结果面）；时间预算未 live 标定。

### 17.6 变更区（append-only）

> v1（2026-11-15，IS lead）：新增 §十七（A–D 修 + 证据 + 红先证）。**未改** §一–§十六。

## 十八、复审第二轮（A 阻断 / C 功能 bug / D 残片）修（append-only；2026-11-15）

### 18.1 A：生成器不再降级（采用「重写为 r2 生成逻辑」）

| 项 | before | after |
|---|---|---|
| `make_v4_freeze.py` | r1 逻辑：`decision_scope` 含 200、`SLO` 含 200 + `fps_p50/p95`、`frozen_at=now`、`n_levels` 含 200 | **r2 生成器**：`n_levels=[10,20,50,100,160]`、`out_of_scope=[200]`、SLO 帧时间（p95 16.7 / p99 33.3；旧 FPS = `deprecated_diagnostic_only`）、**固定 `r2_frozen_at`（幂等）**、`r1_frozen_at` 保留 |
| 重跑安全性 | 按文档重跑 ⇒ 覆写回 r1 口径 | 新增 `--check`（`CHECK_PASS r2 (no drift)`）；**幂等实测**：连续两次生成 `v4_freeze.json` sha256 不变（`f029345275d8105d…`） |
| `v4_record.md §2` | `n_levels=[…200]` 未标历史 | 改 `[10,20,50,100,160]` + `out_of_scope=[200]`；补生成/校验命令 + 幂等证据 |

### 18.2 C：`nextParents` 第 `limit+1` 个真实父不再丢

- 修法：`resumeCap = max(1, maxNodes + 1)`（本函数产出的 `nextParents` ≤ 1 deferred + ≤limit 未展开父 ⇒ 一次续采可覆盖）。
- 新用例（`root→{a,b,c}` + `a→a1/b→b1/c→c1`，limit=2）：**多轮续采后 `a1/b1/c1` 全在**、无重复；`nextParents.length ≤ limit+1` 且含 `b`。
- **RED（旧行为）**：以旧 cap=`limit` 切片续采 ⇒ `partial` 不含 `b1`，`expect(() => expect(partial).toContain('b1')).toThrow()` **PASS**。

### 18.3 D + 可选 B

- **D**：`v4_freeze.json.human_decision_20261115.source` 改为**符号口径**（`DEFAULT_SUBTREE_COLLECT_LIMIT`；行号会漂移，以符号为准）；由 r2 生成器保证一致（`--check` 通过）。
- **B（已做）**：hook 返回面新增 `queryTimeouts`（state + applyEmpty 重置 + 接口 + return）；测试断言 `typeof queryTimeouts === 'number'`。

### 18.4 证据

| 项 | 值 |
|---|---|
| Node（B/C/C复审） | `run_id=20261115T153547Z_29284` → **PASS**（`-t "N 修正 B/C"`：3/3；文件收集 27；2.03s） |
| 九件套 | `n_fix/runs/20261115_nfix_node_r3/f40/is_nfix_node/` |
| 浏览器（全文件） | `run_id=20261115T153552Z_14040` → **`BLOCKED(resource_rss_high)`**（未重试、未降墙） |
| V4 校验 | `python make_v4_freeze.py --check` → `CHECK_PASS r2 (no drift)` |

### 18.5 三值 / 残余

- N 修正（复审后）：`未闭合`（Node 证据 PASS；浏览器 `BLOCKED`）。
- IS-6：`BLOCKED(p0_unresolved)`；IS 子支线：`未闭合`。
- 残余：浏览器全量证据缺（资源门）；`queryTimeouts` 未接 UI；时间预算未 live 标定；N=200 `out_of_scope`。

### 18.6 变更区（append-only）

> v1（2026-11-15，IS lead）：新增 §十八（A 生成器 r2 化 / C cap 修复 / D 符号化 / B 透出 + 证据）。**未改** §一–§十七。

## 十九、浏览器验证叶（无 live）证据（append-only；2026-11-16）

### 19.1 浏览器运行（F40 唯一入口）

| 项 | 值 |
|---|---|
| 目标 | `cherry-studio-v1.9/src/renderer/src/services/subagent/__tests__/R3TruncationOrphan.r3.test.ts`（含 N `R3-3 / N 口径` 用例；renderer-browser 原生配置） |
| 命令 | `test_entry_adapter.py --rss-limit-mb 1536 --case-timeout-s 120 --whole-timeout-s 300（approved-overrun）--step-timeout-s 30 --stall-s 30` |
| run_id | `20261115T161935Z_28700` |
| 六值 | **`BLOCKED`**（`resource_rss_high`） |
| 峰值 RSS / avail | child tree **1673.59MB**（>1536）；avail_min **9068.1MB**（≥6144） |
| wall | 9.38s（case）/ 9.652s（total）；`wall_trigger=resource` |
| 清理 | orphans=[]；taskkill 仅本 PID 树 |
| 九件套 | `test_reports/f701a/is/n_fix/browser_20261115/runs/adapter_browser/n_browser_r3file/` |
| 归因 | Chromium browser-mode 启动 RSS 单调爬升，环境/器械侧（D-T3/D-T4）；**不得写成产品红/绿**；未重试/未降墙/未提上限 |

### 19.2 静态 N 事实（file:line）

| # | 事实 | 证据 | 判定 |
|---|---|---|---|
| 1 | N=160 可达（默认界 256） | `R3TruncationOrphan.r3.test.ts:366-377`（`:370` length 160）；`useChildSessions.ts:39` + `:139` | ✅ |
| 2 | N=200 `out_of_scope` | `R3TruncationOrphan.r3.test.ts:430`；`v4/v4_freeze.json:95-96` + `:218` | ✅ |
| 3 | `DEFAULT_SUBTREE_COLLECT_LIMIT=256` 采集安全界、非产品上限 | `useChildSessions.ts:30-38` + `:39` + `:129` | ✅ |
| 4 | `MAX_SUBTREE_NODES` `@deprecated` 不再作截断依据 | `useChildSessions.ts:58-62`；collector 用 `resolveSubtreeCollectLimit()`（`:139/:142`）；全仓无截断读取 | ✅ |
| 5 | 旧 `expect(MAX_SUBTREE_NODES).toBe(64)` 已移除 | `R3TruncationOrphan.r3.test.ts:71` + `:73`（反事实必 throw） | ✅ |

> 与 `note.md §19.3`（:811-819）一致。

### 19.3 自造红先证（RED/GREEN 实际输出）

| # | 判据 | RED | GREEN | 实测 |
|---|---|---|---|---|
| ① | 默认界=64 | `eq(DEFAULT_SUBTREE_COLLECT_LIMIT,64)` 抛 | `===256` | RED true / GREEN true |
| ② | 200 纳入 n_levels | `eq(n_levels.includes(200),true)` 抛 | `out_of_scope` 含 200 且 n_levels 不含 | RED true / GREEN true |
| ③ | 截断静默 truncated=false | `eq(r.truncated,false)`（limit=64、65 行）抛 | `true && reason='limit' && omitted=1 && collected=64` | RED true / GREEN true |

- `run_id=20261115T161929Z_20556` → **`PASS`**（1 case，1.072s；child RSS 160.93MB）。
- 证源：真实 `useChildSessions.ts` sha256 `d272ae8d…`（425 行），仅第 5 行 import specifier 改 stub（diff_lines=[5]）；证据 `browser_20261115/runs/redgreen/{node_probe,provenance}.json`；九件套 `runs/adapter_redgreen/nfact_redgreen/`。

### 19.4 三值 / 边界

- N 修正（浏览器验证叶后）：`未闭合`（浏览器 `BLOCKED`）；`U-23` = **`仍 BLOCKED`**；IS-6 `BLOCKED(p0_unresolved)`；IS 子支线 **`未闭合`**。
- **BLOCKED 不得写 PASS**；未起 live；未改产品/契约/public；未改判据；未重试超墙；RSS 未 >1536；R14 未跑；F701-a 未闭合。

### 19.5 变更区（append-only）

> v1（2026-11-16，N 浏览器验证叶）：新增 §十九（浏览器证据、静态 N 事实、自造红先证、三值/边界）。**未改** §一–§十八。

## 二十、N 浏览器分片验证证据（append-only；2026-11-16）

> **s0401 闸门**：`.eureka/specs/**`（工程交接锚点/白名单 + PL 授权第二落点）；append-only；判定 **ALLOWED（轻量）**。
> **口径**：本节 `BLOCKED` 仅记录资源门事实，**不得**当产品红/绿或 browser 用例结论。

### 20.1 覆盖分母（可复算）

| 项 | 值 | 证据 |
|---|---|---|
| N 符号面（renderer 测试引用） | 12 文件 | `browser_shards_20261116/enumeration.json` |
| 属 `renderer-browser` include（分母） | **10 文件** | 同上（`n_surface_browser`） |
| 不属 browser（jsdom glob 面，排除） | 2 文件（`useChildSessions.e19` / `Sessions.e19`） | 同上 |
| browser include 总条目 | 135 | 同上（`browser_include_count`） |

### 20.2 逐片证据（F40 唯一入口）

| 分片 | 六值 | 峰值 child RSS | wall | 九件套 |
|---|---|---|---|---|
| `s01_r3_whole`（主 N 用例） | **BLOCKED** | 1586.109MB | 7.156s | `runs/batch1/adapter/s01_r3_whole/` |
| `s02_usechildsessions` | **BLOCKED** | 1632.848MB | 7.016s | `runs/batch1/adapter/s02_usechildsessions/` |
| `s03_usedelegatedsessions` | **BLOCKED** | 1643.305MB | 7.359s | `runs/batch1/adapter/s03_usedelegatedsessions/` |
| `s04_sessions_whole` | **BLOCKED** | 1576.398MB | 7.391s | `runs/batch2/adapter/s04_sessions_whole/` |
| `s05_sessions_f18a2` | **BLOCKED** | 1647.539MB | 7.467s | `runs/batch2/adapter/s05_sessions_f18a2/` |
| `s06_sessions_f18a3` | **BLOCKED** | 1555.414MB | 7.070s | `runs/batch2/adapter/s06_sessions_f18a3/` |
| `s07_sessions_f18a5` | **BLOCKED** | 1665.508MB | 7.189s | `runs/batch3/adapter/s07_sessions_f18a5/` |
| `s08_sessions_f21w6` | **BLOCKED** | **1537.484MB（最小）** | 6.777s | `runs/batch3/adapter/s08_sessions_f21w6/` |
| `s09_sessions_f20b3` | **BLOCKED** | 1621.473MB | 7.210s | `runs/batch3/adapter/s09_sessions_f20b3/` |
| `s10_sessions_r14e` | **BLOCKED** | 1555.457MB | 7.402s | `runs/batch3/adapter/s10_sessions_r14e/` |
| `s00/s11/s12/s13`（单用例补充） | **BLOCKED** | 1551.344 / 1680.188 / 1569.090 / 1602.941MB | 6.8–7.3s | `runs/<shard>/adapter/<shard>/` |

- 全片 `wall_trigger=resource`、`orphans=[]`、九件套齐；**均未进入用例执行**（无 vitest 结果 JSON）。
- 聚合：`browser_shards_20261116/coverage_summary.json`。

### 20.3 器械自检（actual run）

| # | 检查 | 实际结果 | 证据 |
|---|---|---|---|
| ① | 资源门能红（`--rss-limit-mb 1`） | **BLOCKED(resource_rss_high)** | `selfcheck/sc_resource_red/sc_resource_red/` |
| ② | 资源门能绿（同脚本 `--rss-limit-mb 1024`） | **PASS** | `selfcheck/sc_green_fail/sc_resource_green/` |
| ③ | 失败不误记 PASS（`exit 7`） | **FAIL（exit_code=7）** | `selfcheck/sc_green_fail/sc_fail_mapping/` |

> ①/② 同脚本仅阈值不同 ⇒ 资源门有区分力（非恒真/恒假）；③ 证明非零退出不被误记 PASS。

### 20.4 三值 / 覆盖结论

| 判据 / 项 | 三值 | 说明 |
|---|---|---|
| FC-IS-6（N 相关 browser 证据） | **`当前不可判定`** | 10/10 文件 `BLOCKED`；无 browser 用例结果 |
| **`U-23`** | **`仍 BLOCKED`** | 最小分片峰值 1537.484MB > 1536（超 1.484MB）；底座级 |
| N 修正 | **`未闭合`** | 无 browser 绿；Node/静态仅旁证，不替代 |
| IS 子支线 | **`未闭合`** | — |
| **覆盖** | **`0/10`** | 0 PASS / 10 BLOCKED / 0 未跑 |

### 20.5 边界

- **BLOCKED 不得写 PASS**；不以 Node/静态证据替代 browser 绿；未改判据/未降墙/未重试超墙/RSS 未 >1536/未跑 N=200。
- **未起 live；未改产品/契约/public/.anchors/current-note/主锚；F701-a 未闭合；R14 未跑。**

### 20.6 变更区（append-only）

> v1（2026-11-16，N 浏览器分片验证叶）：新增 §二十（枚举分母、逐片证据、器械自检、三值/覆盖、边界）。**未改** §一–§十九。

## 二十一、N 浏览器 1600 分片验证证据（append-only；2026-11-16）

> **s0401 闸门**：`.eureka/specs/**`（工程交接锚点/白名单 + PL 授权第二落点）；append-only；判定 **ALLOWED（轻量）**。
> **口径**：本节 `BLOCKED` 仅记录资源门事实，**不得**当产品红/绿或 browser 用例结论。

### 21.1 授权与门限（可复算）

| 项 | 值 | 证据 |
|---|---|---|
| 人类专项上限 | **1600MB**（`--approval-ref human-20261116-f701a-n-browser`） | `browser_1600_20261116/coverage_summary.json.config` |
| 实际配置门限 | **1600.0**（10/10 片；**无 2048**） | 各片 `resources.json.rss_limit_mb` |
| 门判定 | `adapter_rss + child_rss > 1600` | `test_entry_adapter.py:evaluate_resources` |
| 时间墙 | case 120 / whole 300 / step 30 / stall 30 | 各片 `time_wall.json` |

### 21.2 逐片证据（F40 唯一入口）

| 分片 | 六值 | 峰值 child | 峰值 adapter | **峰值 total** | wall | 九件套 |
|---|---|---|---|---|---|---|
| `s01_r3_whole`（主 N 用例） | **BLOCKED** | 1710.715 | 27.414 | **1738.129** | 5.656s | `runs/s01_r3_whole/adapter/s01_r3_whole/` |
| `s02_usechildsessions` | **BLOCKED** | 1670.121 | 27.477 | **1697.598** | 4.076s | `runs/s02_usechildsessions/adapter/s02_usechildsessions/` |
| `s03_usedelegatedsessions` | **BLOCKED** | 1676.695 | 27.301 | **1703.996** | 4.019s | `runs/s03_usedelegatedsessions/adapter/s03_usedelegatedsessions/` |
| `s04_sessions_whole` | **BLOCKED** | 1612.199 | 27.410 | **1639.609** | 4.054s | `runs/s04_sessions_whole/adapter/s04_sessions_whole/` |
| `s05_sessions_f18a2` | **BLOCKED** | 1690.824 | 27.402 | **1718.226** | 4.087s | `runs/s05_sessions_f18a2/adapter/s05_sessions_f18a2/` |
| `s06_sessions_f18a3` | **BLOCKED** | 1733.535 | 27.406 | **1760.941** | 4.595s | `runs/s06_sessions_f18a3/adapter/s06_sessions_f18a3/` |
| `s07_sessions_f18a5` | **BLOCKED** | 1649.910 | 27.457 | **1677.367** | 4.063s | `runs/s07_sessions_f18a5/adapter/s07_sessions_f18a5/` |
| `s08_sessions_f21w6` | **BLOCKED** | 1737.066 | 27.273 | **1764.339** | 5.192s | `runs/s08_sessions_f21w6/adapter/s08_sessions_f21w6/` |
| `s09_sessions_f20b3` | **BLOCKED** | 1752.586 | 27.285 | **1779.871**（最大） | 4.607s | `runs/s09_sessions_f20b3/adapter/s09_sessions_f20b3/` |
| `s10_sessions_r14e` | **BLOCKED** | 1578.254 | 27.234 | **1605.488**（最小） | 4.171s | `runs/s10_sessions_r14e/adapter/s10_sessions_r14e/` |

- 全片 `wall_trigger=resource`、`orphans=[]`、九件套齐；**均无 `work/vitest.json`**（未进入用例执行；无 passed/failed、无失败断言）。
- 聚合：`browser_1600_20261116/coverage_summary.json`；报告：`browser_1600_20261116/report.md`。

### 21.3 器械自检（actual run）

| # | 检查 | 实际结果 | 证据 |
|---|---|---|---|
| ① | 资源门能红（`--rss-limit-mb 1`） | **BLOCKED(resource_rss_high)**（total 37.106 > 1） | `selfcheck/sc_resource_red/sc_resource_red/` |
| ② | 资源门能绿（同脚本 `--rss-limit-mb 1024`） | **PASS**（total 46.847 < 1024） | `selfcheck/sc_resource_green/sc_resource_green/` |
| ③ | 失败不误记 PASS（`exit 7`） | **FAIL（exit_code=7, nonzero_exit:7）** | `selfcheck/sc_fail_mapping/sc_fail_mapping/` |

> ①/② 同脚本仅阈值不同 ⇒ 资源门有区分力（非恒真/恒假）；③ 证明非零退出不被误记 PASS。
> **1600 门实际峰值**：配置 1600.0（10/10 片）、观测 total 峰值 1605.488–1779.871MB ⇒ **不得写「观测未超 1600」**；成立的是「门限=1600、未用 2048、因 total>1600 被拦」。

### 21.4 三值 / 覆盖结论

| 判据 / 项 | 三值 | 说明 |
|---|---|---|
| FC-IS-6（N 相关 browser 证据） | **`当前不可判定`** | 10/10 文件 `BLOCKED`；无 browser 用例结果 |
| **`U-23`** | **`仍 BLOCKED`** | 采样 total 峰值 1605.488–1779.871MB > 1600；最小片仅超 5.488MB；底座级 |
| N 修正 | **`未闭合`** | 无 browser 绿；Node/静态仅旁证，不替代 |
| IS 子支线 | **`未闭合`** | — |
| **覆盖** | **`0/10`** | 0 PASS / 0 FAIL / 10 BLOCKED / 0 未跑 |

### 21.5 边界

- **BLOCKED 不得写 PASS**；不以 Node/静态证据替代 browser 绿；未改判据/未降墙/未重试/未用 2048/未跑 N=200。
- **未起 live；未改产品/契约/public/.anchors/current-note/主锚；F701-a 未闭合；R14 未跑。**

### 21.6 变更区（append-only）

> v1（2026-11-16，N 浏览器 1600 分片验证叶）：新增 §二十一（授权门限、逐片 1600 证据、器械自检、三值/覆盖、边界）。**未改** §一–§二十。

## 二十二、N 浏览器 1800 分片验证证据（append-only；2026-11-16）

> **s0401 闸门**：`.eureka/specs/**`（工程交接锚点/白名单 + PL 授权第二落点）；append-only；判定 **ALLOWED（轻量）**。
> **口径**：本节 `BLOCKED` 仅记录资源门事实，**不得**当产品红/绿或 browser 用例结论。

### 22.1 授权与门限（可复算）

| 项 | 值 | 证据 |
|---|---|---|
| 人类本批上限 | **1800MB**（`--approval-ref human-20261116-f701a-n-browser-1800`） | `browser_1800_20261116/coverage_summary.json.config` |
| 实际配置门限 | **1800.0**（10/10 片；**无 2048**） | 各片 `resources.json.rss_limit_mb` |
| 门判定 | `adapter_rss + child_rss > 1800` | `test_entry_adapter.py:evaluate_resources` |
| 时间墙 | case 120 / whole 300（approved-overrun）/ step 30 / stall 30 | 各片 `time_wall.json` |
| 枚举分母 | 10 文件（与 `browser_shards_20261116` 同一清单；本轮 `file_recheck.json` all_exist=true） | `browser_1800_20261116/file_recheck.json` |

### 22.2 逐片证据（F40 唯一入口；每片 1 次）

| 分片 | 六值 | 峰值 child | 峰值 adapter | **峰值 total** | wall | 九件套 |
|---|---|---|---|---|---|---|
| `s01_r3_whole`（主 N 用例） | **BLOCKED** | 1801.449 | 27.355 | **1828.804** | 12.483s | `runs/s01_r3_whole/adapter/s01_r3_whole/` |
| `s02_usechildsessions` | **BLOCKED** | 2169.258 | 27.180 | **2196.438** | 11.346s | `runs/s02_usechildsessions/adapter/s02_usechildsessions/` |
| `s03_usedelegatedsessions` | **BLOCKED** | 2371.598 | 27.188 | **2398.786** | 11.907s | `runs/s03_usedelegatedsessions/adapter/s03_usedelegatedsessions/` |
| `s04_sessions_whole` | **BLOCKED** | 2143.773 | 27.172 | **2170.945** | 11.384s | `runs/s04_sessions_whole/adapter/s04_sessions_whole/` |
| `s05_sessions_f18a2` | **BLOCKED** | 2312.203 | 27.387 | **2339.590** | 12.090s | `runs/s05_sessions_f18a2/adapter/s05_sessions_f18a2/` |
| `s06_sessions_f18a3` | **BLOCKED** | 2403.949 | 27.473 | **2431.422**（最大） | 11.898s | `runs/s06_sessions_f18a3/adapter/s06_sessions_f18a3/` |
| `s07_sessions_f18a5` | **BLOCKED** | 1867.160 | 27.371 | **1894.531** | 10.926s | `runs/s07_sessions_f18a5/adapter/s07_sessions_f18a5/` |
| `s08_sessions_f21w6` | **BLOCKED** | 2361.043 | 27.328 | **2388.371** | 11.906s | `runs/s08_sessions_f21w6/adapter/s08_sessions_f21w6/` |
| `s09_sessions_f20b3` | **BLOCKED** | 2379.480 | 27.203 | **2406.683** | 11.266s | `runs/s09_sessions_f20b3/adapter/s09_sessions_f20b3/` |
| `s10_sessions_r14e` | **BLOCKED** | 1792.805 | 27.320 | **1820.125**（最小） | 11.453s | `runs/s10_sessions_r14e/adapter/s10_sessions_r14e/` |

- 全片 `wall_trigger=resource`、`orphans=[]`、九件套齐；**均无 `work/vitest.json`**（未进入用例执行；无 passed/failed、无失败断言）。
- 对照 1600 轮：拦截时点 `≈4.1s → ≈11.4s`，观测峰值 `1605.5–1779.9 → 1820.1–2431.4`；1600 轮最小读数属早期阶段截断观测。
- 聚合：`browser_1800_20261116/coverage_summary.json`；报告：`browser_1800_20261116/report.md`。

### 22.3 器械自检（actual run）

| # | 检查 | 实际结果 | 证据 |
|---|---|---|---|
| ① | 资源门能红（`--rss-limit-mb 1`） | **BLOCKED(resource_rss_high)**（total 36.215 > 1） | `selfcheck/sc_resource_red/sc_resource_red/` |
| ② | 资源门能绿（同脚本 `--rss-limit-mb 1024`） | **PASS**（total 46.805 < 1024） | `selfcheck/sc_resource_green/sc_resource_green/` |
| ③ | 失败不误记 PASS（`exit 7`） | **FAIL（exit_code=7, nonzero_exit:7）** | `selfcheck/sc_fail_mapping/sc_fail_mapping/` |
| ④ | 1800 实测（未用 2048） | `rss_limit_mb=1800.0`（10/10）；`values_observed=[1800.0]` | 各片 `resources.json`；`coverage_summary.json.config` |

> ①/② 同脚本仅阈值不同 ⇒ 资源门有区分力（非恒真/恒假）；③ 证明非零退出不被误记 PASS；④ 证明门限为 1800、未用 2048。

### 22.4 三值 / 覆盖结论

| 判据 / 项 | 三值 | 说明 |
|---|---|---|
| FC-IS-6（N 相关 browser 证据） | **`当前不可判定`** | 10/10 文件 `BLOCKED`；无 browser 用例结果 |
| **`U-23`** | **`仍 BLOCKED`** | 采样 total 峰值 1820.125–2431.422MB > 1800；最小片超 20.125MB；底座级 |
| N 修正 | **`未闭合`** | 无 browser 绿；Node/静态仅旁证，不替代 |
| IS 子支线 | **`未闭合`** | — |
| **覆盖** | **`0/10`** | 0 PASS / 0 FAIL / 10 BLOCKED / 0 未跑 |

### 22.5 边界

- **BLOCKED 不得写 PASS**；不以 Node/静态证据替代 browser 绿；未改判据/未降墙/未重试/未用 2048/未用 Node 替代 browser/未跑 N=200。
- **未起 live；未改产品/契约/public/.anchors/current-note/主锚；F701-a 未闭合；R14 未跑。**

### 22.6 变更区（append-only）

> v1（2026-11-16，N 浏览器 1800 分片验证叶）：新增 §二十二（授权门限、逐片 1800 证据、器械自检、三值/覆盖、边界）。**未改** §一–§二十一。

## 二十三、N 浏览器 runner 策略叶证据（append-only，2026-11-16）

> 口径：本叶 `BLOCKED` / `FAIL(runner_semantics)` 只记录 runner 事实；**不得**当产品红/绿或 browser 用例结论。

### 23.1 调查证据（file:line）

| 项 | 证据 |
|---|---|
| browser provider/headless/instances | `cherry-studio-v1.9/vitest.config.ts:149-157` |
| Chromium launch 注入点 | `@vitest/browser/dist/webdriver-KA1WiV0q.js:57-80` |
| `providerOptions` 被 instances 覆盖 | `vitest/dist/chunks/cli-api.BkDphVBG.js:7540` |
| 本叶 runner / 配置 / 探针 | `test_reports/f701a/is/n_fix/runner_20261116/{run_browser_runner.py,vitest.runner.config.ts,mem_probe_global.ts}` |

### 23.2 归因证据（off-heap）

- `runs/attr_debug/work/stderr.log`：`GLOBAL_NODE_MEM heapUsed=150–196MB / heapTotal≈274MB / external≈13MB / rss=345→1748MB`；`node.exe` → 2032MB；`chrome-headless-shell` 稳定 239MB。
- `runs/attr_heap/...`：`NODE_OPTIONS=--max-old-space-size=1152` 仍 **BLOCKED**（total 1860.6MB）。
- `runs/candidate1_s10/adapter/.../stdout.log`：`CHROME_CMDLINE` 含 `--n-runner-marker-20261116`（instance.launch 生效）。

### 23.3 s10 自检（`rss_limit_mb=1800`；F40 唯一入口）

| 候选 | total 峰值 | 六值 | total_tests | 备注 |
|---|---|---|---|---|
| native | 2099.9 | **BLOCKED(resource)** | — | 复现底座 |
| heap cap 1152 | 1860.6 | **BLOCKED(resource)** | — | heap 非瓶颈 |
| `noDiscovery` | 1738.5 | **FAIL** | 0 | `shallowequal` |
| scoped discovery | 1827.8 | **BLOCKED(resource)** | — | entries 被覆盖 |
| drop monaco | 2221.1 | **BLOCKED(resource)** | — | 非单点 |
| minimal include | 741.9 | **FAIL** | 0 | `aria-query` setup |
| root+project include | **1583.2** | **FAIL** | 0 | `react-is` raw |

- **0 passed / 0 failed**；**未进入用例执行**；**未扩 9 片**。
- 15/15 `resources.json`：`rss_limit_mb=1800.0`、`values_observed=[1800.0]`、**has_2048=false**；`orphans=[]`。

### 23.4 器械自检（actual run；复用 + 本轮自然红/绿）

| # | 检查 | 实际结果 | 证据 |
|---|---|---|---|
| ① | 资源门能红（`--rss-limit-mb 1`） | **BLOCKED(resource_rss_high)**（36.215 > 1） | `../browser_1800_20261116/selfcheck/sc_resource_red/` |
| ② | 资源门能绿（同脚本 `--rss-limit-mb 1024`） | **PASS**（46.805 < 1024） | `../browser_1800_20261116/selfcheck/sc_resource_green/` |
| ③ | 失败不误记 PASS（`exit 7`） | **FAIL**（exit_code=7） | `../browser_1800_20261116/selfcheck/sc_fail_mapping/` |
| ④ | 本轮自然红/绿（同 adapter/1800） | native **BLOCKED**（2099.9）/ candidate8 **未触发资源门**（1583.2） | `runs/attr_baseline/`、`runs/candidate8_s10/` |
| ⑤ | 未用 2048 | `values=[1800.0]`；`has_2048=false` | `runs/**/resources.json` |
| ⑥ | 注入真实发生 | CHROME_CMDLINE 含 marker | `runs/candidate1_s10/.../stdout.log` |

### 23.5 三值 / 覆盖结论

| 判据 / 项 | 三值 | 说明 |
|---|---|---|
| 1 片 browser 证据 | **`当前不可判定`** | 无 passed>0；候选均 FAIL(runner_semantics) 或 BLOCKED(resource) |
| **`U-23`** | **`仍 BLOCKED`** | native s10 total 2099.9 > 1800；瓶颈 = Vite/Rolldown native 内存 |
| N 修正 | **`未闭合`** | 无 browser 绿；Node/静态仅旁证，不替代 |
| IS 子支线 | **`未闭合`** | — |
| **覆盖** | **`0/1`** | 0 PASS / 0 FAIL(产品) / 未扩片 |

### 23.6 边界

- **BLOCKED / FAIL 不得写 PASS**；不以 Node/静态证据替代 browser 绿；未改判据/未降墙/未重试/未用 2048/未用 Node 替代 browser/未跑 N=200。
- **未起 live；未改产品/契约/public/.anchors/current-note/主锚；F701-a 未闭合；R14 未跑。**
- 共享 `4096/8770/23333` 未触碰；未起 dev；`orphans=[]`；仅按适配器记录的本 PID 树清理。

### 23.7 下一策略（建议）

1. 一次性授权暖缓存（更高上限仅用于优化器构建步，正式 run 仍 1800）；证据：2026-11-15 15:07 PASS 698MB。
2. 修复 `deps_temp_*` 不提交 / `vite config has changed` 反复失效。
3. 预构建 dep cache 产物并只读挂载。
4. 独立 Chromium/Playwright 通道（真实 Chromium，不替代 browser）。
5. 测试分层（纯逻辑 Node / UI browser；Node 不替代 browser）。
6. 不建议：heap cap、`--disable-gpu`/`--single-process`、单点 drop monaco、`test.include` 收窄。

### 23.8 变更区（append-only）

> v1（2026-11-16，N 浏览器 runner 策略叶）：新增 §二十三（调查 file:line、off-heap 归因、s10 候选矩阵、器械自检、三值/覆盖、边界、下一策略）。**未改** §一–§二十二。报告：`test_reports/f701a/is/n_fix/runner_20261116/report.md`。


## 二十四、N 浏览器 runner off-heap 修复叶证据（append-only，2026-11-16）

> 口径：本节 `BLOCKED` 只记录 **runner 容量事实**，**不得**当产品红/绿或 browser 用例结论。

### 24.1 机制证据（file:line）

| 环节 | 证据 |
|---|---|
| cacheDir = `.vite/vitest/<sha1(project)>` | `vitest/dist/chunks/cli-api.BkDphVBG.js:5385-5387`、`:6641`；sha1(`renderer-browser`)=`6ef37589…` |
| deps / deps_temp 命名与 commit | `vite/dist/node/chunks/node.js:31280-31287`、`:31061-31090` |
| configHash 失效提示 + rm | `node.js:30984-30985`、`:30992-30995` |
| 孤儿（kill 不 cleanup） | `node.js:31046-31057` |
| noDiscovery 硬编码 / exclude | `cli-api.BkDphVBG.js:6528-6560`、`:5743` |
| include 清单 / browser project | `cherry-studio-v1.9/vitest.config.ts:122-148`、`:149-157` |

### 24.2 实测证据

| 项 | 证据 |
|---|---|
| 逐字失效日志 | `runs/prewarm_r3/work/stdout.log`：`[vite] (client) Re-optimizing dependencies because vite config has changed` |
| 缓存目录前后 | `cache_before.json`（deps=true/50 文件，temps=56，configHash=775e83ed）→ `cache_after.json`（deps=false，temps=58，metadata 缺失） |
| build 步峰值 | `runs/prewarm_r3/adapter/prewarm_r3/resources.json`：child 2416.395 / adapter 27.469 / total **2443.864**，limit 1800.0 |
| 1 片峰值 | `runs/s10_native/adapter/s10_native/resources.json`：child 1791.207 / adapter 27.102 / total **1818.309**，limit 1800.0 |
| 未进入用例 | `runs/s10_native/work/vitest.json` 不存在；`work/stdout.log` 空 |

### 24.3 器械自检（本轮 fresh，F40 唯一入口）

| # | 检查 | 实际结果 | 证据 |
|---|---|---|---|
| ① | 资源门能红（`--rss-limit-mb 1`） | **BLOCKED(resource_rss_high)** | `selfcheck/sc_resource_red/` |
| ② | 资源门能绿（同脚本 1024） | **PASS**（rc=0；3.116s） | `selfcheck/sc_resource_green/` |
| ③ | 失败不误记 PASS（exit 7） | **FAIL**（rc=7 → exit_code=1） | `selfcheck/sc_fail_mapping/` |
| ④ | 未用 2048 | 2/2 `resources.json`：`rss_limit_mb=1800.0` | `runs/**/resources.json` |
| ⑤ | 观测动作真实发生 | 日志命中 + temps 56→58 + deps 消失 | §24.2 |

### 24.4 三值 / 覆盖

| 判据 / 项 | 三值 | 说明 |
|---|---|---|
| 1 片 browser 证据 | **`当前不可判定`** | 未进入用例执行（无 `vitest.json`） |
| `U-23` | **`仍 BLOCKED`** | s10 1818.3MB > 1800；build 2443.9MB > 1800 |
| `U-32` | **`2048 亦不足`（升级）** | 冷优化下界 2443.864MB（上界不可判定） |
| N 修正 | **`未闭合`** | 无 browser 绿 |
| IS 子支线 | **`未闭合`** | — |
| 覆盖 | **`0/1`** | 0 PASS / 0 FAIL(产品) / 未扩 10 片 |

### 24.5 边界

- **BLOCKED 不得写 PASS**；不以 Node/静态证据替代 browser 绿；未改判据/未降墙/未用 2048/未用 Node 替代 browser/未跑 N=200/未跑 R14。
- **未起 live；未改产品/契约/public/.anchors/current-note/主锚；未改仓库 vitest.config.ts；F701-a 未闭合。**
- 共享 `4096/8770/23333` 未触碰；未起 dev；`orphans=[]`；仅按适配器记录的自身 PID 树清理。

### 24.6 变更区（append-only）

> v1（2026-11-16，N 浏览器 runner off-heap 修复叶）：新增 §二十四（机制 file:line、实测证据、器械自检、三值/覆盖、边界）。**未改** §一–§二十三。报告：`test_reports/f701a/is/n_fix/runner_r2_20261116/report.md`。


## 二十五、N 浏览器 prewarm（build-only 4096）验证叶证据（append-only，2026-11-16）

### 25.1 硬闸门（闭合判据 → 独立证据）

| # | 判据 | 结果 | 证据 |
|---|---|---|---|
| G1 | 预热完成且 `_metadata.json` commit（optimized>0、deps 文件>0、exit0） | **成立** | `runs/prewarm_build/work/prewarm.json`、`.../adapter/prewarm_build/resources.json` |
| G2 | 预热峰值 ≤4096 且未触 avail floor | **成立**（total 2537.836MB；avail min 7356.0） | 同上 |
| G3 | build-only：未执行任何用例 | **成立**（27 total / 27 pending / 0 passed / 0 failed） | `work/vitest.json` + `work/prewarm.json` |
| G4 | 同配置二次初始化不 rm、configHash 一致 | **成立**（sha256 逐字不变、configHash `232579dc`、deps 1305→1305、无 re-optimize 标记） | `runs/prewarm_stable/work/prewarm.json` |
| G5 | s10 在 1800 门内 PASS 且进入用例、语义清洁 | **成立**（915.0MB、2/2、clean） | `runs/s10_sessions_r14e/*` |
| G6 | 10/10 片 PASS、88/88、0 failed、语义 10/10 | **成立** | `coverage_summary.json` |
| G7 | 逐片 `rss_limit_mb=1800.0`（未用 2048） | **成立**（10/10） | `runs/s01…s10/**/resources.json` |
| G8 | 无污染：canonical 缓存前=后 | **成立**（deps 不存在、58 temps 未动、.vite/deps 6269 文件未动） | `cache_before.json` / `cache_after_all.json` |
| G9 | 本次隔离目录无 `deps_temp` 残留 | **成立**（before 0 / after 0） | `deps_temp_cleanup.json` |
| G10 | 器械自检 fresh（红先证 + 资源红/绿 + 失败映射） | **成立** | `selfcheck/sc_oracle_two_run` / `sc_resource_red` / `sc_resource_green` / `sc_fail_mapping` |

### 25.2 器械自检（actual run，F40 唯一入口）

| 检点 | 参数 | 实际结果 | 证据 |
|---|---|---|---|
| 预热判据红先证（两跑制） | `probe_oracle_two_run.py`（12 反事实 + 2 正向 + 1 反事实断言） | **PASS 13/13** | `selfcheck/sc_oracle_two_run/` |
| 资源门能红 | `--rss-limit-mb 1` | **BLOCKED(resource_rss_high)** | `selfcheck/sc_resource_red/` |
| 资源门能绿 | 同脚本 `--rss-limit-mb 1024` | **PASS** | `selfcheck/sc_resource_green/` |
| 失败不误记 PASS | exit 7 | **FAIL** | `selfcheck/sc_fail_mapping/` |
| 门限值未偷换 | 预热/probe=4096；10 片=1800 | 逐份 resources.json 一致 | `runs/**/resources.json` |
| 观测动作真实发生 | deps 无→有 + metadata 落盘；稳定跑 mtime 不变 | 成立 | §25.1 |

### 25.3 三值 / 覆盖

| 项 | 三值 |
|---|---|
| 正式 browser 分片证据 | **`10/10 片 PASS`**（88/88 用例） |
| `U-23` | **`已闭合`** |
| `U-32` | **`已闭合`**（冷 build ~2.5GB / 正式片 ≤919.8MB） |
| N 修正 | **`已闭合`（本叶证据面）** |
| IS 子支线 | **`未闭合`** |

### 25.4 边界

- **未起 live；未改产品/契约/public/.anchors/current-note/主锚；未改仓库 vitest.config.ts；未改判据/未降墙；未用 2048 跑用例；未用 Node 替代 browser；未跑 N=200；未跑 R14；F701-a 未闭合。**
- canonical 缓存未删未改（含既有 58 个非本叶 `deps_temp_*`）；共享端口未触碰；未起 dev；`orphans=[]`（13 次 case）。
- 副作用（已修复/已登记）：stray `vitest.json` 于 cherry 相对路径（已删、runner 改绝对输出）；probe 配置 PowerShell 改写致 D-T2（已修复复跑）；探针 cache 140MB 已删。

### 25.5 变更区（append-only）

> v1（2026-11-16，N prewarm（build-only 4096）验证叶）：新增 §二十五（硬闸门 G1–G10、器械自检、三值/覆盖、边界）。**未改** §一–§二十四。证据：`test_reports/f701a/is/n_fix/runner_r3_20261116/report.md`。
