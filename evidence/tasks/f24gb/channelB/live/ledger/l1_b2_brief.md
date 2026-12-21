# L-1 · GB-B2 live 窗口叶（offset 47）· brief（三段交接 + 六值 + 复算 + 残余）

> **状态**：**本轮 live 执行完成；GB-B2 / GB1 未闭合**｜2026-11-07｜叶 = L-1（GB-B2 live 窗口叶）。
> **写面**：`test_reports/f24gb/channelB/live/**` + `ledger/b2_brief.md`（append §十）。**未写** `current-note.md` / `public/**` / 产品码 / rules / 根 AGENTS / offset 45/48。
> **纪律**：真实执行经 F40 唯一入口；单案 ≤120s；shard whole ≤250s（`--approved-overrun`）；step/stall 30s；资源门 avail≥6144、RSS<1GB。
> **结论级别**：六值登记，**不伪造 PASS**；TIMEOUT/BLOCKED/UNDECIDABLE 均为诚实登记。

---

## 一、四锚已读 + 前置门

- **四锚已读（原文）**：`spec.md` / `topology.md` / `tasks.md` / `checklist.md`（`D:\eureka_agent\.trae\specs\f24-golden-baseline\`，2026-11-07）。
- 同读：`ledger/b2_brief.md`（§九/§十）、`live/ledger/s_a1_brief.md`、`live/ledger/g2_r3_static_review.md`、`chains/**`、`run_case_override.py`、`run_b2_session.py`、`run_b2_todo.py`、`live_window/{README,launch_instance,preflight_offset,live_ports}`、`test_reports/_harness/README.md`、`AGENTS §4.13/§4.15/§4.16`。
- **前置**：offset 47 端口起始 FREE（dev 未运行）；`launch_instance.py --offset 47` → launcher_pid **31164**、实例 pid **23848**；`preflight_offset.py --offset 47` = **PASS 14/14**（`preflight_47_round3.json`）。
- 端口：vite **5220** / cdp **9380** / api **23380**；共享核 4096(pid 3300) / 桥 8770(pid 11180) 只读；人类 Cherry 23333(pid 16492) 未触碰。

---

## 二、任务 2 · G2 R3 探针修复 + 先红后证 + 重跑

- 按 `g2_r3_static_review.md` 方案 A：`run_b2_todo.py` ring6 改为
  `panel_present = panel_title OR (len(key_hits) >= 1 AND todowrite_excluded_from_message_stream)`；
  静态锚 = `MessageAgentTools/index.tsx:245-248`（TodoWrite 消息流恒 null）。
- 先红后证（探针内，真实 live）：
  - **RED**：`assert ghost_key in dom_body` → `AssertionError`（ghost_dom_hits=0）→ `panel.red.raised=true`。
  - **GREEN**：`assert len(real_key_hits) >= 1` → passed（3/3 命中）。
  - `panel.pair_ok = true`。
- 重跑 `b2-todo-g2`（F40）：**PASS**，wall 14.759s；ring6 `panel_title=false`、`key_hits` 3、`panel_present=true`；selfcheck ok；红先证 pair_ok（kernel + panel）。
- 证据：`adapter_runs/b2_todo_g2_round3_20261107/**`；`evidence/b2-todo-g2/probe_result.json`。
- **B01-G01 / CS-03 / case1：UNDECIDABLE → PASS**（R3 消除）。

---

## 三、任务 1 · round2 19 条 adapter-ready（`run_f13_offset.py`）

- 器械修复（均属 D-T2/D-T3，不改 oracle）：
  1. b3 注入改用 placeholder/enabled 选择器（原 `querySelector('textarea')` 命中错误 textarea）；
  2. `sys.modules` 别名使 `import f13_b3_lib` 命中已 patch 模块；
  3. verdict 读取限定声明 case dir + `since=run start`（防跨 case stale）；
  4. stdout tee 供无落盘 verdict 的探针回退解析。
- 结果（19）：**PASS 4**（B01-G03、B02-V05、B02-V07、B03-D04）、**FAIL 2**（B02-V02、B02-V03）、**UNDECIDABLE 1**（B04-F15）、**TIMEOUT 11**、**BLOCKED 1**（B05-E11）。

## 四、任务 1b · S-A1 新解锁 12 条（`run_case_override.py`）

- 器械修复：alias + 注入选择器 + heartbeat（修 STALL）+ stdout tee + verdict 限定 case dir/since。
- 结果（12）：**PASS 3**（B01-G05、B05-E08；另 B01-G01 计在 G2）、**FAIL 1**（B02-V09）、**UNDECIDABLE 4**（B01-G07、B03-D03、B03-D07、B04-F14）、**TIMEOUT 4**（B01-G06、B02-V14、B05-E06；B05-E06 同组）、**BLOCKED 2**（B02-V10、B03-D10，均硬编码人类 Cherry 23333）。

## 五、六值总表（本轮路径）

| 路径 | 六值 | 归因 |
|---|---|---|
| B01-G01 | PASS | G2 R3 修复后重跑 |
| B01-G03 | PASS | 4 工具超集 + echo + UI cards |
| B01-G05 | PASS | K2C=0 / cov=1.000 |
| B02-V05 | PASS | reject 等价 + ledger clean |
| B02-V07 | PASS | GN-004 hard-spawn |
| B03-D04 | PASS | concurrent delegation |
| B05-E08 | PASS | i7_channel_alive=true / health 200 |
| B02-V02 | FAIL | c1_u6_signal_row=False |
| B02-V03 | FAIL | stale SUB_ID；c1/c4 fail |
| B02-V09 | FAIL | B1_PASS=false |
| B04-F15 | UNDECIDABLE | verdict_entry=红 写 legacy root；抽取/选择器未核（D-T2） |
| B01-G07 | UNDECIDABLE | 导出包 ok，无二元 oracle |
| B03-D03 | UNDECIDABLE | case27 无二元 verdict；部分覆盖 |
| B03-D07 | UNDECIDABLE | e18 仅观测；e19 未跑 |
| B04-F14 | UNDECIDABLE | k2c_n=0 观测，无二元 verdict |
| B01-G04/B01-G06/B02-V04/B02-V06/B02-V08/B03-D01/B03-D02/B03-D05/B05-E01/B05-E02/B05-E04/B05-E06/B05-E09/B02-V14 | TIMEOUT | case deadline 120s |
| B02-V10/B03-D10 | BLOCKED | 硬编码人类 Cherry 23333 |
| B05-E11 | BLOCKED | 共享输出路径 + 共享桥压测，未 offset 安全化 |
| B01-G02 | — | 单轮子路径 PASS；多轮/长会话未执行 |
| B01-G08 | — | 三方对账未执行 |

## 六、计数 / 资源 / 墙

- 路径 65：PASS 7 / FAIL 3 / UNDECIDABLE 5 / TIMEOUT 14 / BLOCKED 25 / — 11。
- 点 136：PASS 25 / FAIL 6 / UNDECIDABLE 16 / BLOCKED 78 / — 11。
- 适配器 run 23 / case 38 / 累计 case wall ≈ 2051.7s；avail_min 7859.2MB；adapter RSS max 27.7MB；child RSS max 295.7MB；无 orphan。

## 七、复算命令

```powershell
# 1) 前置门
python -X utf8 test_reports/f24gb/live_window/launch_instance.py --offset 47
python -X utf8 test_reports/f24gb/live_window/preflight_offset.py --offset 47 --out test_reports/f24gb/channelB/live/preflight_47_round3.json

# 2) G2 R3 重跑（PASS）
python -X utf8 test_reports/_harness/test_entry_adapter.py --script test_reports/f24gb/channelB/live/run_b2_todo.py --script-arg --offset --script-arg 47 --case-id b2-todo-g2 --evidence-dir test_reports/f24gb/channelB/live/adapter_runs/b2_todo_g2_round3_20261107 --case-timeout-s 120 --whole-timeout-s 120

# 3) round2 单案（例：B01-G03）
python -X utf8 test_reports/_harness/test_entry_adapter.py --script test_reports/f24gb/channelB/live/run_f13_offset.py --script-arg --offset --script-arg 47 --script-arg --target --script-arg test_reports/f13_b3_case3_tools.py --script-arg --case-dir --script-arg case3_tools --case-id B01-G03 --evidence-dir test_reports/f24gb/channelB/live/adapter_runs/l1_B01_G03_20261107d --case-timeout-s 120 --whole-timeout-s 120

# 4) override 单案（例：B01-G05）
python -X utf8 test_reports/_harness/test_entry_adapter.py --script test_reports/f24gb/channelB/live/run_case_override.py --script-arg --target --script-arg test_reports/f13_b3_case7_tri_diff_v3.py --script-arg --case-dir --script-arg case7_tri_diff --script-arg --offset --script-arg 47 --script-arg --execute --case-id B01-G05 --evidence-dir test_reports/f24gb/channelB/live/adapter_runs/l1_shardS1_20261107 --case-timeout-s 120 --whole-timeout-s 250 --approved-overrun --approval-ref l1-b2-20261107

# 5) 重算 chains（幂等）
python -X utf8 test_reports/f24gb/channelB/live/update_l1_results.py
```

## 八、三段交接

### (1) 工程过程

1. 读四锚 + 全部必读；确认 offset 47 端口 FREE。
2. launch offset 47 + preflight PASS。
3. 修 G2 R3 探针（panel_present + panel red-first），经 F40 重跑 → PASS。
4. 修复 b3 注入选择器 / module alias / verdict 抽取 / heartbeat（D-T2/D-T3）。
5. round2 19 条分 9 组经 F40 执行；S-A1 12 条分 7 组经 F40 执行。
6. 折叠结果到 `chains/{path_status,point_chains,counts}.json`；写 `SUMMARY.md` 与本 brief。

### (2) 交接状态

- **本轮 live 执行完成；GB-B2 未闭合**。
- 路径：PASS 7 / FAIL 3 / UNDECIDABLE 5 / TIMEOUT 14 / BLOCKED 25 / — 11。
- 点：PASS 25 / FAIL 6 / UNDECIDABLE 16 / BLOCKED 78 / — 11。
- 仍 BLOCKED/UNDECIDABLE/待执行见 §九；**不宣称 B2/GB1/136 闭合**。

### (3) 最终结果

- 新增 PASS 7（B01-G01、B01-G03、B01-G05、B02-V05、B02-V07、B03-D04、B05-E08）。
- 真实 FAIL 3、TIMEOUT 14、UNDECIDABLE 5、BLOCKED 3（本轮新增阻断）。
- F40 证据：各 `adapter_runs/l1_*/**`（run summary + case 9 件）；无 orphan。

## 九、残余（不虚报）

- **不可解项维持**：B04-F07 case46 重启、B04-F16 d4b_regress、B05-E03 fixed SID、B05-E05 900s/baseline 端口、长窗未 shard 执行、缺失探针 3（B05-E12/E13/E15）。
- **本轮新增阻断**：B02-V10/B03-D10（e27/e28 硬编码人类 Cherry 23333）、B05-E11（共享输出/共享桥压测）。
- **事故**：e27 触发一次 403 到 23333（未建会话）；case40/56/57/62 b6/b7 save() 写 legacy `.trae` 证据根（run_f13_offset 未 patch b6/b7）。均已登记，未重跑。
- **待执行**：B01-G02 多轮/长会话、B01-G08 三方对账、长窗 12 shard（`long_shards.json`）、缺失探针 3。
- **下一步（按收益）**：① 为 b6/b7 加 offset EV patch（防遗留写面）；② 为 e27/e28 参数化 API base（23380）；③ 长窗 shard 入口实现后逐片 ≤120s；④ 补齐 B01-G02/B01-G08 专用探针。
