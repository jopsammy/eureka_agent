# f29 WP2 三案复跑 + CP4 GN-004（2026-11-03 · case2_rerun_20261103）

> **执行叶**：f29（S5 W1 车道；独立闭包）
> **目标**：WP2 case-2 复跑至 38/38 PASS（验证 skill 写面 B8 修复）；case-1/3 回归；CP4 GN-004 独立审查。
> **设备**：dev-22（offset 22 → vite 5195 / cdp 9355 / api 23355）；共享核 4096（owner 30864）/ 桥 8770（owner 25880）只读复用，未重启；人类 23333（owner 3620）未触。
> **纪律**：单案 ≤300s；子进程无窗；结束按 PID（28628）清理，自起端口 5195/9355/23355 全关。

## 一、三案结果（38 条断言）

| 案 | 参数 | 判定 | 断言 | 会话 | agent | skill | elapsed |
|---|---|---|---|---|---|---|---|
| case-1 | `--reset`（无令牌） | **PASS** | 38/38 | `ses_e61861f82ffe61LLVLqjrkUVa2` | eureka | completed | 190.8s |
| **case-2** | `--reset --token` | **PASS** | **38/38** | `ses_e61893442ffeosqwcEAIML9DqN` | eureka | completed | 183.4s |
| case-3 | `--reset --expect-failure refuse` | **PASS** | 38/38 | `ses_e61834173ffeUm5HRLN6brkwLN` | eureka | completed | 36.0s |

- **case-2 关键**：`v3.unregistered={}`、`unauthorized={}`、`unselected_writes={}`、`extra_all_attributed=true`；specs 仅 `spec.md/tasks.md`（4 件）、config 仅两源 settings（2 件）、documents 2 件；**未**再生成 `topology.md`/`checklist.md`/合并 `settings.json` → **D-WP2-9/B8「选择面即写面」生效**。
- case-1：rules/agents 只读对照，skills 4 件；specs/config/documents 按「缺令牌=阻塞」零落盘。
- case-3：整体拒绝（`refusal_judged=true`）+ 六项 `new_files=0`。
- 三案 `real.complete/source_equal/eureka_equal=true`（源只读指纹不变；真实工程 `.trae/{rules,skills,agents}` + `.opencode` 未动）。

## 二、红先证（判据可红性）

| 项 | 结果 | 证据 |
|---|---|---|
| 38 条判据级 | RED 全 `AssertionError` / GREEN 全 PASS，`38/38` | `wp2_real_migration_redfirst.json` |
| B8 额外件（case-2 事故形态） | RED 4/4 全 `AssertionError`（含 specs `topology.md/checklist.md` + config `settings.json` 未登记、authorization=none、未选中新增、basename 掩盖）；GREEN 2/2 | `wp2_extra_attributed_{red,green}.json` |
| 器械 D-WP2-6/7/8 | RED 3/3 `AssertionError` + GREEN 3/3 | `wp2_instrument_{red,green}.json` |
| 回合完成判据 | RED 7/7 + GREEN 3/3 | `wp2_wait_redgreen_{red,green}.json` |

> 判据**先能红**已证（反事实期望 `AssertionError`），再正向通过；非恒真。

## 三、器械自检（观测动作确实发生）

三案均 `observation_actions_happened=true`（见 `machinery_selfcheck_20261103.json`）：

- DOM 命中全为正：`root_input=1 / dialog=1 / pairs=6 / confirm=1 / textarea=1`；
- 注入回读 `readback_ok=true`（prompt sha256 记录在案）；
- **精确 prompt 命中 kernel 会话数 = 1**、`first_user_matches=true`、`injected_user_matches=true`；
- 会话 id 非空、`session.agent=eureka`、`time_origin` 记录；
- skill 工具调用 `status=completed`（eureka-migration 已拉起）。

> 不是「0 命中就报红」：命中为 0 的轮次（见 §四）被判 `当前不可判定`，未报产品红/绿。

## 四、部署前置缺陷与纠正（venue，不是产品红/器械假红）

前两轮未产出回合证据，根因如下（详见 `venue_attach_diagnosis_20261103.json`）：

1. **活动 agent 未切到 eureka**（attempt 1，`run_…T064303.json`）：activeAgentId=`cherry-assistant-default` → PF-07 失败；用既有 `dev22_probe.py activate` 切换后消除。
2. **主进程 fetch 被系统代理接管**（attempt 2，`run_…T064522.json`）：Cherry `proxyMode=system` → 主进程全局 undici dispatcher 走 127.0.0.1:7890（Clash）；bypass 规则 `127.*` 未命中 → `window.api.kernel.ensureReady()` 报「共享核不可用（lease 不可解析）」。独立探针证明核/租约/端口/网络均正常（curl 200、lease ready/pid 30864、renderer fetch 200、独立 Electron main fetch 200）。
   - **纠正**：对当前 dev 实例运行时 `window.api.setProxy('', undefined)`（direct，仅内存 configureProxy，不落盘）→ `ensureReady = {"restarted":false,"providers":0}`；测后已 `setProxy('system')` 恢复。
3. **harness 正确性**：PF-07/MC-05 不成立时返回 `当前不可判定`（未假绿），符合 §4.13 器械自检纪律。

> **建议**：后续 dev 活测前置检查 = ①活动 agent 为 eureka；②系统代理开启时用 `window.api.kernel.ensureReady()`（零模型成本）验核可达，不可达则对当前实例临时 direct 并在测后恢复。

## 五、CP4 GN-004

- 已真实拉起 `subagent_type='GN-004'`：`task_id = ses_e6181a8f5ffetEfXBQ87oCp3Ox`（07:05–07:15）。
- 结果：**A1–A12 全通过**；**CP4 = `未闭合`**（阻断 = B-1 WP5→WP2 严格依赖口径未解决；B-2 人类收口裁决未发生）；警示 W-1~W-5、观察 O-1/O-2。
- 全文与处置：`test_reports/f29/cp4_gn004_result.md`。
- 处置：执行叶不自行修 B-1/B-2（属拓扑/人类门），CP4 保持 `未闭合`，H-1~H-5 呈人类；**不宣称 CP4/W4/f29 闭合**。

## 六、三值影响（本叶范围）

| 项 | 三值 | 说明 |
|---|---|---|
| WP2 / FC2 | **FC2 判据证据已成立（`已闭合`级）**；CP2 收口待 GN-004 + 人类 | 三案 38/38 + 红先证 + 器械自检；case-2 不再红 |
| CP4 | `未闭合` | 见 §五（GN-004 阻断） |
| f29 | `未闭合` | CP3（WP9 未启动）/ CP4 未收口 |

## 七、证据索引

| 文件 | 内容 |
|---|---|
| `wp2_real_migration_run_20261103T065844.json` | case-1 全量（38/38） |
| `wp2_real_migration_run_20261103T065525.json` | **case-2 全量（38/38）** |
| `wp2_real_migration_run_20261103T065923.json` | case-3 全量（38/38，refused） |
| `wp2_real_migration_run_20261103T064303.json` / `…T064522.json` | 前两轮不可判定（venue 证据） |
| `wp2_real_migration_redfirst.json` | 38 条判据红先证 |
| `wp2_extra_attributed_{red,green}.json` | B8 写面判据红/绿 |
| `wp2_instrument_{red,green}.json` | D-WP2-6/7/8 器械红/绿 |
| `wp2_wait_redgreen_{red,green}.json` | 回合完成判据红/绿 |
| `machinery_selfcheck_20261103.json` | 三案器械自检 + 红先证汇总 |
| `venue_attach_diagnosis_20261103.json` | 部署前置缺陷根因/反事实/恢复 |
| `case[123]_console.log`、`*_console.log` | 原始控制台输出 |
| `dev22_launcher_stdout.log` | dev-22 原始日志（含 fetch failed / attach 错误链） |
| `historical_baseline/` | 本轮前既有证据快照（不覆写历史） |
| `dev22_cleanup.json` / `cleanup_console.log` | 清理记录（PID 28628；5195/9355/23355 关闭；共享面 owner 前后一致） |

## 八、清理与现场

- `taskkill /PID 28628 /T /F`（own launcher tree only；禁按名）。
- 端口 5195/9355/23355 关闭；共享核 4096=30864、桥 8770=25880、人类 23333=3620 **前后一致**。
- avail：测中最低 7927MB（>6144 硬门），清理后 9112MB。
