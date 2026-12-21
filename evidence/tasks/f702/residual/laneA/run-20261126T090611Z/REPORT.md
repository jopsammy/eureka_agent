# F702 面-B · 残差收尾叶 A（R-2 / R-10 / R-7）· 报告（run-20261126T090611Z）

> 角色：叶（残差收尾叶 A）。写面 = `T-cherry-main`（`EurekaAgentService.ts`）+ 其 `__tests__`。
> 人类 2026-11-26 指令：面-B 残差全部搞完（R-2 / R-10 / R-7）。
> 依据：`face-tasks.md §八 v17` + D1-FIX（`d1fix/run-20261126T061132Z`）+ D2（`d2/run-20261125T182317Z`）+ D3（`d3/run-20261125T184814Z`）。
> 判定 owner = 本叶（执行）；整体仍待独立复核；**不宣称产品全绿**。
> 证据根 = `test_reports/f702/residual/laneA/run-20261126T090611Z/`。

## 0. 结论速览

| 项 | 结果 |
|---|---|
| **R-2** legacy 全量镜像有界分页 | **PASS（机制级）**：260 → 2 页 260 行；≤200 单发；热扫单发 1 请求；页上限 warn；中页 5xx fail-closed |
| **R-10** 安全扫改事件静默触发 | **PASS（机制级）**：1.5s 0 扫（非 1Hz）/ 2s 静默 1 扫（≤2s）/ 间隔内不叠加 / 兜底上限保留 / 空闲 0 |
| **R-7** c13 P-1 观测点错配 | **PASS**：测试侧修正观测点（排除入口 fresh seed）；5 连跑全绿，delta=0ms |
| D1（11） | 11/11 PASS |
| D2（7） | 7/7 PASS（新语义） |
| D3（/message=0） | 3/3 PASS（m1–m3） |
| D5（映射） | 7/7 PASS |
| 广压（18 文件 202） | 201/202（唯一失败 = 既有 `terminalFrame KB-2b`，PRE/POST 同） |
| typecheck(node) | rc=0 |
| R15 四冻结区 | 逐字 hash **UNCHANGED** |
| 清理 | vitest node 进程 0；端口无监听；avail 15150MB；未起隔离栈/未触共享核桥 |

## 1. 改前 RED（红先证，两跑）

- **R-7**：`p0/c13_baseline_vitest.txt`（**旧观测点测试**在原代码上）→ `1 failed | 12 passed`，P-1 `expected 161 to be less than 100`（≈160ms 错配）。
- **R-2 / R-10**：临时回退 R-2 调用点（`listKernelSessionsLegacy()` 单发）+ R-10 块（固定 5s setInterval）→ `p1_red/red_r2_d2_vitest.txt`：**4 failed / 8 passed**
  - R-2 m1 `expected 200 to be 260`（单发只回填最新 200）
  - R-2 m5 `promise resolved ... instead of rejecting`（单发不触第 2 页，中页 503 被静默吞）
  - R-10 m1a `silence-triggered sweep at <=2s: expected +0 to be 1`（固定 5s，2s 处 0 扫）
  - R-10 m4a `silence-triggered sweep at threshold: expected +0 to be 1`
- 还原后 EAS sha256 回到 POST（`4AFEE5C1…`）。

## 2. 实现（行号按现文件）

- **R-2**：`KERNEL_MIRROR_LEGACY_MAX_PAGES`（env `EUREKA_KERNEL_MIRROR_LEGACY_MAX_PAGES`，默认 50，`~:9891`）；`listKernelSessionsLegacy(limit, sinceMs, {paginate})` 跟随 `next_cursor`（`<created_at_ms>:<session_id>`，created DESC）有界分页 + deadline 双界 + 去重（`~:10012`）；**仅全量镜像降级**启用 `{paginate:true}`（`~:10161`）；**热扫 `listKernelSessionsHotFromKernel` 单发不变**（paginate 缺省 false）；失败仍 fail-closed。
- **R-10**：`DELEGATION_HOT_SILENCE_SWEEP_MS`（env `EUREKA_DELEGATION_HOT_SILENCE_MS`，默认 2000，`~:9541`）；单 `setTimeout` 调度器按「静默 due / 兜底上限 due」较早者（`scheduleDelegationHotSafetyCheck` / `onDelegationHotSafetyDue`）；**任意事件重置静默期**，`session.created` 立即增量热扫（`onDelegationHotWatchEvent`）；**保留 `DELEGATION_HOT_SAFETY_SWEEP_INTERVAL_MS`（默认 5s）低频兜底上限**；空闲自停 → 0 请求；单飞防叠加。
- **R-7**：`installFetchRouter.busy(call, url)` 加 url；P-1 只记录**非 `?fresh=1`** busy（腿③真实首访），排除 `stopGovernanceChild` 入口 F4 seed（`EAS:6525`）。**产品代码零改动**（冻结区 6500-6700 只读）。

## 3. 逐条四值

| 判据 | 四值 | 证据 |
|---|---|---|
| R-2 >200 回填至全部（260） | PASS | `p2_green/green_r2_d2_vitest.txt` m1：260 行 / 2 请求（cursor） |
| R-2 ≤200 行为不变 | PASS | m2：150 行 / 1 请求 / 无 cursor |
| R-2 热扫单发不变 | PASS | m3：260 → 1 请求 / 200 行 |
| R-2 页上限有界 + warn | PASS | m4：maxPages=1 → 200 / 1 请求，不抛 |
| R-2 中页失败 fail-closed | PASS | m5：第 2 页 503 → reject |
| R-10 静默 ≤2s 触发 | PASS | m1a：1.5s=0、2s=1；m4a：0/1/1/2 |
| R-10 兜底上限保留（事件洪泛） | PASS | m4b：silence=100000/ceiling=2000，session.updated 重置后仍 1 扫 |
| R-10 空闲 0 请求 / 非 1Hz / 不叠加 | PASS | m1 idle=0；m1a 1.5s=0；m4a 间隔内不增 |
| R-7 稳定 ≥5 连跑 | PASS | `c13_run1..5.txt` 各 13/13，delta=0ms |
| R-7 并发真实（非固定 150ms 签名） | PASS | 观测点=腿③非 fresh busy vs 治理 status；串行实现仍 red（delta≈150） |

## 4. 回归

- **targeted 12 文件**：`p3_regress/groupA_targeted_regress_vitest.txt` → 78 passed / 0 fail（D1 7+4、D2 7、D3 3、D5 7、r2 5、f19r4/f20b4m/kernelMirrorR17/delegationBackfill/r17Fix）。
- **广压 18 文件 202**：`p3_regress/broad_202_vitest.txt` → 201/202；唯一失败 `terminalFrame KB-2b`（既有，D1-FIX PRE/POST 同，非本次引入）。
- **typecheck(node)**：`p3_regress/typecheck_node.txt` rc=0。
- **oxlint**：`p4_integrity/oxlint.txt`；EAS-only 8 warnings / 8 errors = d1fix 基线；改动区段（95xx/96xx/99xx/100xx）零新增错误；新测试文件零错误（组合跑的额外 4 errors 来自既有 c13/d2 测试行，非改区）。
- **D3 /message=0**：`groupA` 内 d3WatchdogStateSource 3/3（m1/m2/m3，`/message` 零重放）。

## 5. 冻结区 / 完整性

`p4_integrity/frozen_verify.txt`：

```
EAS_sha256_pre =A401C1C977DF1A6E01E7721945F65A69208A64F2A0719809A4C9A343DF208572 (10318)
EAS_sha256_post=4AFEE5C16F18B757A45B51D0D88A225FAB6A5CCA2869B35E4E87DCF0DF9C7694 (10429, +111)
mirror_4243_4540            UNCHANGED
stop_fresh_4573_4765        UNCHANGED
ttl_120ms_4942_4946         UNCHANGED
stop_governance_6500_6700   UNCHANGED
FROZEN_ALL_UNCHANGED=True
LANE_WROTE_MODULES_OR_PUBLIC=False
```

改动区段全部位于 R17 数据源区（≈9522-10162），均在首个冻结区段（4243）之后，行号不漂移（内容逐字不变）。

## 6. 清理证据

`p5_cleanup/cleanup.json`：`avail_mb=15150`；`vitest_node_procs=0`；端口（4499/4555/4556/23464/23466/8800/8802）无监听；本叶**未起隔离核/桥/dev 栈**，未触共享核 23336、桥 8770、HSG 8779、4096、人类 Cherry 23333。

## 7. 残余 / 诚实边界

1. **R-10 口径（显式权衡，符合 R-10 本体）**：「活跃但无事件」稳态 ⇒ 静默触发 ≤0.5 req/s（<1Hz）；整条事件投递腿淤塞（F19 R4c 形态）⇒ ≤2s 检出。**部分投递**（仅 `session.updated` 到达、`session.created` 丢失）由 5s 兜底上限覆盖（≤5s，非 ≤2s）——如需该形态也 ≤2s，可将静默期重置改为仅在 `session.created` 上（当前按「任意事件 = 投递腿仍活」设计，避免 updated 洪泛期 0.5Hz 轮询）。
2. **R-2 陈旧窗**：全量镜像重建期间新会话可能落在翻页游标之后（created 更新故在首屏，不影响）；增量热扫单调推进，不回退。
3. **live 腿**：本叶按人类已批窗口**未起隔离栈 live**（省资源、无主进程外副作用），机制级（静态 + 单测）已执行；整体 `待独立复核`。
4. 广压 `terminalFrame KB-2b` 既有失败（PRE/POST 同），非本次引入。
