# L-C2 审计报告 —— F34 / 多实例 / 打包 / 安全（Wave 3 叶）

- 断面：2026-12-05
- 角色：叶 L-C2（`G0-zero-mask-meta-discipline-ritual` 已显式召回，leaf.md 已读）
- 性质：**叶内闭合，不宣称全局闭合**；最终验收归中层 / 主线程 / 人类。
- 判定值：PASS / FAIL / BLOCKED / UNDECIDABLE。
- 资源：全程 avail 8756→8974MB（>6144 硬门）；无全栈 / 无 Electron / 无 spawn 常驻进程。
- 共享栈：**零触碰**（23336=37500 / 8770=27576 / 8779=39180，前后一致）。
- 共享运行期 DB：**零写入**（单测用 temp dir；未连真实 truth DB）。
- secret：**未打印任何 key/secret 明文**。

## 0. 总判定表

| # | 覆盖项 | 判定 | 关键 file:line | 修复 | 残差 |
|---|---|---|---|---|---|
| 1 | F34 guard/time wall 超长会话 | **PASS（含 1 处已修缺陷）** | `time_wall_grant.py:320`、`f34_hang_guard.py:176/1891-1904`、`builtin_tools.py:1536/1776` | 已修 not_found 审计无界增长 | 计时器墙钟漂移（设计级）；JSONL 无轮转（低危） |
| 2 | 多实例 B7/HSG/CUI/DB | **PASS** | `guardian_config.py:500-593`、`b7_shared_guard.py`、`b7_protocol` | 无需修 | 共享模式多开语义（单共享栈，预期） |
| 3 | packaged vs dev 静态 | **PASS（含 1 处高危缺口）** | `before-pack.js:172-183`、`u0_http_bridge.py:11166`、`runtimePaths.ts` | 给方案（打包 defer，非本叶就地修域） | 模块5 未随包 + f34 默认证据路径在安装目录 |
| 4 | 安全只读审计 | **PASS** | `EurekaLocalModelService.ts:189`、`event/gateway.py:206-211`、`u0_provider_catalog.py:162-177` | 无需修 | llama-server 无 auth 但回环+临时端口（低危） |

---

## 1. F34 guard / time wall 超长会话 —— PASS（1 处已修缺陷）

### 1.1 【已修·真实缺陷】豁免审计 ledger 无界增长（H11/H14）

- **判定**：FAIL（改前）→ **已修**（RED→GREEN 成立）。
- **现象**：`modules/模块0_核适配层/data/logs/time_wall_grants.jsonl` = **312 行，全部 `consume_miss/not_found/bash`，65,665 字节**；同刻 JSON 索引 `time_wall_grants.json` 不存在（审计与实际豁免发放完全脱钩）。
- **根因（file:line）**：
  - 执行侧 `modules/模块i_EurekaProkaryon/session/builtin_tools.py:1536 _resolve_bash_timeout()` 在**每条 bash** 调用 `consume_grant(...)`（:1553），其调用点 `:1776` 在每次 bash 工具执行前。
  - `time_wall_grant.py:300 consume_grant()` 在 `record is None`（**根本无 grant = 绝大多数 bash 常态**）时 `_append_audit({"action":"consume_miss","reason":"not_found",...})`（原 :321-326）→ 逐 bash 落盘 → 无界增长（≈210 字节/行）。
- **修复（就地）**：`time_wall_grant.py:320-325` 的 `record is None` 分支删除 not_found 审计、仅 `return None`；保留 `already_consumed`/`expired` 审计（grant 曾存在被误用/过期的真实异常）。
  - 冻结接口签名不变（spec §5.1 仅冻结签名与返回语义，审计副作用非接口）。
  - 已备份：`orig/time_wall_grant.py.orig`。回退 = 恢复该文件。
- **RED→GREEN**：
  - `RED.log`：新增用例 `test_not_found_miss_not_audited`，25 次无 grant 的 consume → 审计 25 行 → `AssertionError`（**25 additional elements**）。
  - `GREEN.log`：修复后同用例 `1 passed`（not_found 0 行；真实 grant 的 issued/consumed/consume_miss=already_consumed 仍审计）。
  - `pytest.log`：`test_time_wall_grant + test_u0_governance_exemption + test_f34_hang_guard_logic + test_f34_eureka_guard + test_f34_subagent_limits_timeouts + test_f34_stream_ready_semantics` = **110 passed, 1 skipped**。
- **变更档**：`.trae/documents/20261205_模块0_时间墙豁免审计防无界增长.md`。

### 1.2 计时器漂移 / 提前触发（H35）—— 残差（设计级，给方案）

- **判定**：**UNDECIDABLE（不可静态判定是否触发）/ 设计级残差**。
- **观测（file:line）**：
  - `f34_hang_guard.py:175-176 now_ms() = int(time.time()*1000)`（**墙钟**）；窗口判据 `:1891-1898`（`at_ms - seeded_at/last_activity/tree_last >= window_ms`）与 grant 截止 `:1902-1904 _hang_grant_deadline_ms` 均以墙钟 `at_ms` 求值。
  - 锁 / kill / confirm 等短时等待正确使用 `time.monotonic()`（`:502-503/847/2079`）——即「墙钟做跨重启持久判据、单调钟做短时等待」的口径是**自洽**的。
  - grant 索引持久化 `expires_at_ms`（`time_wall_grant.py:274`）**必须**用墙钟（跨重启），故不能简单改单调钟。
- **风险**：长会话/多天 soak 期间若系统时钟前跳（NTP / 休眠恢复），`at_ms` 前跳 > `window_ms` 可致**提前判静默并终止**；后跳致晚判。
- **方案（不就地改）**：在 tick 循环维护 `wall_delta=time.time(), mono_delta=time.monotonic()`，若 `|Δwall−Δmono| > 阈值`（如 60s）判「时钟跳变」，落 `clock_jump` 事件并对所有 `SessionEntry` 的 `seeded_at_ms/last_activity_ms` 同量平移（避免误杀）；不改 grant 持久语义。属跨重启语义敏感改动，需 s0601/人类裁决。

### 1.3 guard 重启 / 共享锁 / 长会话 15min 窗口 —— PASS

- **单实例 pidfile**：`f34_eureka_guard.py:1725 _acquire_pidfile()` + `:1859` 已运行则退出（`another f34e eureka guard is already running`）——**同实例单例**。
- **共享锁**：`time_wall_grant.py:115 _InterProcessLock`（win32 msvcrt / POSIX flock，5s 墙钟超时防呆滞）包住 index 读改写与审计追加 → 无并发消费 TOCTOU（`test_time_wall_grant` 双进程并发恰一命中已证）。
- **窗口有界性（长会话）**：`registry` 由 `max_sessions=500` 约束（`f34_hang_guard.py:323/1633`），`_prune_scope()`（`:1441-1445`）随 inventory 同步淘汰并 `_window_cache.pop`；`_event_queue` 有界 `max_event_queue=10000`；每 tick `max_events_per_tick=2000`。→ 长会话内存结构**有界**，无逐会话泄漏。
- **per-task hangWindow**：`_resolve_window`（`:1662`）从父 task part 读，非法值拒绝回默认（`:1716/1744`），窗口缓存 TTL 复用（`:1670`）。
- **观察**：`_terminated_sessions: Set[str]`（`:2345 add`）仅 kernel change 时清；为纯 id 串集合、单会话内终止次数有限，属**极缓增长**（已登记为低危，不修）。

### 1.4 F34 证据 JSONL 无轮转 —— 残差（低危）

- **观测**：`f34_hang_guard.py:538 JsonlWriter` append-only、**无大小上限/轮转**（`:545-555`）；`log()`（`:1284`）同样无轮转。事件类型稀疏（kernel_reseed / n7_audit / long_active_subtree 每 15min / root attempts ≤42），增长慢但无界。
- **判定**：PASS（功能正确）/ 低危残差（多天 soak 磁盘面）。
- **方案**：接入 `u0_log_rotation` 或给 JsonlWriter 加上限+轮转；不改判据语义。

### 1.5 T3 判据纯函数 —— PASS

- `f34_t3_criteria.py` 全为纯判定函数（无计时器、无状态、不 import 守卫 runtime，见其 docstring）。无漂移/泄漏面。抽样与守卫运行时逻辑一致（guarded by `test_f34_*` 110 passed）。

---

## 2. 多实例 B7 / HSG / CUI / DB —— PASS

### 2.1 设计：full 隔离两实例路径/端口全 disjoint —— PASS（实证）

- **隔离探针**：`probe_isolation.py`（纯函数，无栈无写）→ `isolation_probe.log`：
  - `instance_guard_env(root,"dev-901")` vs `"dev-902"` → **44 个 key 全部 disjoint**（kernel lease/guard/lock/stdout、bridge sidecar/guard、f34 pidfile/heartbeat/events/log/shared-lock/grant、truth DB、agents.db、bash-kill audit、madoka state、HSG guard/lock/events、CUI guard/lock/events/data 等，`guardian_config.py:500-593`）。
  - B7：`b7-dev-901` vs `b7-dev-902`，且都 **≠ 共享 `data/b7`**（`b7_protocol.instance_b7_dirname`）。
  - 端口（offset）：kernel 24237/24238、bridge 9671/9672、hsg 9680/9681（`full_mode_ports` base+offset）。
  - HSG 状态：`hsg_9680.json` vs `hsg_9681.json`（`hsg_state_path(port)` 按端口派生，`guardian_config.py:406-410`）。
  - truth DB：`instances/dev-901/kernel-data/truth_eureka.db` vs `dev-902/...`（`:536`）。
  - 共享模式 CUI：解析回**单一** `CUI_SHARED_DATA_DIR`（`cui_data_dir`，`:448-474` 且忽略过时实例私有 env）——单共享栈语义。
- **判定**：PASS —— 两隔离实例不共享 B7/HSG/CUI/DB/lock/status，无跨实例 lock 争用 / 状态污染。

### 2.2 共享 B7 目录的 lock 争用 / stale / 无 crash-loop / 无孤儿 —— PASS（既有套件复跑）

- `test_b7_lock_contention.py` + `test_b7_worker.py` = **31 passed**（18.62s，隔离 temp dir，`_spawn` 显式 `--b7-dir` 且清 `EUREKA_B7_DIR`，setup 快照真实锁且归因感知）：
  - 死 PID 陈旧锁可接管；PID 复用（start_time 不符）判 stale、正常活锁不误抢；同分片 `ShardLockHeld` / 异分片 `ShardLockConflict`；有界等待接管后 deadline；**双 shard 共目录第二 worker 有界等待、不热循环、持有者心跳持续推进、仍存活、lock/status pid 稳定**（无 crash-loop、无孤儿）；路径守卫拒真实 `data/b7`。
- **器械自检**：31 passed 计数 + 每用例 `[EVIDENCE]` 行 + 真实 `data/b7/shard.lock` 归因（external 不判红）。

### 2.3 共享模式多开（预期单共享栈）—— PASS（语义说明）

- 多实例**共享模式**会共用 `data/b7`（ShardLockConflict/Held 拒第二 worker）、HSG 8779（`classify_hsg_port` adopt/unavailable）、truth DB（SQLite busylock）。这是**单共享栈的预期语义**，非缺陷；并行隔离必须走 full（distinct offset/tag）。

---

## 3. packaged vs dev 静态审计（不执行安装包）—— PASS（1 处高危缺口给方案）

> 只读静态；未运行 electron / 未产出安装包。依据：`cherry-studio-v1.9/electron-builder.yml`、`scripts/before-pack.js`、`src/main/services/runtime/runtimePaths.ts`。

### 3.1 【高危·缺口·给方案】`模块5_独立评测调度` 未随包（H27）

- **判定**：FAIL（静态确认打包会缺资源）→ **给方案**（打包属 defer，非本叶「就地修 F34/多实例」域；且在 cherry 受控写面 §4.2.1 外）。
- **file:line**：
  - `scripts/before-pack.js:172-183 RUNTIME_MODULES` 列举 模块0/1/2/3/5p/6/7/13/14/i —— **缺 `模块5_独立评测调度`**。
  - `modules/模块0_核适配层/u0_http_bridge.py:11165-11166`：`run_bridge()`（:11144）内**裸导入** `from 模块5_独立评测调度 import u5_review_scheduler`（仅上面 `ensure_token` 的 `try:` 包到 :11157，导入**未被 try 包裹**）。
  - `模块5_独立评测调度/u5_review_scheduler.py` 实际存在且被 `set_ledger` 接线（GN-004 复审调度）。
- **后果**：打包（runtime/modules 缺模块5）→ 桥 `run_bridge()` → `ModuleNotFoundError` → 桥启动失败 → eureka 不可用（fail-loud 崩桥，非静默）。
- **方案（一行）**：`before-pack.js` `RUNTIME_MODULES` 增加 `'模块5_独立评测调度'`；或把 `u0_http_bridge.py:11165-11166` 导入纳入 try 并在缺失时 `u5_review_scheduler=None` 降级（需评审 GN-004 调度是否可缺省，倾向前者：随包）。属打包批次 / F44-E，需人类/打包批确认后落。

### 3.2 打包其余面 —— PASS

- `electron-builder.yml:100-150` extraResources 落 `process.resourcesPath/runtime/**`（python/modules/public/node/llama/models/manifest/git/bin/templates(eureka=rules/skills/agents)）——**skills 已随包**（`stageRuntimeTemplates` 拷 `.eureka/{rules,skills,agents}`）；asarUnpack 显式 pin 原生件（sharp/parcel-watcher/node-pty/ripgrep）。
- `stageRuntimeBundle()`（`before-pack.js:342`）+ `assertRuntimeBundle()`（:298）**fail-loud 缺件即 throw**（不产半包）；模型字节固定校验（432,041,824 = Q3_K_M）；**Windows-only P0**，非 win 需 `EUREKA_SKIP_RUNTIME_STAGE=1`（跳过≠通过）。
- `runtimePaths.ts`（纯函数）：`resolveAppRoot`（packaged=dirname(resourcesPath)）/`resolveRuntimeRoot`（packaged=`<resourcesPath>/runtime`，dev=`<appRoot>/resources/runtime`）/`buildRuntimeEnv`（PYTHONPATH=`runtime/modules`、PATH 前置 bundled bin、不 mutate process.env）。packaged 缺 runtime 时 `EurekaRuntimeManager` 以 `packaged_runtime_missing` **阻断**（不假绿）。
- Python `REPO_ROOT`（`builtin_tools.py:711` 上溯 4 层）：dev=`repo/`、packaged=`runtime/`，与 `runtime/public`、`runtime/modules` 布局**深度一致**（public 可解析）。

### 3.3 打包残差（设计级）

- **f34 证据默认路径**：`f34_hang_guard.py:77-85` `WORKSPACE_ROOT=dirname(dirname(MODULE_DIR))`，`EVIDENCE_DIR=<WS>/test_reports/f34/f34d` → packaged=`<resources>/runtime/test_reports/...`（安装目录，通常只读）。full 隔离经 `start_dev.py:2959/3025 guardian_config.f34_paths(env)` → `instances/<tag>/f34` 覆盖（正确）；**共享/打包启动必须同样注入 f34 paths 到可写目录**，否则写安装目录。归打包批次核验。
- 安装侧「templates → 用户 .eureka」拷贝（E30）为后续批（现有 extraResources 只随包，未随装）。
- 非 Windows 打包未支持（P0 脚手架范围）。

---

## 4. 安全只读审计 —— PASS

> 只判断**是否存在泄漏/穿越风险**，不打印任何 key/secret 值，不做攻击性利用。

### 4.1 本地回环 provider 鉴权 —— PASS（低危注记）

- `cherry-studio-v1.9/src/main/services/EurekaLocalModelService.ts:189-190` `buildLocalServerArgs` → `--host 127.0.0.1`；端口在 `127.0.0.1` 分配（`:275`）；`base_url=http://127.0.0.1:<port>/v1`（`:510`）。**仅回环 + 临时端口**。
- 真值写网关 `modules/模块i_EurekaProkaryon/event/gateway.py:82-84/206-211`：`x-prokaryon-write-token` 鉴权，**无 token 拒绝启动**（fail-closed，401 `EUREKA_WRITE_TOKEN_INVALID`）；`session/server.py:121` 127.0.0.1 临时端口 + token。
- **低危注记**：llama-server 本身无 auth，但绑定 127.0.0.1 + 临时端口，暴露面限于本机进程；属本地模型 server 常规形态。未做远程暴露。

### 4.2 路径穿越（会话 id / path 拼接）—— PASS

- 会话 id 进入的是 **HTTP/URL 路径**（`u0_gb2_endpoints.py:305 ursl_bridge_path = f"/api/session/{session_id}/{action}"`，交 `router.handle("POST", path, body)`）——**非文件系统路径**；未见 `os.path.join(..., session_id)` 形式（全树扫描仅此 URL 处）。
- 文件系统读命中均为**固定路径**（blackbox statusPath/配置/manifest/sidecar/keys 文件）或 IDE 面板**按设计**读取用户请求的任意工作区文件（本地 IDE 语义，非远程面）。
- truth DB `db_path` 固定/按实例派生，会话 id 为 DB 行键（不入文件路径）。

### 4.3 日志泄漏 secret —— PASS

- 全 `modules/**/*.py` 扫描「log/print/logger + key/secret/password/authorization/bearer/token」：命中均为**错误码/错误消息/令牌文件写入**，**无 secret 值落日志**。
- `u0_provider_catalog.py:162-177`：只接受 **env 名**、绝不以 `api_key` 值当 env 名；异常**明确不回显 key 原值**（"不回显 key_env 原值，防止把密钥写进异常文本"）。
- `u0_mode_control.py:192` 是 `tmp.write_text(token)`（令牌落文件），非日志。
- **结论**：未发现 secret 明文泄漏路径。

---

## 5. 器械自检（证明验证确实发生）

| 证据 | 值 |
|---|---|
| F34/time_wall 单测 | baseline 100 passed/1 skipped；修复后 **110 passed/1 skipped**（含新增 RED→GREEN 用例） |
| B7 多实例套件 | **31 passed**（18.62s，隔离 temp dir） |
| 隔离探针 | `isolation_probe.log` `result=PASS`、44 disjoint keys、B7/端口/HSG-state/DB 全 distinct |
| RED 证据 | `RED.log`：25 additional elements（改前确有 25 行 not_found） |
| GREEN 证据 | `GREEN.log`：1 passed |
| 共享栈 owner | 23336=37500 / 8770=27576 / 8779=39180（前后一致，**未触碰**） |
| 探针端口占用 | 24237/24238/9671/9672/9680/9681 全 **无监听**（未真绑） |
| 进程 | 本叶无常驻 spawn；pytest 子进程已退出（近 20min 无残留 python 子进程） |
| secret | 全程未打印任何 key/secret 明文 |

## 6. 边界声明

- 本报告为**叶内闭合**，**不是全局闭合、不是上线**；打包缺口与设计级残差交打包批 / 架构支线 / 人类裁决。
- 未改 `public/`；未写共享运行期 DB；未重启/停止共享核/桥/HSG/Cherry 或外部 dev 栈。
- 就地修仅 2 文件：`modules/模块0_核适配层/time_wall_grant.py`（缺陷修）+ `modules/模块0_核适配层/test_time_wall_grant.py`（RED→GREEN 用例），均属「F34/多实例相关代码」域；`orig/` 备份在案。
