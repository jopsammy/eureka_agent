# 叶 B 证据索引：内核自定义请求头透传（2026-12-16）

## 改动文件（绝对路径）

- `D:\eureka_agent\modules\模块i_EurekaProkaryon\session\model_runner.py`
  - 新增 `CUSTOM_HEADER_NAME_RE` / `RESERVED_CUSTOM_HEADERS` / `sanitize_custom_headers` / `_parse_contract_custom_headers`。
  - `ModelRunner.__init__` 增 `headers: dict[str,str] | None = None`，构造期清洗并保存 `_custom_headers`。
  - `ModelRunner.from_provider_contract` 严格解析 provider `headers`（非法形状 `provider_contract_invalid_shape`）并传入。
  - `ModelRunner._build_request` 按「基础头 → opencode 自动 session → 自定义头（大小写不敏感覆盖，保留头豁免）」合并。
  - `status()` 不输出 headers（保持不泄漏）。
- `D:\eureka_agent\modules\模块i_EurekaProkaryon\session\provider_runner_pool.py`
  - `_ProviderSpec` 增 `headers: dict[str,str] = field(default_factory=dict)`。
  - `_parse_provider_specs` 解析并清洗 `headers`（非法形状抛 `ProviderContractError('provider_contract_invalid_shape')`）。
  - `_runner_for` 透传 `headers=spec.headers`；`status()` 不输出 headers。
- `D:\eureka_agent\modules\模块0_核适配层\u0_provider_catalog.py`
  - 新增 `_HEADER_NAME_RE` / `_RESERVED_HEADERS` / `_provider_headers`（`headers` / `extra_headers` 同规则规范化）。
  - `normalize_catalog` 仅非空时写入 `"headers"`；非法形状抛 `ProviderCatalogError("provider_catalog_invalid_shape")`；无 headers 输出逐字不变。
- `D:\eureka_agent\modules\模块i_EurekaProkaryon\session\test_model_runner_custom_headers.py`（新增）
- `D:\eureka_agent\modules\模块0_核适配层\test_u0_provider_catalog.py`（追加 `HeadersNormalizationTests`）

## RED（实现前，经 test_entry_adapter）

- out：`test_reports/provider_headers_20261216/leaf_b/red_new_tests.txt`
- evidence：`test_reports/provider_headers_20261216/leaf_b/red_adapter_r2/`
- 尾行：`28 failed, 23 passed in 2.15s`（失败均对应 headers 新功能缺失，无语法误红）

## GREEN 新测试（经 test_entry_adapter）

- out：`test_reports/provider_headers_20261216/leaf_b/green_new_tests.txt`
- evidence：`test_reports/provider_headers_20261216/leaf_b/green_new_adapter_r2/`
- 尾行：`45 passed, 6 subtests passed in 1.67s`（ELAPSED_S 2.68）

## 受影响回归（10 个文件，经 test_entry_adapter）

- out：`test_reports/provider_headers_20261216/leaf_b/green_regression.txt`
- evidence：`test_reports/provider_headers_20261216/leaf_b/green_regression_adapter/`
- 尾行：`138 passed, 6 subtests passed in 3.87s`（ELAPSED_S 5.02）

## 真实连通（经 test_entry_adapter）

- 脚本：`test_reports/provider_headers_20261216/leaf_b/verify_custom_headers_live.py`
- evidence：`test_reports/provider_headers_20261216/leaf_b/live_adapter/`
- 结果：`test_reports/provider_headers_20261216/leaf_b/verify_custom_headers_result.json`
- status=PASS；http_status=200；text_len=2（含 OK）；latency_ms=5145；model=deepseek-v4.1-flash
- headers_applied：custom_session_header_sent=true / x_eureka_probe_sent=true / authorization_is_bearer=true / content_type_json=true
- 资源：start avail=10957.3MB rss=27.0MB；end avail=11027.2MB rss=31.3MB
- 密钥扫描：`secret_scan_result.json` → scanned_files=70, secret_hits=0

## 覆盖对照

- a) contract headers → Pool.resolve → chat 到 fake server：`test_contract_headers_reach_fake_server`
- b) 保留头被丢 / 基础头保持：`test_reserved_headers_dropped_and_core_headers_preserved`
- c) x-opencode-session 覆盖 / 自动头 / 非 opencode：`test_custom_opencode_session_header_overrides_auto`、`test_opencode_family_without_custom_still_has_auto_session`、`test_non_opencode_provider_no_auto_session_but_custom_headers_sent`
- d) 自定义 UA：`test_custom_user_agent_overrides_default`
- e) 非法形状 / 非法名 / CRLF / 保留名：`test_invalid_contract_headers_shape_raises_typed`、`test_non_string_key_raises_in_spec_parser`、`test_invalid_names_crlf_nul_dropped_valid_kept`
- f) 热重载：`test_contract_headers_hot_reload`
- g) from_provider_contract：`test_from_provider_contract_carries_and_filters_headers`、`test_from_provider_contract_invalid_headers_shape_raises`
- h) status 不泄漏：`test_status_does_not_leak_header_values`
- i) u0 catalog：`HeadersNormalizationTests`（5 方法 + 6 subTests）
- j) responses / streaming：`test_responses_path_request_carries_custom_headers`、`test_responses_chat_path_carries_custom_headers`、`test_streaming_path_carries_custom_headers`

## 残差 / 未闭合

- 无功能残差；14 个既有/新增头部代理行为均按组级契约实现。
- 非本叶范围：Cherry main 契约写入侧（叶 A）与组 lead 整合验收。
- 真实验证只观测到 HTTP 200 与请求构造层 header 合并证据（opencode 服务不回显自定义头）；不伪造服务端回显。
