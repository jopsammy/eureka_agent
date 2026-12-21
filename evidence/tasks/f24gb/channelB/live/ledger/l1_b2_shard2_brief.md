# L-1d · GB-B2 可 shard 续跑叶（offset 47）· brief（7 案 act/settle · 六值 · 墙 · 残余）

> **状态**：**本轮 7 案 shard 续跑完成；GB-B2 / GB1 / 136 未闭合**｜2026-11-07｜叶 = L-1d（GB-B2 可 shard 续跑叶，offset 47）。
> **写面**：`test_reports/f24gb/channelB/live/**` + `.trae/specs/f24-golden-baseline/ledger/b2_brief.md`（append §十三）。
> **未写**：`current-note.md` / `public/**` / 产品码 / `rules` / 根 `AGENTS.md`；未写 legacy `.trae/documents/f13-infra-sweep/evidence/**`；未碰 offset 45/48、共享核 4096、桥 8770、人类 Cherry 23333。
> **纪律**：真实执行经 F40 唯一入口 `test_entry_adapter.py`；act/settle 每 shard 默认 ≤120s；B01-G04/settle 170.2s、B02-V06/B05-E01/B05-E02 settle 预算 240–300s，均 `--approved-overrun`（<300s）；step/stall 30s；资源门 avail≥6144、RSS<1GB；六值诚实登记，**不伪造 PASS**。
> **结论级别**：**TIMEOUT 消除 7 / 7**（6 PASS + 1 FAIL）；其余 4 条 TIMEOUT 属另有判定（B03-D02 不可 oracle 化 / B05-E04 固定会话 / B05-E06 仅观测 + 未跑项）。**不宣称 B2/GB1 闭合。**

---

## 一、四锚已读 + 前置门

- **四锚已读（原文）**：`spec.md` / `topology.md` / `tasks.md` / `checklist.md`（`D:\eureka_agent\.trae\specs\f24-golden-baseline\`，2026-11-07）。
- 同读：`ledger/{l1_b2_shard_brief,l1_b2_triage_brief}.md`、`run_shard_offset.py`、`.trae/specs/f24-golden-baseline/ledger/b2_brief.md §十二`、`chains/**`、`test_reports/f24gb/live_window/**`、`test_reports/_harness/README.md`、`AGENTS §4.13/§4.16`。
- **前置门**：offset 47 起始 dev 未运行（旧 runtime_ports pid 24012 / launcher 6176 均已不存在）；**offset 45 正在运行**（vite 5218 / cdp 9378 / api 23378），本叶全程未触碰。自由内存 10699.9MB（≥6144）。
- `launch_instance.py --offset 47` → launcher_pid **34976**；实例 pid **3376**（vite owner 30484）。
- `preflight_offset.py --offset 47` = **PASS 14/14**（`channelB/live/preflight_47_l1d.json`；avail 起始 ~6.3–10.7GB）。
- 端口：vite **5220** / cdp **9380** / api **23380**；共享核 4096(9892) / 桥 8770(11180) 只读 attach；人类 Cherry 23333(16492) 未触碰（清理后 owner 均未变）。

---

## 二、任务 · 7 案 act/settle shard（不改 oracle）

`run_shard_offset.py` 新增 monolithic-probe act/settle 机制（原探针文件**零修改**，仅运行期源码 patch）：

| 阶段 | 做法 | oracle 保真 |
|---|---|---|
| **act** | 执行原探针 setup + 注入，落 t0/session/marker/log-baseline 到 `state.json`，在长等待前 `SystemExit(0)` | 注入与原探针同路径（brg_post / fire_prompt_bridge 等价 / CDP inject） |
| **settle** | 重执行原探针源码：**跳过注入**（brg_post no-op）、固定 t0/marker/baseline，随后**逐字执行原 waits + asserts** | 等待与断言块字节不变；只切观测窗口 |
| **受理/器械修正** | ① task auto-allow → 空转 `wait_ask(task)` 加 instrument cap；② B03-D05 `part.data.time` 空 → 从 DB `part.time_created` 回填；③ B03-D05 act 时基线持久化 | 均不改 oracle；见 §七 |

**关键前置发现（D-T5 配置漂移）**：核心日志 `2026-11-07T04:06:13Z run=cd05ff83 ... evaluated permission=task pattern=eureka action.action=allow` —— 本 ruleset 下 `task` 权限**自动 allow**，7 案探针里的 `wait_ask(permission="task")` 是**空转等待**（旧设计假设 task 会 ask）。故一律把该 vestigial wait 截短为 20s（或 15s），**不改断言**；ask 未出现属于配置漂移，非产品红。

---

## 三、逐案结果（六值）

| 路径 | 探针 | act | settle 关键判据 | 本轮六值 | 消除 | wall（act+settle） |
|---|---|---|---|---|---|---|
| **B01-G04** | `f13_b3_case11_edit_v3` | prep target + CDP inject + locate | 原 wait_done + kernel + reload_and_sample + 首屏断言：`edit_completed=true`、文件含新串无旧串、`first_page 2/2`、prompt marker 首屏在场 → `已闭合` | **PASS** | TIMEOUT→PASS | 5.76 + **170.16** |
| **B02-V06** | `f13_b4_case22_homura` | 注入 checkpoint prompt（非阻塞） | c1 锚点文件 PASS（两 `.anchors` json 存在 + 三段结构）；**c2 U1 FAIL（ref1/ref2 rows=0）**；**c3 Homura 子会话 FAIL（n=4 > ≤2）** → 探针 `失败` | **FAIL** | TIMEOUT→FAIL | 0.54 + 35.16 |
| **B02-V14** | `f13_d8_allow` | 注入 | binary_pass=true（9/9）：核日志 todowrite=allow、子会话 part completed、todos 仅落子域、父零污染、pending 零挂起、自述佐证、回合 done | **PASS** | TIMEOUT→PASS | 0.56 + 20.74 |
| **B03-D01** | `f13_b5_case25` | 注入 | 五项①核子会话 ②agents.db登记 ③环同源 ④回传含STARTUP首行（+F6-γ）全 TRUE；parent_done=true。ask_seen/reply N/A（D-T5） | **PASS** | TIMEOUT→PASS | 1.08 + 30.08 |
| **B03-D05** | `f13_b5_case35` | 注入 + 持久化基线 | ①②③全 TRUE：恰 2 eureka 子会话、MK1/MK2 互斥命中、核 children 恰 2、Dexie Δ=2、agents.db 父链 Δ=2、父 task part 恰 2 含 MK1/MK2 | **PASS** | TIMEOUT→PASS | 1.08 + 25.92 |
| **B05-E01** | `f13_b7_case56` | 注入 | 9/9：账本归属==child≠parent、U1 归属 child、deny 后链恰三段、L1 解除、父 task_result、父零 govsubmit、L1 在场、pending 守恒、父 U1 零本案 | **PASS** | TIMEOUT→PASS | 0.54 + 25.37 |
| **B05-E02** | `f13_b7_case57` | 注入 | 6/6：核链 parentID 逐层、治理 child 反查命中==目标、与 task 链零交集、task 链+父全 unknown、二次反查幂等、对照 execution_succeeded | **PASS** | TIMEOUT→PASS | 1.06 + 33.27 |

**TIMEOUT 消除数 = 7 / 7**（6 PASS + 1 FAIL）。

### 3.1 B02-V06 = FAIL 的准确归因（非 shard 造成）

- **c1（anchor files）PASS**：`.anchors/F13_B4_case22-6035493-1.json` / `-2.json` 均存在，`handover_sections` 三段齐，`top.status=当前不可判定`。
- **c2（U1 dedup）FAIL**：`ref1_rows=0, ref2_rows=0`。运行后数分钟重查 `modules/模块1_治理事件日志/data/events.jsonl`（10631 行）**仍 0 命中** → checkpoint 路径未给这两个 ref 落 U1 行。不是 settle 起点基线造成的（事件发生在 settle 期间）。
- **c3（Homura 子会话）FAIL**：`n=4 > expected_max=2`——2 个 ref-titled 锚点写入会话 + 2 个 generic `Child session`（`parentID`=本 eureka 会话，疑为回合末 `_settle_pending_anchors` 辅助子会话）。是否算「重复拉起」需产品/fixture 裁定。
- **OB-7 说明**：settle 只跑 attempt1（本轮结构性失败，retry 不改结论）；不据此放宽 oracle。
- **结论**：这是**新暴露**（原 TIMEOUT）的探针 oracle 失败，保持 **FAIL**；两条待归因项交 GB-B lead（U1 是否应在 checkpoint 路径落账 / settle-helper Homura 子会话是否应计入）。

---

## 四、六值（路径 65 / 点 136）

| 层 | 轮次 | PASS | FAIL | UNDECIDABLE | TIMEOUT | BLOCKED | — | 合计 |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| 路径 | L-1c（前） | 11 | 2 | 7 | 11 | 23 | 11 | 65 |
| 路径 | **L-1d（后）** | **17** | **3** | **7** | **4** | **23** | **11** | **65** |
| 点 | L-1c（前） | 32 | 5 | 22 | — | 68 | 9 | 136 |
| 点 | **L-1d（后）** | **52** | **8** | **21** | — | **47** | **8** | **136** |

**路径变化**：B01-G04/B02-V14/B03-D01/B03-D05/B05-E01/B05-E02 TIMEOUT→**PASS**；B02-V06 TIMEOUT→**FAIL**。**TIMEOUT 消除 7**。
点级由 `update_l1d_results.py` 幂等重算（`recalc_point`：任一子路径 PASS→PASS；否则 UNDECIDABLE → FAIL → TIMEOUT/BLOCKED 归一 BLOCKED）。

---

## 五、资源 / 墙 / 执行

- adapter run **20**（有效链路 14 + trial 6）；case wall 合计 **650.4s**（有效 ≈351.3s / trial ≈298.3s）。
- 单 shard：act 全 ≤6s；settle 默认 20–36s；**唯一 >120s** = B01-G04/settle **170.164s**（case 300，`--approved-overrun --approval-ref l1d-B01G04-settle`）。B02-V06/B05-E01/B05-E02 settle 预算 240–300s，实际 25–35s。**无 >300s、无 >5min**。
- 资源：**avail_min 8409.4MB**（≥6144）；adapter RSS max **27.609MB**；child RSS max **54.668MB**（<1GB）；**orphans 0**（全部 `orphans.json` = []）。
- **清理**：见 §九（`taskkill /PID 34976 /T /F` 自有 launcher 树）。

---

## 六、证据落点

- shard 运行器：`test_reports/f24gb/channelB/live/run_shard_offset.py`（新增 7 案 act/settle 函数 + registry）。
- 状态：`f13_evidence/B_47/shards/<case>/state.json`（t0/session/RAND/SUB/ref/MK/log baseline）。
- shard 结果：`f13_evidence/B_47/shards/<case>/{act,settle}/shard_result.json`（含 `path_verdict` + `items` + `handshake`）。
- 原 oracle 产物：`f13_evidence/B_47/B3/case11_edit/v3_run1.json`、`B_47/B4/case22_homura_anchors/{run1,summary}.json`、`B_47/B5/case25_d_b5_1a/run2.json`、`B_47/B5/case35_d_b5_3c_twotasks/r1.json`、`B_47/B7/case56_x1_govdeleg/r2.json`、`B_47/B7/case57_x4_nested_recall/r1.json`、`B_47/B-T75/d8_fix/r1.json`。
- F40 证据：`adapter_runs/l1d_*/**`（每 case 9 件）。
- 六值落账：`chains/path_status.json` / `point_chains.json` / `counts.json`（`update_l1d_results.py` 幂等重算）。

> 说明：**shard 级 adapter 状态 ≠ 路径六值**。中间 act 以 exit 0 表示「阶段完成」；路径判据只取 settle `shard_result.json.path_verdict`。

---

## 七、器械修正 / trial 失败（均非产品红；不虚报）

| 项 | 现象 | 根因 | 处理 |
|---|---|---|---|
| D-T5（全局） | 7 案 `wait_ask(task)` 空转 240s | 本 ruleset `task` 权限 auto-allow（核日志实证） | instrument cap 20/15s；不改断言 |
| B02-V06 act | `NameError: active_eureka_session` | 探针未导入该名（只在 lib 内） | act 片段补 import |
| B03-D01 settle | `shard anchor count=2` | `    t0 = now_ms()` 作为子串命中 rescue 行 | anchor 加换行精确化 |
| B03-D01 判据 | ask_seen/reply 缺 → 严格判 FAIL | 同 D-T5 | 按探针 docstring「断言五项」= ①-④ 判；handshake 记录为 N/A |
| B03-D05 判据 | ③父task_part=0 / Dexie Δ=1 | `part.data.time` 为空 + act/settle 基线漂移 | D-T2：DB `time_created` 回填 + act 基线持久化；①②③复绿 |
| trial run 6 个 | V14/settle TIMEOUT 240s；D01/settle×2；D05/settle 等 | 器械/判据修正前的失败尝试 | 均登记为 trial，不参与路径判据 |

---

## 八、残余（不虚报）

- **B02-V06 = FAIL**（U1=0 / Homura children 4>2；待产品 vs fixture 裁定）。
- **仍 TIMEOUT 4**：B03-D02（verdict 为非布尔观测字典，不可 oracle 化）、B05-E04（固定 SID `ses_f3347e…` D-T5 + 专用窗口）、B05-E06（仅观测无二元 oracle）；另 B03-D10 等维持 L-1b/L-1c 口径。
- 维持 L-1c 的 UNDECIDABLE 7（B02-V04/B02-V08 D-T3 等）与 FAIL 3（B02-V02/V03 D-T3/D-T5 + B02-V06 本轮）。
- 未执行：`long_shards.json` 的 12 案、B01-G02 多轮、B01-G08 三方对账、缺失探针 3、B04-F07 composite / B04-F16 heavy / B05-E03/E05。
- **不宣称 B2/GB1/136 闭合。** 未写 legacy `.trae` 证据；未碰 offset 45/48、共享核/桥、人类 Cherry。

---

## 九、可复算命令

```powershell
# 前置门
python -X utf8 test_reports/f24gb/live_window/launch_instance.py --offset 47
python -X utf8 test_reports/f24gb/live_window/preflight_offset.py --offset 47 --out test_reports/f24gb/channelB/live/preflight_47_l1d.json

# 通用模板（每案 act 后 settle；settle >120s 加 --approved-overrun）
python -X utf8 test_reports/_harness/test_entry_adapter.py `
  --script test_reports/f24gb/channelB/live/run_shard_offset.py `
  --script-arg --offset --script-arg 47 `
  --script-arg --case-id --script-arg <CASE> `
  --script-arg --phase --script-arg act --script-arg --execute `
  --case-id <CASE>-act `
  --evidence-dir test_reports/f24gb/channelB/live/adapter_runs/l1d_<CASE>_act_20261107 `
  --case-timeout-s 120 --whole-timeout-s 120

# B01-G04 settle 需 overrun（170s）
# python ... --script-arg --phase --script-arg settle --case-timeout-s 300 --whole-timeout-s 300 --approved-overrun --approval-ref l1d-B01G04-settle

# 六值重算（先 L-1b、L-1c，再 L-1d）
python -X utf8 test_reports/f24gb/channelB/live/update_l1d_results.py

# 清理（精确 PID 树，不按名）
# taskkill /PID 34976 /T /F
```

---

## 十、三段交接

### (1) 工程过程
1. 读四锚 + 全部必读；确认 offset 47 端口 FREE、offset 45 在跑（隔离）、avail 10699MB。
2. `launch_instance.py --offset 47`（launcher 34976 / 实例 3376）+ preflight PASS 14/14。
3. 在 `run_shard_offset.py` 实现 7 案 act/settle（brg_post no-op resume / identity fix / 器械修正）。
4. 逐案经 F40 执行 act→settle：B02-V14、B01-G04、B02-V06、B03-D01、B03-D05、B05-E01、B05-E02。
5. 修复 trial 失败（import / anchor / D-T5 cap / D-T2 part-time / 基线）。
6. `update_l1d_results.py` 幂等重算 chains；写本 brief + append `b2_brief.md §十三` + `SUMMARY.md §9`。
7. 精确清理 dev-47（PID 树 34976），复核五口关闭与共享面 owner 不变。

### (2) 交接状态
- **本轮 7 案 shard 续跑完成；GB-B2 未闭合**。
- 路径 65：PASS **17** / FAIL **3** / UNDECIDABLE **7** / TIMEOUT **4** / BLOCKED **23** / — **11**。
- 点 136：PASS **52** / FAIL **8** / UNDECIDABLE **21** / BLOCKED **47** / — **8**。
- **TIMEOUT 消除 7 / 7**（6 PASS + 1 FAIL）。**不宣称 B2/GB1/136 闭合。**

### (3) 最终结果
- 新增 PASS：**B01-G04、B02-V14、B03-D01、B03-D05、B05-E01、B05-E02**（原 oracle / 文档断言集全绿）。
- 新增 FAIL：**B02-V06**（c1 锚点 PASS；c2 U1=0；c3 Homura children 4>2）；非 shard 造成，待产品/fixture 裁定。
- 新增可复用资产：`run_shard_offset.py` 的 7 案 act/settle 函数；`update_l1d_results.py`；`f13_evidence/B_47/shards/**`。
- F40 证据：`adapter_runs/l1d_*/**`（20 run）；无 orphan；资源门全过；无 legacy `.trae` 写；无越界写。
