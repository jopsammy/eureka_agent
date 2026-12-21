

---

## 2026-11-07 06:xx GB1 静态四路结果

> 人类 2026-11-07 指令已作为 CP-GB-0 进入执行授权；本节只记录 GB1 静态产物，不宣称 GB1 闭合。

| 路 | actual task_id | 结果 | 证据 / brief |
|---|---|---|---|
| GB-M1 | `ses_e4d338ed0ffe0dG12Hr9N7IRNx` | 37 增量（f39 8 / URSL 8 / f28 4 / f34 5 / f37 6 / f38 6）；f24 SHA-256 `5D26E63D...C4B0A`；静态审计 PASS；待实现 8 / 仅规划 2 | `ledger/semantic_map.delta.md` + `ledger/m1_brief.md` + `test_reports/f24gb/m1/**` |
| GB-A1 | `ses_e4d337c52ffeY2V2fUgJKkZv7U` | 34 片/腿：PASS 16 / FAIL 4 / BLOCKED 14；`L0-a/L2-c-1` D-T5、`L1-a-1` D-T5、`L0-d` D-T4；14 BLOCKED 为 1024MB 资源门（1536 例外仅人类批的两个重载面，本轮未全用） | `test_reports/f24gb/channelA/static/**` + `ledger/a1_brief.md` |
| GB-B1 | `ses_e4d336c08ffe8qx9O2MTOmanzc` | 65 路径（7 待重跑 + 58 未执行）/ 136 点（executed 15 + partial 13 + unexecuted 108；历史基线，不本轮 PASS）/ 18 孤立豁免；`mapping_verified=false`；静态审计 PASS | `test_reports/f24gb/channelB/registry/**` + `ledger/b1_brief.md` |
| GB-RT1 | `ses_e4d335eccffeEpJxvHsx3tR9Cl` | RT-F38 53（45 历史 PASS + 8 UNDECIDABLE）/ RT-F13 29 / RT-S5 16；去重 98；8 不可机判；`round_verdict=NOT_RUN`；静态审计 PASS | `test_reports/f24gb/redteam/registry/**` + `ledger/rt1_brief.md` |

### 关键残余 / 事故

- **A1 越界写**：首跑误用未打补丁的 f24 `run_l0.py`，覆盖 `test_reports/f24/channelA/L0/{L0-a,L0-b}.txt`（mtime 2026-11-07 05:39；summary/numbers/results/redproof 未动）。已改用 `test_reports/f24gb/channelA/static/` 的 patched runner；f24 只读基线完整性受损，须在 GB-F/对账时按 D-T2/D-T3 登记，不能把该两文件当未污染基线。
- **A1 14 BLOCKED**：默认 1024MB 资源门；1536 例外仅 cherry renderer-browser / web typecheck（人类批准）；其余（main/aiCore/m8/m9/m10/L2-c-2/d-1/R0*/Fva*）不得自行升 1536。需逐案重跑或登记残余。
- **B1**：`mapping_verified=false`；18 孤立豁免待 R-05/GN-004；108 点 / 58 路径未执行；复用前置门未执行。
- **RT1**：只做静态合并；98 案均 `NOT_RUN`（历史 PASS 仅 baseline）；8 案不可机判。

### 下一步

1. 逐案重跑 A1 的 14 BLOCKED（默认 1024；仅两个重载面可用已批 1536），或按残余登记。
2. GB-LIVE prep + inject 调度门；B2/RT2 按 65/136/98 注册表执行，A2 在 A1 静态残余可接受后执行。
3. M2 待 RT1/RT2；F1/F2 待三通道；V-GB-1/2/3 与 G2 未执行。
