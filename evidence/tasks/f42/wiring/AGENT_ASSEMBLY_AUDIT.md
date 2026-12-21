# f42 7R-2 · Agent 装配审计：tool / skill / rules

> 角色：f42 支线 7R-2 **审计叶**（只读 + 报告）
> 元纪律：已加载 `G0-zero-mask-meta-discipline-ritual`（叶，`references/leaf.md`）。
> 脚本纪律：本审计**未写任何脚本**，仅做源码只读检索 + 只读 `GET /healthz`（`Invoke-WebRequest -TimeoutSec 6`，未 POST / 未启停进程 / 未改配置）。
> 证据基线：本实例运行期 `bridge=8770`、`kernel=23336`（`test_reports/runtime_ports.json`，`asOf 2026-11-26`）。
> 结论粒度：`存在/缺失` + 归属层 + 是否同构 + 最小修复点 + owner。

---

## 〇、一句话判定

- **「没有 tool」是错的**：prokaryon 的 `eureka` agent 恒被提供 **6 个工具**（`task/bash/read/write/governance_submit/f701_echo`）。
- **「没有 skill」是对的**：prokaryon **整核没有 skill 工具、没有 skills 发现、没有 skill 指引**（全仓 `*.py` grep `skill` = 0 命中）。
- **「`.eureka/rules` 没被加载」是对的，但原因不是「配置漏了 `.eureka`」**：prokaryon **根本没有 instructions / system-prompt 装配子系统**——连 `.opencode/rules/**`、`AGENTS.md`、persona 全都到不了模型；数据模型层面 `rm_message.role` 的 CHECK 甚至**不允许 `system` 角色**。
- **三者不是同一个装配缺口**：`tool` 不是缺口（存在）；`skill` 与 `rules` 是 **prokaryon 核的两处能力缺失**（clean-room Python 核未移植 opencode 的 skill 子系统与 instruction/system-context 子系统）。
- **归属层 = 核（prokaryon）**，**不是 TUI**：GUI（cherry）与 TUI 用**同一 payload**（`{agent:"eureka"}`）走**同一桥**（8770）到**同一核**（现网 23336 = prokaryon）。TUI 会话创建参数无法改变此缺口。

---

## 一、三问逐条结论

### Q1：是否确定「没有 tool 和 skill」？（`task` 等是否存在？）

**答：半对半错。skill 确实没有；tool 存在（含 `task`）。**

| 工具 | prokaryon 是否存在 | 证据 |
|---|---|---|
| `task` | **存在** | `modules/模块i_EurekaProkaryon/session/builtin_tools.py:60`（`ALLOWED_TOOL_NAMES`）、`:76-100`（task spec，`subagent_type ∈ general/GN-004/Geass/Homura`） |
| `bash` | **存在** | `builtin_tools.py:60`、`:101-119` |
| `read` | **存在** | `builtin_tools.py:60`、`:120-138` |
| `write` | **存在** | `builtin_tools.py:60`、`:139-159` |
| `governance_submit` | **存在** | `builtin_tools.py:60`、`:160-245` |
| `f701_echo` | **存在** | `builtin_tools.py:60`、`:63-75` |
| `skill` | **缺失** | `TOOL_SPECS` 仅上列 6 项（`builtin_tools.py:62-246`）；非测试 `*.py` grep `skill` = **0 命中** |

工具注入点：`session/execution.py:1578` `tools = TOOL_SPECS if should_provide_tools(user_text) else None`（V5=A：除空/纯空白外默认给全部工具；`session/tool_intent.py:118-128`）。**注意：prokaryon 没有「按 agent 过滤工具」的机制**——六个工具对 `eureka` / `GN-004` / `Geass` / `Homura` 一律全给，`agent` 字符串只影响 `read`/`write` 的权限矩阵（`builtin_tools.py:26-41`）。

### Q2：`.eureka/rules` 是不是也没有被加载？

**答：是，没加载；而且这不是 `.eureka` 专属问题——prokaryon 不加载「任何」rules/instructions。**

- prokaryon 送给模型的消息**只由 user 消息构成**：`session/execution.py:1843-1854`：

```python
def _model_messages(self, sess):
    items = []
    for node in sess.messages:
        if node.role == "user":
            ...
            items.append({"role": "user", "content": text})
    return items      # ← 没有 system 角色分支
```

- 数据模型**物理禁止** `system` 角色：`readmodel/projector.py:142` `role TEXT NOT NULL CHECK (role IN ('user','assistant','tool'))`。
- 消息投影也只认 user/assistant/part：`session/execution.py:444`（`_project_history_nodes`，仅 `message.user` / `message.assistant` / `part.text*`）。
- `model_runner.chat` 原样发送 `messages`、只追加 `tools`，不注入 system：`session/model_runner.py:394-424`。
- 非测试 `*.py` grep `system_prompt` / `instructions` / `skill` = **0 命中**（仅 buildin_tools 注释里一处「rules」无关词）。

⇒ TUI 里 `.eureka/rules` 不被加载的**根因不是「instructions 配置漏了 `.eureka`」**，而是 **prokaryon 没有任何 instructions 装配能力**（`.opencode/rules/**`、`AGENTS.md`、`eureka` persona 同样进不去）。

> 对照（opencode 参考核）：opencode **有**该子系统——`opencode/packages/core/src/config.ts:96`（`instructions`）、`:90`（`skills`）；`opencode/packages/core/src/instruction-context.ts:40-89`（发现 `AGENTS.md` + 全局 `AGENTS.md`，`:100` 渲染 `Instructions from:`）；dev 侧 `.opencode/opencode.json:3` `"instructions": [".opencode/rules/*.md"]`。**但注意**：即便走 opencode，`.eureka/rules` 也不在 `.opencode/opencode.json` 的 instructions 清单内（只列了 `.opencode/rules/*.md`），需另行显式挂载。

### Q3：三者是否同构（同一装配缺口）？否则是 TUI 还是其他层？

**答：不同构。不是同一个装配缺口。**

| 维度 | 现状 | 归属层 | 性质 |
|---|---|---|---|
| **tool** | **存在**（6 个，含 task） | prokaryon 核（`builtin_tools.py` 静态 allowlist） | **非缺口**（设计选择） |
| **skill** | **缺失**（工具 + 发现 + 指引全无） | prokaryon 核 | **能力缺失**（未实现） |
| **rules/instructions** | **缺失**（无 system 装配；schema 禁 system） | prokaryon 核 | **能力缺失**（未实现） |

- `skill` 与 `rules` 虽然**同层**（都是 prokaryon 核）、**同根**（clean-room Python 核未移植 opencode 的 skill + instruction 两套子系统），但它们是**两条不同的代码路径**：`skill` 缺的是「工具 + discovery + guidance」，`rules` 缺的是「system 消息装配 + 指令加载」。二者**不是一处装配 bug 的两个面**。
- `tool` 根本不是缺口，所以「没有 tool 和 skill」的前提不成立。
- **不是 TUI 问题**（见 D 节：GUI/TUI payload 与桥/核路径完全一致）。

---

## 二、A：agent 定义与工具 allowlist（prokaryon 侧）

| 事项 | 事实 | 证据 |
|---|---|---|
| TUI 创会话 payload | `{"agent":"eureka","model":{...}}` | `modules/模块16_TUI终端面/src/bridge/client.rs:503-505`（`create_session_body`）、`:153-158`（`create_session`） |
| prokaryon 收 `agent` | 仅作字符串校验 + 落库标签，**无 per-agent 工具配置** | `session/execution.py:788-795`（`create_session` / `agent = body.get("agent")`）、`:2565`（缺省 `eureka`） |
| 「agent 配置来源」 | **不存在 agent 配置文件/键/加载器**：`agent` 字符串只用于 ①`read`/`write` 权限矩阵 ②task child 命名 | `builtin_tools.py:26-41` 文档矩阵；`session/execution.py:729`、`router.py:1336`（child `agent`） |
| 全局工具 allowlist | `("f701_echo","task","bash","read","write","governance_submit")` | `builtin_tools.py:60` |
| 工具 spec 全集 | 同上 6 项，**无 `skill`** | `builtin_tools.py:62-246` |

> 结论 A：prokaryon **没有**「eureka agent 的工具 allowlist 配置」这种东西；工具面是**全核静态单表** `TOOL_SPECS`，与 agent 名无关。因此「给 eureka 补 skill」不可能靠改某个 agent 配置键完成——只能改 `builtin_tools.py`（实现 skill 工具）。

---

## 三、B：skill 机制

| 核 | 是否有 `skill` 工具 | 是否有 skills 发现 | 是否有 skill 指引注入 | 证据 |
|---|---|---|---|---|
| **prokaryon** | **否** | **否** | **否** | 非测试 `*.py` grep `skill` = 0；`TOOL_SPECS` 无 `skill`（`builtin_tools.py:62-246`） |
| **opencode（Node 参考核）** | **是** | **是** | **是** | `opencode/packages/core/src/tool/skill.ts:14`（`name="skill"`）；`skill/discovery.ts`；`skill/guidance.ts:19`（「Use the skill tool …」）；`skill.ts:30`（按 agent 权限过滤）；`config.ts:90`（`skills` 配置） |

> 结论 B：**能力缺失而非装配缺失**。prokaryon 从零实现，压根没移植 opencode 的 skill 子系统；所以不是「skill 工具存在但没进 eureka 的 tools」，而是「prokaryon 没有 skill 工具可进」。

---

## 四、C：rules 加载

| 核 | system/instructions 装配 | rules 文件加载 | 证据 |
|---|---|---|---|
| **prokaryon** | **无**（`_model_messages` 仅 user） | **无**（无任何 loader） | `execution.py:1843-1854`；`projector.py:142`（禁止 `system` role）；`model_runner.py:394-424` |
| **opencode** | **有**（system context registry） | **有**（`AGENTS.md` + `config.instructions`） | `instruction-context.ts:40-100`；`config.ts:96`；dev `.opencode/opencode.json:3` |

> 结论 C：TUI（prokaryon）里 system/instructions **在会话消息中不可见**——因为**根本不存在** system 消息（DB 的 `rm_message.role` 约束都排除了 `system`）。`.eureka/rules` 因此必然进不去。

---

## 五、D：与 GUI 对照（是否 TUI 差异）

| 面 | GUI（cherry） | TUI（Rust） |
|---|---|---|
| 创会话 payload | `{ agent: 'eureka' }`（+ `model`/`location`/`id`） | `{"agent":"eureka","model":{...}}` |
| 证据 | `cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts:1566-1592`（`createKernelSession`，`:1572` `{ agent:'eureka' }`）| `client.rs:503-505` |
| 发 prompt payload | `{ prompt:{text}, agent:'eureka' }`（`:1632`）| `{"prompt":{"text":...}}`（`client.rs:163-169`）|
| 后端入口 | U0 桥（`resolveBridgeBaseUrl`，默认 8770）（`:5,:45,:537`）| U0 桥（`create_session` → `/api/session`）|
| 核 | 桥转发同一核 | 同一核 |

**运行期实测（只读）**：

- `GET http://127.0.0.1:8770/healthz` → **200**，`kernelBaseUrl = http://127.0.0.1:23336`，`kernelChannel = up`。
- `GET http://127.0.0.1:23336/healthz` → **200**，返回 prokaryon AEP 形态（`{"ok":true,"role":"executor",...,"pool":{"mode":"adaptive","shards":[...]}}`）。
- 监听口实测：`5173 / 8770 / 23333 / 23336`，**无 4096（opencode 旧核）在听**。

> 结论 D：**GUI 和 TUI 用同一个 `agent:"eureka"`、走同一个桥、到同一个核（现网 23336 = prokaryon）。** 两者在「skill/rules」上**同命运**——若 GUI 看起来有 skill/rules，那只能是它跑在 **opencode 核（4096）** 时，即**核后端差异**，不是**会话创建参数差异**；在本实例上 GUI 同样没有 skill/rules。⇒ **统一缺口在核（prokaryon），不是 TUI。**

---

## 六、归属层判定

| 资产 | 归属层 | 是否 f42 可修 |
|---|---|---|
| tool（6 个，含 task） | prokaryon 核 `builtin_tools.py` | 非缺口 |
| **skill（工具 + 发现 + 指引）** | **prokaryon 核** | **否**（f42=只读审计；实现属 prokaryon/F701-i 核 owner） |
| **rules（instructions/system 装配）** | **prokaryon 核** | **否**（同上） |
| TUI 会话创建参数 | f42（模块16） | 与缺口无关（参数与 GUI 一致，改了也没用） |
| 桥 | U0（模块0） | 与缺口无关（只透传） |
| agent 配置 | —— | prokaryon 无此机制，谈不上「改配置」 |

---

## 七、最小修复点（按 owner 分类）

### owner = prokaryon 核（F701-i 族 / 产品核支线）——**真正修复点**

1. **补 `skill` 工具**：在 `builtin_tools.TOOL_SPECS` / `ALLOWED_TOOL_NAMES` / `dispatch_tool` 增 `skill`（参数 `name`），返回对应 SKILL.md 内容 + 目录；新增 skills 发现（扫 `.opencode/skills` / `.eureka/skills` 或经配置）。
   - 文件：`modules/模块i_EurekaProkaryon/session/builtin_tools.py`
2. **补 instructions/system 装配**：让 `_model_messages` 在 user 消息前注入 system（`AGENTS.md` + 配置 instructions + available_skills 指引）。
   - **前置约束**：`rm_message.role` 的 CHECK 现为 `('user','assistant','tool')`（`readmodel/projector.py:142`），要么扩 `system`（需契约/迁移），要么**不改 schema、在发送期动态拼 system**（推荐，零迁移）。
   - 文件：`modules/模块i_EurekaProkaryon/session/execution.py`（`:1843` `_model_messages`）`+ session/model_runner.py`。

### owner = 产品/配置（跨支线，需人类裁决）——**治标捷径**

3. 若短期要求「TUI 立即有 skill/rules」，只能让 TUI **改跑 opencode 核（4096）**（`EUREKA_KERNEL_BACKEND=opencode`），属**核后端切换**，不是 TUI 代码修改；需评估与 prokaryon 新核路线的冲突与跨支线协同（§4.15/TSL）。

### owner = f42

4. **f42 无可修项**（只读审计）。若 f42 想验证，只能在 prokaryon 实现后做 MDLT/接线验证。

---

## 八、风险

1. **system 角色落库**：扩 `rm_message.role` CHECK 触及读模型契约与迁移；推荐「发送期动态拼 system」以零迁移落地。
2. **skills 发现**：每会话文件系统扫描有资源开销，需缓存 + 失效策略（遵守 §4.16 资源门）。
3. **核后端认知差**：生产上 GUI 是否应跑 prokaryon 需确认；若 GUI 生产跑 opencode(4096)、TUI 跑 prokaryon(23336)，则「同一 agent 两种能力面」会长期存在，需在文档/产品口径上明确，否则会反复误判为「TUI bug」。
4. **permission 语义**：skill 工具在 opencode 走 `permission.assert(action="skill")`；prokaryon 无 permission producer（见 `WIRING_GAPS.md` Q3），移植 skill 时需决定是否跳过/降级该断言。

---

## 九、残差 / 当前不可判定

1. 生产/他实例 GUI 是否可能跑在 opencode(4096)——本实例实测**仅 23336**；跨实例需逐实例核对 `runtime_ports*.json` + `/healthz.kernelBaseUrl`，不可一概而论。
2. prokaryon「实现 skill/rules」的**工作量与时程**属 prokaryon owner 规划，本审计不评估。
3. 本审计**未读任何密钥**（读到 `opencode.json` 含 provider key 字段但未打印/未落盘）；`GET` 均为只读，未 POST 创建会话、未启停进程、未改任何代码/配置。

---

## 附：证据索引（file:line）

**prokaryon（核）**
- `session/builtin_tools.py:60` — `ALLOWED_TOOL_NAMES`（6 工具，无 skill）
- `session/builtin_tools.py:62-246` — `TOOL_SPECS`（f701_echo/task/bash/read/write/governance_submit）
- `session/builtin_tools.py:26-41` — agent 仅决定 read/write 权限矩阵
- `session/execution.py:788-795` — `create_session`，`agent = body.get("agent")`（仅字符串）
- `session/execution.py:1578` — `tools = TOOL_SPECS if should_provide_tools(...)`
- `session/execution.py:1843-1854` — `_model_messages` 仅输出 user 消息（无 system）
- `session/execution.py:2565` — `agent` 缺省 `eureka`
- `session/model_runner.py:394-424` — `chat` 原样发 `messages`，仅追加 `tools`
- `readmodel/projector.py:142` — `role CHECK IN ('user','assistant','tool')`（禁 system）
- 非测试 `*.py` grep `skill`/`system_prompt`/`instructions` = **0 命中**

**opencode（参考核，仅作对照）**
- `packages/core/src/tool/skill.ts:14` — `name = "skill"`
- `packages/core/src/skill/guidance.ts:19` — 「Use the skill tool …」
- `packages/core/src/skill/discovery.ts` — skills 发现
- `packages/core/src/instruction-context.ts:40-100` — AGENTS.md / instructions 装配
- `packages/core/src/config.ts:90`（`skills`）、`:96`（`instructions`）
- `.opencode/opencode.json:3` — `"instructions": [".opencode/rules/*.md"]`

**调用方**
- `modules/模块16_TUI终端面/src/bridge/client.rs:503-505`（TUI create body）、`:163-169`（prompt）
- `cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts:1572,1591,1632`（GUI create/prompt）
- 运行期：`GET :8770/healthz`（`kernelBaseUrl=:23336`）、`GET :23336/healthz`（prokaryon AEP）均 200
