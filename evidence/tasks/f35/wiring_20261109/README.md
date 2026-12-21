# f35 · V4 全接线证据索引（2026-11-09）

> 叶级交付：V4 设为运行时音景 + `question_asked` 接入 + settings 212 迁移。
> `root_pacing` = **目录/设置已就绪、触发器 BLOCKED**（见 `root_pacing_channel_survey.md`）。
> 全部执行经 F40 唯一入口；未跑 live、未启 dev/核/桥、未改共享核 4096 / 桥 8770。

## 一、改动文件

**修改（cherry 受控写面）**

- `src/renderer/src/services/soundscape/types.ts`：`SOUND_EVENT_IDS` +`question_asked`（紧随 `decision_required`）/+`root_pacing`（末尾）；`INVENTORY_IDS` +`P-02Q`/`P-12`；`SoundscapeSettings.version` 1→2。
- `src/renderer/src/services/soundscape/catalog.ts`：22 条导入全部指向 `modules/模块15_音景资产/assets/audio/v4/f35_*.wav`；新增 `question_asked`（P-02Q/notification/P1）与 `root_pacing`（P-12/notification/P3）；chatbox 仍只有 `turn_complete`/`turn_failed`。
- `src/renderer/src/services/soundscape/settings.ts`：`SOUNDSCAPE_VERSION` 1→2；新增 `backfillSoundscapeSettings()`（212 迁移纯函数）。
- `src/renderer/src/services/soundscape/adapters.ts`：question_card 按 `payload.source` 分流——`permission_ask`→`question_asked`，其余→`decision_required`；保留 `isFreshSignal` + `signal_id` 幂等；root_pacing 不发射并注明 BLOCKED。
- `src/renderer/src/store/index.ts`：persist `version` 211→212（注释同步）。
- `src/renderer/src/store/migrate.ts`：新增 `'212'` 迁移（存在切片仅补缺失事件键；缺切片整片补默认；try/catch fail-safe）。
- 测试：`services/soundscape/__tests__/{catalog,settings,gate,adapters,storeSettings}.test.ts`。

**新增（证据域）**

- `test_reports/f35/wiring_20261109/{run_vitest.py,run_pnpm.py,verify_wiring_static.py,root_pacing_channel_survey.md,README.md}`。

**未写**：`public/**`、`current-note.md`、`DECISION_SHEET.md`、rules/AGENTS、V1/V2/V3/V4 音频与 manifest/REVIEW、`CodeToolsService.run()`、claudecode、共享核/桥、f35 四锚（由主线程统一 append）。

## 二、F40 结果逐项

| 项 | 证据目录 | 状态 | 说明 |
|---|---|---|---|
| f35 vitest（8 files） | `f40_vitest_final/**` | **PASS** | 46 tests passed；wall 3.65s |
| 核心 tsgo（`tsconfig.soundscape.json`） | `f40_typecheck_core_final/**` | **PASS** | wall 1.06s |
| tests tsgo（`tsconfig.soundscape-tests.json`） | `f40_typecheck_tests/**` | **PASS** | wall 1.05s |
| 静态接线核验 | `f40_static_wiring_final/**` | **PASS** | 17/17 断言（V4 imports / types / 212 / adapters） |
| `typecheck:web`（全量） | `f40_typecheck_web/**` | **BLOCKED(resource_rss_high)** | `--rss-limit-mb 1536 --approval-ref F35_V4_wiring_20261109_human_approved_1536MB`；未取得类型结论，不写 PASS |

历史中间跑：`f40_vitest/`、`f40_vitest_rerun/`、`f40_typecheck_core/`、`f40_static_wiring/`（同结论）。

## 三、关键结论

1. **V4 切换**：catalog 22 条导入全部 `.../assets/audio/v4/f35_*.wav`（静态核验 22/22、V1-root 残留 0/22）；22 个目录资产在磁盘均存在（单测逐 id `existsSync`）；`SOUND_CATALOG`/`ALL_SOUND_IDS`/`CHATBOX_SOUND_IDS` 单点未破，chatbox 仍两音。
2. **question_asked**：`permission_ask` → `question_asked`（且不同时发 `decision_required`）；`governance_submission`/缺省 → `decision_required`；同 `signal_id` 重复通知不双响（单测）。
3. **root_pacing**：BLOCKED。F34-E `root_repacing_*` 只写 `test_reports/f34/f34e/events.jsonl`（`emit`），不投渲染层；生产 `buildHostClusterTree` 从不传 `rootSyntheticContinuation`；无其他渲染层可观测源。详见勘察文档。
4. **settings 212**：版本 2；已有切片仅补缺失事件键（100%），不覆盖用户 `enabled/gain/master/focus/chatbox`；缺切片/非对象整片补默认；原对象不被就地修改。
