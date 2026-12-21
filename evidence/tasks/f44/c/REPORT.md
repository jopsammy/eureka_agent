# F44-C 技能一般化 · 交付报告（FC5）

> 工作包：f44-runtime-bundle / **F44-C**（22 个 `.eureka/skills` 一般化 + 红先证测试）
> 日期：2026-12-02 ｜ 状态：**已闭合（program-level）；残余见 §八**
> 召回：每节点显式召回 `G0-zero-mask-meta-discipline-ritual`（别名 Zero / lelouch）。本簇 4 叶 + 1 独立复核均逐节点召回。

## 一、一句话结论

**22/22 个 `.eureka/skills` 通过“无 eureka 仓操作性硬编码”扫描测试（整树 105/105 文本文件、0 违规）；RED 双跑成立（植入即 FAIL、移除即 PASS）；独立复核支持 FC5 闭合。** 残余 2 项（X1 selftest T1 全仓扫描超 5min、`BARE_RE` 对普通引号短语潜在误报）已透明登记，不阻断。

## 二、边界与台账

- 写入面：`.eureka/skills/**` + `test_reports/f44/c/**`。**未碰** `.opencode/skills`、f44 四锚（spec/topology/tasks/checklist/note）、current-note、public/、A/B 文件。
- 台账按任务指令由主线程回填（本工作包不写四锚）。各叶 `task_id`（逐字）：
  - 叶-1 X1：`ses_dca25789dffePl5C4fyoE3NOP4`
  - 叶-2 G2+G3：`ses_dca256107ffehaIN5e3YG5Xzpw`
  - 叶-3 eureka-migration+M4：`ses_dca254482ffe9HpkQUKggXKZ7s`
  - 叶-4 S5+X2+X4：`ses_dca2524a2ffeQYgIIWFqNV5RQf`
  - 独立复核：`ses_dca1c3e65ffe3b8akODXzgu6A0`
- 回退快照：`.trae/documents/archive/20261202_skills_pre/`（整树，107 文件）。

## 三、路径契约（统一）

`PROJECT_ROOT`=用户工程仓根；`EUREKA_ROOT=<PROJECT_ROOT>/.eureka`；`PUBLIC_ROOT=<PROJECT_ROOT>/public`；`SPECS_ROOT=<PROJECT_ROOT>/.eureka/specs`；`EVIDENCE_ROOT` 默认 `<PROJECT_ROOT>/.eureka/documents/evidence`（可配置）；`MODULES_ROOT` 默认 `<PROJECT_ROOT>/modules`（可配置）。

**禁止操作性 token**：绝对 `eureka_agent` 路径、`modules/`·`modules\`、`.trae/`·`.trae\`、`test_reports/`·`test_reports\`、`cherry-studio-v1.9`（含引号内裸目录字面量）。**历史/示例**保留须标 `[historical example]`（仅 `references/` 生效）。

## 四、扫描测试设计（通道 A / FC5 oracle）

- 实现：`test_reports/f44/c/scan_generality.py`（stdlib 引擎 + CLI）；`test_reports/f44/c/test_generality.py`（pytest 包装，5 测试）。
- 扫描面：**整个 skill 目录树**（SKILL.md / references / scripts / assets / config / frozen-examples 等文本后缀；含 `.html` 等），排除 `HISTORY.md` 与二进制。
- 禁止：绝对仓路径（任意盘符/斜杠形态，大小写不敏感）+ 上述 token（正/反斜杠）+ 引号内裸目录字面量。
- 白名单：`eureka-migration/` 的 `.trae` 迁移源（仅 `.trae`，同行 `test_reports` 仍拦）；`references/` 内 `[historical example]` 行/文件头（前 8 行）；`public/`、`.eureka/` 天然放行。
- 判定值：命中=FAIL（exit 1）；零命中=PASS（exit 0）；读错=ERROR（exit 2）。

## 五、22 个 skill 改写清单（9 改 / 13 复核未改）

改写的 9 个（其余 13 个经扫描确认为“路径已一般”，仅复核不改语义：G0/M1/M2/M3/S0/S1-generating/S1-merging/S2/S3/S7-adapting/S7-scanning/X5 + G1）：

| # | Skill | 改了什么 | 为什么 |
|---|---|---|---|
| 1 | **G2-homura-agentsmd-forge** | `references/三查清单.md:31/32/47/48`、`稽核口径.md:31/43` 的 `d:\eureka_agent\modules`/`.trae\specs` → `{MODULES_ROOT}`/`{SPECS_ROOT}`；`自我认知生成规范.md:12` → `{MODULES_ROOT}/模块N_中文名/AGENTS.md`；`:29/59/60` 具体模块实例行末标 `[historical example]` | 去绝对仓路径与 `modules/`、`.trae/`；保留真实历史实例 |
| 2 | **G3-gn004-eurekaspec-review** | `SKILL.md:41` `.trae/documents/` → `.eureka/documents/` | 变更留痕落点对齐产品侧 |
| 3 | **X1-anchor-purification** | `SKILL.md:78/195`、`references/craft-anchor-purification.md:5`、`write-safety-and-routing.md:62/224/225/236` 的 `.trae`→`.eureka`；`scripts/craft_audit.py`：`--root .trae/documents`→`.eureka/documents`、`PRUNE_VENDOR` 去 `cherry-studio-v1.9`（改环境变量可增补）、`L1_EXCLUDE_SUBSTR`→`.eureka`、`build_target_index` scopes 去 `cherry-studio/test_reports/.trae/modules`、selftest 夹具 `test_reports/`→`evidence/`；`scripts/purify_scan.py` 默认 `DEFAULT_ANCHOR_ZONE_DIRS`→`.eureka/specs`、`CONTRACT_REF_RE`→`.eureka[/\\]specs`、`_under_eureka` 等；`scripts/selftest.py` 31 处 `.trae`→`.eureka`；`scripts/verify_routing.py:102` `DEFAULT_LIVE_DIRS`→`.eureka/...` | 目标=任意 AC 项目锚点净化；默认 root/dirs 从 `.trae`→`.eureka` |
| 4 | **eureka-migration** | `SKILL.md:11` 增「迁移源可以是任意项目（`.trae/**`/`.opencode/**` 或其它 legacy），`public/` 仍为契约根」；`references/批量迁移校验.md:67/110` `test_reports`→`{EVIDENCE_ROOT}`；`.trae/**`/`.opencode/**` **原样保留** | 人类裁决=任意项目 legacy→.eureka；迁移源白名单 |
| 5 | **M4-ringofamphoreus** | `references/05_anti-patterns-meta-contamination.md:78` 「evidence/ 或 test_reports/」→`{EVIDENCE_ROOT}/`；`references/06_case-evidence-and-checklist.md` 文件头加 `[historical example]` | 通用证据根 + 历史案例整文件豁免 |
| 6 | **M4-tenstoneheartslaws** | `references/04_stress-test.md:99` `test_reports/...`→`{EVIDENCE_ROOT}/...`；`references/05_case-replay-F20F19.md` 文件头加 `[historical example]` | 同上 |
| 7 | **S5-multi-evidence-closure** | `SKILL.md:126/139/171/190`、`references/前端实例章-三重闸门细则.md:23` `test_reports/frontend_gate_...`→`{EVIDENCE_ROOT}/frontend_gate_...`（首次注明默认 `.eureka/documents/evidence`） | 证据根变量化 |
| 8 | **X2-acp-skill-creator** | `scripts/model_runner.py` `_get_project_root`：向上找 `.claude/` → 改找 `.eureka`/`AGENTS.md`/`public` 通用 AC 根；docstring 同步；保留 `.claude/commands` 写入并注明其为 Claude CLI 协议目录 | 工程根发现去 `.claude` 绑定 |
| 9 | **X4-kongming-spec-forge** | `references/四锚规范.md:99` 禁写目录 `modules/` → `{MODULES_ROOT}/` | 去 `modules/` 操作性 token |

## 六、证据（`test_reports/f44/c/evidence/`）

| 证据 | 内容 |
|---|---|
| `green_full.txt` / `green_full.json` | 全量整树扫描：`PASS: 0 operational hardcode violations`，exit 0；覆盖 **105/105** 文本文件（独立复核实测 missed=0） |
| `pytest.txt` | `5 passed`（含逐 token RED 用例：abs/`modules/`/`.trae/`/`test_reports/`/`cherry-studio-v1.9`/裸 `modules`·`test_reports`·`.trae`·`cherry-studio`；含历史豁免边界用例），exit 0 |
| `red_injected.txt` | **RED**：临时 skill 植入 `D:\eureka_agent\modules` → `FAIL: 1 ... [D:\eureka_agent]`，exit 1 |
| `red_removed_green.txt` | 移除探针 → `PASS: 0 ...`，exit 0（探针目录已清理） |

复算命令：

```powershell
python test_reports/f44/c/scan_generality.py                 # 期望 PASS / exit 0
python -m pytest test_reports/f44/c/test_generality.py -q     # 期望 5 passed
```

## 七、独立复核（外置，非实现方）

- 复核者（`ses_dca1c3e65ffe3b8akODXzgu6A0`）首轮发现扫描器 4 项真实缺口（扫描面仅 3 子目录、行级历史豁免过宽、裸目录名漏检、RED 自证偏弱）。
- 实现方已修复：**整树覆盖**（105/105）、**历史豁免收紧到 `references/`**、**新增引号裸目录检测**、**逐 token RED 用例**。
- 复核复验结论：`MISMATCH=0`；三条旧绕过点 + 同行标记假绿 + 整树缺口**全部闭合**；B（语义未破坏）/C（未越界）仍 PASS；**一句话总判：支持 FC5 闭合**。

## 八、残余（不阻断 FC5）

1. **X1 `selftest.py` 精确命令超 §4.16 5min 墙**：其 T1 设计为“自动上溯工程根 + 全仓 `os.walk`”（预存行为，非本次引入），本仓规模下两跑 >300s。语义已用**有界 `--root`** 复跑确认：**23 组 / 135 断言 / 0 失败 / exit 0**；`craft_audit.py --selftest` 16 项全 PASS。**待办：T1 有界化**（本轮不改，避免改动 skill 语义）。
2. **`BARE_RE` 潜在脆性**：对引号内普通短语（如 `"modules directory"`）可能误报；当前语料未触发（scan PASS）。
3. **轻微 prose 残留（非操作性）**：`G2/SKILL.md` 未显式定义 `{MODULES_ROOT}`/`{SPECS_ROOT}` 占位符（自解释）；`S5/SKILL.md:142` 有 eureka 专有 prose（非路径）。均可后续打磨，不影响判据。

## 九、备注

- 扫描器自身为“判据契约”，按 rules-8 描述性锚点纪律维护于 `test_reports/f44/c/`，不擅自改动 skill 语义。
- 历史标记机制：`references/` 内文件头（前 8 行）或行内 `[historical example]`；scripts/SKILL 不被此机制豁免（防滥用）。
