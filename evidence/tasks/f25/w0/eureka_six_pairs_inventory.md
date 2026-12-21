# `.eureka/` 六对标物盘点（W0-PLAN 只读证据）

> 日期：2026-11-01 · 方式：只读目录枚举（未写 `.eureka/**`）
> 用途：为 f25 A 批写面隔离 + f29 init 骨架 + V4「目录约定」提供事实基线。
> 状态三值：**未闭合**（待 V4 冻结为锚点）。

## 一、六对标物落位现状

| # | 对标物 | 目录 | 存在 | 实体件数 | 证据 |
|---|---|---|---|---|---|
| 1 | rules | `.eureka/rules/` | 是 | 9（`rules-0..8.md`） | 目录枚举 |
| 2 | skills | `.eureka/skills/` | 是 | 16 | 目录枚举（G1,G2,M1,M2,M3,M4,S0,S1×2,S2,S3,S5,S7×2,X1,X2） |
| 3 | agents | `.eureka/agents/` | 是 | 3（Geass/GN-004/Homura `prompt.md`） | 目录枚举 |
| 4 | specs | `.eureka/specs/` | **否** | 0 | 目录枚举无此项 |
| 5 | config | `.eureka/config/` | **否** | 0 | 目录枚举无此项 |
| 6 | documents | `.eureka/documents/` | **否** | 0 | 目录枚举无此项 |

**结论**：3/6 已落（f23 交付），3/6 待 f25 / f29 建立。**`documents/` 无 owner（开放项）**。

## 二、非对标物共享面（只读避让）

| 路径 | 现状 | owner | 本批约束 |
|---|---|---|---|
| `.eureka/.anchors/**` | `.anchor-drafts/` `craft/` `documents/` `specs/` `state/` + README | **F37** | 禁止写 |
| `.eureka/archive/skills/**` | 3 个归档 skill | 归档 | 禁止写 |
| `.eureka/sessions.index.jsonl` | 1039 行；行含 `id/agent_id/agent_type/name/accessible_paths/model/source/parent_session_id/created_at/updated_at/workspace_key`；`name` 多为「未命名」 | **f14 会话登记层（单写者）** | f29 E9 禁止直接改写；走 append-only `config/naming.jsonl` + 登记层回填 |
| `.eureka/README.md` (3153B) / `HISTORY.md` (19232B) | 文档面 | — | 只读 |

## 三、写者分配（W1 起）

| 对标物 | 写者 | 写面粒度 | 隔离方式 |
|---|---|---|---|
| rules | f25 H1 | **仅** `rules-1.md` 追加 | 单文件单写者；其余 8 件只读 |
| skills | f25 P1/P2（K1 目录）、f25 T1（T1 目录）、f29 WP3（E4 目录） | 每 skill 一目录 | 目录级互斥；禁跨目录；禁与既有 16 件同名 |
| agents | f25 T2（B 波，非本批） | `GN-004/prompt.md` **或** `.trae/documents/AC核文件/words.md` | **双落点未决**（见风险） |
| specs | f25 P3（`_template/`）、规划态运行时（`<task>/`） | 目录级 | 模板与任务目录分离 |
| config | f29 WP1/2/4/5/7/9 | 文件名级 | 禁整文件覆盖；init 只建 `.gitkeep` |
| documents | 待定（建议 f29 WP1 只建目录 + `.gitkeep`） | 目录级 | 内容归属待 V4 |

## 四、给 V4 的冻结建议

1. 六对标物路径固定为 `.eureka/{rules,skills,agents,specs,config,documents}/`。
2. 「齐」的判定 = **目录存在 + 至少一个 `.gitkeep` 或实体文件**，不要求内容非空。
3. `.eureka/documents/` 的 owner 必须指定；未指定则仅建空目录。
4. 非对标物共享面（`.anchors` / `archive` / `sessions.index.jsonl`）显式声明「不在六对标物内，禁止 f25/f29 写入」。
