# F21 R16 n3 — live 工具电池实测报告（输入→响应全链基线）

> **lane**：R16 n3（live 工具电池实测）｜**时间**：2026-10-11 20:32:18 ~ 20:38:36（电池+补轮）｜**会话**：`ses_ed50cb3e9ffe1UMJpFsVtlxZ62`（title = `R16 工具电池 probe`，agent = eureka）
> **通道**：创建 = 核原生 `POST :4096/session`（带 title）；注入 = 桥 8770 `POST /api/session/:sid/prompt`（产品通道，prompt_async 异步 + 自行轮询完成）；测量 = 核 DB `part.state.time.start/end` + 墙钟。
> **纪律**：单轮 ≤240s（实测单轮 6~12s，总电池 57s）；脚本总 deadline 780s；纯 Python 无子进程（无窗）；**未重启 dev/核/桥、未杀任何进程、未改产品代码**；注入仅在自建 probe 会话（+其子会话）内。

---

## 0. 摘要

- **7 轮注入 + 1 治理回执轮全部完成**（含 R5/R6/R7 补轮）；30 个工具调用样本，覆盖 **17 个工具名**（read/grep/glob/bash/write/edit/todowrite/skill/task/governance_query/governance_submit/webfetch + 4 探针工具）。
- 全部工具调用链路通畅：read/grep/glob/bash/write/edit 全部命中 n2 全库基线量级；治理 submit 走免裁决通路成功落痕（零打扰人类）。
- **异常 3 项**：① R1 read#1 路径转义折损（模型侧，非确定性，R5 复现对照未再犯）；② 4 个探针工具（probe_log/probe_log_proj/proj_tool_probe/test_tool_probe）**100% 恒错** `u.split`（与 n2 全库 err=2/2/2/2 吻合）；③ R5 整轮微慢（read 589/453ms），R6 对照否证冷热假说，保留待观察。
- **额外实证 2 项**：① governance_submit (skip) 完成后 **23ms** 即向 originator 注入「治理回传」消息并触发 agent 响应回合（回执链活体证据）；② probe 会话在核创建后 **~0.3s** 被 cherry **核镜像登记**（`configuration={"kind":"kernel-mirror","mirror":true}`，D1 裁决 C 机制在跑）。

---

## 1. 器械自检与红先证

| 项 | 证据 | 结果 |
|---|---|---|
| **红先证**（判据能红） | 假会话 `ses_DOESNOTEXIST_R16N3`：DB 命中 0；`wait_turn` 轮询 12s → `done=False` | ✅ 判据非恒真 |
| **注入发生性** | 会话创建后 DB 可见延迟 = **1ms**（hits=1）；会话最终 **parts=96 / msgs=28 / tools=30 / 子会话=1** | ✅ 注入确实发生 |
| **完成判据** | 末 assistant message `finish='stop'`（≠`tool-calls`/None）+ `time.completed` 非空 + 连续 2 采样（2s 周期）稳定 | 全 7 轮 done=True |
| **子代理发生性** | 子会话 `ses_ed50c4a2ffferBiGBNSWiJF1Tg`（agent=general）出现且回复 `R16-n3-sub-ok` | ✅ |

> 轮询完成判定带来最多 ~2-4s 的尾滞后（wall_e2e 含此偏差；`turn_db`/`turn_n2` 为 DB 真值，建议以后者为准）。

## 2. 逐工具实测表（dur = `state.time.end - start`，ms）

| 轮 | 工具 | 状态 | dur | 输入摘要（关键参数） |
|---|---|---|---|---|
| R1 | read | **error** | 9 | `…\r16\n1\1_scan.py`（转义折损路径，见 §5.1） |
| R1 | read | ok | 35 | `current-note.md`（54KB） |
| R1 | read | ok | 18 | `AGENTS.md`（91KB） |
| R5 | read | ok | 589 | `n1_scan.py` 正斜杠写法（8KB）**异常** |
| R5 | read | ok | 453 | `n1_scan.py` 反斜杠写法（8KB）**异常** |
| R6 | read | ok | 31 | `n1_scan.py` 热重读 |
| R6 | read | ok | 21 | `deeper.py` 冷文件首读 |
| R1 | grep | ok | 80 | `DEADLINE` @ r16（*.py），命中 19 |
| R1 | grep | ok | 278 | `governance_submit` @ modules（*.py），命中 32 |
| R1 | grep | ok | 141 | `R16` @ f21（*.md），命中 0 |
| R5 | grep | ok | 227 | `DEADLINE` @ n3（*.py），命中 5 |
| R1 | glob | ok | 67 | `**/*.md` @ r16，0 命中 |
| R1 | glob | ok | 71 | `n3_*.py` @ n3，3 命中 |
| R1 | glob | ok | 61 | `*.py` @ n2，10 命中 |
| R5 | glob | ok | 296 | `*.py` @ n1，4 命中 |
| R2 | bash | ok | 10 | `echo R16-N3-BASH-1`（输出正确） |
| R2 | bash | ok | 3 | `dir /b …`（工具正常；PS 语法失败，输出报错——命令内容问题） |
| R2 | write | ok | 14 | `n3\tmp\probe_write.txt` |
| R2 | edit | ok | 5 | `probe_write.txt` 替换成功 |
| R2 | todowrite | ok | 3 | 1 项清单 |
| R3 | skill | ok | 64 | `popper-sword`（Loaded skill） |
| R3 | task | ok | 794 | general 子代理 → `R16-n3-sub-ok` |
| R4 | governance_query | ok | 52 | 不存在 id → `status=unknown`（预期） |
| R4 | governance_submit | ok | 652 | advisory + skip → `execution_succeeded` / allow |
| R7 | webfetch | ok | 56 | 本地 `127.0.0.1:8770/healthz`（JSON 返回完整） |
| R7 | webfetch | ok | 621 | `https://example.com`（外网成功，转 markdown） |
| R7 | probe_log | **error** | 3 | 无参调用 → `undefined is not an object (evaluating 'u.split')` |
| R7 | probe_log_proj | **error** | 2 | 同上 |
| R7 | proj_tool_probe | **error** | 2 | 同上 |
| R7 | test_tool_probe | **error** | 3 | 同上 |

**成功样本统计**：read n=6〔18,21,31,35,453,589〕中位 ~33｜grep n=4〔80,141,227,278〕中位 184｜glob n=4〔61,67,71,296〕中位 69｜bash〔10,3〕｜write 14｜edit 5｜todowrite 3｜skill 64｜task 794｜governance_query 52｜governance_submit 652｜webfetch〔56,621〕。

## 3. 轮级端到端与核基线

| 轮 | 工具数 | POST 返回 | TTFT_post¹ | TTFT_n2² | turn_db³ | turn_n2⁴ | wall（含轮询滞后） |
|---|---|---|---|---|---|---|---|
| R1 | 9 | 261ms | 671ms | 4923ms | 6198ms | 6007ms | 8011ms |
| R2 | 5 | 239ms | 697ms | 8587ms | 9192ms | 9015ms | 12015ms |
| R3 | 2 | 169ms | 590ms | 5667ms | 6085ms | 5995ms | 8011ms |
| R4 | 2 | 202ms | 489ms | 4374ms | 6419ms | 4689ms | 10015ms |
| *回执* | 0 | — | — | 2482ms | — | 2788ms | — |
| R5 | 4 | 342ms | 984ms | 4149ms | 4660ms | 4452ms | 8101ms |
| R6 | 2 | 225ms | 559ms | 2440ms | 2756ms | 2635ms | 6022ms |
| R7 | 6 | 195ms | 690ms | 3510ms | 4372ms | 4250ms | 8015ms |

- ¹ TTFT_post = prompt POST → 首个 assistant part 落库；² TTFT_n2 = user.tc → 该轮 assistant 段首个 **text** part.start（**n2 定义**）；³ turn_db = POST → 末 assistant `completed`；⁴ turn_n2 = user.tc → `completed`（**n2 定义**）。
- **session 创建耗时** = **68ms**（核原生 POST /session；DB 可见 +1ms）。
- **prompt POST 桥处理** = 169~342ms（ee prompt_async 异步 204）。
- user 消息落库延迟（POST→user message.tc）：R1=191ms / R2=177 / R3=90 / R4=111 / R5=208 / R6=121 / R7=122ms（量级 90~210ms）。
- **n3 基线中位**：TTFT_n2 中位 ~4.26s；turn_n2 中位 ~4.57s（注：本电池轮多为「批量工具轮」，首 text 常出现在工具执行后的汇总，TTFT 被工具批次主导——与 n2 全库普通对话轮不可直接均值对比）。

## 4. 与 n2（DB 普查）对照

| 工具 | n3 实测（本次） | n2 全库 p50 / p95 | 判读 |
|---|---|---|---|
| read | 〔18,21,31,35,453,589〕 | 19.0 / 341.9 | ✅ 同量级；453/589 落 p95~p99 区（慢尾全库固有） |
| grep | 〔80,141,227,278〕 | 989.0 / 42096.6 | n3 偏快（搜索范围小、命中少；全库含大范围/大输出） |
| glob | 〔61,67,71,296〕 | 603.0 / 3302.0 | n3 偏快（目录小；全库含大仓扫描） |
| bash | 〔3,10〕 | 21.0 / 24381.7 | ✅ 量级一致（全库慢尾=长命令） |
| write | 14 | 14.0 / 42.0 | ✅ 精确一致 |
| edit | 5 | 5.0 / 16.0 | ✅ 精确一致 |
| todowrite | 3 | 3.0 / 5.0 | ✅ 精确一致 |
| governance_query | 52 | 48.0 / 4109.9 | ✅ 一致 |
| governance_submit | 652 | 366.5 / 242339.6 | 略慢（n2 p95 含 wait=true 挂起；n3 n=1 免裁决通路） |
| skill | 64 | 83.0 / 108.2 | ✅ 一致 |
| task | 794 | 968.5 / 42899.3 | ✅ 量级一致（子代理轻任务） |
| webfetch | 〔56,621〕 | 1561.0 / 5823.6 | n3 偏快（目标轻：本地 JSON + example.com） |
| 探针 ×4 | 2~3（全 err） | 全 err（n=2） | ✅ 与全库一致（恒错，见 §5.2） |
| TTFT | 中位 ~4.26s（电池特有混杂） | 1474ms（n=1937） | 口径同（user.tc→首 text.start）；n3 受工具批次主导 |
| turn | 中位 ~4.57s | 5881ms（n=3881） | ✅ 同量级 |

> 口径声明：n3 与 n2 的 `dur = state.time.end - start` 完全同定义；TTFT/turn 按 n2 脚本（`aggregate.py` §G）同定义复算（`out/align_n2.json`）。

## 5. 异常与归因

### 5.1 read#1 转义折损（R1，error 9ms）
- 提示词字面路径 `…\r16\n1\n1_scan.py`；agent 生成 tool call 时将 `\n1_scan.py` 的 `\n` 当作转义折损为 `\1_scan.py`（错误回显含 did-you-mean 正确路径）。
- **R5 复现对照**：同一写法第二次 → **成功**（453ms）；正斜杠写法亦成功（589ms）。⇒ **模型侧非确定性转义处理**，非工具缺陷；**注入设计教训：提示词给 Windows 字面路径含 `\n` 序列（如 `\n1`）时应改用正斜杠**。

### 5.2 4 探针工具 100% 恒错（§2 表）
- `probe_log` / `probe_log_proj` / `proj_tool_probe` / `test_tool_probe` 无参调用全部立即返回 `undefined is not an object (evaluating 'u.split')`（2~3ms）。
- n2 全库同工具 err=2/2/2/2（全样本仅 2 条）⇒ **从注册起从未成功执行过**。建议主控排查工具注册实现（疑似参数为 `undefined` 时对字符串操作崩溃）；它们属注册探测工具，产品链路无使用。

### 5.3 R5 整轮微慢（read 589/453ms、glob 296ms）
- **否证**：R6 热重读 31ms + 冷文件首读 21ms ⇒ 非冷热/非大小（8KB）。R5 与 R4 回执链相邻（相隔 ~2.7min），成因未定。
- 分布判读：落在 n2 read p95(342)/p99(1385) 区间内 ⇒ 属全库已有的慢尾现象，非本会话特有。**保留待观察**（如复现可查当时 IO/扫描/并发扰动）。

## 6. 治理 / skill / task 专项实测

| 项 | 实测 | 证据 |
|---|---|---|
| **skill** | `popper-sword` 加载 64ms（skill 内容完整注入） | title=`Loaded skill: popper-sword` |
| **task** | general 子代理 794ms；子会话实体存在、回复 `R16-n3-sub-ok` | 子会话 id `ses_ed50c4a2ffferBiGBNSWiJF1Tg` |
| **governance_query** | 52ms；不存在 id → `status=unknown, ok=false`（只读、无副作用） | part `prt_12af3d2d5001…` |
| **governance_submit** | 652ms；advisory+skip**悬空**（不 bind）→ `status=execution_succeeded`、`decision=allow`、`"免裁决通路（skip_human_review=true）：经 madoka 自动批准，未打扰人类"`；**已落痕**（submission_id=`R16-N3-ADVISORY-1011`，content_hash=`e7599fb7…`） | 主线程 `governance_query` 复核终态一致 |
| **回执链**（额外） | submit 工具 end → **23ms** 后 originator 会话收到「[治理回传] advisory 裁决已留痕收口…」user 消息；agent 响应回合 TTFT 2482ms / turn 2788ms | turn5（`align_n2.json`） |
| **cherry 镜像登记**（额外） | 会话创建（20:32:30.293Z）后 **~0.3s** 即被登记：`configuration={"kind":"kernel-mirror","mirror":true}`，source=user；**子会话同步登记**（source=delegation、`kind=delegation-child`、parentKernelId=probe） | `agents.db.sessions`（name=`R16 工具电池 probe` + 子会话） |

- **未测项（显式登记）**：① `question`（人机信号工具——调用会向人类发问并挂起，触碰「不打扰人类」红线，**主动不测**）；② `websearch`（agent 实测报告「本环境无 websearch 工具」，n2 全库 0 样本一致——工具不存在）。

## 7. 证据路径

- 探针脚本：`n3_battery.py`（主电池）· `n3_r5.py` / `n3_r6.py` / `n3_r7.py`（补轮）· `n3_align_n2.py`（n2 口径复算）· `n3_aggregate.py`（聚合）· `n3_schema_probe.py` / `n3_finish_probe.py` / `n3_detail*.py` / `n3_final_check.py` / `n3_cherry_row.py`
- 原始数据：`out/summary.json`（红先证/创建/自检/四轮）· `out/round_R1..R7.json` · `out/align_n2.json`（8 turn 双口径）· `out/battery_log.txt`
- 核 DB：`~/.local/share/opencode/opencode-dev.db`（part `state.time` / message `time.completed`，probe 会话 `ses_ed50cb3e9ffe1UMJpFsVtlxZ62`）
- 探针产物：`tmp/probe_write.txt`（write+edit 目标）
- 对照源：n2 `out/summary.json`（全库统计）+ `aggregate.py`（口径定义）

> **收尾声明**：本 lane 无自起进程（纯 Python 探针，无 spawn），无残留需清理；probe 会话与其子会话保留为证据（已归因：测试装置会话，`R16 工具电池 probe`）。
