# 核面 / 桥面 / 数据真相源取证

## 一、核（pid 29028 / 4096）

| 项 | 值 | 判定 |
|---|---|---|
| `/api/health` | `{"healthy":true}` | OK |
| `/global/health` | `{"healthy":true,"version":"0.0.0-dev-202611090044"}` | OK |
| `/agent` | 14 个：build, GN-004, GN-004/prompt, Geass, Geass/prompt, Homura, Homura/prompt, compaction, **eureka(all)**, explore, general, plan, summary, title | eureka 在册 |
| `/session` | 200，返回 100 条（分页上限），agent 分布 eureka 40 / general 35 / Homura 13 / GN-004 7 / Geass 5 | 非空 |
| `/config` | model `Cherry-deepseek/deepseek-flash`；agent 权限矩阵含 eureka/general/Geass/Homura/GN-004 | OK |
| `/provider` | `Cherry-deepseek` 含 `deepseek-v4-flash`、`deepseek-v4-pro` | agent 绑定模型在核侧有效 |
| 启动命令 | `opencode.exe serve --port 4096`（opencode 1.19.0 线，dist 版本 0.0.0-dev-202611090044） | 合法启动方式 |
| cwd / 配置 | cwd=`d:\eureka_agent`；`OPENCODE_CONFIG=d:\eureka_agent\.eureka\config\opencode.eureka.json` | 正确 |
| 活跃 DB | `~/.local/share/opencode/opencode-dev.db`（1236MB + WAL 4MB） | 与 API 返回一致 |

> 对比旧核期望：agent 清单（含 eureka）+ eureka config + provider 映射均在位；**核侧无异常**。

## 二、桥（pid 17960 / 8770）

| 项 | 值 | 判定 |
|---|---|---|
| `/healthz` | 200；`kernelChannel:"up"`；`kernelBaseUrl:"http://127.0.0.1:4096"`；`bridgeCounters` accepted 415 / rejected 0 / queueDepth 0 | OK |
| b7 | `state=running`，pid 40936，`integrity=ok`，`queueDepth=0`，`watermark.last_seq=11005`；`lagMs=695997`（≈11.6min，最近无新事件，非阻塞） | 可用（登记观察项） |
| `/api/session/status` | 200 `{"data":[]}`（当前确无运行中会话） | 正常空 |
| `/api/session/ses_e31069a8fffePcWJCmcnlaDHWk/message` | 200，返回 R11 probe 的 user 消息（model `Cherry-deepseek/deepseek-flash`） | 代理正常 |
| 路由表 | `/api/session`、`/prompt`、`/message`、`/interrupt`、`/api/event`(SSE)、permission/question reply、governance/*、blackbox/* | 完备 |
| 实例侧车 | dev-51 `bridge_instance.json` ready=true，kernelBaseUrl 指向 4096 | 一致 |

> **桥无路由/缓存/版本错配**；`b7 lagMs` 为“距上次事件”的时间差，队列深度 0，不构成前端阻塞。

## 三、数据真相源

| 源 | 计数 | 说明 |
|---|---|---|
| 核 DB `opencode-dev.db` | session 7663 / message 29347 / part 81527；eureka session 2536 | **活跃核 DB**（含 ses_e31069a8fffePcWJCmcnlaDHWk） |
| 核 API `/session` | 100（分页上限，非全量） | 与 DB 无矛盾：前 3 条 id 在 DB 中逐字命中 |
| 核 DB `opencode.db` | session 2691（general 1769 / GN-004 406 / build 345 / eureka 38） | **开发宿主自己的 DB**，不含最新 eureka 会话，**不是** eureka 核 DB |
| dev-51 `agents.db` sessions | 110（eureka 10 为本实例；7 行 agent_session_id=''） | 完好，非空 |
| dev-51 `agents.db` agents | 1（type=eureka，model=`Cherry-deepseek:deepseek-v4-flash`） | **updated_at 非法（唯一 1 行）** |

**DB/XDG/instance 目录错配：无。** dev-51 userData 与 runtime_ports_dev-51 一致，桥侧车 kernelBaseUrl 与核 listening 一致。

## 四、排除项

| 假设 | 结论 | 依据 |
|---|---|---|
| 核被清空 / 空 XDG | ❌ 排除 | 核 DB 7663 session、eureka 2536，API 非空 |
| 桥路由/缓存 bug | ❌ 排除 | healthz up、message 代理 200、queueDepth 0 |
| 代理清单缺失 | ❌ 排除 | `/agent` 14 项含 eureka |
| 前端渲染/筛选 bug（纯渲染） | ❌ 排除 | 数据源本身违反契约（响应体 updated_at 非 ISO），zod 在解析层即拒绝 |
| 会话真被清空 | ❌ 排除 | agents.db 110 行 + API total=10 + 核 DB 2536 |
| **数据 fixture 契约违反** | ✅ 成立 | `agents.updated_at` 唯一非法值，与 `_fix_model.py` 的 `datetime('now')` 逐字吻合 |
