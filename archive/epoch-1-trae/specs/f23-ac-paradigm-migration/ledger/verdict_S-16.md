# f23 · S-16 · 判定条目（cross-branch-coordination〔tsl〕）

> 作业依据：B1_judge_protocol.md ｜ 日期：2026-10-16 ｜ 产出：子代理（B1 判定批）

## 一、对象

- 路径：`.opencode/skills/cross-branch-coordination/`（**f23 对象面 = `.opencode` 单侧**；**无 trae 源**——F22 支线人类指令唯一落点「只做 opencode 版本；`.trae` 版本 → 不做；迁移/转换 → 不涉及」（archive f22 `tasks.md` L5 / `spec.md` L18；本次实测 `Test-Path .trae/skills/cross-branch-coordination` = **False**）⇒ **`pair` 不适用，仅 `scan`**（对齐 note.md F1 修正口径）。
- 现状摘要（① 定位与体量；② 工程地位；③ 合规现状〔本判定核心发现〕）：

**① 定位与体量（tsl——跨支线协同纪律）**

- 9 文件：`SKILL.md` **286 行** / sha256 `2E8B49AA66503BA3573AB64B326DBF92C8FE7A8A7F706930F6092DB4B8A2C700`；`HISTORY.md` 89 行（验证账本 + 修订记录）；`skill-canvas.md` 27 行（F22 首产物·历史件）；`references/01~06` = 185 / 71 / 73 / 106 / 77 / 166 行（01=`5264B045…`、03=`C81689A6…`，与 HISTORY v1.3 记录逐项一致）。
- 功能定位：**纯行为级横向协同纪律**——六角色（发起方/上级/共同上级〔协调者〕/对方/受影响/人类端点）× 四类产物（协同锚点/通知/停手登记/共识与裁定记录）× 九步主流程（步 0~8）× **12 条不变量 I-1~I-12**（含 I-11 监听、I-12 任务安排收束）× 六张角色卡 × 14 失败路径 × 上级阻塞 B1~B5/R1~R8 × 监听协议（阻塞性/异步两模式）。自述定位：「两个使用效果同构：构造期（当下多支线工程）与运行期（未来集群）共用本技能文本」；**不需要、也不启用任何机械判读层**（公理/§十二 不达标条款）。

**② 工程地位（活载体——F20/F21 实战产物固化，工程在用）**

- **AGENTS.md §4.15 指定执行**（L405-408）：「协调触发（跨支线协同 → cross-branch-coordination skill）：出现以下情形，不得单方强推、也不得停手空等：① 资源预算不足…② offset/端口撞号；③ 共享核/桥故障或需重启/替换共享面；④ 其他跨支线共用面冲突」「一律按 `cross-branch-coordination` skill（`.opencode/skills/cross-branch-coordination/`）执行跨线协同：落协同锚点 → 逐级请示 → 涉争面冻结 → 共识或呈人类；未决不得私了」。
- 其他在册引用：`STARTUP.md` L107（共享面重启/替换须先走跨线协同通告）；f24 spec L71/L220 + f24 topology L311、f26 topology L192、f28 spec L160、f29 topology L403、f31 spec L43/L58（跨线协调门）；F22 闭合登记 = converge-s45-unified spec L298。
- 谱系：F22（2026-10-07 立项 → v1.1；2026-10-08 闭合裁决；2026-10-13 冷藏）→ v1.2（监听增强，2026-10-08；变更档 `20261008_模块0_跨支线协同纪律监听增强.md`）→ v1.3（任务安排收束，2026-10-09；变更档 `20261009_模块0_跨支线协同纪律任务安排增强.md`）。

**③ 合规现状与超限谱系（本次实测 2026-10-16）**

- `port_check.py scan` = **RED（1 hard / 0 soft / 0 waived）**；唯一 hard = **`[FAIL][frontmatter] description 超长（1311 > 1024）`**；token/语义残留扫描 = **零命中**（除 frontmatter 外全绿；files scanned: 9 text / 1 SKILL.md）。
- **超限谱系（改前快照实测）**：v1.1+descv2 基线（sha `8DF0F6F8…`）desc = **904**（合规）→ v1.2（sha `23EBC03D…`）desc = **1069**（**超限始点**——监听增补带入，该批 Smoke/GN-004 不查长度）→ v1.3（sha `2E8B49AA…`）desc = **1311**（任务安排增补再扩；该批「无需调试，留痕即可」未跑校验）。**全 29 skill 中唯一 >1024 者**（次高 popper-sword-agent = 979；其余 ≤979）。
- 平台硬限来源：`acp-skill-creator-6-1/scripts/quick_validate.py` L82-84（「max 1024 characters per spec」）+ `improve_description.py` L127（「hard limit of 1024 characters — descriptions over that will be truncated」）+ `port_check.py` L171-178（hard check）。
- 交叉引用可达性：两份变更档 / 两份改前快照 / `test_reports/skill_cross_branch/fa2_live_cluster/round-4/run4_review.md` / `…/listen_enhancement/smoke_T20261008.md` / `archive/anchors/branches/f22-cross-branch-coordination/note.md` —— `Test-Path` **全 True**；`并行上限|MAX_PARALLEL` 残留 0 命中（`≤2` 命中 1 处 = 案例回放时延判据「≤2s」，非并行上限）。

## 二、判定

- **处置码**：**D1（对齐，保留）＋ 1 处必需 micro-fix**（frontmatter description 合规压缩；落地在协议 §四「V-f23-4 授权后由主线统一调度」执行）。
- **理由**：
  1. **判据「语义已适配 eureka 且无重复」成立**（spec §六 D1 行）：本技能为**工程自研**（F22 唯一落点、opencode 原生，工具面零残留）；工程**在册在用**（§一-②证据链）；**无平行副本**——rules 双本（`.trae`/`.opencode`）对「跨支线|协同锚点|协同纪律」**0 命中**；`.trae/skills/` 无同源体（F22 人类指令明确「不做 `.trae` 版本」）；AGENTS.md §4.15 仅压缩摘要 + 一跳路由、未复制条款。
  2. **唯一缺陷 = 单字段合规超限（micro-fix 面），非语义缺陷**：除 frontmatter 外 scan 全绿；超限系两次人类指令增补（v1.2/v1.3）叠加、未经长度校验拦截所致（谱系见 §一-③）；语义方向与现行工程口径**无相抵**——「共识 ≠ 免审」保治理闸门正交（§十二）、监听为行为义务且明文禁建机械轮询/定时器（与 §4.16 规则 4 不冲突）、无并行上限类旧策略残留（实测 0 命中）。修复 = 召回面字段**合规压缩**（语义要素全保留，零行为条款改动；§三草案 1009 字符）。
  3. **排他性检验（D2~D7 逐一排除）**：
     - **非 D2**：无「载体/术语/边界」级内容错位——对照本批 D2 先例（R-01/S-06 = 语义与现行口径相抵的「策略状态刷新型内容改写」；S-09 = 三处内容级错位 + 缺映射段），本条**皆无**；唯一动作 = 平台硬限合规压缩（属 D1 行「原样保留（可必要 micro-fix）」的正当 micro-fix；D1/D2 边界说明 → §五-1）。
     - **非 D3**：技能明文「纯行为纪律、不需要任何机制建设」（公理 4 / §十二 不达标条款）；eureka 运行时无「跨支线协同」机制承载面（madoka = 权限编译 / homura = 锚点写入——无协同机制）。
     - **非 D4**：非「集群假设下待泛化」——本技能**自设计即**「构造期/运行期共用同一文本；差异只在『手』」（SKILL.md 头注；`references/02_cluster-playbook.md` 集群预判全文在位）；且 f25 C1/K8 泛化范围明确 = **s0101/0102/0103**（f25 spec §三 K8 / §七 FC9；topology C1 行），**不含 tsl** ⇒ 无移交对象（边界标注 → §五-4）。
     - **非 D5**：S-00 退役核查 0 例；对象活跃在用（F22 闭合裁决 + 多支线引用）。
     - **非 D6**：不在 `public/**` / `.anchors/**` 锁死面（`.opencode/skills/**` 属 f23 S 路写面）。
     - **非 D7**：AC 方法论组件（intake §2.2 行 14），非 11 外源清单内。
  4. **收敛方向仲裁（协议 §二-4）**：description 压缩方向唯一可定——「保留全部语义要素 + 满足平台 1024 硬限」；不得以超限原样放行（C-f23-3 frontmatter 合规判据 + 平台 spec），亦不得借压缩改动人类指令语义（要素清单见 §三）。无反方向、无待裁决分歧。
- **证据**：
  - intake `skill_intake.md` §2.2 行 14（「跨支线协同纪律（本工程 F20/F21 实战产物）；HISTORY 挂 `.trae/documents/` 变更档，AGENTS §4.15 指定执行」）；topology §3.2 S-16 行（「当对 tsl 作唯一处置，应落地（跨支线协同纪律）」）；tasks.md L88（L3-S-16 行）。
  - 本次实测（2026-10-16）：scan 输出原文 `[FAIL][frontmatter] description 超长（1311 > 1024）` / `RESULT: RED (1 hard, 0 soft, 0 waived)`；对象体量与 sha256 逐项（§一-①）；29 skill description 长度全量对照（唯一超限者）；超限谱系三快照（904 / 1069 / 1311）；交叉引用 `Test-Path` 全 True 清单（§一-③）。
  - 活载体证据：AGENTS.md L405/L407/L408（原文已录）；STARTUP.md L107；f24 spec L71/L220、f24 topology L311、f26 topology L192、f28 spec L160、f29 topology L403、f31 spec L43/L58；converge-s45-unified spec L298。
  - 无 trae 源证据：archive f22 tasks L5 / spec L18（人类指令唯一落点）；`Test-Path .trae/skills/cross-branch-coordination` = False。
  - 平台硬限证据：`quick_validate.py` L82-84；`improve_description.py` L127。HISTORY 账本：§二 未完全验证项（含「description 触发精度未重跑 = 当前不可判定」）；§六 v1.2/v1.3 修订记录（`SKILL.md`/`01`/`03` sha256 与本次实测一致）。

## 三、落地计划（草案 · 本任务不执行）

- **动作**：**D1 原样保留 ＋ 1 处必需 micro-fix**（`SKILL.md` L3 frontmatter description 合规压缩：1311 → 建议稿 **1009 字符**；执行期由主线在 **V-f23-4** 授权后落地）。不触发 V-f23-2 / V-f23-3（非 D5/D4）。
- **拟写文件清单**：
  1. `.opencode/skills/cross-branch-coordination/SKILL.md`（**L3 单行改写；唯一必改**——否则 scan RED 不满足 C-f23-3「frontmatter 合规」）
  2. `.opencode/skills/cross-branch-coordination/HISTORY.md`（**§六 追加**一条修订记录；建议——技能自身修订账本先例 v1.2/v1.3；只追加、不改既有条目）
  3. `.trae/documents/<YYYYMMDD>_模块0_<变更简述>.md`（rules-6 变更档；执行期落，命名由主线定，建议 `20261016_模块0_f23-S16_tsl描述合规压缩.md`）
  4. `test_reports/f23/snapshots/`（改前快照；执行期落；含 sha256）
- **变更内容（diff 级）**：

  **① `SKILL.md` L3（frontmatter description；样式保持 YAML 双引号单行）**
  - old：现行 description 全文（**1311 字符**；首段自「当并行推进的工作线/分区/分支/子团队之间需要横向协同时使用——」，末段至「…Not for one-way assignment, intra-team management, or read-only queries.」；精确原文以 sha256 `2E8B49AA…` 版为准）
  - new（**压缩稿 1009 字符**；YAML roundtrip 与直引号检查已实测通过——新文本含 **0 个 straight `"`**，全角引号样式保留）：

    ```text
    当并行推进的工作线/分区/分支/子团队之间需要横向协同时使用——一方依赖他线未定稿的结论/接口/数据（含上游未就绪）；拟变更/修复涉及共享资源或共享契约而超出自身权限；并行工作线在飞且存在资源/结论/基线交叠；需停住或唤醒他线、请求跨线动作；或收到跨线协同通知（协同锚点引用——同纪律信号）。典型场景：两个分区共用一份接口待变更、报告线等数据线定稿、被请求评审他方锚点。本纪律不绑定特定工程与称谓（支线/分区/工作组等皆同）。按角色执行（发起方/上级/共同上级〔协调者〕/对方/受影响/人类端点）：发起方先落纸协同锚点、逐级请示、先停己方涉争面；上级判“直接回复或协同”并路由贯通；涉事线停手（执行冻结、咨询可用）；经锚点异步协商达成显式逐条共识（沉默≠同意），未决/授权/死局呈人类（选择题）；协商期间各相关方按节奏（默认每 2 分钟、可覆写）主动监听锚点推进异步协同（阻塞性/异步两模式，I-11）；涉跨线任务时发起方须倡议全局任务安排（谁做什么/顺序与依赖/各自闭合判据）并取得各方逐方确认——未确认不算收束（I-12）；共识后各线各自调整锚点、双条件解冻续推；上级阻塞走唤醒与阻塞穿透。不静默、不私了、不绕过；纯行为纪律、无机制建设。不用于：单向任务下达、同一工作线内部分工、普通垂直上报、纯只读咨询且不约束他方资产。Use when coordinating across parallel workstreams/branches/partitions: cross-line dependency, shared-surface or shared-contract contention, in-flight overlap, freeze-consult-consensus, task-arrangement consensus (who-does-what/order/dependencies; no arrangement, no convergence), active listening (blocking/async), coordination-notice handling, blocked-superior escalation. Not for one-way assignment, intra-team management, or read-only queries.
    ```

  - 压缩原则（old → new 逐项：(a)~(h)）：(a) 触发四条件全保留、措辞压缩（「含上游未就绪而无法开工或交付」→「（含上游未就绪）」；「契约（共用接口/共享文档/公共基线）」→「共享资源或共享契约」）；(b) 典型场景例保留三条、删「跨线改动被称作『顺手小事』」一句；(c) 行为主体链全保留（发起方先停/上级判直接回复/涉事线停手/逐条共识/人类选择题/监听/任务安排/双条件解冻/阻塞穿透）；(d) 监听模式判定细则（「被该 episode 堵死的面…尚有非涉争执行面…」）压缩为「（阻塞性/异步两模式，I-11）」——细则本体在 `SKILL.md` §五·监听 与 `references/06`（**正文零改动**）；(e)「不静默、不私了、不绕过」保留（阻断性提醒）；「纯行为纪律、无机制建设」保留；(f) 不用于四项边界全保留；(g) English mirror 压缩（删「upstream-not-ready assumptions」「to advance cross-line consensus」——中文段已载同义；Use-when 列表主体与 Not-for 保留）；(h) 全角引号样式保留。
  - **语义要素保留清单（执行期硬约束；若执行者另拟文稿须逐项自检）**：① 触发四条件（依赖他线未定稿〔含上游未就绪〕／变更涉共享资源或契约超权限／并行线在飞交叠／停住唤醒或请求跨线动作）＋② 通知识别（协同锚点引用——同纪律信号）＋③ 六角色与行为主体链 ＋④ 显式逐条共识（沉默≠同意）＋人类选择题出口 ＋⑤ I-11 监听（默认 2 分钟、可覆写；阻塞性/异步两模式）＋⑥ I-12 任务安排（逐方确认；未确认不算收束）＋⑦ 双条件解冻 ＋ 阻塞穿透 ＋⑧ 不静默/不私了/不绕过 ＋⑨ 纯行为纪律无机制 ＋⑩ 不用于四项 ＋⑪ English Use-when + Not-for 镜像。

  **② `HISTORY.md` §六（追加上文，建议纳入）**：新增「description 合规压缩（2026-10-16）」条目——变更类型（合规修复）/ 发端（f23 B1-S16 实测 scan RED）/ 变更内容（1311→实际值；旧新对照）/ 验证（改后 scan 复跑输出）/ 状态；只追加（HISTORY 自身纪律）。

- **执行前置**：
  1. **改前快照**（topology §八 S-01..S-18 行：回退 = 现行对应 skill）：现态落 `test_reports/f23/snapshots/`（含 sha256 = `2E8B49AA…`）。
  2. **V-f23-4**（受保护写面写前授权）：`.opencode/skills/**` 属 f23 三写面之一 → `ec7_action_gate` → L3 授权后执行。
  3. **s0401 写前闸门**判定 + 落地留痕（rules-6 变更档 + f23 批次留痕）。
  4. **改后复算**：scan 期望 GREEN（0/0/0）+ description 长度断言 ≤1024 + 新 sha256 登记（复算命令 → §四）。
  5. 同批无冲突：本 WP 写面 = 单目录（topology §四 E7 并行边；S 路逐 skill 目录不相交）。

## 四、复算方式

（对齐 checklist §二「S-01..S-18」行：每 skill = 1 条唯一处置 ∈ {D1..D7} + 落地 + frontmatter 合规 + 无残留）

```powershell
# ① 唯一处置 + 落地：本文件（D1）；落地 = 原样保留 + 1 处 micro-fix（§三，执行期落）
# ② 现状复算（本次实测 2026-10-16）→ RED（1 hard；落地后期望 GREEN）：
python "d:\eureka_agent\.opencode\skills\trae-to-opencode-migration\scripts\port_check.py" scan "d:\eureka_agent\.opencode\skills\cross-branch-coordination"
#    现状输出原文：[FAIL][frontmatter] description 超长（1311 > 1024）… RESULT: RED (1 hard, 0 soft, 0 waived)
# ③ description 长度复算（≤1024 断言；现状 = 1311 False；落地后期望 ≤1024 True〔草案 1009〕）：
python -c "import re,yaml;t=open(r'd:\eureka_agent\.opencode\skills\cross-branch-coordination\SKILL.md',encoding='utf-8').read();m=re.match(r'^---\n(.*?)\n---',t,re.S);d=yaml.safe_load(m.group(1))['description'];print(len(d),len(d)<=1024)"
# ④ pair 不适用断言（无 trae 源；期望 False）：
Test-Path "d:\eureka_agent\.trae\skills\cross-branch-coordination"
# ⑤ 工程在用复算（期望分别 ≥2 / 1）：
Select-String -LiteralPath "d:\eureka_agent\AGENTS.md" -Pattern "cross-branch-coordination"
Select-String -LiteralPath "d:\eureka_agent\STARTUP.md" -Pattern "cross-branch-coordination"
```

- **闭合信号对账（checklist §二 S-01..S-18 行）**：唯一处置 ∈ {D1..D7} = **D1**（唯一）✅；**落地** = 原样保留 + 必需 micro-fix（执行期落；不落地则 frontmatter 判据不满足——本项为**闭合必需**而非可选）✅；**frontmatter 合规 + 无残留** = scan：现状 RED(1 hard) → 落地后期望 GREEN（0/0/0）；token 残留现状已证 0 ✅（落地后复核）。
- **独立闭合判据对账（topology §3.2 S-16 行原文）**：「当对 tsl 作唯一处置，应落地（跨支线协同纪律），以便按判定项复算核对」——处置 = D1（唯一）；落地 = 技能保留在册（纪律载体）+ description 合规压缩（§三）；复算 = ②③⑤ ✅。

## 五、遗留与观察

1. **D1/D2 边界说明（标签校准项 · 供主线收口）**：本项唯一「必改点」= 单字段合规压缩（零行为条款 / 零语义要素改动）⇒ 判 D1「必要 micro-fix」。对照本批 D2 先例（R-01/S-06 = 语义与现行口径相抵；S-09 = 三处内容级错位）——本条无任何语义相抵或内容错位（scan 0 soft；交叉引用全可达）。若主线按「字段级改写」更严归类为 D2，**落地内容不变**（同 §三 diff 草案）；标签归口由 B1 收口统一校准（登记，不硬编）。
2. **描述触发精度承接（未验证项 · 不阻断）**：HISTORY §二/§六 明载「description 改后触发精度 = 当前不可判定（run_loop 未重跑）」——本次压缩不改变该状态；压缩稿已按 `acp-skill-creator-6-1` 四因子指南保留召回结构（F1 场景锚点含典型场景 / F2 用户词 / F3 边界 / F4「不静默、不私了、不绕过」）；触发精度复核时机 = 后续 MDLT/触发采样（非本 WP）。
3. **AGENTS.md §4.15 分工核对（本任务特问答复）**：**skill = 完整纪律流程载体**（工程无关的行为协议：角色×九步×12 不变量×失败路径×监听；自述「不绑定特定工程与称谓」）；**AGENTS.md §4.15 = 规则语义入口**（本工程资源纪律 + 协调触发 4 条件 + 一跳路由到 skill）。映射验证：AGENTS 触发 4 条件 ⊂ skill 步 0 强制触发清单的工程具象；AGENTS 摘要链「落协同锚点 → 逐级请示 → 涉争面冻结 → 共识或呈人类；未决不得私了」= skill 步 1/2/4/6 + §十二 压缩，**无条款冲突**；skill 单向不引 AGENTS.md（设计中立位）⇒ 无「两份打架」。两个防误读点：① skill §十二「共识 ≠ 免审」保治理闸门正交；② 监听节奏（默认 2 分钟）= **行为义务而非装置**（skill 明文「不得新建任何机械轮询/定时器/监听器」）——与 §4.16 规则 4（禁 `sleep N` 长循环；装置须 deadline）不冲突，装置化监听方受 §4.16 限。
4. **f25 C1/K8 边界（防越界标注）**：f25 泛化范围 = s0101/0102/0103（spec §三 K8 / §七 FC9；topology C1 行），**不含 tsl**——S-16 判 D1（非 D4），不向 f25 移交；未来运行期集群若引接本技能，属部署复用（公理 1「载体无关」），非重写——供 f25/f24 消费注意。
5. **低优先观察（零写登记）**：`HISTORY.md` 相对路径（`archive/anchors/...`、`test_reports/...`）为工程根相对语义，逐项验证全 True；`skill-canvas.md`「交付记录」为 F22 时点快照（历史件、不参与行为加载——保持原样）；`SKILL.md` 尾注「后续修订走单写者流程（详见支线 spec）」所指支线已冷藏（f22，2026-10-13）——指向仍可达（`.trae/specs/f22-cross-branch-coordination/` 冷存指引 → archive），不断链。
6. **V 门与悬空**：非 D4/D5 ⇒ 不挂 V-f23-2 / V-f23-3；落地挂 **V-f23-4**（受保护写面写前授权，逐次触发）+ s0401 + `ec7_action_gate`；悬空请示 = 无；唯一必改点已给草案（§三）。
7. **边界声明（合规留痕）**：全程未触碰 `public/**`、根 `AGENTS.md`、`modules/**`（只读）、`.eureka/**`；对象目录全程只读（零修改/删除/覆盖）；唯一写入 = 本文件（s0401 归类 = 工程交接锚点 → 放行；新建非覆盖；按协议 §四「只写 ledger/verdict_<WP-ID>.md」）。
