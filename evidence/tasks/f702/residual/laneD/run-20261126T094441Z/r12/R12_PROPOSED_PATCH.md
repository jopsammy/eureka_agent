# R-12 · 提议补丁（**未应用**；adapter 不在本叶写面）

目标文件：`modules/模块0_核适配层/u0_kernel_adapter.py` · `fetch_session_busy`（L2046-2057）

## 问题
`state` 非 `str` 时进入「旧 status 表」兼容分支；当 `session_id` 不作为键时 `frame.get(session_id) is None`
→ `return False`，把「缺 state / 类型错」静默当成「不繁忙」（fail-open）。canonical `fetch_session_state`
同形已 `TX_UNAVAILABLE`（fail-closed）。

## 最小补丁（保留旧 status 表兼容；仅当确系旧表形态才解析，否则 fail-closed）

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
+        # 兼容旧核/测试若把 status 对象表返回到该路径：仅当确含 session_id 键才按旧表语义解析。
+        if session_id in frame:
+            info = frame[session_id]
+            if not isinstance(info, dict):
+                raise KernelShapeError(
+                    f"GET /session/{{id}}/state 缺 state 且条目形状漂移（session={session_id}）: "
+                    f"{type(info).__name__}")
+            return info.get("type") != "idle"
+        # 缺 state 且非旧表形态 → 形状漂移 fail-closed（不得静默当不繁忙）。
+        raise KernelShapeError(
+            f"GET /session/{{id}}/state 缺 state 且非旧表形态（形状漂移）: keys={sorted(frame)[:5]}")
     return await _fetch_session_busy_full_table(session_id)
```

## 影响评估
- `busy ⇔ state=="busy"` 语义不变；terminal/idle 仍 False；404 仍 False。
- 旧 status 表形态 `{sid: {"type": ...}}` 仍被解析；`{sid: <非dict>}` 仍 `KernelShapeError`。
- 仅把「既无 `state`、又不含 `session_id` 键」的畸形帧由 `False` 改为 `KernelShapeError`
  （治理 stop 决策由 fail-open → fail-closed）。
- 动了 `busy` 谓词的错误分类（治理 stop/绿色判定），属**安全相关**改动 → 走 §4.11（人类裁决）+ GN-004。
