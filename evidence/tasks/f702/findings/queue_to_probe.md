# 1-04 队列转探针记录（Q1 叶 · 全 static / 不跑 live）

> 来源：`test_reports/f702/findings/queue.json`（18 条，schema `f702.1-04.queue.v1`）。
> 规则：`_BASELINE.md` §11.2（`Q-NN` → `probes/q<nn>.py` + `manifests/q<nn>.md`，`recipe_id=f702_q<nn>`、`version=0.0.0`）。
> 选择判据：`pre_gate=="yes"` **且** 可纯静态/离线执行（静态检索 / schema 对比 / 逐行核对 / 离线复算 / 离线序列化，**不起实例、不触网**）**且** 低风险；≤8 条。
> 三值 = **`未闭合`**（仅骨架，不宣称 1-04 闭合、不宣称可跑）。

---

## ① 已转清单（8 条）

| queue | face | 语义 / 探针形态（static/offline） | probe | manifest |
|---|---|---|---|---|
| Q-07 | B | G02 per-run 预算经 API 暴露的契约影响 + 生产启动器 env 注入唯一权威落点 → 静态代码检索 + 契约面核对 | `probes/q07.py` | `manifests/q07.md` |
| Q-09 | B | 桥对 part.text.delta 的落点（映射/丢帧/直通）→ 静态链路走查 + 设计裁决记录 | `probes/q09.py` | `manifests/q09.md` |
| Q-10 | B | B8 中 6/44 无法与账本聚合配对 → 离线复算（更宽时序窗口 / run 级配对） | `probes/q10.py` | `manifests/q10.md` |
| Q-11 | D | canonical 终态 UI 侧无生产消费者 / ingestKernelEvent 接线点未定 → 静态检索（who-calls）+ 接线点清单 | `probes/q11.py` | `manifests/q11.md` |
| Q-13 | B | W4-01 热扫单拍载荷无实测 → 离线序列化 200 行测字节 + CPU | `probes/q13.py` | `manifests/q13.md` |
| Q-15 | A | aep/pool.py place() file:line 与自动扩片策略未逐行核对 / 128 容量上界 → 静态逐行核对 + 既有 409 原文离线复算 | `probes/q15.py` | `manifests/q15.md` |
| Q-17 | B | error_code 与 public/schema/terminal 草案错配未定 → 静态 schema 对比 + 结论记录 | `probes/q17.py` | `manifests/q17.md` |
| Q-18 | E | R18 child p95 尾部 + B_bridge 残差 + Delta 队头未量化 → 只读归因复算（分段/尾部分布/队头） | `probes/q18.py` | `manifests/q18.md` |

> 8 条均 `pre_gate=="yes"`，且探针形态为静态代码检索 / schema 对比 / 逐行核对 / 离线复算 / 离线序列化测字节，**不起实例、不触网**；风险字段均为低或「仅登记不越权」。Q-15(Q1 默认集对照 queue 复核：`pre_gate=yes`、face A、风险「纯核对；不改 code」)、Q-18(face E、风险「只读不越权」) 复核通过纳入。

---

## ② 未转清单及原因（10 条）

| queue | pre_gate | face | 探针形态 | 未转原因 |
|---|---|---|---|---|
| Q-01 | yes | B | 桥 `_handle_create_session` hop 分段计时/profile | 需运行中的桥进程计时（实例/进程依赖），非纯静态/离线；不满足「不起实例」 |
| Q-02 | yes | E | click→main→bridge→kernel→terminal→store→commit→DOM 分段（CDP 只读） | 需 live 实例 + CDP 注入驱动，非纯静态/离线 |
| Q-03 | no | B | 预注册 S2 H1/H2 采样（G20 修后跑） | `pre_gate=no`（前提未达，当前 n=0/BLOCKED） |
| Q-04 | conditional | B | 确定性故障注入（after_seq）+ 桥计数器对照 | `pre_gate=conditional`，且注入触 R15 E9/E10 写面，需门后 |
| Q-05 | conditional | C | service.state 故障注入 live（孤儿计数） | `pre_gate=conditional`，故障注入需隔离实例（live） |
| Q-06 | yes | B | 长跑会话×RSS 曲线（只读采样；≤5min/轮分次） | 需长跑/运行期实例采样，非纯静态/离线（且触 ≤5min/资源门） |
| Q-08 | no | B | 投影→SSE→前端逐帧延迟实测 + 增量渲染取证（端到端） | `pre_gate=no`（端到端未验，需 live 装置窗） |
| Q-12 | conditional | C | 多父并发采样（profile；隔离实例） | `pre_gate=conditional`，资源重、需隔离实例（live） |
| Q-14 | conditional | B | R15 E5R 口径复测（3 拍零 fresh/ageMs） | `pre_gate=conditional`，依赖 R15 停止链，门未过受限 |
| Q-16 | yes | A | 只读环境采样（当前共享实例订阅数/TIME_WAIT/端口池） | 需运行期共享实例环境采样（实例/环境依赖），非纯静态/离线；且环境漂移仅登记 |

> 归类：**pre_gate=no**（Q-03/Q-08）2 条；**pre_gate=conditional**（Q-04/Q-05/Q-12/Q-14）4 条；**pre_gate=yes 但依赖实例/长跑/运行期环境**（Q-01/Q-02/Q-06/Q-16）4 条。合计 10 条，8+10 = 18。

---

## ③ 队列本体与其他状态

- **`queue.json` 未改**：本轮只读消费，18 条保持队列原状态（`nature=queue_only_not_fix`）；其余 10 条**保持队列状态**，未产生任何修改。
- 写面仅：`probes/q*.py`（8）、`manifests/q*.md`（8）、两 `INDEX.md` 的「queue-derived（1-04）」append 节、本文件。**未写** 36 份 `<point>.md`、`fixtures/**`、`test_reports/f702/red/**`、产品码、`test_entry_adapter.py`、`_BASELINE.md`、`current-note.md`。
- **不跑 live、不起实例、禁无界循环**；三值 = `未闭合`，不宣称 1-04 闭合。
