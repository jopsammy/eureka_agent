# f33 · 04 切净清单（cherry 侧删除对象全集）与风险

> 对象 = cherry-studio-v1.9（工作基底）。v2 参照副本同族对象单列（D1 待决）。
> 全部对象相对各自 HEAD 为**跟踪+清洁状态** → 回退锚强（见 05 §三）。
> 删除动作**只进 cherry 自己的嵌套 git 仓**（eureka 根仓对 cherry 目录未跟踪，零影响）。
>
> **执行状态（2026-10-19）**：G1~G5 = **已执行**（f33 B2，人类批准；证据 → [batch_2/](batch_2/)：D=98 / 残留=0 / f31 C02-005 回写）；G6 = **登记不执行**（人类指令：独立批另议）；G7（v2 副本）= 待决。

## 一、分组总表

### G1：开发面技能主体（95 跟踪件）——【转化后删】

> 前置：M1-M3（+M4 如裁）**转化抽取完成并校验通过**后，方可执行删除；抽取过早 = 内容丢失。
> 说明：7/9 件技能均被抽取对象无遗漏核对（③弃用件无抽取需求，可随主删直接删）。

| 对象 | 件数 | 类型 | 备注 |
|---|---|---|---|
| `.agents/skills/`（整树） | 85 | 删 | 7 技 + 4 元文件；v2 副本同族 90 件 |
| `.claude/skills/`（整树） | 10 | 删 | 7 链接指向文件（33-48B 文本，Windows 落盘形态）+ 3 元文件 |

### G2：机制脚本（3 件）——【直接删】

| 对象 | 件数 | 类型 | 备注 |
|---|---|---|---|
| `scripts/skills-sync.ts` / `skills-check.ts` / `skills-common.ts` | 3 | 删 | 目录被删后脚本必坏；无其他调用方（已全维度检索：src/packages 零命中） |

### G3：npm 命令链（改 2 处）——【直接删】

| 对象 | 位置 | 类型 | 备注 |
|---|---|---|---|
| `"skills:sync"` / `"skills:check"` | `package.json` L49-50 | 删 2 行 | — |
| `&& pnpm skills:check` | `package.json` L80（`ci:basic-check`） | 改 1 行 | 删除链尾项，保持其余检查链完整 |

### G4：CI 与引用面（4 文件）——【直接删/改】

| 对象 | 位置 | 类型 | 备注 |
|---|---|---|---|
| `run: pnpm skills:check`（含步骤名） | `.github/workflows/ci.yml` L145 | 删步骤 | 避免 CI 链引用不存在的命令 |
| `.agents/skills/prepare-release/SKILL.md` 指引 | `.github/workflows/prepare-release.yml` L40 | 删/改该指引行 | 上游 release workflow 残留引用；eureka 不跑该 CI，低风险但为「切净」应一并清 |
| `/gh-pr-review` 链接 | `.github/pull_request_template.md` L57 | 删链接（保留自审勾选） | 同上 |
| `.agents/skills/gh-create-pr|gh-create-issue/SKILL.md` fallback 指引 | `CLAUDE.md` L20/L36 | 删 2 处指引句 | CLAUDE.md 为上游 AI 指南；清理后不引已删文件 |

### G5：gitignore 白名单（2 行）——【直接删】

| 对象 | 位置 | 类型 | 备注 |
|---|---|---|---|
| `!.claude/skills/` + `!.claude/skills/**` | `.gitignore` L53-55 区间 | 删 2 行 | 白名单失去对象后为死规则；`.claude/*` 忽略行保留（.claude 目录本身仍被忽略） |

### G6：产品面孤儿资源（删除对象 24 件/副本 + 观察 1 件）——【直接删·独立批】

> **状态（2026-10-19 人类指令）**：G6 = **登记不执行**（独立批另议）。本批仅 B2（G1~G5）执行。

| 对象 | 件数 | 类型 | 备注 |
|---|---|---|---|
| `resources/skills/`（整树：find-skills 1 + skill-creator 18） | 19 | 删 | 消费方已随 S1 删除；**先例核对：`resources/builtin-agents` 被 `BuiltinAgentProvisioner` 局部消费**（仅 agent.json），`.claude/` 子件为孤儿 |
| `resources/builtin-agents/cherry-assistant/.claude/`（plugins.json + skills×4） | 5 | 删 | 同上；删除后 `agent.json` 中 `"skills": [...]` 元数据成**新的悬挂引用**，但该字段当前已无消费者（观察项，不在本批处理） |

### G7：v2 参照副本同族对象（102 + 同族基建）——【待决，暂不动】

- 对象：`cherry-studio/.agents/skills`（90）+ `.claude/skills`（12）+ scripts×3 + package.json/ci.yml/CLAUDE.md 引用面；
- 现状：v2 副本**未列入 AGENTS §4.2 资产表**（工程身份未登记）；它是 f31 A02 使用的「非 v19 对照」材料，且是**本轮转化抽取源**；
- 建议：**保留至转化抽取完成**后再裁决（若 v2 副本整体属临时参照物，其技能面可随副本生命周期处置，不必单独立批切净）。

## 二、执行序（与转化批的耦合）

```
B1 转化批（抽取 + 校验）──▶ B2 G1+G2 删除 ──▶ B3 G3+G4+G5 引用面清理 ──▶ B4 G6 产品面批
                                      │
        （G1 删除前必须：M1-M3 抽取记录 + 残留扫描通过 + 源内容已进 .opencode/skills）
```

## 三、风险表

| # | 风险 | 等级 | 缓解 |
|---|------|------|------|
| R1 | **cherry 本体零改动边界**（AGENTS §4.2）：本切净 = 参考仓相对上游新增 95+ 删除动作 | 高 | 人类 2026-10-18 已裁决「切掉」= 授权来源；立案时须把该例外**登记进 §4.2 或 f33 spec**（口径落点待裁，05 §四 D6） |
| R2 | **跨支线协调**：cherry 树与在产写面相交（f30 本体授权写面在产 / f27 渲染层占位）——f31 C02-005 登记「需 G-f31-3 协同通告」 | 高 | 执行前按 `cross-branch-coordination` skill 发协同通告 + ack（链路：f33 ↔ f31 ↔ f30/f27） |
| R3 | **f31 清单联动**：C02-005 现为「待重裁」态，执行后须回写 f31（已移除）+ 触发闭合 | 中 | B2 完成后同步 f31 ledger 更新；本批已经产出行号级证据供 f31 引用 |
| R4 | **上游再同步冲突**：未来 cherry 与上游 re-merge/re-sync 时被删文件会以冲突形式回来 | 中 | 记录于 f33 spec 未闭合项；再同步属重大动作，届时专项处置 |
| R5 | **构建/打包面**：`resources/**/*` 进包（electron-builder.yml L71/L74）——G6 删除后安装包少 24 文件（功能零影响，消费方已删） | 低 | 删除后跑一次打包冒烟（或仅静态核对资源加载路径零引用） |
| R6 | **CI 链破坏面**：`ci:basic-check` 含 `skills:check`；若只删目录不改链 → 命令必红 | 中 | G3/G4 与 G1 同批执行（清单强制联动） |
| R7 | **Windows 符号链接坑**：`.claude/skills/*` 是 git symlink 的文本落盘形态；执行者不得用 `ln -s`/开发模式重建，直接删文件即可 | 低 | 执行指引写入本清单（已注明） |
| R8 | **`.opencode/skills` 域在产面**：f31 C02-028（S-16 description>1024 RED 未落）与 f24 同波关注 → 转化落地须 ≤1024 且与 f24 波次协调 | 中 | 转化批闭合判据已含 description 校验；落地前查 f24 在产状态 |
| R9 | **S1 已删未提交面叠加**：v1.9 工作树本有 21 件技能同族 D 条目 + 5 空壳（f31 C02-007 族）——新增删除会同池出现 | 低 | 执行时核对 f31 C02-007/C02-011 清单，避免"越权删了别人的待办对象"；空壳目录清理归属 f31 批 |

## 四、需人工确认的风险口径

- G4 引用面（prepare-release.yml / PR 模板 / CLAUDE.md）删除**深度**：推荐「删引用、留文件骨架」；是否随本批 = 立案时确认；
- G6 产品面是否并入本支线（推荐并入、独立批）——D3；
- G7 v2 副本生命周期归属 = 待决 D1。
