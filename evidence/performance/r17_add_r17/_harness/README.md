# R17 双路径取证 harness（F701-a）· 作业卡索引

> 组级共享库 = `r17add_lib.py`（契约 v1，冻结）。本目录是 R17「真实指针 + DOM 对照」
> 同 run 分标签取证的唯一操作面。`recipe_id / version` 与 `recipes.yaml` 逐字一致。

## 0. 契约（不可混算）

| 字段 | 语义 | 谁能支撑 case PASS |
|---|---|---|
| `pointer_mode` | 本 case 走哪条路径：`real_pointer` / `dom_click` / `both` | — |
| `real_pointer` | CDP `Input.dispatchMouseEvent`（mouseMoved/Pressed/Released）；`isTrusted` 由页内监听器采集；含 `ownRect` / `hit.inAnchor` / `trusted{n,types}` / `t_action` | **是（唯一）** |
| `dom_click` | `element.click()` 程序化对照；`path_class=contrast_not_user_path`、`counts_for_user_path=false` | 否（只能 `OBSERVED_ONLY`） |
| `verdict` / `basis` | case 四值 + 取得路径；`PASS` 必须 `basis=real_pointer` | — |

- 同一个控件在同一 run 内**双激活**会被 `check_collision()` 拒绝（`BLOCKED(same_target_double_action_refused)`）。破坏性流程必须拆成两个 case id（real / dom）。
- `case_verdict(None, "PASS", basis="dom_click") == "OBSERVED_ONLY"`，永远拿不到 `PASS`。
- 0×0 锚点（cluster node）不靠 DOM `.click()` 绕过：`resolve_click_point()` 用可见子元素解析出真实可命中点，并以 `hit.inAnchor` 自证。

## 1. recipe 一览

| recipe_id | v | 脚本 | 说明 | 作业卡 |
|---|---|---|---|---|
| `r17add_dual_path_contract` | 1.0.0 | `r17add_selftest.py` | 离线契约自检（RED/GREEN，无 CDP） | 本文件 §4 |
| `r17add_p0_four_step_dual` | 1.0.0 | `r17add_case_p0.py` | P0 四步 terminate 双路径 + 核 terminal | `../r17_add_r17_01/README.md` |
| `r17add_ui_normal_stop` | 1.0.0 | `r17add_case_normal_stop.py` | 普通 UI 停止（真实指针 pause） | `../r17_add_r17_02/README.md` |
| `r17add_cluster_hit_area` | 1.0.0 | `r17add_case_hit_area.py` | 集群节点命中面积只读探针（0×0） | `../r17_add_r17_03/README.md` |
| `r17add_root_read_four_layer` | 1.0.0 | `r17add_case_root_read.py` | root 四层只读取证 | `../r17_add_r17_04/README.md` |
| `r17add_bridge_kernel_state` | 1.0.0 | `r17add_case_state_compare.py` | 桥/核/DB/DOM 四层 state 对照 | `../r17_add_r17_05/README.md` |
| `r17add_dtotal_child_stop_n21` | 1.0.0 | `r17add_case_child_stop.py` | child-stop D_total 采样（n≥21，P5） | `../r17_add_r17_06/README.md` |

## 2. 唯一入口（F40）与命令

```powershell
# 静态契约自检（推荐冒烟；无 CDP）
python test_reports/_harness/test_entry_adapter.py `
  --script test_reports/r17_add_r17/_harness/r17add_selftest.py `
  --script-arg --out-dir --script-arg test_reports/r17_add_r17/runs/<utc>/<case-id> `
  --case-id r17add-selftest `
  --evidence-dir test_reports/r17_add_r17/runs/<utc> `
  --mdlt-gate hard `
  --manifest .opencode/skills/mdlt-machinery/references/manifests/r17add_dual_path_contract.md

# 活测（dev-77，串行；先 P0 门）
python test_reports/_harness/test_entry_adapter.py `
  --script test_reports/r17_add_r17/_harness/r17add_case_p0.py `
  --script-arg --out-dir --script-arg test_reports/r17_add_r17/runs/<utc>/r17add-p0-real `
  --script-arg --pointer-mode --script-arg real `
  --case-id r17add-p0-real `
  --evidence-dir test_reports/r17_add_r17/runs/<utc> `
  --mdlt-gate hard `
  --manifest .opencode/skills/mdlt-machinery/references/manifests/r17add_p0_four_step_dual.md
```

- 直跑 `python r17add_case_*.py` **不构成证据**；正式执行/复跑/取证只经 `test_entry_adapter.py`。
- 证据 run-scoped 唯一：`<evidence-dir>/<case-id>/`；库会拒绝复用已有 `result.json` 的目录（`R17ADD_ALLOW_REUSE` 仅调试用，不得用于正式证据）。
- 代码级墙：`step<=30s` / `case<=110s`（上限 120）/ `whole<=300s` / `stall 30s`；超墙 = `UNDECIDABLE`，≥300s 的单轮必须先取人类授权。

## 3. 四值口径

- `BLOCKED`：前置 / 资源 / 实例不满足 → 未进入被测路径。
- `UNDECIDABLE`：观测动作未发生 / 器械自检不成立（例如真实指针 0 个 trusted 事件）。
- `PASS`：前置通过 + 自检成立 + 逐环判据全满足，且 `basis=real_pointer`。
- `FAIL`：自检成立但某环判据不满足（带环名与实测值）。
- `needle>0` / `rc=0` / 空值 / DOM 臂成功 → **都不是 PASS**。

## 4. 红先证（契约常驻回归）

`r17add_selftest.py` 每次运行都产出 `red_first.json`：

- RED：`legacy` 把 DOM 臂成功当用户路径 → `AssertionError`（`ContractViolation` ⊂ `AssertionError`）；`legacy` 同控件双激活违反不变量 → `AssertionError`。
- GREEN：real PASS → PASS / basis=real_pointer；dom PASS → OBSERVED_ONLY；双标签字段分离且 `ownRect` + `hit.inAnchor` 保留；collision guard 默认 BLOCKED、显式 allow 放行。

## 5. KPI 边界（重要）

- **未在 `recipes.yaml` 注册的 recipe 一律只作诊断**：`--mdlt-gate hard` 会 `BLOCKED(recipe_unknown)`；**不得降档（off/warn）后把诊断结果写成 KPI PASS**。
- 已注册 recipe 的 PASS 也只是「该 recipe 覆盖的判据成立」，不等于产品域整体 KPI 通过；P5 `D_total<300ms` 只由 `r17add_dtotal_child_stop_n21` 在 `valid_n>=21` 时给结论。
- 诊断与 KPI 的区分必须落在 `result.json.recipe / basis / checks`，不得靠口头说明。

## 6. 已知缺口（随活测回填）

1. 活测进度（2026-11-21，dev-77，全经 F40 `--mdlt-gate hard`）：
   - `r17add_dual_path_contract` → **PASS**（`runs/20261121T103144/r17add-selftest`）
   - `r17add_p0_four_step_dual` real → **PASS**（`runs/20261121T104024/r17add-p0-real`）
     real pointer 四步全 PASS；`t_decide` = confirm 页面时钟；核 `terminal.reason=interrupted`
     （`interrupt_id` 非空，`appended_at_ms` 与 t_decide 差 ~0.1ms）；DOM 终态 +640ms。
   - `r17add_p0_four_step_dual` dom → `OBSERVED_ONLY`（`runs/20261121T104049/r17add-p0-dom`）
     同一功能经 `.click()` 也能终止，但**不产生 PASS**——双路径分列样本。
   - `r17add_cluster_hit_area` → `FAIL(caliber_drift:own_rect_nonzero)`（`runs/20261121T103233/r17add-hit-area`
     + `ANOMALY.md`）。当前节点 `DIV 78×89`（非 0×0），属**异常候选**，非产品红。
   - 其余 recipe 尚未活测。
2. **bash 政策事实（跨 recipe）**：dev-77 的 bash 对 `ping -n N` 有 `N ∈ 1..180` 限制，
   `ping -n 240` 会被 `bash_not_allowed` 立即拒绝 → 子代理秒完成、树「假忙」。
   所有建树提示词已统一改为 `ping -n 180`，并以**核侧未终态**作为「真忙」第二证据源
   （`_kernel_liveness`：DOM busy 可能滞后核终态约 1s）。
3. `r17add_dtotal_child_stop_n21` 单 case 装不下 21 条：按「多 case 串行 + `--samples-file`
   聚合 + `--finalize`」执行；未获授权不得单轮 >120s。
4. `both` 模式对破坏性流程默认拒绝（同控件双激活）；DOM 对照只能拆成独立 case。
5. `identity`（`|D_total-(A_main+B_render)|<=2ms`）依赖 `t_main` 源；首个样本需先确认
   `t_main_source` 可用（P0 已记录 `t_page_action` 与 DOM `t_dom_terminal`，可作为 A/B 起点）。
6. adapter 的 `--whole-timeout-s` 默认 300 会要求 `--approved-overrun`；小 case 建议显式
   `--case-timeout-s 110 --whole-timeout-s 120`，避免把「参数默认值」误读成需要授权。
