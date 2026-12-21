# Wave 5 独立复核报告（verify_wave5 · 盲复算叶）

- 角色：独立 verifier（盲复算叶），不采信 L-U1 / L-U3 / L-U5p 自述数字，全部自读源码 + 自跑探针。
- 断面时间：2026-12-05 15:33–15:46。
- 授权：`approval_ref=human-20261205-longrun-soak`。
- 性质：**只读业务代码**；只写 `test_reports/longrun_soak/verify_wave5/`；不触碰共享栈 / 共享 DB；不按名杀。
- 依据：`GOVERNANCE_POLICY.md` + 三叶变更档 + 三叶源码与 `.orig`。

## 0. 结论速览

| 复核项 | 判定 | 关键独立数字 |
|---|---|---|
| U1 跨进程锁（0 丢行 / RED / 超时 / 崩溃释放 / 锁路径） | **PASS** | GREEN 900/900 loss=0；RED loss 6/8/6；超时 0.306s 显式异常；崩溃后 0.003s 恢复 |
| U3 保留 / 超时 / 增量尾读（+ 3 回退开关） | **PASS** | 3000→2000 evict1000；durable 字节恒等 2570010；awaiting 标记 1 不自动拒绝；尾读 ratio 1.01 vs 全扫 8.00 |
| U5p 终态淘汰 / 周期清理（+ tombstone / 接线） | **PASS** | 2050→2000；非终态 10/10 保留；tombstone unknown 不复活；tick 接 periodic_maintenance，异常有界 delta=1；0 新增 Timer |
| 写面完整性 | **PASS** | 仅声明文件；`public/` 最新 mtime 10:59:50，Wave5 窗口 0 改动；窗口内改动 = 7 个声明 .py，0 越界 |
| 回归（4 套件隔离进程） | **PASS** | 52 passed / 0 failed（U1 5 + U3 9 + U0 state 27 + U0 eviction 11） |
| 集群树 TS 运行时消费侧回归 | **UNDECIDABLE** | 未执行 node/vitest；替代证据=契约面未变（见 §4） |

**DISCREPANCY：无实质差异。** 仅存两类预期内数值波动：RED 丢行数随竞态在 6–8 间浮动；增量尾读 ms/bytes 随 JIT/时序小幅波动，方向与量级一致。

---

## 1. U1 共享账本跨进程锁 — PASS

源码核对（`u1_governance_ledger.py`）：`_interprocess_lock`（win32 `msvcrt.locking` / POSIX `fcntl.flock`，有界轮询）、`LedgerLockTimeoutError` 显式超时、`finally` 释放、`_lock_path_for` 默认 `data_file+".lock"`（env 覆盖），`_append` 将 `append + _feed_manifest` 纳入同一临界区；`EUREKA_LEDGER_SHARED_WRITE` 默认 1，=0 逐字节旧行为。

自跑探针 `probe_u1.py`（临时目录 + `touch_unit` 桩隔离共享栈 + 无窗 `0x08000000` + 280s watchdog）：

| 场景 | 独立结果 |
|---|---|
| GREEN（6 进程 × 150，默认） | 900/900，distinct_ids=900，lost=**0**，invalid=0，manifest valid、committed_bytes=file_size=**258300**、total_rows=900，6 个不同 worker PID |
| RED（`=0` 旧行为，3 次） | lost = **6 / 8 / 6**（invalid=0）→ 旧行为确实丢行，RED 成立 |
| 锁超时（holder 持锁，wait=0.3s） | 抛 `LedgerLockTimeoutError`，elapsed=**0.306s**，**未写入事件** |
| 崩溃释放（kill holder 后） | append 成功，elapsed=**0.003s**，无死锁 |
| 锁路径 | 默认 `<ledger>.lock` 同目录；`EUREKA_LEDGER_LOCK_PATH` 覆盖生效；**不在 public/** |

观测自检：6 个独立 worker PID + 各自 wrote=150（真实多进程）；超时/崩溃均实测 elapsed。**与叶报告一致**（叶 GREEN 0、RED 9/12；超时 0.309s；崩溃 0.006s）。

---

## 2. U3 submission 保留 / 请示超时 / 增量尾读 — PASS

源码核对（`submission_store.py`）：`sweep_retention`（awaiting TTL 标记不自动拒绝 + 终态双上限）、`_evict_terminal`（时间+数量，先到即淘汰）、`_load_from_durable`/`get`/`find_by_session_id` 淘汰后回退 durable 折叠（非伪造）、`_durable_tail` 全局 offset + 按 submission 事件缓存增量尾读（截断/关开关回退全量）。

自跑探针 `probe_u3.py`（自建事件构造 + 临时目录 + 285s watchdog）：

| 子项 | 独立结果 |
|---|---|
| A 默认值 | terminal_max=**2000**、terminal_ttl_s=**604800.0**、awaiting_ttl_s=**86400.0**、enabled、incremental=true |
| B 终态双上限（内存-only） | 3000→terminal_count=**2000** evictions=**1000**；300（max=100）→terminal=100 evict=200；durable 大小 **2570010 == 2570010**（淘汰不改 durable） |
| C 淘汰后 durable 回退 | evicted `sub-0`：get→status=**rejected**、version=**3**、session=ses-fb；`find_by_session_id` 含该 id（count=3000）；缺失 id→None；snapshot 缺失→`SubmissionStoreError` |
| D awaiting TTL 不自动拒绝 | awaiting_expired=**1**；sweep 后 status=**awaiting_human**（未自动拒绝）；`decide("allow")`→**decision_approved**（仍可走） |
| E 增量尾读 | on：2k **364 B/0.12ms**、16k **368 B/0.16ms**，bytes_ratio=**1.01**；off：2k **731022 B/9.4ms**、16k **5851104 B/79.7ms**，bytes_ratio=**8.00** |
| F 三回退开关 | retention=0 → 300 全留 / evictions=0；awaiting_ttl=0 → expired=0；incremental=0 → 727382 B/call（全扫） |

观测自检：durable 前后字节恒等证明淘汰仅弹内存；awaiting 标记后状态仍 awaiting_human 且 decide 可推进证明不自动拒绝。**与叶报告一致**（叶 on ratio1.01/434B、off ratio7.97；数值微差属时序）。

---

## 3. U5p 子会话淘汰 / 周期清理 — PASS

源码核对：`u0_subagent_state.py` 新增终态 LRU + TTL 淘汰、有界 `_archived` tombstone（`state=unknown`）、`RLock`、`evict_terminal`/`periodic_maintenance`；非终态永不进 `_terminal_order`。`u0_http_bridge.py` 提取 `_sidecar_kernel_reconcile_once`，新增 `_bridge_subagent_maintenance`（有界捕获 + `_SUBAGENT_MAINT_ERR`）与 `_bridge_periodic_tick`，由**既有** `_sidecar_kernel_reconciler` 线程调用（仅 1 处 `threading.Thread(target=_sidecar_kernel_reconciler...)`，0 处 `Timer(`）。

自跑探针 `probe_u5p.py`（本进程隔离注册表 + 200s watchdog）：

| 子项 | 独立结果 |
|---|---|
| A/B 有界 + tombstone | 2050 终态→terminal_count=**2000**、size=2000；最旧 `c00000` state=**unknown**、archived=true、priorState=succeeded、**非 requested**；最新 `c02049`=succeeded |
| C 非终态不淘汰 | terminal_max=2 下 10 个 running 全保留，evicted=**0**，terminal_count=0 |
| D TTL | 旧终态被淘汰（archived），未超期新终态保留 |
| E periodic_maintenance | 陈旧 running→unknown，swept=**1**、evicted=0，返回含 swept/evicted 键 |
| F 关闭淘汰 | eviction_enabled=false → 2050 全留，size=2050（旧行为） |
| G 桥接线 | 导入成功；`_bridge_periodic_tick` 调用 `periodic_maintenance`；注入异常**不抛出**，`_SUBAGENT_MAINT_ERR` delta=**1** |
| H 静态无新增定时器 | reconciler 线程启动=**1**，Timer 构造=**0** |

观测自检：最旧 id 确被归档且返回 tombstone（不复活）；注入异常计数自增且 tick 不抛。**与叶报告一致**。

---

## 4. 回归（消费侧）

- **桥 / Python 消费侧**：`test_u0_subagent_state.py`（27 passed，含 W_ProductionWiring 的 synthesizer feeds registry + 读投影）+ `test_u0_subagent_eviction.py`（11 passed，含 G5 桥 tick 接线 + G6 异常有界）→ **PASS**。
- **集群树（模块12）TS 运行时消费侧**：**UNDECIDABLE**（未执行 node/vitest；本机 node.exe 直调受安全层限制，且本轮不属 U5p 写面）。
  替代（静态 + 契约）证据：tombstone 返回 `state="unknown"`，属既有终态枚举（`TERMINAL_STATES` 含 unknown），消费侧只读 `state`；`public/` 零改动（§5），未新增 schema 枚举 → 无契约层破坏。字面「已归档」标签映射需改模块12，叶已登记为残差，未越权闭合。

## 5. 写面完整性 — PASS

无 git 基线（仓库未提交），以「声明文件 vs 叶 `.orig` diff + 模块目录 mtime 窗口 + public mtime」三重取证（`write_surface.py`）：

- **声明文件变更即文档所述**：U1 +177/−10、U3 +357/−32、U5p state +250/−81、bridge +50/−19；各文件新增行含预期符号（`LedgerLockTimeoutError`/`_interprocess_lock`；`sweep_retention`/`_durable_tail`/`_load_from_durable`；`evict_terminal`/`periodic_maintenance`/`_archive_locked`；`_bridge_periodic_tick`/`_bridge_subagent_maintenance`/`_SUBAGENT_MAINT_ERR`）。
- **`u1_ledger_manifest.py` 未改**（mtime 08:19 < 窗口起点 15:00），与叶「未改」一致。
- **窗口内改动 = 仅 7 个声明 .py**（3 实现 + 4 测试/新增），`unexpected_changed_files=[]`。
- **`public/` 未被改动**：93 个文件，最新 mtime **2026-12-05 10:59:50**（早于 Wave5 窗口 15:00），窗口内修改 0。
- 锁文件路径不落 public（U1 探针已验证）。

## 6. 资源 / 清理 / 共享栈零触碰

- `cleanup.json`：自有测试进程孤儿 **0**；共享栈端口 owner **前后一致且等于策略基线**——23336→PID 23220、8770→15436、8779→5972；`shared_stack_touched_by_verifier=false`（仅 netstat 只读）。
- 资源：结束时 avail=**13.18GB**（≥6144 门）；各探针单进程远低于 1GB；单跑均 <5min（U1 ≈ 8.6s、U3 ≈ 12s、U5p <1s、pytest 隔离 ≈ 21s）。
- 全程临时目录 + `touch_unit` 桩；未读写共享 DB；未重启共享栈；未按名杀。

## 7. 观察（非产品缺陷，供中层知悉）

- **测试装置卫生**：`test_u1_shared_write.py` 在 import 时向 `sys.modules` 注入桩 `模块0_核适配层`（`__path__=[]`）。若同一进程内先跑 U1 套件再到 U0 套件，U0 的延迟 `import 模块0_核适配层.u0_subagent_state` 会命中该空路径桩而 `ModuleNotFoundError`（现象显示为 CJK 名 mojibake）。这是**多套件同进程合并运行**的装置污染，**非产品缺陷**——按文件隔离进程运行后 52/52 全绿（本报告 §4）。建议后续合并跑时按文件隔离进程。

## 8. 未闭合 / UNDECIDABLE

1. 集群树 TS 运行时消费侧未执行（见 §4）——替代契约证据充足，但严格运行时 PASS 未取得。
2. 本报告为独立复核叶交付，**不宣称 Wave5 全局闭合**，不宣称部署生效（桥/核需重启方加载；本波不重启）。

## 附：产物清单（verify_wave5/）

- `VERIFY_REPORT.md`（本文件）
- `probe_u1.py` / `probe_u3.py` / `probe_u5p.py`（独立探针）+ 各自 `.json`
- `write_surface.py` + `write_surface.json`
- `run_unittest.py`（进程隔离回归）+ `pytest_verify.log` + `pytest_verify_summary.json`
- `bench_verify.json`（U3 尾读 bench）、`cleanup.json`
- `samples/`（各探针摘要 + `leaf_vs_verify.jsonl` 对照）
