# f23 · R-01 · 判定条目（rules-0 双本收敛）

> 作业依据：B1_judge_protocol.md ｜ 日期：2026-10-16 ｜ 产出：子代理（B1 判定批）

## 一、对象

- 路径：`.trae/rules/rules-0.md` + `.opencode/rules/rules-0.md`（双本，共 2 文件；AC 范式核心行为规则 v6）
- 现状摘要：**DIFF（27 个差异块）**——依 R-00 §3.1 并本 WP 独立复算（§四）：
  - **26 块 = 平台词表 / 调用形态映射**（设计内差异，协议 §二-2）：`AskUserQuestion`→`question`（13 词次）、`NotifyUser`→`notify_user`（14 词次）、`TodoWrite`→`todowrite`（2 词次）、subagent 类型 general 化（4 处）、`launch(…)`→`task(…)`（5 处）、台账表 `actual agent id` 行 `task_id` 增注（1 处）——本 WP 逐词次复算一致（§四③）；
  - **1 块（#4 = §四-4 代码块 L77-86）为「映射 + 语义」混合块**：映射 = `launch(subagent_type="parallel-sub-agent", …)`→`task(subagent_type="general", …)`；**语义差异 1 处 = 并行上限策略**——`.trae` 侧保留 `MAX_PARALLEL_PER_BATCH = 2` / `MAX_PARALLEL_GLOBAL = 3` 两常量与 `assert len(tasks) <= MAX_PARALLEL_PER_BATCH` 批断言（**解锁前旧态**）；`.opencode` 侧已按 **2026-10-05 人类授权**解锁移除、代以 2 行解锁注记（**新态**）；
  - 物理量：trae `01A9ADFC…`（26549 B / 477 行）｜opencode `3145F7F4…`（26502 B / 476 行）；两侧 UTF-8/LF，无排版类差异。

## 二、判定

- **处置码**：**D2（改写）**——对唯一语义差异判「**trae 侧对齐至解锁态**」并给出精确 diff 草案（§三；落地在 V-f23-4 授权后由主线执行）；26 块映射差异按协议 §二-2 登记为**设计内差异**（零写，不要求字节统一）。
- **理由**：
  1. **语义不等价成立（协议 §二-3）**：trae 侧比 opencode 侧**多 3 行可执行规范内容**（2 常量 + 1 批断言）——属协议 §二-3 明列的「规范条款增删 / 策略状态新旧不一」，即**不等价**，须处置（协议给出的处置形态 =「D2 改写使语义对齐，或登记待人类裁决」）。
  2. **收敛方向仲裁（协议 §二-4）——「trae 侧对齐至解锁态」单方向可定案，证据链四环**：
     - **(a) 最新人类授权**：2026-10-05 人类指令（变更档 §一 原文引）：「对本项内.opencode\rules内的规则进行解锁：**不再有并行最大数的限制**。授权。」——解锁为该项最新生效裁决，且被 B1 协议 §二-4 原文列为仲裁基准例；
     - **(b) 项目级现行口径**：根 `AGENTS.md` §4.16-3（2026-10-11 人类修正）载「**并行上限已由 2026-10-05 人类授权解锁**」「**不设固定并行数自限**」——解锁已成项目级规范性表述（非仅 opencode 本侧事件）；trae 本若保留可执行上限，即与现行最高优先级规则载体相抵；
     - **(c) 债务同步令**：`OPENCODE_MIGRATION.md` §0 登记「`.trae/rules` 与 `.opencode/rules` 形成双本——**后续规则更新须两边同步**（本批仅作一次性派生，不同步机制待后续断面裁决）」——f23 即该「后续断面」；2026-10-05 解锁 = 未同步至 trae 侧的规则更新（变更档 L58 亦登记「双本差异为**既有债务**」）；
     - **(d) 对象性质**：f14 spec §13.4 修正 1（2026-09-30 人类第三轮调优迁移）已登记 AC 技术报告自陈逐字「**是 AC 范式 V6 在 TRAE 参考系下形成的实现参数，而不是 AC 范式定义中的普遍常数**」——上限 2/3 自始非范式普遍常数，移除不构成范式语义损失（变更档 §一 根因同判）。
  3. **反方向排除**：opencode 侧回退至锁定态 = 直接违反 2026-10-05 人类授权（「不再有…限制」）⇒ 不可取；双本维持现状 = 语义长期不等价，违反不变量 I6（双本语义对齐）与 C-f23-2（差异须仅剩设计内差异）⇒ 不可取。⇒ 唯一自洽方向 = **trae 侧对齐至解锁态**。
  4. **其余 26 块逐块复检**：全为两平台机制各自原生形态的词表 / 调用形态映射（协议 §二-2），规范语义同一——**除 §四-4 外无第二处语义差异、无遗漏块**（复检依据：R-00 §3.1-A 全表 27 块清单 + 本 WP `--unified=1` 差分实测 27 块逐块核对；见 §四①②）。
  5. **排他性检验（D1 / D3~D7 不成立）**：非 D1（trae 侧存在可执行规范内容的增删，非「已适配 eureka 的最小对齐」；属策略状态刷新型**内容改写**，R-06 §二-3 亦以「rules-0 §四-4 并行上限那类策略性漂移 ⇒ 刷新性改写」与本对象互别）；非 D3（无 madoka/homura 运行时承载此策略）；非 D4（非集群协同语义）；非 D5（非退役删除）；非 D6（不在 `public/**` / `.anchors/**` 锁死面）；非 D7（AC 本体规则）。⇒ 唯一择一落 **D2**。
  6. **不判「待裁决」的理由**：方向仲裁链（理由 2 四环）已达单向可定案强度；且落地前另有 **V-f23-4**（`.trae/rules/**` 写前 L3 授权）作人类放行闸门——方向与放行双保险；按协议 §二-5 无需以「待裁决」重复承载（字面范围反读与重开路径见 §五-1）。
- **证据**：
  - R-00 ledger `rules_diff_ledger.md` §二 行 1 + §3.1-A（27 块逐块）+ §3.1-B（语义差异登记与复算口径）+ §六 行 1/2（sha256 全量）。
  - 变更档 `.trae/documents/20261005_模块0_opencode并行上限解锁.md`：人类授权原文（L14）、根因分析（L22）、执行结果/残扫（L52-57）、双本差异登记（L58）、三段交接（L61-65）。
  - 改前快照 `.trae/documents/archive/assets/entry/20261005_opencode并行上限解锁_改前快照/rules-0.md`：Test-Path=True；sha256 = `1C8D4E9D19CA1E782D2E323811C6A4892F714E70E193A0E09B002C728CF1F410`（= 变更档 L40/L54 所载，本 WP 复算一致）。
  - `OPENCODE_MIGRATION.md` §0（边界表「`.trae/**` canonical / 只读」+ 已知债务登记）+ §9 台账 R2 行。
  - 根 `AGENTS.md` §4.16-3（2026-10-11 人类修正口径）。
  - f14 spec §13.4 修正 1（AC 技术报告自陈逐字）。
  - 本 WP 独立复算（§四，2026-10-16 实测）。

## 三、落地计划（草案 · 本任务不执行）

- **动作**：**改写**（trae 侧 §四-4 单块，共 3 行动作：2 行替换 + 1 行删除；opencode 侧零写）
- **拟写文件清单**：`.trae/rules/rules-0.md`（唯一；执行期落）
- **变更内容（diff 级）**：

  **被替换段落原文引用（trae 侧现态 §四-4 代码块，L76-88）**：

  ```python
  # 继承自: AC范式v6 四-4
  MAX_PARALLEL_PER_BATCH = 2  # 单批并行上限，与Skill矩阵/s0203对齐
  MAX_PARALLEL_GLOBAL = 3     # 全局并行上限（含非并行分支）
  def dispatch(task):
      if task.marked("[P]") or task.complexity_worth_isolated_ctx():
          return launch(subagent_type="parallel-sub-agent", task=task)
      return execute_inline(task)
  def batch(tasks):
      assert len(tasks) <= MAX_PARALLEL_PER_BATCH
      for r in [dispatch(t) for t in tasks]:
          if r.failed: rollback_branch_only(r.task)
  ```

  **精确变更（old → new）**：

  变更 A（trae L78-79 → 解锁注记 2 行）：
  - old：
    ```
    MAX_PARALLEL_PER_BATCH = 2  # 单批并行上限，与Skill矩阵/s0203对齐
    MAX_PARALLEL_GLOBAL = 3     # 全局并行上限（含非并行分支）
    ```
  - new：
    ```
    # 2026-10-05 人类授权解锁：不再有单批/全局并行最大数限制。
    # （原 MAX_PARALLEL_PER_BATCH=2 / MAX_PARALLEL_GLOBAL=3 及批断言已移除；原文保真 → 变更档 20261005_模块0_opencode并行上限解锁.md + 改前快照）
    ```

  变更 B（trae L85 删除）：
  - old：
    ```
        assert len(tasks) <= MAX_PARALLEL_PER_BATCH
    ```
  - new：（删除，行数 −1）

  **等价的统一差分式（供落地直接摺合）**：

  ```diff
  @@ -77,10 +77,9 @@ §四-4
   # 继承自: AC范式v6 四-4
  -MAX_PARALLEL_PER_BATCH = 2  # 单批并行上限，与Skill矩阵/s0203对齐
  -MAX_PARALLEL_GLOBAL = 3     # 全局并行上限（含非并行分支）
  +# 2026-10-05 人类授权解锁：不再有单批/全局并行最大数限制。
  +# （原 MAX_PARALLEL_PER_BATCH=2 / MAX_PARALLEL_GLOBAL=3 及批断言已移除；原文保真 → 变更档 20261005_模块0_opencode并行上限解锁.md + 改前快照）
   def dispatch(task):
       if task.marked("[P]") or task.complexity_worth_isolated_ctx():
           return launch(subagent_type="parallel-sub-agent", task=task)
       return execute_inline(task)
   def batch(tasks):
  -    assert len(tasks) <= MAX_PARALLEL_PER_BATCH
       for r in [dispatch(t) for t in tasks]:
           if r.failed: rollback_branch_only(r.task)
  ```

  **落地后块态（trae 侧 §四-4）**：

  ```python
  # 继承自: AC范式v6 四-4
  # 2026-10-05 人类授权解锁：不再有单批/全局并行最大数限制。
  # （原 MAX_PARALLEL_PER_BATCH=2 / MAX_PARALLEL_GLOBAL=3 及批断言已移除；原文保真 → 变更档 20261005_模块0_opencode并行上限解锁.md + 改前快照）
  def dispatch(task):
      if task.marked("[P]") or task.complexity_worth_isolated_ctx():
          return launch(subagent_type="parallel-sub-agent", task=task)
      return execute_inline(task)
  def batch(tasks):
      for r in [dispatch(t) for t in tasks]:
          if r.failed: rollback_branch_only(r.task)
  ```

  > 注：`launch(subagent_type="parallel-sub-agent", task=task)` 行保持 trae 原生形态——属映射类设计内差异，**不**随本改写统一；注记 2 行与 opencode 侧 L78-79 逐字镜像（措辞选择见 §五-2）。

- **执行前置**（全部为执行期要件；本任务不执行）：
  1. **改前快照**（topology §八 纪律）：trae 侧现态落 `test_reports/f23/snapshots/` 或 `.trae/documents/`（建议同规命名），SHA256 记录（现值 `01A9ADFC…947FBB`）；
  2. **V-f23-4**（`.trae/rules/**` 写前授权）：`ec7_action_gate` → L3 `question`（批准 / 拒绝 / 暂停）。D2 不属 D4/D5 ⇒ 不挂 V-f23-2 / V-f23-3；本对象写面属 V-f23-4 管辖；
  3. **s0401 写前闸门**（核心资产判定；spec §七 红线：对 `.trae/rules/**` 的写入须过 `ec7_action_gate` + s0401）；
  4. **rules-6 变更档**：落地留痕（`YYYYMMDD_模块0_…md`）+ 改后 SHA256 / 行数回填；R-00 ledger §3.1-B 语义差异项届时按「已消解」收口（建议主线程于 CP-f23-V 一并登记）；
  5. 同批并行无冲突：与本 WP 同批他项仅存 E7 并行边；本 WP 写面 = trae `rules-0` 单文件。

## 四、复算方式

> 均本次实测（2026-10-16）；①~③ 为只读现状复算，④ 为落地后复算（执行期）。

```powershell
# ① 块级差分（现状；本次实测 = 27 块，其中 #4 含并行上限语义差）
git --no-pager diff --no-index --unified=1 -- d:\eureka_agent\.trae\rules\rules-0.md d:\eureka_agent\.opencode\rules\rules-0.md | Select-String '^@@'

# ② 双本一致性（checklist §二 R-01 行规范命令；现状 = 27 块级差异、无排版差异）
Compare-Object (Get-Content d:\eureka_agent\.trae\rules\rules-0.md) (Get-Content d:\eureka_agent\.opencode\rules\rules-0.md)

# ③ 语义差异点核验（现状；本次实测值）
Get-FileHash -LiteralPath d:\eureka_agent\.trae\rules\rules-0.md -Algorithm SHA256      # 01A9ADFC…947FBB（26549 B / 477 行）
Get-FileHash -LiteralPath d:\eureka_agent\.opencode\rules\rules-0.md -Algorithm SHA256  # 3145F7F4…36ADBF（26502 B / 476 行）
#    MAX_PARALLEL 词次 = trae 3 / opencode 2（后者仅存于解锁注记）；「解锁」词次 = 0 / 2；
#    `assert len(tasks)` = 1 / 0；`AskUserQuestion` 13/0；`NotifyUser` 14/0；`TodoWrite` 2/0；`launch(` 5/0；`parallel-sub-agent` 5/0；
#    变更档 Test-Path = True；改前快照 sha256 = 1C8D4E9D…F410（= 变更档所载）。
Test-Path -LiteralPath d:\eureka_agent\.trae\documents\20261005_模块0_opencode并行上限解锁.md   # True

# ④ 落地后复算（执行期 · V-f23-4 授权后；对齐 C-f23-2 口径）
#    期望：MAX_PARALLEL = 2/2、「解锁」= 2/2、`assert len(tasks)` = 0/0、行数 = 476/476；
#    Compare-Object / 块级差分输出 = 仅剩映射类差异（27 块全为设计内差异）⇒ C-f23-2「差异=0（或仅登记的设计内差异）」满足。
```

- **闭合信号对账（checklist §二 R-01..R-09 行）**：「每本：1 条唯一处置」= 本条 D2（trae 侧 1 块改写 + 映射差异登记）✓；「落地差异复算」= 上式 ④ ✓。
- **独立闭合判据对账（topology §3.1 R-01 行原文）**：「对 rules-0 作唯一处置判定（D1~D7）并落地，双本一致性断言应通过」——处置 = D2（唯一）；落地 = 上述单块改写（执行期）；落地后一致性断言 = 差异仅剩映射类（复算 ④）✓。

## 五、遗留与观察

1. **字面范围反读与重开路径（为何不判「待裁决」的完整交代）**：2026-10-05 授权字面范围 = 「.opencode\rules」；当时 trae 侧未动系**该批写面边界**所致（变更档 L16：`.trae/**` 只读不动），且变更档 L58 明示「双本差异为既有债务」、OPENCODE_MIGRATION §0 明示「后续规则更新须两边同步」——**trae 侧对齐是在途债务，而非稳定的「设计意图」**。方向仲裁链（§二-理由 2 a~d）+ V-f23-4 人类放行闸门构成双重保障。若人类在 V-f23-4 阶段对方向另有裁示（如：明确要求 trae 保持旧态、承认双本语义差异为常态），按 checklist §六 重开条件（「判定法或判定要点裁决变化」）重评本条；该情形下 C-f23-2 的「设计内差异」清单须将该语义差异另类显式入册（不得沉默搁置）。
2. **注记措辞的落地选择（不影响规范语义）**：本草案采「与 opencode 侧逐字镜像」注记（最大化两本注记一致）；执行期亦可选择在注记追加 trae 侧同步指认（如「trae 侧同步落地 = f23 R-01」）或改指 f23 落地变更档——属留痕指向的表述选择，由主线在 V-f23-4 一并定；两方案规范语义等同。
3. **跨对象指引（S 路一致性锚点）**：解锁批残留登记的非规则侧复述（`s0102-generating-multiple-schemes` L36/L60、`s0203-topology-based-module-splitting` L37/L84/L133，均含「单批 ≤2 / 全局 ≤3」类表述）属 **S-02 / S-06 对象判定面**（本 B1 批并行进行）；本判定确立的方向（解锁 = 生效态）为彼两 WP 提供一致性锚点——其处置（改写 / 保留）应以「不设固定并行上限」口径为准。
4. **债务收口观察**：本 WP 落地后，OPENCODE_MIGRATION §0 债务中「本次解锁未两边同步」这一差额即告偿还；但「**同步机制**（后续规则更新如何两边同步）」仍为开放项（原文「不同步机制待后续断面裁决」）——建议在 f23 收口（CP-f23-V / C-f23-8 接口表）与 f24 基线条目（spec §九：收敛后双本一致性复算纳入基线）中显式承接。
5. **无其他遗留**：27 块全部归因（26 映射 + 1 语义 → 本判定处置），无沉默搁置项；不触 V-f23-2 / V-f23-3；悬空请示 = 无。
