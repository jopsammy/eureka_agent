# Subagent 调度台账（本轮：分框架独立分析）

> 依据 `rules-7`（subagent 调度与续接）回填。**actual_agent_id = task 工具返回的 task_id**（主线程识别并逐字抄录）。
> 任务发起：2026-10-10。每框架一个独立 `general` subagent，各自写入本框架文件夹内的报告。
> **并发说明**：因开工时空闲内存仅 6450 MB，按 `AGENTS.md §4.16`（subagent 并发 ≤2 / spawn 前资源门）分 **4 波** 委派。

| # | 框架 | description | subagent_type | actual_agent_id (task_id) | source | purpose | 第二落点（报告） | status |
|---|---|---|---|---|---|---|---|---|
| 1 | OpenSpec | Analyze OpenSpec suite | general | `ses_ede1dbcbbffe9sFAJVZc39c1dz` | task 工具返回 task_id | 分析 OpenSpec 套件运作原理与承载体 | `frameworks/openspec/框架分析报告.md` | 已完成 |
| 2 | Spec Kit | Analyze Spec Kit suite | general | `ses_ede1dada3ffepDc0LKXu0pQa3F` | task 工具返回 task_id | 分析 Spec Kit 套件与阶段门思想 | `frameworks/spec-kit/框架分析报告.md` | 已完成 |
| 3 | BMAD-METHOD | Analyze BMAD method suite | general | `ses_ede1c3a7bffeD7MELn6msEdswq` | task 工具返回 task_id | 分析 BMAD 多角色/自适应深度体系 | `frameworks/bmad-method/框架分析报告.md` | 已完成 |
| 4 | agent-os | Analyze agent-os suite | general | `ses_ede1c2dd4ffe4WoAfQn2jqR1vf` | task 工具返回 task_id | 分析 agent-os 规范抽取/注入体系 | `frameworks/agent-os/框架分析报告.md` | 已完成 |
| 5 | BDD 框架群 | Analyze BDD frameworks | general | `ses_ede1affd1ffeojF5ooJIbNKRC5` | task 工具返回 task_id | 分析 Gherkin + 4 runner 的可执行规格 | `frameworks/bdd/框架分析报告.md` | 已完成 |
| 6 | EARS | Analyze EARS methodology + tools | general | `ses_ede1ae8f3ffejv9NqyDPxaJGxI` | task 工具返回 task_id | 分析方法论与工具化（五模式） | `frameworks/ears/框架分析报告.md` | 已完成 |
| 7 | Kiro | Analyze Kiro specs architecture | general | `ses_ede1959b2ffeDGgXcpoSaCgwoA` | task 工具返回 task_id | 基于官方文档分析 Kiro 六层体系 | `frameworks/kiro/框架分析报告.md` | 已完成 |

## 波次记录（资源门）

| 波 | 委派对象 | 开工时空闲内存 | 依据 |
|---|---|---|---|
| 波 1 | OpenSpec / Spec Kit | 6450 MB（≥6144 硬门） | §4.16 并发 ≤2 |
| 波 2 | BMAD / agent-os | 16835 MB（波 1 结束后回升） | §4.16 并发 ≤2 |
| 波 3 | BDD / EARS | — | §4.16 并发 ≤2 |
| 波 4 | Kiro | — | §4.16 并发 ≤2 |

## 失败/降级登记

无。7 个 subagent 均按预期完成并落盘报告（19–33 KB/份）。

## 续接入口

本批为"一次性分析产出"，**无续接需求**（status 均为"已完成/仅记录不续接"）。若需追问某框架，可用对应 `actual_agent_id` 作为 `task_id` 参数 resume 该子会话。
