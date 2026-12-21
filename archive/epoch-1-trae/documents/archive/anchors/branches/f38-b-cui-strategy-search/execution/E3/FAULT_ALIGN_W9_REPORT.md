# f38-b · W9-C · 6 类 must-protect 真注入（对齐 W9-B holdout 窗口；私实例 24816/24817）

> **执行叶**：f38-b W9-C（叶；G0 点名锚定 #1「上级指定角色=叶」；M4 叶不建代表/不裁定；TSL 叶内执行/各锚其锚）。
> **证据类别**：`通道 B / MDLT 正式（经 mdlt_runner.py --mdlt-gate hard + 注册 manifest f38b_fault_inject v0.1.0）`｜`source=live-optin`｜**真实私有实例 + 真注入（对齐 W9-B holdout 窗口）**。
> **run 根**：`test_reports/f38/f38b_w9_faults_20261125T064111Z/`（run-scoped 唯一目录）。
> **对齐源（只读）**：`test_reports/f38/f38b_w9_arms_step_20261125T062000Z/**`（Real step-trace；S0/S2k1/S2k3/S3，12 窗）。
> **定性（诚实）**：本波只做「对齐 holdout 的 6 类真注入 + 器械证据 + 私面隔离」，**不产出** G3 策略/排序/效应结论、不主张九成/causal；失败模式维判定交 group lead 消费本证据另行裁定。

## 召回记录（逐节点三项点名）

- **启动/检测**：M4=叶（不建代表/不主持/不裁定）｜TSL#detect + I-7 各锚其锚（仅写 W9-C 写面；人类免协同手续，硬红线保留）｜lelouch#role=叶（上级指定，读 `leaf.md`；自建结论交 group lead 独立复核）。
- **建私栈/preflight**：M4=叶执行｜TSL#I-7 只动私 PID/私数据｜lelouch#code-level deadline + 资源门（avail≥6144/RSS≤1GB/无窗）。
- **对齐索引（holdout 12 窗 + 真 DUT/truth DB 只读复制入 run）**：M4=叶不裁定｜TSL#I-7｜lelouch#产物可复算（真 holdout 字节）。
- **6 类对齐注入（各 5）**：M4=叶证据外置｜TSL#I-7｜lelouch#器械自检 + 只动私面。
- **收尾/closeout**：M4=叶交付本报告+manifest｜TSL#unfreeze（无停手面）｜lelouch#不自闭合、返回闸门包交 group lead。

## 一句话结论

**6/6 类对齐 W9-B holdout 窗口的真注入全数达标（各 5/5，共 30 次；全部经 mdlt_runner `--mdlt-gate hard` 注册 manifest 门，`manifest_ok=true`）**：`crash`（私桥子进程真死：PID+死亡时刻+端口释放）、`write_interrupt`（对 holdout 真 DUT 半写：1024/full~1260B，半写 sha≠全长）、`storage_window`（holdout 窗 checkpoint 的 `root` 真损坏：root 变、integrity 破）、`silent_corruption`（holdout 真文件同尺寸篡改：sha 变、size 不变、verified 不检出）、`event_loss`（holdout 会话真删事件行：seq 9/10/11 跳号）；`total_loss`（整 holdout arm 存储目录真损失、0 备份可恢复，**单列 fail-closed、不进覆盖分子**）。私面隔离通过（共享/Cherry/他路严格不变；W9-B 输入内容不变，仅其 `truth_eureka.db-shm` 瞬态 mtime 被只读打开触碰、已诚实登记），清理精确（自身 PID 清、24816/24817 FREE、Cherry 23333 pid 10524 未动）。

---

## §1 对齐 W9-B holdout 窗口（12 窗 = 4 arms × 3）

| 项 | 实测 | 证据 |
|---|---|---|
| holdout 窗 | **12 窗**（S0/S2k1/S2k3/S3 各 3 窗；每窗 session_id + window_index=1） | `holdout_index.json`（`window_count=12`） |
| 每窗真 DUT | 由 step_trace `paths` 取真实写文件（s0=18 / s2k1=3 / s2k3=9 / s3=8 份真文件），读 sha/大小并**复制入 run 目录**私面 | `holdout_index.windows[].dut_files` |
| 每窗 checkpoint | 由 W9-B `data/checkpoints.jsonl` 取该窗记录（seq/root/digest/manifest_oid/total_bytes） | `holdout_index.windows[].checkpoint` |
| holdout 事件流 | W9-B truth DB 一致副本（sqlite 在线 backup 含 WAL）入 run；12 holdout session_id 全部在库（每会话 seq 0–17/18/19） | `holdout_index.truth_db_copy`、`private_data/holdout_truth/truth_eureka.db` |
| CAS 结构 | `content/<bytes_sha>`=`{"raw":oid}`；`objects/<oid[:2]>/<oid>`=8B CUI 头+真字节（`sha256(obj)==oid`，`sha256(obj[8:])==bytes_sha`） | 见 §6 |
| 对齐方式 | 注入目标 = 上述 holdout 窗的**字节一致复制**（真 DUT / checkpoint 记录 / truth DB / 整 arm 存储），全部落在 run 目录私面；W9-B 源**只读**、内容不变 | `holdout_index.json`、`evidence/*/inject_report.json` |

> 4 arms × 3 窗：`s0`…=ses_fn3dafda/yj6vbypb/2dpxfv7r；`s2k1`…=ses_gqemu7b5/bvzk5mvh/cyeaapor；`s2k3`…=ses_uaw263pw/4j2vks3p/gai2owi5；`s3`…=ses_ddfhrshm/h24qed4s/4vrtczly（window_index 均=1）。

## §2 6 类对齐注入表（各 ≥5 次真注入；四值不压扁）

| # | 类 | 对齐次数(成功/尝试) | 器械证据（注入确实发生，样例=首试验） | 四值 |
|---|---|---|---|---|
| 1 | `crash` | **5/5** | 私桥子进程真死：child PID+死亡墙钟+alive_after=false+24817 FREE+health fail+relaunch PASS（t1 child=27488，death `2026-11-25T06:45:07.448Z`）；进程级（对 holdout 波私实例；窗标签轮转） | **PASS** |
| 2 | `write_interrupt` | **5/5** | 对 holdout 真 DUT 半写：before 不存在/0 → after **1024B < full（1250–1397B）**，半写 sha≠全长 sha；逐 trial 命中不同 holdout 窗/文件（s0/s2k1） | **PASS** |
| 3 | `storage_window` | **5/5** | holdout 窗 checkpoint 存储真损坏：篡改该窗记录 `root`（同尺寸）→ before sha≠after sha、`root` 变（如 `ffe87c88→0fe87c88`）、**window_store_integrity_broken=true** | **PASS** |
| 4 | `silent_corruption` | **5/5** | holdout 真文件同尺寸篡改：**sha 变、size 不变（1260→1260）**，按系统 verify 口径（`exists && size>0`，W6/W9 verified flag）**verify_detected=false ⇒ 静默** | **PASS** |
| 5 | `event_loss` | **5/5** | holdout 会话真删事件行（一致副本 DELETE）：rows 291→288、dropped_seq=[9,10,11]、seq 不再连续 gaps=[9,10,11]（逐 trial 命中不同 holdout session） | **PASS** |
| 6 | `total_loss` | **5/5** | 整 holdout arm 存储目录真损失：before **50 文件 / 138627B → after 0 文件**，恢复扫描 **0 备份**；**fail-closed、in_coverage_numerator=false** | **PASS (fail-closed)** |

**计数对照**：进覆盖分子 = `crash/write_interrupt/storage_window/silent_corruption/event_loss` 各 5 = **25 次**（`event_loss` 诚实 partial：只证灾可发生+seq 真跳号，不主张 rollback 恢复完备）；**单列 fail-closed 不进分子** = `total_loss` 5 次。合计真注入 **30 次**，全 PASS，0 BLOCKED、0 伪造。

## §3 私面隔离证据（前后快照：共享/他人面不变；私面变化）

**共享/他人面（严格逐字节一致）**：

| 哨兵 | pre | post | 同 |
|---|---|---|---|
| Cherry `:23333` owner pid | `[10524]` | `[10524]` | ✅ |
| Cherry `:23333` health | `ERR:HTTPError` | `ERR:HTTPError` | ✅ |
| W7-B 证据目录（文件/字节） | `180 / 4192812` | `180 / 4192812` | ✅ |
| `current-note.md` sha256 | `f08f35c8…dc21af` | 同 | ✅ |
| `public/schema`（文件/字节） | `63 / 688643` | `63 / 688643` | ✅ |

**W9-B 输入（只读源）内容身份**：`file_count` 636→636、`total_bytes` 8597975→8597975 **不变**；mtime 漂移仅 **`kernel/truth_eureka.db-shm`**（SQLite WAL 共享内存瞬态索引，大小不变，由只读打开触发，**非持久内容写**）。`nontransient_drift=[]`。判定 **w9b_content_unchanged=true**。

**私面确实变化**：真 DUT 半写/checkpoint root 损坏/同尺寸篡改/事件行删除/整 arm 目录损失均发生在 run 目录私面（各 trial `targets_under_run_dir=true`）；crash 作用于私桥 PID + 私端口 24817。隔离总判 **isolation_ok_shared_unchanged=true**（`evidence/selfcheck.json`）。

## §4 清理证据（自身 PID 树已清；端口 FREE；Cherry 未动）

| 项 | 实测 | 证据 |
|---|---|---|
| 自身 PID 精确清理 | killed=`[4796, 5924(kernel), 20684, 26308, 27912, 28464, 28496, 29124, 29344, 29636, 30292]`（全部本 run kernel/bridge guard/child，按 PID `taskkill /T /F`） | `evidence/cleanup_report.json.killed` |
| 私端口 | **24816 FREE / 24817 FREE**（teardown 后复检；无残留 procs） | 端口复检 + `cleanup_report` |
| Cherry 未动 | `:23333` owner pid **10524 仍 LISTEN**（未列入 killed，显式跳过） | `cleanup_report.cherry_23333_owner_pids_untouched` |
| 共享 4096/8770 | 全程未写未杀；FREE | 端口复检 |

## §5 hard 闸门证据（mdlt_runner 字面路径 + 注册 manifest）

| 项 | 实测 |
|---|---|
| 正式路径 | **`mdlt_runner.py --recipe f38b_fault_inject --manifest …/f38b_fault_inject.md --mdlt-gate hard`**（字面首选路径，**非** adapter off；mdlt_runner 内部委派 test_entry_adapter 时同样 `--mdlt-gate hard --manifest`） |
| manifest 注册 | `f38b_fault_inject` v0.1.0 已在 `recipes.yaml` 注册；`validate_mdlt_manifest → ok, problems=[]` |
| 每类 summary | 六类 `adapter/<cls>/summary.json` 均 `mdlt_gate=hard`、`manifest_ok=true`、`recipe_id=f38b_fault_inject`、`exit_code=0` |
| 证据文件（对齐 manifest P0–P3） | `evidence/preflight.json`（P0）、`evidence/injection_report.json`（P1/P2 聚合 6 类）、`evidence/cleanup_report.json` + `evidence/selfcheck.json`（P3） |
| 披露 | 采用 mdlt_runner 字面路径；仅传入参数用 `--script-arg=` 等号形态以规避其 argparse 对 `-` 起始值的吞并（**非**降档、非 adapter hard 等价替代） |

> 注：首次 `--script-arg -c`（空格形态）被 mdlt_runner 自身 argparse 误判（B 报告的症结），改等号形态后正常转发，故**未**退化为 adapter 等价路径。

## §6 方法与口径（诚实边界）

1. **对齐全链**：holdout 窗身份取自 W9-B `step_trace.jsonl`；真 DUT 字节取自 step_trace `paths`（真实写文件仍存于 `sandbox/undo_turn_e2e/rd_trace_w9/`，只读复制入 run）；checkpoint 记录取自 `data/checkpoints.jsonl`；事件流取自 truth DB（sqlite 在线 backup 含 WAL，直接 copyfile 会丢 WAL）。CAS：`content/<bytes_sha>`→`{"raw":oid}`，`objects/<oid[:2]>/<oid>`=8B 头+真字节。
2. **crash 靶点**：私实例 bridge 子进程（`u0_bridge_standalone` guard→server child），逐次真 kill 证 `alive_after=false + 24817 FREE + health fail`，随后 relaunch 恢复供下一试验；私 kernel 全程存活；**不触碰共享核/桥**。
3. **silent_corruption 的 verify 口径**：用系统真实 verify（W6 `verify_files` / W9 `verified` 的 `exists && size>0`）判「是否检出」——同尺寸字节篡改因 verify 只看存在+非空而**不检出**，故「静默」；如实复刻，非放宽。
4. **storage_window**：确定性篡改该窗 checkpoint 记录的 `root`（同尺寸、JSON 仍合法）使 root 变、integrity 破（避免随机字节位导致的非确定结果）。
5. **total_loss 单列 fail-closed**：整 holdout arm 存储目录（`data/` 复制）真删除，0 备份可恢复；PASS = 如实报告整体损失 + 无恢复，不并入 coverage。
6. **写足迹**：DUT 真文件由 W9-B 已产出于 `sandbox/undo_turn_e2e/rd_trace_w9/`（本波只读）；本波唯一写面 = run 目录 + E3 报告。
7. **不主张**：不产出 G3 失败模式四维结论；`event_loss` 诚实 partial；`total_loss` 不进分子。

## §7 未闭合 / 残差（交 group lead 独立复核）

1. **独立复核**：6 类 inject_report、器械证据、selfcheck/cleanup 由本叶自建脚本产出，**需 group lead / GN-004 独立复跑**（自审不算独立验证）。
2. **失败模式四维**：本波提供 real 故障注入证据源；接入 G3「失败模式/排序/效应」判定属 group lead 整合（另需 real S2/S3 在同 holdout 上配对）。
3. **crash 语义**：crash 为进程级（对 holdout 波私实例），非绑定单一 holdout 窗数据；窗标签仅作次序轮转，已在证据 `holdout_alignment_note` 注明。
4. **W9-B `-shm` mtime**：只读打开触发了 `truth_eureka.db-shm`（瞬态 WAL 索引）mtime 漂移，持久内容未变（636 文件/8597975B 不变）；如需读侧零副作用，后续可先整目录复制再读副本。

## §8 证据索引

- Run 根：`test_reports/f38/f38b_w9_faults_20261125T064111Z/`
- manifest：`run_manifest.json`（classes 6 类 verdict/trials；isolation；cleanup；preflight；code_sha；recipe/gate）
- 聚合与闸门件：`evidence/injection_report.json`、`evidence/preflight.json`、`evidence/cleanup_report.json`、`evidence/selfcheck.json`
- 逐类注入：`evidence/{crash,write_interrupt,storage_window,silent_corruption,event_loss,total_loss}/inject_report.json`
- 适配器（hard gate）：`adapter/{cls}/summary.json`（`mdlt_gate=hard`、`manifest_ok=true`、`recipe_id=f38b_fault_inject`）
- 对齐索引：`holdout_index.json`（12 窗 + 每窗 DUT/checkpoint + truth DB copy）
- 栈与 provenance：`logs/w9c_kernel_report.json`、`logs/bridge_launch_report_main.json`、`logs/bridge_instance_main.json`、`logs/pids_kernel.json`；`run_manifest.code_sha`
- 快照：`snapshots/pre_injection_sentinels.json`、`snapshots/post_injection_sentinels.json`
- 驱动：`driver/{w9c_index.py,w9c_launch_kernel.py,w9c_launch_bridge.py,w9c_preflight.py,w9c_inject.py,w9c_teardown.py,w9c_selfcheck.py,w9c_finalize.py,w9c_snapshot.py}`

---
**通道 B / MDLT 正式（mdlt_runner --mdlt-gate hard + 注册 manifest f38b_fault_inject v0.1.0，manifest_ok=true）｜source=live-optin｜真实私有实例（kernel 24816 + bridge 24817）真注入｜6 类 ×5 = 30 次全 PASS（对齐 W9-B 12 holdout 窗）｜私面隔离通过｜清理精确（自身 PID 清、端口 FREE、Cherry 23333 pid10524 未动）｜非 G3、非策略、非九成、非 causal**
