# F34 长墙实机 A/B 复跑（G5 prompts + G2 madoka）· G6 独立验证报告

- 时间：2026-12-03 01:28（断面）
- 角色：G6 中层独立验证（≠实现者）；只读 + 跑测试/装置；**未改产品代码/probe/manifest/锚点/current-note**
- 召回：`G0-zero-mask-meta-discipline-ritual`（Zero/lelouch）逐节点显式加载
- 授权：`--human-approved --approval-ref "user-2026-12-02-f34-long-wall"`（adapter + probe 双处）
- 隔离：仅 full offset **304**（vite 5477 / cdp 9637 / api 23637(+1 23638) / kernel 23640 / bridge 9074 / hsg 9083；实测全 FREE）
- 契约：`governance_submission.schema.json` sha256 = `FED12DD3FFC3141BF9FCCEC7005DFFD7242979010DA3D777B10F49433145BB17`（匹配）

## 0. 前置核验（PASS）
- 起栈：offset 304 / full / 未设 F34 window（默认 900000）/ 未设 bash timeout（默认 300）；`start_dev --require-f34-guard --no-cui --json` → ready。
- guard heartbeat：`windowMs=900000`、`tickMs=5000`、`kernelBaseUrl=http://127.0.0.1:23640`、bridge=dev-304 → **PASS**。
- G2 madoka：`GET :9074/api/madoka/state` → `enabled=true / mode=eureka / capabilities 43/43`；`healthz.governance.status=ok, degraded=false` → **治理 gate 已开**（与上次 503 不同）。
- bash 默认墙：`DEFAULT_BASH_TIMEOUT_S=300`、`EUREKA_BASH_TIMEOUT_S` 未设。

## 1. 结论（四值）

| 长测 | 四值 | 摘要 |
|---|---|---|
| **A. bash_wall** | **PASS** | DUT 实跑 600s 命令；`elapsed≈307s` 触发 `bash_timeout`；`job_object`/`tree_kill`；pids gone；orphans=[]；守卫未仲裁。 |
| **B. guard_window** | **UNDECIDABLE（probe；非 PASS，遇 TX_STOP_TIMEOUT）** | DUT 实跑 1200s（grant 已消费）；~904s 后终止，但核终态 = **`TX_STOP_TIMEOUT`/failed**（`interrupt_id=null`），非 `arbitrated`；守卫无仲裁事件；`orphan_count=25`（枚举到整栈 live pid，非命令真孤儿）；运行中守卫因 `avail 6015MB<6144MB` 自停一次后重启。 |

---

## 2. 长测 A（bash_wall）— PASS

- 证据：`G6_final/long_wall_304/bash_wall/evidence/bash_wall.json`
- `verdict=PASS / reason=bash_wall_fired_default_300s`
- `elapsed_s=307.3`；`checks`: bash_timeout=true / kill_method_job_object=true / tree_kill=true / pids_gone=true / orphans_zero=true / **guard_not_arbitrated=true**
- `kill_method=job_object`、`tree_kill=true`、`orphan_count=0`、`pids=[16348,23556,36600]` 全 GONE、`orphans=[]`
- audit `session_id=ses_fogsqxpn2fagasxlqpa5anhv`（= 本跑 probe child，**无跨会话污染**）
- `guard_arbitration={found:false}`（守卫未仲裁，符合“bash 300s 先于守卫 900s”）
- DUT 是否执行：**是**（tool_result 含 `bash_timeout`；audit 命中本会话）
- adapter：`rc=0`，wall 308.44s

## 3. 长测 B（guard_window）— UNDECIDABLE（TX_STOP_TIMEOUT）

- 证据：`G6_final/long_wall_304/guard_window/evidence/guard_window.json`
- probe：`verdict=UNDECIDABLE / reason=guard_window_no_termination_observed`，elapsed≈1001s
- DUT 是否执行：**是** — `time_wall_grants.jsonl`：`issued@01:08:26` → **`consumed@01:08:32`**（`consumed_by=consumer`, timeout 1200s）；child `ses_k4jfjp64v2gokhya7qk34gs4` tool_call `bash python -c "import time; time.sleep(1200)"`
- 终止时刻：`bash_kills` audit `ts=17:23:36.434Z` ≈ 命令启动后 **904s**（≈守卫 900s 窗口）
- 核终态：`session.terminal` → `cause=TX_STOP_TIMEOUT`, `reason=failed`, `error_code=TX_STOP_TIMEOUT`, **`interrupt_id=null`**（非 arbiter、非 interrupted）
- 守卫：`events.jsonl` = `started` / **`resource_guard_stop`（avail 6015MB<6144MB @01:11:14）** / `started`；`heartbeat.stats.events_applied=1`、`decision=no eligible candidate`；**无 arbitration 终止事件**
- probe 断言实测：`silence_ms=null`、`terminate_confirmed=false`、`cancel_source!=arbiter`、`orphans_zero=false`、`kill_method=job_object`
- `orphan_count=25` + audit `pids`（29 个）含 `33864(start_dev)/28888(parent)/33104(HSG)/17712(vite)/9680(api)/18908(bridge)/31140(kernel)/21168(shard)` 等**仍在世的 dev 栈 pid** ⇒ 孤儿枚举过宽（把整栈当孤儿），非命令真孤儿
- adapter：`rc=1`（probe rc=3 映射；adapter 非 oracle）

## 4. 根因 / 残余（不伪填）

1. **B 的 900s 终止未确认**：守卫在 ~900s 发起停止，但核 stop 事务超时（`TX_STOP_TIMEOUT`），未产生 `arbitrated`/`cancelReason.source=arbiter`/confirmed。属产品侧终止确认缺口（长 bash 在 900s 关卡上停止未能干净 confirm）。
2. **孤儿枚举过宽**：`bash_kills` 的 pids 枚举到整个内核后代树（含 dev 栈 live pid），`orphan_count=25` 为假阳性；栈实际未被杀（healthz 健康）。
3. **guard 资源自停**：B 期间 `avail 6015MB < 6144MB` 触发 guard `resource_guard_stop`（01:11:14），supervisor 重启；运行期跌破 avail 硬门（起栈时 11.5GB）。属资源/环境扰动，需关注长测内存曲线。
4. **守卫无 arbitration 事件**：B 路径（main_action/V2 stop）未落 `kind=arbitration` 事件，导致 probe 判“未观测终止”。
5. probe `_poll_command_tree` 对 audit 用固定 `BASH_COMMAND`(600s)，B 中误拉 A 的 600s audit pids（不改变结论，但污染 pids_observed）。
6. **A 已验证**：默认 300s bash 墙 + job_object 树杀 + orphan 0 + 守卫不仲裁，DUT 实跑（本次 G5 prompt 修复后 DUT 不再走 exemption 拒绝）。G2 madoka gate 已开。

## 5. 收口 / 清理
- `start_dev --stop --json`：`stopped`、`ports_released=true`；killed 33864/17712/33104；guard_stops kernel/bridge/f34 全 rc0。
- 7 口 5477/9637/23637/23638/23640/9074/9083 **全 FREE**。
- 共享 **23336(25248)/8770(26840) owner 未变**；8779/23333/9333 FREE。
- 无 sleep(600/1200)/dev-304/f34-23640 残留；avail≈11GB。
- registry 304：IN USE → **RELEASED**。

---

*G6 只读独立验证；不改产品代码/probe/manifest/锚点/current-note。*
