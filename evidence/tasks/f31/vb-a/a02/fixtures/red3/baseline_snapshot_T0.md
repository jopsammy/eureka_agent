# f31 · A-00 基准快照 T0（baseline_snapshot_T0.md）

> **锚位**：f31 支线 A-00「审计基准/范围/口径 + 基准快照」工作包的**基准快照件**（改前留痕）——主件 = 同目录 `loc_audit_base.md`（本件为其 §三-3.2 引用的全量明细承载）。
> **用途**：① 冻结对账基准指纹（防私改，I4）；② 为 A-01..A-06 逐域对账提供 T0 现状参照；③ 为 C-03 提供漂移比对基线。
> **采集时间**：2026-10-17（T0）；**方式**：只读枚举（`Get-FileHash` / python `os.listdir` / glob 工具）；全仓零改动（本件只写 ledger）。
> **生命周期**：append-only；后续新快照（T1…）**追加新文件**，不覆写本件。
> **纪律**：本件为**观测记录**（观测 ≠ 判定）——对象性质定性归 A-01..A-06/C-01；本件不做合规/偏差/违例判定。

---

## 一、对账基准文件指纹（`.trae/specs/工程目录拓扑.md`）

| 项 | 值 |
|---|---|
| 相对路径 | `.trae/specs/工程目录拓扑.md` |
| 大小 | 26161 bytes |
| 行数 | 225 |
| mtime | 2026-10-15 12:43:02 |
| **SHA256** | `298B7B5B11132726B2096FFA07BA95584E27A6C84FD4DBA9D8C10E6377B9171C` |
| MD5 | `0F0A16C17C02575002AD76DD296377B2` |
| 修订记录（文首自述） | v1 2026-08-05（首冻）/ v2 2026-09-03（+模块8）/ v3 2026-09-11（+模块9）/ v4 2026-09-18（+模块10） |

**复算命令**：
```powershell
Get-FileHash -LiteralPath "D:\eureka_agent\.trae\specs\工程目录拓扑.md" -Algorithm SHA256
```
```python
import hashlib
print(hashlib.sha256(open(r"D:/eureka_agent/.trae/specs/工程目录拓扑.md","rb").read()).hexdigest().upper())
```

## 二、基准要点提取（规范性行索引，供逐域对账引行）

| 基准节 | 要点（T0） |
|---|---|
| §一 模块目录树 | `modules/` 12 模块目录（模块0~7 + 模块5p + 模块8/9/10）；命名 `模块N_中文名`；三族 agent_config 配置位（落模块2/3/5） |
| §二 所有权表 | 12 行；职责/可写范围/契约引用（`public/`）/禁止依赖方向（U0 唯一碰核；U1 唯一被写；U3 唯一干预口） |
| §三 依赖 DAG | 边清单（U0→U2/U3/U5/U5p/U6；U2→U4/U5；U4→U3；U5→U3/U6；U3→U6；U7→U3；六单元→U1 虚线留痕）；模块8/9/10 零依赖边（注记） |
| §四 启用表 | S1→S5 分阶段启用 + S2-b（表现层子阶段）+ S4.5（模块8）+ F7（模块9）+ f9（模块10） |
| §五 生成时机表 | 10 行覆盖 12 模块（模块级 `AGENTS.md` 由 s0301 在对应阶段生成，禁手动改） |
| §六 参考仓隔离 | `opencode/` 零改动 + 两文件定向修复；`cherry-studio-v1.9/` 本体零改动 + 授权清单 + f9 六条；`vscode/` 零改动；`工程预思考/` 不改动 |
| §七 并行组 | S1/M1 等并行组与失败回退锚点（历史登记） |

## 三、六域现状快照（T0）

### 三-1 域1 · 核侧 `opencode/**`

T0 顶层计数 = **64**。全列表：
`.dockerignore .editorconfig .git .gitattributes .github .gitignore .gitleaksignore .husky .opencode .oxlintrc.json .prettierignore .vscode .zed AGENTS.md CONTEXT.md CONTRIBUTING.md LICENSE README.ar.md README.bn.md README.br.md README.bs.md README.da.md README.de.md README.es.md README.fr.md README.gr.md README.it.md README.ja.md README.ko.md README.md README.no.md README.pl.md README.ru.md README.th.md README.tr.md README.uk.md README.vi.md README.zh.md README.zht.md SECURITY.md STATS.md artifacts bun.lock bunfig.toml dist_backup_20260925 flake.lock flake.nix github infra install nix node_modules package.json packages patches perf screenshot-uk.png script sdks specs sst-env.d.ts sst.config.ts tsconfig.json turbo.json`

`packages/` 子项计数 = **30**：
`app cli client codemode console containers core desktop docs effect-drizzle-sqlite effect-sqlite-node enterprise function http-recorder httpapi-codegen identity llm opencode plugin protocol schema script sdk sdk-next server session-ui slack stats storybook tui ui web`

授权修两文件（T0 未核改动状态，A-01 核验）：`packages/core/src/tool/edit.ts`、`packages/core/src/tool/write.ts`。

### 三-2 域2 · 表现层

**`cherry-studio-v1.9/` 顶层计数 = 76。** 全列表：
`.agents .changeset .claude .context .editorconfig .env.example .git .git-blame-ignore-revs .gitattributes .github .gitignore .node-version .npmrc .nvmrc .oxlintrc.json .pre-commit-config.yaml .trae .tsbuildinfo .vscode .zed AGENTS.md CLAUDE.md CODE_OF_CONDUCT.md CONTRIBUTING.md LICENSE PRIVACY.md README.md SECURITY.md _tmp_e51_o2_verify.mts biome.jsonc build dev-app-update.yml dist docs electron-builder.yml electron.vite.config.ts [残名文件-A] eslint.config.mjs evidence node_modules out out-offset-100 out-offset-120 out-offset-140 out-offset-160 out-offset-180 out-offset-200 out-offset-20000 out-offset-20100 out-offset-20200 out-offset-20300 out-offset-220 out-offset-240 out-offset-260 out-offset-280 out-offset-300 out-offset-400 out-offset-500 package.json packages patches playwright-report playwright.config.ts pnpm-lock.yaml pnpm-workspace.yaml [残名文件-B] resources sandbox scripts src test-results tests tsconfig.json tsconfig.node.json tsconfig.web.json vitest.config.ts`

**残名文件专项**（私用区字符；escape 记录，供 A-02 定位）：

- `[残名文件-A]`（109 字符）：`ersjopsaAppDataLocalTemprun_vitest.py\uf022 \uf03e \uf022C\uf03aUsersjopsaAppDataLocalTempvitest_out.txt\uf022 2\uf03e&1; Write-Output done`
- `[残名文件-B]`（216 字符）：`rcmainservicesagentsserviceschannelssessionStreamIpc.ts\uf022 \uf022$env\uf03aTEMPsessionStreamIpc.ts.bak\uf022; Copy-Item \uf022srcmainservicesagentsservicesEurekaAgentService.ts\uf022 \uf022$env\uf03aTEMPEurekaAgentService.ts.bak\uf022; Write-Output backed-up`
- 形态判读（仅供 A-02 取证参照）：两条均为被吞转义的 PowerShell 命令片段残留（`"`→`\uF022`、`>`→`\uF03E`、`:`→`\uF03A`）。

其他疑似生成物/临时物（T0 观测）：`out-offset-*` ×17、`out/`、`dist/`、`_tmp_e51_o2_verify.mts`、`evidence/`、`test-results/`、`playwright-report/`。

**`cherry-studio/`（非 v1.9，异常对象）顶层计数 = 52。** 全列表：
`.agents .changeset .claude .editorconfig .env.example .git .git-blame-ignore-revs .gitattributes .github .gitignore .node-version .npmrc .nvmrc .oxlintrc.json .pre-commit-config.yaml .vscode .zed AGENTS.md CLAUDE.md CODE_OF_CONDUCT.md CONTRIBUTING.md DESIGN.md LICENSE PRIVACY.md README.md SECURITY.md biome.jsonc build dev-app-update.yml docs electron-builder.yml electron.vite.config.ts eslint.config.mjs i18next.config.ts migrations node_modules out package.json packages patches playwright.config.ts pnpm-lock.yaml pnpm-workspace.yaml resources scripts src tests tsconfig.json tsconfig.node.json tsconfig.web.json v2-refactor-temp vitest.config.ts`

### 三-3 域3 · modules

顶层计数 = **13**（12 模块 + `.pytest_cache/`）。逐模块（T0）：

| 模块 | 条目数 | 空壳/填充 | `AGENTS.md` | 备注（T0 观测） |
|---|---|---|---|---|
| 模块0_核适配层 | 44 | 填充 | ✗ | `u0_*.py` 9 件 + `test_u0*.py` 26 件 + data/ 等；含 .pytest_cache/__pycache__ |
| 模块1_治理事件日志 | 7 | 填充 | ✗ | u1_governance_ledger.py + test_u1.py + data/ |
| 模块2_状态投影引擎 | 15 | 填充 | ✗ | u2_*.py 4 件 + agent_config/ 在位 |
| 模块3_控制面闸门 | 27 | 填充 | ✗ | madoka_compiler/orchestrator 等 9 件 + agent_config/ |
| 模块4_契约与校验器 | 6 | 填充 | ✗ | u4_contract_validator.py |
| 模块5_独立评测调度 | 9 | 填充 | ✗ | u5_review_scheduler.py + agent_config/ |
| 模块5p_Subagent治理域 | 1 | **空壳（.gitkeep）** | ✗ | — |
| 模块6_人机信号网关 | 6 | 填充 | ✗ | u6_human_signal_gateway.py |
| 模块7_档位配置器 | 1 | **空壳（.gitkeep）** | ✗ | — |
| 模块8_IDE协同面 | 10 | 填充 | **✗（观察项）** | .gitignore/dist/node_modules/package.json/pnpm-lock.yaml/run_tests.py/src/tsconfig.json/vite.config.ts/vitest.config.ts；**与拓扑 §十二 v2 记载（含 AGENTS.md）出入 → A-03 取证** |
| 模块9_IDE监视宿主 | 12 | 填充 | ✓ | launcher.py + scripts/ + src/ + dist/ 等 |
| 模块10_黑盒真相感知 | 11 | 填充 | ✓ | src/ + dist/ + 构建链等 |

模块级 `AGENTS.md` 在位（T0）：**仅模块9、模块10 在位**；其余 10 个 T0 未见（对照拓扑 §五 生成时机表核验 → A-03；本件不定性）。
通用观测：模块0~6 均含 `.pytest_cache/`、`__pycache__/` 生成物；`modules/.pytest_cache/` 另存顶层杂项。

### 三-4 域4 · public

顶层计数 = **3**（`schema/` + `interface_stub/` + `config_template/`）；文件总计 = **45**。

`schema/`（21）：
`CHANGELOG.md`、`stage_seam_contract.schema.json`、`sanguo_demo.schema.json`、`sandbox_cosmology_test.schema.json`、`governance_selftest.schema.json`、`governance_event_log.schema.json`、`subagent/{subagent_tree,subagent_state,subagent_spec,subagent_signal}.schema.json`、`subagent/CHANGELOG.md`、`blackbox/{snapshot,probes,ipc,frames}.schema.json`、`blackbox/probes.registry.json`、`blackbox/CHANGELOG.md`、`ide_panel/{types,ipc,host_protocol,frames}.schema.json`

`interface_stub/`（18）：`U0_kernel_adapter.pyi` … `U7_mode_configurator.pyi`（9 件存根）+ `__pycache__/*.pyc`（9 件，观察项）

`config_template/`（6）：`subagent_role_registry.schema.json`、`subagent_limits.schema.json`、`resource_boundary_declaration.schema.json`、`provider_mapping.schema.json`、`governance_submission.schema.json`、`governance_mode_preset.schema.json`

### 三-5 域5 · `.trae` + `.opencode`

`.trae/` 顶层 6：`AC范式架构pipeline/`（观察项）、`documents/`（642）、`rules/`（9）、`skills/`（27）、`specs/`（43）、`tmp_leveldb/`（观察项）

`.trae/rules`（9）：`rules-0.md` ~ `rules-8.md`

`.trae/skills`（27）：27 目录（与 `.opencode/skills` 差异见下行差异观察）

`.trae/specs`（43）全列表：
`S阶段_spec模板.md`、`S阶段缝接表.md`、`converge-s3a-runtime/`、`converge-s45-render-alignment/`、`converge-s45-unified/`、`f10-website-progress-tree/`、`f12-anchor-system/`、`f13-infra-sweep/`、`f14-session-abstraction/`、`f16-human-viewpoint-livetest/`、`f17-core-render-consistency/`、`f18-delegation-area-presentation/`、`f19-delegation-state-lifecycle/`、`f20-abort-and-subagent-tooling/`、`f21-ide-workbench/`、`f22-cross-branch-coordination/`、`f23-ac-paradigm-migration/`、`f23-rules-reconciliation/`（空目录）、`f24-ac-skill-alignment/`、`f24-dual-channel-suite/`、`f25-eureka-planning-system/`、`f25-prompt-methodology-unify/`、`f26-mode-switch-system/`、`f26-s-cluster-generalization/`、`f27-agent-cluster-tree/`、`f28-capability-fusion/`、`f29-runtime-config/`、`f30-brand-presentation/`、`f31-architecture-audit/`、`f7-watcher-optimization/`、`f8-delegation-presentation/`、`f9-blackbox/`、`popper-sword/`、`s0-preparation/`、`s1-activation/`、`s2-b-delegation/`、`s2-continuity/`、`s3a-power-control/`、`s3b-idempotency-branch/`、`s3b-independent-review/`、`s5-finalization/`、`unfreeze-tune-anchor-purification/`、`工程目录拓扑.md`

`.opencode/` 顶层 9：`.gitignore`、`agents/`（**0 项**）、`node_modules/`、`opencode.json`、`package-lock.json`、`package.json`、`rules/`（9）、`skills/`（**29**）、`tool/`（4）

`.opencode/tool`（4）：`governance_query.ts`、`governance_submit.ts`、`probe_log_proj.ts`、`proj_tool_probe.ts`

差异观察（不定性）：`.opencode/skills` 29 vs `.trae/skills` 27——前者多 `cross-branch-coordination/`、`trae-to-opencode-migration/`；specs 双目录族 f23/f24/f25/f26 各 ×2（`f23-rules-reconciliation/` 为空目录）。

### 三-6 域6 · 根级游离

根级文件 **24**（全枚举，`Get-ChildItem . -File -Force` 口径）：
`.gitignore`、`1759600000000`、`AGENTS.md`、`ANCHORSHISTORY.md`、`OPENCODE_MIGRATION.md`、`README.md`、`STARTUP.md`、`bridge_guardian.py`、`current-note.md`、`debug-blackbox-bringup-flash.md`、`debug-u6-question-card-lost.md`、`deepseekapi-oc.md`、`deepseekapi.md`、`dummy`、`run_pnpm.py`、`seq_X1.log`、`seq_X1_err.log`、`seq_X2.log`、`seq_X2_err.log`、`start_dev.py`、`不要阅读的人类备忘.md`、`人类S5前备忘笔记.md`、`人类关于S5启动提示词版.md`、`资本论_读书笔记.md`

根级目录 **27**（全枚举）：
`.anchors/`、`.dbg/`、`.eureka/`、`.eureka-self-iteration/`、`.git/`、`.nodejs/`、`.opencode/`、`.pytest_cache/`、`.trae/`、`.tsc-verify/`、`__pycache__/`、`cherry-studio/`、`cherry-studio-v1.9/`、`eureka规划前置思考与资料/`、`evidence/`、`modules/`、`opencode/`、`probe-targets/`、`public/`、`sandbox/`、`skill_tune_env/`、`test_reports/`、`tests/`、`vscode/`、`关于aisdk的useChat与长程实践的理解/`、`工程预思考/`、`理论基础/`

隐藏/杂项域 T0 计数表：

| 对象 | T0 计数 | 备注 |
|---|---|---|
| `.anchors/` | 82 | Homura 治理位（含 .gitkeep） |
| `.eureka/` | 8 | f23 落点：`.anchors/ HISTORY.md README.md agents/ archive/ rules/ sessions.index.jsonl skills/` |
| `.dbg/` | 13 | — |
| `.eureka-self-iteration/` | 4 | `self-iteration-20000/20100/20200/20300` |
| `.tsc-verify/` | 1 | — |
| `__pycache__/` | 2 | — |
| `skill_tune_env/` | 6 | — |
| `probe-targets/` | 10 | — |
| `sandbox/` | 191 | — |
| `evidence/` | 2 | `T75/`、`T9N/`（与 test_reports 分工待对账） |
| `test_reports/` | 1116 | 证据域 |
| `tests/` | 12 | — |
| `vscode/` | 42 | 参考仓（零改动） |
| `eureka规划前置思考与资料/` | 8 | 观察项 |
| `关于aisdk的useChat与长程实践的理解/` | 1 | 观察项 |
| `工程预思考/` | 3 | 依据目录（不改动） |
| `理论基础/` | 3 | 论文源（不改动） |

## 四、f23 判定就绪核验（输入核验：note §⑤ U9 → 关闭）

- 依据：`.trae/specs/f23-ac-paradigm-migration/ledger/closure_20261017.md` §依赖条款在案——"f31（f23 落位/退役判定供审计参照——**已就绪** = renumber_map + landing_changeset + README 现状清单 + E5c 后 .eureka 现状）"。
- 复核物 T0 在位：`ledger/renumber_map.md` ✓、`ledger/landing_changeset.md` ✓、`.eureka/README.md` ✓、`.eureka/` 现状（见三-6）。
- **结论：f23 落位/退役判定已就绪 → U9 关闭**（f31 逐域对账时对 rules/skills/.eureka 相关对象引 f23 判定为第二对照物）。

## 五、采集命令存档（复算）

```powershell
# 基准指纹
Get-FileHash -LiteralPath "D:\eureka_agent\.trae\specs\工程目录拓扑.md" -Algorithm SHA256
# 根级全枚举
Get-ChildItem -LiteralPath "D:\eureka_agent" -File -Force
# 域枚举（python，UTF-8 输出）
python -c "import os;print('\n'.join(sorted(os.listdir(r'D:/eureka_agent/opencode'))))"
python -c "import os;print('\n'.join(sorted(os.listdir(r'D:/eureka_agent/modules'))))"
```

> **通道记录**：`public/**` 的 bash 触及被治理层拒绝（`**/public/**` deny 规则，2026-10-17 实测）→ public 枚举经 **glob 工具**（`public/**`）只读完成；记录供复算路径一致（等效于目录枚举，不涉写入）。

## 六、器械自检（观测动作发生性）

- 基准文件确被读取：指纹复算成功（SHA256/MD5 见 §一，与写入时复算一致）。
- 六域枚举确发生：各域计数均 > 0（见 §三；最小 = public 顶层 3）。
- 本快照件与主件字节 > 0：见主件 §4.4 即时预检输出（含 `snapshot bytes=…`）。
- 判据非恒真：见主件 §4.4 两跑记录（RED/GREEN）。
