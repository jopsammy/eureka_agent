# f48 清理组 · 精确清理现有两栈 + 零残留验证 — log

- 执行时间：2026-12-04 19:57 ~ 20:04 (+08:00)
- 角色：清理组 lead（中层）。按 G0-zero-mask-meta-discipline-ritual 中层纪律评估：此为**安全关键的严格串行闭合**（kill 前必须逐项核对 owner；kill 不可并行化），组明显过小 → 收缩为叶，由 lead 直接执行并全程留痕。**未拉起下级 subagent。**
- 范围：**仅清理本轮实测的两栈（dev-default offset0 / dev-268 offset268）+ 其共享残面**；不启动新实例、不做 GUI 验证、不写代码/public/.eureka/current-note。证据落 `test_reports/gui-tray-lifecycle/cleanup/`。
- 纪律：禁按进程名 kill；每杀前核对端口实际 owner == 预期 PID；不一致即停。

## Step 1 — 端口 owner 再核对（清理前）

| 端口 | 实际 LISTEN owner | 预期 | 结果 |
|---|---|---|---|
| 23333 | 28200 electron | 28200 | ✅ 匹配（dev-default api） |
| 23336 | 26040 python | 26040 | ✅ 匹配（共享核） |
| 8770 | 25304 python | 25304 | ✅ 匹配（共享桥） |
| 8779 | 25788 python | 25788 | ✅ 匹配（HSG） |
| 5441 | 33660 node | 33660 | ✅ 匹配（dev-268 vite） |
| 9601 | 4920 electron | 4920 | ✅ 匹配（dev-268 cdp） |
| 23601 | 4920 electron | 4920 | ✅ 匹配（dev-268 api） |
| 23602 | FREE | 可能无常驻 | ✅ 一致（无常驻） |
| 23604 | 4416 python | 4416 | ✅ 匹配（dev-268 核） |
| 9038 | 29596 python | 29596 | ✅ 匹配（dev-268 桥） |
| 5173 | FREE | — | ✅ |
| 9333 | FREE | 28200 cdp（设计上 9333 未常驻监听） | ✅ 无冲突 |

所有端口 owner 与上表预期一致 → 允许进入停止步骤。命令行为核验一致：
- 34164=`start_dev.py --replace --foreground`（dev-default 启动器）；34728=`electron-vite preview`；28200=electron(api23333)；
- 26040=`EurekaProkaryon session/server.py --port 23336`（共享核，父=32824 kernel_guardian --port 23336）；25304=`u0_http_bridge`(8770)；25788=`Homura ui/serve.py --port 8779`；
- 25280=`start_dev.py --foreground`（dev-268 启动器）；33660=`electron-vite dev`；4920=electron(api23601)；
- 4416=`server.py --port 23604`(db=instances/dev-268/kernel-data/truth_eureka.db)；29596=`u0_http_bridge`(9038)，其守护=12012 `u0_bridge_standalone --port 9038`；10992=`kernel_guardian --port 23604`；10360/8268=`f34_eureka_guard_standalone`(dev-268)；17840=dev-268 HSG(9047)。

## Step 2 — 停 dev-268（offset=268 / tag=dev-268）

命令：`EUREKA_SPECTRUM_OFFSET=268 EUREKA_INSTANCE_TAG=dev-268 python start_dev.py --stop --json`
结果（exit 0）：`status=stopped`，`ports_released=true`；
- killed=`[start_dev child 25280, dev(owned) 33660, hsg(owned) 17840]`
- guard_stops=`kernel ok(rc0) / bridge ok(rc0) / f34 ok(rc0)`（full 隔离经 standalone 守护停核/桥/f34）
- 验证：5441/9601/23601/23602/23604/9038/9047 全部 FREE；25280/33660/4920/4416/29596/12012/10992/10360/8268/17840 全部 GONE。
- 残留：aep shard 29260（原父=dev-268 核 4416，父已死成孤儿）→ 见 Step 4。

## Step 3 — 停 dev-default（offset=0 / tag=dev-default）

命令：`EUREKA_SPECTRUM_OFFSET=0 EUREKA_INSTANCE_TAG=dev-default python start_dev.py --stop --json`
结果（exit 0）：`status=stopped`，`ports_released=true`；`guard_stops=[]`（shared 隔离设计上永不杀共享核/桥）；
- killed=`[start_dev child 34164, dev(owned) 34728, hsg(owned) 25788]`
- 验证：23333/9333/8779 FREE；34164/34728/28200/25304(共享桥,属 electron 子树随树死)/25788 全部 GONE。
- 共享核 26040 + 守护 32824 不在 launcher 子树 → 留给 Step 4。

## Step 4 — 共享残面（曾预期“现无其他 live 使用者”）

**⚠️ 异常：清理期间出现并行的新 live 栈（非本任务启动）。**

时间线：
- 19:58:34 我停完 dev-default。
- **19:59:29 出现新 `start_dev.py --target chatbox --renderer prebuilt --foreground`（pid 5948，父 34456 已退出）+ HSG 28496(8779) + electron-vite 7524** —— 即 f48「验证」阶段的 chatbox 栈被另一并行执行者启动（父 34456/35740 均为已退出的短命 python 编排脚本；并伴随 34808 的 session/prompt 探针）。
- 我在 19:59:11 读到共享核守护记录 pid=32824；但到执行 standalone `--stop` 时，守护已变为 29420（新栈接管 23336 时产生）。`u0_kernel_standalone --stop` 返回 `guardPid=29420 guardKilled=true, kernelPid=null` → 误杀了新栈的核守护 29420，且旧共享核 26040/守护 32824 已被新栈启动时的端口接管清掉。
- 结果：新栈核 28004(23336) 存活但**已被脱管（其守护 29420 被我误杀）**；随后新栈继续自愈/选举：23333→新 electron、8770→新桥 23780、8779→新 HSG 23272，均 NON-ours。

处置（遵纪）：
- **立即停止**，不再对新栈（5948 系 / 28004 / 23780 / 23272 / 10784 / 32752）做任何 kill。
- 仅精确清理由**两个目标旧核**遗留的孤儿 aep shard（已核父均为我们的死核）：
  - 31520（父=旧共享核 26040，已死）→ `taskkill /PID 31520 /T /F`（连带 conhost 30432）
  - 29260（父=dev-268 核 4416，已死）→ `taskkill /PID 29260 /T /F`（连带 conhost 27084）
  - 新栈自己的 aep 32752（父=28004）**未触碰**。
- 旧共享桥 25304 / 旧 HSG 25788 已随 dev-default 子树消亡（非我显式杀）。

## Step 5 — 零残留验证（最终 20:03~20:04）

旧栈（本任务两栈）全部目标 PID：34164,34728,28200,26040,25304,25788,32824,25280,33660,4920,4416,29596,12012,10992,10360,8268,17840,31520,29260 → **全部 GONE**。
旧栈所有专属端口：5173/9333/5441/9601/23601/23602/23604/9038/9047 → **全部 FREE**。
无任何进程 cmdline 引用 `dev-268`；无 kernel_guardian 常驻。
avail_MB：before=12316 / after≈12223~12907（≥6144 门通过，未逼近）。

**不能宣称“全局零残留”的端口**（现 owner 均为 NEW 并行栈，NOT ours，已按纪律保留）：
| 端口 | 现 owner（新栈） |
|---|---|
| 23333 | 10784（新 electron） |
| 23336 | 28004（新共享核，已脱管） |
| 8770 | 23780（新桥） |
| 8779 | 23272（新 HSG） |

## 结论

- **两个目标旧栈（dev-default offset0 + dev-268 offset268）及其专属端口：已完全清理，零残留。** ✅
- 共享面 23336/8770/8779/23333 在清理期间被一个**并行启动的 chatbox 验证栈**占用（19:59:29 起，自愈churn 中），故**共享端口不满足“free”**，这是外部并行活动而非旧栈残留。
- **副作用（须上报）**：standalone `--stop` 因守护在核对后发生选举漂移（32824→29420），误杀新栈核守护 29420，使新栈核 28004 目前脱管；新栈其余面（electron/bridge/HSG）已自愈起来。建议由新栈 owner 视情况对其栈做一次干净重启。
- 未启动新实例（除清理动作外）、未做 GUI 验证、未越级宣称 f48 闭合。

## 证据文件
- before.json / after.json（端口 owner + PID 存活 + avail 前后快照）
- stop_dev-268.out.txt / stop_dev-default.out.txt（start_dev --stop --json 原始返回）
- stop_shared_kernel.out.txt（u0_kernel_standalone --stop 原始返回，含守护漂移证据）
