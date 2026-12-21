# R-12 fix · `fetch_session_busy` 形状漂移 fail-closed（面-B leader 授权应用）

> 授权：面-B leader，应用 `r12/R12_PROPOSED_PATCH.md`（仅此一处语义收口，无其它重构）。
> 目标文件：`modules/模块0_核适配层/u0_kernel_adapter.py` · `fetch_session_busy`（L2046-2059）。
> sha256：`6E97BFEE…3638` → `C3792030…C7B6`（`sha256_before.txt` / `sha256_after.txt`）。

## 1) 补丁 diff（L2046-2059）
```diff
         state = frame.get("state")
         if isinstance(state, str):
             return state == "busy"
-        # 兼容旧核/测试若把 status 对象表返回到该路径：按旧表语义解析（fail-closed 保留）。
-        info = frame.get(session_id)
-        if info is None:
-            return False
-        if not isinstance(info, dict):
-            raise KernelShapeError(
-                f"GET /session/{{id}}/state 缺 state 且条目形状漂移（session={session_id}）: "
-                f"{type(info).__name__}")
-        return info.get("type") != "idle"
+        # 兼容旧核/测试若把 status 对象表返回到该路径：仅当**确含 session_id 键**才按旧表语义解析。
+        if session_id in frame:
+            info = frame[session_id]
+            if not isinstance(info, dict):
+                raise KernelShapeError(
+                    f"GET /session/{{id}}/state 缺 state 且条目形状漂移（session={session_id}）: "
+                    f"{type(info).__name__}")
+            return info.get("type") != "idle"
+        # 缺 state 且非旧表形态 → 形状漂移 fail-closed（不得静默当「不繁忙」/ idle）。
+        raise KernelShapeError(
+            f"GET /session/{{id}}/state 缺 state 且非旧表形态（形状漂移）: keys={sorted(frame)[:5]}")
     return await _fetch_session_busy_full_table(session_id)
```
- 仅改「非 str `state`」分支；`state` 为 str 的 busy 语义、404→False、`EUREKA_BUSY_DIRECTED=0` 全表回退均不动。
- 旧 status 表兼容收窄为「确含 `session_id` 键」；其余畸形 → `KernelShapeError`（fail-closed），
  与 `fetch_session_state` 的 `TX_UNAVAILABLE` 对齐。

## 2) 红先证（两跑）
- **p0 RED**（`p0_red/result.json`）：改前 6 个漂移仅 2 fail-closed；**4 静默 False**：
  `missing_state` / `state_int` / `state_list` / `state_null` → `FAIL`（`drift=FAIL-OPEN(reproduced)`）。
- **p3 GREEN**（`p3_green/result.json`）：改后 **6/6 fail-closed**、benign 6/6、full-table 回退 ok、state 6/6 → `PASS`（`drift=DECIDABLE`）。

## 3) 转判定
- **R-12 probe（原 `r12/r12_drift_inject.py`）**：`FAIL → PASS`；`busy verdict=PASS / state=PASS / drift=DECIDABLE`（`r12/r12_drift_inject.json` 已刷新）。
- **C1 `drift`**：`UNDECIDABLE`（真实核不可自然产生）→ **机制级可判定（DECIDABLE/PASS）**——`fetch_session_busy` drift 现抛 `KernelShapeError`；C1 busy probe green `adapter_semantics` **5/5**（含 `drift raised=KernelShapeError`），`judge_errors=[]`（`p3_green/c1/green.json`、`case_result.json`）。

## 4) 回归（`regression.txt`）
a1 **41** · exec **20** · e12 **8** · r3-wiring **19** · compat **19** · readmodel **21** · 新 adapter 测 **19** · `test_u0_kernel_backend_r13_5` **22** · C1 busy probe green **exit=0**（语义 5/5；首跑 exit=1 为在途负载 p50 噪点，clean rerun 通过）。
`fetch_session_state` 6/6 `TX_UNAVAILABLE`（不回归）。

## 5) 写面 / 未触碰（`sha256_before.txt` vs `sha256_after.txt`）
- 改：仅 `u0_kernel_adapter.py`（+ 新增测试 `test_u0_fetch_busy_shape_drift.py`）。
- **未改（前后 sha 全等）**：`execution.py` `9CD24BDE…`、`router.py` `AABF719B…`、`http_api.py` `8D691F56…`、
  `EurekaAgentService.ts` `4AFEE5C1…`、`u0_http_bridge.py` `A42C0A89…`、`builtin_tools.py` `057A212B…`。
- `public/**` 93 文件 newest mtime `2026-11-26T08:43:10Z`（早于本 run）→ 未触碰。

## 6) BLOCK-1
- 未涉及：本 fix 为纯 adapter 语义收口 + 机制注入 + 单测/回归；**无 bridge / 治理消费 / 账本写入**。
- 未绕改 `submission_events.jsonl`（重复 sequence 仍在，属他人 owner）。
