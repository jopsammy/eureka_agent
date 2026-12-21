# f43 P4 · 证据（命令与结果原文摘录）

## E1 renderer 受影响套件（GREEN）

```
cd D:\eureka_agent\cherry-studio-v1.9
node node_modules/vitest/vitest.mjs run --project renderer \
  src/renderer/src/components/Eureka/__tests__/madokaSwitch.wp6.test.ts \
  src/renderer/src/components/Eureka/__tests__/madokaP4.test.ts
```
结果：`Test Files 2 passed (2)` / `Tests 28 passed (28)`（wp6 14 + P4 14）。

## E2 startup_ui 全量（GREEN）

```
cd D:\eureka_agent\modules\模块0_核适配层\startup_ui\tests
python run_all.py
```
结果：`107 passed in 0.40s`（原 57 + 新 50，零回归）。

## E3 红先证 R1（renderer，真实源码反事实）

变异：`useMadokaMode.ts` `case 'blocked': return 'blocked'` → `return 'prewarmed'`。
```
node node_modules/vitest/vitest.mjs run --project renderer src/renderer/src/components/Eureka/__tests__/madokaP4.test.ts
```
RED 原文：
```
× T1 · derivePrewarmIndicator（data-prewarm 五值） > prewarming/prewarmed/degraded/blocked 事实直映
→ expected 'prewarmed' to be 'blocked' // Object.is equality
Tests 1 failed | 12 passed (13)
```
还原（`_backup/useMadokaMode.ts.green`）后：28 passed。

## E4 红先证 R2（startup_ui，真实源码反事实）

变异：`runtime_engine.py` `snap.state = PREWARMED` → `snap.state = READY`。
```
python -m pytest test_runtime_engine.py -q --no-header -p no:cacheprovider
```
RED 原文：
```
FAILED test_runtime_engine.py::test_prewarm_done_is_not_ready
FAILED test_runtime_engine.py::test_port_api_listening_rc_idle_never_ready
FAILED test_runtime_engine.py::test_display_adapter_prewarmed_not_closing
E  assert 'READY_CLOSING' == 'RUNNING'
3 failed, 14 passed
```
还原（`_backup/runtime_engine.py.green`）后：107 passed。

## E5 CLI 端到端（runtime replay）

```
python modules\模块0_核适配层\startup_ui\run.py --replay test_reports\f43\p4\_runtime_ok.jsonl \
  --no-window --no-single-instance --observe-out test_reports\f43\p4\_obs_ok.json
→ {"mode":"headless_runtime_replay","state":"READY","ready":true,"prewarm_state":"done","chatbox_ready":true,"last_seq":14,"anomalies":[]}

python ... --replay _runtime_prewarm_only.jsonl ... 
→ {"mode":"headless_runtime_replay","state":"PREWARMED","ready":false,"prewarm_state":"done","chatbox_ready":true,"last_seq":9,"anomalies":[]}
```
⇒ `prewarm_done` 不冒充 `eureka_ready`（ready=false）。

## E6 typecheck（tsgo web）

```
node node_modules/@typescript/native-preview/bin/tsgo.js --noEmit -p tsconfig.web.json --composite false
```
本波文件（useMadokaMode/useEurekaEngage/MadokaSwitch/madokaP4）**0 error**。
既有无关：`traceAggregator.ts(308)`、`SemGuiEurekaMigrationDialog.f702.test.tsx(14)`、`SemGuiSidebar.f702.test.tsx(90)`、`SemGuiInputbarTools.f702.test.tsx(52)`。

## E7 机械锚点静态断言（WP6 既有）

`madokaSwitch.wp6.test.ts` 14 passed：`data-madoka-switch/-state/-phase` 保留、`EurekaToggle` 单组件、`MADOKA_TIMINGS` 冻结、`setMadokaEnabled` 单一写者（仅 `store/settings.ts` + `hooks/useMadokaMode.ts`）。
