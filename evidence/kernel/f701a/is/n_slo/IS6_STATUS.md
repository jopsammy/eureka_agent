# F701-a-IS · IS-6（live N/SLO）状态与判定（2026-11-15）

> **结论（一句话）**：IS-6 **未完成** —— dev-53 已起但 CDP 不可用；唯一现成 live N 装置（MB 的 `run_n_scan_live.py`）**跨实例写入了 dev-52 私有 DB**，被立即停止并还原；因此 **N/SLO 全部 `undecidable`**，**不得**用 MB 数据冒充 IS 证据。

## 1. 实际执行轨迹（时间序）

| 步骤 | 做法 | 结果 | 证据 |
|---|---|---|---|
| 1 | FREE 实测 + 端口预检（5226/9386/23386） | 全 FREE；avail 14368.6MB | 本文件 §6 |
| 2 | 领用 offset 53（append `OFFSET_REGISTRY.md`） | `IN USE` 行已追加 | `test_reports/instances/OFFSET_REGISTRY.md` |
| 3 | `dev_up_53.py`（`start_dev.py --no-kill`，无窗，detached） | **PASS**，23.9s，三端口 LISTEN | `dev/dev53_boot.json` |
| 4 | 复用 MB live 装置 dry-run（`--n 10 --runtime-ports dev-53`） | **发现装置缺陷**：seed 硬编码写入 `instances/dev-52/.../agents.db`（8430→10 行） | `_dry.json`（`seed.before/after`） |
| 5 | **立即停止使用该装置** | 从装置自带 backup 还原 dev-52 DB（sha256 `6b9d96…`，行数 8430 复原） | 现场校验（sqlite count） |
| 6 | 复查 dev-53 | dry-run 在 `reload_ready` **stall 30s → wall_exceeded（已落盘）**；另尝试 `GET :9386/json/version` / `:23386/` 各 **15s 超时（未落盘留痕 ⇒ 该点 `当前不可判定`）** | `_dry.json`；§6 |
| 7 | 收尾 `dev_down_53.py` | **CLEANUP PASS**：本实例端口清零；共享 4096/8770/23333 owner 不变 | `dev/dev53_cleanup.json`（down 脚本输出） |

> **装置缺陷（已登记，不修别人的支线）**：`test_reports/f701a/mb/n_scan/live/seed_sessions.py` 的 DB 路径**不随 `--runtime-ports`**；对 offset 53 运行会**写 dev-52 的私有 DB**。这违反「跨实例/跨支线不写他人证据域」纪律，故**拒绝使用**。

## 2. N/SLO 判定（V4=A 阈值）

| N | rendered_nodes（实测参照） | 路径 | IS-6 判定 | 理由 |
|---|---|---|---|---|
| 10 | 10 | iso | `undecidable(device_rejected_cross_instance_write)` | 无合规 live 装置；且现成装置仅 7 样本（<21） |
| 20 | 20 | iso | 同上 | 同上 |
| 50 | 50 | iso | 同上 | 同上 |
| 100 | **65** | iso（`path=true`） | `undecidable(rendered_capped_at_65)` | 产品 `MAX_SUBTREE_NODES=64` + root ⇒ 结构上不可达 N=100 |
| 160 | **65** | iso（`path=true`） | 同上 | 同上 |
| 200 | **65** | iso（`path=true`） | 同上 | 同上；且 `fallback-large` live 不可达（未触发） |

**FPS**：参照实测 110.5–118.8 Hz（非 60Hz）⇒ SLO 比较 `undecidable(display_refresh_coupling)`；**不得**写「性能达标/不达标」。

**状态-only 突发（R1–R10 live）**：`undecidable(no_state_only_injection_surface)` —— 装置样本自报 `state_only_injection="unavailable"`（`dirty_nodes_reason=no_state_only_injection_surface`）。R1–R10 的**产品实现实测**在 jsdom 侧已完成（`view_probe/r1r10_good.json`），但**非 live**。

**终止最小终态**：`undecidable(no_confirmed_terminal)` —— 当前共享桥未暴露已确认 terminal 事件；**不得伪造**。

## 3. 参照数据（MB live，dev-52；**只读引用，不是 IS 证据**）

来源：`test_reports/f701a/mb/n_scan/live/n_scan_live_N*.json`（`env_id=594cc592`，每档 n=7，warmup 2 不计）；机器提取见 `mb_live_reference.json`。

| N | rendered | path | fps p50/p95 | long task 条数 | commit p50/p95 (ms) |
|---|---|---|---|---|---|
| 10 | 10 | true | 118.42 / 118.76 | 1 | 17.0 / 24.6 |
| 20 | 20 | true | 117.62 / 117.94 | 6 | 17.2 / 24.7 |
| 50 | 50 | true | 113.74 / 114.89 | 12 | 22.0 / 27.0 |
| 100 | 65 | true | 110.74 / 112.02 | 14 | 17.6 / 26.4 |
| 160 | 65 | true | 110.63 / 112.06 | 14 | 20.7 / 42.7 |
| 200 | 65 | true | 110.48 / 111.17 | 14 | 19.9 / 33.2 |

> 用法限制：① 样本 n=7 < 21 ⇒ 即便引用也 `UNDECIDABLE(insufficient_samples)`；② 不是本支线证据（`env_id` 属 MB/dev-52）；③ 只用于解释「为什么 N≥100 判 undecidable」。

## 4. 允许说的 / 不允许说的

| 允许 | 不允许 |
|---|---|
| 「N≥100 结构上被 64 子孙上限截断，rendered=65（参照实测）」 | 「N=200 已测」「fallback 路径已验证」 |
| 「FPS 与显示刷新耦合（110–119Hz），SLO 比较不可判定」 | 「性能已达标 / 已不达标」 |
| 「live 状态-only 注入面不存在」 | 「R1–R10 已 live 证明」 |
| 「IS-6 未完成」 | 「IS-6 PASS」 |

## 5. 残余与下一步（交 PL）

1. **需要合规装置**：把 seed 的 DB 路径参数化（或由 runtime_ports 推导实例目录），并加 `--samples N`（≥21）；**该改动属 MB 支线文件，须 MB/PL 授权**，本叶不越界修改。
2. **需要 eureka 开关 + CDP 健康门**：dev-53 出现 TCP 假就绪（端口 LISTEN / HTTP 超时）；装置前置门须加 `/json/version` 与 `/health` 双健康检查。
3. **需要 terminal 事实源**：BP `/state` 或事件流暴露 confirmed terminal，才可做 IS-5 live 顺序断言。
4. 若 PL 允许，可在下一轮以**合规装置**重跑 N=10/20/50（21 样本）；N≥100 仍应 `undecidable(rendered_capped_at_65)`。

## 6. 器械自检与现场事实（可复算）

| 项 | 值 |
|---|---|
| avail（领用前） | 14368.6 MB |
| offset 53 端口（领用前） | 5226/9386/23386 全 FREE（bind 测试） |
| dev boot | `DEV_READY offset=53`，`elapsed=23.9s` |
| dev-53 CDP | dry-run `reload_ready` stall 30s → `UNDECIDABLE(wall_exceeded)`（已落盘）；随后一次性 `GET :9386/json/version` / `:23386/` 15s 超时（**未落盘留痕 → 该点 `当前不可判定`**，不据此断言「CDP 不可用」） |
| dev-52 DB 事件 | before `sessions_total=8430` → 装置 seed 后 `10` → 还原后 `8430`（backup sha 校验） |
| 清理 | `CLEANUP PASS still={} shared_same=True` |
| 本叶写面 | 仅 `test_reports/f701a/is/**` + `OFFSET_REGISTRY.md` append + `subs/*` append；**未改 MB 装置文件** |

## 7. GN-004 复审（轻量；不自批）

| 项 | 值 |
|---|---|
| task_id | `ses_e211d8ef3ffeX1ezrxJROmVS8s` |
| 结论 | **警示放行**（CAUTION-PASS）；HARD 0 / SOFT 3 / INFO 6 |
| 报告 | `test_reports/f701a/is/gn004/gn004_is6_r8_review.md` |
| S-01 处置 | 已改判：以**已落盘**的 `wall_exceeded` 为主因；CDP HTTP 超时**未留痕** → `当前不可判定`（本文件 §1 行 6 / §6 已同步） |
| S-02 处置 | `OFFSET_REGISTRY.md` 追加 **CORRECTION** 行（实际端口 5226/9386/23386；证据 `n_slo/dev/cleanup_52.json`；boot 日志字段沿用模板，实际日志 `dev53_stdout.log`）；原行保留不删 |
| 未独立验证项 | 6 项（见 GN-004 报告）；不替代人类 V4 |

## 8. 变更区（append-only）

> v1（2026-11-15，IS lead）：IS-6 首轮尝试；判定 `undecidable`；登记装置跨实例缺陷与 dev-53 reload stall。
> v2（2026-11-15，IS lead，GN-004 后）：S-01 改判（wall_exceeded 为主因、CDP 超时未留痕）；S-02 registry 更正行；新增 §7 GN-004。
