# W1-G5 · f34_hang_guard_live 结构登记（SKELETON）

- 角色：f34-product-wiring / W1-G5 叶（端到端装置骨架）
- 性质：**仅结构 / 解析 / 干跑**；未启真实 dev 栈、未注入、**不产出正式 PASS**
- 消费者：W3 G6（独立验证，≠实现者）
- 召回：G0-zero-mask-meta-discipline-ritual（Zero/lelouch）逐节点显式加载

## 1. 交付物

| 文件 | 类型 | 说明 |
|---|---|---|
| `.opencode/skills/mdlt-machinery/references/recipes.yaml` | 追加 | 新增 `f34_hang_guard_live` v1.0.0 注册条目（仅追加，未改既有 recipe 语义） |
| `.opencode/skills/mdlt-machinery/references/manifests/f34_hang_guard_live.md` | 新增 | 净 manifest：recipe_id/version/applies_to/phases{P0,P1,P2,P3}/evidence |
| `test_reports/f34_product_wiring/probe/f34_hang_guard_live_probe.py` | 新增 | probe 骨架：证据字段契约 + 臂签名 + 离线 describe/self-check；live 体 TODO(W3) |
| `test_reports/f34_product_wiring/snapshots/20261202_203616/` | 快照 | 改前 `recipes.yaml` + `SHA256SUMS` + `FILES.txt` |

## 2. 结构校验结果

| 校验 | 命令/入口 | 结果 |
|---|---|---|
| recipe_id 解析（recipes.yaml yaml.safe_load） | `yaml.safe_load` 全表 + 过滤 recipe_id | `entries_total=86`，`f34_matches=1`，version `1.0.0` |
| manifest 结构闸门（适配器 validate_mdlt_manifest） | `test_reports/_harness/test_entry_adapter.py` | `ok=true`，`recipe_hit=true`，`problems=[]`，phases P0–P3，evidence 17 项 |
| runner 默认 hard + manifest 解析 | `mdlt_runner.py --recipe f34_hang_guard_live --dry-run` | argv 含 `--mdlt-gate hard --manifest …/manifests/f34_hang_guard_live.md` |
| probe 纯结构自检 | `…f34_hang_guard_live_probe.py --self-check` | `ok=true`，evidence_count=17，problems=[] |

> 未执行 live；`--live` 在 W1 以 `SKELETON_NOT_IMPLEMENTED`（exit 3）退出，不假绿。

## 3. 证据字段契约（probe 冻结）

`preflight.json / cmd.json / resources.json / progress.txt / stdout.log / stderr.log / pids.json / heartbeat.json / approve_deny.json / guard_restart.json / selfcheck.json / result.json / red_first.json / orphans.json / kill_method.json / time_wall.json / phases.jsonl`

- `pids.json`：`pre_inject[] / post_kill[] / gone[] / all_gone`，记录 `pid/ppid/name/role(root|child|grandchild)/pid_gone`。
- `kill_method.json`：`kill_method ∈ {job_object, taskkill_tree, direct}` + `evidence_ref`。
- `orphans.json`：`orphans == []` 期望。
- `approve_deny.json`：approve 臂（grant_issued / executed_within_grant）+ deny 臂（clamped / awaiting_terminate_count）。
- `guard_restart.json`：killed_pid / restarts / heartbeat_recovered / watch_exhausted / exit_code / kernel·bridge owner 不变。

## 4. 哈希

| 文件 | SHA256（改后） |
|---|---|
| recipes.yaml | `13AC295D6624C522CFFDF75EF8AF74EAD53C62F0A08AE2AF766FD238CE082F03` |
| manifests/f34_hang_guard_live.md | `8C9EF1942E205CCB471D79940BA7433A5FBD5CF2ED0C93A3A00563E4F0985EC0` |
| probe/f34_hang_guard_live_probe.py | `9EDD449F039CA6CB64A6A7A2EB98CFACB7C43B4835F6EEF8F6D83457FF6919B2` |

## 5. W2 / W3 待接项

- **W2**：无需改 recipe/manifest 语义；如 WP-A/B/C/D 接口形状冻结后有变化，由 G5 owner 追加新版本（不得就地改 run 期判据）。
- **W3（G6）**：
  1. 实现 probe live 体：`collect_process_tree`（PID 树，禁按名模糊杀）、`run_preflight`（九项前置门）、`inject_silent_command`（桥 600s 静默注入 + 回读）、`arm_approve_deny`、`arm_guard_restart`、observer（核 truth DB bash part/terminal/cancel_reason + parent/root delta）。
  2. 经 `test_entry_adapter.py --mdlt-gate hard --recipe f34_hang_guard_live` 正式执行；证据 run-scoped 唯一。
  3. 红先证两跑（RED=AssertionError / GREEN）；四值明确，`BLOCKED`/`UNDECIDABLE` 不写产品红绿。
  4. 默认 15min 窗口复跑须单独人类授权（单案>120s/整轮>300s 须 `--human-approved`）。
  5. 命令进程树收割若无 PID 消失独立证据 → 只能 `UNDECIDABLE`（D-U3），不得写「进程收割完成」。
