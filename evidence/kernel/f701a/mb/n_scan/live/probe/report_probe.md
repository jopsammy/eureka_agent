# MB-1-probe — live 计数器补齐（两臂 OFF/ON）· 第四轮（6 档补齐，dev-55 / env 36e34907 / A-6 门）

> **叶**：`MB-1-probe`（F701-a-MB，向 MB lead 汇报）｜ **轮次**：2026-11-15 第四轮（补跑 N=20/100/160）
> **测量范围**：`measurement_scope=live`，**`env_id=36e34907`**（`env/env_manifest_live55.json`）
> **实例**：dev-55（offset 55）｜ vite 5228 / CDP 9388 / API 23388 ｜ 核 4096、桥 8770 只读 attach ｜ Cherry 23333 未触碰
> **资源门口径**：**PL 裁决 A-6** —— 硬门仅 ① `avail≥6144MB` ② 测量装置 RSS ≤1024MB；DUT（electron/vite）RSS **只报告**。
> **本文件不是 gate**：不是产品红/绿，不写「增量已证明」，不代表 MB-1 闭合。

## AD-1（首段）

MB-1-probe 在 dev-55（offset 55；vite 5228 / CDP 9388 / API 23388）完成 **6 档 × 两臂 × (2 warmup + 7 有效样本)** 的只读计数器采集：探针经 CDP 在 page 上下文 `import(<Vite dev 模块 URL>)` 取 `modules/模块12_集群树可视化/src/domain/structureState.ts` 的模块实例（`typeof isProbeSnapshot === 'function'`，导出面含 `isProbeSnapshot/isProbeReset/isMark`），每样本「`isProbeReset()` 基线复位 → 关/开集群树面板强制重挂载 → 2×rAF+250ms 沉降 → 再取快照差分」。6 档全部 **PASS**：`rendered_nodes` = 10 / 20 / 50 / 65 / 65 / 65（N≥100 实测均为 `min(N,65)`，标 `rendered_capped_at_65`；`CLUSTER_ISO_MAX_NODES=160` 是 iso 渲染开关，不等于去掉 `MAX_SUBTREE_NODES=64` 的子树上限），`path` 全为 `iso`，`visible_roots` 全为 1（**无 mirror 回填污染**）。资源按 A-6 判定：装置 RSS 36.8–37.5MB（门 1024）、F40 适配器 `adapter_rss_mb_max≈27.4–27.6MB`，全程 `avail` 最低 **8369.8MB**（门 6144）⇒ **无 BLOCKED**；DUT 峰值（dut≤1618MB、tree≤2706MB）仅记录。观测事实：OFF 臂计数**非零**（`isoNodeRenders/railRebuilds/isoRebuilds/pointsRebuilds/labelSolves/cameraApplies/fitCalls/canvasRenders`），与读码一致（`isProbeBump` 无 `isIsProbeEnabled()` 门控）——口径「**产品计数器始终自增，与探针开关无关**」；`labelSolveReuses/panelRenders/panelCompares` 在 OFF 恒 0、ON 非 0；ON 的 `rail/iso/pointsRebuilds` 恒为 2（OFF 为 3–5）。这些都**只作观测与门控事实，不构成「增量已证明」**。红先证两跑于上一轮已实际执行并保留证据（RF-PROBE-1 GREEN exit 0 / RED `AssertionError` exit 1；RF-PROBE-2 GREEN exit 0 / RED `AssertionError` exit 1）。

## 1. 三值结论

| 对象 | 三值 | 理由 |
|---|---|---|
| **artifact：6 档 × 两臂采样** | `已闭合` | 12 个 artifact 全 PASS，各 7 有效样本；`SUMMARY_STATUS PASS` |
| **arm：探针面 + 实例同一性** | `已闭合` | 每档 `identity_self_check.verdict=PASS`（`isoNodeRenders` 随挂载增长，与 rendered 同量级） |
| **artifact：红先证 RF-PROBE-1/2** | `已闭合` | GREEN exit 0；RED stderr 末异常 `AssertionError`、exit 1（预期形态） |
| **「OFF 臂恒 0」** | `未证明` | 实测 OFF 非零；读码亦倾向非零（无门控） |
| **状态-only 20 tick** | `当前不可判定` | `UNDECIDABLE(no_state_only_injection_surface)`；无只读注入面，未用点击冒充、未写 0 |

## 2. 两臂 × 6 档表（`n/p50/p95`，nearest-rank，7 有效样本）

| N | arm | rendered | capped | path | isoNodeRenders | railRebuilds | labelSolves | labelSolveReuses | cameraApplies | fitCalls | panelRenders | panelCompares | canvasRenders |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 10 | off | 10 | false | iso | 7/53/53 | 7/4/4 | 7/5/5 | 7/0/0 | 7/4/4 | 7/4/4 | 7/0/0 | 7/0/0 | 7/8/8 |
| 10 | on | 10 | false | iso | 7/39/39 | 7/2/2 | 7/4/4 | 7/2/2 | 7/2/2 | 7/2/2 | 7/3/3 | 7/3/3 | 7/6/6 |
| 20 | off | 20 | false | iso | 7/103/103 | 7/4/4 | 7/5/5 | 7/0/0 | 7/4/4 | 7/4/4 | 7/0/0 | 7/0/0 | 7/8/8 |
| 20 | on | 20 | false | iso | 7/59/79 | 7/2/2 | 7/4/4 | 7/1/2 | 7/2/2 | 7/2/2 | 7/2/3 | 7/2/3 | 7/5/6 |
| 50 | off | 50 | false | iso | 7/153/255 | 7/3/5 | 7/4/6 | 7/0/0 | 7/3/5 | 7/3/5 | 7/0/0 | 7/0/0 | 7/6/10 |
| 50 | on | 50 | false | iso | 7/149/199 | 7/2/2 | 7/4/4 | 7/1/3 | 7/2/2 | 7/2/2 | 7/2/4 | 7/2/4 | 7/5/7 |
| 100 | off | **65** | true | iso | 7/198/330 | 7/3/5 | 7/4/6 | 7/0/0 | 7/3/5 | 7/3/5 | 7/0/0 | 7/0/0 | 7/6/10 |
| 100 | on | **65** | true | iso | 7/194/259 | 7/2/2 | 7/4/4 | 7/1/3 | 7/2/2 | 7/2/2 | 7/2/4 | 7/2/4 | 7/5/7 |
| 160 | off | **65** | true | iso | 7/198/330 | 7/3/5 | 7/4/6 | 7/0/0 | 7/3/5 | 7/3/5 | 7/0/0 | 7/0/0 | 7/6/10 |
| 160 | on | **65** | true | iso | 7/259/259 | 7/2/2 | 7/4/4 | 7/2/3 | 7/2/2 | 7/2/2 | 7/3/4 | 7/3/4 | 7/6/7 |
| 200 | off | **65** | true | iso | 7/200/330 | 7/4/5 | 7/5/6 | 7/0/0 | 7/4/5 | 7/4/5 | 7/0/0 | 7/0/0 | 7/8/10 |
| 200 | on | **65** | true | iso | 7/195/259 | 7/2/2 | 7/4/4 | 7/2/3 | 7/2/2 | 7/2/2 | 7/3/4 | 7/3/4 | 7/6/7 |

其余可得项（全 12 个 artifact）：`terminalCommits 7/0/0`、`retreeCommits 7/0/0`、`labelItemRenders 7/0/0`；`isoRebuilds` / `pointsRebuilds` 与同档 `railRebuilds` 完全同值同形（OFF 3–5、ON 恒 2）。

- **无 MISSING、无 UNDECIDABLE 计数档**；机读：`n_scan_probe_summary.json/.csv`（`SUMMARY_STATUS PASS`，语义 =「采集可采性」，非产品绿）。
- `N≥100` 三档一律标 `rendered_capped_at_65`：`capped=true`，`rendered_nodes=65`，**不得读成「大 N 达标」**。

## 3. 资源（A-6 分类，每档首末各一次）

| N | arm | 装置 RSS（硬门≤1024） | DUT 单进程 max（只报告） | tree（只报告） | avail（硬门≥6144） |
|---|---|---|---|---|---|
| 10 | off→on | 36.9 / 37.1 MB | 1262 → 1132 MB | 2308 → 2200 MB | 8971 → 9041 MB |
| 20 | off→on | 37.3 / 37.5 MB | 1469 → 1618 MB | 2500 → 2661 MB | 9997 → 9521 MB |
| 50 | off→on | 36.9 / 37.1 MB | 1151 → 1167 MB | 2143 → 2290 MB | 9059 → 8944 MB |
| 100 | off→on | 36.8 / 37.2 MB | 1478 → 1478 MB | 2536 → 2632 MB | 9404 → 9501 MB |
| 160 | off→on | 36.9 / 37.2 MB | 1460 → 1544 MB | 2566 → 2706 MB | 9605 → 9516 MB |
| 200 | off→on | 37.4 / 37.5 MB | 810 → 1146 MB | 1916 → 2270 MB | 9752 → 9044 MB |

- F40 适配器：`adapter_rss_mb_max = 27.43–27.60MB`、`child_rss_mb_max ≤ 45.2MB`，全程远低于 1024。
- **全轮 avail 最低 = 8369.8MB**（`probe_N200_both`，RSS `avail_mb_min`），从未 <6144。
- DUT 峰值（dut 1618MB / tree 2706MB）按 A-6 **仅记录**，未写成器械缺陷、未触发 BLOCKED。

## 4. 观测事实（只作观测，不作增量判据）

1. **OFF 臂计数非零** ⇒ 口径「产品计数器始终自增，与探针开关无关」（`isProbeBump` 调用点无 `isIsProbeEnabled()` 门控；`isIsProbeEnabled` 仅作标注，`structureState.ts:159`）。
2. **OFF 恒 0 的三项**：`labelSolveReuses / panelRenders / panelCompares` 在 OFF 一律 0；ON 非 0（N=200：`2/3`、`3/4`、`3/4`）。与「复用/比较器仅在增量路径执行」一致——**仍只是观测**。
3. **ON 的重建计数稳定在 2**：`railRebuilds/isoRebuilds/pointsRebuilds` OFF 3–5 → ON 恒 2（6 档一致）；`isoNodeRenders` p50 亦略低。**不作「增量已证明」**。
4. **N 与量级**：`isoNodeRenders` p50 随 N 上升（10→53/39、20→103/59、50→153/149、100/160/200 封顶后 194–259），与渲染节点量级同阶，未出现恒 0 或恒定假信号。
5. `terminalCommits / retreeCommits / labelItemRenders` 全档恒 0：观测面在当前场景（静态挂载、无终止/dom-flip、无 label item 重建）未被触发；**记为 0 是实测值，不是缺省填充**。

## 5. 红先证（上一轮实跑，本轮沿用；未重跑改动）

| 用例 | 模式 | 断言 | 实测 | exit |
|---|---|---|---|---|
| `RF-PROBE-1` | GREEN | `isoNodeRenders_delta > 0` | `import_ok=true`，delta **271** | **0（PASS）** |
| `RF-PROBE-1` | RED | 同断言 + 坏模块 URL | `import_ok=false`，delta **0** → `AssertionError` | **1（预期）** |
| `RF-PROBE-2` | GREEN | `rendered_nodes == min(200,65)` | **65** | **0（PASS）** |
| `RF-PROBE-2` | RED | `rendered_nodes == 200` | 65 → `AssertionError` | **1（预期）** |

证据：`probe/redfirst_probe_{identity,cap}_{green,red}.json` + 对应 case 的 `stderr.log`。
本轮 N=100/160 的 `rendered_nodes=65` 为 `RF-PROBE-2` GREEN 断言（`==min(N,65)`）的第二组独立实测支撑；RED 侧「`==N` 必红」已在 N=200 实证。

## 6. 墙实值 / 九件套（本轮新增 3 档）

| case | status | wall | exit |
|---|---|---|---|
| probe_N20_both | PASS | **55.091s** | 0 |
| probe_N100_both | PASS | **64.402s** | 0 |
| probe_N160_both | PASS | **64.408s** | 0 |
| probe_summary / self_check / restore | PASS ×3 | 0.54 / 0.53 / 0.53s | 0 |

（前轮：N10 55.177s、N50 67.601s、N200 73.525s。）
全部 case **九件套齐**（`result/time_wall/preflight/cmd/stdout/stderr/progress/resources/orphans`），**orphans=0**；`PROGRESS` 心跳覆盖 seed / quiet / reload / eureka / route / panel / 每样本。

## 7. DB backup / restore

| 项 | 值 |
|---|---|
| backup | `test_reports/f701a/mb/dev/agents_db_backup_dev-55.db`（seed 设备建立，sha256 见 `seed_backup.json`） |
| restore（本轮 12:00:58Z） | `ok=true`；**post: `sessions_total=8168 / seed_rows=0 / visible_roots=1 / session_messages_total=0`**（`post_restore.db_path = test_reports/instances/dev-55/userData/Data/agents.db`） |

## 8. 是否有 MISSING

**无**。6 档 × 2 臂 = 12 个 artifact 全部实测 PASS；缺档清单为空。

## 9. 复算命令（唯一入口）

```powershell
# 单档两臂（逐档独立；替换 N 与 case-id）
python test_reports/_harness/test_entry_adapter.py --script test_reports/f701a/mb/n_scan/live/probe/probe_arm.py --script-arg --arm --script-arg both --script-arg --n --script-arg 20 --case-id probe_N20_both --evidence-dir test_reports/f701a/mb/runs/<ts>_p55_N20 --cwd D:\eureka_agent --case-timeout-s 120 --whole-timeout-s 300 --step-timeout-s 30 --stall-s 30 --rss-limit-mb 1024 --approved-overrun --approval-ref human-20261115-MB-live-300

# 汇总 / 自检 / restore
python test_reports/_harness/test_entry_adapter.py --script test_reports/f701a/mb/n_scan/live/probe/build_probe_summary.py --script test_reports/f701a/mb/n_scan/live/probe/build_instrument_self_check.py --script test_reports/f701a/mb/n_scan/live/seed_sessions.py --script-arg restore --script-arg --own-offset --script-arg 55 --script-arg --runtime-ports --script-arg test_reports/runtime_ports_dev-55.json --case-id probe_summary --case-id probe_self_check --case-id probe_seed_restore --evidence-dir test_reports/f701a/mb/runs/<ts>_p55_build --cwd D:\eureka_agent --case-timeout-s 120 --whole-timeout-s 300 --step-timeout-s 30 --stall-s 30 --rss-limit-mb 1024 --approved-overrun --approval-ref human-20261115-MB-live-300

# 红先证（DB 已 restore，需先跑一档 seed 或直接跑带 seed 的默认路径）
python test_reports/_harness/test_entry_adapter.py --script test_reports/f701a/mb/n_scan/live/probe/redfirst_probe.py --script-arg --check --script-arg cap --script-arg --mode --script-arg red --case-id rf_cap_red --evidence-dir test_reports/f701a/mb/runs/<ts>_rf_cap_red --cwd D:\eureka_agent --case-timeout-s 120 --whole-timeout-s 300 --step-timeout-s 30 --stall-s 30 --rss-limit-mb 1024 --approved-overrun --approval-ref human-20261115-MB-live-300
```

## 10. 明确声明

- **不是 gate**；不写产品红/绿；**不写「增量已证明」**（增量判据归 IS）。
- 计数**只作观测**；ON/OFF 对比只作「计数器可见性 / 门控事实」证据；缺项不 0 填（本文件无缺项）。
- 未改产品代码/契约/默认开关；只经 CDP 置位既有 flags（`__eureka_is_probe=true`，`__eureka_is_incremental` 实际值逐臂记录在 `instrument_self_check.prepare.flags`）。
- 未触碰 4096/8770/23333；未重启/未按名杀 dev-55；DB 已还原 8168 行 / seed_rows=0。
