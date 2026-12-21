# f27 · W7-1 B7 严格共享 5/5 live（offset-45 · 0 客户端窗口）

> **角色**：W7-1（f27 B7 严格 shared 5/5 live 叶）。**只做 live 取证**：不重启/不停止/不替换共享核 4096 / 桥 8770；不碰人类 Cherry 23333；不改 `public/**` / `current-note.md` / 用户 DECISION_SHEET / rules / 根 AGENTS / 产品码。
> **写面**：`test_reports/f27/w7_1/**` + 本文件 + `test_reports/instances/OFFSET_REGISTRY.md`（append 领用/释放行）。
> **日期**：2026-11-08。
> **闭合声明**：**本叶不宣称 f27 / C9 / CP1–CP4 / CP5 / CP6 闭合，不代签 `[V]`**。本叶产出 = **B7 稳定门「共享 8770 单窗口 5/5」的严格机器证据**；CP-V-Value 仍须 r9 live 重取 + 人类 `[V]`。

## 四锚已读（强制记录）

| 锚 | 路径 | 读取 |
|---|---|---|
| spec.md | `.trae/specs/f27-agent-cluster-tree/spec.md` | **全文已读**（473 行，2026-11-08 本轮执行前） |
| topology.md | `.trae/specs/f27-agent-cluster-tree/topology.md` | **已读**（前 533 行 + 门位/依赖/回退段；全 731 行结构面） |
| tasks.md | `.trae/specs/f27-agent-cluster-tree/tasks.md` | **已读**（前 300 行 + R1–R5 台账段） |
| checklist.md | `.trae/specs/f27-agent-cluster-tree/checklist.md` | **已读**（§一–§七 CP/双通道/检查点段） |
| note.md（非第五锚） | `.trae/specs/f27-agent-cluster-tree/note.md` | 继承 S-B5/S-B7/S-B7b 记录；本叶未整读 |

读取时间：2026-11-08 08:10–08:13。另读：`ledger/{s_b5_package,s_b7_package,s_b7b_cp12_brief}.md`、`s5-finalization/ledger/branch_gap_audit.md` f27 段、`test_reports/_harness/README.md`、`test_reports/f37/b7/run_20261104/{README.md,probe_b7_five.py,GATE_PACKAGE.json,f27_cp_v_value_prereq.json}`、`STARTUP.md`、`OFFSET_REGISTRY.md`。

**四锚已读：spec.md / topology.md / tasks.md / checklist.md**（2026-11-08 08:10–08:13，D:\eureka_agent\.trae\specs\f27-agent-cluster-tree\）。

---

## 〇、结论速览

| 项 | 结果 |
|---|---|
| 8770 客户端门 | 严格窗口 **sseClientBusy = 0**（采样 6×0；无 established peer）；仅 bridge 自身 pid 24132 |
| 共享面 | 核 4096 pid **9892** / 桥 8770 pid **24132** / 人类 Cherry 23333 pid **16492** —— **前后 owner 不变，零重启** |
| offset 45 | 已登记（08:14）→ 已释放（08:21）；5218/9378/23378 全 closed |
| F40 入口 | 全部 case 经 `test_reports/_harness/test_entry_adapter.py`；未直跑探针 |
| 红先证 | `--selftest` PASS（RED 5/5 败 / 空洞第二趟 = B7-2 当前不可判定 / GREEN 5/5 过） |
| **B7 严格 5/5** | **两跑连续 PASS**（run2 / run3，各 74.5s）；五项均「已闭合」，B7-4 = **strict_zero_client 分支**（非替代覆盖） |
| 六值 | selftest PASS；run1 **STALL**（测试器械缺陷 D-T4，非产品红）；run2/run3 **PASS** |
| 残余 | CP-V-Value 仍人类门；共享桥源码漂移 caveat；run1 器械缺陷已登记 |
| wall | case ≤120s（实测最长 74.641s）、whole ≤300s（实测 74.65s）、stall 30s、wrapper 硬墙 110s；无超墙 |

---

## 一、0 客户端门（先判后跑）

| 时刻 | sseClientBusy | 说明 |
|---|---|---|
| 执行前（precheck 08:14:30） | **0** | 仅 bridge 24132 监听；4096/8770/23333 均 OPEN，owner 分别为 9892/24132/16492 |
| dev-45 启动后（preflight 08:14:58） | **1** | **dev-45 自身**（electron 30280 + network service 39052）建立 SSE；30s 稳定复采仍 1 |
| dev-45 停止后（08:17 起 30s 采样） | **0**（15/15 采样） | 8770 无任何 ESTABLISHED peer；仅 bridge 自身 |
| 严格 run2 quiet 窗 | **0** | `sseClientBusySamples=[0,0,0,0,0,0]`；`sseClientBusyQuiet=0` |
| 严格 run3 quiet 窗 | **0** | 同上 |
| 两跑结束（08:21） | **0** | 无残留客户端 |

**关键事实（偏离登记，非静默）**：**dev-45 一旦 attach 即为 8770 的 SSE 客户端**（sseClientBusy 0→1），因此「dev-45 存活」与「严格 0 客户端」不可同时成立。为使严格判据成立，本叶在 **preflight 取证后、严格测量前**按自起 launcher **PID 19104 树 `/T /F`** 受控停止 dev-45（未按名/端口模糊杀），保留 offset 45 领用至收尾，再于真 0 客户端窗口跑 B7。**未用「组合证据」或「替代覆盖」冒充严格 5/5。**

---

## 二、offset 45 与 preflight

- **领用**：`OFFSET_REGISTRY.md` append（2026-11-08 08:14），计划端口 vite 5218 / cdp 9378 / api 23378；领用前三口实测 closed。
- **启动**：`python start_dev.py --no-kill`（`EUREKA_SPECTRUM_OFFSET=45`，无窗旗标），launcher pid 19104；13.1s 三口全 OPEN。
- **preflight（08:14:58）**：
  - 实例归属：`runtime_ports_dev-45.json` = `{vite:5218, cdp:9378, api:23378, kernel:4096, bridge:8770}`，`instanceTag=dev-45`，`source=lease`；
  - 端口三源对账：端口谱（base+45）== `runtime_ports` == 实际 LISTEN owner（5218:[29752] / 9378:[30280] / 23378:[30280]）；
  - agent API：`http://127.0.0.1:23378/health` → **200**；`/v1/agents`、`/v1/models` → 401（鉴权必需，端点存活）；
  - eureka model：核配置 `agent.eureka.model` 未设 → 回落默认 **Cherry-deepseek/deepseek-flash**（真实 provider）；
  - UI 开关/路由/输入框：**设计内 N/A**——B7 为 out-of-band 桥注入（R-04#1），不以 UI 点选作为证据；
  - 资源：avail 9456MB（≥6144）；vite node RSS 2478MB / electron 410MB；
  - 共享面：**只读 attach**，不绑定、不重启（`preflight.json` / `preflight_notes.json`）。

---

## 三、B7 五项逐项（严格共享窗口）

> 判据源：`f37-b7-reconcile-overhaul/spec.md:169`。探针：`test_reports/f37/b7/run_20261104/probe_b7_five.py`（未修改）。全部经 F40。

### 3.1 红先证（先证能红）

`--selftest` → `{red_ok:true, vacuous_second_ok:true, green_ok:true, ok:true}`：RED 反事实五项全败；空洞第二趟 → B7-2「当前不可判定」；GREEN 正向全过。**判据非恒真。**

### 3.2 run2 / run3 严格 5/5

| 项 | 判据 | run2 | run3 |
|---|---|---|---|
| **B7-1** 单趟 <2000ms | trip 最大耗时 | **44ms 已闭合** | **43ms 已闭合** |
| **B7-2** 第二趟 append=0 | emitted=0 且 ledgerDelta=0 | **emitted=0 / ledgerDelta=0 已闭合** | **同上 已闭合** |
| **B7-3** 回合 CPU 峰值 <30% 且回落 | 1s 滚动窗 | **bridge 3.12% / worker 4.68%**；quiet 0.6%/0.9% → 已闭合 | **3.12% / 6.24%**；quiet 0.4%/0.8% → 已闭合 |
| **B7-4** 0 客户端 CPU <1% | 严格 0 客户端 | **sseClientBusy=0**；quiet 0.6%/0.9% → **已闭合（strict 分支）** | **sseClientBusy=0**；quiet 0.4%/0.8% → **已闭合（strict 分支）** |
| **B7-5** healthz 200（p99<100ms） | 8 次采样 | **8/8，p99 22.881ms 已闭合** | **8/8，p99 24.036ms 已闭合** |

**器械自检（两跑均成立）**：`sessionId` 非空、`promptStatus=200`、`injectionFound=true`（核侧可检索 `b7probe:<sid>`）、`turnCompleted=true`（finish=stop）、第二回合完成、`tripsGrew=true`、bridge/worker PID 全程稳定（24132 / 34316 且与 status 一致）、healthz 采样 ≥5。

- run2 会话 `ses_e477aca57ffeHC42OazRxYOOCM`；run3 会话 `ses_e47797c3bffeAh5fvXWRpR1yNA`。
- trips：2880→2882（run2）、2882→2884（run3）；watermark 10912 不变（第二趟零 append 的佐证）。

### 3.3 六值（F40）

| case | 六值 | wall | 说明 |
|---|---|---|---|
| b7-selftest | **PASS** | 0.543s | 红先证两跑 |
| b7-shared-strict-run1 | **STALL** | 30.391s | `stall_no_heartbeat:30.0s`——探针只在结束时打印、无心跳，被适配器 30s stall 墙终止。**测试器械缺陷 D-T4，不判产品红**（该轮 trips 已增长，回合实际完成） |
| b7-shared-strict-run2 | **PASS** | 74.525s | 严格 5/5 |
| b7-shared-strict-run3 | **PASS** | 74.641s | 严格 5/5（复跑） |

**run1 处置**：新增 `run_b7_with_heartbeat.py` 包装（探针零修改）：重定向子进程输出、按 `TEST_WALL_PROGRESS_FILE` 发 `PROGRESS` 心跳、自带 110s 代码级硬墙与 PID 树清理、原样转发探针 stdout 与退出码。run2/run3 均经该包装 + F40。

---

## 四、共享面（前后一致 / 零重启）

| 面 | 执行前 | 执行后 | 变更 |
|---|---|---|---|
| 核 4096 | pid 9892（lease ready, generation 2, guard 9812, `/api/health` 200） | pid 9892（同一 lease） | **无** |
| 桥 8770 | pid 24132（kernelChannel=up） | pid 24132（kernelChannel=up） | **无** |
| 桥 b7 worker | pid 34316（state=running） | pid 34316 | **无** |
| 人类 Cherry 23333 | pid 16492 | pid 16492 | **无** |
| 重启/替换/停止 | — | — | **0 次** |

**源码漂移 caveat（登记，不改运行态）**：桥进程启动于 **2026-11-08 06:27:21**，而 `modules/模块0_核适配层/u0_http_bridge.py` mtime = **06:55:30** ⇒ 运行中的桥**不是当前源码 head**。按 TK-6 未重启；严格 5/5 的语义 = **对运行实例的验收**。若须按源码 head 验收，需共享面重启（协同 + 人类），不在本叶范围。

---

## 五、清理 / 回退 / wall

| 项 | 值 |
|---|---|
| 清理 | 自起 launcher **19104** PID 树 `taskkill /T /F`（仅自身树；未按名/端口模糊杀）；三口 5218/9378/23378 全 closed；无残留 dev-45 进程 |
| offset | 已 append 释放行（2026-11-08 08:21） |
| 共享面 | 收尾 owner 不变（4096=9892 / 8770=24132 / 23333=16492） |
| wall | case ≤120s / whole ≤300s / stall 30s；实测 case 最长 74.641s、whole 74.65s；wrapper 硬墙 110s；审批 `--approved-overrun --approval-ref W7-1-B7-strict-shared`；**无 TIMEOUT / 无超墙** |
| 资源 | avail 全程 ≥9456MB（≥6144）；探针进程 RSS 未超 1GB；无可见窗 |
| 回退 | 删除 `test_reports/f27/w7_1/**` + 本文件 + registry 两行；无产品/契约/共享面副作用 |
| 闭合 | **无**；f27 / C9 / CP1–CP4 / CP5 / CP6 均未闭合 |

---

## 六、残余与接续

| # | 残余 | 性质 | 去向 |
|---|---|---|---|
| R1 | CP-V-Value 仍未闭合 | **前置部分满足**：B7 严格共享 5/5 已取得；仍缺 r9 live 重取 V2a/V2b/V3/V4 + 人类 `[V]` | 主线程 / 人类 |
| R2 | 共享桥源码漂移 | 环境事实（运行态 ≠ 源码 head） | 若须源码 head 验收 → TK-6 协同 + 人类 |
| R3 | run1 STALL | 测试器械缺陷 D-T4（探针无心跳） | 已用包装修复；探针本体未改（改探针须另批 + 红先证） |
| R4 | dev-45 在测量前被停 | 由「dev 本身就是 8770 客户端」导致；已登记偏离 | 已在 §一 披露；若需「dev 在场」的 B7 变体，须另定判据 |
| R5 | f27 锚点未登记 2.0.0 / run-turn ERRATA | 锚点漂移（S-B7 已列 E-01~E-09） | f27 owner |

**接续入口（按序）**：① 人类裁 CP-V-Value（B7 前置已满足 → 可启动 r9 live 重取）；② r9 V2a/V2b/V3/V4 live；③ CP-V-Value GN-004（按需）+ 人类 `[V]`；④ CP1–CP4 重签（B7b 静态 + 本叶 live 子集）；⑤ CP5 坐签③。**CP5 / CP6 不得在本叶之后被宣称闭合。**

---

## 三段交接（rules-5）

### (1) 工程过程

1. 读 f27 四锚 + note 继承记录、`s_b5/s_b7/s_b7b` 包、`branch_gap_audit` f27 段、F40 README、f37 B7 探针与证据包、STARTUP、OFFSET_REGISTRY。
2. 机判 8770 客户端 = 0（仅 bridge 24132）；登记 offset 45；起 dev-45（13.1s 三口就绪）；preflight（端口三源 + agent API 200 + 模型 + 资源）。
3. 发现 dev-45 自身为唯一 SSE 客户端（0→1）→ 登记偏离；preflight 后按 PID 树停 dev-45；复采 0 客户端 30s（15/15）。
4. F40：selftest（红先证）→ run1（STALL，器械缺陷）→ 加心跳包装 → run2 / run3 严格 5/5 PASS。
5. 复核共享面 owner 前后一致；清场 + 释放 offset 45；产出证据与本文。

### (2) 交接状态（三值）

| 项 | 三值 |
|---|---|
| B7 严格共享 8770 单窗口 5/5 | **已取得（两跑 PASS，0 客户端）** |
| 共享面未重启/未替换 | **已证（owner 前后一致）** |
| offset 45 | **已释放（三口 closed）** |
| CP-V-Value | **未闭合**（缺 r9 live + 人类 [V]） |
| f27 / C9 / CP1–CP4 / CP5 / CP6 | **未闭合、不可终签** |

### (3) 最终结果 / 证据索引

- `test_reports/f27/w7_1/SUMMARY.json`（聚合）
- `precheck.json` / `preflight.json` / `preflight_notes.json` / `cleanup.json` / `sse_sample.json` / `readiness_poll.json`
- `f40_selftest/**`、`f40_live_run1/**`（STALL）、`f40_live_run2/**`、`f40_live_run3/**`
- `runs/shared_strict_run2.json`、`runs/shared_strict_run3.json`（探针原始记录含 verdict/selfcheck/cpu/sse）
- `run_b7_with_heartbeat.py`（心跳包装）、`dev45_launcher.py`、`env_probe.py`

---

*W7-1（f27 B7 严格 shared 5/5 live 叶）| 2026-11-08 | 未重启/未停止/未替换共享核 4096 / 桥 8770 / 人类 Cherry 23333 | 未写 public / current-note / rules / 根 AGENTS | 不自宣闭合*
