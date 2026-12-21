# f23 · B1 收口 · 落地变更集清单（landing_changeset）

> **用途**：逐项列出 B1 判定批（27 条 verdict）产生的**全部需要写入受保护面的落地动作**，供 **V-f23-4 人类授权**（及 S-02 条件项的 V-f23-3）逐项/整批放行；落地执行由主线在授权后统一调度。
> **日期**：2026-10-16 ｜ **产出**：主线（B1 收口批）｜ **本文不执行任何写入**（清单性质）。
> **上游**：`verdict_index.md`（判定总表）+ 各 `verdict_*.md` §三（落地计划）/§四（复算方式）。
> **统一纪律**：① 凡覆盖既有文件一律先落**改前快照**（含 SHA256）→ `test_reports/f23/snapshots/`（**该目录尚未建立，须先行创建**——R-07 §三登记）或 `.trae/documents/`（R-01 建议同规命名）；② 一切写入执行期过 `ec7_action_gate` + s0401 写前闸门；③ `.trae/rules/**` 写入逐次挂 V-f23-4；`.opencode/skills/**` 写入按 B1 协议 §四「落地在 V-f23-4 授权后由主线统一调度」执行（S-08 注明该面不属 V-f23-4 专属面，但准入手续同额）；④ 落地留痕走 rules-6 变更档（`YYYYMMDD_模块0_*.md`）；⑤ 不触 `public/**`、根 `AGENTS.md`、`.eureka/**`、`modules/**`（P 路写面除外，不在本批）。

---

## 表 A｜必需落地（D2 / D3 / 必需 micro-fix）——14 文件（+1 建议伴随）

> 「必需」定义：不落地则对应闭合判据不满足（D2/D3 语义落地；S-16 为 frontmatter 合规必需）。**全部待 V-f23-4。**

| # | WP | 目标文件 | 变更性质 | 变更规模 | 前置（快照等） | 复算（verdict §四） |
|---|---|---|---|---|---|---|
| 1 | R-01 | `.trae/rules/rules-0.md`（**trae 侧单写**；`.opencode` 侧零写） | D2 改写（§四-4 代码块：2 行替换 + 1 行删除；解锁注记 2 行与 opencode 侧逐字镜像） | 3 行动作（−1 行 → 落地后 476 行） | 快照（现 sha256 `01A9ADFC…947FBB` / 26549 B / 477 行）+ **V-f23-4** + s0401 + 变更档 | R-01 §四④：`MAX_PARALLEL`=2/2、「解锁」=2/2、`assert len(tasks)`=0/0、行数 476/476、`Compare-Object` 仅剩映射类差异 |
| 2 | S-06 | `.opencode/skills/s0203-topology-based-module-splitting/SKILL.md` | D2 改写（5 处并行上限残留 → 「不设固定并行上限 + 资源余量」；不改工具名） | 5 处行级（L37 / L56 / L84 / L126 / L133） | 快照（`4D42A59C…AF84C` / 10182 B / 136 行）+ 统一落地授权 + s0401 | S-06 §四①②③：scan 仍 GREEN；残留断言 = 0（红先证已证：落地前 = 5） |
| 3 | S-08 | `.opencode/skills/s0401-safe-file-writing/SKILL.md` | D3 投影（头部追加「f23 投影标注（D3）」块：机制锚定表 / 残余行为面声明 / 不替代声明；description 不动） | 1 块追加 | 快照（`4D7F4175…` / 141 行 / 11,495 B）+ 写面准入（ec7 + s0401） | S-08 §四①② + 投影块存在性断言（新增）；scan/pair 保持 GREEN |
| 4 | S-09 | `.opencode/skills/s0402-frontend-triple-gate/SKILL.md` | D2 改写（A~F 6 项：description 载体词 / Trigger / 证据根 4 处 / 四文件名→槽位语义名 / 新增 eureka 测试链映射段 / 其他引用同步） | 6 项（单文件） | 快照（现态 144 行）+ **V-f23-4** + s0401 | S-09 §四③：`Streamlit\|test1_streamlit\|\.trae/documents/test_reports` = 0 命中；`renderer-browser\|test_reports/frontend_gate` ≥1；scan 仍 GREEN |
| 5 | S-16 | `.opencode/skills/cross-branch-coordination/SKILL.md` | D1 **必需 micro-fix**（frontmatter description 合规压缩；语义要素 11 项全保留） | L3 单行（1311 → 1009 字符） | 快照（`2E8B49AA…A2C700`）+ **V-f23-4** + s0401 | S-16 §四②③：scan 期望 GREEN；description ≤1024 断言 True |
| 6 | S-16（**建议随批**） | `.opencode/skills/cross-branch-coordination/HISTORY.md` | 修订账本追加（§六 1 条：变更类型/发端/内容/验证/状态；只追加） | 追加 1 条 | 同批快照 | HISTORY 自身纪律（v1.2/v1.3 先例） |
| 7 | S-17 | `.opencode/skills/acp-skill-creator-6-1/SKILL.md` | D2（A 死链×2 → 工作区相对路径；C1 表行 L128 平台措辞） | 3 处 | 快照（全目录 43 文件）+ **V-f23-4** + s0401 | S-17 §四③：`2024备份\|孵化池\|s.trae.(com.cn\|ai)` = 0 命中 |
| 8 | S-17 | `.../README.md` | D2（B Trae 平台残留 L51-57 移除换写；C1 L63） | 2 处 | 同上 | 同上 |
| 9 | S-17 | `.../references/workflow-details.md` | D2（A 死链×1 → 本技能自含模板） | 1 处 | 同上 | 同上 |
| 10 | S-17 | `.../references/description-four-factor-guide.md` | D2（E 组：与 S-09 同步 ×2；**挂 S-09 同批条件**） | 2 处 | 同上 + S-09 落地先行/同批 | S-17 §四③：`Streamlit` = 0 命中（frozen-examples 除外） |
| 11 | S-17 | `.../config/backend.json` | D2（C1 措辞 + **D 安全项：疑似真实密钥 → `<your-api-key>` 占位符**，附安全备注句） | 2 处 | 同上 | S-17 §四③：UUID 形真值 = 0；`your-api-key` = 1 |
| 12 | S-17 | `.../config/README.md` | D2（C1 重写环境节：eureka/opencode + openai_compatible 调用式） | 1 节 | 同上 | S-17 §四③（同链） |
| 13 | S-17 | `.../scripts/improve_description.py` | D2（E ×2 + 可选 C2 默认值→None） | 2 处（+可选） | 同上 + S-09 同批 | 同上 |
| 14 | S-17 | `.../scripts/model_runner.py` | D2（F 组：无窗旗标 ×2；可选 C2） | 2 处（+可选） | 同上 | S-17 §四③：`creationflags` = 2 命中 |
| 15 | S-17 | `.../eval-viewer/generate_review.py` | D2（F 组：无窗旗标 ×1） | 1 处 | 同上 | 同上（§4.15 无窗纪律对齐） |

**计数**：必需 = **14 个文件**（#1~5、#7~15）＋ 1 个建议伴随（#6 HISTORY.md）。**S-17 = 9 文件**（#7~15），与 tasks 台账「D2（9 文件）」口径一致。

---

## 表 B｜条件性落地（挂 V-f23-3）

| # | WP | 目标文件 | 变更性质 | 变更规模 | 前置（快照等） | 复算 |
|---|---|---|---|---|---|---|
| 16 | S-02 | `.opencode/skills/s0102-generating-multiple-schemes/SKILL.md` | 残留清除（D4 泛化链条件项；方向已定「不得保留」，**执行载体三选一待 V-f23-3 确认**：① f25 C1 批同步清扫 / ② f23 期主线微修 / ③ 随原文件去向消灭） | L36 单行 + L59-61 块（2 处） | 快照（`7F983744…F25F70` / 145 行 / 10706 B）+ **V-f23-3** | S-02 §四①② + 残留命中 = 0 断言（`MAX_PARALLEL\|≤2\|≤3\|分两批`） |

> 说明：S-01/S-03 泛化本体**无 f23 内落地动作**（判定 + 落点建议 → f25 C1，守 I9）；S-02 仅残留清除一项为 f23 可选执行面。V-f23-3 裁决内容见 `verdict_index.md` 表 3A。

---

## 表 C｜可选落地（micro-fix · **可择一批准**）

> 每项均为低风险、不采纳不影响对应 WP 闭合；采纳与否 = B1 收口/上游裁量。全部零语义或精确化性质；**若执行，opencode 侧与 `.trae/skills` 副本将新增非词汇类差异（有意收敛）→ 须在 f23 收口登记并在后继 pair 复算解释**（承 S-07 §三 / S-10 §三.3 / S-13 §三）。

| # | WP | 目标文件 | 变更性质 | 变更规模 | 前置（快照等） | 复算 |
|---|---|---|---|---|---|---|
| 17 | R-07 | `.trae/rules/rules-6.md` + `.opencode/rules/rules-6.md`（**双本同改**） | 可选 micro-fix：拼写 `rubic` → `rubric`（零语义；L185） | 各 1 处 | 快照（双本现同值 `7D3DC8AA…91C3A`）+ **V-f23-4**（trae 侧） | R-07 §四②：改后双本 sha256 等值断言 |
| 18 | S-07 | `.opencode/skills/s0301-generating-agent-rules/SKILL.md` | 可选 micro-fix：L78 补句——通用约束以 `rules-4 §4.3` 现行清单为准逐条落位、禁缩写转写 | 1 处 | 快照（`0091A846…28DE6`）+ 写面准入 | S-07 §四③：scan 仍 GREEN；pair 新差异登记 |
| 19 | S-13 | `.opencode/skills/popper-sword-agent/SKILL.md` | 可选 micro-fix：L8 底座引用精确化（`§8.5` → `§十（边界与局限）`） | 1 处 | 快照（`BD25912D…5C67`）+ 写面准入 | S-13 §四⑥：引用漂移复算（skill 侧旧指称 0） |
| 20 | S-10 | `.opencode/skills/s0601-adapting-contract-changes/SKILL.md` | 可选 micro-fix：L60 路径精确化（「当前 spec 的 current-note.md」→ 根级 current-note / 活跃 spec note.md） | 1 处 | 快照（`19E55822…580E06`）+ 写面准入 | S-10 §四①：scan/pair GREEN |
| 21 | S-12 | `.opencode/skills/popper-sword/SKILL.md` | 可选 micro-fix：L8-10 底座实指注（默认零写、留收口裁量） | 1 处 | 快照（155 行 / 20,036 B）+ 写面准入 | S-12 §四①② |
| 22 | S-14 | `.opencode/skills/popper-sword-coding/SKILL.md` | 可选 micro-fix：L8-10 底座实指注（默认零写、留收口裁量） | 1 处 | 快照（`88340BCE…3F72` / 215 行 / 24,482 B）+ 写面准入 | S-14 §四①② |
| 23 | S-17 | `.../scripts/__pycache__/`（9 `.pyc` 清理）；`.../references/schemas.md`（指标键注）；`.../eval-viewer/viewer.html`（6 处 i18n copy）；`.../scripts/generate_report.py`（L151 文案） | 可选追加（G 卫生 + C1 批量措辞） | 4 项 | 同 S-17 批次快照 | S-17 §四③ |

**计数**：可选 = **7 个文件 / 6 个 WP**（#17 双本计 2 文件）＋ S-17 可选追加 4 项；其中 #17~20 为任务点名的四项「可择一批准」，#21~23 为收口核定补全项。

---

## 执行顺序依赖

1. **前置（全部）**：创建 `test_reports/f23/snapshots/`（**尚未建立**）→ 逐对象落改前快照（含 SHA256）。
2. **T0 V 门**：**V-f23-3**（S-01/02/03 泛化边界——确定表 B #16 的执行载体；本体移交归 f25 C1，不在本批）→ **V-f23-4**（表 A 全部 + 表 C 若采纳；`.trae/rules/**` 逐次、`.opencode/skills/**` 按统一调度）。
3. **T1 必需批**（V-f23-4 授权后）：
   - **同批组（强耦合）**：**S-09 × S-17**——S-17 变更 E 组（#10、#13 的 E 部分）以 **S-09 终稿词表为准**；若 S-09 未落地而 S-17 先落 ⇒ E 组**挂起**（保持现值 + 追加同步项）。
   - **独立项**（E7 并行边、写面互不相交）：**R-01**（`.trae/rules` 单文件）、**S-06**、**S-08**、**S-16**（#5+#6）。
   - **建议批内次序**：R-01 先于/同批于表 B #16（`s0102` L36 引 `rules-0 §四-4`——R-01 落地后该引用达目标态）。
4. **T2 条件批**：表 B #16（随 V-f23-3 载体确认；若采「① f25 C1 批清扫」则本批不执行、转 f25 输入）。
5. **T3 可选批**（裁量后）：表 C #17~23（可零散、可合并为「micro-fix 小批」；#17 双本同改后跑 sha256 等值断言）。
6. **T4 收口复算**：各 verdict §四 对应命令逐项复跑（VB-R/VB-S 合并批）→ CP-f23-1 → GN-004 T2 → CP-f23-V。
7. **下游接口（本批不写、仅登记）**：S-08 并入清单 → **P-02**（E3a 串行令牌：S-08/S-15 → P-02）；S-10 等效固化清单 → **P-01**（E3b）；S-15 → P-02（并入清单 = ∅ + 防重复面）。

## 落地后复算口径（汇总）

| WP | 关键断言（落地后） | 命令/方式 |
|---|---|---|
| R-01 | `MAX_PARALLEL`=2/2；`assert len(tasks)`=0/0；行数 476/476；仅剩映射类差异 | R-01 §四④ |
| S-06 | scan GREEN；残留断言 = 0 | S-06 §四①③ |
| S-08 | 投影块在案；scan/pair GREEN | S-08 §四①② + 块存在性 |
| S-09 | Streamlit 类词 0；映射段 ≥1；scan GREEN | S-09 §四③ |
| S-16 | scan GREEN；length ≤1024 | S-16 §四②③ |
| S-17 | 死链/Trae 链接 0；UUID 形 0 + 占位符 1；Streamlit 0；creationflags 2；scan GREEN | S-17 §四③ |
| S-02#16 | 残留命中 0；scan/pair GREEN | S-02 §四①② |

## 附注（红线与纪律留痕）

1. **S-18 禁令（非本批动作、登记性）**：`.opencode/skills/trae-to-opencode-migration/**`（尤其 `scripts/port_check.py`）**在 f23 存续期不得改名/移动/删除**——checklist §二/§三与各 verdict §四以固定路径引用（复算链器械保护；含"顺手整合进新器"）；本变更集**零涉及**该对象。
2. **`.trae/skills/` 侧**：不在 f23 写面（I2 三写面 = `.trae/rules` / `.opencode/rules` / `.opencode/skills`）；表 A/C 中全部 `.opencode` 单侧改动**不产生 .trae 侧同步动作**；已知双本侧差异（S-08 §五-3 投影状态、S-13 §三(b) 源侧滞后、S-02 §五-2 残留）为登记项，处置另批/收口裁量（见 `verdict_index.md` 表 3B）。
3. **安全项前置（最高优先）**：表 A #11 的密钥占位符替换不解决泄露面——`.trae` canonical 同源同值（S-17 §五-2/3）；**建议人类在授权落地批之前先行评估密钥轮换/失活**。
4. **快照基线速查**（落地前核对用）：R-01 `01A9ADFC…947FBB`；R-07 `7D3DC8AA…91C3A`（双本）；S-02 `7F983744…F25F70`；S-06 `4D42A59C…AF84C`；S-07 `0091A846…28DE6`；S-08 `4D7F4175…`；S-10 `19E55822…580E06`；S-13 `BD25912D…5C67`；S-14 `88340BCE…3F72`；S-16 `2E8B49AA…A2C700`；S-17（9 文件，快照全目录）；S-09 = 现态 144 行。
5. **授权形态建议**：V-f23-4 可按「表 A 整批 + 表 B 条件 + 表 C 择一」三档授权；S-16 为**闭合必需**（不落地则 scan RED 持续，C-f23-3 判据不满足）；其余表 A 项均为 D2/D3 语义落地（不落地则判定悬空）。
