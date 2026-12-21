# f23 · E5c 批 C 执行报告（G/X/M 系 skills 路径泛化与元污染）

> **执行**：批 C subagent ｜ **日期**：2026-10-17 ｜ **依据**：`ledger/human_review_20261017.md`（裁决 #7 + 批 C 范围）+ 批 C 任务书
> **改前快照**：`test_reports/f23/snapshots/E5c_pre/C_skills_gxm/`（59 文件 + `MANIFEST.sha256`）
> **证据索引**：`batchC_diff.txt`（逐行 diff + post sha256）· `scan_pre.txt` · `scan_post_trae.txt` · `scan_post_scodes.txt` · `scan_post_full.txt` · `metapollution_scan.txt/2/3` · `oldtraces_scan.txt` · `m4_trae_post.txt` · `scodes_eureka_scan.txt` · `v6_convention_scan.txt`

---

## ① 改动清单（8 文件 / 18 处行级改动）

| # | 文件 | 行 | 改动 |
|---|---|---|---|
| 1 | `G1-geass-contract-forge/references/变更适配卡.md` | L49 | `.trae/documents/` 变更档 → 「变更记录锚点（本工程现态：`.eureka/.anchors/documents/`）」下的变更档（后半句 rules-6 引用保留） |
| 2 | `X2-acp-skill-creator/SKILL.md` | L95 | `.trae/documents/` → 「变更/留痕锚点（本工程现态：`.eureka/.anchors/documents/`）」 |
| 3 | `X2-acp-skill-creator/README.md` | L14 | `s0101场景` → 「需求闭合结构化场景（空项目需求碎片化；未迁件·预留 S0-/S1-）」（去旧码 + 未迁标注，对齐 batch A 口径） |
| 4 | `M4-tenstoneheartslaws/references/03_anchor-template.md` | L72 | 落点惯例泛化：「协同锚点落工程文档留痕区，命名 `YYYYMMDD_<模块\|域>_<主题>协同.md`（本工程现态示例：`.eureka/.anchors/documents/`；历史实例引用另见 05）」 |
| 5 | `X1-anchor-purification/SKILL.md` | L8 | 定位句：去「（`.trae` 体系）」→「AC 系工程构件；生态路径=**体系坐标**、随工程部署——本部署现态示例：规则载体 `.eureka/rules/`、留痕与锚点收纳 `.eureka/.anchors/`、理论存档与工艺锚点族见工程文档区」（保留「体系坐标」） |
| 6 | `X1-anchor-purification/SKILL.md` | L78 | `verify_routing.py` 扫描面：语义（锚点地带 = `specs`/`skills`/`documents` 三类）+ 现态（`.trae/...`，见脚本 `DEFAULT_LIVE_DIRS`） |
| 7 | `X1-anchor-purification/SKILL.md` | L195 | rules-8 → 「工程 rules-8 正本（本工程现态：`.eureka/rules/rules-8.md`）」；理论存档 → 「工程文档区理论存档（本部署现态〔开发侧〕：`.trae/documents/理论存档_锚点体系/…`）」 |
| 8 | `X1-anchor-purification/SKILL.md` | L302 | 受保护路径 `.trae/rules/` → 「规则正本载体——本工程现态 `.eureka/rules/`」 |
| 9 | `X1-anchor-purification/SKILL.md` | L350 | 进度 note 落点 `.trae/documents/` → 「该工程留痕区（本工程现态：`.eureka/.anchors/documents/`）」 |
| 10 | `X1-anchor-purification/skill-canvas.md` | L14 | Guardrail ④ 受保护路径同步泛化（同 #8 口径） |
| 11 | `X1-anchor-purification/references/craft-anchor-purification.md` | L5 | 效力/分类正本双引用泛化（同 #7 口径） |
| 12 | `X1-anchor-purification/references/write-safety-and-routing.md` | L62 | 扫描面表述同 #6 |
| 13 | 同上 | L207 | 与 rules-8 一致性句 → 「工程 rules-8 正本（本工程现态：`.eureka/rules/rules-8.md`）」 |
| 14 | 同上 | L223 | 正本表 ① rules-8 泛化（同 #7） |
| 15 | 同上 | L224 | 正本表 ② 理论存档泛化（同 #7） |
| 16 | 同上 | L225 | 正本表 ③ 工艺锚点族 → 「工程文档区·工艺锚点族收纳点（本部署现态〔开发侧〕：`.trae/documents/工艺锚点族/`）」 |
| 17 | 同上 | L226 | 正本表 ④ `.trae/skills/` → 「工程 skill 库（本工程现态：`.eureka/skills/`）」 |
| 18 | 同上 | L236 | 接驳① 落位路径同步泛化（同 #16 口径） |

> 口径约定（批内统一）：`.eureka/...` 系（已落地）标「本工程现态」；`.trae/...` 系（未迁移面，开发侧现行）标「本部署现态（开发侧）」。快照=可单文件回滚。

## ② 保留类清单（逐条含理由）

| # | 对象 | 理由 |
|---|---|---|
| 1 | `M4/HISTORY.md` `.trae` ×6（L60/81/89/99/101/102） | HISTORY 册（历史留痕）——人类 #7 指定保留类 |
| 2 | `M4/references/05_case-replay-F20F19.md` L4/L53/L56（`.trae/documents/...`） | 一手素材引用（案例材料指针）——人类 #7 指定保留类；复扫结论：**无非材料性旧体系声明**（L29/30/41「解锁」为案例本体术语〔双条件解冻〕，属材料） |
| 3 | `X1/HISTORY.md` `.trae` ×25 | 历史册（同上） |
| 4 | `X1/scripts/`（`craft_audit.py`/`purify_scan.py`/`selftest.py`/`verify_routing.py`）`.trae` ×55 | 维护面——`DEFAULT_*` 常量（`DEFAULT_LIVE_DIRS`/`DEFAULT_ANCHOR_ZONE_DIRS`）与 `_under_trae` 为脚本功能参数/代码标识符；人类 #7 指定保留类 |
| 5 | `X1/SKILL.md` L296「批内一致性」/L431「立即停止本批」、`skill-canvas.md` ⑦ | 操作性纪律条款（同批同改 / 事故停手）——非批内裁定痕迹 |
| 6 | G1「本仓先例/实例（注记）」×2（`变更适配卡` L55、`契约格式卡` L11）+ `替身规范卡` L25 | 领域实例注记（host_protocol 1.0.0→1.1.0、治理信封、f14 契约为本工程事实；所引 `S7-adapting-contract-changes` 已是新名）——非旧体系声明 |
| 7 | `X2/references/` s 码 ×13（`stress-test-environment-guide.md` ×12、`description-four-factor-guide.md` L110 ×1） | **「开发侧真实资源引用 vs 产品侧声明」难判项 → 按策略保留**：均为压测包记录/历史诊断矩阵内的案例上下文（材料）；`s0101/2/3` 系 dev 侧**存活未迁件**（引用仍真实），`s0201/s0301` 系归档件但所指为历史分析对象——改名会失实。**呈 GN-004 复核**（见④） |
| 8 | `X2` 「AC 范式 V6 压测」provenance ×5（SKILL L83、four-factor L3/L118、stress-test L238/L264） | 数据来源标注（材料），非当前文档版本声明；与 `G2/references/三查清单.md` L63 既有引用语境一致 |
| 9 | `M4/references/04_stress-test.md` L25「系统已解锁深嵌套与嵌套后并行」 | 环境事实陈述（平台能力，用于压测规划）——非 `.trae/` 路径、非批内裁定痕迹（低风险观察，见④） |

## ③ 复检输出

### 3.1 活性面 `.trae/` 残留（改后）= 7 条，全部「语义+现态示例」类
1. `X1/SKILL.md` L78 — 扫描面（语义+现态 `.trae/specs|skills|documents`，指脚本常量）
2. `X1/SKILL.md` L195 — 理论存档（现态〔开发侧〕）
3. `X1/references/craft-anchor-purification.md` L5 — 理论存档（同 2）
4. `X1/references/write-safety-and-routing.md` L62 — 扫描面（同 1）
5. 同上 L224 — 理论存档（同 2）
6. 同上 L225 — 工艺锚点族（现态〔开发侧〕）
7. 同上 L236 — 工艺锚点族落位（同 6）

### 3.2 文件级核对
sha256 全量比对：仅上述 **8 文件** 变更（其余 51 文件与快照**逐字节等同**）；无新增/删除文件。post sha256 见 `batchC_diff.txt`。

### 3.3 元污染扫除
活性声明面（SKILL.md + references，排除 HISTORY/scripts）扫 `V7a` / `误报保留` / `批内裁定` / `裁定痕迹` / `修订痕迹` / `迁移窗口` = **0 命中**（改前即 0；「V7a 误报保留先例」类痕迹未见——无直书化/移除对象）。

### 3.4 s\d{4} 扫描（改后）
- G1 = 0；X2 活性面 = 0（README 已去码）；M4/X1 活性面 = 0。
- X2 references ×13（保留·材料，见②-7）；M4 HISTORY ×1 / X1 HISTORY ×2（历史册豁免，豁免口径内）。

### 3.5 其他字面扫查
- `.opencode` 残留：仅 M4/X1 HISTORY 内（历史册保留）。
- `trae`（大小写不敏感）活性面残留：仅上述 3.1 之 7 条 + 保留类所涉行。

## ④ 未确定项 / 呈报（提请 GN-004/主线程复核）

1. **X2 references s 码 ×13 的豁免适用**：我按「references 材料」豁免 + 「开发侧真实资源引用」难判项处理策略保留；若批级复检口径要求清零，需先解决 `s0101/2/3`（未定名）与 `s0201/s0301`（已归档）的替换名问题——建议批级统一裁决。
2. **X2 README L14 去码判断**：按产品侧声明面处理（去 `s0101` + 未迁标注）；如复核认为应保留原码，可自快照单行回滚。
3. **X1 `write-safety` L226 / L350 现态取值**：T4 未逐字给定这两处——我按批内口径推定为 `.eureka/skills/`（eureka 形态 skill 库）与 `.eureka/.anchors/documents/`；呈复核。
4. **M4 04 L25「已解锁」字样**：按环境事实保留；如批级口径要求清「解锁」类字样（V7a 规则面口径），可再处置（低风险）。
5. **X2「AC 范式 V6」provenance ×5**：按材料来源标注保留；呈一致性复核（与 G2 既有语境对齐）。
