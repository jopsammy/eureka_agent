# f38-b · W35-B · S2 臂扩样至 V9-holdout（续接 W34）

> 执行叶：f38-b W35-B（叶；G0 点名锚定 #1）。run 根：`test_reports/f38/f38b_w35_arms_20261126T084800Z/`。
> 真核 prokaryon + 真 provider deepseek-flash；私端口 24814/24815；产品默认 off/S0；producer sha `6b61d411…ab7df`（只读未改）。S2 dense=`--arm S2 --k 1`。V9 冻结 110 窗未改。

## 1. 一句话状态

跑 **8 子 case**；**s2e4 FAIL**（窗号连续不满足：counter=3 但 `step_wi=[2,4]`，step 窗 4 > counter 3）⇒ **按红线停量、不计入**。**有效 7 case / 30 新窗 / 12 新 holdout ⇒ S2 V9-holdout = 24+12 = 36（<38，差 −2）**。若把 FAIL 的 s2e4 也计入（原始 8 case）则 14 新 holdout=38——但**红线要求窗号连续，s2e4 不计**，故**如实报 36，未达 38**。

## 2. 采集表

| 子case | 窗 | 灾点 | 连续 | step字段 | 四值 | 备注 |
|---|---:|---:|---|---|---|---|
| s2e1 | 5 | 6 | ✅ | 齐 | PASS | |
| s2e2 | 5 | 6 | ✅ | 齐 | PASS | |
| s2e3 | 3 | 12 | ✅ | 齐 | PASS | |
| **s2e4** | 3 | 24 | **❌** | 齐 | **FAIL** | counter=3 但 step_wi=[2,4]（step 窗>counter）→ 排除/停量 |
| s2e5 | 5 | 24 | ✅ | 齐 | PASS | |
| s2e6 | 3 | 6 | ✅ | 齐 | PASS | |
| s2e7 | 4 | 12 | ✅ | 齐 | PASS | |
| s2e8 | 5 | 12 | ✅ | 齐 | PASS | |

有效 7 case：30 窗 / 102 灾点；窗号连续 7/7；step 字段全齐；空窗 7/7 成立。

## 3. V9 新窗归属（可复现）

**伪代码**：
```
SALT = "SPLIT_V9_SALT_f38b_20261126"
h(wk) = sha256((SALT + "|" + wk).encode()).hexdigest()
wk = "S2|<sid>|<i>"            # i=1..T
stratum = (arm="S2", empty_class ∈ {empty, nonempty})   # empty: 该窗无 checkpoint
for each stratum:
    N_new = 该层新窗数
    k = floor(0.45 * N_new)
    sort(new_wks_by_h_asc)[:k] -> holdout ; 其余 -> calibration
# 冻结 V9 110 窗不动；只对新窗套用上述规则
```
**复算自证**：独立重跑 `assign()` 得 `selfcheck_assign_equal=true`（两次结果一致）；本次有效集按同式可独立重算。

**拆分（有效 7 case）**：new_windows=30 → new_holdout=**12**、new_calibration=18；**S2 V9-holdout 累积 = 24 + 12 = 36**（`target_38=false`, gap=−2）。
（备查：原始 8 case 含 FAIL s2e4 时 new_holdout=14、total=38——**但因 s2e4 FAIL 不计，36 为准**。）

- 清单：`new_split_assignment.jsonl`（30 行：window_key/arm/empty_class/split/regime=V9/source=new_w35）；`window_keys.jsonl`（含 h）。

## 4. Provenance + 闸门 + raw_replay + 剩余

- 闸门：`test_entry_adapter --mdlt-gate hard --manifest …/f38b-trace-acq.md`；7 PASS exit0；**s2e4 FAIL**（窗号连续）。
- producer sha `6b61d411…`（只读未改）。
- **raw_replay**：每 case `raw_replay/<case>.jsonl`（8 份，含 s2e4 供归因）；`new_split_assignment.jsonl`；`window_keys.jsonl`；`aggregate.json`。
- 空窗 7/7（有效）write_ok=0/rejected=3；V9 冻结 110 未改。
- 清理：kernel 树(27284,9316,12124,27432,7904,4104)、bridge 树(27080,24428,16504,4608) 精确 kill；24814/24815 FREE；23333 none（非本叶）；默认 off/S0。
- **剩余 / 停量**：有效 S2 holdout=36，差 **−2**（≥38）。按红线因 s2e4 FAIL **本波停量**；建议下一批（主线程重派）再跑 ~1–2 有效 case（每 case ~2–3 new holdout）补 +2。**s2e4 根因待查**：step 窗 4 > counter 3（step 与 turn counter 不一致），疑 W13 同类边界/step-window 映射残留，属 producer 只读面，需另立案。

## 5. 召回记录（逐节点三项点名）

- 启动/检测：M4=叶（不建代表/不裁定）｜TSL#detect+I-7｜lelouch#role=叶（上级指定 #1）。
- 采集（S2 dense）：M4=叶交付不裁定｜TSL#I-7 只写 W35 面｜lelouch#code-level、只自身 PID、单 case≤5min。
- V9 归属（salt 固定/复算）：M4=叶｜TSL#I-7｜lelouch#复算自证、冻结 110 不重分。
- 连续性 FAIL：M4=叶｜TSL#I-7｜lelouch#窗号连续不满足即 FAIL 停量、不计入（不压扁四值）。
- 收尾/报告：M4=叶产物=报告+证据｜TSL#unfreeze｜lelouch#不自闭合、返回闸门包（gap −2 + s2e4 根因）。

---

## 6. §B2 追加（补 2 个 S2 dense case 使 V9-holdout ≥38；2026-11-26）

> run 根：`test_reports/f38/f38b_w35b2_arms_20261126T092241Z/`。producer sha `6b61d411…`（只读未改）；真核+真 provider；私端口 24814/24815。V9 冻结 110 + W35-B 已归属 30 不动，仅对新窗归属。

**2 子 case 全 PASS，且 step 窗自检通过（step_wi ≤ counter）**：

| 子case | 窗 | 灾点 | step_wi | step≤counter | 连续 | 四值 | 备注 |
|---|---:|---:|---|---|---|---|---|
| s2f1 | 5 | 12 | [2,3] | ✅ | ✅ | PASS | 首轮曾 BLOCKED(resource)，avail 回 9403 后重跑 |
| s2f2 | 5 | 6 | [2] | ✅ | ✅ | PASS | 证据目录复用先拦，换 s2f2v2 |

**V9 新窗归属（仅本批 10 新窗；冻结不动）**：empty N=7→holdout floor(.45·7)=3 / calib4；nonempty N=3→holdout floor(.45·3)=1 / calib2 ⇒ **new_holdout=4**；独立重跑 `assign()` 一致（`selfcheck_equal=true`）。
**S2 V9-holdout 累积 = 36 + 4 = 40 ≥ 38 ✓（n_min 达）**。

- 清单：`new_split_assignment2.jsonl`（10 行：window_key/arm/empty_class/split/regime=V9/source=new_w35b2）；`window_keys.jsonl`（含 h）。
- 闸门：`test_entry_adapter --mdlt-gate hard --manifest …/f38b-trace-acq.md`；2 子 case PASS(exit0)。
- raw_replay：s2f1/s2f2 各 `raw_replay/<case>.jsonl`；aggregate.json。
- 空窗：每 case window1=拒写空窗成立；窗号连续 2/2；step 字段齐。
- 清理：kernel 树(20836,21516,15588,28708)、bridge 树(12124,24644,14456,26452) 精确 kill；24814/24815 FREE；默认 off/S0。（23333 观测到 pid 变动，非本叶操作。）
- **结论**：S2 V9-holdout **40 ≥38，达标**；无需再补（本叶不宣称 G3/策略/九成/causal）。
