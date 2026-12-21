# Leaf B 证据索引（Prokaryon `x-opencode-session` + 真实连通 + Cherry main 契约映射）

生成时间：2026-12-15（leaf B）

## 1. 改动文件（仅可写面）
- `D:\eureka_agent\modules\模块i_EurekaProkaryon\session\model_runner.py`
  - `OPENCODE_SESSION_HEADER = "x-opencode-session"`
  - `ModelRunner.__init__` 生成每 runner 稳定默认会话 id（`eureka-<uuid4hex>`）
  - `_is_opencode_family()`：`self.provider`（去空白小写）前缀 `opencode` 或 base_url host = `opencode.ai` / `*.opencode.ai`
  - `chat(..., session_id=None)`；responses / chat / streaming 三路径经 `_build_request(payload, session_id=...)` 透传
  - `_build_request(payload, session_id=None)` 仅 opencode 家族加头；单参调用向后兼容；`DEFAULT_USER_AGENT` 未改
- `D:\eureka_agent\modules\模块i_EurekaProkaryon\session\execution.py`
  - 新增 `_runner_accepts_session_id(runner)`
  - `_model_chat` 的 legacy / `_delta_attempt` 与 compaction `runner.chat(...)` 在 runner 接受时传 `session_id=sess.session_id`
- `D:\eureka_agent\modules\模块i_EurekaProkaryon\session\test_model_runner_opencode_session_header.py`（新增单测）
- `D:\eureka_agent\cherry-studio-v1.9\src\main\services\agents\services\__tests__\prokaryonProviderContract.test.ts`（仅补测试，未改生产 TS）

## 2. Python 单测 RED → GREEN
- RED 基线：`make_red_baseline.py` 将修复后 `model_runner.py` 逐段还原为修复前基线并连同新测试复制到 `red_baseline/`（不触碰仓库生产文件）。
- RED 直接运行（开发期探查，注明非 adapter 正式取证）：`red_direct.txt`
  - `7 failed, 1 passed in 1.11s`（通过项 = 非 opencode 家族对照，证明判据非恒真）
- GREEN 正式（经 `test_entry_adapter.py`）：`green_new_regression_adapter/`
  - 输出：`green_new_and_regression.txt` → `72 passed in 1.93s`（新增 8 项 + 5 个受影响既有文件）
- 补充 stub runner / `_model_chat` 回归（经 adapter）：`stub_runner_regression_adapter/`
  - `green_stub_runner_regression.txt` → `53 passed in 5.89s`
  - 覆盖 `test_execution_agent_bind.py` / `test_model_stream_walls.py` / `test_activity_epoch_linkage.py` / `test_compaction.py` / `test_delta_stream_continuity.py` / `test_tool_call_phase_progress.py`
- `test_execution.py` 整套（经 adapter）：`test_execution_adapter/`
  - `green_test_execution.txt` → `21 passed in 11.66s`

## 3. 真实连通验证（经 adapter：`live_adapter_r2/`）
- 脚本：`verify_live_opencode.py`；结果：`verify_live_opencode_result.json`（key 等敏感值已脱敏，全目录扫描 `secret_hits=0`）
- 运行前说明：首次 `live_adapter/` FAIL（rc=1）系脚本自身 `GetProcessMemoryInfo` argtypes 缺失导致资源采样异常，已修复后重跑 `live_adapter_r2/` PASS；保留首轮证据不删除。
- 结果（key 仅运行时从 `~/.local/share/opencode/auth.json` 读入内存，不打印/不落盘）：
  - direct opencode-go `deepseek-v4.1-flash` stream=False：HTTP 200 / text_len=2 (`OK`) / 1687ms → PASS
  - direct opencode-go stream=True：HTTP 200 / text_len=2 (`OK`) / chunks=4 / 1514ms → PASS
  - `ProviderRunnerPool` + 证据目录临时契约 `verify_live_contract.json`（resolve → chat）：HTTP 200 / text_len=2 / 1341ms；runner provider/base_url/model/credential/session_header_logic 均符合 → PASS
  - opencode（Zen）本地 key：HTTP 401 `Invalid credential` → `RESIDUAL_401_INVALID_CREDENTIAL`（如实登记残差，未伪造修复）
  - `overall=PASS`
- 资源：start avail 8416.7MB / rss 27.5MB；end avail 8411.9MB / rss 31.7MB；脚本内 code-level wall 110s + 资源门断言。

## 4. Cherry main 契约映射测试（经 adapter：`cherry_main_adapter/`）
- 输出：`green_cherry_main_vitest.txt` → `Test Files 2 passed (2)` / `Tests 50 passed (50)`，耗时约 2s（wrapper 内 node 子进程 hidden flag + 100s timeout）。
- 覆盖：`prokaryonProviderContract.test.ts` + `.reasoning.test.ts`；新增 `opencode` / `opencode-go` 映射（原生 id、base_url、`EUREKA_PKEY_*`、api=chat、models、不泄漏 key）与 `syncProkaryonProviderKeys(opencode-go)` 写 `EUREKA_PKEY_OPENCODE_GO` 且返回值/日志无 key 明文。

## 5. 未闭合项 / 残差
- `opencode`（Zen）本地 auth.json key 实测 401 Invalid credential（端点可达）→ 残差登记；build/链路层（含 `x-opencode-session` 头）已打通。
- 未跑全量 session 测试集（仅按契约跑受影响回归 + stub 相关 + `test_execution.py` 整套）。

## 6. 最小复算命令
- 新增+回归（adapter）：
  `python test_reports/_harness/test_entry_adapter.py --script test_reports/opencode_provider_20261215/leaf_b/run_pytest.py --script-arg <abs_out.txt> --script-arg 100 --script-arg modules/模块i_EurekaProkaryon/session/test_model_runner_opencode_session_header.py --script-arg modules/模块i_EurekaProkaryon/session/test_model_stream_tool_calls.py --script-arg modules/模块i_EurekaProkaryon/session/test_provider_runner_pool.py --script-arg modules/模块i_EurekaProkaryon/session/test_model_responses_transport.py --script-arg modules/模块i_EurekaProkaryon/session/test_model_runner_user_agent.py --script-arg modules/模块i_EurekaProkaryon/session/test_provider_contract.py --evidence-dir <fresh_dir> --case-timeout-s 100 --whole-timeout-s 120`
- 真实连通（adapter）：
  `python test_reports/_harness/test_entry_adapter.py --script test_reports/opencode_provider_20261215/leaf_b/verify_live_opencode.py --script-arg <abs_result.json> --evidence-dir <fresh_dir> --case-timeout-s 115 --whole-timeout-s 120`
- Cherry main（adapter）：
  `python test_reports/_harness/test_entry_adapter.py --script test_reports/opencode_provider_20261215/leaf_b/run_vitest.py --script-arg <abs_out.txt> --script-arg 100 --script-arg src/main/services/agents/services/__tests__/prokaryonProviderContract.test.ts --script-arg src/main/services/agents/services/__tests__/prokaryonProviderContract.reasoning.test.ts --evidence-dir <fresh_dir> --case-timeout-s 100 --whole-timeout-s 120`

## 7. 写面越界确认
- 仅修改/新增上述可写面与 `test_reports/opencode_provider_20261215/leaf_b/**`；未改 `public/**`、`.eureka/**`、`.trae/rules/**`、`.trae/documents/**`、根 `AGENTS.md`、`current-note.md`、Cherry 渲染层、生产契约、`opencode/**`、`node_modules/**`、Cherry 持久化 provider 存储；未重启/终止任何现有进程；未打印/落盘任何密钥。
