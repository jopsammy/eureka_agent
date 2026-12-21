> **⚠️ SUPERSEDED（2026-11-20 V2）**：本文件是 V1 收口包，其中「provider 缺失默认降级」
> 与「40 case PASS」口径已被 `GROUP_CONTRACT_V2.md` / `.trae/documents/20261120_模块0_startup无痛与R17启动器分文件修复.md`
> **作废**。现行权威 = V2（默认 fail-closed + R17 分文件修复）；V2 证据见
> `test_reports/start_dev/w4/a2/**`、`test_reports/r17/**`、`INDEPENDENT_REVIEW_V2.md`。
> 原文保留仅作历史回溯，不得作为当前验收依据。

# start_dev 无痛启动与 HSG 托管 — w4 REPORT（中层收口包）

> 角色：group lead（中层）。本报告不宣称全局闭合；最终验收归主线程/独立复核。
> 变更档 = `.trae/documents/20261120_模块0_start_dev无痛启动与HSG托管.md`
> 契约 = `GROUP_CONTRACT.md`；启动前复核 = `REVIEW.md`
> 代码哈希（最终）= `76f2210973727cd2ff7b01049b29dc5ce196fbeb197ff628a363fd590cb76ec4`
> （`evidence/CODE_HASH.txt`，并复制进每个 `evidence/final_set*/`）

## 一、旧 → 新行为

| 维度 | 旧（2026-11-18 前） | 新（2026-11-20） |
|---|---|---|
| 默认启动 | 前台 `dev.wait()` 无限阻塞，agent 命令永不返回 | 默认 detached；父就绪（≤120s/停滞 30s）后打印 JSON/摘要返回 |
| 前台调试 | 唯一形态 | `--foreground` 保留（日志 tee、Ctrl-C finally 清理） |
| 子进程 I/O | dev 走 `PIPE` + tee；父退出有 EPIPE 风险 | 父→子 stdout/stderr 落文件、stdin=DEVNULL、**无 PIPE**；child 内 dev 才用 PIPE+tee |
| 重复启动 | 无状态；默认可能清掉同端口 dev | `already_running`（不重启/不清场/不杀）；状态文件+健康实时复核 |
| 端口占用非健康 | 默认清场（按端口 owner 整树杀） | 默认显式失败、保留现场；仅 `--force/--replace` 按本实例端口 owner 清理 |
| 状态/停止 | 无 | `--status --json`（只读）/ `--stop --json`（精确停本实例树 + 自有桥/HSG，**永不杀核**） |
| 异常清理 | 无统一 finally；残留风险 | `run_foreground` try/finally + 运行时注册表；启动异常/中断精确清理 |
| 端口等待热路径 | 每 0.5s `netstat` 子进程 | 纯 socket `port_listening`；owner 仅冷路径 |
| HSG 8779 | 不在编排；按钮只弹「未启动」 | 桥就绪后托管 `serve.py --port 8779 --bridge-url <actual_bridge_port>`；已健康且桥一致→attach；失败 WARN+degraded |
| 启动总闸 | 无 | 父 120s/stall 30s；child 启动总 300s（vite/api 等待受其约束）；所有等待无无界循环 |

## 二、启动前 review 8 条事实 → 处置对照

| # | 事实 | 处置 | 证据 |
|---|---|---|---|
| 1 | `dev.wait()` 阻塞 | detached 默认 + 父就绪返回 | final_set2/02 `elapsedMs≈20s`、parent pid 已退 |
| 2 | PIPE 断流风险 | 父→子文件重定向、stdin DEVNULL；`close_fds` | 代码 1539-1559；final_set2 |
| 3 | 无幂等/默认误杀 | `already_running`；默认 fail 保留现场；`--force/--replace` | final_set2/03、final_set4/02/05/06 |
| 4 | 无统一 finally | `run_foreground` try/except/finally + `_cleanup_runtime` | final_set4/01（dev 注入失败→失败态+端口释放+无孤儿） |
| 5 | 热路径 netstat | `wait_port*` 纯 socket（带 dev 早退中止） | 代码 345-378；final_set1 |
| 6 | HSG 未托管 | 桥就绪后 attach/spawn；失败 degraded | final_set2/02、final_set3/02、final_set8/02 |
| 7 | HSG 桥口固定 8781 | 用 actual bridge port（8770）写 `--bridge-url` | final_set3/02 cmdline = `--bridge-url http://127.0.0.1:8770` |
| 8 | 当前 dev-59 共享面 | 全程只读 attach；基线 owner 逐案核对 | 见 §四 |

## 三、测试（全部经 F40 唯一入口）

| 集合 | 内容 | 结果 | wall |
|---|---|---|---|
| final_set1_static | py_compile / --help / --status 只读 + 红先证 | PASS 2/2 | 4.2s |
| final_set2_lifecycle | detached 启动 → ready → duplicate → stop | PASS 4/4 | 31.4s |
| final_set3_hsg_owned | owned HSG(8789) spawn → summary200/cmdline bridge 8770 → stop | PASS 3/3 | 33.4s |
| final_set4_failures | dev 早退清理、占用(no-kill/default)、red、--force 清理/red | PASS 7/7 | 56.9s |
| final_set5_redfirst | detach red、launch、ready/duplicate/stop red、stop | PASS 6/6 | 36.6s |
| final_set6_hsg_red | owned HSG + red + stop | PASS 3/3 | 33.2s |
| final_set7_prokaryon_precondition | 默认 prokaryon（apiKey 空）fail-fast + red | PASS 2/2 | 4.7s |
| final_set8_hsg_degraded | HSG 失败 → degraded + red + stop | PASS 4/4 | 34.4s |
| final_set9_alive_unhealthy | 存活但非健康 → 显式 unhealthy、保留现场、不起第二 child + red | PASS 2/2 | 6.8s |
| **合计** | | **PASS 33 / FAIL 0 / BLOCKED 0 / UNDECIDABLE 0 / STALL 0 / TIMEOUT 0** | |

资源（F40 `resources.json`）：max child RSS **141.3MB**、adapter **29.0MB**（≤1024）；min avail
**10776.6MB**（≥6144）；`orphans` 合计 **0**。重载 dev（~1.4GB）按设计运行在 case 树之外
（detached DUT；与历史 `DUT-detached topology` 同法），探针为轻量观测——**不把未采样写成低 RSS 证据**。

红先证（`RED_CONFIRMED`，均先于对应绿色判据）：
- detachment：`final_set5/01 blocking process returned within 0.2s`（真实反事实：阻塞进程未返回）；
- duplicate：`final_set5/04 duplicate reported restarted`；
- cleanup：`final_set4/03 injected dev failure reported ready`、`/04 occupied-port run killed the foreign listener`、`/07 foreign listener survived --force`；
- HSG：`final_set6/02 bridgeUrl ends with old fixed port 8781`、`final_set8/03 HSG failure hook reported healthy HSG`；
- static / prokaryon 前置亦各 1 条。

## 四、当前 dev-59 / 共享面未受影响（证据）

`baseline.json`（12:01:00）与所有 final 集合的 `BASELINE_OK`：

| 端口 | owner（全程不变） |
|---|---|
| 5232 (dev-59 vite) | 5160 |
| 9392 (cdp) | 22648 |
| 23392 (api) | 22648 |
| 8770 (shared bridge) | 23188 |
| 23336 (prokaryon kernel) | 10508 |
| 8779 (HSG, 主线程临时) | 11108 |

测试后复核：上述 6 端口全部 LISTEN、5 个 PID 全部 alive；offset 71 的
5244/9404/23404/23405/8789 全部 FREE；state=`stopped`、`ports_released=true`；
`hsg_8789.json`=`stopped/pid:null`；无 dev-71 残留进程。未重启/停止 dev-59、共享桥、
核、Cherry、HSG 11108。

## 五、独立验收

- 独立盲复核叶（`general`, task_id = `ses_e08dd7ae9ffeHKUvnrJNGk0uuf`）首轮结论：
  **PASS_WITH_CAVEATS**，无产品级阻断；指出 2 项证据级阻断（detachment 红先证退化；
  最终代码未全量复跑 + REPORT 缺失）与若干非阻断覆盖缺口。
- 已修复/补齐：
  1. detachment 红先证改为 `probe_launch_detached.py --red`（阻塞进程 0.2s 未返回反例）；
  2. 全部 8 套在对**最终代码哈希**下重跑（31 PASS），CODE_HASH 写入每个证据目录；
  3. 补测默认占用分支（无 `--no-kill`）、`--force` 清理、HSG 失败 degraded；
  4. 消除「存活但非健康」时再起第二 child 的同 tag 争写；`--stop` 同步清理 hsg 全局记录。
- 第二轮盲复核：见 §八（最终状态）。

## 六、残余 / 未闭合

1. **provider apiKey 为空（外部前提）**：默认 prokaryon 端到端启停 = `BLOCKED(provider_apiKey_absent)`；
   本报告只证明「父快速返回 + 显式失败 + 无孤儿」，**不声称 prokaryon 端到端 PASS**。
2. **双父并发**：同 tag 无跨进程启动锁；已用「存活非健康 → 显式失败保留现场」收窄，
   极端同时 spawn 仍可能一方失败（显式、不静默）。
3. **HSG 8779 归属识别**：`/api/hsg/snapshot` 200 时无法读出上游桥；shared 桥（base 8770）
   按语义允许 attach；非 base 桥要求全局 hsg 记录匹配，否则 WARN 不杀。当前 8779(11108)
   指向 8770 由主线程口述 + 观测一致，非机器强身份。
4. **KeyboardInterrupt 活体注入**：异常路径（dev 早退）已实测；Ctrl-C 活体注入未做
   （代码 `except KeyboardInterrupt` + finally 已审阅）→ `UNDECIDABLE`（非产品红）。
5. **`--scope=all`**：显式 opt-in 的全局按名清理保留（历史语义）；不在本变更默认路径。
6. **`--replace`**：实现并代码审阅，未单独活测（与 `--stop` + start 组合路径同源）。

## 七、回滚

- `start_dev.py` 改前快照：`test_reports/start_dev/w4/start_dev.py.pre_change`
  （sha256 `6c675e9539673dd0a6a86c18801dddfb7c2f89fcbf1ca50127a18ea3cb5d8fe5`）。
- 回滚 = 还原快照 + 恢复 `STARTUP.md` 一键启动段；删除 `test_reports/instances/*/start_dev_state.json`
  与 `test_reports/instances/hsg_*.json` 诊断件（可选）。

## 八、独立复核第二轮

第二轮独立盲复核（同一叶，task_id ses_e08dd7ae9ffeHKUvnrJNGk0uuf）：
**INDEPENDENT_REVIEW_2=PASS_WITH_CAVEATS**；首轮 2 项证据级阻断均已消除；
31/31 最终哈希下全 PASS（其后追加 set9 使总数 33）；同意交主线程做最终验收（含人类 [V]）。
非阻断 caveat：alive-but-unhealthy 分支已由 set9 补测；--stop 不更新 parent_result
（state 为权威）；DUT 未纳入 RSS 采样（已声明）；--force+unhealthy 为显式 opt-in 路径。

---

## 九、2026-11-20 第二轮：provider 缺失默认降级（**已作废，见顶部 SUPERSEDED；现行=默认 fail-closed**）

> 本节**覆盖** §三/§五中“默认 prokaryon 端到端 BLOCKED / 31 case”的旧口径；
> 旧 `final_set7_prokaryon_precondition` 已标 `SUPERSEDED.md`（其断言的 fail-fast 行为已废除）。

### 9.1 缺省 no-key 的真实结果（默认命令）

- 命令：`EUREKA_SPECTRUM_OFFSET=72 python start_dev.py --json --no-kill`（**无** `--legacy-kernel`）
- run id：`20261120T044154Z_29000`（F40 `final2_set10_default_no_key`）
- 父进程 **22s 返回**（≤120s；非 `dev.wait()` 卡死）；**结果 = `degraded`，不是 failed**
- `state.provider = {status:'absent', credential_present:false, requireProvider:false}`
- dev：vite 5245 / cdp 9405 / api 23405 / bridge 8770 全部就绪；HSG 8779 `/api/summary` 200
- kernel：**复用已健康共享核 23336（pid 10508, reused=true）**；未重启共享核
- child + dev 进程 env：`DEEPSEEK_API_KEY` 不存在，`EUREKA_PROVIDER_ABSENT=1`
- 模型可用性：**不可用（明确降级）**；未注入空 key、未继承外层 key、未伪造
- 重复启动：`already_running`（0.25s，pid 不变）；`--stop` 只释放 5245/23405/23406；
  dev-59 / 8770 / 23336 / 8779(11108) 全部未动（`BASELINE_OK`）

### 9.2 `--require-provider`（显式阻断）

- `final2_set11_require_provider`：非零退出、`status=failed`、error 含
  `require-provider` + `apiKey`；dev 端口未起、无孤儿；`RED_CONFIRMED` 反例为“exit 0”。
- 配置 malformed / 条目缺失 / baseURL 非法 / provider 契约缺失：仍 fail-loud（未改变）。

### 9.3 status / offset 契约

- `final2_set12_status_offset`：
  - `EUREKA_SPECTRUM_OFFSET=59 --status --json` → `tag=dev-59, offset=59,
    state_source=runtime_ports, status=healthy`，ports 5232/23392/8770/23336
  - 默认 `--status --json` → `tag=dev-default, status=absent`（陈旧 runtime_ports.json
    因 pid 已死不复活）
  - 前后 `runtime_ports_dev-59.json` / `runtime_ports.json` / state 的 mtime+size 不变（只读）
  - 红先证：断言 offset-59 = absent（反事实）→ `RED_CONFIRMED`

### 9.4 最终 F40 证据（final2，代码哈希见各目录 `CODE_HASH.txt`）

| 集合 | 内容 | 结果 |
|---|---|---|
| final2_set1_static | py_compile / help（含 --require-provider）/ status 只读 | PASS 2 |
| final2_set2_lifecycle | detached / ready / duplicate / stop（offset 71 legacy） | PASS 4 |
| final2_set3_hsg_owned | owned HSG(8789) bridge 8770 / summary200 / stop | PASS 3 |
| final2_set4_failures | dev 早退、占用(no-kill/default)、--force、red | PASS 7 |
| final2_set5_redfirst | detach/ready/duplicate/stop red + green | PASS 6 |
| final2_set6_hsg_red | owned HSG + red + stop | PASS 3 |
| final2_set8_hsg_degraded | HSG 失败 → degraded + red + stop | PASS 4 |
| final2_set9_alive_unhealthy | 存活非健康 → unhealthy 保留现场 + red | PASS 2 |
| final2_set10_default_no_key | **默认 no-key 启动/降级/重复/stop + red** | PASS 5 |
| final2_set11_require_provider | **--require-provider fail + red** | PASS 2 |
| final2_set12_status_offset | **status offset 契约 + red** | PASS 2 |
| **合计** | | **PASS 40 / 0 FAIL / 0 BLOCKED / 0 UNDECIDABLE / 0 STALL / 0 TIMEOUT** |

资源：max child RSS **135.0MB**（≤1024）、min avail **9234.2MB**（≥6144）、orphans **0**；
max whole wall 56.2s（≤300）。重载 DUT（~1.4GB）仍在 case 树外，未采样已如实声明。

### 9.5 当前实例未受影响（第二轮）

- 5232/9392/23392/8770/23336/8779 owner = 5160/22648/22648/23188/10508/11108 全程不变
- offset 71/72 均 `stopped`、`ports_released=true`；5244/9404/23404/23405/5245/9405/23406/8789 FREE
- 无 dev-71/dev-72 残留进程

### 9.6 残余（第二轮）

1. **模型不可用是默认降级的正设**：无 key 时 dev/UI 可起，但模型/会话能力不可用；
   需可调用模型 → 补 key + `--require-provider` 验收，或显式 `--legacy-kernel`。
2. **冷启无 key 的核行为未活测**：本环境共享核 23336 已健康（走复用）；若核冷启失败，
   代码路径为 `WARN + kernel.status=failed + dev/UI 继续`（不伪造），但无独立证据 →
   `UNDECIDABLE`（非产品红/绿）。
3. **UI 未改**：本变更只让 provider absent 状态可见（state/env/warnings）；UI 未绑定/无模型
   仍由既有 UI 呈现（不在本批写面）。
4. 双父并发、HSG 8779 归属识别、KeyboardInterrupt 活体注入、`--scope=all`、`--replace`
   残余同 §六（未因本轮改变）。
5. attach 身份修复：`probe_shared_bridge` 现读 `/healthz` 的 `kernelBaseUrl`（证据
   final2_set2/3/10 均 attach 成功、共享桥未重启）；旧“per-instance sidecar 缺席即
   fail-closed”已消除。

