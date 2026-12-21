# guard face — 旧定义 vs prokaryon 原生定义（R13.5c closure）

> 证据：`r13_5b/out/p10_b_new_r135b_*/timeline.json`（21 样本）+ `probe_r13_5b.py:652`。
> 脚本：`r13_5c/analysis/guard_face.py`；结果：`r13_5c/closure/guard_face.json`。

## 1. 旧 guard（terminal_record）

- 定义：`guard = t_record is not None`（probe judge，`probe_r13_5b.py:652`）。
- 结果：**0/21**（prokaryon truth DB 无 `terminal_record` 表；`record_src=no_terminal_record_table:prokaryon_truth_db`）。
- 判定：**`UNDECIDABLE(face_not_applicable_on_prokaryon)`** —— 这是**结构性不适用**，不是器械故障，也不是产品红/绿。
- **F40 执行 PASS ≠ 器械自检 PASS**；旧 guard 的 false 不得写成产品红/绿。

## 2. prokaryon 原生 guard（truth terminal event）

- 定义（本 closure 冻结）：`t_kernel != null AND kernel_src.source == "truth.event.session.terminal"`。
- 结果：**21/21 PASS**；`kernel_src.source` 唯一值 = `truth.event.session.terminal`；`reason` 唯一值 = `interrupted`。
- 红先证：
  - 移除 `t_kernel` ⇒ native false（RED）；
  - source 改为非 terminal 值 ⇒ native false（RED）；
  - 真实 21 样本 ⇒ true（GREEN）。
- 判定：**guard face = PASS（native 定义）**；合法器械自检面 = `kernel` / `ui` / `clock` / `identity` / **`native_guard`**（5/5）。

## 3. 边界（不得混淆）

- `native_guard` 只证明 **terminal event face** 存在，**不**证明 `D_proj`（需要 terminal_record 表）。
- `D_proj` 在 prokaryon 上仍 **`UNDECIDABLE`**（无 terminal_record 表；本 closure 不伪造）。
- 若要把 `D_proj` 也变为可观测，最小补法 = 在 truth 侧补 terminal_record 投影（或从 `session.terminal` 派生 `t_record` 并用红先证钉住），不要在旧 guard 上直接写 PASS。

## 4. 结论

| 子项 | 判定 |
|---|---|
| 旧 guard（terminal_record） | `UNDECIDABLE(face_not_applicable_on_prokaryon)`；0/21 |
| prokaryon 原生 guard（truth terminal event） | **PASS**；21/21 |
| 器械自检合法面 | kernel / ui / clock / identity / native_guard = 5/5 |
| D_proj | `UNDECIDABLE`（需 terminal_record 投影） |
