# Final Live Verification — 17:24 新栈装载 + 真实入口提示词验收

> 节点召回（三项点名）：
> ① 翁法罗斯之环（M4-ringofamphoreus）：我是 final live verification **叶**（非父中层），节点=检测/独立核对，执行 §九反模式自检（不包揽、不自闭合）。
> ② 石心十人（TSL=cross-branch-coordination）：卡 4（以本域权威复核）+ 监听纪律；只读验证、不改代码。
> ③ lelouch（G0）：角色固定=**叶**（委派契约指定），按 `references/leaf.md` 执行本叶闭合 + 自建结论外置核对意识。
> 本节点产物=`test_reports/search_contract/final_live_20261208_174156/`（本报告 + adapter 证据）；证据落点同左。

- 运行时刻：2026-12-08 17:41:56（证据目录 ts）／adapter run 2026-12-08T09:42:12Z（UTC），17:41–17:42 本地。
- 唯一入口：`test_reports/_harness/test_entry_adapter.py`（case=final_activation），child driver=`final_live_driver.py`（父探头副本 + 最小补丁：turn-wait 心跳、墙 112/80s、确保 #/agents；**未改产品代码**）。
- 未启动第二套栈；未清场；默认栈在本轮后**保持运行**。

## A. 环境快照（主线程已核 + 本叶复核一致）

| 组件 | PID | 启动时间 | 端口 |
|---|---|---|---|
| kernel (Eureka Prokaryon) | 18656 | 2026-12-08 **17:24:57** | 23336 |
| bridge (U0) | 18140 | 17:25:09 | 8770 |
| vite (renderer dev) | 18308 | 17:25:12 | 5173 |
| CDP (electron) | 29944 | 17:25:18 | 9333 |

单栈校验：23336/8770/5173/9333 owner 仍分别为 18656/18140/18308/29944（无新增监听、无第二套）。

## B. 逐项判定

### 1. 代码加载（PASS）
- 后端 mtime：builtin_tools 16:25:01 / prompt_assembly 16:25:21 / search_manifest 16:33:56 / execution 16:34:18 / autoscaler 16:56:33 → **全部 < kernel 17:24:57**，新核已加载 ①③④ 代码。
- ② UI mtime：useAgents 17:05:07 / AgentPage 17:05:25 / SessionWorkspaceMeta 17:06:33 → **全部 < vite 17:25:12**。
- **关于「17:26 AgentContent 变更」**：`AgentContent.tsx` mtime = **2026-12-02 17:26:55（Dec 2，不是今天）**；今天无 AgentContent 变更。全 `pages/agents`+`hooks/agents` 目录**今日 17:25:12 之后无任何文件改动**（最新=测试文件 17:09:54）。→ **无需 reload，vite 已含全部最新 UI**。②报告「未改」属实。

### 2. ②A 默认 #/agents eureka/项目根（PASS）
- DOM：`location.hash=#/agents`；`[data-workspace-kind]` 存在(root=`d:\eureka_agent`)；`bodyHasEureka=true`；agentTexts 含「eureka选择模型 工作目录eureka_agent」。
- 会话创建（BRIDGE POST /api/session，agent=eureka，location.directory=`D:/eureka_agent`）status=200，session=`ses_xmcglsowgrxuweyyigrk4joc`；kernel `/session/{id}/state` → `metadata.workspace_root="D:/eureka_agent"`、agent=eureka、model=deepseek-flash。

### 3. ②B SessionWorkspaceMeta 显性工作目录/无 fallback（PASS）
- `kind="path"`（非 data-fallback）、`hasWarn=false`、`title/text` 显示「工作目录…eureka_agent」、root 归一化=`d:/eureka_agent`。无警示。

### 4. ①路由（PASS）
- 首工具 = **glob**（`pattern="**/*115*"`），非 bash。tool 序列：`glob → grep → glob(**/*会议*) → bash(python -c exists) → glob(**/*.marp) → read`。
- 说明：会话中确有一次 bash，但为**非递归存在性检查**（`python -c os.path.exists`，非 find/ls -R/dir /s），不触发递归墙判据；首工具仍是 glob。
- 结果携带结构化字段：`next_action=trust / continue`、`claim`、`coverage`、`state`（见 tool_results）。

### 5. ③预热（PASS）
- 首查 `**/*115*`：`source=manifest`、`scanned_files=0`、`elapsed_ms=520`、state=FOUND（count=69，含目标）。
- 次查 `**/*会议*`：`source=manifest`、`scanned_files=0`、`elapsed_ms=36`、stale=false、count=1（命中目标）。
- **无假 ABSENT**：唯一 ABSENT = `**/*.marp`（`path_complete=true` 完备证明，仓库无 .marp 扩展名，marp 形态就是该 `.md`）→ 合法负例。
- 单次首查耗时：首查 520ms、第二查 36ms（均远快于 walk 冷路径）。
- 残余观察（非缺陷）：首查 coverage `stale=true`（命中约 1h 前旧 generation `v2:3:1796719199`），随后后台重建 generation `v2:3:1796722937.69`（~1s 后）完成，第二查即 stale=false。即会话建时预热仍在建、首查非阻塞回退旧 manifest → 仍 FOUND/快。

### 6. ④autoscale（PASS，live adaptive 非 fixed）
- kernel `/healthz.pool`：`mode=adaptive`、min_shards=1 / max_shards=8、initial_n=7、high/low watermark 0.75/0.25、target_sessions_per_shard=16、`last_action=scale_down(idle_shrink) 7→1`、thrash_total=0、migrations_total=0。
- counters：`interrupts_total=0`、`migrations_total=0`、`scale_events_total=1`。
- 本会话全程：`has_user_interrupt=false`、`has_shard_drain=false`（SSE kernel+bridge 帧扫描；21 类事件）。
- 说明：④ 为默认栈**实装**（adaptive）而非 fixed；本轮轻载（1 会话 < 16/shard 目标）故未触发 scale-up，属预期。若需 scale-up 行为，应由隔离测试覆盖（本轮不启动第二套/不做压测）。

### 7. 总时长/RSS + 最终回答指向（PASS）
- 回合 `total_s=20.36`；adapter 整轮 `wall_actual_total=23.258s`（whole_wall=120s）。driver 进程 RSS 30→37MB；系统 avail 9557→9520MB（均达门）。
- 最终回答明确指向 `彗星计划第115次会议(marp验证).md`，位置 `D:\eureka_agent\…`（与 AGENTS.md/current-note.md 同级），并给出 8373 字节 / 233 行 / UTF-8 / marp 头 / 含「圆桌时间」「终抵群星」。→ 目标文件真实存在（size=8373 bytes，splitlines=233，含 "115" 与 "圆桌时间"）。

### 8. 证据落点 + 停止方式
- 本目录：`test_reports/search_contract/final_live_20261208_174156/`
  - `REPORT.md`（本文件）
  - `final_live_driver.py`（adapter child driver，复制自父探头+最小补丁）
  - `adapter/summary.json`、`adapter/final_activation/{case_result.json,judge.json,cmd.json,preflight.json,phases.jsonl,progress.txt,stdout.log,stderr.log,...}`
- 默认栈**保持运行**（未停）。停止方式（择一，需人类/上层授权，叶不执行）：`python start_dev.py --stop`（见 STARTUP.md）或对 PID 18656/18140/18308/29944 按其自身 PID 树精确清理（禁按名/禁树杀他人）。

### 9. 纪律符合
- 未改代码、未写未授权文件（仅写本证据目录 test_reports/）、未启动第二套、未清场他人实例。资源充足（avail≥6GB、RSS≪1GB）。无异常停手场景。

## C. 结论（本叶不自闭合）

- adapter 判定：`status=PASS`，counts `{PASS:1}`，7/7 子项 PASS。
- 逐项：代码加载 PASS / ②A PASS / ②B PASS / ①路由 PASS / ③预热 PASS / ④autoscale PASS(live adaptive) / 时长·RSS·最终答案 PASS / 证据·停止方式已交代 / 纪律符合。
- 残余（供上层裁量，非本轮失败）：① 首查 manifest 命中旧 generation（stale=true）约 1s 后收敛——非阻塞回退，功能正确；② ④ 仅观测到 idle_shrink(7→1)，scale-up 未触发（轻载预期，未做压测以免第二套/资源风险）。
- **本叶只交付上述判定与证据，不自宣闭合**；闭合/接受归主张者与人类裁决（G2 由主线程 closeout）。
