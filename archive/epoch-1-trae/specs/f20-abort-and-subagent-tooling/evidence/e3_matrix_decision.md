# F20 E3 — 治理族能力矩阵「全平齐」终版（2026-10-05 人类批准）

> 状态：**已批准**（人类 2026-10-05 明确裁决：「全面放开所有能力，与主线程和subagent平齐；差异只是多了针对 public、anchors 的独立写入权力，以及 GN-004 的审查权和方法论」）。
> 理论核查 = `e3_theory_check.md`（命题 + 决策框架表原文与撤回更正）；本档 = E3 的**定义性终版矩阵**；spec §四 E3 = 本档摘录 + 落地指引。
> 变更档 = `.trae/documents/20261005_模块0_F20E3治理族能力平齐裁决.md`。

## 一、三条原则

1. **全平齐**：三族 subagent 与主线程/普通 subagent 能力平齐（read/write/edit/delete/bash/网络/嵌套委派全开，**无任何信任性削减**）；嵌套深度有效无限。
2. **三个 additions**（三族的「多」，非「少」）：Geass→`public/**` 写独占（含 `sandbox/public` 草稿区）；Homura→`.anchors/**` 写独占；GN-004→审查身份与方法论（身份层，非权限）。
3. **全体共守红线**（对全部角色一致，非三族限制）：`public/**`/`.anchors/**` 非属主写+删 deny；`sandbox/public/**` 非 Geass 写+删 deny。

## 二、终版矩阵（目标态）

| 角色 | 能力面 | 域写权（additions） | 共守红线 |
|---|---|---|---|
| eureka（主线程） | 全 | — | ✓ |
| general / explore | 全 | — | ✓（缺分发 → 批 2 补齐） |
| Geass | 全（含 run/网络/delete） | `public/**`、`sandbox/public/**` | ✓（`.anchors/**` deny） |
| Homura | 全（含 run/网络/delete） | `.anchors/**` | ✓（`public/**` deny） |
| GN-004 | 全（写面扩至与全员一致，除红线；保护在接收/审计层） | —（审查身份/方法论 = 身份层） | ✓ |
| 全员 | `task:{"*":"allow"}` 显式；`subagent_depth=1000000`（保险丝语义） | — | — |

## 三、落地五落点

1. **声明层**（`modules/模块3_控制面闸门/a3_declaration.py`）：Homura/Geass +`run` 声明；GN-004 write 平齐化（去 `write * deny` 兜底、保 sandbox 显式）；`* run sandbox/**` 拦截收窄至 `sandbox/public/**`；run 词法拦截属主例外；受保护路径 delete 红线。
2. **编译器**（`madoka_compiler.py`）：`*` 兜底规则分发覆盖全部活跃 agent（补 `general`/`explore`）。
3. **提示词**（`OpenCodeKernelManager.ts` 硬编码）：三族能力性条款移除（「不执行 bash / 不拉起其他代理 / 不访问网络」等）；身份/方法论条款保留（EC-7 前置、三档裁决、五诊断、U2 下发纪律、三值纪律等）。**注意：配置里改 prompt 会被宿主同步覆盖，必须改硬编码源。**
4. **配置**（`C:/Users/jopsa/.config/opencode/opencode.json`）：六类型显式 `task:allow`；`subagent_depth` 定格 `1000000`；`.opencode/opencode.json` 脚手架双源（GN-004 prompt=GN-004.md + task:allow）按 `GET /config` 实测有效合并值后处置（防分裂脑）。
5. **验证**（批 2 三层对账）：声明层单测快照 → 编译产物断言 → 运行探针矩阵（每角色 run/write/delete 尝试 + `GET /config` 直读 + bash 匹配语义标定）；显式调用 `popper-sword-coding`；红先证（先红后绿）。

## 四、残余风险登记（非能力帽）

- **GN-004 全能力后可修改被审物** → 保护位在**接收/审计层**（U1 事件日志 / 核日志 / 指纹与三方对账；深嵌套血缘依赖 E1/E2 修复）。**不设能力帽**（人类裁决 + 理论：约束施于接收与验证）。
- **成本/失控**（无限深度 + 全能力）→ 平台侧事项（F15 调度器/预算/可观测性），不预造权限帽。

## 五、取代与更正

- **取代**：`20260923_模块0_嵌套委派永久启用配置.md` 的 `task:ask` / GN-004 硬编码 deny 口径（人类 2026-10-05 裁决更新为全平齐）。
- **更正登记**：E3 question 中「判断不可外包 → GN-004 不应委派」框架在理论中无依据，**已撤回**（见 `e3_theory_check.md` §二）。

## 六、验证（批 2 三层对账）

- **L1 声明层**：修订后声明 → `madoka_compiler` 编译产物快照断言（含 findLast 重排顺序）。
- **L2 有效配置**：`GET /config`（核）直读有效合并值——钉死 全局 vs `.opencode` 脚手架合并优先级。
- **L3 运行行为**：全角色探针矩阵——GN-004 跑 sandbox 脚手架 py / Homura 运行命令核对现状 / Geass 运行校验脚本 / `general`/`explore` 写 `public/` 被拒 / 非属主写 `.anchors/` 被拒 / `task` 各类型可达。
- **红先证**：先跑现状（预期多项红）→ 落地后绿；两跑留痕。
