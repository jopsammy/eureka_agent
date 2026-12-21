# f23 · R-04 · 判定条目（rules-3 双本 · 三层契约定义）

> 作业依据：B1_judge_protocol.md（§一 判定法 / §三 模板） ｜ 上位：topology.md §3.1 R-04 行（特有要点）／rules_diff_ledger.md §二 #4 ｜ 日期：2026-10-16 ｜ 产出：子代理（B1 判定批）

## 一、对象
- 路径：`.trae/rules/rules-3.md` + `.opencode/rules/rules-3.md`（双本）
- 现状摘要：**SAME**（字节级全同）——两侧 sha256 均为 `658870F14AD9C50587297236DA39C11412F333C8145C1397B4B6A8EECC2B7A80`（本日实测复算，与 R-00 ledger §二 #4 / §六 #7-8 一致；4823 字节 / 128 行）。差异性质：**无差异**（SAME 五对之一）。内容 = AC v6 三层契约定义（§一~三：数据 / 接口 / 配置）+ Mock 机制（§四）+ 契约可验证性（§五）+ 契约版本化（§六）+ Skill 调用指引（§七）。
- 词表面核查（SAME 的结构原因）：全文平台词表 token 计数全 0（`AskUserQuestion` 0 / `NotifyUser` 0 / `TodoWrite` 0 / `parallel-sub-agent` 0 / `general_purpose_task` 0 / `launch(` 0 / `task_id` 0 / `resume` 0，逐 token 实测）——即双本**无平台词表映射面**，设计内差异清单 = **空**（无可登记项；协议 §二.2 无适用差异）。

## 二、判定
- **处置码**：**D1（对齐）**
- **理由**：
  1. **双本一致**：SAME 字节级全同，无语义漂移、无平台机制适配面（词表 token 全 0）→ 不满足 D2（改写）触发条件；
  2. **语义已适配 eureka 且无重复**（D1 判据）：三层契约定义与 eureka 现行契约法一致（`public/` 为契约物理载体、变更走 s0601、`.trae/rules` 为文本规范载体——与 AGENTS.md §4.5/§4.12、rules-0 §四-10、rules-4 §4.3 同构）；rules-3 是契约**格式与规范的文本定义**，与 s0201（契约生成 Skill，S-04）、Geass（契约治理，S-10/P-01）为**分工关系**（格式定义 vs 生成/执行），非"两份互相打架的载体"（spec §一 价值判据）；
  3. **未走 D3/D4/D5/D7**：契约格式定义能力未被 madoka/homura 机制整体取代（机制承载的是契约**保护与变更流向**，非格式定义本身）；非集群协同语义；未退役；属 AC 内源；
  4. **特有要点处置（topology §3.1 R-04 行）**：三层契约定义（可验证性 / 版本化）所**指向的 `public/**` 对象** = madoka 锁死面 → 走 **D6 标注**（见 §三 映射清单，零写）、**不得触 `public/`**；rules-3 本体仅作文本规范载体保留（D1）。二者不冲突：被标注的是**条款指向的锁死面对象**，非 rules-3 本体 → 不构成对 rules-3 的第二处置（唯一处置 = D1）。
- **证据**：
  - R-00 `rules_diff_ledger.md` §二 #4（rules-3 = SAME；`658870F14AD9` ↔ `658870F14AD9`）+ §六 #7/#8（全量 sha256 / 4823 字节 / 128 行）；
  - 本日实测复算（命令见 §四）：两侧 sha256 相等断言成立；词表 token 计数全 0；
  - 锁死面只读核验：`public/` 根仅 3 目录（`config_template/`、`interface_stub/`、`schema/`）；`public/schema/CHANGELOG.md` 存在；`public/pre_generated_mock/`、`public/global_mock/` 不存在（经 read 工具只读列举；bash 对 `public/**` 受治理闸门 deny——与 I5「不动已锁死面」一致，未绕行）。

## 三、落地计划（草案 · 本任务不执行）
- **动作**：**零写**（D1 原样保留；附 **D6 标注登记**——登记于本判定条目 / 判定总表，零写落点，不触 `public/`、不改 rules-3 双本）
- **拟写文件清单**：无（除本 verdict 条目外零写；落地期无 rules-3 改动 → 无需改前快照、无需 V-f23-4 写前授权）
- **变更内容（diff 级）**：无文本 diff（D1 = 原样保留）。**D6 标注映射清单（零写登记 · 特有要点产出）**：

  | # | rules-3 条款（载体 · 行号按现行 128 行版） | 指向对象 | 判定 | eureka 实况（只读核） |
  |---|---|---|---|---|
  | A1 | §一 1.2 `location: "public/schema/"`（L33） | `public/schema/`（数据契约存放） | **D6 锁死面**（madoka） | 存在（9 项，含各 `*.schema.json`） |
  | A2 | §二 2.2 `location: "public/interface_stub/"`（L53） | `public/interface_stub/`（接口契约存放） | **D6 锁死面** | 存在（9 个 `U*.pyi`） |
  | A3 | §三 3.2 `location: "public/config_template/"`（L73） | `public/config_template/`（配置契约存放） | **D6 锁死面** | 存在（6 个 `*.schema.json`） |
  | A4 | §六 `location: "public/schema/CHANGELOG.md 或各契约文件头部 @version 注释"`（L116） | `public/schema/CHANGELOG.md` | **D6 锁死面** | 存在 |
  | A5 | §四 Mock 机制（L84-85：`pre_generated_mock/`、`global_mock/`，按 rules-2 §1.2 归 `public/`） | `public/pre_generated_mock/`、`public/global_mock/` | **N/A（对象不存在）**——非锁死面现存对象；条款文本按 D1 保留（观察见 §五） | **不存在**（`public/` 根仅 3 目录） |
  | B1 | §一~三 契约定义（数据 / 接口 / 配置格式） | rules-3 §一~三 文本本身 | **文本载体保留**（D1；兼 P-07「契约格式载体」——topology §3.3 P-07 行已登记） | 双本 SAME 在案 |

  **口径**：A1~A4 四对象只标注（零写）；f23 及本批**全程不得触碰 `public/`**（§七 红线 + 治理闸门双重约束）；如需变更走 s0601（不在 f23 范围）。
- **执行前置**：无（零写 → 不挂 V-f23-2 / V-f23-4；D6 清单登记为 ledger 区零写登记，不触发 V 门）

## 四、复算方式
```powershell
# ① 双本一致性 = sha256 相等（期望 True）
(Get-FileHash -LiteralPath "d:\eureka_agent\.trae\rules\rules-3.md" -Algorithm SHA256).Hash -eq (Get-FileHash -LiteralPath "d:\eureka_agent\.opencode\rules\rules-3.md" -Algorithm SHA256).Hash

# ② checklist §三 规范命令（期望 rules-3 SAME）
0..8 | ForEach-Object { $n=$_; $a=".trae/rules/rules-$n.md"; $b=".opencode/rules/rules-$n.md"; $d=Compare-Object (Get-Content $a) (Get-Content $b); if($d){"rules-$n DIFF"}else{"rules-$n SAME"} }

# ③ 词表 token 计数旁证（期望全 0）
$f = "d:\eureka_agent\.trae\rules\rules-3.md"; foreach ($t in @("AskUserQuestion","NotifyUser","TodoWrite","parallel-sub-agent","general_purpose_task","task_id","resume")) { (Select-String -Path $f -Pattern ([regex]::Escape($t)) -AllMatches | ForEach-Object { $_.Matches.Count } | Measure-Object -Sum).Sum }
```
- **D6 清单核对（只读）**：经 read 工具列举 `public/` 根 / `schema` / `interface_stub` / `config_template`，核对 A1~A4 对象存在、A5 不存在（**bash 对 `public/**` 被治理闸门 deny，勿以 bash 触碰**）。
- **零写核验**：rules-3 双本 sha256 与 R-00 §六 基线持平（= 未写）；`public/**` 无任何新改动。
- **checklist §二 R-04 行闭合信号**：「1 条唯一处置（= 本条目 D1）+ 落地差异复算（= ① / ② 输出 SAME）」满足。

## 五、遗留与观察
1. **Mock 条款引用无实物**（映射表 A5）：`pre_generated_mock/` / `global_mock/` 在 eureka `public/` 无对应物理对象（同类引用亦见于 rules-2 §1.2 → R-03 面）。本判定不改写（roll into D1 保留）；是否需后续 micro-fix / 清理，供 **判定总表归并时核对**，R-04 不做单方处置。
2. **§七 与 S-04/S-05 耦合**：§七「Skill 调用指引」引用 s0201 / s0202；其处置由 S-04（与锁死面 D6 / 固化 D3 关联）、S-05（是否随契约 D6 标注降级为投影）判定。若二者判 D3，§七 表格对齐归**总表核对**（本判定 D1 零写，不预判）。
3. **P-07 协同在案**：rules-3 §一~三 = P-07 契约格式载体（topology §3.3 P-07 行）→ 本判定确认「文本载体保留」，P-07 可径行消费（字段完整性断言对 rules-3 §一~三）。
4. **旁证**：bash 对 `public/**` 的 deny（本作业实测）属治理闸门物理拦截，与 I5 / D6 语义一致；本作业未绕行（改用 read 工具只读）。
5. **无未归因分歧** → 不触发 V 门（协议 §二.5）。
