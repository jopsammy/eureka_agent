# F21 R18 lane J2 证据汇总：委派卡丢帧链修复（孤儿 finish 缓冲 + 映射补键 + J3 观测）

> 执行 = 2026-10-12 02:4x–03:0x · 变更档 = `.trae/documents/20261012_模块8_R18委派卡丢帧链修复.md` · 全链路 node 经 Python subprocess、无窗（`creationflags=0x08000000`）、单跑 ≤290s（§4.16）。
> 纪律：**未启/未杀 dev/核/桥**（执行时 dev 实例在跑：vite 5173 / cdp 9333 / pid 23296——只读探测，零触碰；live 验证留 R18 收口批）；popper-sword 红先证两跑。
> 发端 = D4 机制细分（`test_reports/f21/r17/d4/REPORT.md` §二-B）；授权 = 人类 2026-10-12「D系列优化批准」（含 J2）。

## 一、根因（三层，D4 实证 + 本批代码复核）

| # | 层 | 根因 | 代码锚 |
|---|---|---|---|
| ① | 载荷键层 | 桥侧 finish 帧 `childSessionId`（凡携带者）= **核会话 id**（spawn 句柄），主进程 `mapSubagentFinish` 对该键**整键丢弃** ⇒ 渲染层配对单腿依赖 ref | `EurekaAgentService.ts:600-611`（改前）；桥发布点 `u0_governance_consumer.py:1779`/合成器 `:179` |
| ② | 投递时序层 | start 走异步登记（registerChildSession→流桥→emitChunk ~250ms），finish 同步 emit ⇒ **finish 先于块创建到达**；渲染层未命中即 warn 丢弃（无缓冲/无重试） | `subagentCallbacks.ts:566-571`（改前） |
| ③ | 事件语义层（**本批不改**，J2-3） | 非 submission 路径 finish 在 **prompt 投递即发布**（早于锚点落盘 ~6s）——「快而失真」与滞后同源 | `u0_governance_consumer.py:680-695` |

**实现期新发现（同 tick 落库竞速，红先证实证）**：孤儿缓冲在**建块同 tick** 归位收口时，settle 的字段级 `update` 会与建块链「guard-get → put(WRITING 快照)」竞速——create-put 的 put 晚于 settle 的 update 落地 ⇒ **Dexie 被 WRITING 快照覆写**（store DONE ↔ Dexie WRITING 分叉；首轮实现实证 R1 落库断言红 `expected 'writing' to be 'done'`，store 侧为 done——调试留档 `out/debug_r1.txt`）。修复 = 归位消费**链在 `persistSubagentBlockCreated` promise 之后**（`subagentCallbacks.ts` `creationPersist.then(...)`）；红侧以**受控逆向实跑**独立留档（`out/race_red_r1_reverted.txt`：revert 链后消费 → R1 红；bit-exact 还原 SHA `C32A63FB…` 逐位核对通过）。

## 二、修复（三件，变更档 §2.1~2.3）

1. **孤儿 finish 缓冲**（renderer，`subagentCallbacks.ts`）：未命中 ⇒ 有界暂存 `{event, ref, cherryId?, kernelId?}`（**容量 50 / TTL 60s**、惰性剪枝、零 timer、零循环）；start 建块（含 placeholder/重复分支）后**消费匹配项**并执行与直配**同一收口原语** `settleFinishOnBlock`（抽取自原 finish 路径，逐位同语义）。匹配：cherry 键 → 核 id 键 → ref（仅限无 id 条目）。
2. **映射补键**（main，`EurekaAgentService.ts:600-611`）：`mapSubagentFinish` **条件透传** `childKernelSessionId`（键空间对齐 F20 C2 惯例：childSessionId=cherry / childKernelSessionId=核 id；缺键零增量）；renderer 新增 `childKernelToBlockIdMap`（start 帧核 id 建索引）+ `findBlockIdForFinish` 三腿（cherry → 核 id → ref 无条件回退，不得弱于修复前）。
3. **J3 观测**（`AgentSessionMessages.tsx` syncFromKernel，一行）：`[R18 J3] syncFromKernel reason vector`（branch + dirty/hasCache/hasSynced/frameGapSuspect + count）——D4 §五-3 触发源 (a)/(b)/(c) 终判用（renderer console.info → CDP 可采集）；零行为变更。

改动文件（6）：`subagentCallbacks.ts` / `EurekaAgentService.ts` / `AgentSessionMessages.tsx` / `vitest.config.ts`（新测试登记）+ 两新测试文件。

## 三、红先证（两跑制）

| 跑 | 文件 | 结果 | 红锚 |
|---|---|---|---|
| **RED renderer（预修代码）** | `out/red_renderer.txt` | **6 failed / 3 passed**（9 例） | R1/R2×2/R7 核心红锚 `expected 'writing' to be 'done'`（乱序 finish 修前滞留 WRITING）；R4 TTL warn 观测缺席；R5 末条不消费 |
| **RED main（预修代码）** | `out/red_main.txt` | **2 failed / 1 passed**（3 例） | M1/M3 `expected undefined to be 'ses_kernel_j2_1'`（键被丢弃）；M2 零增量守卫两跑同绿 |
| **实现期连带红（受控逆向实跑）** | `out/race_red_r1_reverted.txt` | **1 failed / 8 skipped**（R1 定向跑） | 同 tick 落库竞速（见 §一-发现；revert 链后消费 ⇒ R1 落库断言红；随后 bit-exact 还原逐位核对） |
| **GREEN renderer（最终）** | `out/green_renderer_new_suite.txt` | **9 passed / 0 failed** | 含 bit-exact 还原后复跑（03:04:34） |
| **GREEN main（最终）** | `out/green_main.txt` | **3 passed / 0 failed** | — |

判据非恒真对照：R3（正常序）/R6（重复幂等）两跑恒过（护栏）；R2 双委派核 id 精确腿（ref 不误配）两跑对照（修前红 / 修后绿）。

## 四、回归与 typecheck

| 批 | 套件 | 结果 | 说明 |
|---|---|---|---|
| A（renderer-browser） | callbacks/__tests__（3 含新）+ AgentChat(32) + AgentSessionMessages×10 | **14 files / 99 passed / 0 failed**（`out/reg_browser_targeted.txt`；终跑 `out/green_renderer_final.txt` 同集） | 含 J3 观测行经 10 套 AgentSessionMessages 挂载零红 |
| B（jsdom renderer） | `store/thunk/__tests__` 全目录（14 文件） | **73 passed / 3 skipped / 0 failed**（`out/reg_thunk.txt`） | 与 J1 基线（73/3/0）逐位一致 |
| C（main） | `services/agents` 全量（66 文件） | **622 passed / 0 failed**（`out/reg_main_agents.txt`） | = K-fix 基线 619 + 本批 3 新例；零红 |
| typecheck web | tsgo `tsconfig.web.json` | **rc=0 零输出**（`out/tc_web.txt`） | 首跑见 2 错（本 lane `cherryId` 类型收窄）→ 修复后 rc=0 |
| typecheck node | tsgo `tsconfig.node.json` | **rc=0 零输出**（`out/tc_node.txt`） | — |

## 五、证据文件

| 文件 | 内容 |
|---|---|
| `out/red_renderer.txt` / `out/red_main.txt` | 红先证两跑（预修代码） |
| `out/race_red_r1_reverted.txt` | 实现期连带红（受控逆向实跑：revert 链后消费 → R1 红；bit-exact 还原核对） |
| `out/green_renderer_post_racefix.txt` | 竞速修复后首绿（02:56:59；原误名 attempt1_race_red，标签已更正） |
| `out/green_renderer_new_suite.txt` / `out/green_main.txt` | 修后绿（最终，独立跑；renderer 为 bit-exact 还原后复跑） |
| `out/green_renderer_final.txt` / `out/reg_browser_targeted.txt` | 批次 A（含新套件合并跑） |
| `out/reg_thunk.txt` / `out/reg_main_agents.txt` | 批次 B / C |
| `out/tc_web.txt` / `out/tc_node.txt` | typecheck 两跑 |
| `out/debug_r1.txt` | 调试留档（落库竞速定位过程；含 TEMP-DEBUG 输出） |
| `snapshots_before/` · `snapshots_after/` · `SHA256_BEFORE.txt` / `SHA256_AFTER.txt` | 改前/改后快照与 SHA256（6 文件） |
| `scripts/run_vitest_j2.py` / `scripts/run_typecheck_j2.py` | 复跑入口 |

**复跑**：

```powershell
python test_reports/f21/r18/j2/scripts/run_vitest_j2.py renderer-browser test_reports/f21/r18/j2/out/replay.txt R18J2OrphanFinishBuffer
python test_reports/f21/r18/j2/scripts/run_vitest_j2.py main test_reports/f21/r18/j2/out/replay_main.txt EurekaAgentService.r18j2
python test_reports/f21/r18/j2/scripts/run_typecheck_j2.py tsconfig.web.json test_reports/f21/r18/j2/out/replay_tc_web.txt
```

## 六、未闭合 / 登记（如实）

1. **通道 B（MDLT live）未跑**：dev 实例在跑（pid 23296，人类可能在用）+ 主进程改动需重启才生效——**禁自行重启**。收口批复验判据：①n4 场景复跑：卡 DONE 与 start 的 Δ ≤ 500ms（消 15s 自愈依赖）②`[R18 J3]` 观测行 CDP 采集 ③**超前窗对照**（卡 DONE 时刻 vs `.anchors/` mtime，见 2）。
2. **语义超前窗（重要，如实登记）**：缓冲命中 ⇒ 卡在 prompt 投递时点（D4 案例 +10.5s）即显「治理锚点已写入」，而锚点实际落盘 +16.2s——较修复前（+25.66s，收口时锚点已在盘）**新增 ~5.7s 文案超前窗**。语义对齐正解 = J2-3（桥侧 finish 改 idle 后发，需协同）；收口批人类如认为超前窗不可接受，可回退本批（快照）或加速 J2-3。
3. **跨 callback 实例窗口不覆盖**：缓冲为 per-message 流实例；跨实例/异常形态仍由既有 15s 自愈兜底（本批未删，不弱于修复前）。
4. **restored-skip 分支不消费**：`hasRestoredBlockInTopic` 早退分支（块已在他 message 在场）不触发归位消费——窄窗（TTL + 自愈兜底），显式登记。
5. **R4 判据口径**：TTL 过期 warn 为**新增观测**（修复前不存在该 warn），RED 跑红属判据引入而非缺陷复现——登记以免误读。
6. 提交/合流由批次统一处理（本 lane 未自行提交；current-note 更新随批次聚合）。
