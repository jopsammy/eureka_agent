# E15 · RUN_GAP_W99 — F1-v2 / B4 运行缺口审计

> **角色**：W99 中层（运行缺口审计）。写面：`modules/模块0_核适配层/**`、`modules/模块14_崔判官系统/**`；共享核/桥只读、不重启。
> **范围**：只审「产品能不能稳定运行」，**不审研究显著性**；逐项给「现状 / 是否缺口 / 修或登记」。
> **三值口径**：已确认 / 未闭合 / 当前不可判定（逐项标注，不压扁）。**不宣称闭合 / 不宣称技术全绿**。
> **召回（逐字）**：`G0-zero-mask-meta-discipline-ritual`（已显式调用，中层 ref）＋ `M4-ringofamphoreus`（本支线可写模块0/14；共享面只读）＋ `cross-branch-coordination`（TSL：共享面只读）。
> **证据根**：`test_reports/f38/f38b_w99_rungap/20261202T191755Z/`。
> **唯一入口纪律**：本文 pytest 直跑为**回归/自检**，非正式 MDLT adapter 取证；`rc ≠ 结论`。

---

## §0 交接摘要（三段）

- **(1) 工程过程**：读 `CLOSEOUT_W94 / HARDENING_W92 / CA_RT_B4_W82 / GN004_FIX_W85` → 核对 `start_dev`/`u0_cui_producer`/`cui.producer`/`b4.process_learner` 的开关、告警、默认值、时序 → 跑 `w76/w81/w85/w92/wiring_s0/wiring_f1` 开关与回退回归（全绿）→ 补 `f1_status.json` + `f1_events.jsonl` 实时可观测定点（红先证）→ 写 RUNBOOK_F1 → 对齐模块14 README。
- **(2) 交接状态**：`未闭合`（审计完成；登记项待人类/后续波次决定是否收敛）。
- **(3) 最终结果**：**告警可观测缺口已修**；**无阻断性运行缺口**；登记 4 项非阻断项（见 §3）；回退验证 PASS（S0 路径与 fail-closed 不变）。

---

## §1 逐项表（现状 / 是否缺口 / 处置）

| # | 审计项 | 现状（file:line / 运行证据） | 是否缺口 | 处置 |
|---|---|---|---|---|
| 1 | **开关与回退** | `u0_cui_producer`：`--arm`(441)/`--f1-arch`(455)/`--f1-snapshot`(449)/`--no-live-learning`(460)；`start_dev`：`--no-cui`(4429)/`--cui-arm`(4431)/`--cui-arch`(4433)/`--cui-snapshot`(4435)；spawn 映射 5266–5292。**实测**：`switch_probe.json` 全 true；`EUREKA_F1_DISABLE=1→S0`、坏快照→S0、未知 arch→b3（probe + `w76` 9 passed、`w81` 11 passed）。 | **回退非热生效**（需重启 producer/栈）；开关本身已生效 | 手册化（RUNBOOK §2/§3）；热切需求→登记 §3-② |
| 2 | **告警与可观测** | 落点：`f1_arm_state.json`（启动，`u0_cui_producer:526-538`）；退出 report `producer.history`+`f1_learner`（`producer.py:923-961`）；`checkpoints.jsonl`（`verified/counted=null` 占位）；`attestations.jsonl`（权威）。**缺口**：长驻 producer 被 PID 树杀 / 桥 EOF / 24h deadline 时 report 可能不写 → `f1_stale_q`/`f1_load_failed`/`f1_b4_failclosed`/`dropped`/`restart_count`/`snapshot_version` 仅存内存。 | **是（已修）** | 新增 `f1_status.json`（每 ~10s+退出）+ `f1_events.jsonl`（告警即 append）+ `status_payload()`；`w99` 4 passed + `redfirst.json` |
| 3 | **运维手册** | 未发现 F1 运维手册（`ROLLBACK_SEMANTICS_W90` 是 undo 语义，非运维） | **是（已补）** | 新建 `E15/RUNBOOK_F1.md` |
| 4 | **配置默认值** | 快照 `cui/f1/snapshots/cold_start_v2.json` 存在且 version/bucket 匹配（probe）；`STALE_MAX=max(60,h·(r+2))`=60，env 非法→派生、0/负→0（fail-closed），`process_learner.py:71-97`；`capacity=8192`（强制 2 的幂，否则 `LearnerError`→b3 回退）；`batch=32`、`heartbeat=10s`、`max_restarts=3`、`snapshot_every=2048`（`process_learner.py:111-143`）。 | 否 | 无需改；异常值 fail-closed/b3 兜底（RUNBOOK §4） |
| 5 | **文档一致性** | 模块14 README 原为 **WP1-only 旧状态**（与 F1-v2/B4 默认开不符）→ 已更新 §0 现状段 + 状态行；根 README/AGENTS 未提 F1（**沉默非矛盾**，入口经模块14 README + RUNBOOK）；`.trae/documents/20261201_*` 一致。 | **README 是（已修）**；根文档仅入口缺失 | 修 README；根 AGENTS/README 不改（核心资产，避免越权） |
| 6 | **代码卫生** | `producer.py`/`f1_strategy.py`/`process_learner.py` 无 TODO/FIXME/XXX/HACK；`verified/counted=null` 有权威说明（`producer.py:2013-2017` + `76-80` + `attestation_for:130-156`）；`DEFAULT_F1_ARCH` 注释原与常量矛盾（说 b3、实为 b4）→ **已修注释**。 | 轻微（已修） | 注释修正；未做全量 lint（限改动面） |
| 7 | **启动时序** | 桥健康 **先于** producer：`ok_bridge` 5219 + barrier 5223 → producer spawn 5266；producer 内部 `_start_learner` 再起 b4（b4 失败→b3，`producer.py:1022-1062`）；learner 重启有上限 3（`_ensure_alive:286-309`，无风暴）。**缺口**：producer 无重连/看护（桥 EOF/重启/24h → 退出，不自动重启）；spawn 失败仅 WARN（F1 静默缺席）。 | **是（登记）** | §3-① 登记；不擅自改 start_dev 监管（涉产品生命周期） |
| 8 | **权限与安全** | 无 `chmod/umask`（继承父 ACL）；默认日志无密钥/聊天全文（`turn_start` 只记 `message_id/role`，发布只记哈希/长度）；`--capture-raw` 原样落 SSE（含聊天全文，`start_dev` 不传）；`data_dir` 含 checkpoint 内容 blob（撤销所需）。 | 低风险（登记） | §3-③/④ 登记；手册标注 |

---

## §2 已修清单（全部已验证）

| 改动 | 文件 | 验证 |
|---|---|---|
| `status_payload()`（有界实时状态） | `cui/producer.py` | `test_f38b_w99_observability.py` 4 passed |
| `f1_status.json` 周期(10s)+退出写 / `f1_events.jsonl` 告警追加 | `u0_cui_producer.py` | `sample_sinks.log`（坏快照样本：`f1_status.arm=S0`、events 含 `f1_load_failed`） |
| 红先证（无 sink→无盘上告警；有 sink→有） | `redfirst_w99.py` | `redfirst.json`：`red_is_absent_while_green_present=true` |
| `DEFAULT_F1_ARCH` 注释纠错（b3→b4） | `cui/f1_strategy.py` | 注释级；无行为变更 |
| 模块14 README 现状段（F1-v2/B4 + 观测文件 + runbook） | `模块14_崔判官系统/README.md` | 人工核对 |
| 运维手册 | `E15/RUNBOOK_F1.md`（+ 根 `E15/` 镜像） | 人工核对 |

**回归**（改动后重跑）：`w76 + w81 + w85 + w92 + w99 + wiring_s0 + wiring_f1` = **50 passed**（`regression_after_fix.log`）。S0 路径与 fail-closed 语义不变。

---

## §3 登记项（不能就地修 / 需裁决；附解锁条件）

| # | 项 | 性质 | 解锁条件 |
|---|---|---|---|
| ① | **producer 无重连/看护**：桥 flap（EOF）或 `--timeout 86400` 到点 → producer 退出，start_dev 不重启 → F1 静默停止 | 条件性运行缺口（非阻断，产品仍跑 S0/无打点） | 在 `start_dev` 加「producer 存活看护 + 有界重启」或 producer 内加 EOF 重连；需人类批准（改共享启动器/生命周期面） |
| ② | **回退非热生效**：改 `EUREKA_F1_DISABLE`/flag 后需重启 producer/栈 | 体验/运维缺口（非阻断） | 若需运行中一键关：producer 增 env/stop-file 轮询热切；需人类定需求 |
| ③ | **无显式文件权限硬化**：data_dir/快照/attestation 继承父 ACL，无 chmod/umask | 多用户环境风险（当前单用户 dev 可接受） | 多用户部署前对 `data_dir` 收紧 ACL（Windows icacls / POSIX 700） |
| ④ | **`--capture-raw` 落聊天全文** | 调试开关的敏感面 | 生产禁用（README/RUNBOOK 已标）；如需保留原始帧，增脱敏/短保留 |
| ⑤ | **共享核/桥 flap**（外部共享面可用性） | 不能在本支线修复（共享面只读） | 已在 `CLOSEOUT_W94 §4` 登记；解锁：共享面稳定后复跑长稳/干净窗口，本支线只做 attach + 本实例重启 |
| ⑥ | **ARM 弱内存序**：B4 快照栅栏假设 x86 TSO | 不能在本支线验证/修复 | 已在 `CLOSEOUT_W94 §4` 登记；解锁：上 ARM 前加显式内存屏障（acq/rel）并用 ARM 实机复测 |

---

## §4 结论

- **运行缺口 = 有**：6 项登记（§3；其中 ⑤/⑥ 为外部共享面/平台项，已在 CLOSEOUT_W94 §4 登记），**均为非阻断/条件性**；**无阻断性运行缺口**。
- **关键告警可观测缺口 = 已修**（§2）：`f1_stale_q` / `f1_load_failed` / `f1_b4_failclosed` / `dropped` / `restart_count` / `snapshot_version` 现有实时落点（`f1_events.jsonl` / `f1_status.json`），查看方式见 `RUNBOOK_F1.md §5`。
- **回退验证 = PASS**：`EUREKA_F1_DISABLE=1→S0`、`--cui-arm S0`、`--no-cui` 三条路径均生效；S0 回归绿。
- **三值**：已确认（开关/默认值/时序/回归）；未闭合（§3-①② 需人类裁决）；当前不可判定（长时间真实桥 flap 下的生产影响，未在共享面主动制造）。
- **不宣称**：技术全绿 / 阶段闭合 / 产品结论。共享核/桥未触碰、未重启；未杀非自身 PID。

---

## §5 证据清单 / task_id 台账

| 文件 | 内容 |
|---|---|
| `switch_probe.json` / `probe_switches_w99.py` | 开关 wiring 实测（producer/start_dev flags、disable→S0、坏快照→S0、未知 arch→b3、快照版本匹配） |
| `w76_default_on.log` / `w81_b4.log` / `w85_gn004_fix.log` / `w92_hardening.log` / `wiring_s0_regression.log` / `wiring_f1.log` | 开关/回退/fail-closed/STALE_MAX 回归 |
| `w99_observability.log` / `sample_sinks.log` / `_sample/` | 新增可观测测试 + `f1_status.json`/`f1_events.jsonl` 样本 |
| `redfirst.json` / `redfirst_w99.py` | 红先证负向对照 |
| `regression_after_fix.log` | 改动后 50 passed |
| `E15/RUNBOOK_F1.md` | 运维手册 |
| `.trae/documents/20261202_模块14_W99运行可观测与runbook.md` | 变更档（rules-6） |

| 角色 | subagent_type | actual_agent_id（逐字） | 交付物 | 状态 |
|---|---|---|---|---|
| W99（本会话） | —（内联执行；单一审计写面，拆分会写冲突） | **当前不可判定**（本会话为被拉起方，未见自身 `task` 工具返回的 `ses_…`；由拉起方主线程捕获回填） | 本文件 + RUNBOOK + 修 + 证据 | 不宣称闭合 |
