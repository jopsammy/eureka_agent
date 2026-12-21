# f33 · 05 执行计划（分批 / 闭合判据 / 回退锚点）

> 上游：本批（分析批，只读）→ 立案（主线程据本目录产出）→ 本计划各批执行。
> 资源纪律：本支线为**静态文件作业**，无 dev 实例 / 无 spawn / 无压测负载 → §4.15/§4.16 重载约束不触发；仍遵守「先文档后动作」（rules-6）、「每次写前过 s0401 闸门」（若触碰受保护/交接锚点）、「转化产物落地前自检」（§4.13 器械自检精神）。

## 〇、前置条件（执行前必须全部满足）

| # | 条件 | 状态 |
|---|------|------|
| P1 | 人类裁决「切掉 + 独立支线 + 转化」= 已具备（2026-10-18）| ✅ |
| P2 | cherry 修改面扩展登记：把「技能面切净」登记为 §4.2 例外（或 f33 spec 明确授权） | 待（D6） |
| P3 | 跨支线协同通告（G-f31-3 家族）：f33 ↔ f31 ↔ f30/f27，取得 ack 与窗口 | 待（执行批前置） |
| P4 | 转化口径裁定：M1-M4 取舍（尤其 M4 形态）与命名 | 待（D2/D5，可先 B1） |
| P5 | 转化批产出经校验通过（残留扫描 + frontmatter）| B1 内闭环 |

## 一、批次计划

### B0 = 分析批（本批，已完成）
- 产出：本目录 6 文件 + 4 manifest + 2 HEAD 锚。
- 闭合判据：文件在位；清单可复算（`git ls-files` 计数 95/102/25/25 复验）。✅

### B1 = 转化批（写 `.opencode/skills/**`，不动 cherry）
1. 先写 `.trae/documents/YYYYMMDD_模块0_技能转化批.md`（rules-6）；
2. 按 M1→M2→M3（→M4 如裁）执行；每件独立闭环；
3. 机械校验：`quick_validate.py` + 残留扫描（03 §3.5 表）+ 文件对齐；
4. 产出转化记录（源文件清单/hash → 目标清单/裁剪说明）。
- **闭合判据**：目标目录各件在位；frontmatter 全绿；残留硬命中 = 0；命名冲突复算 = 0；留痕文档在案。
- **回退锚**：目标为新目录 → 回退 = 删除新目录（无 VCS 历史损失；参考源仍在 cherry HEAD）。
- **风险注记**：M3 裁剪需产出「剔除清单+理由」；M2 重写部分逐段标注来源。

### B2 = 主体删除批（cherry-studio-v1.9：G1 + G2）
1. 执行前：**快照**——`git -C cherry-studio-v1.9 status --porcelain -- .claude .agents scripts` 留档 + 哈希证据（本目录 manifest 即基准）；
2. 删除 `.claude/skills/`（10）与 `.agents/skills/`（85）、`scripts/skills-{common,check,sync}.ts`（3）；
3. 复核：`git status --porcelain` 的 D 集合 == 预期清单（逐条 diff 比对，98 条）。
- **闭合判据**：D 集合精确匹配（98）；无预期外文件变动；抽取记录核对（G1 中 抽取对象全部已有转化副本）。
- **回退锚**：`git -C cherry-studio-v1.9 restore -- .claude/skills .agents/skills scripts/skills-sync.ts scripts/skills-check.ts scripts/skills-common.ts`（对象全部跟踪于 HEAD `da22fb7973`，恢复零损失）。
- **前置**：P2 + P3 + B1 完成。

### B3 = 引用面清理批（G3 + G4 + G5）
1. `package.json`：删 L49-50 两行 + 改 L80 链尾；
2. `ci.yml` L145（及步骤名）删；`prepare-release.yml` L40 清；`pull_request_template.md` L57 清；`CLAUDE.md` L20/L36 清；
3. `.gitignore` L54-55 删两行；
4. 复核：`grep -rn "skills:sync|skills:check|\.agents/skills|\.claude/skills"`（限 scripts/.github/CLAUDE.md/package.json/.gitignore）→ 0 命中。
- **闭合判据**：残留检索 0；改动行与原文件 diff 仅为预期 hunk；`ci:basic-check` 字符串不再含 skills。
- **回退锚**：`git restore -- <各文件>`。
- **与 B2 顺序**：可在 B2 同批（推荐紧密衔接，避免中间态 CI 链断裂），但两个独立判据分别复算。

### B4 = 产品面孤儿资源批（G6，独立）
1. 删除 `resources/skills/`（19）+ `resources/builtin-agents/cherry-assistant/.claude/`（5）；
2. 复核：`git status` D 集合 = 24；静态核对（grep `resources/skills|builtinSkills|installBuiltinSkills` 在 src/ scripts/）→ 0 消费者（已知 D 文件除外，若引用仅在 D 文件内则注明）；
3. 打包核对（二选一）：跑 `pnpm build:check` 或最小静态核对 `electron-builder.yml` 资源面（推荐静态核对 + 记录未做产物级复核）。
- **闭合判据**：D = 24；引用扫描 0；打包配置无悬挂路径；观察项（agent.json `skills` 元数据悬挂）登记。
- **回退锚**：`git restore -- resources/skills resources/builtin-agents/cherry-assistant/.claude`。
- **前置**：D3 裁定（是否并入本支线）。

### B5 = 对账收口批
1. 回写 `f31` ledger：C02-005 → 已执行/闭合（附本目录证据指针）；核对 C02-007 空壳族与本次删除无交叉漏项；
2. 更新 f33 锚点：spec/note/current-note 七字段（如已立案）；
3. 复算总闭合：`git status`（v1.9）技能相关 D 集合 = B2+B3+B4 预期全集并集；残留检索 0；
4. GN-004 独立审查（支线闭合前）+ 人类闭合裁决点。
- **闭合判据**：三方对账（预期清单 / git 实测 / 抽取记录）一致；f31 联动登记在案；GN-004 通过或警示放行且人类裁决闭合。

## 二、闭合与取证（每批通用）

- 每批留痕：`test_reports/f33/batch_N_<名称>/`（命令输出、before/after 清单、残留扫描输出原文）；
- 每批「红先证」精神应用：**残留扫描判据先证能红**（构造含 `skills:check` 的假样本跑一次命中）再用于判绿；
- 复算命令（示例）：
  ```powershell
  git -C D:\eureka_agent\cherry-studio-v1.9 status --porcelain -- .claude .agents scripts resources
  git -C D:\eureka_agent\cherry-studio-v1.9 ls-files .claude .agents   # 应逐批减少至 0
  ```

## 三、回退锚点总表

| 批 | 回退锚 | 方式 |
|---|--------|------|
| B1 | 新增目录（无历史） | 删除新目录；源仍在 cherry HEAD |
| B2 | v1.9 HEAD `da22fb797343fd3760e5dd2d467eda9bf0017632` | `git restore -- <paths>`（或 `git checkout HEAD -- .claude .agents scripts/skills-*.ts`） |
| B3 | 同上 | `git restore -- package.json .github/workflows/ci.yml .github/workflows/prepare-release.yml .github/pull_request_template.md CLAUDE.md .gitignore` |
| B4 | 同上 | `git restore -- resources/skills resources/builtin-agents` |
| 全局 | v1.9 工作树当前**另有** S1 遗留 D 条目（21 件，见 01 §四）——回退时**只 restore 本支线对象路径**，不得整树 checkout（防误还原他支线/他批面的在产改动） | 精确路径 restore |

## 四、待决点（呈主线程/人类）

| # | 待决 | 影响 | 建议 |
|---|------|------|------|
| D1 | `cherry-studio/`（v2.0.0-rc.4）副本的**工程身份与技能面归属**——它未列入 AGENTS §4.2 资产表；其技能面（90+12）是否属本次「切掉」范围 | G7 是否立批；转化抽取源寿命 | 建议：转化抽取完成后，随 v2 副本整体生命周期处置（若副本为临时参照物）；**不建议**对其单独立批切净 |
| D2 | 转化取舍终裁：M1-M3 执行、M4 是否转化（skill 化 vs 族册增补） | B1 范围 | 建议：M1-M3 执行；M4 采族册增补（避免与既有 MDLT 手册双源），性能 playbook 增量登记族册 |
| D3 | G6 产品面孤儿资源是否并入 f33 切净 | B4 立项 | 建议：并入（独立批），与「上游 skill 不留 cherry」的总口径一致 |
| D4 | G4 引用面删除深度（删 vs 停更 vs 留骨架） | B3 改动面 | 建议：删引用保留骨架（CLAUDE.md/PR 模板/两 workflow 文件本体保留） |
| D5 | 命名终裁：`code-review`（vs 保名 `gh-pr-review`）、`react-best-practices`（vs 保名） | B1 落点 | 建议：去 gh-/vercel- 前缀的通用名（本仓无 gh 流程；rules/ 源自 Vercel 在文内注明） |
| D6 | P2 登记落点：§4.2 例外行 vs f33 spec 授权条款 | 边界合规 | 建议：**两者都做**——§4.2 cherry 行补「技能面切净（f33）」；f33 spec 记录完整对象集与证据指针 |
| D7 | 与 f24（.opencode/skills 同波）的落地协调时机 | B1 并行安全 | 立案时向 f24 状态复核；若 f24 在产 `.opencode/skills` 域，按 §4.15 协同 |
