# 写面声明（WRITE CLAIM）· 新核搜索能力修复

- 声明方：lelouch（特别权威支线，主线程）
- 声明时间：2026-11-29 19:48（本地）
- 任务：新核（prokaryon）搜索能力修复（核/桥/GUI/TUI 四层）+ 通道 A / MDLT 双通道验证

## 本支线将写入的路径（独占）

| 路径 | 用途 |
|---|---|
| `modules/模块i_EurekaProkaryon/session/builtin_tools.py` | 追加 grep/glob/list + 搜索类工具（add-only，不动既有 7 工具语义） |
| `modules/模块i_EurekaProkaryon/session/test_search_tools.py`（新建） | 通道 A 工具面测试 |
| `modules/模块i_EurekaProkaryon/session/prompts/eureka_system.md` | 追加"工具与搜索策略"段（不重写他线内容） |
| `modules/模块i_EurekaProkaryon/contracts/architecture_contract@1.json` | 修正 tool_whitelist / tool_loop_bound / default_model（s0601 后） |
| `modules/模块0_核适配层/u0_http_bridge.py` | 新增 `_DurableToolMapper`（工具事件映射） |
| `modules/模块0_核适配层/u0_kernel_adapter.py` | 历史投影补 tool `input` |
| `modules/模块0_核适配层/test_search_tool_frames.py`（新建） | 通道 A 桥侧映射测试 |
| `cherry-studio-v1.9/src/**`（逐文件，见任务单） | 工具名归一化 / 专用渲染器接线 / 搜索与文件设置页 |
| `modules/模块16_TUI终端面/src/**`（逐文件，见任务单） | 工具参数展示 / 图标 / 合并保真 |
| `public/schema/**` | **不直接写**：经 governance_submit(contract) + Geass(s0601) |
| `.trae/documents/**`、`test_reports/search_capability/**` | 变更档 / 诊断 / 证据 |

## 已确认的现状前提

- `modules/模块i_EurekaProkaryon/session/**` 最后写入时间 2026-11-29 01:01:07（"rules/skill 能力补齐"线已收尾，变更档状态"已完成"）。
- `dev-155` 的 f702 release e2e 已结束（无残留进程）。
- 本声明生效后，如另有线需写上述同一文件，请先在本文件追加冲突登记并等待本线确认。

## 失效条件

任务闭合或人类撤销时删除/归档本文件。
