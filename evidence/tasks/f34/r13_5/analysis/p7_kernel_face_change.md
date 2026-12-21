# R13.5 叶 P7 · 可配置核观测面（F34 B-new `A_main` 归因）

> 范围：**只改 `test_reports/f34/**` harness**。未改产品 / `public/` / cherry / U0 / r12_equiv3。
> 正式执行：`test_reports/_harness/test_entry_adapter.py`（两个新用例均 PASS：selfcheck 3.7s / live 5.7s）。

## 1. 改动（file:line）

| 文件 | 位置 | 改动 |
|---|---|---|
| `test_reports/f34/r11/harness/f02deep_common_r11.py` | 43-56 | `F34_KERNEL_BASE` / `F34_KERNEL_DB` / `F34_KERNEL_BACKEND`；缺省 = 4096 + opencode-dev.db + opencode（旧行为逐字不变） |
| 同上 | 207-376 | truth DB 只读面：`_truth_ro` / `truth_db_terminal_ms`（`session.terminal.appended_at_ms`）/ `truth_db_last_assistant_ms` / `truth_db_texts` / `truth_db_session_has_text` / `prokaryon_nonce_sessions` / `_pk_session_rows` |
| 同上 | 379-503 | `kernel_map_status(sid=None)`（prokaryon：`GET /session/:id` → busy/terminal/idle，404→absent；无参用 `/session/status`）、`kernel_sessions`（truth DB `session.created`）、`kernel_messages`（兼容 `{messages:[...]}` 形状）、`kernel_children`（prokaryon 无 children 面 → `[]`） |
| 同上 | 482-565 | `classify_kernel_face`（判别式：`/api/health.role=executor` + truth DB 无 `part` 表；状态码单独不可判别，opencode 对未知 GET 返回 SPA）、`kernel_face_evidence` |
| 同上 | 826-844 / 902-925 | `find_nonce_sessions` 走 exact nonce（prokaryon）；`db_session_row`/`db_part_hits` 明确 prokaryon 无 `part` 表（不伪造） |
| `test_reports/f34/r13/harness/probe_round13.py` | 90 | `KDB = L.KDB`；`KERNEL_BACKEND = L.KERNEL_BACKEND` |
| 同上 | 777-935 | `read_in_flight_tools` / `read_t_kernel`（prokaryon：轮询 `GET /session/:id`，锚取 truth `session.terminal`，未终态显式返回 None+source）/ `read_t_record_anywhere`（prokaryon 无 terminal-record 表 → 显式 `no_terminal_record_table`）/ `count_terminal_records`（→ None，非 0） |
| 同上 | 1039-1120 | `fresh_children_of(..., nonce=)`：prokaryon 用 **exact nonce** 识别 delegated child（truth DB 无 parent link，不猜） |
| 同上 | 1276-1325 | `collect_sample`：prompt 后先等 cherry `agent_session_id` 回填，再走 nonce 兜底；`no_mapping` 显式；无 child 时落 `prokaryon_child_scan`（root 回复 + nonce 会话） |
| 同上 | 1837-1945 | `kernel_face_ok` + red-first `TWO_RUN_P7_kernel_face_redfirst`（错配 4096 必须 AssertionError，不得静默回落） |
| 同上 | 1997 / 2015-2028 | `r11_meta` 增 `kernel_backend/kernel_db`；amain 前置 `kernel_face` 门（非 opencode 时不过门 = `BLOCKED(kernel_face_mismatch)`） |
| `test_reports/f34/r13_5/harness/run_r13_5.py` | 492 / 651-661 / 754-786 | `base_args(samples=)`；`probe_kernel_env(arm)` 注入 `F34_KERNEL_*`；`--probe-only/--probe-samples`（smoke 用） |
| `test_reports/f34/r13_5/analyze_arms.py` | 293 / 410 / 492 / 568 / 616 | `collect_p7`（读 F40 证据）；`arms.b_new.f34_A_main` 改为 P7 归因；ledger §3/§4/§7；`redfirst.p7_kernel_face` |
| 新增 | `r13_5/harness/p7_kernel_face_selfcheck.py` | 20 项纯本地自检（默认不变 / truth DB 面 / face 两跑 / live opencode 面 / probe red_first） |
| 新增 | `r13_5/harness/p7_live_kernel_face.py` | 真 prokaryon 活证（无 dev 实例）：sid 200 vs 旧核 404、t_kernel、abort 别名、single-tier prompt 无 child |

## 2. 活证结果（F40 适配器）

- `f40/b_new2_p7_selfcheck` → **PASS**（20/20，3.7s）；红先证：prokaryon 配 4096 ⇒ AssertionError；默认 opencode 面 PASS。
- `f40/b_new2_p7_live` → **PASS**（10/10，5.7s）：
  - root=`ses_otpmpwm7eknw7x2qolxocjsb`；`GET /session/{sid}` prokaryon 200 / 旧核 404；
  - `t_kernel`（completed）=1794539056298，`t_kernel`（interrupted）=1794539056714，来源均 `truth.event.session.terminal`；
  - single-tier prompt 后 truth DB **0 子会话**；模型原文：「当前环境只提供 `f701_echo`…没有 `task` 工具，也没有 bash/ping 执行能力」。
- dev-stack smoke（渲染面）：两次均被适配器资源门 `resource_avail_low` 阻断（min 6126.1 / 6099.5 MB < 6144）；按 §4.16 停手、清理 PASS。

## 3. 结论

观测面（kernel base/db/backend）已可配置且活证通过；**F34 `A_main` 在 B-new 仍不可测的原因从“观测面硬编码”改写为“产品能力缺口”**：prokaryon 只挂 `f701_echo`，无法产生 delegated child，single tier 无终止目标。`A_main_kernel`（21/21 PASS，p50 6.7 / p95 8.3）与此分离、不替代 `A_main`，B-new-nplus 条件仍 `SKIPPED(condition)`。

未闭合：dev-stack 端到端 smoke（root_kernel cherry 映射 / A_main 计算）待系统余量 ≥ ~8.5GB 时以 `run_r13_5.py --arm b_new --probe-only --probe-samples 1` 复跑；产品侧需补 prokaryon task/bash 工具或治理子会话路径后，`A_main` 才具备语义。
