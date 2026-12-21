# TX-MAP（W10 第 1 项）· adapter `session.terminal` 映射修复（叶交付报告）

> 叶：TX-MAP。日期：2026-11-16。角色：叶（**未自闭合**；M2 组级契约持有者为上级）。
> 上游证据：BP-3 独立复核 `ses_e1bfaa842ffe1U1DKpvo5Mumx8`（FC-BP-3 3e 未满足）。
> 写面：`modules/模块0_核适配层/u0_kernel_adapter.py`（仅映射段/私有 helper）+ 新增
> `modules/模块0_核适配层/test_u0_terminal_mapping.py` + 本证据目录。
> 禁止面：`public/**`、`u0_http_bridge.py`、模块i、dev/live、共享核/桥重启 → **均未触碰**。

## 〇、写面合规

| 项 | 内容 |
|---|---|
| 修改（最小映射段） | `modules/模块0_核适配层/u0_kernel_adapter.py` |
| 新增 | `modules/模块0_核适配层/test_u0_terminal_mapping.py` |
| 证据 | `test_reports/f701a/tx/tx_map_20261116/**` |
| **未写** | `public/**`、`u0_http_bridge.py`、`u0_bridge_standalone.py`、`modules/模块i_EurekaProkaryon/**`、dev/live |
| 是否触碰禁止写面 | **否** |

守恒指纹（收尾时点）：

| 文件 | size | mtime | sha256 |
|---|---:|---|---|
| `u0_kernel_adapter.py` | 188615 | 2026-11-16 19:41:09 | `6157904b48f4274f206cff7edf28e9921666c851a1e4a69fee7bca2e59093708` |
| `test_u0_terminal_mapping.py` | 19996 | 2026-11-16 19:41:18 | `86a3aaa57010e908d29505269afa1ee76f79bc2c00aff4d347d95ed0d8c73b0a` |
| `u0_http_bridge.py`（只读） | 345769 | 2026-11-16 18:58:14 | `15ea17b38c9e8361caf149bc281a22b72e3470f520a96ca5257fd3ed4f16d0cc`（与 BP-3 报告一致，未写） |

> `public/schema/terminal/*` 与 `public/interface_stub/U0_kernel_adapter.pyi` 的 mtime 均为本会话开始前（08:29 / 15:37），本叶未写 public。

## 一、修复前红先证（两跑制第一跑）

命令（F40 唯一入口；120/300/30/30）：
```
python test_reports/_harness/test_entry_adapter.py \
  --script modules/模块0_核适配层/test_u0_terminal_mapping.py \
  --script-arg --red-before --script-arg --out --script-arg <evidence>/red_before/TXMAP-RED-BEFORE \
  --case-id TXMAP-RED-BEFORE --evidence-dir <evidence>/red_before \
  --case-timeout-s 120 --whole-timeout-s 300 --step-timeout-s 30 --stall-s 30 \
  --approved-overrun --approval-ref TXMAP-20261116-whole300
```

| 项 | 值 |
|---|---|
| `run_id` | **`20261116T113917Z_18412`** |
| F40 六值 | **PASS**（PASS=1，其余 0），exit 0，wall 0.54s |
| 缺陷复现（`red_before/TXMAP-RED-BEFORE/txmap_result.json`） | `lost_terminal=true` / `double_emission=true` / `accepted_as_confirmed=true`；`defects_confirmed=true` |
| 观测（器械自检） | `adapter_sha256=af351b5a…a31a9`（修复前）；`observation_count=3`；三次 `session.terminal` 输出均为 `["session.terminal"]`（**无 compat 投影**） |
| 归因锚 | ① 缺陷栈：`_map_v1_event` 对 `session.terminal` 无分支 → `return [event]`（修复前 `:2389`）；`session.idle` 分支只产 `{sessionID,status}`（修复前 `:2365-2374`）。② 状态快照：`out_types=["session.terminal"]`（未投影 idle/terminal）。③ 归因论证：输入为核原生终止 envelope，映射层返回原始事件，compat `session.idle`+`terminal` 从未产生 → 红来自目标缺陷而非测试自身。 |

过程留痕（append-only，不删）：首次 `20261116T113841Z_20800` = FAIL（测试脚本依赖尚不存在的 `_terminal_compat_reset` → 属器械自指缺陷，已改为 `getattr` 兼容）；`20261116T113903Z_31764` = PASS（其时脚本输出名 `result.json` 被 F40 九件套覆盖，已改 `txmap_result.json`）。**现行有效红证 = `20261116T113917Z_18412`**（取代而非改判）。

## 二、实现（file:line）

文件：`modules/模块0_核适配层/u0_kernel_adapter.py`（仅映射段 + 私有 helper，未改其他符号）

| 符号 | 行 | 作用 |
|---|---|---|
| `_TERMINAL_COMPAT_MAX_SESSIONS` / `_terminal_compat_terminated` | `:2353` | post-terminal 有界登记（10000 会话 FIFO） |
| `_terminal_compat_reset` | `:2376` | 清空登记（测试/诊断面） |
| `_terminal_compat_mark` | `:2381` | 确认态投影后登记（防重复/防 post-terminal） |
| `_terminal_compat_is_payload` / `_terminal_compat_session_id` / `_terminal_compat_event_id` / `_terminal_compat_seq` | `:2394-2440` | terminal 载荷识别与身份提取（data 优先、event 回退） |
| `_terminal_compat_iso_to_ms` | `:2441` | compat 附加 `accepted_at_ms`（不可解析 = None，不猜） |
| `_terminal_compat_raw` | `:2455` | 归一事件 → V2 `session.terminal` envelope（**confirmed_at 显式优先 / 缺失由 `appended_at_ms` 派生 / 皆无 = fail-closed**） |
| `_terminal_compat_frame` | `:2484` | compat `session.idle` + additive `terminal`（形状对齐 BP-3 `_bp3_compat_idle_frame`：`id/event_id/source_type/sessionID/aggregate_id/seq/durable/terminal_reason/terminal_event_id/confirmed_at/data.terminal + 帧级 terminal`） |
| `_map_terminal_compat` | `:2520` | 复用 adapter 单一 TX 投影 `_tx_terminal_view_from_event`（不造第二真相）；既有 additive `terminal` 逐字保留；TX 投影失败 → None（fail-closed） |
| `_map_v1_event` post-terminal 门 | `:2590` | 已终止会话不再投影任何事件 |
| `_map_v1_event` `session.terminal` 分支 | `:2595` | 成功 = 单一 compat idle；fail-closed = 保留原事件透传（不伪造） |
| `_map_v1_event` `session.idle` 分支 | `:2603` | 带 terminal 载荷 → compat idle；否则旧语义 `session.status(idle)` 不变 |

字段映射（输入 → compat `terminal`）：

| 核字段 | compat 输出 | 处置 |
|---|---|---|
| `event_id` / `id` | `id` / `event_id` / `terminal.terminal_event_id` / `data.terminal_event_id` | alias（不重编号） |
| `seq` / `data.terminal_seq` | `seq` / `terminal.seq` / `terminal.terminal_seq` | preserve + alias |
| `data.reason` | `terminal.reason` / `terminal_reason` / `data.terminal_reason` | preserve + alias |
| `data.confirmed_at`（显式） | `confirmed_at` / `terminal.confirmed_at` / `data.confirmed_at_source="event.confirmed_at"` | **显式优先** |
| `appended_at_ms`（无显式 confirmed） | 同上，`confirmed_at_source="envelope.appended_at_ms"` | derive |
| `accepted_at` | `terminal.accepted_at` / `terminal.accepted_at_ms` | preserve；**永不充当 confirmed** |
| `fencing_token` / `error_code` / `error_details` | `terminal.*` | preserve |
| `scope_kind/scope_digest`（TX 投影） | `terminal.scope.{kind,digest,targets…}` | TX 单一生产者 |
| `cascade_policy/ordering`（TX 投影） | `terminal.cascade.{policy,ordering,complete}` | TX 单一生产者 |
| `actor/state/cause` | `terminal.*` + `attribution_unavailable` | 缺失标记（不补假值） |
| `interrupt_id/final_message_id/failed_shard_id` | `terminal.*` | preserve（缺 = null） |

## 三、修复后绿证（F40）

```
python test_reports/_harness/test_entry_adapter.py \
  --script modules/模块0_核适配层/test_u0_terminal_mapping.py --script-arg --out --script-arg <ev>/green/TXMAP-GREEN --case-id TXMAP-GREEN \
  --script modules/模块0_核适配层/test_u0.py --case-id TXMAP-REGRESSION-U0 \
  --script modules/模块0_核适配层/test_u0_terminal_adapter.py --script-arg --out --script-arg <ev>/green/TXMAP-REGRESSION-TX3 --case-id TXMAP-REGRESSION-TX3 \
  --script modules/模块0_核适配层/test_u0_bridge_terminal_routes.py --case-id TXMAP-REGRESSION-BP2 \
  --script modules/模块0_核适配层/test_u0_http_bridge.py --case-id TXMAP-REGRESSION-BRIDGE \
  --evidence-dir <ev>/green --case-timeout-s 120 --whole-timeout-s 300 --step-timeout-s 30 --stall-s 30 \
  --approved-overrun --approval-ref TXMAP-20261116-whole300
```

| 项 | 值 |
|---|---|
| `run_id` | **`20261116T114354Z_22428`** |
| 六值 | **PASS=5 / FAIL=0 / BLOCKED=0 / UNDECIDABLE=0 / STALL=0 / TIMEOUT=0**；exit 0 |
| 总 wall | 55.986s |
| `TXMAP-GREEN` | PASS 0.539s；**13 tests OK**；`red_results` 4/4 抛 `AssertionError`（`red_non_tautological=true`） |
| `TXMAP-REGRESSION-U0` | PASS 1.564s；`test_u0.py` **77 tests OK** |
| `TXMAP-REGRESSION-TX3` | PASS 1.051s；TX-3 套件 `{"verdict":"PASS","red":"30/30","green":"33/33"}` |
| `TXMAP-REGRESSION-BP2` | PASS 4.710s；**31 tests OK** |
| `TXMAP-REGRESSION-BRIDGE` | PASS 48.060s；`test_u0_http_bridge.py` **79 tests OK** |
| 资源 | adapter RSS ≤ 27.5MB；child ≤ 10MB；avail ≥ 11.2GB；`orphans=[]` |
| 审批 | `approved_overrun=true` / `approval_ref=TXMAP-20261116-whole300`（墙 120/300/30/30，未越门） |
| 九件套 | 每 case 齐（`result/time_wall/preflight/cmd/stdout/stderr/progress/resources/orphans`） |

绿侧用例（13）：原生 terminal → 单发 compat idle；terminal 字段逐项（event_id/seq/reason/confirmed_at/fencing/error/scope/cascade/确认三元）；
failed 保留 error；compat idle 载荷保留；既有 additive terminal 逐字保留；confirmed_at 显式优先；缺失派生自 appended_at_ms；
accepted 不得充当 confirmed；缺 9 类 V2 字段逐项 fail-closed；compat idle 缺 V2 回退 legacy status；重复 terminal 不二次投影；
post-terminal 不投影；旧 `session.idle` 语义不变。

器械自检（`green/TXMAP-GREEN/txmap_result.json`）：`adapter_sha256=6157904b…93708`；`map_module=模块0_核适配层.u0_kernel_adapter`；
`map_is_product_code=true`；`observation_count=23`；`observation_occurred=true`（观测动作确已发生，非空观测）。

## 四、残余 / 未闭合（如实）

| # | 残余 | 类型 | 去向 |
|---|---|---|---|
| **1** | **与 BP-3 桥侧投影冲突**：adapter 现按委派要求「单一 compat 输出」，桥 `_Bp3TerminalTracker` 只识别 `type=session.terminal`，故桥侧投影路径对 live 事件**不再触发**。`test_u0_bridge_terminal_projection.py` 在 F40 `20261116T114458Z_14924` = **FAIL**（17 tests，5 failures + 3 errors，全部落在桥侧投影断言） | **跨项契约冲突（gate）** | **M2/BP owner 裁决**（见 §五） |
| 2 | 模块i 当前 compat `session.idle` 只带 `session_id/reason/terminal_seq/terminal_id/fencing_token/interrupt_id/...`，**缺 V2 必需字段**（transaction_id/idempotency_key/cause/scope_*/四时间/lease_id）→ 真实核路径仍走 fail-closed（不发 compat idle，回退旧行为） | 依赖上游字段 | TX durable 路由 / 模块i 补字段 |
| 3 | 终端承载 `session.idle` 不再产 `session.status(idle)`；Cherry 主回合完成判定仅认 `session.status`（`EurekaAgentService.ts:2352`）或 `step.ended`（`:2345`）。正常回合由 step.ended 收口；**无 step.ended 的 failed terminal** 存在收口变慢风险 | 行为取舍 | INT / 通道 B 验收；M2 若要求可改产 `status+idle` 双帧 |
| 4 | post-terminal 为**模块级有界登记**（10000 会话；当前无跨会话清理钩子，长进程内理论残留） | 实现边界 | 可接受（有界）；如 M2 要求可改为 per-stream 传入 |
| 5 | `rules-6` 正式变更档不在本叶写面 → 本报告 §六 为同构替代 | 流程 | **M2/PL 归档** `.trae/documents/` |
| 6 | 未跑 live / 通道 B（叶边界禁止）；真实核 `terminal` 字段齐全后的行为 `UNDECIDABLE` | 范围 | INT / 通道 B |
| 7 | 未改 `public/**`；未验证 `public` 消费方（IS/ClusterTree）对 additive `terminal` 的实际消费 | 范围 | IS / INT |

## 五、闸门包（交 M2，不自裁）

问题：TX-MAP（单发 compat）与 BP-3（桥侧从原始 terminal 投影）在同一条 SSE 流上互斥。
证据：`20261116T114354Z_22428`（TX-MAP 5/5 PASS）vs `20261116T114458Z_14924`（BP-3 17 tests → 8 非 PASS，全部桥侧投影）。

选项：
- **A（已按委派落地）**：adapter 单一 compat 输出；桥侧投影对 live 路径成为死代码。→ 需 BP owner 关闭桥侧投影或把 BP-3 测试改为直接喂 `_Bp3TerminalTracker`（桥不可由本叶改）。
- **B**：回退 TX-MAP，保留桥侧投影（adapter 仍丢 terminal，FC-BP-3 3e 不满足）。
- **C**：adapter 发 `terminal` + `idle` 双帧（terminal 先），桥侧再加去重开关（需改桥，本叶禁止）。

建议：A + 由 BP owner 收敛 `test_u0_bridge_terminal_projection.py`（其证据保留为桥侧孤立单元测试），并在 M2 记录「投影唯一生产者 = adapter」。

**边界**：本叶**不改 bridge、不改 BP-3 测试、不宣称 BP 子支线闭合**；F701-a 未闭合；R14 未跑。

## 六、变更记录（rules-6 同构；待 M2 归档正式档）

```yaml
timestamp: "2026-11-16 19:45:00"
issue_id: "模块0-20261116-08"
status: "已完成（未自闭合；正式变更档待 M2 归档）"
related_files:
  - "d:/eureka_agent/modules/模块0_核适配层/u0_kernel_adapter.py"
  - "d:/eureka_agent/modules/模块0_核适配层/test_u0_terminal_mapping.py"
affected_modules: ["模块0"]
```

- **问题现象**：核终止事件（`session.terminal`；compat 层转名 `session.idle`）经 adapter `_map_v1_event` 后 terminal 字段全丢（`session.idle` 分支只产 `{sessionID,status}`；`session.terminal` 无分支直接透传），旧消费者收不到 `terminal`/`confirmed_at`——FC-BP-3 3e 未满足。
- **根因**：U0 映射层缺 terminal→compat 投影；`_mk_mapped_event` 只产 `{id,type,data}` 无法承载帧级 additive。
- **修复**：adapter 复用 TX 单一投影 `_tx_terminal_view_from_event` 生成 compat `session.idle` + additive `terminal`；`confirmed_at` 显式优先/缺失由 `appended_at_ms` 派生；缺 V2 字段 fail-closed（不伪造、不双发）；post-terminal 有界抑制；旧 `session.idle` 语义不变。
- **验证**：红先证 `20261116T113917Z_18412`（三缺陷全部复现）；修复后 `20261116T114354Z_22428`（5/5 PASS，13+77+33+31+79 断言级通过）；跨项冲突 `20261116T114458Z_14924`（BP-3 8/17 非 PASS，见 §五）。
- **回滚**：按 §二 修改点反向回退（删除 `_TERMINAL_COMPAT_*` 段 + `_map_v1_event` 三处分支，恢复 `session.idle` 单分支）。本叶**未保存改前副本**；改前指纹 `178333 bytes / 18:59:29 / sha256 af351b5a…a31a9` 供对账（与 BP-3 报告 §6.1 一致）。
