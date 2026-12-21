# f23 · skills 编号重组映射表（V7c · 2026-10-16 人类裁决第 29 条）

> **体系**：四系——阶段工艺 / 治理系 / 方法系 / 元技能系；**编码形式略别 v6**（v6 = 小写 `sNNNN` 四位数字；新 = 大写系首字母 + 序号 + 短横 + 语义名）。
> **历史留痕**：§二 新旧对照即留痕；执行后本表挂 HISTORY.md 引用。**不对称项**见 §三。

## 一、编号规则

| 系 | 形式 | 序号含义 |
|---|---|---|
| 阶段工艺系 | `S<n>-<slug>` | n = 阶段号（0~7，对齐 rules-1 检查点类推进秩序） |
| 治理系 | `G<n>-<slug>` | n = 治理族序（Geass / Homura / GN-004） |
| 方法系 | `M<n>-<slug>` | n = 方法族序 |
| 元技能系 | `X<n>-<slug>` | n = 元技能序 |

## 二、新旧对照（活跃件）

| 新名 | 旧名 | 系 | 依据 |
|---|---|---|---|
| `S2-generating-stable-mocks` | `s0202-generating-stable-mocks` | 阶段工艺 | S2 边界冻结（稳定替身产出） |
| `S3-topology-based-module-splitting` | `s0203-topology-based-module-splitting` | 阶段工艺 | S3 分解构筑 |
| `S4-safe-file-writing` | `s0401-safe-file-writing` | 阶段工艺 | S4 并行推进 |
| `S5-multi-evidence-closure` | `s0402-frontend-triple-gate` | 阶段工艺 | S5 核验（多证据源闭合方法论——原"三闸门"已升级，slug 随之更新） |
| `S7-adapting-contract-changes` | `s0601-adapting-contract-changes` | 阶段工艺 | S7 演进维护（变更适配） |
| `S7-scanning-technical-debt` | `s0602-scanning-technical-debt` | 阶段工艺 | S7 演进维护（交付前体检跨 S6） |
| `G1-geass-contract-forge` | `geass-contract-forge` | 治理 | Geass 点名 instrument（含 s0201 残余并入） |
| `G2-homura-agentsmd-forge` | `homura-agentsmd-forge` | 治理 | Homura 点名 instrument（含 s0301 残余并入） |
| `M1-popper-sword` | `popper-sword` | 方法 | 对抗验证骨架（域无关） |
| `M2-popper-sword-coding` | `popper-sword-coding` | 方法 | coding 域适配层 |
| `M3-popper-sword-agent` | `popper-sword-agent` | 方法 | agent 域适配层 |
| `M4-tenstoneheartslaws` | `cross-branch-coordination` | 方法 | 跨支线协同纪律——定名「**石心十人之律**」（tenstoneheartslaws，TSL 同义；人类第 27 条） |
| `X1-anchor-purification` | `anchor-purification` | 元技能 | 锚点净化执行侧 |
| `X2-acp-skill-creator` | `acp-skill-creator-6-1` | 元技能 | skill 创作 / 评估 / 描述优化（去 "6-1" 来源版本号，谱系见本表） |

## 三、不对称项（人类要求登记）

| 件 | 状态 | 去向 |
|---|---|---|
| `s0201-generating-global-contracts` | 融合归档 | 残余并入 `G1-geass-contract-forge`（确保工艺零丢失）后移出活性目录（归档区见随批决定） |
| `s0301-generating-agent-rules` | 融合归档 | 残余并入 `G2-homura-agentsmd-forge`；同上 |
| `s0101` / `s0102` / `s0103` | **已归位（2026-10-18 f23 E6 更正批）** | `S0-requirement-closure-structuring` / `S1-generating-multiple-schemes` / `S1-merging-schemes`（`.eureka/skills/`；原「未迁（f25 C1）」为二级对齐事故路由，已更正） |
| `eureka-migration` | 未迁（f29 WP3） | 落地时归元技能系（`X3-*` 预留） |
| `kongming-spec-forge` | f25 暂名 | 定名后归位（元技能系候选） |
| `gn004-eurekaspec-review` | f25 暂名 | 定名后归位（治理系 `G3-*` 预留） |
| `gsap×8` / `impeccable` / `performance-lowering-meta` / `technical-writing-friction-diagnostics` | 非 AC 内源 | 不在映射（如需收编另议） |
| `trae-to-opencode-migration` | 开发侧件 | 不在 `.eureka/` 映射 |

## 四、执行记录

- 2026-10-16：映射定稿。
- 2026-10-16：**改名批完成**（委派 `ses_eba2bf53cffexCY4RNgGAjJVwT`）——14 件目录改名 + frontmatter name 更新 + 196 处引用替换（41 文件）；残留复检 0（`.eureka/{rules,agents,README.md,skills}`；豁免=HISTORY/ledger 历史留痕）。M4 定名落地（石心十人之律/tenstoneheartslaws/TSL）。快照 `snapshots/V7c1_pre/`。
- 2026-10-16：**融合归档完成**（委派 `ses_eba19a79fffekZ5fiSfbp7B3e3`）——s0201 残余→`G1/references/生成卡.md`（§E）；s0301 残余→`G2/references/模板宏骨架卡.md`；两原件归档 `.eureka/archive/skills/`（原样保留，sha256 核验）；M4/X1 元污染清扫迁移 HISTORY；S5 description 重写（354 字符）。
- 2026-10-16：规则引用同步（rules-1「两套体系」句修正——S 系编号与阶段号对齐）。
