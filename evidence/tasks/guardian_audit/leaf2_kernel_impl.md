# 叶-2：核侧看护实现审计（只读）

> 任务：证实或推翻「新核 prokaryon 23336 是否仍在 kernel_guardian 的覆盖范围内」。
> 依据组级基线 `_baseline_contract.md` v1（词表 / 四环节 / 表结构）。
> 审计日期：2026-11-20。**只读**：未 kill / 未启动 / 未重启 / 未改任何工程文件。
> 证据分级：`【已证实】`（附 file:line 或逐字原文）/ `【推断】`（由已证实事实推出）/ `【当前不可判定】`（未做运行态裁决，属叶-4）。
> 运行态（谁在监听 / 谁持有端口）**不在本叶裁决范围**，本叶只审代码机制。

---

## §A 机制表（基线 §5 冻结表结构）

| 机制文件 | 覆盖对象 | 发现方式 | ownership 判据（逐字） | 重启动作 | 登记落点 | 是否支持 prokaryon | 备注 |
|---|---|---|---|---|---|---|---|
| `modules/模块0_核适配层/kernel_guardian.py` | `OBJ-KERNEL-OPENCODE`（opencode serve，canonical 4096） | 周期 poll（默认 5s）+ 缺健康 3 次触发；启动期 netstat 扫描 + lease 校验 | `fields["F1"] = "+" if _norm_path(exe) == expected_norm else "-"`（644-647）；F1=`-` ⇒ `verdict = OWNER_FOREIGN_KERNEL if "opencode" in basename else OWNER_NON_KERNEL`（663-666）；F1=`+` 且（F3=`+` ∨ F2=`+`）⇒ `OWNER_OURS`（674-679）；其余 ⇒ `OWNER_UNDECIDABLE`（686-687） | `_spawn_and_bind` → `subprocess.Popen([self.kernel_bin, "serve", "--port", str(int(port))], ...)`（2204-2213）；`_respawn`（1889-1933）；D5 有界 42 次（86-88、695-721） | `kernel_instance.json`（lease 唯一写方，9-10、1180-1191）；`test_reports/kernel_standalone_guard.json`（1154-1178）；出生证 `test_reports/kernel_birth/<pid>.json`（1709-1728）；事件 `test_reports/kernel_standalone_events.log` | **不支持（0 覆盖）** | 见 §D-1：发现面只 4096–4115、F1 期望 exe = opencode.exe、spawn 命令硬编码 `serve`。全文件**无 `prokaryon` 字样**（`findstr /i prokaryon` exit=1） |
| `modules/模块0_核适配层/u0_kernel_standalone.py` | `OBJ-KERNEL-OPENCODE`（把上一行 guard 拉起为独立进程） | 无自身发现；只做单实例预检 + 全脱离 spawn + 秒退 | 无业务 ownership；单实例判据 = `pid_alive(old_pid) and not force and kg._looks_like_guard(int(old_pid))`（127-131）；`_looks_like_guard` = cmdline 含 `kernel_guardian`（2302-2307） | 拉起 guard：`[python, "-m", "模块0_核适配层.kernel_guardian", *extra]`（53-57）；`--stop/--restart` 转发给 `kg.stop_flow`（309-313） | guard pidfile + launch lock + 交付到 guard 的 lease 路径（`GuardPaths`，209-223） | **不支持** | 无 `--backend` / 无 prokaryon 参数；`--port` 帮助文本即「canonical 端口（缺省 4096）」（281）。docstring 自述「把共享核看护（kernel_guardian.py）以完全脱离…独立进程拉起」（5-6） |
| `start_dev.py::ensure_prokaryon_kernel` | `OBJ-KERNEL-PROKARYON`（`session/server.py --port 23336`） | **一次性**：启动编排时调用 1 次（仅 2523 行）；口 LISTENING 且 `/healthz` 200 ⇒ 复用（1066-1078）；否则 spawn 并等待（1082-1123） | 复用判据 = `listening_fn(port)` + `health_fn(port)`（1066-1070），健康 = `GET /healthz` 2xx（988-996）；**无进程身份（exe/cmdline/出生证）判据** | `_spawn_prokaryon_server`：`[sys.executable, PROKARYON_SERVER, '--host','127.0.0.1','--port',port,'--db',truth_db]`（1027-1032）；失败仅按本次 PID 清理（1116-1123）；**无周期重启** | `test_reports/logs/prokaryon_kernel_<tag>.json`（933-954，非 `kernel_instance.json`、无 `kind=kernel_lease`）；内核对齐 `kernel_instance.json` 无写方 | 是（自身） | 启动后仅 2807-2815 再探一次健康并打印，**无 watchdog**；`_cleanup_runtime` 明确「永不清理核」（1407-1411） |
| `modules/模块0_核适配层/f34_hang_guard.py` | `OBJ-HANG`（本工程侧 **subagent 会话无响应**仲裁，不是核复活） | `tick`（默认 5s）+ 事件流播种/心跳；`check_freshness` 判 stale/blind | `arbitrable(s) := busy AND !awaiting_human AND known AND now-seeded_at>=window AND now-max(last_activity,grace_until)>=window AND now-tree_last_activity>=window`（9-21）；`safe_target` 再要求后代 known/非 busy/非 awaiting 且 `deepest eligible`（18-21） | `POST /session/:id/terminate`（`mode:"subtree"`）（23-24、677）；失败降级记录；**不重启核** | `test_reports/f34/f34d/events.jsonl`、`heartbeat.json`、`hang_guard.pid`、`hang_guard.log`（74-79） | **不支持** | 端点解析 lease 优先，lease 缺失/无效 ⇒ **canonical 4096 单次探测，不扫描**（31-32、495、526-559）；`起搏（重启/恢复）不在 F34-D 范围`（26） |
| `modules/模块0_核适配层/f34_hang_guard_standalone.py` | `OBJ-HANG`（f34 本体的全脱离 launcher） | `status` = pidfile 存活 + heartbeat freshness（120-140） | 无业务判据；单实例 = pidfile 中 PID 存活（246-254）；`--stop` 精确单 PID（143-166） | `launch_detached` 重拉 **f34 看护器自身**（239-297）；`--watch` 是有界外部守护（换其自身 pidfile/heartbeat），**不是重启核**（169-236） | f34 pidfile / heartbeat / events（300-340） | **不支持** | docstring 自述「不启动核 / dev；不探测 4097+」（10） |

### §A-补 三个「补充问题」的直接回答

**补-1 `_ensure_prokaryon_kernel`（实名 `ensure_prokaryon_kernel`）是一次性还是周期看护？**
- **一次性启动 + 复用，无周期发现、无重启逻辑**【已证实】：
  - 调用点只有 1 处：`2523: kernel_info = ensure_prokaryon_kernel(...)`（`findstr /c:"ensure_prokaryon_kernel("` 仅 1038 定义 + 2523 调用）。
  - 函数自述「确保 prokaryon 核可用：已健康则复用，空闲则自起」（1044-1048），全程只做「探测 → 复用或 spawn → 等健康 → 写侧车」（1066-1131），无 while 监控循环。
  - 启动收尾仅一次健康打印：`2808: if prokaryon_health_ok(ports['kernel']):`。
- **进程死了谁来复活？没有人**【已证实（代码面）】：全文件**无 watchdog / 无 respawn / 无 `f34` 引用**；`start_dev` 对旧核路径甚至明文「本脚本不自动拉起」（717、751、2818）。运行期孤儿现象（如 10508）属叶-4/既有记录，本叶只证代码无复活方。
- **`_cleanup_runtime` 会不会把它清掉？不会**【已证实】：`1408-1411` 逐字「**永不清理核**（含本脚本自起的 prokaryon 核——沿用 F701：核由独立守护/人类处置）」；`RUNTIME['kernel']` 未被任何 terminate 分支消费（1413-1445 只停 guardian/supervisor/HSG/dev/bridge）。

**补-2 kernel lease（`kernel_instance.json`）写方是谁？prokaryon 路径下是否仍被写？**
- 写方**唯一 = `kernel_guardian.py`**【已证实】：文件头「**lease 唯一写方**：原子写 `kernel_instance.json`」（9-10）；实际写点 `_write_lease` → `atomic_write_json(self.paths.lease, ...)`（1180-1191），默认路径 `DEFAULT_LEASE_PATH = .../data/logs/kernel_instance.json`（60）。
- 全模块范围内，其它引用均为**只读消费**：`f34_hang_guard.py:31,74`、`u0_bridge_standalone.py:26`、`u0_http_bridge.py:74`、`u0_kernel_adapter.py:168,804`（grep `kernel_instance.json`）。
- **prokaryon 路径不写 `kernel_instance.json`**【已证实】：它写的是 `test_reports/logs/prokaryon_kernel_<tag>.json`（`resolve_prokaryon_paths` 949-950；`write_prokaryon_sidecar` 998-1006、1075/1128），载荷 `{pid, port, base_url, truth_db, log_path, owned, reused, startedAt}`（1072-1074、1125-1127），**无 `kind=kernel_lease`**。`模块i_EurekaProkaryon/**` 内无 `kernel_instance` 写入（grep 0 命中，仅测试文件出现 `/api/health`）。
- **消费方读什么**：读 `kernel_instance.json` 的消费方（f34 / 桥 / adapter）在 prokaryon 默认路径下读到的是**缺失或陈旧文件**；`start_dev` 自身 prokaryon 分支不读该 lease（只 `ensure_prokaryon_kernel` 用端口 + `/healthz` + 自己写的侧车）。唯一「新核寻址」通道是 `start_dev` 注入给子进程的 `EUREKA_KERNEL_BASE_URL`（967）与侧车，**不是 lease**。

**补-3 `start_dev` 是否拉起 kernel guardian / f34？**
- **不拉起**【已证实】：全文件对 `kernel_guardian` 只有只读引用（26 注释、683-691 复用 `classify_freshness`、662-679 读 guard pidfile），对 `u0_kernel_standalone` 仅在两处 WARN 文案里让人类「请先启动」（751、2818）；**无任何 spawn 调用**。对 `f34_hang_guard` / `f34_hang_guard_standalone` **零引用**。

---

## §B 逐对象四环节覆盖（发现 / 判定 / 重启 / 登记）

### §B-1 `OBJ-KERNEL-OPENCODE`（旧核 4096）

| 环节 | 有/缺 | 证据 |
|---|---|---|
| 1 发现 detect | **有** | `poll_once`（1999-2080）每 `DEFAULT_POLL_INTERVAL_S = 5.0`（97）一次；`_consec_miss >= miss_threshold`（默认 3，98、2077-2078）触发 respawn；启动期 `default_port_scan` 单次 netstat（787-811） |
| 2 判定 judge | **有（自洽于 opencode）** | 三字段 `OwnershipPredicate.evaluate`（634-687）；`lease_is_valid` 要求 state=ready + pid 活 + 端口在 `[canonical, 4115]` + lease.pid 与端口 owner 一致 + `/api/health`（1225-1248）；三态 `ours / foreign-kernel / non-kernel / undecidable`（docstring 13-15） |
| 3 动作 restart | **有** | `_respawn` 先精确清旧 PID（1908-1912）、同口占用复核（1871-1887）、再 `_spawn_and_bind`（1926-1932）；D5 预算 42 次，耗尽 quiesce + 持续 `quiesced_alert`（1854-1869、2008-2035） |
| 4 登记 register | **有** | lease（1180-1191）、guard 记录（1154-1178）、出生证（1709-1728）、events（362+） |

> 结论：**机制四环节完整**，但**默认未启用**——需外部先跑 `u0_kernel_standalone`（STARTUP.md 41-46），`start_dev` 只 attach/只读（717、750-751、2816-2823）。属 `L-GUARD`，不是 `L-SCRIPT`。

### §B-2 `OBJ-KERNEL-PROKARYON`（新核 23336，2026-11-17 起默认）

| 环节 | 有/缺 | 证据 |
|---|---|---|
| 1 发现 detect | **缺（启动时一次性，无周期）** | 仅 `ensure_prokaryon_kernel` 在 2523 调用一次；无 watchdog；启动后只有 2808 一次健康打印。无任何周期探测 23336 的代码 |
| 2 判定 judge | **缺（无身份判据）** | 复用判据仅「口 LISTENING + `/healthz` 200」（1066-1070），**不校验 exe/cmdline/出生证**；而 `kernel_guardian` 即便被指向 23336，F1 也会把 `python.exe` 判成 `OWNER_NON_KERNEL`（647、663-666） |
| 3 动作 restart | **缺** | `ensure` 失败即 `ProkaryonStartError`（1116-1123）并按本次 PID 清理后抛错；无重试、无后续复活；`_cleanup_runtime` 反而保证不清核（1410-1411）⇒ 进程死后只会变成孤儿 |
| 4 登记 register | **部分（非契约面）** | 有 `prokaryon_kernel_<tag>.json` 侧车（933-954、1075/1128），但**无 `kind=kernel_lease`**，不在 `kernel_instance.json` 契约上；读 lease 的消费方看不到新核 |

> 结论：**四环节缺 3（发现/判定/重启），登记只到私有侧车** ⇒ **链路不完整**；当前承载层 = `L-SCRIPT` 的「一次性启动器」，**没有 `L-GUARD` 也无 `L-INNER` 自愈证据**。

### §B-3 `OBJ-HANG`（f34 挂起守卫）

| 环节 | 有/缺 | 证据 |
|---|---|---|
| 1 发现 detect | **有（对 opencode-系端点）** | `tick` 默认 5000ms（86）、heartbeat freshness（120-140）、事件流播种；`check_freshness` 严格三态 |
| 2 判定 judge | **有** | `arbitrable` / `safe_target` 公式逐字在 docstring（9-21）；`awaiting_human` 排除 permission∪question；`deepest eligible`；root 严格窗 |
| 3 动作 restart | **有（但动作 = terminate 会话，不是重启核）** | `POST /session/:id/terminate`（23-24、677）；docstring 明示「**起搏（重启/恢复）不在 F34-D 范围**…只记录 `root_repacing_unsupported`」（26-27） |
| 4 登记 register | **有** | events/heartbeat/pidfile/log 落 `test_reports/f34/f34d/`（74-79）；watch 事件另落 `events.watch.jsonl`（192） |
| 附加：prokaryon 端点可达性 | **缺** | `resolve_endpoint`：lease 有则用，否则 `canonical 4096` 单次探测（526-559）；prokaryon 不写 lease 且 23336 不在探测面 ⇒ `KernelUnavailable`（556-558）。**对 23336 无覆盖** |
| 附加：默认是否启用 | **缺** | `start_dev.py` 对 f34 零引用；需人工跑 `f34_hang_guard_standalone`（其 docstring 10：「不启动核 / dev」） |

> 结论：**对旧核链路四环节完整（但动作是终止挂起会话，不是复活核）；对新核 23336 = 端点不可达，整体不可用**。

---

## §C 盲区声明汇编（文件自身写的限制，逐字 + file:line）

1. `modules/模块0_核适配层/kernel_guardian.py:17` —— 「（含回退口）⇒ 收养，不 spawn 第二核；多核 ⇒ `multi_kernel_anomaly`（**不杀/不改 lease**）。」
2. `kernel_guardian.py:21` —— 「（deadline ≤1s），**只报 anomaly，不杀**。」
3. `kernel_guardian.py:575` —— 「全不可得 / 仅单字段正向 ⇒ `undecidable`（fail-closed）。」
4. `kernel_guardian.py:761` —— 「端口非 0，自然排除。**仅保留 4096–4115**、pid>0。」
5. `kernel_guardian.py:790` —— 「返回 `[{"port": int, "pid": int, "state": "LISTENING"}]`，**仅 4096–4115**；」
6. `kernel_guardian.py:854` —— 「核健康 = `GET /api/health` 2xx（**opencode serve 稳定端点**；不是端口 LISTENING）。」（注：prokaryon `http_api.py:354` 也实现了 `/api/health` 兼容面，**所以健康路径不是阻断点**——阻断在发现面与身份面）
7. `kernel_guardian.py:29-30` —— 「纪律：不修改 `bridge_guardian.py`…**不杀非本工程进程**；`--stop` 精确单 PID、不树杀。」（⇒ 被判为 `non-kernel` 的 23336 永不进入动作分支）
8. `u0_kernel_standalone.py:5-6` —— 「把共享核看护（`kernel_guardian.py`）以**完全脱离**任一 dev / Cherry 实例树的独立进程拉起」（⇒ 定位即旧核 guard，不含新核）
9. `u0_kernel_standalone.py:281` —— `parser.add_argument("--port", type=int, default=None, help="canonical 端口（缺省 4096）")`（⇒ 未提供 backend 概念）
10. `f34_hang_guard.py:26-27` —— 「起搏（重启/恢复）**不在 F34-D 范围**（F34-D 仅有核 API），因此只记录 `root_repacing_unsupported`，不冒充完成。」
11. `f34_hang_guard.py:31-32` —— 「lease 只读：`modules/模块0_核适配层/data/logs/kernel_instance.json`（缺失/无效时只对 canonical 4096 做一次探测，**不扫描** 4097+）。」
12. `f34_hang_guard.py:41` —— 「不启动真实核/dev；不在导入期触网。」
13. `f34_hang_guard_standalone.py:10` —— 「**不启动核 / dev；不探测 4097+**（canonical 单次探测在 detector 内）。」
14. `start_dev.py:717` —— 「kernel guard 未检测到（…）——**看护失明**；**本脚本不自动拉起核（D11=A，WARN 继续）**」
15. `start_dev.py:750-751` —— 「opencode 核：absent…——请先启动 kernel guardian（`python -m 模块0_核适配层.u0_kernel_standalone`…）；**本脚本不自动拉起（D11=A）**」
16. `start_dev.py:2816-2818` —— 「opencode 核：absent…请先启动 kernel guardian…；**本脚本不拉起核**」
17. `start_dev.py:1408-1411` —— 「统一精确清理：先停守护（防 respawn），再按本实例 PID 树终止自有 dev/桥/HSG。**永不清理核**（含本脚本自起的 prokaryon 核——沿用 F701：核由独立守护/人类处置）。」
18. `start_dev.py:1044-1048` —— 「确保 prokaryon 核可用：**已健康则复用，空闲则自起**；…自起失败…只按**本次自起 PID** 精确清理」（⇒ 无后续看护语义）
19. `STARTUP.md:21-24` —— 「**2026-11-17 起默认核后端 = prokaryon（新核）**… 上文「kernel guardian + opencode serve 4096」为**旧核路径**，仅在显式 `--kernel-backend opencode` / `--legacy-kernel` 时使用」
20. `STARTUP.md:19` —— 「opencode 核：f36 D15 起由独立 kernel guardian 拉起/看护…Cherry / 桥 / start_dev **只读 lease**」（注：该句只覆盖 opencode 核，未声明 prokaryon 的看护归属）

> 说明：`kernel_guardian.py` / `u0_kernel_standalone.py` 内**无 TODO/FIXME**；上述均为「能力边界自述」型声明，第 4/5/6/7 条即「假覆盖」的结构性来源。

---

## §D 假覆盖判定（逐条 成立 / 不成立 / 当前不可判定）

| # | 检查项 | 判定 | 证据 |
|---|---|---|---|
| D-1 | guardian 是否只认 `opencode`（cmdline 找 "opencode" 字样）⇒ prokaryon 永不被判为「该管的进程」 | **成立**（判据是**可执行路径**而非 cmdline，但效果等价且更硬） | `expected_exe` 默认 = `.../opencode.exe`（73-75、590）；`F1` 严格路径相等（644-647）；不等时 `basename` 不含 "opencode" 的（python.exe）⇒ `OWNER_NON_KERNEL`（663-666）。此外发现面本身只扫 4096–4115（777、1338），**23336 连被 evaluate 的机会都没有** |
| D-2 | standalone 的默认命令是否硬编码 `opencode serve` | **成立** | `u0_kernel_standalone` 默认命令 = `python -m 模块0_核适配层.kernel_guardian`（53-57）；guard 生产 spawn = `[self.kernel_bin, "serve", "--port", ...]`（2204-2205），`kernel_bin` 默认 opencode.exe（1062）。无 prokaryon 分支 |
| D-3 | 判据是否只看端口不看「写平面」（谁能写 lease / 谁有权重启） | **部分成立 → 对 prokaryon 实质成立** | 判据并非只看端口（还有 F1/F2/F3、lease.pid↔端口 owner，1225-1248）；但对「写平面」的处理只认 `kernel_instance.json` 一个写方（9-10、60），**从不询问「当前后端是谁的侧车 / 谁有重启权」**；prokaryon 私有侧车（949-950）不在任何判据内 ⇒ 新核既不被认，也不被赋权 |
| D-4 | 有没有「standalone 存在但 start_dev 从不拉起它」→ 看似有机制实际未启用 | **成立（旧核 guard 与 f34 均如此）** | `start_dev` 对 `u0_kernel_standalone` 只有 WARN 文案（751、2818），无 spawn；对 `f34*` 零引用（`findstr` 无命中）。即便 `--kernel-backend opencode`，旧核看护也依赖人类按 STARTUP §二 手动拉起（41-46） |
| D-5 | 反向风险：guardian 若在 prokaryon 在位时被拉起，会不会「错杀 / 错起」 | **成立（代码路径已证实；实际发生属叶-4）** | 它看不到 23336（扫描面 4096–4115），会认为「核不存在」→ 走 `spawn` 分支在 4096 起**第二个 opencode 核**（1417-1431、2204-2205）；`multi_kernel_scan` 同样只看 4096–4115（1937-1972），**不会把 23336 计为多核**。是否已实际发生 = 运行态，本叶不裁 |
| D-6 | 「健康端点不兼容」是否也是假覆盖成分 | **不成立**（防止过度归因） | prokaryon `session/http_api.py:354` 实现 `GET /api/health`（`_handle_api_health`），`/healthz` 亦在 357-359；故 `kernel_guardian` 的 `/api/health` 探针**本可兼容**。阻断点是端口发现面 + 进程身份面 + spawn 命令面，不是健康路径 |

---

## §E 缺口清单（缺 发现 / 判定 / 重启 / 登记 的哪一环，具体缺什么动作）

| # | 对象 | 缺失环节 | 具体缺什么（可执行动作级） | 依据 |
|---|---|---|---|---|
| E-1 | `OBJ-KERNEL-PROKARYON` | **发现** | 无任何周期探测 23336 的代码；`start_dev` 只在启动时探一次。需新增：prokaryon 后端分支的周期健康探测（`GET /healthz`）或独立 `L-GUARD` 进程 | `ensure_prokaryon_kernel` 单调用（2523）；2808 一次性探测；无 watchdog |
| E-2 | `OBJ-KERNEL-PROKARYON` | **判定（ownership）** | 无「这是本工程的 prokaryon 核」判据。需新增：`exe == python(sys.executable)` **且** `cmdline` 含 `模块i_EurekaProkaryon/session/server.py` **且** `--port 23336`（± 出生证/侧车 pid 交叉校验）。现有 F1 只认 opencode.exe，会把 python.exe 判成 non-kernel | `kernel_guardian.py:590,644-647,663-666`；`start_dev.py:1066-1070`（仅端口+健康） |
| E-3 | `OBJ-KERNEL-PROKARYON` | **重启** | 无复活方。需新增：谁在核死后重新执行 `_spawn_prokaryon_server`（1208-1232 的等价路径）、重试预算、quiesce、双核防护；当前失败即抛 `ProkaryonStartError` 并终止 | `ensure_prokaryon_kernel` 1116-1123；`_cleanup_runtime` 1410-1411 保证不清核 ⇒ 只留孤儿 |
| E-4 | `OBJ-KERNEL-PROKARYON` | **登记** | 登记面不统一：新核只写 `prokaryon_kernel_<tag>.json`（无 `kind`），`kernel_instance.json` 在 prokaryon 路径**零写方**；而 f34 / 桥 / adapter 全按 `kernel_lease` 读。需二选一：① 让新核（或其守护）成为 `kernel_instance.json` 的合规写方（会与「kernel_guardian 唯一写方」纪律冲突，须裁决）；② 把所有消费方升级为「lease 或 prokaryon 侧车」双源解析 | `kernel_guardian.py:9-10,60`；`start_dev.py:933-954,1072-1128`；`f34_hang_guard.py:74,526-559`；`u0_bridge_standalone.py:26`、`u0_http_bridge.py:74` |
| E-5 | `OBJ-HANG` | **判定/发现（对 23336）** | 端点解析对 23336 不可达：lease 缺失 ⇒ 只探 canonical 4096 ⇒ `KernelUnavailable`。需新增：prokaryon 侧车/`EUREKA_KERNEL_BASE_URL` 作为端点来源（并校验 `/session/status` 能力） | `f34_hang_guard.py:526-559`（556-558 抛错） |
| E-6 | `OBJ-HANG` / `OBJ-KERNEL-OPENCODE` | **启用** | 机制存在但默认无人拉起：`start_dev` 不启动 guard、也不启动 f34。需明确「默认路径由谁拉起看护」（L-SCRIPT 纳入 `start_dev` 编排，或保留人工步骤但在启动前置硬门中 fail-loud 而非 WARN 继续） | `start_dev.py:717,751,2818`（WARN 继续）；f34 零引用 |
| E-7 | 全体 | **判定（冲突防护）** | 扫描面 `4096–4115` 与 23336 不在同一发现面 ⇒ 既漏管新核，也无法把新核计为「第二核」；若旧 guard 被误启，会在 4096 并行起 opencode 核。需定义「跨后端双核检测」或明确互斥（`--kernel-backend` 单值 + 另一后端守护不得启动） | `kernel_guardian.py:55-57,777,1338,1937-1972` |
| E-8 | 全体 | **边界（本叶不作运行态裁决）** | 上述「实际是否已在跑 / 23336 当前由谁监听 / 是否存在陈旧 `kernel_instance.json` 仍在被消费」→ **叶-4**；本叶只证代码路径 | 基线 §7（B4/B5/B8 → 叶-2；运行态 → 叶-4） |

---

## 附：关键结论压缩

1. **`kernel_guardian.py` 对 prokaryon 23336 的覆盖 = 0**：发现面（4096–4115）、身份面（expected_exe=opencode.exe）、动作面（spawn `opencode.exe serve`）三层全部不匹配；全文件无 `prokaryon`。
2. **`u0_kernel_standalone.py` 只是旧核 guard 的 launcher**：无 `--backend`，默认命令 `python -m 模块0_核适配层.kernel_guardian`，默认端口 4096。
3. **`f34_hang_guard.py` 管的是「subagent 会话挂起」，不是核复活**：动作 = `POST /session/:id/terminate`，自述「起搏不在 F34-D 范围」；对 23336 因端点解析不可达而整体不可用。
4. **`start_dev` 对 prokaryon 只有一次性启动/复用 + 关停不清核**：无周期看护、无重启、无复活方；`_cleanup_runtime` 明确「永不清理核」。
5. **lease 写方唯一 = `kernel_guardian.py`**；prokaryon 路径不写 `kernel_instance.json`，只写私有侧车 ⇒ 所有按 `kernel_lease` 读的消费方在新核下要么缺失、要么读到陈旧。
