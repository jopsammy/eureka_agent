# Homura prompt v2 — 落盘报告（LANDING_REPORT）

> **日期**：2026-11-19
> **执行角色**：lelouch/Zero 全面授权支线 · Homura prompt 落盘叶（G0-zero-mask-meta-discipline-ritual 已逐字召回）
> **唯一源**：`test_reports/f37/hsg/full_authorization/prompt_v2/homura_prompt_v2.staging.md`
> **性质**：仅把 staging 冻结稿逐字节复制到三份运行期 prompt；**不调用 Homura、不迁移锚点、不启 dev/live/核/桥、不改 `public/`/UI/Cherry/44 篇**。

## 1. 结论速览

| 项 | 结果 |
|---|---|
| 三份落盘 | 完成（3/3） |
| 三向逐字节一致 | **是**（唯一 SHA-256 = 冻结 hash） |
| 删除段检查（14 项元污染） | 全部 absent；旧文件全部 present（判据有区分力，见 §5） |
| 必需段检查（8 段 + 字段/合同 41 项，共 49 断言） | 全部 present |
| F40 唯一入口适配器 | `PASS`（1/1，wall 0.573s） |
| 运行时是否生效 | **未验证**——需终端重启后按运行期 hash 判定（§8） |

## 2. 备份（写前快照）

目录：`test_reports/f37/hsg/full_authorization/prompt_v2/rollback/20261119_pre_landing/`
清单：`PRE_LANDING_MANIFEST.json`

| 原路径 | 备份文件 | 字节 | LF 行 | SHA-256 |
|---|---|---:|---:|---|
| `.opencode/agents/Homura/prompt.md` | `dot_opencode_prompt.md` | 23,381 | 345 | `bd7adea897e1b0f8f8c930093c62d6fd726d194f12f002baea2d21106008cb29` |
| `.eureka/agents/Homura/prompt.md` | `dot_eureka_prompt.md` | 23,381 | 345 | `bd7adea897e1b0f8f8c930093c62d6fd726d194f12f002baea2d21106008cb29` |
| `modules/模块2_状态投影引擎/agent_config/Homura/Homura_prompt.md` | `module2_Homura_prompt.md` | 23,381 | 345 | `bd7adea897e1b0f8f8c930093c62d6fd726d194f12f002baea2d21106008cb29` |

- 三份旧文件逐字节一致（与 `PROMPT_DIFF.md` §0 记录 23,381 B / 344 内容行一致；345 = LF split 口径）。
- 回滚口径：任一不一致 → 用上表字节恢复 + 再重启（`PROMPT_DIFF.md` §3）。

## 3. staging 冻结核对

| 指标 | 值 | 判定 |
|---|---:|---|
| 字节 | 6,328 | 与任务声明一致 |
| 行（LF split） | 89 | 与任务声明一致（88 内容行 + 末尾换行） |
| CRLF | 0（纯 LF） | UTF-8/LF 合规 |
| SHA-256 | `bc52c625a23ba9ede9d1f7be37bcb3592c3ca384abe592637f67470bb8a26141` | **冻结 hash** |

- 逐字读取确认：内容为 v2 staging 全文，未做任何语义修改；三份写入为原始字节复制，非重新渲染/重新换行。
- 与 `PROMPT_DIFF.md` / `PROMPT_TEST_PLAN.md` 的一致性核对：**无语义冲突**。两处状态性差异已登记，见 §7。

## 4. 三向一致证据（写后实测）

| # | 落盘路径 | 字节 | LF 行 | CRLF | SHA-256 |
|---|---|---:|---:|---:|---|
| 1 | `.opencode/agents/Homura/prompt.md` | 6,328 | 89 | 0 | `bc52c625…6141` |
| 2 | `.eureka/agents/Homura/prompt.md` | 6,328 | 89 | 0 | `bc52c625…6141` |
| 3 | `modules/模块2_状态投影引擎/agent_config/Homura/Homura_prompt.md` | 6,328 | 89 | 0 | `bc52c625…6141` |

- 全 hash：`bc52c625a23ba9ede9d1f7be37bcb3592c3ca384abe592637f67470bb8a26141`
- 三份唯一 hash 数 = **1**；且等于 staging 冻结 hash；字节/行逐项相等。

## 5. 删除段检查（元污染）

检查判据（`probe/landing_check.py` 的 `ABSENT` 组）：三份新文件**不得**命中以下任一 needle。

| ID | needle | 新三份 | 旧备份（红侧） |
|---|---|---:|---:|
| meta_purification_section | `锚点净化` | 0 | 命中 |
| meta_purification_skill | `X1-anchor-purification` | 0 | 命中 |
| agentsmd_generation_section | `工程仓自我认知` | 0 | 命中 |
| agentsmd_mention | `AGENTS.md` | 0 | 命中 |
| hardrules_fulltext_header | `11 条硬规则（原文）` | 0 | 命中 |
| tier_T0 | `T0 记录级` | 0 | 命中 |
| tier_T1 | `T1）` | 0 | 命中 |
| tier_T2 | `T2）` | 0 | 命中 |
| ahpos_code1 | `AH-POS-1` | 0 | 命中 |
| ahpos_code5 | `AH-POS-5` | 0 | 命中 |
| stage_S2 | `S2 阶段` | 0 | 命中 |
| stage_S3b | `S3b` | 0 | 命中 |
| fake_hash_template | `sha256:0000` | 0 | 命中 |
| drift_date | `2026-11-16` | 0 | 命中 |

**红先证（判据非恒真）**：同一组断言施加于三份旧备份，**全部 14 项 CONFIRMED HIT** → 证明这些断言具备区分力（旧 prompt 确实含元污染，新 prompt 确实不含）。若旧侧有任何一项不命中，probe 直接 `FAIL`（non-discriminating oracle）。

## 6. 必需段检查

| 分组 | 断言 | 结果 |
|---|---|---|
| 段（角色/载体/header/IRPSG/relations/push/validation/禁止项） | `## 1. 角色与写面` / `## 3. 两种载体` / `## 4. 机械头合同` / `## 5. IRPSG` / `## 6. 关系录入` / `## 7. push 合同` / `## 8. 写后校验` / `## 9. 禁止项与引用` | 8/8 present |
| header 14 必填字段 | `id / subject / claim_type / asserted_status / asserted_by / asserted_at / generation / supersedes / status / body_hash / evidence / authority / valid_until / provenance` | 14/14 present |
| header 派生/规则 | `body_hash` 剔除块重算、notary 不手写不进 header、`supersedes=自身 id` 禁止、两载体不混写 | 4/4 present |
| IRPSG | `Identity / Relation / Progress / Standing / Grounds`、VSCI 仅内部、`V` 不得称验证结论 | 6/6 present |
| relations | 六类 `supersedes | refines | depends_on | supports | contradicts | implements`、source→target claim id、`maxItems=8`、`unresolved`、不写派生边、不自动推断 | 10/10 present |
| push | 只读 fold card、`meaning`+`action`、critical 保留、关系/叙事不进 push | 4/4 present |
| 责任与校验 | D2 只提案不正式化、`V` 不称验证、`anchor_validate` 写后校验 | 3/3 present |

## 7. 与 PROMPT_DIFF / PROMPT_TEST_PLAN 的一致性

| 项 | 文档状态 | 本次事实 | 判定 |
|---|---|---|---|
| staging 冻结 | `PROMPT_DIFF.md` §4 记「未冻结」 | 本任务即冻结 + 落盘步骤，冻结 hash 已定（§3） | 状态推进，非冲突 |
| `.eureka/agents/**` 写入授权（G-PROMPT-EUREKA） | `PROMPT_DIFF.md` §2-2 记「未取」 | 由本任务指令（f37/hsg/full_authorization 全面授权支线）落地为该单次授权 | 授权引用已登记，非冲突 |
| relations v2 schema | `PROMPT_DIFF.md` §4 记「未批准、未落 public」 | prompt §6 仍为设计口径，本次未改 `public/` | **未闭合项**，见 §9 |
| 三份路径 | 两文档一致列三份 | 已按三份路径落盘 | 一致 |

## 8. 未生效说明（关键）

- 本次仅完成**磁盘落盘**：三份文件现已等于冻结 hash。
- **磁盘 hash ≠ 运行时生效**。运行期 prompt 由进程在启动时装载；当前已运行的终端/会话仍持有旧（`bd7adea8…`）文本。
- 生效判据（`PROMPT_TEST_PLAN.md` §3）：**终端重启后**，新会话实际加载的 Homura prompt hash 必须 == `bc52c625…6141`；不等即 `BLOCKED(prompt_not_effective)` → 恢复 §2 备份字节并再次重启。
- 因此本报告**不宣称运行时生效**，仅宣称「三份磁盘同文且等于冻结稿」。

## 9. 未闭合项 / 停点

1. **运行时生效未验证**——待终端重启；重启前不得宣称 prompt 已生效。
2. **relations v2 schema 未批准、未落 `public/`**——prompt §6 关系节（`relations[]` / `target_generation` / `unresolved` 等字段）为设计口径，需与 v2 契约同步冻结后才可作运行期行为判据。
3. **迁移停点 `HSG-MIG-STOP-01 = WAIT_USER_PROMPT_REFRESH_AND_TERMINAL_RESTART`** 仍有效：重启 + 运行时 hash 通过前，不得调用 Homura 写任何锚点。

## 10. 边界声明（本次未做）

- 未调用 Homura；未迁移/写入任何锚点；未触碰 `.anchors/`、`.eureka/.anchors/`。
- 未启动 dev / live / 核 / 桥；未运行 Playwright/CDP。
- 未改 `public/`、未改 UI、未改 Cherry 渲染层、未改 44 篇源文档、未改 `current-note.md`。
- 未改 `homura_prompt_v2.staging.md`；未改 `PROMPT_DIFF.md` / `PROMPT_TEST_PLAN.md`。

## 11. 证据清单

| 证据 | 路径 |
|---|---|
| 写前备份 + manifest | `prompt_v2/rollback/20261119_pre_landing/`（含 `PRE_LANDING_MANIFEST.json`） |
| 检查探针 | `prompt_v2/probe/landing_check.py` |
| 探针直跑输出 | `prompt_v2/probe/direct_run.json` |
| F40 适配器证据 | `prompt_v2/evidence_landing/`（`summary.json` / `adapter.log` / `prompt_v2_landing_check/{result,time_wall,preflight,cmd,resources,orphans}.json` / `stdout.log` / `stderr.log` / `progress.txt`） |
| 适配器结论 | `PASS`，1/1，wall 0.573s（case 0.549s ≤ 60s；RSS child 9.6MB ≤ 1024MB；avail 8691MB ≥ 6144MB） |

## 12. 可停手条件

满足以下全部即可停手等待终端重启：

- [x] 三份磁盘同文且等于冻结 hash
- [x] 元污染删除段检查通过（含红先证）
- [x] 必需段检查通过
- [x] 备份可回滚
- [ ] **运行时 hash 验证（需重启，未做）**
