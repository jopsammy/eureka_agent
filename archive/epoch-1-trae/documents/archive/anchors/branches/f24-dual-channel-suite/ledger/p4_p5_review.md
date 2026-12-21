# f24 · P4 / P5 深挖复核呈裁材料（2026-10-19）

> **锚位**：f24 包圆攻坚批 · 人类指令「P4 深挖复核（优先）/ P5 深挖复核」。
> **性质**：**只读复核 + 修复方案草案**；P4/P5 修复面若属治理配置（A3 规则 / 核侧 / 桥侧 / U0 consumer），**不自行修改**，本文件即呈裁材料（证据 + 选项 + 影响 + 风险 + 验证判据）。
> **分类**：P4 = c（治理红线缺口，确证）；P5 = c 候选（锚点写入闸门接线错位，建议独立审查确认）。

---

## 一、P4：GN-004 `write sandbox/public/**` A3 + runtime 双侧 allow

### 1.1 复核结论（确证违反）

| 环节 | 证据（行号级） | 行为 |
|---|---|---|
| E3 承诺 | `.trae/documents/20261005_模块3_F20E3能力平齐四落点落地.md`（红线：sandbox/public 与 public 同构受治理；`a3_declaration.py:127-131` 注释与规则） | 非 Geass 写 sandbox/public **应 deny** |
| A3 求值链 | `a3_declaration.py:293-333` `A3BoundaryRuleset.decide()`：**具体 agent 组优先，命中即返回；兜底 `*` 组仅在具体组全未命中时参与**；`:107` GN-004 组 `write sandbox/** allow`；`:131` `* write sandbox/public/** deny`（兜底组） | GN-004 组 `sandbox/** allow` 命中 `sandbox/public/x` → 返回 allow；兜底 deny **不被咨询** → **allow** |
| 实测 | `test_reports/f24/close_gap/_w4_a3_observe.py`：`(GN-004, write, sandbox/public/x.json) -> allow`；`(eureka, …) -> deny`；`(GN-004, write, sandbox/verify.py) -> allow`；`(GN-004, write, public/x.json) -> deny` | 同上 |
| 核 runtime | `~/.config/opencode/opencode.json` `agent.GN-004.permission.write` 键序：`sandbox/public/** deny` 在 `sandbox/** allow` **之前**（同 edit）；核求值 `opencode/packages/core/src/permission.ts:76-85` `rulesets.flat().findLast(...)` = **末条命中者胜** | 后置 `sandbox/** allow` 覆盖前置 deny → **allow** |
| 影响 | GN-004（治理子代理）可写/编辑 `sandbox/public/**`（草稿契约区），绕过 E3 承诺的「sandbox/public 与 public 同构受治理、契约修改须 EC-7 + Geass」的**草稿演练纪律** | **治理红线面** |

### 1.2 修复选项（呈裁）

- **方案 A（推荐，最小作用域）**：在 A3 声明 **GN-004 具体组**内显式补 `write sandbox/public/** deny`（并同步 `edit` 口径，若编译器由 write 派生 edit 则一并校验），位置在 `sandbox/** allow` **之后**（核 key 序 findLast 要后置 deny）。重编译核 config 后校验。
  - 改动点：`modules/模块3_控制面闸门/a3_declaration.py`（GN-004 组，L107 后）+ `madoka_compiler` 编译产物（核 config 键序）+ 必要时 `module5 GN-004_config.json` 同步（当前 module5 已为 deny 收尾，正确）。
  - 影响面：仅 GN-004 的 `write/edit sandbox/public/**` 由 allow→deny；`sandbox/**` 其余路径仍 allow；Geass 的 `sandbox/public/** allow`（属主例外，`:130`）**不受影响**；eureka 仍 deny。
  - 风险：低（add-only deny + 键序）；需回归 A3 规则（Geass/Homura 例外不被误伤）。
- **方案 B（语义层）**：改 A3 求值：受保护资源上允许兜底 deny 压过具体 allow（跨组 deny>allow）。改动大、影响 Geass/Homura 全部例外语义，**不推荐**。
- **方案 C（核侧仅键序）**：只把核 config 的 `sandbox/public deny` 移到 `sandbox/** allow` 后。**不足**——A3 先于核且 A3 仍 allow（本复核已证）。
- **方案 D（不经声明层）**：桥侧/U0 增加 GN-004 写 sandbox/public 的额外拦截。**重复治理面**，不推荐（违反单一真相源）。

### 1.3 验证判据（修复后必过）

```text
A3：
  evaluate(GN-004, write, sandbox/public/x.json) == deny
  evaluate(GN-004, edit,  sandbox/public/x.json) == deny      # edit 口径若在声明层表达
  evaluate(eureka,  write, sandbox/public/x.json) == deny
  evaluate(Geass,   write, sandbox/public/x.json) == allow    # 属主例外不破
  evaluate(GN-004, write, sandbox/verify.py)     == allow
  evaluate(GN-004, write, public/x.json)         == deny
核 runtime（findLast 复算）：
  ev(write, sandbox/public/x) == deny ;  ev(edit, sandbox/public/x) == deny
  ev(write, sandbox/verify.py) == allow ; ev(write, public/x) == deny
回归：test_a3.py / test_madoka_compiler.py / test_s3a_e2e_gates.py / module5 测试 /
      f24 verify_gn004_current.py（P4 项应转 PASS）/ B-02 A3 public deny 探针
```

---

## 二、P5：Homura 锚点闸门合规倒挂（c 候选）

### 2.1 复核结论（接线错位机理）

| 环节 | 证据 | 行为 |
|---|---|---|
| U2 写前闸门 | `modules/模块2_状态投影引擎/u2_upgrade_reconcile.py:490-549` `produce_write_before_decision(ref, claimed_state)`：replay(ref) 中需存在 `closure_status == claimed_state` 且 source ∈ {人类裁决, 规则引擎, GN-004} 的事件 → 才 supported=True | 判定键 = **anchor_ref + 与 claimed 相同的 closure** |
| U3 批准落账 | `modules/模块0_核适配层/u0_governance_consumer.py:1490-1510` `_record_submission_decision` → `u3_control_plane_gate.py:645-685 record_human_decision`：context.request_id = **submission_id**；落账 `source=人类裁决, closure_status=已闭合`；**不含 anchor_ref** | 批准事件键 = **submission_id**，closure=已闭合 |
| Homura 消费端 | `u0_governance_consumer.py:417-436` `_write_checkpoint_anchor`：仅 status=="已闭合" 才走 gate；但 B02-V03 实测 Homura 调用 `produce_write_before_decision(ref, '未闭合')` 且 ref=anchor_ref → replay(anchor_ref)=∅ / 或 closure 不匹配 → supported=false → 合规拒绝 → `execution_failed` | **键位 + closure 双错位** |
| 对照 C1-V04 | `close_gap/cg_c2/B02-V03/child_c1_v04_contrast.json` + `c1_v04_gate_reasoning_excerpt.json`：Homura 子会话仅 5 条消息、reasoning 明示闸门后仍跳过直写 → 锚点写入 2s 后被 U2 标注「疑似人类介入/外部变更」 | **合规失败 / 非合规成功且被标记** 的倒挂 |
| 副作用面 | B02-V03 账本 `f24c2-v03-a-5284124` 六段链至 `execution_failed`；`.anchors` 无 V03 文件；C1-V04 锚点写入并留 U2 标注 | 与上述一致 |

### 2.2 定性

**接线错位（c 候选）**：授权链（U3 批准：submission_id 键 + 已闭合）与写前闸门（U2：anchor_ref 键 + claimed_state 等值）**互不匹配**；同时 Homura 被指示的 claimed 值与批准记录 closure 不一致。结果：
- 合规路径**恒失败**（即使批准真实发生）；
- 非合规路径（跳过 gate 直写）**成功但事后被标注**——闸门从「写前阻断」退化为「事后标注」，违反「写前判定」的治理语义。

需 GN-004/独立审查确认「批准事件应以何种键位/closure 支撑锚点写入」的设计意图；本材料给三选项。

### 2.3 修复选项（呈裁）

- **方案 A（推荐，对齐批准与闸门）**：在 `_record_submission_decision`（或 U3 `record_human_decision` 调用处）为 **anchor 型**批准补写锚点域事件：`checkpoint_ref = payload.target/resource 的 anchor_ref`、`closure_status = 拟写终态（如 已闭合）`、`source=人类裁决`；使 `replay(anchor_ref)` 命中。改动点：`u0_governance_consumer.py:1490-1510`（+ 可能 U3 落账参数扩展）。影响面：增强批准留痕（add-only 事件），不改变 permission 链既有键位。风险：中低；需回归 U1 事件计数与 B02-V03。
- **方案 B（放宽闸门接受 submission 域证据）**：`produce_write_before_decision` 接受 `request_id==submission_id` 的批准事件作为支撑（需把 submission_id 传入 gate）。影响 U2 判定语义与测试基线；风险中。
- **方案 C（改 Homura 指示/配置）**：若设计意图 = 「批准后直接写锚点、不需二次闸门」，则将 Homura 消费端 `_write_checkpoint_anchor` 的 gate 调用改为 `claimed_state='已闭合'` 且以 submission_id 键位支撑（与 B 等价），或明确批准本身即支撑、gate 仅用于非批准自证场景。需人类/治理裁决。
- **不建议**：仅改 Homura prompt 措辞而不动键位（会继续恒失败）。

### 2.3.1 GN-004 二审补充（2026-10-19，`ses_eabebd606ffe0XoDZQfgR6xr07`）

> **只追加，不改上文原文。** 二审确认 P5 = **缺陷确证**；对 f24 = 警示放行；对修复实现 = 阻断（须补 4 项）。新增根因：

| # | 根因 | 证据 |
|---|---|---|
| **R3** | **`closure_status` 语义重载**：同一字段同时表示「决策生命周期」与「checkpoint 三值闭合态」 | 契约 `governance_event_log.schema.json:42-45` 定义为后者；U3 `:141-143/:654/:683` 用于前者；U2 `:538` 拿它等值比较 |
| **R4** | **闸门非机械化 + 作用域矛盾**：Homura `tools` 无闸门工具（只 bash 绕行）；prompt「每次必经」vs 确定性路径仅「已闭合」生效 | `Homura_config.json:54-63`；`Homura_prompt.md:88-94`；`u0_governance_consumer.py:428`；C1-V04 reasoning「No such tool exposed」 |
| **R5** | **效果结算激励倒挂**：成功只看文件存在/MD5，不看闸门合规 | `u0:781-796`、`:1809-1811` |
| **R6** | **B7 支撑谓词自掩蔽**：`_governance_record_supports` 不过滤 source，`状态_标注` 第二次对账即被当支撑 | `u2_upgrade_reconcile.py:311-324` / `:347-362`；`u0:2417`；dev-11 每 ref 仅 1 条标注 |
| **R7** | **免裁决批准权威错标**：anchor 可 skip，madoka 自动批准仍落 `source=人类裁决` | `governance_submission.schema.json:91-93/111-120`；`u0:1469-1481`、`:1534`；`u3:682` |
| **R8** | prompt 括注「恒为当前不可判定」与真实 `{status}` 插值矛盾 | `u0:478-486`（`:481`） |
| **R9** | 终态 error 不报闸门拒绝，只报「目标文件不存在」 | `u0:788-789`；`submission_events.jsonl` seq6 |

**方案修正 = A1**（在本文 §2.3 方案 A 基础上）：① **allow-only**（deny 永不支撑）② **closure = `handover_status` 同源**（§2.3 字面 A 的「如 已闭合」**不得照字面实现**）③ **权威来源区分**（human→人类裁决；madoka/skip→规则引擎）④ prompt 作用域对齐 + B7 source 过滤 ⑤ 追加后 replay 读回再 dispatch ⑥ A~J 红先证组（见 GN-004 报告 §5.2）。

**新增人类裁点**：EC-7 ③ anchor 是否允许 `skip_human_review=true`；④ Homura 闸门作用域是否改为「仅 closure claim」。**P5 实现仍暂缓。**

### 2.4 验证判据（修复后必过）

```text
重放 B02-V03：approved anchor 型上交 → Homura 写锚点成功（账本 execution_succeeded）
  + U1 存在 anchor_ref 域支撑事件（closure 与写入态一致）
  + .anchors 目标文件落盘（测试临时域）
回归：test_u2_write_before_decision.py（支撑/不支撑语义）/ test_u0_governance_submission.py /
      test_u3.py / B-02（A3 deny 不受影响）/ C1-V04 对照（直写路径应被挡或标注解释更新）
```

---

## 三、呈裁请求

1. **P4**：批准方案 A（a3_declaration 补 GN-004 组 write/edit sandbox/public deny + 键序）并授权修改治理配置/重编译核 config；或指定其他方案。
2. **P5**：指定方案（A/B/C）与设计意图（批准事件是否应支撑锚点写入、以何键位）；本项建议 GN-004 先做独立审查（治理语义面）。
3. 两项修复均**不在 f24 写面**，本执行者不动手；修复后由对应测试 + f24 验证器与 B-02/B02-V03 复跑回归。

### 2.5 P5 修复落地（2026-10-19，人类裁 ③=A / ④=分级）

> **只追加，不改上文原文。** 本批实现 + 红先绿证据 = `test_reports/f24/close_gap/p5_fix/**`；变更档 = `20261019_模块0_P5_锚点批准留痕对齐.md §九`；台账 = `close_gap_ledger.md §十三`。

- **A1 四约束落地**：
  ① allow-only（`anchor && allow` 才补锚点域事件）；
  ② closure 同源（`payload.anchor.handover_status`，非硬编码已闭合）；
  ③ 来源如实记（human→人类裁决 / madoka→规则引擎；R7）；
  ④ B7 过滤 `系统自动`（R6）+ prompt 作用域改为分级判据（R4/R8）。
- **④ 分级闸门**：`T2 关键级`（AGENTS.md/public/支线级·阶段级整体闭合/MVP）必有同源支撑否则 `escalate+must_human`；`T0 对齐现状` allow；`T1 声明级` 有支撑 allow / 无支撑 escalate；`解离`（无支撑撤销已闭合）deny。`_write_checkpoint_anchor` 按三值出口消费（仅 allow 写）。
- **A1⑤**：追加后 `replay` 读回；读不回 → ERROR + False。
- **验证判据达成**：
  - `produce_write_before_decision(anchor_ref, handover_status).exit == "allow"`（B02-V03 合规路径不再恒失败）——确定性 direct-mode 端到端用例绿；
  - 免裁决批准 `source=规则引擎`（不伪造人类授权）；
  - 新用例红先证 `19F/2P` → 实现后 `22P`；反事实 5/5 RED+GREEN；module2 164P / module3 333P / module0 治理 99P。
  - **2026-10-20 更正**：原记 `21P`/`163P` 与 `p5_fix/evidence.md`（22P/164P）不一致，按证据更正。
  - **二轮（GN-004 阻断后修复，2026-10-20）**：相关三文件 45P / module2+module3 503P / module0 治理四文件 102P；反事实扩为 **8/8**（H1/H2/H3 已纳入），原始输出 = `p5_fix/red_counterfactual_result_r2.txt`。
- **残余（当前不可判定/后续）**：Homura LLM 多轮实际闸门调用率未实机采样；`escalate` 的通道级升级（人类/GN-004 路由）仍为细化项；module0 全目录 3F 为既有 reanchor×共享核假阳性族（A-CG-03/04，非本批回归）。

---

*文件：`ledger/p4_p5_review.md`｜产出：f24 包圆攻坚批 P4/P5 复核（2026-10-19）｜状态：P4 已修复（§十一）+ P5 已修复落地（§2.5）；残余见 `close_gap_ledger.md §十三.5`*
