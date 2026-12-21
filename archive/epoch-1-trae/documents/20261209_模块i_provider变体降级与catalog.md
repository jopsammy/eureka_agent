---
timestamp: "2026-12-09 00:00:00"
issue_id: "模块i-20261209-01"
status: "已完成"
related_files:
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/provider_runner_pool.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/test_provider_runner_pool.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/http_api.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/test_provider_catalog.py"
affected_modules: ["模块i_EurekaProkaryon"]
---

# 模块i：provider 变体降级（unknown_variant_policy）与 catalog 端点

## 写面登记

- 本批写面（模块i 内部实现 + 测试）：
  - `session/provider_runner_pool.py`（variant 解析降级 + catalog 字段 + status）
  - `session/test_provider_runner_pool.py`（variant 用例扩展）
  - `session/http_api.py`（新增 `GET /api/provider/catalog` 脱敏端点）
  - `session/test_provider_catalog.py`（新增 catalog 端点契约测试）
- **不改**：`public/**`、`cherry-studio-v1.9/**`、`current-note.md`、`.eureka/agents/**`、`contracts/provider_contract.json`。
- 本批为「代码兜底」，契约文件不动；`strict` 语义可由用户在契约里按 provider 声明 `unknown_variant_policy` 启用。

## 第一章：问题分析

### 问题现象

`lelouch-a` / `schneizel-b` 等自定义 agent 的 md 中写死 `variant: max`。provider 契约（`contracts/provider_contract.json`）里没有任何 `variants` 声明，`ProviderRunnerPool.resolve()` 在 `_resolve_variant` 处对未知 variant 直接抛 `ProviderContractError("provider_contract_variant_missing")`，`ExecutionService._resolve_runner` 把它转成 `ModelBlockedError`，于是这类 agent 一拉起即失败、无法执行。

### 影响范围

- 自定义 agent 绑定/会话 prompt：只要所选 variant 未在 provider 契约中声明即被阻断。
- 设置页看不到「可用 provider / 模型 / variant」，无法自行纠正。

### 根因分析

- `provider_runner_pool._resolve_variant`（原 `provider_runner_pool.py:359-372`）把「未知 variant」一律当致命错误；
- 契约是「单一真相源」，但真实 agent 配置里存在游离 variant，二者没有降级通道；
- 缺少一个脱敏的 catalog 读面给设置页消费。

## 第二章：修复方案

1. **provider 池为 catalog 单一真相源**：在 `_ProviderSpec` 增 `unknown_variant_policy`，枚举 `strict|fallback|ignore`，缺省 `fallback`。
   - `strict`：保持现状（未知 variant 抛 `provider_contract_variant_missing`）。
   - `fallback`（默认）：未知 variant 降级到 `default_variant`（可能 None），并在 `ResolvedRunner.variant_fallback` 留痕、写一条 warning 日志（不打印 key/base_url）。
   - `ignore`：未知 variant 不套用任何 options（`applied=None`、`options={}`），留痕。
2. **`ResolvedRunner` 增字段**：`variant_requested` / `variant_applied` / `variant_fallback`，保留 `variant`（= applied，向后兼容）。
3. **新增脱敏 catalog**：`GET /api/provider/catalog` 返回 `{"providers": {name: {models, variants, default_variant, unknown_variant_policy}}}`，不含 base_url / api_key_env / credential_present / key。
4. 契约文件不改，默认 fallback 由代码兜底。

### 替代方案

- 直接改契约给所有 provider 声明 `max` variant：拒绝。会污染公共真相源、把具体 agent 的偏好写进 provider 契约，且无法覆盖未来任意未知 variant。
- 在 `execution._resolve_runner` 捕获并吞掉错误：拒绝。降级策略属于 provider 池（真相源）职责，散落到调用点会多点漂移。

### 风险评估

- 默认从「抛错」改成「fallback」会改变未知 variant 的行为；由新增 `strict` 保留旧语义（并把既有 strict 用例显式声明 policy）。
- fallback 可能导致请求带上非预期 options：仅当 `default_variant` 存在时才会套用，否则 `{}`；已在 `variant_fallback` 留痕，可观测。

## 第三章：实现步骤

- [x] 1. `_ProviderSpec` 增 `unknown_variant_policy: str = "fallback"`。
- [x] 2. `_parse_provider_specs` 读取并校验 `unknown_variant_policy`（非法 → `provider_contract_invalid_shape`）。
- [x] 3. `_resolve_variant` 返回 `(options, applied_variant, fallback_info)`，实现 strict/fallback/ignore。
- [x] 4. `ResolvedRunner` 增 `variant_requested` / `variant_applied` / `variant_fallback`；`resolve` 组装并写 warning。
- [x] 5. `status()` 增 `unknown_variant_policy`。
- [x] 6. `http_api` 新增 `GET /api/provider/catalog` + `_sanitize_provider_catalog` + 池解析。
- [x] 7. 扩展 `test_provider_runner_pool.py`（fallback / strict / ignore / 回归 / 非法 policy / status）。
- [x] 8. 新增 `test_provider_catalog.py`（200 形状 + 脱敏）。
- [x] 9. 红先证：fallback 用例在旧实现（抛错）下红、改后绿。

## 结果（实际修改 / 测试 / 经验）

### 实际修改文件

- `modules/模块i_EurekaProkaryon/session/provider_runner_pool.py`
  - `_ProviderSpec.unknown_variant_policy`（默认 fallback）；解析校验非法值；
  - `_resolve_variant` → `(options, applied_variant, fallback_info)`；strict/fallback/ignore；
  - `ResolvedRunner` 增 `variant_requested/variant_applied/variant_fallback`（保留 `variant`=applied）；
  - `resolve` 组装字段 + fallback warning（不含 key/base_url）；
  - `status()` provider 项增 `unknown_variant_policy`。
- `modules/模块i_EurekaProkaryon/session/http_api.py`
  - 新增 `_sanitize_provider_catalog`（白名单投影，剥 base_url/api_key_env/credential_present/key）；
  - `ExecutionApp.provider_pool_for_catalog()`（复用 service 池或按 env 惰性建池）；
  - `GET /api/provider/catalog` 路由 + handler（无池 → 200 空表；契约非法 → 503）。
- `modules/模块i_EurekaProkaryon/session/test_provider_runner_pool.py`（variant 用例扩展 + strict 显式化 + 日志脱敏）
- `modules/模块i_EurekaProkaryon/session/test_provider_catalog.py`（新增）

### 测试命令与结果

```
python -m pytest test_provider_runner_pool.py test_provider_catalog.py -q
# 27 passed in 1.26s
python -m pytest test_context_usage_model_contract.py test_execution_agent_bind.py test_local_chat_sidecar.py -q
# 29 passed in 0.64s
```

### 红先证

- 旧实现语义下（未知 variant → 抛 `provider_contract_variant_missing`），对 `variant="max"` + `default_variant="fast"` 的 fallback 用例 **RED confirmed**（抛错）；
- 新实现下同一用例 GREEN（降级到 `fast`，`variant_fallback={"requested":"max","applied":"fast","policy":"fallback"}`）。

### catalog 响应样例（真实契约，脱敏后）

```json
{"providers": {
  "deepseek": {"models": ["deepseek-flash","deepseek-v4-flash","deepseek-v4-pro"],
               "variants": [], "default_variant": null, "unknown_variant_policy": "fallback"},
  "eureka-local": {"models": ["qwen2.5-0.5b-instruct-q3_k_m"],
               "variants": [], "default_variant": null, "unknown_variant_policy": "fallback"},
  "minimax": {"models": ["MiniMax-M2.7","MiniMax-M2.7-highspeed","MiniMax-M3","MiniMax-M4"],
               "variants": [], "default_variant": null, "unknown_variant_policy": "fallback"}
}}
```

（`status()` 原始面含 `base_url` / `credential_present`，已被 `_sanitize_provider_catalog` 剥离。）

### 未跑项

- 未做真实 provider 请求（本批为解析/降级/端点契约层，fake provider 零费用）。
- 契约 `unknown_variant_policy: strict` 的线上启用由用户按需声明（本批按约定不改 `provider_contract.json`）。

## 第四章：预期效果与回滚

### 验证方式

- `pytest session/test_provider_runner_pool.py session/test_provider_catalog.py`（经 Python subprocess 调 node/py，符合本机安全层约束）。
- fallback 用例：未知 variant 不抛错、`variant_applied == default_variant`、`variant_fallback` 记录 requested/applied。
- strict 用例：仍抛 `provider_contract_variant_missing`。
- catalog：200、含 models/variants/default_variant/unknown_variant_policy、不含 key/base_url/credential。

### 回滚方案

- 代码回退本批 4 个文件；
- 或运行时把相关 provider 契约声明 `unknown_variant_policy: "strict"` 恢复「未知 variant 即失败」语义，无需改代码。
