# H-03b · 治理族工具能力恢复与校验入口 — REPORT

> 叶：f37-homura-s-gun W3 / H-03b（H-03a 已完成）。**不宣称 W3 / F37 闭合；未提交 git；未跑 live；无可见窗。**
> 证据目录：`test_reports/f37/hsg/h03b/`。写面：三族 config + 本目录。

## 1. 结论

- **三族 config 均恢复完整工具能力**：`Write / Read / SearchReplace / GetDiagnostics / Grep / Glob / SearchCodebase / LS / RunCommand`（9 项，三族一致）。
- **P1-3 修复（同 task_id 续接）**：Homura 移除 catch-all `write ** deny` / `delete ** deny`；非保护写/删恢复 allow，`.anchors/**` allow，`public/**`/`modules/**`/sandbox-public 仍 deny。
- **W3 P1-①/② 修复（同 task_id 续接）**：Geass prompt 删除绝对禁令、改为“完整工具能力 + public 写入仍须 s0601/人类授权”；3 个旧白名单测试已更新并保留安全语义。目标测试 20/20、四文件聚合 82/82 全绿。
- **exec / 时间 / 校验入口**：`RunCommand` 为 exec 与时间查询载体；`anchor_validate` CLI 已通过 `run` allow 接通。三族各真实调用 validator 一次，合法文档 rc=0。
- **角色隔离保持**：执行者写 `.anchors` 仍被 a3 拒绝；Homura 写 `.anchors` allow、public/modules deny；Geass 写 public allow、`.anchors`/modules deny；GN-004 写 public/.anchors/sandbox-public deny、可读锚点 + 可跑 validator。
- **非法锚点被拒**：`system_auto` 闭合 → `L-04 @ /claims/0/authority/kind`；缺 `authority` → `L-01 @ /claims/0/authority`；均 rc=1。
- **档 A 直出卡**：`direct_card.json` 含 2 claims（1 SUPPORTED_DECLARED + 1 UNVERIFIED），非 OK 行含 `meaning` + `action`；`notary_required=false` / `fold_required=false`，源码无 core/notary/fold/signal_api import。
- **红先证 PASS**：GREEN + 3 RED（移除 exec / 移除校验入口 / 移除卡的 meaning）全部按预期。
- **未触发受保护写面边界**：`public/**`、`modules/**`、`.anchors/**` 的写权未放开；Homura/Geass 仍然不能写 public/modules，GN-004 仍然不能写 public/.anchors/sandbox-public。恢复的是 exec/validator 能力与**非保护文档**写/删能力，不是 protected 写权。
- **P1-3 已修**：Homura 不再因 catch-all 无法正式化文档级 `anchor` 块；非保护文档（`.trae/specs/**`、`test_reports/**`、`sandbox/**`）= allow。

## 2. 三 config 改前/后对比

| 族 | tools before → after | permissions 变化 | exec |
|---|---|---|---|
| Homura | 8 → 9（+`RunCommand`） | +read `**` allow；+write `**` allow（非保护）与 `.anchors/**` allow，write `public/**`/`modules/**`/`sandbox/public/**` deny；+delete `**` allow（非保护）、delete `.anchors/**` allow，delete 三受保护面 deny；+run `*` allow、run `.anchors/**`/`public/**`/`sandbox/public/**` deny | false → true |
| Geass | 8 → 9（+`RunCommand`） | +read `**` allow；+write `**` deny（`public/**` allow 在后）；+write `sandbox/public/**` allow；`run *` deny → allow；+run `.anchors/**` deny | false → true |
| GN-004 | 9 → 9（无变化） | 无变化（此前已具备 RunCommand + run allow） | true → true |

证据：`audit_before.json`、`audit_after.json`、`diff_before_after.json`、`config_diff.patch`、`before/`、`after/`。

- before 审计：Homura/Geass `exec/time_query/validator_entry=false`；GN-004 三项 true；tools parity false（8/8/9）。
- after 审计：三族 `read/write/exec/time_query/validator_entry` 全 true；tools parity true（9/9/9）。
- `permissions_removed` 仅 1 条：Geass `run * deny`（被恢复为 allow + `.anchors/**` deny 收尾）。

## 3. validator / 时间 / exec

- validator CLI：`python modules/模块13_Homura-s-gun锚点契约/validators/anchor_validate.py <doc> --json-out <out> --quiet`
- 合法 fixture（`tmp/direct_card_valid.md`）：三族各调用一次，**rc=0，violations=[]**。
- 非法 fixture：
  - `tmp/invalid_closure_system_auto.md` → **rc=1，L-04 @ /claims/0/authority/kind**。
  - `tmp/invalid_missing_authority.md` → **rc=1，L-01 @ /claims/0/authority**（另 L-04）。
- 时间查询：`RunCommand` → `python -c "datetime.now(timezone.utc).isoformat()"`，**rc=0，parse_ok=true**，值形如 `2026-10-30T05:15:14+00:00`。
- 三族 config 的 `run` 均允许 validator 命令（命令 token 不含 public/.anchors/sandbox-public 红线）。
- 证据：`validator_entry.json`、`check_capabilities.json` §validator_entry / §time_query。

> 说明：spec §6.3 的“工具通道、不依赖 Bash”目前只能到 config/prompt 可表达范围（`RunCommand` + CLI）；独立注册 `anchor_validate` 工具不在 H-03b 写面（validators 代码禁止改）。此点为已登记残余，不是“缺工具无法维护锚点”。

## 4. 角色隔离与非法锚点

### 4.1 a3 声明层（真实 `a3_declaration.evaluate`，只读内存）

- `executor` 写 `.anchors/x.json` → **deny**；嵌套 `.anchors/sub/x.json` → **deny**。
- Homura 写 `.anchors` → allow；写 public → deny。
- Geass 写 public → allow；写 `.anchors` → deny。
- GN-004 写 public/.anchors/sandbox-public → deny；写 `sandbox/x.py` → allow；读 `.anchors` → allow。
- validator 命令（非受保护 token）三族 → allow。
- a3 对 Homura/Geass 的 `modules/**` 写不设规则（透传）；**该边界由各自 config 的 `write modules/** deny` 提供**（见 `check_capabilities.json` config 层 `write_effects`）。

### 4.2 config 层（findLast 语义）

- Homura：write 非保护文档 allow、`.anchors` allow / public,modules,sandbox-public deny；delete 非保护文档 allow、`.anchors` allow / 三受保护面 deny；run `.anchors`,public,sandbox-public deny；validator run allow。
- Geass：write public,sandbox-public allow / `.anchors`,modules deny；run `.anchors` deny；validator run allow。
- GN-004：write sandbox allow / public,`.anchors`,sandbox-public deny；run 三红线 deny；validator run allow。

**结果：26/26 cases PASS。**

### 4.3 四层状态（P1-3）

`layer_alignment.json` 记录 Homura write/delete 在 config / a3 / 编译产物 / 内核 fallback 四层的求值：

| 层 | 非保护文档 | `.anchors/**` | `public/**` | `modules/**` | `sandbox/public/**` |
|---|---|---|---|---|---|
| config | allow | allow | deny | deny | deny |
| a3 声明 | allow | allow（delete 属主例外） | deny | **allow（透传）** | deny |
| 编译产物（`madoka_compiler` + 运行期 `~/.config/opencode/opencode.json`，两者逐路径一致） | null（透传） | allow | deny | null（透传） | deny |
| 内核 fallback（TS） | edit=ask；无 write/delete 键 | edit=allow；write/delete 缺键 | edit=ask（无 write/delete） | edit=ask | edit=ask |

- **已对齐**：config 与 a3/编译产物在 `.anchors` allow、public/sandbox-public deny 上一致；config 非保护 allow 与 a3 allow 一致（编译产物为透传 null，不构成 deny）。运行期编译产物与内存编译逐路径一致（`runtime_compiled_matches_compiler=true`）。
- **P2 残余（不自行改 a3/内核）**：
  1. `modules/**` 写：config deny，a3 透传 allow，编译产物 null。
  2. 内核 fallback：无 `write`/`delete` 键，非保护 edit 为 `ask`；`bash` fallback 缺 `.anchors/**` deny（编译产物补上）。
  3. Geass 仍保留 catch-all `write ** deny` / `delete * deny`（契约写者角色；P1-3 未要求，列为残余）。

## 5. 档 A 单 scope 直出卡

`direct_card.json`：

- `scope=f37/homura-s-gun`，`claims_total=2`，`supported_declared=1`，`unverified=1`，`non_ok=1`。
- 非 OK 行（`h03b.card.unverified`，craft / 当前不可判定）含：
  - `meaning`：未达到可支持条件（缺 human/gn004 authority 或证据），不得当作已闭合。
  - `action`：Homura 补齐 authority/evidence 或维持未闭合；GN-004 复核。
- `notary_required=false`、`fold_required=false`；`_self_dependency.independent=true`（源码无 core/fold/notary/signal_api import）。
- 工具：`tools/direct_card.py`（可 `--no-meaning` / `--no-action` 复现 RED）。

## 6. 红先证 / 器械自检

`red_first.json`：**PASS**（GREEN + 3 RED）。

| 跑 | 期望 | 实际 |
|---|---|---|
| GREEN：after 全量 config + validator + 时间 + 直出卡 | rc=0 | rc=0 |
| RED：移除 Homura `RunCommand` | `capability missing: exec` | 命中 |
| RED：把 Homura `run * allow` 改 deny | `capability missing: validator_entry` | 命中 |
| RED：直出卡不渲染 `meaning` | `missing meaning` | 命中 |

器械自检（`check_capabilities.json` §self_check）：

- 三 config JSON 可解析：true。
- 必需工具名实际存在（Write/Read/RunCommand + runtime 映射）：true。
- validator 实际调用次数：**5**（三族合法 + 两个非法），>0。
- before/after diff 非空：true（changed=[Homura, Geass]）。
- 直出卡行数：2；独立于 notary/fold：true。
- 所有子进程 `CREATE_NO_WINDOW`：true（无可见窗）。

## 7. 配置/提示词一致性

`prompt_alignment.json`：**6 aligned / 0 mismatch（W3 P1-① 已修）**。

- Homura：prompt 已含“完整工具能力（含 Write/exec/时间查询）”；config exec + validator entry → aligned。
- GN-004：prompt 无工具白名单禁令；config full + validator → aligned。
- Geass：已删除 `不执行终端命令` 绝对禁令；改为“保留完整工具能力（含终端命令/Write/exec/时间）”；`public/**` 写入仍须 **s0601 + 人类授权**，并显式保留 EC-7/版本化/影响登记、不写 `.anchors`/`modules`、不删除文件、不得借终端绕过契约流程。
- 证据：`geass_prompt_diff.json`、`geass_prompt.diff.patch`、`before/Geass_prompt.md`、`after/Geass_prompt.md`。

## 8. 旧白名单测试更新（W3 P1-② 已修）

在人类授权扩展写面后，已更新 `test_geass_agent_config.py` 三处旧断言：

1. `test_public_write_exclusive`：`run *` 由 `deny` 改为断言 `allow`；保留 `.anchors/modules` 写 deny、`delete *` deny、`run .anchors/**` deny。
2. `test_tools_whitelist_contract_scope`：由“禁止 RunCommand”改为要求 `RunCommand + Write/Read/SearchReplace/GetDiagnostics`；保留 `AskUserQuestion/NotifyUser` 角色禁入。
3. `test_tools_trimmed_to_anchor_scope`：Homura 由“禁止 RunCommand”改为要求 `RunCommand + Write/Read/Grep/Glob`；保留 `AskUserQuestion/NotifyUser` 角色禁入。

并补充 prompt 安全语义断言：`s0601`、`人类授权`、`完整工具能力`、不写 `.anchors`/`modules`、不删除文件。

- 目标：`python -m pytest modules\模块3_控制面闸门\test_geass_agent_config.py -q` → **rc=0，20 passed / 0 failed**。
- 聚合：四文件 → **rc=0，82 passed / 0 failed**。
- 证据：`test_results.json`；变更档：`.trae/documents/20261030_模块3_治理族工具能力恢复.md`。

## 9. 是否触发系统边界

- **protected 写面未放开**：`public/**`、`modules/**`、`.anchors/**` 的写权与删除权按角色保持；exec 只恢复能力，不改变写面。Geass 的 `public/**` 写入仍须 s0601 + 人类授权（EC-7 前置不变）。
- **W3 P1-①/② 已在授权写面内清理**：
  1. Geass prompt 旧的“不执行终端命令 / 唯一写权限 public/**”已改写（§7）。
  2. 3 个旧白名单测试已按新政策更新且保留安全语义（§8）。
- **剩余需上级处置项**：spec §6.3 的“validator 工具通道、不依赖 Bash”未实现；本叶只做到 config/prompt 可表达的 CLI 入口。另有四层 P2 残余（§4.3）。
- 因此：**H-03b 叶级证据具备，三值 = 证据具备，待 G-HSG-1 复审；不宣称 W3/F37 闭合。**

## 10. 未闭合项 / 风险

- W3 / F37 未闭合；GN-004（G-HSG-1）与人类门未发生。
- **四层 P2 残余**（§4.3）：a3/编译产物对 `modules/**` 写为透传；内核 fallback 无 write/delete 键且非保护 edit=ask、bash 缺 `.anchors` deny；Geass catch-all 写/删保留。
- config 变更尚未经过 GN-004/人类门，也未接入产品运行时（按任务要求留待门）。
- 未跑 live；运行期模型是否按新工具面行动不由本叶证明（属通道 B / H-11）。
- `public/` 写入的 s0601/人类授权流程未由本叶验证（仅提示词/测试断言其存在）。
- 未写 `public/`、`.anchors/`、`.opencode/`；未改 validators、config 之外的模块实现；未提交 git。
