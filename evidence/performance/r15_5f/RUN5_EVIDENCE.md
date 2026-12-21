# R15.5f · RUN5 取证（A_clean · offset 66 · N++ 杠杆臂 `__eureka_r13_nplus=on`，seg-only）

> 角色：RUN5 **叶**（N++ 杠杆验证跑）。只跑不改码。
> 纪律：G0（Zero/lelouch）→ `popper-sword` → `popper-sword-coding`（按序加载、逐节点召回）；**先布探针后判定**；**红归因锚三件套**；**探测候选不写成结论**。
> 边界：只写 `test_reports/r15_5f/**`；未改产品代码 / `public/` / `.trae/**` / `current-note.md` / `r15_5e/**`；未跑 E4b/IS；未动其它实例；未重启共享面（8770/23336/23333/4096 只读）。
> **本叶不自闭合**：只交同实例同输入数据、器械自检与不可判定项；产品结论归因由上游 + GN-004 裁决。

---

## 0. 一句话状态

- **主同实例 valid 集 = `instance3`，n=4（满足 ≥4）**：`c28, c30, c31, c33`。
- **D_DOM p50 = 118.2**（n=4）→ `D_DOM p50 ≤ 100` = **False**。
- **D_total p50 = 483.4**（n=4）→ `D_total p50 < 352.1` = **False**。
- **中途重启 1 次**：`instance_restarted=true`（共 3 个实例）。批次 C 曾对已 `--stop` 的实例发起注入 → `BLOCKED(dedicated_bridge_not_healthy)`；重启后以**未跑过编号**续跑（c09+、c28+），**无同号 retry**。
- 只交数据；**不产产品红/绿**。

---

## 1. 命令与实际执行（工作目录 `D:\eureka_agent`；长跑 = `Start-Process` 后台 + 轮询）

> `--probe-arg` 一律用**等号形式**；臂值 `__eureka_r13_nplus=on`。default probe 已含 `--arm __eureka_r13_nplus=off`，追加项 last-wins 覆盖为 on。所有 `--cases` 均经 F40 唯一入口适配器（`test_reports/_harness/test_entry_adapter.py`）。

| # | 实际命令 | 结果 |
|---|---|---|
| 1 | `python test_reports\r15_5f\_harness\run_r155c.py --arm clean --provision` | `PROVISIONED`，8.2s；sessions 199→0；agents=1；junction reused+verified；api cache port 23397→23399 ok |
| 2 | `... --arm clean --start`（后台） | 实例#1：kernel pid 31636 / `startedAt=2026-11-19T00:51:49.347776+08:00`；bridge 13768；dev launcher 25836；readiness **8/8 true**（t=147.8s）；preflight PASS |
| 3 | `... --arm clean --preflight-only` | `PREFLIGHT_OK`；avail 10020MB；verdict PASS |
| 4 | `... --arm clean --cases 4 --case-start 1 --probe-arg=--r155f-seg=on --probe-arg=--arm=__eureka_r13_nplus=on`（后台） | 批 A：c01 valid / c02 valid / c03 UNDECIDABLE / c04 STALL；批墙 **277.2s** |
| 4b | `... --cases 4 --case-start 5 ...`（同臂，后台） | 批 B：c05 valid / c06 valid / c07 UNDECIDABLE / c08 TIMEOUT+STALL；批墙 **275.7s** |
| 4c | `... --cases 4 --case-start 9 ...`（同臂，后台） | **批 C：`BLOCKED(dedicated_bridge_not_healthy:ERR)`（10.1s，未跑任何 case）**——此时实例已被 #5a 的 `--stop` 关闭 |
| 5a | `... --arm clean --stop`（实例#1 收尾；过早停实例，见 §0） | cleanup verdict **PASS**；五口 free；residue=[] |
| 5b | `python ...\kernel_launcher_r155c.py --stop --arm clean` | verdict PASS；`skipped: recorded_pid_not_owner_of_23338` + `port_free=true` |
| 6 | `... --arm clean --start`（重启，后台） | 实例#2：kernel 25956 / `startedAt=2026-11-19T01:06:48.422204+08:00`；bridge 23524；dev launcher 25320；readiness 8/8 true（t=56.2s） |
| 6b | `... --arm clean --preflight-only` | `PREFLIGHT_OK`；avail 10044MB；verdict PASS |
| 6c | `... --cases 4 --case-start 9 ...`（后台） | 批 D：c09 valid / c10 UNDECIDABLE / c11 valid / c12 valid；批墙 **266.6s** |
| 6d | `... --cases 4 --case-start 13 ...`（后台） | 批 E：c13 STALL / c14 valid（**器械自检失败→UNDECIDABLE**）/ c15 f40 STALL；`batch_wall_reached` @217.8s（未跑 c16） |
| 7a | `... --arm clean --stop` + `kernel_launcher ... --stop --arm clean` | cleanup verdict **PASS**；residue=[]；核 stop PASS |
| 7b | `... --arm clean --start`（第 2 次重启，后台） | 实例#3：kernel 23404 / `startedAt=2026-11-19T01:18:28.918244+08:00`；bridge 22712；dev launcher 37828；readiness 8/8 true（t=57.0s） |
| 7c | `... --cases 4 --case-start 28 ...`（后台） | 批 F：c28 valid / c29 UNDECIDABLE / c30 valid / c31 valid；批墙 **266.7s** |
| 7d | `... --cases 2 --case-start 32 ...`（后台） | 批 G：c32 TIMEOUT / **c33 valid**；批墙 **169.3s** → 实例#3 valid=4 |
| 8 | `... --arm clean --aggregate` | runner 原生：valid 13 / attempted 27 / p50 135.0 / `UNDECIDABLE_AMBIGUOUS_BAND`——**混入旧样本，不作本跑依据**（见 §5） |
| 9 | `... --arm clean --stop` + `kernel_launcher ... --stop --arm clean` | cleanup verdict **PASS**；五口 free；residue=[]；共享 owner 前后不变；核 stop PASS |
| 附 | `python test_reports\r15_5f\analysis\run5_nplus.py` + `run5_nplus_md.py` | 生成 `analysis/run5_nplus.json` / `.md` + 逐样本 `cases/cNN/r155f_seg.json` |

> **为何从 c28 起跑**：c16–c27 属 RUN4 的 OFF/ON 原件（`RUN4_EVIDENCE.md §9` 交付物），不得覆盖；c01–c04 覆盖前已备份到 `analysis/run5_pre_backup/**`。故 RUN5 后续批次改用 c28+（未跑过编号）。

---

## 2. attempted / valid / invalid（原文 reason；全实例）

- **instance1**：attempted=8，valid=3（`c01,c02,c06`）
  - c03：status=`UNDECIDABLE`，f40=`PASS`，reason=`ui_anchor_zero_no_render_defect_claim`，seg_ok=False
  - c04：status=`UNDECIDABLE`，f40=`STALL`，reason=`route_mismatch:None!=chunk`，f40_reason=`stall_no_heartbeat:30.0s`，timeline_fresh=False → `timeline_stale_pre_run5`
  - c05：status=`OK`，f40=`PASS`，seg_ok=False（`wraps` 缺 setAttribute/removeAttribute）
  - c07：status=`UNDECIDABLE`，f40=`PASS`，reason=`route_mismatch:None!=chunk`
  - c08：status=`TIMEOUT`，f40=`STALL`，reason=`sample_wall_55.0s`，f40_reason=`stall_no_heartbeat:30.0s`，timeline_fresh=False
- **instance2**：attempted=7，valid=3（`c09,c11,c12`）
  - c10：status=`UNDECIDABLE`，f40=`PASS`，reason=`ui_anchor_zero_no_render_defect_claim`，seg_ok=False
  - c13：status=`UNDECIDABLE`，f40=`STALL`，reason=`route_mismatch:None!=chunk`，f40_reason=`stall_no_heartbeat:30.0s`，timeline_fresh=False
  - c14：status=`OK`，f40=`PASS`，seg_ok=False（`wraps` 缺 setAttribute/removeAttribute）
  - c15：status=`OK`，f40=`STALL`，f40_reason=`stall_no_heartbeat:30.0s`，timeline_fresh=False
- **instance3（主集）**：attempted=6，valid=4（`c28,c30,c31,c33`）
  - c29：status=`UNDECIDABLE`，f40=`PASS`，reason=`ui_anchor_zero_no_render_defect_claim`，seg_ok=False
  - c32：status=`TIMEOUT`，f40=`PASS`，reason=`sample_wall_55.0s`（wall=101.0s，<120s），seg_ok=False

> 失败族均为 UI/器械/时序侧：`ui_anchor_zero`、`route_mismatch`、`sample_wall`、`stall_no_heartbeat`；**器械自检失败**（`wraps` 缺 setAttribute/removeAttribute，虽 present+attrs>0）按规则判 UNDECIDABLE，不入 valid。**均不作产品红/绿**。

---

## 3. 逐样本五分量 + 器械自检（主同实例集 `instance3`，仅 valid）

| case | segflag/prof | 臂回读 `__eureka_r13_nplus` | D_DOM | D_total | A_main | B_render | D_commit | t_ui→paint | seg 自检 |
|---|---|---|---|---|---:|---:|---:|---:|---:|---:|---|
| c28 | on/off | **true** | 113.5 | 358.4 | 117.2 | 241.2 | 125.0 | 110.9 | PASS（attrs=12） |
| c30 | on/off | **true** | 118.1 | 342.3 | 132.3 | 210.0 | 89.3 | 136.9 | PASS（attrs=15） |
| c31 | on/off | **true** | 118.4 | 608.5 | 390.5 | 218.0 | 97.9 | 133.1 | PASS（attrs=15） |
| c33 | on/off | **true** | 127.9 | 655.8 | 428.9 | 226.9 | 95.1 | 143.3 | PASS（attrs=15） |
| **p50** | — | — | **118.2** | **483.4** | **261.4** | **222.4** | **96.5** | **135.0** | — |
| **均值** | — | — | 119.5 | 491.2 | 267.2 | 224.0 | 101.8 | 131.1 | — |

> `t_ui→paint` = 产品 `paint` 标记（`__f02m.paint[cid]`，commit 后 2×rAF）− `t_ui`；**paint 在 t_ui 之后，D_DOM 不含 paint**。
> **离群原样保留**：`c31`（D_total=608.5 / A_main=390.5）、`c33`（D_total=655.8 / A_main=428.9）显著偏离同批 `c28/c30`（D_total 342.3–358.4，A_main 117.2–132.3），拉高 p50/均值；**不剔除**。

---

## 4. 与 RUN4 OFF 批并排（**`cross_batch (not paired)`**）

> RUN4 OFF 参照：cases = `c02,c03,c17`（源 `analysis/run4_ab.json`），`D_DOM` 逐值 [186.5, 132.2, 237.4]。**不同批、非逐样本配对**，只作近似对照，不作 paired 统计。

| 指标 | RUN5 逐值 | RUN5 p50 | RUN5 均值(n) | RUN4 OFF 逐值 | OFF p50 | OFF 均值(n) | p50 差(ms) | p50 相对差 | 均值相对差 |
|---|---|---|---:|---|---:|---:|---:|---:|---:|
| D_DOM | [113.5, 118.1, 118.4, 127.9] | 118.2 | 119.5 (4) | [186.5, 132.2, 237.4] | 186.5 | 185.4 (3) | **−68.3** | **−36.6%** | −35.5% |
| D_total | [358.4, 342.3, 608.5, 655.8] | 483.4 | 491.2 (4) | [441.4, 369.4, 481.2] | 441.4 | 430.7 (3) | +42.0 | +9.5% | +14.0% |
| A_main | [117.2, 132.3, 390.5, 428.9] | 261.4 | 267.2 (4) | [119.2, 125.0, 119.7] | 119.7 | 121.3 (3) | +141.7 | +118.4% | +120.3% |
| B_render | [241.2, 210.0, 218.0, 226.9] | 222.4 | 224.0 (4) | [322.2, 244.4, 361.5] | 322.2 | 309.4 (3) | −99.8 | −31.0% | −27.6% |
| D_commit | [125.0, 89.3, 97.9, 95.1] | 96.5 | 101.8 (4) | [132.7, 104.7, 119.4] | 119.4 | 118.9 (3) | −22.9 | −19.2% | −14.4% |
| t_ui→paint | [110.9, 136.9, 133.1, 143.3] | 135.0 | 131.1 (4) | [144.1, 274.8, 287.4] | 274.8 | 235.4 (3) | −139.8 | −50.9% | −44.3% |

> 相对差 = (RUN5 − OFF)/OFF × 100%。**防「只挪测量点」**：`t_ui→paint` 反而下降（p50 274.8→135.0），故本表不能据 D_DOM 下降断言「用户可感知提前」（数据，非结论）。

---

## 5. 判据（原文数值，仅报告是否成立）

| 判据 | 口径 | 结果 | 原文数值 |
|---|---|---|---|
| `D_DOM p50 ≤ 100` | GREEN | **False** | p50=**118.2**（n=4） |
| `D_total p50 < 352.1` | G-D 硬门 | **False** | p50=**483.4**（n=4） |
| 同实例 valid ≥ 4 | 样本量门 | **True** | valid=**4** |

> **native `--aggregate`（valid 13 / p50 135.0）不可作本跑依据**——混入 RUN2/3/4 旧样本（c07–c27 等）。本跑依据 = `analysis/run5_nplus.json`（本叶按 instance3 valid 子集严格重算）。
> 冻结判据旁证（CONTRACT §2）：p50∈[36,100]=CONTAMINATION，≥300=PRODUCT_PATH，`(100,300)`=UNDECIDABLE_AMBIGUOUS_BAND。本跑 instance1/2/3 的 D_DOM p50 分别 110.6 / 122.8 / 118.2，**均落 (100,300) 区间**——仅陈述落区，不作产品裁决。

---

## 6. 器械自检（逐条；不过 = UNDECIDABLE，不作产品红/绿）

### 6.1 seg 探针（4/4 valid 全 PASS）

| case | present | install.ok | wraps 含 setAttribute | wraps 含 removeAttribute | errors 无 MutationObserver | counts.attrs>0 | wraps_n |
|---|---|---|---|---|---|---|---:|
| c28 | ✓ | ✓ | ✓ | ✓ | ✓ | 12 | 43 |
| c30 | ✓ | ✓ | ✓ | ✓ | ✓ | 15 | 43 |
| c31 | ✓ | ✓ | ✓ | ✓ | ✓ | 15 | 43 |
| c33 | ✓ | ✓ | ✓ | ✓ | ✓ | 15 | 43 |

> 3 个 runner-valid 样本因 `wraps` **缺** setAttribute/removeAttribute（c05/c10/c14，尽管 present=true 且 counts.attrs 15）被器械自检判 **UNDECIDABLE**，未进入 valid——**未把器械缺陷写成产品结果**。

### 6.2 臂回读（关键）

| 组 | `arm_injection.readback` | 期望 | 结论 |
|---|---|---|---|
| 全部 4 valid（c28/c30/c31/c33） | `{"__eureka_r13_nplus": true}` | 必须 true | ✓ 达标 |
| seg/prof 标志 | `r155f_seg_flag=on`、`r155f_prof_flag=off` | seg-only | ✓ 达标（未开 prof） |

### 6.3 同一实例（主集）

| 项 | 值 |
|---|---|
| 主集 | `instance3`（4 个 valid 全在此实例） |
| `--start` 次数（全程） | 3 次（`instance_restarted=true`；见 §1） |
| instance3 kernel | pid **23404**，`startedAt=2026-11-19T01:18:28.918244+08:00`，port 23338 |
| instance3 bridge 8776 | pid **22712** |
| instance3 dev | launcher_pid **37828**；vite 5239 / cdp 9399 / api 23399 |

---

## 7. 资源 / 墙 / 清场 / 共享 owner

| 项 | 值 |
|---|---|
| 启动前 avail | 11816MB（硬门 6144 / 目标 8192） |
| preflight avail | 实例#1 10020MB / #2 10044MB |
| 逐案 f40 avail_min | **9447.5MB**（c33）；全部 ≥ 8192；无 `BLOCKED(resource)` |
| 单案 wall | 64.2–101.0s，**全部 <120s** |
| 批 wall | A 277.2 / B 275.7 / C BLOCKED@10.1 / D 266.6 / E 217.8(墙) / F 266.7 / G 169.3 —— **全部 ≤285s 软墙**（<300s 硬上限） |
| 最终 `--stop` verdict | **PASS**；`residue=[]`；自起 PID 精确 `taskkill /PID /T /F`，**未按名杀** |
| 实例/scope 口 free | 5239 / 9399 / 23399 / 8776 / 23338 **全 free** |
| 核 `--stop` | verdict **PASS**；`skipped: recorded_pid_not_owner_of_23338` + `port_free=true` |
| **共享 owner（pre=post）** | 8770=**35724** / 23336=**9712** / 23333=[] / 4096=[]；`record_only_unchanged` 四项 **全 true** |
| 清场后 avail | **11909MB** |

> 未触碰：共享核 23336 / 4096、桥 8770、Cherry 23333；未动其它实例/支线；未重启共享面。

---

## 8. 红归因锚三件套（**数据侧；非产品红，供上游引用**）

```yaml
candidate_anchor: nplus_on_D_DOM_Dtotal_run5
  scope: "instance3 A_clean same-instance valid=4 (c28/c30/c31/c33); RUN4 OFF (c02/c03/c17) cross_batch reference"
  comparison_type: "cross_batch (not paired)"
  defect_stack:   # ① 判据输出（基线仍红，非产品缺陷）
    - "redfirst_r155c.judge_clean: D_DOM p50=118.2 > 100 => baseline_RED=True"
    - "contract G-D: D_total p50=483.4 not < 352.1 => gate=False"
  log_line:       # ② 可观测行为记录
    - "arms/clean/cases/{c28,c30,c31,c33}/case.json: metrics.D_DOM / D_total / A_main / B_render / D_commit"
    - "arms/clean/out/{c28,c30,c31,c33}/timeline.json: arm_injection.readback.__eureka_r13_nplus=true; r155f_seg_flag=on; r155f_prof_flag=off"
  state_snapshot: # ③ 状态对照（vs RUN4 OFF，cross_batch）
    - "D_DOM p50 186.5 -> 118.2 (-68.3ms, -36.6%)"
    - "A_main p50 119.7 -> 261.4 (+118.4%); D_total p50 441.4 -> 483.4 (+9.5%); D_commit p50 119.4 -> 96.5 (-19.2%)"
    - "c31/c33 离群 (A_main 390.5/428.9) 拉高 A_main/D_total；c28/c30 与 OFF 同量级 (A_main 117.2/132.3)"
  attribution_argument:
    - "臂切换仅为 readback.__eureka_r13_nplus=true，seg-only、其余输入/装置同栈；D_DOM 下降可归因于该杠杆候选，但 D_total 未降反升主要由 c31/c33 的 A_main 离群贡献；且 RUN5 与 RUN4 非逐样本配对（cross_batch），故仅登记候选，不作产品红/绿、不宣称用户收益。"
  status: "数据候选（当前不可判定其用户可感知收益；非产品红/绿）"
```

---

## 9. 「当前不可判定」清单（不得概括为「正常」或「缺陷」）

1. **nplus 是否真正降低用户可感知延迟**：`当前不可判定`。D_DOM p50 118.2（仍 >100）；A_main p50 261.4 vs OFF 119.7（+118.4%），但由 c31/c33 离群主导；`t_ui→paint` 反降（135.0 vs 274.8）不足以证明可感知提前。
2. **c05 / c10 / c14 器械自检失败（wraps 缺 setAttribute/removeAttribute）**：`当前不可判定`。present=true、install.ok=true、counts.attrs=15，但 wraps 列表缺两项——原因未分离（可能 re-install 路径/器械记录口径，非产品行为），按规则不入 valid。
3. **c04 / c08 / c13 / c15（F40 STALL）**：`当前不可判定`。timeline 为旧残文（`timeline_stale_pre_run5`），已排除读取，不据此判红/绿。
4. **实例间/批间波动**：instance1 D_DOM p50=110.6、instance2=122.8、instance3=118.2；`当前不可判定`是否环境/时序漂移（样本量小，不作产品结论）。
5. **c31 / c33 的 A_main 离群（390.5 / 428.9）**：`当前不可判定`（单样本；原因未分离）。
6. **跨实例合并（valid=10，D_DOM p50=116.6）**：仅参考，**不作同实例证据**；A/B 主表只取 instance3（n=4）。
7. **native `--aggregate`（valid 13 / p50 135.0）**：混入旧样本，**不可作本跑依据**。
8. **与 RUN4 的跨批比较**：`cross_batch (not paired)`，不可作配对/因果推断。

---

## 10. 产物清单（仅 `test_reports/r15_5f/**`）

| 路径 | 内容 |
|---|---|
| `arms/clean/**` | runner 原生产物（provision / gate / out/cNN/timeline.json / cases/cNN/* / f40/cNN/** 九件 / raw / trace / aggregate.json / cleanup*.json / state） |
| `arms/clean/cases/{c28,c30,c31,c33}/r155f_seg.json` | 主集 valid 样本 seg 原样（counts/attrs/reads/raf/mut/domops/...） |
| `analysis/run5_nplus.json` | 结构化：逐样本五分量 + 臂回读 + seg 自检 + 跨批并排 + 判据 + 各实例 valid |
| `analysis/run5_nplus.md` | 人读表（§1 逐样本 / §2 并排 / §3 判据 / §5 invalid） |
| `analysis/run5_nplus.py` / `run5_nplus_md.py` | 复算脚本（只读 arms 与 run4_ab.json） |
| `analysis/run5_pre_backup/**` | 覆盖前 RUN4 c01–c04 原件 + state 快照（保 lineage） |
| `run5_logs/**` | provision/start×3/preflight/批 A–G/agg/stop 的 stdout/stderr + pid |
| `RUN5_EVIDENCE.md` | 本文件 |

> RUN4 OFF/ON 原件（c16–c27）**未被覆盖**；RUN4 交付物 `cases/{c02,c03,c17,c22,c25,c26,c27}/r155f_seg.json` 中 c02/c03 已在 RUN5 覆盖（覆盖前备份于 `analysis/run5_pre_backup/`，数值以 `analysis/run4_ab.json` 存档为准）。
