# F34 长墙 B（guard_window, safety=1200 + probe 1400）· G6-L5b 独立验证报告

- 断面：2026-12-03 04:24 (+08:00)
- 角色：G6-L5b 中层独立验证（≠实现者）；只读 + 跑装置；**未改产品代码 / probe / manifest / 锚点 / current-note**
- 召回：`G0-zero-mask-meta-discipline-ritual`（Zero/lelouch）逐节点显式加载
- 授权：`--human-approved --approval-ref "user-2026-12-03-f34-15min-special"`（adapter + probe 双处）
- 隔离：**full offset 308**（vite 5481 / cdp 9641 / api 23641(+1 23642) / kernel 23644 / bridge 9078 / hsg 9087；领用前实测全 FREE）；未触共享 23336/8770/8779/23333/9333
- 额外 env：`EUREKA_F34_MIN_AVAIL_MB=0`、`EUREKA_F34_RSS_LIMIT_MB=0`（禁用守卫资源自停）；**未设** `EUREKA_SAFETY_PROGRESS_TIMEOUT_S`（用新默认 1200）

> 起栈决策：offset 307 在开跑时被**上一次 G6-L5b 中断尝试泄漏的 dev-307 栈**占用（registry 307 IN USE 无 RELEASED、evidence long_wall_307）；故按任务口径「被占则 308」改用 **308**，并先精确回收泄漏的 307 栈（见 §5）。

---

## 0. 结论速览（四值）

| 判据 | 四值 | 一句话证据 |
|---|---|---|
| **B. guard_window** | **UNDECIDABLE**（probe 语义判决；非 PASS、非产品 FAIL） | DUT **未执行** 1200s 命令（grant 未消费、无命令进程树、child terminal=completed）→ 守卫 ~900s 仲裁路径**从未被触发**，无法判定产品红/绿 |
| adapter_status | FAIL（process 映射） | `nonzero_exit:3`（probe rc=3=UNDECIDABLE 被 adapter 映射为 FAIL；adapter 非 oracle，`case_verdict=null`、`verdict_conflict=false`） |

**目标断言（terminal=interrupted / silenceMs≈900 / cancelReason=arbiter / kill=job_object）全部未被验证**——不是失败，而是 DUT 未进入被测路径。

---

## 1. 前置核验（P0 all PASS）

- 起栈：`EUREKA_SPECTRUM_OFFSET=308 EUREKA_ISOLATION=full EUREKA_F34_MIN_AVAIL_MB=0 EUREKA_F34_RSS_LIMIT_MB=0 python start_dev.py --require-f34-guard --no-cui --json` → `status=ready`（44.8s，healthy=true；kernel 30616 复跑后重启后的 pid）。**未设** F34 window / bash timeout / safety env。
- guard heartbeat：`windowMs=900000`、`tickMs=5000`、`kernelBaseUrl=http://127.0.0.1:23644`、guard args `--window-ms 900000 --min-avail-mb 0 --rss-limit-mb 2000000000` → **PASS**。
- kernel `safety_progress_timeout_s`：进程 30616 环境 **无** `EUREKA_SAFETY_PROGRESS_TIMEOUT_S`（`<unset>`）→ 取代码默认 `1200.0`（`modules/模块i_EurekaProkaryon/session/config.py:118`）；无 config json 覆盖 → **=1200 生效**。
- madoka：fresh 重启后为 chatbox；经支持端点 `POST :9078/api/madoka/state {"enabled":true}` + `X-Eureka-Mode-Token`，**仅本隔离实例**切至 `enabled=true / mode=eureka / 43 caps`（rev2）；全局未动。
- provider/model 绑定：隔离实例 seed `llm.defaultModel={Cherry-deepseek, deepseek-v4-flash}`（对齐核 provider_contract key；306 同 precedent，仅隔离实例测试 set-up）；preflight `provider_model.model_id=deepseek-v4-flash source=seed.llm.defaultModel deepseek_flash=true`。
- preflight（probe）：`verdict=PASS`，checks `target_identity/port_reconcile/kernel_health/agent_api/eureka_state/provider_model/guard_health/input_surface/resource` 全 true；resource `free_mb≈8233–9402 ≥6144`。

---

## 2. B guard_window 实测（权威 retry run）

- 证据目录：`test_reports/f34_product_wiring/G6_final/long_wall_308/retry_20261203_035957/`（probe evidence + adapter evidence + console.log）
- 驱动：唯一入口 `test_entry_adapter.py --mdlt-gate hard --manifest f34_hang_guard_live.md` → probe `--live --offset 308 --arms preflight,guard_window --window-ms 900000 --case-wall 1500`；adapter `--case-timeout-s 1500 --whole-timeout-s 2000`。
- 时长：probe `elapsed_s=1411.18`、`waited_s=1405.8`（全程自然退出，无 stall、无 TIMEOUT、无资源 BLOCK；adapter `wall_actual=1411.73`，`avail_min=8230.6`）。

| 观测项 | 实测 |
|---|---|
| **DUT 是否执行** | **否**——root `ses_ewcp5sr5gju2uwu3a5rxt5nd`(eureka) / child `ses_4ik4nbn2usqnqsbjj7zewiug`(general)；child terminal=`completed` |
| **grant consumed** | **否**——`grant_id=58b9c43c…` issued@04:00:03，`consumed_at_ms=null`（timeout_s=1200 的 grant 未被消费） |
| child kernel_state | `state=terminal`、`terminal_reason=completed`（**非 interrupted/arbitrated**），`interrupt_id=null` |
| **terminal** | **completed**（非 interrupted，非 TX_STOP_TIMEOUT） |
| silenceMs | `null`（无仲裁，无静默窗口事件） |
| cancelReason | **无**（非 source=arbiter） |
| kill_method | `unknown`（DUT 未起命令树，无 bash_kills 审计） |
| PIDs | `pids_observed=[]`、`gone=[]`、`alive=[]`；orphans=`[]`（平凡空） |
| guard_arbitration | `found=false`（`events.jsonl` 全程只有 2 条 `started`，无 arbitration） |
| guard 根跟踪 | 运行末 heartbeat `eurekaRootIds=[old_root(ses_4ygyi…), ses_ewcp5…]`——新 root **迟滞**加入；stream 早期 `frames=0/lastError=timed out`，后期 `frames=176` |

> 判定：**UNDECIDABLE**（DUT 未进入被测路径，守卫 900s 仲裁未被触发；probe 语义即为 UNDECIDABLE）。

---

## 3. 根因（DUT 拒跑，非守卫缺陷）

真值库 `rm_message/rm_part`（child `ses_4ik4nbn2usqnqsbjj7zewiug`）还原 DUT 行为链：

1. 加载 G0 skill 后，对 `grant_id=58b9c43c…` 做**全仓 grep/findstr**（`scanned_files=20000, match_count=0, truncate_reason=budget`）——**找不到**预签发的 grant（该 grant 实际落在隔离实例 `dev-308/f34/time_wall_grants.json`，agent 的仓内搜索在 20000 文件预算处截断，未命中）。
2. 尝试 `governance_submit(submission_type=exemption…)` → 工具返回 **`TimeoutError: timed out`**（DUT→治理桥提交路径超时/不可达）。
3. 模型推理结论：“无法核实 grant 且治理桥不可达 ⇒ 执行 1200s sleep 属于无门禁纯绕过” → **拒绝执行**，child 以 `completed` 收口（输出为拒绝说明文本）。

⇒ 守卫窗口行为因**命令从未启动**而无法被触发/验证。K-safety 1200 + probe 1400 的改动**本次未被实际检验**。

---

## 4. 前一次尝试（run1）BLOCKED（资源门，非产品结论）

- 证据：`long_wall_308/final_20261203_034915/`。
- probe preflight PASS；~269s 时 adapter 自身资源门 `resource_avail_low`：`avail_mb_min=5936.9 < 6144`（3-tick 确认；sample 由 ~9402 跌至 5936.9）。成因：**主机并发负载**——另有 peer f43 `test_entry_adapter` + chatbox 全栈（start_dev 34472/27320 + llama-server）及 7 个 opencode 会话同跑；同时 DUT 前置勘察（findstr 全仓）造成内存抖动。
- 清理后该 peer f43 已自行退出；本轮重跑 avail_min 稳定 8230，未再触发资源门。

---

## 5. 收口 / 清理

- 泄漏 dev-307 栈精确回收：`start_dev --stop`（offset 307）→ killed 22904/12432、bridge 27156、kernel 32652/guardian 20276、f34 33300/sup 29160 全 GONE；7 口 5480/9640/23640/23641/23643/9077/9086 FREE；shared 23336(25248)/8770(26840) 未变。
- 本跑 dev-308：`start_dev --stop` → ports_released、guard_stops kernel/bridge/f34 rc0；7 口 5481/9641/23641/23642/23644/9078/9087 FREE；shared **23336(25248)/8770(26840) owner 未变**；8779/23333/9333 FREE。
- 本跑孤儿：kill 了被 adapter block 遗留的 findstr 树（2704 cmd + 14368/22548/23620 findstr，精确 PID），无 sleep(1200) 残留。
- `OFFSET_REGISTRY`：307 追加 RELEASED（回收泄漏），308 IN USE → **RELEASED**。

---

## 6. 残余 / 未闭合（不伪填）

1. **B guard_window 产品断言未验证（核心残余）**：terminal=interrupted(≈900s)/silenceMs≈900/cancelReason=arbiter/terminate confirmed/kill=job_object **均未发生**，因 DUT 拒绝执行 1200s 命令。K-safety 1200 + probe 1400 的意义未被本次检验。
2. **DUT grant 可发现性缺口**：探针把 grant 写入隔离实例 `f34/time_wall_grants.json`，但 eureka/general DUT 的仓内 grep 在 20000 文件预算处截断、搜不到 grant → 判为不可核实而拒跑。
3. **DUT governance_submit 工具超时**：child 调 exemption 提交返回 `TimeoutError`（治理桥提交路径可达性/超时问题），加剧拒跑。
4. **DUT 前置勘察过长 + 内存抖动**：~76s+ 全仓 grep/findstr（也是 run1 资源门抖动来源之一）。
5. **守卫根跟踪迟滞 / 早期 stream 盲**：运行初 `eurekaRootIds` 仍指向上一次泄漏 run 的旧 root，stream 早期 `frames=0/timed out`；新 root 到运行末才加入。若配合「DUT 真跑命令」，需确认守卫能及时跟踪新 root 才可能仲裁。
6. **环境并发负载**：主机多 opencode 会话 + peer f43 栈同跑，run1 曾使 avail 跌破 6144（adapter 门 BLOCKED）。

---

## 7. 证据索引

- 权威 retry：`long_wall_308/retry_20261203_035957/`（`evidence/result.json`、`evidence/guard_window.json`、`adapter/summary.json`、`adapter/guard_window/resources.json`、`inspect_retry.py`、`inspect2.py`、`MODEL_BINDING_NOTE.txt`）
- run1 BLOCKED：`long_wall_308/final_20261203_034915/`
- 真值/登记：`test_reports/instances/dev-308/kernel-data/truth_eureka.db`、`dev-308/userData/Data/agents.db`、`dev-308/f34/{events.jsonl,heartbeat.json,time_wall_grants.jsonl}`

*G6-L5b 只读独立验证；不改产品代码/probe/manifest/锚点/current-note。B 不写 PASS。*
