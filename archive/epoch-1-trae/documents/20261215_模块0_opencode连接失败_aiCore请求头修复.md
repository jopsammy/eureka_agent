---
timestamp: "2026-12-15 20:20:00"
issue_id: "模块0-20261215-32"
status: "已完成"
related_files:
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/aiCore/provider/providerConfig.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/aiCore/provider/__tests__/providerConfig.test.ts"
  - "d:/eureka_agent/test_reports/opencode_provider_20261215/fix_aiCore/"
  - "d:/eureka_agent/cherry-studio-v1.9/out/"
affected_modules: ["模块0"]
---

# opencode-go 连接失败：Cherry 渲染层 aiCore 请求头修复

## 第一章：问题分析

### 问题现象

人类反馈「我试了下 opencode go 连接失败」。2026-12-15 20:15:13 / 20:15:29，
`%APPDATA%\EurekaAgent\logs\app.2026-12-15.log` 出现：

```
Provider ID not found in registered extensions, using as-is
  providerId:"opencode-go", providerType:"openai"
```

日志来自渲染层 `src/renderer/src/aiCore/provider/factory.ts`（Cherry 自身 aiCore 链路，如 provider 设置页「健康检查/检查连接」或 Cherry 对话路径），**不是** Eureka 内核（Prokaryon）路径。

### 影响范围

- Cherry 渲染层 aiCore 通过 `@ai-sdk/openai-compatible` 调用 `opencode` / `opencode-go`（及任意指向 `opencode.ai` 的自定义 provider）的全部请求：健康检查、Cherry 对话。
- 上一批已修好的 Prokaryon 内核 `model_runner.py` 路径不受本档影响，本档不改动该文件。

### 根因分析

1. `providerConfig.ts` 的 `buildCommonOptions` 构造通用请求头时只合并 `defaultAppHeaders()` + `actualProvider.extra_headers`，**没有** `x-opencode-session`。
2. OpenCode 端点（`https://opencode.ai/zen/v1` 与 `https://opencode.ai/zen/go/v1`）要求请求携带非空 `x-opencode-session` 头；缺失时返回 HTTP 400 `{"type":"error","error":{"type":"MissingSessionID",...}}`。
3. 上一批接入把 `opencode` / `opencode-go` 注册为内置 provider（见 `.trae/documents/20261215_模块0_opencode内置provider接入.md` 与 `test_reports/opencode_provider_20261215/`），但仅修补了 Prokaryon 内核的请求头，Cherry 渲染层 aiCore 链路遗漏。
4. 已实证（2026-12-15，上一批 leaf B 与独立复核）：对 `https://opencode.ai/zen/go/v1/chat/completions`（model `deepseek-v4.1-flash`）带非空 `x-opencode-session` + Bearer key 返回 HTTP 200；缺头返回 400 `MissingSessionID`。

## 第二章：修复方案

### 方案描述

在 `cherry-studio-v1.9/src/renderer/src/aiCore/provider/providerConfig.ts`（渲染层唯一通用请求头构造点 `buildCommonOptions`）中，对 **opencode 家族** provider 注入 `x-opencode-session`：

- **家族判定**（`isOpenCodeProvider`）：`provider.id` 小写后以 `opencode` 开头（覆盖 `opencode` / `opencode-go`），**或** `provider.apiHost` 的 host 为 `opencode.ai` 或 `*.opencode.ai`（`new URL` 解析，失败安全返回 false）。
- **值**：每次构造配置生成一个非空稳定字符串 `eureka-<uuid>`（优先 `globalThis.crypto.randomUUID()`，不可用时退回时间戳+随机串 fallback）。同一 `providerSettings.headers` 在此配置生命周期内稳定复用。
- **合并顺序**：`{ ...defaultAppHeaders(), ...(opencode ? { 'x-opencode-session': id } : {}), ...ctx.actualProvider.extra_headers }`——放于默认头之后、`extra_headers` 之前：既保留既有「用户自定义覆盖默认头」语义（若用户显式在 extra_headers 配置该头，以用户值为准），也保证未配置时必然存在非空值。
- `buildOpenAICompatibleConfig` 与 `buildGenericProviderConfig` 均经 `buildCommonOptions`，两条路径都生效；`appProviderIds` / 扩展注册不改，继续走 openai-compatible / generic fallback。
- 非 opencode 家族不注入该头，既有请求头语义不变。

### 替代方案

- 把 `opencode` / `opencode-go` 加入 `appProviderIds` 改走专用 SDK：需要新 provider 实现，扩面且偏离「fallback openai-compatible」既有裁决，否决。
- 在每个调用点单独加头：分散且易漏，否决；集中在 `buildCommonOptions` 最小改动。
- 复用内核 session id / 持久化到 provider 存储：触及「不预填/不写 Cherry 持久化存储」裁决与跨层耦合，否决。

### 风险评估

- 影响面仅限 `buildCommonOptions` 的 opencode 家族分支；其他 provider 请求头逐字不变（测试覆盖回归）。
- `globalThis.crypto.randomUUID` 在部分 jsdom 环境可能缺失，带 fallback 保证非空；不依赖 Node 专属模块。
- 回滚：还原 `providerConfig.ts` 的 helper 与 header 注入行，删除新增测试，重新构建 `out/`。

## 第三章：实现步骤

- [x] 变更档落盘（本文件，先于改码）。
- [x] 在 `providerConfig.test.ts` 追加测试（opencode-go 注入 / opencode 注入 / 非 opencode 不注入回归 / 按 host 判定生效），先跑 RED。
- [x] `providerConfig.ts` 实现 `isOpenCodeProvider` / `createOpenCodeSessionId` 并在 `buildCommonOptions` 注入，跑 GREEN。
- [x] 独立 Node 实测：经 `@ai-sdk/openai-compatible` 等价配置请求 `opencode-go` `deepseek-v4.1-flash`，带头 200 + 文本、缺头 400 反事实；key 运行时读 `~/.local/share/opencode/auth.json`，不打印/落盘，证据目录扫描无 key。
- [x] 重建 `cherry-studio-v1.9/out/`（start_dev 同构筑、文件句柄、不设 NODE_OPTIONS），grep 新 bundle 含 `x-opencode-session`。
- [x] 回填实现结果/残差/最小复算命令/状态。

## 第四章：预期效果

### 验证方式

- 单测（经 `test_entry_adapter.py`，jsdom renderer project，2048MB 例外 `U-3=A/U-5=A (2026-11-26)`）：新增 4 项，改前 RED、改后 GREEN，既有 `providerConfig.test.ts` 用例全部保持通过。
- 真实 SDK 链路（证据目录脚本）：`generateText` 带头 HTTP 200 + 文本非空；缺头 400 `MissingSessionID` 反事实；证据目录 secret scan 命中 0。
- 构建取证：`out/renderer` 新 mtime，grep 命中 `x-opencode-session`。

### 回滚方案

- 还原 `providerConfig.ts` 改动 + 删除 `providerConfig.test.ts` 新增用例，重建 `out/`。
- 不涉及持久化数据迁移、不修改 public/ 契约。

### 实现结果

#### 1. 实际修改文件

- `d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/aiCore/provider/providerConfig.ts`
  - 新增 `isOpenCodeProvider`（`provider.id` 小写以 `opencode` 开头，或 `apiHost` host 为 `opencode.ai` / `*.opencode.ai`；`new URL` 解析失败返回 false）。
  - 新增 `createOpenCodeSessionId`（`globalThis.crypto.randomUUID()` 优先，fallback 时间戳+随机串；`eureka-` 前缀）。
  - `buildCommonOptions` 的 `headers` 合并顺序：`defaultAppHeaders()` → （opencode 家族时）`x-opencode-session` → `actualProvider.extra_headers`；`buildOpenAICompatibleConfig` / `buildGenericProviderConfig` 均经此路径。
- `d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/aiCore/provider/__tests__/providerConfig.test.ts`
  - 新增 `describe('OpenCode session header')` 4 个用例（opencode-go 注入 / opencode 注入 / deepseek 非家族不注入回归 / host=zen.opencode.ai 判定生效）。
- `d:/eureka_agent/cherry-studio-v1.9/out/` 全量重建（main / proxy / preload / renderer），`out/renderer` mtime 2026-12-15 20:29:10。
- 证据目录：`test_reports/opencode_provider_20261215/fix_aiCore/`（`EVIDENCE_INDEX.md`、RED/GREEN 日志与 adapter 目录、`verify_ai_sdk_live.mjs`、`run_live_ai_sdk.py`、`live_ai_sdk_result.json`、`secret_scan_result.json`、`run_build_startdev_style.py`、`build_startdev_style.txt`、`gen_out_grep.py`、`out_grep_evidence.txt`）。

#### 2. 测试与验证结果

- RED（经 `test_entry_adapter.py`，`fix_aiCore/red_adapter/`，`red_vitest.txt`）：rc=1，`Test Files 1 failed (1)` / `Tests 3 failed | 61 passed (64)`；3 项新增注入断言失败（`expected 'undefined' to be 'string'`），非 opencode 回归项通过。
- GREEN（经 `test_entry_adapter.py`，`fix_aiCore/green_adapter/`，`green_vitest.txt`）：rc=0，`Test Files 1 passed (1)` / `Tests 64 passed (64)`，2.90s（jsdom renderer project，2048MB 例外 `U-3=A/U-5=A (2026-11-26)`）。
- 真实 SDK 链路（经 `test_entry_adapter.py`，`fix_aiCore/live_adapter/`，rc=0）：`live_ai_sdk_result.json` overall `PASS`：
  - 带头（`createOpenAICompatible` + `headers: {'x-opencode-session': 'eureka-live-<uuid>'}` → `generateText` `deepseek-v4.1-flash`）：HTTP 200，text `OK`，finishReason `stop`，2467ms；
  - 缺头反事实：HTTP 400，`MissingSessionID`，missingSessionId=true；
  - 密钥扫描（`secret_scan.py`）：`secret_hits=0`（未打印/未落盘 key）。
- `out/` 重建（`fix_aiCore/build_startdev_style.txt`）：rc=0，耗时 17.68s（main 5.41s / proxy 220ms / preload 30ms / renderer 10.31s），avail_before 10960.3MB / avail_min 7322.6MB / child RSS max 3705.6MB，未设 NODE_OPTIONS。
- `out/` grep（`fix_aiCore/out_grep_evidence.txt`）：`out/renderer` mtime 2026-12-15 20:29:10；`x-opencode-session` count=1（`assets/useAgentClient-BNVJD-80.js`，命中修复后源码片段）；`opencode-go` count=16；`https://opencode.ai/zen/go/v1` count=3。

#### 3. 残差 / 未闭合项

- 未重启运行中的 Cherry / Prokaryon 内核 / 桥：需用户重启或重载 Cherry 使新 `out/` 生效；运行中的 Prokaryon 内核需重启加载上一批 Python 修复。
- 上一批残差延续：`opencode`（Zen）本机 `auth.json` key 实测 401 `Invalid credential`（需人类刷新 key），与本档无关。
- 观察（未扩面修改）：渲染层 `aiCore/services/listModels.ts` 的 `defaultHeaders()` 也未注入 `x-opencode-session`；但 `GET /models` 在上一批已无头 200 实测，且本批任务边界限定仅 `providerConfig.ts`，故未改。
- 未跑全量/定向 typecheck（仅 vitest 测试 + 构建通过）；本档改动为局部 helper + 4 用例，无新增类型契约。
- 未触碰 `public/**` / `.eureka/**` / `.trae/rules/**` / 根 `AGENTS.md` / `current-note.md` / `model_runner.py` / `execution.py` / Cherry 持久化 provider 存储 / `opencode/**` / `node_modules/**`。

#### 4. 最小复算命令

```powershell
# 单测（经适配器）
python test_reports/_harness/test_entry_adapter.py --script test_reports/opencode_provider_20261215/leaf_a/run_vitest.py --script-arg src/renderer/src/aiCore/provider/__tests__/providerConfig.test.ts --script-arg renderer --script-arg D:\eureka_agent\test_reports\opencode_provider_20261215\fix_aiCore\green_vitest.txt --script-arg 100 --evidence-dir D:\eureka_agent\test_reports\opencode_provider_20261215\fix_aiCore\green_adapter --case-timeout-s 100 --whole-timeout-s 120 --rss-limit-mb 2048 --approval-ref "U-3=A/U-5=A (2026-11-26) pure-logic renderer jsdom"

# 真实 SDK 链路（经适配器）
python test_reports/_harness/test_entry_adapter.py --script test_reports/opencode_provider_20261215/fix_aiCore/run_live_ai_sdk.py --script-arg D:\eureka_agent\test_reports\opencode_provider_20261215\fix_aiCore\live_ai_sdk_result.json --evidence-dir D:\eureka_agent\test_reports\opencode_provider_20261215\fix_aiCore\live_adapter --case-timeout-s 90 --whole-timeout-s 120

# out/ 重建与 grep
python test_reports/opencode_provider_20261215/fix_aiCore/run_build_startdev_style.py
python test_reports/opencode_provider_20261215/fix_aiCore/gen_out_grep.py
```
