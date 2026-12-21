# Cherry 分支组级收口包（anyaforger-full-wiring）

> 角色：Cherry 分支 group lead（中层，C1/U1a/U1b 三叶）；日期：2026-12-15。
> 四锚已读：`.eureka/.anchors/specs/anyaforger-full-wiring/{spec,topology,tasks,checklist,note}.md`（原文）。
> 强制召回：已加载 `G0-zero-mask-meta-discipline-ritual`（Zero / lelouch）；三叶委派 prompt 均逐字携带召回块并已显式加载。
> 声明：本包是**组级收口**，不宣称全局闭合；组三值 = **未闭合**（正式通道 A 适配器复跑 / 通道 B 隔离活测 / 独立复核 V1 / 人类活测停点未发生）。

## 一、子叶 task_id 台账（主线程捕获后回填）

| 叶 | 角色 | subagent_type | 实际 task_id | 写面 | 三值 |
|---|---|---|---|---|---|
| C1 | Cherry 主进程状态机/watchdog/reconcile/task truth/channels/BridgeProcessManager | general | `ses_d863c4629ffe01GmNYBPzImWnu` | cherry main 3 生产文件（BridgeProcessManager 只处置未改）+ 2 既有测试改 + 2 新测试 + 变更档 + `cherry/C1/**` | 已闭合（叶级） |
| U1a | cherry renderer 7 文件 + `blackbox/index.ts` 词汇/观察对齐 | general | `ses_d863be6bfffeZr1HHvMC03En6p` | cherry renderer 7 + `blackbox/index.ts` + 1 既有测试改 + 4 新测试 + 变更档 + `cherry/U1a/**` | 已闭合（叶级） |
| U1b | 模块12 3 文件 + 模块10 4 文件 | general | `ses_d863b8b03ffe4KxLjgvWOlD8xH` | 模块12/10 生产 7 文件 + 既有测试改 5 + 新测试 4 + 2 变更档 + `cherry/U1b/**` | 已闭合（叶级；domain ack 残差登记） |

三叶 `task_id` 均来自 `task` 工具返回（非自述）。台账第二落点：`test_reports/anyaforger_full_wiring/TASK_LEDGER.md`（已追加）。

## 二、逐点三值 / 证据路径

| 点 | 覆盖判据 | 三值（叶级） | 主证据 | lead 抽查 |
|---|---|---|---|---|
| **C1** | FC4 / FC6 / FC8 | 已闭合 | `cherry/C1/tests_BG3_BG4.log`（8 文件 92 passed）、`red_before_green/RED_new_and_updated.log`（4 文件 21 failed / 19 passed）→ `GREEN_post_impl.log`（40 passed）、`tests_adjacent_1.log`/`tests_adjacent_2.log`、`tsc_node_post.log`、`disposition_table.md`、`existing_failures_baseline.md`、`hashes_after.json`、`changes.diff` | 实读日志摘要 + 独立复跑 2 文件（`canonicalAxes.test.ts` + `phase0WatchdogReclaim.test.ts`）**31 passed**（`lead_spotcheck.json`）；当前 sha256 与 `hashes_after.json` 逐文件一致 |
| **U1a** | FC4 / FC7 / FC8 | 已闭合 | `cherry/U1a/logs/GREEN_*.log`（5 文件 14+16+7+4+25 passed）、`red_before_green/RED_*.log`（全红）、`logs/REG_*.log` 13 文件、`logs/TSC_web.log` / `TSC_node.log`、`mapping.md`、`after_hashes.json`、`changes.diff` | 实读日志摘要 + 独立复跑 2 文件（`useSessionStatusView.canonicalAxes.test.ts` + `subagentState.canonicalAxes.test.ts`）**30 passed**；当前 sha256 与 `after_hashes.json` 逐文件一致 |
| **U1b** | FC4 / FC7 / FC8 | 已闭合 | `cherry/U1b/EVIDENCE_SUMMARY.md`、`logs/green_m12_vitest.log`（42 passed）/ `green_m10_vitest.log`（92 passed）、`logs/red_m12_vitest.log`（22 failed）/ `red_m10_vitest.log`（15 failed）、`logs/final_m12_vitest.log`（644 passed / 2 改前基线失败）、`logs/final_m10_vitest.log`（39 files 453 passed）、`logs/final_m12_tsc.log` / `final_m10_tsc.log`（PASS）、`MAPPING.md`、`hashes_compare.md`、`module12_domain_owner_ack.md` | 实读日志摘要 + 独立复跑 4 文件（模块12 2 + 模块10 2）**19+11 passed**；当前 sha256 与 `hashes_compare.md` 逐文件一致 |

## 三、组级契约 / 接口对齐摘要（只读消费，未改契约）

- 消费契约（P0/Geass 已落盘，版本 pin）：`public/schema/terminal/session_state_view.schema.json` **1.4.0**（optional `axes`：canonical `lifecycle/liveness/suspend_kind/transport` + `terminal_resumable` 三态 + A 轴/观测字段；顶层 6 可轴键 1.3.0 兼容）；`public/schema/session/session_lifecycle.schema.json` **2.0.0**（`terminal_resumable` 仅 interrupted 可 true|false，其余 null）；`public/schema/module17/state_envelope.schema.json` **1.0.0**。
- canonical 语义在本分支三叶的落地：
  1. `interrupted(resumable=true)` = 可续中断等待自动续跑（**不** fail / **不** `failCloseWithAbort`）；`resumable=false` = 用户显式 stop 永久不可续；`resumable=null` = legacy/不可判定（不臆测 true/false，等待/升级）。
  2. `failed` 才 fail-close；`stalled`/`busy`/`unreachable`/awaiting-human 只升级/等待；awaiting-human 保留 `suspend_kind=question` + relay 双证据。
  3. `lease_expired` 仅 fencing（不是独立死亡证据）；`reclaimed` 旧路径对齐核 v2 回收 = `interrupted(resumable=true)`；`lease_expired` 不再触发三条 abort。
  4. `parseKernelSessionStateData` / `settleTaskChildFromKernelState` 归一 canonical 四轴/`axes` 优先（顶层 6 键兼容，缺失不臆造）；`mapMadokaStatus`/registry 区分可续中断与永久 cancelled；`ChildSessionCoordinator` 完成判定不把可续中断当最终完成。
  5. `BridgeProcessManager`：packaged 形态保持子进程 exit/error-only（无 health-miss 杀）对齐；新增对齐测试 + 残余登记（不扩写非必要）。
  6. renderer/模块12：消费 canonical 轴展示 suspended/stalled/等待人类/可续三态；模块12 `NodeLifecycle` 粒度只到 lifecycle（不臆造 liveness），`unknown` 不压扁；legacy `SessionLifecycle` suspended/abnormal 清理为兼容投影/边界声明。
  7. 黑盒（模块10 + `blackbox/index.ts`）：仅观察/非关键路径、词汇对齐与边界声明，**不判死/不写终态/不构成死亡证据源**。
- 写面补登：`cherry-write-surface.md` 追加 **BG-4** 行（逐文件列名全部新增/更新测试；当前 surface sha256 `734d9121d68d2867cea0439c95f1d8aec21bc290d617b3e580a930ec5fe31c6f`）。

## 四、红先证两跑与回归（摘要）

| 叶 | RED（旧实现 + 新/改判据） | GREEN（实现后） | 回归 / tsc |
|---|---|---|---|
| C1 | `red_before_green/RED_new_and_updated.log`：4 files / 21 failed, 19 passed | `GREEN_post_impl.log`：4 files / 40 passed；BG-3+BG-4 8 文件 92 passed | 相邻回归 `tests_adjacent_1/2.log` 8+9 文件 99+62 passed；全量 `EurekaAgentService.*` 88 文件 750 passed / 6 failed（均为既有无关基线，`existing_failures_baseline.md`）；`tsc_node_post.log`：18 条既有错误，C1 改动/新增文件 0 新增 |
| U1a | `red_before_green/RED_*.log`：5 文件全 failed（14/12+4/6+1/4/4+21 分布） | `logs/GREEN_*.log`：5 文件 14/16/7/4/25 passed | `logs/REG_*.log` 13 文件 rc=0；`TSC_web.log` 20 条既有错误（改动/新测试 0 命中）；`TSC_node.log` 为并行中途快照（含 C1 正在编辑噪声），C1 收尾 `tsc_node_post.log` 已复跑无新增 |
| U1b | 模块12 `red_m12_vitest.log` 4 files / 22 failed / 20 passed；模块10 `red_m10_vitest.log` 5 files / 15 failed / 77 passed | 模块12 `green_m12_vitest.log` 42 passed；模块10 `green_m10_vitest.log` 92 passed | 模块12 全量 644 passed / 2 改前既有失败（`terminalViewFact.test` E1、`isNodeEdgeIncremental.test.tsx` RF-R8）；模块10 全量 39 files / 453 passed；两模块 tsc PASS |

**lead 独立抽查**（2026-12-15，Python subprocess 调 node.exe，无窗，隔离、未触活栈）：`lead_spotcheck.json` — C1 31 passed / U1a 30 passed / U1b module12 19 passed / U1b module10 11 passed，全部 rc=0。

## 五、写面清单与 hash 前后（逐文件，实际改动核对）

> 全部实际改动均在 BG-1/BG-3/BG-4 与四锚授权写面内；无未列名 cherry 文件、无 `public/**`、无 `modules/模块0`/`模块i`/`模块17`、无 `.eureka/**`、无 `current-note.md`、无 A 组 token 文件。

### C1（task `ses_d863c4629ffe01GmNYBPzImWnu`）
| 文件 | 前 sha256 | 后 sha256 |
|---|---|---|
| `cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts` | `626d09b9790df1fc7b8b5fe09867ebfea57ed189cfdbc6697dc4c515b5a4536d` | `62628866db00cd1585a3b55fba0f4f4dcd2b1592147ed39b239720a49db9cdfe` |
| `cherry-studio-v1.9/src/main/services/agents/services/channels/ChildSessionCoordinator.ts` | `26e4e624ff5d2525bd2c46f8e97bd873468c41d437e9c3e14ea3a56b195642a4` | `fc0103764efa7f34a70ea0f700a75086df766e25099d9192c6446a25b9efa10b` |
| `cherry-studio-v1.9/src/main/services/agents/services/channels/subagentState.ts` | `aaba7cae2f0b512a3a4f6eab0552f663ab392ab3f2b6e050d3c160c7c6bb661d` | `7fe6c2329e7281e6315e74a9c47187f06d722b5337ff7ba8119ba1cf6f39eebf` |
| `cherry-studio-v1.9/src/main/services/BridgeProcessManager.ts`（只处置/对齐登记，文件未改） | `82681a85593fd17887d0f71a4abc0803574e035ecdd6ecf8b858a4549476308d` | `82681a85593fd17887d0f71a4abc0803574e035ecdd6ecf8b858a4549476308d` |
| `.../__tests__/EurekaAgentService.m17StalledNoDeath.test.ts`（改） | `5d56a55452f39ce5e11e1b4c946a8fac60a67d241b35f88a2deca802286cf25f` | `d7a4f7cb42980fed67fb52f5ee7c4d62acee0df6a2f4fe8899357e18fb7fbd2f` |
| `.../__tests__/EurekaAgentService.phase0WatchdogReclaim.test.ts`（改） | `affeb059096188b375bc6687100369a64ade87fdb409cb4bd9431dff7a20862b` | `3057ce05f611a1259a9e93902669cc74b121ce422b8f425ca0c453c3ebb0e644` |
| `.../__tests__/EurekaAgentService.canonicalAxes.test.ts`（新） | — | `4986c3f99119f042f9810e7a06d4a3037ec5af1480d6eede70ace23a9300894b` |
| `cherry-studio-v1.9/src/main/services/__tests__/BridgeProcessManager.alignment.test.ts`（新） | — | `7b67a5006f9162262a254102bbc46a9f6674aebf84f3d7cd4b6d1a3a04cba784` |
| `.trae/documents/20261215_模块0_Cherry主进程canonical状态对齐.md`（新） | — | `6d820a394ee03d08f9d0c713d3696397a2f9cf8ada993e2a327e35d6476c0ccd` |

### U1a（task `ses_d863be6bfffeZr1HHvMC03En6p`）
| 文件 | 前 sha256 | 后 sha256 |
|---|---|---|
| `cherry-studio-v1.9/src/renderer/src/pages/agents/hooks/useSessionStatusView.ts` | `db9eab735ec0b23209f0ae82358ada7057a9679d5469662b525034144c6bce7a` | `5733a50cc0278c25369ece8e43c80fbd52358d3c12deac4344a33b761662d8e5` |
| `cherry-studio-v1.9/src/renderer/src/pages/agents/components/AgentSessionMessages.tsx` | `cab5d3aafe778311cacdbddd09718c06a41b3515bc88c7f4206903dc75381155` | `887938705d4ed117c1e34273e2a53b62ac91b32b97687cbec8d191f0c95fc346` |
| `cherry-studio-v1.9/src/renderer/src/services/subagent/subagentState.ts` | `7ad6495e4b4ae7cbf1bf186336e87018823b057cb9d8c99ea8fa579c3f58daa3` | `41217b85181a0a116bd1dfdd18034d26f755b91abe206298a167c52e70ec4c34` |
| `cherry-studio-v1.9/src/renderer/src/services/subagent/terminalFacts.ts` | `088219fb57d630b308394363da76f7d70e01d8c7ecf2e666021f6f729ab791f3` | `540adcc08580ef1f440a8a6a3adb12427aa0491804fa75337817202b376d6e76` |
| `cherry-studio-v1.9/src/renderer/src/services/messageStreaming/callbacks/subagentCallbacks.ts` | `6e190fae82df01c7aaffcde76792df1eb35c46f0c8ea3b615d915f904a1ee07e` | `d3fb07d33ede7844e0d722c49ca44a14c6135f136ad69fc59df82b85ed9ca654` |
| `cherry-studio-v1.9/src/renderer/src/hooks/agents/useRunningDelegatedSessions.ts` | `0154813e42af359d8fa35ec53d0dd2ffc9c599f0da0f57dd09e18d3a5cb780de` | `9a1169b0d7adc3b64af0fe18bdc7fe8caefdbcd99c2a7758406cafd3f4989735` |
| `cherry-studio-v1.9/src/renderer/src/hooks/agents/useSubagentRunning.ts` | `54da54a831df584413090121073ee1ab3ec8d753c206a9b5d94efd6b5734f05d` | `e5ac93a40e25a42462fe544ae4352c515d2b2f031e6037316fe16d54f300a9a8` |
| `cherry-studio-v1.9/src/main/services/blackbox/index.ts` | `21134d9b8b35a1604e5cc44dcca7fd19a6308a712830fd2812349b0266a0956c` | `daac55f6948cd5df7d1fe703ea82ee2f398862f31ce1fc9dc635261c185277d8` |
| `.../hooks/__tests__/useSessionStatusView.anyaforger.test.ts`（改） | `63cac485596dadcc3d7ff6736086fe9a439ffafc0bc180ca24ff15f448e5e38b` | `d9fe517f1dbe32066ac8e81938b367a90ad7d0afc3100da13e05817264b0933f` |
| `.../hooks/__tests__/useSessionStatusView.canonicalAxes.test.ts`（新） | — | `0fd03ee664a60e2692266146d1c34ec81a6a073897d11eb8d440b23616102f66` |
| `.../services/subagent/__tests__/subagentState.canonicalAxes.test.ts`（新） | — | `954b840c1e992c65be257c15d5ad6420513bc58d69fdd88faf4e2ce759e88a5d` |
| `.../services/messageStreaming/callbacks/__tests__/subagentCallbacks.canonicalAxes.test.ts`（新） | — | `ef3962ab40c541d938514e6686f542a70091acd23ccb90963b321d5ec6091591` |
| `cherry-studio-v1.9/src/main/services/blackbox/__tests__/lexiconAlignment.test.ts`（新） | — | `851680ef1a4b4510e15b4b47fc99f9dd6ffab37ee96dbdfad118be663ea6e20a` |
| `.trae/documents/20261215_模块8_Cherry渲染canonical状态对齐.md`（新） | — | `ab6a2e80a4d6ed41f26675a80cea41b6a8a43a1e3540ec7211c20cb0a0ca31ff` |

### U1b（task `ses_d863b8b03ffe4KxLjgvWOlD8xH`）
| 文件 | 前 sha256 | 后 sha256 |
|---|---|---|
| `modules/模块12_集群树可视化/src/domain/sessionStatusView.ts` | `6209d7035e49731e9908fe7e81a94853ed0f2737136d62ef7c8b7a79588a7925` | `8bb3b7c7dbf3e67b1d8cce2299f77c8d1dbb30224eccd5c889b1b3a6e994e362` |
| `modules/模块12_集群树可视化/src/view/SessionStatusStrip.tsx` | `fe7f7c96bb8b9a01faa0c86840d4034b3a5938aef9f98fdff45e6dbcacb45113` | `bac0ad71b4b4d78ab21d826fd111c6c845a8450645a5d21e17d65690be21c6b7` |
| `modules/模块12_集群树可视化/src/view/ClusterTreeCardModel.ts` | `8ca2bf8d2575e2202f38a1f1fd808561ee931ee7a2c7aa3a80425b12dc8fbefd` | `119458a62c04dc4206b9a8b378bdb403e095328371860015f9cb30cb24874fa3` |
| `modules/模块10_黑盒真相感知/src/ui/panelModel.ts` | `a52e684885ba084fdbbece751beead20f0d512a14bfe246dbc36fdcc4425d264` | `df35572c68f1b7764dbc99e0f76011f1649b75cc64f3d3b8b69c9e888e2ae922` |
| `modules/模块10_黑盒真相感知/src/collector/orchestrator.ts` | `2494fee3c256a1473bd562251c9593f6c8494a071c4ee7cc57911ea7a3e784e3` | `9be0535783e58cad63c1788fe9a75c6deae4b758f3ef9ad867868f76dc3a8681` |
| `modules/模块10_黑盒真相感知/src/collector/types.ts` | `c32b5e43aa59b4f432938a69c0241d17dd2c128b8083546bd036666d9a72dc17` | `6e4b95b9e82ccf82be2a4c5249b7bfce7af47a6422cf0a44c19b377a19aea8c0` |
| `modules/模块10_黑盒真相感知/src/shared/types.ts` | `cdca3f45fbf83754932539db5cc1c2fad35a6c11ffc9e64bab795b077b7b17f5` | `113bbcb834bd93ae4cf5c0b43eb6217e53f538577a32477029430293a8683ff3` |
| `modules/模块12_集群树可视化/src/__tests__/sessionStatusView.canonicalAxes.test.ts`（新） | — | `1ed1d6566a2af0a6fc77da028a6e626a87e94837abddaa4c55ead74159de49d4` |
| `modules/模块12_集群树可视化/src/__tests__/clusterTreeCardModel.canonicalAxes.test.ts`（新） | — | `0df331f3ddd57bafed299c3ac79f1f88af3fd0f06558c6193d9b2924a18e8a2e` |
| `modules/模块12_集群树可视化/src/__tests__/sessionStatusView.axes.test.ts`（改） | `684ec06c05453d1ba432225d9f839eeee3635a5938a3d3e0b0ad3db837c14a4c` | `a6ef9f08c37321a4bcd5e90b31b1fe3bdad312455b5a82e0e0f08aa1db28cd85` |
| `modules/模块12_集群树可视化/src/__tests__/clusterTreeCardModel.kernelLifecycle.test.ts`（改） | `2091f9b29f615af84b9eb62da5499ab16c7e49d0521728604138313a1ade3c7a` | `19e02914101cdfd9b4d90edc04aecfa06ee3dd65331fd16e38ce94781fea510f` |
| `modules/模块10_黑盒真相感知/src/collector/__tests__/canonicalAxesAlignment.test.ts`（新） | — | `7aaae1cb085e78dc7d98e1f38330b742ad9165d8a91f2c283623e970a16a9340` |
| `modules/模块10_黑盒真相感知/src/ui/__tests__/panelModel.canonicalAxes.test.ts`（新） | — | `865cb9ecb5b98d08ed01fb1204ee1d8d0a02d891ac9d66d941a12bc0e85f4cfd` |
| `modules/模块10_黑盒真相感知/src/ui/__tests__/panelModel.test.ts`（改） | `f9768c8306ae9a62718e98cf17425e5b66ac2023c6efbea04e01c6f2808e2db2` | `1d25882ff95d1c3d997963450c2ca3045b93c95c4afe16e6b2d85b3806f4fc1e` |
| `modules/模块10_黑盒真相感知/src/shared/__tests__/states.test.ts`（改） | `5bf54cae410b94c9fc5e331531c251c2ee6222ce9c7a057fabc1f9e1588bc917` | `6cbf9b4a0a76fc0e6beb372c02aea7bf88e0d530f437b332dd52c682c9cda321` |
| `modules/模块10_黑盒真相感知/src/collector/__tests__/collector.test.ts`（改） | `e968b0e8711a66dd345810a51477e70d4d8454d579c192bfc1f556832708be5b` | `2ec6ea015dd0d77edbb451a5d58e2070257a97a930692786de3b2bf568829bc3` |
| `.trae/documents/20261215_模块12_canonical状态消费对齐.md`（新） | — | `8a864e5bfca0650caa5eb3a6671c2af0b9f3e59e630fa87c50a90ba76113a3a1` |
| `.trae/documents/20261215_模块10_黑盒canonical词汇对齐.md`（新） | — | `af84b0c653e4338a1ce2c2ce4fae8d271d455238511cecccf450dd9010d62548` |

### 组级授权面
| 文件 | 变更 |
|---|---|
| `.trae/specs/s5-finalization/cherry-write-surface.md` | 追加 BG-4 行（逐文件新/改测试名单，无通配）；当前 sha256 `734d9121d68d2867cea0439c95f1d8aec21bc290d617b3e580a930ec5fe31c6f` |
| `test_reports/anyaforger_full_wiring/cherry/GROUP_PACK.md`（本文件） | 组级收口 |
| `test_reports/anyaforger_full_wiring/cherry/lead_spotcheck.json` | lead 独立抽查 |
| `test_reports/anyaforger_full_wiring/TASK_LEDGER.md` | 追加三叶 task_id 行 |

## 六、残差 / 未闭合项（显式）

1. **正式取证链未走**：三叶均为隔离 vitest/tsc；**通道 A 正式复跑经 `test_entry_adapter.py`、通道 B 隔离活测、独立复核（V1）未执行** → 归 V1；组级不宣称全局闭合。
2. **模块12 `src/domain/**`（f27 独占）owner ack 未取得**：见 `cherry/U1b/module12_domain_owner_ack.md`（无 ack/令牌产物、f27 当日无并发写入）；已按 topology §三 U1 / BG-4 现有授权仅改 `sessionStatusView.ts` 指明区段推进；**建议主线程/f27 补取 ack**。
3. **既有基线失败（非本分支新增，逐项登记）**：
   - cherry 全量 `EurekaAgentService.*`：6 既有无关失败（`cherry/C1/existing_failures_baseline.md`）；`tsc_node_post.log` 18 条既有错误（C1 改动/新增 0 新增）；U1a `TSC_web.log` 20 条既有错误（U1a 改动/新测试 0 命中）。
   - 模块12：2 既有失败（`terminalViewFact.test.ts` E1、`isNodeEdgeIncremental.test.tsx` RF-R8）；模块10：0。
4. **C1 语义残差**：pre-1.3 全 legacy 帧保留旧映射（`wp4`/`taskTruthKernelState`/`delegationRunResume` 兼容依赖，已登记）；`BridgeProcessManager` 保持 exit/error-only（无 health 观测/预算耗尽 fail-loud、packaged 真机活测未做，已用对齐测试+处置表登记）；renderer `mapMadokaStatus` 双镜像可选参数（U1a 已对齐，主进程保持单参字面表不变）。
5. **U1a/U1b 残差**：renderer-browser 组件套件/通道 B 未跑（未启 GUI/未触活栈）；未重建 `out/`；模块12 legacy `SessionLifecycle` 类型本体在模块12（U1b 已做兼容投影/边界声明）；U1b 仅做词汇/映射/注释对齐，未改黑盒探针/契约行为。
6. **活测停点**：未重启/触碰活 Cherry/活栈/共享核桥；人类活测（重启后 canal B/GUI 签收）未发生，保持停点 ③。
7. **变更档收尾**：四份变更档（模块0/模块8/模块12/模块10）均先写后改码、四章齐、`status=已完成`、含最终结果/经验/未闭合项，已核对存在与 hash。

## 七、组级验收结论

- C1 / U1a / U1b 三叶**写面互斥且实际改动全在授权表内**；逐文件 hash 前后与叶证据一致；lead 独立复跑抽查 4 组 12 测试文件全绿（`lead_spotcheck.json`）。
- 组三值：**未闭合**（叶级已闭合；V1 正式适配器/独立复核/通道 B/人类活测待完成）。
- 返修入口：若 V1 发现缺陷，按叶写面回退对应叶文件集合（见第五节 hash 清单 + `changes.diff`/快照），不污染其它已闭合叶。
