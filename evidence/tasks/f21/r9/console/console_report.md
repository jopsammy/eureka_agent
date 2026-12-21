# F21 R9-3 黑框独立攻坚 · 交付报告（console 面）

> 产出目录：`test_reports/f21/r9/console/`；变更档：`.trae/documents/20261007_模块0_黑框回退桥与守护误判修复.md`

## 1. 看护降压（0 步，先行）

- **脚本**：`console_watch.py`（pythonw detached 启动，pid 35824，16:56:48 起）。
- **行为**：每 1.5s 枚举可见窗口 → class∈{ConsoleWindowClass, CASCADIA} 且 owner∈{python,node,cmd,conhost} 且标题匹配 npm|node|python|…|模块0|选择 → **ShowWindow(hwnd,0) 隐藏** + TSV 留证；owner 为 WindowsTerminal/chrome/explorer 或标题不匹配（如"命令提示符"）不碰。
- **生命周期**：最长 3h（~19:56 自动停）；`console/` 下放 `STOP` 立即退出；日志头记录自身 pid。
- **命中清单（权威源 `watcher.tsv`）**：

| ts | owner_pid | name | title | 备注 |
|---|---|---|---|---|
| 16:56:50 | 20600 | python.exe | D:\miniconda3\python.exe | f17 `d_d_run_arm.py` |
| 17:02:10 | 3020 | python.exe | D:\miniconda3\python.exe | f17 链 |
| 17:02:11 | 26560 | node.exe | npm run dev | f17 链 |
| 17:04:32 | 12400 | python.exe | D:\miniconda3\python.exe | f17 链 |
| 17:15:51 | 16616 | python.exe | D:\miniconda3\python.exe | **器械自检反事实**（人为 CREATE_NEW_CONSOLE；证 TSV 非恒真） |

- **器械自检（红侧）成立**：观测动作发生性有据（刻意弹窗被抓）；故"零窗断言"有区分力。

## 2. 根修逐项（代码）

| 项 | 文件 | 位置 | 内容 |
|---|---|---|---|
| 误判硬化 | `bridge_guardian.py` | `SHARED_MISS_THRESHOLD/SHARED_HEALTH_TIMEOUT_S/SHARED_PORT_PROBE_TIMEOUT_S`；`SharedBridgeSupervisor.__init__/poll_once/_restart_once` | 3 连失门槛（5s×3≥15s）；health 超时 5s（实测 2406ms×2.08）；端口探测 2.0s；锁内复探健康→**收养**（`_adopt_correct_sidecar` 把 sidecar 修正回期望口+实际 pid）；pid 解包 data 外层 |
| 严格绑定 | `u0_http_bridge.py` | `_strict_bind_enabled/_bind_server_with_scan/create_bridge_server` | strict 模式期望口忙 → OSError fail-fast，禁扫描回退；非 strict（自迭代）保留 scan+offset |
| strict 注入 | `start_dev.py` | `build_instance_env` shared 分支 | `EUREKA_BRIDGE_BIND_MODE=strict`；`probe_shared_bridge` 探测超时放宽（端口 2s / health 5s） |
| 自杀哨 | `u0_http_bridge.py` | `STRICT_EXIT_GRACE_S/strict_port_mismatch/enforce_strict_bound_port/run_bridge` | strict 且 实绑口≠期望口 → CRITICAL + 2s 宽限 + exit(2)（双保险） |
| 无窗审计 | `start_dev.py`/`bridge_guardian.py` | 各 Popen | 既有 R9-2β 修复回归钉死（T6/r95）；模块9/10 `launcher.py`（工具链，非产品链）与 cherry `BridgeProcessManager`（windowsHide ✓）登记审计结论 |

## 3. 通道 A（红先证两跑）

- 新测试 `tests/test_r93_guardian_strict_bind.py`（8 用例）。
- **RED**（`red_r93.txt`）：6 failed / 2 passed —— T1/T2 功能红（首失即 spawn，16:33 根因）；T3 DID NOT RAISE + 顺延绑 +1 口；T4/T4b/T5 能力缺失。
- T3 精化后补红：`red_r93_t3_refined.txt`（swap presnap 跑 `DID NOT RAISE`；文件 SHA256 还原核验 MATCH）。
- **GREEN**（`green_r93.txt`）：**30 passed**（r93 8 + supervisor 7 + guardian 8 + r95 7）。
- 回归连带：`test_bridge_supervisor.py` 3 用例按三连失语义更新（连带论证见变更档）。

## 4. 活体验证（通道 B / 6a+6b）

- **6a baseline 受控重启**：34776 树 17/17 清洁终止（成员==预期：npm/cmd/dotenv/electron-vite/electron+子树）；新链 31660 就绪：vite 5173 ✓ / api 23334 ✓ / 桥 8770 attach（owner 恒 4232）✓ / module-top 17:09:09 ✓。
  - CDP：9333 为**卡死 socket**（bind 10048、HTTP 拒连、owner 显示已死 23196）→ 新 electron 顺延 **9334** 并已登记 `runtime_ports.json`（/json/version 200）。
  - 全程 watcher 零事件（17:08–17:12 窗口）。
- **6b dev-400 多开全面验证**：就绪（31.7s 全端口 / 47.9s module-top）；**该链零控制台窗口事件**（TSV 权威源）；**无新桥进程**（前后均 4 个，8770 owner 恒 4232）；实例内 blackbox **BRG=IDLE（非 unknown）**（CDP 9733 getSnapshot；KRL=FAILED 如实对应内核下线）；干净关闭（13/13 终止、端口全释放、零残留）。

## 5. 残余风险与未尽

1. dev-100/dev-200/self-iteration 宿主未重启（内存中旧守护仍抖动，17:04:44 仍有 lock_confirm）——建议自然窗口重启加载新代码。
2. CDP 9333 卡死 socket（句柄级残端，本机无 handle.exe；需重启机器或思源工具定位持有者）；当前 CDP 以 9334 可用。
3. kernel 4096 下线为环境性（非本批动作）；GES 500 / KRL FAILED 均为其现象。
4. 6c（touch 洪峰）**主动跳过**：现网旧守护仍抖动，主动加压可能促成旧代码再 spawn 孤儿，收益不抵风险（已由 T1/T2 + 现场事件日志覆盖）。

## 6. craft 候选（只列不写）

- C1「ghost socket 判读」：LISTEN 表项 owner 死 pid + TCP 可连但 HTTP 全超时 → 卡死 socket 三特征；bind 10048 复核；处置需句柄级工具（不入册前先验）。
- C2「器械自检的反事实弹窗」：用 CREATE_NEW_CONSOLE 主动造一个匹配窗口，验证看护类断言非恒真（红先证在"观测类工具"上的形态）。
- C3「锁内复探收养」：跨进程守护误判修复时，锁内二次确认命中即"收养+修正副产物（sidecar）"，而非仅返回。
- C4「三连失门槛标定式」：N=ceil(目标吸收窗口 / poll 周期)，并附实测延迟分布；本单 3=15s/5s。
