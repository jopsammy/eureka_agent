# F20 W1 ② preflight 压降 —— 红先证 / 回归证据

> 变更档：`.trae/documents/20261009_模块0_F20W1preflight压降.md`｜波次：W1（F20 note §7.26）｜日期：2026-10-09
> 方法：`popper-sword-coding`（定标尺 → 证据勘察 → 注入设计 → 红先证两跑制 → 器械自检）
> 范围：② preflight = **O1 去重扩围（做）** + **O3 腿②③合并一次桥往返（评估后未做）**

## 一、改动面（仅 F20 写面）

| 文件 | 改动 |
|---|---|
| `cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts` | 常量默认 `STOP_PRECHECK_DEDUP_MS` 1500→8000 + 注释；dedup 值形状 `{at}`→`{cycle}`；新增 `currentStopPrecheckCycle()`；`shouldShortCircuitTaskStopDeduped` 改周期键 |
| `.../__tests__/EurekaAgentService.w1PreflightDedup.test.ts` | 新增（4 案，红先证两跑制） |
| `test_reports/f20_live/b6/w1/run_w1.py` | 装置 runner（无窗旗标） |

源码 SHA256（改后）：
- `EurekaAgentService.ts` = `0319562B738E3AAE5412FD628F3E0804B54038F75553F8017944C6B5D5033805`
- `EurekaAgentService.w1PreflightDedup.test.ts` = `03547CA9EEABA77C0435894CD4C989AC20D66D055AF2FD75C24F3055181EED97`
- 变更档 = `029945346B4AC39EF571E6E54C285542D7C5A2E763F380A4F5C1FB9FD71057AD`

## 二、O1 实现要点（停止周期键）

- **现状缺口**：C2 去重（`child+kernel`，TTL 1500ms）标定自 b63d「同子间隔 0.3~1.15s」，但实测**级联轮间隔可 >1.85s**（R3）⇒ 1500ms 窗覆盖不足，级联轮重复三腿预检未消。
- **动作**：`STOP_PRECHECK_DEDUP_MS` 默认 8000ms（≈1.85s 的 ~4.3× 余量）；去重语义由「固定 TTL」升级为「**停止周期**」——`currentStopPrecheckCycle(now)`：相邻预检间隔 > 窗 ⇒ 开新周期（`epoch++` 并 `cache.clear()`，跨周期隔离）；**周期内同子条目不过期**（命中条件 = `entry.cycle === 当前周期`）。单飞在途合并保留。
- **fail-safe 不变**：缓存只复用真实判定结果，绝不构造；`false` ⇒ 慢路径（原两停）；`true` 对 task 类子会话恒成立（短路结论由 kind 决定，非时序）；短路路径仍走会话流中断 + 核 busy 确认。`off/0/false` ⇒ 逐字节回退。

## 三、红先证两跑制（`EurekaAgentService.w1PreflightDedup.test.ts`）

| 判据 | RED（`EUREKA_STOP_PRECHECK_DEDUP_MS=1500`） | GREEN（默认 8000） | 有效 |
|---|---|---|---|
| **W1-DD-1** 级联轮 gap=1800ms（>旧1500窗）在周期内 ⇒ 腿②仅 1 次 | `AssertionError: expected 2 to be 1`（未去重） | `governanceStatusFetches === 1` 通过 | ✅ 非恒真 |
| W1-DD-2 跨周期隔离（env 窗=300ms，gap=500ms>窗）⇒ 2 次 | 2 次（绿） | 2 次（绿） | ✅ 边界成立 |
| W1-DD-3 同周期 gap=0 ⇒ 1 次 | 1 次（绿） | 1 次（绿） | ✅ 基线不破 |
| W1-DD-4 `DEDUP_MS=off` ⇒ 2 次 | 2 次（绿） | 2 次（绿） | ✅ 回退成立 |

- **RED 结果**：`Test Files 1 failed (1)` / `Tests 1 failed | 3 passed (4)`，exit 1（`red.log`）。
- **GREEN 结果**：`Test Files 1 passed (1)` / `Tests 4 passed (4)`，exit 0（`green.log`）。
- **器械自检（观测动作发生性）**：两轮停止均发生且终态 `{state:'failed', reason:'human_aborted'}` 在场；`sessionInterrupts.length ≥1`；fetch 路由器未匹配 URL 抛错（防静默假绿）。判据锚定可复算的 `governanceStatusFetches` 计数，非开放描述。

### 红归因锚（三件套）
- **缺陷栈**：`red.log:134` `AssertionError: expected 2 to be 1`——指向「去重窗 1500ms 不足以覆盖 1800ms 级联轮 gap」的解（产品代码判据，非测试代码）。
- **日志行**：RED run 中 `governanceStatusFetches=2`（腿②第二停再查），GREEN run=1。
- **状态快照**：RED——两次停止两轮预检各自独立；GREEN——第二停命中周期内条目、短路预检不再外呼。
- **归因论证**：触发路径 = `shouldShortCircuitTaskStopDeduped` 的窗口判定（`EurekaAgentService.ts:3712-3729`）；RED 态即「窗 1500 < gap 1800 ⇒ 未复用」，说明 O1 扩窗/周期键是承重的（非测试自身缺陷）。

## 四、回归

| 套件 | 命令 | 结果 |
|---|---|---|
| 受面（10 文件） | `run_w1.py affected` | `Test Files 10 passed (10)` / `Tests 117 passed (117)`，exit 0（`affected.log`） |
| `services/__tests__` 全量（36 文件） | `run_w1.py services` | `Test Files 35 passed | 1 failed (36)` / `Tests 313 passed | 1 failed (314)`，exit 1（`services.log`） |
| tsgo node | `run_w1.py tsgo node` | **exit 0**（`tsgo_node.log`） |

- **唯一失败 = 既存、与 W1 无关**：`SessionMessageService.e1e2abort.test.ts > cancelled 事件路径…`（`expected undefined to be truthy`，`:185`）。证据：① 该测试整体 `vi.mock('../EurekaAgentService', …)`（W1 改动文件被 mock，物理隔离）；② **solo 复跑同签名失败**（1 failed | 2 passed）；③ 同签名失败早在 F19 证据在案（`test_reports/f19_live/e9_reg_e1e2abort_solo.log`（2026-10-xx）/`e7b_triage_e1e2abort_solo.log`：均 `1 failed | 2 passed`）⇒ **预存在缺陷，非本批引入**（按 popper-sword-coding Guardrail ⑤：与产品缺陷不混同）。
- 注：任务书所述「28 文件 253 用例」为旧口径；当前 `services/__tests__` 实为 **36 文件 314 用例**（磁盘实证）。

## 五、O3（腿②③合并一次桥往返）—— 评估结论 = 未做

- **结论**：**未做**。腿② 打桥 `GET /api/governance/child/:sid/status`（`u0_http_bridge.py:1558` → `query_submission_by_child_session`，**桥本地事务库**）；腿③ `settleTaskChildFromKernelTruth`（`EurekaAgentService.ts:3202`）打桥 `GET /api/session/status`（`u0_http_bridge.py:1282` → `fetch_busy_session_ids`，**核真相**）。二者**端点不同、数据源不同**；合并为一次桥往返需**桥侧新增/扩展合并端点** → 落点 `modules/模块0_核适配层/u0_http_bridge.py`，属 **F21 管理共享面**（协同 MD §四「不改共享桥」）。
- **是否弱化腿③护栏**：**否**。O3 未做，腿③ 全新鲜（`getKernelBusySessionIds`，非 coalesce）**逐字节保留**，F19-E2「全新鲜防陈旧 busy 误判 idle」护栏不受任何影响。
- **未做原因登记**：非「削弱护栏」，而是「**跨写面**」（F20 单写面无法触桥）；本批遵循任务硬约束「F21 零改动」。**后续路径**：若 F21 后续提供「一次往返同时返回 gov-status + 新鲜 busy」的合并端点（F19 建议的「同一次往返时刻的新鲜值」形态），O3 可在 F20 侧接线落地（属跨支线共享面事件，须协同）。

## 六、产物清单

| 产物 | 路径 |
|---|---|
| 变更档 | `.trae/documents/20261009_模块0_F20W1preflight压降.md` |
| 单测 | `cherry-studio-v1.9/src/main/services/agents/services/__tests__/EurekaAgentService.w1PreflightDedup.test.ts` |
| runner | `test_reports/f20_live/b6/w1/run_w1.py` |
| 证据 | `test_reports/f20_live/b6/w1/{green.log,red.log,affected.log,services.log,tsgo_node.log}` + 本档 |

## 七、残余 / 未做

1. **O3 未做**（原因见 §五）——待 F21 桥合并端点。
2. **O1 收益未在本批取量**（未跑 live；按任务纪律避免与并行 CDP 争用）——t_conv 取量留 W4 联合复验。
3. 预存在失败 `SessionMessageService.e1e2abort.test.ts`（非本批引入，见 §四）。
