# 多开两模式实机验收报告（leaf-D）

- 时间：2026-11-21 09:11 ~ 09:23 (+08:00)
- 角色：叶-D（实机验收 + 证据报告）；**未修改任何产品代码**
- 允许写面内产物：`test_reports/multi_instance/**`（本报告与全部证据）、`test_reports/instances/OFFSET_REGISTRY.md`（append-only 登记）
- 生产栈全程只读、未重启：start_dev 3908 / kernel 23336(36364) / bridge 8770(34380) / vite 5251(19768) / HSG 8779(15296) / kernel guardian 41620 / bridge standalone 3248 —— 全部 PID 在验收前后均存活且 owner 不变

## ① 改动摘要（指向已交付代码事实）

本轮为**验收**，不改码；被验收的代码事实（W3/W4，来自中层实测与本轮复核）：

- `EUREKA_ISOLATION=full` ⇒ `guardian_config.isolation_mode()` + `full_mode_ports(offset)`：kernel=23336+N / bridge=8770+N / hsg=8779+N；`instance_guard_env(ROOT, tag)` 把 lease / guard / lock / sidecar / truth DB 全部收紧到 `test_reports/instances/<tag>/**`（`start_dev.py:3125-3146`）。
- `shared`（默认）⇒ 只按 offset 走 vite/cdp/api，kernel/bridge/HSG 共享（`start_dev.py:3145-3146`），state 无 `instanceGuardPaths`。
- `--stop` ⇒ 只停本实例：shared 杀 start_dev 子进程 + dev(owned)；full 追加 hsg(owned) 与本实例 kernel/bridge 的 guard `--stop`（`start_dev.py:2853-2915`、`cmd_stop`），并删除本 tag 的 runtime_ports 投影。
- 同 offset 跨进程锁：`test_reports/instances/<tag>/.instance.lock`（本轮未触发并发同 offset 场景）。

## ② 红先证（两跑制：先证能红，再跑真实）

脚本：`test_reports/multi_instance/verify_two_instances.py`（只读探测，内建 watchdog ≤120s、单次 HTTP ≤3s，**不 spawn 任何进程**）。

`--selftest` 用合成数据逐条证明断言能红/能绿（每轮各存一份：`round1_shared/selftest.json`、`round2_full/selftest.json`）：

```
selftest verdict=PASS  RED=13/13  GREEN=12/12   (round1)
selftest verdict=PASS  RED=13/13  GREEN=12/12   (round2)
```

RED 样例（实际输出，节选）：

| 合成反事实 | 断言结果 |
|---|---|
| A/B vite/cdp/api 端口同值 | `FAIL ports collide: vite=5256` |
| A ownership 期望 36364，实测 999 | `FAIL shared: kernel: owners=[999] want 36364` |
| B 的 session 混入 A 列表 | `FAIL A list leaked B session ses_b` |
| A/B kernel owner 同 PID | `FAIL kernel: shared owner [111]` |
| 两实例 kernel/bridge guardian 同 PID | `FAIL kernel: same guardian pid [38224]` |
| truth DB 路径相同 | `FAIL shared truth DB: D:/x/dev-87/truth.db` |
| shared 模式出现 instanceGuardPaths | `FAIL A: isolation='full' (want shared)` |
| 停后端口仍监听 | `FAIL still listening: [{9416: [1234]}]` |

GREEN 样例：同一批断言喂真实形态数据全部 `PASS`（`13/13 RED + 12/12 GREEN` 即判据非恒真）。
第二轮真实运行的 `verdict` 亦为 PASS，说明脚本在真实两实例上给出 GREEN。

## ③ 轮 1：shared 两实例（offset 83 / 84）

启动：`EUREKA_ISOLATION=shared`，串行 `python start_dev.py --json`，两实例 `status=ready`（26.7s / 27.6s）。
证据：`round1_shared/{start_dev-83,start_dev-84,status_dev-83,status_dev-84,verify_shared,post_stop}.json`。

| 项 | dev-83 (offset 83) | dev-84 (offset 84) | 断言 |
|---|---|---|---|
| vite / cdp / api | 5256 / 9416 / 23416 | 5257 / 9417 / 23417 | 两两不同 ✅ |
| kernel owner | 23336 → pid 36364 | 23336 → pid 36364 | 均 = 生产 36364 ✅ |
| bridge owner | 8770 → pid 34380 | 8770 → pid 34380 | 均 = 生产 34380 ✅ |
| HSG owner | 8779 → pid 15296 | 8779 → pid 15296 | 均 = 生产 15296 ✅ |
| `--status --json` | healthy / core_healthy=true | healthy / core_healthy=true | ✅ |
| `state.isolation` | `shared` | `shared` | ✅ |
| `instanceGuardPaths` | 不存在 | 不存在 | ✅ |
| runtime_ports 投影 | `runtime_ports_dev-83.json`（api 23416） | `runtime_ports_dev-84.json`（api 23417） | 各自独立 ✅ |
| verify 结论 | **PASS（12/12 checks）** | | |

**shared 逐字不变对照**（相对参考 dev-82）：state 仍为 `isolation='shared'`、`bridgeMode='shared'`、`kernelBackend='prokaryon'`；ports 仍 `kernel=23336 / bridge=8770 / hsg=8779`；bridge 仍 `mode='shared-standalone-attach'`、`owned=false`；HSG 仍 `status='attached'`。⇒ 与参考形态逐字一致，未引入任何 shared 分支的环境/端口漂移。

停止：各自 `--stop --json`。`dev-84` 干净 `stopped`（3.9s，ports_released=true）。`dev-83` 返回 `stop_incomplete (rc=1)`，但**本实例自有端口全部释放**（5256/9416/23416 FREE）；原因是 `instance_ports` 还包含 `api1=23417`，而 23417 正是相邻 offset 84 的 `api`，被 B 占用 → **投影口径误报，不是泄漏**（见风险 R3）。停后两实例 6 个端口全 FREE，runtime_ports 两份投影均删除，生产 23336/8770/8779/5251 不变。

## ④ 轮 2：full 两实例（offset 87 / 88）

启动：`EUREKA_ISOLATION=full`，串行 `--json`，两实例 `status=ready`（39.7s / 43.6s）。
证据：`round2_full/{start_dev-87,start_dev-88,status_dev-87,status_dev-88,verify_full,post_stop}.json` + adapter 收尾案 `adapter_evidence_stopcheck/`。

| 项 | dev-87 | dev-88 | 断言 |
|---|---|---|---|
| vite / cdp / api | 5260 / 9420 / 23420 | 5261 / 9421 / 23421 | 不同 ✅ |
| kernel | 23423（owner 22112） | 23424（owner 24708） | 不同 ✅ |
| bridge | 8857（owner 10504） | 8858（owner 30604） | 不同 ✅ |
| HSG | 8866（owner 33148） | 8867（owner 21208） | 不同 ✅ |
| kernel guardian | pid 27404 | pid 33824 | 不同 ✅ |
| bridge guard | pid 23256 | pid 36272 | 不同 ✅ |
| 守护落点 | 17 条 guard path 全在 `instances/dev-87/**` | 全在 `instances/dev-88/**` | ✅ |
| truth DB | `instances/dev-87/kernel-data/truth_eureka.db` | `instances/dev-88/kernel-data/truth_eureka.db` | 不同 ✅ |
| kernel lease | `instances/dev-87/kernel/kernel_instance.json` | `instances/dev-88/kernel/kernel_instance.json` | 分置 ✅ |
| `--status --json` | healthy / core_healthy=true | healthy / core_healthy=true | ✅ |
| **会话隔离** | `POST /session`→201 `ses_2pvbzbzsus5pv6agb25kxbls`；列表含自身旧会话、**不含** B 任一 session | `POST /session`→201 `ses_5aznih3hcyhmmnoe3rhhzwjl`；列表含自身旧会话、**不含** A 任一 session | ✅ |
| verify 结论 | **PASS（15/15 checks）** | | |

会话隔离硬证据（`verify_full.json`）：A 列表 = `['ses_2pvbzbzsus5pv6agb25kxbls','ses_qpke6ky4pbqtpkcf6dx6ueld']`，B 列表 = `['ses_5aznih3hcyhmmnoe3rhhzwjl','ses_6dznom6ez5nme4ng4ehqqlyg']`，**双向零交集**。

## ⑤ 清理结果（全部精确、可复核）

| 实例 | killed（start_dev 自带精确 PID） | guard `--stop` | 释放端口 | 投影 |
|---|---|---|---|---|
| dev-83 | child 16952 / dev 27516 | —（shared 无实例 guard） | 5256 / 9416 / 23416 / 23417 | 已删 |
| dev-84 | child 26736 / dev 32620 | — | 5257 / 9417 / 23417 / 23418 | 已删 |
| dev-87 | child 27980 / dev 36596 / hsg 33148 | kernel rc=0 / bridge rc=0 | 5260 / 9420 / 23420 / 23421 / 23423 / 8857 / 8866 | 已删 |
| dev-88 | child 40588 / dev 14876 / hsg 21208 | kernel rc=0 / bridge rc=0 | 5261 / 9421 / 23421 / 23422 / 23424 / 8858 / 8867 | 已删 |

- 全部被杀 PID 复核为 DEAD；guardian/kernel/bridge/HSG 进程亦 DEAD；`dev-87|dev-88` 进程扫描 residue=[]。
- 生产 23336(36364) / 8770(34380) / 8779(15296) / vite 5251(19768) / 3908 / human Cherry 23333(28632) owner **验收前后逐字不变**；guardian 41620、bridge standalone 3248 仍 ALIVE。
- registry 已 append 4 条 RELEASED（保留 IN USE 历史行，未删改）。
- 收尾后 avail 回到 11431.4MB（psutil available）。

## ⑥ 未完成 / 风险 / 回退

- **R1（工具面）适配器无法包裹 bringup**：`test_entry_adapter.py` 的设备级 child-RSS 门（1024MB）会把 electron 启动树判为 `BLOCKED(resource_rss_high)` 并杀掉 mi_ctl（证据：`round1_shared/adapter_evidence_run1/`，7 case → 2 PASS/3 FAIL/2 BLOCKED）。按 brief 允许的降级：start/stop 改由 `mi_ctl.py` 执行（**自带 115s 代码级墙 + spawn 前 avail≥6144MB 门**），assert 与 cleanup 仍以适配器可执行路径留证（`round2_full/adapter_evidence_stopcheck/`，PASS）。**未使用 2048MB 重载例外**（该例外仅永久批准给 renderer-browser 重载运行器）。
- **R2（资源窗口，已披露）**：两 full 实例起来后 avail=**4624.5MB < 6144MB**（运行期门）。由于两条 spawn 的前置门均满足（12013/8339MB），本轮在**只读取证（<10s，不新增负载）后立即收尾**；未把它写成产品红/绿。**结论：功能矩阵 PASS，但“两 full 实例并存”的合规资源窗口需要约 ≥15GB 起始 avail；低于此值时应只跑单实例或分批。**
- **R3（已知投影口径缺陷）**：相邻 offset 的 `api1=api+1` 会与下一 offset 的 `api` 重叠（83 的 23417 == 84 的 api；87 的 23421 == 88 的 api），导致 A 的 `--stop` 把 B 的端口当成本实例端口，返回 `stop_incomplete`。**不影响隔离与释放**，但建议下一步二选一：非相邻 offset 配对，或修 `instance_ports` 的 api1 归属口径。
- **R4（字段语义观察）**：full 模式 state 的 `bridge.owned=false`、`mode='shared-standalone-attach'`，同时 bridge 监听在本实例专属端口（8857/8858）且 sidecar/guard 均落在 `instances/<tag>/bridge/`。即“端口与守护已隔离、生命周期归 standalone guard”，字段名易误读，建议文档注明。
- **回退开关**：无产品改动，无需回滚；复跑只需重跑本轮命令（registry 已释放，83/84/87/88 可再次领用）。

## 结论（四值）

- 轮 1（shared 两实例）：**PASS**（12/12；shared 形态逐字不变；生产 owner 不变；端口/投影/隔离全绿）。
- 轮 2（full 两实例）：**PASS（功能矩阵 15/15）**；附资源窗口披露 R2（post-B avail 4624.5MB < 6144，已即时收尾）、投影口径风险 R3、字段语义观察 R4。

## 证据索引

```
test_reports/multi_instance/
├─ verify_two_instances.py         # 只读验收器（--selftest 红先证）
├─ mi_ctl.py                       # start/stop/status/snapshot（唯一 spawn 点，115s 代码级墙 + avail 门）
├─ round1_shared/                  # 轮1 全部 JSON/日志 + selftest + adapter_evidence_run1（R1 证据）
└─ round2_full/                    # 轮2 全部 JSON/日志 + selftest + adapter_evidence_stopcheck（收尾案 PASS）
```


---

## 中层复核补记（2026-11-21 09:2x）：R3 已修正并复验

- **代码修正**：start_dev _stop_instance 改为杀进程**前**按端口 owner 过滤等待端口（新增纯函数 _stop_wait_ports）：
  - 仅保留「空闲 / owner 属于本实例 child 树或自有 PID」的端口；他实例 owner 的 pi1（相邻 offset 撞号）不再计入；
  - full 模式另纳入本实例 kernel/bridge 端口；psutil 不可用时退回旧口径（宁多等不误报）。
  - 单测：	ests/test_start_dev_w3_w4.py 新增 3 例（foreign api1 排除 / full 全端口纳入 / 非严格回退），**22 passed**。
- **实机复验（shared 相邻对 83/84）**：
  - A(dev-83) api=23416、api1=23417；B(dev-84) api=23417（撞号）。
  - stop A → status=stopped、ports_released=true、instance_ports=[5256,23416]（23417 被他实例占用，正确排除）；**B 仍 healthy 且 23417 在听**。
  - stop B → status=stopped、ports_released=true、instance_ports=[5257,23417,23418]。
  - 收尾：83/84 端口全 FREE；
untime_ports_dev-83/84.json 删除；生产 23336(36364)/8770(34380)/8779(15296)+guardian 41620+bridge 3248 全程 ALIVE/owner 不变；registry 已追加本 episode IN USE/RELEASED 四行。
- **结论**：R3 关闭（不再是已知缺陷）；R1（适配器 RSS 门）与 R2（两 full 并存资源窗口）保留为已披露残余。
