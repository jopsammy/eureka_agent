# F702 livebackfill L2 — live 回填叶 装置 Manifest（A5 / C1 / C2 live 腿）

> run = `test_reports/f702/livebackfill/l2/run-20261126T054829Z/`
> **零产品代码改动**（`modules/**` 未改；仅新增本 run 下测试/观测/证据资产）。
> 判定 owner = 本 live 回填叶（与实现者同批）→ 结论 **待独立复核**；叶不宣称 A5/C1/C2 闭合。
> **发现真实缺陷：A5 live 腿被真实核冷启动自死锁阻断（详见 verdict.md + minimal_repro_a5.json）。**

## 一、隔离栈（专用核 + 专用桥）

| 项 | 值 |
|---|---|
| offset 登记 | **45**（`test_reports/instances/OFFSET_REGISTRY.md`；领用/释放各一行） |
| 专用 prokaryon 核 | port **23455**（`kernel_instrumented.py` 启动真实 `session/server.py`；独立 truth DB） |
| 专用桥 | port **8795**（`模块0_核适配层.u0_bridge_standalone` → `EUREKA_KERNEL_BACKEND=prokaryon`） |
| 独立 truth DB | `live/kernel-data/truth_eureka.db`（+ aep_lease/outbox/event_sequence；本 run 独立） |
| 模型 | `deepseek-flash`（`EUREKA_KERNEL_DEFAULT_MODEL=deepseek:deepseek-flash`；api_key 只读注入，未打印/未落盘） |
| 无 Electron/vite/cdp/api/dev | 是（纯核+桥+事件/HTTP 观测） |
| 共享面 | 共享核 23336 / 桥 8770 / 8779 / 4096、人类 Cherry 23333 **全程未启、未触、未重启** |
| SSE 入口容量 | 核 `EUREKA_SSE_ENTRY_MAX=512`（C4b 默认 48；为允许 S=100 的隔离实验容量，不改产品默认） |

## 二、观测装置（零产品改动）

- `kernel_instrumented.py`：import 真实 `server.py` 运行，在**本进程运行时**只读补丁 `RouterService._refresh_global_round / _fetch_events_multi_direct / state` 与 `SessionMeta.frame`，把事件写 `live/kernel_obs.jsonl`；并（仅 debug）用 `faulthandler` 每 10s dump 线程栈到 `live/kernel_fault.txt`。
- `l2_live.py`：A5 + C1 编排（起隔离栈、S 路全局 SSE、DB terminal 对账、/state 定向读、adapter 语义）。
- `l2_c2.py`：在**真实 truth DB 快照**（sqlite backup 一致性拷贝）上测 catch_up/热读/回压/router readmodel。
- `minimal_repro_a5.py`：A5 缺陷确定性最小复现（coalesce=1 冷启动自死锁 vs coalesce=0 对照）。

## 三、时间墙 / 资源门（代码级）

- A5+C1 整轮 `WALL_S=285s`（threading.Timer → cleanup + os._exit(97)）；单案 `CASE_S=120s`。
- C2 整轮 `HARD_S=115s`。
- 资源门：`avail>=6144MB`（起栈实测 ≈12.5–13.5GB）；本进程 RSS<=1GB（未超）。
- 清场：仅按本 run 自起 PID —— bridge `--stop`（guard/bridge 精确 PID，rc=0）+ kernel `taskkill /PID /T /F`；端口 23455/8795 FREE 复核。**不按名清场**；他路 shard_worker/server.py 进程（父 PID 非本 run）未触。

## 四、臂 / 结果文件

| 文件 | 内容 |
|---|---|
| `live/a5.json` / `live/summary.json` | A5 S 档表（10/20/50/100）：accepted / 上游刷新率 / 驱动线程 / 投递 / 断流 |
| `live/c1.json` | C1：query_count / 响应字节 / keep-alive & new-conn & adapter 时延 / 语义 5 项 |
| `live/kernel_obs.jsonl` | 核内观测（refresh_round / direct_multi / state_read / frame） |
| `live/kernel_fault.txt` | faulthandler 线程栈（揭示 A5 死锁：router.py:1421/1520） |
| `live/kernel.log` / `live/bridge_logs/*` | 核/桥原始日志 |
| `live/kernel-data/truth_eureka.db` | 本 run 独立真实核 truth DB（A5 4 turn + C1 busy/terminal + 103 session） |
| `live/cleanup.json` | 清场证据（PID + 端口 FREE + bridge --stop rc） |
| `c2/c2.json` / `c2/truth_snapshot.db` | C2 真实 truth DB 快照 + catch_up/热读/回压/router readmodel 判据 |
| `minimal_repro_a5.json` | A5 缺陷确定性复现（A hung / C 不 hung） |
| `prereg.json` | 预注册（mtime 早于采样，CP-iter-G1） |

## 五、provider / 凭据

`start_dev.read_provider_config()` 读到 `Cherry-deepseek.options.apiKey`（存在）→ `build_prokaryon_kernel_env()` 注入分片 env；key 未打印、未落盘、未写入任何证据文件。模型固定 `deepseek-flash`。
