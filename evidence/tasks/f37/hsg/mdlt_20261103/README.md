# f37 · MDLT 补齐叶（H-13d live / C-HSG-16 live / H-11 B 升级）

> **性质**：S5 f37 支线 **通道 B（MDLT）补齐批**。人类 2026-11-03：f37 若过饱和机械化与 MDLT 未都通过，就做干净；若只剩人类座签，登记到集中活测表。
> **口径**（AGENTS §4.13）：**提示词注入 → 真实 agent 行为 → 可观测结果逐环机判**；纯 UI 点选 / 本地静态 harness 不算 MDLT。
> **不代签**：本文件不宣称 F37 / H-14 / C-HSG-16 最终闭合；三值见下。

---

## 一、环境与装置

| 项 | 值 |
|---|---|
| offset | `EUREKA_SPECTRUM_OFFSET=25` + `python D:\eureka_agent\start_dev.py --no-kill` |
| 本实例端口 | vite **5198** / CDP **9358** / api **23358** |
| 共享面 | 核 **4096** = PID **25096**；桥 **8770** = PID **14112**（**attach 只读，未重启/未停**） |
| 人类 Cherry | 23333 **未启动**（全程未碰） |
| 资源门 | 启动前 avail **12.71GB**；运行最低 **10.64GB**（≥6144MB）；结束 **12.99GB** |
| 清理 | 按本实例端口 owner + `out-offset-25` 精确 PID 停止（未 `/T`、未按名）；5198/9358/23358 **closed**；4096/8770 owner 前后逐字一致（`cleanup.json`） |
| 写面 | 仅 `test_reports/f37/hsg/mdlt_20261103/**` + f37 四锚 append + s5 tasks / s5 registry / current-note；**未改** `public/**` / cherry / `modules/**` / `.anchors` / git |

---

## 二、总表（三值）

| 项 | 触发路径 | 机判判据 | 三值 | 证据 |
|---|---|---|---|---|
| **H-13d live** | dev-25 真实渲染页 → 原生 textarea setter + `input` + `Enter` → eureka 回合 | `session_messages_sent=1`、`product_turns_run=1`、核侧 user nonce + assistant + `read` 工具、DOM 回显；回合后 archive **86** / 五视图 **87/88/173/87/88**；受保护面不变 | **已闭合（机器面）** | `h13d_live.json`、`shots/h13d-live-*.png` |
| **C-HSG-16 S1** 真实注册 | 读 `.anchors` + H-05 分类 + 真实账本 | 当前 **92**（86 legacy + 6 新）；三桶 **62/12/12=86**；status **74/8/4**；账本 **10,357** 行 | **已闭合** | `chsg16_live.json.s1_registration` |
| **C-HSG-16 S2** 四边界信号链 | `signal_api.push` × `session_start/resume/pre_closure/pre_high_risk` | 真实输入上四边界各 **1** 次；卡含 `meaning/action`（活跃集空 → 单行 OK） | **已闭合** | `chsg16_live.json.s2_real_chain` |
| **C-HSG-16 S3** 非 OK 卡 | 真实锚点内容 + temp active closure 投影（**不写 `.anchors`**） | 四边界均 non-OK；items 含 `f37/b7::closure`；meaning/action 齐全 | **已闭合** | `chsg16_live.json.s3_non_ok_chain` |
| **C-HSG-16 S4** 零上下文模型 | product `task` → `general` 子代理（child `ses_e5d3f0267ffecM4hXuRSdSTFE1`，仅收到卡片 prompt） | 输出「**补齐 f37/b7::closure**」= 动作动词 + 目标 id | **已闭合** | `s4_zero_context_subagent.json` |
| **C-HSG-16 S5** 产品自动接线 | 静态扫描 `modules` + cherry main/renderer | `push_boundary` / `SignalService` 生产调用方 = **0** | **当前不可判定（产品缺口）** | `chsg16_live.json.s5_wiring` |
| **H-11 B** | 原本地静态 harness | 由 H-13d live + C-HSG-16 live 取代；harness 仅保留回归 | **不再是唯一证据** | 本 README §二 |

> **C-HSG-16 整体**：判据子项（四边界信号链 + 零上下文行动）**机器面已绿**；**S5 产品四边界自动触发未接线 = 机器缺口，不是人类活测**。

---

## 三、H-13d live 细节

**注入原文（`h13d_live.json.prompt`）**

```text
这是 f37 H-13d 真实产品回合探针（nonce=MDLT-F37-H13D-<ts>）。
请只做一件事，不要解释：用 read 工具读取文件 D:\eureka_agent\test_reports\f37\hsg\mdlt_20261103\probe_input.txt ，
然后在最终回复中原样输出该文件里的 nonce（形如 MDLT-F37-H13D-PROBE-INPUT），
并原样输出本消息里的 nonce=MDLT-F37-H13D-<ts>。
```

**逐环机判（从落盘证据机算）**

- 注入：`inject.ok=true`、`valueLen=245`、`inject_readback.has_nonce=true`；Enter 后 textarea 清空（`value_len=0`）。
- 核侧：会话 `ses_e6075213bffemCCvWDCnq4ohsb` 内本轮 user message 含 nonce；assistant 消息非空；`read` 工具调用命中 `probe_input.txt`。
- 产品：DOM `bodyHasNonce=true`；HSG overlay `source=archive`、**86 anchors / 1 cluster / 87 nodes**；五视图 **87/88/173/87/88**。
- 卫生：`.anchors` / `public` / `ui dist` / `live_snapshot` 前后 SHA256 一致；未新建 CDP 页面；端口 owner 稳定。

> **结论**：H-13d 的「只读 UI / 0 消息」缺口已消除；剩余仅人类观感/座签。

---

## 四、C-HSG-16 细节

### 4.1 真实注册（S1）

- 当前 `.anchors` JSON = **92**：86 legacy（H-05 分类）+ 6 新 handover 记录（`S2_步10/11`、`WP2_步1/11`、`current-note.md`、一条现状对齐锚点；均无 `anchor/v1` schema，`status=当前不可判定`）。
- legacy 三桶 = **62 placeholder + 12 unbacked + 12 legacy_open = 86**；status = **74 当前不可判定 / 8 未闭合 / 4 已闭合**；真实账本 **10,357** 行。
- **as-of 漂移（如实登记）**：H-13c producer 期望 86 → 当前 92 时 `load_inputs()` **正确 fail-closed**（`ANCHOR_COUNT_MISMATCH`）；H-05 `integrity_before.json` 对当前 legacy 字节另有 **8 文件 hash 漂移**、draft evidence hash 亦漂移。本批信号链改用当前注册 + 真实生产代码，不伪造 as-of 基线。

### 4.2 四边界信号链（S2）

`signal_api.push` 在 `session_start` / `session_resume` / `pre_closure` / `pre_high_risk` 各调用 1 次；真实活跃集为空 → 四张卡均为单行 OK（`meaning/action` 非空）。**边界确实发生**（计数 = 4，顺序与定义一致）。

### 4.3 非 OK 卡（S3）

用真实锚点文件（`E28_r2_webfetch-repro.json`）的内容构造 **temp active closure 投影**（`status=declared` / `asserted_status=未闭合` / authority=human），不写 `.anchors`。四边界卡均为 non-OK，items 含 `f37/b7::closure`，每项 `meaning/action` 齐全。

### 4.4 零上下文模型（S4）

- **路径**：product `task` 工具 → `general` 子代理（fresh context，无 Eureka system prompt）。
- **child**：`ses_e5d3f0267ffecM4hXuRSdSTFE1`（parent `ses_e6075213bffemCCvWDCnq4ohsb`，title `zero-context card test (@general subagent)`）。
- **child user prompt**：仅卡片原文 + 「只输出动作动词 + 目标 id + nonce」。
- **child assistant**：`补齐 f37/b7::closure nonce=ZEROCTX-SUB-…` → 动作动词 + 目标 id 均成立。

**装置阻塞（已绕过，如实登记）**

- chatbox 默认模型 `Qwen | CherryAI` → `API Key 无效`，无 assistant 回复（chatbox 路径不可用）。
- 内核 v2 程序化 `/api/session` 会话 `admittedSeq=1` 但 loop 未调度（`/api/session/:id/wait` = `ServiceUnavailableError`）。
- 故改用 product `task` → `general` 子代理（真实模型回合、child 无 Eureka 上下文）。

---

## 五、红先证 / 器械自检

- **红先证（两跑制）**：`red_first_selfcheck.json` → **10/10 RED 真抛 `AssertionError` + 10/10 GREEN**，`instrument_ok=true`。
  - 覆盖：H-13d sent / kernel nonce / assistant / read / archive-86 / 五视图；C-HSG-16 四边界 / 非 OK 卡 / zero-context 动作动词 / 目标 id。
- **器械自检**：`selfcheck.ok=true`
  - 注入回读：H-13d `has_nonce=true`；S4 子代理 prompt 非空。
  - DOM 锚：trigger=1、archive anchors=86、nodes=87、五视图计数命中；no new page。
  - 核侧检索：H-13d user nonce + assistant + `read`；S4 child session + parent_id + assistant。
  - 端口 owner：5198/9358/23358 本实例；4096=25096 / 8770=14112 前后不变。
  - 受保护面：`.anchors` / `public` / `ui dist` / `live_snapshot` 不变。

---

## 六、未闭合 / 边界（不得沉默）

1. **C-HSG-16 S5 产品自动接线 = 当前不可判定（产品缺口）**：`push_boundary` / `SignalService` 无生产调用方；需 cherry/模块0 接线（非本叶授权面）。**这是机器缺口，不是人类活测。**
2. **H-14f 人类审阅未发生** → H-14 / F37 未最终闭合。
3. **C-HSG-6 人类复核**未发生；**C-HSG-12 真实迁移窗口**未执行。
4. **as-of 漂移**：`.anchors` 92 vs producer 86；H-05 baseline/draft 哈希漂移；分发前须复跑。
5. **chatbox / kernel v2 API 装置阻塞**：见 §4.4；S4 走子代理路径，非 chatbox 代签。
6. **人类动作**：H-13d **只剩座签/观感**；C-HSG-16 若人类认可「信号链 live 即判据」则仅剩座签，否则需先做产品接线。

---

## 七、复跑

```powershell
python D:\eureka_agent\test_reports\f37\hsg\mdlt_20261103\launch_dev25.py
python D:\eureka_agent\test_reports\f37\hsg\mdlt_20261103\h13d_live.py
python D:\eureka_agent\test_reports\f37\hsg\mdlt_20261103\chsg16_live.py
python D:\eureka_agent\test_reports\f37\hsg\mdlt_20261103\s4b_zero_context_subagent.py
python D:\eureka_agent\test_reports\f37\hsg\mdlt_20261103\merge_s4.py
python D:\eureka_agent\test_reports\f37\hsg\mdlt_20261103\redfirst_selfcheck.py
python D:\eureka_agent\test_reports\f37\hsg\mdlt_20261103\cleanup_dev25.py
```

> 单次脚本均 <5 min；`launch_dev25.py` 有 8.5GB 资源门；`cleanup_dev25.py` 只按本实例 PID/端口清理。

---

## 八、证据索引

| 文件 | 内容 |
|---|---|
| `README.md` | 本文件 |
| `h13d_live.json` | H-13d live 全量证据（注入原文、核侧、DOM、HSG、自检、三值） |
| `chsg16_live.json` | C-HSG-16 S1–S5 全量证据（含 as-of 拒绝、四边界卡、零上下文、接线扫描、红先证） |
| `s4_zero_context_subagent.json` | 零上下文 `general` 子代理回合与输出 |
| `s4_zero_context.json` / `chatbox_probe.json` | chatbox 装置阻塞证据（Qwen API Key 无效；不作为绿） |
| `red_first_selfcheck.json` | 红先证（10/10）+ 器械自检 |
| `launch.json` / `cleanup.json` | 装置起停、端口 owner、共享面不变、资源 |
| `probe_input.txt` | 真实产品回合读取的探针文件 |
| `shots/h13d-live-*.png` | 真实回合 + 回合后 HSG archive/五视图 |
| `shots/chsg16-zero-context-*.png` | 零上下文路径截图 |
| `*.py` | 可复跑脚本（launch / h13d / chsg16 / s4b / merge / redfirst / cleanup） |
| `tmp/anchors_legacy86/**` | 仅 as-of 86 字节副本（已弃用路径留档；最终 S2 直接读当前注册） |
