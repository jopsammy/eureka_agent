# GN-004 复核增补（三审计结论修订）

> 依据：`test_reports/eureka_skill_audit_20261104/gn004/wave3_review.md`（task_id = `ses_e4d4dc4d8ffekUrKuu6BUUL6Qs`）
> 作用：把三份只读审计（A/B/C）的结论与 GN-004 独立复核结果合并为修复口径。**本文件不改写 A/B/C 原文**，只增补差异。

## 一、GN-004 Wave 3 结论

- 结论等级 = **阻断（BLOCKED）**，但阻断源于 5 项 HARD（其中 2 项在本次人类授权的写面之外、2 项为审计已识别的 clear、1 项为留痕缺口）。
- 方法学与 >90% 判定成立；改名在 f25 写面内完整；两项修复内核成立。
- T1 判定不适用（审查对象 = 改名/审计产物，非 spec 四锚），未加载 G3 仪器。

## 二、HARD 项与处置

| ID | 内容 | 写面 | 处置 |
|---|---|---|---|
| H1 | `.trae/documents/AC核文件/words.md:149,151` 使用 bare `gn004-eurekaspec-review`，`:151` Read 回退路径不存在；该文件是 live GN-004 prompt（`modules/模块5_独立评测调度/agent_config/GN-004/GN-004_config.json:4 prompt_ref` 指向它） | **超出本次授权写面**（任务令：只改 `.eureka/skills/**`、`.eureka/rules/**`、`.eureka/README.md`、`.eureka/specs` active 引用、`.eureka/documents` 变更档、必要时 `.opencode/rules`；不改 `.trae` 规则/历史） | **不修，升级残余**。且为**改名前置既有 stale**（旧目录是 `E1-`，words.md 早已用 bare 名），非本次改名引入。精确 diff 见 §五 |
| H2 | S3-topology-based-module-splitting 缺 GN-004 闭门 | `.eureka/skills/**`（本次授权内） | **已修**（GN-004 批准的三处镜像 diff） |
| H3 | `rules-4.md:54` 把投影 skill S7 设为契约变更必经路由，与 rules-0:417,421 冲突 | `.eureka/rules/**`（本次授权内） | **已修**（GN-004 批准措辞；**去掉 §C**，改为 G1 整册 + governance_submit→Geass） |
| H4 | 根 `AGENTS.md:109` 白名单写 bare `kongming-spec-forge` / `gn004-eurekaspec-review`（两目录均不存在） | **根 AGENTS.md = 人类写权，超出本次授权** | **不修，升级残余**。亦为改名前置既有 stale（旧目录是 `E0-`/`E1-`）。精确 diff 见 §五 |
| H5 | 缺 rules-6 变更档 / pre_state 仅 2 个 SKILL.md 哈希 | `.eureka/documents` + 证据域（授权内） | **已修**：变更档 + hash evidence + pre_state；HISTORY.md 超授权，登记残余 |

## 三、对三审计判定的修订

| 项 | 原审计判定 | GN-004 复核 | 采纳 |
|---|---|---|---|
| S3 缺 GN-004 门 | A: clear | 确认 HARD | 修复（H2） |
| rules-4:54 S7 必经路由 | C: clear | 确认 HARD | 修复（H3） |
| S5:70 点名 G3/T1 | A: possible | **审计计级偏高**（原文只说「GN-004 T1」，未写 skill 名） | 降为 no，不修 |
| G2 无 GN-004 | B: possible | 确认不修（G2:56 显式划出 GN-004 域） | 不修 |
| S2→G1 / S7-adapt→G1 | A: possible | 合法（投影→正本方向） | 不修 |
| rules-2:75,109 / rules-0:25 / rules-1:69 / rules-6 伪代码 / checklist CP2 / eureka-migration 标签 | C: possible | 不修（见 C §5.2） | 不修 |
| agents 两处 E1 旧名 | 审计漏 / C 仅记 stale | HARD 未计（任务令非阻断），SOFT S-a | 不修，升级残余（超授权） |
| words.md / 根 AGENTS.md | 三审计均漏 | H1 / H4 HARD | 不修，升级残余（超授权） |

## 四、过度矫正检查（GN-004 全过）

- 路由判据：**路由/权威 → 投影 = 污染；投影 → 正本 = 合法**。
- 唯一过度矫正点 = 原修复建议 rules-4 指向 `G1 §C`；已按 GN-004 纠正为 G1 整册（§C 只覆盖「变更后适配编排」，不是「变更执行工艺」）。
- 未给只读/helper/单步件加门；未改 `validation_record_format` / `hc3_handoff` / S3:125 boilerplate。
- S3 的 State/Closure 增补为族内一致性（S1-merging:91,100 已有形态），不单独计 HARD。

## 五、超授权残余的精确 diff（供后续单独授权修复）

```
# H1: .trae/documents/AC核文件/words.md
:149 `gn004-eurekaspec-review` -> `G3-gn004-eurekaspec-review`
:151 `gn004-eurekaspec-review` -> `G3-gn004-eurekaspec-review`
     `.eureka/skills/gn004-eurekaspec-review/SKILL.md`
  -> `.eureka/skills/G3-gn004-eurekaspec-review/SKILL.md`

# H4: 根 AGENTS.md:109
`.eureka/skills/kongming-spec-forge/**`、`.eureka/skills/gn004-eurekaspec-review/**`
-> `.eureka/skills/X4-kongming-spec-forge/**`、`.eureka/skills/G3-gn004-eurekaspec-review/**`

# S-a: .eureka/agents/GN-004/prompt.md:149,151 与 .opencode/agents/GN-004/prompt.md:149,151
E1-gn004-eurekaspec-review -> G3-gn004-eurekaspec-review
`.eureka/skills/E1-gn004-eurekaspec-review/SKILL.md` -> `.eureka/skills/G3-gn004-eurekaspec-review/SKILL.md`
```

## 六、Final GN-004 复核（Wave 4）

- task_id = \ses_e4d461d94ffeCjUTviFof7v6fw\；报告 = \	est_reports/eureka_skill_audit_20261104/gn004/wave4_review.md\。
- **In-scope verdict = PASS**：H2 / H3 / H5 全部清除；S3 三处与 rules-4:54 与 Wave-3 批准 diff 逐字一致；无过度矫正；授权面内改名完整（20 目录、README=20、rules-1 双本新名、旧名扫描 0）。
- **New HARD = 0**；新增 SOFT N-1（pre_state_full.md 误标为 pre==post）已修复（改为指向 hash_evidence.md 的说明）。
- **Global verdict = BLOCKED（仅超授权）**：残余 H1（words.md）、H4（根 AGENTS.md:109）、S-a（两个 agents prompt E1）、HISTORY 缺行。
- 前置 stale 判定：H1/H4 使用 bare 名，从未匹配旧 \E0-\/\E1-\ 目录 → **改名前置既有 stale，非本次引入**；S-a 使用 \E1-\ → **本次改名引入**（但 \.eureka/agents\ 只读、\.opencode/agents\ 超授权）。
