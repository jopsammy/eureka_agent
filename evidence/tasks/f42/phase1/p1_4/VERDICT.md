# P1.4 VERDICT — 裁决规则 / SurfaceMode（不可伪造）

- 判据：**FC3**（P1.4；recipe `f42.p14.decision`，manifest 登记属 mdlt 资产面，未登记）
- 三值：**未闭合**（等人类 **[V6]** 定稿；本叶**通道 A 判定 + 负向覆盖已绿**，不宣称全局闭合）
- 通道 A：**PASS（10/10 单测）**
- 通道 B：**当前不可判定**（见 §6）
- 日期：2026-11-26

## 1. 写面（仅本叶文件）

| 文件 | 说明 | sha256 |
|---|---|---|
| `modules/模块16_TUI终端面/src/decision/mode.rs` | `SurfaceMode`（Root/Spawned）+ 纯函数 `decide` 三条件判定 + `detect()` + `is_root` | `A41A3A25081EAC14C99154A0F29C15958AE0FBA2E6ED7C39ADABC450A7F4D3D0` |
| `modules/模块16_TUI终端面/src/decision/root_spawned.rs` | `can_decide(mode)` 门（仅 root 可裁） | `5650B4B5786A9F4EF7E2BA458BBB3C0816EA9624E2058D16AB084E81B5A3D83C` |
| `modules/模块16_TUI终端面/src/decision/reply.rs` | `submit_reply`：spawned 运行期拒（E_NOT_ROOT）/ root Phase1 显式 gated | `84C810017978F1CFE58E2B756479A5CE01CD86AC9C52F51742C73D219F992AAD` |
| `test_reports/f42/phase1/p1_4/green_run.log` | 通道 A GREEN 证据 | — |
| `test_reports/f42/phase1/p1_4/red_run.log` | 红先证 RED 证据 | — |

**未触碰**：`src/main.rs`、`src/app.rs`、`Cargo.toml`、`src/decision/mod.rs`、`src/surface/**`、`src/bridge/**`、`src/ui/**`；未改 `public/**`、`.eureka/**`、cherry、其他 modules、current-note、git。**未引入新依赖**（stdin 控制台检测用标准库 `std::io::IsTerminal`）。

## 2. 实现要点（spec §16.1）

- `pub fn decide(is_parent_token: bool, stdin_is_console: bool, has_control_parent: bool) -> SurfaceMode`：
  root ⇔ `!is_parent_token && stdin_is_console && !has_control_parent`；任一不满足 → spawned（fail-safe，绝不越授 root）。
- `SurfaceMode::detect()`：真实 `std::env::args()` 查 `--surface-parent` + `std::io::stdin().is_terminal()` + `EUREKA_SURFACE_PARENT` 环境标记 → 调 `decide(...)`。
- `can_decide(mode)`：`mode.is_root()`。
- `submit_reply`：`!is_root` → `Err("E_NOT_ROOT: ...")`（运行期拒绝启用裁决路径，非仅隐藏 UI）；root → `Err("E_PHASE1_GATED: ... awaiting [V6]")`（P1.4 仅判定，不真正提交，不伪装成功）。

## 3. 三条件近似边界（诚实声明）

- (a) `--surface-parent` argv 令牌：真实 argv 检查。
- (b) stdin 交互控制台：`std::io::IsTerminal::is_terminal()`；管道 / 文件 → false → spawned。
- (c) 无控制 socket / 管道父：Phase 1 **以环境标记近似**（`--surface-parent` 令牌或非空 `EUREKA_SURFACE_PARENT` 视为「有父」）。**这不是完整的 socket/管道父探测**，仅为近似；在 `mode.rs` 模块文档中如实写明。

## 4. 负向覆盖（通道 A，10 测）

- argv 伪造：`decide(true, true, false)` → **Spawned**（`argv_forgery_degrades_to_spawned`）
- stdin 管道：`decide(false, false, false)` → **Spawned**（`piped_stdin_degrades_to_spawned`）
- 控制父：`decide(false, true, true)` → **Spawned**（`control_parent_degrades_to_spawned`）
- 三条件全真：`decide(false, true, false)` → **Root** + `is_root` 正/负（`all_three_conditions_true_is_root`）
- 全 8 组合穷举：仅 `(!token && console && !parent)` 为 root（`any_single_violation_is_never_root`）
- 后端口 `decision.*`：`crate::surface::protocol::classify("decision.permission")` / `classify("decision")` → **Err**（`backport_protocol_rejects_decision_class`，跨模块只读，未改 surface）
- spawned 运行期拒：`submit_reply(Spawned,..)` → 含 `E_NOT_ROOT`（`spawned_reply_is_refused_at_runtime`）
- root Phase1 显式 gated：`submit_reply(Root,..)` → 含 `E_PHASE1_GATED`，不伪装成功（`root_reply_is_explicitly_gated_not_faked`）
- can_decide：root true / spawned false（`root_can_decide_spawned_cannot`）

## 5. 通道 A 运行证据（构建隔离）

命令（dev profile，隔离 target）：`$env:CARGO_TARGET_DIR="target\leaf_p14"`，随后：

| 跑 | 命令 | 结果 |
|---|---|---|
| GREEN | `cargo test decision::` | `test result: ok. 10 passed; 0 failed`，EXIT_CODE=0（`green_run.log`）|
| RED（红先证） | `$env:F42_P14_RED=1; cargo test decision::mode::tests::red_first_counterfactual_argv_forgery_must_not_be_root -- --nocapture` | `FAILED`，panic：`left: Spawned / right: Root`，EXIT_CODE=101（`red_run.log`）|

红先证说明：默认 suite 断言「argv 伪造 ≠ root」；`F42_P14_RED=1` 武装反事实断言「argv 伪造 = Root」，**真失败** → 证明 GREEN 中的拒绝断言非恒真。

## 6. 未闭合 / 诚实边界

1. **FC3 未闭合**：等人类 **[V6]** 定稿 SurfaceMode 安全模型；本叶仅判定 + 负向已绿，**不宣称技术全绿**。
2. **通道 B 当前不可判定**：8770 桥未运行 + `f42.p14.decision` manifest 未登记 + 无真实终端 / 裁决事件；未冒充实测。
3. **root 真实裁决未接线**：Phase 1 root 下 `submit_reply` 返回显式 `E_PHASE1_GATED`，**不真正提交**；真实裁决路由属 Phase 2 / [V6] 之后。
4. **控制父为近似**：条件 (c) 以 env 标记近似，非完整 socket/管道父探测（见 §3）。
5. **远程 SSH fail-safe**：stdin 非控制台 → 恒 spawned、无裁决（spec §16.1 明确声明，本叶语义已覆盖，未单测 SSH）。
## Round update (2026-11-26 live-fix)
- D5 plumbing implemented: reply::submit_permission_http (root gate -> POST /permission/:rid/reply), event_adapter pending parse, layout a/d/r keys on ROOT only, spawned clears pending (runtime refuse, not hide).
- End-to-end root decision = BLOCKED (no observable pending permission/question event on global SSE within budget; not faked). FC3 still NOT closed ([V6]).
## Round update (2026-11-26 T1 + [V6] approved)
- [V6] approved by human (spec §16.1 finalized).
- T1 implemented: spawned visible marker (status `SPAWNED · 无裁决通道（裁决请到 root 面）` + startup banner) vs root `ROOT · 可裁决`; surface.state payload carries `surface_mode`; spawned registers NO decision keys (layout::decision_keys_registered==false), no reply client, pending cleared each tick.
- Live PASS: _LIVE/evidence/t1_root.* (ROOT+banner) / 	1_spawned.* (SPAWNED+banner). Red-first: F42_P1R_RED rc=101; green rc=0.
- P1.4 judgement: mode three-condition + negative matrix + spawned-removal all evidenced; BUT FC3 `root 真实裁决提交` end-to-end = **BLOCKED** (D5 retry: no observable pending permission/question event). => P1.4 remains **未闭合** — [V6] removes the gating but does not by itself prove root submit. Not closed.
## Round update (2026-11-26 origin-based SurfaceMode)
- SurfaceMode reworked to ORIGIN model: enum `Root` / `RootGui` / `Spawned`. Pure `decide(is_parent, human_origin, machine_origin, stdin_console)`:
  parent|machine -> Spawned (**--surface-parent ALWAYS wins**, even with a human token); human -> RootGui; console -> Root; else Spawned.
- `detect()`: `--surface-parent`/`=` or `EUREKA_SURFACE_PARENT` -> parent; `--surface-origin[=| ]` / `EUREKA_SURFACE_ORIGIN` -> human vs machine.
- 5-row matrix unit tests (terminal / GUI / parent / parent+human / pipe) + machine origin. Red-first: `F42_P14_RED` -> rc=101 (`origin_red.log`); green rc=0 (`origin_green.log`).
- Live ConPTY: `_LIVE/evidence/origin_root.*` (ROOT), `origin_root_gui.*` ((GUI)), `origin_parent_human.*` (SPAWNED) all PASS.
- P1.4 三值: still **未闭合** — FC3 `root 真实裁决提交` end-to-end remains **BLOCKED** (D5). root/root_gui CAN decide (question box + keys registered); spawned removal evidenced.

## FINAL closure-package block (2026-11-26)
- judgement: FC3
- three_value: NOT_CLOSED
- key_command: cargo test decision:: ; conpty origin matrix (S4)
- red_first: F42_P14_RED => rc=101 ; F42_P1R_RED => rc=101 ; GREEN rc=0 (p1_4/origin_red.log, origin_green.log, keys_red.log, keys_green.log)
- evidence: p1_4/VERDICT.md ; p1_4/origin_green.log ; p1_4/origin_red.log ; p1_4/keys_green.log ; p1_4/keys_red.log ; p1_4/t1_green.log ; p1_4/t1_red.log ; _LIVE/evidence/S4_origin_matrix.json ; _LIVE/evidence/t1_spawned.json ; _LIVE/evidence/L4_kernel_no_decision_producer.md ; _LIVE/evidence/L4_bridge_decision_surface.md ; _LIVE/evidence/L4_tui_d5_wiring.md
- residual/unproven: R4 root real decision BLOCKED (prokaryon has no permission producer; bridge reply refuses pre-verify)
- NOTE: closure = human ruling + G2; NOT a closure declaration.
