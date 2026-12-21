# f45-custom-agent · 证据面（checklist.md）

> **锚位**：四锚点之「证据面」（定形 = `spec.md` / 结构 = `topology.md` / 执行 = `tasks.md` / 证据 = 本文件）。
> **定位**：承载**判据 → 独立证据映射 / 逐点闭合信号 / 检查点（三值）/ 重开条件 / 对照物清单 / 双通道要点**。
> **纪律**：**判据无独立证据 = 未定义**。勾选至多表示动作完成，**闭合须证据**。

## 一、闭合判据 → 工作包 → 独立证据映射（双向覆盖）

| 判据 | 承载工作包 | 独立证据（可复算） | 复算命令 / 方式 |
|---|---|---|---|
| FC1 | P1 | 单测输出 + 临时目录两跑 | `test_entry_adapter.py --script <P1测试> --mdlt-gate off` |
| FC2 | P2 | HTTP 契约测试输出 | `test_entry_adapter.py --script <P2测试> --mdlt-gate off` |
| FC3 | P3 | 桥单测 + 跨进程契约 | `test_entry_adapter.py --script <P3测试> --mdlt-gate off` |
| FC4 | P5 | fake provider 单测（多 provider/variant） | `test_entry_adapter.py --script <P5测试> --mdlt-gate off` |
| FC5 | P6 | 单测 + 重启重放 | `test_entry_adapter.py --script <P6测试> --mdlt-gate off` |
| FC6 | P7 | 单测（读文件计数） | `test_entry_adapter.py --script <P7测试> --mdlt-gate off` |
| FC7 | P8/P9 | 单测 + 集成 | `test_entry_adapter.py --script <P8/P9测试> --mdlt-gate off` |
| FC8 | P10 | 组件 + renderer-browser + MDLT | `f45_gui_settings_fields`（adapter hard） |
| FC9 | P11 | renderer-browser + MDLT | `f45_gui_inputbar_agent` |
| FC10 | P13 | Rust 单测 + PTY MDLT | `test_entry_adapter.py --script <模块16 cargo 测试包装> --mdlt-gate off` + `f45_tui_agent_cmd` |
| FC11 | P14 | adapter 证据 | `test_entry_adapter.py` result.json |
| FC12 | P14 | 7 recipe run-scoped | `mdlt_runner.py --recipe ... --ensure-binding --offset N` |
| FC13 | P15 | 人类 [V] 记录 | Homura 固定记录 |
| FC14 | P4 | 原子写 + 非法不改 + 无密钥探针 | `test_entry_adapter.py --script <P4测试> --mdlt-gate off` + fs/secret 探针 |
| FC15 | P12 | 主进程单测 + fs 探针（不写 `.eureka` / 串行队列） | `test_entry_adapter.py --script <P12测试> --mdlt-gate off` |

**双向覆盖核对**：
- **判据 → 工作包**：FC1(P1) / FC2(P2) / FC3(P3) / FC4(P5) / FC5(P6) / FC6(P7) / FC7(P8,P9) / FC8(P10) / FC9(P11) / FC10(P13) / FC11(全) / FC12(全) / FC13(全) / FC14(P4) / FC15(P12) —— **无漏**。
- **工作包 → 判据**：P1(FC1) / P2(FC2) / P3(FC3) / P4(FC14) / P5(FC4) / P6(FC5) / P7(FC6) / P8(FC7) / P9(FC7) / P10(FC8) / P11(FC9) / P12(FC15) / P13(FC10) / P14(FC11,FC12) / P15(FC13) —— **无余**。
- **跨点判据**：FC7 横切 P8/P9；FC11/FC12 横切全部实现点；FC13 横切人类验收。

## 二、逐工作包闭合信号（三值）

| 工作包 | 闭合信号（必须可机判或可复算） | 三值 | 证据路径 |
|---|---|---|---|
| **P1** | 合法 md 装载；非法 fail-loud 进 errors[]；原子写并发安全；CRUD 码正确；保留名拒绝 | `未闭合` | `test_reports/f45_custom_agent/channelA/` |
| **P2** | `/api/agent*`、`/api/session/:id/agent`、`/api/agent/tools` 形状/码/错误信封正确 | `未闭合` | 同上 |
| **P3** | 代理 method/path/body；prompt 透传 model/variant；spawn model 形态修复 | `未闭合` | 同上 |
| **P4** | 原子写、非法不改、无密钥落盘（FC14） | `未闭合` | `.../channelA/run-<UTC>/` |
| **P5** | 多 provider 隔离；variant 映射；缺件 typed 不回落 | `未闭合` | 同上 |
| **P6** | create/prompt/bind 的 agent/model/variant/锁；durable 重放；router 一致 | `未闭合` | 同上 |
| **P7** | 末尾追加；精确去重；缓存指纹失效；治理三族回归 | `未闭合` | 同上 |
| **P8** | 动态 task 清单；工具子集精确；dispatch 防御带理由 | `未闭合` | 同上 |
| **P9** | child agent/model/prompt/tools 使用子 agent 自身配置 | `未闭合` | 同上 |
| **P10** | 每字段/选项/按钮可用；round-trip；删除确认；i18n/aria | `未闭合` | `.../mdlt/f45_gui_settings_fields/` |
| **P11** | 按钮/badge/弹层/解绑/切会话重置；发送 agent 精确；**回合中按钮冻结（V3）** | `未闭合` | `.../mdlt/f45_gui_inputbar_agent/` |
| **P12** | IPC→HTTP 映射；不写 `.eureka`；同会话串行队列（FC15） | `未闭合` | `.../channelA/run-<UTC>/` |
| **P13** | `/agent` 命令族；右侧 badge；发送 body；竞态；**回合中命令冻结（V3）** | `未闭合` | `.../mdlt/f45_tui_agent_cmd/` |
| **P14** | 红先证；四值；覆盖清单；run-scoped | `未闭合` | `.../mdlt/` + `.../channelA/` |
| **P15** | 四锚齐 + 自检 + GN-004 无 HARD + 人类 [V] + Homura 固定 | `未闭合` | `note.md` |

> 任一点证据缺失或器械自检不成立 → 该点判 `当前不可判定`（不得降级为「默认完成」）。
> 同一检查点连续 2 次仍不可判定 → **必须升级请示**，不得继续静默搁置。

## 三、检查点（三值）

| 检查点 | 判据 | 状态 |
|---|---|---|
| **CP0** 规划产物齐备 + GN-004 通过 | 四锚齐 + 自检视图逐条 + GN-004 无 HARD | `未闭合` |
| **CP0b** 人类 `[V]` + Homura 固定 | 人类批准记录 + `.eureka/.anchors/specs/f45-custom-agent/` 固定指纹 | `未闭合` |
| **CP1** 首批收口（B1–B3） | P1–P9 达判据 + 通道 A 绿 | `未闭合` |
| **CP2** 交付（B4–B6） | 全部 FC 满足 + 7 recipe PASS + 人类活测 | `未闭合` |

> **P15 / FC13 分工**：P15 的**规划侧**闭合由 CP0（四锚齐 + 自检 + GN-004 无 HARD）+ CP0b（人类 [V] + Homura 固定）承载；FC13 仅承载**人类活测签收**，不单独代表 P15 全闭合。

## 四、重开条件

| 触发 | 动作 |
|---|---|
| `.eureka/agents/**` 写授权被否 | 重评 P1/P10/P11/P12/P13，改 V1-B |
| provider 契约写路径改（V2） | 重评 P4/P5/P6 |
| 核不提供 agent CRUD/绑定端点 | 重评 P2/P3/P6，回退 GUI/TUI |
| durable 事件被拒（V6） | 重评 P6，改内存态 |
| 核不持久化完整 system prompt | FC6/FC12 改用行为探针；重评 P7/P14 |
| prompt 顺序回归破坏治理三族 | 重评 P7，回 V4-C |
| cherry 写面未列名 | 逐文件授权或移入追加批 |

## 五、对照物清单（独立审查必备输入）

- [ ] `spec.md`（定形面）
- [ ] `topology.md`（结构面）
- [ ] `tasks.md`（执行面）
- [ ] `checklist.md`（证据面，本文件）
- [ ] 点级矩阵（P1–P15，六列填满）
- [ ] 冲突图 + 最大独立集（MIS-1 宽 5）
- [ ] 调度设计（装置/写面）
- [ ] 逐次委派台账（含规划期已回填 ID）
- [ ] 双通道测试计划（7 recipe）
- [ ] 假设清单（已验证 vs 推断）
- [ ] 回退点清单
- [ ] 逐点委派就绪 brief
- [ ] `note.md`（三段交接）

> 缺任一 → 审查不可进行，判 `当前不可判定`（组织不可评定）。
> **规划期变更记录**：无代码变更 = 变更档 N/A；人类 [V] / Homura 固定后补最小留痕（`.eureka/documents/` 或 `.trae/documents/` 按侧归属）。

## 六、双通道测试要点

- 通道 A（过饱和机械化）+ 通道 B（提示词注入 → 端到端逐环机判），**两通道全绿才进人类活测**。
- **器械自检**：报红/绿前提交「观测动作确实发生」证据；不成立 → `当前不可判定`。
- **红先证（两跑制）**：RED = 反事实断言期望 `AssertionError`；GREEN = 正向断言通过；两跑都成立方判「非恒真」。
- **行为系统必须走提示词注入范式**，不得以 UI 点选代替（纯 UI 形态类验证除外）。
- **设置页逐项覆盖**：每个字段 × {正常/非法/边界}；每个选项/下拉值；每个按钮 × {点击/确认/取消/失败}；或acles = `save_status + GET 回读 + 文件内容 + 重进持久化`。
- **GUI 按钮可用度**：真实指针 `Input.dispatchMouseEvent` + `elementFromPoint` 遮挡检查 + 读回。
- **TUI 命令可用性**：ConPTY 真机 `pty_driver`，每 case 功能+显示+反馈三断言。

## 七、交付前校验清单

- [ ] 全部闭合判据的闭合信号已满足
- [ ] 判据镜像 / 跨点判据对账差异清单为空
- [ ] `note.md` 终态处理已标注
- [ ] 变更档已填最终结果
- [ ] 三段交接结构完整（过程 + 状态 + 结果）
- [ ] 未闭合项已显式标记（非沉默）
- [ ] 锚点更新含 `topology.md`
- [ ] `[V]` 节点记录在案（独立审查 + 人类裁决）

## 八、证据落点

| 判据 / 工作包 | 主落点（证据文件） | 第二落点（台账 / note） |
|---|---|---|
| FC1–FC7 / FC14–FC15 | `test_reports/f45_custom_agent/channelA/run-<UTC>/` | `note.md` |
| FC8/FC9 | `test_reports/f45_custom_agent/mdlt/f45_gui_*/` | `tasks.md §四` |
| FC10 | `test_reports/f45_custom_agent/mdlt/f45_tui_agent_cmd/` | `tasks.md §四` |
| FC11/FC12 | `test_reports/f45_custom_agent/**` | `checklist.md` |
| FC13 | Homura 固定记录 | `note.md` |

## 九、交接（三段，强制）

- **(1) 工程过程**：四锚草案已落盘；未跑 GN-004；未 [V]；未固定；未实现。
- **(2) 交接状态**：CP0 未闭合 · 三值 = **已闭合**（2026-12-19 人类指令；历史「未闭合」记录保留见上）。
- **(3) 最终结果**：判据/证据映射、检查点、重开条件、双通道要点、逐项覆盖模板已备；接续入口 = 自检视图 → GN-004 → 人类 [V] → Homura 固定。
