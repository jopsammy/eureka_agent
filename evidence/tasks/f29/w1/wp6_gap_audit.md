# f29 WP6 · 热加载 gap audit（FC6 前置）

> 日期：2026-11-01 · 执行者：f29-WP3+WP6 组 · 性质：**静态源码阅读 + 仓库内 grep**（`opencode/` 只读，未改、未启、未触共享核/桥）。
> 边界声明：下列「已存在 / 已覆盖」只证明**代码层面有该路径**；「下一轮生效」是否成立属运行期语义，**必须**由通道 B 活测确认（本轮禁真实模型 live 回合 → 该部分登记 `当前不可判定`）。
> 复算方式见 §5。

## 一、结论摘要

| 问题 | 结论 | 证据 |
|---|---|---|
| `POST /config/reload` 覆盖哪些配置面 | **配置文件 + provider + agent**；**不含 skill 缓存**；**AGENTS.md 内容不在 reload 面内（但它本身每轮重读）** | §2.1–§2.3 |
| 是否含 `AGENTS.md` | **不需要**：`instruction.system()` 每轮构建上下文时**从磁盘重读** AGENTS.md（路径集合亦每轮重算） | §2.2 |
| 是否含 skills | **不含**：Skill 的发现与加载状态由 `InstanceState` 缓存，`config.reload` 未触其失效 | §2.3 |
| U0 是否已暴露 reload 直通 | **无**（grep 零命中）；已新增最小直通 `reload_config()` | §3 |
| 与 f28 WP2 / f36 lease 的 U0 区段是否重叠 | **不重叠**（f28 WP2 待启动且目标是桥端点；f36 写面是 lease 文件 / start_dev / guard） | §4 |
| 是否必须改核才能达成「改 skill → 下一轮生效」 | **是**（当前缺 skill 失效入口）→ 本轮**不改核**，返回闸门包 | §6 |

## 二、reload 实际语义（逐层证据）

### 2.1 路由声明

| 证据 | 位置 | 内容 |
|---|---|---|
| R1 | `opencode/packages/opencode/src/server/routes/instance/httpapi/groups/config.ts:48` | `HttpApiEndpoint.post("reload", `${root}/reload`, ...)`（`root = "/config"`，`:10`） |
| R2 | 同文件 `:53-57` | `identifier: "config.reload"`；description 明写「Re-read configuration from disk and refresh cached config, provider, and agent state without restarting the server」 |

### 2.2 handler 实际动作

`opencode/packages/opencode/src/server/routes/instance/httpapi/handlers/config.ts:34-41`：

```
const reload = ... {
  const info = yield* configSvc.reload()
  yield* providerSvc.invalidate()
  yield* agentSvc.invalidate()
  return info
}
```

- `configSvc.reload()` → `opencode/packages/opencode/src/config/config.ts:641-645`：`invalidateGlobal` + `InstanceState.invalidate(state)` + 重读配置文件；注释（`:638-640`）明确「**does not tear down sessions, so in-flight turns continue with the reloaded config**」。
- `providerSvc.invalidate()` / `agentSvc.invalidate()`：provider 与 agent 状态内嵌了构建时的配置，必须一并丢弃，否则重载的配置到不了模型解析（handler 注释 `:36-37`；`agent/agent.ts:369-370` = `InstanceState.invalidate`）。

**覆盖面结论**：配置文件（全局 + 项目 `opencode.json`/`.jsonc` 等）、provider 列表、agent 定义。**不 dispose 实例 → 会话不中断**。

### 2.3 AGENTS.md 与 skills（关键分叉）

**AGENTS.md —— 不在 reload 面内，但已天然「每轮生效」**：

| 证据 | 位置 | 含义 |
|---|---|---|
| I1 | `opencode/packages/opencode/src/session/prompt.ts:1266-1272` | 每一轮组装 system 时调用 `instruction.system()`（不是进程启动时一次性） |
| I2 | `opencode/packages/opencode/src/session/instruction.ts:155-169` | `system()` 每次调用都 `fs.readFileString` 重读所有 instruction 文件 |
| I3 | 同文件 `:110-153` | `systemPaths()` 每次调用都重新 `findUp`/`glob`——**新增**的 AGENTS.md 也会在下一轮被发现 |
| I4 | 同文件 `:60-68` | 全局 `AGENTS.md` + 项目级 `AGENTS.md`（首个命中生效）均在集合内 |

⇒ 「改 AGENTS.md → 下一轮生效」**不需要** reload，也不需要改核。**推断（未运行期验证）**：生效粒度 = 下一轮 prompt 组装。

**skills —— 不在 reload 面内，且无失效入口**：

| 证据 | 位置 | 含义 |
|---|---|---|
| S1 | `opencode/packages/opencode/src/skill/index.ts:259-272` | skill **发现**结果（`discovered`）由 `InstanceState.make` 缓存，仅在实例销毁/失效时重算 |
| S2 | 同文件 `:273-287` | skill **加载**状态（`state`）同样由 `InstanceState.make` 缓存，一次性 `loadSkills` |
| S3 | 同文件 `:289-317` | 对外接口仅 `get/require/all/dirs/available`，**无 invalidate / reload** |
| S4 | `handlers/config.ts:34-41` | reload 只 invalidate config/provider/agent，**未触 skill** |
| S5 | `handlers/config.ts:20-24` | 另一条路径 `PATCH /config` 会 `markInstanceForDisposal`（实例处置）→ 间接使 skill 缓存失效，但语义是**实例处置**，与「不中断会话的热加载」不同 |

⇒ 现状下「改 skill → 下一轮生效」**不成立**（除非走实例处置路径，其会话连续性代价未验证）。这是 FC6 的真实缺口。

## 三、U0 现状（是否已有 reload 直通）

| 检查 | 命令（只读） | 结果 |
|---|---|---|
| reload 直通 | `Select-String -Path modules/模块0_核适配层/*.py -Pattern "reload" -CaseSensitive` | **仅两处无关命中**：`u0_task_subagent_synthesizer.py:344 def reload_from_env()`（环境变量重读）、`test_u0_governance_submission.py:391`（测试名）。**无 `/config/reload` 调用** |
| config 路由族可达性 | `u0_kernel_adapter.py:616` | `get_default_model()` 已用 `_request_json("GET", "/config")` → 说明 config 路由族在 U0 侧已可达，缺的只是 reload 这一条 |
| 桥是否暴露 config 端点 | `Select-String -Path modules/模块0_核适配层/u0_http_bridge.py -Pattern "config"` | 命中均为 `configure*` / env 读取，**无 config 路由** |

**结论**：U0 无 reload 直通 → 需新增。已按最小改动新增 `reload_config()`（§3 实现记录见 §5）。

## 四、区段冲突核对（f28 WP2 / f36 lease）

| 对方 | 其写面（证据） | 与本轮改动的关系 | 判定 |
|---|---|---|---|
| **f28 WP2（桥层）** | `.trae/specs/f28-capability-fusion/tasks.md:44`：WP2 = 「桥层：核能力路由适配（U0）」，预期产物「`模块0` 桥端点 + 契约测试输出」，状态列 = **待启动**；`note.md:32` 记录其桥端点映射清单为现状载波 | 目标文件 = `u0_http_bridge.py`（桥端点）；本轮只改 `u0_kernel_adapter.py` + `__init__.py` | **不重叠**（且 f28 WP2 本轮未派发） |
| **f36 lease** | `.trae/specs/f36-kernel-independence/checklist.md:43-44`：lease 写面（D15 授权点）= lease 文件 + guard heartbeat + `start_dev` 端口解析；`A-10e` 针对 `start_dev.py` 的端口扫描 | 不涉及 `u0_kernel_adapter._request_json` / `reload_config` | **不重叠** |

**残余风险**：f28 WP2 启动后若改 `u0_http_bridge.py` 的路由注册表，与本轮新增的 adapter 函数无冲突，但**若它把 reload 也接进桥端点**，需按 §4 协同（跨支线通告）。本轮只做 adapter 层，不建桥端点——这是最小改动口径，桥端点留给 f28 WP2 或后续 WP。

## 五、本轮实现记录（最小改动）

| 文件 | 改动 | 区段 | 改前 SHA256 | 改后 SHA256 |
|---|---|---|---|---|
| `modules/模块0_核适配层/u0_kernel_adapter.py` | 新增 `reload_config()`（`POST /config/reload` 直通 + 清空默认 model 缓存） | 插入行 **630-654**（函数体）；原 628-629 空行后接原 630 注释，净 +27 行（1753 → 1780） | `7F078E9279059826C3B526BEA281BD8DD1F367BAB004D1D83B1D7C30F84B3154` | `831441E501977A6A52677CF256C81F476931919CEC976F217908A71FAC39858E` |
| `modules/模块0_核适配层/__init__.py` | import 列表 + `__all__` 各增一行 `reload_config`（对外暴露直通） | 插入行 **47**（import）与 **81**（`__all__`）；净 +2 行 | **未就地采集**（流程缺口，见下）→ 按「删去上述两行」反推 `f0ab66aab69688627e2230506d16064495b12d8f1ecee490190d7fe3319a1e61` | `831AFE645233DB3EA75480A1B984D85A1941739DA5EADE0FB03AB85BCDF2CA0E` |
| `modules/模块0_核适配层/test_u0_config_reload.py` | **新增**通道 A 测试（5 例，含红先证 RED 侧） | 全文 116 行 | 不存在 | `969DF80D543D27E1C9DA7BA9B43DC4A12F8FB12113EACCBD0004136B41C687E9` |

**流程缺口登记（诚实记录）**：`__init__.py` 的**改前 SHA256 未在编辑前就地采集**，违反本轮「改前记录文件 sha256」纪律。补偿：① 改动为**纯追加两行**（无删除、无改写）；② 按追加内容反推改前哈希（上表），可用同样方式复算；③ 该缺口不影响 u0_kernel_adapter.py 的基线与回滚。**回退方式**：删除插入的两行（`__init__.py`）与 630-654 行（`u0_kernel_adapter.py`）即回原态。

## 六、缺口与闸门包（需上级裁决，不由本轮自行改核）

**缺口（G-WP6-1）**：`config.reload` 不失效 skill 缓存 ⇒ FC6 的「改 skill → 下一轮生效」不可达。

| 选项 | 内容 | 代价 / 风险 | 授权面 |
|---|---|---|---|
| **A** | 改核：在 reload handler 追加 skill 失效（给 Skill.Service 加 `invalidate`，或 `InstanceState.invalidate(skill 的 discovered/state)`） | 小改动，但属 `opencode/` 源码；需回归 skill 列表 / tool 白名单 / 会话连续性 | **触核（V2 范围内需明确授权）** |
| **B** | 改核：reload 时 `markInstanceForDisposal`（复用 PATCH 语义） | 改动更小，但**实例处置**可能影响 in-flight 会话（与 FC6「不破坏会话连续性」冲突，需实测） | 触核 |
| **C** | 不改核：把「skill 热加载」降级为「重启/实例处置后生效」，FC6 只覆盖 AGENTS.md 面 | 零触核；但 FC6 文本明确写「改 AGENTS.md（**或 skill**）→ 下一轮生效」，需人类裁决是否收窄判据 | 判据变更（需裁决） |
| **D** | 不改核：U0 侧提供 `dispose+reload` 组合，由调用方显式选择「轻 reload（config/agent）」或「重 reload（含 skill，可能中断）」 | 零触核；但重路径的会话连续性未验证 | 无（U0 内），但语义需裁决 |

**本轮已做**：U0 最小直通（轻 reload 路径）+ 通道 A 单测；**未改核**。请上级在 A/B/C/D 中裁决（推荐 **A**：语义最贴近 FC6 且不动会话；B 次之）。

## 七、复算命令（只读，可重放）

```powershell
Select-String -Path "D:\eureka_agent\opencode\packages\opencode\src\server\routes\instance\httpapi\groups\config.ts" -Pattern "reload"
Select-String -Path "D:\eureka_agent\opencode\packages\opencode\src\server\routes\instance\httpapi\handlers\config.ts" -Pattern "invalidate|reload"
Select-String -Path "D:\eureka_agent\opencode\packages\opencode\src\config\config.ts" -Pattern "Config.reload"
Select-String -Path "D:\eureka_agent\opencode\packages\opencode\src\session\instruction.ts" -Pattern "readFileString|findUp"
Select-String -Path "D:\eureka_agent\opencode\packages\opencode\src\skill\index.ts" -Pattern "InstanceState.make|invalidate"
Select-String -Path "D:\eureka_agent\modules\模块0_核适配层\*.py" -Pattern "reload" -CaseSensitive
```

## 八、2026-11-02 复核：重 reload 无需改核（更正 §一/§六 结论）

> 触发：人类裁 D2=A（两档 reload，不改核）。性质：**只读源码复核**（`opencode/` 未改、未启、未触共享核/桥）。
> **原文保真**：§一 末行「是否必须改核才能达成『改 skill → 下一轮生效』= **是**（当前缺 skill 失效入口）→ 本轮不改核，返回闸门包」为 2026-11-01 结论；本节为其**复核更正**，不删除原文。

| # | 证据 | 位置 | 结论 |
|---|---|---|---|
| E1 | 实例处置端点 | `groups/instance.ts:62-71`（`POST /instance/dispose`，success = Boolean） | 核**既有**端点，无需新增源码 |
| E2 | handler | `handlers/instance.ts:24-27` → `markInstanceForDisposal(InstanceState.context)` | 处置当前目录实例 |
| E3 | 处置执行 | `lifecycle.ts:23-54`：pre-response 标记 + `disposeMiddleware` 在响应后运行 `store.dispose(ctx)` | 响应返回前完成处置（客户端可顺序观测） |
| E4 | dispose 语义 | `project/instance-store.ts:94-106,147-155`：`dispose` → `disposeContext`（runDisposers + emit `server.instance.disposed`）→ 删 cache entry | 下次 `load` 重建实例 |
| E5 | skill 缓存归属 | `skill/index.ts:259-287,301-315`：`discovered` / `state` 均为 `InstanceState.make` | 随实例处置失效；重建时重新 `discoverSkills` + `loadSkills` |
| E6 | 会话数据 | 会话记录在 DB（非 per-instance 内存） | 处置不删会话；但在途回合可能被中断（未实测） |

**更正结论**：

- 「改 skill → 新会话拿到新 skill 上下文」**无需改核**：U0 组合 `POST /config/reload` + `POST /instance/dispose` 即可；新会话（或处置后首次请求）触发实例重建与 skill 重发现。
- 原 §六 选项 **A/B（改核）不再需要**；选项 **D（U0 轻/重两档）** 被采纳为本轮实现；选项 **C（收窄判据）** 不采用。
- 代价边界：处置会拆掉该目录 per-instance 资源（含在途回合），故重档应只在**空闲窗口**调用；轻档保持 `POST /config/reload`（不处置实例）。
- **仍未验证**：真实核处置后的会话连续性、下一轮生效时点（属通道 B，`当前不可判定`）。
