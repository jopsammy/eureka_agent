# F24-SHARD · 静态构建叶 brief（B2 残余可执行分片 / 探针 / override）

> **角色**：f24 **F24-SHARD 静态构建叶**（不启 dev、不跑 live、不做 case 判定）。**日期**：2026-11-08。
> **写面**：`test_reports/f24gb/**` + `.trae/specs/f24-golden-baseline/{ledger,tasks,note,checklist}.md`（append）。
> **未写**：`public/**`、`.anchors/**`、`current-note.md`、`DECISION_SHEET.md`、产品码、rules、根 `AGENTS.md`、legacy `.trae` 证据根、共享核/桥/23333。
> **不宣称**：B2 / GB1 / 136 / 基线可信闭合。**本文件不产生任何 case PASS。**

---

## 〇、结论速览

| 项 | 结果 |
|---|---|
| 长窗逐条评估 | **16/16 已逐条登记**（12 条 `long_shards.json` + B03-D10 + B04-F07 + B04-F16 + B05-E05） |
| 可执行 shard handler | **11 条**（staged 5 / bounded 2 / chain 1 / observation 1 / decompose 2 / delegate 1——F16 为 partial） |
| 不可 shard（结构原因） | **5 条**：B03-D11 / B04-F08 / B05-E05 / B05-E07 / B05-E10 |
| 新探针 | **3/3 已实现**（B05-E12 / E13 / E15），均内建 RED/GREEN + 器械自检 |
| override 覆盖 | **F15 / F16 / E03 / E11 四条 case 级覆盖 + fail-closed matrix 9/9** |
| 静态自检 | **8/8 类 PASS**（`test_reports/f24gb/f24_shard_static/static_verify.json`） |
| 真实 case 执行 | **0**（本叶纯静态；未启 dev、未注入、未跑 live） |
| 设计分叉 | 新增 2 个候选（D11 aggregate oracle / E05 stale baseline-port oracle），**未修** |

---

## 一、16 条长窗逐条处置

> 集合推导：`chains/long_shards.json` 12 条 + 当前 BLOCKED 中结构性长窗 4 条（B03-D10 / B04-F07 / B04-F16 / B05-E05）。历史 `exceeds_mdlt_case_wall_structural` 的 B03-D02 / B05-E04 / B05-E06 已在后续轮次分别变为 UNDECIDABLE / PASS / PASS，故不重复列入 16。
> 工具：`test_reports/f24gb/channelB/live/run_long_shard_offset.py`（`--list` / `--verify-static` / `--case-id ... --phase ... --execute`）。
> 默认墙：单 shard `case=120s`；整轮 `whole=300s`（2 shard/批）；`step/stall=30s`；state 落 `f13_evidence/B_<N>/shards/<case>/state.json`，可续跑。

| # | 路径 | 处置 | 机制 / 阶段 | 原 oracle | 命令模板（经 F40） |
|---|---|---|---|---|---|
| 1 | **B04-F01** | **staged（已实现）** | `act`: inject + persist gate；`settle`: ready(≤60s)+pause+30s 观测+原 c1/c2/c3 | 原 verdict 串（绿/红/当前不可判定） | `... run_long_shard_offset.py --script-arg --offset --script-arg 47 --script-arg --case-id --script-arg B04-F01 --script-arg --phase --script-arg act --script-arg --execute --case-id B04-F01-act --evidence-dir <ev> --case-timeout-s 120 --whole-timeout-s 300 --approved-overrun --approval-ref f24shard`（settle 同构） |
| 2 | **B04-F02** | **bounded（已实现）** | 单 case；`cdp_lock` hint `420→115`（仅锁提示，不改行为） | 原 c1/c2/c3 + `red_first` | `... --case-id B04-F02 --phase single --execute ...` |
| 3 | **B04-F03** | **staged（已实现）** | `act`: seed+submit1+busy；`settle`: interrupt+L-3 oracle+L-3b（natural settle 30s）+oracle | 原 c1..c4 / b1..b3 + `red_first` | 同 F01 模板（phase=act/settle） |
| 4 | **B04-F04** | **staged（已实现）** | `act`: fire+children+短/长分类；`settle`: ready(≤60s)+L-4/L-3b interrupt+oracle | 原 c1..c4 / b1..b3 + `red_first` | 同 F01 模板（phase=act/settle） |
| 5 | **B04-F05** | **staged（已实现）** | `act`: fire+gate+busy；`settle`: pause+5s/10s 映射检查+oracle | 原 c1/c2/c3 + `red_first` | 同 F01 模板（phase=act/settle） |
| 6 | **B04-F06** | **observation（已实现）** | 60s 被动 SSE watch，写本 offset 证据域；无产品 oracle | 无（不得 PASS） | `... --case-id B04-F06 --phase single --execute ...` |
| 7 | **B04-F07** | **decompose（已实现）** | 10 个子案各一 adapter case（经 `run_f13_offset.py`）；case46 永久 blocked | 各子案原 oracle；路径 = 子案聚合 | `run_long_shard_offset.py --case-id B04-F07 --manifest` 生成逐案命令 |
| 8 | **B04-F08** | **not_shardable** | X 臂 kill 自管桥 8775 + Y 臂翻涌；需 SI 私面 + 跨线协同 | — | 不跑；登记 BLOCKED |
| 9 | **B04-F12** | **chain（已实现）** | 单 case：backlog 标定 + client diff + counterfactual（输出重定向），约 55s | counterfactual `all_red=true` + 两标定报告结构可解析 | `... --case-id B04-F12 --phase single --execute ...` |
| 10 | **B04-F13** | **decompose（SI-gated）** | 6 个 scenario 各一 case；必须 `BRIDGE_PORT≠8770` + `EVID` 重定向 + 自有 kernel 端口 | 各 scenario `verdict`；未全跑不得聚合 PASS | `--manifest`（SI 未配给时每行 `BLOCKED(si_bridge_not_provisioned)`） |
| 11 | **B04-F16** | **partial（已实现 d4b_live）** | `f13_d4b_live.py` 经 relay；`f13_d4b_regress.py`（14 文件 vitest/900s）**not_shardable** | d4b_live 原 verdict | `run_f13_offset.py --target test_reports/f13_d4b_live.py --target-arg 1` |
| 12 | **B05-E07** | **not_shardable** | jank/pair/segc 是**已采集数据**的分析脚本；长窗在上游 run_arm 共享桥采集 | — | 不跑；登记 BLOCKED |
| 13 | **B05-E10** | **not_shardable** | e51b 每 tag 自起 dev 栈 + 40min arm；非 offset-window MDLT | — | 需 dedicated stack lane |
| 14 | **B03-D10** | **staged（已实现）** | `act`: create+route+activate+send；`settle`: poll(≤80s)+LOG/DB verdict | 原 LIVE1/LIVE2/LIVE3+GREEN | 同 F01 模板（phase=act/settle） |
| 15 | **B03-D11** | **not_shardable** | 原探针无 oracle；判定在 `w4prime_aggregate.py`（≥3 轮聚合）+ 自身 watchdog 135/150s | — | 需 aggregate oracle / 跨 case 样本库 |
| 16 | **B05-E05** | **not_shardable** | case64 断言 baseline `dev_5173/cdp_9333`（D-T5 stale oracle）+ case65..67 120–300s | — | 需 oracle 更新 + dedicated window |

**不可 shard 登记原因（逐条）**：

- **D11**：`wp_run.py` 只是单轮执行器，**无 oracle**；判定在 `w4prime_aggregate.py`（≥3 轮样本聚合），且自身 watchdog 135/150s。分片需要跨 case 样本库 + 聚合器，不是单探针 shard。
- **F08**：X 臂 kill **自管桥 8775**，Y 臂翻涌；需要 SI 私面与跨支线协同；offset 窗口内不可执行。
- **E05**：case64 的 oracle 断言 **baseline 5173/9333**（stale baseline port assert，D-T5），case65–67 长窗；需要先更新 oracle + dedicated window。
- **E07**：三个脚本均为**只读分析**（`load_run` / `load_final_timeline`），长窗在上游采集器（共享桥）。
- **E10**：`e51b_sequence.py` 每 tag 自起 dev（`e51b_launch_dev.py`）+ `e51b_run_arm.py` 40min；属 dedicated stack lane。

---

## 二、3 条新探针（规格 + 红先证设计）

> 三件均落在 `test_reports/f24gb/channelB/edge/`，默认（无 `--execute`）**exit 2 / NOT_EXECUTED**，避免裸跑伪 PASS。`--selfcheck-only` 为纯函数 RED/GREEN，无 dev/网络/进程。

### B05-E12 · 大文件（P-N3）`b05_e12_big_file_probe.py`

- **触发**：offset `#/agents` 真实 textarea 注入 → `write` 工具写 `<instance_dir>/sandbox/f24gb_big_probe_<nonce>.txt`（默认 2MB，可用 `--size-mb`）→ 文件 size/nonce/sha + 核 part → finally 精确删除本探针文件。
- **oracle**：`exists ∧ size ≥ 0.8×requested ∧ nonce 在头/尾 8KB ∧ sha256 两次一致 ∧ write tool part ≥1`。
- **器械自检**：注入 nonce 核侧命中 >0；write part ≥1；目标文件存在；实例 PID alive。
- **红先证**：RED = 对 ghost 路径调用 oracle（期望 `AssertionError`）；GREEN = 真实大文件通过；负例 = 小文件拒、缺 nonce 拒。
- **六值**：无注入命中 → `UNDECIDABLE`；无 write part → `UNDECIDABLE`；write 有但 oracle 失败 → `FAIL`；全绿 → `PASS`。
- **墙/清理**：case ≤100s；step 30s；finally 删除目标与 ghost；不碰共享面。

### B05-E13 · 账本高频（P-N4）`b05_e13_ledger_burst_probe.py`

- **触发**：真实注入「同一回合内 6 次 bash echo」→ 读 **U1 `events.jsonl`** 与 **module3 `submission_events.jsonl`**（只读）。
- **oracle**：append-only（旧前缀不变、行数不减）∧ 新行全 JSON ∧ 文件以换行结尾 ∧ `sequence/seq` 连续且唯一 ∧ 新事件 ≥1。
- **器械自检**：t0 基线行数可复算；注入 nonce 核侧命中；tool parts ≥1。
- **红先证**：RED = 合成 seq 断层（应 `AssertionError`）、seq 重复、账本缩短；GREEN = 连续追加通过。
- **六值**：无注入/无 tool parts → `UNDECIDABLE`；有 tool parts 但账本 oracle 失败 → `FAIL`；全绿 → `PASS`。**只读账本，不重写。**
- **墙/清理**：case ≤100s；不触碰共享核/桥；不写 legacy `.trae`。

### B05-E15 · 处置规程（无脚本）`b05_e15_disposition_probe.py`

- **性质**：无机器 oracle 的人工处置判据；本探针只做**机器可核清单**：`steps.jsonl / terminal.json / ledger_tail.json / ui_snapshot.json / processes.json` 五件齐全、步骤 ≥3 且字段完整、status/record/ui 一致、ledger 尾部与 terminal.ledger 一致、无 orphan。
- **判据**：**执行值恒为 `UNDECIDABLE`**（checklist 全绿也不得 PASS；`reason=checklist_green_but_human_final_required`）。
- **红先证**：RED = 空证据目录必须让 checklist 失败（期望 `AssertionError`）；GREEN = 合成完整证据通过 checklist；另有 `verdict_rule=always_UNDECIDABLE` 断言。
- **墙/清理**：只读指定 evidence dir；无 dev。

---

## 三、override / local-output 覆盖清单

> 模块：`test_reports/f24gb/channelB/live/case_override_v2.py`（`--self-test` / `--check --case <id>` / `--apply-source`）。
> fail-closed：有效端点出现 **23333** / **baseline 9333/5173**、输出根落 **legacy `.trae`**、**agent_id 解析失败**、固定 SID 未在实例 DB、E11 未配 SI 桥或 SI=8770 → **拒跑**（BLOCKED，不执行）。

| 路径 | 覆盖方式 | 关键覆写 | 当前状态 |
|---|---|---|---|
| **B04-F15** | module relay（`run_f13_offset.py`） | CDP offset（b3.cdp_page）、EV（b5/b6.EV_ROOT）、CHERRY_DB（b5） | `check` = OK；oracle 前置（`pathLeaves>0`）仍是 fixture 缺口 |
| **B04-F16** | module relay + partial | d4b_live：b4.EV_ROOT/LEDGER、b4b.CORE/BRG/active_session；d4b_regress：**not MDLT**（channel A） | `check` = OK（live 可取，regress 不跑） |
| **B05-E03** | source subs（case60）+ fixed-SID gate（case61） | case60：WS target 迁到**实例 sandbox**（仍在 workspace root 内）、`8770→bridge`、`4096→core`、`180/300→40`；case61：`--sid` 必须在实例 DB | case60 可覆盖；case61 `--sid` 未给 → `BLOCKED(fixed_session_id_requires_explicit_sid)`；composite 仍 partial |
| **B05-E11** | source subs（SI-only） | 全部 bridge URL/SSE Host → `SI_HOST:SI_PORT`（28770）；`out → {ev}` | 无 SI → `BLOCKED(si_bridge_not_provisioned)`；SI=8770 → `BLOCKED`；SI=28770 → patched source 编译通过、0 residual |

**fail-closed matrix（9/9 PASS）**：23333 拒 / legacy `.trae` 拒 / agent_id 空拒 / shared 8770 拒 / E11 无 SI 拒 / E11 SI=8770 拒 / E03 无 sid 拒 / E11 28770 patch 干净 / relay 声明 patch 全在。

> 注：`run_case_override.py` 原有 SPECS 已覆盖 F15/F16/E03/E11 的多数基础 redirect；本叶新增的是**显式 gate + 端点/输出残差扫描 + SI/fixed-SID 策略**，不重复实现 relay。

---

## 四、静态自检结果（8/8 PASS）

命令：`python -X utf8 test_reports/f24gb/f24_shard_static/static_verify.py`

| # | 类 | 结果 | 证据 |
|---|---|---|---|
| 1 | `py_compile` 6 个新产物 | PASS | `static_verify.json.results.1_compile` |
| 2 | shard plan schema：16 条 / mode / phases | PASS | `2_plan`（count=16） |
| 3 | staged/bounded 逐 phase anchor + patched source 编译 | PASS（16/16 无 failed） | `3_patched` |
| 4 | state 持久化 / 续跑 round-trip | PASS | `4_state` |
| 5 | 新探针 `--selfcheck-only` RED/GREEN | PASS 3/3 | `5_probes` |
| 6 | override fail-closed matrix | PASS 9/9 | `6_override` |
| 7 | CLI / 参数面（list / dry-run / unknown / not_shardable / NOT_EXECUTED） | PASS | `7_cli` |
| 8 | 禁止写面 / 有效 baseline 端点 | PASS（0 hit） | `8_forbidden` |

产物：`test_reports/f24gb/f24_shard_static/{static_verify.py,static_verify.json,static_verify.log}`；长窗逐相静态：`test_reports/f24gb/channelB/live/f24_shard_state/static/long_shard_static_verify.json`。

> **结果解释**：8/8 只证明「构建可执行 + 参数/失败面闭合」，**不是**任何产品 case PASS；live 仍须逐 shard 经 F40 执行。

---

## 五、下一轮 live 建议批次（每批 whole ≤300s）

> 每批最多 2 个 ≤120s 的 adapter case（240s + 启动/证据开销 <300s）。offset 47；共享核/桥只读；每批前 preflight 14/14；fail-closed 检查（`case_override_v2 --check`）先过。

| 批次 | 内容 | 命令要点 | 预期 |
|---|---|---|---|
| **L1** | B04-F01 `act` + `settle` | `run_long_shard_offset.py` phase=act/settle | 2 shard；settle 出 path_verdict |
| **L2** | B04-F03 `act` + `settle` | 同上 | L-3/L-3b 原 oracle |
| **L3** | B04-F04 `act` + `settle` | 同上 | L-4/L-3b 原 oracle |
| **L4** | B04-F05 `act` + `settle` | 同上 | 映射即时性 oracle |
| **L5** | B04-F02 `single` + B04-F06 `single` | bounded + observation | F02 可 PASS/FAIL；F06 恒 UNDECIDABLE（观测） |
| **L6** | B03-D10 `act` + `settle` | 先确认 `agent_id` 可解析（否则 BLOCKED） | 原 LIVE1/2/3 |
| **L7** | B04-F12 `single` + B05-E12 live | chain + 大文件探针 | F12 可 PASS；E12 视 write 行为 |
| **L8** | B05-E13 live + B05-E15 checklist | 账本高频 + 处置清单 | E13 可 PASS/FAIL；E15 恒 UNDECIDABLE |
| **L9** | B04-F15 + B04-F16(d4b_live) | `run_f13_offset.py` + override check | 原 verdict；F15 仍受 fixture 前置约束 |
| **L10+** | B04-F07 子案（每批 2 个） | `run_f13_offset.py` 逐子案 | case46 永不入批 |
| **Blocked** | D11 / F08 / E05 / E07 / E10 / F13 | 需 aggregate oracle / SI 桥 / dedicated stack / oracle 更新 | 保持 BLOCKED 或 UNDECIDABLE，不伪造 |

**下一轮 live 前置门（逐批）**：preflight 14/14 → `case_override_v2 --check`（适用 case）→ 适配器 `--case-timeout-s 120 --whole-timeout-s 300 --approved-overrun --approval-ref <batch>` → 证据 10 件 + `selfcheck/red_first/defects` → 资源门（avail≥6144、RSS<1GB）→ 精确清理。

---

## 六、仍不可解项 / 设计分叉

| 项 | 性质 | 处置 |
|---|---|---|
| **B03-D11** | 原探针无 oracle；需 aggregate（≥3 轮）+ 跨 case 样本库 | **设计分叉候选**（新增聚合器 or 不纳入单案六值），未改 |
| **B05-E05** | case64 oracle 断言 baseline 5173/9333（D-T5 stale）；case65–67 长窗 | **设计分叉候选**（更新 oracle 口径 + dedicated window），未改 |
| **B04-F08 / E07 / E10** | 自管桥/SI、上游采集器、自起 dev 栈 | 需 SI 私面 / dedicated stack lane；不属静态 shard |
| **B05-E03 case61** | 固定 SID（`ses_f3347e…`） | 已 gate：必须显式 `--sid` 且存在实例 DB；仍属 partial |
| **B04-F13** | 共享桥端口 + legacy EVID | 已 gate：SI≠8770 + EVID 重定向；SI 未配给前 BLOCKED |
| **B04-F16 regress** | 14 文件 vitest / 900s | channel A 重型运行器，不进 MDLT |
| **B04-F15** | `pathLeaves=0` fixture 前置 | 非 override 缺口；需专用提示词夹具（另批） |

> **设计分叉判定**：本叶**没有**修改产品码 / 原 oracle / `public/` 契约；仅新增聚合/端口口径两个候选供人类裁决。D11/E05 的改动若要做，须走 §4.11 奠基性权衡（L3 信号）与 s0601/规格流程。

---

## 七、产物索引

| 产物 | 路径 |
|---|---|
| 长窗 shard runner | `test_reports/f24gb/channelB/live/run_long_shard_offset.py` |
| 长窗静态逐相报告 | `test_reports/f24gb/channelB/live/f24_shard_state/static/long_shard_static_verify.json` |
| override / fail-closed | `test_reports/f24gb/channelB/live/case_override_v2.py` |
| E12 大文件探针 | `test_reports/f24gb/channelB/edge/b05_e12_big_file_probe.py` |
| E13 账本高频探针 | `test_reports/f24gb/channelB/edge/b05_e13_ledger_burst_probe.py` |
| E15 处置规程探针 | `test_reports/f24gb/channelB/edge/b05_e15_disposition_probe.py` |
| 8 类静态自检 | `test_reports/f24gb/f24_shard_static/static_verify.py` + `.json` + `.log` |
| 本 brief | `.trae/specs/f24-golden-baseline/ledger/f24_shard_static_brief.md` |

---

## 八、三段交接

- **(1) 工程过程**：读四锚 + note + b2_brief §九~§十四 + b2_run + w6g1i/j + chains + runner/probes + F40 README → 推导 16 长窗集合 → 实现 11 条可执行 shard（staged/bounded/chain/observation/decompose/delegate）+ 5 条 not_shardable 登记 → 实现 3 新探针（内建 RED/GREEN + selfcheck）→ 实现 override v2 fail-closed → 8 类静态自检 8/8。
- **(2) 交接状态**：**静态构建完成；未跑任何 live/case**。长窗 16/16 有处置；新探针 3/3 静态 pair_ok；override 9/9；不可 shard 5 条有结构原因。**B2 / GB1 / 136 未闭合。**
- **(3) 最终结果**：可执行分片 11 条 + 新探针 3 条 + override 4 条覆盖 + 静态自检 8/8；下一轮 live 按 §五批次执行。**不宣称任何 PASS / V-GB-2 / 基线可信。**
