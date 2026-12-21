# Phase A · 租约过期丢写——实机台架报告

> 执行叶产物（不自闭合）。工作目录证据：`D:\eureka_agent\test_reports\f701a\lease_redteam_20261127T114213Z\`
> 生产源码零改动；`.trae/**`、`public/**`、`.opencode/**`、`.eureka/**`、根锚点、`_freeze/**`、`OFFSET_REGISTRY.md` 均未写。

## 一、工程过程（做了什么，按序）

1. 基线：UTC `2026-11-27T03:44:39Z`；`execution.py` 生产原件 SHA256（T0 读取）= `8ced60bb…593c25e`；空闲内存 12406MB（≥6144）。**注意**：跑完后复读生产原件变为 `647384fa…`（mtime `03:42:27Z`，与 T0 读取矛盾），系另一条线并发改动/回写所致，非本叶所为（本叶只读+复制，未写生产）；见 §六。
2. 双冻结快照（同一 `shutil.copytree`，忽略 `_freeze/__pycache__/data/.pytest_cache/sandbox`）：
   - `control_root/modules/模块i_EurekaProkaryon`（原样，心跳开启）
   - `ablation_root/modules/模块i_EurekaProkaryon`（仅补丁 `session/execution.py`）
   - 补丁 = 在 `_start_lease_heartbeat` 定义行后插入 `return None  # REDTEAM_ABLATION …`。
   - SHA：control `8ced60bb…`（= 生产原件，`control_matches_production=true`）；ablation `433e3736…`。unified diff 仅 1 行新增（`freeze_snapshots.json`）。
3. 等价性论证（已独立核验，非照抄）：`_freeze/E2B_20261111/src` 全树 grep `reclaim`=0、`_start_lease_heartbeat`=0，既无心跳也**无 reclaim/lease_expired 路径**，无法复现 `idle+reason=lease_expired`。故用「当前树 − 心跳」消融，语义 = 缺陷原貌的精确 pre-fix（reclaim 在、心跳不在），其它代码零改（当前树 reclaim 命中 111 处仍在）。
4. fake provider（只读执行生产 `arms/fake_openai_server.py`）：`--mode slow --slow-seconds 42`，port 23555，pid 30928。实测 `base_url=http://127.0.0.1:23555`（**不含 /v1**，实测为准），契约 `fake_provider_contract.json` 按此写。
5. RED 核（ablation）port 23554，pid 35332，ready 2.14s；驱动（150s deadline）→ `red/verdict.json`。
6. 精确停 RED（`taskkill /PID 35332 /T /F`，连带 6936/1532/20168），端口释放。
7. GREEN 核（control）port 23554，pid 24708，ready 2.16s；同驱动 → `green/verdict.json`。
8. 清理与资源核对（见 §四）。

## 二、交接状态（当前三值）

- 台架：**已闭合**（RED/GREEN 均跑通并清理）。
- Phase A 区分力判据：**已闭合**（RED_PASS ∧ GREEN_PASS = true）。
- 整体验证（是否打穿修复、Phase B 对抗）：**未开始**，归上层 + GN-004。

## 三、最终结果（数字）

### RED（ablation，session `ses_ianlo4resqijwlqi2tkqsyjf`，verdict=PASS）
- prompt(msg.user) appended `1795751318164`；busy(status) `…318166`（fence=2）。
- **reclaim 触发（read-path）**：`session.status{idle,reason=lease_expired}` appended `1795751354216` = **prompt+36,052ms**（由 `GET /session/{id}` @+36s 触发；fence 升到 3）。
- **turn 终态**：`session.terminal{reason=interrupted,cause=interrupt}` appended `1795751360197` = **prompt+42,033ms**（阻塞≈42s，provider 返回后回合观测到 halt → interrupted）。
- **丢写**：assistant 事件=0，`part.text*` 事件=0（消息面无 assistant）。
- 租约证据：`aep_lease` `acquired_at=1795751354214, expires_at=1795751384214`，跨度 **=30000ms**（默认 TTL，未设 `EUREKA_LEASE_TTL_MS`）；fencing_token=3、state=released。

### GREEN（control，session `ses_gvsnrz43a2juyusltih7gews`，verdict=PASS）
- prompt(msg.user) `1795751399071`；busy `…399073`。
- `message.assistant` `1795751441103` = **prompt+42,032ms**；`part.text` `…441105`；`session.terminal{reason=completed,cause=run_completed}` `…441107` = **prompt+42,036ms**。
- **无** `idle+lease_expired` 事件。
- 心跳续租证据：`aep_lease` `acquired_at=1795751399035, expires_at=1795751454163`，跨度 **=55,128ms ≫ 30000ms**（若未续租应在 +30s 过期）→ 心跳在 42s 阻塞期内持续续租。

### 区分力
`RED_PASS=true`（lease_expired + 无 assistant/text + takeover{fence 2→3} + terminal interrupted）∧ `GREEN_PASS=true`（无 lease_expired + 有 assistant/part.text + terminal completed）⇒ **台架能稳定区分「心跳有无」**。

## 四、台架形态 / 端口 / PID / 资源

| 组件 | PID | 端口 | 备注 |
|---|---|---|---|
| fake provider (slow 42s) | 30928 | 23555 | 只读执行生产 arms 文件 |
| RED kernel (ablation) | 35332 (+6936/1532/20168) | 23554 | db=red/kernel-data/truth_eureka.db |
| GREEN kernel (control) | 24708 (+26920/39220/35896) | 23554 | db=green/kernel-data/truth_eureka.db |

- avail：start 12406MB → 清理前 13327.3MB → 清理后 13357.1MB（全程 ≥6144）。
- 清理后 23554/23555 均 FREE；自有 PID 全部消失。
- 共享 owner（基线实测，清理后未变）：23336→18600、8770→28544、8779→27472、23333→32644（`shared_owners_unchanged=true`）。

## 五、台架能力清单（详见 `capabilities.json`）

- 已证：单段 >30s 阻塞；读 truth DB / 事件流 / 日志（含 `aep_lease` TTL 复核）。
- 可行未做：并发两会话；注入 renew 失败（`EUREKA_GATEWAY_WRITE_URL` 指向自建 gateway/proxy）；停网关（同机制）；读 SSE `/event` 流。
- 不可行：墙钟跳变（需改系统时钟，全局副作用，NO）。

## 六、局限 / 须知

- 计时为实测墙钟 + DB `appended_at_ms`，非受控时钟；`lease expiry` 用 `prompt+30000` 估算，reclaim 实际在 +36s 读路径才发生（读路径按需触发，非定时扫描）。
- `fencing_token>=2` 判据偏宽（GREEN 正常会话也会到 3）；RED 的决定性证据是 `idle+lease_expired` 事件 + 丢写 + busy(fence2)→idle(fence3) 的 token 跃迁，报告中已按此口径表述。
- RED 终态为 `terminal(interrupted)`（任务允许 idle 或 terminal(interrupted)）；丢写以 assistant/part.text 事件为 0 证明。
- 仅单机单次；未做重复稳定性统计。
- **生产原件并发漂移（如实记录）**：T0（03:44:39）与冻结时（03:47:07）读到 `execution.py` = `8ced60bb…`（control 副本即此值，`control_matches_production=true`）；收尾复读（约 03:57）为 `647384fa…`、size=129652、mtime=`2026-11-27T03:42:27Z`。本叶全程未写生产文件（仅 copytree 复制 + 只改 ablation 副本），跨回合的 mtime 与内容矛盾符合「另一条线并发修改」的情形，故**不对生产文件下任何结论**；台架以冻结副本为准，结论不受影响。

## 七、复算命令

```powershell
$ev="D:\eureka_agent\test_reports\f701a\lease_redteam_20261127T114213Z"
python "$ev\scripts\freeze_snapshots.py"      # 冻结+补丁+diff/hash
python "$ev\scripts\start_fake_provider.py"    # 起 23555
python "$ev\scripts\start_kernel.py" red       # 起 RED 23554
python "$ev\scripts\drive_case.py" red         # 驱动+取证+verdict
# 停 RED 后：
python "$ev\scripts\start_kernel.py" green
python "$ev\scripts\drive_case.py" green
# 复核事件/租约：
python -c "import sqlite3;c=sqlite3.connect('file:$ev/red/kernel-data/truth_eureka.db?mode=ro',uri=True);print(list(c.execute('select seq,type,fencing_token,appended_at_ms from event order by seq')))"
```

## 八、证据索引

- `freeze_snapshots.json`（双 SHA + diff + 生产原件 SHA）、`fake_provider_contract.json`、`fake_provider_pid.json`
- `red/kernel_pid.json`、`green/kernel_pid.json`
- `red/{state_at_36s,state_at_52s,messages}.json`、`red/{events.jsonl,lease.json,timeline.json,verdict.json}`
- `green/{state_at_36s,state_at_52s,messages}.json`、`green/{events.jsonl,lease.json,timeline.json,verdict.json}`
- `capabilities.json`、`cleanup.json`、`resources.json`
- `red/kernel-data/logs/kernel.log`、`green/kernel-data/logs/kernel.log`、`fake_provider.log`
