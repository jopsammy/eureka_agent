# f38-b W5 · 独立复核报告（独立复核叶 · 只读批判性核对）

> **角色**：独立复核叶（同一会话，独立于执行组）。**不做**实现、修复、裁定、宣称闭合。
> **对象**：`test_reports/f38/f38b_w5_trace_20261124T154806Z/`、`f38b_w5_fixture_20261124T154836Z/`、`execution/E3/TRACE_ACQ_REPORT.md`、`execution/E3/FIXTURE_V3_PREREG.md`、`bench/f38b/fixture_v3.py`、`GROUP_CONTRACT §4`、`E2/J_FROZEN.md`、DUT `sandbox/undo_turn_e2e/rd_trace_w5/`。
> **写面**：本文件（唯一）。未改 `.trae/**`、`modules/**`、`public/**`、`current-note.md`；未启动实例、未碰共享核/桥、未调用 `question`。
> **claim 上限**：只判"真实性/计数/provenance/共享面/先冻结后跑/红线/风险"，**不**构成 G3 / 产品结论 / 策略有效 / 九成 / causal。
> **生成时间（UTC）**：2026-11-24T16:09:51Z

---

## §0 召回记录（每节点点名；未点名 = 未召回）

> 我是谁：**独立复核叶**（同一会话，上级链指定为叶；不建代表、不主持协商、不裁定、不宣称闭合、不升格中层）。本任务未向下委派。

| 节点 | ① M4-ringofamphoreus | ② TSL=cross-branch-coordination | ③ lelouch（G0） | 产物/证据落点 |
|---|---|---|---|---|
| N1 读入 | 叶：只读被复核物 + 只写自身写面 | 卡4 只读供料叶：I-1 锚点先行；无涉争面 | 叶：判闭合/接口/验收；"自算≠独立验证"⇒ 自己 stat/sha/数 | 本文件头 + §1 |
| N2 复算 | 只读复算，不自闭合 | 证据带路径 | 多源核对 → 先复算再判 | §2–§4 |
| N3 端口/冻结/红线 | 给判据与三值，不裁 | 逐条判据；现态不可回溯处标"不可判定" | 结论交 group lead 复核 | §5–§7 |
| N4 收口 | 交回，不宣称 G2–G7 | I-7 各锚其锚 | 叶：交付物+证据+未闭合+回退 | §8 |

---

## §1 依据与复算方法

- `J_FROZEN.md` body SHA 复算 = `sha256:4d78a70f…de571`（**与声明一致，未改**）。
- `FIXTURE_V3_PREREG.md` 冻结 body SHA 复算 = `a7a2c6adc1b51e7cb25971b86e87f244dbfe63093e770b2a00910ea6bf504328`（**与声明一致**）；`fixture_v3.py` 内 `PREREG_SHA256` 常量 == 同值。
- 复算：Python 独立读 `*_trace.jsonl`/`records_live_s0.jsonl` 计数、字段、时间/序号自洽、逐窗 tools 直方图；`os.path.getsize` 独立 stat DUT 文件；sqlite 直查 `kernel/truth_eureka.db`；`hashlib.sha256` 独立算 10 个 provenance 文件；现态 `Get-NetTCPConnection` 查端口；`Get-Process` 查 pid。

---

## §2 Q1｜trace 是不是"真的"

**结论：真采集（live-optin 真实 provider 调用 + 真实落盘 + 真实核事件），非伪造、非复制合成；但"真实 CUI"措辞与 bytes 口径有保留。** 三值 = **真（附保留）**。

逐项：

1. **§4 字段齐备**：9 条 `records_live_s0.jsonl` 的 15 键 **无缺**（`_s4_missing=[]`）；`arm_id` 全 `S0`、`decision_rule=idle`、`seed=7`、`propensity=null`（非 S3 合法）、`decision_event=window_close`。**齐**。
2. **时间戳/序号自洽**：8 个 trace 会话，`ts` 非单调=0、`seq` 非单调=0、`window_index` 随 seq 非单调=0（按会话）。**自洽**。
3. **与 DUT 落盘对账（自己 stat）**：见下表 **byte 口径不一致（预期内但须登记）**：

| run/session | 记录 `bytes`（累计逻辑） | 磁盘真实 size（我 stat） | 一致? |
|---|---:|---:|---|
| smoke sid_a15455 | 2560 | 1710 | 否 |
| round1 sid_63cf | 3940 | 1300 | 否 |
| round1 sid_ab67 | 3870 | 1300 | 否 |
| round2 sid_c8c0 | 2570 | 1300 | 否 |
| round3 sid_9b18 | 2532 | 1360 | 否 |
| round3 sid_710d | 2560 | 1310 | 否 |
| round4 sid_caf6 | 3900 | 1320 | 否 |
| round4 sid_d24b(w1) | 2550 | 1220 | 否 |
| round4 sid_d24b(w2) | 0（counted=false） | 无文件 | — |

> **口径说明**：记录 `bytes` = **累计逻辑写量**（trace 内 `write.bytes_logical` 求和，如 1220+1410+1310=3940），**不等于**磁盘文件的最终物理 size（~1300B）。`w5a_driver.py` 的 `verified` 只做 **`os.path.getsize(...) > 0`**（我查源码 L285–288），**不做字节相等/哈希核对**。所以"trace 声称的 bytes_logical == 磁盘真实 size"→ **否**（两者本就不同口径）；"文件落盘且 size>0"→ **是**。报告 §3 亦只称"文件 size>0、~1300B"，未谎称相等，但"`counted⟺persisted∧verified`"里的 verified **弱于**字节核对。
4. **核 truth DB 对账（sqlite 直查）**：`truth_eureka.db` → `event`=**271**、`event_sequence`=**13**、`event_run_terminal`=**13**、`aep_lease`=**13**，**与报告逐字一致**。第三源成立。
5. **伪造/复制合成迹象**：live `session.model=Cherry-deepseek:deepseek-v4-flash`、8 个真实 `sid_*`；W4 fixture `model=deepseek:deepseek-flash`、`sid_fixtureA/B`；**无任何 trace 行与 W4 合成行逐字相同**（False）。**非复制合成**。

**保留**：① 标题「**真实 CUI** trace」措辞偏大——据报告 §5，stock `opencode.exe serve`（真 CUI）回放失败（409 TX_REPLAY_GAP）后，**改用 prokaryon python 核（`server.py`）直连 `api.deepseek.com`** 采集；这是**真实 provider 调用**，但**不是 Cherry 产品 CUI 路径**。② sessions 口径：报告 `sessions=9`（=创建数），trace 可见**去重 8**（round2 一个会话 `sess_sid_7d5bc19c…jsonl` 为 0 字节、无事件）。报告 §4 已诚实登记 round2 残差。

---

## §3 Q2｜计数复算 + 每窗 tools 分布

**结论：聚合写入计数逐项一致；但"每窗 ~7 tools"目标**不成立**（众数 2–3，仅 1/9 窗达 7）。** 三值 = **计数一致；tools≈7 不达标**。

独立计数 vs 报告：

| 量 | 报告 | 我复算 | 一致 |
|---|---:|---:|---|
| trace_events（trace 行合计） | 38 | 38 | ✔ |
| successful_writes（reversible=True 且 bytes>0） | 19 | 19 | ✔ |
| rejected/denied writes（reversible=False） | 0 | 0 | ✔ |
| checkpoint_emitted | 8 | 8 | ✔ |
| §4 records | 9 | 9 | ✔ |
| sessions | 9 | 9（创建）/ 8（trace 去重） | ✔（口径差：round2 空会话语义） |
| windows（(sid,win_index) 去重） | 9 | 9 | ✔ |

**每窗 tools 直方图（我独立数，tool-call 步 = `step.tool_call_id != null`；共 9 窗）**：

| tools/窗 | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 窗口数 | **1** | 0 | **3** | **2** | **1** | 0 | **1** | **1** | 0 |

（逐 run：smoke=3；round1=4 与 7；round2=6；round3=2 与 2；round4=3 与 2；另 round4 `sid_d24b` 第 2 窗=0 tools/`rec.bytes=0/counted=false`。）
- **中位=3、均值≈3.22**（8 个非空窗均值 3.625）；**仅 round1 一个窗达 7**（另 round2=6）。
- **判定：远未达「~7 tools/窗」**。报告 §1 把 smoke 规格写作「~7 tools」并列 `PASS`，但 **smoke 实测仅 3 tools**——此为**具体数值层面的过度声称**（见 §7）。W5 trace 的 tools/窗分布（2–3）也**不匹配**真实 CUI 的 `tools_per_turn`（RD run1 median 7），即不满足 REPLAY_SOURCE_SURVEY 所说"生产规模、宽 tools 分布"的补齐诉求。

---

## §4 Q3｜provenance（sha256）+ 模型解析链

**结论：10/10 code sha 全部独立复算一致；实际 provider 模型 = `deepseek-flash`（trace 记的是契约别名 `deepseek-v4-flash`，可接受但非字面）。** 三值 = **一致**。

独立 `hashlib.sha256` vs manifest 声明：

| 文件 | 独立实算 | 声明 | 一致 |
|---|---|---|---|
| w5a_driver.py | a8be644f…0146 | 同 | ✔ |
| pilot_driver.py | 6d171b62…a0d4 | 同 | ✔ |
| trace_collector.py | a458912e…1489 | 同 | ✔ |
| opencode.exe | 49e415c4…015c | 同 | ✔ |
| bridge/u0_bridge_standalone.py | e49cbb1b…c77a | 同 | ✔ |
| bridge/u0_http_bridge.py | 55c17afd…2478 | 同 | ✔ |
| bridge/u0_kernel_adapter.py | dcaac1c2…74cf | 同 | ✔ |
| kernel server.py | 5da7d207…c605 | 同 | ✔ |
| kernel model_runner.py | 136e3432…a989 | 同 | ✔ |
| provider_contract.json | f065b476…3345 | 同 | ✔ |

**模型解析链**：`provider_contract.json` → `Cherry-deepseek.models["deepseek-v4-flash"]="deepseek-flash"`、`base_url=https://api.deepseek.com/v1`；`kernel_prokaryon_report.provider_model_actual="deepseek-flash"`；`preflight.bridge.default_model="Cherry-deepseek:deepseek-flash"`；trace `session.model="Cherry-deepseek:deepseek-v4-flash"`（**契约模型键/别名**）。⇒ **实际模型 = `deepseek-flash`**（契约 + 核报告双证）。**alias 可接受**（consumer 依 provider_contract 解析），但（a）trace 字面**不是** `deepseek-flash`；（b）preflight 的 `default_model` 写 `deepseek-flash`、trace 写 `deepseek-v4-flash`，**两处字面不一致**（解析到同一 actual，属小瑕疵）。

---

## §5 Q4｜有没有碰共享面

**结论：现态可验证「私有端口空闲 + Cherry 未动」；未发现重启/替换共享核/桥的迹象；但 `runtime_ports*.json` 缺失、"run 期未碰共享"不能回溯独立证明。** 三值 = **现态一致 / 回溯不可判定（无红旗）**。

- 私有端口：`bridge_instance.json` → bridge=**24811**、`kernelBaseUrl=http://127.0.0.1:24810`；`kernel_prokaryon_report.port=24810`。与 manifest/清理一致。
- **现态**（我此刻查 `Get-NetTCPConnection`）：监听中只有 **23333 pid=10524（Cherry Studio，仍存活）**；**24810 / 24811 / 4096 / 8770 均未监听** ⇒ 「24810/24811 现 FREE」「Cherry 23333 pid 10524 未动」**现在可验证成立**。
- `test_reports/runtime_ports*.json`：**未找到**（无此文件）⇒ 无法做那一路对账，只能以现态监听为准。
- 重启/替换共享：`cleanup_report.shared_stack={restarted:false,killed:false}`，且现态 4096 无监听（当前无共享核）；无 restart/replace 迹象。但"**run 期**未碰共享核/桥"属**回溯**，现态无法独立证明 ⇒ **回溯不可判定**（无反面证据，无红旗）。

---

## §6 Q5｜fixture v3「先冻结后跑」是否成立

**结论：成立（机械证据充分；v3 结果 matches_prereg=True 复算一致）。** 三值 = **成立**（附"同机制复现、非独立样本"）。

时间点（UTC）：

| 事件 | 时间 | 证据 |
|---|---|---|
| `fixture_v3.py`（含 `PREREG_SHA256=a7a2c6ad…`） | **15:47:55** | 文件 mtime + 源码常量 |
| W5 fixture run（生成器实跑） | **15:48:36–38** | `f38b_w5_fixture_20261124T154836Z/**` mtime |
| `FIXTURE_V3_PREREG.md` | **15:49:06** | 文件 mtime（**跑后**，因 §4 结果追加；§4 明确"不进入冻结 body"） |

- **冻结 body SHA 复算 = `a7a2c6ad…`（== 声明）**；生成器在 **跑前 41s（15:47:55 < 15:48:36）** 已固化同值 `PREREG_SHA256` ⇒ **冻结 body 于跑前已存在**，`.md` mtime 晚于 run 只因跑后追加 §4。**先冻结后跑成立**（自证型 + 机械一致）。
- **参数逐字一致**：`fixture_v3.py` 的 `WINDOW_LAYOUT_V3`（A: w1=2,w2=None,w3=3,w4=None,w5=1；B: w1=1,w2=None,w3=2,w4=3,w5=None）与 `INJECT_SEQS_V3=(3,5,9,17,23,29,33)`、`SEEDS=(0,1,2)`、`D_GRID=(1,2,5,10)`、5 灾类 —— **与预注册 §2 [F3]–[F9] 逐字一致**。
- **`matches_prereg=True` 复算**：从 `grid_v3.json` 独立取 crash：d=1 S0=**0.285714** / oracle=**1.0** / Δ=**0.714286**、CI=**[0.52381,0.904762]（下限>0）**；d=2/5/10 S0=**0.714286**；storage_window d=1 S0=0.285714/oracle=0.714286。⇒ **P1/P2/P3/P4 与预注册一致；F-a/F-b 未触发**。`compare_w3_w4_v3.json prereg_checks.matches_prereg=true` **可复现**。
- **保留（如实）**：v3 与 W4 **点估计逐字相同**（同结构：含无成功写窗 + 首窗内部灾点，n=21）——是**同机制探索性复现，非独立随机样本**；预注册 §4 已自陈，**不得**据此升级为"普遍区分力/稳健/G3"。

---

## §7 Q6｜红线核对

| 红线 | 是/否/不可判定 | 证据 |
|---|---|---|
| 改过 `J_FROZEN` / 阈值 / 产品默认 | **否** | `J_FROZEN` body sha 仍 `4d78a70f…de571`；`GROUP_CONTRACT` mtime 14:22:57（W5 窗 15:48–16:02 未再动）；bench `fixture.py`/`smoke_outcome.py`/`arms`/`inject`/`oracle` 均 mtime ≤14:29（W5 窗内**无既有文件改动**，仅**新增** `fixture_v3.py` 15:47:55）；`cui/strategy_arms.py` 默认仍 `enabled=False, arm=S0`（mtime 13:59 未动）。 |
| 把 probe-scale 说成生产规模 | **否（诚实，但标题偏大）** | 报告明写「probe-scale（每窗 1 文件 ~1.3KB、2 会话/轮），**非生产规模**；远不是 G3」。**但**标题「真实 CUI trace」与 §1「~7 tools」PASS 有**措辞/数值夸大**（实际 prokaryon + smoke 3 tools，见 §2/§3）。 |
| 把合成/采集结果当 G3 或产品结论 | **否** | `TRACE_ACQ_REPORT`：trace 采集=PASS（仅采集规格），G3/策略/九成/causal=**NOT_RUN**；fixture 报告 `product_conclusion=NOT_RUN`、`is_g3_evidence=false`、`claim=instrument-screening-exploratory`。 |
| 走适配器 + 显式标"非 MDLT 正式证据" | **是** | 各 run 有 `adapter/*/summary.json`（P0–P3、exit 0、orphans 0）；**`mdlt_gate="off"`、`manifest=null`** ⇒ 非正式 MDLT；报告标「通道A采集（非 MDLT 正式证据，recipe 未注册）」。**已显式标注**。 |
| 写入禁写面（public/**、.eureka/**、.opencode/skills/**、current-note.md、modules/模块0_* 源码） | **否（未发现 W5 写入）** | `public/` 最新 11-19、`.opencode/skills/` 最新 12:29、`current-note.md` 04:07、`模块0` **源码 .py** 最新 14:12（均早于 W5 窗）；`模块0` 仅 `data/b7/status.json|trips.jsonl` 在窗内更新（**运行时数据，非源码**）。`.eureka/` 15:52:28 有 `F702/…face-tasks.md`（在窗内、但属 F702 spec，非 W5；不可归因于本叶）。 |

> 附带发现（非红线）：① `whole_wall=120.0` 是**上限**、`wall_actual_total` 才是实际（32.5–41.4s），字段语义易混；② abandoned stock `opencode.exe` **pid 29400 未列入 cleanup killed 清单**（现态已 not-alive，无当前孤儿，但清理台账不完整）；③ 9 窗含 **1 个 0-tool 空窗**（round4 `sid_d24b` w2，`rec.bytes=0/counted=false`）与 round2 空会话语义。

---

## §8 Q7｜最重要剩余风险 + 最可能自欺之处

**#1（最重要）：`真实 CUI trace` 名不副实——实为 prokaryon 核直连 deepseek 的 live trace，且每窗 tools(2–3)远低于真实 CUI(~7)，因此它并不闭合 REPLAY_SOURCE_SURVEY 所要求的"真实 CUI / 生产规模 / 宽 tools 分布"缺口。**
- 证据：报告 §5 自陈 stock opencode.exe(真 CUI) 回放 409 失败 → 改 prokaryon `server.py` 直连 `api.deepseek.com`；§3 逐窗 tools 直方图众数 2–3、仅 1 窗达 7、smoke=3；`sessions` 9（创建）/8（trace）；RD run1 真实 CUI 的 `tools_per_turn` 中位 **7.0**。
- 后果：下游若据"真实 CUI trace 已采到"推进 G3/回放一致性，会把"prokaryon 替代路径 + 窄 tools 分布"当作"真实 CUI 代表样本"，即**用机制可行的替代路径冒充方法学目标**。

**最可能自欺之处**：把"机械规格达标（≥8 窗、successful_writes>0、§4 齐、three-source 自检）" → 滚成"采集 PASS、可作后续输入"，同时**回避两点**：(a) smoke「~7 tools」目标实际=3 tools 却仍列 `PASS`（数值夸大）；(b) 「CUI」实为 prokaryon 直连（路径替代）。这是"满足可测子项即宣称目标达成"的典型自欺——诚实的部分是 §5 披露了替换与 probe-scale，不诚实的部分是标题/§1 的"真实 CUI / ~7 tools"框架。

---

## §9 三值交接

- **(1) 过程**：N1 读入（TRACE_ACQ_REPORT / run_manifest / PREREG / grid_v3 / driver / 端口·pid 现态）→ N2 从零复算（38 行/19 成功/0 拒绝/9 记录/8 窗、§4 字段、时间序号、逐窗 tools 直方图、DUT stat、truth DB 271/13/13/13、10× sha256）→ N3 端口现态 + orphan + 冻结时序 + 红线 mtime 核对 → N4 成文。
- **(2) 交接状态**：Q1=**真（附 CUI/bytes 保留）**；Q2=**计数一致、tools≈7 不达标**；Q3=**10/10 一致、actual=deepseek-flash**；Q4=**现态一致/回溯不可判定（无红旗）**；Q5=**先冻结后跑成立**；Q6=**红线未违反（措辞/台账小瑕疵）**；Q7=见 §8。**本叶不宣称 G2–G7 / 全局闭合。**
- **(3) 结果**：见 §2–§8。报告唯一写面 = 本文件。

### 关键复算表（总）

| 项 | 报告值 | 我的值 | 一致 |
|---|---|---|---|
| trace 行 / 成功写 / 拒绝写 / checkpoint / records | 38 / 19 / 0 / 8 / 9 | 38 / 19 / 0 / 8 / 9 | ✔ |
| sessions | 9 | 9（创建）/ 8（trace 去重） | ✔（口径） |
| windows | 9 | 9（含 1 空窗） | ✔ |
| truth DB event/seq/terminal/lease | 271 / 13 / 13 / 13 | 271 / 13 / 13 / 13 | ✔ |
| 10× provenance sha256 | （声明） | 全等 | ✔ 10/10 |
| J_FROZEN body sha | 4d78a70f…de571 | 同 | ✔ |
| FIXTURE_V3 body sha | a7a2c6ad…4328 | 同 | ✔ |
| v3 crash d=1 S0/oracle/Δ/CI | 0.285714 / 1.0 / 0.714286 / [0.52381,0.90476] | 同 | ✔ |
| v3 crash d≥2 S0 | 0.714286 | 0.714286 | ✔ |
| record.bytes vs disk size | ~1300B（文件）| 记录 3940 等 ≠ 磁盘 1300 | 口径不同（非相等） |
