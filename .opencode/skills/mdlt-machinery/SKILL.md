---
name: mdlt-machinery
description: 当任务要在真实运行环境里验收行为时使用——机械活测 / 机器活测 / MDLT / 通道 B / CDP 注入 / 真实 UI 注入 / 探针取证 / 跑一遍机器活测 / 跑个 live test 验一下（按 recipe 跑 P0–P3、拿证据、判断能不能进人类活测）→ 给出四阶段作业路径、recipe_id + version 声明义务与 run-scoped 证据契约。不用于写单测 / vitest / pytest、typecheck / lint / 静态检查、纯代码重构改实现、纯文档翻译润色、只读日志或 DB 或代码查询、纯 UI 观感确认（布局颜色文案间距）、只讨论 MDLT 概念不动手。没有 recipe 声明与 manifest 就进不去，不能把 needle>0 或脚本 rc 当成通过。
---

# MDLT 机器活测（路由页）

> 本页只做路由，不写判据。语义与闸门 = `.opencode/rules/rules-MDLT.md`；操作细则 = `references/runbook.md`；两者已含的内容此处不复写。

## 何时用

- 要在真实 dev 实例上跑一遍机器活测（MDLT / 通道 B），而不是补单测。
- 要经真实 UI 输入提示词、或用 CDP 驱动界面，看端到端行为链是否成立。
- 要按 recipe 走完 P0–P3（前置门 → 注入 → 判定 → 收口）并出四值结论。
- 要取证据：探针、三方对账、器械自检、run-scoped 证据目录。
- 要判断"能不能进人类活测 / 交付前机测还差哪一环"。
- 要对一条已知场景按注册 recipe 复跑并落证据。

## 何时不用

- 写 / 跑单测、vitest、pytest、性能 benchmark。
- 纯静态检查：typecheck、lint、静态扫描。
- 纯代码重构 / 改实现 / 抽公共方法。
- 纯文档：改写、翻译、润色、格式转换。
- 只读查询：查日志、查 DB、查代码引用。
- 纯 UI 观感确认：布局、颜色、文案、间距，且不驱动行为链。
- 只问概念：MDLT 是什么、四值怎么区分、通道 A / B 差异。

## 四阶段（一跳指路）

- **P0 preflight** → `references/runbook.md` §`P0 · preflight`：注入前把实例身份、端口、agent API、路由、provider/model、输入口、资源逐项判过，不过就不注入。
- **P1 drive** → §`P1 · drive`：受控动作驱动（UI 注入 / 点击），每个动作后立刻读回。
- **P2 judge** → §`P2 · judge`：器械自检成立后逐环判定，归四值之一。
- **P3 closeout** → §`P3 · closeout`：对账、证据落盘、精确清理、残差登记。
- **并行 / 多实例** → runbook §`多实例与隔离档`（shared vs full、六口跨模式、预算台数、会话互不串）；配对非劣 → recipe `parallel_pairing_full`。

## 必须声明

- `recipe_id` + `version`：取自 `references/recipes.yaml`；未注册或版本不符 → 拒绝执行。
- `manifest`：取 `references/manifests/<recipe_id>.md`（每 recipe 一份净 manifest 块；runbook 头部块仅模板示例）。
- provider 绑定：开跑前 `mdlt_lib.ensure_provider_binding`（runner `--ensure-binding --offset N`）；`agent_model_bound=false` 即未绑定（`seed_missing`/`provider_absent`/`agent_unbound`），**不得用 provider 文件兜底判过**。
- 闸门默认：正式执行走 `.opencode/skills/mdlt-machinery/scripts/mdlt_runner.py`（唯一正本；adoption 旧路径为转发壳）（`--mdlt-gate hard` + 按 `--recipe` 自动配 `--manifest`）；适配器裸调默认 `off` 仅兼容、不作正式证据；降档须 `--allow-gate-override`。
- `channel=MDLT`：本路径唯一通道标识。
- 证据目录 run-scoped 唯一：`<evidence-dir>/<case-id>/`，禁固定文件名跨 run 覆盖。
- 唯一入口：`tests/_harness/test_entry_adapter.py`；直跑探针 / 直跑 vitest / 直接 `python probe.py` 不构成证据。

## 落点

| 要什么 | 去哪里 |
|---|---|
| 操作细则（阶段步骤 / 判据 / 产物） | `references/runbook.md` |
| recipe 注册表（实况见该文件） | `references/recipes.yaml` |
| 预制件函数 | `scripts/mdlt_lib.py`：`resolve_target_identity` / `bootstrap_provider` / `run_preflight` |
| 执行入口 CLI | `tests/_harness/test_entry_adapter.py`（`--script` / `--case-id` / `--evidence-dir` / `--mdlt-gate` / `--manifest`） |
| 语义与四值 | `.opencode/rules/rules-MDLT.md` |

## 五条禁令

- `needle>0` 判绿 —— 见 runbook §`P2 · judge` 失败分类、`B-86` `B-102`。
- 核 API 直连当 MDLT —— `B-102`。
- 脚本 `rc` 当四值 —— `B-106`。
- 固定长等待 —— `B-3` `B-86`。
- 按进程名 / 端口模糊杀 —— `B-87` `B-97`。
