# 受控过渡 runbook：独立桥看护接管共享桥 8770（F21 R10 W10-5）

> 状态：**本批（W10-5）不执行 live 过渡**——本文档为协同窗口执行的受控操作单。
> 产出依据：`.trae/documents/20261008_模块0_桥backlog与独立看护收敛.md` §2③；
> 共识依据：`20261008_模块0_F21F20_多开共存与清场纪律协同.md` §10.2-3/§11.1（方案 (b)，回退 (a)）。
> 纪律：**精确单 PID 杀进程（taskkill `/PID` 不 `/T`）**；任一时刻只动一个目标；
> 每步取证后进下一步；不在窗口外调用本文档任何杀进程命令。
> 前置条件（缺一不可）：① F20/F21 协同通告已发且对方 ack（错峰窗口建立）；
> ② 各栈现役工作已保存（GES 流将短暂中断重连）；③ 记录过渡前基线（下方命令）。

## 0. 过渡前基线取证（只读，先做）

```powershell
# 0.1 共享桥 sidecar（dev-default 路径 = 桥实际 pid/口权威）
Get-Content "d:\eureka_agent\modules\模块0_核适配层\data\logs\bridge_instance.json"
# 0.2 桥 healthz（记录 bridgeCounters 基线；rejected 应为 0 或已知值）
python -c "import urllib.request,json; print(json.load(urllib.request.urlopen('http://127.0.0.1:8770/healthz',timeout=3)))"
# 0.3 桥进程树归属（记录旧桥 pid = sidecar.pid；确认其父进程属某 start_dev 树）
#     如：Get-CimInstance Win32_Process -Filter "ProcessId=<pid>" | Select ParentProcessId,CommandLine
# 0.4 端口占用全景（防孤儿桥；8770..8790 段）
netstat -ano | findstr "8770 8771 8772 8773"
```

判据：0.1 的 `pid` == 0.2 的 `data.pid` == 8770 的实际 LISTENING owner（三源一致）。
不一致 = 停手，先查明（防拿错件）。

## 1. 起独立看护（attach 现桥；不杀任何进程）

```powershell
$env:PYTHONPATH = "d:\eureka_agent\modules"
python -m 模块0_核适配层.u0_bridge_standalone
# （后台方式：Start-Process -NoNewWindow；或在专用终端保持前台观察日志）
```

预期（可与 `--status` 核验）：

```powershell
$env:PYTHONPATH = "d:\eureka_agent\modules"
python -m 模块0_核适配层.u0_bridge_standalone --status
# => {"guardPresent":true, "guard":{"alive":true}, "bridge":{"healthy":true, "healthPid":<现桥pid>}}
```

- 看护 pidfile：`test_reports/bridge_standalone_guard.json`（记录 guard pid/8770/sidecar 路径）。
- 本步看护走 **attach** 路径（healthz 可达）——只观察、只在桥死亡时经互斥锁重起；
  不对现桥做任何动作。**确认 status 三核对后再进第 2 步。**

## 2. 精确杀旧桥 PID（非树杀；受控单目标切换）

```powershell
# 旧桥 pid = 第 0 步 sidecar.pid（杀前再读一次 sidecar 确认未漂移）
taskkill /PID <旧桥pid> /F
# 禁止：/T、taskkill /IM python.exe、按端口反查后批量杀——一律不得使用
```

预期：旧桥进程消失；**其所在 start_dev 栈不受影响**（桥脱离/接管后栈不持有它）。
杀后立即：

```powershell
netstat -ano | findstr ":8770"     # 短暂无 LISTENING 属正常（重起窗口）
```

## 3. 独立看护自动拉起新桥（8770）

- 判活口径：`miss_threshold=2` + 探活周期 5s ⇒ 检出 ≤ ~10s；spawn+探活 ≤ ~15s
  （总窗口 ≤ ~30s）。各栈内 supervisor（3 连失）可能同时竞争重起——跨进程互斥锁 +
  锁内 healthz 二次确认保证**只起一个**（看护侧 2 连失先于栈侧 3 连失拿锁；等锁输者退避）。
- 核验（等待窗口内轮询）：

```powershell
# 3.1 sidecar 应出现新 pid（≠ 旧桥 pid）
Get-Content "d:\eureka_agent\modules\模块0_核适配层\data\logs\bridge_instance.json"
# 3.2 healthz 200 + pid 对账 + bridgeCounters 存在
python -c "import urllib.request,json; d=json.load(urllib.request.urlopen('http://127.0.0.1:8770/healthz',timeout=5)); print(d['data']['pid'], d['data']['bridgeCounters'])"
# 3.3 无孤儿桥：8770..8790 段只允许 8770 一个 LISTENING
netstat -ano | findstr "8770 8771 8772 8773"
# 3.4 看护事件账（respawn/respawn_ok/sidecar_ok；无 quiesced/fail_loud）
Get-Content "d:\eureka_agent\test_reports\bridge_standalone_events.log" -Tail 30
```

判据：新 pid 稳定（连续两次读取不变）+ healthz `kernelChannel=up`（或如实登记 down 并
排查核）+ sidecar pid 一致 + 无孤儿桥口。**任一不成立 → 进第 5 节回退。**

## 4. 各栈重连验证（错峰；过渡后执行）

1. **各 attach 实例**：GES 流重连（TS 侧重连延迟 ~1s；观察各实例 `/api/event` 200）；
2. **healthz 增量对账**：过渡窗口后 `bridgeCounters.rejected` 应保持 0（拒绝可见面），
   accepted 单调递增；内核级拒连以客户端观测为准（服务端不可见——诚实边界）；
3. **F20 复跑**（先取净收益数）：`b63e`（P1' v3 + O-2 重判 G1）——停链 RTT 的 accept
   排队分量应显著改善；
4. **F21 W7 live 抽查**（复验场）；
5. 全程证据落 `test_reports/f21/r10/w10_5/transition_<日期>/`（healthz 快照 ×N、
   sidecar 前后、netstat、guard events、各栈 GES 状态）。

## 5. 回退路径（(b) 回退 (a)；任意步骤失败即执行）

```powershell
# 5.1 停独立看护 + 其桥（仅 guard pidfile 存在时才动作；精确单 PID）
$env:PYTHONPATH = "d:\eureka_agent\modules"
python -m 模块0_核适配层.u0_bridge_standalone --stop
# => {"stopped":true,"guardKilled":true,"bridgeKilled":true,"pidfileRemoved":true}
# 5.2 确认 8770 已停（netstat 无 LISTENING）
# 5.3 由任一在役栈的 start_dev 重起桥（(a) 栈内 SharedBridgeSupervisor 路径）
#     在对应栈根执行其常规 start_dev（勿在无栈时手起裸桥——发现链/守护一并回归栈内）
#     注：bash 工具链约束下，PowerShell 直调 node/python 若被拦截，经 Python subprocess 绕行。
# 5.4 核验：sidecar pid 更替 + healthz 200 + 各栈 GES 恢复
```

代码级回退（若属 backlog 行为问题）：`EUREKA_BRIDGE_LISTEN_BACKLOG=5`（逐字节旧行为）
→ 桥重启生效；文件级回退 = `pre_snapshot/` 两文件覆盖 + 重启桥。

## 6. 硬约束速查（执行时逐条核对）

- [ ] 杀进程一律 `taskkill /PID <单pid> /F`，**从不 `/T`**；从不按镜像名批量杀。
- [ ] 本窗口外不执行本 runbook 的任何第 2/5 步命令。
- [ ] 过渡前协同通告 + 对方 ack 已具备（episode B §9.2-3 承诺）。
- [ ] 每个 kill 前先读 guard pidfile / sidecar 复核 pid（防拿错件/防误杀他栈桥）。
- [ ] 过渡后 F20/F21 错峰验证（不同时施压同一桥）。
- [ ] 全窗口不动核（4096/共享核）——核仅由人类手动/GUI 重起（STARTUP.md §一）。
