# f38-rc-turn-axis · topology（结构面）

> 结构面：工作图 / 点级矩阵 / 冲突图 / 独立集 / 委派 / 调度 / 回退。
> 本文不替代 tasks（执行面）与 checklist（证据面）。

---

## 一、组级契约（group lead 持有）

| 项 | 内容 |
|---|---|
| 组级交付物 | 冻结口径（RC_PREREG）+ O/E/A/H 证据包 + RC_REPORT / RC_HANDOFF / GROUP_LEDGER + 四锚更新 + 变更档 |
| 消费者 | 主线程（人类摘要/技术报告改写）、下一轮 plan（选档/arms/q） |
| 基线 | 《Rc 指导》§〇裁决 + §一回合定义 + §二数学 + §三混合设计 + §四矩阵 + §五 Go/No-Go |
| 验收 | §2 Go/No-Go（G0–G5）+ 交付物齐 + 残差显式 + 不越级 |
| 失败回退 | 回 G0 冻结口径；不通过就不通过，不改测试凑绿 |
| 共享口径 | 回合/边界/五时点/d/arms/特征向量/C_d 严格形式（spec §1） |
| 共享写面 | `test_reports/f38/rc_20261119/**`（各叶独立子目录）；四锚与报告由 GL 写 |

---

## 二、节点与写面

| 节点 | 角色 | 职责 | 写面 | 依赖 |
|---|---|---|---|---|
| **GL** | 中层 | 冻结口径、调度、整合、G0–G5、残差、报告、台账 | `.trae/specs/f38-rc-turn-axis/**`；`test_reports/f38/rc_20261119/{RC_*,GROUP_LEDGER.md}`；变更档 | — |
| **O-rig** | 叶 | 30 回合真实 CUI replay fixture + 边界/五时点故障注入，测 `p_turn/p_cap` 条件失败率；产出可复用 rig 核心 | `test_reports/f38/rc_20261119/offline/rig/**` | G0 |
| **O-sim** | 叶 | 大规模离线仿真（1000/臂/档 × d=1/2/5/10/30 × A0/A1/A2）+ 共同失效；产出 `RC_OFFLINE.*` 与离线特征 | `test_reports/f38/rc_20261119/offline/sim/**` | O-rig 测量 |
| **E** | 叶 | 真实 CUI + 私有 workspace；7–10 灾变场景；30 回合 replay；d=1/2/10；测 `p_rb` 与 `p_turn/p_cap` 验证 | `test_reports/f38/rc_20261119/e2e/**` | O-rig rig 核心 |
| **A** | 叶 | 离线 vs 真实侧特征分布（KS/卡方/分箱）；不齐则重加权或标 `model-conditional` | `test_reports/f38/rc_20261119/align/**` | O-sim 特征 + E 特征 |
| **H** | 叶 | 6–8 理解 pilot + 20–30 探索性配对；无真实人类 → 协议 + `NOT_RUN/未验证` | `test_reports/f38/rc_20261119/human/**` | —（可并行） |
| **U undo A** | 域外（主线程另一叶） | 1 行 + 精确 PID 重启 + 产品级 e2e | 不在本任务 | 不等待、不争端口 |

---

## 三、依赖图与独立集

```
G0(GL) ──> O-rig ──> O-sim ──┐
                └──> E ──────┼──> A ──> GL 收口 ──> RC_REPORT / RC_HANDOFF
H (独立, 可与 O-rig 并行) ────┘
```

- **可并行独立集**：
  - S1: `{O-rig, H}`（H 不依赖任何测量）
  - S2: `{O-sim, E}`（二者都只依赖 O-rig 的 rig 核心/测量契约；写面不相交）
  - S3: `{A}`（依赖 O-sim 特征 + E 特征）
- **串行**：G0 → S1 → S2 → S3 → GL 收口。
- **不得**：E 在 O-rig rig 核心不可用时自建重复 harness 并与 O 漂移；若 O-rig 失败，E 回退到「协议 + BLOCKED/NOT_RUN」并如实登记。

---

## 四、冲突图（共享资源/写面）

| 资源 | 使用方 | 冲突规避 |
|---|---|---|
| 真实 CUI 模块（`modules/模块14_看守系统/cui`） | O-rig、E | 只读 import；各自私有 workspace（`rc_.../ws_<pid>/...`）；不写模块源码 |
| F40 adapter | 全部 | 每个 case 独立 evidence 目录；不并发重跑同一 evidence 目录 |
| 共享核/桥端口 4096/8770/23336/23333 | 全部 | **不触碰**；O/E 全部 in-process 或私有路径，不监听 |
| `test_reports/f38/rc_20261119/**` | 各叶 | 子目录隔离；GL 写顶层 RC_* |
| 四锚 | GL | 子代理只读；GL 独占写 |

---

## 五、委派契约（每叶七项）

每个叶的 prompt 必须逐字包含强制召回块（G0 / Zero / lelouch），并写清：角色/边界、交付物、消费者、验收、失败回退、拓扑依赖、成本窗口（含 `time_wall`）。缺 `time_wall` 或召回块 = 委派无效。

---

## 六、动态复核点

- 批次开始/结束、O-rig 完成、E/O-sim 完成、A 完成、资源变化、阻塞解除 → 显式复核串并行/宽度/是否扩叶或收缩。
- 新信息推翻前提（如真实侧无法触达、CUI import 失败、资源不足）→ 调整拓扑并留痕于 note/tasks/GROUP_LEDGER。

---

## 七、执行结果（2026-11-19，实际拓扑）

| 节点 | `task_id` | 结果 | 证据 |
|---|---|---|---|
| O-rig | `ses_e0cc33e00ffe4zOQ1PQosmlBpz` | baseline 180/180；4 fault 定向 `c_f=1.0`（n=30）；F40 6/6 PASS | `offline/rig/**` |
| H | `ses_e0cc309bbffeyRG2syBJtqlDDV` | NOT_RUN / 未验证；协议完整；无伪造数据 | `human/**` |
| O-sim | `ses_e0cabaf20ffeB4zA8IQjlLjzV9` | 1000/臂/档；d=10 A0 0.9558；F40 3/3 PASS | `offline/sim/**` |
| O-sim 敏感性（续接） | `ses_e0cabaf20ffeB4zA8IQjlLjzV9` | S1/S2；A1 d=1 稳健、A2 d=1 S1 0.8953；d=10 稳健；F40 2/2 + merge PASS | `offline/sim/RC_SENSITIVITY.*` |
| E | `ses_e0cab49f9ffed05MIRY7Uk4bC1` | 10/10 场景通过（场景级）；d=10 安全点 9/10；F40 10/10 PASS | `e2e/**` |
| A | `ses_e0c88e503ffe08VNhIErszllX0` | G1 = model-conditional（tools/checkpoint FAIL；ESS 40.8） | `align/**` |

- 拓扑变化：O-sim 在完成后追加了一次敏感性诊断（同一 `task_id` 续接），未改变 primary；A 在 O-sim + E 之后执行；H 未触达人类。
- 收口：GL 写 `RC_REPORT.md` / `RC_HANDOFF.md` / `GROUP_LEDGER.md`；不越级闭合。

