# F21 R8 收尾批 F2 证据目录 —— InstanceBadge 空态/特殊态可达修复

- 变更文档：`.trae/documents/20261007_模块8_徽标空态可达修复.md`（issue_id = 模块8-20261007-R8F2）
- 发端：R8 演示批 `test_reports/f21/r8/demo/demo_report.md` §2.3 / §六.3（fresh 实例 agents=[] → 空态无徽标；待人类裁决项 ⇒ 收尾批 F2）
- 纪律：popper-sword-coding（红先证 / 判别格 / 数据反事实 / 器械自检）；本批零 dev 重启 / 零 spawn

## 文件清单

| 文件 | 内容 |
|---|---|
| `run_vitest.py` | browser 项目 vitest 运行器（python subprocess → node.exe；cwd=cherry realpath） |
| `run_typecheck.py` / `run_eslint.py` / `run_biome_format.py` | typecheck:web / eslint / biome format 运行器（python subprocess → pnpm.cmd） |
| `hashes_presnap.txt` | 改前 SHA256（AgentPage.tsx / vitest.config.ts / InstanceBadge.tsx） |
| `red_ui.txt` | **RED（实现前）**：5 failed / 1 passed（4 分支徽标缺席 + 数据反事实观测动作未发生；判别格通过） |
| `screenshots_red/` | RED 失败现场截图 ×5（vitest browser failure screenshots，已从源码树移入本目录） |
| `green_ui.txt` | **GREEN**：6/6 passed |
| `green_ui_postfmt.txt` | biome format 后复跑：6/6 passed |
| `regression_instancebadge.txt` | R8-3 既有套件回归：8/8 passed |
| `regression_browser_full.txt` | browser 全量回归：47 文件（4 failed / 43 passed）/ 321 测试（5 failed / 316 passed） |
| `attribution.txt` | 零新增红归因对照（R8-3 → F1 → F2 数字链 + 同名 5 红 + 导入图不相交 + CRLF 归一 hash 反证） |
| `typecheck_web.txt` | `pnpm run typecheck:web` = exit 0 |
| `eslint_files.txt` | 本批 3 文件 eslint（无 --fix）= exit 0 |
| `biome_format.txt` | biome format 结果（Fixed 1 file = vitest.config.ts CRLF→LF 归一） |
| `hashes_post.txt` | 终态 SHA256（含新测试文件） |
| `_inspect_cfg.py` | vitest.config.ts CRLF 归一的反证脚本（移除本批插入块 + CRLF 转换 = R8-3 快照 hash 命中） |

## 复算命令

```powershell
cd D:\eureka_agent\test_reports\f21\r8\impl\f2
python run_vitest.py green_ui.txt src/renderer/src/pages/agents/__tests__/AgentPage.f21r8f2.test.tsx
python run_vitest.py regression_instancebadge.txt src/renderer/src/pages/agents/components/__tests__/InstanceBadge.f21r8.test.tsx
python run_vitest.py regression_browser_full.txt
python run_typecheck.py typecheck_web.txt typecheck:web
python run_eslint.py eslint_files.txt src/renderer/src/pages/agents/AgentPage.tsx src/renderer/src/pages/agents/__tests__/AgentPage.f21r8f2.test.tsx vitest.config.ts
```
