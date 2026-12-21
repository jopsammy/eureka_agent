# W2B · DeepSeek Files API 桥面透传 + prompt 附件透传 — 结果

- 日期：2026-11-29
- 角色：叶（实现 + 自测）
- 写面：`modules/模块0_核适配层/u0_http_bridge.py`（add-only）、`modules/模块0_核适配层/test_bridge_files.py`（新建）、本文件
- 未改动：`_ROUTES` 42 条、`_DurableToolMapper`、核、cherry、TUI、`public/**`

## 一、改动落点（行号 = 交付时文件）

| 内容 | 行区间 |
|---|---|
| Files 代理常量 / 异常 / env 解析 / 上游透传函数 | `u0_http_bridge.py:6272-6367` |
| `_send_prompt_with_attachments`（带附件 prompt 投递） | `:6369-6399` |
| 新路由（`_BP2_NATIVE_ROUTES` 尾部 3 条） | `:6556-6561` |
| `_handle_send_prompt` attachments 读取/浅校验/分派 | `:6877-6888`、`:6911-6916` |
| `_handle_files_upload / _list / _delete` | `:7843-7947` |
| `_BridgeServerMetrics` files 计数初始化 + `mark_files_event` | `:9523-9545` |
| healthz snapshot `files` 块 | `:9840-9846` |

## 二、端点与语义

| 方法/路径 | 上游 | 语义 |
|---|---|---|
| `POST /api/files` | `POST {base}/files` | multipart **原始 body 逐字节直转**；`purpose` 在 `file` 之前的顺序由客户端保证，桥不解析/不重排；上游 JSON 原样回传 |
| `GET /api/files` | `GET {base}/files` | 仅透传白名单查询参数 `after` / `limit` / `order` / `purpose` |
| `DELETE /api/files/:id` | `DELETE {base}/files/:id` | 路径段 `quote(fid, safe="")` 后透传 |

- `{base}` = `EUREKA_DEEPSEEK_BASE_URL`，默认 `https://api.deepseek.com`。
- 鉴权：`EUREKA_DEEPSEEK_API_KEY` 优先，回退 `DEEPSEEK_API_KEY`；只进上游 `Authorization: Bearer` 头。
- 超时：`POST /api/files` = 180s（`EUREKA_FILES_UPLOAD_TIMEOUT_S` 可覆写，非法/非正值回落 180s）；`GET` / `DELETE` = 30s。
- 大小前置：`Content-Length > 100MiB` → 413，**不读 body**、关闭连接；缺/非法 `Content-Length` → 411；非 multipart → 415（本地守门，避免不可保证顺序的误用）。
- 响应只回传 `status + body + Content-Type`，不回传上游其它响应头；密钥不落日志、不入响应。

## 三、错误映射表

| 场景 | 桥输出 |
|---|---|
| 缺 key（两个 env 都空） | `503` `{"error":{"code":"files_provider_unavailable","message":...}}` |
| 上游 4xx / 5xx（含 413 / 429 / 504） | **原样透传 status + body**（`files` 计数记 upstream_error） |
| 网络不可达 / DNS / 连接拒绝 | `502` `{"error":{"code":"files_upstream_unreachable",...}}` |
| 超时（上传 180s / 其它 30s） | `504` `{"error":{"code":"files_timeout",...}}` |
| `Content-Length > 100MiB` | `413` `{"error":{"code":"files_file_too_large",...}}`（不读 body） |
| 缺/非法 `Content-Length` | `411` `{"error":{"code":"files_length_required",...}}` |
| 非 `multipart/form-data` | `415` `{"error":{"code":"files_multipart_required",...}}` |
| `attachments` 非 list / 长度 >20 | `400`（`ValueError` → 现有 `EUREKA_BAD_REQUEST` 管道） |

## 四、healthz 新增键（add-only，位于 `bridgeCounters.files`）

```json
"files": {"uploads": 0, "upload_failures": 0, "lists": 0, "deletes": 0, "upstream_errors": 0}
```

- 计数口径：成功 2xx 上传 = `uploads`；上传非 2xx/网络/超时/缺 key/超限 = `upload_failures`；GET / DELETE 每次尝试计 `lists` / `deletes`；任一上游 ≥400 或网络/超时 = `upstream_errors`。
- `metrics` 不存在的自定义 server（如既有 `SimpleNamespace(_metrics=None)` 单测）→ 省略 `files` 块，不改变旧输出。

## 五、prompt 附件透传

`_handle_send_prompt` add-only：
- 读取请求体可选 `attachments`；
- 浅校验：必须 `list` 且 `len <= 20`，否则 400；不做语义校验（核负责）；
- 原样放进核 `POST /session/:sid/prompt_async` 的 body（顶层 `attachments`，字段名不改写）；`parts` / `agent` 语义不变；
- 无 `attachments` 时逐字节走原 `send_prompt` 路径（零行为变化）；
- 带 `attachments` 时经 `_kernel_cfg._request_json` 投递，沿用 `send_prompt` 的瞬态 503 有界重试常量与判定（`SEND_PROMPT_TRANSIENT_RETRY_DELAYS` / `_is_transient_send_prompt_503`），不复制规则值。

## 六、测试结果

### 新增 `test_bridge_files.py`（9 用例，全绿）

```
python -m pytest "modules/模块0_核适配层/test_bridge_files.py" -q
9 passed in 1.70s
```

覆盖：multipart 顺序 + Authorization + 原样回传；缺 key 503；上游 413/429/504 透传；超限 413 不读 body（原始 socket 不发 body，不阻塞）；GET 参数透传；DELETE 路径透传；attachments 原样透传 + 形状 400；healthz 计数递增。

### 红先证（RED）

临时移除 `_BP2_NATIVE_ROUTES` 中 3 条 `/api/files` 路由后运行本测试：

```
7 failed, 2 passed in 2.12s
（失败均为 404 {"error":{"name":"ValueError","message":"桥接未暴露端点: POST /api/files"}}）
```

恢复路由后 9 passed → 证明判据能红、实现后转绿（非恒真）。
**诚实边界**：RED 阶段仅移除路由，未回滚 `_send_prompt` 附件分派与 `_handle_files_*` 方法体，故 2 个附件用例当时仍为绿；本轮附件判据的红先证未单独留存（其“形状 400”仍可区分实现前 422/未校验）。如需严格两跑全量红先证，应在实现前完整回滚 add-only 区段再跑一次。

### 回归

| 套件 | 结果 |
|---|---|
| `test_u0_blackbox.py` | passed（`_ROUTES` 42 冻结、17 条逐字冻结断言通过） |
| `test_u0_http_bridge.py` | **95 passed, 1 failed（基线既有，见下）** |
| `test_f37_w1_d2_prokaryon_tool.py` + `test_search_tool_frames.py` | `29 passed` |
| `test_u0_session_list_proxy.py` + `test_f37_w1_snapshot.py` + `test_f37_w1_bridge_composition.py` | `43 passed` |
| `test_f702_yellow_bridge_semantics.py` + `test_u0_bridge_queue_profile_backpressure.py` + `test_u0_bridge_coalesce.py` | `40 passed` |

**`_ROUTES` 计数**：`42`（不变）。`_BP2_NATIVE_ROUTES`：`12 → 15`。

## 七、基线既有失败（非本叶引入）

- `test_u0_http_bridge.py::TestHumanWaitKeepsSseAlive::test_live_client_survives_many_silent_check_cycles`
  - 现象：`AttributeError: '_Handler' object has no attribute 'server'`（落在 `_stream_events` 既有的 A4 行 `_metrics = getattr(self.server, "_metrics", None)`）。
  - 归因：该用例的 fake `_Handler` 未提供 `server` 属性；`_stream_events` 该行属既有代码，本叶未触碰（本叶改动全为 add-only 独立区段）。
  - 诊断佐证：给 fake `_Handler` 补 `server = SimpleNamespace(_metrics=None)` 后，同一路径 `checks=4 / frames=4`（通过）。
- `test_u0_gb2_endpoints.py::TestGb2RoutePlacement::test_new_routes_only_in_bp2_native_list`
  - 现象：`len(bp2)` 断言 `8`，实现前基线已为 `12`（现为 `15`）。断言计数早已陈旧，非本叶引入；本叶未改该测试、未改既有 BP2 条目。

## 八、残余风险

1. **multipart 健壮性**：桥不解析 multipart，完全依赖客户端保证 `purpose` 先于 `file`；若客户端顺序错误，上游返 400 原样透传（不会静默纠正）。边界字符串/编码不做校验。
2. **大文件内存**：通过大小前置（`Content-Length ≤100MiB`）与整块读入/转发控制；单请求峰值约 = body 大小（≤100MiB）。**不支持 chunked 上传**（411）；并发上传数受桥 worker 槽限制，未新增专门配额。
3. **超时口径**：客户端若在 180s 前后断开，桥侧上游请求会继续到超时（urllib 同步阻塞在 handler 线程，不随客户端断开取消）。
4. **`_request_json` 内部私有面**：带附件路径复用适配层私有 `_request_json` / `_is_transient_send_prompt_503`（同包内既有先例，如 `_kernel_cfg.fetch_session_state`）；若适配层改签名会在此处显性失效。
5. **计数为进程内累计**，多实例下各自独立；`upload_failures` 含本地前置拒绝，不等同上游失败。
6. **响应头最小化**：上游非 JSON（如 502 HTML）会以原 `Content-Type` 回传客户端，桥不解析。
7. 附件分支的瞬态 503 重试未在单测中覆盖（本叶用 mock 核 client 验证 body，未模拟 503 序列），沿用的是既有 `send_prompt` 常量/判定函数。

## 九、复核命令

```powershell
python -m pytest "modules/模块0_核适配层/test_bridge_files.py" -q
python -m pytest "modules/模块0_核适配层/test_u0_blackbox.py" "modules/模块0_核适配层/test_u0_http_bridge.py" -q
python -c "import sys; sys.path.insert(0,r'modules'); import 模块0_核适配层.u0_http_bridge as b; print(len(b._BridgeHandler._ROUTES), len(b._BridgeHandler._BP2_NATIVE_ROUTES))"
```
