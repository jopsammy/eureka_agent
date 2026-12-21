# r17add_cluster_hit_area · 作业卡（F701-a 叶 L3）

> recipe_id: `r17add_cluster_hit_area` · version: `1.0.0`
> 脚本: `test_reports/r17_add_r17/_harness/r17add_case_hit_area.py`
> manifest: `.opencode/skills/mdlt-machinery/references/manifests/r17add_cluster_hit_area.md`
> 冻结共享库: `test_reports/r17_add_r17/_harness/r17add_lib.py`（v1，只读，未改）

## 它做什么

只读测量集群节点的命中面积，验证 H-UI 裁决「`[data-cluster-node]` 的 ownRect 为 0×0、真实指针只能经子元素命中」是否仍成立。**不点击、不按放、不终止、不改产品状态。**

对每个 `[data-cluster-node]`：

1. 用冻结 `node_rect_js`（`r17add_lib.resolve_click_point`）取 `ownRect`、`hit.inAnchor`、命中点坐标；
2. 可选：仅 `Input.dispatchMouseEvent(mouseMoved)` + `elementFromPoint` 校验真实指针可达性（**绝不** `mousePressed` / `mouseReleased`），随后光标归位；
3. 汇总：节点数、ownRect 非零数、可真实命中数、逐节点明细。

## 前置（重要：需面板已开）

本探针是只读的，**不会点击 `[data-cluster-tree-trigger]` 去打开面板**。运行前必须由中层/操作者使集群面板处于打开状态（`[data-cluster-panel-root]` 存在）。若面板关闭或无节点，脚本返回 `BLOCKED(panel_closed_need_open)` / `BLOCKED(no_cluster_nodes)`——这是**前置不满足**，不是产品红绿。

> 共享 envelope P0 会断言 provider/model 绑定（即使本探针不调用模型）。这是 `r17add_lib.main_envelope` 的统一前置门；若因此 `BLOCKED`，属 envelope 前置，不是 hit-area 缺陷。

## 判据（四值冻结）

| 值 | 条件 |
|---|---|
| `PASS` | 每个节点 ownRect 全为 0×0 **且** 每个节点都能解析出 `inAnchor` 命中点（0×0 锚点经子元素命中） |
| `FAIL` | 某节点 ownRect>0（口径漂移 `caliber_drift`）**或** 无可命中点 |
| `BLOCKED` | 面板关闭 / 无集群节点 / 前置不满足 |
| `UNDECIDABLE` | 全部节点 rect 读取从未发生（器械失败） |

多趟（`--n`）聚合：全 PASS 才 PASS；任一 FAIL 则 FAIL；否则按 BLOCKED / UNDECIDABLE。

本探针无点击臂：`real_pointer` / `dom_click` 均为 `null`，`counts_for_user_path=false`，不混算（双路径契约）。

## 选择器 / 坐标假设

- 面板: `[data-cluster-panel-root]`；触发器: `[data-cluster-tree-trigger]`（仅用于定位/前置说明，不点击）
- 节点: `[data-cluster-node]`；节点选择器: `[data-cluster-node="<id>"]`
- `ownRect` 来自冻结 `node_rect_js`；ownRect 为 0×0 时命中点由可见子元素解析并以 `elementFromPoint` 校验（同一 JS 内 `el === hit || el.contains(hit)`）
- CDP 口 / vite 口取本实例（`r17f_lib.PORTS`，dev-77 投影）；本叶**不**对活栈真跑

## 如何运行

```powershell
# 1) 干跑（不连 CDP，打印计划 JSON 后 exit 0）
python test_reports/r17_add_r17/_harness/r17add_case_hit_area.py `
  --case-id r17add-hit-area --out-dir test_reports/r17_add_r17/runs/<utc> --dry-run

# 2) 真实执行（由唯一入口适配器；本叶不执行，由中层串行活测）
python test_reports/_harness/test_entry_adapter.py `
  --script test_reports/r17_add_r17/_harness/r17add_case_hit_area.py `
  --script-arg --case-id --script-arg r17add-hit-area `
  --script-arg --out-dir --script-arg test_reports/r17_add_r17/runs/<utc> `
  --script-arg --pointer-mode --script-arg real `
  --script-arg --target --script-arg auto `
  --script-arg --n --script-arg 1 `
  --case-id r17add-hit-area `
  --evidence-dir test_reports/r17_add_r17/runs/<utc> `
  --mdlt-gate hard `
  --manifest .opencode/skills/mdlt-machinery/references/manifests/r17add_cluster_hit_area.md
```

CLI：`--case-id --out-dir --pointer-mode {real,dom,both} --target --n --case-wall --stall-s --dry-run`。

## 证据（run-scoped）

`preflight.json` / `result.json` / `time_wall.json` / `phases.jsonl`（envelope）+ `red_first.json` / `selfcheck.json` / `hit_area.json`（脚本）。
`hit_area.json` 含逐节点 `ownRect` / `hit_in_anchor` / `point` / `hover`、逐趟 verdict 与聚合。

## 运行状态（未做项）

- **未对 dev-77 活栈真实运行**（共享单页；活测由中层串行执行）。本叶只做 `py_compile` 与 `--dry-run`。
- 真实执行结论：`not_run`（待中层串行活测）。
- `recipes.yaml` 未注册本 recipe（本叶禁止改 `recipes.yaml`；需中层/G-B lead 补注册）。
- 若产品 ownRect 不再是 0×0，`PASS` 条件不再成立，脚本会记 `caliber_drift` 并 FAIL 逐条列出——这是前提漂移信号，不是把探测候选当结论。
