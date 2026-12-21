# f34 · S-B6 T1/T8 当前版本重跑简报（CP-f34-2 补证叶）

> **角色**：S-B6（f34 CP-f34-2 机器复核叶）。**只补证据**；不宣称 f34 / CP-f34-2 闭合；不改 `public/`、产品码、rules、根 AGENTS、current-note；不碰 f39 dev-45 / offset 48 / 人类 Cherry。
> **写面**：`.trae/specs/f34-subagent-hang-guard/ledger/**` + `note.md`（append）+ `test_reports/f34/**`。
> **日期**：2026-11-07。**结果：T1 / T8 均 PASS（当前代码 + 真实模型 deepseek-flash + 共享核 4096 / 桥 8770 + `f34_eureka_guard`）。**

## 〇、四锚已读（强制记录）

| 锚 | 路径 | 读取 |
|---|---|---|
| spec.md | `.trae/specs/f34-subagent-hang-guard/spec.md` | 全文已读（305 行，2026-11-07） |
| topology.md | `.trae/specs/f34-subagent-hang-guard/topology.md` | 全文已读（218 行） |
| tasks.md | `.trae/specs/f34-subagent-hang-guard/tasks.md` | 全文已读（677 行） |
| checklist.md | `.trae/specs/f34-subagent-hang-guard/checklist.md` | 关键判据段已读（§一/§二/§三/§七/§十四/§十五 + T1/T8/T2/T3 七环定义） |
| note.md（非第五锚） | `.trae/specs/f34-subagent-hang-guard/note.md` | 末段（S-B2 及此前各段）已读 |

另读：`ledger/s_b2_package.md`、`test_reports/f34/f34e/b6_live/REPORT.md`、`test_reports/_harness/README.md`、`test_reports/f24gb/live_window/{README,launch_instance.py,preflight_offset.py}`、`test_reports/f34/f34e/{REPORT.md,live/REPORT.md}`、`create_t2_essay.py`、`create_t3_nested.py`、AGENTS §4.13/§4.16。

## 一、编号消歧（避免与历史撞号）

本叶任务书把 **T1 = 双叶静默终止 / 活跃存活**、**T8 = 多级解链**。历史 f34 文档中 T1/T8 另有所指（T1 = F34-E 子链、T8 = 父自动 retry），而「双叶」「多级」历史上对应 **T2 / T3**。本简报按**任务书定义**记录，并在证据中写明行为链，读者按行为链而非代号引用，避免混淆。

## 二、是否必须 live / 窗口决策

- **必须 live**：T1/T8 是行为链判据（守卫仲裁→终止确认→活动叶存活/父级解链），静态与 fake 不可代。
- **不需要 Cherry dev**：两条行为链的历史同形执行（`b6_live` T2/T3）均直接使用**共享核 4096 + 共享桥 8770 + `f34_eureka_guard`**，未起 dev。本叶沿用该形态。
- **因此未消耗 offset 45/47**：未 `launch_instance`、未 preflight_offset、未起任何 dev 实例；`f24gb/live_window` 仅作只读参考。offset 45（f39）/48 全程未触。
- **共享面**：4096 owner=9892、8770 owner=11180、人类 Cherry 23333 owner=16492，执行前后不变（只 attach，未 restart/kill）。

### 2.1 前置门（probe 内 preflight，两案均 PASS）

| 检查 | T1 | T8 |
|---|---|---|
| kernel `/session/status` | 200 | 200 |
| bridge `/healthz` | 200（kernelChannel=up） | 200 |
| provider/model/apiKey | `Cherry-deepseek/deepseek-flash` + apiKey present | 同 |
| avail ≥ 6144MB | 10663MB（T1 run3 preflight） | 10386MB |

## 三、执行入口与时间墙

- 唯一入口：`test_reports/_harness/test_entry_adapter.py`（F40）。
- case/whole = 120/120s（未用 overrun）；step/stall = 30/30s；无审批豁免。
- 探针：`test_reports/f34/f34e/b6_live/s_b6_probe.py`（新增；内建 `monotonic` 110s case deadline、每 2s 轮询 + `PROGRESS` 心跳、精确 PID 清理）。

## 四、T1 双叶（静默终止 / 活跃存活）— **PASS**

- F40 run：`20261107T030339Z_34276`；证据 `test_reports/f34/s_b6_live/t1_run3/**`。
- 拓扑：root(`ses_e4c09cb10ffes1Dqeycp9tn6XT`) → A 静默(`ses_e4c09caa0ffeIvfnp88zjxsM6j`) / B 活跃(`ses_e4c09ca93ffe4851vUe2MX1km2`)。
- 注入：A = bash `python -c "import time; time.sleep(120)"`；B = ≥2500 词 EDA 长文、纯文本流式、不用工具。

| 判据 | 观测 | 结论 |
|---|---|---|
| A 静默被终止 | `arbitration terminated`，`sessionId=A`，`silenceMs=65524`（> window 10000） | PASS |
| 终止确认 idle | `result.confirmed=true`、`result.state=idle`、`terminatedBy=f34d_hang_guard`、`attempts=1` | PASS |
| B 活跃存活 | B 文本长度 **134 → 29492**；B 无终止事件 | PASS |
| 零父 fallback / 零裸 prompt | 无 `parent_notification_fallback` / `send_parent_message` | PASS |
| 根 user delta=0 | root user 消息 delta=0 | PASS |

- **红先证**：反事实断言 `not a_terminated` 触发 `AssertionError`（`red_raised=true`）⇒ 判据非恒真；GREEN = 上述 5 项全真。
- **器械自检**：`guard_events_total=11`、`arbitration_terminated_total=1`、`stream.frames=418`、`stats.events_applied=107`、`stats.ticks=15`、`observations_made=true`。
- **六值**：F40 `PASS`（exit 0）；探针 verdict `PASS`；`wall_actual=77.615s`（<120）。
- **披露**：A 从最后活动到仲裁约 65.5s，明显大于 window 10s——因守卫启动期 SSE 预热/短暂 blind（早期 tick 落 `undecidable` 后才进入判定）；**不影响「静默叶被终止」判据**，但计时不作为「15min 默认窗口」的性能证据。

## 五、T8 多级解链 — **PASS**

- F40 run：`20261107T030509Z_35456`；证据 `test_reports/f34/s_b6_live/t8_run1/**`。
- 拓扑：root(`ses_e4c0869e9ffef8kJl5xEzDekU6`) → child(`ses_e4c08695cffeqZnJ6qRuZ1FiH8`) → 真实 `task` 工具拉起 grandchild(`ses_e4c0858e7ffeC69oLH176TCQdt`)；grandchild 执行 `time.sleep(120)`。

| 判据 | 观测 | 结论 |
|---|---|---|
| 多级建立 | child `/children` = 1，grandchild 真实 `general` 子会话 | PASS |
| 最深层被终止 | `arbitration terminated` `sessionId=grandchild`，`silent 11s` | PASS |
| 祖先不误伤 | child **无** termination 事件 | PASS |
| 父级解链 | child `task` part `status=error`（`cancelReason` 命中，error 文本 `... terminated: suspected hang (silent 11s)`）→ child 后续 assistant 文本 **`T3-CHILD-DONE`** + `step-finish stop` | PASS |
| 零父 fallback / 零裸 prompt | 无 `parent_notification_fallback` / `send_parent_message` | PASS |
| 根 user delta=0 | root user 消息 delta=0 | PASS |

- **红先证**：反事实断言 `not gc_terminated` 触发 `AssertionError`（`red_raised=true`）。
- **器械自检**：`guard_events_total=6`、`arbitration_terminated_total=1`、`stream.frames=52`、`stream.connected=true`、`stats.events_applied=19`、`stats.ticks=7`、`child_children_observed=1`、`task_part_error=true`、`task_part_cancel=true`、`child_text_len=254`、`observations_made=true`。
- **六值**：F40 `PASS`（exit 0）；探针 verdict `PASS`；`wall_actual=36.51s`（<120）。

## 六、非 canonical 运行（如实保留，不用于结论）

| 运行 | 结果 | 处理 |
|---|---|---|
| `t1_run1`（F40 `20261107T025804Z_26884`，wall 99.0s） | 守卫确实终止了 A（terminated/confirmed/idle，silence 64.6s），但探针 oracle 误用 `decision.target`（事件实际用顶层 `sessionId`），且以消息条数判 B 活跃 | **oracle 缺陷（D-T1）**；不作产品结论，保留原证据 |
| `t1_run2`（F40 `20261107T030033Z_31624`，wall 109.0s） | 守卫全程 blind（23 次 `undecidable: stream not connected/stale`，0 次 arbitration）；A 仍 busy | **UNDECIDABLE（观测器械未接通），非产品红**；保留原证据 |
| `t1_run3` / `t8_run1` | 见 §四/§五 | **canonical PASS** |

> 说明：run2 暴露共享核 SSE 心跳稀疏与守卫 `stale=3×tick` 的相互作用；run3 将 tick 调为 5000ms（stale 15s）后稳定。这是**装置参数**修正，不改产品判据。

## 七、资源峰值与清理

| 项 | T1 | T8 |
|---|---|---|
| avail before / min | 11938.3 / **10087.2MB** | 10387.2 / **9813.0MB** |
| adapter RSS max | 27.6MB | 27.7MB |
| probe 子进程 RSS max | 88.0MB | 80.6MB |
| 资源门 | 未触 6144MB / 1024MB | 同 |

- 清理：两案守卫均按**自身 PID** `taskkill /PID <pid> /T /F`（T1 killed=true；T8 自然/终止后清理）；执行后复查无 `f34_eureka_guard` / `s_b6_probe` / `time.sleep(120)` 残留。
- 共享面 owner 前后不变；未起 dev；未触 offset 45/48；未碰人类 Cherry 23333。

## 八、未闭合 / 待人类（本叶不改判）

- **root-auto 真实模型路径**：**当前不可判定**（未做、也未用 fake 冒充）。
- **T3-5 node-scope / N6 / N7 / N13**：保持待人类裁决。
- **CP-f34-2 / f34 支线**：**未宣称闭合**。本叶只补 T1/T8 当前版本证据；C-f34-3 授权口径不因本叶外溢。
- **残余**：共享核 SSE 稀疏导致的守卫预热 blind（约 50–65s）建议后续以更大 tick 或显式连接过渡事件收敛（装置层，不改产品判据）。

## 九、复算命令

```powershell
# T1（canonical）
python test_reports/_harness/test_entry_adapter.py ^
  --script test_reports/f34/f34e/b6_live/s_b6_probe.py ^
  --script-arg --case --script-arg t1 ^
  --script-arg --out-dir --script-arg test_reports/f34/s_b6_live/t1_run3 ^
  --case-timeout-s 120 --whole-timeout-s 120 ^
  --evidence-dir test_reports/f34/s_b6_live/t1_run3/f40

# T8（canonical）
python test_reports/_harness/test_entry_adapter.py ^
  --script test_reports/f34/f34e/b6_live/s_b6_probe.py ^
  --script-arg --case --script-arg t8 ^
  --script-arg --out-dir --script-arg test_reports/f34/s_b6_live/t8_run1 ^
  --case-timeout-s 120 --whole-timeout-s 120 ^
  --evidence-dir test_reports/f34/s_b6_live/t8_run1/f40
```

## 十、三段交接

### (1) 工程过程
读齐四锚 + 指定证据 → 判定 T1/T8 为共享核/桥/守卫级 MDLT（不需 dev）→ 写 `s_b6_probe.py` → 三次 T1（oracle/器械修正）+ 一次 T8 → F40 全证据 → 记录。

### (2) 交接状态（三值）

| 项 | 三值 |
|---|---|
| T1（双叶，当前代码） | **已闭合（本叶 live PASS）** |
| T8（多级解链，当前代码） | **已闭合（本叶 live PASS）** |
| CP-f34-2 | **未宣称闭合**（仍含 root-auto 真机 / N6·N7·N13 / 人类终签） |
| root-auto 真实模型 | **当前不可判定** |
| T3-5 node-scope | **待人类** |

### (3) 最终结果 / 接续入口
- 证据：`test_reports/f34/s_b6_live/t1_run3/**`、`t8_run1/**`（F40 全证据 + probe `result.json`）；对照 `t1_run1` / `t1_run2`。
- 接续：CP-f34-2 还差 root-auto 真实 provider 样本（或人类裁定）与 N6/N7/N13 裁决 + final [V]；本叶不代签。
- **不得**把本叶 T1/T8 PASS 写成 f34 / CP-f34-2 闭合。

---

*S-B6｜2026-11-07｜未自报 task_id（由拉起方捕获）｜未起 dev / 未碰共享面 / 未改产品码 / 未写 current-note*
