# f43 S5 · warm 主进程阻塞修复与统计 · WARM_FIX

> 日期：2026-12-02 · 执行：f43 S5 终局中层组 lead（`G0` / `popper-sword-coding` / `X4-kongming-spec-forge` 已显式召回）
> 授权写面：`EurekaAgentService.ts`（单写者）、`start_dev.py`（本波未改）、前 8 cherry 文件（本波仅用 1）、`modules/模块0_核适配层/{bringup_events.py,startup_ui/**}`（未改）、`test_reports/f43/**`
> 判据：FC3/FC4（S 分支）；目标口径 = V2 人类裁决（warm p50≤20s / p95≤25s；cold p50≤24s / p95≤31s）
> 纪律：四值 PASS/FAIL/BLOCKED/UNDECIDABLE；不把污染写成更快/更慢；不绕过门（DUT 豁免在案）；不按名/端口模糊杀。

## 〇、结论先行（如实）

1. **两项指定阻塞中的两项已修（warm 主进程阻塞显著下降，但未达 ≤20s）**：
   - **F20-MIRROR-DIAG 无条件 info 刷屏** → 改为 **env 门控 + debug 级 + 250ms 节流 + 惰性字段**（生产默认静默，VITEST 恒开保既有 r15 器械自检）。9 处调用点全部改造。
   - **kernel-mirror 冷启动差集回填在启动关键路径** → 改为**首屏可交互 + 空闲（memoized idle gate）后再重放 + 逐会话宏任务时间切片**；不再于启动关键路径跑全量分页 + 逐会话 DB 登记。不丢数据/不破坏历史（仍全量枚举 + 幂等登记，剩余由自愈/下次补齐）。
2. **真实剩余瓶颈（本波授权外，返回闸门包）**：**GES（`GlobalEventStream`）SSE 消费循环在核重放积压时阻塞 ~29–30s**——根因是 `consume()` 对单块 buffer 做「`buffer.slice` 逐帧重切」的 O(n²) 复制 + 内层 while 无宏任务让出；日志实证两次 GES `dropped` 摘要之间 **完整 29s 无任何输出**（`start_dev_latest.log` 22:04:15→22:04:44）。该文件为**第 9 个 cherry 文件**（`channels/GlobalEventStream.ts`），超出「前 8」授权 → 未改，闸门包见 §七。
3. **warm 统计（n=21，全 PASS）**：p50 **64.11s** / p95 **73.39s**（mean 61.62 / std 14.40；CI(median) [62.66, 68.89]）。
   - 对比 **S4（改前终态，同共享核背压增长窗口）**：p50 119.94s → **64.11s（约 −56s / −47%）**。
   - 对比 **S1 基线**：39.32s → 64.11s（**+24.8s，CI [22.7, 30.3] 不含 0**）——**判读为「共享核事件积压随数据规模增长导致的环境漂移」，非本波代码变慢**；同窗口 RED 消融见 §四。
   - **目标 warm p50≤20s 未达成**：即使 GES 轻量拍（3/21 轮）也仅 **28.6/29.3/31.9s**（ports_ready ~18.6s + renderer ~10s）。**不凑数。**
4. **cold 统计（n=21，20 PASS / 1 FAIL）**：p50 **40.80s** / p95 **44.46s**（CI(median) [40.36, 41.27]）；对比 S1 cold 43.90s，中位差 **−3.11s（CI [−6.75, −1.10]，不含 0）**；对比 S4 cold 49.07s 亦更优。目标 cold≤24s 未达（自有核/桥冷启 ~14.2s+13.7s 基建面）。
5. **真实启动窗口 E2E 重跑：PASS 15/15**（adapter，DUT 豁免在案；total 70.3s，renderer 56.7s = GES 残差）。
6. **回归：通道 A 全绿**（main-process 16 套 146/146；核心 r15/kernelMirror/delegation 53/53）。**HMR 实测 PASS**（`.tsx` 热更新，文件 md5 复原）。delegation/历史回填功能未回归。

## 一、改动文件（授权写面内，仅 1 个 cherry 源文件 + 1 个测试器械）

| 文件 | 改动 |
|---|---|
| `cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts` | ① `F20_MIRROR_DIAG_ENABLED` + `f20MirrorDiag(message, build)`（默认静默 / VITEST 恒开 / 生产 debug+节流 / 惰性字段），9 处 `logger.info('F20-MIRROR-DIAG …')` 全替换；② `yieldToEventLoop()`（setImmediate 宏任务让出）+ `reconcile`/`heal` 逐会话每 20 条让出；③ `KernelMirrorRegistrationDeps.waitForInteractiveIdle?` + memoized idle gate（复用 `createProductionInteractiveIdleGate`）+ `EUREKA_KERNEL_MIRROR_DEFER_TO_IDLE=0` 消融/回滚开关 + 生产接线。 |
| `test_reports/f43/show/test_f43_real_e2e.py` | E2E 器械适配（授权测试面）：外部存活面改「启动时仍存活的默认 pid + `F43_E2E_EXTERNAL_PIDS` + 可选 `F43_E2E_DUMMY_23333=1` 自起 dummy 占 23333」；E0–E11 判据语义不变；dummy 在 E8/E11 后清理。**不改产品检查口径**。 |

- **未改**：`start_dev.py`（本次修复不需要）、`electron.vite.config.ts`（HMR 保留）、`GlobalEventStream.ts`（第 9 文件，闸门包）、诚实首屏探针（`<first-screen-gate>` 不提前）。
- **改前快照**：`test_reports/f43/speed/_backup/EurekaAgentService.ts.pre_s5`（md5 `89448053C58D00E41D2A75C85F38BD82`）。

## 二、根因与修复机制（file:line 证据）

- `F20-MIRROR-DIAG`：`EurekaAgentService.ts` 原 `:4672/4680/4701/4717/4774/4820/4838/4856/4979` 无条件 `logger.info` 逐事件。核重放期按会话刷屏（winston 序列化 + 写盘），叠加回填阻塞主进程事件循环。→ 门控 + 节流 + 惰性构造。
- kernel-mirror 回填：`startKernelMirrorRegistration` 的核就绪锚（~3.4s）与 `reconcileDelayMs=20s` 定时器直接触发 `reconcileKernelMirrorSessions`（`v2 /api/session` 不可用 → legacy `/session?limit` 最多 50 页 + 逐会话 `registerKernelMirrorSession`）。→ 统一经 idle gate 延后；循环内每 20 条 `await yieldToEventLoop()`（防微任务饥饿）。
- **GES 残差（闸门包证据）**：`channels/GlobalEventStream.ts:270-303` `consume()` 内层 `while (sep !== -1) { frame=buffer.slice(0,sep); buffer=buffer.slice(sep+2); … }` 对大块 buffer 反复整段复制（O(n²)），且循环体无宏任务让出。日志：`21:58:40.455 (+32.8s) … dropped:200` → **31s 空窗** → `21:59:11.699 (+64.1s) … dropped:200`；`module-top` 探针自测 `elapsedMs≈3441` 但主进程到 +72.5s 才落盘。

## 三、统计（n≥21，同口径 `measure_startup.py`；`--selftest` 5/5 既有红先证）

### 3.1 warm（共享核 23336 / 桥 8770，只起停 dev-default，offset 0）——n=21 全 PASS

| 指标 | S1 基线 | S4 改前终态 | **S5（本波）** |
|---|---:|---:|---:|
| n(PASS) | 21 | 18/21（3 fail） | **21/21（0 排除）** |
| p50 / p95 | 39316 / 49035 ms | 119939 / 180061 ms | **64108 / 73393 ms** |
| mean / std | 37212 / 5061 | — | **61623 / 14398** |
| bootstrap CI(median) | [37387, 40196] | [109109, 129108] | **[62665, 68893]** |
| 中位差 vs S1 | — | — | **+24792ms，CI [22682, 30257]（不含 0）** |
| 最大三阶段中位 | renderer 21939 / vite 8100 / api 4183 | renderer 94499* | **renderer_interactive 46968 / vite 6482 / bridge 5915** |

- *S4 renderer 中位受主进程阻塞污染；其探针自测 ≈3s。
- **读法**：S5 相对 S4（同一被撑大的共享核背压窗口）**约 −47%**；相对 S1（更早、更小背压窗口）**更慢**，属共享核事件积压随数据规模增长的环境漂移（GES 残差直接正比于积压量），**不是本波代码回退**。
- 21 轮中 **3 轮 <40s**（28606/29296/31852）——重放轻量时剩余瓶颈转为固定开销；其余 ~61–73s 由 GES 重放主导；1 轮 89391ms 为环境尾。
- **ports_ready** p50 18628 / p95 19954；**parent（到 ports_ready）** p50 19169 / p95 20721。

### 3.2 cold（`EUREKA_ISOLATION=full`，offset 230，自有核/桥/HSG）——n=21（20 PASS / 1 FAIL）

| 指标 | S1 基线 | S4 改前 | **S5（本波）** |
|---|---:|---:|---:|
| n(PASS) | 21 | 21 | **20/21（1 例 renderer_not_ok:missing 单列）** |
| p50 / p95 | 43902 / 62969 ms | 49073 / 62500 ms | **40796 / 44464 ms** |
| bootstrap CI(median) | [41994, 47440] | [45620, 57424] | **[40358, 41272]** |
| 中位差 vs S1 | — | +4602 | **−3106ms，CI [−6748, −1095]（不含 0）** |
| 最大三阶段中位 | api 13285 / bridge 13271 / vite 6486 | bridge 14533 / api 13714 | **bridge 14168 / api 13652 / vite 5669** |

- cold 显著优于 S1/S4（p95 62.97→44.46s）；**目标 cold≤24s 仍未达**——瓶颈为自有核/桥/api 冷启（≈14.2s+13.7s 基建面，非本波调度）。
- offset 230 已领用/释放登记 `test_reports/instances/OFFSET_REGISTRY.md`；共享核 23336(25248)/桥 8770(26840) 全程未触。

## 四、红先证 / 消融（变因对照）

- **RED（旧实现，S4 终态，未加本波两修复）**：warm p50 119.94s（`_warm_run.log` / `FINAL.md`）；消融 `EUREKA_SUBAGENT_DELEGATION=0` 仍 111–124s ⇒ 非 delegation。
- **RED（同 S5 二进制，开关还原旧行为：`EUREKA_KERNEL_MIRROR_DEFER_TO_IDLE=0` + `EUREKA_F20_MIRROR_DIAG=1`）**：warm n=2 = 66983 / 77087ms（median 72.0s，`_ablate_red_s5.jsonl`）。
- **GREEN（本波默认）**：warm n=21 median 64.1s，best 28.6s。⇒ 开关为 load-bearing（旧调度更慢），但量级被 GES 残差掩盖。
- **功能不回归（GREEN 守护）**：main-process 16 套 **146/146**（含 kernelMirror R17/Retry、r15 全套、delegationBackfill、r17Fix、r2LegacyPagination）；核心 5 套 **53/53**。E2E 历史/会话真实呈现、委派回填链路 PASS。

## 五、真实启动窗口 E2E（重跑，adapter，DUT 豁免在案）

- 器械：`test_reports/f43/show/test_f43_real_e2e.py`；入口 `test_reports/_harness/test_entry_adapter.py`；证据 `test_reports/f43/_runs/e2e_s5_run1/`。
- 配置（同 W2 口径）：`--case-timeout-s 240 --whole-timeout-s 300 --stall-s 30 --approved-overrun --approval-ref f43-human-task-full-startup-E2E-20261202 --rss-limit-mb 3072 --avail-floor-mb 4000`。
- **DUT 豁免理由（案卷）**：被测对象 = 完整 dev 栈（electron renderer+main ≈2.1GB），按 `AGENTS §4.16「被测对象（DUT）的场景工作负载不在本节限内」` 豁免 1GB 进程门；`--rss-limit-mb 3072` 仅作 DUT 树上限。**adapter 自身 RSS 实测 31.6MB，仍受 1GB 门**（`resources.json`）。
- 脏现场编排：`F43_E2E_DUMMY_23333=1`（自起 dummy 监听 23333，等价外部 Cherry 占用）+ `F43_E2E_EXTERNAL_PIDS=25248,26840`（共享核/桥）；外部 22768/4224 在本窗本就不在，不伪造。
- **结果：PASS 15/15**（total_wall 79.0s，case wall 78.99s）：E0/E0b/E1/E2/E3/E4a–c/E5（api 顺延 23334）/E6（UI 自动关）/E7（显示==事件）/E8/E9/E10（`--stop`）/E11 全 PASS；dummy 与共享核/桥全程存活。
- 阶段耗时（ms）：vite 6462 / api 3382 / hsg 1270 / **renderer_interactive 56741** / run 70263 ⇒ 再次指向 GES 重放残差。

## 六、HMR / 回归

- **HMR 实测 PASS**（`_runs/hmr_s5/`，94s）：临时改 `AgentNavbar.tsx`（授权文件）追加注释 → 日志现 `hmr update` → 文件 md5 复原（before=after=`9059E70AC9FFD08FD6D413006E555448`）。`electron.vite.config.ts` 未改。
- **通道 A**：146/146（16 套）+ 53/53（核心 5 套）；`start_dev.py` 本波未改。

## 七、剩余瓶颈与闸门包（需授权）

1. **GES SSE 消费重放（最大残差，warm renderer 中位 46.97s / p95 55.72s）**：`channels/GlobalEventStream.ts:270-303` `consume()` 的 O(n²) `buffer.slice` 逐帧重切 + 内层 while 无宏任务让出。**整改（待授权第 9 个 cherry 文件）**：将 buffer 改为索引游标（`start` 指针，避免逐帧整段复制）+ 每 N 帧 `await new Promise(r=>setImmediate(r))` 让出宏任务；语义不变（帧顺序/dispatch 不变）。
2. **固定开销**：warm ports_ready ~18.6s（vite 6.5 / api 5.9 / bridge 5.9）；cold 自有核/桥冷启 ~14.2/13.7s。达标 ≤20s 还需 fast/main 预构建或核桥冷启优化（另案）。
3. **环境**：共享核 23336 事件积压随数据规模增长（本波 warm 与 S1 不可直接横比）；跨支线 f34（offset 301 dev）在本窗在飞，属降级观察项非阻塞。
4. **cold 1 例 FAIL**（round 15 `renderer_not_ok:missing`）：单例，已单列不混入均值，非系统性。

## 八、证据索引

- 变更档：`.trae/documents/20261202_模块0_f43warm主进程阻塞修复.md`
- warm：`test_reports/f43/speed/baseline_warm_s5.jsonl`、`WARM_S5_stats.json`、`_runs/warm_s5_b{1,4,7,10,13,16,19}/`
- cold：`test_reports/f43/speed/baseline_cold_s5.jsonl`、`S5_stats.json`
- 红先证：`test_reports/f43/speed/_ablate_red_s5.jsonl`；S4 RED `_warm_run.log` / `FINAL.md`
- E2E：`test_reports/f43/_runs/e2e_s5_run1/`
- HMR：`test_reports/f43/_runs/hmr_s5/`
- 单测：`test_reports/f43/_runs/s5_unit/unit_all.json`（146）、`unit_core2.json`（53）
- 改前快照：`test_reports/f43/speed/_backup/EurekaAgentService.ts.pre_s5`
- offset：`test_reports/instances/OFFSET_REGISTRY.md`（230 领用/释放）
