# W6-G1d · B2 offset 迁移后 9 案 live 叶（offset 47）· brief

> **角色**：W6-G1d（B2 迁移后 runnable 9 案 live 叶）。**日期**：2026-11-08。
> **性质**：live 复跑（经 `run_case_offset.py` + F40 唯一入口 + MDLT v2 墙）。**不宣称 V-GB-2 / B2 / GB1 / 136↔65 / 基线可信闭合。**
> **写面**：`test_reports/f24gb/w6_g1d/**` + 本 brief（+ `test_reports/f24/ledger/` 指针）+ `.trae/documents/20261108_模块0_w6g1d_live_harness加固.md` + `test_reports/instances/OFFSET_REGISTRY.md`（领用/释放）。**未写** `public/**`、`current-note.md`、用户 `DECISION_SHEET.md`、产品码、rules、根 `AGENTS.md`、legacy `.trae/documents/f13-infra-sweep/evidence/**`。
> **四锚**：委派声明「四锚已读」（`.trae/specs/f24-golden-baseline/{spec,topology,tasks,checklist}.md`）；本叶复核 checklist 六值/硬闸门段。
> **纪律**：未把 `BLOCKED/UNDECIDABLE/TIMEOUT` 写成 PASS；未碰 23333 / 共享核 / 桥的启停；未按名杀进程；未跑 700s。

---

## 〇、结论速览

| 项 | 结果 |
|---|---|
| 9 案实跑 | **0 注入**；**9/9 `BLOCKED(environment:instance_boot_renderer_crash)`** |
| 环境阻断根因 | dev-47 三次拉起均在 ~80–90s 渲染层崩溃（`Redux store 未 ready` → `Renderer process crashed exitCode=-2147483645`）；**fresh userData 复现** ⇒ 非实例数据 |
| 外部条件 | 并行支线正编辑渲染层（`store/index.ts` 04:04、`soundscape/*` 03:48–04:04）；本叶不修改他支线源码 |
| 迁移接线 | **静态 11/11 wiring**（G1c 原结果保持）；本叶加固后仍 **11/11 / gated 2 / runnable 9** |
| legacy MD5 | 前=`9235D64AE9578C89EF609111DFE763C2` → 后=`9235D64AE9578C89EF609111DFE763C2`（**未变**）；文件数 1506→1506 |
| 共享面 owner | 4096=9892 / 8770=12960 / 23333=16492 **前后不变** |
| 清理 | launcher 13284 / 35620 / 30724 各自 PID 树精确终止；5220/9380/23380 全 FREE；无 orphan；原 userData 已复原 |
| 不宣称 | V-GB-2 / B2 / GB1 / 136↔65 / 基线可信 — **均未闭合** |

> **一句话**：harness 已按 live 需要加固（心跳 / stdout 透传 / 模块 fail-closed / m3·e5 前置修补），但**当前 dev 渲染层被并行支线 WIP 破坏（Redux store 不 ready → 崩溃）**，9 案在 MDLT 前置门前即 `BLOCKED`，未注入、未产生产品红/绿。

---

## 一、前置门（未通过：实例启动失败）

- 领用前：5220/9380/23380 三口 FREE；avail **11488MB**（≥6144）；共享核 4096(pid 9892) / 桥 8770(pid 12960) / 人类 Cherry 23333(pid 16492) 均在且未触。
- `launch_instance.py --offset 47` 三次：
  1. launcher **13284**（04:10:21）→ 渲染层 04:10:56 崩溃。
  2. launcher **35620**（04:12:46）→ 渲染层 04:13:25 崩溃。
  3. launcher **30724**（04:15:58，**fresh userData**）→ 渲染层 04:17:18 崩溃。
- 每轮均满足：vite(5220)/cdp(9380) 一度 LISTEN；API(23380) 在崩溃后随进程树退出 → **preflight 无法 PASS（UI/Madoka/route/textarea 不可达）**。
- **fresh userData 复现**（原 userData 于 04:15 备份、fresh 于 04:18 保留）⇒ **不是实例数据腐蚀**，是渲染层代码/构建面问题。
- 外部证据：`store/index.ts`（04:04）、`migrate.ts`（03:48）、`soundscape/*`（03:48–04:04）在 W6-G1b（03:24–03:36 成功）之后被并行支线修改；本叶 **未修改** 这些文件。

**证据**：

| 产物 | 路径 |
|---|---|
| 启动日志（崩溃行） | `test_reports/f24gb/live_window/logs/dev-47.out.log`（`Renderer process crashed ... -2147483645`） |
| 主进程错误日志 | `test_reports/instances/dev-47/userData/logs/app-error.2026-11-08.log`（`Timeout waiting for Redux store to be ready`） |
> ⚠ 证据已删除（2026-11-23 磁盘清理）：本行引用的 `test_reports/instances/dev-47/userData/logs/app-error.2026-11-08.log` 已被回收，不可复现；判定依据 = 该实例目录内已无同名文件 + `test_reports/_cleanup_20261123/MANIFEST_P1B.tsv`。
| 应用日志 | `test_reports/instances/dev-47/userData/logs/app.2026-11-08.log`（`kernel mirror reconcile listed:4253` / store timeout） |
> ⚠ 证据已删除（2026-11-23 磁盘清理）：本行引用的 `test_reports/instances/dev-47/userData/logs/app.2026-11-08.log` 已被回收，不可复现；判定依据 = 该实例目录内已无同名文件 + `test_reports/_cleanup_20261123/MANIFEST_P1B.tsv`。
| Crashpad dumps | `test_reports/instances/dev-47/userData/Crashpad/reports/*.dmp`（04:10:55/57、04:13:25/26、04:17:18 世代） |
| fresh 实例副本（保留） | `test_reports/instances/dev-47/userData.w6g1d-fresh-20261108T0418` |

---

## 二、9 案逐项（六值 = 适配器口径；全部 BLOCKED）

> 口径：9 案 = `w6g1c_migration_brief.md` §四 S6/S7 的 `runnable_now=9`。**未注入任何提示词、未连 CDP 执行、未 POST 共享核**；阻塞发生在 **MDLT v2 前置门之前**（实例不可用），故不是产品 `FAIL`。

| # | case | 已迁移部分 | 本刀六值 | 阻塞子原因 / 备注 |
|---|---|---|---|---|
| 1 | **B01-G02** | `f13_b3_lib` CORE/EV_ROOT/cdp_page 接线 | **BLOCKED** | 环境阻断；即使实例可用，3 轮 `wait_done(240)+reload` 仍结构超 120s（w6g1b 实测 120.9s TIMEOUT），未实现 per-round 分片 |
| 2 | **B01-G08** | `m3_run` url_hint/DEADLINE + e1_cdp_lib/m3_lib 补丁 | **BLOCKED** | 环境阻断；需 CDP 9380 + 实例 agents.db |
| 3 | **B01-G09** | `CDP←9380` | **BLOCKED** | 环境阻断；需 CDP 页（渲染层） |
| 4 | **B02-V12** | `g1b.py` BASE←4096 / E←实例域 / budget←120 | **BLOCKED** | 环境阻断（MDLT 前置门）；脚本本身 kernel-only，实例不可用即不得注入（不过门不注入） |
| 5 | **B02-V13** | `partial`：BASE/E/budget 仅对 r23/gts 可迁移；g23 仍写共享 `.anchors` | **BLOCKED** | 双重：环境阻断 + **g23 主脚本指向共享 `.anchors`（未迁移）不得硬跑**；r23/gts 非 runner 主 target（`lookup` 仅主脚本），无合法执行入口 |
| 6 | **B03-D06** | `e8nest_construct` CORE/AGENTS_DB/OUT/DEADLINE 接线 | **BLOCKED** | 环境阻断；另 `e5_case_lib.ensure_dev_window_visible()` 硬编码 9333（未迁移）→ 本叶仅以 no-op 补丁避免触碰人类 Cherry，settle 子相位仍 BLOCKED |
| 7 | **B03-D08** | inject 分片（5173/9333/4096/8770/owners 参数化） | **BLOCKED** | 环境阻断；需 CDP + 专用会话 fixture；poll/case 分片未跑 |
| 8 | **B03-D09** | `f19_case1` CORE + 证据路径 + e1_cdp_lib 补丁 | **BLOCKED** | 环境阻断；case1 观察需 subagent 块（fresh 实例为 0 亦会 UNDECIDABLE）；case2/3/4 需 fixture/参数，未跑 |
| 9 | **B05-E14** | 同 B03-D09（同一 `f19_live` 资产） | **BLOCKED** | 环境阻断；与 D09 同脚本同判据（本刀无独立证据增量） |

**9 案六值计数**：`PASS 0 / FAIL 0 / BLOCKED 9 / UNDECIDABLE 0 / STALL 0 / TIMEOUT 0`。

> **fail-closed 案（不属 9，保持拒绝）**：**B02-V11** = `shared_bridge_write_denied`（默认）；**B04-F09** = `dual_instance_dedicated_window_required` + `second_instance_kill_destructive`（恒拒）。二者未跑，符合 G1c 口径。

---

## 三、迁移是否成立

- **静态接线成立**：G1c 的 11/11 `wiring_ok`、gated 2、runnable 9 在加固后复跑一致（`test_reports/f24gb/w6_g1d/static_check/offset_47_20261108T041017/summary.json`）。
- **live 未成立（本轮）**：不是迁移缺陷，而是**运行环境阻断**（渲染层不可启动）。9 案的接线/证据域/墙均已就绪，环境恢复后可直接复跑。
- **G1d harness 加固**（`.trae/documents/20261108_模块0_w6g1d_live_harness加固.md`）：
  1. `_TeeOut`（兼容 `sys.stdout.reconfigure`，透传真实 stdout 供 F40 heartbeat）；
  2. `TEST_WALL_PROGRESS_FILE` 心跳线程（防 stdout 缓冲导致的假 `STALL`）；
  3. 模块补丁 **fail-closed**（声明模块补丁失败/端点不匹配 → `BLOCKED`，不执行）；
  4. `m3_lib.load_cherry_map.__defaults__` 重绑到实例 DB（避免读人类 Cherry DB）；
  5. `e5_case_lib.ensure_dev_window_visible` no-op（避免 `SW_RESTORE` 9333 人类 Cherry）；
  6. exec 前注入脚本目录到 `sys.path` + 支持 `execute_args`（G08 `--outdir` 落实例证据域）。

---

## 四、残余 / 未落

1. **9 案未注入**：环境阻断，无任何 case PASS/FAIL/UNDECIDABLE/TIMEOUT；**不得**据本文件判产品红/绿。
2. **B01-G02** 的结构性 >120s 仍未分片（per-round runner 未实现）；即便环境恢复也会 TIMEOUT。
3. **B02-V13** 仅 `r23/gts` 部分可迁移，但非 runner 主 target；`g23` 共享 `.anchors` 未迁移，保持 BLOCKED。
4. **B03-D06** 的 `ensure_dev_window_visible` 9333 硬编码未迁移；settle 子相位保持 BLOCKED。
5. **B03-D08** 的 poll/case 分片、**B03-D09/B05-E14** 的 case2/3/4 与 live 委派 fixture 未跑。
6. **环境恢复前置**：需并行渲染层支线（f35 soundscape / store）稳定或提供已知可用构建；届时本叶的 9 案可直接复跑。

---

## 五、墙 / 资源 / orphan

- **未产生测试 case wall**（0 注入）；仅 3 次实例启动，每次 ~80–90s 后渲染层崩溃。
- 本叶总墙（04:10:21–04:18:xx）≈ **8–9 min**；单次启动 << 5min，无 `>120s` 测试轮、无 `>300s`、无 700s。
- 资源：起始 avail 11488MB、结束 11006MB（≥6144）；无本叶长驻重进程；orphan 全 `[]`。
- 未起第二 dev；未重启/停共享核 4096 / 桥 8770 / 人类 Cherry 23333。

---

## 六、清理证据（精确 PID，不按名）

- `taskkill /PID 13284 /T /F`、`/PID 35620 /T /F`、`/PID 30724 /T /F`（本叶自起 launcher 树）。
- 复核：5220 / 9380 / 23380 **全 FREE**；三个 launcher PID 均 gone；无 electron/vite 残留归属本实例。
- 共享面 owner **前后不变**：4096=**9892**、8770=**12960**、23333=**16492**。
- 实例数据：原 userData（w6g1b 状态）已复原；fresh 副本保留于 `userData.w6g1d-fresh-20261108T0418`（未删除，供诊断）。
- OFFSET_REGISTRY 已追加「47 (W6-G1d) 领用」与「47 (W6-G1d·释放)」两行。

---

## 七、三段交接

### (1) 工程过程
1. 读 w6g1c/w6g1b brief + `test_reports/f24gb/w6_g1c/**` + shard_plan + F40 README；复核 legacy MD5 基线（9235D6…）、共享 owner、avail。
2. 先写变更档 → 加固 `run_case_offset.py` / `case_specs.py`；静态复跑 **11/11 wiring / gated 2 / runnable 9**。
3. 登记 offset 47 → 三次拉起 dev-47 → 三次渲染层崩溃（Redux store 未 ready / exitCode -2147483645）→ fresh userData 复现。
4. 判定环境阻断（并行渲染层 WIP），停止注入；9 案全 `BLOCKED`。
5. 精确清理、复原 userData、复核 legacy/共享面不变；登记释放；写本 brief。

### (2) 交接状态
- **9 案未执行（0 注入）；全 `BLOCKED(environment)`；迁移静态接线成立，live 未成立。**
- **下一批入口**（环境恢复后）：逐案经 F40：
  `python test_reports/_harness/test_entry_adapter.py --script test_reports/f24gb/w6_g1c/run_case_offset.py --script-arg --offset --script-arg 47 --script-arg --readonly-attach --script-arg --target --script-arg <case> --script-arg --execute --script-arg --outdir --script-arg <ev> --script-arg --evidence-root --script-arg <writer> --case-timeout-s 120 --whole-timeout-s 120 --stall-s 30 --evidence-dir test_reports/f24gb/w6_g1d/adapter_runs/<case> --case-id <case>`
- 9 案清单：B01-G02 / G08 / G09、B02-V12 / V13、B03-D06 / D08 / D09、B05-E14（V13 仅 g23 不可跑）。

### (3) 最终结果
- 静态证据：`test_reports/f24gb/w6_g1d/static_check/offset_47_20261108T041017/**`。
- 环境证据：`test_reports/f24gb/live_window/logs/dev-47.out.log` + `test_reports/instances/dev-47/userData/logs/app-error.2026-11-08.log` + Crashpad dumps。
> ⚠ 证据已删除（2026-11-23 磁盘清理）：本行引用的 `test_reports/instances/dev-47/userData/logs/app-error.2026-11-08.log` 已被回收，不可复现；判定依据 = 该实例目录内已无同名文件 + `test_reports/_cleanup_20261123/MANIFEST_P1B.tsv`。
- legacy 未改、public 未写、current-note 未写、共享面未启停、无 orphan、dev-47 已精确释放。

---

## 八、证据索引

| 产物 | 路径 |
|---|---|
| 静态复跑 | `test_reports/f24gb/w6_g1d/static_check/offset_47_20261108T041017/summary.json` |
| 加固变更档 | `.trae/documents/20261108_模块0_w6g1d_live_harness加固.md` |
| 启动日志 | `test_reports/f24gb/live_window/logs/dev-47.out.log` / `.err.log` |
| 主进程错误日志 | `test_reports/instances/dev-47/userData/logs/app-error.2026-11-08.log` |
> ⚠ 证据已删除（2026-11-23 磁盘清理）：本行引用的 `test_reports/instances/dev-47/userData/logs/app-error.2026-11-08.log` 已被回收，不可复现；判定依据 = 该实例目录内已无同名文件 + `test_reports/_cleanup_20261123/MANIFEST_P1B.tsv`。
| 应用日志 | `test_reports/instances/dev-47/userData/logs/app.2026-11-08.log` |
> ⚠ 证据已删除（2026-11-23 磁盘清理）：本行引用的 `test_reports/instances/dev-47/userData/logs/app.2026-11-08.log` 已被回收，不可复现；判定依据 = 该实例目录内已无同名文件 + `test_reports/_cleanup_20261123/MANIFEST_P1B.tsv`。
| Crashpad | `test_reports/instances/dev-47/userData/Crashpad/reports/*.dmp` |
| fresh 副本 | `test_reports/instances/dev-47/userData.w6g1d-fresh-20261108T0418` |
| registry | `test_reports/instances/OFFSET_REGISTRY.md`（W6-G1d 领用/释放） |
| 本 brief | `.trae/specs/f24-golden-baseline/ledger/w6g1d_live_brief.md` |
| 指针 | `test_reports/f24/ledger/w6g1d_live_brief.md` |

---

**声明：本文件不宣称任何 case PASS；未跑 live（0 注入）；未改任何 oracle/判据；未写 `public/` / `current-note.md` / 用户 `DECISION_SHEET.md` / 产品码 / rules / 根 `AGENTS.md` / legacy 证据；未启停共享核 4096 / 桥 8770 / 人类 Cherry 23333；未扩用 700s；`BLOCKED(environment)` 不等于产品红/绿；V-GB-2 / B2 / GB1 / 136↔65 / 基线可信均未闭合。**
<!-- 2026-11-23 证据删除登记 · 依据 MANIFEST_P1B.tsv · 执行者 Lelouch/Zero 集群 -->
