
## F701-a 统一收口 · 第二轮（2026-11-21，后端工具调度修复后）

### 栈（只读核对）

- kernel 23349 LISTEN owner = **34812** = `/api/health.pid`（`healthy/ready`）
- bridge 8788 LISTEN owner = **35800** = `/healthz.pid`（`kernelChannel=up`，`kernelBaseUrl=http://127.0.0.1:23349`）
- vite 5250 / CDP 9410 / API 23410 owner = 17304 / 34184 / 34184
- 前端新代码：`[data-cluster-node]` ownRect=`65.39×74.78`（非 0）；panel 开时 pause 中心 `elementFromPoint`
  = `svg.lucide-circle-pause`（`occluded=false`）

### A–F 结果（F40 hard，独立 run）

| case | recipe / 模式 | verdict | 证据 |
|---|---|---|---|
| A | r17add_p0_four_step_dual / real | **PASS** | `runs/A-20261121T132021/r17add-p0-real`（panel_open_at_start=true；四步 PASS；核 interrupted seq5） |
| B | r17add_ui_normal_stop / real + panel open | **PASS** | `runs/B-20261121T132035/r17add-normal-stop`（occluded=false，trusted 2，delta **5.5ms**，interrupted） |
| C | r17add_cluster_hit_area / four_step v1.1.0 | **PASS** | `runs/C-20261121T132046/r17add-hit-area-fourstep`（ownRect 非0，四步，interrupted seq5） |
| D | r17add_bridge_kernel_state / core | **PASS** | `runs/D-20261121T132107/`（term-first+state-core；核/桥 200、event/reason 一致、unknown 404） |
| E | r17add_root_read_four_layer / ui_adopt | **PASS** | `runs/E-20261121T132124/r17add-root-read`（adopt 200 n=2，无 fetch-error） |
| **F** | **r17add_multi_task_parallel / UI** | **PASS** | `runs/F-20261121T132255/r17add-multi-task` |

**MDLT overall：A–F 6/6 PASS**（recipe 级；非产品 KPI）。

### F 事件序列（核真值，root `ses_fu6ygvjc7ypjbh4s7qwxo3eo`）

```
seq4 tool.call   task call_00_JMuDSd4…  (C1)
seq5 tool.call   task call_01_d2HQlj…  (C2)
seq6 tool.call   task call_02_hUDDH1…  (C3)
seq7 tool.result task call_00… ok=true
seq8 tool.result task call_01… ok=true
seq9 tool.result task call_02… ok=true
...  seq15 session.terminal reason=completed term_7c62ecd7…
```

判据：`task_calls=3`、`task_results=3`、逐 `tool_call_id` 配对成立、`max(call.seq)=6 < min(result.seq)=7`（同批先写）、
`session.terminal` 存在、DOM 四节点 `succeeded`（无 running）、「添加会话」前后均 enabled。
**上轮 stuck running 在本场景未复现。**

### harness 变更（仅测试面）

- 新增 `r17add_case_multi_task.py`（F）+ manifest `r17add_multi_task_parallel.md` + recipes 登记 1.0.0。
- `r17add_case_p0.py` 增加 `panel_open_at_start` 记录（A 的起始面板状态入证）。
- 其余 A–E 沿用上一轮已修 harness（无再改）。

### P5（child-stop n≥21）可执行命令（本轮**不跑**）

```powershell
# 一个批次（<=10 样本，<=110s），串行多批 -> 聚合
python test_reports/_harness/test_entry_adapter.py `
  --script test_reports/r17_add_r17/_harness/r17add_case_child_stop.py `
  --script-arg --out-dir --script-arg test_reports/f701a/p5_20261121/runs/b1/<case> `
  --script-arg --n --script-arg 10 `
  --script-arg --samples-file --script-arg test_reports/f701a/p5_20261121/samples.jsonl `
  --script-arg --batch-id --script-arg b1 `
  --case-id p5-b1 --evidence-dir test_reports/f701a/p5_20261121/runs/b1 `
  --case-timeout-s 110 --whole-timeout-s 120 --mdlt-gate hard `
  --manifest .opencode/skills/mdlt-machinery/references/manifests/r17add_dtotal_child_stop_n21.md

# 收口（第三次或之后）
python test_reports/r17_add_r17/_harness/r17add_case_child_stop.py `
  --out-dir test_reports/f701a/p5_20261121/finalize --finalize `
  --samples-file test_reports/f701a/p5_20261121/samples.jsonl
```

预计：单样本约 6–8s（建树另 ~3s/树）；21 valid ≈ **170–200s** ⇒ **2–3 批**（每批 ≤10 样本、≤110s），
严格串行；风险 = kernel guardian churn（重启后 runtime 会话丢失，`--finalize` 会报
`UNDECIDABLE(insufficient_valid_samples)`，不凑数）。**不得据本轮任何数据声称 `<300ms` 达标。**
