# f37 W7-02 SI 私面功能/性能证据

> **性质**：SI 私面（私有桥 28770 + 私有核桩 24096 + 自有 worker）功能/性能证据。
> **不宣称 B7 闭合**；**SI 证据不能替代共享 8770 单窗口验收与人类签收**（H-F37-4 / C-f37-9）。
> 证据根：`test_reports/f37/w7/si/**`；每个 JSON 均带 `self_checks` 与 `red_first`。

## 1. 边界（本次实测）

| 项 | 值 |
|---|---|
| 私有桥 | `127.0.0.1:28770`（`u0_bridge_standalone` 单 PID/standalone） |
| 私有核桩 | `127.0.0.1:24096`（**非 4096**；仅 `/api/health` 200 + `/event` 占位） |
| 共享面 | **8770 / 4096 / baseline 23333 全程不触碰**；前后 owner 集合一致 |
| 账本 | **复制** `modules/模块1_治理事件日志/data/events.jsonl` → `si/ledger/`（10,126 行） |
| 锚点 | **复制** `.anchors/` → `si/anchors/`（87 文件 / 86 json） |
| 真实资产 | 真实账本 sha256 `f1b0867d…` 前后一致；真实 `.anchors`、真实 `data/b7` 均零变化 |
| 窗口 | 无 Electron / 无 dev / 无可见窗（本装置 4 类进程 EnumWindows 命中 = `[]`） |
| 进程 | guard / bridge / worker / stub PID 两两独立；worker `BELOW_NORMAL(0x4000)`，6 线程 |

## 2. 关键数字（2026-10-29 实测；单次运行 ≈ 62 s）

| 判据 | 结果 |
|---|---|
| 单趟 trip1（真实账本副本冷建） | **175 ms**（<2 s） |
| trip1 发射 / 临时账本 delta | **12 条 / +12 行**；12 条全部 `UNVERIFIED` + `R-UNVERIFIED` + `[b7:<basis_key>]` |
| gauge | **`persistentInconsistencies=12` / `supportedCount=0` / `noClaimCount=74`**（anchorCount=86 / unverified=12） |
| 第二趟 trip2 | **44 ms / emitted=0 / 账本 delta=0** |
| healthz | 40/40 = 200；p50 **25.204 ms** / **p99 27.328 ms**（<100 ms） |
| CPU（0 客户端，8 s 长窗） | worker **0.586%** / bridge **0.391%**（<1%；2 s 短窗见 si_perf.json，bridge 有一次 3.9% 瞬时尖峰，长窗均值不受影响） |
| B-B3（精确杀自有 worker） | 20168 → **33140** 新 PID 接管；桥 200；桥 PID 29344 不变；账面 delta=0 |
| A-L4-03 legacy 回滚 | 桥 **200**；healthz **无 b7 块**（未启用 ≠ failed）；未拉 worker；账本前缀 sha 不变、只追加 |

## 3. 证据文件

| 文件 | 状态 | 内容 |
|---|---|---|
| `evidence/si_env.json` | 绿（26 checks） | 隔离/端口/PID/无窗/优先级/healthz b7 11 字段/真实资产零写 |
| `evidence/si_functional.json` | 绿（12 checks） | B-B1/B-B7 功能：单趟、12 条 UNVERIFIED、gauge、第二趟 append=0、lag |
| `evidence/si_perf.json` | 绿（5 checks） | A-L8-03/04：healthz p99、0 客户端 CPU、无 100% 单核 |
| `evidence/si_b3_worker_kill.json` | 绿（5 checks） | B-B3：只杀自有 worker、桥 200、新 PID、桥不重启、无重复注记 |
| `evidence/si_legacy_rollback.json` | 绿（7 checks） | A-L4-03：legacy 200、无 b7、账本只追加、无 B7 注记 |
| `evidence/si_summary.json` | 汇总 | 五案状态 + 数字 + PID + 明确「不替代人类签收」 |
| `evidence/healthz_samples.json` | 原始 | 40 次 /healthz 逐次耗时 |
| `logs/`、`logs_legacy/` | 原始 | guard/bridge/worker/stub 日志与 stderr |
| `ledger/`、`b7/`、`anchors/` | 原始 | 临时账本（含 5 代 manifest 侧车）、B7 侧车、锚点副本 |

复跑：

```powershell
python test_reports/f37/w7/si/tools/si_run.py
```

## 4. 实测发现（对共享 8770 单窗口重要）

1. **桥启动会向账本追加 1 行**：每次桥进程启动 `governance_mark_state_invalidated()` 写 1 条
   `P4-3 进程重启内存态显式失效` 事件（`event_type=状态_标注`，`rationale` 含 `P4-3`，**不含 `[b7:`**）。
   LDR 与 **legacy 启动各 +1 行**都属于该既有行为，不是 B7 发射。共享窗口对账时须单独归因。
2. **worker 首启由桥宿主负责**：`EUREKA_B7_WORKER_HOST` 缺省 `bridge`；W5 guard 的 B7 看护
   （`--b7-guard`）在 `status.json` 从零缺失时**不会 bootstrap**（`expected=false` 不触发 spawn），
   只适合「重启已存在 worker」。本次用桥宿主，B-B3 重启链路成立。
3. `healthz` 采用 v2 envelope：`{"data": {...}}`；`b7` 块在 `data.b7` 内（探针已双层回退）。
4. 临时账本 manifest 随 append 正常轮转（`.manifest.json` + `.1`–`.4`），worker 全程 `integrity=ok`。

## 5. 未闭合项（明确）

- **共享 8770 单窗口验收（W7-03）未执行**；本证据不覆盖 8770、不覆盖 4096、不覆盖 baseline。
- **人类签收未发生**；本目录不构成 B7 闭合（C-f37-9 仅 SI 部分）。
- **真实 eureka 回合 CPU 峰值 <30% 且 5 分钟内回落**：SI 用 tick 注入（非 UI 提示词）驱动 worker，
  未产生真实模型回合；该子项留给共享 8770 单窗口（B-B7 完整口径）。
- W7-01（冻结清单）/ W7-04（R9 交接）/ W7-05（回滚全谱）/ W7-06（收口）未执行。
