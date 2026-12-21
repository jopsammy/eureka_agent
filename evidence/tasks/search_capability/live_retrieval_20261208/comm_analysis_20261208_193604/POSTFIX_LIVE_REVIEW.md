# §10.2 post-fix 活测 · 独立核对（comm_analysis_20261208_193604）

> **性质**：只读复核（不改代码、不改 §一–§10.1 原文，仅追加 §10.2）。**不自闭合**。
> **源证据**：`test_reports/search_capability/live_retrieval_20261208/final_live_addon_20261208T192953/`（REPORT.md / summary.json / 三 case judge.json·case_result.json / raw_frames）。
> **本复核**：**不看转述、直接读原始 judge.json + case_result.json + raw_frames/batching_kernel.jsonl** 重算关键字段，与任务口径对账。

## 1. 新栈起栈（报工真）

- 重启前核 owner pid 31636 启动 19:07:51，**早于**三处 mtime（`builtin_tools.py` 19:10:49 / `prompt_assembly.py` 19:10:55 / `execution.py` 19:18:29）→ 旧核；`start_dev --stop`(精确) → `start_dev --json`。
- 重启后核 **pid 18724 启动 19:30:36**（`reused=false`），**晚于**全部 mtime → 加载 19:xx 代码（`summary.json.restart.loaded_proof` 佐证）。
- 健康全 200：核 `/healthz`、桥 `/healthz`(kernelChannel=up)、vite、CDP `/json/version`、桥 `/api/madoka/state`（核无此路由 404 属正常）。
- 会话 `workspace_root=D:\eureka_agent`、model `deepseek-flash`、`terminal=completed`。

## 2. 三 case 字段（本复核亲读 judge.json）

### P0（`ses_shgk4hhbcyk3a6ecak4kbgsx`）— PASS
`pattern_verbatim=true`；`result_ok_false`、`error_code=unsupported_pattern`、`state=INCOMPLETE`、`claim=no_match_not_proven`、`next_action=narrow`、`scan_incomplete=true`、`coverage.path_complete=false`、`content_complete=false`、`stop_reason=unsupported_pattern`、`message_nonempty`，`scanned_files=0`。
→ **无假 ABSENT、无 trust**（旧行为已消除）。

### 不完整说明（`ses_hhokn2aqnhl4osbpfqc726en`）— PASS
无 include grep `宣发 @ test_reports`：`state=INCOMPLETE`、`scan_incomplete=true`、`next_action=continue`、`coverage.path_complete=false`、`stop_reason=budget`、`match_count=0`、`scanned_files=20000`、`message_nonempty`。
- 注：`content.elapsed_ms=11061`（工具内部），REPORT 记 `≈15003`（外层墙含往返）；二者非矛盾，口径不同，本节点按工具内部 `elapsed_ms` 记。
- `next_action=continue`（resume 可用）为合法非-trust 值；oracle v1「incomplete 必 narrow」已修正为接受 `{narrow,continue}`（属判据修正，非产品变更）。

### 批处理（`ses_kudectmuyfs7m72hf4dz62oc`）— PASS
本复核直读 `raw_frames/batching_kernel.jsonl`（逐帧 `t_rel`）：

```
t=3.7131 ASST(msg ...g5sk2kza)
t=3.7145 CALL grep  call_00 msg ...g5sk2kza
t=3.7149 CALL glob  call_01 msg ...g5sk2kza     ← 两 call 同 msg、Δ=0.38ms
t=4.3993 RES  grep  call_00 (content.elapsed_ms=798)
t=4.4568 RES  glob  call_01 (content.elapsed_ms=32)
```

- **同批 = 硬证据**：grep/glob 两条 `tool.call` 共享 `message_id`、Δ≈0.38ms，且都在任何 result 之前。
- **并行 = 软证据**：批墙 = 4.4568−3.7145 = **742.3ms**；`self_sum = 798+32 = 830ms`；`overlap_ratio = 830/742.3 = 1.118 > 1`（重叠迹象）。`max_active` **非直读**，由同刻双 call + overlap 推断 ≥2（与 REPORT/summary R2 一致）。
- 结果在 batch 末同刻落账（4.3993/4.4568），与 `execution.py` join-then-append-in-order 一致（worker 并行算、主线程 join 后原序回填）。

## 3. 行为级三角（新代码确实加载）
- `builtin_tools.py`(19:10) → P0 `unsupported_pattern/INCOMPLETE/scan_incomplete`（旧=假 ABSENT/trust）。
- `prompt_assembly.py`(19:10) → eureka 把两工具并入一条消息（DISCOVERY_BATCHING_HINT eureka-only）。
- `execution.py`(19:18) → 同批两读工具重叠（overlap_ratio 1.118）。

## 4. 残余（如实，与源一致）
- R1 incomplete 仅覆盖 budget 路径（扫 20000），未采 complete 样例。
- R2 并行 `max_active` 为推断非直读；overlap_ratio 因工具极快而粗。
- R3 create 响应 `workspace_root=null`，但会话 terminal metadata `workspace_root=D:\eureka_agent` 正确。
- R4 本单栈 `start_dev --stop` 会同停核/桥/HSG（它们在实例树内），与 STARTUP「永不杀核/共享桥」表述偏差；本环境无独立 guardian 树，未影响他栈。
- R5 模型配合的并行 live 已达（非强求项）；**不自闭合**，待人类 [V]。

## 5. 复算
```
python -c "read final_live_addon.../raw_frames/batching_kernel.jsonl"; 逐帧取 t_rel/type/name/message_id
overlap_ratio = (798+32) / (4.4568-3.7145) = 830/742.3 = 1.118
```
