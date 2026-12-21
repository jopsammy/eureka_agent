# F21 R16 批 · lane n2 调查报告：全工具耗时基线挖掘（核 DB）+ agent 能力清单普查

> 调查时点：2026-10-11 晚间（DB 快照口径）；调查者：n2 lane（只读调查，未改产品代码/配置）
> 人类诉求（语义保真）：「本次测试中 grep、glob、read 三个工具总耗时非常长，不符合直观感受。全面检查所有的工具……agent 能用到的啥能力都列个表……获得工具从输入到响应的基线，以及核的基线」
> 本报告 = 数据面普查结果：**工具耗时基线表** + **能力清单表** + 机制归因（含 rg 复现实验）。

---

## 0. 执行摘要（TL;DR）

| 问题 | 判定 | 关键数字 |
|---|---|---|
| grep 慢？ | **属实（异常级）** | 全库 n=214，p50=989ms，**p95=42.10s**，p99=1.58m，max=2.06m；今天实测 40~73s/次（全仓） |
| glob 慢？ | **部分属实** | n=361，p50=603ms，p95=3.30s，max=58.92s；`**/...` 全树模式 3~59s |
| read 慢？ | **数据面不成立** | n=1026，**p50=19ms，p95=342ms，p99=1.39s**，max=5.19s（仅 1 条 >1s 且是 29KB 大文件）；今天 p50=26ms / max=176ms |
| 慢的机制 | **全仓扫描**（非 node_modules、非中文 pattern、非输出量） | 核 grep 无 path 时搜 cwd=`D:\eureka_agent` 全树：**rg 实测 555,643 文件 / 23.6GB 内容 / 123.5s**；排除 4 大自建数据目录后 **18.5s**；中文 pattern 仅占慢例 13/35 |
| 人类测试现场 | 19:58 / 20:03 / 20:15 三个"耗时观察"会话 | grep「艾泽拉斯」46.8s / 55.8s；「资本论」52.1s / 72.7s；「艾泽拉斯\|资本论」42.5s；glob 3.63s；read 18~70ms |
| 能力清单规模 | **18 种工具实测** + 6 类 agent + 29 个 skill + 无 MCP | 核内建 12+ 种中 websearch / apply_patch **从未被用过（0 次）** |
| 核基线 | TTFT p50 ≈ 1.5s；turn p50 ≈ 6s | TTFT n=1937 p50=1.47s / p95=16.57s；turn n=3881 p50=5.88s / p95=1.16m |

**一句话结论**：人类"三个工具总耗时非常长"的感受**主要来自 grep（全仓扫描型调用）与部分 glob**；read 本身很快，"read 慢"在数据面不成立（疑似 UI 显示口径或口误，见未闭合项 U1）。三工具全库累计 34.6 分钟中，grep 占 25.95m（75%）、glob 占 7.22m（21%）、**read 仅占 1.45m（4%）**。

---

## 1. 方法与器械自检

**数据源**：核 DB `%USERPROFILE%\.local\share\opencode\opencode-dev.db`（活跃库；工具日志另有 `log/opencode.log` 未动）。
**快照**：全量扫描 `part` 表 35,010 行 → 提取 tool 部件 **5,658 条** / text 部件 8,543 条 / message 11,986 条 / session 2,922 条 → `out/*.json`。
**活性声明**：扫描后约 1 小时内 DB 持续写入（实时 parts 5,658→5,702，+44）；本报告全部数字以 **快照口径** 为准。

**器械自检（§4.13 纪律）**：
- 扫描命中计数 = 5,658 > 0 ✓（与 LIKE 查询全量一致）；
- **红先证两跑制**：RED = 查询不存在工具名 `nonexistent_tool_zzz_redproof` → 计数 0 ✓、且故意错误断言（期望 >0）如期 AssertionError ✓（判据有区分力）；GREEN = `read` 计数 = 1,026 ✓（两跑同时成立 = 判据非恒真）。

**复现实验（rg 实测，同核参数）**：用核自带 ripgrep `~\.cache\opencode\bin\rg.exe`（v15.1.0，与 `ripgrep/binary.ts` VERSION=15.1.0 吻合）：
```
A_full:    rg --no-config --hidden --no-messages --stats -c --glob=!**/.git/** -- 资本论 .
           → 123.5s；555,643 files searched；23.6GB bytes searched；1,864 matches
B_exclude: 同上 + --glob=!{**/node_modules/**,test_reports/**,modules/**,.eureka-self-iteration/**,sandbox/**}
           → 18.5s；46,310 files searched；1.13GB bytes searched
```
⇒ **四大自建数据目录（test_reports 39.6万文件 / modules 16.4万 / .eureka-self-iteration 4.5万 / sandbox 1.8万）贡献了 ~92% 文件数与 ~95% 字节数**。全树纯枚举（Python scandir）实测：**1,735,195 文件 / 152,002 目录 / 33.5s**；其中参考仓 node_modules 大多被其 .gitignore 排除（rg require-git 生效），**真正的耗源头是 eureka 自建数据目录**。

---

## 2. 表一：工具耗时基线表（全库快照 n=5,658，2026-10-11 时点）

> 口径：dur = `state.time.end - state.time.start`（含治理 permission 评估与执行全程）；p50/p95/p99 线性插值；err = status=error 条数（含正常业务性失败与治理拒绝）。

| 工具 | 次数 | err | p50 | p95 | p99 | max | sum | 平均/次 | 备注 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| task | 1,025 | 155 | 968ms | 42.90s | 5.17m | 18.15m | 277.89m | 16.3s | 子代理运行全程（含嵌套 eureka） |
| bash | 1,690 | 307 | 21ms | 24.38s | 2.81m | 10.01m | 201.06m | 7.1s | 长尾=受控长命令（sleep/X）与 295 次 aborted |
| governance_submit | 160 | 16 | 366ms | 4.04m | 4.97m | 5.00m | 57.58m | 21.6s | 等待人类裁决/治理执行（5min 上限） |
| **grep** | **214** | **44** | **989ms** | **42.10s** | **1.58m** | **2.06m** | **25.95m** | **7.3s** | **全仓扫描型为主，见 §3** |
| webfetch | 210 | 11 | 1.56s | 5.82s | 14.71s | 17.23s | 7.49m | 2.1s | 网络 |
| glob | 361 | 4 | 603ms | 3.30s | 5.62s | 58.92s | 7.22m | 1.2s | 全树遍历型慢例 |
| question | 3 | 3 | 39.28s | 2.05m | 2.17m | 2.20m | 3.00m | 60s | 等人类回答 |
| governance_query | 154 | 18 | 48ms | 4.11s | 13.81s | 18.45s | 1.71m | 0.7s | |
| **read** | **1,026** | **36** | **19ms** | **342ms** | **1.39s** | **5.19s** | **1.45m** | **85ms** | **仅 14/1026 超 1s，基线干净** |
| write | 619 | 36 | 14ms | 42ms | 80ms | 186ms | 10.53s | 17ms | |
| edit | 129 | 46 | 5ms | 16ms | 24ms | 66ms | 892ms | 6.9ms | |
| todowrite | 56 | 0 | 3ms | 5ms | 7ms | 9ms | 189ms | 3.4ms | |
| skill | 2 | 0 | 83ms | 108ms | 110ms | 111ms | 166ms | 83ms | |
| probe_log | 2 | 2 | 4ms | 7ms | 7ms | 7ms | 9ms | 4.5ms | 调用即错（见 U2） |
| probe_log_proj | 2 | 2 | 5ms | 8ms | 8ms | 8ms | 10ms | 5ms | 同上 |
| proj_tool_probe | 2 | 2 | 5ms | 8ms | 8ms | 8ms | 10ms | 5ms | 同上 |
| test_tool_probe | 2 | 2 | 3ms | 4ms | 4ms | 4ms | 6ms | 3ms | 同上 |
| invalid | 1 | 0 | 3ms | — | — | 3ms | 3ms | 3ms | 模型调不可用工具（含可用工具清单） |

**耗时段位分档**（按 p50）：
- 极快（<50ms）：read 19 / bash 21 / edit 5 / write 14 / todowrite 3 → **轻量读写编辑全在毫秒级**
- 快（0.1~2s）：glob 603ms / task 968ms / grep 989ms / webfetch 1.56s / governance_query 48ms
- 长尾型：grep/glob（全仓扫描）、bash（长命令）、task/治理提交（等待外部）

**error 观察**：
- grep 44 err = 31×`Invalid ripgrep match output`（核 JSON 解析层）+ 5×`Ripgrep JSON record exceeded 65536 bytes`（超长行）+ 8×`Tool execution aborted`；
- bash 307 err = **295×aborted**（会话/停止语义中断，非失败）+ 12×permission denied（治理正常拦截，如 sandbox/public 写入）；
- 4 个探针工具 12 次调用全部 `undefined is not an object (evaluating 'u.split')`（见未闭合项 U2）。

---

## 3. 重点：grep / glob / read 归因

### 3.1 grep 为何 40~73s（人类今天测试现场）

**机制链**（源码级）：`grep.ts` 无 path → `path.resolve(location.directory, ".")`；会话 cwd = `D:/eureka_agent`（6 个目标会话 directory 实证）→ `ripgrep.grep({cwd, pattern, limit: MAX_SAFE_INTEGER})` → `ripgrep.ts` 参数 `["--json","--hidden","--no-messages","--glob=!**/.git/**", "--", pattern, "."]`——**无 node_modules 等大目录排除、强制含隐藏目录、无索引全量扫描**。

**今天（10-11）人类"耗时观察"会话实测**：

| 时刻 | 会话 | 调用 | 耗时 | 并发/墙钟 |
|---|---|---|---|---|
| 19:58 | `ses_ed52c4467ffe…` | grep「艾泽拉斯」 | 46.80s | 与下条同 message 并发；turn 全长 57.58s |
| 19:58 | 同上 | grep「资本论」 | 52.11s | 同上 |
| 20:03 | `ses_ed52757dcffe…` | grep「艾泽拉斯」 | 55.82s | 与下条并发；turn 全长 1.32m |
| 20:03 | 同上 | grep「资本论」 | 72.68s | 同上 |
| 20:15 | `ses_ed51c9160ffe…` | grep「艾泽拉斯\|资本论」 | 42.52s | turn 全长 48.10s |
| 20:15 | 同上 | glob `**/*{艾泽拉斯,资本论,azeroth,…}*` | 3.63s | |
| 19:58/20:15 | 同上 | read `资本论_读书笔记.md`（limit 20） | **0.07s / 0.05s / 0.02s** | read 不慢 |

三会话中 read 合计 ~0.14s、glob 1.70s、**grep 合计 270.0s**——现场感受的主体就是 grep。

**全库归因数字**：
- grep ≥10s 慢例 n=35；**其中 path 空（=cwd 全仓）14 条，其余 path=D:\eureka_agent（同为全仓范围）**——慢例几乎全部为全仓扫描；
- out_len <100B 组 p50=3.31s、max=1.01m ⇒ **无匹配也要扫完整棵树**（慢因不是输出量）；
- CJK 检验：≥10s 组含中文 13/35，<1s 组含中文 52/108 ⇒ 中文不是主因；
- 慢例所在 message 并发数：2 个工具 21 条 / 3 个 3 条 / 1 个 11 条 ⇒ 并发常见但非必要条件。

### 3.2 glob

同树遍历机制（`--files --glob=<pattern>`，`**/…` 模式需遍历全树）。慢例 top：`sandbox/*` 58.92s（10-08 高负载时刻）、`**/*f20*/**` 9.63s、`**/homura*` 5.57s（out=14 字节——**遍历成本与结果量无关**）。今天 4 次：p50 852ms / max 3.63s。

### 3.3 read（数据面不成立"慢"）

- 全库 p50 19ms / p95 342ms；>1s 仅 14/1026（1.4%），max=5.19s（`current-note.md` 29KB，10-08 高负载时刻）；
- 今天 96 次：p50 26ms / p95 87ms / max 176ms；
- 结论：**read 从输入到响应是毫秒级**。人类把 read 与 grep/glob 并列称"非常长"，数据面未获支持（见未闭合项 U1）。

---

## 4. 分时段对照（grep 回归时间线）

| 日期 | n | p50 | p90/p95 | max | 口径说明 |
|---|---:|---:|---:|---:|---|
| 08-16 | 9 | 119ms | p95 1.61s | 2.22s | 早期（工程数据量小） |
| 09-14 | 4 | 6.66s | p95 10.84s | 11.08s | 首次破 10s（f7_live_r3 全仓） |
| 10-04 | 14 | 5.15s | p95 1.21m | 1.60m | 明显恶化（GN-004 全库搜索） |
| 10-07 | 10 | 635ms | p95 34.48s | 41.87s | |
| 10-08 | 69 | 868ms | p95 17.20s | 1.71m | |
| 10-09 | 24 | 5.23s | p90 10.95s | 16.75s | |
| 10-10 | 5 | 8.89s | p90 1.68m | 2.06m | |
| **10-11** | **19** | **1.78s** | **p90 52.85s** | **1.21m** | 人类测试日 |

**对照读法**：grep 基线随工程自建数据量（test_reports/modules/.eureka-self-iteration 膨胀）持续恶化——**与"全仓扫描 55.6 万文件/23.6GB"机制一致**（同期 test_reports 已达 39.6 万文件）。read 同期保持毫秒级（今天 p50 26ms）。

---

## 5. 同 turn 内串行/并发总耗时（人类感受链路）

- 全库 user-turn n=3,881：turn 全长 p50=5.88s / p95=1.16m；**turn 内工具耗时合计** p50=16ms / p95=25.70s / max=18.15m；工具耗时占比 p50=0.00 / **p90=0.64**（多数回合无工具或工具极快，重尾回合工具占主体）。
- 三工具合计（grep+glob+read）耗时最集中的 turn top3：
  1. 3.27m —— 10-08 01:59 Homura 会话（grep×2+read×1，全仓搜索型）
  2. **2.14m —— 10-11 20:03（今天人类测试；2 个并发 grep）**
  3. 2.06m —— 10-10 23:27 GN-004 会话
- 并发口径注意：同 message 多工具并发时，**各工具 dur 相加（1.65m/2.14m）会大于实际墙钟（57.58s/1.32m）**——UI/统计若简单求和会放大观感（与"不符合直观感受"相关，见 U1）。

---

## 6. 核基线（TTFT / turn / 事件间隔）

**TTFT**（user.created → 首个 text part start）：全库 n=1,937，p50=**1.47s**，p95=16.57s，max=2.47m。
**Turn**（user.created → 末 assistant.completed）：全库 n=3,881，p50=**5.88s**，p95=1.16m，p99=5.18m，max=18.47m。
分天（近 4 日）：

| 日期 | TTFT p50 / p95 | turn p50 / p95 |
|---|---|---|
| 10-08 | 2.74s / 18.51s | 11.67s / 1.56m |
| 10-09 | 1.99s / 14.21s | 6.56s / 37.69s |
| 10-10 | 1.82s / 19.46s | 5.08s / 27.58s |
| **10-11** | **1.25s / 15.46s** | **35.00s / 1.87m**（受慢 grep 会话拉高） |

**事件流间隔**（可推性核验）：`event` 表 127,054 行中仅 **1,021 行**（0.8%，全部 `session.next.*` v2 事件）带顶层 `timestamp`；`step.started/ended` 序列 gap p50=1,228ms。**其余 99.2% 事件行级无时间戳**（时间内嵌于 data.info.time / data.part.time）⇒ 事件流间隔的可靠近似 = `part.time_created` 相邻间隔（今天 eureka 会话实测：p50=397~804ms，p90=6.5~29.8s，max 随工具时长——20:03 会话 max=1.21m 正对应慢 grep）。

---

## 7. 表二：能力清单表（agent 能用到的全部能力）

> 来源列 = 定义/注册处；样本数 = DB 快照实测；p50/p95 = 实测耗时。跨快照新增的少量调用未计。

### 7.1 工具（全量 = 核内建 + 工程/全局自定义，18 种实测）

| # | 能力 | 来源（定义处） | 样本数 | p50 | p95 | 备注 |
|---|---|---:|---|---:|---:|---|
| 1 | `read` | 核内建 `packages/core/src/tool/read.ts` | 1,026 | 19ms | 342ms | |
| 2 | `write` | 核内建 `write.ts` | 619 | 14ms | 42ms | public/.anchors 受 permission deny 保护 |
| 3 | `edit` | 核内建 `edit.ts` | 129 | 5ms | 16ms | 同上 |
| 4 | `apply_patch` | 核内建 `apply-patch.ts` | **0** | — | — | **从未被用过** |
| 5 | `bash` | 核内建 `bash.ts` | 1,690 | 21ms | 24.38s | |
| 6 | `glob` | 核内建 `glob.ts`（ripgrep --files） | 361 | 603ms | 3.30s | 全树遍历型 |
| 7 | `grep` | 核内建 `grep.ts`（ripgrep --json） | 214 | 989ms | 42.10s | 全仓扫描型，见 §3 |
| 8 | `task` | 核 subagent 调度面 | 1,025 | 968ms | 42.90s | 拉起 general/explore/GN-004/Geass/Homura/eureka |
| 9 | `webfetch` | 核内建 `webfetch.ts` | 210 | 1.56s | 5.82s | |
| 10 | `websearch` | 核内建 `websearch.ts` | **0** | — | — | **从未被用过** |
| 11 | `todowrite` | 核内建 `todowrite.ts` | 56 | 3ms | 5ms | |
| 12 | `skill` | 核内建 `skill.ts` | 2 | 83ms | 108ms | 29 个 skill 可加载 |
| 13 | `question` | 核内建 `question.ts`（EC-7 L3 → 人类） | 3 | 39.28s | 2.05m | 等待人类 |
| 14 | `governance_submit` | 工程 `.opencode/tool/governance_submit.ts` | 160 | 366ms | 4.04m | contract / anchor / GN-004 / advisory 四型 |
| 15 | `governance_query` | 工程 `.opencode/tool/governance_query.ts` | 154 | 48ms | 4.11s | 治理快照召回 |
| 16 | `probe_log` | 全局 `~/.config/opencode/tool/probe_log.ts` | 2 | 4ms | 7ms | 探针，调用即错（U2） |
| 17 | `probe_log_proj` | 工程 `.opencode/tool/probe_log_proj.ts` | 2 | 5ms | 8ms | 同上 |
| 18 | `proj_tool_probe` | 工程 `.opencode/tool/proj_tool_probe.ts` | 2 | 5ms | 8ms | 同上 |
| 19 | `test_tool_probe` | 全局 `~/.config/opencode/tool/test_tool_probe.ts` | 2 | 3ms | 4ms | 同上 |
| — | `invalid`（纠错入口） | 核机制 | 1 | 3ms | — | 模型调不可用工具时的记录 |

### 7.2 subagent 类型（6 类，DB 全部有实测）

| 类型 | 定位（来源） | DB 会话数 | 说明 |
|---|---|---:|---|
| `eureka` | 主 agent（mode=all，`~/.config/opencode/opencode.json`） | 1,504 | 暗号 EUREKA-4096；治理上交协议内嵌 prompt |
| `Homura` | 状态管理者（唯一写 `.anchors/`） | 353(+88 小写旧名) | 权限面：.anchors/** allow |
| `GN-004` | 独立验证（prompt 从 `.trae/documents/AC核文件/words.md` 载入） | 216(+29 小写) | 权限面含 sandbox allow |
| `explore` | 探索型子代理 | 124 | |
| `general` | 通用子代理 | 100 | public/.anchors deny 面 |
| `Geass` | 契约管理者（唯一写 `public/**`） | 38(+8 小写) | |
| （`build`） | 核内置默认 agent（历史） | 185 | 非 eureka 体系 |

### 7.3 skill（29 个可加载，源 `.opencode/skills/`；`.trae/skills/` 27 个为迁移源）

治理/流程类：`s0101~s0103` `s0201~s0203` `s0301` `s0401` `s0402` `s0601` `s0602` `anchor-purification` `cross-branch-coordination` `trae-to-opencode-migration` `acp-skill-creator-6-1` `technical-writing-friction-diagnostics`；
验证/方法类：`popper-sword(-agent/-coding)` `performance-lowering-meta`；
前端/动画类：`impeccable` `gsap-core/-frameworks/-performance/-plugins/-react/-scrolltrigger/-timeline/-utils`。

### 7.4 其他面

- **Provider/模型**：`Cherry-deepseek`（deepseek-flash 默认；deepseek-v4-flash / deepseek-v4-pro 备选）；
- **MCP servers：无**（全局与工程 opencode.json 均无 mcp 段）；
- **插件依赖**：`@opencode-ai/plugin` 1.18.18（`.opencode/package.json`）；无独立 plugin 目录；
- **治理通道**：governance_submit → 桥/治理层（Madoka → 人类裁决 → Geass/Homura/GN-004 执行），governance_query 召回；桥 `:8770 /api/governance/checkpoint`（webfetch 有实测调用样本）；
- **rules**：`.opencode/rules/rules-0~8`（工程 instructions 加载 9 件）。

---

## 8. 交叉验证：配置枚举 vs DB 实测

| 检验项 | 结果 |
|---|---|
| 配置有但从未用过 | `websearch`（0）、`apply_patch`（0）——核注册但零调用 |
| 用过但不在核内建清单 | `governance_submit/query`、`probe_*`×4（均为工程/全局自定义注册，属合规扩展） |
| DB 独有异常 | `invalid` 1 条（模型尝试调用不可用 `task`；错误回报内含当时可用工具清单——佐证 subagent 工具面裁剪机制） |
| agent 面 | 11154 会话中 eureka 体系 6 类 agent 全部有实测；`build` 为核内置历史遗留 |

---

## 9. 结论与建议（只报告，未动手）

1. **grep 慢是"全仓扫描"结构性问题**：核 grep 无 path 时按会话 cwd 全量扫描（今天 = 55.6 万文件 / 23.6GB），而非 node_modules（被忽略）——**eureka 自建数据目录（test_reports 39.6万 / modules 16.4万 / .eureka-self-iteration 4.5万 / sandbox 1.8万）是 92% 耗源头**。任何"全仓 grep"在此工程规模下必然 40~120s。
2. **立即可用的规避（调用侧，零产品改动）**：grep/glob 调用应显式带 `path=`（限定子目录）或 `include=`（限定文件类型）——慢例中限定 `test_reports/f20_live/b6/**/*.md` 的对照样本仅 4.2s；read 无需优化。
3. **候选结构性改善（需另行立项，不在本 lane 改动）**：(a) 工程侧对 test_reports/.eureka-self-iteration 加 `.ignore` / `.gitignore`（rg 对 `.ignore` 无 require-git 限制，属工程侧可走路，待核验兼容性）；(b) 核侧 grep 增加默认排除或支持 ignore 贯通（触核行为变更 → 需人类裁决 + 治理流程）。
4. **人类感受解释**：现场 = 19:58/20:03/20:15 三个全仓 grep 会话（40~73s/次）；read 数据面毫秒级；三工具 UI 若做"时长求和"会因并发把 57.58s 放大到 1.65m 观感（见 U1）。

---

## 10. 未闭合项

| # | 项 | 状态 |
|---|---|---|
| U1 | UI 显示口径 vs DB `state.time` 口径未比对（read"观感慢"的最终解释）；并发求和的放大效应仅数据面推断 | 当前不可判定（需表现层机器活测） |
| U2 | 4 个探针工具 `u.split` 报错的核侧根因（注册成功、调用即错；疑似核 schema/参数处理层） | 未闭合观察（只读未深挖） |
| U3 | bash 295 次 aborted 未逐条归因（疑似测试停止语义/会话中断） | 未闭合 |
| U4 | glob `sandbox/*` 58.92s 极端个例（10-08 高负载时刻）未复现 | 未闭合 |
| U5 | 快照后 DB 持续写入（+44 parts/约1小时），报告为快照口径 | 已登记 |
| U6 | event 表仅 0.8% 行带顶层时间戳；事件流间隔为 part 近似 | 已登记 |

---

## 11. 证据路径

- 本 lane 目录：`D:\eureka_agent\test_reports\f21\r16\n2\`
  - 探针脚本：`db_schema_probe.py` `db_sample_probe.py` `scan_tools.py` `aggregate.py` `deeper.py` `quick_probe.py` `quick2_probe.py` `crosscheck.py` `redproof.py` `err_probe.py` `rg_repro.py`
  - 中间数据：`out\tools_raw.json` `out\texts_raw.json` `out\messages_raw.json` `out\sessions_raw.json` `out\summary.json` `out\deep.json` `out\rg_repro_A_full.txt` `out\rg_repro_B_exclude_big.txt`
- 核源码（只读）：`opencode\packages\core\src\tool\grep.ts`、`opencode\packages\core\src\ripgrep.ts`、`opencode\packages\core\src\ripgrep\binary.ts`
- 配置面（只读）：`~\.config\opencode\opencode.json`（agent 6 类 + provider）、`~\.config\opencode\tool\`（2）、`.opencode\opencode.json`、`.opencode\tool\`（4）、`.opencode\skills\`（29）、`.trae\skills\`（27）
- rg 二进制：`~\.cache\opencode\bin\rg.exe`（v15.1.0）
- DB：`~\.local\share\opencode\opencode-dev.db`（快照时点 tool parts=5,658）
