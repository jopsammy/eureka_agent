# F21 R18 lane V4 报告：核 dist 停核窗替换 + 合并 live 验证（P0/P1/P2/J2 生效面）

> 执行 = 2026-10-12 03:0x–03:3x（本机）· 授权 = 人类已批全批（R18 收口批）· 涉共享核（4096）停核窗替换——本批即协同窗口
> 纪律：单跑 ≤5min（替换 11.8s / p1 76.6s / p2 38.4s / 仿真 ~2.6min）；无窗；只杀自建目标 PID（taskkill /PID 36412 /F，禁 /T、禁按名）；dev（23296 Electron / 36620 vite / 31120 start_dev）与桥（33800）全程未动；注入限自建 probe 会话（**总计 2 次** = p1 一次 + p2 一次，成本豁免）；证据锚点 = 本目录。

## 0. TL;DR

| 项 | 结果 |
|---|---|
| 人类活动门 | **IDLE**（10min 窗内 0 会话更新 / 0 消息 / 0 streaming；最近会话更新距今 ~66min）→ 继续 |
| 停核窗替换 | **成功**：in-place dist `B9847E38…` → `F0BEE019…`（exe + package.json 同步；替换前后 SHA 均核验）；回退快照齐备未动用 |
| 重启核 | **成功**：新 PID **31108**，同 env（含 `OPENCODE_EXPERIMENTAL_BACKGROUND_SUBAGENTS=true`），日志 `test_reports/kernel_manual_20261012.log`；`/api/health` 200@7.1s、`/session` 200、端口 owner=31108 |
| grep 全仓（a） | **PASS**：in-session **14.8s / 18 命中**（对照 191.8s/123.5s → **~13.0×/8.4×**；修前 in-session 42.5~72.7s） |
| 修前必错型（a2） | **PASS**：GBK bytes + 70KB 长行命中 ⇒ completed `Found 4 matches`（GBK 行 lossy 解码出 8×U+FFFD 实证；长行裁剪+`...`）；**不再报 `Invalid ripgrep match output`** |
| 显式路径语义（b） | **PASS**：显式 `test_reports` ⇒ completed，100 帽+标注，命中真实（不被 ignore 拦） |
| P1 抽查（c） | **PASS**：宽搜索（eureka，全仓 55,081 命中）⇒ `Found 100 matches (more matches available)` + `Results truncated` 标注 |
| J2 轻观察（d） | **登记留人类下次使用**（主进程侧修复 in-active：运行中 dev 主进程早于 J2 改动、不热更；见 §3.4） |
| 健康（e） | 桥 `/healthz` 200（`kernelChannel: up`，桥未重启）；核暖态首输出 **3.33s**（健康；冷启动首会话注册表预热 +37.9s 一次性，见 §5-4） |
| 红先证 | 两 phase 各 red_ok=true（反事实期望 + 假调用双红）；替换链 SHA 断言前置 |
| 未闭合 | legacy 面 P1 max-filesize 未接线（承 G）；J2 live 延后；c3 时间不确定度登记 |

## 1. 人类活动门（先查后动）

- **初查**（`out/gate_activity.json`，03:08:52）：近 10 分钟 `sessions_in_window=[]`、`messages_in_window=[]`、`streaming_candidates=[]`；最近会话更新距今 **3982s（~66min）**；DB mtime 龄 3982s ⇒ **IDLE**。
- **替换脚本内 fresh 复核**（03:10:5x，紧贴 kill 前）：`gate_fresh.active=false` ⇒ 继续（`out/replace_result.json.gate_fresh`）。
- 停核前快照：PID 36412 `opencode.exe serve --port 4096`，端口 owner 唯一 = [36412]，env 含 `OPENCODE_EXPERIMENTAL_BACKGROUND_SUBAGENTS=true`（`out/pre_kill_snapshot.json`）。

## 2. 停核窗替换（stop → replace → relaunch）

**证据** = `out/replace_result.json`（全链 11.8s）。程序 = `scripts/replace_kernel_dist.py`（P0 前置断言 → P1 停核 → P2 替换 → P3 重启 → P4 就绪；每步机判；失败路径 = dist_pre 快照 + package.json 快照回退重启）。

| 步 | 断言 / 动作 | 结果 |
|---|---|---|
| P0 | dist exe SHA = `B9847E38…`（= dist_pre 快照）；staging exe SHA = `F0BEE019…`；snap SHA 一致 | ✓ 全部 true |
| P1 | `taskkill /PID 36412 /F`（无 /T）；进程退出 + 4096 释放 | ✓ rc=0；port_free=true；owners_after=[] |
| P2 | staging → in-place（exe + package.json；含锁重试）；替换后 SHA 校验 | ✓ dist_sha_after=`F0BEE019…`；pkg SHA=`EE7F8756…`（= staging） |
| P2' | 替换后冒烟：in-place exe `--version` | ✓ rc=0；`0.0.0-dev-202610111842` |
| P3 | 同 env 拉起（`OPENCODE_EXPERIMENTAL_BACKGROUND_SUBAGENTS=true` + `OPENCODE=1` + `OPENCODE_CALLER=vscode` + `_EXTENSION_OPENCODE_PORT=42556`；无窗 detached；日志 `test_reports/kernel_manual_20261012.log`） | ✓ 新 PID **31108** |
| P4 | `/api/health` 200（7120ms）；`/session` 200（53ms）；端口 owner=[31108] | ✓ ready |

- **只杀 36412**：进程面复核（替换前）——全机 opencode.exe 仅 36412（dist，4096）与 8632（VSCode 扩展 npm 全局核，42556，**未触碰**）；36412 子树仅 conhost.exe。
- 桥 33800 在停核窗内暂断、随后自动重连：`/healthz.kernelChannel=up`（§3.5）。

## 3. 合并 live 验证（a–e）

### 3.1 (a) grep 全仓（P2+P1+P0 合并效果）——`out/probe_live_p1.json`

探针范式 = G/R17V1：自建 probe 会话（`ses_ed391a462ffe…`，标题 `R18 V4 probe live p1`）→ 核原生 `prompt_async` 注入 → DB 轮询机判。

| 调用 | 参数 | 结果 | 耗时 | 判读 |
|---|---|---|---|---|
| c1 修前慢例同型 | `pattern=艾泽拉斯`（全仓默认） | completed；`Found 18 matches`（资本论_读书笔记.md 17 + .trae/documents 1；**无** "more matches"、无错误） | **14,784ms** | 对 191.8s/123.5s 基线 → **13.0×/8.4×**；对修前 in-session（42.5~72.7s）→ 2.9~4.9×；同参直调 rg 7.1~21.1s（缓存差异） |
| c2 修前必错型 | `pattern=NEEDLE_`、`path=test_reports/f21/r18/g/fixtures`（构造：GBK 非 UTF-8 两文件 + 70KB 单行文件） | completed；`Found 4 matches`（gbk_note / gbk2 / long_line / normal 全返；GBK 行 **8×U+FFFD lossy 解码实证**；长行 2000 字符截断 + `...`） | 263ms | **不再报 `Invalid ripgrep match output` / `Ripgrep JSON record exceeded 65536 bytes`**（修前红 = G `isolated/old`：/find 500 + 会话 error，逐字同生产） |
| c4 宽搜索帽 | `pattern=eureka`（全仓；同参直调 55,081 命中/2,809 文件） | completed；`Found 100 matches (more matches available)` + `(Results truncated…)` | 998ms | P1 生效面（legacy 面 cap=100 + 上限标注，与 G 的 legacy 归因一致） |

- 全仓扫描面（同参直调核对）：47,177 files / 1.80GB（P2 后），对照 pre-P2 556,472 files / 24.37GB（P2 §3.1）。
- 输出细节（前 1400 字符 + 尾 300 字符全量摘录）→ `out/tool_outputs_excerpts.json`；c2 的 U+FFFD=8、c4/c3 帽标注均在原文。

### 3.2 (b) 显式路径语义——`out/probe_live_p2.json`

| 调用 | 参数 | 结果 | 耗时 |
|---|---|---|---|
| c3 | `pattern=艾泽拉斯`、`path=test_reports`（显式进被 ignore 域） | completed；`Found 100 matches (more matches available)` + `(Results truncated…)`；命中路径**全在 `D:\eureka_agent\test_reports\…` 下**（含本次 v4 脚本自身等） | **13,577ms** |

- 判读：显式目录不被根 `.gitignore` 拦（P2 合成矩阵 ①②③ + real-root 复核结论在本批 live 会话面再验证）。
- 器材预标定：早停模拟（收满 101 match 即杀 rg，`out/early_stop_emulation.json`）冷态 135.5s → 实际 13.6s（前序全量扫描暖化 + NTFS 缓存）——**时间不确定度登记**（见 §5-3）；判据锚在 completed + 帽标注 + 路径域，不锚时间。

### 3.3 (c) P1 抽查——见 3.1 的 c4

宽搜索默认 `limit=100` 帽 + `(more matches available)` / `Results truncated` 标注**出现在真实会话输出**（生产会话面 = legacy 工具，cap 本就 100；G 已更正 D2 对 v2 `MAX_SAFE_INTEGER` 的误归因）。v2 面 `DEFAULT_LIMIT=1000` 不在当前会话路径（G §5-2 未闭合，承）。

### 3.4 (d) J2 轻观察——**登记留人类下次使用**（决策 + 依据）

- 决策依据（不可低成本 / 不可判）：J2 修复**两半**——①渲染层 `subagentCallbacks.ts`（孤儿 finish 缓冲，HMR 或已生效但未验证）；②**主进程** `EurekaAgentService.ts mapSubagentFinish`（键透传）。**运行中 dev 主进程（23296，早于 J2 改动启动）不热更 ⇒ ② provably in-active**；此刻注一条含委派消息 = 在**半部署态**上观测，正/负结果都无法判 J2 闭合。
- 且本 lane 禁重启 dev（dev 不动）——J2 报告 §六-1 已将 live 复验判据（n4 场景 Δ≤500ms / `[R18 J3]` CDP 采集 / 超前窗对照）预定为收口批（例行重启后）执行。
- 登记：**留人类下次使用**（人类下次 dev 重启后按 J2 §六-1 判据复验；本 lane 不注入、不扰动人类 UI）。

### 3.5 (e) 健康

- **桥**：`GET :8770/healthz` 200；`kernelChannel: "up"`、`kernelBaseUrl: http://127.0.0.1:4096`；桥 PID 33800 未重启（uptime ~7.5M ms）（`probe_live_p1.json.bridge_healthz`）。
- **核基线（TTFT）**：口径 = user.created → 首输出 part（step-start/任何 part 落库时间）：
  - p2（暖）：**+3.33s**（后续 reasoning +4.0s）——健康；
  - p1（冷启动首会话）：+37.86s——**注册表/器械预热一次性成本**（probe 工具加载行即在 p1 期间出现于核日志；p2 同核 3.3s 对照组）；n3 历史口径（首 text part）0.5~0.7s、R17V1 5.3s 为背景参照。
- 终态：核 31108 存活（exe = in-place dist）；dev/桥 PID 全程不变；无自起残留进程（`out/final_state.json`）。
- 核日志快照（`out/kernel_manual_20261012_snapshot.log`）：listening + `[PROBE-LOG-GLOBAL/PROJ] tool module loaded pid=31108`；**无** "ripgrep skipped" 警告（GBK 记录走解码分支而非 skip 分支，符设计）。

## 4. 器械自检 + 红先证

**器械自检**（per phase，全过）：

| 项 | p1 | p2 |
|---|---|---|
| 注入发生性（user part 落库） | ✓ `prt_12c6e5c3d001…` | ✓ `prt_12c6fdeb6001…` |
| 调用命中（grep_calls ≥ 期望） | ✓ 3/3 | ✓ 1/1 |
| 会话落库（session_db_hits） | ✓ 1 | ✓ 1 |
| 端口 owner == 核 31108 | ✓ | ✓ |
| 核进程存活 / probe 加载含 pid=31108 | ✓ | ✓ |

**红先证（两跑制，同判据同数据）**：`out/probe_live_p{1,2}.json.redfirst` —— RED = 反事实期望（c1 期望 "Found 9999"、c2 期望 status=error、c4 期望无帽标注、c3 期望 error）→ 对应 check 全红；RED' = 假调用 `NEEDLE_R18V4_NOSUCH` 期望命中 → 红；RED 侧 `red_ok=true` 后方判 GREEN。**判据均非恒真**。

**替换链前置断言**：P0 任一 SHA/端口/命令行不符即中止（未触发；断言可红性由构造保证 + 事后 `exit=0` 全绿记录）。

## 5. 未闭合 / 登记（如实）

1. **legacy 面 P1（max-filesize 参数）未接线**：承 G §5-2（生产会话面 = legacy grep，本批 live 的 c4 帽=100 即其面）；v2 参数化就绪但不在当前会话路径。
2. **J2 live 未跑**：见 §3.4（主进程半部署 + 禁重启 dev）；判据移交人类下次使用。
3. **c3 时间不确定度**：冷态仿真 135.5s vs live 13.6s（缓存暖化）；c3 判据不锚时间；若后续复跑数值落在 135s 级亦不改变语义结论（completed + 域内命中 + 帽）。
4. **冷启动首会话 +37.9s 首输出延迟**（一次性注册表预热）——正常行为登记；后续核重启后首会话勿误判"核慢"。
5. 桥连接层口径：停核窗内桥短暂断链后自动重连（本批未测其行为细节，仅验终态 up）。
6. U2 坏行源仍未定位（承 G §5-4）；本批 c2 以同型构造闭环。

## 6. 证据清单 + 复跑

| 文件 | 内容 |
|---|---|
| `out/gate_activity.json` / `out/pre_kill_snapshot.json` | 活动门 + 停核前快照 |
| `out/replace_result.json` | 停核窗替换全链（preflight/stop/replace/smoke/boot/log 自检） |
| `out/probe_live_p1.json` / `out/probe_live_p2.json`（+ `_log.txt`） | 两 phase live 判据全量（tools/judge/redfirst/baseline/bridge） |
| `out/tool_outputs_excerpts.json` | 各 grep 输出原文摘录（含 U+FFFD/截断证据） |
| `out/early_stop_emulation.json` | 早停预标定（c1 21.1s / c3 135.5s / c4 0.18s） |
| `out/final_state.json` / `out/kernel_manual_20261012_snapshot.log` | 终态核查 + 核日志快照 |
| `scripts/` | gate_activity / replace_kernel_dist / emulate_early_stop / v4_probe_live / extract_outputs / db_peek / dump_timeline / final_state（全 Python subprocess 无窗、deadline） |

**复跑**：

```powershell
python test_reports/f21/r18/v4/scripts/gate_activity.py                    # 活动门
python test_reports/f21/r18/v4/scripts/v4_probe_live.py p1                 # c1+c2+c4
python test_reports/f21/r18/v4/scripts/v4_probe_live.py p2                 # c3
```

**回退（还原旧 dist，如需）**：用 `snapshots/dist_pre/opencode-windows-x64/bin/opencode.exe`（`B9847E38…`）+ `out/dist_pre_package.json` 覆盖 in-place（需停核窗）——本批未动用。

> **报告终**。
