# F701-a INT-W17 · INT-GATE-A′ 叶交付（1C `run_start_seq` + 极性 A′ + I-3 B 锁定）

- 叶：`INT-GATE-A′`；日期：2026-11-17
- 角色：叶；**未自闭合**（INT / F701-a / FC5 / R14 未闭合；未跑 live / 通道 B）
- 人类 W17 裁决（本叶输入）：**I-1 = 1C `run_start_seq`；I-2 = 2A 模块12 domain 纯函数；I-3 = B completed withheld；I-4 = A′**
- 写面：模块12 `src/domain/**` + `src/domain/index.ts`；cherry `useClusterTerminalFacts.ts` + 测试；证据 `test_reports/f701a/integration/int_w17_20261116/**`
- **未触碰**：`public/**`、s0601、`current-note.md`、f39 契约（`terminalFacts.ts` / `clusterTerminalFactsStore.ts`）、模块12 其他非 domain、dev / live / 共享核桥

> **未自闭合声明**：本文件交付的是「消费侧 1C 门 + A′ 极性 + 门控投影 + 测试证据」。**不**宣称 V2 run 门端到端闭合：契约 1.1.0 已落地，但 `run_start_seq` 的生产端填充仍属另一 owner（BP-RUNSEQ，见 §五-1/2）；P3 的机判证据为注入输入，不是 live。

## 复审修复摘要（INT-GATE-REVIEW = PASS_WITH_RESIDUALS）

| SOFT | 修复 | 关闭证据 |
|---|---|---|
| **SOFT-1** | 文档失真校正：`run_start_seq` 契约 1.1.0 已由 Geass 落地；生产端桥/核尚未填充（BP-RUNSEQ 另叶） | §五-1（已改）；`1.1.0` / `BP-RUNSEQ` 检索命中 |
| **SOFT-2** | `readRunStartSeq` 改为「顶层 key 存在即以此为准；缺失才回退 terminal」；顶层 null/非法 ⇒ null | `useClusterTerminalFacts.ts:284-296`；red `20261117T000522Z_9924`（2 failed；`cmd.json.env` 记录）；green `20261117T000614Z_34172`（13/13） |
| **SOFT-3** | 补 P5/P8/P12/null/completed 的反事实红（legacy gate / legacy 裸合并 / completed 误映射） | §3.2 red 表（soft5，全部 `cmd.json.env` 已记录）+ §4.3.2；green domain 17/17 / host 13/13 |
| **SOFT-4** | 报告 gate test 用例数 11 → 13；全文旧数字+用例字样检索 0 | 本文件 §六写面清单（已改 13）；`Select-String` 旧字样 = 0 |
| **SOFT-5** | 四个反事实 red 重跑（soft5），wrapper 写 `injected_env.json`，`cmd.json` 补记 `env` + `env_note`（原 stdout/result 未改） | `review_red_domain_soft3_soft5/**`、`review_red_domain_completed_soft5/**`、`review_red_host_soft3_soft5/**`、`review_red_host_runseq_soft5/**`（另 P3 red 同法） |

---

## 一、实现落点（file:line）

| # | 文件 | 落点 | 内容 |
|---|---|---|---|
| 1 | `modules/模块12_集群树可视化/src/domain/runGate.ts` | `:37` `V2RunGateFactLike`、`:65` `V2RunGateDecision`、`:140-199` `decideV2FactRunGate` | 1C seq 门 + A′ 极性纯函数（零 I/O、不抛、不改入参） |
| 2 | 同上 | `:145` superseded → `:152` `/state=running|stopping` → `:160` runId 不等 → `:169` `fact.seq < run_start_seq` → `:174-182` 同轮复确认/newer_terminal → `:186` runId 相等 → `:191` seq 当前 → `:195-198` unknown(A′) | 判定顺序（新 run 正证据先于沿用旧 fact） |
| 3 | `modules/模块12_集群树可视化/src/domain/terminalViewFact.ts` | `:47` `SessionStateTerminalLike.seq`；`:54` `SessionStateViewLike.run_start_seq`；`:71` `TerminalFactLike.seq`；`:138` 只收有限数；`:164` 条件性写入 | `terminal.seq` 透传；缺失不产出字段（不伪造生产端） |
| 4 | 同上 | `:101` I-3 B 注释 + `reasonToState` | `completed` 继续 withheld 的锁定注释 |
| 5 | `modules/模块12_集群树可视化/src/domain/index.ts` | `:38-52` | 导出 `decideV2FactRunGate` + 六个门类型 + `SessionStateViewLike`（`src/index.ts` 已 `export * from './domain'`，无需再改） |
| 6 | `cherry-studio-v1.9/src/renderer/src/pages/agents/hooks/useClusterTerminalFacts.ts` | `:87-92` `V2ClusterTerminalFact(s)`；`:109` `toClusterTerminalFact` 透传 `terminalId`/`seq` | 内部证据字段，公共返回形态仍 `ClusterTerminalFacts` |
| 7 | 同上 | `:207-226` `mergeV2GateMeta`；`:233-264` `projectV2Facts` | 门控投影（P3 行为级判据落点）；无覆盖时返回 `baseFacts` 原引用 |
| 8 | 同上 | `:284-314` `readRunStartSeq` / `readStateObs` | 从 `/state` 取 `run_start_seq`（顶层 key 存在即以此为准；缺失才回退 terminal）与 `state/stale/terminal_id/terminal_confirmed` |
| 9 | 同上 | `:407-410` 门输入 state；`:459-508` 每轮更新 meta 后再走接受门；`:630-633` 最终投影改为 `projectV2Facts` | 仅 `gate.merge` 的 V2 fact 覆盖；stale 事实保留在 `v2Facts` 不删 |

## 二、门语义（1C + A′）

### 2.1 判定顺序（实现即规范）

| 优先级 | 条件 | 结果 | `merge` | `withheld` |
|---|---|---|---|---|
| 1 | `fact == null` | `no-run` | false | false |
| 2 | `supersededAt != null` | `stale-fact` | false | true |
| 3 | 可信 `/state.stale === false` 且 `state ∈ {running, stopping}` | `stale-fact` | false | true |
| 4 | `fact.runId` 与 `currentRunId` 都非空且不等 | `stale-fact` | false | true |
| 5 | `fact.seq != null ∧ run_start_seq != null ∧ fact.seq < run_start_seq` | `stale-fact` | false | true |
| 6 | 可信 `/state=terminal`、`terminalConfirmed !== false`、两侧 terminalId 都非空：相同 → active；不同 → stale | `active-run` / `stale-fact` | true / false | false / true |
| 7 | 两侧 runId 非空且相等 | `active-run` | true | false |
| 8 | `fact.seq != null ∧ run_start_seq != null`（且未 stale） | `active-run` | true | false |
| 9 | 其余（`run_start_seq` 缺失 / `fact.seq` 缺失 / 观测 stale） | `unknown` | **true（A′）** | false |

### 2.2 不变量与 A′ 的显式差异

- `usable ⇔ state === 'active-run'`。
- W15 的 `merge ⇒ usable` 在 A′ 下**收窄**：`unknown` 允许 `merge=true, usable=false`（保留历史展示），这是 A′ 的核心语义，已在 `runGate.ts:121-130` 与头部注释显式登记。
- `withheld ⇒ 不删除事实`：门只控制投影；`v2Facts` 持久集合保留 stale fact。
- `unknown` 必须带 `reason`（`missing_run_start_seq` / `missing_fact_seq` / `not_comparable`）。

### 2.3 为什么 seq-stale 先于同轮复确认

`/state` 观测在 hook 中跨轮保留（缺失 key 不清空）。若上一轮缓存了 `state=terminal + 旧 terminal_id`，同轮复确认可能压过新 run 的 seq 证据。实现把 `fact.seq < run_start_seq`（`:169`）置于同轮复确认（`:174`）之前 ⇒ **新 run 的 1C 正证据优先**，旧缓存观测不能复活旧 fact。

## 三、测试与证据（F40 唯一入口）

所有正式执行均经 `test_reports/_harness/test_entry_adapter.py`；时间墙 `case=120s / whole=120s / step=30s / stall=30s`。

| Case | run_id | 状态 | 计数 | 证据目录 |
|---|---|---|---|---|
| DOMAIN RED（`RUN_GATE_IMPL=bad`, `-t RG-P3`, **final3**） | `20261116T233454Z_7120` | **FAIL（预期红）** | 1 failed / 16 skipped | `evidence/red_domain_p3_final3/W17-DOMAIN-RED-P3-FINAL3/` |
| DOMAIN GREEN（全 17 用例, **final2**） | `20261116T233500Z_27560` | **PASS** | 17/17 | `evidence/green_domain_final2/W17-DOMAIN-GREEN-FINAL2/` |
| HOST RED（默认 1024） | `20261116T232624Z_7140` | **BLOCKED(resource_rss_high)** | 未 spawn 完成 | `evidence/red_host_p3/W17-HOST-RED-P3/` |
| HOST RED（1536, forks） | `20261116T232646Z_25844` | **BLOCKED(resource_rss_high, 1633MB)** | — | `evidence/red_host_p3_rss1536/W17-HOST-RED-P3-RSS1536/` |
| HOST RED（1536, threads, **final2**） | `20261116T233521Z_32228` | **FAIL（预期红）** | 2 failed / 9 skipped | `evidence/red_host_p3_threads_final2/W17-HOST-RED-P3-THREADS-FINAL2/` |
| HOST GREEN（final2 用例集, **SOFT-2 前**） | `20261116T233529Z_20500` | **PASS** | 11/11（当时用例集） | `evidence/green_host_final2/W17-HOST-GREEN-FINAL2/` |
| 模块12 回归 `terminalViewFact.test.ts`（**final2**） | `20261116T233515Z_30828` | **PASS** | 11/11 | `evidence/green_m12_regression_final2/W17-M12-REGRESSION-FINAL2/` |
| cherry 回归 `useClusterTerminalFacts.v2key.test.ts`（**final2**） | `20261116T233537Z_20740` | **PASS** | 11/11 | `evidence/green_host_v2key_regression_final2/W17-HOST-V2KEY-REGRESSION-FINAL2/` |
| f39 回归 `terminalFacts.r8e4.test.ts` | `20261116T232802Z_25840` | **PASS** | 31/31 | `evidence/green_f39_regression/W17-F39-REGRESSION/` |
| 模块12 `tsc --noEmit`（**final2**） | `20261116T233507Z_17912` | **PASS** | rc=0, 4.1s | `evidence/green_m12_tsc_final2/W17-M12-TSC-FINAL2/` |
| cherry `tsgo --noEmit -p tsconfig.web.json`（默认 1024） | `20261116T232819Z_12720` | **BLOCKED(resource_rss_high, 1196MB)** | — | `evidence/green_host_tsgo/W17-HOST-TSGO/` |
| cherry `tsgo`（1536, **final2**） | `20261116T233546Z_19036` | **PASS** | rc=0, 2.1s | `evidence/green_host_tsgo_rss1536_final2/W17-HOST-TSGO-RSS1536-FINAL2/` |

### 3.1 资源 / 墙（摘要）

| Case | RSS 上限 | child 峰值 | avail 最低 | 备注 |
|---|---|---|---|---|
| DOMAIN GREEN（final2） | 1024 | 976.9MB | 12187.5MB | 未触发 |
| DOMAIN RED（final3） | 1024 | 947.4MB | 12217.4MB | 未触发 |
| HOST GREEN（final2） | 1536 | 1174.1MB | 11985.6MB | `--pool threads` |
| HOST RED（threads, final2） | 1536 | 1165.5MB | 12002.8MB | `--pool threads` |
| v2key 回归（final2） | 1536 | 1174.8MB | 12033.2MB | `--pool threads` |
| f39 回归 | 1536 | 661.7MB | 11351.1MB | — |
| M12 回归（final2） | 1024 | 448.4MB | 12743.0MB | — |
| M12 tsc（final2） | 1024 | 542.9MB | 12608.2MB | — |
| HOST tsgo（final2） | 1536 | 1219.0MB | 12010.4MB | — |

> 说明：本表以 **final2** 运行为准（最终 artifact = §6.1 的 SHA256）。此前的 host/domain 运行发生在「共享 store 订阅缺口」注释与 `SessionStateViewLike` 类型声明/导出之前；后者为**类型/注释级变更**（无运行时判定逻辑差异），但仍以 final2 全量复跑覆盖最终 artifact。BLOCKED 尝试（1024 / 1536-forks / domain 一次 1026MB 合计）全部保留。

> **RSS 例外说明（诚实登记）**：cherry renderer hook 测试默认 1024 被 `BLOCKED(resource_rss_high)`（1129MB）；1536 + forks 仍被 `BLOCKED`（1633MB）；改用 `--pool threads` 后峰值 1180MB < 1536，才获得正式 FAIL/PASS。`tsgo` 同理（1196MB → 1536 后 PASS）。按 AGENTS §4.13 重载运行器例外使用 `--rss-limit-mb 1536 --approval-ref "W17-INT-GATE-A-prime-human-approved"`；**未再提高上限**，`avail` 始终 ≥ 9899MB（地板 6144MB），orphans=0。BLOCKED 记录全部保留、未改写成 PASS。domain red 的一次 final 尝试因 adapter+child 合计 1026MB > 1024 被 `BLOCKED`（child 999MB）；**未提高上限**，重跑 1024 通过（child 988.6MB），BLOCKED 证据保留。

### 3.2 INT-GATE-REVIEW 复审修复复跑（SOFT-1/2/3，**现行权威**）

> 复审结论：`PASS_WITH_RESIDUALS`；本叶修 SOFT-1（文档失真）、SOFT-2（`run_start_seq` 顶层 null 非法回退）、SOFT-3（红先证缺口）、SOFT-4（用例数文档）、SOFT-5（反事实 red 的 `cmd.json` env 记录）后全量复跑。以下 **SOFT-4/5 修复后的 soft5 run** 为**最终 artifact**（§6.1 SHA256）的现行证据；§3 早先的 final2 表保留为初次交付记录，不再作为最终 artifact 的权威。

| Case | run_id | 状态 | 计数 | 证据目录 |
|---|---|---|---|---|
| RED P3（domain, `RUN_GATE_IMPL=bad`, **soft5**） | `20261117T000719Z_13888` | **FAIL（预期红）** | 1 failed / 16 skipped | `evidence/review_red_domain_p3_soft5/` |
| RED SOFT-3（domain：RG-NULL/P5/P8/P12, **soft5**） | `20261117T000457Z_30944` | **FAIL（预期红）** | 4 failed / 13 skipped | `evidence/review_red_domain_soft3_soft5/` |
| RED completed（domain, `COMPLETED_MAP_IMPL=bad`, **soft5**） | `20261117T000507Z_35476` | **FAIL（预期红）** | 1 failed / 16 skipped | `evidence/review_red_domain_completed_soft5/` |
| RED P3（host, `V2_GATE_IMPL=bad`, **soft5**） | `20261117T000554Z_27244` | **FAIL（预期红）** | 2 failed / 11 skipped | `evidence/review_red_host_p3_soft5/` |
| RED SOFT-3（host：H17-P5/P8/P12, **soft5**） | `20261117T000514Z_35092` | **FAIL（预期红）** | 3 failed / 10 skipped | `evidence/review_red_host_soft3_soft5/` |
| RED SOFT-2（host, `RUNSEQ_FALLBACK_IMPL=bad`, **soft5**） | `20261117T000522Z_9924` | **FAIL（预期红）** | 2 failed / 11 skipped | `evidence/review_red_host_runseq_soft5/` |
| GREEN host（13 用例, **soft5**） | `20261117T000614Z_34172` | **PASS** | 13/13 | `evidence/review_green_host_soft5/` |
| GREEN domain（17 用例, **soft5**） | `20261117T000606Z_23080` | **PASS** | 17/17 | `evidence/review_green_domain_soft5/` |
| 模块12 回归 `terminalViewFact.test.ts`（**soft5**） | `20261117T000622Z_34564` | **PASS** | 11/11 | `evidence/review_green_m12_regression_soft5/` |
| cherry 回归 `useClusterTerminalFacts.v2key.test.ts`（**soft5**） | `20261117T000627Z_7880` | **PASS** | 11/11 | `evidence/review_green_host_v2key_soft5/` |
| f39 回归 `terminalFacts.r8e4.test.ts`（**soft5**） | `20261117T000636Z_6856` | **PASS** | 31/31 | `evidence/review_green_f39_soft5/` |
| 模块12 `tsc --noEmit`（**soft5**） | `20261117T000642Z_24980` | **PASS** | rc=0, 4.1s | `evidence/review_green_m12_tsc_soft5/` |
| cherry `tsgo -p tsconfig.web.json`（**soft5**） | `20261117T000651Z_31604` | **PASS** | rc=0, 2.1s | `evidence/review_green_host_tsgo_soft5/` |

**资源 / 墙（review 轮）**

| Case | RSS 上限 | child 峰值 | avail 最低 | 备注 |
|---|---|---|---|---|
| GREEN domain（soft5） | 1536 | 976.2MB | 11097.3MB | — |
| GREEN host（soft5） | 1536 | 1149.8MB | 11224.8MB | `--pool threads` |
| RED domain P3（soft5） | 1536 | 984.8MB | 11858.6MB | 1024 首跑 `BLOCKED`（child 998.3MB） |
| RED domain SOFT-3（soft5） | 1536 | 857.8MB | 11442.7MB | — |
| RED domain completed（soft5） | 1536 | 986.8MB | 11390.5MB | — |
| RED host P3 / SOFT-3 / RUNSEQ（soft5） | 1536 | 1169.9 / 1178.0 / 1199.5MB | 10946.2 / 11169.0 / 11124.1MB | `--pool threads` |
| v2key / f39（soft5） | 1536 | 1173.2 / 666.7MB | 11158.6 / 11643.2MB | — |
| M12 回归（soft5） | 1536 | 455.6MB | 11906.1MB | — |
| M12 tsc / tsgo（soft5） | 1536 | 543.0 / 1213.7MB | 11768.5 / 11657.4MB | — |

> **1024 首跑 BLOCKED（保留）**：`20261116T234918Z_9716`（adapter+child 合计 >1024，child 998.3MB）。**未提高上限**，以 1536 复跑 `20261117T000719Z_13888`（soft5）取得正式 FAIL；BLOCKED 未改写为 PASS。

**SOFT-5 注入 env 记录（soft5 red）**

| Case | `cmd.json.env` | 第二证据源 |
|---|---|---|
| `W17S5-DOMAIN-RED-P3` | `{"RUN_GATE_IMPL":"bad"}` | 同目录 `injected_env.json`（`source=wrapper:process_env`） |
| `W17S5-DOMAIN-RED-SOFT3` | `{"RUN_GATE_IMPL":"bad"}` | 同上 |
| `W17S5-DOMAIN-RED-COMPLETED` | `{"COMPLETED_MAP_IMPL":"bad"}` | 同上 |
| `W17S5-HOST-RED-P3` | `{"V2_GATE_IMPL":"bad"}` | 同上 |
| `W17S5-HOST-RED-SOFT3` | `{"V2_GATE_IMPL":"bad"}` | 同上 |
| `W17S5-HOST-RED-RUNSEQ` | `{"RUNSEQ_FALLBACK_IMPL":"bad"}` | 同上 |

> 四个复审点名 red（domain soft3 / domain completed / host soft3 / host runseq）均已重跑为 soft5；`cmd.json` 的 `env` 从运行时 sidecar 复制，附 `env_note="SOFT-5 补记注入条件（2026-11-17）"`；**原 stdout/stderr/result 未改**。P3 domain/host red 同法补记。

## 四、红先证 / 红归因锚

### 4.1 Domain P3（RG-P3）

```yaml
red_attribution_anchor:
  defect_stack:
    - "AssertionError: expected 'active-run' to be 'stale-fact' // Object.is equality"
    - "runGate.test.ts:126 expect(d.state).toBe('stale-fact')"
  log_line:
    - "evidence/review_red_domain_p3_soft5/W17S5-DOMAIN-RED-P3/stderr.log: FAIL RG-P3（注入 legacyAlwaysMerge；cmd.json.env 已记录）"
  state_snapshot:
    - "输入：fact.seq=10, run_start_seq=12, stateObs=null"
    - "旧行为：state=active-run / merge=true ⇒ 旧 run fact 仍覆盖（缺陷）"
    - "门后：state=stale-fact / merge=false / withheld=true（绿）"
  attribution_argument:
    - "触发路径 = decideV2FactRunGate 的 1C seq 比较（runGate.ts:169）；注入实现仅把旧行为显式化，红来自目标缺陷而非测试自身。"
```

### 4.2 Host P3（H17-P3 / H17-P3-NOBASE）

```yaml
red_attribution_anchor:
  defect_stack:
    - "AssertionError: expected { state:'failed', endedAt:'2026-11-16T10:05:00Z', seq:10, terminalId:'t_old' } to be base fact { endedAt:'2026-11-16T10:00:00Z' }"
    - "useClusterTerminalFacts.gate.test.ts:98 expect(projected.cherry_a).toBe(base.cherry_a)"
  log_line:
    - "evidence/review_red_host_p3_soft5/W17S5-HOST-RED-P3/stderr.log: H17-P3 + H17-P3-NOBASE 双红（cmd.json.env 已记录）"
  state_snapshot:
    - "base.endedAt=10:00:00Z；V2 fact.endedAt=10:05:00Z, seq=10；meta.runStartSeq=12"
    - "旧行为 `{...base,...v2}` ⇒ 投影 endedAt=10:05:00Z（旧 run 压制当前投影 = 缺陷）"
    - "门后：投影 cherry_a === base.cherry_a（旧 fact 不覆盖）；无 base 时键不存在"
  attribution_argument:
    - "旧行为由 projected 的 endedAt/terminalId/seq 三字段与 base 的差异直接证明；门后同一断言绿，且 P5/P6/P8/P12 分别证明不是「一律不合并」。"
```

### 4.3 SOFT-1/2/3 复审补红（现行证据）

#### 4.3.1 SOFT-2：`run_start_seq` 顶层 null 不得回退

```yaml
red_attribution_anchor:
  defect_stack:
    - "AssertionError: expected 'active-run' to be 'unknown' // Object.is equality"
    - "useClusterTerminalFacts.gate.test.ts:219 H17-RUNSEQ-NULL"
    - "useClusterTerminalFacts.gate.test.ts:230 H17-RUNSEQ-HELPER（纯 oracle：顶层 null/非法必须 null；含 INFO-2 空/空=null）"
  log_line:
    - "evidence/review_red_host_runseq_soft5/W17S5-HOST-RED-RUNSEQ/stderr.log: H17-RUNSEQ-NULL + H17-RUNSEQ-HELPER 双红（cmd.json.env 已记录）"
  state_snapshot:
    - "输入：顶层 run_start_seq=null；terminal.run_start_seq=7；fact.seq=10"
    - "旧 fallback（readRunStartSeq 的 ?? 链）：null 被 7 顶替 ⇒ 10>=7 ⇒ active-run（缺陷）"
    - "修复：顶层 key 存在且 null ⇒ null ⇒ seq 门 unknown / usable=false（A′ 展示）"
  attribution_argument:
    - "触发路径 = useClusterTerminalFacts.ts:284 readRunStartSeq 的顶层/嵌套回退语义；旧行为已由 runseq bad 注入复现，修复后同断言绿。"
```

#### 4.3.2 SOFT-3：P5 / P8 / P12 / null / completed 反事实红

| 用例 | 旧行为（bad 注入） | 断言红点 | 修复后 |
|---|---|---|---|
| RG-NULL | legacy gate 把 null 视为 active（等价 0） | `runGate.test.ts:172` expected active-run → unknown | unknown / usable=false（A′） |
| RG-P5 | legacy gate 一律 active/merge | `runGate.test.ts:140` expected active-run → stale-fact | stale / withheld |
| RG-P8 | legacy gate 一律 active/merge | `runGate.test.ts:156` expected active-run → stale-fact | stale / withheld |
| RG-P12 | legacy gate 一律 active/merge | `runGate.test.ts:166` expected active-run → stale-fact | stale / new_terminal |
| RG-COMPLETED-B | 反事实映射 completed → cancelled | `runGate.test.ts:263` expected accepted=true → false | withheld `fact_withheld:reason:completed` |
| H17-P5 | legacy 裸合并 `{...base,...v2}` | `gate.test.ts:118` expected V2 endedAt 10:05 → base 10:00 | 不覆盖 |
| H17-P8 | legacy 裸合并 | `gate.test.ts:145` expected V2 superseded fact → base | 不覆盖 |
| H17-P12 | legacy 裸合并 | `gate.test.ts:157` expected V2 old terminal → base | 不覆盖 |

> **H17-NULL 的 D-T1 口径**：legacy 裸合并与 A′ 在“null → 历史展示”上**同为 merge=true**，因此 H17-NULL 对裸合并**不具区分力**，不作为红。null 的红放在两处：① `RG-NULL`（legacy gate 把 null 当 active）；② `H17-RUNSEQ-NULL`（旧 fallback 把顶层 null 顶替为 7 → active）。这不是“无法构造红”，而是**红落点选择**；无 D-T1 accepted gap。

### 4.4 器械自检 / 红绿对比

- **观测动作发生性**：domain 红执行的是 `decide`（bad 注入替换）而非空函数；host 红执行的是 `project`（legacy 裸合并）；SOFT-2 红执行的是 `readSeq`（旧 fallback 注入）后接真实 gate。三跑的 stdout 均出现实际 `Test Files / Tests` 计数（非 0 收集）。
- **红绿对比**：同一断言（`RG-P3` / `H17-P3`）在 bad 下红、默认实现下绿；SOFT-3 的 `RG-NULL/P5/P8/P12`、`H17-P5/P8/P12` 与 `RG-COMPLETED-B` 均在反事实注入下红、默认实现下绿；P6 证明门后仍会对「当前 run 的终止」合并（防「一律不合并」假绿）。
- **非恒真**：bad 模式可红 = 判据有区分力；默认模式全绿 = 实现满足判据。
- **D-T1 登记**：H17-NULL 对 legacy 裸合并不具区分力（两者均 merge=true），已改为在 gate/helper 层构造红（§4.3.2 注），不冒充红。

## 五、残余 / 未闭合（不得写成已证明）

1. **`run_start_seq` 生产端未填充（最高优先残余）**：契约 **1.1.0 已于 2026-11-16 由 Geass 落地**（`public/schema/terminal/*` 已含字段）；本叶只实现消费侧读取（`readRunStartSeq`）。桥/核生产端**尚未填充**（BP-RUNSEQ 另叶），P3 才会在真实 `/state` 上生效。**在此之前，生产环境 P3 仍走 unknown → A′ 历史展示**。
2. **P3 证据是注入输入，不是 live**：domain/host 的 P3 红绿使用显式 `run_start_seq=12` / `fact.seq=10`；**未**从真实核/桥 `/state` 观测该字段。不得把本证据写成「生产 P3 已闭合」。
3. **A′ 残余（设计已知）**：
   - 重叠 run：`fact.seq` 缺失或 `run_start_seq` 缺失时无法证明旧 fact 属旧 run ⇒ `unknown` → 历史展示，旧 fact 仍可能压制新 run（W15 §4.3 P11）。
   - 迟到旧 fact：`mergeV2Facts` 仍按 key 覆盖；旧 run 的迟到 accepted fact 可能覆盖同 key 的较新 fact（投影门会按 seq 拒绝显示，但持久集合中的较新 fact 已被覆盖）。未在本叶修改 reducer 语义。
4. **共享 store / 订阅缺口（已登记，未修）**：shared 模式下 hook 只订阅 `subscribeSharedFacts`，不订阅 `subscribeTerminalFacts`（`useClusterTerminalFacts.ts:399-400` 仅 `!shared`）；因此 f39 run 证据（`noteRunStartEvidence` / `noteRunIdEvidence`）变化可能不触发重算。本叶门主要依赖 5s `/state` 轮询（`v2GateMeta`），P3 的时效受轮询间隔约束；未改 f39 契约。
5. **runId 路径对 V2 休眠**：门支持 `fact.runId` / `currentRunId`（P1/P10 用例已覆盖），但 V2 契约无 `run_id`，`toClusterTerminalFact` 仍写 `runId: null`；1C seq 为主。`currentRunIdOf(key)` 在轮询时读取，可能滞后。
6. **时间门未启用**：1C 下 `endedAt` 仅作诊断入参，未做时间比较；W15 的 `tolMs` / 跨时钟域残余保持 `UNDECIDABLE`。
7. **`v2Facts` / `v2GateMeta` 无上限**：与 W14 既有 `v2Facts` 持久语义一致；长会话可能增长（W14 INFO 已登记）。
8. **`/state` 观测缺失语义**：`stale` 缺失按「不可信」处理（`stale === false` 才可信），于是 `state=running` 缺失 `stale` 时走 unknown/A′ 展示；契约要求 `stale` 为 boolean，缺失属畸形输入。
9. **`completed` 未映射**（I-3=B）：`fact_withheld:reason:completed` 继续；本叶用 `RG-COMPLETED-B` 锁定，未改 UI。
10. **rules-6 变更档未写（建议 M2 写）**：本叶写面不含 `.trae/documents/**`，未自行写入。建议由 M2/主线按 `rules-6` s302 模板补 `.trae/documents/20261117_模块12_INT_run_gate_A_prime.md`；必填章节：问题分析（旧 run fact 压制新 run / 顶层 null 回退 / red 证据缺 env）、修复方案（1C seq 门 + A′ + SOFT-2 回退语义 + I-3 B + SOFT-5 evidence tooling）、实现步骤（file:line 见 §一）、预期效果/验证（§3.2 soft5 run_id 表）、实际结果与残余（§五）、关联文件（§6.1）、测试缺陷登记（SOFT-4 文档口径 / SOFT-5 cmd.json env）。
11. **未跑 live / 通道 B / 人类 Case**：真实 bridge 响应、Cherry 端到端呈现、`/active` terminal 保留时序（S4）均未验证。
12. **独立复核未取得**：本叶未在本会话获得 GN-004 结论文本；按叶纪律不越级宣称闭合，由拉起方/主线安排。

## 六、写面合规

### 6.1 final artifact SHA256（测试后未再改源码）

| 文件 | SHA256 |
|---|---|
| `modules/模块12_集群树可视化/src/domain/runGate.ts` | `B43AD49417D1C49EB55FC5EDC7C9E5AC5837C701F95E204BEEEE4054A2E4CCFF` |
| `modules/模块12_集群树可视化/src/domain/terminalViewFact.ts` | `B0A08030FB918B23F1579C40E289FCA7AEDD35FFC7A67134CF87C63D4EB3DF95` |
| `modules/模块12_集群树可视化/src/domain/index.ts` | `05F398643EA8C7A1CBCD9A27AF27F253CE9093B5A8470061C637496DC35DD9BF` |
| `modules/模块12_集群树可视化/src/domain/__tests__/runGate.test.ts` | `70B4D11E03D118F1347A9264B8E90F1F5E860D8E460D1A8C62256203814AD81F` |
| `cherry-studio-v1.9/src/renderer/src/pages/agents/hooks/useClusterTerminalFacts.ts` | `08F1E73A19143133DE8F801D00377C2073FFBD5BE3AE18DE48B3655BBACD2BDF` |
| `cherry-studio-v1.9/src/renderer/src/pages/agents/hooks/__tests__/useClusterTerminalFacts.gate.test.ts` | `02E98B58715B7803F8F3AB79A8E048EBA4AE94F23C80E3D798FB512860E47A14` |

> **SOFT-5 evidence tooling（非产品）**：`run_m12_vitest.py`（SHA256 `5D7F7234B8BB3E770E7BF690646E937C3677E48B7662B7026BBCC944C002F40B`）/ `run_host_vitest.py`（`09C05046C12AC85D6A7D624380D875DCF842A1253FAF5AB575446EBA239A9BBC`）增加 `record_injected_env()`，在 case 目录写 `injected_env.json` 并向 stdout 打 `PROGRESS injected_env`；`cmd.json` 的 `env` + `env_note` 由该 sidecar 复制补记。**未改测试 oracle / stdout / result**。

**已写**：

- `modules/模块12_集群树可视化/src/domain/runGate.ts`（新）
- `modules/模块12_集群树可视化/src/domain/terminalViewFact.ts`（seq + I-3 B 注释）
- `modules/模块12_集群树可视化/src/domain/index.ts`（导出）
- `modules/模块12_集群树可视化/src/domain/__tests__/runGate.test.ts`（新，17 用例）
- `cherry-studio-v1.9/src/renderer/src/pages/agents/hooks/useClusterTerminalFacts.ts`
- `cherry-studio-v1.9/src/renderer/src/pages/agents/hooks/__tests__/useClusterTerminalFacts.gate.test.ts`（新，13 用例）
- `test_reports/f701a/integration/int_w17_20261116/**`（4 个 wrapper + 证据 + 本报告）

**未写**：`public/**`、`.eureka/**`、`.trae/**`、`current-note.md`、f39 契约（`terminalFacts.ts` / `clusterTerminalFactsStore.ts`）、模块12 `src/index.ts`/`view/**`/其他非 domain、dev / live 配置。
**是否触碰禁止写面：否。** 未启动 dev、未跑 live、未重启共享核/桥。

## 七、复算（F40 唯一入口）

> 以下为**初次复算模板**；SOFT-4/5 修复后的现行 authority run_id/证据路径见 §3.2（soft5）。反事实 red 的 `cmd.json` 现含 `env` + `env_note`，同目录 `injected_env.json` 为 wrapper 运行时写入的第二证据源。

```powershell
# DOMAIN RED（预期 FAIL）
$env:RUN_GATE_IMPL='bad'
python test_reports/_harness/test_entry_adapter.py `
  --script test_reports/f701a/integration/int_w17_20261116/run_m12_vitest.py `
  --script-arg --environment --script-arg node --script-arg --pool --script-arg threads `
  --script-arg -t --script-arg RG-P3 --script-arg src/domain/__tests__/runGate.test.ts `
  --case-id W17-DOMAIN-RED-P3 `
  --evidence-dir test_reports/f701a/integration/int_w17_20261116/evidence/red_domain_p3 `
  --case-timeout-s 120 --whole-timeout-s 120 --step-timeout-s 30 --stall-s 30
Remove-Item Env:RUN_GATE_IMPL

# DOMAIN GREEN
python test_reports/_harness/test_entry_adapter.py `
  --script test_reports/f701a/integration/int_w17_20261116/run_m12_vitest.py `
  --script-arg --environment --script-arg node --script-arg --pool --script-arg threads `
  --script-arg src/domain/__tests__/runGate.test.ts `
  --case-id W17-DOMAIN-GREEN `
  --evidence-dir test_reports/f701a/integration/int_w17_20261116/evidence/green_domain `
  --case-timeout-s 120 --whole-timeout-s 120 --step-timeout-s 30 --stall-s 30

# HOST RED（预期 FAIL；threads + 1536）
$env:V2_GATE_IMPL='bad'
python test_reports/_harness/test_entry_adapter.py `
  --script test_reports/f701a/integration/int_w17_20261116/run_host_vitest.py `
  --script-arg --pool --script-arg threads --script-arg -t --script-arg H17-P3 `
  --script-arg src/renderer/src/pages/agents/hooks/__tests__/useClusterTerminalFacts.gate.test.ts `
  --script-arg --project --script-arg renderer --script-arg --timeout --script-arg 100 `
  --case-id W17-HOST-RED-P3-THREADS `
  --evidence-dir test_reports/f701a/integration/int_w17_20261116/evidence/red_host_p3_threads `
  --case-timeout-s 120 --whole-timeout-s 120 --step-timeout-s 30 --stall-s 30 `
  --rss-limit-mb 1536 --approval-ref "W17-INT-GATE-A-prime-human-approved"
Remove-Item Env:V2_GATE_IMPL

# HOST GREEN
python test_reports/_harness/test_entry_adapter.py `
  --script test_reports/f701a/integration/int_w17_20261116/run_host_vitest.py `
  --script-arg --pool --script-arg threads `
  --script-arg src/renderer/src/pages/agents/hooks/__tests__/useClusterTerminalFacts.gate.test.ts `
  --script-arg --project --script-arg renderer --script-arg --timeout --script-arg 100 `
  --case-id W17-HOST-GREEN `
  --evidence-dir test_reports/f701a/integration/int_w17_20261116/evidence/green_host `
  --case-timeout-s 120 --whole-timeout-s 120 --step-timeout-s 30 --stall-s 30 `
  --rss-limit-mb 1536 --approval-ref "W17-INT-GATE-A-prime-human-approved"

# 类型检查
python test_reports/_harness/test_entry_adapter.py `
  --script test_reports/f701a/integration/int_w17_20261116/run_m12_tsc.py `
  --case-id W17-M12-TSC `
  --evidence-dir test_reports/f701a/integration/int_w17_20261116/evidence/green_m12_tsc `
  --case-timeout-s 120 --whole-timeout-s 120 --step-timeout-s 30 --stall-s 30

python test_reports/_harness/test_entry_adapter.py `
  --script test_reports/f701a/integration/int_w17_20261116/run_host_tsgo.py `
  --script-arg -p --script-arg tsconfig.web.json --script-arg --composite --script-arg false `
  --script-arg --timeout --script-arg 100 --case-id W17-HOST-TSGO-RSS1536 `
  --evidence-dir test_reports/f701a/integration/int_w17_20261116/evidence/green_host_tsgo_rss1536 `
  --case-timeout-s 120 --whole-timeout-s 120 --step-timeout-s 30 --stall-s 30 `
  --rss-limit-mb 1536 --approval-ref "W17-INT-GATE-A-prime-human-approved"
```
