---
timestamp: "2026-12-15 19:40:10"
issue_id: "模块0-20261215-31"
status: "已完成"
related_files:
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/types/provider.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/config/providers.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/config/models/default.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/i18n/label.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/i18n/locales/zh-cn.json"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/i18n/locales/en-us.json"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/i18n/locales/zh-tw.json"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/store/migrate.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/store/index.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/assets/images/providers/opencode.svg"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/config/__tests__/opencodeProviders.test.ts"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/model_runner.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/execution.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/test_model_runner_opencode_session_header.py"
  - "d:/eureka_agent/cherry-studio-v1.9/src/main/services/agents/services/__tests__/prokaryonProviderContract.test.ts"
affected_modules: ["模块0", "模块i_EurekaProkaryon"]
---

# 新增内置 provider opencode / opencode-go 并打通 Prokaryon 内核调用链路

## 第一章：问题分析

### 问题现象

Eureka 内置 provider 列表（Cherry 系统内置 provider，渲染层 `SYSTEM_PROVIDERS_CONFIG` 体系）不包含 `opencode`（OpenCode Zen）与 `opencode-go`（OpenCode Go），用户在 GUI 中无法选择这两个 provider 及其模型；即使手工添加，Prokaryon 内核链路也因缺少 OpenCode 端点要求的 `x-opencode-session` 请求头而失败。

### 影响范围

- Cherry 渲染层内置 provider 注册、模型列表、i18n、logo、持久化迁移、构建产物 `out/`。
- Cherry main 契约同步 `prokaryonProviderContract`（既有实现对任意 provider 通用，仅补测试锁定行为）。
- Prokaryon 内核 `ModelRunner` 请求头构造（chat / responses / streaming 共用 `_build_request`）。

### 根因分析

1. 内置 provider 注册面（`types/provider.ts` `SystemProviderIdSchema` / `SystemProviderIds`、`config/providers.ts` `SYSTEM_PROVIDERS_CONFIG` / `PROVIDER_LOGO_MAP` / `PROVIDER_URLS`、`config/models/default.ts` `SYSTEM_MODELS`、`i18n/label.ts` `providerKeyMap`、三语 locale、logo 资产）均为按 `SystemProviderId` 全量约束的静态表；未注册时 GUI 无入口，既有用户档案也不会被迁移补齐。
2. `modules/模块i_EurekaProkaryon/session/model_runner.py` 的 `_build_request` 只发送 `Content-Type` / `Authorization` / `User-Agent`。2026-12-15 实测 `POST https://opencode.ai/zen/go/v1/chat/completions`（model=`deepseek-v4.1-flash`，key 运行时取自本机 `~/.local/share/opencode/auth.json` 的 `opencode-go` 条目）无 `x-opencode-session` 时返回 HTTP 400 `{"type":"error","error":{"type":"MissingSessionID",...}}`；带非空 `x-opencode-session` 返回 HTTP 200。

### 已核实事实（2026-12-15）

- `GET https://opencode.ai/zen/v1/models`：129 条；`type` 分布：chat 85、embedding 12、video 7、transcription 7、speech 6、decision 5、image 5、realtime 2。
- `GET https://opencode.ai/zen/go/v1/models`：37 条；`type` 分布：chat 31、decision 3、embedding 3；含 `deepseek-v4.1-flash`。
- 本机 `auth.json` 的 `opencode` key 实测 HTTP 401 `Invalid credential`（端点可达；key 本身失效/需人类刷新）→ 如实登记为残差，不伪造修复。

## 第二章：修复方案

### 方案描述

1. **组级契约（两叶共用）**：
   - provider id：`opencode`、`opencode-go`；`isSystem: true`、`type: 'openai'`、`apiKey: ''`、`enabled: false`。
   - display name：`OpenCode Zen` / `OpenCode Go`；i18n key：`provider.opencode` / `provider.opencode-go`。
   - `apiHost`：`opencode` → `https://opencode.ai/zen/v1`；`opencode-go` → `https://opencode.ai/zen/go/v1`（尾无斜杠）。
   - `SYSTEM_MODELS`：以实时 `/models` 条目的 `type === 'chat'` 为过滤规则（排除 embedding / speech / transcription / image / video / realtime / decision 等非 chat 模型）；2026-12-15 实得 opencode 85 个、opencode-go 31 个；必须包含 `deepseek-v4.1-flash`。模型对象 `provider` = 对应 provider id，`id`/`name` = 模型 id，`group` 合理分组。
   - 内核请求头：provider 家族为 `opencode` / `opencode-go`（`self.provider` 以 `opencode` 开头，或 base_url host 为 `opencode.ai` / 其子域）时加 `x-opencode-session`；值优先该次 chat 传入的 session id，缺省用每 runner 稳定非空 id（如 `eureka-<uuid4hex>`）；非 opencode 家族不得加该头。
2. **叶 A（Cherry 渲染层内置 provider 注册）**：`types/provider.ts` + `config/providers.ts` + `config/models/default.ts` + `i18n/label.ts` & 3 个 locale + logo 资产 + `store/migrate.ts`（`'214'` addProvider 两个 provider）+ `store/index.ts`（`version: 214`）+ 相关单测；重建 `cherry-studio-v1.9/out/`（不重启运行中的 Cherry）。
3. **叶 B（Prokaryon 内核 transport 修复 + 真实连通验证）**：`model_runner.py` 加 `x-opencode-session`（含可选 session_id 传递；`execution.py` 调用点按 `_runner_accepts_*` 模式兼容 stub runner）；补 Python 单测（fake HTTP server 断言无头→有头 / opencode 家族加头 / 非家族不加头 / streaming 带头）先 RED 后 GREEN；跑受影响回归；真实连通验证（独立脚本落 `test_reports/.../`，运行时读 auth.json 的 `opencode-go` key，绝不打印/落盘；stream=False 与 stream=True 实测 200 + 文本；ProviderRunnerPool + 临时契约走 resolve→chat）；补 Cherry main `prokaryonProviderContract.test.ts` 的 opencode/opencode-go 条目映射测试并跑该套件。

### 替代方案

- 在 Cherry main 白名单写死 opencode provider：不解决渲染层模型可选 / 契约 / 迁移入口，否决。
- 专用 HTTP 代理转发 opencode 请求：增加进程与故障面，否决；直接在 `ModelRunner` 加请求头改动最小。
- 用 `apiHost` 写完整 `/chat/completions` 路径：与既有 `_endpoint` 约定及 `formatApiHost` 语义冲突，否决。

### 风险评估

- 渲染层全量 `Record<SystemProviderId, ...>` 约束由 TS 类型检查兜底；持久化迁移 `'214'` 仅幂等 `addProvider`（不覆盖已有 provider）。
- 内核仅对 opencode 家族加头，非家族请求头逐字不变；session id 缺省稳定值保证同 runner 重试不空。
- 回滚：撤销本批代码改动与 `'214'` 迁移条目（还原 `version`）、删除 `out/` 重建产物或回退构建。
- 人类裁决：不把 API Key 预填进 Cherry 持久化存储（`apiKey: ''`）；验证用本机 `auth.json` 现有 key，不修改 Cherry 持久化存储；不重启运行中的活栈。

## 第三章：实现步骤

- [x] 变更档落盘（本文件，先于改码）。
- [x] 叶 A：Cherry 渲染层内置 provider 注册面全量接入 + 迁移 `'214'` + 单测（RED→GREEN）。
- [x] 叶 A：相关渲染层测试 / 类型检查，重建 `out/` 并取证。
- [x] 叶 B：`model_runner.py` 请求头 + `execution.py` session id 透传（stub runner 兼容）。
- [x] 叶 B：Python 单测 RED→GREEN + 受影响回归。
- [x] 叶 B：真实连通验证（opencode-go stream=False/True + ProviderRunnerPool 临时契约链路；记录 opencode 401 残差）。
- [x] 叶 B：Cherry main `prokaryonProviderContract.test.ts` 补测试并跑该套件。
- [x] 组级整合验收：核对产物、写面无冲突、未越界、残差登记，回填本档实现结果。

## 第四章：预期效果

### 验证方式

- 渲染层：相关 vitest 通过；typecheck 中涉及 provider 注册面的类型错误为零（既有无关失败如实登记）；`out/` 产物包含新 provider 的 display name / apiHost / i18n 证据。
- 内核：opencode 家族请求带 `x-opencode-session`（无头→有头、家族判定、非家族回归、streaming 路径）；真实调用 opencode-go `deepseek-v4.1-flash` stream=False / stream=True HTTP 200 且文本非空；`ProviderRunnerPool` 临时契约 resolve→chat 成功；opencode 本地 key 401 如实登记残差。
- 未做/不覆盖：不重启活栈；不预填 Cherry 持久化存储；不修改 `public/**` / `.eureka/**` / 生产 `provider_contract.json`。

### 回滚方案

- 内核：还原 `model_runner.py` / `execution.py` 改动即可恢复原请求头行为（opencode 家族将重新缺头 400，不影响其他 provider）。
- 渲染层：还原注册面与 `'214'` 迁移、`version` 回退 213，并重新构建 `out/`。

### 实现结果

#### 1. 实际修改文件

叶 A（Cherry 渲染层；task_id `ses_d86bf6bfaffeg6Se5w8ECO9BM7`）：
- `cherry-studio-v1.9/src/renderer/src/types/provider.ts`（`SystemProviderIdSchema` / `SystemProviderIds` 加入 `opencode` / `opencode-go`）
- `cherry-studio-v1.9/src/renderer/src/config/providers.ts`（`SYSTEM_PROVIDERS_CONFIG`、`PROVIDER_LOGO_MAP`、`PROVIDER_URLS` 加入两 provider；`apiHost` 与契约一致；`apiKey: ''`、`enabled: false`）
- `cherry-studio-v1.9/src/renderer/src/config/models/default.ts`（基于实时 GET `/models` 过滤 `type === 'chat'`：opencode 85、opencode-go 31；含 `deepseek-v4.1-flash`；确定性分组）
- `cherry-studio-v1.9/src/renderer/src/i18n/label.ts` + `i18n/locales/{zh-cn,en-us,zh-tw}.json`（`OpenCode Zen` / `OpenCode Go`）
- `cherry-studio-v1.9/src/renderer/src/assets/images/providers/opencode.svg`（新建 logo；两 id 共用映射）
- `cherry-studio-v1.9/src/renderer/src/store/migrate.ts`（`'214'` 幂等 `addProvider` 两 provider）
- `cherry-studio-v1.9/src/renderer/src/store/index.ts`（persist `version: 214`）
- `cherry-studio-v1.9/src/renderer/src/config/__tests__/opencodeProviders.test.ts`（新增 7 项纯逻辑测试）
- 证据目录：`test_reports/opencode_provider_20261215/leaf_a/**`（含 `EVIDENCE_INDEX.md`、模型源 JSON、RED/GREEN/既有测试、typecheck、构建日志与 `out/` grep 证据）

叶 B（Prokaryon 内核 + Cherry main 测试；task_id `ses_d86a5cd31ffesTGZjWtgFRe4u1`）：
- `modules/模块i_EurekaProkaryon/session/model_runner.py`（`OPENCODE_SESSION_HEADER='x-opencode-session'`；每 runner 稳定默认 `eureka-<uuid4hex>`；`_is_opencode_family()` 按 provider 前缀 / base_url host `opencode.ai` 或子域判定；`chat(..., session_id=None)`；`_build_request(payload, session_id=None)` 仅对 opencode 家族加头，responses/chat/streaming 三路径透传；`DEFAULT_USER_AGENT` 未改）
- `modules/模块i_EurekaProkaryon/session/execution.py`（新增 `_runner_accepts_session_id`；`_model_chat` legacy / `_delta_attempt` 与 compaction 调用点在 runner 接受时传 `session_id=sess.session_id`，stub runner 兼容）
- `modules/模块i_EurekaProkaryon/session/test_model_runner_opencode_session_header.py`（新增 8 项本地 fake server 测试）
- `cherry-studio-v1.9/src/main/services/agents/services/__tests__/prokaryonProviderContract.test.ts`（仅补 3 项映射/密钥同步测试；生产 TS 未改）
- 证据目录：`test_reports/opencode_provider_20261215/leaf_b/**`（含 `EVIDENCE_INDEX.md`、RED/GREEN/回归、`verify_live_opencode.py` 与结果 JSON）

#### 2. 测试与验证结果

- 叶 A 新增测试（经 `test_entry_adapter.py`，轨迹 `leaf_a/green_adapter/`）：PASS，`Test Files 1 passed (1) / Tests 7 passed (7)`；RED 基线 `leaf_a/red_adapter_run3/` 为 `Tests 7 failed (7)`。group lead 独立复跑同测试：rc=0，`Test Files 1 passed (1) / Tests 7 passed (7)`（`group_lead_verify/renderer_green.txt`）。
- 叶 A 相关既有测试（经 adapter）：`provider.test.ts` PASS、`store/__tests__/migrate.test.ts` PASS。
- 叶 A 受影响文件定向类型检查：修改/新增 7 文件 error = 0（`leaf_a/typecheck_affected_1600.txt`）。
- group lead 全量 `tsgo -p tsconfig.web.json` 复跑（直接 subprocess，33.71s，`group_lead_verify/typecheck_web_tsgo.txt`）：rc=2，共 20 条 error 分布于 8 个**既有无关文件**；修改文件命中 0（原 adapter 资源门阻塞残余已由本轮直接复跑消解）。
- 叶 A `out/` 重建：`leaf_a/run_build_startdev_style.py`（start_dev 同构：文件句柄 stdout/stderr、pop `NODE_OPTIONS`）rc=0，耗时 17.28s（main 4.68s / proxy 240ms / preload 32ms / renderer 10.48s）；`out/renderer` 更新至 2026-12-15 19:36:46（`out/main`、`out/preload`、`out/proxy` 同步更新）。`leaf_a/out_grep_evidence.txt` 命中：`OpenCode Go`×4、`OpenCode Zen`×4、`https://opencode.ai/zen/go/v1`×3、`https://opencode.ai/zen/v1`×3、`opencode-go`×16，且含新 SVG logo 片段；group lead 独立扫描 `out/renderer` 计数一致。
  - 排障留痕：此前 PIPE capture + 设置 `NODE_OPTIONS` 的构建尝试在 renderer `transforming...` 后 CPU 归零挂起（280s/600s 超时）；改用 start_dev 同构（文件句柄 + 不设 `NODE_OPTIONS`）后 17.28s 完成。失败日志保留于 `leaf_a/build_direct*.txt`。
- 叶 B Python 新增单测 RED：`leaf_b/red_direct.txt` 7 failed / 1 passed（通过项 = 非 opencode 家族对照，判据非恒真）；GREEN + 受影响回归（经 adapter）：`leaf_b/green_new_and_regression.txt` **72 passed**（新增 8 + `test_model_stream_tool_calls` / `test_provider_runner_pool` / `test_model_responses_transport` / `test_model_runner_user_agent` / `test_provider_contract`）；stub runner 回归 **53 passed**；`test_execution.py` 整套 **21 passed**。group lead 独立复跑新增测试：`8 passed in 0.45s`。
- 叶 B 真实连通（经 adapter `leaf_b/live_adapter_r2/`；结果 key 已脱敏，证据目录扫描 `secret_hits=0`）：`verify_live_opencode_result.json` overall PASS。
  - opencode-go `deepseek-v4.1-flash` stream=False：HTTP 200，text `OK`（len 2），1687ms；
  - opencode-go stream=True：HTTP 200，text `OK`（len 2），chunks=4，1514ms；
  - `ProviderRunnerPool` + 临时契约 resolve→chat：HTTP 200，text `OK`，1341ms，runner provider/base_url/model/credential 与 session 头逻辑符合；
  - opencode（Zen）本地 auth.json key 真请求：HTTP 401 `Invalid credential` → 残差登记（端点可达，未伪造修复）。
- 叶 B Cherry main 契约映射测试（经 adapter `leaf_b/cherry_main_adapter/`）：`prokaryonProviderContract.test.ts` + `.reasoning.test.ts` `Test Files 2 passed (2) / Tests 50 passed (50)`。

#### 3. 残差 / 未闭合项

- `opencode`（OpenCode Zen）本机 `auth.json` 现有 key 实测 HTTP 401 `Invalid credential`：需人类刷新/更换 key 后才能做 Zen 的真实模型调用；build/链路层（渲染注册 + 契约映射 + `x-opencode-session` 请求头）已按契约打通，不伪造修复。
- 渲染层全量 `tsgo` 存在 20 条既有无关 error（8 个非本次修改文件）；本次修改/新增文件 0 error，未处理既有无关错误。
- 未跑全量 Python session 测试集（仅新增 + 受影响回归 + stub 相关 + `test_execution.py` 整套）。
- 未重启运行中的 Cherry/Eureka/内核进程（按人类裁决）；未写 Cherry 持久化 provider 存储；未手工编辑生产 `provider_contract.json`；未写 `public/**` / `.eureka/**` / `.trae/rules/**` / 根 `AGENTS.md` / `current-note.md`。

#### 4. 最小复算命令

```powershell
# 渲染层新增测试（经适配器；纯逻辑 jsdom 2048 例外）
python test_reports/_harness/test_entry_adapter.py --script test_reports/opencode_provider_20261215/leaf_a/run_vitest.py --script-arg src/renderer/src/config/__tests__/opencodeProviders.test.ts --script-arg renderer --script-arg <abs_out.txt> --script-arg 100 --evidence-dir <fresh_dir> --case-timeout-s 100 --whole-timeout-s 120 --rss-limit-mb 2048 --approval-ref "U-3=A/U-5=A (2026-11-26) pure-logic renderer jsdom"

# out/ 重建与 grep
python test_reports/opencode_provider_20261215/leaf_a/run_build_startdev_style.py
python test_reports/opencode_provider_20261215/leaf_a/gen_out_grep.py

# 内核新增+回归（经适配器）
python test_reports/_harness/test_entry_adapter.py --script test_reports/opencode_provider_20261215/leaf_b/run_pytest.py --script-arg <abs_out.txt> --script-arg 100 --script-arg modules/模块i_EurekaProkaryon/session/test_model_runner_opencode_session_header.py --script-arg modules/模块i_EurekaProkaryon/session/test_model_stream_tool_calls.py --script-arg modules/模块i_EurekaProkaryon/session/test_provider_runner_pool.py --script-arg modules/模块i_EurekaProkaryon/session/test_model_responses_transport.py --script-arg modules/模块i_EurekaProkaryon/session/test_model_runner_user_agent.py --script-arg modules/模块i_EurekaProkaryon/session/test_provider_contract.py --evidence-dir <fresh_dir> --case-timeout-s 100 --whole-timeout-s 120

# 真实连通（经适配器；运行时读 auth.json，不打印不落盘 key）
python test_reports/_harness/test_entry_adapter.py --script test_reports/opencode_provider_20261215/leaf_b/verify_live_opencode.py --script-arg "D:\eureka_agent\test_reports\opencode_provider_20261215\leaf_b\verify_live_opencode_result.json" --evidence-dir <fresh_dir> --case-timeout-s 115 --whole-timeout-s 120

# Cherry main 契约测试（经适配器）
python test_reports/_harness/test_entry_adapter.py --script test_reports/opencode_provider_20261215/leaf_b/run_vitest.py --script-arg "D:\eureka_agent\test_reports\opencode_provider_20261215\leaf_b\green_cherry_main_vitest.txt" --script-arg 100 --script-arg src/main/services/agents/services/__tests__/prokaryonProviderContract.test.ts --script-arg src/main/services/agents/services/__tests__/prokaryonProviderContract.reasoning.test.ts --evidence-dir <fresh_dir> --case-timeout-s 100 --whole-timeout-s 120
```
