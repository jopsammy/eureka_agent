# E2 补测叶 — 装置 Manifest（isolated kernel + dedicated bridge + real model）

> run = `test_reports/f702/e/e2live/run-20261126T045041Z/` · 零产品代码改动（仅新增本 run 下测试/证据资产）。
> 判定 owner = E2 补测叶（与实现者同批）→ **待独立复核**。

## 一、隔离栈

| 项 | 值 |
|---|---|
| offset 登记 | **41**（`test_reports/instances/OFFSET_REGISTRY.md`；避开保留段 1–10 与近期已用槽）；领用/释放各一行（见该表） |
| 专用 prokaryon 核 | port **23451**（真核 `start_dev.PROKARYON_SERVER`，独立 truth DB `kernel-data/truth_eureka.db`） |
| 专用桥 | port **8791**（`模块0_核适配层.u0_bridge_standalone`，`EUREKA_KERNEL_BACKEND=prokaryon` → 23451） |
| 无 Electron/vite/cdp/api | 是（不启 dev 前端，纯事件流验收） |
| 模型 | **`deepseek-flash`**（`EUREKA_KERNEL_DEFAULT_MODEL=deepseek:deepseek-flash`；密钥只读注入，见 `provider_check.json`） |
| 会话 | 每个 turn 新建独立 session（`{"agent":"eureka"}`），避免历史累积污染 |
| 共享面 | 共享核 4096 / 桥 8770 / 8792 / 人类 Cherry 23333 **全程未启、未触、未重启** |

## 二、实验臂与 env

| 臂 | kernel env | bridge env | 说明 |
|---|---|---|---|
| **delta**（实验） | `EUREKA_DELTA_SINK=1` | `EUREKA_DELTA_SINK=1` | 生命周形：`part.text.started → delta* → ended` |
| **legacy**（对照） | `EUREKA_DELTA_SINK=0` | `EUREKA_DELTA_SINK=0` | 单条形：首文本 = end-of-stream 单条 `part.text` |

delta 自适应窗口取默认：`start_ms=180 / start_chars=48 / flush_ms=120 / flush_chars=96`（未覆写）。

## 三、轮次（每轮一个进程调用；各自 kernel 独立 DB；串行）

| 轮次目录 | 臂 | kind | n | 用途 |
|---|---|---|---|---|
| `arm-delta-long-d1` | delta | long | 11 | 首可见 p50（delta） |
| `arm-delta-long-d2` | delta | long | 10 | 首可见 p50（delta，合并计 21） |
| `arm-legacy-long-l1` | legacy | long | 11 | 首可见 p50（legacy 对照） |
| `arm-legacy-long-l2` | legacy | long | 10 | 首可见 p50（legacy，合并计 21） |
| `arm-delta-short-s1` | delta | short | 10 | 短回复 delta≈0 + 写放大工作负载短段 |
| `arm-legacy-short-s1` | legacy | short | 10 | 写放大工作负载短段（对照） |
| `arm-delta-long-smoke*` | delta | long | 1–2 | 装置自检（不计入统计；保留原始帧） |

## 四、提示词

- **长回复**（首可见 + 写放大长段）：`请严格按下列格式输出，不要添加任何解释：第一行只写 E2START，随后输出约 55 个用空格分隔的英文单词，最后一行只写 E2END。`（约 300–400 字输出，足够触发 delta 生命周期）
- **短回复**（短回复 + 写放大短段）：`请只回复两个字：好的`

## 五、时间墙 / 资源门（代码级）

- 整轮（单进程调用）`WALL_S=285s` watchdog（超墙 `TIMEOUT` + finally 清理 + `os._exit`）；单 case `CASE_S=115s`；stall `30s`。
- 资源门：`avail ≥ 6144MB`（起栈前实测 ≈ 16.5GB）；本进程 `RSS ≤ 1GB`（逐 turn 检查）；串行启动。
- 清场：bridge `--stop`（按 guard path，rc=0，guardKilled+bridgeKilled）+ kernel 精确 `taskkill /PID /T /F`；端口 FREE 复核。

## 六、文件清单（本 run）

| 文件 | 内容 |
|---|---|
| `e2live.py` | 采集装置（原始 socket SSE + DB 重建 + 时间墙） |
| `aggregate.py` | 聚合（p50/p95、短回复、写放大、fencing）→ `stats.json` |
| `time_anchor.md` | 时间锚定义 + 采集修正说明 |
| `ports_snapshot.json` | 清理前后端口快照 + 残留进程检查 |
| `provider_check.json` | provider 凭据可用性与注入路径（不含 key） |
| `stats.json` | 全部统计与四值判据 |
| `verdict.md` | 判定（待独立复核） |
| `arm-*/summary.json` | 每轮各 turn 原始样本 + DB 事实 |
| `arm-*/turn_XX_frames.json` | 每 turn 客户端收到的全部 SSE 帧（含 `_rx` 时间戳） |
| `arm-*/kernel.log` / `bridge_logs/*` | 核/桥原始日志 |
| `arm-*/kernel-data/truth_eureka.db` | 每轮独立核真相 DB |
| `arm-*/cleanup.json` | 每轮清场证据（PID + 端口 FREE） |
