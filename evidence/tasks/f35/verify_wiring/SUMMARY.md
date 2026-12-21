# F35 V4 接线 · 独立复核（VERIFY-F35-WIRING，2026-11-09）

> 不采信前序自述；全部自跑 / 自比对。测试只经 F40 `test_reports/_harness/test_entry_adapter.py`。
> 未联网、未启 dev、未碰共享核/桥代码。

## 结论速览

| 项 | 结论 |
|---|---|
| A V4 资产切换 | **PASS**（catalog 22 导入全 v4，V1-root 残留 0；V4 22 WAV；V1/V2/V3/V4 SHA 对 manifest 20/22/22/22 全一致） |
| B 新语义入目录 | **PASS**（事件 22 / 清单 19，含 P-02Q、P-12；二者 notification 且不在 chatbox；ALL_SOUND_IDS=22） |
| C settings/迁移 | **PASS**（SOUNDSCAPE_VERSION=2；persist=212；'212' 仅补缺失键、不覆盖用户值、fail-safe；独立复算 4/4） |
| D question_asked 触发 | **PASS**（读 payload.source 分流；幂等去重保留；f35 vitest+F40 8 files/46 tests PASS；核心 tsgo PASS） |
| E root_pacing | **BLOCKED 确认**（adapters 不发射；有显式测试；survey 两关键论断独立证实；一处措辞不精确，不影响结论） |
| F 写面合规 | **PASS**（接线窗口 11:57–11:59 命中文件全在 f35 写面；public/current-note/DECISION_SHEET/音频/core 未动） |
| G F40 证据 | **PASS**（4 项与自跑一致；typecheck:web = BLOCKED(resource_rss_high)，未写 PASS） |

**不宣称 F35 全局闭合。**

## 原始命令 / 关键输出

- 静态：`python test_reports/f35/verify_wiring/part_a_static.py`
  - `[V1root] wavs=20 ... all_sha_match=True`；`[v2]/[v3]/[v4] wavs=22 ... True`
  - `catalog wav imports=22 -> v4=22 non-v4=0 v1-root-residue=0`
  - `SOUND_EVENT_IDS=22 (question_asked=True, root_pacing=True)`；`INVENTORY_IDS=19 (P-02Q=True,P-12=True)`
- 独立复算 212：临时 vitest（用后即删）`Tests 4 passed (4)` — 保留用户自定义 question_asked/root_pacing、输入不被就地修改。
- 自跑（F40）：
  - `e_f40_vitest`：**PASS**，`Test Files 8 passed (8)` / `Tests 46 passed (46)`，wall 3.134s
  - `e_f40_tsgo_core`：**PASS**，wall 1.06s
  - `e_f40_tsgo_tests`：**PASS**，wall 1.084s
  - `e_f40_static`：**PASS**，17/17 断言
- F40 既有证据复核：
  - `f40_vitest_final` PASS（3.64s）、`f40_typecheck_core_final` PASS、`f40_typecheck_tests` PASS、`f40_static_wiring_final` PASS（0.54s）
  - `f40_typecheck_web` = **BLOCKED** `resource_rss_high`（child_rss 1573MB > 1536MB 审批上限；avail 充足），exit_code=1 —— **不是 PASS**

## E 独立抽查（不盲信 survey）

1. **F34-E root_repacing 只写 events.jsonl — 证实**：`f34_eureka_guard.emit` 调 `super().emit()`（`f34_hang_guard.emit` → `self.writer.append`，即 `events.jsonl`）；仅 `kind=='arbitration'` 才走 `_publish_arbitration_event`（经 `main_action.publish`）。`root_repacing_*` 属前者，不投渲染层。
2. **buildHostClusterTree 不传 rootSyntheticContinuation — 证实**：`HostClusterTreeInput` 无该字段；两处生产调用（ClusterTreeTrigger L1417/L1496）均不传；`services/subagent/clusterTree.ts` 零引用。
3. **偏差（不掩饰）**：survey 称「clusterTree 支持该输入」不准确——`rootSyntheticContinuation` 只出现在测试文件的本地类型（`clusterTree.test.ts`/`R0RedH3Origin.r0red.test.ts`），`clusterTree.ts` 本身并无此输入。该措辞偏差不影响「BLOCKED」结论。

## F 写面独立判定

仓库无 git 基线（全部 untracked），故用「可见窗口 mtime + backup 逐行 diff + 保护路径 mtime」三法交叉：
- 接线窗口 **11:57–11:59** 命中：`services/soundscape/{types,catalog,adapters,settings}.ts` + 5 个 `__tests__/*.test.ts` + `store/index.ts` + `store/migrate.ts`；**越界 0**。
- 保护面未动：`public/`（11-08 09:05）、`current-note.md`（11-08 06:50）、`DECISION_SHEET`（11-08 01:57）、音频/manifest/notices（最新 11-09 11:30，早于窗口）、`opencode/`（11-09 08:45）。
- `modules/模块0` 在 11:55–12:10 只有 `data/*` 运行期日志/status（12:02–12:05，由运行中的共享核/桥写入），**无 `.py` 源码改动**；不属本叶写。
- `store/settings.ts`、`services/soundscape/index.ts` 与 11-08 backup **0 行差异**（非本次接线写）。

## 残余 / 未做

- `typecheck:web`（全量）仍 **BLOCKED(resource)**，未取得类型结论；不得视为 PASS。
- 本复核只覆盖「接线」事实，不构成 V4 全量人类活测 / 审听 / GN-004 闭合结论。
