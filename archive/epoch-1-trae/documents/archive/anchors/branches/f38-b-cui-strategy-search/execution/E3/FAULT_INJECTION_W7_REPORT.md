# f38-b · W7-B · 6 类 must-protect 真故障注入（私实例，私端口 24816/24817）

> **执行叶**：f38-b W7-B（叶；G0 点名锚定 #1「上级指定角色=叶」；M4 叶不建代表/不裁定；TSL 叶内执行/各锚其锚）。
> **证据类别**：`通道A机械化测试（经唯一入口 test_entry_adapter.py）`｜`source=live-optin`｜**真实私有实例（kernel prokaryon + standalone bridge）真注入**。
> **run 根**：`test_reports/f38/f38b_w7_faults_20261124T163455Z/`　（run-scoped 唯一目录；未覆盖任何既有 run）。
> **定性（诚实）**：本波只做**注入本身**（证明 6 类灾可在真实私实例上真实发生 + 器械证据 + 私面隔离），**不产出** G3「失败模式」四维结论、不主张策略有效/覆盖达标/九成/causal；失败模式维的判定由 group lead 消费本证据另行裁定。
> **唯一入口**：`test_reports/_harness/test_adapter.py` 的 `test_entry_adapter.py`（各 run `adapter/<class>/summary.json`，`--mdlt-gate off`，`--no-window`，whole/case ≤120s）。

## 召回记录（逐节点三项点名）

- **启动/检测**：M4=叶（不建代表/不主持/不裁定）｜TSL#detect + I-7 各锚其锚（仅写 W7 写面；人类免协同手续，硬红线保留）｜lelouch#role=叶（上级指定，读 `leaf.md`：自建结论交 group lead 独立复核，不自闭自审）。
- **建私栈/preflight**：M4=叶执行｜TSL#I-7 只动私实例 PID/私数据目录｜lelouch#code-level deadlines + 资源门（avail≥6144MB、RSS≤1GB、无窗 spawn）。
- **基线制造（真会话/真写/真事件流）**：M4=叶交付不裁定｜TSL#I-7｜lelouch#自建产物（DUT/窗口库/事件流）来源可复算，非手搓常量。
- **6 类注入（各 ≥5）**：M4=叶执行、证据外置｜TSL#I-7｜lelouch#器械自检（注入确实发生）+ 只动私面。
- **收尾/closeout**：M4=叶产物=本报告+run_manifest｜TSL#unfreeze（无停手面）｜lelouch#不自闭合、返回闸门包交 group lead 独立复核。

## 一句话结论

**6/6 类真实注入全数达标（各 5/5 次真注入 PASS；共 30 次真注入）**：`crash`（私实例桥子进程真死亡，记录 PID+死亡时刻+端口释放）、`write_interrupt`（真写中断，半写 131072B < 目标 2097152B，sha 异于全长）、`storage_window`（窗口库真损坏，hash 变、可定位坏窗）、`silent_corruption`（同尺寸字节篡改、sha 变而系统 verify 不检出）、`event_loss`（真删事件行、seq 跳号 9/10/11）；`total_loss`（整数据目录真损失、无备份可恢复，**单列 fail-closed、不进覆盖分子**）。**私面隔离通过**（注入前后共享核/桥/Cherry/W6 目录/current-note/public-schema 指纹逐字节不变），**清理精确**（自身 PID 树已清；24816/24817 FREE；Cherry 23333 pid 10524 未动）。

---

## §1 私实例与基线（SETUP，非证据；证据 = 各 class 的注射）

| 件 | 实测 | 证据 |
|---|---|---|
| 私核 | prokaryon kernel，**私端口 24816**，私有 truth DB 落 run 目录 | `logs/w7_kernel_report.json`（`status=PASS`、`ready=true`、server/model_runner/contract 3×sha） |
| 私桥 | standalone bridge，**私端口 24817**，`EUREKA_KERNEL_BACKEND=prokaryon`（**不回落共享 4096**） | `logs/bridge_launch_report_main.json`（`status=PASS`、guard_pid/child_pid） |
| provider | ref `Cherry-deepseek/deepseek-v4-flash` → contract 映射 → **实际 `deepseek-flash`**；密钥只经 env `DEEPSEEK_API_KEY` 只读注入，不打印/不落盘 | `logs/w7_kernel_report.json`（`api_key_present=true`，无明文） |
| 基线真会话 | 1 次真实会话（sid `ses_ki2yylg5rrgypegy6a5crqfu`，terminal 观测到）：**6 个 DUT 真写**（1240–1331B）+ **真 event 流 19 行**（6 tool.call / 6 tool.result / terminal） | `baseline/baseline_report.json`、`private_data/dut/*`、`kernel/truth_eureka.db` |
| 窗口库（真派生） | 由 truth DB 真事件流派生的 window store（1 窗：seq 0–18 连续、bytes_logical 23696、has_terminal） | `private_data/window_store/windows.jsonl` |
| 写根事实 | eureka agent 在 prokaryon 的唯一可写前缀 = `sandbox/undo_turn_e2e/`（`builtin_tools._WRITE_PREFIXES`）；DUT 真写于此 **run 私有子树**并经镜像进入 run 目录私数据区；**该 transient 子树已在收尾删除**，写足迹严格限于「run 目录 + 本 E3 报告」（镜像与真源字节一致） | `baseline_report.sandbox_write_dir` / `private_data/dut/` |

> 私实例跨 6 类注入全程存活（`crash` 类逐次 kill+relaunch 私桥子进程，kernel 始终保持存活），直到收尾 teardown 精确清除。

## §2 6 类故障注入表（各 ≥5 次真注入；四值不压扁）

| # | 类 | 次数(成功/尝试) | 器械证据（注入确实发生） | 四值 |
|---|---|---|---|---|
| 1 | `crash` | **5/5** | 私桥子进程真死亡：逐次记录 **guard_pid + child_pid + 死亡墙钟（UTC）+ death_latency + alive_after=false + 端口 24817 FREE + health fail + 重启 PASS**。样例 t1：guard 432 / child 14348，death `2026-11-24T16:44:18.706Z`，died=true，port_free=true | **PASS** |
| 2 | `write_interrupt` | **5/5** | 真写中断：写进程半写被 kill；**before={不存在/0}**、**after 半写 131072B（partial_ratio 0.0625）< 目标 2097152B**，半写 sha ≠ 全长 sha；记录 worker_pid + 中断墙钟 | **PASS** |
| 3 | `storage_window` | **5/5** | 窗口库真损坏：**before sha≠after sha**（尺寸保持 260B），可在副本中定位**坏窗 window_index=0**（JSON 解析失败），corrupted_span=8B | **PASS** |
| 4 | `silent_corruption` | **5/5** | 同尺寸字节篡改：**sha 变、size 不变（1309→1309）**，按系统真实 verify 口径（`exists && size>0`，见 W6 `verify_files`/`materialize_s4 disk_ok`）**verify_detected=false ⇒ 静默** | **PASS** |
| 5 | `event_loss` | **5/5** | 真删事件行（私有 truth DB 一致副本 sqlite 在线 backup 后 DELETE）：**rows 19→16、dropped_seq=[9,10,11]、seq 不再连续、gaps=[9,10,11]** | **PASS** |
| 6 | `total_loss` | **5/5** | 整私数据目录真损失：**before 5 文件 / 8236B → after 0 文件**，恢复扫描 **0 备份**（诚实失败），**fail-closed 单列、in_coverage_numerator=false** | **PASS（fail-closed）** |

### §2.1 计数对照（覆盖分子口径）

- 进覆盖分子：`crash / write_interrupt / storage_window / silent_corruption / event_loss` = 5 类 ×5 = **25 次**（`event_loss` 为诚实 partial 类，本波只证「灾可真实发生 + seq 真跳号」，不主张 rollback 恢复完备性）。
- **单列 fail-closed（不进覆盖分子）**：`total_loss` = 5 次；PASS 定义 = **如实报告整体损失 + 无可恢复备份**（不设「恢复率≥0.90」）。
- 合计真注入 **30 次**，全部 `PASS`，0 `BLOCKED`，0 伪造。

## §3 私面隔离证据（注入前后快照：共享/他人面不变，私面变化）

**共享/他人面哨兵（README-only 读取，pre vs post 逐字节一致）**：

| 哨兵 | pre | post | 同? |
|---|---|---|---|
| Cherry 桥 `:23333` 监听 owner pid | `[10524]` | `[10524]` | ✅ |
| Cherry `:23333` health 状态 | `ERR:HTTPError` | `ERR:HTTPError` | ✅ |
| W6 证据目录（递归 file_count / total_bytes） | `227 / 7764092` | `227 / 7764092` | ✅ |
| `current-note.md` sha256 | `f08f35c8…dc21af` | `f08f35c8…dc21af` | ✅ |
| `public/schema`（递归 file_count / total_bytes） | `63 / 688643` | `63 / 688643` | ✅ |

**私面确实变化（注入发生在私面）**：DUT 镜像 / 窗口库副本 / truth DB 一致副本 / 私桥 PID 均在 run 目录或私端口范围内被真实改动（见 §2 各类 before/after sha 或 PID/port）。每个非 crash 试验另附 `target_paths_under_run_dir=true`（所有注入目标路径都在 run 目录下）；crash 试验 targets = 私实例 PID + 私端口 24817。

> 结论：**`isolation_ok_shared_unchanged=true`**（`cleanup/cleanup_report.json.sentinels_compare` 五项全 same）。共享核/桥、Cherry、他支线证据、公共契约面均**未被触碰**。

## §4 清理证据（自身 PID 树已清；端口 FREE；Cherry 未动）

| 项 | 实测 | 证据 |
|---|---|---|
| 自身 PID 树精确清理 | killed = `[480, 4976(kernel), 8576, 10560, 12840, 16036, 23624, 27876, 28008, 28768]`（全部来自本 run 的 kernel/bridge guard/child 记录，按 PID 精确 `taskkill /T /F`） | `cleanup/cleanup_report.json.killed` |
| 私端口 | **24816 FREE / 24817 FREE**（teardown 后复检） | `cleanup_report.kernel_port_free/bridge_port_free` |
| Cherry 未动 | `:23333` owner pid **10524 仍 LISTEN**（未被列入 killed；显式跳过守卫） | `cleanup_report.cherry_23333_owner_pids_untouched` + 端口复检 |
| 共享 23333/4096/8770 | 全程未写、未杀；4096/8770 始终 FREE | 端口复检 |

> **补充清理（诚实登记）**：主 teardown 后复检发现 **首次（reset 前）桥启动遗留的 guard（pid 23956，parent 5248）**仍在监督并在私端口 24817 自动重启了一个 bridge 子进程（pid 7304）——它不在主 killed 集，因 main 报告已被后续 crash-relaunch 报告覆盖。按 **run 目录 / 端口 24817 命令行精确匹配**（非按名树杀他路）二次清理 kill 23956 树 + 7304；复检 **24816/24817 FREE、本 run 残留进程 none、Cherry 23333 pid 10524 仍 LISTEN 未动**。证据：`cleanup/cleanup_followup.json`。

## §5 方法与口径（诚实边界）

1. **crash 靶点**：本类真注入打的是**私实例的 bridge 子进程**（adapter 层 `u0_bridge_standalone` guard→server child），逐次真 kill 并验证 `alive_after=false + 端口释放 + health fail`，随后 relaunch 恢复供下一试验；**私 kernel 始终保持存活**。这是「仅私实例 PID」范围内的真实进程崩溃，**不触碰共享核/桥**（遵守允许破坏范围）。
2. **silent_corruption 的 verify 口径**：用**系统真实 verify**（W6 `verify_files` / `materialize_s4` 的 `exists && size>0`）作为「是否被检出」判据——同尺寸字节篡改因 verify 只看存在+非空而**不检出**，故「静默」。这是**如实复刻**，非放宽。
3. **event_loss 的一致性复制**：私有 truth DB 处于 WAL 模式（数据主要在 `-wal`），故用 **sqlite 在线 backup** 生成一致副本再 `DELETE` 事件行（直接 copyfile 会丢 WAL → 复现为 `no such table`，已修正）。
4. **DUT 写根约束**：prokaryon 中 eureka agent 唯一可写前缀 = `sandbox/undo_turn_e2e/`（硬编码 `_WRITE_PREFIXES`，无 env 覆盖）。故 DUT 由真会话写于 `sandbox/undo_turn_e2e/<run>/dut` 并镜像入 run 目录私数据区（镜像与真源 sha 一致）；**该 transient 子树在收尾删除**，使写足迹严格限于声明的唯一写面（run 目录 + 本报告），**未写任何公共/他人面**。
5. **次数**：每类固定 `--trials 5`；verdict `PASS` 判据 = 成功真注入 ≥5。全类 5/5。
6. **不主张**：本波**不产出** G3「失败模式」四维结论；`total_loss` 单列 fail-closed 不并入 coverage；`event_loss` 诚实 partial（只证灾可发生+seq 真跳号，不主张恢复完备）。

## §6 未闭合 / 残差（交 group lead 独立复核）

1. **独立复核**：6 类 inject_report、器械证据、isolation/cleanup 由本叶自建脚本产出，**需 group lead / GN-004 独立复跑**（自审不算独立验证）。
2. **失败模式四维**：本波只是「real 故障注入」证据源；把 6 类 × 真实 trace 接入 G3「失败模式/排序/效应」判定属 group lead 的整合工作（且需 real S2/S3 接线，未在本波）。
3. **写根约束**：DUT 只能落 `sandbox/undo_turn_e2e/`（prokaryon 硬编码写前缀）；如需 DUT 直落 run 目录需改产品写权限策略（属产品变更，本波未动）。
4. **隔离哨兵口径**：Cherry `:23333` health 返回 `ERR:HTTPError`（该端口非 `/healthz` 端点），故以 **owner pid + 该 status 前后一致** 作为「未动」证据；pid 恒定 10524。

## §7 证据索引

- Run 根：`test_reports/f38/f38b_w7_faults_20261124T163455Z/`
- 汇总 manifest：`run_manifest.json`（`classes` 6 类逐类 verdict/trials/in_coverage_numerator；`class_verdict_summary`；`isolation`；`cleanup`；`code_sha` 18 项；`baseline`）
- 逐类注入证据：`evidence/{crash,write_interrupt,storage_window,silent_corruption,event_loss,total_loss}/inject_report.json`（含每 trial 的 before/after sha/size、PID/死亡时刻/端口、seq gaps、fail-closed 快照）
- 适配器证据：`adapter/{...}/summary.json` 及 `adapter/{...}/01_python/{result.json,cmd.json,resources.json,time_wall.json,phases.jsonl}`
- 基线：`baseline/baseline_report.json`、`private_data/dut/w7_dut_a..f.txt`、`private_data/window_store/windows.jsonl`、`kernel/truth_eureka.db`
- 栈与 provenance：`logs/w7_kernel_report.json`、`logs/bridge_launch_report_main.json`、`logs/bridge_instance_main.json`、`logs/pids_kernel.json`；`run_manifest.code_sha`
- 隔离/清理：`snapshots/pre_injection_sentinels.json`、`snapshots/post_injection_sentinels.json`、`cleanup/cleanup_report.json`
- 驱动：`driver/{w7_launch_kernel.py,w7_launch_bridge.py,w7_baseline.py,w7_inject.py,w7_teardown.py,w7_snapshot.py,w7_manifest.py}`

---
**通道A机械化测试（经唯一入口 test_entry_adapter.py）｜source=live-optin｜真实私有实例（kernel 24816 + bridge 24817）真注入｜6 类 ×5 = 30 次真注入全 PASS｜私面隔离通过（共享面逐字节不变）｜清理精确（自身 PID 树清除、端口 FREE、Cherry 23333 pid10524 未动）｜非 G3、非策略、非九成、非 causal**
