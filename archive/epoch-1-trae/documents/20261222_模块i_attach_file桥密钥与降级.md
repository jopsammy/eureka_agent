---
timestamp: "2026-12-22"
issue_id: "模块i-20261222-01"
status: "已完成"
related_files:
  - "d:/eureka_agent/modules/模块0_核适配层/u0_http_bridge.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/builtin_tools.py"
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/EurekaFilesService.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/pages/settings/EurekaConfigSettings.tsx"
affected_modules: ["模块0", "模块i"]
---

# 20261222 模块i attach_file 桥密钥修通与可读降级

## 第一章：问题分析

- **问题现象**：1.0.0-j 目标机实测 `attach_file(path=..., purpose="user_data")` 返回 `{"ok": false, "error_code": "attach_file_bridge_unavailable", "detail": "桥返回 503（files_provider_unavailable）"}`。
- **影响范围**：模型自主读取本地 PDF/Word/图片等附件的 `attach_file` 工具；不影响主对话、治理、搜索、webfetch。普通用户对功能无印象：它是 2026-11-30「新核搜索能力补齐」加入的模型工具，非聊天输入框附件按钮；设置页深处有上传区但无 README/About 文档；历史记录一直标「实机未测」。
- **根因分析**：桥 `_files_provider_guard()` 只从环境变量 `EUREKA_DEEPSEEK_API_KEY` / `DEEPSEEK_API_KEY` 读 key；打包态主进程把 UI 配置的 DeepSeek key 写入 `<userData>/eureka/provider/provider_keys.json` overlay 供核/搜索读取，但桥不读该 overlay，故打包态稳定 503。dev 态 `start_dev.py` 会注入环境变量，故 dev 未暴露。另当前 503 detail 对模型/用户不够可读。

## 第二章：修复方案

- 在桥侧统一解析文件服务 key：环境变量优先，缺失时回退读取 `EUREKA_PROVIDER_KEYS_PATH` 指向的 `provider_keys.json`（只读、不日志、不响应回显；坏 JSON fail-safe 视为无 key）。
- 无 key 时 503 返回更可读的提示（说明未配置 DeepSeek 文件服务，可配置 key 或改用 read 读取文本），保持 typed error 不影响其他对话链。
- 不改 `public/` schema；若未来要让 attachments/file_id 正式入公共事件契约，另行 s0601。
- **替代方案与否决**：仅隐藏/禁用 attach_file 会失去满血文件输入能力（用户选择修通 Key）；仅改 errno 文案不解决可用性；只文档说明不解决 503。
- **风险评估**：需保证 key 不落日志/不返回响应；overlay 读取失败不能崩溃；多实例共享桥注意每请求读取最新 key；自定义 provider 暂按 DeepSeek 官方 key 名回退。

## 第三章：实现步骤

- [ ] 修改 `u0_http_bridge.py` key 解析与 503 文案，补测试（env 优先/overlay 回退/坏 JSON/无 key/不泄漏）。
- [ ] 核对/更新 `builtin_tools.py` 与 UI 错误映射；运行相关 pytest / vitest。
- [ ] 记录测试结果与残余（不实际调用外部 DeepSeek API 以免费/隐私风险，目标机实测验证）。

## 第四章：预期效果

- **验证方式**：单测覆盖 key resolver；目标机在设置页配置 DeepSeek key 后 `attach_file` 不再 503（需目标机实测）；无 key 时返回可读提示。
- **回滚方案**：回退本变更档关联文件到上一 commit。

## 第五章：执行结果（1.0.0-k）

- **改动文件**：
  - `modules/模块0_核适配层/u0_http_bridge.py`：`_files_api_key()` 改为 `EUREKA_DEEPSEEK_API_KEY` → `DEEPSEEK_API_KEY` → 只读 key overlay（`EUREKA_PROVIDER_KEYS_PATH` → `<EUREKA_USER_DATA_DIR>/eureka/provider/provider_keys.json` → 临时目录 `eureka-provider-keys-<tag>.json`）每调用重读；缺失/坏 JSON/非对象安全回退；503 detail 改为可读提示，`error_code` 保持 `files_provider_unavailable`，密钥不落日志/不回显。
  - `modules/模块i_EurekaProkaryon/session/builtin_tools.py`：`_run_attach_file` 的 503 分支解析桥错误 JSON 的 `error.message` 透传为可读 detail（上限 400 字，缺失则保留兜底）。
  - 测试：`modules/模块0_核适配层/test_bridge_files.py`、`modules/模块i_EurekaProkaryon/session/test_attach_file.py`、`cherry-studio-v1.9/src/main/services/__tests__/BridgeProcessManager.test.ts`。
- **环境传递结论**：`packagedBootstrap.ts:250` 已设置 `EUREKA_PROVIDER_KEYS_PATH`；`BridgeProcessManager` 已将其透传给桥子进程；新增测试固定该透传行为。前端 `EurekaFilesService.pickError` / `formatUploadError` 已透传并展示桥 message，无需改 i18n。
- **测试结果**：`test_bridge_files.py` **12 passed**；`test_attach_file.py` **27 passed**；vitest main `BridgeProcessManager.test.ts` **15 passed**；renderer `eurekaSearchSettings.test.ts` **31 passed**。
- **残余**：仅覆盖官方 DeepSeek key 名，未覆盖自定义 `EUREKA_PKEY_*`；未真实调用 DeepSeek Files API，目标机配置 key 后实测确认。
