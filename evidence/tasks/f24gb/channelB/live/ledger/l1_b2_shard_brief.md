# L-1c · GB-B2 长窗 shard 叶（offset 47）· brief（三段交接 + 14 案可行性 + 六值 + 复算 + 残余）

> **状态**：**本轮长窗 shard 复核完成；GB-B2 / GB1 未闭合**｜2026-11-07｜叶 = L-1c（GB-B2 长窗 shard 叶，offset 47）。
> **写面**：`test_reports/f24gb/channelB/live/**` + `.trae/specs/f24-golden-baseline/ledger/b2_brief.md`（append §十二）。
> **未写**：`current-note.md` / `public/**` / 产品码 / `rules` / 根 `AGENTS.md`；未写 legacy `.trae/documents/f13-infra-sweep/evidence/**`；未碰 offset 45/48、共享核 4096、桥 8770、人类 Cherry 23333。
> **纪律**：真实执行经 F40 唯一入口 `test_reports/_harness/test_entry_adapter.py`；默认单 shard ≤120s；2 个**不可再拆的原始 oracle 块**经 `--approved-overrun` 走 120–300s（各 149.5s / 154.2s，均 <300s）；step/stall 30s；资源门 avail≥6144、RSS<1GB；六值诚实登记，**不伪造 PASS**。
> **结论级别**：**TIMEOUT 消除 4 / 14**（2 PASS + 2 UNDECIDABLE·D-T3）；其余 10 保持 TIMEOUT + D-T4 归因 + 逐案 shard 可行性。**不宣称 B2/GB1 闭合。**

---

## 一、四锚已读 + 前置门

- **四锚已读（原文）**：`spec.md` / `topology.md` / `tasks.md` / `checklist.md`（`D:\eureka_agent\.trae\specs\f24-golden-baseline\`，2026-11-07）。
- 同读：`ledger/l1_b2_triage_brief.md`、`ledger/l1_b2_brief.md`、`ledger/s_a1_brief.md`、`chains/long_shards.json`、`run_f13_offset.py`、`run_case_override.py`、`ledger/b2_brief.md §十一`、`live_window/**`、`test_reports/_harness/README.md`、`AGENTS §4.13/§4.16`。
- **前置门**：offset 47 起始 dev 未运行（`runtime_ports_dev-47.json` 的旧 pid 32468 已不存在；五口 FREE）。`launch_instance.py --offset 47` → launcher_pid **6176**、实例 pid **24012**（vite owner 34520）。`preflight_offset.py --offset 47` = **PASS 14/14**（`preflight_47_l1c.json`）。
- 端口：vite **5220** / cdp **9380** / api **23380**；共享核 4096(pid 9892) / 桥 8770(pid 11180) 只读 attach；人类 Cherry 23333(pid 16492) 未触碰（清理后 owner 均未变）。

---

## 二、任务 1 · shard runner 实现（不改 oracle）

新增 `test_reports/f24gb/channelB/live/run_shard_offset.py`：**每个适配器 case 只跑一个 shard 阶段**，状态落 `f13_evidence/B_47/shards/<case>/state.json`，`shard_result.json` 记精确阶段/路径判据。

三种机制（原探针文件**零修改**，仅运行期适配）：

| 机制 | 适用 | 做法 | oracle 保真 |
|---|---|---|---|
| **逐轮函数调用 + 原汇总复算** | case20（6 轮）、case24（2 轮） | 导入原探针模块，按类型调用其 `direct_round`/`prompt_round`/`run_round`，用其原 `save()` 落盘；reconcile shard **逐字复算**原 `all(round.verdict=='通过')` | 每轮判据与汇总判据均为原函数/原文 |
| **内存源码切片 + 原终局断言块** | case10（20 轮）、case9（3 轮） | 运行期在内存里 patch 源码：固定 `RNDD`/`t0`/`sid`（state）、把轮循环改成切片、累计轮状态落 state、非终局 shard 早退；**终局 shard 执行原探针的 assert/reload 块（原文）** | 终局断言块字节不变；仅切观测窗口 |
| **D-T3 受理口短路** | case20/case24 的 contract 轮 | 治理受理返回 `data.ok=false / rejected=target_domain` 时立即结束（不再空转 420/480s 轮询），并把该轮记为「场景失效（D-T3）」 | 断言仍见 `final_status=None`；只跳过无意义轮询 |

**不可再拆的原始 oracle 块（诚实登记 >120s）**：

- `B05-E09/assert`：`reload_and_sample` 的 2×滚扫（页面 `scrollHeight≈46474`，300px/步 ≈155 步×0.4s）≈150s；wall **149.544s**，`--case-timeout-s 240 --approved-overrun`。
- `B01-G06/final`：同款 reload+sweep + join 断言；wall **154.164s**，`--case-timeout-s 240 --approved-overrun`。
- 二者**均 <300s**，无 >5min、无未批超墙。其余 shard 全部 ≤120s（最长 p3 **91.0s**）。
- `B05-E09/live` 的 `live_layer` 采样为**报告项**（不参与 verdict），slice 为 `sweep_rounds=1`（71.7s）；**终局 reload 采样保持原 2 轮不改**。

---

## 三、任务 2 · 14 案 shard 可行性与结果

| 路径 | 探针 | 本轮六值 | 卡点 | shard 可行性 / 处置 |
|---|---|---|---|---|
| **B05-E09** | `f13_b3_case10_longsession_v3` | **PASS** | 20 轮×~15s | ✅ 已消除：5×4 轮 shard + live/assert；原终局断言 `n_user=20 n_asst=20 mark=20/20 first_page 5/5 ui_subset=true` → `已闭合-首屏层` |
| **B01-G06** | `f13_b3_case9_golden_v3` | **PASS** | wait_done 240×3 + reload | ✅ 已消除：1+2 轮 shard + 原 reload/join 块；`join_four_faces=true`、R3 user prompt 首屏+滚扫在场 → `已闭合` |
| **B02-V04** | `f13_b4_case20_threetype` | **UNDECIDABLE（D-T3）** | wait_dom 150 + 2×poll 60 ×6 轮 | ✅ TIMEOUT 消除：6 轮独立 shard + 原汇总；4 合法轮 **通过**（da/dg/pa/pg），2 contract 轮因 target 域外被受理口正确拒收→`场景失效`；原 6 轮全通过 oracle 不可满足 |
| **B02-V08** | `f13_b4_case24_geass` | **UNDECIDABLE（D-T3）** | poll 480 + fire 600 | ✅ TIMEOUT 消除：2 轮 shard + 原汇总；两轮 contract target 均 `sandbox/public/**` 域外→受理口拒收，Geass 结构性不可达；非产品红 |
| B01-G04 | `f13_b3_case11_edit_v3` | TIMEOUT 保持 | wait_done 240 + reload | ◐ 可 shard（inject/locate ↔ wait+reload 两段，同 case9 家族）；本叶未实现（窗口预算） |
| B02-V06 | `f13_b4_case22_homura` | TIMEOUT 保持 | deadline 240 + fire 600 | ◐ 可 shard（fire / 锚点文件等待 / 断言）；未实现 |
| B02-V14 | `f13_d8_allow` | TIMEOUT 保持 | wait_ask 240 + deadline 360 | ◐ 可 shard（fire+ask+reply / child-done+断言）；未实现 |
| B03-D01 | `f13_b5_case25` | TIMEOUT 保持 | wait_ask 240 + wait_done 420 | ◐ 可 shard（inject+ask+reply / parent-done+断言）；未实现 |
| B03-D02 | `f13_b5_case26` | TIMEOUT 保持 | wait_ask 240 + wait_done 360 | ✗ 不可 oracle 化：verdict 为非布尔观测字典，shard 后仍取不出六值；需专用委派区 oracle |
| B03-D05 | `f13_b5_case35` | TIMEOUT 保持 | deadline 600 + wait_done 480 | ◐ 可 shard（inject+2×ask / parent-done+双 marker）；未实现 |
| B05-E01 | `f13_b7_case56` | TIMEOUT 保持 | wait_ask 150 + poll 240 + deadline 300 | ◐ 可 shard（inject+task-ask / awaiting+deny / L1-done+回传）；未实现 |
| B05-E02 | `f13_b7_case57` | TIMEOUT 保持 | wait_ask 240×2 + deadline/poll 420 | ◐ 可 shard（嵌套 ask / top done / GN-004 对照 / 反查）；未实现 |
| B05-E04 | `f13_b7_case62` | TIMEOUT 保持 | 分段 sleep + urlopen 90 + reload/replay | ✗ as-is 不可 shard：硬编码固定 SID `ses_f3347e…`（D-T5 + 固定会话禁令）+ 专用窗口 |
| B05-E06 | `f13_t9ob28_recon` | TIMEOUT 保持 | fiber 75 + 80×0.7 + setup | ◐ 仅观测（recon 无二元 oracle，判据在 r3/readout）；可阶段 shard 但需三脚本链，未实现 |

**TIMEOUT 消除数 = 4 / 14**；其余 10 条：7 条可 shard 但本叶未执行（窗口预算），2 条不可 oracle 化/固定会话，1 条仅观测。全部保持 TIMEOUT + `l1c_shard_feasibility` 标注。

### 3.1 D-T3 受理口拒收实证（B02-V04 / B02-V08）

- 代码：`modules/模块0_核适配层/u0_governance_consumer.py:1654-1683` `_validate_contract_target_domain`（D-B4-A / 人类裁决 D4：契约只能存在于 `public/schema|interface_stub|config_template`）。
- live 实证（诊断提交，**未落账、未进 UI、未拉起 agent**）：HTTP 200 + `{data:{ok:false, rejected:'target_domain', message:'契约上交 target 域外拒收…'}}`。
- 结论：case20/case24 的 contract target 在 `sandbox/public/**`，受理口**正确拒收**；原探针忽略该响应继续轮询 420/480s → 旧 TIMEOUT 的直接成因之一（D-T3 夹具缺陷，非产品红）。

---

## 四、六值（路径 65 / 点 136）

| 层 | 轮次 | PASS | FAIL | UNDECIDABLE | TIMEOUT | BLOCKED | — | 合计 |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| 路径 | L-1b（前） | 9 | 2 | 5 | 15 | 23 | 11 | 65 |
| 路径 | **L-1c（后）** | **11** | **2** | **7** | **11** | **23** | **11** | **65** |
| 点 | L-1b（前） | 26 | 5 | 16 | — | 78 | 11 | 136 |
| 点 | **L-1c（后）** | **32** | **5** | **22** | — | **68** | **9** | **136** |

**路径变化**：`B05-E09` TIMEOUT→PASS；`B01-G06` TIMEOUT→PASS；`B02-V04` TIMEOUT→UNDECIDABLE（D-T3）；`B02-V08` TIMEOUT→UNDECIDABLE（D-T3）。**TIMEOUT 消除 4**。
点级 PASS 32 / UNDECIDABLE 22 / BLOCKED 68（点级 TIMEOUT-only 仍按既有 `recalc_point` 归一为 BLOCKED，口径不变）。

---

## 五、资源 / 墙 / 执行

- 有效链路适配器 run **19**（B05-E09 6 / B01-G06 3 / B02-V04 7 / B02-V08 3）；有效链路 case wall 合计 ≈ **950.7s**。
- 另有 argv/器械调试 trial run **9**（合计 ≈675.1s），均诚实登记为 shard 级失败（见 §七），**不参与路径判据**。
- 单 shard 默认 ≤120s；**2 个 approved-overrun shard**：B05-E09/assert **149.544s**、B01-G06/final **154.164s**（case 240，`--approved-overrun --approval-ref`），均 <300s。
- 资源：**avail_min 8305.7MB**（≥6144）；adapter RSS max **27.609MB**；child RSS max **61.121MB**（<1GB）；**orphans 0**（全部 `orphans.json` = []）。
- **清理**：`taskkill /PID 6176 /T /F`（自有 launcher 树）；5220/9380/23380 均已关闭（connect timeout）；launcher 6176 / instance 24012 已消失；共享核 4096(9892)/桥 8770(11180)/人类 Cherry 23333(16492) owner 前后不变。

---

## 六、证据落点

- shard 运行器：`test_reports/f24gb/channelB/live/run_shard_offset.py`
- 状态：`f13_evidence/B_47/shards/<case>/state.json`（含 rndd/t0/sid/rounds/live_samples）
- shard 结果：`f13_evidence/B_47/shards/<case>/<phase>/shard_result.json`
- 原 oracle 产物：`f13_evidence/B_47/B3/case10_longsession/v3_shard_assert.json`、`.../case9_golden/v3_shard_final.json`、`f13_evidence/B_47/B4/case20_threetype/summary.json`、`.../case24_geass_dispatch/summary.json`
- F40 证据：`adapter_runs/l1c_*/**`（run summary + 每 case 9 件）
- 六值落账：`chains/path_status.json` / `point_chains.json` / `counts.json`（`update_l1c_results.py` 幂等重算）

> 说明：**shard 级 adapter 状态 ≠ 路径六值**。中间 shard 以 exit 0 表示「该阶段完成」（即使路径判据仍 PENDING）；路径判据只取 reconcile/assert shard 的 `shard_result.json.path_verdict`，并已在 chains 中据实登记。

---

## 七、事故 / trial 失败 / 残余（不虚报）

### 7.1 trial 失败（器械缺陷，均已修复；非产品红）

| run | 现象 | 根因 | 修复 |
|---|---|---|---|
| `l1c_B05_E09_p1` | TypeError 'enumerate' object not subscriptable | 源码切片把 `enumerate(...)` 直接切片 | 改 `list(enumerate(...))[a:b]` |
| `l1c_B05_E09_p1b` | NameError: os not defined | case10 未 import os | 补 `import os` |
| `l1c_B05_E09_final` | TIMEOUT 120s | 终局块（live 2 sweep + reload 2 sweep）结构性 >120s | 拆 live/assert + overrun 240 |
| `l1c_B05_E09_finalb` | TIMEOUT 240s | live+reload 同进程串行仍 >240s | 拆 live（sweep=1，报告项）与 assert（原块） |
| `l1c_B01_G06_p1`/`p1b` | UnboundLocalError / KeyError 'round' | case9 轮字典用 `label` 非 `round`；注入块引用局部 `rounds` | order-preserving `_rkey` + try/except |
| `l1c_B02_V04_dc` | TIMEOUT 120s | contract target 域外 → 探针忽略受理拒收、空转 420s 轮询 | D-T3 受理口短路 |
| `l1c_B02_V04_dc_dbg` | 60s 诊断 | 定位卡点于 `poll_status(awaiting)` | 同上 |
| `l1c_B02_V04_dc2` | AttributeError submit_direct | 探针模块未导出 `submit_direct` | 改用 `b4b.submit_direct` |

### 7.2 残余

- **10 条 TIMEOUT 保持**（B01-G04/B02-V06/B02-V14/B03-D01/B03-D02/B03-D05/B05-E01/B05-E02/B05-E04/B05-E06），逐案可行性见 §三；其中 7 条 shard 机制已具备（复用本 runner 的 act/settle 或 rounds-slice），2 条不可 oracle 化/固定会话，1 条仅观测。
- **B02-V04 / B02-V08 = UNDECIDABLE（D-T3）**：修 fixture 需把 contract target 迁入合法契约域（批准会写受保护 `public/`）→ 超本叶写面，不执行。
- **B02-V02/V03/B04-F14/B04-F15/B01-G07/B03-D03/B03-D07**：维持 L-1b 的 FAIL/UNDECIDABLE 归因，未改。
- **B05-E11**：维持 BLOCKED（共享面）。
- 未执行：`long_shards.json` 的 12 案、B01-G02 多轮、B01-G08 三方对账、缺失探针 3、B04-F07 composite / B04-F16 heavy / B05-E03 / B05-E05。
- 未触碰 offset 45/48、共享核/桥、人类 Cherry；无 legacy `.trae` 证据写。

---

## 八、可复算命令

```powershell
# 前置门
python -X utf8 test_reports/f24gb/live_window/launch_instance.py --offset 47
python -X utf8 test_reports/f24gb/live_window/preflight_offset.py --offset 47 --out test_reports/f24gb/channelB/live/preflight_47_l1c.json

# 通用模板（每 shard 一个 adapter case）
python -X utf8 test_reports/_harness/test_entry_adapter.py `
  --script test_reports/f24gb/channelB/live/run_shard_offset.py `
  --script-arg --offset --script-arg 47 `
  --script-arg --case-id --script-arg B05-E09 `
  --script-arg --phase --script-arg p1 --script-arg --execute `
  --case-id B05-E09-p1c `
  --evidence-dir test_reports/f24gb/channelB/live/adapter_runs/l1c_B05_E09_p1c_20261107 `
  --case-timeout-s 120 --whole-timeout-s 120

# B05-E09（PASS）：p1c→p2→p3→p4→live→assert（assert 需 overrun）
python -X utf8 test_reports/_harness/test_entry_adapter.py --script test_reports/f24gb/channelB/live/run_shard_offset.py --script-arg --offset --script-arg 47 --script-arg --case-id --script-arg B05-E09 --script-arg --phase --script-arg assert --script-arg --execute --case-id B05-E09-assert --evidence-dir test_reports/f24gb/channelB/live/adapter_runs/l1c_B05_E09_assert_20261107 --case-timeout-s 240 --whole-timeout-s 300 --approved-overrun --approval-ref l1c-20261107-B05E09-assert

# B01-G06（PASS）：p1c→p2→final（final 需 overrun）
# B02-V04（UNDECIDABLE D-T3）：dc3→da→dg→pc→pa→pg→reconcile
# B02-V08（UNDECIDABLE D-T3）：r1→r2→reconcile

# 清理（精确 PID 树，不按名）
# taskkill /PID <launcher_pid> /T /F

# 六值重算（先 update_l1b_results.py 再 update_l1c_results.py）
python -X utf8 test_reports/f24gb/channelB/live/update_l1c_results.py
```

---

## 九、三段交接

### (1) 工程过程

1. 读四锚 + 全部必读；确认 offset 47 端口 FREE、旧 pid 32468 已不存在。
2. 静态定位 14 案卡点，判定 shard 可行性（round-structured / act-settle / observation-only / fixed-SID）。
3. 实现 `run_shard_offset.py`（逐轮函数调用 / 源码切片 / D-T3 受理口短路）与 4 案 phase spec。
4. launch offset 47 + preflight PASS 14/14。
5. 逐 shard 经 F40 执行：B05-E09、B01-G06、B02-V04、B02-V08；修复 9 次器械 trial 失败。
6. `update_l1c_results.py` 幂等重算 chains；写本 brief + append `b2_brief.md §十二` + `SUMMARY.md §8`。
7. 精确清理 dev-47（PID 树 6176），复核五口关闭与共享面 owner 不变。

### (2) 交接状态

- **本轮长窗 shard 复核完成；GB-B2 未闭合**。
- 路径 65：PASS **11** / FAIL **2** / UNDECIDABLE **7** / TIMEOUT **11** / BLOCKED **23** / — **11**。
- 点 136：PASS **32** / FAIL **5** / UNDECIDABLE **22** / BLOCKED **68** / — **9**。
- **TIMEOUT 消除 4 / 14**（2 PASS + 2 UNDECIDABLE·D-T3）；其余 10 保持 TIMEOUT + 可行性标注。
- **不宣称 B2/GB1/136 闭合。**

### (3) 最终结果

- 新增 PASS：**B05-E09、B01-G06**（原终局 oracle 块全绿）。
- 新增 UNDECIDABLE：**B02-V04、B02-V08**（D-T3 contract target 域外；治理正确拒收，非产品红）。
- 新增可复用资产：`run_shard_offset.py`、`update_l1c_results.py`、`f13_evidence/B_47/shards/**`。
- F40 证据：`adapter_runs/l1c_*/**`；无 orphan；资源门全过；无越界写。
