# root_pacing 生产部署摘要（2026-11-09 12:35）

> 人类指令：「现在安排，直接重启。做充分验证」。按 §4.15 协同授权执行；**仅重启共享桥 8770**；核 4096/guardian 与 23333 未动。

## 一、重启前现场
- 桥 8770 = PID 22904（旧码，起 11:15:46）。
- 核 4096 = PID 26016（kernel guardian PID 8072 托管，lease ready）。
- 5173 FREE；23333 FREE。
- **F34-E 长驻 guard = 未运行**（无进程、无 pidfile；STARTUP.md 不含该组件）。

## 二、动作
- 校验 8770 owner==22904 且 cmdline 含 `u0_http_bridge` → `taskkill /PID 22904 /F` → 8770 FREE。
- 以 base python 后台无窗启动新桥：`python -m 模块0_核适配层.u0_http_bridge`（PYTHONPATH=modules）→ **新 PID 8400**（12:35:18）。

## 三、部署后验证（只读）
| 项 | 结果 |
|---|---|
| 8770 owner | **PID 8400**（python，起 12:35:18）；sidecar.pid=8400 |
| `/healthz` | **200**（pid 8400） |
| 新路由 `POST /api/u6/signal` 无令牌 | **403**（ModeControlForbidden） |
| 新路由 错令牌 | **403** |
| 新路由 合法 root_pacing | **200 `{delivered:true}`** |
| 新路由 非白名单 kind | **400** |
| 新路由 非 notification 类型 | **400** |
| 既有路由 `/api/capability/semantics` | **200** |
| 核 4096 `/api/health` | **200** `{healthy:true}`；PID 26016 / guardian 8072 未变 |
| 5173 / 23333 | **FREE**（无 dev/人类 Cherry 受影响） |

证据：`test_reports/f35/root_pacing_deploy_20261109.json`、`bridge_restart_20261109.{out,err}.log`。

## 四、观察
- bridge err 日志有一条 b7 心跳陈旧告警（`pid=9952` dead, mtime≥8s）——属既有 b7 看护问题（F3-A 已登记 `persistentInconsistencies=13`），非本次重启引入；不影响桥/核健康。
- 新路由的 400 拒绝在日志中记为 ERROR（探针触发，预期）。

## 五、未完成 / 关键缺口
- **F34-E 长驻 guard 未运行**：它是 `root_repacing` 事件的唯一生产者；STARTUP.md 不含该常驻组件，当前无进程、无现成常驻 launcher。虽有 argparse CLI，但启动它会监控/终止**共享核 4096** 的 eureka 会话（可在其他支线会话上触发终止/起搏），属 **F34 runtime 决策**，本轮**未擅自启动**。
- 因此：**桥侧接线已生产生效；root_pacing 的实机触发仍缺生产者**，需 F34 owner 决定是否常驻启动 guard。
- 渲染层端到端（真实 dev + 真起搏事件 + 听到 root_pacing）未验；属 live/MDLT，未做。

## 六、回滚
- 桥：按 PID 8400 精确终止，回到 §二 前状态需重启用旧码（或保留新码）；核/guardian 未动，无需回滚。

## 七、F34-E guard 启动与稳定性（2026-11-09 12:37–12:44）

- **首启**：PID 2380，保守配置 `--window-ms 900000 --root-mode strict --root-strict-windows 3 --scope-directory D:\eureka_agent --eureka-agent eureka --repacing-retry-ms 5000 --max-root-attempts 42`。
- **首启观察**：running、SSE 连上、decision=none、会话数 100→100；但出现 3 次 `undecidable(blind: stream not connected, lastError=timed out)`（SSE 15s 空闲超时抖动），均 `action=none`、**无任何终止/起搏**。
- **处置**：以 `--sse-read-timeout 120` 重启 guard（仅本 guard 进程）→ **PID 25800**；观察 ~70s：`state=running`、seq 递增（4→16）、`stream.connected=true`、`reconnects=0`、`lastError=null`、**0 新增 undecidable**、decision=none、会话数 100 不变。
- **当前**：guard 常驻 PID 25800；桥 PID 8400；核 4096 PID 26016 / guardian 8072 未动。
- **未做**：真实 root 卡死→终止→起搏→发音 未被人为诱发（避免在共享核制造卡死/终止他路会话）；live/MDLT 出声待真实事件或隔离实例。
- **残余观察**：guard `log_path` 指定文件未生成（stdout/stderr 由本批 out/err 日志捕获）；非阻断。

## 八、现状对齐（2026-11-09 13:00）

- 12:45:17 整机意外关机（Kernel-Power 41），12:52:22 重启；本次部署的 PID（桥 8400/guard 25800/核 26016/guardian 8072）已随重启消失。
- 当前（20:21）共享栈已由他方恢复：桥 8770=3084（新路由在线）、核 4096=20004、guardian 8988；**F34-E guard 仍未运行**。
- 部署代码与测试证据保留；**F35 未全局闭合**。
