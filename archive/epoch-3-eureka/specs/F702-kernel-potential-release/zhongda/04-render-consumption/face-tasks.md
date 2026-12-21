# 面-D · 渲染消费与集群树面 · face-tasks（执行面，派生）

> **派生**：派生自 F702 v2.2 tasks §一（W3/W4）/§三（[P] 合法性）/§四（台账）。
> **性质**：线性面（D6/D7/D8 为确定性实现 + renderer 测试 → 无测量迭代点；不含微断面台账）。

## 一、面内批次

| 批 | 成员 | [P] | 装置 | 门关系 |
|---|---|---|---|---|
| D-W3 | D6 ∥ D8（RB≤2）；D7 错峰 | P-W3-6 / P-W4（渲染点） | RB | 等 面-B canonical/busy |
| D-W4 | D7（集群树） | P-W4 | RB | 子树契约后 |

## 二、[P] 组与合法性（本面点）

| 组 | 本面成员 | 写面不相交依据 |
|---|---|---|
| P-W3-6 | D6, D8 | renderer-sub ≠ renderer-sentinel（不同的 .ts 文件） |
| P-W4 | D7 | renderer-hooks（useChildSessions/api/routes，异于 sub/sentinel） |

> RB≤2：D6/D8 同起；D7 错峰。三文件写面互异（文件级不相交）。

## 三、三值状态（点级）

| 点 | 点级三值 | 动作态 |
|---|---|---|
| D6 | `未闭合`（通道 A 机制+接线 PASS；通道 B live 真测 PASS；待独立复核/终裁） | `已执行`（A `run-20261126T120259Z` 19/19+4/4；B `live/run-20261126T141152Z__d6_live`） |
| D7 | `未闭合`（通道 A+B PASS；待独立复核/终裁） | `已执行`（A `20261126T092948Z_27980__d7`；B `live/run-20261126T233348Z__d7_live`） |
| D8 | `未闭合`（通道 A+B PASS；U-2=A 口径；待独立复核/终裁） | `已执行`（A `run-20261126T091932Z`；B `live/run-20261126T154853Z__d8_live`） |

## 四、逐次委派台账（actual agent id 由拉起方回填，禁填状态）

| 阶段标签 | [P]组 | subagent_type | 任务包 | 第二落点 | 失败回退 | actual agent id | 状态 |
|---|---|---|---|---|---|---|---|
| D6 | P-W3-6 | general | W4-06 终态消费 | `test_reports/f702/d/d6/**` | legacy 分支 | `ses_de8cd8966ffe2bbMWEV0mDpcLh` | `已完成（通道A+B PASS，待终裁）` |
| D8 | P-W3-6 | general | G13 哨兵 | `test_reports/f702/d/d8/**` | 全表 busy | `ses_de8de836fffeeyWtxJJfy93v88` | `已完成（通道 A+B PASS，待终裁）` |
| D7 | P-W4 | general | W4-11 BFS | `test_reports/f702/d/d7/**` | 256 BFS | `ses_de8dea94cffeeeUTZNJ97LQspX` | `已完成（通道 A+B PASS，待终裁）` |

> 三叶 `task_id` 均由面-D leader（拉起方）从 task 工具返回结果逐字捕获。D7/D8 并行（RB≤2），D6 错峰（RB 独占）。

## 五、微断面台账

> 本面**无测量迭代点**（D6/D7/D8 为确定性实现 + renderer 测试，不走 P5 微断面）。

## 六、三段交接（强制）

- **(1) 工程过程**：派生自 tasks §一/三/四。
- **(2) 交接状态**：`未闭合`（待独立复核/终裁）；三叶均达证据齐（D6 正式 PASS / D7 过程 PASS / D8 实质 PASS）。
- **(3) 最终结果**：批次+[P] 合法性+台账（三 task_id 已回填）+U-1..U-4 落地在案；接续 = 人类终裁 + U-5（D6 wiring jsdom 覆盖范围）+ 主线程 §4.8/§4.16 文本对齐。

## 七、变更区（append-only）

> v0（2026-11-24）：新建面-D（D6/D7/D8 从原面-B 拆出）。
> v1（2026-11-26）：**门后首波执行**。三叶并行（D7+D8 同起 RB 2/2，D6 错峰）。回填 task_id；三值更新为「未闭合（待独立复核 / 闭合 BLOCKED）」。
> - D7 `ses_de8dea94cffeeeUTZNJ97LQspX`：过程 PASS；证据 `test_reports/f702/d/d7/20261126T092948Z_27980__d7/`；无闸门包。
> - D8 `ses_de8de836fffeeyWtxJJfy93v88`：实质 PASS；证据 `test_reports/f702/d/d8/run-20261126T091932Z/`；闸门包 G-1(装置/RSS)/G-2(752B vs ≤374B)/G-3(D3 守卫交他面)。
> - D6 `ses_de8cd8966ffe2bbMWEV0mDpcLh`：D6.1–D6.4 PASS（16/16），D6.5 生产 caller=BLOCKED；证据 `test_reports/f702/d/d6/run-20261126T094014Z/`；闸门包 U-1（接线点 A/B/C/D）。
> - 写权登记缺口：`turnConvergenceSentinel.ts` / `useChildSessions.ts` 未列 `cherry-write-surface.md`；本次人类指令「渲染三文件」构成授权，清单补登记待裁（U-4）。
> v2（2026-11-26）：**人类四项裁决落地**。U-1=A（D6 续接 `ses_de8cd8966ffe2bbMWEV0mDpcLh` 接 `AgentChat.tsx` 收口点，生产 caller 静态命中 `run-20261126T102842Z/caller_scan.json`；正式两跑 `BLOCKED(resource_avail_low)`，avail 5132–5901MB < 6144 门，待资源复跑）；U-2=A（D8 字节按消费层+N 无关判满足，752B 残差）；U-3=A（纯逻辑 jsdom 合法 + 2048 扩展，AGENTS §4.16 正文待主线程落地）；U-4=A（`cherry-write-surface.md` V 组 append-only 补登记）。
> v3（2026-11-26）：D6 正式两跑复跑仍 `BLOCKED(resource_avail_low)`（`run-20261126T103447Z/`：preflight avail 6169 → 运行期 5714 破门 kill，child_rss_max 899.9MB；GREEN 未再发起）。根因 = 面-B 并行占用致环境边界态。**R-D6-1**：开跑前 avail 需 ≥ ~7450MB（6144+vitest≈1300 峰值）方可转正式；当前为跨面资源冲突（§4.15）。D6.5 生产 caller = PASS（静态）。
> v4（2026-11-26）：面-B 资源释放（avail 17190）后 D6 正式两跑 **PASS**。`run-20261126T120259Z/`：GREEN 19/19（unit 16 + wiring 3，D6.1–D6.5 全 PASS）+ RED 4/4（`red_first.json` all_ok）；adapter `case_verdict=PASS` 无 verdict_conflict。残差：jsdom 装置（U-3=A 认可）、GREEN 峰值 1995.5MB、适配器**合计门**（child 1995.5 + adapter 31.8 ≈ **2027.25/2048，余量 ≈20.8MB**，非 child-only 口径的 ~52MB）、wiring 直驱导出（挂载级由既有 `AgentChat.test.tsx` 守护）、`f702_d6` recipe 未登记（`mdlt-gate off`，channel A 机械化测试）。三叶现均达「待独立复核/终裁」。
> v5（2026-11-26）：GN-004 最终观察（CAUTION-PASS，无硬阻断/无 SOFT_BLOCK）意见收尾——上提 D7/D8 叶残差、更正余量口径、同步三段交接。**新增应人裁点 U-5**：U-3=A「纯逻辑（无 React/DOM）」是否覆盖 D6 wiring（import `AgentChat`、mock 重型 UI、不挂载）——见 face-checklist §八。
> v6（2026-11-26）：**D6 通道 B（MDLT live 真测）PASS**——起全新干净隔离 dev-30（offset 30；vite 5203/cdp 9363/api 23363），注册 `f702_d6` v1.0.0 recipe+manifest（人类授权），经真实 renderer + 真实子会话 `ses_plc4fx…` 验证：核 canonical terminal 25 字段 → renderer 状态机进 `succeeded`（非 settling）、runId 门 `rejected_old_run`、12/14 漂移 fail-closed、`fastTerminal=4`；证据 `test_reports/f702/d/d6/live/run-20261126T141152Z__d6_live/`。**INCIDENT**：收尾窗口共享核 prokaryon@23336 DOWN（根因既有缺陷 `cold/service.py:415 _error_backoff` OverflowError → crash-loop → guardian 死）；人类裁 A → 已最小修复（cap exponent 30，红先证 before OverflowError / after 5000.0）+ 按 §4.15 受控重启 prokaryon@23336，`healthz=200/fresh`、桥 `kernelChannel=up`；恢复记录 `test_reports/f702/d/d6/live/incident_recovery/RECOVERY.md`。dev-30 自身已清理（端口 ALL FREE），共享桥/HSG 未动。
> v7（2026-11-26）：**追加任务：分别委派中层修好（人类授权越面修）**——① 核冷面修复组：`COLD_TERMINAL_DUPLICATE` 根治（consumer 批末游标 + store 幂等/异结局 skipped_terminal_conflict），红先证+回归 22 passed，共享核重启后错误环=0；② 文档口径组：AGENTS §4.8/§4.16 对齐 U-3=A/U-5=A + 主 checklist D8 交叉引用 + pid 口径；③ D7 补齐组：通道 B live PASS（真实深树 depth2、深度不截断/自动续采/增量不重扫）+ tests_passed=44/approval_ref；④ D8 补齐组：通道 B live PASS（定向 directed=1/fullTable=0、无假终态、真实回合）+ case_result 机器可判/approval_ref=U-3=A；⑤ 共享核 provider 恢复（真实 /prompt "OK"）+ pid 漂移 `EUREKA_KERNEL_WRITE_LAG_MS_MAX` 缓解（深修待 §4.11 裁）。三叶 A+B 双通道齐。
