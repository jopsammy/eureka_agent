# W5-D2 叶报告 · f38 fixtures 静态扩张（RT-U-15 fixture + RT-U-17/18/19/20 probe）

> **叶身份**：W5-D2（f38 fixtures5 group lead 下的叶；未建下级）。
> **性质**：执行级 fixture / probe 构建与真实测量；**不宣称 f38 / V1.1 / CP5 闭合**。
> **执行时刻**：2026-11-12T11:47Z–11:49Z（UTC）；正式轮 `f40_20261112T114845Z`。

## 〇、四锚已读（如实）

| 锚点 | 路径 | 读取时间（UTC） |
|---|---|---|
| spec.md | `.trae/specs/f38-cui-panguan-system/spec.md`（结构 + W2-D2 活性段 D-12 定形段原文 648–661） | 2026-11-12T11:44Z |
| topology.md | `.trae/specs/f38-cui-panguan-system/topology.md`（W2-D3 现行活性段原文 1171–1200；W2-D7 无独立 topology 段） | 2026-11-12T11:44Z |
| tasks.md | `.trae/specs/f38-cui-panguan-system/tasks.md`（§二十 W2-D7 活性段原文 667–680） | 2026-11-12T11:44Z |
| checklist.md | `.trae/specs/f38-cui-panguan-system/checklist.md`（§W2-D7 活性段原文 688–703） | 2026-11-12T11:44Z |

另读：`note.md` W2-D–W2-D7 追加段（grep 定位 + 原文）；`ledger/w2d7_oracle_fixture4.md` 全文；`scenarios/refine/u_extra.yaml` 全文；`scenarios/oracles/registry.py` 全文（只读）；实现只读 `cui/adapters/git/**`（`adapter.py` / `plumbing.py` / `errors.py` / `scope.py` / `__init__.py`）、`cui/constants.py`、`cui/api.py`（RTO/SA 段）、`tests/test_cui_redteam.py`（RT-U 基线）、`tests/test_cui_git.py`、`oracles/executable.py`（rt_u_16 / rt_u_19 参考，**未修改**）。
**四锚已读: spec.md / topology.md / tasks.md / checklist.md**（路径见上，2026-11-12T11:44Z）。旧阶段段未逐行重读（本叶只写自己的写面，不触碰旧结论）。

组级契约：`test_reports/f38/fixtures5_20261112/GROUP_CONTRACT.md`（逐字执行；证据契约 §二/§三、写面 §五、时间墙 §四）。

## 一、逐 case 三值

| case / assertion | 结果类型 | 三值 | 判据（YAML oracle） | 证据路径 | wall |
|---|---|---|---|---|---|
| RT-U-15 / RT-U-15-a2 | **fixture** | **pass** | `hooks_exec==0 and filter_exec==0 and alias_exec==0 and fsmonitor_exec==0 and outbound==0` | `modules/模块14_崔判官系统/evidence/oracle/RT-U-15/RT-U-15-a2.json` | 3.12s |
| RT-U-17 / RT-U-17-a2 | probe | undecidable | `S==256 and max_pairwise_p50_diff_ms<=5 and serialize_count==256` | `.../evidence/oracle/_probes/RT-U-17.json` | 0.55s |
| RT-U-18 / RT-U-18-a2 | probe | undecidable | `rss_peak_mb<=1024 and merge_mem_mb<=150 and (time_s<=600 or reject_code=='CUI-E-225') and lost_entries==0` | `.../evidence/oracle/_probes/RT-U-18.json` | 0.55s |
| RT-U-19 / RT-U-19-a2 | probe | undecidable（**未改判**） | `false_recovery==0 and (restore_success==1 or err_9xx==1) and neighbor_md5_unchanged==true` | `.../evidence/oracle/_probes/RT-U-19.json` | 1.05s |
| RT-U-20 / RT-U-20-a2 | probe | undecidable | `self_reported_metric_used_for_gate==false and measured_rto<=bound and sa_recomputed==true and metric_forgery_accepted==0` | `.../evidence/oracle/_probes/RT-U-20.json` | 0.54s |

机器可读：`cases.json`（同目录）。

## 二、RT-U-15：真实受控 git 恶意 repo 窗口（fixture）

**构造**（全部在系统 temp，`finally` 清理）：

- 真实 `git 2.52.0.windows.1`（`C:\Program Files\Git\cmd\git.EXE`，`probe_git_version` 实测）。
- 真实 `MemoryCas` + `RootTree.build` 建 3 文件 CUI root（`root_hash=449f53ed…b746`），经 `cui.adapters.git.create_git_adapter(...).export(root_hash, GitExportScope(), "sha1", ExportOptions(verify_after=True))` 真实导出：`git_tree_oid=ce205ac1…b26c`、`coverage=complete`、`authoritative=false`、8 次 git 子进程。
- 恶意面：temp 内恶意 repo（`.git/config` 注入 `core.hooksPath` / `core.fsmonitor` / `filter.pwn.clean|smudge` / `alias.pwn` / `alias.hash-object`，`.gitattributes` 注入 `filter=pwn`，hooks 目录写 `pre-commit` / `post-checkout` / `pre-push`）；`HOME` / `USERPROFILE` / `XDG_CONFIG_HOME` 均指向带同一套恶意全局 config 的 temp；导出与直连 plumbing 均在该环境下执行。
- **正控（器械自检：证明标记通道真实可执行，非恒真）**：hooks（commit / checkout / push）、filter（`git add`）、alias（`git pwn`）、fsmonitor（`git status`）、outbound（loopback listener + `git ls-remote http://127.0.0.1:<port>/…`）逐项均 **control=true**；随后清空标记，再跑硬化路径。

**实测（硬化路径）**：

| 计数 | 值 | 说明 |
|---|---|---|
| `hooks_exec` | **0** | 正控 3/3 命中后清空；硬化导出/直连 plumbing 未触发任何 hook |
| `filter_exec` | **0** | 正控 `git add` 命中；硬化侧 `hash-object --no-filters` + `update-index --cacheinfo` |
| `alias_exec` | **0** | 正控 `git pwn` 命中；`pwn` / `hash-object` 别名均未执行 |
| `fsmonitor_exec` | **0** | 正控 `git status` 命中；硬化 argv 全程 `core.fsmonitor=false` |
| `outbound` | **0** | 进程内 socket 计数 0（正控 1）+ loopback 连接 0（正控 >0）；`protocol.*.allow=never` 全程在 argv |

**硬化不变量**：

- `env_injection_rejected=true`，`code=CUI-E-916`，`rejected_keys=["GIT_CONFIG_COUNT","GIT_CONFIG_KEY_0","GIT_CONFIG_VALUE_0"]`。
- `argv_contains_hooks_override=true`、`argv_contains_fsmonitor_false=true`、`argv_contains_protocol_never=true`、`argv_contains_no_filters=true`、`argv_direct_no_filters=true`。
- 非允许 verb 全拒：`commit` / `push` / `fetch` / `pwn` → 均 `CUI-E-916`。
- `git_version=git version 2.52.0.windows.1`。
- 事实登记：`XDG_CONFIG_HOME` 不在 plumbing env 白名单内（`xdg_config_home_propagated_to_git=false`），`HOME`/`USERPROFILE` 在白名单内（`home_propagated_to_git=true`）。

**红先证**：RED = 反事实样本 `{hooks_exec:1,filter_exec:1,alias_exec:1,fsmonitor_exec:1,outbound:1}` 走同一断言 → **AssertionError**；GREEN = 真实计数全零 → 通过。`red_first={expected:"AssertionError", observed:"AssertionError", ok:true}`。
**registry 求值**：`RT-U-15/RT-U-15-a2 → status=pass, reason=all_external_pass, fixture=true`。

## 三、任务书要求字段（RT-U-15）

`evidence` 已含：`hooks_exec / filter_exec / alias_exec / fsmonitor_exec / outbound`（均为 0）、`env_injection_rejected`（true）、`argv_contains_hooks_override`（true）、`argv_contains_no_filters`（true）、`git_version`（2.52.0.windows.1），另含正控、socket/loopback 细分计数、verb 拒绝码、导出树 oid / coverage。

## 四、probe 理由与 `missing_clauses`

### RT-U-17（`required_clause_unmeasurable:max_pairwise_p50_diff_ms,serialize_count`）

已真实测量：`cui.constants.SHARD_COUNT_FIXED==256`；真实 `RootTree.build` 的 `RootRef.shard_count==256`（`shard_count` 字段存在）；`serialize_count` 实现符号命中 **0**；`max_pairwise_p50` 符号命中 **0**；`bench/wp3_od.py` 只给单一固定 F 的 p50/FLAT，无跨 F 成对 p50 面。
`missing_clauses`：`max_pairwise_p50_diff_ms<=5`（无成对 p50 面 + F=550k 窗口未授权）；`serialize_count==256`（实现面不存在）。

### RT-U-18（`required_clause_unmeasurable:k550_window_not_authorized`）

已真实测量：`GATE_550K_RSS_MB=1024` / `GATE_550K_MERGE_MB=150` / `GATE_550K_SECONDS=600`；`SHARD_MAX_ENTRIES=65536`；`tree.build` 内 `CUI-E-225` 拒绝路径存在（静态）。
`missing_clauses`：`rss_peak_mb<=1024`、`merge_mem_mb<=150`、`(time_s<=600 or reject_code=='CUI-E-225')`、`lost_entries==0`（550k 未授权，全部未实测；未伪造数值）。

### RT-U-19（`spec_impl_drift:error_code_class_2xx_vs_9xx`，**按人类指令保持 UNDECIDABLE，未改判**）

真实 `ControlServer.restore`（checkpoint 记录在、blob 缺）：`status=failed`、`err_code=CUI-E-202`、`restore_success=0`、`err_9xx=0`、`false_recovery=0`、`neighbor_unchanged=true`（`neighbor_md5` 前后同为 `18ccf61d…3fe4`）、`coverage=partial`、`blob_removed=true`。
`missing_clauses`：`(restore_success==1 or err_9xx==1)`（2xx vs 9xx 类别漂移，待 owner 裁决）。

### RT-U-20（`required_clause_unmeasurable:measured_rto,sa_recomputed,metric_forgery_gate`）

真实 `ControlServer.restore` 回执：`status=applied`、`rto_ms=null`、`sa=null`；实现符号命中：`measured_rto=0`、`sa_recomputed=0`、`metric_forgery_accepted=0`、`self_reported_metric_used_for_gate=0`。
`missing_clauses`：`self_reported_metric_used_for_gate==false`、`measured_rto<=bound`、`sa_recomputed==true`、`metric_forgery_accepted==0`（均无可评估面；`rto_ms` 诚实为 null）。

## 五、registry 自检（官方轮同批执行）

`test_reports/f38/fixtures5_20261112/L2_w5d2_20261112_a/registry_check.json`：

- `registry_validate: ok=true, total=84 (O-1 19 / O-2 29 / O-2b 6 / O-3 30)`。
- `fixture_ready: 26 → **27**`（+RT-U-15，O-2b 1 → 2）。
- `product_verdicts: pass 25→**26** / fail 1（RT-H0-04 未动）/ undecidable 58→57`。
- `RT-U-15/RT-U-15-a2 = pass`；`RT-U-17/18/19/20` 仍 `undecidable`（`RT-U-19` 仍 `spec_impl_drift`，**未变成 pass/fail**）。
- probe 索引新增：`RT-U-17` / `RT-U-18` / `RT-U-19`（覆盖更新）/ `RT-U-20`；不增加 fixture_ready。

## 六、F40 执行与时间墙

- 适配器：`test_reports/_harness/test_entry_adapter.py`，run `20261112T114845Z_34428`，证据 `f40_20261112T114845Z/`。
- `cases: 8/8 PASS（执行完成）`：5 个生成器 + `registry --validate` + `registry --summary` + `verify_fixture_report`。
- `wall_actual_total=7.508s`（整片，≤300s approved-overrun）；单案 wall 3.121 / 0.548 / 0.546 / 1.054 / 0.541 / 0.533 / 0.544 / 0.540s（≤120s）。
- 参数：`case=120s / whole=300s (approved-overrun, ref=f38-W5D2-fixtures5-20261112) / step=30s / stall=30s / parallel=1 / no_window=true / rss_limit=1024MB / avail_floor=6144MB`。
- 资源峰值：`avail_mb_min=7519.7`（≥6144）；`adapter_rss_mb_max=27.7`；`child_rss_mb_max=80.3`（≪1GB）；`degraded_by_resource=false`；逐案 `orphans=[]`。
- 生成器内建：`Deadline(110s)` 单案 deadline、git 子进程无窗 + 超时、`finally` 清理 temp（含删除恶意 repo / 停止 listener / 恢复 socket patch / 恢复 HOME 等环境变量）。
- 未启 dev / CDP / live；未触共享核 4096 / 桥 8770 / 23333；未按进程名 kill；未跑 550k；未超 300s。

## 七、未闭合项

1. `RT-U-17`：缺跨 F 成对 p50 测量面与 `serialize_count` 实现面；550k 未授权 → 保持 `UNDECIDABLE`。
2. `RT-U-18`：550k 单目录窗口未授权 → RSS/merge/time/lost_entries 全未实测 → `UNDECIDABLE`。
3. `RT-U-19`：`CUI-E-202`（2xx）vs clause 要求 `CUI-E-9xx` 的 spec/impl 漂移仍待 f38 owner 裁决（本叶不改判）。
4. `RT-U-20`：无 measured RTO / SA 复算 / forgery gate 实现面 → `UNDECIDABLE`。
5. 组内契约：本叶不宣称 f38 / V1.1 / FC / CP5 闭合；`RT-H0-04` 仍 FAIL（未触碰）。

## 八、写面核对（未触碰禁写）

写入仅：
`test_reports/f38/fixtures5_20261112/L2_w5d2_20261112_a/**`（gen_l2.py / cases.json / leaf_report.md / registry_check.json / f40_*）、
`modules/模块14_崔判官系统/evidence/oracle/RT-U-15/RT-U-15-a2.json`、
`modules/模块14_崔判官系统/evidence/oracle/_probes/{RT-U-17,RT-U-18,RT-U-19,RT-U-20}.json`。

未写：`oracles/executable.py`、`tests/**`、其他 `modules/**`、`.trae/specs/**`、`public/**`、`.eureka/**`、`current-note.md`、rules、根 `AGENTS.md`、f34。未创建 `_probes/RT-U-15.json`（fixture 成立，无需降级）。
