# F17 R4 Batch C —— s0402 Test3（live 对抗验证）证据

> 证据族：`test_reports/f17_r4/c/{run_*, _c1_*, _c5_*, _c2_*, _c34_*, _redfirst_r4c.json, i7_checks.log, bridge_f17r4c.log, dev_*.log}`

## C1 注入复测（核心验收；绿 ×2）

- 架构：R3 同构（自管桥 8776 + EUREKA_BRIDGE_BASE_URL 重定向 + 独立 sidecar；X 型注入 = fire 后杀桥 → 30s → respawn）。
- **XG1**：kill@fire+11.60s / down 31.09s / respawn healthz OK → **D_div @ fire+45.99s（respawn+3.30s）**；终态 error；r4 全程 0 次 success 采样；DOM 收敛文案在场；wall 63.3s。
- **XG3**（kill 提前至 +7.96s）：**D_div @ fire+40.99s（respawn+2.02s）**；同断言全过；收敛态 DOM `refreshLike=0`（重试入口直接证据）。
- 收敛时延分解（XG3）：kill(+7.96) → down(31.01) → 桥可达(~+39，桥日志探针 5s 节拍) → D_div 判定（静默≥15s 早已满足）→ 收敛动作（onError）→ 探针轮 ≤0.6s 观测到 error。界 = T_DIV 15 + POLL 5 + ε 5 = 25s；实测 +2.02s。
- 前置器械自检：`module_selfcheck.sentinelModule=true / T_DIV_MS=15000 / bridgeBaseURL=127.0.0.1:8776`；桥日志 `/api/session/status` 探针 5s 节拍在案（XG1 10 条）。
- 对照红：pre-fix X1/X2 = 悬挂 256.7/256.9s 至测试窗超时（R3 数据，判据 RED 跑再判「红（未收敛）」）。

## C2 消融回红（红=期望；XA2）

- `featureFlag.turnSentinel=off`（CDP 置入 + reload；读回 off + `isTurnSentinelEnabled()=false` 自检）。
- 同注入（kill@+8.13s / down 31.06s）→ **r4 悬挂 348.3s 超时；终态 processing；无收敛文案（hasConvText=false）**。
- 主进程 watchdog fired@04:58:11.98 → reconciled「kernel evidence shows turn completed」→ stream finished 04:58:12.27；消息仍未收口 = pre-fix 形态经主进程路径完整复现。

## C5 收敛帧送显（绿）

- XG1：收敛→首个送显帧 = **-1.2ms**（同 vsync；收敛后 65 帧在案）；XG3：**+9.4ms**（收敛后 36 帧）。口径注记：python 轮询钟 vs trace 钟残差 ≤0.6s+eval，量级判读。

## C3 口径校准（YG1，绿）

- 饱和窗（2s 滑窗 ≥200 帧）↔ 装饰在场 ≥4s 时窗**重合率 = 1.0/1.0/1.0**（3 窗）。
- 降频轮 2/3/4/5；r1/r6 无误伤。帧率前后：r3 103.3→53.7 / r4 107.3→22.0 / r5 120.0→115.0（r4 = 装饰主导时总帧率坍塌性下降；r5 = 内容帧主导，总帧率不降——降频对象=装饰动画本身，33ms 步进 ≈30fps 观感）。

## C4 F2 实测（部分）

- fpd_burst（500ms 最大密度 delta 窗）：YG1 = r1 0.041 / r2 0.727 / r3 0.727 / r4 1.2 / r5 2.417 / r6 0.847（5/6 ≥0.2）。
- **极端 clump 形态未达标**：r1 = 75 text deltas/450ms 分 4 簇到达；每簇同步批次内 F2 强制提交被 rAF 合并（cancel 前次 rAF）折叠为 1 提交/簇 ⇒ 仅 ~4 帧（pre-fix 同形态 3 帧，fpd 0.044）。根因定位 = 到达簇化 × rAF-cancel 合并（提交层结构上限）。
- lt 清零：全轮 longtask Σ=0 / max=0（提交保持轻活 ✓）。
- 消融（YOFF，deltaForceCommit=off，读回 off）：r1 0.047（无改善）；跨 run fpd_burst/dispatch 计数噪声 > F2 边际效应 ⇒ **对照不显著/不可分离**（登记）。

## C6 主进程细勘 + V-2（完结）

- XG1：watchdog fire@fire+130.1s → reconcile completed → POST 完结（duration 134.2s）；**sentinel 收敛早 84.4s**。
- 代码级根因（静态证据链）：`SessionMessageService` case 'complete' → `controller.close()`（不补终态 chunk）→ SSE `[DONE]`；`AiSdkToChunkAdapter.readFullStream` 遇 done 直接 break、无 `finish` part 不触 onComplete ⇒ 消息停留 processing（pre-fix 悬挂根因）。
- **V-2 更正**：kill 窗（11.5→42.5s）内送显帧 939 枚（连续），浏览器存活；「CDP 无响应」= 驱动端注入 sleep 窗内未发起观测（snap 首样本 43.32s = 循环起点），非浏览器/主进程停顿。
