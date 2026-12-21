# W1d · `attach_file` 工具 + 当前 turn 附件生命周期

> 叶交付：代码 + 测试 + 本结果。开发侧 pytest 直跑（正式取证请经 `test_reports/_harness/test_entry_adapter.py`）。

## 一、改动

### `modules/模块i_EurekaProkaryon/session/builtin_tools.py`（add-only）

| 位置 | 内容 |
|---|---|
| L79-80 | `ALLOWED_TOOL_NAMES` 追加 `attach_file` |
| L413-441 | `TOOL_SPECS` 追加 `attach_file`（path 必填、purpose enum；description 写明「交给模型阅读 / 桥代理上传 / purpose 规则」） |
| L2707-2718 | 常量：`EUREKA_FILES_UPLOAD_TIMEOUT_S`（缺省 180s）、purpose 枚举、doc/image/other 大小上限（100/64/32 MiB） |
| L2721-2730 | `_default_file_purpose()`：`.eureka/config/search_and_files.json` → `files.default_purpose` → `text_recognition` |
| L2732-2750 | 大小上限选择 + `_attach_file_size()`（模块级间接引用，测试可替换） |
| L2752-2767 | `_build_multipart_body()`：手工 multipart，**`purpose` 段在 `file` 段之前** |
| L2769-2792 | `_post_file_multipart()`：标准库 `urllib`，显式 `Content-Length`，超时/连接错误映射 |
| L2794-2819 | `_register_pending_attachment()` / `_session_halted()`：sess.lock 保护登记 / halt 判取消 |
| L2821-2906 | `_run_attach_file()`：权限（`_resolve_in_root` + `_read_allowed`）→ 存在/大小 → purpose 解析/冲突 → 读取 → multipart POST `{bridge}/api/files` → 解析 `file-api-*` → 登记 pending；typed 失败码全覆盖 |
| L2980-2985 | `dispatch_tool` 分支（异常兜底 `attach_file_internal_error`） |

### `modules/模块i_EurekaProkaryon/session/execution.py`

| 位置 | 内容 |
|---|---|
| L435-437 | `SessionState.pending_attachments`（sess.lock 保护，不进 frame） |
| L1966-2010 | `_model_messages`：最后一条 user 消息并入 pending（按 `file_id` 去重），产 `[file..., text]`；无 pending 时逐字保持旧行为 |
| L2036-2074 | `_merge_pending_attachments(sess, messages)`：工具轮次复用同一 `messages` 列表，下一次模型请求前把 pending 并入最后一条 user |
| L1708 | `_run_turn_model` 每次模型调用前调用上述合并（覆盖同 turn 多次模型调用） |
| L2308 | `_finish_turn` 清理（含转入下一条 pending turn 前） |
| L2360 | `_terminate_locked` 清理（`completed`/`failed`/`interrupted` 统一终态路径） |

### 测试

- 新增 `session/test_attach_file.py`（9 例）
- `session/test_task_bash.py` L239-242：`ALLOWED_TOOL_NAMES` 元组精确断言追加 `attach_file`

## 二、multipart 要点

- 边界 `----eureka<os.urandom(16).hex()>`。
- 段顺序：`purpose` → `file`（`filename` 清洗引号/CR/LF）。
- `Content-Type: multipart/form-data; boundary=...`；`Content-Length` 显式写为 body 字节数。
- 不读取/不打印/不落盘任何 key（key 由桥注入）。

## 三、pending 附件生命周期

1. `attach_file` 上传成功 → `session.pending_attachments` 追加冻结形状附件（sess.lock）。
2. 下一次模型调用前：`_merge_pending_attachments` 把 pending 并入 `messages` 最后一条 user（`file` 段在前、`text` 在后，按 `file_id` 去重）；turn 起点重建的 `_model_messages` 同样生效。
3. turn 终态：`_finish_turn` / `_terminate_locked`（`_fail_locked` 经此）清空；不泄漏到其他 session（per-session 字段）或下一 turn（转下一条 pending turn 前清理）。
4. 既有 W1c message-level `attachments` 语义不变（node.attachments 路径原样保留，pending 仅追加去重）。

## 四、测试结果（开发侧 pytest 直跑）

| 套件 | 结果 |
|---|---|
| `test_attach_file.py`（新） | **9 passed** |
| `test_task_bash.py` / `test_attachments.py` / `test_search_tools.py` / `test_web_tools.py` | 同批 **138 passed**（含新 9） |
| `test_execution.py` | **20 passed** |

### 红先证（RED → GREEN）

- RED：`test_reports/search_capability/w1d/RED.log` —— 临时把 `attach_file` 移出 `ALLOWED_TOOL_NAMES`，9 例全红（`tool_not_allowed` / 元组断言失败）。
- GREEN：恢复后 9/9 绿（同上）。恢复已核验（`builtin_tools.py:79-80` 含 `attach_file`）。

## 五、残余风险

1. **并发 turn**：pending 以 `session_id` 为键、sess.lock 保护；同一 session 的并发 prompt 在既有执行面串行（worker 单 turn），未新增跨 turn 竞态。但若未来允许同一 session 真并发模型轮次，`_merge_pending_attachments` 对共享 `messages` 列表的原地修改需复核。
2. **清理可靠性**：覆盖 `_finish_turn` / `_terminate_locked` 两条终态路径；`interrupt` 最终走 `_terminate_locked`，已覆盖。异常路径若绕过二者（理论不可达）会残留，但 per-session 且下 turn 前 `_finish_turn` 仍会清。
3. **purpose 规则宽严**：仅强制「PDF/Word/PPT 不接受 `user_data`」；非文档类未强制只允许 `user_data`（避免缺省 `text_recognition` 使 txt/图片缺省调用直接失败）。若上游要求严格双向，需补规则并调整缺省策略。
4. **multipart 文件名编码**：非 ASCII 文件名按 UTF-8 原样写入 header，未加 `filename*=UTF-8''`；当前桥/DeepSeek 场景以 ASCII 为主，未做 RFC 5987。
5. **正式取证**：本次为开发侧 pytest；正式闭合证据应经 `test_entry_adapter.py` 复跑。
