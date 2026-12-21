# r17add_root_read_four_layer · 作业卡（F701-a 叶 L3）

> recipe_id: `r17add_root_read_four_layer` · version: `1.0.0`
> 脚本: `test_reports/r17_add_r17/_harness/r17add_case_root_read.py`
> manifest: `.opencode/skills/mdlt-machinery/references/manifests/r17add_root_read_four_layer.md`
> 冻结共享库: `test_reports/r17_add_r17/_harness/r17add_lib.py`（v1，只读，未改）

## 它做什么

选 root 集群节点（`role=root` / `solver=true` / `depth=0`，否则首节点；`--target <id>` 可覆盖），对同一 root 做**四层只读取证**，读失败逐层归因：

| 层 | 来源 | 读什么 |
|---|---|---|
| L0 核真值 DB | `r17add_lib.F.kernel_terminal(kernel)` + `cherry_row(root)` | session_created / user_msgs / assistant_msgs / terminal / last_event_at_ms |
| L1 桥 | `F.bridge_state(kid)` / `F.bridge_messages(kid)` | state / terminal / run_start_seq / 可达性 |
| L2 DOM 节点属性 | `snap().rootNode` | state / activity / role / depth / runId / terminated |
| L3 detail 卡片 | `snap().detail` | errorNote / loading / taskText / outText / termination |

**禁止点击 / 终止**：本探针不点击节点、不打开卡片、不终止任何会话。若 L3 卡片当前未打开，记 `not_observed(detail_card_not_open_no_click)`，**不**据此判产品读失败。

## 前置

- 集群面板须已打开（`[data-cluster-panel-root]`）。本探针**不点击** trigger 打开面板；无节点/面板关闭 -> `BLOCKED`。
- 共享 envelope P0 会断言 provider/model 绑定（本探针不调用模型）；若因此 `BLOCKED`，属 envelope 前置，不是 root_read 缺陷。
- 若 `--target` 显式指定且节点不存在 -> `BLOCKED(target_node_absent)`。

## 判据（四值冻结）

| 值 | 条件 |
|---|---|
| `PASS` | 四层对 root 的「存在/标识/状态」可对上，或读失败带明确归因层；无未归因读失败、无身份/状态矛盾 |
| `FAIL` | 产品/观测层读失败带归因（agents.db 无行 / 映射指针空 / 核无会话 / 桥 404 / detail「读取失败」），或身份/状态失配，或读失败无归因层 |
| `BLOCKED` | root 节点缺失 / 面板关闭 / 显式 target 不存在 |
| `UNDECIDABLE` | 仅器械层失败（核 DB 文件缺失 / 桥连接错误）阻碍读取 |

- **产品读失败不静默**：`product_read_failure`（bool）与 `root_cause`（归因层）单独落 `result.json` / `root_read.json`。`PASS` 语义为「四层诊断给出完整判定」，不等于「产品健康」。
- 身份对账：DOM id -> agents.db row -> kernel_id 一致；状态对账：核 terminal 与 DOM terminated / 桥 terminal event_id 一致；非终态双方一致亦为 aligned。
- 读失败归因（L3）：`mapping-missing` / `kernel-unreachable`·`fetch-error`（可进一步用核运行时 existence 区分）/ `ipc` / 未分类。

## 选择器 / 坐标假设

- root 选取：`r17add_lib.pick_root`（role=root | solver=true | depth=0，否则首节点）
- L2/L3 全部来自 `r17f_lib.snap()` 的 `rootNode` / `detail` 字段（只读 DOM 快照）
- L0/L1 为只读 sqlite / HTTP，不发副作用请求
- CDP 口 / vite 口取本实例（`r17f_lib.PORTS`，dev-77 投影）；本叶**不**对活栈真跑

## 如何运行

```powershell
# 1) 干跑（不连 CDP，打印计划 JSON 后 exit 0）
python test_reports/r17_add_r17/_harness/r17add_case_root_read.py `
  --case-id r17add-root-read --out-dir test_reports/r17_add_r17/runs/<utc> --dry-run

# 2) 真实执行（由唯一入口适配器；本叶不执行，由中层串行活测）
python test_reports/_harness/test_entry_adapter.py `
  --script test_reports/r17_add_r17/_harness/r17add_case_root_read.py `
  --script-arg --case-id --script-arg r17add-root-read `
  --script-arg --out-dir --script-arg test_reports/r17_add_r17/runs/<utc> `
  --script-arg --pointer-mode --script-arg real `
  --script-arg --target --script-arg auto `
  --script-arg --n --script-arg 1 `
  --case-id r17add-root-read `
  --evidence-dir test_reports/r17_add_r17/runs/<utc> `
  --mdlt-gate hard `
  --manifest .opencode/skills/mdlt-machinery/references/manifests/r17add_root_read_four_layer.md
```

CLI：`--case-id --out-dir --pointer-mode {real,dom,both} --target --n --case-wall --stall-s --dry-run`。

## 证据（run-scoped）

`preflight.json` / `result.json` / `time_wall.json` / `phases.jsonl`（envelope）+ `red_first.json` / `selfcheck.json` / `root_read.json`（脚本）。
`root_read.json` 含四层逐层 `status` / `attribution`、身份/状态对账、桥 / detail 快照、多趟 verdict。

## 运行状态（未做项）

- **未对 dev-77 活栈真实运行**（共享单页；活测由中层串行执行）。本叶只做 `py_compile` 与 `--dry-run`。
- 真实执行结论：`not_run`（待中层串行活测）。
- `recipes.yaml` 未注册本 recipe（本叶禁止改 `recipes.yaml`；需中层/G-B lead 补注册）。
- 只读取证不点击：detail 卡片是否已打开取决于运行前 UI 状态；未打开时 L3 记为 `not_observed`（明确归因），不伪造读取结论。
