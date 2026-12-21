# C3-FIX / G12 `run_start_seq` 采信解铃 — VERDICT（判定 owner ≠ 实现者：**待独立复核**）

> 叶：F702 面-B · C3 后续「同批修复叶（C3-FIX）」。写面 `T-adapter` + `T-bridge`。
> run：`test_reports/f702/c/c3fix/run-20261126T041702Z/`
> 唯一入口：全部正式执行经 `test_reports/_harness/test_entry_adapter.py`。
> **总判：`已闭合`（机制级 + live；待独立复核）** —— 字面采信已解：native 503 白名单缺口修复；
> 真实核 compat 帧 `run_start_seq` 不再被丢弃；桥终态判定核值优先、BP-4 回退、两者皆无不封口；
> 终态判定 `/state` 预读 = 0；C1/R15/BP-4/A3/E12 回归全绿。

## 1) P0（改前取证）

- **native 503 原文**（`p0/f40_p0/`，`p0.json`）：
  `503 {"error":{"name":"BridgeNativeError","code":"EUREKA_NOT_READY","message":"TX_UNAVAILABLE: /state 契约不变量违反: [\"未知键: ['run_start_seq']\"]",...}}`
- **两 KEYS 完整键集**：`_TERMINAL_STATE_VIEW_KEYS` 18 键 / `_TERMINAL_VIEW_KEYS` 22 键，均**不含 `run_start_seq`**。
- **真实核 `/state` 形态**：module-i `RouterService.state()` → `SessionMeta.frame()` = **compat 帧**，键 17 个，**含 `run_start_seq`**，`native_markers_present=[]`。
  - 因此**真实 compat 路径改前不会 503**（200），但 adapter `_tx_state_from_compat` **丢弃**该字段
    （`adapter_on_real_compat_frame.has_run_start_seq_in_view=false`）→ 桥无法采信核值。
  - 结论：C3 上轮「真实核 /state 带该字段即 503」的表述**需校正**——503 仅发生于 **native 注入**；
    真实 compat 的问题是**丢值**。两种缺陷本次均修复（native 白名单 + compat 透出）。

## 2) 改动行号 + diff 摘要

见 `p2/impl.md`。摘要：
- adapter：`_TERMINAL_*_OPTIONAL_KEYS`（3331-3332）、两处 unknown 检查纳入 optional + 类型校验（4031/4246）、
  terminal-event 搬运（3976）、compat 搬运（4419）。
- bridge：核值缓存 + resolver（5875-5926）、`_bp3_run_scope` 核值优先（4929）、
  prompt 清缓存（6427）、`/state` 出口核值优先（7189-7201）、BP-4 reset 联动清缓存（5815）。
- **产品改动仅两文件**；`public/**`、A3 mapper、execution/event_port/router/http_api **未改**。

## 3) m1–m7 四值 + 证据

| 指标 | 判据 | 四值 | 证据 |
|---|---|---|---|
| **m1** native 注入 `/state` 带 `run_start_seq=5` | adapter 200 且值透出 | **PASS** | `p3/f40_green2`：`m1a={status:200,run_start_seq:5}` |
| **m1b** 真实 compat 帧带 `run_start_seq=5` | 200 且值透出（旧：丢弃→null） | **PASS** | `p3/f40_green2`：`m1b={status:200,run_start_seq:5}` |
| **m2** 终态判定采信核值 | 核=5 覆盖 BP-4=40 → `rs5` | **PASS** | `p3/f40_green2`：`m2={scope:rs5,bp4:40,kernel:5,preferred:kernel}` |
| **m3** 核值缺失→BP-4；两者皆无→不封口 | fallback / null / no seal | **PASS** | `p3/f40_green2`：`m3a={run_start_seq:40,scope:rs40}`；`m3b={run_start_seq:null,scope:null,no_session_seal:true}` |
| **m4** 12/12 非 null | BP-4 构造 + compat 核值构造各 12 | **PASS** | `p3/f40_green2`：bp4 `12/12`、kernel `12/12`，`all_match_expected=true`，terminal 各 12 |
| **m5** 终态判定 `/state` 预读次数 = 0 | observe 期 0 | **PASS** | `p3/f40_green2`：`m5={state_calls_during_observe:0,scope:rs5}` |
| **m6** C1/A3/E12/R15/BP-4 回归 | 全绿 | **PASS** | 见 §6 |
| **m7** live：真实核 `/state` 直连 | 隔离核 + 真实 `/state` + adapter 200 且值透出 | **PASS** | `p3/f40_live`：真实 prokaryon 核 pid 6824 / 7 shards / `healthz 200`；`/state 200` 含 `run_start_seq=0`；`adapter_direct.ok=true,run_start_seq=0`；finally 端口 23460 与 7 shard 口全 closed，PID 全 gone |

## 4) 红先证（两跑制）

- **RED（改前，`p1/f40_red/red/red.json`）**：3/3 反事实均为 `AssertionError`：
  - `m1a`：native → **503**（`未知键 ['run_start_seq']`）；
  - `m1b`：compat → 200 但 `run_start_seq=None`（被丢弃）；
  - `m2`：`_bp3_run_scope` 取 **`rs40`**（BP-4），而非核值 `rs5`。
  `all_red=true`（判据非恒真）。
- **GREEN（改后，`p3/f40_green2`）**：同上三条全转正（m1a=200/5、m1b=200/5、m2=rs5），且 m3–m5 全绿。

## 5) live 实测（m7）

- 隔离 prokaryon 核：**独立端口 23460 + 独立 truth DB + 独立日志**，`EUREKA_GATEWAY_WRITE_URL`/`TOKEN`/
  `KERNEL_BACKEND` 已剔除（自身 inline gateway），`EUREKA_COLD_CONSUMER=0`；无 provider key（仅建会话 + 只读 `/state`，不触发模型）。
- 结果：`healthz 200 ready`（7 shards，elapsed 2.56s）；`POST /session` 201；`GET /session/<id>/state` **200**，
  原始键含 `run_start_seq=0`；adapter `fetch_session_state` **200 不异常**、`run_start_seq=0` 透出。
- 收尾：`taskkill /PID <kernel> /T /F`；核口 23460 与 7 个 shard 口（9338…9362）**全部 closed**，相关 PID **全部 gone**；
  未触碰共享核/桥（无共享面重启）。
- 备注：`kernel.err.log` 尾部 `ConnectionResetError` = 关闭期连接被重置，属 teardown 噪声（端口/PID 已核实清零）。
- `OFFSET_REGISTRY.md` 已登记（offset 127 / kernel-only 23460）并随后释放。

## 6) m6 回归（全部 PASS，经唯一入口）

| 套件 | 结果 | 证据 |
|---|---|---|
| R15 run scope `test_r15_run_scope_terminal.py` | **PASS**（green 全绿 + red-before 非恒真） | `p3/f40_r15` + `p3/r15_assert/` |
| BP-4 `test_u0_bridge_run_start_seq.py` | **PASS**（6 green / 7 red non-tautological） | `p3/f40_bp4` + `p3/bp4_assert/` |
| C1 定向 busy `c1_probe.py green` | **PASS**（qc=1 / 395B / p50≤1.072ms） | `p3/f40_c1` |
| A3 桥映射 `test_u0_http_bridge.py` | **PASS**（37.1s） | `p3/f40_a3` |
| E12 复活 `test_run_revival.py` | **PASS** | `p3/f40_e12` |

## 7) 残余 / 未闭合

- **判定 owner ≠ 实现者**：本 verdict 为**实现者自证**，标「**待独立复核**」；结论闭合由复核/人类裁决。
- **C3 上轮 latent-503 表述校正**：真实 compat 路径改前不 503（仅丢值）；native 注入才 503。已如实记录（§1）。
- **核值缓存时点语义**：核值来自**显式 `/state` 出口**（UI/读面），不在 prompt 前采信（pre-prompt 核值 = 上一 run 起点，故不采）；
  终态判定不预读。若某 run 期间桥从未收到 `/state`，则回退 BP-4（符合「核值缺失→回退」）。
- **live 仅覆盖无需 prompt 的 `/state`**：真实 run 内 `run_start_seq` 随 `_begin_new_run_locked` 更新的端到端
  「UI 读→终态 runId」全链 live 未在本叶覆盖（需 provider/prompt），属**面-D/面-E 接续**范围。

## 8) 未触碰证据

- `public/schema/terminal/session_state_view.schema.json`、`terminal_view.schema.json`、`prokaryon/event_envelope.schema.json`
  sha256 与写前**逐字节一致**（`p0/pre_edit_sha256.json` vs `p4/post_edit_sha256.json`）。
- `session/router.py`、`session/http_api.py` sha256 与写前一致。
- `session/execution.py` sha 变化 = **并行支线 T-exec/E2**（mtime `2026-11-26T04:18:36Z`）；本叶未 `edit`/`write` 该文件。
- 本叶产出仅位于 `test_reports/f702/c/c3fix/run-20261126T041702Z/**` + 变更档 `.trae/documents/20261126_模块0_C3FIX_runStartSeq采信解铃.md` + `OFFSET_REGISTRY.md` 登记行。

---
**状态：`已闭合`（机制级 + live m7；`待独立复核`）。**
