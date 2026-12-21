# C3-FIX 实现段（P2）

> 写面：`T-adapter`（`u0_kernel_adapter.py`）+ `T-bridge`（`u0_http_bridge.py`）。
> 未写 `public/**`；未改 A3 mapper / execution / event_port / router / http_api。

## adapter（`modules/模块0_核适配层/u0_kernel_adapter.py`）

| 行 | 改动 |
|---|---|
| `3331-3332` | 新增 `_TERMINAL_STATE_VIEW_OPTIONAL_KEYS` / `_TERMINAL_VIEW_OPTIONAL_KEYS = ("run_start_seq",)`——**可选白名单**，不并入必填键集（避免旧载荷缺键即 503）。 |
| `4031-4040` | `_tx_validate_terminal_view`：unknown 检查纳入 optional；`run_start_seq` 若在场校验 `int(非 bool)>=0` 或 `null`。 |
| `3976` | `_tx_terminal_view_from_event`：事件 `data` 携 `run_start_seq` 时搬运（缺失不新增键）。 |
| `4246-4255` | `_tx_validate_state_view`：unknown 检查纳入 optional；`run_start_seq` 类型校验同上。 |
| `4419` | `_tx_state_from_compat`：compat body（真实核 `SessionMeta.frame()` 顶层）携 `run_start_seq` 时透出（原实现丢弃）。 |

- **严格性保持**：其它未知键仍 503；`run_start_seq` 只是**新增可选**，不要求存在。

## bridge（`modules/模块0_核适配层/u0_http_bridge.py`）

| 行 | 改动 |
|---|---|
| `5875-5926` | 新增核值缓存 `_kernel_run_start_seq*`（有界 10000）+ `_bp4_valid_run_start_seq` + `_resolve_run_start_seq`（**核值优先 → BP-4 回退 → None**）。 |
| `5815` | `_bp4_run_start_seq_reset` 联动清核值缓存（测试隔离）。 |
| `4929-4950` | `_bp3_run_scope` 改用 `_resolve_run_start_seq`（核值优先，BP-4 回退，两者皆无 `None`；不伪造 0）。 |
| `6427` | prompt 新 run：清空该 session 核值缓存（旧 run 核值不沿用）。 |
| `7189-7201` | `_handle_native_session_state`：核值优先、BP-4 回退；合法核值写缓存，缺失/None 清缓存回退；terminal 子视图同口径。**不新增第二个 `/state` 预读**。 |

## 关键语义

- **m5 不复活白付**：核值只在**显式 `/state` 出口**缓存；终态 `observe` 期不读 `/state`（实测 0 次）。
- **m3 不伪造 0**：核值与 BP-4 皆无 → `run_start_seq=null`，`_bp3_run_scope` 返回 `None`，tracker 不按 session 封口。
- **C1 不回退**：`fetch_session_busy` 未触碰。

## sha256（写后）

- `u0_kernel_adapter.py` = `C7840D8A59854710FA5A4380B187593C60CFEC695370A0D3564AAA4F224F30DF`
- `u0_http_bridge.py` = `1EBA8CB42082627C54DB1A392F011EFBE1DACF252D620F36B44DB119ED89AAEB`
- 写前 = adapter `1D173353…A16FEF` / bridge `33FFFFEC…BF1D3A9`（见 `p0/pre_edit_sha256.json`）。

## 未触碰证据

- `public/schema/**`（3 文件）sha256 与写前**逐字节一致**。
- `session/router.py`、`session/http_api.py` sha256 与写前一致。
- `session/execution.py` sha 变化 = **并行支线 T-exec/E2** 编辑（mtime `2026-11-26T04:18:36Z`，本叶未 `edit`/`write` 该文件；本叶写面仅 adapter/bridge + 证据目录）。
