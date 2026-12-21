# V7c-1 复检报告（2026-10-17）

> 批 = f23 V7c-1（skills 编号重组：目录改名 + frontmatter name 更新 + 全谱引用同步）
> 执行器 = `v7c1_apply.py`（dry-run 先行，报告 = `apply_report.json/.md`）；复检器 = `v7c1_verify.py`

## 一、残留复检（边界感知：前/后不为 `[A-Za-z0-9_-]`）

| 域 | 14 旧名残留 | 6 旧裸码（s0202/03/0401/0402/0601/0602）残留 |
|---|---|---|
| `rules/` + `README.md` + `skills/`（非 HISTORY） | **0** | **0** |
| `agents/`（批B 域） | 0（现行提示词已含 G1/G2/X1 前缀名） | 0 |
| 其他（.eureka 根） | 0 | 0 |
| HISTORY 类（豁免，历史留痕） | `.eureka/HISTORY.md`（3 行 6 处：L33/L35/L36）；`skills/X1-anchor-purification/HISTORY.md`（9 行 11 处）；`skills/M4-tenstoneheartslaws/HISTORY.md`（4 处，均连字符毗连形态——边界扫描不计） | 同左（s0402/s0401/s0602 各若干） |

> 朴素子串计数仍 >0 = 均为**新名内嵌旧 slug**（`M1-popper-sword`、`G1-geass-contract-forge`、`X1-anchor-purification` 等）或 `craft-anchor-purification.md` 文件名引用——设计使然。

## 二、结构检查

- 目录 before/after = 16 件（14 改名 + `s0201` / `s0301` 原地）——见 `dirs_before.txt` / `dirs_after.txt`。
- 14 件 frontmatter `name:` == 新目录名：**14/14 OK**。
- G1/G2 点名 instrument frontmatter 仍为「仅 name、无 description」形态：OK。
- 损坏模式扫描（双后缀/双前缀如 `S5-...-frontend-triple-gate`、`M2-M1-...`）：**0 命中**。
- EOL 保真：41 个被替换文件 CRLF/LF 与改前快照一致：**0 不一致**。
- 快照对照（85 文件全量比对）：changed = **41**（== 白名单），byte-identical = 44，无白名单外改动、无丢失。
- 模块双落点提示词（`Geass_prompt.md` / `Homura_prompt.md`）：旧名 standalone = 0（已含 G1/G2/X1 名，批内零改动）。

## 三、遗留（登记）

1. `skills/M1-popper-sword/SKILL.md` L105：命名模式 `popper-sword-<域>` 保留原样（新域命名前缀约定未在映射表定义，边界规则未替换）。
2. `skills/S3-topology-based-module-splitting/SKILL.md` L32：「吸收旧 `s402` 的依赖意识」——旧 s402 历史指称，不在映射（保留）。
3. `skills/X1-anchor-purification/references/craft-anchor-purification.md`：**文件名**含旧 slug（文件改名不在批范围；正文内链接一致，边界扫描不计）。
4. `rules/rules-1.md` L57：「阶段编号与 Skill 编号（`sNNNN`）为两套体系」句——元陈述，非名称引用（未动；新体系下是否重述留主线程裁决）。
5. `S5-multi-evidence-closure/SKILL.md` §六「名称说明」与「Rules 引用链」小节：因改名使原「保名 = 零动作」表述失效，最小改写为真值表述（未动效力语义）。
