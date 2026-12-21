# f42-tui-surface · MDLT recipe 登记证据（recipe_registration）

- 日期：2026-11-26
- 角色：f42-tui-surface · MDLT recipe 登记叶（叶级，单闭合产物）
- 人类裁决（逐字要领）：「直接授权。tui 的 MDLT 是一个关键的登记，必须充分考虑手法，实践过后没问题后再对 MDLT 关于 tui 部分手法进行增强。」
- 本轮范围：**只登记 recipe 数据（manifests + recipes.yaml 条目）**；**不改** runbook / SKILL / 方法论正文；手法增强留待真实活测通过后。
- 状态：**登记 / 未验证（待真实活测）**；`version = 0.1.0`（草案），`last_verified = not_yet_executed`。

---

## 一、命名对账（spec §十八 literal id ↔ 冻结 schema 允许的注册 id）

> **硬事实**：MDLT 冻结结构闸门 `MDLT_RECIPE_ID_RE = ^[a-z][a-z0-9_]{2,63}$`（点号非法）；`MDLT_SEMVER_RE = ^[0-9]+\.[0-9]+\.[0-9]+$`（禁 `-practice` 后缀）。spec §十八 literal id 含点号、且人类要求 `0.1.0-practice`，两者都会令 `--mdlt-gate hard` 判 `manifest_invalid`，从而**无法满足本任务要求的「id 可解析」自检**。
> **处置（与 f38b / f702 先例一致）**：`recipe_id` 与 manifest 文件名归一为下划线；`version` 用合法 semver `0.1.0` 承载「草案、待活测后升 1.0.0」语义。spec literal id 与适配器命令 `--recipe f42.p11` 因此**不能直接使用**；登记 id 见下表。此为**口径更正**，需人类知悉（见 §五）。

| # | spec §十八 literal id | 注册 recipe_id（可解析） | manifest 路径 | recipes.yaml 行 | 状态 |
|---|---|---|---|---|---|
| 1 | `f42.p11` | `f42_p11` | `.opencode/skills/mdlt-machinery/references/manifests/f42_p11.md` | 933 | 登记 / 未验证 |
| 2 | `f42.p12` | `f42_p12` | `.../manifests/f42_p12.md` | 950 | 登记 / 未验证 |
| 3 | `f42.p13.input` | `f42_p13_input` | `.../manifests/f42_p13_input.md` | 968 | 登记 / 未验证 |
| 4 | `f42.p14.decision` | `f42_p14_decision` | `.../manifests/f42_p14_decision.md` | 985 | 登记 / 未验证 |
| 5 | `f42.p15.surface` | `f42_p15_surface` | `.../manifests/f42_p15_surface.md` | 1002 | 登记 / 未验证 |
| 6 | `f42.p16.retarget` | `f42_p16_retarget` | `.../manifests/f42_p16_retarget.md` | 1020 | 登记 / 未验证 |
| 7 | `f42.p17` | `f42_p17` | `.../manifests/f42_p17.md` | 1037 | 登记 / 未验证 |
| 8 | `f42.p18` | `f42_p18` | `.../manifests/f42_p18.md` | 1054 | 登记 / 未验证 |
| 9 | `f42.p19.multi` | `f42_p19_multi` | `.../manifests/f42_p19_multi.md` | 1071 | 登记 / 未验证 |
| 10 | `f42.p21` | `f42_p21` | `.../manifests/f42_p21.md` | 1088 | 登记 / 未验证 |
| 11 | `f42.p22` | `f42_p22` | `.../manifests/f42_p22.md` | 1105 | 登记 / 未验证 |
| 12 | `f42.p23` | `f42_p23` | `.../manifests/f42_p23.md` | 1122 | 登记 / 未验证 |
| 13 | `f42.p24` | `f42_p24` | `.../manifests/f42_p24.md` | 1139 | 登记 / 未验证 |
| 14 | `f42.p25` | `f42_p25` | `.../manifests/f42_p25.md` | 1156 | 登记 / 未验证 |

---

## 二、结构闸门自检（真实闸门，非自述）

- 复算脚本：`test_reports/f42/phase1/_GROUP/_gate_check.py`（调用 `test_entry_adapter.validate_mdlt_manifest`）。
- 机读结果：`test_reports/f42/phase1/_GROUP/recipe_gate_check.json`。
- 结论：**14 / 14 `ok == true`，`all_ok == true`，逐条 `problems == []`**（运行 `python test_reports/f42/phase1/_GROUP/_gate_check.py` 可复算，退出码 0）。

| 闸门检查项（冻结语义，只验结构） | 结果 |
|---|---|
| manifest 存在且可解析 | 14/14 ✓ |
| `recipe_id` 匹配 `^[a-z][a-z0-9_]{2,63}$` 且在 `recipes.yaml` 可解析（`recipe_hit`） | 14/14 ✓ |
| `version` 匹配 `^[0-9]+\.[0-9]+\.[0-9]+$` 且 == 注册版本 | 14/14 ✓（均 `0.1.0`） |
| `applies_to` 非空 | 14/14 ✓ |
| `phases` 恰为 P0/P1/P2/P3，且各含非空 `steps` / `evidence` / `pass_criteria` | 14/14 ✓ |
| 顶层 `evidence` 非空，且每个 `phases.*.evidence[]` 文件名均在 `evidence` 中定义 | 14/14 ✓ |

> 闸门只验结构，**不判**判据语义、阈值或结论；`ok==true` **不等于** recipe 已验证或通过。

---

## 三、逐条内容覆盖点（登记语义摘要，非判据）

| recipe_id | 判据/点 | P0 关键前置 | P2 判据环（摘要） |
|---|---|---|---|
| f42_p11 | FC1 / P1.1 | 实例归属+端口三源+agent API+eureka+session+provider(deepseek-flash)+输入口+资源门 | 注入/核 needle/SSE delta/tool/thinking |
| f42_p12 | FC1 / P1.2 | 同上（输入口允许 pipe→spawned） | CJK 宽度/长历史/虚拟滚动/follow/不整段重排 |
| f42_p13_input | FC2 / P1.3 | 输入口**必须真实控制台或 PTY** | 输入/粘贴/IME/斜杠/档位/权限/提交落账 |
| f42_p14_decision | FC3 / P1.4 | 两实例，root 真控制台 + spawned 带 parent/pipe | root 入口(spawned gated)/spawned 无裁决/argv·pipe·backport 三负向 |
| f42_p15_surface | FC4 / P1.5 | 两实例**真实跨进程**后端口 | 双向/8 类接受/未知拒绝/decision 双层拒绝 |
| f42_p16_retarget | FC5 / P1.6 | 桥 A 活跃会话 >=2 | 指向切换/重连/旧任务存续/旧桥未收关闭/新桥可达/残差登记 |
| f42_p17 | FC6 / P1.7 | 可写会话 >=1 | 树结构/顺序/只读无控制 |
| f42_p18 | FC7 / P1.8 | **cherry [V3] token 门** + route /agents | 载荷/nonce/协议送达/requestJump/IPC 三态/scheme 口径 |
| f42_p19_multi | FC8 / P1.9 | **cherry [V3] token 门** + route /agents | 一键拉起/spawned/无裁决等 root/多实例并存/多标签口径 |
| f42_p21 | FC9a / P2.1 | **Phase2 入口门** + F702 1-01b seam | resolve/起栈/复用/资源门/三错误码 |
| f42_p22 | FC9b / P2.2 | Phase2 入口门 + 3-09 seam | 未 init 检测/root 人批/无头 init/madoka on/已 init 直开 |
| f42_p23 | FC9c / P2.3 | Phase2 入口门 + **面-C 注册（F702 写，f42 只查）** | 工具注册/拉起/spawned/可观测/ledger 入账 |
| f42_p24 | FC9d / P2.4 | Phase2 入口门 + **T4 门** | 事件/终态 14 字段/树对齐/无第二真相 |
| f42_p25 | FC9e / P2.5 | Phase2 入口门 | 跨目录拉起/审计四字段/root 可见 |

> 四值判定顺序统一写入各 manifest P2：P0 不满足→BLOCKED；器械自检不成立→UNDECIDABLE；逐环全满足→PASS；自检成立且某环不满足→FAIL。P3 清理边界统一为「只按本次自身 PID 树/端口 owner，不按名、不树杀、不碰共享核桥/他人实例/人类 Cherry」。

---

## 四、仍为 `<TBD: 见 live-methods>` 的字段清单（供后续活测回填）

| recipe_id | TBD 内容 |
|---|---|
| f42_p11 | P1 屏幕选择器/键序列（流式三类首现时刻的屏幕截取点） |
| f42_p12 | P1 屏幕截取与 CJK 宽度校验具体手法 |
| f42_p13_input | P1 具体键序列与截屏点（IME preedit 注入方式） |
| f42_p14_decision | P1 触发权限裁决的提示词与屏幕锚点 |
| f42_p15_surface | P1 后端口父/子帧序列与对端读回点 |
| f42_p16_retarget | P1 旧桥 tripwire 具体实现与本命令注入点 |
| f42_p17 | P1 触发子会话的提示词与树截取点 |
| f42_p18 | P1 触发方式（OS 唤起 vs 运行时注入，U2）与 scheme 口径（U1） |
| f42_p19_multi | P1 多标签口径（U3）与拉起入口细节 |
| f42_p21 | P1 F702 launcher 调用签名与 awaitReady 判据 |
| f42_p22 | P1 init 调用签名与 root 人批批示锚点 |
| f42_p23 | P1 工具入参与面-C 注册核对点 |
| f42_p24 | P1 canonical 载荷样本与对齐点 |
| f42_p25 | P1 跨目录拉起入口与 root 可见点 |

> 约定：**P0 / P2 / P3 无占位**；仅 P1 驱动细节按授权允许 `TBD`。回填后须重跑 §二 闸门并复算。

---

## 五、口径更正与诚实边界

1. **recipe_id 与 version 归一**：spec literal `f42.pXX`（点号）与 `0.1.0-practice`（预发布后缀）均不满足冻结 schema，**无法通过 `--mdlt-gate hard`**。本批按先例归一到 `f42_pXX` + `0.1.0`，使「id 可解析」成立。**若人类要求 spec literal 口径，需要改冻结 schema（属 mdlt 资产面契约变更，不在本批授权内）**——请人类裁决是否接受归一。
2. **manifest 文件名 = `<recipe_id>.md`**（下划线），以满足 runner `--recipe` 自动解析；spec 文案 `manifests/f42.p11.md`（点号）不采用。
3. **未验证**：14 条 recipe 均未执行；无 `preflight.json`/`result.json` 等实跑证据；`ok==true` 只是结构登记通过，**不是**产品绿。
4. **未改方法论**：runbook / SKILL / 其他 recipe / 其他 skill 未改；手法增强留待真实活测通过后（人类裁决原话）。
5. **前置未开**：p18/p19 受 cherry [V3] token 门；p21–p25 受 Phase2 入口门（T1∧T2∧T3 + [V2]）；p24 另受 T4 门——这些在 manifest P0 已写成 `BLOCKED(...)` 分支，不是产品红绿。
6. **证据可复算**：`python test_reports/f42/phase1/_GROUP/_gate_check.py`（退出码 0 = 14/14 结构 ok）。

---

## 六、改动面（本批写白名单内）

| 路径 | 动作 |
|---|---|
| `.opencode/skills/mdlt-machinery/references/manifests/f42_p11.md` … `f42_p25.md`（14 个） | 新建 |
| `.opencode/skills/mdlt-machinery/references/recipes.yaml` | **append-only** 追加 14 条（933–末尾区块） |
| `.trae/documents/20261126_模块0_f42MDLTrecipes登记.md` | 新建变更档（rules-6） |
| `test_reports/f42/phase1/_GROUP/recipe_registration.md` | 本文件 |
| `test_reports/f42/phase1/_GROUP/_gate_check.py` | 复算脚本 |
| `test_reports/f42/phase1/_GROUP/recipe_gate_check.json` | 闸门机读结果 |

未写：`runbook.md` / `SKILL.md` / 其他 recipe / 其他 skill / `public/**` / `.eureka/**` / `modules/**` / `cherry-studio-v1.9/**` / `current-note.md`；未 git。
