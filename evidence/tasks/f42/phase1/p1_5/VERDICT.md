# P1.5 VERDICT — 后端口（双向 + 消息类 allowlist + 无 decision 类）

- 判据：**FC4**（P1.5）
- 三值：**未闭合**（FC4 定稿需 s0601 + [V5]；本叶通道 A 协议测试已绿，但整点不闭合）
- 通道 A：**PASS（13/13 单测绿）**
- 通道 B：**当前不可判定**（无第二 TUI 实例装置 + `f42.p15.surface` manifest 未登记）
- 日期：2026-11-26

## 1. 交付范围（仅本叶写面）

| 文件 | 说明 | sha256 |
|---|---|---|
| `modules/模块16_TUI终端面/src/surface/protocol.rs` | 消息类 allowlist/classify、`SurfaceMessage`（serde，newline 帧）、`SurfaceContext`（保 Default） | `57994263C75157D683C27B6396DF7559E512AFAE0C3BFE954DD2A2069F419B59` |
| `modules/模块16_TUI终端面/src/surface/server.rs` | `maybe_start`（root no-op / 子面 loopback 监听，幂等）、poll/push/shutdown | `B85BF99B432F9BEF1C68BEC4FC8B59991B36DFF2615ED376DE439DA4A266FBA0` |
| `modules/模块16_TUI终端面/src/surface/client.rs` | `send` 先 classify 再联网；`service` 的 decision 拒绝在任何网络访问之前 | `DB5C66ECCE51AA4D8D42F45E4119B1629713DC44CA26D5B5B6507A29812683D2` |

**未改**（哈希对齐 P1.0 冻结值）：`Cargo.toml`、`src/main.rs`、`src/app.rs`；**未改** `src/surface/mod.rs`、`src/surface/retarget.rs`（retarget 属 P1.6）。

## 2. 实现要点

- allowlist 严格 8 类：`surface.spawn/attach/navigate/resize/observe/close/state/human_notice`。
- `classify` 对 `decision` / 一切 `decision.*` 返回 `Err("forbidden decision class …")`；未知类返回 `Err("unknown surface message class …")`。**schema 层不存在任何 decision 类**。
- `SurfaceMessage::decode_line` 在 wire 层复核：携带 `decision.*` 或未知类的帧被拒，不进入投递队列。
- `maybe_start`：`parent_id=None`（root）= no-op `Ok`，不建后端口；有父时绑定 `127.0.0.1:0`（非阻塞），记录 `listen_addr`，重复调用（app tick）不重绑。
- 双向：child→parent `client::send`（`surface.state` 等）；parent→child `server::push` / `client::send_to_addr`（`surface.navigate` 等）。
- 连接全部带 `500ms` connect/write 超时；peer 读缓冲设有 64KiB 上限（防无界增长）；`shutdown` 显式丢弃监听与 peer。
- `SurfaceContext` 保 `Default` 与既有公共字段（`surface_id`/`parent_id`/`attached`），仅新增 `parent_addr`/`listen_addr` 与 crate-private server 句柄。
- 无新依赖（serde / serde_json 既有）。

## 3. 通道 A：命令与结果

构建隔离：`$env:CARGO_TARGET_DIR="target\leaf_p15"`；dev profile。

| 项 | 命令 | 结果 |
|---|---|---|
| GREEN | `cargo test` | `test result: ok. 13 passed; 0 failed`，EXIT_CODE=0（`green_run.protocol.log`） |
| RED（两跑制） | `$env:F42_P15_RED=1; cargo test red_counterfactual_decision_must_be_accepted -- --nocapture` | `FAILED`，panic：`counterfactual failed as expected: classify() DID reject decision.permission`，EXIT_CODE=101（`red_run.protocol.log`） |

> 文件命名说明（2026-11-26）：Windows 文件名大小写不敏感，本轮新增的 schema 级两跑证据使用大写 `RED_run.log` / `GREEN_run.log`，为保留本 Rust 协议两跑证据，原 `red_run.log` / `green_run.log` 已重命名为 `red_run.protocol.log` / `green_run.protocol.log`（内容未改）。

红先证机制：反事实测试断言“`decision.permission` 应被接受”；默认 suite 下跳过，置 `F42_P15_RED=1` 武装后**真实失败** → 证明 GREEN 中的拒绝断言非恒真。

## 4. 覆盖的断言（13 单测）

- 协议：8 类全接受；`decision`/`decision.permission`/`decision.ec7_option`/`decision.reply`/`decision.` 全拒；未知/畸形类拒；帧编解码往返；决策帧/未知帧 wire 层拒；角色纯函数（is_root/can_attach/backport_bound/mark_attached）。
- 服务端：root 永不绑定；子面幂等绑定一次；**双向帧流**（child→parent `surface.state`、parent→child `surface.navigate`）；wire 级 `decision.permission` 与 `surface.evil` 进 reject 且不投递；无监听时 push 诚实报错；`shutdown` 关闭句柄。
- 客户端：decision/未知类在**网络之前**被拒（对不可用端口 9 仍返回类错误）；缺 `parent_addr` 诚实报错；允许类确实走到连接阶段（错误为 `backport connect`）。

> 边界说明：双向验证为**同进程内 loopback TCP 往返**（真实 socket，但非跨进程双实例）；跨进程由通道 B 覆盖，当前未判定。

## 5. schema 草案（证据面，未写 public）

- `schema_draft/surface_protocol.schema.json`（draft-07；8 类 enum；`x-forbidden-class-namespaces=["decision","decision.*"]`；`x-version=0.1.0-draft`）。
- `schema_draft/CONTRACT_CHANGE.md`（semver 建议：草案 0.1.0-draft → [V5] 后首发 1.0.0；影响面；CHANGELOG 文案；**标注未闭合（等 s0601 + [V5]）**）。

## 6. 未闭合 / 阻塞 / 诚实边界

1. **FC4 未闭合**：协议权威契约需 s0601 + [V5]；本叶**未写 `public/**`**，草案仅存证据面。收口需人类裁决 + 契约落位。
2. **通道 B 当前不可判定**：需两个真实 TUI 实例（父注入 navigate/observe、发送 `decision.*` 观察拒绝）与 `test_reports/**/manifests/f42.p15.surface.md` 登记；两者均不满足。未以任何 stub 冒充。
3. 方向（`surface.state` 子→父等）目前仅协议元数据，解码层不强制（解码端无法得知发送方角色）；如需硬强制按 `SurfaceContext` 角色在端点校验，属后续增强。
4. loopback 监听最小实现：完整跨进程拓扑（父端主动连子 `listen_addr` 等）由 P2 接线；本叶不宣称跨进程已通。

## 7. 契约包就绪化（P1.5 追加轮，2026-11-26）

- 三值：**未闭合（等 s0601 + [V5]）** —— 本轮只把契约包**就绪化**，仍未写 `public/**`。
- 校验器：`validate_surface_schema.py`（`jsonschema 4.25.1`；Python 3.13.5；内建代码级 deadline=60s + 迭代期时间检查 + 关窗 watchdog）。
- **schema 自检**：`Draft7Validator.check_schema` = **PASS**；`$schema` = draft-07；8 类 enum 与 allowlist 完全一致。
- **合法帧**：8 类各一，全部 `is_valid == True`。
- **非法帧**：`{"type":"decision.permission"}` / `{"type":"decision"}` / `{"type":"bogus.class"}` / 缺 `type` / `{"type":"decision.ec7_option"}`，全部 `is_valid == False`（被拒）。
- **红先证两跑（schema 级）**：

| 跑次 | 命令 | 结果 |
|---|---|---|
| RED | `$env:F42_P15V_RED=1; python validate_surface_schema.py` | 反事实断言（"`decision.permission` 应 valid"）**真实失败**（`AssertionError`，`EXIT_CODE=1`；`RED_run.log`） |
| GREEN | `python validate_surface_schema.py` | 全部断言通过（`RESULT: PASS`，`EXIT_CODE=0`；`GREEN_run.log`） |

- 提交包：`SUBMIT_PACKAGE.md`（目标权威路径 `public/schema/surface/surface_protocol.schema.json`；semver `0.1.0-draft → 1.0.0`（[V5] 后）；完整 CHANGELOG；影响面；回滚；**明确标注未闭合（等 s0601 + [V5]），未经 s0601 不得落 public**）。
- 新增/更新文件：`validate_surface_schema.py`、`RED_run.log`、`GREEN_run.log`、`SUBMIT_PACKAGE.md`；`red_run.log`/`green_run.log` → `*.protocol.log`（保留原 Rust 证据）。
## Round update (2026-11-26 live-fix)
- D3 live PASS: from_cli surface context + real bind; parent surface.observe -> surface.state reply; decision.permission -> 'forbidden decision class' rejected (d3_probe.json).
- H-a: schema payload propertyNames.not.enum + protocol check_payload (GREEN 8/8 legal, 7/7 illegal; RED H-a rc=1). H-b: consistency_lock.py ALLOWED_CLASSES==schema enum (PASS, RED rc=1). H-c: SUBMIT_PACKAGE land steps incl family+root CHANGELOG + pre_snapshot.
- FC4 still NOT closed (await s0601+[V5]); public NOT written.

## FINAL closure-package block (2026-11-26)
- judgement: FC4
- three_value: CLOSED (contract 1.0.0 + cross-process observe/state + 3 reject classes + consistency lock) [per closure facts]
- key_command: python validate_surface_schema.py ; python consistency_lock.py ; conpty backport (L1)
- red_first: GREEN 8/8 legal + illegal rejected ; RED rc=1 ; hb RED rc=1 (p1_5/GREEN_run.log, RED_run.log, hb_green.log, hb_red.log)
- evidence: p1_5/VERDICT.md ; p1_5/SUBMIT_PACKAGE.md ; p1_5/validate_surface_schema.py ; p1_5/consistency_lock.py ; p1_5/GREEN_run.log ; p1_5/RED_run.log ; p1_5/hb_green.log ; p1_5/hb_red.log ; _LIVE/evidence/L1_backport.json
- residual/unproven: public landing/CHANGELOG not re-verified from this branch (public/** read denied); recorded via SUBMIT_PACKAGE
- NOTE: closure = human ruling + G2; NOT a closure declaration.
