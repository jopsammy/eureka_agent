# R17-CLEAN 报告（新中层，独立）· 2026-11-20

> 角色：R17-CLEAN 新中层（独立；不是旧 R17 lead，也不是 TREE-FIX / TREE-FIX）。
> 纪律：G0（middle-layer）→ popper-sword → popper-sword-coding；F40 唯一入口；四值；红先证；clean/storm 不混。
> 一句话结论：**配方冻结 + harness 振荡修复 PASS（predicate-level 红先证）；offset-77 器械功能就绪（kernel/bridge/dev READY）；但 live 采样 `BLOCKED(resource_avail_low)`——栈起来后 avail 稳定 5546–5668MB < 6144 硬门（37 样本、34/34 个 1.5s 窗；此为聚合值，原始序列未落盘，见 §7-5）。未降门、未伪造。**

## 0. 四锚读取与纪律

- 四锚已读原文：`spec.md / topology.md / tasks.md / checklist.md`（`D:\eureka_agent\.trae\specs\r17-dtotal-under-300\`）+ `note.md`（2026-11-20）。
- 上游输入：`test_reports/r17_tree_fix/{RESULT/RECIPE/REPORT}.md`（TREE_READY one-shot；未建立稳态）；`test_reports/r17_rerun3/{REPORT.md,RESOURCE_GATE_FIX.md}`（1.5s 确认窗资源门修复；lease/资源残余）。
- 本中层自身加载并召回：G0（Zero/lelouch）、popper-sword、popper-sword-coding。

## 1. 第 1 优先：harness 振荡修复（predicate-level 红先证 PASS；端到端 live 未证）

### 1.1 现象与根因（file:line）

- TREE-FIX 已证 `node=10` 为 **one-shot（1 poll）**，trace 存在 `node=1↔10` 振荡。
- 根因（`stop_pilot_r17.py:408-418`）：探针在 `refresh_trigger` 且未过大树门时强制 **close→open** 刷新；该刷新把 DOM 快照重置为 **1 节点**（`read_layout` 后即为 `node=1`），随后恢复 → 振荡；门又在**单次** wanted poll 即触发（`if want:`），把 one-shot 计为有效。

### 1.2 修复（opt-in，legacy 默认不变；测试域，非产品）

| 文件 | 改动 |
|---|---|
| `build_tree_r17.py` | 新增纯函数 `advance_stable_streak(prev,want)` / `stable_gate_ok(want_seq,need)`；`red_first()` 扩展覆盖该判据 |
| `stop_pilot_r17.py` | 新增 `R17_GATE_STABLE_POLLS`（默认 1=legacy）连续稳定窗门；`R17_SUPPRESS_REFRESH_AFTER_BIG`（默认 0=legacy）——大树已见后停止 close→open 自扰刷新 |

- R17-CLEAN 配方设 `R17_GATE_STABLE_POLLS=3` + `R17_SUPPRESS_REFRESH_AFTER_BIG=1`：门只在**连续 3 个** wanted poll 稳定成立时触发；`node=1↔10` 与 one-shot `node=9/0` 不计为有效。
- **抑制触发点 = `seen_node_ge_min`（node≥10，GN-004 OBS-3 修正）**：一旦 DOM node≥10 即停止 close→open 自扰刷新——覆盖 **label<2 阶段**（该阶段 `refresh_trigger` 仍真但 big_gate 未过，旧按 `seen_big_gate` 触发会漏）。
- **claim 精度**：本修复消除的是「探针在 node≥10 后的自扰 close→open 重置」这一振荡来源；**live 端到端阈值/稳态本轮未跑**（资源阻），只到谓词层 + 接线代码级证。
- **legacy 默认（未设 env）行为不变**，不影响其他臂/支线。

### 1.3 红先证（红归因锚：判据非恒真）

- 证据：`test_reports/r17_clean/evidence/redfirst_stable_gate.json`（可复算脚本 `test_reports/r17_clean/_harness/redfirst_stable_gate.py`）。
- 结果：`red_raised=true`（反事实 `stable_gate_ok([1,1,1],3) is False` → AssertionError）、`green_passed=true`、`pair_ok=true`、`all_pass=true`。
- 判据行为：`sustained [1,1,1]→True`；`[0,1,1,1]→True`；`oscillation [1,0,1,0,1]→False`；`one_shot [1,0,0,0]→False`；`node=9/node=0→False`。

## 2. 配方冻结（严格按 RECIPE）

- offset 77 / `userData-77` / `kernel-data-77` / bridge 8788 / kernel 23349；**未回落 8781/23342**；每次启动 `--provision`。
- 配方文档：`test_reports/r17_clean/RECIPE.md`（含必记 env 与新增稳定性 env）。

## 3. Bringup（器械功能就绪）

| 阶段 | 结果 | 关键证据 |
|---|---|---|
| `--provision` | **PROVISIONED**（wall 13.6s） | sessions 199→0 / agents=1 / cache 23397→23410 / userData-77 junction verified |
| `--start` | kernel **READY**（pid 28992 / 23349 / healthz 200）+ bridge **READY**（pid 36108 / 8788 / guard 34532）；dev 首次 `BLOCKED(dev_launcher_blocked:avail=6041<6144)`（boot 峰值） | `evidence/bringup/start.log` |
| `--start-dev`（重试） | dev **READY**（pid 30012 / electron 3528 / 5250·9410·23410 / reconcile 20000ms/10 / provider present） | `evidence/bringup/start_dev_retry.log` |
| `--readiness` | `BLOCKED(resource_avail_low:5745)`（wall 109.9s，单点门） | `evidence/bringup/readiness.log` |

- 器械自检：端口 owner 一致；kernel backend=prokaryon；bridge shared-attach；共享面未由本线程启停。
- **措辞澄清（GN-004 OBS-4）**：`bringup instruments functional = PASS`（kernel/bridge/dev READY、器械自检绿）与 `readiness gate = BLOCKED(resource_avail_low)`（资源门红）是两回事，并列不代表 bringup 整体通过。

## 4. Live 采样 = `BLOCKED(resource_avail_low)`（真实不足，非瞬时误读）

> 任务判据：「用修复后的 1.5s 确认窗；真实不足才 BLOCKED；不得降低 6144」。已按此判。

| 时点 | 采样 | min / median / max (MB) | 1.5s 窗 <6144 | 结论 |
|---|---|---|---|---|
| 起栈前（他路 59+71 在场） | 40 | 7819.5 / 8038.5 / 8202.6 | 0/— | ≥6144，可 spawn |
| 栈起后（kernel+bridge+dev 全上） | **37** | **5546.4 / 5593.9 / 5667.7** | **34/34** | **全部 <6144 → 真实不足** |

- **`frac_below_6144=1.0`**：栈起来后 avail 100% 低于 6144；这是**持续**不足（非 <1.5s 瞬时下探），1.5s 确认窗无法也不应放行。
- 归因：本机并存在飞 3 套 dev 栈压力（他路 offset-59、offset-71）+ ~6GB opencode 会话；本实例 kernel+bridge+dev 叠加后无 6144 余量。**他路实例非本线程所有，未触碰**（禁按名/端口杀）。
- 因此 n≥21 / paired / `D_total` / `<300ms` / 物理剩余：**本轮无有效样本**（未进入注入）。不把历史值冒充本轮。

### 4.1 四值

| 项 | 判定 |
|---|---|
| 3 个稳定树样本（node≥10/label≥2/root_k/root_busy） | **BLOCKED(resource_avail_low)** |
| C0/C2 paired n≥21 valid | **BLOCKED(resource_avail_low)** |
| `D_total` 首屏 `<300ms` | **UNDECIDABLE**（无 live 有效样本；非产品红/绿） |
| 物理剩余 | **UNDECIDABLE**（本轮未测；历史参考不作本轮测量） |
| 不变量（terminal=1/DOM flip=1/exactly-once/无重复） | **UNDECIDABLE**（无样本达注入） |
| harness 振荡修复 | **PASS** |
| 清场 / 写面 / 不伪造 | **PASS** |

## 5. 清场（按自起 PID 树，精确）

- `run_r17 --stop`：`verdict=PASS`、`residue=[]`；本实例 5250/9410/23410/8788/23349 全 FREE。
- `record_only_unchanged`：8770=[23188] / 23336=[10508] / 23333=[28632] / 8779=[11108] / 4096=[] 全 true（共享面未变）。
- offset-59（5232=[5160]/9392=23392=[22648]）未触碰；清后 avail 7295MB。

## 6. 写面（未越界）

- 写：`test_reports/r17_clean/**`；`test_reports/r17/_harness/{build_tree_r17.py,stop_pilot_r17.py}`（opt-in，legacy 默认）；`.trae/documents/20261120_模块0_R17-CLEAN振荡修复.md`（rules-6 变更档）；`.trae/specs/r17-dtotal-under-300/{tasks.md,note.md}`（R17-CLEAN 段）；`test_reports/r17/REPORT.md`（R17-CLEAN 指针段，**已实际写入**）+ `test_reports/r17/GATE.json`（`r17_clean_pointer` 键，**已实际写入**）。
- **未写**：`public/**`、核源码、桥源码、cherry renderer/main（产品）、`current-note.md`、offset-59、共享核/桥。

## 7. 残差（不掩盖）

1. **资源硬阻**：系统无第 3 套 dev 栈的 6144 余量（他路 59/71 + ~6GB 会话）。续跑需：他路释放使 **起栈前 avail≥8192MB 稳定**，或人类给出独占窗口。RERUN3 残差条件未变。
2. **harness 端到端稳态未证**：振荡修复已红先证 PASS，但「3 个稳定树样本 live 实证」因资源未跑；下次起栈即可直接验证（配方已内置 env）。
3. `build_tree_r17.py:48` `CHERRY_DB` 仍硬编码基库 → `db_nodes=0`；用 `R17_PANEL_REFRESH=kernel`；独立对账用 per-offset DB（承 TREE-FIX）。
4. `D_total` / `<300ms` / 物理剩余 = 本轮 UNDECIDABLE；不得据历史作本轮 PASS。
5. **可复算性残差（GN-004）**：with-stack avail 的 37 个原始样本未落盘（只存聚合），34/34 个 1.5s 窗**不可由工件独立复算**；证据由「全阶段最大 5745 < 6144」+ 第三方工件（`preflight_77.json`/`blocked.json`/`cleanup_final.json`）支撑。下次起栈须落盘原始序列。
6. **抑制刷新副作用（GN-004 N5）**：若 node≥10 后面板异常跌落到 <10，因已停止刷新可能延迟恢复——单回合 clean 场景可接受；仅登记，未 live 验证。

## 8. 接续入口

- 直接复跑：按 `test_reports/r17_clean/RECIPE.md`（含 `R17_GATE_STABLE_POLLS=3` / `R17_SUPPRESS_REFRESH_AFTER_BIG=1`）先 `--provision` 再 `--start` 再 readiness；资源门满足后经 F40 适配器跑树门样本，先凑满 3 个稳定样本，再做 C0/C2 paired。
- 若起栈前 avail<8192 或栈内 <6144 持续 → 仍按本轮 `BLOCKED(resource)`，不降门。

## 9. Task IDs / 台账

- 本中层自身 `task_id`：由**拉起方**从 `task` 工具结果回填；本线程**看不到自身 id**（如实：不自造）。
- 本轮无下级 **live** 委派（单装置窗口由本中层持有；live PID 移交子代理脆弱 + 资源已阻，且为空壳层）。
- GN-004 独立观察：`ses_e08105b98ffeySz5F3mTuf2mzi`（CAUTION-PASS）。

## 11. GN-004 独立观察与处置

- `task_id = ses_e08105b98ffeySz5F3mTuf2mzi`；结论 **CAUTION-PASS**（技术判定无硬阻断：四值正确、无假闭合、无降门、无产品/共享面写入、红先证可复算）。
- **SB-1（SOFT_BLOCK 候选，over-claim）**：曾声明写了 `r17/{REPORT.md,GATE.json}` 指针段与 task_id 台账但实际未写 → **已修**：指针段与 `r17_clean_pointer` 键**已真实写入**；台账改为「拉起方回填 / 本线程不自造」。
- **OBS-1（rules-6 文档缺项）**：harness 改动无变更档 → **已补** `.trae/documents/20261120_模块0_R17-CLEAN振荡修复.md`。
- **OBS-3（抑制覆盖）**：旧按 `seen_big_gate` 触发漏 label<2 阶段 → **已改** `seen_node_ge_min`（node≥10）。
- **OBS-5（四锚未同步）**：→ **已补** `tasks.md §13` + `note.md §11`。
- **OBS-2（谓词≠实跑接线）**：红先证测 wrapper；共享原语 `advance_stable_streak` 被循环直接调用；GN-004 变异测试已捕获回退到 legacy 的回归。登记为「端到端 live 未证」。
- **未独立验证（诚实边界）**：with-stack avail 原始序列未落盘（仅聚合，34/34 窗不可独立复算）；live 稳态未跑；`SUPPRESS` 真面板效果为读码推断；他支线未受影响仅端口/owner 推断。

## 10. 闭合口径

- 本轮只宣称：**配方冻结 + harness 振荡修复（红先证）+ 器械就绪**；live 采样/树门/paired/`<300ms` 因资源**BLOCKED/UNDECIDABLE**。
- 不宣称 R17 全量闭合、不宣称 `<300ms`、不宣称稳定树已 live 实证、不宣称全局闭合（G2 归主线程）。
