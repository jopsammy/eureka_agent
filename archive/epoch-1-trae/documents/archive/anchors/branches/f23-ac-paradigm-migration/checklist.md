# f23 · AC 范式全谱融汇迁移 · 证据面（checklist.md）

> **锚位**：f23 支线**四锚点之「证据面」**（定形=spec.md / 结构=topology.md / 执行=tasks.md / 证据=本文件 / 交接=note.md）。
> **定位**：承载**判据 → 独立证据映射 / 逐工作包闭合信号 / 三值检查点 / 双通道测试计划 / 重开条件**。读者 = 验证者、接续者、GN-004。
> **纪律**：**判据无独立证据 = 未定义**。勾选至多表示动作完成，**闭合须证据**。
> **修订记录 v1（2026-10-15）**：初版——C-f23-1~9 证据映射 + 36 工作包闭合信号 + 复算命令 + 检查点 + 重开条件。
> **修订记录 v2（2026-10-16）· 跨锚引用节号同步**：本文件对 `topology.md` 的引用按归一后新节号同步（§对照物清单：点级矩阵 §三 / 冲突图 §四 / 独立集 §五 / 调度 §六 / 假设 §十二 / 回退 §十；C-f23-8 接口 §九；重开 §十三）；**本节号同步含他锚引用**（同批改 spec/tasks/note 三锚）。

---

## 一、闭合判据 → 独立证据映射（判据 ↔ 工作包 **双向覆盖**）

| 判据 | 承载工作包（无漏） | 独立证据（可复算） | 复算方式 |
|---|---|---|---|
| **C-f23-1 覆盖性/无未归因** | R-00,R-01..09, S-00,S-01..18, P-01..07 | 判定总表（对象×处置×理由） | 对象计数（18 rules + 18 skill + 3 prompt + 1 段栈 + 3 格式类）应 = 判定条目数；`Select-String` 校验无"未归因/待定"字样 |
| **C-f23-2 rules 双本收敛** | R-00,R-01..R-09 | 差分登记册 + 双本一致性输出 | 对 9 对逐对 `Compare-Object`；收敛后差异 = 0（或仅登记的设计内差异） |
| **C-f23-3 skill 融汇落地** | S-00,S-01..S-18 | 逐 skill 判定条目 + port_check 输出 + 删除留痕 | `python .opencode/skills/trae-to-opencode-migration/scripts/port_check.py pair ...`；frontmatter 正则 `^[a-z0-9]+(-[a-z0-9]+)*$` |
| **C-f23-4 prompt 融汇** | P-01,P-02,P-03,P-04 | prompt 差分 + 段栈契约 + 覆盖断言 | 段落集合断言：锚点相关段已并入 Homura prompt；段栈无重复段 |
| **C-f23-5 格式融汇** | P-05,P-06,P-07 | 统一后格式件 | 必填字段完整性断言 |
| **C-f23-6 不纳入已标注** | S-00 | 排除清单（11 外源） | 计数 = 11；无未归因 |
| **C-f23-7 双通道全绿** | 全体 | `test_reports/f23/` 报告 | 通道 A/B 均绿 + 红先证 + 器械自检 |
| **C-f23-8 上游交付就绪** | 全体（接口） | 接口表 + 消费方核对 | topology §九 接口逐条可消费 |
| **C-f23-9 GN-004 T2/T3 + 红线** | 全体 | 审查记录 + 红线合规留痕 | 结论 = 通过/警示放行（无 `[SOFT_BLOCK]`）；未擅改 `public/**` 等 |

**反向覆盖（每工作包→判据）**：见 §二 每 WP 行"承载判据"列。**无漏（每条判据≥1 WP）、无余（每 WP≥1 判据）。**

---

## 二、逐工作包闭合信号（独立可机判）

### 2.1 Route R

| WP | 承载判据 | 闭合信号（独立可机判） | 复算命令 |
|---|---|---|---|
| R-00 | C-f23-1,C-f23-2 | 18 行登记，每行含{文件, DIFF/SAME, 摘要} | `Get-FileHash .trae/rules/rules-N.md,.opencode/rules/rules-N.md`（逐对） |
| R-01..R-09 | C-f23-1,C-f23-2 | 每本：1 条唯一处置 + 落地差异复算 | 对 `rules-N` 双本 `Compare-Object (Get-Content a)(Get-Content b)` |

### 2.2 Route S

| WP | 承载判据 | 闭合信号 | 复算命令 |
|---|---|---|---|
| S-00 | C-f23-1,C-f23-6 | intake 表：29 行分类 + 退役核查结论（含"安全判别"命中/未命中） | `Get-ChildItem .opencode/skills -Directory` 计数 vs 表 |
| S-01..S-18 | C-f23-1,C-f23-3 | 每 skill：1 条唯一处置 ∈ {D1..D7} + 落地 + frontmatter 合规 + 无残留 | `python .opencode/skills/trae-to-opencode-migration/scripts/port_check.py scan .opencode/skills/<name>`（对 `.opencode/skills/<name>` **单侧**断言；`pair` 需 trae 源，对**无 trae 源**、仅存于 `.opencode/skills/` 的对象〔cross-branch-coordination、trae-to-opencode-migration〕不适用 → 仅 `scan`） |

### 2.3 Route P

| WP | 承载判据 | 闭合信号 | 复算命令 |
|---|---|---|---|
| P-01 | C-f23-1,C-f23-4 | Geass prompt 融汇条目 + 与 s0601 固化点无重复 | 段落集合断言 |
| P-02 | C-f23-1,C-f23-4 | **锚点内容已并入 Homura prompt**（关键词/段落命中）+ 无重复段 | `Select-String Homura_prompt.md -Pattern <锚点关键词>` 命中 ≥1 |
| P-03 | C-f23-1,C-f23-4 | GN-004 prompt（words.md）融汇条目 | 段落集合断言 |
| P-04 | C-f23-1,C-f23-4 | 段栈契约在案；八段装配关系明确 | 段清单断言 |
| P-05/P-06/P-07 | C-f23-1,C-f23-5 | 各格式件必填字段完整 | 字段清单断言 |

---

## 三、复算命令速查（PowerShell）

```powershell
# 1) 双本一致性（逐对）
0..8 | ForEach-Object { $n=$_; $a=".trae/rules/rules-$n.md"; $b=".opencode/rules/rules-$n.md"; $d=Compare-Object (Get-Content $a) (Get-Content $b); if($d){"rules-$n DIFF"}else{"rules-$n SAME"} }

# 2) skills 目录清点（应为 29）
(Get-ChildItem .opencode/skills -Directory).Count

# 3) skill 残留 token 校验（f23 对象集 = .opencode/skills/<name>，**单侧断言**）
python .opencode/skills/trae-to-opencode-migration/scripts/port_check.py scan .opencode/skills/<name>
#    注：port_check `pair` 需 trae 源——有 trae 源的 27 件可另跑 `pair .trae/skills/<name> .opencode/skills/<name>`；
#        无 trae 源者（cross-branch-coordination / trae-to-opencode-migration，仅存于 .opencode/skills/）pair 不适用 → 仅 scan。

# 4) 覆盖性：判定条目计数字样
Select-String -Path ".trae/specs/f23-ac-paradigm-migration/ledger/*.md" -Pattern "未归因|待定"   # 期望 0 命中
```

---

## 四、检查点（三值）

| 检查点 | 判据 | 状态（三值） |
|---|---|---|
| CP-f23-0 前置齐 | R-00,S-00 闭合信号满足 | **已闭合（2026-10-16；复算+红先证见 `test_reports/f23/B0_verification_20261016.md`）** |
| CP-f23-1 B1 收口 | R-01..09 + S-01..18 闭合信号满足；GN-004 T2 | **已闭合**（B1 收口 + B1-R 重审 + E 批落地 + GN-004 T2/T3 全链完成；本表于 2026-10-18 E6 批补记终态） |
| CP-f23-V 判定总表定稿 [V] | C-f23-1 覆盖性绿；V-f23-1（GN-004 + 人类知悉） | **已闭合**（判定总表 + V-f23-1 闭环；同闭合登记） |
| CP-f23-2 B2 收口 | P-01..P-07 闭合信号满足 | **已闭合**（经 2026-10-16 落点重定向吸收——`redirect_20261016.md`；E3/E5 线执行） |
| CP-f23-final 交付前 | C-f23-1..9 全满足 + 双通道全绿 + GN-004 T3 | **已闭合**（C-f23-1~9 全达成 + GN-004 T3 + 人类批准 2026-10-17；闭合登记 = `ledger/closure_20261017.md`） |

> 三值 = 已闭合 / 未闭合 / 当前不可判定。标"已完成"但缺验证结论 → 假闭合嫌疑（GN-004 复核）。

> **V 节点挂载（F7）**：V-f23-1 → **CP-f23-V**（判定总表定稿）；V-f23-2（退役删除）/ V-f23-3（泛化移交）/ V-f23-4（`.trae/rules/**` 写前授权）→ 挂 **B1 判定期**（逐对象按触发时机拉起 L3：D5/D4 判定前、R 路写面前），于 **CP-f23-1 收口**时核对四项 V 均已闭合。V-f23-4 亦在 B2（P 路写面）与任何 `.trae/rules/**` 覆盖写前逐次触发。

---

## 五、双通道测试计划（要点 · 详表见 tasks.md §三）

- **通道 A（过饱和机械化）**：逐工作包一致性/静态断言 + 全局覆盖性/一致性断言；每案红先证。
- **通道 B（MDLT）**：① P-04/rules 收敛产物 → 注入"规划三问"提示，机判输出含一行结论；② P-02 → 注入"对齐现状"提示，机判 Homura 行为链。**缺通道 B = 计划不完整。**
- **红线**：器械自检（观测动作发生性）+ 红先证（两跑制）；不得以"UI 点选通过"代替行为系统活测。

---

## 六、重开条件（对齐 topology §十三）

| 触发 | 动作 |
|---|---|
| 判定法（D1~D7）或判定要点裁决变化 | 重评全部对象处置与判定总表 |
| AC 组件/外源工具增减 | 重算 S 路工作包与覆盖性（C-f23-1） |
| 锁死面范围变化 | 重评 D6 标注条目 |
| f28（能力融汇）接口变化 | 重评 E3/E4 与 P 路 |
| "已退役安全判别 skill"核查命中 | 新增 D5 删除 WP + V-f23-2 |
| 双本收敛后再次分叉 | 重跑双本一致性 + 登记漂移 |

---

## 七、对照物清单（GN-004 T1 必备输入）

- [x] spec.md（定形面）
- [x] topology.md（结构面，工作包级）
- [x] tasks.md（执行面，逐次委派台账）
- [x] 逐次委派台账（tasks.md §一：L1 支线级 / L2 三路 / L3 叶委派 / §1.4 审查装置台账；含 subagent_type·actual agent id·第二落点·失败回退）
- [x] checklist.md（证据面，本文件）
- [x] note.md（三段交接）
- [x] 工作包级点级矩阵（topology §三）
- [x] 工作包级冲突图（topology §四）
- [x] 最大独立集（topology §五）
- [x] 调度设计（topology §六）
- [x] 双通道测试计划（tasks §三 / 本文件 §五）
- [x] 假设清单（topology §十二）
- [x] 回退点清单（topology §十）

**缺任一 → 探针⑥红 → 阻断（组织不可评定）。当前：全在案。**

---

## 八、锚点闭合校验清单（交付前）

- [x] 四锚 + note 闭合信号全部满足
- [x] note 终态处理已标注
- [x] `.trae/documents/` 变更记录已填最终结果
- [x] 三段交接结构完整（过程 + 状态 + 结果）
- [x] 未闭合项已显式标记（非沉默）
- [x] 锚点更新含 `topology.md`（I8）
- [x] 无未归因分歧（C-f23-1）

**已闭合（2026-10-17 人类批准「批准 F23 正式闭合」）**；登记 = `ledger/closure_20261017.md`；GN-004 全链 = 警示放行或通过（无 `[SOFT_BLOCK]`）。

## 九、E6 更正批证据（2026-10-18 重开）

- **E6-C1..C6**：C1 三件落位且残留=0（通道 A A-1/A-2/A-5 全绿）；C2 双模结构齐（A-3/A-4 绿）；C3 链引用/命名一致（A-6 绿；无 s0101-03 旧码）；C4 登记面对齐（E6-6/E6-7 已完成）；C5 双通道证据（A：`test_reports/f23/E6_channelA/` GREEN 23/23 + RED 4/4；B：`test_reports/f23/E6_channelB/E6_CHANNELB_REPORT.md`——S0/gen/merge 三案 PASS〔skill 工具真实加载；gen 案 4 子代理 task_id 台账〕+ 对照红证 + judge-red 区分力）；C6 GN-004（E6-9）= **警示放行（无 `[SOFT_BLOCK]`）** + 修正抽验 9/9；**人类复核 = 已批准（2026-10-18「批准批核」）——E6/E6b 双批闭合**。
- **port_check 口径登记**：S0/S1 系命名触发 port_check `NAME_RE`（小写 kebab）系统性名案（hard=1）——既有 S2/S3/S5/S7 同现（对照复算在案）；本批判定口径 = 「残留（token/语义）=0 + 名案为系统性载具规则冲突」，详见 `test_reports/f23/E6_channelA/e6_port_check_green.txt`。
- **f32 lint**：全谱复跑 scanned=193（含新件）/ unsafe_hits=0。
- **快照**：`test_reports/f23/snapshots/E6_pre/`（15 文件 MANIFEST sha256）。
