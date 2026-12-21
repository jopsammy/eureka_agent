# skill-canvas · mdlt-machinery（WP-1.3-A）

> 写者：WP-1.3-A（叶）。上游：`EVAL_CONTRACT.md` v1.0.0（组级冻结）+ 人类 2026-11-19 裁决 D-6 / D-8 + 指导档 §3.2 / §3.2.1。
> **澄清已由 EVAL_CONTRACT v1.0.0 与人类 D-6/D-8 裁决替代，无开放争议**（子代理无 `question`，且边界为冻结契约，不构成降级）。

## 一、Skill Canvas（四格，硬规则：Canvas 填不满不得写 skill）

| 画布字段 | 答案 |
|---|---|
| **Trigger / 触发器** | 任务是"在真实运行环境里验收一个行为"：跑一遍机器活测（MDLT / 通道 B）、经真实 UI 注入提示词、CDP 驱动界面、按 recipe 走 P0–P3、取证据（探针 / 三方对账 / 器械自检）、判断能否进人类活测。**输入边界**：用户说得出"要真实跑 / 要证据 / 要验某条交互链"；说得出或能对上某条 recipe 场景。 |
| **Context / 上下文约束** | 锁死：① 场景必须落在 3 条已注册 recipe（`gov_skill_visibility` / `render_correctness_three_layer` / `eureka_toggle_live`）之一；② 必须声明 `recipe_id` + `version` 且与注册表一致；③ 证据必须 run-scoped 唯一目录；④ 唯一入口 `test_entry_adapter.py`；⑤ 判定值只有 PASS/FAIL/BLOCKED/UNDECIDABLE 四值。 |
| **Action / 动作执行流** | 不可跳过：P0 preflight（前置门不过 → BLOCKED 且不注入）→ P1 drive（动作后立刻读回）→ P2 judge（器械自检成立才判）→ P3 closeout（对账 + 时间墙实际值 + 精确清理）。步骤正文只在 `references/runbook.md`，本 skill 只做路由。 |
| **Guardrail / 防幻觉护栏** | 缺 `recipe_id`/`version` 或未注册 → 拒绝执行（不能伪装通过）；观测未发生 / 器械自检不成立 → 只能 UNDECIDABLE；不得把 `needle>0`、核 API 直连、脚本 `rc`、超时当通过；超墙未获批 → 停手上报、不改写成 FAIL。 |

## 二、acp-skill-creator-6-1 流程节点执行记录（不得手写绕过）

| Core Loop 节点 | 本叶执行情况 |
|---|---|
| 1. Search（本地资产盘点） | 已做：盘点 `.opencode/skills/mdlt-machinery/`（现有 `references/runbook.md` 226 行 / `references/recipes.yaml` 54 行 / `scripts/mdlt_lib.py` / `scripts/test_mdlt_lib.py`，**无 SKILL.md、无 evals/**）；同类样本 = `acp-skill-creator-6-1`、`s0402` 风格（frontmatter 两键 + 路由正文）。未使用 `subagent_type="search"`。 |
| 2. Research（外部资料） | 跳过：本 skill 的域知识全部来自仓内冻结件（runbook / recipes / rules-MDLT / 指导档 §3.2），无需外部检索。 |
| 3. Clarify + Second-confirm | **替代**：边界已由 `EVAL_CONTRACT.md` v1.0.0 与人类 D-6/D-8 冻结，无开放争议（见文首声明）。 |
| 4. Skill Canvas | 本文件 §一（先于 SKILL.md 落盘）。 |
| 5. Plan → confirm | 本文件 §三；确认方 = 组级冻结契约（EVAL_CONTRACT），不再向人类二次确认（子代理无 `question`）。 |
| 6. Implement | `SKILL.md`（路由页，≤80 行）+ `evals/evals.json`（62 条）；按 EVAL_CONTRACT §一/§二 结构。 |
| 7. Evaluate → Iterate | **不在本叶**：62 条实跑、红先证、grading/benchmark 归叶 B 与 lead（EVAL_CONTRACT §七）；本叶只交付用例与自检记录。 |

## 三、Plan（实施前定稿）

1. `SKILL.md` 只做 6 段：frontmatter / 何时用 / 何时不用 / 四阶段一跳指路 / 必须声明 / 落点 / 五条禁令。
2. `description` 按 F1–F4：F1 具体锚点（MDLT、机器活测、通道 B、CDP 注入、真实 UI 注入、探针）；F2 用户口语（跑一遍机器活测、拿证据、能不能进人类活测、live test）；F3「当…时使用 → 给…」+ 不触发边界；F4 缺 recipe/manifest 进不去、不能伪装通过。
3. `evals.json`：31 正 + 31 负；正例 6 类、负例 8 类每类 ≥2；`meta.coverage` 给类别→id 映射；≥8 条中英混写。
4. 自检：行数 / 重复行占比 / schema / id 唯一性 / 覆盖矩阵 / description 四因子，全部实跑落盘于本文件 §四。

## 四、自检实跑输出（2026-11-20，脚本实跑；`description_sha256_12 = 2e2145e6fa9b`）

```text
[1] SKILL.md lines = 59 (<=80) PASS
    description chars = 358 (<=600) PASS
    frontmatter keys = ['name', 'description']
[2] cases total = 62 pos = 31 neg = 31
    ids unique = True | P01..P31 齐 | N01..N31 齐
    schema fields complete = True
    type/expected consistent = True
[3] coverage matrix (each class >=2, ids exist):
    pos 直接点名 MDLT/机器活测/机械活测 n=6 PASS
    pos 通道 B/真实 UI 注入/CDP 活测 n=6 PASS
    pos 按 recipe 执行 P0-P3/前置门/四值 n=6 PASS
    pos 证据/探针/对账/器械自检 n=5 PASS
    pos 能否进人类活测/交付前机测 n=4 PASS
    pos 中英混写与口语 n=4 PASS
    neg 写/跑单测或 vitest n=4 PASS
    neg 纯静态检查/typecheck/lint n=4 PASS
    neg 纯代码重构/改实现 n=4 PASS
    neg 纯文档改写/翻译/润色 n=4 PASS
    neg 只读日志/只查 DB/只查代码 n=4 PASS
    neg 纯 UI 观感确认（不驱动行为链） n=4 PASS
    neg 只问 MDLT 概念/差异不动手 n=4 PASS
    neg 近邻误触发（治理审查/契约校验/性能基准） n=3 PASS
    all cases covered = True (uncovered: [])
[4] non-blank lines: skill = 45 runbook = 186 identical = 1 ratio = 2.22% (<5%)
      dup: |---|---|
    contains '### 通过条件' = False (must be False)
[5] F1-F4 description self-check:
    F1 场景具体性 PASS | 命中: 机械活测/机器活测/MDLT/通道 B/CDP/真实 UI 注入/探针
    F2 用户语言贴合 PASS | 命中: 跑一遍机器活测/拿证据/进人类活测/live test
    F3 任务边界 PASS | 命中: 「当任务要在真实运行环境里验收行为时使用」+「不用于…」
    F4 阻塞性 PASS | 命中: 「没有 recipe 声明与 manifest 就进不去」「不能把 needle>0 或脚本 rc 当成通过」
[6] 用户最可能说的 3 句话 → description 词汇重叠（字符 bigram）:
    跑一遍机器活测，给我证据 -> 7/10 (70%)
    能不能进人类活测了 -> 7/8 (88%)
    按 recipe 跑 P0 到 P3 -> 7/12 (58%)
[7] prompts 含拉丁词（中英混写）= 41 条（≥8 达标）
RESULT: PASS
```

自检口径说明：

- ④ 重复行分母 = `SKILL.md` 去空行后的行数（45），唯一重复行是 markdown 表格分隔线 `|---|---|---|`（落点表 vs runbook 主题映射表），占比 2.22% < 5%。
- `description_sha256_12` = `sha256(description 去首尾空白, UTF-8)[:12]`，取值随最终 description 复算（首次 8c7b83abfc6a 为修订前草稿，已随「机器活测/跑一遍机器活测」补词作废）。
- 本叶**未跑**触发评测（EVAL_CONTRACT §七：实跑 / 红先证 / grading / benchmark 归叶 B 与 lead）；以上仅为交付物静态自检。
