# F702 livebackfill L5 — 面-B B1（四类安全阀）+ B3（lease 终态释放）LIVE 腿 · 装置 Manifest

> run = `test_reports/f702/livebackfill/l5/run-20261126T071625Z/`
> 角色 = **live 回填叶**（只补 live 证据，不写产品代码）。判定 owner ≠ 实现者 → 结论 **待独立复核**；叶不宣称点闭合。
> **零产品代码改动**：`modules/**` 未被本 run 写入（mtime 见 `product_mtimes.json`，均早于本 run 本地 15:16）。仅新增本 run 目录资产。

## 一、隔离栈（main-process harness，无 Electron/vite/cdp/api/dev）

| 项 | 值 |
|---|---|
| offset 登记 | **50**（`test_reports/instances/OFFSET_REGISTRY.md`；领用一行；避保留段 1–10 与近期已用槽 11/13/21/41/45/46/47/48/49/64/127/140） |
| B1 专用核 | port **23494**（`start_dev.PROKARYON_SERVER` 启动真实 `session/server.py`；每阀一实例，串行重启；各实例独立 truth DB `b1/<case>/kernel-data/truth.db`） |
| B3 专用核 | port **23495**（真实 `session/server.py`；独立 truth DB `b3/kernel-data/truth.db`） |
| B3 专用桥 | port **8806**（`模块0_核适配层.u0_bridge_standalone`，`EUREKA_KERNEL_BACKEND=prokaryon` → 23495；`/healthz.kernel_backend.base_url` 已核对） |
| 分片 | **单分片 fixed**（`EUREKA_AEP_MODE=fixed` / `MIN=MAX=1`；安全阀/lease 均在分片执行面） |
| 模型 | **`deepseek-flash`**（provider 契约 `Cherry-deepseek/deepseek-v4-flash → deepseek-flash`；key 只读注入 env，未打印/未落盘） |
| 关键受控 env | `EUREKA_AUTOSCALE=0`、`EUREKA_HSG_DISABLE=1`、`EUREKA_SSE_ENTRY_MAX=64`、`EUREKA_SAFETY_CHECK_INTERVAL_S=0.2` |
| 共享面 | 共享核 23336 / 桥 8770 / HSG 8779 / 4096、人类 Cherry 23333 **全程未启、未触、未重启**（本 run 只 bind 23494/23495/8806） |

## 二、与任务书的偏差（**如实披露，非降级**）

1. **V1/V2 用 provider 侧 stall 注入**：V1（无进展）/V2（墙钟）需模型「长时间不动」；真实 deepseek 无法按需冻结，故用**本地 stall 代理**：收 `/chat/completions` 后**立即回 SSE 头，随后不再发 body**（模型侧冻结）。核 / 执行分片 / 安全阀看护 / 事件账本 / lease 全真实；执行面 V1(2s)/V2(3s) 阀按 env 触发 → 唯一 writer 收口。此为任务书允许的「注入慢 runner」之 provider 侧等价故障注入（非进程内 fake）。
2. **B3 会话生命周期经核 HTTP 驱动**：lease 释放语义在核 AEP 执行面（`_terminate_locked → request_terminal → release`），不经桥。故 B3 会话 create/prompt/state 走核 HTTP；**同时起专用桥并核对 `kernel_backend` 指向本核**（桥订阅核 `/api/event`，queue/事件链并存）。此为一点级 live 腿，非全栈 UI 活测。
3. **main-process harness**：无 Electron/vite/cdp/api/dev；纯核 HTTP/SSE/DB 观测。

## 三、轮次（两轮 + 一次强化复跑）

| 轮次 | 内容 | 实际 wall |
|---|---|---|
| `b1`（`l5_live.py b1`） | V1/V2/V3/V4 + step5（无固定轮次上限） | ≈22.1s（5 实例） |
| `v4`（`l5_live.py v4`） | V4 强化：`
delta_sink=1` 真实流式中途 interrupt | ≈6.4s |
| `b3`（`l5_live.py b3`） | lease 终态释放 + 迟到写入 + run2 复活 | ≈12.9s |

> b3 首次尝试（`b3_attempt1_harness_event_id_bug/`）因**测试装置 fixture bug**（迟到写入用了非法 `event_id` 格式 → `EUREKA_BAD_REQUEST`，非被测语义）作废；按 fixture 修正后**全新 b3 复跑**（非改判据/阈值）。首次尝试原始证据原样保留。

## 四、时间墙 / 资源门 / 清场（代码级）

- 代码级时间墙：整轮 `WALL_S=280s`（`threading.Timer` → 清理 + `os._exit(97)`）；单案内层 `bound_s≤90s`。
- 资源门：avail 起 b1≈13091MB / b3≈13061MB（≥6144MB）；各实例串行启动。
- 清场：`taskkill /PID <本实例内核 PID> /T /F`（本 run 自起内核 tree，含其 spawn 的单分片 worker）+ B3 桥 `--stop`（guard path，rc=0）。端口 23494/23495/8806 **全部 FREE**。**不按名清场、不树杀他路**；共享核/桥/HSG/4096 与他路 shard_worker（父 PID 非本 run）未触（见 `cleanup_all.json`、`b3/cleanup.json`、`b1/*/cleanup.json`）。

## 五、证据文件

| 文件 | 内容 |
|---|---|
| `l5_live.py` | 装置（内核/桥起停、stall 代理、DB 读、时间墙、清理） |
| `b1/v1/result.json`、`b1/v2/...`、`b1/v3/...`、`b1/v4/...`、`b1/step5/...` | 各阀逐条原始事件序列 + 终态 + assert |
| `b1/v4_progress/result.json` | V4 强化（流式中途 interrupt；含 part.text.started/delta 证据） |
| `b1/verdict.json`、`b1/v4_verdict.json` | B1 四值与断言汇总 |
| `b3/verdict.json` | B3 四项四值 + run1/run2 原始事件 + lease/时序/迟到写入 |
| `b1/*/cleanup.json`、`b3/cleanup.json`、`cleanup_all.json` | 清场快照（PID/端口/avail/共享面未触） |
| `product_mtimes.json` | 产品文件 mtime（证明未改产品代码） |
| `verdict.md` | 四值判定（叶视角，待独立复核） |
| `harness.log` / `*_console.log` | 原始运行日志 |

## 六、provider / 凭据

`start_dev.read_provider_config()` 读到 key（存在，非空）→ 注入分片 env；key 未打印、未落盘、未写入任何证据文件。模型固定 `deepseek-flash`。
