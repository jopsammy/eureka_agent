# E4 · 变更源解锁（USN 复核 + 非管理员 watcher）exp3 实测 findings

- 实验组：exp3 / GL-CUI；本文件 = 叶 E4 单闭合交付（**不宣称三方整体闭合**）
- 日期：2026-11-13
- 被测/依赖：CUI `modules/模块14_崔判官系统/cui/**`（**只读 import**，未改）；E3 适配 `exp3/adapters/cui.py`；E2 适配 `exp3/adapters/htm1.py`（可选对照）
- 共享基线：`exp3/_harness/{common3,corpus3,runner3}.py`（GL 冻结，**未改**）
- 写面（仅这些）：`exp3/e4_source/**`、`exp3/tmp/**`
- 全部正式运行经 **F40 唯一入口** `test_reports/_harness/test_entry_adapter.py`；无 dev/live、无网络、无 pip、无窗口
- 变更留痕：本批为实验适配资产（受 `.trae/specs/f37-anchor-discovery/exp3-plan.md` 管辖）；E4 不改 `.trae/documents/`，变更档由 GL 归集，本文件为结果记录

---

## 0. 结论摘要（TL;DR）

| 项 | 结果 |
|---|---|
| **USN 复核** | 仍 **BLOCKED(WinError 5)**：非管理员 `CreateFileW(r"\\.\D:", GENERIC_READ)` 被拒（`opened=false`） |
| **非管理员 watcher** | **可用**：纯 ctypes `ReadDirectoryChangesW`，N=1000 下 K=10 / K=100 均 **0 missing / 0 extra** |
| **事件延迟** | 事件在「Python 层写完」之前即到达（raw 多为负，clamp 后 p95 = 0.289ms@K=10 / 0.0ms@K=100）；真实量级 **亚毫秒**，不宣称 0ms |
| **缓冲区** | 64KB 缓冲，K=100（218 raw events）**0 次 ERROR_INSUFFICIENT_BUFFER(122)**；风险记录在 §3.4 |
| **CUI 端到端 unlock** | N=1000、改 10 文件：变更锚点 **10/10 命中**、树内命中 10/10、内容真正变化 10/10、全库 513/513 无漏无误报 |
| **CUI 延迟** | watcher 事件到达 → 变更可见：**p50 34.0ms / p95 37.4ms / max 37.4ms**（含 ingest + checkpoint） |
| **与全量重扫对照（N=1000）** | 增量 30.5ms vs 全量重扫 174.3ms（**5.72×**）vs 全量重建基线 1389ms（**45.6×**） |
| **可选 H-T-M-1 对照** | watcher 驱动 `apply_changes` 10 文件 → 11.6ms，513/513 正确，MMR root 真变化 |
| **四值** | 正式案 **PASS**（USN 的 BLOCKED 是**预期事实**，不计 overall 失败）；无 FAIL / UNDECIDABLE |
| **独立复核** | 外部 V-E4 三轮盲复跑 + 审计：**PASS**，无造假（task_id `ses_e2f113ed5ffe4RRYchRcEQwxZD`） |

**一句话**：不靠 git、不靠卷权限，也能拿到变更 Δ——`ReadDirectoryChangesW` 在非管理员下亚毫秒级捕获文件变更，且足以驱动 CUI 做 O(Δ) 增量更新；但它**不是持久事件账本**，进程/机器停机期的事件会丢，仍需周期性对账（§8）。

---

## 1. USN 复核（最小、只读）

| 项 | 值 |
|---|---|
| 调用 | `ctypes.WinDLL("kernel32", use_last_error=True)` → `CreateFileW(r"\\.\D:", GENERIC_READ=0x80000000, share=READ|WRITE|DELETE, OPEN_EXISTING, 0)` |
| 结果 | `opened=false`，`GetLastError()=5` |
| 状态 | `BLOCKED(WinError 5)`（`binary_status=BLOCKED`） |
| 说明 | 非管理员读取卷句柄被拒；USN Journal 作为变更源不可用。未意外成功，无需权限上下文说明 |

证据：`e4_source/usn_recheck.json`、`e4_source/result.json#usn`。该结果与上一轮 E2 的 BLOCKED 一致，说明本轮解锁**不是靠卷权限**，而是改用目录变更通知。

---

## 2. 非管理员 watcher（实现与可用性）

`e4_source/rdcw_watcher.py`：

- **纯 ctypes**：`CreateFileW`（`FILE_LIST_DIRECTORY` + `FILE_FLAG_BACKUP_SEMANTICS`）、`ReadDirectoryChangesW`、`CancelIoEx`、`CloseHandle`；**无 pywin32、无第三方依赖、无窗口**。
- 标志：`FILE_NOTIFY_CHANGE_FILE_NAME | SIZE | LAST_WRITE`，`bWatchSubtree=True`。
- 事件映射：`1 add / 2 remove / 3 modify / 4 rename_old / 5 rename_new`。
- 路径：反斜杠→斜杠、去 `./`、折叠重复分隔符；同时保留原始名。
- 去重：raw 事件逐条保留，另算 `(path, action)` 去重与 unique path。
- 目录事件单列：子树内 add/delete 会连带父目录 `modify` 事件（实测 K=10 有 2 条、K=100 有 38 条）。汇总时按 `is_dir()` 归入 `directory_events`，**不冒充文件变更**（边界见 §8-4）。
- 停止：`CancelIoEx` + `CloseHandle`；reader 线程 `join(timeout=5s)`；`GetLastError=995`（ERROR_OPERATION_ABORTED）视为正常停止。
- 时间墙：所有等待 API 带显式 deadline（默认 10s，`poll=5ms`）；整案由 `common3.Deadline(115s)` + F40（case 120s / whole 300s）双层约束；无无界循环；`finally` 清理。

**可用性硬证据**（正式案）：`CreateFileW(directory)` 成功（winerror 0）、reader armed、`read_cycles>0`、`buffer_reads>0`、`aborted_normal_995=true`、`thread_joined=true`。

---

## 3. watcher 性能 / 完备性（N=1000）

语料：`corpus3.build(N=1000)`（513 anchors / 487 plain；含 deep、runtime、misc、F701 型）。每个 K 独立语料副本；变更**直接改盘**（不经 ingest，模拟 out-of-band）。

| 指标 | K=10 | K=100 |
|---|---|---|
| 计划/实际变更 | 10 / 10 | 100 / 100 |
| raw 事件 | 20 | 218 |
| 去重事件 `(path,action)` | 13 | 125 |
| 去重后文件路径 | 10 | 100 |
| 目录事件（单列） | 2 | 38 |
| 漏检 / 误报 | **0 / 0** | **0 / 0** |
| 延迟 p50 / p95 / max | **0.0 / 0.289 / 0.289 ms** | **0.0 / 0.0 / 0.0 ms** |
| 负值条数（事件早于写完时间戳） | 9/10 | 100/100 |
| 单次写盘耗时 max | 1.046 ms | 1.204 ms |
| `read_cycles` / `buffer_reads` | 21 / 20 | 219 / 218 |
| 缓冲区溢出 (122) | **0** | **0** |
| RSS 峰值 | 34.87 MB | 35.07 MB |
| CPU（process_time） | 0.016 s | 0.063 s |

### 3.1 延迟怎么读（不要读成“0ms”）
`event_ts` 是 reader 线程拿到事件的时刻，`t_done` 是 Python `write()/unlink()` 返回后的时刻。实测 raw 差值为负（约 -0.01 ~ -0.74ms），因为事件在内核写入时即被唤醒投递，Python 侧尚未返回。**真实结论是「事件投递在亚毫秒级、低于 Python 系统调用返回的计时粒度」**；表中 0.0 是 `max(0, raw)` 的 clamp 值，`negatives_clamped` 与 `raw_samples_ms` 均原样保留，未把负值伪造成 0。

### 3.2 完备性
`missing = planned_paths - observed_file_paths = 0`，`extra = observed_file_paths - planned_paths = 0`（K=10、K=100）。K=100 同时覆盖 modify / add / delete 三种动作，均被捕获（`actions_by_path` 记录 add/remove/modify）。

### 3.3 器械自检（每案）
`watcher_created`、`reader_armed`、`read_cycles>0`、`observation_occurred(raw_events>0)`、`planned_nonempty`、`no_buffer_overflow(==0)`、`no_reader_errors([])`、`expected_paths_all_observed` —— 全部 `passed=true`（详见 `watcher_result.json`）。

### 3.4 缓冲区风险（诚实边界）
64KB 缓冲在 K=100（218 raw events）下无溢出；但 `ReadDirectoryChangesW` 在高突发下可能返回 `ERROR_INSUFFICIENT_BUFFER(122)`，此时**该批事件会丢失**。本实现会把 122 显式记入 `overflow` / `errors` 并停止，不静默续跑。**生产化需按目录写入速率选择缓冲（或改用 IOCP/OVERLAPPED + 更大缓冲 + 溢出后重扫）**，本实验未做高突发压测。

---

## 4. CUI-Panguan 端到端（E2 复跑：watcher 作为变更源）

N=1000，memory 后端；基线 ingest 全部文件事件 + 1 次 checkpoint；随后**直接改 10 个文件（out-of-band）** → watcher 捕获 → **只对事件路径** ingest → checkpoint → D2 ≤4KB 头探针解析变更锚点。

### 4.1 基线

| 项 | 值 |
|---|---|
| 总基线 | **1.364 s**（files=1000，entries=513） |
| 分解 | enum 31.7ms + ingest 499.7ms + checkpoint 831.8ms |
| 树节点写入 | 12,628 |
| 基线 anchor map | 513/513（missing/extra/path_mismatch = 0/0/0） |

> 远低于任务给定的 110s 降档线，**未降 N**（`downscaled=false`），无任何伪造降档记录。

### 4.2 增量（watcher 驱动）

| 项 | 值 |
|---|---|
| 变更文件 | 10（watcher 捕获路径 = 计划路径，0 missing / 0 extra） |
| 只 ingest 的事件路径 | 10（`processed_files=10`） |
| 变更锚点命中 | **10/10**（changed anchor recall = 1.0） |
| 树内路径命中 | 10/10 |
| 内容真正变化（树 entry `content_oid` 前后不同） | **10/10** |
| 全库 anchor map 正确性 | 513/513，**0 missing / 0 extra / 0 path_mismatch**，recall/precision = 1.0 |
| 增量耗时 | **30.5 ms**（ingest 4.3ms + checkpoint 25.1ms + D2 0.36ms） |
| 树节点写入 | 202（≈20 节点/文件，与 E3 实测一致） |
| root | `5f50d8…` → `6048fc…`（真变化，`root_changed=true`） |

> 注意：`recall/precision` 与 anchor map 是**基线级 oracle**（apply 空跑也会 513/513、10/10）。**增量真实生效**由 `content_changed=10/10` + `root_changed=true` + `processed_files=10` + `tree_written_nodes=202` 共同支撑（`incremental_evidence` 字段已固定这一口径）。

### 4.3 端到端延迟（watcher 事件到达 → 变更可见）

| 指标 | 值 |
|---|---|
| p50 | **34.0 ms** |
| p95 / max | **37.4 / 37.4 ms** |
| 最小 | 31.1 ms |

口径：每个变更文件的**首个 watcher 事件时刻** → `apply_changes`（ingest + checkpoint）完成时刻。因此该数字包含「事件读取 + 10 文件 ingest + 1 次 checkpoint」。

### 4.4 与全量重扫对照（同 N=1000）

| 路径 | 耗时 | 相对增量 |
|---|---|---|
| watcher 增量（10 文件） | **30.5 ms** | 1× |
| 全量重扫（枚举 + 读全部 1000 文件 4.2MB + D2 头探针） | 174.3 ms | **5.72×** |
| 全量重建 CUI 基线（同语料新实例） | 1,389 ms | **45.6×** |

> 说明：全量重扫只做「发现 + 解析」，不做第二轮 ingest；因此 5.72× 是**保守**对照。若与「重建索引」比，watcher + O(Δ) 的优势是 ~45.6×。小 N 时固定开销占比高，加速比会下降（N=100 冒烟时全量重扫甚至快于增量），这是正常工程事实。

### 4.5 资源
CUI 阶段 RSS 峰值 95.1MB，CPU（process_time）3.0s（含红先证小实例与全量重建对照）；F40 child RSS 约 100MB、avail ≥13.6GB，未触资源门。

---

## 5. 可选对照：H-T-M-1 由 watcher 驱动

| 项 | 值 |
|---|---|
| 基线 | 0.234 s，entries=513 |
| watcher 捕获路径 | 10 |
| `apply_changes` | **11.6 ms**，processed_files=10 |
| MMR root | `4314f9…` → `8e3874…`（真变化） |
| 正确性 | 513/513（missing/extra/path_mismatch = 0） |

说明：该对照只证明「同一 watcher 事件源可驱动另一增量系统」，未对 H-T-M-1 做完整红先证/自检门控（其门控归 E2）。`mmr_root_changed` 在最终版已修正为 `after != before`（此前为 `is not None` 的恒真写法，已被 V-E4 指出并修正）。

---

## 6. 红先证与器械自检

### 6.1 watcher（每案均跑）

| 判据 | 红侧（必须 AssertionError） | 绿侧 | 结果 |
|---|---|---|---|
| 事件数 | `raw_events == 0` | `raw_events > 0` | red/green 均成立 |
| 漏检 oracle | `missing == 0 且 change_list 为空` | `missing == 0 且 change_list 非空` | 均成立 |
| 丢弃检测力 | 人为删掉 1 个已观测路径后 `missing == 0` | 删后 `missing > 0` | 均成立（`miss_after_drop` 非空） |

### 6.2 CUI

| 判据 | 红侧 | 绿侧 | 结果 |
|---|---|---|---|
| 根变化 | `root_before == root_after` | `!=` | 均成立（`5f50…`→`6048…`） |
| 变更锚点 recall oracle | 删 1 个命中项后 `recall == 1.0` | 完整 `recall == 1.0` | 均成立（dropped recall=0.9） |
| 漏 add 检测 | 只喂 1/2 个 add 后 `missing == 0` | `missing > 0` | 均成立（missing=`AD-RED-MISS-B`） |

所有 `non_tautological=true`。器械自检逐项附证据（句柄创建、armed、read_cycles、raw_events、事件路径完备、无溢出、无 reader 错误）。

---

## 7. 四值

```
four_values = {
  usn: "BLOCKED(WinError 5)", usn_binary: "BLOCKED",
  watcher: ["PASS", "PASS"],
  cui: "PASS",
  htm1: "PASS",
  overall: "PASS"
}
```

- **PASS**：watcher K=10/K=100（0 漏检、0 误报、自检与红先证全通过）；CUI 端到端（513/513、10/10、内容真变化、root 真变化）。
- **BLOCKED**：USN 卷句柄读取（WinError 5）——**预期事实**，且正是本轮要绕开的约束；不写成 PASS。
- **FAIL / UNDECIDABLE**：无。

---

## 8. 诚实边界与仍需人类裁定的问题

1. **watcher 不是持久事件账本**：进程退出、机器关机、崩溃期间的文件变更**不会补发**。本轮证明的是「运行期即时 Δ 可得」，**不证明「停机期零丢失」**。生产化仍需**周期对账**（低频全量/分层重扫或 checkpoint 校验），或管理员 USN Journal 回放。是否需要、以何频率对账 = 产品策略，**需人类裁定**。
2. **Windows-only**：`ReadDirectoryChangesW` 是 Win32 API；Linux（inotify）/macOS（FSEvents）需另行适配，本轮未覆盖。`rdcw_watcher.py` 在非 Windows 上 import 即报错（显式边界）。
3. **非管理员成功 ≠ 全场景成功**：已测本机 D 盘工作目录；网络盘、加密盘、极高写入速率未测。缓冲区 122 的丢失风险见 §3.4。
4. **目录事件分类依赖汇总时点 `is_dir()`**：若观测期间子目录被删除，可能被误归为文件事件；本轮未触发。生产化应以「变更清单 + 路径类型快照」判定。
5. **延迟口径**：`event_latency` 的负值原样保留，clamp 后 p95 仅代表「不超过该值」；**不得引用为 0ms**。端到端应引用 `watcher_to_visible`（34–37ms）。
6. **CUI 的 recall/precision 是基线级 oracle**：增量的真实判据是 `content_changed` / `root_changed` / `processed_files` / `tree_written_nodes`；报告与图表不得把前者当增量证据。
7. **D2 头探针是实验适配层能力**：CUI 本体不做目录扫描，也不做 anchor 抽取；D1 由 watcher 提供、D2 由适配层补，引用时须标注。
8. **未覆盖**：多 watcher/并发写、重命名语义（4/5）未做专项断言、长时间运行的事件积压、权限撤销、跨卷 move。

---

## 9. 独立复核（外置）

- 复核方：V-E4（`general` 叶），三轮盲复跑 + 静态审计。
- task_id：`ses_e2f113ed5ffe4RRYchRcEQwxZD`
- 结论：**PASS**；确定性字段（changed anchors、changes_from_watcher、missing/extra、raw/dedup、语料 stats）跨轮完全一致，计时字段同量级抖动；未发现造假、未发现阻断级缺陷。
- 其警示已吸收：① recall/precision 不得当增量判据 → 新增 `incremental_evidence`；② 补 `no_reader_errors` 与严格 `overflow==0` 自检；③ htm1 恒真字段已修正为真实前后对比；④ `usn_binary` 提供枚举值。
- 复跑证据：`e4_source/runs/verify/**`；复跑 case wall 8.37–10.52s（<120s）。

---

## 10. 证据与复算

**正式运行命令**（唯一入口）：

```powershell
python "D:\eureka_agent\test_reports\_harness\test_entry_adapter.py" `
  --script "D:\eureka_agent\test_reports\f37\drift\anchor-discovery\exp3\e4_source\run_e4.py" `
  --script-arg --n --script-arg 1000 `
  --script-arg --ks --script-arg 10,100 `
  --script-arg --cui-n --script-arg 1000 --script-arg --cui-k --script-arg 10 `
  --script-arg --out-dir --script-arg "...\exp3\e4_source" `
  --case-timeout-s 120 --whole-timeout-s 300 --approved-overrun `
  --approval-ref "GL-CUI exp3 E4" `
  --evidence-dir "...\exp3\e4_source\runs\main"
```

| 证据 | 路径 |
|---|---|
| USN | `e4_source/usn_recheck.json` |
| watcher 两案 | `e4_source/watcher_result.json` |
| CUI 端到端 | `e4_source/cui_ovb_result.json` |
| 汇总 / 四值 | `e4_source/result.json` |
| F40 正式证据 | `e4_source/runs/main/01_run_e4.py/{result,time_wall,preflight,cmd,resources,orphans}.json` + stdout/stderr/progress |
| F40 独立复跑证据 | `e4_source/runs/verify/**` |
| 代码 | `e4_source/rdcw_watcher.py`、`e4_source/run_e4.py` |
| 临时语料 | `exp3/tmp/e4/**`（运行期创建，finally 清理；当前不存在） |

---

## 11. 返回 GL（逐字要点）

- **task_id**：**未看到**（本叶由 GL 拉起，未收到 `task_id`；不自造）。独立复核叶 task_id = `ses_e2f113ed5ffe4RRYchRcEQwxZD`。
- **写过的路径**：`exp3/e4_source/rdcw_watcher.py`、`exp3/e4_source/run_e4.py`、`exp3/e4_source/{usn_recheck,watcher_result,cui_ovb_result,result}.json`、`exp3/e4_source/findings.md`、`exp3/e4_source/runs/main/**`、`exp3/tmp/e4/**`（已清理）；只读使用 `exp3/adapters/cui.py`、`exp3/adapters/htm1.py`、CUI `cui/**`。
- **USN**：`BLOCKED(WinError 5)`（`opened=false`，GENERIC_READ 卷句柄被拒）。
- **watcher**：N=1000；K=10 → 10/10 路径，0 missing/extra，p95 0.289ms；K=100 → 100/100，0 missing/extra，raw 218 / dedup 125 / 目录事件 38；64KB 缓冲 0 溢出；无 pywin32、无窗口。
- **CUI unlock**：N=1000、K=10；基线 1.364s/513 anchors；变更锚点 10/10、content_changed 10/10、全库 513/513（0/0/0，recall=precision=1.0）；watcher→可见 p50 34.0ms / p95 37.4ms；增量 30.5ms vs 全量重扫 174.3ms（5.72×）vs 全量重建 1389ms（45.6×）。
- **四值**：overall **PASS**；watcher [PASS,PASS]；cui PASS；htm1 PASS；usn **BLOCKED（预期）**；无 FAIL/UNDECIDABLE。
- **red-first / selfcheck**：全部 `non_tautological=true`、`selfcheck_all_passed=true`；负延迟与负偏移原样保留，未伪造成 0。
- **解锁的 block**：① 不依赖卷权限/git 的变更源（RDCW 非管理员可用）；② CUI 的 D1 可由 watcher 驱动，端到端 O(Δ) 可运行且正确；③ E2 的 USN BLOCKED 不再是 E2 的唯一路径。
- **仍需人类裁定**：① watcher 停机期漏事件 → **周期对账策略**（频率/全量或分层/是否用管理员 USN 回放）需产品决策；② 非 Windows 变更源适配；③ 高突发缓冲策略（IOCP/大缓冲/溢出重扫）与目录事件过滤语义；④ 网络盘/加密盘/权限撤销等场景覆盖。

---

## 12. 与共享基线/其他叶的边界

- 未修改 `exp3/_harness/**`（共享基线只读）。
- 未修改 CUI `modules/模块14_崔判官系统/cui/**`（只读 import）。
- `corpus3.build` 的 N=1000 语料统计与本报告一致（total 1000 / anchors 513 / F701 outside 80 / deep 50 / runtime(.txt) 48）；变更施加使用自建确定性计划（seed=91+K，modify 60% / add 20% / delete 20%，K=1 时 modify），与 `corpus3.make_changes` 的**动作混合语义**一致但**不复用其 manifest 突变**，以免污染跨 K 对照。
