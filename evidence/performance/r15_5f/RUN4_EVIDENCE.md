# R15.5f · RUN4 取证（A_clean · offset 66 · 相机 bail 实验开关 A/B）

> 角色：RUN4 **叶**（相机 bail 实验开关 A/B）。
> 纪律：G0（Zero/lelouch）→ `popper-sword` → `popper-sword-coding`（按序加载、逐节点召回）。**先布探针后判定**；**红归因锚三件套**；**探测候选不写成结论**。
> 边界：只写 `test_reports/r15_5f/**`；未改产品代码 / `public/` / `.trae/**` / `current-note.md` / `r15_5e/**`；未跑 E4b/IS；未动其它实例；未重启共享面（8770/23336/23333/4096 只读）。
> **本叶不自闭合**：只交同实例同输入 A/B 数据、器械自检与不可判定项；产品结论/归因由上游 + GN-004 裁决。

---

## 0. 一句话状态

- **OFF 臂 valid=3**（`c02,c03,c17`）；**ON 臂 valid=4**（`c22,c25,c26,c27`）。均满足「≥3 valid」。
- **D_DOM**：OFF p50 **186.5**（n=3）→ ON p50 **140.9**（n=4）；**差值 −45.6ms / 相对 −24.5%**；**两臂都 >100ms，ON 未跨过 100ms 线**（GREEN 判据不成立）。
- **器械自检 7/7 valid 全 PASS**（seg present / install.ok / wraps 含 setAttribute+removeAttribute / errors 无 MutationObserver / counts.attrs>0；臂回读 OFF=缺 bailout、ON=true）。
- **同一实例**：单次 `--start`（kernel `startedAt=2026-11-19T00:16:09.86`，pid 40424；bridge pid 12892；dev launcher_pid 31984），批次间**无重启**（`instance_restarted=false`）。
- 只交数据与不可判定项；**不产产品红/绿**。

---

## 1. 命令与实际执行（工作目录 `D:\eureka_agent`；长跑 = `Start-Process` 后台 + 轮询）

> `--probe-arg` 一律用**等号形态**（RUN2/RUN3 已实证空格形态 argparse 报错）。所有 `--cases` 均经 F40 唯一入口适配器（`test_reports/_harness/test_entry_adapter.py`）。

| # | 实际命令 | 结果 |
|---|---|---|
| 1 | `python test_reports\r15_5f\_harness\run_r155c.py --arm clean --provision` | `PROVISIONED`（8.2s；sessions 199→0；agents 1；junction reused+verified；api cache port 23397→23399 ok；blackbox_ring=false） |
| 2 | `... --arm clean --start`（后台） | readiness **8/8 true**；ownership ok；preflight **PASS**（t=151.5s） |
| 3 | `... --arm clean --preflight-only` | `PREFLIGHT_OK`（avail 9762MB / verdict PASS） |
| 4 | `... --arm clean --cases 3 --case-start 1 --probe-arg=--r155f-seg=on`（后台） | c01 TIMEOUT / **c02 valid** / **c03 valid**；批墙 237.8s |
| 4b | `... --cases 3 --case-start 16 --probe-arg=--r155f-seg=on`（后台） | c16 UNDECIDABLE / **c17 valid** / c18 STALL；批墙 214.2s ⇒ OFF valid=3 |
| 5 | `... --cases 3 --case-start 4 --probe-arg=--r155f-seg=on --probe-arg=--arm=__eureka_camera_bailout=on`（后台） | c04 UNDECIDABLE / c05 STALL / c06 TIMEOUT；批墙 254.5s |
| 5b | `... --cases 3 --case-start 19 ...（同 ON 两参）`（后台） | c19 STALL / c20 STALL / c21 UNDECIDABLE；批墙 226.6s |
| 5c | `... --cases 3 --case-start 22 ...`（后台） | **c22 valid** / c23 TIMEOUT / c24 UNDECIDABLE；批墙 240.5s |
| 5d | `... --cases 3 --case-start 25 ...`（后台） | **c25 valid / c26 valid / c27 valid**；批墙 203.3s ⇒ ON valid=4 |
| 6 | `... --arm clean --aggregate` | runner 原生：valid 10 / attempted 26 / D_DOM p50 159.4 / `UNDECIDABLE_AMBIGUOUS_BAND`（**含旧样本 c07/c12/c15，非本 A/B 依据**，见 §1.1） |
| 7 | `... --arm clean --stop` + `kernel_launcher_r155c.py --stop --arm clean` | cleanup **verdict PASS**；五口全 free；共享 owner 四项 unchanged；residue=[]；核 stop `skipped`(stale)+`port_free=true` |
| — | `python test_reports\r15_5f\analysis\run4_ab.py` | 生成 `analysis/run4_ab.json` + 逐样本 `cases/cNN/r155f_seg.json` |

### 1.1 编号与 lineage 纪律

- **禁同号 retry**：失败样本一律用**未跑过编号**续跑——OFF：c01(TIMEOUT)→ 续 c16–c18；ON：c04/c05/c06 失败 → 续 c19–c21 → c22–c24 → c25–c27。**无同号重跑**。
- **覆盖既有 c01–c06**：运行前已将 RUN1/2/3 遗留的 `cases/out/f40/raw` 的 c01–c06 备份至 `analysis/run4_pre_backup/**`（保 lineage；state 快照 `state_r155c.pre_run4.json`）。
- **旧样本隔离**：RUN4 批次外的 `c07–c15`（RUN2/3 遗留，均 baseline-OFF）**不纳入** `run4_ab` A/B 表；仅出现在 runner 原生 aggregate（→ 故 native aggregate 不作 A/B 依据）。
- **臂区分**：不靠编号，靠 `timeline.arm_injection.readback.__eureka_camera_bailout`（OFF 缺失/False；ON 必须 True）。

---

## 2. attempted / valid / invalid（原文 reason）

- **OFF**：attempted=6，valid=3（`c02,c03,c17`）。
  - c01：status=`TIMEOUT`，sample_reason=`sample_wall_55.0s`，f40=`PASS`
  - c16：status=`UNDECIDABLE`，sample_reason=`ui_anchor_zero_no_render_defect_claim`，f40=`PASS`
  - c18：status=`None`，f40=`STALL`，f40_reason=`stall_no_heartbeat:30.0s`
- **ON**：attempted=12，valid=4（`c22,c25,c26,c27`）。
  - c04：status=`UNDECIDABLE`，sample_reason=`route_mismatch:None!=chunk`，f40=`PASS`
  - c05：status=`UNDECIDABLE`（f40=`STALL`，timeline 为旧残文件 → 臂回读不可用），f40_reason=`stall_no_heartbeat:30.0s`
  - c06：status=`TIMEOUT`，sample_reason=`sample_wall_55.0s`，f40=`PASS`
  - c19：status=`None`，f40=`STALL`，`stall_no_heartbeat:30.0s`
  - c20：status=`None`，f40=`STALL`，`stall_no_heartbeat:30.0s`
  - c21：status=`UNDECIDABLE`，sample_reason=`ui_anchor_zero_no_render_defect_claim`，f40=`PASS`
  - c23：status=`TIMEOUT`，sample_reason=`sample_wall_55.0s`，f40=`PASS`
  - c24：status=`UNDECIDABLE`，sample_reason=`ui_anchor_zero_no_render_defect_claim`，f40=`PASS`

> 失败族：`sample_wall`(c01/c06/c23)、`ui_anchor_zero`(c16/c21/c24)、`route_mismatch`(c04)、`stall_no_heartbeat`(c18/c19/c20/c05)。**均为 UI/器械/时序侧；不作产品红/绿**。

---

## 3. A/B 主表（逐值 + p50 + 均值 + 相对差；单位 ms）

| 指标 | OFF 逐值 | OFF p50 | OFF 均值 | ON 逐值 | ON p50 | ON 均值 | p50 相对差 | 均值相对差 |
|---|---:|---:|---:|---|---:|---:|---:|---:|
| **D_DOM** | [186.5, 132.2, 237.4] | **186.5** | 185.4 | [137.6, 143.4, 138.5, 148.6] | **140.9** | 142.0 | **−24.5%** | −23.4% |
| D_total | [441.4, 369.4, 481.2] | 441.4 | 430.7 | [372.7, 373.7, 753.2, 423.0] | 398.4 | 480.6 | −9.7% | +11.6% |
| A_main | [119.2, 125.0, 119.7] | 119.7 | 121.3 | [125.6, 103.6, 493.5, 161.3] | 143.4 | 221.0 | +19.8% | +82.2% |
| B_render | [322.2, 244.4, 361.5] | 322.2 | 309.4 | [247.1, 270.1, 259.7, 261.7] | 260.7 | 259.6 | −19.1% | −16.1% |
| D_commit | [132.7, 104.7, 119.4] | 119.4 | 118.9 | [106.0, 122.7, 115.7, 109.9] | 112.8 | 113.6 | −5.5% | −4.5% |
| t_ui→paint | [144.1, 274.8, 287.4] | 274.8 | 235.4 | [414.4, 315.8, 280.3, 275.6] | 298.1 | 321.5 | +8.5% | — |

> `t_ui→paint` = 产品 `paint` 标记（`__f02m.paint[cid]`，commit 后 2×rAF）− `t_ui`（CONTRACT §1.2 口径；**paint 在 t_ui 之后，D_DOM 不含 paint**）。
> **离群原样保留**：ON `c26` 的 `D_total=753.2 / A_main=493.5` 显著偏离（其余 ON D_total 372.7–423.0），拉高 ON 的 D_total/A_main 均值；p50 不受其主导。**不剔除**。

逐样本（valid）：

| case | 臂 | D_DOM | D_total | A_main | B_render | D_commit | t_ui→paint | 臂回读(bailout) |
|---|---|---:|---:|---:|---:|---:|---:|---|
| c02 | OFF | 186.5 | 441.4 | 119.2 | 322.2 | 132.7 | 144.1 | absent |
| c03 | OFF | 132.2 | 369.4 | 125.0 | 244.4 | 104.7 | 274.8 | absent |
| c17 | OFF | 237.4 | 481.2 | 119.7 | 361.5 | 119.4 | 287.4 | absent |
| c22 | ON | 137.6 | 372.7 | 125.6 | 247.1 | 106.0 | 414.4 | **true** |
| c25 | ON | 143.4 | 373.7 | 103.6 | 270.1 | 122.7 | 315.8 | **true** |
| c26 | ON | 138.5 | 753.2 | 493.5 | 259.7 | 115.7 | 280.3 | **true** |
| c27 | ON | 148.6 | 423.0 | 161.3 | 261.7 | 109.9 | 275.6 | **true** |

---

## 4. 红/绿判据 + 「未显著」量化 + 「只挪测量点」防卫

| 判据 | 口径 | 原文结果 |
|---|---|---|
| 基线 RED（OFF） | D_DOM p50 > 100 | **True**（OFF p50=**186.5**, n=3） |
| 基线 RED（ON） | D_DOM p50 > 100 | **True**（ON p50=**140.9**, n=4） |
| 实验 GREEN（ON） | D_DOM p50 ≤ 100 | **False**（ON p50=140.9） |

**「未显著」量化（ON 未跨 100）**：
- 差值 = **−45.6ms**（ON 140.9 − OFF 186.5）；相对 = **−24.5%**；n = 3 vs 4；**两臂均 >100，ON 未跨过 100ms 线** ⇒ GREEN（≤100）不成立。
- 冻结判据旁证（CONTRACT §2）：p50∈[36,100]=CONTAMINATION，≥300=PRODUCT_PATH，(100,300)=**UNDECIDABLE_AMBIGUOUS_BAND**。本轮 OFF/ON 的 D_DOM p50 **均落在 (100,300) 区间**（既非 clean 带也非 product 路径）——**仅陈述落区，不作产品裁决**。
- **防「只挪测量点」**：`t_ui→paint` OFF p50=274.8 → ON p50=298.1（+8.5%，均值 235.4→321.5）。**ON 的 D_DOM 下降未伴随 paint 提前，反而 paint 更晚**（数据，非结论）⇒ 不能据此断言用户可感知提前。

---

## 5. 器械自检（逐条；不过 = UNDECIDABLE，不作产品红/绿）

### 5.1 seg（7/7 valid PASS）

| case | seg.present | install.ok | wraps `setAttribute`+`removeAttribute` | errors 无 `MutationObserver` | counts.attrs>0 |
|---|---|---|---|---|---|
| c02 | ✅ | ✅ | ✅ | ✅ | 13 |
| c03 | ✅ | ✅ | ✅ | ✅ | 16 |
| c17 | ✅ | ✅ | ✅ | ✅ | 16 |
| c22 | ✅ | ✅ | ✅ | ✅ | 16 |
| c25 | ✅ | ✅ | ✅ | ✅ | 16 |
| c26 | ✅ | ✅ | ✅ | ✅ | 16 |
| c27 | ✅ | ✅ | ✅ | ✅ | 15 |

### 5.2 臂回读（关键）

| 臂 | `arm_injection.readback` | 期望 | 结论 |
|---|---|---|---|
| OFF（c02/c03/c17） | `{'__eureka_r13_nplus': False}`（无 bailout 键） | false 或缺失 | ✅ 达标 |
| ON（c22/c25/c26/c27） | `{'__eureka_r13_nplus': False, '__eureka_camera_bailout': True}` | 必须 true | ✅ 达标 |
| ON 无效样本（c04/c06/c21/c23/c24） | 同上含 `bailout:True` | — | ✅ ON 已应用（但样本 invalid） |
| STALL 样本（c18/c19/c20/c05） | timeline 未写/残 → 回读不可用 | — | ⚠️ 不可判定（已排除 valid） |

### 5.3 判据红先证（frozen redfirst，`arms/clean/redfirst.json`）

- `ok=True`；**5 RED 全部 `red=True`**（clean_red_360 / storm_red_50 / ddom_red_missing_not_zero / metric_red_missing_not_zero / clean_red_small_n_undecidable）；**5 GREEN 全部 `green=True`**（含 clean_green_50 / storm_green_360 / ddom_green_null / arm_green_both_bands / clean_green_200_ambiguous）。⇒ 阈值判据非恒真、可区分。

### 5.4 同一实例（防止跨实例混淆）

| 项 | 值 |
|---|---|
| `--start` 次数 | 1（无批次间重启；`instance_restarted=false`） |
| kernel | pid **40424**，`startedAt=2026-11-19T00:16:09.86`，port 23338 |
| bridge 8776 | pid **12892** |
| dev | launcher_pid **31984**；vite 5239 / cdp 9399 / api 23399 |

---

## 6. 资源 / 墙 / 清场 / 共享 owner

| 项 | 值 |
|---|---|
| 启动前 avail | pre 快照 **11645MB**；preflight **9762MB**（硬门 6144 / 目标 8192） |
| 逐案 f40 avail_min | **8993.0MB**（c25）；全部 ≥6144；无 `BLOCKED(resource)` |
| 单案 wall | 66.5–101.0s（**全部 ≤120s**） |
| 批 wall | OFF 237.8 / OFFb 214.2 / ON 254.5 / ONb 226.6 / ONc 240.5 / ONd 203.3（**全部 <285s 软墙**、<300s 硬上限） |
| `--stop` verdict | **PASS**；`killed`=15（自起 PID 树 `taskkill /PID /T /F`，**未按名杀**）；`residue=[]` |
| 实例/scope 口 free | 5239/9399/23399/8776/23338 **全 free** |
| 核 stop | verdict **PASS**；`skipped: recorded_pid_not_owner_of_23338` + `port_free=true`（拒 stale kill） |
| **共享 owner（pre=post）** | 8770=**35724**、23336=**9712**、23333=[]、4096=[]；`record_only_unchanged` 四项 **全 true** |
| 清场后 avail | **11754MB** |

> 未触碰：共享核 23336 / 4096、桥 8770、Cherry 23333；未动其它实例；未重启共享面。

---

## 7. 红归因锚三件套（**数据侧；非产品红，供上游引用**）

```yaml
candidate_anchor: camera_bailout_D_DOM_ab
  scope: "OFF valid=3 (c02/c03/c17) vs ON valid=4 (c22/c25/c26/c27), same instance dev-66"
  defect_stack:   # ① 红=基线 D_DOM 超阈（判据输出，非产品缺陷）
    - "redfirst_r155c.judge_clean: OFF D_DOM p50=186.5 > 100 => baseline_RED_off=True"
    - "ON D_DOM p50=140.9 > 100 => baseline_RED_on=True; experimental_GREEN(<=100)=False"
  log_line:       # ② 可观测行为记录
    - "arms/clean/out/cNN/timeline.json: arm_injection.readback.__eureka_camera_bailout (OFF 缺 / ON true)"
    - "arms/clean/cases/cNN/case.json: metrics.D_DOM (OFF [186.5,132.2,237.4]; ON [137.6,143.4,138.5,148.6])"
  state_snapshot: # ③ 状态对照
    - "t_ui->paint: OFF p50=274.8 / ON p50=298.1 (+8.5%) -> D_DOM 下降未伴随 paint 提前"
    - "valid seg self-check 7/7 PASS (present/install/wraps/errors/counts.attrs)"
  attribution_argument:
    - "臂切换仅 gthis.__eureka_camera_bailout，其余输入/实例相同；D_DOM 差 −45.6ms 可归因于该开关的测量差；但不构成产品裁决，且未跨 100ms、paint 未提前。"
  status: "数据候选（当前不可判定其用户可感知收益；非产品红/绿）"
```

---

## 8. 「当前不可判定」清单（不得概括为「正常」或「缺陷」）

1. **ON 是否真正降低用户可感知延迟**：`当前不可判定`。D_DOM p50 −45.6ms（未跨 100），但 `t_ui→paint` 反升（OFF 274.8 → ON 298.1），可能「时间后移」而非消除。
2. **ON 最终 4 valid 前多批 0 valid（c04–c21）是臂效应还是器械抖动**：`当前不可判定`。失败族为 `stall_no_heartbeat` / `ui_anchor_zero` / `route_mismatch` / `sample_wall`，与 OFF 及 RUN3 同族；**样本量不足以分离臂效应**（不作产品红/绿）。
3. **c26 离群（D_total=753.2 / A_main=493.5）**：`当前不可判定`（单样本；原因未分离）。
4. **跨轮绝对 D_\* 水平**：`当前不可判定` / 不作比较（RUN1 §7.3 口径；本叶只给同批 A/B）。
5. **native `--aggregate`（valid 10 / p50 159.4）**：`不可作 A/B 依据`——混入旧样本 c07/c12/c15；A/B 以 `analysis/run4_ab.json`（严格 c01–c03+c16–c18 OFF / c04–c27 ON 的 valid 子集）为准。

---

## 9. 产物清单（仅 `test_reports/r15_5f/**`）

| 路径 | 内容 |
|---|---|
| `arms/clean/**` | runner 原生产物（provision / gate / out/cNN/timeline.json / cases/cNN/* / f40/cNN/* / raw / trace / aggregate.json / cleanup*.json / state） |
| `arms/clean/cases/{c02,c03,c17,c22,c25,c26,c27}/r155f_seg.json` | 逐 valid 样本 seg 原样（`counts/attrs/reads/raf/mut/domops/...`） |
| `analysis/run4_ab.json` | 结构化 A/B（逐样本五分量 + 臂回读 + seg 自检 + 红/绿跨阈 + ui→paint） |
| `analysis/run4_ab.md` | 人读版 A/B 主表 |
| `analysis/run4_ab.py` / `run4_ab_md.py` | 可复算脚本（只读 `arms/clean/**`） |
| `analysis/run4_pre_backup/**` | RUN4 覆盖 c01–c06 前的 lineage 备份（含 state 快照） |
| `run4_logs/*.log` + `pre.json` / `post.json` | 各阶段 stdout + 端口/资源前后快照 |
| `RUN4_EVIDENCE.md` | 本文件 |

---

## 10. 写边界自查

- 本叶主动写入均在 `test_reports/r15_5f/**`（`arms/clean/**`、`analysis/**`、`run4_logs/**`、本文件）。未改 `_harness/**` 语义（仅新增 `analysis/run4_ab*.py`）。
- 未触碰：`public/**`、`modules/**` 产品代码、根 `AGENTS.md`、`current-note.md`、`.trae/**`、`r15_5e/**`；未跑 E4b/IS；未重启共享核/桥；未按名杀进程。
- 数字为**自算**（`analysis/run4_ab.py`），**未独立复算** → 待上游 / GN-004 盲复算后才可采信；本叶**不宣称闭合**。
