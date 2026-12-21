# f31 · CP6 残余 59 项静态复核报告（2026-11-12）

> **叶身份**：f31 CP6 残余静态复核叶（只做静态取证与分类，不跑 live、不改产品代码）。
> **写面（实际）**：`test_reports/f31/cp6_residual_20261112/**` + `.trae/specs/f31-architecture-audit/note.md`（append ⑭）。
> **未写**：`public/**`、`.trae/specs/**` 四锚正文、`current-note.md`、`.anchors/**`、`rules`、产品码、`opencode/**`、`cherry-studio-v1.9/**`。
> **动作边界**：未启 dev、未连 CDP、未跑 live/MDLT、未碰共享核 4096 / 桥 8770 / 23333、未按名杀进程。
> **口径**：**可静态关闭 ≠ CP6 签收**；**接受 ≠ 闭合**；**审计闭合（C-f31-1~8）≠ f31 闭合**；本报告**不宣称 f31/CP6 闭合**。

---

## 〇、f31 四锚已读（原文）

| 锚 | 路径 | 读取日期 |
|---|---|---|
| 定形面 | `.trae/specs/f31-architecture-audit/spec.md` | 2026-11-12 |
| 结构面 | `.trae/specs/f31-architecture-audit/topology.md` | 2026-11-12 |
| 执行面 | `.trae/specs/f31-architecture-audit/tasks.md` | 2026-11-12 |
| 证据面 | `.trae/specs/f31-architecture-audit/checklist.md` | 2026-11-12 |
| 交接 | `.trae/specs/f31-architecture-audit/note.md` | 2026-11-12 |

> 记录：`f31 四锚已读: spec.md / topology.md / tasks.md / checklist.md`（2026-11-12，逐份原文）。
> 另读原文：`ledger/f31_rem_brief.md`、`ledger/second_decision_f31_rem.md`、`ledger/f31_a_removal_batch2_brief.md`、
> `ledger/w3g_p1_67_triage.md`、`ledger/f31_a_removal_brief.md`、`test_reports/f31/cp6_static_20261110/{REPORT.md,recount59.json,recount59.py}`。

---

## 一、复核结论（一份，不并列多口径）

| 项 | 值 |
|---|---|
| 账本剩余 | **59**（`f31_rem_brief.md` §3.1/3.2/3.3 表格解析：54 核侧 + 5 渲染侧；1 real / 56 residue / 2 dup / 0 sd） |
| 现盘在盘 | **58**（59 − 1） |
| 缺失（drift） | **`P1-B-082`**（`pages/settings/SkillsSettings/` 目录不存在；2026-11-08 W3-G=存在，2026-11-10 起不存在，**无删除留痕**） |
| 已消解（不计入 59） | 8（SD-1=A：B-011/012/016/025/037/039/056/057；路由/侧栏/启动台 0，两页面目录不存在） |
| **分类计数** | **可静态关闭 53 / 需 live 0 / 需人类 5 / 已失效 1** = 59 |
| 已修对象实体 | **0**（本批只读；不伪造已修） |
| 产品代码改动 | **0**（无指纹变化；未产生写操作） |

---

## 二、分类判据（逐项 basis 见 §三）

| 类别 | 判据（充分必要条件） | 本批计数 |
|---|---|---|
| **可静态关闭**（static） | 该项**终态处置**可由静态证据唯一确定（在盘/不在盘、0 引用/0 挂载/0 通道、构建输入依赖），**不需 live、不需新的价值或架构裁决**；CP6 仅需人类对这批「保留/无动作/不可删」做**聚合接受** | **53** |
| **需 live**（live） | 判定依赖运行期行为（可达性/行为链/启动回归），静态不可判 | **0** |
| **需人类**（human） | 处置涉及**删除授权 / 永久红线段 / 架构契约取舍**，机器不得代签（G-f31-1 / G-f31-3 / G-f31-4 / SD-2） | **5** |
| **已失效**（void） | 对象**已不在盘** ⇒ 该项无剩余技术含义（归因另记，不改变计数） | **1** |

> **为什么「可静态关闭」仍要人类**：CP6 的 G1/G2 要求「关闭或人类显式接受」。本类 53 项的**技术判定**已静态闭合，
> 但 CP6 的**签收动作**仍属人类（聚合接受）。故本报告只把「技术面是否还欠 live 或裁决」分开，**不代替签收**。

---

## 三、分类明细（59 项逐项）

### 3.1 可静态关闭（53 项）

判据：核侧 53 项全部在盘，`opencode/**` 属 §4.2 基线零改动；源码=构建输入、运行时=编译二进制；
其中 3 项为**活动构建输入/依赖**（A-065 / A-094 / A-068，锚点见 basis），不可删；10 项 protocol groups 文件无桥/适配器引用。
**剩余动作 = 人类聚合接受（G2），无技术待办。**

| ID | 账本类 | 对象 / 路径 | 在盘 | 判断依据（静态证据） |
|---|---|---|---|---|
| P1-A-015 | residue | `opencode/artifacts` | 是 | 在盘；opencode/** §4.2 基线零改动；源码=构建输入（运行时=编译二进制）→ 无动作，保留登记 |
| P1-A-033 | residue | `opencode/README.ar.md` | 是 | 在盘；opencode/** §4.2 基线零改动；源码=构建输入（运行时=编译二进制）→ 无动作，保留登记 |
| P1-A-034 | residue | `opencode/README.bn.md` | 是 | 在盘；opencode/** §4.2 基线零改动；源码=构建输入（运行时=编译二进制）→ 无动作，保留登记 |
| P1-A-035 | residue | `opencode/README.br.md` | 是 | 在盘；opencode/** §4.2 基线零改动；源码=构建输入（运行时=编译二进制）→ 无动作，保留登记 |
| P1-A-036 | residue | `opencode/README.bs.md` | 是 | 在盘；opencode/** §4.2 基线零改动；源码=构建输入（运行时=编译二进制）→ 无动作，保留登记 |
| P1-A-037 | residue | `opencode/README.da.md` | 是 | 在盘；opencode/** §4.2 基线零改动；源码=构建输入（运行时=编译二进制）→ 无动作，保留登记 |
| P1-A-038 | residue | `opencode/README.de.md` | 是 | 在盘；opencode/** §4.2 基线零改动；源码=构建输入（运行时=编译二进制）→ 无动作，保留登记 |
| P1-A-039 | residue | `opencode/README.es.md` | 是 | 在盘；opencode/** §4.2 基线零改动；源码=构建输入（运行时=编译二进制）→ 无动作，保留登记 |
| P1-A-040 | residue | `opencode/README.fr.md` | 是 | 在盘；opencode/** §4.2 基线零改动；源码=构建输入（运行时=编译二进制）→ 无动作，保留登记 |
| P1-A-041 | residue | `opencode/README.gr.md` | 是 | 在盘；opencode/** §4.2 基线零改动；源码=构建输入（运行时=编译二进制）→ 无动作，保留登记 |
| P1-A-042 | residue | `opencode/README.it.md` | 是 | 在盘；opencode/** §4.2 基线零改动；源码=构建输入（运行时=编译二进制）→ 无动作，保留登记 |
| P1-A-043 | residue | `opencode/README.ja.md` | 是 | 在盘；opencode/** §4.2 基线零改动；源码=构建输入（运行时=编译二进制）→ 无动作，保留登记 |
| P1-A-044 | residue | `opencode/README.ko.md` | 是 | 在盘；opencode/** §4.2 基线零改动；源码=构建输入（运行时=编译二进制）→ 无动作，保留登记 |
| P1-A-045 | residue | `opencode/README.md` | 是 | 在盘；opencode/** §4.2 基线零改动；源码=构建输入（运行时=编译二进制）→ 无动作，保留登记 |
| P1-A-046 | residue | `opencode/README.no.md` | 是 | 在盘；opencode/** §4.2 基线零改动；源码=构建输入（运行时=编译二进制）→ 无动作，保留登记 |
| P1-A-047 | residue | `opencode/README.pl.md` | 是 | 在盘；opencode/** §4.2 基线零改动；源码=构建输入（运行时=编译二进制）→ 无动作，保留登记 |
| P1-A-048 | residue | `opencode/README.ru.md` | 是 | 在盘；opencode/** §4.2 基线零改动；源码=构建输入（运行时=编译二进制）→ 无动作，保留登记 |
| P1-A-049 | residue | `opencode/README.th.md` | 是 | 在盘；opencode/** §4.2 基线零改动；源码=构建输入（运行时=编译二进制）→ 无动作，保留登记 |
| P1-A-050 | residue | `opencode/README.tr.md` | 是 | 在盘；opencode/** §4.2 基线零改动；源码=构建输入（运行时=编译二进制）→ 无动作，保留登记 |
| P1-A-051 | residue | `opencode/README.uk.md` | 是 | 在盘；opencode/** §4.2 基线零改动；源码=构建输入（运行时=编译二进制）→ 无动作，保留登记 |
| P1-A-052 | residue | `opencode/README.vi.md` | 是 | 在盘；opencode/** §4.2 基线零改动；源码=构建输入（运行时=编译二进制）→ 无动作，保留登记 |
| P1-A-053 | residue | `opencode/README.zh.md` | 是 | 在盘；opencode/** §4.2 基线零改动；源码=构建输入（运行时=编译二进制）→ 无动作，保留登记 |
| P1-A-054 | residue | `opencode/README.zht.md` | 是 | 在盘；opencode/** §4.2 基线零改动；源码=构建输入（运行时=编译二进制）→ 无动作，保留登记 |
| P1-A-055 | residue | `opencode/screenshot-uk.png` | 是 | 在盘；opencode/** §4.2 基线零改动；源码=构建输入（运行时=编译二进制）→ 无动作，保留登记 |
| P1-A-057 | residue | `opencode/sdks` | 是 | 在盘；opencode/** §4.2 基线零改动；源码=构建输入（运行时=编译二进制）→ 无动作，保留登记 |
| P1-A-065 | residue | `opencode/packages/app` | 是 | 在盘；script/build.ts createEmbeddedWebUIBundle 嵌入 packages/app（L26-30）→ 活动构建输入，不可删 |
| P1-A-066 | residue | `opencode/packages/cli` | 是 | 在盘；opencode/** §4.2 基线零改动；源码=构建输入（运行时=编译二进制）→ 无动作，保留登记 |
| P1-A-067 | residue | `opencode/packages/client` | 是 | 在盘；opencode/** §4.2 基线零改动；源码=构建输入（运行时=编译二进制）→ 无动作，保留登记 |
| P1-A-069 | residue | `opencode/packages/console` | 是 | 在盘；opencode/** §4.2 基线零改动；源码=构建输入（运行时=编译二进制）→ 无动作，保留登记 |
| P1-A-072 | residue | `opencode/packages/desktop` | 是 | 在盘；opencode/** §4.2 基线零改动；源码=构建输入（运行时=编译二进制）→ 无动作，保留登记 |
| P1-A-073 | residue | `opencode/packages/docs` | 是 | 在盘；opencode/** §4.2 基线零改动；源码=构建输入（运行时=编译二进制）→ 无动作，保留登记 |
| P1-A-075 | residue | `opencode/packages/effect-sqlite-node` | 是 | 在盘；opencode/** §4.2 基线零改动；源码=构建输入（运行时=编译二进制）→ 无动作，保留登记 |
| P1-A-076 | residue | `opencode/packages/enterprise` | 是 | 在盘；opencode/** §4.2 基线零改动；源码=构建输入（运行时=编译二进制）→ 无动作，保留登记 |
| P1-A-077 | residue | `opencode/packages/function` | 是 | 在盘；opencode/** §4.2 基线零改动；源码=构建输入（运行时=编译二进制）→ 无动作，保留登记 |
| P1-A-080 | residue | `opencode/packages/identity` | 是 | 在盘；opencode/** §4.2 基线零改动；源码=构建输入（运行时=编译二进制）→ 无动作，保留登记 |
| P1-A-090 | residue | `opencode/packages/session-ui` | 是 | 在盘；U0 仅经 HTTP API 接核（§4.4），无桥/适配器静态引用 → 无暴露，无动作 |
| P1-A-091 | residue | `opencode/packages/slack` | 是 | 在盘；U0 仅经 HTTP API 接核（§4.4），无桥/适配器静态引用 → 无暴露，无动作 |
| P1-A-092 | residue | `opencode/packages/stats` | 是 | 在盘；U0 仅经 HTTP API 接核（§4.4），无桥/适配器静态引用 → 无暴露，无动作 |
| P1-A-093 | residue | `opencode/packages/storybook` | 是 | 在盘；U0 仅经 HTTP API 接核（§4.4），无桥/适配器静态引用 → 无暴露，无动作 |
| P1-A-094 | residue | `opencode/packages/tui` | 是 | 在盘；package.json workspace 依赖 @opencode-ai/tui + src import（@opencode-ai/tui/logo）→ 硬构建依赖，不可删 |
| P1-A-095 | residue | `opencode/packages/ui` | 是 | 在盘；U0 仅经 HTTP API 接核（§4.4），无桥/适配器静态引用 → 无暴露，无动作 |
| P1-A-096 | residue | `opencode/packages/web` | 是 | 在盘；U0 仅经 HTTP API 接核（§4.4），无桥/适配器静态引用 → 无暴露，无动作 |
| P1-A-097 | residue | `opencode/packages/protocol/src/groups/agent.ts` | 是 | 在盘；U0 仅经 HTTP API 接核（§4.4），无桥/适配器静态引用 → 无暴露，无动作 |
| P1-A-098 | residue | `opencode/packages/protocol/src/groups/command.ts` | 是 | 在盘；U0 仅经 HTTP API 接核（§4.4），无桥/适配器静态引用 → 无暴露，无动作 |
| P1-A-099 | residue | `opencode/packages/protocol/src/groups/credential.ts` | 是 | 在盘；U0 仅经 HTTP API 接核（§4.4），无桥/适配器静态引用 → 无暴露，无动作 |
| P1-A-101 | residue | `opencode/packages/protocol/src/groups/fs.ts` | 是 | 在盘；U0 仅经 HTTP API 接核（§4.4），无桥/适配器静态引用 → 无暴露，无动作 |
| P1-A-103 | residue | `opencode/packages/protocol/src/groups/integration.ts` | 是 | 在盘；U0 仅经 HTTP API 接核（§4.4），无桥/适配器静态引用 → 无暴露，无动作 |
| P1-A-104 | residue | `opencode/packages/protocol/src/groups/location.ts` | 是 | 在盘；U0 仅经 HTTP API 接核（§4.4），无桥/适配器静态引用 → 无暴露，无动作 |
| P1-A-108 | residue | `opencode/packages/protocol/src/groups/project-copy.ts` | 是 | 在盘；U0 仅经 HTTP API 接核（§4.4），无桥/适配器静态引用 → 无暴露，无动作 |
| P1-A-110 | residue | `opencode/packages/protocol/src/groups/pty.ts` | 是 | 在盘；U0 仅经 HTTP API 接核（§4.4），无桥/适配器静态引用 → 无暴露，无动作 |
| P1-A-112 | residue | `opencode/packages/protocol/src/groups/reference.ts` | 是 | 在盘；U0 仅经 HTTP API 接核（§4.4），无桥/适配器静态引用 → 无暴露，无动作 |
| P1-A-114 | residue | `opencode/packages/protocol/src/groups/skill.ts` | 是 | 在盘；U0 仅经 HTTP API 接核（§4.4），无桥/适配器静态引用 → 无暴露，无动作 |
| P1-A-068 | residue | `opencode/packages/codemode` | 是 | 在盘；src/tool/code-mode.ts import @opencode-ai/codemode → 不可删源码 |

小计：**53** 项。

### 3.2 需 live（0 项）

**结论 = 0 项**。理由见 §五。

### 3.3 需人类（5 项）

| ID | 账本类 | 对象 / 路径 | 在盘 | 判断依据（静态证据） |
|---|---|---|---|---|
| P1-A-020 | dup | `opencode/dist_backup_20260925` | 是 | 在盘（opencode 备份目录）；删除=opencode/** 破坏性操作 + §4.2 基线零改动，须人类授权（G-f31-1） |
| P1-B-091 | real | `cherry-studio-v1.9/src/main/services/CodeToolsService.ts` | 是 | 在盘；run() 永久红线（§4.2）；IPC/preload/main 引用=0；处置=SD-2 终裁（接受 R1 保留 / 解红线才可删） |
| P1-B-086 | residue | `cherry-studio-v1.9/src/renderer/src/pages/home/Messages/PermissionModeDisplay.tsx` | 是 | 在盘且 renderer 挂载 0；删除须 G-f31-1 + cherry 逐文件写面授权 + 跨支线(f30/f26/f25) |
| P1-B-089 | residue | `cherry-studio-v1.9/src/renderer/src/components/Eureka/EurekaQuickStartButton.tsx` | 是 | 在盘且 renderer 挂载 0；删除须 G-f31-1 + cherry 逐文件写面授权 + 跨支线(f30/f26/f25) |
| P1-B-098 | residue | `cherry-studio-v1.9/src/renderer/src/pages/home/components/UpdateAppButton.tsx` | 是 | 在盘且 renderer 挂载 0；删除须 G-f31-1 + cherry 逐文件写面授权 + 跨支线(f30/f26/f25) |

小计：**5** 项。

### 3.4 已失效（1 项）

| ID | 账本类 | 对象 / 路径 | 在盘 | 判断依据（静态证据） |
|---|---|---|---|---|
| P1-B-082 | dup | `cherry-studio-v1.9/src/renderer/src/pages/settings/SkillsSettings` | **否** | 对象不在盘 → 该项已无剩余技术含义（已失效） |

小计：**1** 项。

---

## 四、需人类 5 项：具体待决问题（非开放填空）

| # | 项 | 待决（选择题） | 前置/闸门 |
|---|---|---|---|
| H1 | `P1-A-020` `opencode/dist_backup_20260925/` | ① 保留现状（接受为 opencode 基线内备份）② 授权删除（§4.2 基线内破坏性操作） | G-f31-1 快照 + §4.2 人类授权；**本叶无 opencode 写权** |
| H2 | `P1-B-086` `PermissionModeDisplay.tsx` | ① 保留（接受死组件）② 授权删除 | G-f31-1 + cherry 逐文件写面授权 + G-f31-3（f30/f26） |
| H3 | `P1-B-089` `EurekaQuickStartButton.tsx` | ① 保留 ② 授权删除 | G-f31-1 + 写面授权 + G-f31-3（f25/f26） |
| H4 | `P1-B-098` `UpdateAppButton.tsx` | ① 保留 ② 授权删除 | G-f31-1 + 写面授权 + G-f31-3（f30） |
| H5 | `P1-B-091` `CodeToolsService.ts` claude-code 残余 | ① **接受 R1 保留**（SD-2 推荐 B；`run()` L950 永久红线）② 解红线后彻底删除（SD-2 选项 D）③ 分阶段（只清非服务面，服务保留） | `second_decision_f31_rem.md`；②需重开 §4.2 红线裁决 |

> H2–H4 的机器面判定已完成（renderer 挂载 = 0/0/0，见 §六）；待决的**不是事实**，而是**是否需要为此承担写面与协调成本**。
> H5 的机器面同样已完成（IPC / preload / main import = 0，见 §六）；待决的是**红线段保留还是解除**。

---

## 五、需 live = 0 的论证 + 一条非 59 项横切 live 建议

- **59 项的判定命题全部是静态可判类型**：存在性（在盘/不在盘）、静态可达性（grep/挂载 0）、
  通道暴露（IPC/preload 0）、构建输入（依赖声明与 import 锚点）、所有权与落位。
  这些命题在源文本上即可判定，**不需要提示词注入驱动的行为链**（§4.13 通道 B 的适用对象是行为系统）。
- **渲染侧 5 项**属 UI 形态/静态引用类，非行为链；`dead_code_mounts = 0/0/0` 即为判据。
- ⇒ **本 59 项无一需要 live**。若强行安排 live，属「为凑通道而跑」，不构成额外证据。

**但**（横切、不计入 59）：2026-11-09 batch2 的机器面动作（注销 IPC、收窄 preload、删 store reducer、migrate 改 no-op）
**只做过 typecheck（web/node exit 0），未做运行期冒烟**。该项属 **CP6 的 live 门**（应用启动/初始化不回归），
**不归属于 59 项中的任何一条**；建议由 CP6 主线程在 live 批次单列，不在本叶结论中冲抵任何 59 项。

---

## 六、本批复核出的盘面事实（与账本差异，逐条）

| # | 事实 | 证据 | 对分类的影响 |
|---|---|---|---|
| F1 | `P1-B-082` 目录**不存在**（2026-11-10 起） | `res59.json.missing` | 该 1 项 → **已失效**；归因未留痕，属记录项（需主线程确认是否为「已消解」，但不影响 59 分类计数） |
| F2 | batch2 后 `ipc.ts` 的 `CodeTools_` / `OpenClaw_` 命中 **0 / 0** | `res59.json.batch2_channels` | B-091 与 R2 的「通道仍开」已不成立；B-091 只剩文件本体 |
| F3 | `preload/index.ts` 的 `codeTools` / `openclaw` 命中 **0 / 0** | 同上 | 暴露面已收窄 |
| F4 | `main/index.ts` 对 `CodeToolsService` / `OpenClawService` 引用 **0**；服务仅被自身与其单测引用 | 同上 + 手工 grep | 孤儿服务**不在启动路径**；B-091 无运行期加载入口 |
| F5 | `CodeToolsService.ts` 在盘：58474B / 1499 行 / `claude` cs **33** ci **44** / `async run(` 在 | `res59.json.b091` | B-091 残余**确实存在**（真问题未消解）；`run()` 红线未触 |
| F6 | `script/build.ts` `createEmbeddedWebUIBundle` 嵌入 `../../app`（L26-30） | `res59.json.build_inputs.app_embedded` | A-065 **不可删**（既有口径复核通过） |
| F7 | `packages/opencode/package.json` 声明 `@opencode-ai/tui: workspace:*`；src 有 `@opencode-ai/tui/logo` import | `build_inputs.tui_workspace_dep` | A-094 **不可删**（复核通过） |
| F8 | `src/tool/code-mode.ts` import `@opencode-ai/codemode` | `build_inputs.codemode_imported` | A-068 **不可删源码**（复核通过） |
| F9 | 8 项已消解仍成立（`pages/code`、`pages/openclaw` 不存在；Router/Sidebar/Launchpad 命中 0） | `res59.json.resolved_checks` | 不计入 59 |

> **账本口径偏差（保留旧值引文，不静默改写）**：`f31_rem_brief.md` 记「`CodeToolsService.ts` 1332 行 / claude 41 命中」；
> 现测为 1499 行 / 33（cs）。字节数 58474B 与 2026-11-10 一致 ⇒ 属**旧记录计数口径偏差**，不影响「残余仍在」结论。

---

## 七、证据与执行记录

| 项 | 值/路径 |
|---|---|
| 复核器 | `test_reports/f31/cp6_residual_20261112/verify_res59.py`（代码级 deadline 120s；从 ledger 表格解析，不硬编码 59） |
| 结构化结果（59 行逐项） | `test_reports/f31/cp6_residual_20261112/res59.json` |
| F40 GREEN | `runs/green/01_verify_res59.py/**`，run `20261112T113701Z_4060`，**PASS**，`total_wall=1.599s` |
| F40 RED（红先证 4/4） | `runs/red/01_verify_res59.py/**`，run `20261112T113706Z_46936`，**PASS**，`total_wall=1.076s` |
| 反事实 4 条 | `total_60` / `b082_exists` / `residue_57` / `dead_mounts_gt0` —— 全部 `RED_CAPTURED` |
| 资源 | adapter RSS ≈27.2MB；child RSS ≤24.7MB；avail ≥8270MB；`orphans=[]` |
| 共享面 | 未触核/桥/端口；无进程启停；无可见窗（适配器默认 `CREATE_NO_WINDOW`） |

复算命令（经唯一入口）：

```powershell
python test_reports\_harness\test_entry_adapter.py --script test_reports\f31\cp6_residual_20261112\verify_res59.py --script-arg=--green --case-timeout-s 60 --whole-timeout-s 120 --stall-s 30 --evidence-dir test_reports\f31\cp6_residual_20261112\runs\green
python test_reports\_harness\test_entry_adapter.py --script test_reports\f31\cp6_residual_20261112\verify_res59.py --script-arg=--red --case-timeout-s 60 --whole-timeout-s 120 --stall-s 30 --evidence-dir test_reports\f31\cp6_residual_20261112\runs\red
```

---

## 八、未闭合项 / 接续 / 不宣称

| # | 未闭合项 | 性质 | 接续入口 |
|---|---|---|---|
| U1 | 53 项可静态关闭**尚未人类聚合接受** | CP6 G2 | 本报告 §3.1 + `res59.json.items` |
| U2 | 5 项需人类（H1–H4 删除授权 / H5 SD-2 终裁） | 裁决/授权 | 本报告 §四 |
| U3 | `P1-B-082` 消失归因无留痕 | 记录项（非裁决） | 主线程确认是否记为「已消解」 |
| U4 | batch2 运行期冒烟未做 | **非 59 项**，CP6 live 门 | CP6 主线程 live 批次单列 |
| U5 | 本叶 task_id 回填 | 流程项 | 由拉起方从 task 工具结果逐字回填 |

- **不宣称** f31 闭合；**不宣称** CP6 闭合；**不宣称** P1 67 整体闭合。
- **已修对象实体 = 0**；本批仅静态复核与分类，未改任何产品文件。
- **可静态关闭 ≠ 签收；接受 ≠ 闭合；暂缓 ≠ 拒绝；条件通过 ≠ 终态。**
