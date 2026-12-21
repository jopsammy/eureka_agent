# 面-E · 波-4 执行叶 · F5 桥内排队 + 3-06 CP6 live 冒烟 — 总 SUMMARY

> 装置：**dev-18 FULL 隔离**（单栈，自有 kernel 23354 / bridge 8788 / hsg 8797）；offset 18；已 IN-USE→RELEASED。
> 启动回退（如实登记）：`EUREKA_LEGACY_BRIDGE_GUARD=1`（wave-2 已证桥读全局损坏 submission ledger 崩溃的既定回退；**未修共享 ledger**）。
> 判定值不压扁：`PASS` / `FAIL` / `BLOCKED` / `UNDECIDABLE`。

## 一、四值总表

| 点 | 四值 | 关键结论 | 证据 |
|---|---|---|---|
| **F5** 桥内排队 | **UNDECIDABLE(no_profile)** | 桥 `/healthz` 只出计数器（47 键），**无 loop_lag_p95 / executor_p95 / admission_p95 延迟分位、无 /profile 路由**；四门 3/4 无数据源 ⇒ 按 prereg 红线 UNDECIDABLE（不报红/绿）；不伪造 p95 | `f5/run-20261127T051021Z/F5_VERDICT.md` + `adapter/f5_bridge_queue/**`（hard gate ok） |
| **3-06** CP6 live 冒烟 | **PASS** | batch2 残余清除后真实 app **启动/初始化不回归**：core 就绪 + 渲染层交互 + Redux store 初始化 + 0 batch2 可归因运行期错误 + 红先证成立 | `f31/cp6_live_20261127T051021Z/CP6_LIVE_REPORT.md` + `adapter/f31_cp6_live/**` |

## 二、关键数

- **F5**：profile 必需 3 延迟字段 `present=false/false/false`；drop 相关计数器（rejected/sseWriteDrops/sseDeltaDrops/sseRejected）均 **0**（supplementary，不作 PASS）；bridge `kernelChannel=up`、`queueDepthMax=1`、`workerBusy=1/24`。G1 门：prereg.mtime 05:10:43Z < 首采样 05:16:12Z。
- **CP6**：bridge `/healthz` 200 kernelChannel=up；kernel 23354 `/healthz` 200 ready；渲染层 `readyState=complete`、`store.getState()` settings/assistants/messages 在、root children=2、textareas=2；DB 迁移全成功（`workspace_key` duplicate-column 为 SQLite 幂等 WARN）；`OpenClaw/CodeTools` 运行期 **0 引用错误**；store-ready 竞态为 **pre-existing（40+ 历史实例 2026-11-16..27 同现）**，非 batch2。

## 三、offset 领用 / 释放

- 领用：offset **18**（full 隔离）— 2026-11-27 05:10Z，登记 `test_reports/instances/OFFSET_REGISTRY.md` **IN USE**。
- 释放：2026-11-27T13:18:59+08:00，`start_dev --stop offset18/full` — 登记 **RELEASED**。
- 端口（计划/实测一致）：vite 5191 / cdp 9351 / api 23351(+1 23352) / kernel 23354 / bridge 8788 / hsg 8797。

## 四、清理证据（按自身 PID 树）

- `start_dev --stop`：killed **start_dev child 38164 / dev 34972 / bridge 32292 / hsg 21444**；`guard_stops` kernel(39232)+bridge **rc=0**；`ports_released=true`；health_before healthy→health_after all-false。
- 实测 own 7 口 **全 FREE**（5191/9351/23351/23352/23354/8788/8797）。
- **共享/他路未触**（前后不变）：5173=28160 / 5184=26584 / 8770=28544 / 8779=27472 / 23333=32644 / 23336=4556 / 23344=8784；24814/24815 未启用。
- `cleanup.json` 在案。**未按名/未树杀他路/未碰共享核桥。**

## 五、红线遵守

- 全程经 §4.13 唯一入口 `test_entry_adapter.py`（F5 = hard gate + f702_f5 manifest；CP6 = F31 惯域 live 门，gate=off 兼容口径，不冒用他 recipe manifest、不写 recipes.yaml）。
- 代码级时间墙（探针内 watchdog + finally）；单案 ≤120s（F5 2.8s / CP6 1.6s）；整轮 ≤300s。
- 四值不压扁；BLOCKED/UNDECIDABLE 不写 PASS；不凑数；key 不落盘（仅读 provider 布尔存在性）。
- 探针只读（F5 仅 GET /healthz；CP6 仅 CDP evaluate + 读日志）。

## 六、三段交接（强制）

- **(1) 工程过程**：读 F5 prereg 草案 + F31 四锚/CP6 定义（DECISION_PACKAGE §七 / batch2 brief）→ 写 F5 prereg（先于采样）→ 登记 offset18 IN USE → 起 dev-18 full（legacy bridge guard）→ P0 preflight PASS → F5 probe（profile 审计 → UNDECIDABLE + 红先证，adapter hard）→ CP6 probe（CDP boot/init + 日志归因 + 红先证，adapter）→ 归因核查（pre-existing 竞态 / SQLite migrate 非 batch2）→ 按自身 PID 树清理 → 登记 RELEASED。
- **(2) 交接状态**：**F5 = UNDECIDABLE（no_profile，非红非绿）**；**3-06 CP6 live 冒烟 = PASS（启动/初始化不回归）**。dev-18 已清理、offset18 RELEASED。**待主线程 G2 / 独立复核**（本叶不写 current-note / 不写 f31 spec 锚点；不宣称 f31/CP6 全闭合）。
- **(3) 最终结果**：见上四值总表 + 证据路径；未伪造 PASS、未凑数、未触共享面。

## 七、证据根

- F5：`test_reports/f702/f/f5/run-20261127T051021Z/`（prereg.json / F5_VERDICT.md / f5_probe.py / adapter/f5_bridge_queue/**）
- CP6：`test_reports/f31/cp6_live_20261127T051021Z/`（CP6_LIVE_REPORT.md / cp6_live_probe.py / adapter/f31_cp6_live/**）
- 本 run：`test_reports/f702/f/run-20261127T051021Z-faceEw4/`（start_dev_boot.json / stop_dev18.json / P0_preflight.json / p0_preflight.py / cleanup.json / 本 SUMMARY）
