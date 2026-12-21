# R15.5f · RUN1 取证（A_clean 分段探针红测执行）

> 角色：**RUN1 叶**（`general`）。组级契约 = `test_reports/r15_5f/CONTRACT.md`（§1/§3/§4/§6 已读）。
> 纪律：G0（Zero/lelouch）→ `popper-sword` → `popper-sword-coding`；**先布探针后判定**；红归因锚三件套；**探测候选不写成结论**。
> 本叶**不自闭合**：只交测量与候选段标签；最终归因与修复由本中层 + FIX 叶决定。
> 写面：只写 `test_reports/r15_5f/**`。未触碰产品代码 / `public/` / `.trae/**` / `current-note.md` / `r15_5e/**`。

---

## 0. 一句话状态

`G-A 分段` **满足**：A_clean 上 **6 valid** 样本（attempted 7，invalid 1 = `c03`），每样本均有 `seg` 记录（`--r155f-seg on`，器械自检 6/6 PASS）。
**本叶不产产品红/绿**：只给逐样本数据 + 形状候选标签（`W1/warm` 5 例、`U_unaccounted` 6 例）。跨轮绝对水平的归因为 **当前不可判定**（见 §7.3）。

---

## 1. 执行命令（工作目录 `D:\eureka_agent`，逐条实跑）

| # | 命令 | 结果 |
|---|---|---|
| 1 | `python test_reports\r15_5f\_harness\run_r155c.py --arm clean --provision` | `PROVISIONED`（1.3s；sessions 199→0，agents 1；junction `instances/dev-66/userData` → `arms/clean/userData` verified；`api_server_config_cache.port 23397→23399 ok`） |
| 2 | `... --arm clean --start`（第 1 次，后台+轮询） | **`BLOCKED(resource_avail_low:5879)`** @ t=150.5s（dev 已 ready，preflight 门未过）→ 见 §7.1 |
| 3 | `... --arm clean --preflight-only` | **`BLOCKED(resource_avail_low:5991)`** |
| 4 | `... --arm clean --stop` | `verdict=PASS`（avail 回 8677；五口 free；record_only 未变） |
| 5 | `... --arm clean --start`（第 2 次，后台+轮询） | **`BLOCKED(resource_avail_low:5495)`** @ t=63.2s（同样落在 dev 启动峰值窗口） |
| 6 | `gate/readiness.json` | `ok=true`，`8/8 checks true`（cdp/store/route_agents/input/madoka_eureka/model_pinned/agent_api/kernel_session_status） |
| 7 | `... --arm clean --preflight-only` | **`PREFLIGHT_OK`**（`avail_mb=6638`，ownership ok，bridge kernel_backend=prokaryon + `deepseek:deepseek-flash`） |
| 8 | `... --arm clean --cases 3 --case-start 1 --probe-arg=--r155f-seg=on` | c01/c02 `valid=true`；c03 **invalid**（`kernel_face_mismatch`，见 §7.2）；批 elapsed 146.7s |
| 9 | `... --arm clean --cases 3 --case-start 4 --probe-arg=--r155f-seg=on` | c04/c05/c06 全部 `valid=true`；批 elapsed 209.5s |
| 10 | `... --arm clean --cases 1 --case-start 7 --probe-arg=--r155f-seg=on`（首次） | **`BLOCKED(agent_api_not_ready:bridge=502)`** @ t=1.2s（preflight 阶段，0 个 case 被拉跑）→ 见 §7.4 |
| 11 | 同上（复跑，同号 **未跑过** 的 c07） | c07 `valid=true`；elapsed 68.3s |
| 12 | `... --arm clean --aggregate` | `valid=6 attempted=7`；`D_DOM p50=235.0 p95=292.325`；verdict `UNDECIDABLE_AMBIGUOUS_BAND / p50_outside_clean_band_and_below_product` |
| 13 | `... --arm clean --stop` | `verdict=PASS`（见 §5） |

> 说明：第 2/5 次是**同一编排命令的重启尝试**（非 case 同号 retry）；第 10→11 是同号 `c07` 的**首次**执行（第 10 次在 preflight 即 BLOCKED，未产生任何 case 证据），不构成「同号 retry」。
> 参数形式注意：`--probe-arg --r155f-seg=on` 会被 argparse 当成选项；必须写成 `--probe-arg=--r155f-seg=on`（首次误用时报 `argument --probe-arg: expected one argument`，未产生任何 case）。

---

## 2. 墙 / 资源

| 项 | 值 |
|---|---|
| 命令墙 | 全部 shell 命令 ≤30s（长跑一律 `Start-Process`/detached `Popen` + 重定向日志 + 轮询；单次轮询 ≤30s） |
| case 墙 | F40 适配器 `case=120s`：8 次真实 probe 实际 wall = 71.1 / 68.1 / 2.6 / 69.2 / 67.5 / 68.5 / 67.0（秒），`wall_violation=false` |
| 批墙 | `--cases` 批内 285s 软截止：批1 146.7s、批2 209.5s、批3 68.3s，均未触发 `batch_wall_reached` |
| boot 墙 | start#2：kernel 4.1s / bridge 19.4s / dev_ready 47.9s，总到 BLOCKED 63.2s（≤300s 预算） |
| avail（启动门） | 起点 8111MB（psutil 口径 ≈8400）→ 启动峰值 **5397**（dev_ready 时刻）→ 第一次 preflight **5879 < 6144** → 重启后峰值 **5495 < 6144** |
| avail（case 期间，F40 `resources.json` 实测 min） | c01 12831.4 / c02 11684.2 / c03 11768.6 / c04 10683.9 / c05 10669.9 / c06 10504.8 / c07 9788.8（**全部 ≥ 6144 硬门**） |
| 本进程 RSS | 适配器 ≤28.5MB；探针子进程 ≤55.2MB（`rss_limit_mb=1024`） |
| 清场后 avail | 11591MB（stop 时）→ 11632MB（复核时） |

> 关键事实（供中层判断，不作产品结论）：**启动门与 case 门撞的是两个不同的资源窗口**——启动门在 dev boot 峰值后立即取值（5397→5879），而 case 期间 avail 已回到 9.8–12.8GB（会话期其它会话退出/回收）。本叶因此按契约 §6.3 把两次 start 记为 `BLOCKED`，**未 spawn 第三套栈**，也未改 runner 语义。

---

## 3. 清场（finally 语义，逐 PID 树）

| 项 | 证据 |
|---|---|
| dev 树 | `arms/clean/cleanup.json`（+ `cleanup_final.json`）：`killed` 全部按**自起 PID** `taskkill /PID <pid> /T /F`；`residue=[]` |
| 桥 8776 | `bridge_stop.rc=0`，`bridgePid=20744 bridgeKilled=true`，`guardPid=26772 guardKilled=true`，`pidfileRemoved=true`，`port_free=true` |
| 核 23338 | `kernel_stop.rc=0`，`recorded.pid=32412 owned=true`，`port_owners=[32412]`，`port_free=true`，`verdict=PASS`（`cleanup_kernel.json`） |
| 实例口 | `instance_ports_free {5239,9399,23399}=true`；`scope_ports_free {5239,9399,23399,8776,23338}=true` |
| **共享面 owner 不变** | `record_only_unchanged {8770:true,23336:true,23333:true,4096:true}`；实测 8770=pid 28480、23336=pid 9712、23333=pid 19856（Cherry）、4096 空 —— 与动手前基线逐项一致 |
| 未触碰 | dev-58 实例、共享核 4096、桥 8770、human Cherry 23333；未按进程名杀 |

---

## 4. 器械自检（不过 = D-T2，证据不作产品红/绿）

判据（逐样本，源 `arms/clean/out/cNN/timeline.json`）：`r155f_seg_flag=="on"`、`r155f_seg_install.ok==true`、`wraps` 含 `Element.setAttribute`+`Element.removeAttribute`、`errors` 无 `MutationObserver`、`seg.present==true` 且 `counts.attrs>0`、`t_commit/t_ui` 非空、`D_DOM == t_ui - t_commit`（±0.6ms）。
机器可读：`analysis/seg_health.json`；逐样本 seg 原文：`arms/clean/cases/cNN/r155f_seg.json`。

| case | 自检 | 失败项 | 结论 |
|---|---|---|---|
| c01 | PASS | — | 证据有效 |
| c02 | PASS | — | 证据有效 |
| c03 | **FAIL** | 全部 8 项（seg 未安装 / 无 `t_commit`/`t_ui`） | `UNDECIDABLE(seg_instrumentation_*)` → **不作产品红/绿** |
| c04 | PASS | — | 证据有效 |
| c05 | PASS | — | 证据有效 |
| c06 | PASS | — | 证据有效 |
| c07 | PASS | — | 证据有效 |

> 有效样本的 `install.wraps` 共 **12** 项（`Element.setAttribute` / `Element.removeAttribute` / `Element.getBoundingClientRect` / `window.getComputedStyle` / `Document.querySelectorAll` / 4 个 layout getter（`offsetWidth`/`offsetHeight`/`clientWidth`/`clientHeight`）/ `Storage.setItem` / `EventTarget.dispatchEvent` / `window.requestAnimationFrame`），`errors=[]`，`dropped=0`（6/6）；退出时 `r155f_seg_uninstall={"ok":true,"restored":13}`。

---

## 5. 逐样本表（数据）

| case | valid | D_DOM | D_commit | A_main | B_render | D_total | t_commit | t_ui | 候选段标签 |
|---|---|---|---|---|---|---|---|---|---|
| c01 | true | 298.3 | 261.7 | 147.2 | 567.3 | 714.5 | 1795013615818.0 | 1795013616116.2998 | `S_storage_or_event`, `U_unaccounted` |
| c02 | true | 223.9 | 188.2 | 408.9 | 426.2 | 835.1 | 1795013685452.2998 | 1795013685676.2 | `W1_write_before_commit`, `S_storage_or_event`, `U_unaccounted` |
| c03 | **false** | — | — | — | — | — | — | — | `UNDECIDABLE(seg_instrumentation_*)` |
| c04 | true | 229.2 | 133.2 | 125.6 | 367.8 | 493.4 | 1795013789705.5999 | 1795013789934.7998 | `W1_write_before_commit`, `S_storage_or_event`, `U_unaccounted` |
| c05 | true | 188.1 | 168.7 | 167.1 | 362.7 | 529.8 | 1795013858659.5999 | 1795013858847.7 | `W1_write_before_commit`, `S_storage_or_event`, `U_unaccounted` |
| c06 | true | 274.4 | 201.3 | 203.7 | 478.9 | 682.6 | 1795013928499.5 | 1795013928773.9 | `W1_write_before_commit`, `S_storage_or_event`, `U_unaccounted` |
| c07 | true | 240.8 | 213.9 | 118.0 | 459.8 | 577.8 | 1795014086576.0 | 1795014086816.7998 | `W1_write_before_commit`, `S_storage_or_event`, `U_unaccounted` |

p50（n=6）：`D_DOM 235.0` / `D_commit 194.75` / `A_main 157.15` / `B_render 443.0` / `D_total 630.2`。

**口径警告（使用约束，不是结论）**：本批**五分量同时**高于 R15.5e A_clean p50（165.65 / 134.0 / 125.2 / 294.2 / 422.65）。逐项差值只作方向，不可加；跨轮绝对水平不可直接比较 → 本批可用输出是**同批内结构**。
**未分离变量**：本轮全部样本都开 seg（无 seg-off 同批对照），插桩副作用与真实回归**未分离**（详见 §7.3）。

---

## 6. 承重结构（数据摘要，详细见 `analysis/seg_run1.md` §3–§8）

1. **`commit→vm` = 5.9–8.9ms（2–3% D_DOM）**；**`vm→t_ui` = 181.7–289.4ms（97–98% D_DOM）** → 承重段在 passive effect 首打点之后、该任务结束之前（6/6 同形）。
2. **终态属性写位置（5/6 可判）**：`data-cluster-state` / `data-cluster-terminated` 均为**单次写、且全部在 commit 之前**（−14.6 ~ −31.3ms）→ 标签 `W1_write_before_commit`；**窗口内不存在第二次终态写**。`c01` 窗口内**没有**这两条属性的写（仅 `data-cluster-zoom-percent@+293.3`）→ 该样本不可用于判「第一/第二 commit」写位置。
3. **commit 后的写极稀**：`in_task` 全程只有 1 条写（`data-cluster-zoom-percent=145`，落点 ≈ D_DOM−5ms）；`after_task`（t_ui 之后）稳定 3 条（`data-terminal-record` / `data-frame-id` / `data-cluster-action-notice`，+214 ~ +307）。
4. **读不承重**：窗口内读 96–99 条，读时合计 12.4–46.4ms；**落在 [commit,t_ui] 的仅 5.1–7.9ms = 2.3–3.2% D_DOM** → `R_reads_dominate` **0/6 命中**。最慢单条读（38.5ms @ −38.8ms，c01）在 **commit 之前**（属 D_commit 段）。
5. **未被包裹调用覆盖的时长 = 96.8–97.7% D_DOM**（`accounted = read + attr + storage` 的 overlap 和仅 5.4–7.9ms）→ `U_unaccounted` 6/6。**这是候选段，不是缺陷结论**：包裹面只覆盖 setAttribute/removeAttribute/6 个布局读/2 个读 API/Storage/dispatchEvent/rAF，**其余同步工作不可见**。
6. **MutationObserver 批**在 `t_rel ≈ D_DOM−0.1ms ~ −10ms` 一次性投递 91–97 条（`mut` 1 批；c04–c07 另有 4 条的第二批，落 t_ui+43~+48）；**observer 投递点 ≈ 任务末**，不能用来判「写发生在何时」（写时刻以 `attrs` 包装记录为准）。
7. **`t_ui→paint` = 233.8–472.0ms**（`paint` 相对 commit 532.1–746.4ms）；longtask 在 t_ui 之后另起 1 条（start +205~+320，dur 205–249ms）→ **不得只挪测量点**的防假绿检查：本批 paint 未收敛，D_DOM 之外仍有大块同步工作（数据事实，不作产品结论）。
8. `storage` 0/6；`events` 全在 t_ui 之后（`eureka:cluster-terminal` / `eureka:session-terminal`，+196 ~ +320）；`dropped=0`。

---

## 7. 红归因锚三件套 / BLOCKED / UNDECIDABLE 原文

> **本叶不产「产品红」**：本任务只做**观测**（popper-sword 探测模式）。按骨架红线，探测模式**只产异常候选、不产结论**。
> 因此下列不是 `red_attribution_anchor`（它不是「判据红」），而是**候选观察锚**（三件套字段齐备，供中层做红测假设时直接引用）。

### 7.1 `BLOCKED(resource_avail_low:*)`（两次 start + 一次 preflight）

```
原始日志 arms/clean/logs/*（run1_logs/start.out.log）
{"t": 50.4, "msg": "dev_ready", ..., "avail": 5397}
{"t": 150.5, "msg": "blocked", "reason": "BLOCKED(resource_avail_low:5879)"}
{"t": 47.9, "msg": "dev_ready", ..., "avail": 6252}
{"t": 63.2, "msg": "blocked", "reason": "BLOCKED(resource_avail_low:5495)"}
--preflight-only 单独跑：{"t": 0.8, "msg": "blocked", "reason": "BLOCKED(resource_avail_low:5991)"}
artifacts: arms/clean/blocked.json、arms/clean/gate/preflight.json、arms/clean/gate/readiness.json
```
- 归因：`run_r155c.preflight()` 的 `pre["avail_mb"] < AVAIL_HARD_MB(6144)` 分支；**资源门**，非产品行为。
- 处置：不 spawn 第三套栈；按契约 §6.3 记 `BLOCKED`；待 case 期间 avail 回到 9.8–12.8GB 后才继续（`--preflight-only` → PASS）。

### 7.2 `c03` 无效（器械/环境，D-T2/D-T3 类）

```
arms/clean/f40/c03/01_probe_r155c.py/stdout.log
{"tier":"single","value":"BLOCKED","reason":"kernel_face_mismatch:prokaryon", ...}
kernel_face: {"api_health_role":"executor","db_has_event_table":true,"db_has_part_table":false,
              "session_http_code":0,"old_kernel_http_code":0,...}
kernel_face_check: {"expect":"prokaryon","ok":false}
```
- 归因：`f02deep_common_r155c.classify_kernel_face()` 在 `expect=="prokaryon"` 且 `session_http_code is not None` 时要求 `==200`；该次 `_http_probe()` 走 `except Exception → {"code":0}` 分支（GET `/session/<sample_sid>` 抛异常）。**同一核在前/后 case（c01/c02/c04…）均 PASS** → 瞬态，不是核面真错配。
- 影响：该次无 `t_commit/t_ui`、无 `r155f_seg` → `UNDECIDABLE`，不计入 p50；编号已前移（**未做同号 retry**）。

### 7.3 跨轮绝对水平差异 → **当前不可判定**

```
本批（seg=on）p50:   D_DOM 235.0 / D_commit 194.75 / A_main 157.15 / B_render 443.0 / D_total 630.2
R15.5e（seg 不存在）: D_DOM 165.65 / D_commit 134.0  / A_main 125.2  / B_render 294.2 / D_total 422.65
```
- **五分量同时上移**（不是只 D_DOM 上移），且本批 `D_abort` 出现大值（32.6–325.9）。
- 三个未分离候选解释（**并列候选，不是结论**）：① seg 插桩（12 个包装器）扰动；② 机器/邻域负载与会话态差异（启动期 avail 曾低至 5495）；③ 真实回归叠加。
- 判别所需证据：同批 **seg-off** 对照样本（或 `--no-trace` 对照）→ 本轮**未做**（任务口径为只跑 seg-on）。按 popper-sword：**`当前不可判定`**，不得写成「回归确认」或「插桩导致」。

### 7.4 `BLOCKED(agent_api_not_ready:bridge=502)`（c07 首次，preflight 阶段）

```
{"t": 1.2, "msg": "blocked", "reason": "BLOCKED(agent_api_not_ready:bridge=502)"}
```
- 触发点：`preflight()` 的 `st_agent != 200` 分支，`GET http://127.0.0.1:8776/api/session/status`。
- 复核：该端点随后连测 6/6 均 `200 {"data": []}`；桥 `/healthz` 200、核 `/api/health` 200 → 瞬态上游回收窗口。
- 影响：**0 个 case 被拉跑**（无 case 证据产生），因此随后对 `c07` 的首次执行合法。

### 7.5 候选观察锚（三件套；**非红**，供中层构造红测假设）

```yaml
candidate_anchor: U_unaccounted_in_commit_task_tail
  scope: 5/6 有效样本（c02/c04/c05/c06/c07；c01 同形但无终态属性写）
  defect_stack(candidate):        # ① 哪条判据会红（尚未执行的红测判据）
    - "G-B: D_DOM 的 >=80% 必须落到具名段"  -> 当前仅 2.3~3.2%（reads）+ ~0%（attrs/storage）
  log_state(candidate):           # ② seg 原始字段
    - "out/cNN/timeline.json -> samples[0].r155f_seg.counts = {attrs:16,reads:98,storage:0,events:4,mut:2,raf:5,lt:1}"
    - "same -> samples[0].r155f_seg.attrs: data-cluster-state@-25.1 / data-cluster-terminated@-25.1（c02 例）"
    - "same -> samples[0].r155f_seg.mut[0] = {t_rel_commit: 223.8, n: 91}（≈ task 末一次性投递）"
    - "same -> samples[0].r155f_seg.lt[0] = {start_rel_commit: 233.6, dur: 214}（t_ui 之后的下一任务）"
  state_snapshot(candidate):      # ③ commit / t_ui / 写时刻
    - "c02: t_commit=1795013685452.2998 -> t_ui=1795013685676.2 (D_DOM=223.9)"
    - "c02: pre_commit 12 写（-26.3~?ms，mutation phase）; in_task 1 写 zoome-percent@+220.6; after_task 3 写 @+274.1~274.3"
  attribution_argument(candidate):
    - "不作为归因；仅指出：被包裹的 12 个 API 之和只覆盖 5.4~7.9ms，其余 96.8~97.7% 对 D_DOM 落在未包裹同步代码内，
       需要 FIX 叶用「未包裹面」的探针（例如直接对 commit→t_ui 区间做 self-profile / 细分 marks）确认承重点。"
```

---

## 8. 「当前不可判定」清单（不得概括为「正常」）

1. **跨轮 D_DOM/D_total 上移的成因**：`当前不可判定`（无 seg-off 同批对照；三候选解释未分离，§7.3）。
2. **`U_unaccounted` 96.8–97.7% 的具体归属段**：`当前不可判定`（包裹面不含该段；G-B 的「具名段」尚未达成）。
3. **`c01` 的终态属性写位置**：`当前不可判定`（窗口内无 `data-cluster-state`/`data-cluster-terminated` 写）。
4. **`t_ui→paint` 233.8–472.0ms 的构成**：`当前不可判定`（本轮只采到其 longtask 起始/dur，未细分）。
5. **`c03` 的核面自检失败（`session_http_code=0`）**：`当前不可判定`（瞬态；无核侧日志时间戳对齐）。

---

## 9. 台账留位（task_id 由本中层回填，本叶不自报）

| 节点 | subagent_type | task_id | 状态 | 第二落点 |
|---|---|---|---|---|
| RUN1 红测 | `general` | 待回填 | 已完成（6 valid / 1 invalid） | `r15_5f/arms/clean/**` + `r15_5f/analysis/seg_run1.{json,md}` + 本文件 |

---

## 10. 产物清单

| 路径 | 内容 |
|---|---|
| `test_reports/r15_5f/arms/clean/**` | runner 原生产物（`provision.json` / `gate/*` / `out/cNN/timeline.json` / `cases/cNN/*` / `f40/cNN/**` 九件 / `raw` / `trace` / `aggregate.json` / `cleanup*.json` / `blocked.json`） |
| `test_reports/r15_5f/arms/clean/cases/cNN/r155f_seg.json` | 逐样本 `rec.r155f_seg` 原样（含 window / t_commit / t_ui） |
| `test_reports/r15_5f/analysis/seg_run1.json` | 逐样本结构化数据 + 候选段标签 |
| `test_reports/r15_5f/analysis/seg_run1.md` | 人读版（主表 / 分段 / 写批次 / 最慢读 / storage·events·mut·lt / 记账 / 标签） |
| `test_reports/r15_5f/analysis/seg_health.json` | 器械自检逐样本行 |
| `test_reports/r15_5f/analysis/seg_run1.py` · `seg_run1_md.py` | 可复算脚本（只读 timeline.json；不改 runner 语义） |
| `test_reports/r15_5f/run1_logs/*.log` | 各阶段 stdout（start×2 / 批 ×4） |
| `test_reports/r15_5f/RUN1_EVIDENCE.md` | 本文件 |

---

## 11. 写边界自查（只写 `r15_5f/**`）

- 本叶全部**主动写入**均在 `test_reports/r15_5f/**`（`arms/clean/**`、`analysis/**`、`run1_logs/**`、本文件）。
- 窗口外审计（`LastWriteTime > 2026-11-18T22:39`）：
  - `public/**` = 0；`cherry-studio-v1.9/packages/**` = 0；`test_reports/r15_5e/**` = 0；`current-note.md` mtime = 21:21:50（未动）。
  - `modules/模块0_核适配层/data/b7/{status.json,logs/b7.log,logs/b7_worker.log}` 有更新 → **这是 harness `--start` 拉起的桥进程（`BRIDGE_MODULE=模块0_核适配层.u0_bridge_standalone`）自身写的运行期日志/状态**，不是我编辑的源码；与 r15_5e 同路径行为一致。
  - `.trae/documents/20261116_模块0_8770管控…协同.md`、`.trae/specs/f24-golden-baseline/gb2_wave3_ledger.md`、`.trae/specs/f38-cui-panguan-system/note.md` 有更新（23:00–23:04）→ **其他并行支线在写**（f24/f38/8770 协同），不由我任何命令产生；本叶未读写这些文件。
- 未触碰：`public/**`、`cherry-studio-v1.9/**`、根 `AGENTS.md`、`current-note.md`、`r15_5e/**`、`r16/**`；未跑 E4b / IS；未重启共享核/桥；未动 dev-58。
