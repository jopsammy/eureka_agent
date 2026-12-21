# A3 — aux（HSG/CUI）生命周期与重试语义根因确认（只读，先证不修）

- 任务：Eureka 启动修复组 · A3（叶，只读）
- 时间基准：2026-12-08，证据采样 13:0x
- 纪律：未改产品代码/配置；未 kill；未重启共享核(23336)/桥；唯一写入=本文件。
- 结论口径：三值（已证实 / 未闭合 / 当前不可判定）。

---

## 0. 关键运行时事实（采样）

| 项 | 值 | 来源 |
|---|---|---|
| HSG guardian pid=21556 | ALIVE，state=running，wardPid=22848(ALIVE)，startedAt≈12:54:27，heartbeat 13:03 | `test_reports/hsg_standalone_guard.json`；CIM 进程表 |
| CUI guardian | **不存在**（guard json 缺失，无进程） | `test_reports/cui_standalone_guard.json` MISSING；CIM |
| CUI data dir 心跳 | `data/cui/f1_status.json` ts=1796702836.39，最后写 12:07:16（早已过期） | `modules/模块0_核适配层/data/cui/f1_status.json` |
| 无 CUI stop-file | `cui_ward.stop` 不存在 | 目录列检 |

---

## 1. engage 触发链完整性（file:line + 漏触条件）

链路：
- `index.ts:217-230 ensureEurekaAux(trigger)` → `createEurekaAuxServices(...)` → `eurekaAuxService.ensure({bridgeBaseUrl: resolveEngageBridgeBase(), trigger})`。
- `index.ts:206-212 resolveEngageBridgeBase()` = `resolveBridgeBaseUrl()`（`../apiServer/portSpectrum`）去尾斜杠，异常返回 `''`。EurekaAuxServices 侧再回退 env `EUREKA_BRIDGE_BASE_URL`（`EurekaAuxServices.ts:353`）。
- 唯一 engage 触发点：`index.ts:697-705` governance provider 的 `firstPrompt`：`probeFirstPrompt()`；**仅当 `result.accepted` 才 `ensureEurekaAux('engage')`（:702）**。
- `probeFirstPrompt()`（`index.ts:246-284`）：先 `POST /api/session` 用真实 `agent:'eureka'`+model（:257-265），拿 id（:271-273），再 `POST /api/session/{id}/prompt`（:274-280），返回值 `{accepted: sent.ok}`（:280）。

**可靠性判定（已证实）——以下任一情况 engage 不会拉起 aux：**
1. `flags.prewarm` 为 false：`index.ts:669 if (!flags.prewarm) return` 在注入 provider 之前 → governance provider 根本不注入 → 无 `firstPrompt` → 无 ensure。
2. bridge base 解析失败（`resolveEngageBridgeBase()` 返 ''，env 也无）→ `probeFirstPrompt` 直接 `accepted:false`（:248）；`doEnsure` 里 `isMadokaEnabled('')` 也 false → 整个 aux 跳过。
3. 创建会话失败 / 无 id / prompt 非 2xx（:265/:273/:280）→ accepted:false → 不 ensure。
4. madoka 未启用瞬间：`doEnsure` 先 `isMadokaEnabled(bridgeBaseUrl)`（`EurekaAuxServices.ts:359-362`），桥 `/api/madoka/state` 非 `data.enabled===true` → 跳过（chatbox→eureka 过渡时序窗口存在此风险）。
5. **注意：`probeFirstPrompt` 不检查"是否已有会话"，每次都新建 session 并发一条 handshake prompt**（:257-280）——不是"首次 prompt 受理"的字面语义，而是"engage 时新建一条探测 prompt 是否受理"。

桥 base 来源（可靠度）：`resolveBridgeBaseUrl()` 读运行期 sidecar（portSpectrum）；桥未就绪/异常返回 '' → 依赖 env 回退。属**可用但非强保证**（已证实：代码路径；未做断网注入，故"失败概率"未闭合）。

---

## 2. latch 语义真伪（file:line）+ 真缺陷 vs accepted

**latch 锁的是 launcher spawn，不是 ward（已证实）：**
- `hsg`：`EurekaAuxServices.ts:150` 声明；`:260 if (hsg !== null) return`（早退）；`:265`（attach 置值）；`:288`（spawn 置值）。
- `cui`：`:151` 声明；`:296 if (cui !== null) return`；`:331`（spawn 置值）。
- 唯一清空：`dispose()` `:390-394`（will-quit 调用，见 `index.ts:883`）；另有 `ensure` 的 `inFlight` 去重 `:375-383`（仅并发去重，finally 置 null，不是 latch）。
- `spawnFn` 用 `stdio:'ignore'`（`:197`），且不等待 readiness（`wait_ready_s` 未用）→ 守护是否 `already_running`(exit 3)/import 崩都**不可见**；spawn 即置 latch。

**证明：一旦置非 null，后续 ensure 永不重试（已证实）。** 只有 `dispose()`（cherry 进程退出）才复位。

**真缺陷 vs 依赖守护自愈的既有 accepted 语义 —— 判真缺陷（相对设计意图）：**
- 守护**不会自愈**以下两态：① `kernel_dead` 后守护直接退出（`u0_aux_guardian.py:841-851`、run 循环 `:1090-1101`）；② `restart_exhausted` 后守护继续跟随核但**永不 spawn ward**（`:958-968`）。
- 因此"CUI 挂了等守护自愈"对上述两态不成立；而 cherry latch 无任何失效检测 → 长寿命 cherry 进程内，kernel 重启/守护退出后 **engage 反复 no-op，CUI 永久缺失直到 cherry 重启**。
- 设计意图（委派契约）明确"engage 拉起必须可靠、失效后可重试"；现实现违反。变更档 `20261204_...HSG与崔判官启动.md` 只承诺"幂等 ensure 不重复 spawn / 失败 WARN / dispose 只杀 owned"，**未承诺失败后重试**，故该缺口既非明文 accepted，也是真缺陷。

---

## 3. 守护对核的依赖 / 自杀 / 耗尽（file:line + 日志时序）

代码：
- 核探测：`poll_once` `:796-832`；`miss_threshold` 由 `guardian_config.aux_thresholds` 给（hsg/cui 均 **3**，`guardian_config.py:108/117`）；连续 3 次失败 → `_kernel_dead()` `:823-830`。
- `_kernel_dead` `:841-851`：state=kernel_dead、stopping=True、终止 ward、落 kernel_dead 事件、`_write_guard_record`，随后 run 循环退出、`_shutdown` `:1103-1116` 删 guard record + 释放锁。
- 重启预算：`max_restarts_per_window=5`、`restart_window_s=3600`、`stable_reset_s=60`（`guardian_config.py:110-115`）；耗尽 `_restart_path` `:958-968` → `_exhaust` `:732-740`（state=exhausted，不再 spawn，但进程**继续**跟随核）。
- 健康阈值：CUI `ward_alive_extra_fn=_health`（f1_status 新鲜度 `status_stale_s=60`，`u0_cui_standalone.py:311-312/274`），HSG `/api/summary`（`u0_hsg_standalone.py:79-92`）。

日志时序（`test_reports/cui_standalone_events.log`，已证实）：
- 12:03:09 ward_started(21068) → 12:03:47 ward_exited rc=0(crashed) → …逐次重启 1..5（12:03:57/12:04:54/12:05:34/12:06:10/12:06:45）→ 12:07:26 **restart_exhausted**（restart_total=5，window 3600s）。
- 12:48:46 → 12:49:04 kernel_probe_fail miss=1,2,3 → 12:49:04 **kernel_dead**(wardPid=null) → 12:49:04 **stopping**（守护退出）。
- 判定：engage 时若核未稳/随后核重启，守护会 `kernel_dead` 自杀且不再回来；且 CUI 因自身反复退出在 ~4 分钟内耗尽 5 次预算 —— **CUI 起不来的直接机制（已证实）**。

---

## 4. HSG 能重起 / CUI 不能的差异（已证实 + 一处未闭合）

**根因 A（ward 稳定性不对称，已证实）：** HSG ward=`serve.py` 稳定 HTTP 服务，不因读超时退出；CUI ward=`u0_cui_producer` 是 SSE 长连消费，**每次因读超时退出 rc=0**（见 §6），~28s/次 → 迅速耗尽 5 次预算 → `restart_exhausted`。这是 CUI 独有的脆弱点。

**根因 B（12:54 的实际重起来源 = 部分手动 relaunch，已证实）：**
- `test_reports/logs/` 下：`relaunch_kernel_launcher.log`(12:54:21)、`relaunch_hsg.log`(12:54:26，0 字节)；**无 relaunch_cui.*`。
- `kernel_birth` 12:54:22 → HSG guardian 21556 started≈12:54:27 → HSG ward 22848 12:54:31。
- 佐证：12:54 前后 `EurekaAgent app.2026-12-08.log` 中 **无 `EurekaAuxServices` 的 "HSG/CUI 守护 launcher 已 spawn" 行**（该行只在 12:03:08 出现：HSG pid=23036、CUI pid=18420）。故 12:54 的 HSG 重起**不是** cherry engage 触发，而是部分 relaunch 只补了 kernel+HSG、漏了 CUI。
- 正常 dev bring-up 会**两者都拉**（`start_dev.py:3911-3993 ensure_hsg_standalone` / `:6442-6485 ensure_cui_standalone`，日志样例 11:07:18 / 11:08:00 均 `already_running` attach）——说明 start_dev 是 CUI 的合法恢复入口，只是本次 12:54 未走到 CUI。

**未闭合（当前不可判定）：** 12:03 HSG guardian（pid 23036）在 12:48-12:49 核重启时的确切死亡方式——HSG events 在 12:03:13 与 12:54:31 之间**无 kernel_dead**行（不像 CUI 有），疑似被外部 cleanup/停止而非日志化自退。不影响"HSG 由部分 relaunch 重起"的结论。

---

## 5. 重试/幂等/单实例锁冲突风险（已证实）

- 守护单实例 = 跨进程锁 `CrossProcessLock(paths.lock)`（`u0_aux_guardian.py:627-640`，`kernel_guardian.py:386-389`）；已有活守护持锁 → 新启动 `acquire_runtime_lock` false → `already_running` emit、`run()` 返回 **3**（`:1074-1077`）。
- 二次入口检查：`launch_detached` 先读 guard record（pid alive + `looks_like_guard`）→ `already_running`（`:1180-1189`）；并用 `launch_lock` 串行化并发启动（`:1191-1201`）。
- **结论：清 latch 重 spawn 是安全的（幂等，不会双启）**——重复拉起会被守护自身跨进程锁 + guard record 判为 `already_running` 秒退；guardian 已死时 `launch_detached` 会清陈旧 record 后重起。
- **唯一隐患**：`EurekaAuxServices.spawnFn` `stdio:'ignore'` + 不等待 readiness，看不到秒退/崩溃；若重试逻辑只看"我 spawn 了 pid=成功"会误判（需以 guard record/liveness 判活，而非 spawn 返回）。此点为修复设计必须规避（非阻断）。

---

## 6. 生产者级根因（CUI 反复退出 rc=0 的代码级证据，已证实）

- `u0_cui_producer.py:103-112 _SseClient.readline()` 用 `self._response.readline()`（http.client.HTTPResponse 的缓冲 reader 包 socket）。
- socket 设了 timeout（`:98-101 set_timeout`）。缓冲 reader 超时抛 **`OSError("cannot read from timed out object")`**（非 `socket.timeout`）。
- 调用方 `:446-452` live 循环仅捕 `(socket.timeout, TimeoutError)` → **捕不到该 OSError** → 冒泡到外层 `:474-476 except (OSError, ValueError)` → `exit_reason="transport_error:OSError"` → 退出主循环、producer 正常返回（rc 0）。
- 实证吻合：`data/cui/cui_producer_report.json` `exit_reason:"transport_error:OSError"`、`counters.error:"OSError: cannot read from timed out object"`、`elapsed_s≈28.5`、`http_status:200`（确已连通收帧）。
- 即：**任何超过 socket timeout 的静默读会使 CUI producer 直接退出**，`idle_limit` 分支（:448-452）形同虚设。这是"CUI 起不来"的生产者级真因。

---

## 7. 根因判定汇总

| 结论 | 判定 |
|---|---|
| CUI producer 因读超时被当 `transport_error` 退出 rc=0（`:103-112`/`:446-452`/`:474-476`） | **已证实** |
| CUI 5 次重启预算 ~4 分钟耗尽 → `restart_exhausted` 后 ~1h 内不再 spawn | **已证实** |
| 守护 `kernel_dead` 自杀退出、不自愈 | **已证实** |
| cherry latch 置值后 engage 永不重试，仅 dispose 复位（违反"失效后可重试"意图） | **已证实（真缺陷）** |
| 12:54 HSG 重起来自部分手动 relaunch（有 relaunch_hsg 无 relaunch_cui），非 engage | **已证实** |
| HSG(稳定HTTP) vs CUI(脆弱SSE) 的 ward 稳定性不对称 | **已证实** |
| 12:03 HSG guardian 在 12:49 核重启时的确切死亡方式 | **当前不可判定**（events 无 kernel_dead 行） |
| 清 latch 重 spawn 是否双启 | **已证实不会**（守护跨进程锁/guard record 幂等） |

---

## 8. 最小修复落点建议（不实施）

1. **生产者根修（最高优先，止 CUI 反复退出）：** `u0_cui_producer.py:103-112 readline()` 把缓冲 reader 抛出的 `OSError`（str 含 "timed out"）归一化为 `socket.timeout` 后再向上抛；或在 `:448` 的 except 增加对该特定 OSError 的处理（按读超时→检查 `idle_limit`→`continue`），并保留真正的连接类 OSError 走 transport_error 退出。避免误吞真实断连（区分 try again / connection reset）。
2. **守护预算/耗尽恢复：** 视修复 1 后评估；如需兜底，`guardian_config.py:110-120` 调 `max_restarts_per_window`/`restart_window_s`，或对 `exhausted` 增加"稳定后重置窗口"（`_restart_path:958-968`）。
3. **cherry latch 失效可重试（对齐设计意图）：** `EurekaAuxServices.ts:260/296` 将 `if (hsg!==null) return` 改为**存活门控**——latch 非空时查守护/ward 存活（HSG：guard record 或 `/api/summary`；CUI：guard record pid + `f1_status` 新鲜度），失效则清 latch 重 spawn；可幂等重入（守护锁保证不双启）。或把 `ensure` 在每次 engage 都做一次 liveness 修正。
4. **engage 触发可靠性：** 解耦 `ensureEurekaAux` 与 `probeFirstPrompt().accepted`（`index.ts:702`），至少在 `finalize/activation` 成功后也做一次带存活门控的 ensure；并覆盖 `flags.prewarm=false`（`index.ts:669`）时 engage 的 aux 拉起路径。
5. **spawn 可见性（诊断）：** `EurekaAuxServices.ts:197 stdio:'ignore'` 改为捕获到日志/或传 `--wait-ready`，使 `already_running`(exit 3)/崩溃可见，避免"spawn 即成功"的假绿。

---

## 9. 未闭合项

1. 12:03 HSG guardian 在 12:49 核重启时的死亡方式无日志证据（当前不可判定）。
2. engage→aux 失败的实际发生概率（未做断网/时序注入；仅代码路径分析）。
3. `resolveBridgeBaseUrl()`（portSpectrum）在桥抖动时的返回稳定性未实测。
4. CUI SSE 读超时是否另有 `step_limit`/`idle_limit` 参数放大因素未逐参数复算（report 已给 ~28.5s，未展开到参数级）。
5. 未拉起子节点（本次只读、单叶内联完成，无 task_id 台账）。

---

# R3 修复与红先证（A3 续接 · 实施）

- 本批范围：A3（`EurekaAuxServices.ts` latch → liveness-gated 幂等重 ensure）+ 其 vitest 红先证。
- 变更档：`.trae/documents/20261208_模块0_HSG与CUI启动修复.md` §2.2（按口径实施，未改该档）。
- 授权：人类本轮显式授权「清 latch + 幂等重 ensure（避免与守护单实例锁冲突）」。
- 未触碰：`index.ts`（engage 触发链，设计面不动）、`u0_cui_producer.py`（A2 另一叶）、public/、rules、AGENTS、current-note、共享 kernel/bridge/HSG/CUI 进程。

## R3.1 变更文件 + diff 摘要

文件：`cherry-studio-v1.9/src/main/services/EurekaAuxServices.ts`
- `ensureHsg`（:262-296）：**删除 `if (hsg !== null) return`（原 :260）**；每次先 `summaryHealthy('/api/summary')`：健康→attach 不 spawn；不健康→spawn 守护 launcher。保留 moduleDir 存在检查、spawn 参数形态、WARN-not-throw。
- `ensureCui`（:298+）：**删除 `if (cui !== null) return`（原 :296）**；每次 spawn 守护 launcher（幂等，靠守护 already_running 秒退）。
- `dispose`（:390 附近）：仍 no-kill，仅清句柄；新增 `hadHsg/hadCui` 读数入日志（避免闭包变量 write-only）。
- 文件头语义注释（:14-20 附近）：更新为「liveness-gated 幂等重 ensure」说明（2026-12-08 授权）。
- 保留不变：`inFlight` 并发去重（:375-383）、madoka 门控、`resolveSpec`、`dispose` no-kill、参数既有形态、`stdio:'ignore'`。

文件：`cherry-studio-v1.9/src/main/services/__tests__/EurekaAuxServices.test.ts`
- 改写原 `it('幂等：二次 ensure 不重复 spawn launcher')`（原 :209-216）→ 新语义双断言用例。
- 新增 `it('HSG /api/summary 503 → 二次 ensure 重 spawn HSG（liveness 重试通路）')`。
- describe 标题 `键/幂等` → `键/liveness 幂等`。

## R3.2 RED 证据（改代码前，当前未改 service 下跑新语义）

命令（node 经 Python subprocess 调 node.exe）：
`python -c "import subprocess;r=subprocess.run([node.exe, node_modules/vitest/vitest.mjs, 'run','--project','main','src/main/services/__tests__/EurekaAuxServices.test.ts'],cwd=cherry-studio-v1.9);print('VITEST_RC=',r.returncode)"`

失败关键输出：
```
main  src/main/services/__tests__/EurekaAuxServices.test.ts (11 tests | 2 failed) 23ms
 × liveness 幂等：HSG 健康 → 二次 ensure 不重 spawn HSG；CUI launcher 每次 ensure 都调用
   → expected 1 to be 2  (cuiCount 仅 1：latch 使二次 ensure no-op)
 × HSG /api/summary 503（不健康）→ 二次 ensure 重 spawn HSG 守护（liveness 重试通路）
   → expected 1 to be 2  (hsgCount 仅 1：latch 使二次 ensure no-op)
Tests 2 failed | 9 passed (11)
VITEST_RC= 1
```
=> RED 成立：新语义在旧代码下失败，且失败原因精确为 latch 二次 ensure no-op。

## R3.3 GREEN 证据（修复后，全文件）

同一命令，关键输出：
```
main  src/main/services/__tests__/EurekaAuxServices.test.ts (11 tests) 14ms
Test Files  1 passed (1)
     Tests  11 passed (11)
VITEST_RC= 0
```
=> GREEN：改写 + 新增用例 + 既有 8 条全部通过（本文件全套 11/11），无回归。

## R3.4 触发的既有契约测试语义变更（授权依据）
- 变更用例：`EurekaAuxServices.test.ts:209-216`「幂等：二次 ensure 不重复 spawn launcher」。
- 原语义：二次 ensure 不重复 spawn 任何 launcher（依赖闭包 latch）。
- 新语义：HSG 健康→二次不重 spawn HSG（探活 attach）；CUI launcher 每次 ensure 都调用（幂等，守护 already_running 秒退）。
- 为何：旧 latch 是 A3 已证真缺陷（守护 kernel_dead 自退 / exhausted 后无任何重试入口）；守护并不自愈这两态。变更档 §2.2 与人类本轮显式授权「清 latch + 幂等重 ensure」为直接依据。

## R3.5 双守护安全自查
- 不再在 TS 侧做全局 latch 去重，改由守护自身单实例保证：跨进程锁 `CrossProcessLock(paths.lock)` + guard record + launch_lock（`u0_aux_guardian.py:627-640,1180-1201`）→ 重复 spawn 命中 `already_running`/exit 3 秒退（A3 只读已证实「不双启」）。
- 测试侧：默认(不健康)两次 ensure 计得 HSG=2/CUI=2 次 spawn 调用——即"每次都我 spawn 一下"，但真实守护侧幂等秒退；不会产生两份守护/ward。

## R3.6 残余 / 未闭合（三值）
| 项 | 判定 |
|---|---|
| R3「aux 在 launcher/守护失效后可重试」 | **已修（本文件 11/11 + 红先证）** |
| 共享守护「exhausted-alive」残留 bad 态（守护进程仍在但永不 spawn ward；新 launcher 命中 already_running 秒退） | **本批未覆盖（未闭合）**——属设计闸门（需 stop/restart 共享守护策略，涉及共享面），非本叶可闭合 |
| A2 producer 读超时毒化（CUI 反复退出真因） | 不在本叶（另一叶）——未闭合 |
| 真实 live engage 端到端（实拉 HSG/CUI 守护） | **未做（BLOCKED）**——需协调重启共享面，本叶禁止 |
| main 项目全量 / 其它 main 服务用例回归 | 未做（仅本文件全套；窗口/RSS 纪律）——未闭合 |

## R3.7 task_id 台账
- 本叶 = 续接 id `ses_dabf7c56bffeNOa5bzA322qXMA`（A3 同一子会话延续，无新建）。
- 未拉起子节点（单叶内联实施；无子 task_id）。

## R3.8 判定
R3「aux 在 launcher/守护失效后可重试」：**PASS（限本文件红先证 + 全绿）**；共享守护 exhausted-alive 复位与真实 live 端到端 **未闭合**（闸门/BLOCKED）。**不越级宣称整体闭合。**
