# R16.5 · Q2 因果链与三臂状态

> 角色：R16.5 **N5 叶**（交付/分析叶）。只消费 N4/N3/N2 既有证据；缺失一律 `null + reason`，**不补造、不把缺项写成 0**。
> 数据源：逐案 `arms/<pool>/cases/cNN/case.json`（`c3.counts` / `c3_selfcheck` / `instrument`）、`runs/n4/analysis/n4_analysis.json`、`feasibility/C1_C2_C4.md`、`feasibility/arms_definition.json`、`arms/C4/{aggregate.json,C4_RESULT.md,replay/r13_5_replay_cases.json}`、`_harness/redfirst_c4.json`。
> **归因结论只能是 `undecidable`**（指导书 §3.1 六条未满足，见 §4）。

---

## 0. 结论先行

1. **三臂配对差值不存在**：C0 只有单臂（clean 21 + storm 22），C1/C2 未运行；C4 已跑（n=9）但**非 paired**（双源 + `terminal_channel=off`）。指导书 §3.1 的"同栈 paired"与"目标段下降"两条**仍无数据**。
2. **C1 = `UNDECIDABLE(needs_main_process_write)`**：guidance 语义的 canonical run-scoped terminal 与 E3 idle-side fresh read **没有既有 env 门**，新增/加门必须改主进程（禁写）。
3. **C2 = `UNDECIDABLE(needs_unauthorized_write)`**：app root 的无条件终态订阅点在 `R/hooks/agents/useSubagentRunning.ts:95/97` 与 `R/pages/agents/AgentChat.tsx:289`，两者均未列名；`subagentState.ts` 新增 per-node store 超出已列区段。
4. **C4 = `measured`（n=9 attempt/valid=9）**：把 R13.5b 的 child `session.terminal`（`truth.db`，45 terminal = 21 completed + 24 interrupted）与 child `status:idle`（`frame_delta.log`）配成单序列，在**渲染层消费边界**（`window.dispatchEvent(new CustomEvent('eureka:cluster-terminal'))` → `useClusterTerminalFacts.ts:532-626`）重放；`D_DOM_MO` p50 **218.9**（p95 317.5；min 195.9 / max 318.5）、`D_DOM_paint` p50 **226.3**、`D_commit` p50 125.8。红先证 RED 5 / GREEN 6 `all_ok=true`；9/9 器械自检 PASS；cleanup PASS。**限定**：非 paired、`terminal_channel=off`、P2 idle 不可达（`ingestKernelEvent` 为模块内 singleton，CDP 不可达 → `injected=false`，不伪造）、`t_first_feedback_visible=null(no_click_in_replay)`、`commit_seq=null(D-T2)`。**候选级判读**：`218.9 > 60` 且 ≈ C0 clean 197.1（+21.8ms）⇒ **终态事件词汇不解释 D_DOM**；余下嫌疑 = renderer/build/label/measurement。
5. **可观测链事实（非因果）**：每个 valid 样本 `truth_terminal = 1`、`notify = 5`（3 cluster + 2 session）、DOM 终态翻转 = 1、`layout_hash=e0d1c181`、`label_count=1`、`node_count=2`；`commit_seq`/`runId`/`terminalId`/root/subtree commit 均为 `null + reason`。
6. 因此：**95 ms 的因果门既没有开启、也没有关闭**——本轮数据不足以区分终态扇出 / build-label-observer / 测量构造。禁止把 CAUSAL 写成 `fanout` / `build` / `measurement`。

---

## 1. 三臂状态表

| 臂 | 状态 | 门禁事实（file:line / 证据） | 所需人类裁决 | 生产数据 |
|---|---|---|---|---|
| **C0**（当前 R15.5g A+B+C，零改动） | **已测** | 无写面；`arms/clean`、`arms/storm` | — | clean n=21 / storm n=22（`R16_5_BASELINE.*`） |
| **C1**（canonical run-scoped terminal + 停止确认 fresh read，test-only） | **`UNDECIDABLE(needs_main_process_write)`** | f39 run 级 record 构建无 env 门：`EurekaAgentService.ts:6893-7115` / `:7124` / `:7194`；E3 idle-side fresh read 无门：`:4695-4698`；主进程仅见 `EUREKA_TERMINAL_FRAME`（`:6324`）。主进程 = 禁写（spec §5 / guidance §7） | **H-1**（消融代理 A/B/C）；若用 `EUREKA_TERMINAL_FRAME=off` 还须 **H-4** | 无（未运行） |
| **C2**（root 不订阅终态 / per-node selector / 只提交子树 / 重复通知合并，test-only） | **`UNDECIDABLE(needs_unauthorized_write)`** | root 级无条件订阅：`R/hooks/agents/useSubagentRunning.ts:95`、`:97`；`R/pages/agents/AgentChat.tsx:289`；registry 全局 listeners：`subagentState.ts:556-558`、`:623-633`；`driveTo` 多步 apply：`:674-682`。上述文件未列名（`cherry-write-surface.md`） | **H-2**（逐文件授权 + default-OFF + 单行回滚） | 无（未运行） |
| **C3**（测量层，不是臂） | 已随 C0 同采 | `D_DOM_MO` / `D_DOM_paint` / `t_first_feedback_visible` 三度量 + longtask/notify/layout；红先证 `_harness/redfirst.json`（`ok=true`，C3 9 项 `all_ok=true`） | 器械偏差是否接受 → **H-5** | 43 个 valid 样本 |
| **C4**（R13.5 terminal/idle 序列 replay 进当前栈） | **`measured`（n=9，非 paired）** | `arms/C4/**`（`C4_RESULT.md` / `aggregate.json` / `replay/r13_5_replay_cases.json`）；注入点 = `eureka:cluster-terminal` → `useClusterTerminalFacts.ts:532-626`；`D_DOM_MO` p50 218.9；`D_DOM_paint` p50 226.3；红先证 5R/6G `all_ok`；9/9 自检 PASS | **H-3**（双源 + 边界重放已执行，待人类追认） | 事件词汇**被排除**（>60 且 ≈C0）；余下 build/label/render boundary 未分离 |
| **C5**（旧栈快照） | **不做** | 人类 G4：C5 可省（B-old 已更慢） | — | 无 |

> C1 的"消融代理"（`env_arms.C1_ablation_proxy`）**不是 guidance C1 语义**，且 `EUREKA_TERMINAL_FRAME=off` 可能使 `D_DOM` 不可观测 / 不变量失败——该臂失败只能 `BLOCKED/UNDECIDABLE`，**不得报绿**（H-4）。

---

## 2. 逐样本终态链表

### 2.1 列定义与 null 代码

链路：`kernel terminal → bridge projection → main mirror → renderer store → notify → render_start → render_end → commit → DOM → paint`。

本表能填的只有：`childSessionId(kernel)`、`notify(total/cluster/session)`、`terminal ingress(truth/bridge/total)`、`layout_hash`、`label_count/node_count`、`longtask(n/max_ms)`、DOM 翻转次数（见 §3）。

**null 代码**：

| 代码 | 含义 |
|---|---|
| `N` | `notify_count=null`，`c3_feedback_observer_not_armed`（无效样本 / 未 arm） |
| `T` | ingress 缺项：`truth_terminal` 为 0 表示本样本未落核终态事实（早退/BLOCKED/TIMEOUT），`bridge_terminal` 是窗口内该实例观察到的桥侧终态帧数（含其他会话），**不是本样本终端数** |
| `N1` | `runId=null`，`no_runId_source_for_prokaryon_truth_db` |
| `N2` | `terminalId=null`，`no_terminalId_source_for_prokaryon_truth_db` |
| `D-T2` | `commit_seq=null`，`f02seq_not_captured__eureka_f02r9b_seq_not_honored_in_renderer` |
| `N3` | `root_commit_count` / `subtree_commit_count=null`，`no_product_root/subtree_commit_instrumentation_R16_5` |
| `NF` | 该样本无布局 / 长任务数据（invalid：`layout_missing` / `dom_nodes_missing`） |
| `NS` | `childSessionId=null`，`missing_child_session_id` |

### 2.2 clean（35 样本）

| case | valid | childSessionId(kernel) | notify(t/c/s) | ingress(truth/bridge/total) | runId | terminalId | commit_seq | root_commit | subtree_commit | layout_hash | label/node | longtask(n/max) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| c01 | Y | ses_b3y5o4y5c4mwy54cjl7gmxqs | 5/3/2 | 1/9/10 | null[N1] | null[N2] | null[D-T2] | null[N3] | null[N3] | e0d1c181 | 1/2 | 22/640 |
| c02 | Y | ses_lnkgptz2txk4qkxstriz6vqm | 5/3/2 | 1/8/9 | null[N1] | null[N2] | null[D-T2] | null[N3] | null[N3] | e0d1c181 | 1/2 | 15/540 |
| c03 | Y | ses_6gq5pnjo7lrullj2cxriyhiw | 5/3/2 | 1/116/117 | null[N1] | null[N2] | null[D-T2] | null[N3] | null[N3] | e0d1c181 | 1/2 | 19/661 |
| c04 | Y | ses_mxxorexqy4mrrvl5b2f555lf | 5/3/2 | 1/152/153 | null[N1] | null[N2] | null[D-T2] | null[N3] | null[N3] | e0d1c181 | 1/2 | 18/622 |
| c05 | Y | ses_m5qs54jz2riusx2tx76yw6g6 | 5/3/2 | 1/234/235 | null[N1] | null[N2] | null[D-T2] | null[N3] | null[N3] | e0d1c181 | 1/2 | 15/622 |
| c06 | N | null[NS] | null[N] | 0/283/283 | null[N1] | null[N2] | null[D-T2] | null[N3] | null[N3] | null[NF] | null[NF] | null[NF] |
| c07 | Y | ses_e76qqzryf2ozwfxcvto5j2d2 | 5/3/2 | 1/215/216 | null[N1] | null[N2] | null[D-T2] | null[N3] | null[N3] | e0d1c181 | 1/2 | 19/733 |
| c08 | Y | ses_fbzsqrfik4wrntlo5xpz2sls | 5/3/2 | 1/242/243 | null[N1] | null[N2] | null[D-T2] | null[N3] | null[N3] | e0d1c181 | 1/2 | 18/479 |
| c09 | N | null[NS] | null[N] | 0/322/322 | null[N1] | null[N2] | null[D-T2] | null[N3] | null[N3] | null[NF] | null[NF] | null[NF] |
| c10 | N | null[NS] | null[N] | 0/80/80 | null[N1] | null[N2] | null[D-T2] | null[N3] | null[N3] | null[NF] | null[NF] | null[NF] |
| c11 | N | null[NS] | null[N] | 0/0/0 | null[N1] | null[N2] | null[D-T2] | null[N3] | null[N3] | null[NF] | null[NF] | null[NF] |
| c12 | N | null[NS] | null[N] | 0/0/0 | null[N1] | null[N2] | null[D-T2] | null[N3] | null[N3] | null[NF] | null[NF] | null[NF] |
| c13 | N | null[NS] | null[N] | 0/319/319 | null[N1] | null[N2] | null[D-T2] | null[N3] | null[N3] | null[NF] | null[NF] | null[NF] |
| c14 | N | ses_iq5cfoprhegrbbge4kuxwir5 | null[N] | 1/219/220 | null[N1] | null[N2] | null[D-T2] | null[N3] | null[N3] | null[NF] | null[NF]/1 | null[NF] |
| c15 | Y | ses_64llc33ea5qmsqujwqcq7jeq | 5/3/2 | 1/220/221 | null[N1] | null[N2] | null[D-T2] | null[N3] | null[N3] | e0d1c181 | 1/2 | 18/523 |
| c16 | Y | ses_3kln7zdbsl5dryfuqzqt5hxw | 5/3/2 | 1/255/256 | null[N1] | null[N2] | null[D-T2] | null[N3] | null[N3] | e0d1c181 | 1/2 | 19/722 |
| c17 | N | null[NS] | null[N] | 0/13/13 | null[N1] | null[N2] | null[D-T2] | null[N3] | null[N3] | null[NF] | null[NF] | null[NF] |
| c18 | Y | ses_vqttoylxrrosjt55fjpaydc6 | 5/3/2 | 1/192/193 | null[N1] | null[N2] | null[D-T2] | null[N3] | null[N3] | e0d1c181 | 1/2 | 17/513 |
| c19 | Y | ses_fiq5dj52a7d7ndbcauoeoryy | 5/3/2 | 1/238/239 | null[N1] | null[N2] | null[D-T2] | null[N3] | null[N3] | e0d1c181 | 1/2 | 16/686 |
| c20 | N | null[NS] | null[N] | 0/9/9 | null[N1] | null[N2] | null[D-T2] | null[N3] | null[N3] | null[NF] | null[NF] | null[NF] |
| c21 | Y | ses_2m5szijsaxprzktxozziztjc | 5/3/2 | 1/213/214 | null[N1] | null[N2] | null[D-T2] | null[N3] | null[N3] | e0d1c181 | 1/2 | 21/555 |
| c22 | Y | ses_a4trzmq5mcsuedhr3lljxh6a | 5/3/2 | 1/250/251 | null[N1] | null[N2] | null[D-T2] | null[N3] | null[N3] | e0d1c181 | 1/2 | 13/693 |
| c23 | N | ses_frqtpap53upql3joycrhd45m | null[N] | 1/219/220 | null[N1] | null[N2] | null[D-T2] | null[N3] | null[N3] | null[NF] | null[NF]/1 | null[NF] |
| c24 | N | ses_qhjmt67yv3lodv2jtpg5fmyj | null[N] | 1/233/234 | null[N1] | null[N2] | null[D-T2] | null[N3] | null[N3] | null[NF] | null[NF]/1 | null[NF] |
| c25 | Y | ses_qfh356zpj3fe2kiztotxxout | 5/3/2 | 1/220/221 | null[N1] | null[N2] | null[D-T2] | null[N3] | null[N3] | e0d1c181 | 1/2 | 15/561 |
| c26 | Y | ses_yasadpw52f3t2npgycjpewux | 5/3/2 | 1/196/197 | null[N1] | null[N2] | null[D-T2] | null[N3] | null[N3] | e0d1c181 | 1/2 | 13/556 |
| c27 | Y | ses_qxjkobj65f2laz3kpyavj43t | 5/3/2 | 1/198/199 | null[N1] | null[N2] | null[D-T2] | null[N3] | null[N3] | e0d1c181 | 1/2 | 12/490 |
| c28 | Y | ses_lcutpbf33irmd4etkmnkqzre | 5/3/2 | 1/208/209 | null[N1] | null[N2] | null[D-T2] | null[N3] | null[N3] | e0d1c181 | 1/2 | 17/805 |
| c29 | N | ses_4cudnmb54nny5qlpbkmto7lz | 4/2/2 | 1/192/193 | null[N1] | null[N2] | null[D-T2] | null[N3] | null[N3] | e0d1c181 | 1/2 | 16/748 |
| c30 | N | ses_dmaullpkfblaqmz62c2ddica | null[N] | 1/219/220 | null[N1] | null[N2] | null[D-T2] | null[N3] | null[N3] | null[NF] | null[NF]/1 | null[NF] |
| c31 | N | ses_4jphhgbcgxxuj2qqovy5c5wh | 4/2/2 | 1/225/226 | null[N1] | null[N2] | null[D-T2] | null[N3] | null[N3] | e0d1c181 | 1/2 | 17/387 |
| c32 | Y | ses_isxabx4roo2pnevzlhu4nhmx | 5/3/2 | 1/230/231 | null[N1] | null[N2] | null[D-T2] | null[N3] | null[N3] | e0d1c181 | 1/2 | 18/586 |
| c33 | Y | ses_gb5xb6oh6wnuw3rowjhutqh6 | 5/3/2 | 1/222/223 | null[N1] | null[N2] | null[D-T2] | null[N3] | null[N3] | e0d1c181 | 1/2 | 18/599 |
| c34 | Y | ses_4ojw7b7lkx6lco4yxsb4blll | 5/3/2 | 1/193/194 | null[N1] | null[N2] | null[D-T2] | null[N3] | null[N3] | e0d1c181 | 1/2 | 16/678 |
| c35 | Y | ses_63zxjqaosgtssebui5zxssqr | 5/3/2 | 1/225/226 | null[N1] | null[N2] | null[D-T2] | null[N3] | null[N3] | e0d1c181 | 1/2 | 12/494 |

### 2.3 storm（33 样本）

| case | valid | childSessionId(kernel) | notify(t/c/s) | ingress(truth/bridge/total) | runId | terminalId | commit_seq | root_commit | subtree_commit | layout_hash | label/node | longtask(n/max) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| c01 | Y | ses_gg2k3xavulc77mqt5xadrj63 | 5/3/2 | 1/9/10 | null[N1] | null[N2] | null[D-T2] | null[N3] | null[N3] | e0d1c181 | 1/2 | 17/516 |
| c02 | Y | ses_rs76tictor4omk4utoorogvp | 5/3/2 | 1/8/9 | null[N1] | null[N2] | null[D-T2] | null[N3] | null[N3] | e0d1c181 | 1/2 | 16/499 |
| c03 | Y | ses_o4f24agcb4frx4xrikkahiio | 5/3/2 | 1/112/113 | null[N1] | null[N2] | null[D-T2] | null[N3] | null[N3] | e0d1c181 | 1/2 | 18/671 |
| c04 | Y | ses_wd6nfxzzyda23trsx63ylaqj | 5/3/2 | 1/134/135 | null[N1] | null[N2] | null[D-T2] | null[N3] | null[N3] | e0d1c181 | 1/2 | 20/769 |
| c05 | Y | ses_sg3svq2xlxezuthmpnenam4i | 5/3/2 | 1/228/229 | null[N1] | null[N2] | null[D-T2] | null[N3] | null[N3] | e0d1c181 | 1/2 | 19/661 |
| c06 | Y | ses_rm3kvgxwxpybtleotufldvyx | 5/3/2 | 1/163/164 | null[N1] | null[N2] | null[D-T2] | null[N3] | null[N3] | e0d1c181 | 1/2 | 18/655 |
| c07 | Y | ses_3bvyumi4ftwvlol2dhv2qzbm | 5/3/2 | 1/227/228 | null[N1] | null[N2] | null[D-T2] | null[N3] | null[N3] | e0d1c181 | 1/2 | 16/524 |
| c08 | Y | ses_y2l7ezw7f7ap5e3iovbg3o3x | 5/3/2 | 1/191/192 | null[N1] | null[N2] | null[D-T2] | null[N3] | null[N3] | e0d1c181 | 1/2 | 20/797 |
| c09 | Y | ses_oq4ziob4b6qgznhjmmcr4bnp | 5/3/2 | 1/194/195 | null[N1] | null[N2] | null[D-T2] | null[N3] | null[N3] | e0d1c181 | 1/2 | 20/605 |
| c10 | N | null[NS] | null[N] | 0/326/326 | null[N1] | null[N2] | null[D-T2] | null[N3] | null[N3] | null[NF] | null[NF] | null[NF] |
| c11 | N | null[NS] | null[N] | 0/303/303 | null[N1] | null[N2] | null[D-T2] | null[N3] | null[N3] | null[NF] | null[NF] | null[NF] |
| c12 | Y | ses_duh2mj4cm2lpw533sio7ps4q | 5/3/2 | 1/207/208 | null[N1] | null[N2] | null[D-T2] | null[N3] | null[N3] | e0d1c181 | 1/2 | 15/870 |
| c13 | Y | ses_v6hptjsvbuiiomlez6yexc23 | 5/3/2 | 1/211/212 | null[N1] | null[N2] | null[D-T2] | null[N3] | null[N3] | e0d1c181 | 1/2 | 20/710 |
| c14 | Y | ses_j44fn23jvpyyrr66fi45b3f4 | 5/3/2 | 1/206/207 | null[N1] | null[N2] | null[D-T2] | null[N3] | null[N3] | e0d1c181 | 1/2 | 19/552 |
| c15 | Y | ses_j4rbur45lm6t6heki6522tqi | 5/3/2 | 1/208/209 | null[N1] | null[N2] | null[D-T2] | null[N3] | null[N3] | e0d1c181 | 1/2 | 18/635 |
| c16 | N | null[NS] | null[N] | 0/227/227 | null[N1] | null[N2] | null[D-T2] | null[N3] | null[N3] | null[NF] | null[NF] | null[NF] |
| c17 | Y | ses_f64kb2l2kqfujuz2yeqwvtcb | 5/3/2 | 1/192/193 | null[N1] | null[N2] | null[D-T2] | null[N3] | null[N3] | e0d1c181 | 1/2 | 16/518 |
| c18 | N | null[NS] | null[N] | 0/12/12 | null[N1] | null[N2] | null[D-T2] | null[N3] | null[N3] | null[NF] | null[NF] | null[NF] |
| c19 | Y | ses_zunfylb5yzd43ipldvdvs4c4 | 5/3/2 | 1/194/195 | null[N1] | null[N2] | null[D-T2] | null[N3] | null[N3] | e0d1c181 | 1/2 | 16/530 |
| c20 | N | ses_mmisoz3byzgkpujtbdaatymf | 4/2/2 | 1/219/220 | null[N1] | null[N2] | null[D-T2] | null[N3] | null[N3] | e0d1c181 | 1/2 | 16/682 |
| c21 | Y | ses_xawel6lupzruqtyyujn4foxo | 5/3/2 | 1/178/179 | null[N1] | null[N2] | null[D-T2] | null[N3] | null[N3] | e0d1c181 | 1/2 | 18/805 |
| c22 | N | ses_y3kycixve2uo3fhoebllbha3 | 4/2/2 | 0/241/241 | null[N1] | null[N2] | null[D-T2] | null[N3] | null[N3] | e0d1c181 | 1/2 | 16/417 |
| c23 | N | ses_eui4k66u3kj2luybgiesmm3s | 4/2/2 | 1/202/203 | null[N1] | null[N2] | null[D-T2] | null[N3] | null[N3] | e0d1c181 | 1/2 | 12/543 |
| c24 | N | ses_di3bd5z6mlugu6et76soqyez | 4/2/2 | 1/212/213 | null[N1] | null[N2] | null[D-T2] | null[N3] | null[N3] | e0d1c181 | 1/2 | 15/619 |
| c25 | N | null[NS] | null[N] | 0/88/88 | null[N1] | null[N2] | null[D-T2] | null[N3] | null[N3] | null[NF] | null[NF] | null[NF] |
| c26 | Y | ses_nqnuprqcwdedplbvme4bkzfx | 5/3/2 | 1/246/247 | null[N1] | null[N2] | null[D-T2] | null[N3] | null[N3] | e0d1c181 | 1/2 | 18/741 |
| c27 | Y | ses_ur3bqxhlgmddpxiiwj3wzfkl | 5/3/2 | 1/214/215 | null[N1] | null[N2] | null[D-T2] | null[N3] | null[N3] | e0d1c181 | 1/2 | 19/801 |
| c28 | Y | ses_p77zmmgnaachnwc7s3bprgzt | 5/3/2 | 1/204/205 | null[N1] | null[N2] | null[D-T2] | null[N3] | null[N3] | e0d1c181 | 1/2 | 22/778 |
| c29 | N | ses_xpitnzzlxznyedqjdzmrw4bz | null[N] | 1/300/301 | null[N1] | null[N2] | null[D-T2] | null[N3] | null[N3] | null[NF] | null[NF]/1 | null[NF] |
| c30 | N | ses_hbaqyff7quoukgxrjbzo5nts | null[N] | 1/224/225 | null[N1] | null[N2] | null[D-T2] | null[N3] | null[N3] | null[NF] | null[NF]/1 | null[NF] |
| c31 | Y | ses_ivswyzipdesj6teqh3ffnpjq | 5/3/2 | 1/203/204 | null[N1] | null[N2] | null[D-T2] | null[N3] | null[N3] | e0d1c181 | 1/2 | 19/732 |
| c32 | Y | ses_bkykvg4mvyssbbc3kwpjkfjz | 5/3/2 | 1/235/236 | null[N1] | null[N2] | null[D-T2] | null[N3] | null[N3] | e0d1c181 | 1/2 | 17/833 |
| c33 | Y | ses_du52c62ledi7bgluyu5y7lrl | 5/3/2 | 1/207/208 | null[N1] | null[N2] | null[D-T2] | null[N3] | null[N3] | e0d1c181 | 1/2 | 17/675 |

---

## 3. 链上统计（只描述，不归因）

| 观察 | clean | storm | 意义 |
|---|---|---|---|
| `truth_terminal` | valid 21/21 = 1 | valid 22/22 = 1 | 每个 valid 样本恰好一条核终态事实落账 |
| `notify` | valid 21/21 = **5**（3 cluster + 2 session） | valid 22/22 = **5**（3/2） | 单终态产生 5 次通知，**跨样本恒定** |
| route_mismatch 无效样本 | c29/c31 = 4（2/2） | c20/c22/c23/c24 = 4（2/2） | 通知少 1 次且 `truth_terminal` 不稳定（0 或 1）→ 计入 invalid |
| DOM 终态翻转 | 21/21 = 1 次 | 22/22 = 1 次 | 无重复翻转证据（exactly-once 的 DOM 侧观察） |
| `layout_hash` | 全部 valid = `e0d1c181` | 全部 valid = `e0d1c181` | 布局等价（跨样本/跨池） |
| `label_count` / `node_count` | 1 / 2 | 1 / 2 | 节点数恒定；**per-node 身份未插桩** |
| `longtask` | n 12–22，max 479–805 ms | n 12–22，max 417–870 ms | 终态窗口内确有长任务；**归属未插桩** |
| `commit_seq` | 全 null[D-T2] | 全 null[D-T2] | 无法把 commit 与具体长任务对齐 |
| root / subtree commit 计数 | 全 null[N3] | 全 null[N3] | **"一次终态几次 root/subtree commit"本轮不可答** |

> N4_OBSERVATIONS 已就该链给出候选解读（probe face 预检、55 s sample wall、资源门、STALL）；这些是**器械/环境候选**，不是产品归因，本文件按原口径登记，不升级为结论。

---

## 4. 为什么归因只能是 `undecidable`

指导书 §3.1 六条逐条对照：

| # | 条件 | 本轮状态 | 缺口 |
|---|---|---|---|
| 1 | 同栈 paired（同实例/build/owner/输入/交错顺序） | **不满足** | 只有 C0 单臂；`order_index` = 臂内序；无 C1/C2 交错 |
| 2 | 目标段下降（C1→A_main/post_idle；C2→D_DOM；C4→D_DOM） | **无 paired 数据** | C1/C2 未运行；C4 已测（n=9，非 paired，218.9ms）→ 仅能排除事件词汇，不能作「目标段下降」证据 |
| 3 | 不变量不变（terminal fact、runId、layout_hash、label_count、节点身份、exactly-once、审计事件） | **部分可判** | layout/label/node/terminal 计数 = 可判（一致）；**runId / terminalId / 审计事件 不可判**（null+reason）；节点身份无插桩 |
| 4 | 红先证（反事实 `AssertionError` + 正向通过） | **已满足（器械侧）** | `_harness/redfirst.json` `ok=true`；C3 9 项 `all_ok=true`（含 4 项 fail-open RED） |
| 5 | 无测量点后移（`t_ui→paint` ≤+15 ms） | **无对照** | 只有单臂，无"改前/改后"；`D_DOM_paint − D_DOM_MO` 中位差 ≈ 224 ms（clean）/230 ms（storm）是**口径差**，不是劣化量；paint 归属未做独立自检（GN-004 记 D-T2/D-T4 候选，H-8） |
| 6 | 样本充分（n≥21/臂、无 retry、invalid 不计、离群保留双报） | **部分满足** | C0 两池达标（21/22）；C1/C2 无样本；invalid 已排除、未 retry、c08 已双报 |

**结论**：条件 1/2/5 直接缺失，条件 3 部分不可判 → **无法在 §3.2 判读决策树里选任何分支**。指导书 §3.2 的每个「归因成立」分支都需要 C1/C2 的 paired 差值；本轮没有。C4 只提供**排除性**证据：终态事件词汇不是主因（replay p50 218.9 vs C0 197.1，且远高于 60ms 阈值），因此 §3.2 的「C4 replay 使 D_DOM ≤60ms → 事件词汇」分支**不成立**。

明确拒绝的写法（防止把候选写成结论）：

- 不写"终态扇出是主因"——没有 C2 差值；
- 不写"build/label 是主因"——没有 C1/C2 都无变化的证据；
- 不写"测量构造贡献 X ms"——没有 `t_ui→paint` 的改前/改后对照；
- 不写"95 ms 中 ~45.6 ms 已证实"——那是 R15.5f 的同实例 A/B（F-CAM），不是 R16.5 数据。

---

## 5. 补齐因果门所需的最小证据（给 R17）

| 优先级 | 需要什么 | 依赖裁决 | 预估 |
|---|---|---|---|
| P0 | C1/C2 的**可执行性**（H-1/H-2 授权，或明确判 UNDECIDABLE 并写进 R17 范围） | H-1、H-2 | 授权后 1 个批次 |
| P0 | `commit_seq` / root-subtree commit 计数的产品插桩（或接受 H-5 的"不可判"边界） | H-5 | 若插桩 → 主进程/渲染层改动，属 R17 |
| 已完成 | C4 replay n=9（双源条件，H-3） | H-3（待追认） | 已落 `arms/C4/**`；结论=排除事件词汇 |
| P1 | 交错顺序 C0→C1→C2（同实例/同 owner/同输入），逐样本 `order_index` 记录跨臂序 | 依赖 P0 | 与 P0 同批 |
| P2 | 每案 `runId/terminalId` 与 terminal fact 逐字对齐（需产品侧插桩源） | H-5 | R17 |
