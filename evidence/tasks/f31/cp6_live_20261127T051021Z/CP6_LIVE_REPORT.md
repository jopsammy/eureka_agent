# 3-06 · F31 CP6 live smoke (batch2 runtime smoke) — dev-18 full isolation

> **四值 = PASS**（应用启动 / 初始化不回归）。**限定**：本 live 门只覆盖「batch2 残余清除后真实 app 启动+初始化不回归」；**不等同** f31 / CP6 全闭合（静态 59 项处置 / H1–H5 删除 / AGENTS 条款追认另账）。**accept ≠ closed**。
> recipe：F31 自有 live 门（无注册 MDLT recipe；`test_reports/f31/**` 为 F31 证据惯域）；执行经 §4.13 唯一入口 `test_entry_adapter.py`（gate=off 兼容口径 —— 不写 recipes.yaml[单写者]、不冒用他 recipe manifest），adapter 只作时间墙/资源门/证据结构，判据语义由本文件给。
> 机器入口证据：`adapter/f31_cp6_live/`（case_verdict=PASS / wall 1.578s / orphans=[] / avail≈9.8GB / RSS≈35MB）。
> 四锚已读（本叶）：`spec.md` / `topology.md` / `tasks.md` / `checklist.md` + `note.md` + DECISION_PACKAGE §七 + batch2 brief。

## 一、被测对象（batch2 = 2026-11-09 残余清除）
注销 `CodeTools_*`/`OpenClaw_*` IPC · 收窄 preload（删 `codeTools`/`openclaw`）· 删 store reducer（openclaw/codeTools）· `store/migrate.ts` 改 no-op。机器面此前仅 `typecheck:web/node` exit 0；**运行期冒烟从未执行**（DECISION_PACKAGE §七 / note N4）。

## 二、live 判据与四值
判据 = 真实 DEV-SI（dev-18 full 隔离）启动后：① core 就绪（bridge kernelChannel=up + kernel ready）② 渲染层可交互 + Redux store 初始化成功（`store.getState()` 返回 settings/messages，根节点>0，输入口存在）③ 无 batch2 可归因运行期错误（无 `OpenClaw`/`CodeTools` 引用错误、无 redux-persist/reducer 初始化错误）④ 红先证成立。

| 环 | 结果 | 证据 |
|---|---|---|
| core 就绪 | ✅ bridge `/healthz` 200 kernelChannel=up；kernel 23354 `/healthz` 200 ready | `logs_scan.json`、result core |
| 渲染层交互 + store 初始化 | ✅ `document.readyState=complete`；`store.getState()` settings/assistants/messages 在；root children=2；textareas=2 | live CDP（见 §三） |
| DB 迁移 | ✅ "All data migrations completed successfully" / "Database initialized successfully" | `detached_child.out.log` L214–215 |
| batch2 可归因错误 | ✅ 无（0 条 `OpenClaw`/`CodeTools`）；无 redux-persist/reducer 错 | `logs_scan.json#batch2_attributable_errors=[]` |
| 红先证 | ✅ RED（负哨兵断期望 AssertionError）+ GREEN（renderer/store 初始化断言）both_ok | `adapter/f31_cp6_live/red_first.json` |

**四值 = PASS**，reason=`app_boot_init_no_regression`。

## 三、渲染层初始化 live 读取（CDP，真实 renderer）
```json
before: {"hash":"#/","ready":"complete","hasStore":true,"storeOk":{"settings":true,"assistants":true}}
after(set #/agents): {"hash":"#/","root":2,"textareas":2}
```
- store 初始化成功（settings/assistants/messages 均在）；输入口 2 个。
- `#/agents` 被路由 gated 回 `#/`（**非崩溃**：store 仍健康、输入口仍在；eureka agent 视图需前置态）。**这是路由门控行为，不属 boot/init 回归**，故不纳入 CP6 失败条件（CP6 = 启动/初始化）。

## 四、日志归因（诚实登记，不静默）
| 现象 | 归因 | 结论 |
|---|---|---|
| `at async Object.migrate (...:97018:6)` + `SQLITE_ERROR duplicate column name: workspace_key` | **SQLite DataMigrationService `data_0008_e62_workspace_key`** 幂等 ALTER（列已存在）；随后 "All data migrations completed successfully" | **非 batch2**（batch2 是 redux `store/migrate.ts` no-op，与 SQLite 迁移无关）；benign WARN |
| `Timeout waiting for Redux store to be ready` / `Failed to get providers from Redux store` / `Error getting models` | main 进程在 renderer store 就绪前查询的启动竞态（13:13:11–26，renderer 13:13:30 就绪后停） | **pre-existing**：40+ 历史实例（dev-11/13/15/16/17/…，2026-11-16..27）同现；dev-18 6 条 = dev-16/17 同量级 → 非 batch2 回归 |
| ENOENT `custom-minapps.json` / `memory config 'in' operator` WARN | 空 userData 首启常态噪声 | pre-existing，非 batch2 |
| `kernel mirror list: v2 /api/session unavailable, fallback to legacy` | 核镜像 v2 端点回退（已知 MDLT B6-U2 口径） | 非 batch2 |

**batch2 可归因运行期错误 = 0**。removed symbols（OpenClaw/CodeTools/codeTools/openclaw）在 dev-18 运行期日志 **0 引用错误**（`logs_scan.json`）。

## 五、证据
- 机器入口：`test_reports/f31/cp6_live_20261127T051021Z/adapter/f31_cp6_live/{result.json,case_result.json,selfcheck.json,red_first.json,logs_scan.json,phases.jsonl,time_wall.json,resources.json,orphans.json,stdout.log}`
- 本报告：`test_reports/f31/cp6_live_20261127T051021Z/CP6_LIVE_REPORT.md` + `cp6_observations.json`
- 实例：dev-18（offset 18 full），boot JSON 见面-E handoff run。

## 六、不宣称
不宣称 f31 / CP6 / P1 67 整体闭合；不宣称 H1–H5 / AGENTS §4.2.1 追认闭合。本件只立 **batch2 live 冒烟 = PASS（启动/初始化不回归）**。判定由本叶给出，建议主线程 G2 / 独立复核再核（自审不算独立验证）。
