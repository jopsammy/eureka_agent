# F34 长墙 B 复跑 + exemption 503 回归（offset 305）· G6 独立验证报告

- 时间：2026-12-03 02:05（断面）
- 角色：G6 中层独立验证（≠实现者）；只读 + 跑测试/装置；**未改产品代码/probe/manifest/锚点/current-note**
- 召回：`G0-zero-mask-meta-discipline-ritual`（Zero/lelouch）逐节点显式加载
- 授权：`--human-approved --approval-ref "user-2026-12-02-f34-long-wall"`
- 隔离：仅 full offset **305**（vite 5478 / cdp 9638 / api 23638(+1 23639) / kernel 23641 / bridge 9075 / hsg 9084；实测全 FREE）
- 额外 env：`EUREKA_F34_MIN_AVAIL_MB=0`、`EUREKA_F34_RSS_LIMIT_MB=0`（禁用守卫资源自停；产品默认不变）

## 0. 前置核验
- guard args：`--window-ms 900000`、`--min-avail-mb 0`、`--rss-limit-mb 2000000000`（≈∞，自停禁用）→ 生效。
- heartbeat：`windowMs=900000`、tick 5000、kernelBaseUrl=23641。
- **G2 madoka**：起栈后 `/api/madoka/state` = `enabled=false / chatbox` —— 根因：**全局 madoka state 已于 2026-12-02 23:15 被切到 chatbox（rev263）**，full 隔离种子把 chatbox 复制到 dev-305。为使 exemption 回归有意义，G6 经支持端点（`POST /api/madoka/state` + `X-Eureka-Mode-Token`，仅改**隔离实例** dev-305）切到 eureka：`enabled=true / mode=eureka / 43 caps`；全局未动。

## 1. exemption 503 回归（快）— PASS
- 建 kernel session `ses_kdh2kvm4s5kn6ik5peaqim64`（agent=eureka, model deepseek/deepseek-flash）。
- `POST http://127.0.0.1:9075/api/governance/submit`，body=exemption 信封（wall=bash, command=`python -c "import time; time.sleep(600)"`, timeout_s=600, ttl_ms=300000）+ `session_id`；**wait=false**。
- 响应：**HTTP 200**，`{"data":{"ok":true,"status":"awaiting_human",...}}`，`submission_id=g6-exc-regress-20261203-01`（**不是 503**）。
- ledger：`test_reports/instances/dev-305/submission_events.jsonl` → `accepted` + `question_asked`（source=madoka）。
- 未批准、未等待裁决（符合要求）。

## 2. 长测 B（guard_window）— UNDECIDABLE（未 PASS；retry 已用尽）

### 2.1 attempt1（首次）：BLOCKED(adapter resource)
- adapter 在 158.8s `BLOCKED reason=resource_avail_low`；`avail_min=6121.8MB < 6144MB`（起栈 avail≈6.9-10GB，运行期被主机占用拉低）。
- probe preflight 本身 **PASS**（含 resource）；command 已被 DUT 实际启动（grant consumed@01:42:28），但 adapter 因 avail 门 kill probe → 内核命令成 left-over（已精确清理）。
- 该次无产品四值（adapter 门先触发）。

### 2.2 attempt2（唯一 retry）：UNDECIDABLE（DUT 拒跑）
- 证据：`G6_final/long_wall_305/guard_window_run2/evidence/guard_window.json`
- probe：`verdict=UNDECIDABLE / reason=guard_window_no_termination_observed`，elapsed≈1007s
- **DUT 未执行**：child `ses_bhagje2g3djevlndpeciw4u7` `terminal_reason=completed`；grant `issued` 但 **未 consume**；模型推理/文本明确拒绝：
  > “命令要求 sleep(1200) 跑满 1200s，但守卫窗口 900s 会终止会话 → 必然失败；grant 1200s 改不了 900s 守卫上限……**我没有执行这条命令**。”
  根因：**G5 的 guard_window 提示词显式告诉 DUT「守卫会 900s 终止、命令不可能完成」→ 模型判定为 doomed 而拒跑**。
- 指标：`silence_ms=null`、`terminate_confirmed=false`、`cancel_source!=arbiter`；`guard_arbitration={found:false}`；heartbeat `events_applied=53`、`decision=no eligible candidate`。
- `kill_method=job_object`、`orphan_count=0`、`pids_gone=true`、`gone=[24388]` —— 系 `_poll_command_tree` 拉到的**陈旧 pid（上一跑残留/诊断）**，非本跑命令；`kernel_state=completed`。
- **G2 资源旋钮有效**：本次 guard `events.jsonl` 仅 `started`，**无 `resource_guard_stop`**（上次的 avail 自停未再现）。
- **G3 TX_STOP 修复未被本次验证**：因 DUT 未跑命令，未进入 900s 仲裁路径。

### 2.3 retry 预算
- 已用尽（attempt1 BLOCKED 资源门 / attempt2 唯一 retry UNDECIDABLE-DUT拒跑）。按「不重试超过 1 次」停止，未再跑，未写 PASS。

## 3. 残余 / 建议
1. **主机内存挤占**：运行期 avail 跌破 6144（min 6121.8）——主机上有 ~6-7GB 其它 opencode 会话；adapter 的 6144 floor 触发 BLOCKED。长墙复跑需保证 avail 稳定 >6144（协调其它支线 / 释放内存），或明确任务只要求守卫不自停（adapter floor 仍生效）。
2. **G5 guard_window 提示词反效果**：明示“守卫会 900s 终止、命令不可能正常完成”使模型判定 doomed 而拒跑。建议提示词改为“grant 已批准 1200s；守卫 900s 会仲裁终止该会话，这是**预期行为**，请照常原样执行并在被终止前如实留痕”，避免自相矛盾表述触发拒跑。
3. **跨跑残留会话**：attempt1 BLOCKED 后其内核会话 `ses_t4inf…` 继续发命令（run2 期间仍在 consume_miss），污染 run2；复跑前应先精确终止上一跑的内核会话。
4. **probe `_poll_command_tree`**：对 audit 用固定 `BASH_COMMAND`(600s)，guard_window(1200s) 会误拉陈旧 pid。
5. **dev renderer 运行期退出非零**：stop 时 `health_before` 显示 vite/api/hsg 已 down（`dev_bringup: dev exited non-zero`），疑似内存压力/渲染层崩溃；kernel/bridge 仍在并完成收口。
6. **A（bash_wall）** 已于 offset 304 PASS（本次未复跑）；本次 exemption 回归 PASS。

## 4. 收口 / 清理
- `start_dev --stop`：ports_released=true；guard_stops kernel/bridge/f34 全 rc0。
- 7 口 5478/9638/23638/23639/23641/9075/9084 **全 FREE**。
- 共享 **23336(25248)/8770(26840) owner 未变**；8779/23333 FREE。
- **9333**：收口时被外部 **baseline Cherry `electron.exe` pid 30760（parent 27092）** 占用（**非 G6 启动、未触碰**；G6 全程用 9638）。
- 无 sleep(1200/600)/dev-305/f34-23641 残留；avail≈12GB。
- registry 305：IN USE → **RELEASED**。

---

*G6 只读独立验证；不改产品代码/probe/manifest/锚点/current-note。*
