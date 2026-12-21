# 验收包 — 元纪律与仪式（rules-7 §十二 + G0-meta-discipline-ritual skill）

> 组级语义层对主线程的交付验收包。人类 2026-11-04 裁决 1–5 见 §6；追加裁决 A/B/C/D（改名 + 元污染清理）见 §6b。
> **未 git 提交；未启 dev；未碰共享核/桥；未改 public/其它 rules/cherry/opencode 源码。**
> **2026-11-04 更名 `G0-meta-discipline-ritual`；旧名 `meta-discipline-ritual` 仅历史（证据目录名、历史证据/历史文档保留）。**

## 1. 交付物与双侧一致性（组级独立复算）

| 产物 | 路径 | 终版 SHA256 | 双侧一致性 |
|---|---|---|---|
| rules-7-a 动作 | 四位置 `rules/rules-7-a.md` | `257b07612b4042ba633702a1b781bda0865013201c887b2ed1cbab5ee7063b37`（14,263 B / 318 行） | **四位置 identical=True** |
| rules-7-b 抽象 | 四位置 `rules/rules-7-b.md` | `69005abcf13e406da35fc3b0435ab766f576f479dd27d6c521e987458310e616`（11,759 B / 100 行） | **四位置 identical=True** |
| skill（纯门 + 角色责任） | 四位置 `skills/G0-meta-discipline-ritual/SKILL.md` | `d96f71f37e08dacd0c1f86c97fc1671186e3c92242884e3052e1b3e4330bb932`（4,667 B / 46 行） | **四位置 identical=True** |
| ref main-thread | 四位置 `references/main-thread.md` | `86b6e59b99d1e7f88d1d8f98e1a8826be976c4c8f2666e37f983c3e8cd3e427d`（4,151 B / 60 行） | **四位置 identical=True** |
| ref middle-layer | 四位置 `references/middle-layer.md` | `b6fd7e8811d436a76155d4ff266d291ac9364cff5a0056654bb3d73dcdad76ad`（3,638 B / 57 行） | **四位置 identical=True** |
| ref leaf | 四位置 `references/leaf.md` | `867e9a95216ef9d065a6af7229ebc259fe6ee2fff50f02a7435db1165b3cc8ac`（2,873 B / 49 行） | **四位置 identical=True** |

- 复算方式：Python 读取**原始字节**（CRLF）→ 提取 §十二（`## 十二、元纪律` 至 EOF）/ 整文件 → SHA256 比对。
- **hash 口径注**：若用 UTF-8 文本模式读取会归一化换行，§十二 会得不同 hash——属口径差异，不是不一致。
- 本次**删除索引**：四位置 `rules-7.md` 已删除；`rules-7-a.md`（动作）+ `rules-7-b.md`（抽象）为两份活性规则；四位置 = eureka `.opencode` / `.eureka` / 机械化 `.opencode` / native `.opencode`；改前快照在 `p6a/snapshots/`。
- **eureka-only side-specific**：§〇/§七/§八/§九 抽象内容并入 common `rules-7-b`；a/b/skill/refs 四位置逐字节一致。
- **2026-11-04 description-only 召回实验**：本轮 description 保持宽召回，不含“必须外置/独立闭合”等判据结论。
- **2026-11-04 主线程验收清理元话语**：skill 标题下「这是门，不是理论」改为功能描述「先过门；过门后按角色读对应参考…」；新 hash `67d33f9a…`（3,407 B / 46 行，四位置 identical）；未跑 GN-004、未改 a/b/AGENTS/ANCHORSHISTORY。
- **2026-11-04 主线程验收门/ref 动作修正**：删除 `## 两条动作门`；过小门并入《先过门》第 1 条；新增第 5 条「新节点/新回合/新信息/新状态」门；角色责任表补新节点动作、叶行改为引用 `references/leaf.md`；直接动作改「命中 2–5」；leaf ref 补过小/大闭包两条动作；main/middle ref 补「新节点」段。未跑 GN-004。
- **2026-11-04 主线程验收 ref 章节编号**：main/middle 的「新节点」段改为 `## 三、下一轮拓扑（新节点/新回合/新信息/新状态）`；角色转换/例子/指针顺延 §四/§五/§六；仅改标题，内容不变。
- **2026-11-04 口径/文案修正（上一轮）**：删除 main-thread「主线程 → 中层」角色转换条（改述为「建中层 ≠ 主线程变中层」）；skill 顶补「立场」句 + 角色责任表补中层/叶进度质量；main/middle 的「下一轮拓扑」段改为同构「拓扑复核」段（含是否进一步向下委派/建（下级）中层）；leaf 角色转换补「规模过大且可并行拆」。新 hash：skill `84567281…`（3,833 B / 47 行）、main `08ef8283…`（3,131 B / 50 行）、middle `e45c860b…`（2,840 B / 48 行）、leaf `a29638b3…`（2,300 B / 41 行），四位置 identical；未跑 GN-004（口径/文案修正）。详见 §10。
- **2026-11-04 main-thread 措辞清理（上一轮）**：将「建中层 ≠ 主线程变中层：把任务交给一个中层子代理，主线程仍是主线程并保留人类信号与最终验收。」改为「建中层：把任务交给一个中层子代理；主线程仍是主线程，保留人类信号与最终验收。」；main ref 新 hash `36173268…`（3,108 B / 50 行），四位置 identical；残留「主线程变中层/主线程 → 中层/主线程→中层/主线程身份转为中层」= 0；未跑 GN-004。
- **2026-11-04 description + 门 + refs task 语言化（上一轮）**：SKILL description 改为「第一次/第二次实质工具调用 + 一步查询/闲聊/紧急止血直接做 + 不确定→第二次前再看」；先过门改为「第一次实质调用前看来源/并行/独立核对 → 不确定第二次前再看」并保留 ≤3 命令直接做；角色路由「中层（小组/子分支）」；角色责任表改 task 语言；refs 全量去「拓扑」改用「下一轮怎么排 / 分几个人做 / 谁先谁后 / 谁并行 / 是否再拆 / 是否建（下级）中层 / 共享口径或窗口 / 新信息推翻原来的做法」。新 hash：skill `af706e49…`（3,822 B / 47 行）、main `ddb2dee8…`（3,103 B / 50 行）、middle `021d45b4…`（2,874 B / 48 行）、leaf `c192a18d…`（2,305 B / 41 行）；四位置 identical；SKILL+refs「拓扑」计数 = 0；未跑 GN-004。
- **2026-11-04 门 5 文案修正（上一轮）**：先过门第 5 条改为「新信息推翻原来的做法（新依赖/新共享资源/新失败类别/结论被推翻/前提失效）→ 主线程/中层读 ref 的“下一轮怎么排”段；叶读 references/leaf.md 的“规模/角色转换”段。」；SKILL 新 hash `c798383e…`（3,889 B / 47 行），四位置 identical；仅改 SKILL 门 5，未改 refs/a/b/AGENTS/ANCHORSHISTORY；未跑 GN-004。
- **2026-11-04 触发钉在「本回合首次实质工具调用完成后」（上一轮）**：description 与先过门改为「首次实质工具调用完成后（拿到第一个结果时）」触发；删除「第一次/第二次调用前」「不确定→第二次前再看」；先过门由 6 条并为 5 条；`## 直接动作` 改「命中 2–4」。SKILL 新 hash `f0f0affb…`（3,904 B / 46 行），四位置 identical；旧触发残留 = 0；仅改 SKILL，未改 refs/a/b/AGENTS/ANCHORSHISTORY；未跑 GN-004。
- **2026-11-04 description 改写（本轮）**：仅改 frontmatter description（body 一字不动，body hash 前后均 `852ae0fb…` / 3,023 B）；新 description 体现「第一个工具结果后的时机 / 可并行或交给别人 / 结论独立核对 / 不降质量更快完成 / 避免全揽与自审 / 一步查询不被拖慢」，无规则语言与元话语。SKILL 新 hash `7de7af82…`（4,085 B / 46 行），四位置 identical；仅改 description，未改 refs/a/b/AGENTS/ANCHORSHISTORY；未跑 GN-004。
- **2026-11-04 description 召回优化（上一轮，基线 18/20 → 20/20）**：仅改 frontmatter description（body 一字不动，前后 body hash 均 `f4efc8fc…`）；目标触发点 = 本回合第一个实质工具结果后。20 例代理触发评测（10 should-trigger / 10 should-not，各 3 次）：基线 recall 80% / false 0%（失败 = 多模块共享口径 id5 1/3、自写代码自审 id8 0/3）→ 候选 A 20/20、候选 B 20/20（全 3/3）→ 落地后复跑 20/20。SKILL hash `a92b8755…`（4,270 B / 46 行）；证据 = `test_reports/meta_discipline_test/desc_opt_20261104/REPORT.md`。
- **2026-11-04 description 100 例 × 5 次 + 三 refs 委派默认增强（本轮 r2）**：① description 仅改 frontmatter 行，body 仍 `f4efc8fc…`；100 例（50 should-trigger / 50 should-not，12 + 11 类，中英混合，每例 5 次）代理触发评测：基线 97/100（recall 96% / false 2%）→ r2 99 → r3 100（同集）→ **组级新进程独立复跑暴露 id=88 1/5（99/100）** → r4 定向修复 → **r4 / r4b / 组级 r5 三次连续新进程均 100/100（recall 100% / false 0%）**；最终 description 1,013/1024 字符。② 三 refs 各在「二、行动」下新增 `### 委派默认（动作）`（主线程/中层/叶的默认派、独立核对、同类失败两次换手、采样外置综合自留；保留 ≤3 命令直接做/契约+净收益防过度委派）。③ 四位置 SKILL `d96f71f3…`（4,667 B / 46 行）、main `86b6e59b…`（4,151 B / 60 行）、middle `b6fd7e88…`（3,638 B / 57 行）、leaf `867e9a95…`（2,873 B / 49 行），逐字节一致；a/b 未动（`257b0761…` / `69005abc…`）。证据 = `test_reports/meta_discipline_test/desc_opt_20261104_r2/REPORT.md` + `integration_verify_report.json` + `leafB/REPORT.md`；未跑 GN-004。

## 2. s0401 闸门 / 快照 / 回滚

- 首次落地：`s0401_record.md`（rules 两侧 + skill 新建）；P1-B 落地：`p1b/s0401_record.md`。
- **改名+清理批**：`p2a/s0401_record.md`（rules/AGENTS 核心资产 + 人类显式处理 → ALLOWED；改前快照 `p2a/snapshots/`：rules 两文件、AGENTS、ANCHORSHISTORY、current-note、旧 skill 两目录、tasks.md、registry）。
- **结构事件升级 + 机械化同步批**：`p3a/s0401_record.md`（核心资产 + 人类显式处理 → ALLOWED；改前快照 `p3a/snapshots/`：eureka 两 rules、两 skill、AGENTS、ANCHORSHISTORY、current-note + 机械化 rules/skill）。
- **拓扑前提 / 信息集升级批**：`p4a/s0401_record.md`（核心资产 + 人类显式处理 → ALLOWED；改前快照 `p4a/snapshots/`：eureka 两 rules、两 skill、AGENTS、ANCHORSHISTORY、current-note + 机械化 rules/skill）。
- **结构拆分批**：`p5a/s0401_record.md`（核心资产 + 人类显式处理 → ALLOWED；改前快照 `p5a/snapshots/`：四位置 rules-7/rules-0/skill + eureka 根锚点）。
- **description 召回优化批**：`p7a/s0401_record.md`（四位置 skill + 交接锚点 + 人类显式处理 → ALLOWED；改前快照 `p7a/snapshots/`：四位置 SKILL.md）；仅 description 行，body 未动。
- 回滚：见 `p2a/s0401_record.md`（旧 skill 目录用 `snapshots/old_skill_*` 重建；rules/锚点/台账用快照覆盖）。

## 3. 轻量证伪（popper-sword-agent 形态二）

- 证据：`falsification/evidence.md`（首轮 + 终版复跑）。
- 4 场景：明显直接 / 两个独立叶 / 两叶共享组级产物 / 形变 + 过度包揽。
- 首轮与终版复跑结论均为：**不具备人类活测前的明显证伪证据**（无不明显行为意图不符）。
- **限定**：4 场景；允许知情；**不是人类活测**；未覆盖「过度推卸」「共享面抢修」。
- 终版复跑打在**改名/清理前**的字节（§十二 `8c9929fb` / skill `486fd5f8`）。本次改名/清理为文本层（三问、责任边界、形变留痕、范例语义未变），未重跑；人类活测应覆盖新名与新文本。

## 4. GN-004 结论

| 轮次 | task_id | 结论 | P0 | 主要发现 |
|---|---|---|---|---|
| 第 1 轮 | `ses_e5c6a6fe4ffejk2OL1tfT1mbfx` | 警示放行 | 0 | P1-1 / P1-2 / P1-3 |
| 第 2 轮 | `ses_e5c65c589ffeP9Sz0AGD878j13` | 警示放行 | 0 | P1-A / P1-B / P1-C / P1-D |
| 第 3 轮 | `ses_e5c60c6d9ffeuQMHAhBfnlzops` | 警示放行 | 0 | 唯一 P1 = P1-B（AGENTS 人类裁决项） |
| 第 4 轮 | `ses_e5c59a00effeLe85HXuUugeDln` | 警示放行 | 0 | P1-B 已闭合（YES）；无新增 P1 |
| 第 5 轮（改名+清理后） | `ses_e5c48f7f3ffe5Zwyu3MPckAARV` | 警示放行 | 0 | **P0=0 / P1=0 / SOFT_BLOCK=0**；元污染已清除、语义无损、指针完整；P2×5（陈旧口径/残留元短语已修正） |
| 第 6 轮（结构事件升级后） | `ses_e5c2115c8fferKogKGBfHK9aUe` | 警示放行 | 0 | 结构事件 / 契约净收益 / 反空转成立；跨工程一致；P1×1（AGENTS v40/v41）已修；P2×2（措辞/快照面）已登记 |
| 第 7 轮（拓扑前提升级后） | `ses_e5c01dccaffeKkaGd47V7bTJfX` | 警示放行 | 0 | 拓扑前提/信息集、两句判据、拓扑动作、反空转、跨工程一致成立；P1×1（H-09 重号）已改 H-15；P2×5 已登记 |
| 第 8 轮（结构拆分后） | `ses_e5b99c3c4fferVEJV5xoMtvkKL` | 警示放行 | 0 | a/b 分层干净、skill 纯门、refs 操作化、description 宽召回、四位置一致；P1×1（eureka-only §一注/§二术语）已补入 a；P2×5 已登记 |
| 第 9 轮（删除索引 + AC 范式 + 角色责任后） | `ses_e5b864f4affeMNX3opQjlr1gPX` | 警示放行 | 0 | 索引删除、a/b AC、角色责任/两条门、refs 动作化、四位置一致成立；P1×1（live 指针仍写 b §十一/§十二）已改 b §三/§四；P2×3 已登记 |

- P1-1 / P1-2 / P1-A / P1-C / P1-D / P2-7：已修。
- P1-B：人类 2026-11-04 裁决 A → 已落地并闭合。
- AGENTS 头部：已同步 v41（结构事件升级，单行、无实体效力变化）。

## 4b. 改名 + 元污染清理（人类 2026-11-04 追加裁决 A/B/C/D）

- **A 改名**：`meta-discipline-ritual` → `G0-meta-discipline-ritual`（双侧目录 + frontmatter `name` + live 指针）；旧目录已删除、无残留。
- **B1 skill**：按人类给定目标文本落地；31 行；破折号 0；元短语 0。
- **B2 rules §十二**：删除开头对齐段；§四改「用判断，不用计数……」；§七去「宪法」；§八指针改 `G0-meta-discipline-ritual`；破折号 0；元短语 0；双侧逐字一致。
- **C 引用**：rules/AGENTS/ANCHORSHISTORY/current-note/tasks.md/registry/验收包/变更档/leaf_ledger 的 live 引用已改 G0-；历史证据/历史文档保留旧名并注明。
- **D 复算**：
  - meta 短语计数（不是约束/不新增/不写死/不强制/不替代/最终依据/不等同/逐字对齐/不是派发机制/本节不新增/这是仪式/意识唤起/宪法/仅指）= **0**（skill + §十二）。
  - skill 破折号 = **0**（≤2）；rules §十二 破折号 = **0**（≤3）。
  - 双侧 §十二 hash 相同；双侧 skill hash 相同。
  - live 指针旧名残留 = **0**（历史证据除外，见 §7）。
- **第 5 轮 GN-004 = 警示放行（P0=0 / P1=0 / SOFT_BLOCK=0）**：独立复算确认 skill/§十二 元短语=0、破折号=0、双侧 identical、live 指针全 G0-、旧目录删除；语义无损（三问/责任边界/形变留痕/异常条款均在）。P2 陈旧口径与残留元短语已按建议修正。

## 4c. 结构事件升级（人类 2026-11-04 追加裁决）

- **触发**：从「任务类型 / 轮数」改为**结构事件**（独立可验收结果 / 切换子问题或介质 / 共享基线 / 分支 / 新消费者）；无结构事件不打断。
- **门槛**：外置须同时过**契约**（交付物 / 消费者 / 验收 / 接口）与**净收益**（吞吐 / 质量 / 风险）；写不出契约或净收益不足 → 内联。
- **反空转**：不以轮数 / 时长 / 「感觉复杂」触发；三处 rules §十二 + 三处 skill 同版。
- **同步**：eureka `.opencode` / `.eureka` / 机械化 `.opencode`；机械化 rules-7 全文件与 eureka `.opencode` 一致（`fcd67ff4…`）。
- **复算**：skill 45 行 / 0 破折号 / 0 元短语；§十二 28 行 / 0 破折号 / 0 元短语；旧场景表/周期自问残留 0；live 旧名指针 0。
- **第 6 轮 GN-004 = 警示放行（P0=0 / P1×1 / SOFT_BLOCK=0）**：结构事件触发、契约/净收益门槛、反空转、无元污染、无场景穷举、三处同版、跨工程一致均成立；P1（AGENTS v40→v41）已修；P2（rules §八「过三问」措辞、p3a 快照面）已登记。

## 4d. 拓扑前提 / 信息集升级（人类 2026-11-04 批准）

- **每层拓扑**：主线程=波次/分支/宽度/共享面；中层=子分支/叶/组级契约；叶=子步骤/工具/顺序。
- **信息集**：拓扑创建时的预期子任务/依赖/共享资源/未知/工作量；新信息分三类（集内 / 集外不推翻 / 集外推翻）。
- **两句判据**：独立闭合 vs 当前一步；新信息是否推翻一条前提。只有后者为「是」才重读拓扑。
- **拓扑动作**：split/merge、deepen/shallow、widen/serialize、换 owner、换装置窗口/共享面、加独立复核、保持原拓扑（写明理由）；重新打开 t=0 旧决策。
- **门槛**：契约 + 净收益；独立依赖（独立审查/对抗验证/盲复算）必须外置，自审不算。
- **反空转**：不以轮数/时长/感觉复杂触发；无前提失效不重排；波次/节点是复核点不是触发器。
- **复算**：skill 54 行 / 0 破折号 / 0 元短语；§十二 38 行 / 0 破折号 / 0 元短语；旧场景/周期/深浅自定 0；live 旧名 0。
- **第 7 轮 GN-004 = 警示放行（P0=0 / P1×1 / SOFT_BLOCK=0）**：拓扑前提/信息集、两句判据、拓扑动作、层无关、反空转、跨工程一致均成立；P1（registry H-09 重号）已改为 H-15；P2（Q1 后果 / §四措辞 / §4.1.1「追加」口径 / §二内联枚举 / 状态超前）已登记，其中 §4.1.1 口径已修。

## 5. 叶台账（task_id 已回填）

- Leaf A（rules）：`ses_e5c6d057dffefo9PBxGpOc5dtZ`
- Leaf B（skill）：`ses_e5c6cf52dffeawirNf2jpO1N6p`
- Leaf C（证伪）：`ses_e5c6be1f4ffeITgyopE0Z46COx`
- 证伪场景子代理（首轮）：S1 `ses_e5c6bc74cffe00zO2w2lvoQoXW` / S2 `ses_e5c6babf8ffeVpHU6KUXx4PNrx` / S3 `ses_e5c6b698effeebxGFYQwEzBxcq` / S4 `ses_e5c6b3b1cffe0J2YEv4z2vQFd4`
- Leaf D（终版复跑）：`ses_e5c5b4532ffeMUWSeSDJYnEa3s`；场景 S1–S4：`ses_e5c5b02cfffeifuqz21uMP94Ix` / `ses_e5c5ae230ffeP9hagFqxwWmDzS` / `ses_e5c5ac869ffemA4GdVSwrcB40W` / `ses_e5c5ab029ffeZqnjUZT8QGRPQG`
- **r2 Leaf A（description 100×5）**：`ses_e5b131711ffee7ziEP31hG02AB`（同一 task_id 续接完成 r4 定向修复）
- **r2 Leaf B（三 refs 委派默认增强）**：`ses_e5b130529ffeyTnOgzJpDSrzRY`
- 改名+清理：**组级内联**（重命名/重写/引用更新/复算），未拉新叶。
- 详见 `leaf_ledger.md`。

## 6. 原意图 checklist（人类裁决 1–5）

| # | 人类裁决 | 交付 | 判定 |
|---|---|---|---|
| 1 | rules-7 新增 §十二（双侧逐字同文）+ s0401 + 快照 + 回滚 | §十二 八要素；双侧 hash 相同；s0401/快照/回滚齐备 | **满足** |
| 2 | 新建 skill（双侧）；薄；description 松；Canvas | 双侧逐字节一致、31 行；description 覆盖接任务/自做或委派/拆解/继续拆/反思结构；Canvas = `canvas.md` | **满足** |
| 3 | 不要处处留痕；只在双向动态形变留痕 | §十二-6 + skill「形变留痕」明确只在此两种形变留痕 | **满足** |
| 4 | 证伪轻量 3–4 场景；允许知情；结论不冒充人类活测 | 4 场景、形态二、允许知情；结论限定明确 | **满足（限定见 §3）** |
| 5 | 充分委派；task_id 回填 | Leaf A/B/C + 4 场景子代理 + Leaf D；task_id 全部回填 | **满足** |

## 6b. 追加裁决 A/B/C/D checklist

| # | 追加裁决 | 交付 | 判定 |
|---|---|---|---|
| A | skill 改名 `G0-meta-discipline-ritual`（双侧目录/name/指针） | 双侧目录已改名；旧目录删除；frontmatter name = G0-；live 指针全部更新 | **满足** |
| B | 清除元污染（元话语/防御性修辞/破折号） | skill 31 行/0 破折号/0 元短语；§十二 0 破折号/0 元短语；B1 目标文本按给定落地 | **满足** |
| C | 更新 live 引用 | rules/AGENTS/ANCHORSHISTORY/current-note/tasks.md/registry/验收包/变更档/leaf_ledger 已更新；历史证据注明 | **满足** |
| D | 闸门/快照/复算/GN-004 一轮 | p2a s0401 + 快照 + 回滚；复算见 §4b；GN-004 第 5 轮 = 警示放行（P0=0/P1=0） | **满足** |

## 6c. 结构事件升级 checklist

| # | 要求 | 交付 | 判定 |
|---|---|---|---|
| 1 | skill 触发改结构事件 | skill §一 列 5 类结构事件；无结构事件不打断 | **满足** |
| 2 | 契约 + 净收益门槛 | skill §三 两道门槛；rules §四 外置门槛 | **满足** |
| 3 | 反空转 | skill §五；rules §八 不以轮数 / 时长 / 感觉复杂触发 | **满足** |
| 4 | 三处同版 + 机械化同步 | 三 skill / 三 §十二 identical；机械化 rules 全文件 == eureka `.opencode` | **满足** |
| 5 | 无元污染 / 无场景穷举 | meta 0 / dash 0；示例只在 skill §六 | **满足** |

## 6d. 拓扑前提升级 checklist

| # | 要求 | 交付 | 判定 |
|---|---|---|---|
| 1 | 每层拓扑 + 信息集 | skill §一/§二；rules §二 | **满足** |
| 2 | 两句判据 + 只在推翻前提时重读 | skill §三；rules §二 | **满足** |
| 3 | 拓扑动作 + 重新打开旧决策 | skill §四；rules §四 | **满足** |
| 4 | 契约/净收益 + 独立依赖必须外置 | skill §五；rules §四 | **满足** |
| 5 | 反空转 / 波次是复核点 | skill §六；rules §八 | **满足** |
| 6 | 三处同版 + 机械化同步 | 三 skill / 三 §十二 identical；机械化 rules 全文件 == eureka `.opencode` | **满足** |

## 7. 未闭合项 / 交主线程

1. **P1-B**：已闭合（裁决 A + 落地 + GN 第 4 轮确认）。
2. **AGENTS 头部 v41**：已同步（结构事件升级，单行）。
3. **运行时召回**：未启 dev，未验证 `G0-meta-discipline-ritual` 运行时实际召回；属人类活测。
4. **证伪版本**：首轮/终版复跑均在改名+清理前；本次为文本层清理，未重跑；人类活测覆盖新文本。
5. **历史旧名（允许）**：证据目录名 `meta-discipline-ritual_20261104/`、`falsification/evidence.md` 历史章节、`canvas.md`、`20261104_模块0_元纪律与委派意图对齐.md`、旧 s0401 记录保留旧名；**live 指针已全部 G0-**。
6. **一跳指针**：`rules-0 §四-4` / f26-C9 指针本轮未做（超写边界/未要求），登记残余。
7. **拓扑前提升级 GN-004**：第 7 轮 = 警示放行（P0=0）；P1（H-09 重号）已改为 H-15；运行时召回 / 新文本人类活测未做（H-15）。
8. **结构拆分 GN-004**：第 8 轮 = 警示放行（P0=0）；删除索引 + a/b AC 范式 + 角色责任 第 9 轮待回填；四位置同步与三 ref 运行时召回 / 人类活测未做。
9. **rules-7.md 索引**：四位置已删除；live 旧引用已清零到 `rules-7-a` / `rules-7-b`；历史 specs/documents 旧引用保留并在本包注明。
10. **历史旧标签**：早期文档中的「§十一」= 现行 `rules-7-b` §三（五要点）、「§十二」= 现行 §四（元纪律）；`.trae/rules/rules-7.md` 为 Trae 时代历史副本，非四位置活性面。
11. **r2 description + refs 批次残余**：① 运行时真实召回与委派行为仍需人类活测/机测（本轮未启 dev）；② 100 例代理评测存在天花板效应，且迭代集=评测集（无 held-out）；③ id=88（纯计算链）与 id=29（关键数字盲复算）语义近邻，仍是最可能的抖动点；④ description 余量仅 11 字符（1013/1024）；⑤ 三 refs 的「委派默认」是文本动作强化，未做运行时行为回归。

## 8. 边界证据

- 本批写入：四位置 `rules-7-a.md` / `rules-7-b.md`（**无 `rules-7.md`**）/ `rules-0.md` / `rules-8.md`（引用更新）/ live skills 引用 / `skills/G0-meta-discipline-ritual/SKILL.md` + `references/{main-thread,middle-layer,leaf}.md`；eureka `AGENTS.md`（§4.1.1/§4.17/v44）、`ANCHORSHISTORY.md §二`、`current-note.md`、S5 tasks、H-15 registry、`.trae/documents/` 变更档与证据。
- 未改 `public/`、其它 rules、cherry、opencode 源码；未 git 提交；未启 dev；未碰共享核/桥。
- `.eureka` side-specific §〇/§七/§八/§九 抽象内容并入 common `rules-7-b`；a/b/skill/refs 四位置逐字节一致。

## 9. 删除索引 + a/b AC 范式 + 纯门/角色责任 + 三 ref（v44）

- **rules-7.md**：四位置已删除（改前快照保留）；`rules-7-a.md` / `rules-7-b.md` 两份直接活性。
- **rules-7-a.md（动作）**：AC 头部（🚨 优先级 / 📌 上下文保留）+ 受控类型 / task_id / 判定链 / 回填 / 范例 / 失败处理 / K2–K10 / **委派契约七项** / `## 九、关系（rules-0/5/6）`；没有契约 = 只是把任务发出去。
- **rules-7-b.md（抽象）**：AC 头部 + K1 抽象、集群假设/性能投影、§三 五要点、§四 元纪律、调度抽象、治理接口、关系、失败/回退；eureka-only §〇/§七/§八/§九 已并入 common b。
- **skill**：纯门 + 角色路由 + **角色责任（动作）表** + **两条动作门**（明显过小门 ≤3 条命令直接做；叶规模大门 → 转中层先写组级契约再并行派叶）；50 行，description 宽召回、不写判据结论。
- **refs**：main-thread / middle-layer / leaf，补动作化责任（整体/组级/叶进度质量、3 次命令直接做、自建产物独立复核、前提失效重选拓扑、组级收缩/扩叶、叶大闭包转中层）；判断/行动/角色转换三段。
- **四位置**：eureka `.opencode` / `.eureka` / 机械化 / native；a `257b0761…` / b `69005abc…` / skill `67d33f9a…` / refs `e6b3347b…` / `173d1066…` / `cd2b9dae…`，逐字节一致；无 `rules-7.md`。
- **引用清零**：四位置 rules-0 / rules-1 / rules-8 / live skills 的旧 `rules-7` / `rules-7 §` 已改指 a/b；AGENTS v44 §4.1.1 例外只列 a/b；历史 specs/documents 旧引用保留并注明。
- **第 9 轮 GN-004 = 警示放行（P0=0 / P1×1 / SOFT_BLOCK=0）**：索引删除、a/b AC、角色责任/两条门、refs 动作化、四位置一致成立；P1（live 指针仍写 b §十一/§十二）已改 b §三/§四；P2×3 已登记。

## 10. 口径/文案修正（2026-11-04，本轮）

- **修正 1（不存在「主线程身份转为中层」）**：删除 `main-thread.md`「四、角色转换」中的「主线程 → 中层」条；保留「主线程 → 叶直接攻坚」「保持主线程」；新增「建中层 ≠ 主线程变中层：把任务交给一个中层子代理，主线程仍是主线程并保留人类信号与最终验收」。
- **修正 2（质量/进度最大化立场）**：`SKILL.md` 顶部功能描述后补「立场：在质量不降的前提下，最大化整体进度；局部完成不等于整体最优。」；角色责任表 主线程保留「保证集群整体进度与质量」、中层补「保证组级进度与质量」、叶补「保证叶的进度与质量；规模大 → 转中层以最大化整体进度」；三 ref 各加 `## 立场`（main：集群整体进度与质量最大化；middle：组级进度与质量最大化；leaf：叶的进度与质量/规模大转中层）。
- **修正 3（主线程与中层同构拓扑复核）**：`main-thread.md` / `middle-layer.md` 的 `## 三、下一轮拓扑…` 改为 `## 三、拓扑复核（新节点/新回合/新信息/新状态/批次边界）`；同构动作为「串行/并行、宽度、深度、是否进一步向下委派、是否建（下级）中层、共享基线/窗口」→「调整并留痕 / 继续」→「不因轮数/时长/感觉复杂重排」；`SKILL.md` 先过门第 5 条与角色责任表改指「拓扑复核」。
- **修正 4（叶角色转换含规模过大）**：`leaf.md` 角色转换首条改为「规模过大且可并行拆，或发现下游有共享基线/多个独立子闭合 → 转中层拆分……」；行动段保留「明确闭包但规模大且可并行拆 → 转中层」。
- **复算**：四位置 SKILL + 三 refs 逐字节一致；skill 47 行（≤60，仍薄）；「主线程 → 中层」/「主线程→中层」/「主线程身份转为中层」残留 = **0**；`下一轮拓扑` 残留 = 0。
- **边界**：本轮只改四位置 `SKILL.md` + 三 refs；未改 `rules-7-a/b`、`AGENTS`、`ANCHORSHISTORY`、`public/`、cherry、opencode 源码；未启 dev；未 git；未碰共享核/桥；未跑 GN-004（本轮为口径/文案修正）。
- **后续措辞清理（main-thread）**：`main-thread.md` 的「建中层 ≠ 主线程变中层：把任务交给一个中层子代理，主线程仍是主线程并保留人类信号与最终验收。」改为「建中层：把任务交给一个中层子代理；主线程仍是主线程，保留人类信号与最终验收。」；main ref 新 hash `36173268…`（3,108 B / 50 行），四位置 identical；残留 = 0。其余 skill/middle/leaf/a/b/AGENTS/ANCHORSHISTORY 未动。
- **description + 门 + refs task 语言化（上一轮）**：SKILL description 与先过门改按「第一次/第二次实质工具调用」触发；refs 全量去「拓扑」改为 task 语言（`## 三、下一轮怎么排`；判断/行动用「分几个人做 / 谁先谁后 / 谁并行 / 是否再拆 / 是否建（下级）中层 / 共享口径或窗口 / 新信息推翻原来的做法」；指针标签改「抽象/元纪律」）。新 hash：skill `af706e49…`（3,822 B / 47 行）、main `ddb2dee8…`（3,103 B / 50 行）、middle `021d45b4…`（2,874 B / 48 行）、leaf `c192a18d…`（2,305 B / 41 行）；四位置 identical；SKILL+refs「拓扑」= 0；未跑 GN-004。
- **门 5 文案修正（上一轮）**：先过门第 5 条改为按角色分流「主线程/中层读 ref 的『下一轮怎么排』段；叶读 references/leaf.md 的『规模/角色转换』段」；SKILL 新 hash `c798383e…`（3,889 B / 47 行）；四位置 identical；仅改 SKILL 门 5，未改 refs/a/b/AGENTS/ANCHORSHISTORY；未跑 GN-004。
- **触发钉在「本回合首次实质工具调用完成后」（上一轮）**：description 改为「完成本回合第一次实质工具调用后（拿到第一个结果时）」触发；先过门第 2 条改为「本回合首次实质工具调用完成后」；删除「第一次/第二次调用前」旧触发；直接动作改「命中 2–4」。SKILL 新 hash `f0f0affb…`（3,904 B / 46 行）；四位置 identical；旧触发残留 = 0；仅改 SKILL，未改 refs/a/b/AGENTS/ANCHORSHISTORY；未跑 GN-004。
- **description 改写（本轮）**：只改 frontmatter description，body 一字不动（body hash `852ae0fb…` / 3,023 B 前后相同）；新 description 含「第一个工具结果后的时机 / 可并行或交给别人 / 结论独立核对 / 不降质量更快完成 / 避免全揽与自审 / 一步查询不被拖慢」，无规则语言与元话语。SKILL 新 hash `7de7af82…`（4,085 B / 46 行）；四位置 identical；仅改 description，未改 refs/a/b/AGENTS/ANCHORSHISTORY；未跑 GN-004。

## 11. 100 例 × 5 次 description + 三 refs 委派默认增强（2026-11-04 r2）

- **人类裁决**：自然仍不召回；强制召回后、多次工具调用后出现「独立盲复算看门狗有效性」委派 → 增强有效，但「意识→委派」距离仍长；本轮扩到 100 例 × 5 次并强化三角色向下委派。
- **description**：仅改 frontmatter 行；body 恒为 `f4efc8fc…`。最终 1,013/1024 字符、单行、无 ASCII 双引号。四位置 `d96f71f3…`（4,667 B / 46 行）逐字节一致。
- **100 例评测**（50 should-trigger / 50 should-not；trigger 12 类、should-not 11 类，中英混合，每例 5 次；严格 5/5 与 0/5）：
  | 轮次 | passed | recall | false |
  |---|---|---|---|
  | 基线 | 97/100 | 96% | 2% |
  | r2 | 99/100 | 98% | 0% |
  | r3（同集） | 100/100 | 100% | 0% |
  | **组级新进程独立复跑（r3）** | **99/100** | 100% | **2%（id=88 1/5）** |
  | **r4（定向修复）** | **100/100** | 100% | 0% |
  | **r4b（新进程）** | **100/100** | 100% | 0% |
  | **组级 r5（写回后新进程）** | **100/100** | 100% | 0% |
  - 三次连续新进程全绿（r4 / r4b / r5）；id=29 盲复算 5/5、id=88 纯计算链 0/5 稳定。
  - 过拟合判断：类别级泛化、未写用例原句；但迭代集=评测集、无 held-out，代理评测有天花板效应 → **不可判运行时 100%**。
- **三 refs 委派默认（动作）**：main-thread / middle-layer / leaf 各在「二、行动」下新增 `### 委派默认（动作）`：
  - main：首个结果后出现多来源/多文件/多模块、多个独立部分、共享口径/基线、自建产物结论、需独立核对 → 默认先派/外置；不派写理由；交付前再问「结论谁做/谁独立核对」；同类失败两次 → 第三次前换手；采样外置、综合自留；不拿弱方案否决外置。
  - middle：新独立子闭合/共享基线/叶规模大 → 默认派叶或建下级中层；中层只留组级契约/整合/验收/残差；收口前查每叶是否独立验收。
  - leaf：规模大/多来源/多独立部分 → 转中层或拆叶；自建结论/自算数字 → 请求独立盲复算；同类失败两次 → 第三次前换手。
  - 保留既有「≤3 条命令直接做」「契约 + 净收益」防过度委派；四位置 refs 逐字节一致：main `86b6e59b…`（4,151 B / 60 行）、middle `b6fd7e88…`（3,638 B / 57 行）、leaf `867e9a95…`（2,873 B / 49 行）。
- **不变项**：SKILL body `f4efc8fc…`；rules-7-a `257b0761…`；rules-7-b `69005abc…`；refs 之外无写入。
- **证据**：`test_reports/meta_discipline_test/desc_opt_20261104_r2/REPORT.md`、`integration_verify_report.json`、`leafB/REPORT.md`、`eval_set_100.json`、`results_round4_candidate4.json`、`results_round4b_confirm.json`、`results_lead_confirm_r5.json`。s0401 = `p8/s0401_record.md`。
- **边界**：未启 dev、未 git、未碰共享核/桥、未改 public/cherry/opencode 源码；未跑 GN-004（本轮以 100 例评测 + 人类活测为准）。
