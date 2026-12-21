# R3 复核修复（叶）结果

> 角色：叶（修 R3 复核发现）。时间 2026-11-30。依据 `test_reports/search_capability/r3/REVIEW.md` 必修 1–3。

## 裁决

**三条必修全部完成，回归全绿。**

## 1. reclaim 泄漏（`execution.py:2615`）

`_reclaim_locked` 在清 `sess.pending` 后追加 `sess.pending_attachments.clear()`（调用方已持 `sess.lock`，与 `_finish_turn:2308` / `_terminate_locked:2360` 同锁语义），reclaim 转 idle 后不再把陈旧附件并入下一 turn。

测试：`test_reclaim_locked_clears_pending_attachments`（置 busy + pending + pending_attachments → 直调 `_reclaim_locked` → 断言两者皆空）。

## 2. multipart 非 ASCII / boundary（`builtin_tools.py`）

- `_ascii_safe_filename`（:2929）：引号 / CRLF / 控制字符 / 非 ASCII → `_`。
- `_filename_header_value`（:2943）：ASCII 回退 + 非 ASCII 追加 `filename*=UTF-8''<quote>`（RFC 5987/7578）。
- `_new_multipart_boundary`（:2957）：boundary 与文件内容碰撞则重新生成，重试 ≤3 次，耗尽抛 `_MultipartBoundaryError`；`_run_attach_file`（:3081）映射为 typed `attach_file_internal_error`。

测试：`test_multipart_non_ascii_filename_rfc5987`、`..._roundtrips_via_email_parser`（email 标准解析器 + `collapse_rfc2231_value` 还原中文名）、`..._strips_quotes_and_crlf`、`..._boundary_collision_retries_then_succeeds`、`..._boundary_collision_exhausted_is_typed_error`、`test_attach_file_boundary_collision_maps_internal_error`。

## 3. `EUREKA_RUNTIME_PORTS_FILE` 归属校验（`builtin_tools.py:650,714`）

`_runtime_ports_file_ownership`：内容 `instanceTag`（其次文件名）与 `EUREKA_TRUTH_DB` 推导标签比对——两边都有且不一致 → 忽略该文件（回落下一级）；一致 → `source=runtime_ports_file`；无法判定（任一侧无标签）→ 仍采用但 `source=runtime_ports_file_unverified`。

测试：`test_runtime_ports_file_matching_truth_tag_adopted`、`..._mismatch_ignored_falls_back_to_truth`（dev-777 vs dev-888 → 忽略、回落 9547）、`..._unverified_when_no_tags`。

## 红先证

临时回退 `_filename_header_value`（去 `filename*`）与 `_runtime_ports_file_ownership`（盲信）后跑定向用例 → **3 failed**（非 ASCII rfc5987 / email 解析 / 归属 mismatch）；恢复后（文件 MD5 `1134C0397BFE23C1B8A0EE72AEC433D8` 一致）→ 全绿。

## 回归

`python -m pytest test_attach_file.py test_attachments.py test_web_tools.py -q` → **84 passed in 6.95s**。

## 残余

- 桥侧 `_handle_files_upload` 仍原始 body 直转不解析；`filename*` 仅为末端严格解析器兼容，未在桥侧消费。
- boundary 碰撞检测依赖对完整文件字节的内存扫描（大文件为 O(n) 一次 `in` 检查，可接受）。
- 归属校验仅当两侧均有标签时才能证伪；单侧无标签按 unverified 采用（与需求一致，属已知宽口径）。
