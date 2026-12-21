# 叶-3：桥侧看护实现审计（只读）

> 依据：`test_reports/guardian_audit/_baseline_contract.md` v1（词表/四环节/表结构冻结）。
> 范围：**机制设计上覆盖什么**。不判运行态（谁在跑 / 端口 owner / 当前是否有 guard 进程 = 叶-4）。
> 证据分级：`【已证实】`= file:line 或逐字引码；`【推断】`= 由已证实事实推出；`【当前不可判定】`= 观测未发生/证据缺失。
> 只读纪律：本叶未 kill / 未启动 / 未重启 / 未改任何工程文件；唯一写入 = 本文件。

---

## §A 机制表（基线 §5 表结构）

> 词表口径：本表只判「该实现属于哪一层」（L-SCRIPT / L-GUARD），不判其当前是否在运行。

| 机制文件 | 覆盖对象 | 发现方式 | ownership 判据（逐字） | 重启动作 | 登记落点 | 是否支持 prokaryon | 备注 |
|---|---|---|---|---|---|---|---|
| `start_dev.py:2594`（实例化 `bridge_guardian.SharedBridgeSupervisor`） | `OBJ-BRIDGE`（shared 模式，8770 base） | 跨实例共享守护线程 `poll_once()`：`/healthz` 每 **5.0s** 探活，连续 **3** 次失败才判死（库缺省） | 无 pid 归属：`if self.health_fn() is not None: return 'healthy'`（`bridge_guardian.py:825-827`）；判死前再 `_restart_once`：取**跨进程文件锁** → 锁内 healthz 二次确认（`688-697`）→ 口被占但 HTTP 死则**保守不动**（`699-702`） | `spawn_fn()` → `[sys.executable, '-m', '模块0_核适配层.u0_http_bridge']`（`start_dev.py:2596-2598`）；spawn 后 15s `/healthz` 探活窗口（`bridge_guardian.py:659-669`） | 桥自身写 sidecar（本实例路径）；本守护 `_reconcile_sidecar` 对账（`577-590`）；事件 → `bridge_guardian_events.log`（`emit_event`） | 是（spawn env 继承实例 `EUREKA_KERNEL_BASE_URL`，prokaryon 下即 23336 base；`start_dev.py:1260-1288`） | **L-SCRIPT**：与 dev 栈同生灭（见 §D-2） |
| `bridge_guardian.py:166`（`BridgeGuardian`） | `OBJ-BRIDGE`（**自迭代/独占**桥，非 shared） | handle-based：持有自己 spawn 的 `Popen`，`proc.wait(timeout=_WAIT_STEP_S)` 小步轮询（`230-238`；`_WAIT_STEP_S=0.05` 行 47） | 归属 = **其持有的进程句柄本身**：`proc = self.bridge` … `code = self._wait_proc(proc)`（`280-283`）；无端口/无 healthz 归属判定 | 退避 `min(BASE*2^n, MAX)`（1s→30s，`39-45`/`327-329`）→ `spawn_fn()`（`335`）→ 15s 探活窗口须 `http_ok(/healthz)`（`240-250`）→ 连续 5 次失败 `quiesced` 熔断（`321-326`）；`EUREKA_BRIDGE_GUARDIAN=0` 人工禁用（`318-320`） | 事件 `bridge_guardian_events.log`；死亡时清陈旧 sidecar（`252-257`）；respawn 后 `sidecar_ok/mismatch/missing`（`259-278`） | 是（走注入的 `spawn_fn`；不自行决定核口） | **L-SCRIPT**：`threading.Thread(daemon=True)`（`203-207`）随宿主进程退出 |
| `u0_bridge_standalone.py:947`（`run_guard`，独立 launcher 壳） | `OBJ-BRIDGE`（默认 8770） | 复用 `SharedBridgeSupervisor`（`1002-1011`），但 `miss_threshold` 缺省 **2**（`67`/`955`；`run_guard` 传入 `1009`） | 同库同判据（healthz + 锁内二次确认 + 口占用保守跳过）；**另加单实例门**：guard pidfile 存在且 pid 活 → `return 3`（`972-979`，docstring `966`） | `spawn_fn = bridge_guardian.make_spawn_fn(cmd=[sys.executable, "-m", "模块0_核适配层.u0_http_bridge"], cwd=_MODULE_DIR, env=child_env, stderr_path=stderr_target)`（`999-1001`） | **guard pidfile** `test_reports/bridge_standalone_guard.json`（`build_guard_payload` `804-815`；写 `1012-1015`；退出删 `1068`）+ 桥 sidecar（钉 dev-default，`993-996`）+ 事件（见 §C-6 事件落点缺陷） | 是：prokaryon **strict** 分支只认显式 base，否则 `(None,"absent")`（`929-935`）；child env 由 `sanitize_bridge_env` 决定（`111-131`） | **L-GUARD**（进程级独立、不随栈），但**无自启动挂点**（§D-1） |
| `u0_http_bridge.py:9174`（`write_bridge_instance_sidecar`） | `OBJ-BRIDGE` 的**登记侧** | 不是看护：桥自身启动时写一次（`9318`）+ 60s 核锚对账线程重写（`9240-9262`、`9399-9403`） | —（无判定；纯写方） | — | sidecar 13 字段（`9192-9211`，见 §F）；优雅退出删除（`9228-9234`、`9423-9424`） | 是（`kernelBaseUrl` 取 `_kernel_cfg.KERNEL_BASE_URL`，`9203-9204`；D15 lease 单源） | **登记唯一主写方**；另有两个"修正写方"（§F） |
| `start_dev.py:1501`（`ensure_hsg_start`） | `OBJ-HSG`（8779 **不是桥**） | 桥就绪后一次性托管：`hsg_summary_ok(8779)` → attach；空闲 → spawn（`1512-1538`、`1566-1569`） | 语义一致判据：`upstream == 实际桥口` 或 `recorded_port == 实际桥口` 或 `(both None and shared_bridge)`（`1514-1519`） | `[sys.executable, serve_py, '--port', port, '--bridge-url', base]`（`1566-1568`），**一次性 spawn，无看护/无重试** | `hsg_state_path(port)` 原子写 `schema/port/pid/bridgeUrl/ownerTag/status`（`1585-1589`） | 是（只吃实际桥口的 http base，不感知核） | **与桥看护无关**；桥挂/H**SG 挂均无自动复活** |

> 补充：`start_dev.py` 的 `BridgeGuardian` / `SharedBridgeSupervisor` **类定义不在 `start_dev.py`**，而是 `import bridge_guardian`（`2504`）后实例化；`start_dev.py` 只做 wiring。

---

## §B `start_dev` 内部 supervisor 与 standalone 的关系图 + 冲突分析

### B.1 关系（文字版）

```
                 ┌──────────────────────────────────────────────┐
                 │ D:\eureka_agent\bridge_guardian.py （唯一库）│
                 │  • BridgeGuardian        (handle-based/独占) │
                 │  • SharedBridgeSupervisor(healthz+跨进程锁)  │
                 │  • make_spawn_fn / CrossProcessLock /        │
                 │    default_health_fn / emit_event            │
                 └───────────▲───────────────────▲──────────────┘
                             │ import            │ import
        ┌────────────────────┴──────┐   ┌────────┴─────────────────────────┐
        │ start_dev.py (dev 栈内)   │   │ u0_bridge_standalone.py (独立)   │
        │  shared: supervisor       │   │  run_guard → supervisor          │
        │  SI    : BridgeGuardian   │   │  + guard pidfile + --status/stop │
        │  daemon 线程，随栈退出    │   │  独立进程，不随栈               │
        └───────────────────────────┘   └──────────────────────────────────┘
                    ×                          ×
              两者都未 import 对方；start_dev.py 全文无 u0_bridge_standalone 引用
```

【已证实】
- `u0_bridge_standalone.py:9-12` 逐字：「复用而非重造（纪律：不另写一套 supervisor）：- `bridge_guardian.SharedBridgeSupervisor`…… - `bridge_guardian.make_spawn_fn`……」；实现上 `970` `import bridge_guardian`、`1002-1011` 实例化。
- `u0_bridge_standalone.py:970` 前置 `sys.path.insert(0, _ROOT)`（`968-969`）——即**根级 `bridge_guardian.py` 是唯一库**，standalone 是壳。
- `start_dev.py:2504` `import bridge_guardian`；`2594`/`2717` 两个类均在 shared / 非 shared 分支实例化。
- 交叉引用：全仓 `u0_bridge_standalone` 的生产引用仅 `kernel_guardian.py:114`（注释）、`test_*`（测试）、`模块14_崔判官系统\tests\test_cui_producer.py:707`（测试）——**`start_dev.py` / `launch_dev70_r17.py` 零引用**（grep `*.py` 结果；`*.ps1/*.bat/*.cmd/*.json` 亦零命中）。

**结论（B7 第一问）**：**不是两份独立实现，是「1 个库 + 2 个承载壳 / 2 个运行实例」**。工程根 `bridge_guardian.py`（40KB）与 `modules/.../u0_bridge_standalone.py`（46KB）体量接近，但后者含大量非看护内容（B7 worker 看护 `243-798`、guard pidfile `134-175`、status/stop `801-904`），看护内核是复用。

### B.2 会不会互相打架（逐项）

| # | 冲突面 | 判定 | 证据 |
|---|---|---|---|
| 1 | 双启（脑裂双桥） | **设计上有互斥，不成立** | 同一 `CrossProcessLock` 路径（`resolve_shared_bridge_lock_path` → `ROOT/test_reports/bridge_shared_<port>.lock`，`411-420`；两进程 ROOT 同为 `D:\eureka_agent`）；锁内再 `healthz` 二次确认（`688-697`）；口被占但 HTTP 死 → `skipped_occupied` 保守不动（`699-702`）；两侧 shared 模式都强制 `EUREKA_BRIDGE_BIND_MODE=strict`（`start_dev.py:1249`、`u0_bridge_standalone.py:129`） |
| 2 | 双杀 | **不成立（正常路径）** | `SharedBridgeSupervisor` 只在**自己 spawn 探活失败**时 `proc.terminate()`（`739-745`）；`terminate_owned_bridge` 只停 `_owned_bridge`（`804-813`）；`start_dev._cleanup_runtime` 只停 `supervisor.owned_bridge`（`1418-1433`）——attach 方 `_owned_bridge=None` |
| 3 | 判据不一致 | **不成立（同判据）** | 两者对「桥已存在」都以 `/healthz` 为准（`default_health_fn` `144-163`）；`start_dev` 的 startup 探测另加端口前置（`probe_shared_bridge:1165` `if not port_listening(...): return None, False`），但与守护判据不矛盾 |
| 4 | **配置分裂（真分歧）** | **成立** | ① `miss_threshold`：栈内 **3**（库缺省 `394`）vs standalone **2**（`67`）；② sidecar 落点：栈内 = 实例路径（`start_dev.py:1371` `env['EUREKA_BRIDGE_SIDECAR_PATH']=bridge_sidecar_path(env)`；offset 实例 = `test_reports/instances/<tag>/logs/bridge_instance.json`）vs standalone **钉 dev-default 绝对路径**（`u0_bridge_standalone.py:74`、`993-996`；docstring `23-25`）；③ stderr：dev-default 下两者都写 `test_reports/bridge_stderr.log`（`bridge_guardian.py:53-54`、`u0_bridge_standalone.py:70`）→ 轮转互抢（`rotate_if_needed` 失败静默 `88-94`） |
| 5 | 冲突后果（sidecar 分裂） | **成立（可控但显性化）** | 共享桥只能写**一个** sidecar 路径 = 最后 spawn 它的那方 env。standalone 重起 → sidecar 落 dev-default；栈内重起 → 落该实例目录。另一方的 `_reconcile_sidecar` 会在自己路径上记 `sidecar_missing`/`sidecar_mismatch` **ERROR**（`bridge_guardian.py:577-590`，`u0_bridge_standalone.py` 同库同法）。offset 实例的 `probe_shared_bridge` 有 healthz 兜底合成（`start_dev.py:1170-1176`），故**降级不致命**，但真相源出现两个候选 |
| 6 | `--stop` 抢权 | **成立（窄口径）** | `stop_flow` 用 sidecar 的 pid 停桥，只要 `sidecar_port == record_port` 就停（`883-889`）。若 standalone 只是 attach 了栈内 spawn 的桥，`--stop` 会杀掉**非本 guard 拥有**的桥；随后栈内 supervisor 5s 后重起 → 拉锯。文档侧已承认该风险：`.trae/documents/20261116_模块0_8770受控重启协同.md:38` 逐字「`u0_bridge_standalone --stop` —— **不采用**…… 且改由 standalone 接管会与 start_dev guardian 形成双看护竞态」 |
| 7 | 过载误判 | **已部分缓解** | 历史（16:33）单次 healthz 失败即 respawn → 孤儿桥 8771/8773 + sidecar 错口（`bridge_guardian.py:391-398` 逐字「旧行为：单次 /healthz 失败即进入判死路径；过载窗口内端口连接探测（0.3s）同假阴性 ⇒ 双守护竞态 respawn → 孤儿桥 8771/8773 + sidecar 被改写错口。」）；现由 `miss_threshold` 3/2 + 锁内二次确认 + 端口占用保守跳过吸收 |

**B7 结论**：同一库 → **判据一致、互斥有效、正常路径不双启不双杀**；但**配置面两套**（阈值/sidecar 落点/stderr），且 `--stop` 与 sidecar 归属在 attach 场景存在抢权。状态锚点侧亦有独立登记佐证：`current-note.md:37` 逐字「**新登记 N3**：多栈 guardian 竞抢全局 8770 属结构缺陷（本轮仅单 PID 收回归属），建议单独立项。」

---

## §C 盲区声明汇编（逐字引用 + file:line）

1. `bridge_guardian.py:194-196`（sidecar 对账可关）：「缺省 None = 不做对账（既有测试 A1~A6 未注入 → 行为零变化）。」——即 supervisor 的 sidecar 对账在**未注入 `sidecar_path`** 时完全不生效（静默跳过 `266-267`、`578-579`）。
2. `bridge_guardian.py:375-378`（栈内守护的已知失效形态）：「桥归首启方 A 的**进程内**守护（BridgeGuardian 为 A 进程 daemon 线程，start_dev.py:364-366）；A 关（整树退）→ 桥随 A 死、无守护复活 → B 失明（F14d/SB8/L3 局面报告 F2 实证：B 请求 WinError 10061，无重起）。」
3. `bridge_guardian.py:391-396`（误判史，仍在同构结构上）：「旧行为：单次 /healthz 失败即进入判死路径；过载窗口内端口连接探测（0.3s）同假阴性 ⇒ 双守护竞态 respawn → 孤儿桥 8771/8773 + sidecar 被改写错口。」；对应对策阈值注释 `829-831`「连续 `miss_threshold`（默认 3）次 /healthz 失败才进入判死/重起路径」。
4. `bridge_guardian.py:699-702`（**端口活、HTTP 死 = 永不复活**）：「if self.port_listening_fn(): # 口被占但 HTTP 死：保守不动 / self._emit('lock_confirm_occupied', ...) / return 'skipped_occupied'」；watch 路径同义 `833-836`（`detect_occupied_no_health` → `skipped_occupied`）。
5. `u0_bridge_standalone.py:252`（B7 worker 看护默认关）：「默认关闭（P0 不启 dev；P1/P2 集成期以 `EUREKA_B7_GUARD=1` 或 `--b7-guard` 开启）。」；实现 `283-289` 缺省 `"0"`。
6. `u0_bridge_standalone.py:71` + `1006`（**事件落点缺陷**）：`DEFAULT_EVENTS_PATH = ... bridge_standalone_events.log`（：71），但 `run_guard` 在未传 `--events` 时把 supervisor 的 `events_path` 设为 `events_path or bridge_guardian.EVENTS_PATH`（：1006）→ 实际写 `test_reports/bridge_guardian_events.log`；`DEFAULT_EVENTS_PATH` 只出现在 CLI help（`1100`）。而 runbook 让运维读 `bridge_standalone_events.log`（`test_reports/f21/r10/w10_5/runbook_transition.md:77`）——**该文件默认不会产生**（本次核查该文件不存在）。
7. `u0_bridge_standalone.py:32-34`（`--stop` 覆盖边界）：「`--stop` **仅在 guard pidfile 存在时**才停（连带停其桥），防误杀他栈桥」→ 对「start_dev 直拉的桥」无覆盖（`20261116_模块0_8770受控重启协同.md:38` 已在实战中确认）。
8. `u0_bridge_standalone.py:559-561`（B7 拉起缺件时不伪造）：「W3A 未落地：不伪造进程、不报假重启（由调用方转 alert）。」`default_cmd and not os.path.isfile(worker_path)` → `return None`（`558-560`）。
9. `start_dev.py:1394`（清理边界声明）：「本进程（child / foreground）持有的自有运行时资源——供统一 finally 精确清理。」+ `_cleanup_runtime` docstring `1408-1411`「先停守护（防 respawn），再按本实例 PID 树终止自有 dev/桥/HSG。**永不清理核**……」→ 明确**桥随栈清理**（shared-owned 场景）。
10. `start_dev.py:2854-2856`（栈生命期终点）：「# 前台/child 长驻：等 dev 结束（KeyboardInterrupt 由 run_foreground 捕获后统一 finally 清理）。/ dev_rc = dev.wait()」→ `dev` 退出即进入 `finally: _cleanup_runtime`（`2391-2395`）。
11. `test_reports/f21/r10/w10_5/runbook_transition.md:3`（方案 (b) 从未做过 live 过渡）：「> 状态：**本批（W10-5）不执行 live 过渡**——本文档为协同窗口执行的受控操作单。」
12. `STARTUP.md:52-54`（运维文档仍是手工起裸桥）：「# 2) U0 桥接（8770）——启动时读 lease；lease 缺失/失效才探测 canonical 4096 一次 / `python -m 模块0_核适配层.u0_http_bridge`」；`STARTUP.md:159` 只描述 E17 栈内守护，**全文无 standalone**。
13. `AGENTS.md:453`（方案 (b) 的规范声明）：「桥生命周期（方案 (b) 独立桥看护）：桥脱离任一 `start_dev` 树（独立 launcher `u0_bridge_standalone.py` + 自动重启 + sidecar 登记；过渡 = 精确单 PID 受控重载 + 协同通告窗口；回退 (a)；runbook = W10-5 档）」——**规范面写 (b)，启动面未接 (b)**（§D-1）。

---

## §D 假覆盖判定（成立 / 不成立 / 当前不可判定）

### D-1「`start_dev.py` 默认不拉起 `u0_bridge_standalone`」→ 方案 (b) 名义存在、实际走方案 (a)？

**成立。**【已证实】
- `start_dev.py` 从 `import bridge_guardian`（`2504`）到 shared 分支 `supervisor = bridge_guardian.SharedBridgeSupervisor(...)`（`2594-2601`）、`supervisor.spawn_initial()`（`2688`）/`supervisor.attach()`（`2671`）——**全部是栈内线程**；`u0_bridge_standalone` 零引用（grep：`*.py` 仅测试与 `kernel_guardian.py:114` 注释；`*.ps1/*.bat/*.cmd/*.json` 0 命中）。
- 运维入口 `STARTUP.md:52-54` 仍是「手工起裸桥」；`STARTUP.md:159` 只写 E17 栈内守护。
- 独立 launcher 的唯一启动证据是人工文档操作：`20261017_模块0_S5W1波次启动.md:89`、`20261024_模块0_共享核M13部署协同通告.md:50`、`20261104_模块3_f38重复事件隔离与桥恢复.md:26`；过渡 runbook 自身写明「本批不执行」（`runbook_transition.md:3`）。
- 结论：**默认运行面 = L-SCRIPT（栈内 supervisor）；L-GUARD 存在但需人工拉起，未进入任何默认启动路径**。

### D-2 `start_dev` 的 `BridgeGuardian` 是否只在 dev 栈生命期内有效？

**成立。**【已证实】
- `BridgeGuardian` = `daemon=True` 线程（`bridge_guardian.py:203-207`），宿主是 `start_dev.py` 的 foreground child（`start_dev.py:2371` `run_foreground`）。
- child 在 `dev.wait()`（`2854-2855`）返回后进 `finally` → `_cleanup_runtime`（`2391-2395`）→ `guardian.request_stop()` + `bridge.terminate()`（`1413-1417`、`1443-1445`）。
- shared 分支同构：`supervisor.request_stop()` + `terminate_owned_bridge()` + `_terminate_pid_tree(owned)`（`1418-1433`）→ **self-spawn 的共享桥随栈被终止**。
- 故 shared 桥在「栈下线」后是否存活，取决于是否有 standalone 接管；无 standalone ⇒ 桥与栈同灭（这正是 `bridge_guardian.py:375-378` 自述的病）。

### D-3 两套实现对「桥已存在」的判据是否不一致（一个认 pid，一个认端口）→ 互相误判？

**不成立（判据层面）/ 成立（配置层面）。**【已证实】
- 判据：两者都以 `/healthz` 为准——`default_health_fn`（`bridge_guardian.py:144-163`）被 `SharedBridgeSupervisor` 双方共用；`start_dev.probe_shared_bridge` 先 `port_listening`（`1165`）再 `bridge_health_info`（`1167`），属「端口前置 + HTTP 判定」，与「只看端口」不同（对照 `bridge_health_ok` `475-478` 注释：`防「端口活/HTTP 死」假就绪`）。
- 真正不一致的是**参数与落点**：`miss_threshold` 3 vs 2（`bridge_guardian.py:394` vs `u0_bridge_standalone.py:67`）；sidecar 实例路径 vs dev-default（§B-2 #4）。
- 因此「互相误判对方活着/死了」不成立；「同一桥产生两套观测件 + 抢起重时间」成立。

### D-4 是否只看端口 8770 存活、不看 `/healthz` 语义健康（进程在但桥已降级 = 假覆盖）？

**「只看端口」不成立；「降级不复活」成立。**【已证实】
- 检测面用 `/healthz`（`240-250`、`659-669`、`825-827`）——不是端口。
- 但**「端口在监听 + /healthz 不通」被显式归为「保守不动」**：`bridge_guardian.py:699-702`（锁内）/`833-836`（watch）→ `skipped_occupied`，仅 `WARN`，**永不重启、无升级路径**。这正是「进程在但桥已降级」的假覆盖形态：机制**看见**了异常，却按设计不做动作。
- 同类：`start_dev` 启动期该形态直接 `fail-loud`（`2573-2578`）；运行期仅 `wait_bridge_health_barrier` 60s 复查后打 ERROR（`2775-2784`），也不重启。
- 附加假覆盖（登记缺陷）：`standalone` 的默认 `--events` 文案指向 `bridge_standalone_events.log`（`1100`），实际事件落 `bridge_guardian_events.log`（`1006`）→ 按文档取证会「查无此文件」（§C-6）。

### D-5（追加）「guard 自身死了谁拉起」——当前不可判定（机制层无答案）

- 代码里没有任何组件监控 `bridge_standalone_guard.json` 的 `pid` 存活（`status_report:818-852` 是**只读呈现**）；guard 自身退出只 `remove_guard_record`（`1068`）。
- 即 L-GUARD 的「L-GUARD」缺位；**是否以别的方式（父进程/systemd/人工）兜住 = 当前不可判定**（不属本叶读码可证）。

---

## §E 缺口清单（发现 / 判定 / 重启 / 登记 四环）

> 口径：缺环写 `缺`；有但受限写「有(限)」。

| 承载层 | 对象 | 发现 detect | 判定 judge / ownership | 动作 restart | 登记 register | 缺什么 |
|---|---|---|---|---|---|---|
| **L-SCRIPT**（默认运行面） | `OBJ-BRIDGE` 8770 | 有（栈内线程 healthz 5s） | 有（healthz + 锁 + 口占用跳过；**无 pid 归属**） | 有（strict bind respawn；`spawn_fn` `2596-2598`） | 有（桥自写 sidecar；实例路径） | ①**随栈同灭**（D-2）；②**跨栈不覆盖**：一栈退出后桥无守护（`bridge_guardian.py:375-378` 现状重现）；③**降级不复活**（口活/HTTP 死）；④多栈各起一份 supervisor → 观测/起重竞争（`current-note.md:37` N3） |
| **L-GUARD**（standalone，需人工起） | `OBJ-BRIDGE` 8770 | 有（2 连失） | 有（同库判据 + guard pidfile 单实例 `972-979`） | 有（复用 `SharedBridgeSupervisor`；`spawn` `999-1001`） | 有（guard pidfile `804-815`；sidecar 钉 dev-default） | ①**无自启动/无 boot 钩子**（D-1）；②**guard 自身无看护**（D-5）；③**与栈内 supervisor 配置分裂**（阈值/sidecar/stderr，§B-2）；④sidecar 偏移实例失配（dev-default vs 实例路径）；⑤事件落点与文档不符（§C-6）；⑥B7 worker 看护默认关（§C-5） |
| `OBJ-HSG`（对照） | 8779 | 有（一次性 `hsg_summary_ok`） | 有（桥语义一致三选一 `1514-1519`） | **无看护**（spawn 后不管；`finalize_hsg` 只等就绪 `1596-1613`） | 有（`hsg_state_path` 原子写 `1585-1589`） | HSG 崩溃后无任何复活路径（不属桥复活链，但共用同一「桥就绪后托管」位置，易被误当桥看护） |

**结论句**：桥的四环在**代码能力**上齐（detect/judge/restart/register 都在），缺的是**承载层的持续性**——默认路径把四环挂在 dev 栈生命期上（L-SCRIPT），L-GUARD 虽四环齐、却无自动启停与自监控，且与栈内守护的观测件不一致。

---

## §F 桥 sidecar 契约摘要（`bridge_instance.json`）

**写方（唯一主写方 + 两个修正写方）**
- 主写方 = 桥自身 `u0_http_bridge.write_bridge_instance_sidecar()`（`9174-9225`）：启动时写（`9318`）、60s 核锚对账线程重写（`9240-9262`、`9399-9403`）；优雅退出删除（`9228-9234`、`9423-9424`）。
- 修正写方① = `SharedBridgeSupervisor._adopt_correct_sidecar()`（`606-657`，收养/attach 时把口归正 + 原子替换；注释 `610-612` 自述「schema 字段与 `u0_http_bridge.write_bridge_instance_sidecar` 九字段同构（单一真相源纪律：此处为修正写方，字段集不得漂移）」）。
- 修正写方② = `SharedBridgeSupervisor._clear_stale_sidecar()`（`561-575`）——**删除**（非写）。
- `start_dev.py` **不写** sidecar（只读：`read_bridge_sidecar` `443-455`；`wait_bridge_sidecar` `458-472`）。

**路径解析（谁决定落哪）**
- 桥：`resolve_sidecar_path()`（`9158-9171`）：`EUREKA_BRIDGE_SIDECAR_PATH` → 否则 `<EUREKA_BRIDGE_LOG_DIR or <模块0>/data/logs>/bridge_instance.json`。
- `start_dev`：`bridge_sidecar_path(env)`（`433-440`）→ 每实例（offset 实例 = `test_reports/instances/<tag>/logs/bridge_instance.json`；`1371` 注入）。
- standalone：钉 `DEFAULT_SIDECAR_PATH`（`74`）+ 消毒后回注（`993-996`）→**dev-default**。
- 【已证实】实例目录 sidecar 大量存在（`test_reports/instances/dev-*/logs/bridge_instance.json`，本次 glob 命中 ≥10 个）——证明共享桥实际由某实例 env 写成实例路径，与 standalone 的 dev-default 目标**不同源**。

**字段（13 个，逐字，`9192-9211`）**
`schemaVersion`("1.0.0") / `ready`(bool) / `instanceTag` / `pid`(os.getpid) / `bridgeHost` / `bridgePort` / `boundAtMs`(epoch ms) / `kernelBaseUrl`(lease→canonical 单源；`9203-9204`) / `runtimePortsFile` / `modeControlTokenPath`(仅路径，不含令牌明文；`9206-9207`) / `spectrumOffset` / `selfIteration` / `asOf`(ISO tz)。

**回答提问中的字段清单**
- 有：`pid`、`port`（`bridgePort`）、`ready`、`schemaVersion`、`instanceTag`、`asOf`、`kernelBaseUrl`、`boundAtMs`。
- **无**：`healthz` 结论字段（健康必须由消费方现探 `/healthz`，`bridge_guardian.py:144-163`）；**无 instance token/nonce**（仅 `instanceTag`，无防伪凭据）；**无 TTL/续约字段**（`boundAtMs`/`asOf` 只是时间戳，无过期语义——对照 `current-note.md:25` 关于 kernel lease 无 TTL 的登记，桥 sidecar 同样无 TTL）。

**读方（谁消费）**
- `start_dev.read_bridge_sidecar`（`443-455`，`ready!=true`/`bridgePort` 非 int → None，不伪造）+ `probe_shared_bridge`（`1170-1176`，sidecar 缺失/口不一致时用 healthz 载荷**合成**）。
- `SharedBridgeSupervisor` 的 `read_sidecar`/`_clear_stale_sidecar`/`_reconcile_sidecar`/`_adopt_correct_sidecar`（`98-121`、`561-657`）。
- `u0_bridge_standalone.status_report`（`840`）与 `stop_flow`（`881-889`，**停桥的 pid 来源**）。
- 其他消费方（只读）：`f34_eureka_guard.py:83`（`bridge_instance.json` 读桥口）、TS `readBridgeSidecar` / blackbox / portSpectrum（`STARTUP.md`/`20261007` 变更档记载；本叶未逐文件核）。
- 陈旧判定：**无 mtime/TTL 规则**，靠「sidecar 声称 ready 但其口 `/healthz` 不可达 ⇒ 陈旧 → 删」（`561-575`）。

**guard pidfile（第二个登记件，仅 standalone 拥有）**
- 路径 `test_reports/bridge_standalone_guard.json`（`69`，env `EUREKA_BRIDGE_STANDALONE_GUARD_PATH` / `--guard-path`）。
- 字段（`build_guard_payload` `804-815`）：`schemaVersion` / `kind`("bridge_standalone_guard") / `pid`(guard) / `bridgeHost` / `bridgePort` / `sidecarPath` / `startedAtMs` / `asOf`；B7 启用后追加 `b7WorkerPid`/`b7Restarts`/`b7LastAction`/`b7LastReason`/`b7UpdatedAtMs`（`598-607`、`775-781`）。
- 【已证实，仅作机制证据、不作运行态结论】现存件内容：`{"pid": 24464, "bridgePort": 8771, "startedAtMs": 1794530855922, "asOf": "2026-11-13T08:47:35.922190+08:00"}`（`test_reports/bridge_standalone_guard.json:1-10`）——**8771 = 某次专用桥隔离运行的遗留记录**（与 `20261118_模块0_A2A3复测.md:57-58` 的 `--port 8771 --guard-path ...` 用法一致）；其是否仍对应活进程 = 叶-4。

---

## 附：本次核查未做/不可判定项

- 未做任何进程/端口查询（叶-4 域）；本文件一切"在跑/owner/存活"均未判。
- `bridge_guardian.py` 的 `SharedBridgeSupervisor` 是否与 `test_reports/_harness` 的适配器联动：未见引用（未展开）。
- TS 侧 `readBridgeSidecar` / blackbox 对 sidecar 的字段级消费：只按注释与文档引述，**未逐文件复核**（`【推断】`）。
- `kernel_guardian.py` 对桥面 env 的耦合仅见消毒名单 `131`（`EUREKA_BRIDGE_BIND_MODE`），未展开。
