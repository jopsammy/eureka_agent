# 第二次受控重启（加载 Wave5 U1/U3/U5p）· 执行记录（2026-12-05）

- 执行者：同一部署叶（task_id 续接；未向下委派；开工已显式调用 G0）
- 授权（人类 2026-12-05）：U3/U5p/U1「现在全面修」；Wave5 已 applied + 独立 verifier PASS，仅需受控重启加载。
- 结论：**新核/新桥已加载 Wave5；端点全绿；未回退；不宣称全局闭合**。

## 1. 现场基线（before · 15:48–15:50）
| 组件 | PID | start | 备注 |
|---|---|---|---|
| start_dev | 25220 | 12:19:50 | `--target chatbox --renderer prebuilt --foreground` |
| 核 23336 | 23220 | 12:20:16 | guardian 16748 |
| 桥 8770 | 15436 | 12:20:15 | **parent = electron 36664**（app 树内） |
| HSG 8779 | guardian 10808 / listener 5972 | 12:20:29/34 | ui/serve.py |
| electron | 36664 | 12:20:05 | dev 树 |
| 其它 | 23333=10292 | 09:44:24 | **人类 Cherry Studio（外部，未触碰）** |

Wave5 修复文件 mtime：`u1_governance_ledger.py` 15:17:46 / `u0_subagent_state.py` 15:21:45 / `u0_http_bridge.py` 15:21:55 / `submission_store.py` 15:26:10（**最新门 = 15:26:10**），进程均早于修复。

备份：`status_before.json` / `pids_before.txt` / `runtime_ports_before.json` / `kernel_instance_before.json` / `bridge_instance_before.json` / `ports_before_stop.txt`。

## 2. 步骤与结果
1. **停 app**：`start_dev --stop` → killed=[start_dev child 25220, dev(owned) 31084]；`status=stopped`，state.pid 保留 25220（已死，--replace 无害）。
   - 桥 15436 与 electron 36664 **连带停止**（桥当时在 app 树内，`owned=false` 仅语义归属）→ 走 fallback 独立重建。
   - 共享核 23220/guardian 16748、HSG 10808/5972 **存活**。
2. **重启核**：`Stop-Process -Id 23220`（仅核）→ guardian 16748 事件链 `probe_miss→respawn→spawn(fallbackUsed=false)→respawn_ok`，≤11s 拉起 **24380**（start 15:50:58），`/healthz` 200，parent=16748。
3. **重启桥**：15436 已随 app 停 → 用捕获命令 `u0_bridge_standalone ... --env EUREKA_KERNEL_BACKEND=prokaryon --env EUREKA_KERNEL_BASE_URL=http://127.0.0.1:23336` 经 `launch_detached` 拉起：guardian **5884** → bridge **16988**（start 15:51:16），`/healthz` 200；稍后 `kernelChannel=up`。
4. **启 app**：`start_dev --replace --target chatbox --renderer prebuilt`（detached；原 foreground，差异已记录）→ child 25628，elapsed 7.9s；electron 844（start 15:51:22）。**未再连带杀桥**（16988 存活，因 state.pid=25220 已死，--replace 未触达桥独立树）。
5. **未重建前端 dist**（Wave5 为后端；forest 已于上次部署）。

## 3. 前后对照
| 组件 | before | after | 新于 Wave5? |
|---|---|---|---|
| 核 23336 | 23220 (12:20:16) | **24380 (15:50:58)** | 是（>15:26:10） |
| 桥 8770 | 15436 (12:20:15) | **16988 (15:51:16)**，guardian 5884 | 是（>15:21:55） |
| HSG 8779 | 10808 / 5972 | 10808 / 5972（未变） | 非本次修复 |
| app | 25220/36664 | 25628 / electron 844 (15:51:22) | 是 |

## 4. 验证（只读/轻量）
- 核 `/healthz` ×5：全 200，p50 **16.6ms**（首样 28.3ms）。
- 核 `/session/status`：200，**79.5ms**（<1s，D3<100ms），形状 `{sid:{type}}` 成立（样本 `{"type":"idle"}`）。
- 核 `/session?limit=1`：200，12.1ms。
- 核 `/session/{sid}/message`（无参）：200（12511B）。
- 桥 `/healthz` ×3：全 200，p50 15.9ms；`kernelChannel=up`（kernelCheckedAtMs 已填）。
- 桥 `/api/session/status` ×3：全 200（`{"data":[]}`），p50 15.3ms。
- 桥 `/api/session/active` ×3：全 200（`source:kernel, stale:false`），p50 15.5ms。
- 桥 `/api/session/{sid}/message?cursor=0`：200（9634B）——L-MSG 历史读通。
- `start_dev --status --json`：**unhealthy（prebuilt 假阴性：vite/cdp false；bridge false 因 prebuilt state 不跟踪；api=true、hsg=true）**——按任务口径不据此判故障；以端点为准。
- **日志洁净**：bridge_stderr.log / bridge.log / 近期核日志 **无** `ModuleNotFoundError` / `Traceback` / `ManifestError` / lock 异常。
- `events.jsonl.lock` 于 **15:51:17** 出现（U1 账本锁按需启用）。
- **稳定性抽样**：60s 窗 4 样，核 24380 / 桥 16988 pid 与端口 owner 恒定，全 up，无重启循环。
- **无孤儿**（本栈）：旧 23220/15436/36664/25220 全退；单核 24380、单桥 16988、guardian 16748/5884 正常；端口 owner 正确（23336/8770/23334=844/8779=5972）。

## 5. 回退状态
- **未触发回退**；未还原任何 `.orig`；未反复强杀。
- 驻留回退：Wave5 四文件 `.orig`（`u1_governance_ledger.py` / `submission_store.py` / `u0_subagent_state.py` / `u0_http_bridge.py`）+ DEPLOYMENT_PLAN §1/§5 降级 env。

## 6. 残差 / 未完成
1. `--status` 对 prebuilt 恒 degraded/unhealthy（vite/cdp/bridge 跟踪假阴性）；需以端点/进程为准（本报告即此口径）。
2. 桥为独立 standalone（不在 app 树内，good）；但若日后 `start_dev --stop` 前桥被 app 重新纳入树，仍可能连带——按实际树复核。
3. 30min 崩溃窗仅 60s 抽样（无循环）；较长窗建议主线程持续观察。
4. U1/U3/U5p 仅做**启动加载**证据（无 ModuleNotFoundError/lock/manifest 异常 + events.jsonl.lock 启用）；多进程并发/长跑行为未跑（verifier 已有）。
5. 人类 Cherry Studio（23333）为外部支线，全程未触碰。
6. 未做真实模型回合、未点选 UI；全局闭合未宣称。

## 7. 可否交末端 verifier 盲复算
**可以**：新核 24380 / 新桥 16988 均新于 Wave5 全部 mtime，端点全 200、无孤儿、无 504/502、60s 稳定；可交末端 verifier 按 DEPLOYMENT_PLAN §3 对 U1/U3/U5p 做部署后盲复算。
