
---

## 2026-11-07 S-B6 T1/T8 当前版本重跑叶（append-only）

> 角色：S-B6（f34 CP-f34-2 机器复核叶）。只补证据；**不宣称 f34 / CP-f34-2 闭合**。写面 = 本 ledger + 本 note + `test_reports/f34/**`。未写 `public/` / 产品码 / rules / 根 AGENTS / current-note。未起 dev、未触 offset 45/48、未碰人类 Cherry。
> 简报全文 = `ledger/s_b6_t1t8_brief.md`。

### (1) 工程过程

1. 读齐四锚原文（spec/topology/tasks/checklist 关键判据段）+ note 末段 + `ledger/s_b2_package.md` + `f34e/b6_live/REPORT.md` + `test_reports/_harness/README.md` + `f24gb/live_window/**` + AGENTS §4.13/§4.16。
2. 判定 T1（双叶）/ T8（多级）为共享核 4096 + 桥 8770 + `f34_eureka_guard` 的行为链 MDLT，**不需要 Cherry dev**（沿用历史 `b6_live` T2/T3 形态）；因此不消耗 offset 45/47/48。
3. 新增探针 `test_reports/f34/f34e/b6_live/s_b6_probe.py`（内建 110s case deadline、PROGRESS 心跳、精确 PID 清理）。
4. 经 F40 执行：T1 三次（run1 oracle 缺陷 / run2 守卫 blind=UNDECIDABLE / run3 canonical PASS）、T8 一次（PASS）。

### (2) 交接状态（三值）

| 项 | 三值 | 证据 |
|---|---|---|
| **T1 双叶（当前代码）** | **PASS（本叶 live）** | `test_reports/f34/s_b6_live/t1_run3/**`：A 静默 terminated+confirmed+idle（silence 65524ms）；B 文本 134→29492 且未终止；零 fallback；root user delta=0；F40 `20261107T030339Z_34276`，wall 77.6s |
| **T8 多级解链（当前代码）** | **PASS（本叶 live）** | `test_reports/f34/s_b6_live/t8_run1/**`：grandchild terminated；child 无误伤；child task part error+cancelReason → 恢复 `T3-CHILD-DONE`；零 fallback；root delta=0；F40 `20261107T030509Z_35456`，wall 36.5s |
| 红先证 / 器械自检 | **成立** | 两案反事实断言均触发 AssertionError；T1 frames=418、T8 frames=52/connected=true；`observations_made=true` |
| root-auto 真实模型 | **当前不可判定** | 未做、未用 fake 冒充 |
| N6 / N7 / N13 / T3-5 node-scope | **待人类** | 未改判 |
| **CP-f34-2 / f34** | **未宣称闭合** | 本叶只补 T1/T8 子项；不外溢 |

### (3) 最终结果 / 接续入口

- 事件：T1 run1 = oracle 误用 `decision.target`（事件实际顶层 `sessionId`），非产品结论；T1 run2 = 守卫全程 stream blind（23×undecidable、0 arbitration）→ **UNDECIDABLE（器械未接通），非产品红**；run3 将 tick 调 5000ms（stale 15s）后稳定。两轮均原样保留于 `t1_run1/`、`t1_run2/`。
- 资源：T1 avail min 10087MB / child RSS 88MB；T8 avail min 9813MB / child RSS 80.6MB；均未触 6144 / 1024 门。守卫按自身 PID 清理，无残留；共享面 owner 前后不变（4096=9892 / 8770=11180 / 23333=16492）。
- 残余（装置层，不改产品判据）：共享核 SSE 心跳稀疏导致守卫启动期 blind 约 50–65s；建议后续调大 tick 或补连接过渡事件。
- 接续：CP-f34-2 仍差 root-auto 真实 provider 样本（或人类裁定）+ N6/N7/N13 裁决 + 人类 final [V]。**不得**把本叶 T1/T8 PASS 写成 f34 / CP-f34-2 闭合。
