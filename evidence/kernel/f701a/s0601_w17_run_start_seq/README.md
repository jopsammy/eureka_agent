# s0601 W17 · 1C `run_start_seq` 包（public 由 Geass 执行）

- 日期：2026-11-17
- 授权：人类 W17 裁决 **I-1=1C `run_start_seq`**；**I-0** 描述校正并入本包。
- 写者：**Geass**（唯一 public 写者）。M2/其他叶不直接写 `public/**`。
- 类型：**MINOR 1.0.0 → 1.1.0**（两份 schema 各推 1.1.0；optional additive，旧载荷零破坏）。

## 1. 变更文件

| 文件 | 变更 |
|---|---|
| `public/schema/terminal/terminal_view.schema.json` | `$id` 1.0.0→1.1.0；`description` 由“草案/未冻结”改为“1.0.0 已落盘（2026-11-16）；1.1.0 增加可选 run_start_seq”；`properties` 新增 optional `run_start_seq`（integer|null，minimum 0） |
| `public/schema/terminal/session_state_view.schema.json` | `$id` 1.0.0→1.1.0；`description` 同上校正；`properties` 新增 optional `run_start_seq`（integer|null，minimum 0）；`definitions.terminal_view.$ref` 指向 `urn:eureka:terminal:terminal-view:1.1.0` |
| `public/schema/terminal/CHANGELOG.md` | 追加 1.1.0 条目（2026-11-17，MINOR；1C 语义） |
| `public/schema/CHANGELOG.md` | 追加同一条目（根 CHANGELOG，append-only） |

**不改**：`validate_contract.py`（该字段 optional，语义校验器无需新必填逻辑；如需字段白名单请 Geass 先报告，不擅自改）；`terminal_error_codes`；`termination_request`/`terminal_transaction`/`terminal_event`；`U0_kernel_adapter.pyi`（除非 Geass 判定必须补类型，另行请示）。

## 2. `run_start_seq` 语义（1C 冻结）

- 定义：**当前 run 开始时该 session 的事件 seq**（与 `terminal_view.seq` 同一全序域）。
- 可选：`integer >= 0` 或 `null`。
- `null` = **无 prompt 历史 / 当前 run 起点不可判定**；**不得当 0**；消费侧必须落 `unknown`，不得当作“已终止/同 run”。
- 比较口径（消费侧）：设 `F.seq` 为 terminal fact 的 terminal event seq，`R.run_start_seq` 为当前 run 起点：
  - `R == null` → `unknown`（不猜）；
  - `F.seq < R` → **stale**（旧 run fact，不得覆盖当前投影）；
  - `F.seq >= R` 且无更新 run 正证据 → **active**（可覆盖）；
  - 有更新 run 正证据（新 `run_start_seq` 更大 / `/state=running|stopping`）→ 旧 fact stale。
- 不变量：`run_start_seq` 只作 run 归属序，不替代 `seq`/`state_seq`；不得用于伪造 terminal 时间。

## 3. 红先证（Geass 执行）

工具：`validate_run_start_seq.py`（本目录，只读 schema，不写 public）。

- **RED（patch 前）**：`valid_*_with_run_start_seq` 因 `additionalProperties:false` 被拒（字段不存在）；`null` 同。
- **GREEN（patch 后）**：带合法 `run_start_seq`（0 / 5 / null）通过；缺失字段仍通过（optional）；`-1` / `"5"` / `1.5` 被拒；`session_state_view` 的 `$ref` 指向 1.1.0 且可解析。
- 包校验：两份 schema JSON parse + Draft-07 meta；`$id`/`$ref` 一致；CHANGELOG 条目与版本一致；旧 1.0.0 样例仍通过（optional 不破坏）。

## 4. Geass 执行顺序

1. 记录改前 sha256（两份 schema、两份 CHANGELOG）到 `pre_snapshot.json`。
2. 运行 `validate_run_start_seq.py --schema-dir public/schema/terminal --expect pre`，保存 RED 证据到 `evidence/red_*.json/log`。
3. 按 `PATCH_SPEC.json` 应用两份 schema（JSON Pointer 操作；只动指定字段）。
4. 追加两份 CHANGELOG（内容见 `CHANGELOG_ENTRY.md`，append-only）。
5. 运行 `validate_run_start_seq.py --schema-dir public/schema/terminal --expect post`，保存 GREEN 证据。
6. 记录改后 sha256 + 结果到 `evidence/geass_landing.json`；报告 `PASS/FAIL`、实际文件/行、是否触碰其他 public 文件。
7. 失败即回滚：按 `pre_snapshot.json` 恢复两份 schema/两份 CHANGELOG；不删历史 CHANGELOG 条目。

## 5. 回滚

恢复 `terminal_view.schema.json` / `session_state_view.schema.json` / `terminal/CHANGELOG.md` / `schema/CHANGELOG.md` 到 `pre_snapshot.json` 的 sha 与内容；删除本批新增 1.1.0 条目。其他 public 文件不变。

## 6. 未闭合边界

- 本包只改契约；生产端桥/核适配填充 `run_start_seq` 是另批（W17 INT-GATE 只读消费；生产端填充需 owner）。
- 真实核/桥端到端、通道 B、R14 未跑；不得把本包 PASS 写成 INT/F701-a 闭合。
