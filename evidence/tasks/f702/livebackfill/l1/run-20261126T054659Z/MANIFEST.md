# F702 面-B · A1/A2 live 腿 — 装置 Manifest

> run = `test_reports/f702/livebackfill/l1/run-20261126T054659Z/`
> 叶：live 回填叶（**只补证据，不写产品代码**）。判定 owner ≠ 实现者 → **待独立复核**。
> 结论：A1 四项 + A2 五项 **live 全 PASS**（实现者/叶视角；见 `verdict.md`）。

## 一、隔离栈（无 Electron）

| 项 | 值 |
|---|---|
| offset 登记 | **47**（`test_reports/instances/OFFSET_REGISTRY.md`；避开保留段 1–10 与近期已用槽 11/13/21/41/64/127/140）；领用/释放各一行 |
| 专用 prokaryon 核 | port **23471**（`start_dev.PROKARYON_SERVER`；独立 truth DB `round-*/kernel-data/truth_eureka.db`） |
| inline gateway | 核进程内 `WriteGateway`（`127.0.0.1:0` 临时口，每轮不同；m1 采样目标） |
| 专用桥 | port **8793**（`模块0_核适配层.u0_bridge_standalone`，`EUREKA_KERNEL_BACKEND=prokaryon` → 23471） |
| 无 dev/electron/vite/cdp/api | 是（纯事件流 + /state 验收） |
| 模型 | **`deepseek-flash`**（`EUREKA_KERNEL_DEFAULT_MODEL=deepseek:deepseek-flash`；密钥只读注入 env，不打印不落盘） |
| 会话 | 每 round 预建 N 个独立会话（`POST /session`，model=`deepseek:deepseek-flash`），各发 1 条短提示词 |
| 共享面 | 共享核 23336 / 桥 8770 / HSG 8779 / 人类 Cherry 23333 / f42 offset11 **全程未启、未触、未重启** |

## 二、受控条件

- **关闭 AEP 自适应缩容**（`EUREKA_AUTOSCALE=0`）：否则 7 shard 在少数会话下会缩容
  `drain/migrate`，在空闲窗内产生与 A1 SSE 循环无关的连接 churn，并把进行中的 turn
  收口为 `interrupted`。A1 修复面（`session/http_api._serve_sse` + `RouterService` coalesce
  keep-alive）与 autoscaler 正交；关闭后 21/21 终态均为 **`completed`**（real model，assistant 21/21）。
- **A1 SSE 单流直连核** `/api/event`（全局，无 session 过滤）——A1 修复面在核内 SSE 循环；
  直连可把 m1 归属隔离到「核进程自身 → gateway」的 loopback 连接。
- **m1 空闲窗在桥启动之前**度量（仅核 + 探针），排除桥侧流量对 m1 的污染。

## 三、轮次（串行，各自独立核+桥+DB；端口复用前已确认 free）

| 轮次 | n | 空闲窗 | 用途 |
|---|---|---|---|
| `round-r1` | 11 | 30s（m1 主判据） | A1 单流 11/11 + A2 11 样本 |
| `round-r2` | 10 | 5s（m1 辅） | A1 单流 10/10 + A2 10 样本 |
| 合计 | **21** | — | A1 21/21；A2 n=21 |

## 四、提示词

`请只回复两个字：好的`（短回复；真实 deepseek-flash 返回「好的」）。

## 五、时间墙 / 资源门（代码级）

- 整轮 `WALL_S=282s` watchdog（超墙 `TIMEOUT` + finally 清理 + `os._exit(97)`）；单 case `CASE_S=110s`；stall 30s。
- 资源门：`avail ≥ 6144MB`（start r1≈13.4GB / r2≈13.4GB）；本进程 RSS≤1GB；串行启动。
- 清场：bridge `--stop`（按 guard path，rc=0）+ kernel `taskkill /PID /T /F`（本自起 PID）；端口 FREE 复核（含 gateway 口）。无树杀/无按名清场/不重启共享面。

## 六、文件清单（本 run）

| 文件 | 内容 |
|---|---|
| `l1_live.py` | 采集装置（核+桥起停、SSE、连接采样、真模型 prompt、/state、投影计时、时间墙） |
| `aggregate.py` | 合并 r1+r2 → `verdict.json`（A1 四项 / A2 五项四值） |
| `verdict.json` / `verdict.md` | 判据与四值（叶视角，待独立复核） |
| `time_anchor.md` | 时间锚定义（含 e2e vs projection 口径分离） |
| `ports_snapshot.json` | 清理前后端口快照 + 共享面未触 |
| `round-r1/**` / `round-r2/**` | 每轮 manifest/kernel.log/bridge_logs/sse_frames/summary/cleanup/kernel-data(truth DB) |
| `recon-smoke/**` | 装置自检（n=1，不计入统计；保留原始帧） |

## 七、器械自检

- SSE 单流确实建立（`status_line=HTTP/1.1 200 OK`）；21 个 `session.terminal` 帧被同一（分轮各一）核流收到。
- DB 事实独立核验：21 `session.created` + 21 `message.user` + 21 `message.assistant` + 21 `session.terminal`（全 `completed`）。
- m1 采样：r1 baseline 15 → seen 15（30s 内 0 新端口）；gateway 口为核进程自持（非公共口），已记录。
- /state 200 来自真实桥 HTTP（非进程内替身）；14 标记解析用真实 durable 事件 data + live /state body。
