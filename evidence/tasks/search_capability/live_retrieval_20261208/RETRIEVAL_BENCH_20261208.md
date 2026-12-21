# 检索能力实测报告（Live Retrieval Benchmark · 2026-12-08）

> **文档性质**：证据档（主题类，非 rules-6 变更档）。落点 = 证据域 `test_reports/**`（§4.15），未侵入任何产品/契约写面。
> **执行者**：主线程（集群根）+ 4 检索叶 + 2 独立核验叶（共 6 个 subagent 会话，全部只读）
> **被测对象**：本会话可用的检索工具面 `grep` / `glob` / `list` / `read`（Eureka Prokaryon 核内实现）
> **方法学**：M1-popper-sword（观测层 + 判定层），G0-zero-mask-meta-discipline-ritual（lelouch/Zero）元纪律

---

## 元数据与时间戳

| 项 | 值（本地时间，ISO 8601，实测打点） |
|---|---|
| 实测开工（主线程 T0） | `2026-12-08T18:50:00.863992` |
| 4 检索叶并发启动 | `2026-12-08T18:50:27.341` ~ `2026-12-08T18:50:27.942` |
| 检索叶回收（末叶） | `2026-12-08T18:52:32.661738` |
| 独立核验阶段启动 | `2026-12-08T18:53:17.485782` |
| 事实核验叶回收 | `2026-12-08T18:54:24.807745` |
| 性能量化叶测量窗口 | `2026-12-08T18:54:49.117748` → `2026-12-08T18:56:06.848166` |
| 实测收口（主线程 T_end） | `2026-12-08T18:56:48.133861` |
| **端到端总墙钟** | **6 分 47.27 秒** |
| P0 缺陷复核（主线程补测） | `2026-12-08T19:03:15` ~ `2026-12-08T19:03:50` |
| 报告落盘时间 | `2026-12-08T19:05` 前后 |
| 被测核 manifest generation | `v2:3:1796727815.469561`（补测窗口内稳定） |

---

## 〇、命题、判据与三值口径

**命题**：在**无任何先验路径知识**的前提下，仅用当前检索工具面，在工程仓内定位四类语义记录，并如实给出内容、耗时与能力评价。

**判据（来自被测系统自身的契约，`.trae/documents/20261208_模块i_文件发现WPD_WFTS.md`:41/:45）**：

- `FOUND` 只需见证；`ABSENT` 必须证明（唯一构造器 `_adjudicate`，需 `path_complete && content_complete && !unstable`）；**其余一律 INCOMPLETE**。
- 本报告所有结论按三值标注：**已证实 / 推断 / 当前不可判定**。凡 `INCOMPLETE` 一律不得写成「不存在」。

**为什么用系统自己的契约做判据**：这样批评就不是外部偏好，而是「是否兑现了自己的承诺」。

---

## 一、四目标检索结果

### 目标 1 · 115 次会议 —— 已证实 FOUND

`彗星计划第115次会议(marp验证).md`（工程根，233 行 / 8,373 字节，UTF-8）

「彗星计划」社区第 115 次会议的 **Marp 演示大纲**（非文字纪要），会议日期 `2026-12-05`，slogan「愿我们一起跨越时代，终抵群星」。内容四块：

- **七项议程**：自由联络 → 简要开场-检查AI → 演讲1内部分享 → 圆桌 → 介绍来宾 → 演讲2每周前沿 → 共同项目讨论
- **组织初衷四点**：AI/AIGC 时代过渡；开放平衡对话破信息茧房；设共同项目做实践场；定期邀行业专家分享
- **「每周前沿」输出范式**：3~6 条（常规 5）、一个月内、需简单总结、按「这是啥／通俗翻译／意义三选一」解读
- **五条前沿速览**：黄仁勋参议院 AI 出口管制听证（12/3，3 小时 200 余问）｜MiniMax M4（2.74 万亿总参、激活 660 亿、百万上下文、国内 5/20 元每百万 token）｜Gemini 4 Live（首段音频 0.39s vs GPT-Live-1 1.24s，70+ 语言，12/10 上谷歌眼镜）｜AWS Ergo（1.1 万亿开放权重、1M 上下文、$1/$3，预告 Trainium4）｜面壁 MiniCPM5-15B-A2.5B（端侧，CMO 2026 决赛 123/126 金牌，iPhone 52 tok/s）

**无书面决议条目**。`sandbox/_grep_cn_probe/t_meeting115.md` 为同内容探针副本（233 行逐字相同），非第二场会。

> 关键事实（已直读原文核验）：`:41` 标题写作 `# 彗星计划第115t次会议`（多一个 `t`）。**正文 grep `第115次会议` = 0 命中**，仅文件名/路径侧可命中。这正是本仓检索改造案的原始事故提示词（WPD 文档 `:94` 记「找下，115次会议的文件在哪里」）。

### 目标 2 · 搜索工具链记录文档 —— 已证实 FOUND（双义，A 义为主）

| 定位 | 文档 | 记了什么 |
|---|---|---|
| **主记录（接口冻结包）** | `.trae/documents/20261208_模块i_文件发现WPD_WFTS.md` | WPD 结果裁定层 + WFTS 性能层；三值裁决契约 |
| 上游诊断 | `.trae/documents/20261129_模块i_新核搜索能力缺陷诊断与修复设计.md` | 2026-11-29 时新核仅 7 工具、零搜索工具的缺陷链（K1–K3/B1/G1–G2/T1） |
| 实现落账 | `.trae/documents/20261130_模块i_新核搜索能力补齐.md` | 四层补齐 grep/glob/list/websearch/webfetch/attach_file + provider 抽象 `exa|parallel|deepseek` |
| 产品接线 | `.trae/documents/20261208_模块8_搜索回执产品接线.md` | 回执在 cherry 主进程 / 渲染层的消费（`ok=false` 不吞 payload） |

核心契约（`:41`、`:45`）：**FOUND 只需见证；ABSENT 必须证明；其余一律 INCOMPLETE**。

**第二义（产品侧「搜索功能」）**：`.trae/documents/20260902_模块0_IDE集成设计书_v2.md` 的 **E19 工作区内全局搜索**（ripgrep 子进程）+ 5 份性能/缺陷变更档（`20261008_模块8_搜索性能取消与预算`、`20261010_模块8_R11搜索限线程与防抖加固` 等）。

**附带缺位事实**：文档声明的配置位 `.eureka/config/search_and_files.json` **盘上不存在**（`.eureka/config/` 实有 11 项，无此文件），属运行时/未落地配置。

### 目标 3 · 加速搜索的手法 —— 已证实 FOUND（16 条，正本在 WFTS 第二章）

**不独立成册**，就在目标 2 的 WFTS 文档内（`:52–:66`、`:197–:363`）。按作用面归组：

| 组 | 手法 |
|---|---|
| **分层快路 T0–T4** | 精确路径 PK/stat → manifest SQL 子串/前缀分页 → generation 新鲜度（mtime 仅 hint）→ walk 慢层全量证明 → include-first 谓词下推 |
| **预算与早停** | 路径枚举 deadline 20s + 安全帽 200k（触帽只产 INCOMPLETE）；内容读取独立计预算；dense 模式命中 `page_size+1` 即停 |
| **续扫与收缩** | `next_cursor` 分页 + `resume` 零命中续扫（共用 token）+ `next_action=trust|continue|narrow` |
| **索引与预热** | `idx_files_name`（前缀/精确名 p95 6ms）；去 `ORDER BY` 顺序扫 ~2.6ms（原 140–260ms）；构建每 512 条 `time.sleep(0)` 让出 GIL；工作区根确定即后台 prewarm（首查 p50 5.1ms vs cold walk 95.4ms） |
| **论域收敛** | `DEFAULT_SEARCH_EXCLUDE`（含 `.eureka-self-iteration` ~2.9 万文件 / `cold-archive` / `test_reports`），`EUREKA_SEARCH_EXCLUDE` 可覆写 |
| **工具路由** | 递归 bash 墙 60→10s + hint `next_action=use_glob_or_list` |
| **反向纪律** | **不做** BFS/根层预扫（H9 已删），只有精确路径走 PK/stat |

### 目标 4 · 宣发调研 —— 已证实 ABSENT（真不存在，不是没搜到）

- **文件名全仓 glob（无排除）**：`**/*宣发*` = **0**；`**/*调研*` = 7 份但无一涉宣发 → **已证实**。
- **内容**：`.trae/documents/**/*.md`（2,627 文件，`path_complete=true`）内「宣发」12 处，**全部落在归档目录** `.trae/documents/archive/anchors/purification_20261124/`（6 文件），**活跃文档 0 处**（grep 与 python 双通道同为 12，一致）。
- 全仓级「内容不存在」= **当前不可判定**（`test_reports` 12,658 文件处撞 20s 墙；`.eureka-self-iteration` 为快照同文；第三方参考仓未展开）。

**仓内实际存在的是三类相邻资产，不是宣发调研**：

1. `.trae/documents/20261123_模块0_R17plus旧核root与宣传报告指导.md`：**对外宣传口径纪律** ——「宣传口径 = 最终效果」（harness/UI/策略全计入，技术归因另列）；child-stop 417.6→207.3ms（−50.4%），p95 692.8→258.6ms（−62.7%）；并明确**禁用「宣传口径」字样**出现在宣传材料里
2. `modules/模块i_EurekaProkaryon/_freeze/E2B_20261111/FREEZE.md`:29：定义**「宣发复现核」** —— 对外引用的性能数字可回溯到冻结副本 + 证据
3. 仓外路径清单引用 `…/宣发文案/{quora,trae社区,zenodo,知乎}` —— **不在本仓**

---

## 二、时间账（实测）

| 阶段 | 墙钟 | 明细 |
|---|---|---|
| 主线程筹备 → 4 叶并发启动 | 26.5 s | 18:50:00.864 → 18:50:27.9 |
| **4 叶并行检索窗口** | **125.3 s（2:05.3）** | 各叶 elapsed：**49.6 / 66.2 / 92 / 125 s**，中位约 79 s |
| 检索阶段总（含筹备） | 151.8 s（2:31.8） | 18:50:00.864 → 18:52:32.661 |
| 独立核验阶段 | 169 s（2:49） | 事实核验 67.3 s；性能量化含规模统计约 120 s（内部 os.walk 42.01 s） |
| **端到端总计** | **407.27 s（6:47.27）** | 18:50:00.864 → 18:56:48.134 |
| 检索工具调用总数 | **103 次** | 4 叶分别 20 / 25 / 26 / 32 次 |

---

## 三、性能实测（工具自报 `elapsed_ms`，重复 3 次取中位）

| 操作 | 耗时 | 返回 | 备注 |
|---|---|---|---|
| `list` 根 depth=1 | **0 ms**（亚毫秒取整） | 76 条目 | `path_complete=true` |
| `glob **/*会议*` | **41 ms**（34/41/55） | 1 路径 | `source=manifest`、`scanned_files=0`（不遍历 FS） |
| `glob **/*.md` @ `.trae/documents` | 49 ms | **200 返 / 实有 1,403** | `page_size=200`，需 8 页 |
| `grep 文件发现路由` @ `.trae/documents` `*.md` | **1,042 ms**（1044/1042/1008） | 3 命中 | `scanned=2627`，path+content 完整 |
| `grep 检索` @ `.` `*.md` | 372 ms | 100 命中（页满） | **`state=FOUND` `ok=true` 但 `scanned=490`、`path_complete=false`** |
| `grep WFTS` @ `20261208*` | **236 ms**（238/230/236） | 8 命中 | include 把扫描面压到 27 文件 |
| `grep 宣发` @ `test_reports` `*.md` | **20,081 ms → INCOMPLETE** | 0 命中 | `scanned=12,658`，`claim=no_match_not_proven` |
| `glob **/*.md` @ `.eureka-self-iteration` | 326 ms 内部 / **5.32 s 外层** | 200 返 / 实有 28,757 | `source=walk`（**未走 manifest 快路**） |
| `read` limit=60 | 百毫秒级 | 60 行 | 工具不上报 `elapsed_ms` |

**规模根因（独立通道 `os.walk` 实测，全程 42.01 s）**：

```
全仓文件总数（排除 .git/node_modules/__pycache__/.pytest_cache/.venv/dist/build）= 1,433,287
  test_reports              1,311,343   ← 占 91.5%
  .eureka-self-iteration       28,757
  modules                      19,141
  sandbox                      17,869
  cherry-studio-v1.9           17,163
默认排除后剩余全集 = 93,187 文件 = 预算 max_files(20,000) 的 4.66 倍
实测扫描吞吐：.trae/documents 型树 ≈ 2,521 files/s；test_reports 型树 ≈ 630 files/s（差 4 倍）
```

**推论**：20 s 时间墙 @630 files/s 只够扫约 12.6k 文件 → **在本机 `max_files=20000` 实际不可达，时间墙总是先触发**；全仓 grep（排除区以外）**物理上不可能完整**。

---

## 四、本次实测暴露的问题清单（按危险度排序）

> 判定口径：每条给「证据 + 可复现条件 + 三值判定」。**P0 是本次最重要的发现。**

### 🔴 P0 · `glob` 花括号语法静默失败 → **假 ABSENT + `next_action=trust`**（fail-open 假闭合）

**已证实，同一 generation `v2:3:1796727815.469561`、同一目录（工程根）、57 ms 内对照组**：

| 调用 | pattern | state | claim | 结果 |
|---|---|---|---|---|
| 实验组 | `*{会议,纪要}*` | **ABSENT** | `no_match_in_complete_universe` | 0 路径，`path_complete=true`，**`next_action=trust`** |
| 对照组 | `*会议*` | **FOUND** | `match_found` | 1 路径 = `彗星计划第115次会议(marp验证).md` |
| 实验组2 | `*{AGENTS,README}*` | **ABSENT** | `no_match_in_complete_universe` | 0 路径，**`next_action=trust`**（而 `README.md` / `AGENTS.md` 确实存在） |
| 对照组2 | `*[AR]*.md` | **FOUND** | `match_found` | 20+ 路径（字符类 `[]` **正常工作**） |

**结论**：`{}` 不被支持，被当作**字面字符**；`[]` 支持。不支持时**不报错、不降级为 INCOMPLETE，而是判定 ABSENT 并宣称「完备范围内无匹配」、明确建议消费者 `trust`**。

**危害等级说明（这是本次最严重的问题，理由三条）**：

1. **它精确违反被测系统自己的契约**（WPD `:41`「ABSENT 必须证明」、`:45`「ABSENT 只能由 `_adjudicate` 在 `path_complete && content_complete && !unstable` 时构造」）—— 契约层写对了，**pattern 语义层没有校验**，三值纪律在此完全不生效。
2. **它是最危险的失效方向**：消费者的正确行为是「看到 ABSENT 就下结论『没有』」。这正是 WPD/WFTS 整个改造要消灭的「假 ABSENT」，且此例中消费者被**主动鼓励** trust。
3. **目录越小越危险**：同一 pattern 走全仓 `**/*{会议,纪要}*` 时因超预算被正确标 `INCOMPLETE`（碰巧安全）；而在小目录（57 ms、`path_complete=true`）上直接给假 ABSENT。**小范围恰恰是人类与 agent 最信任的场景。**

> 附带发现：花括号 pattern 还会**绕过 manifest 快路**（`**/*{...}*` → `source=walk`、1,507 ms；同目录单 token → `source=manifest`、66 ms），即同时是性能退化（约 23 倍）。

### 🟠 P1 · 全仓 / 无 `include` 的 grep 结构性不可完整，且高频复发

- 本次 5 次「全仓或无 include」grep，**5 次全部撞预算或 `max_results` 截断，有效产出 0**，白耗约 60–90 s。
- **4 / 4 检索叶都先踩这个坑**，尽管 system prompt 里已有「文件发现路由：优先 glob/list」的 hint。
- 根因已量化：剩余全集 93,187 文件 = 预算 4.66 倍（§三）。
- 判定：**已证实**。性质 = 结构性，不是偶发。

### 🟠 P2 · `state=FOUND` / `ok=true` 与「完备性」脱钩 → 消费者陷阱

`grep 检索 @ . *.md` 返回 `state=FOUND`, `claim=match_found`, `ok=true`, **但** `scanned=490`、`path_complete=false`、`stop_reason=max_results`（实有 93k 文件）。

- 契约设计本身是对的（WPD `:61` D2 消费者门明确「`FOUND` 但 coverage 未完备仍 `ok=true`」）。
- 但**只读 `ok`/`state` 必然误判完备性** —— 第四个叶节点独立复现并明确记录此点。
- 判定：**契约正确，消费侧易错 = 已证实**。这是接口可用性问题，不是实现缺陷。

### 🟡 P3 · 意图词 ≠ 实现词，零同义词扩展

「加速搜索 / 检索效率 / 搜索加速」在 **6 个 `path_complete=true` 的目录**（`.trae/specs` 926、`.eureka/**` 287、`.eureka/.anchors` 69、`.opencode/skills` 344、`.trae/documents` 2627、`.eureka-self-iteration` 1440）**全 ABSENT**；真词是 **「WFTS／性能层／文件发现路由」**。

- 必须先猜中实现词才能命中 → 白耗两轮全仓扫描（各 11.8 s / 20 s，零产出）。
- 目标 4「没找到」也属同类（但那是**真 ABSENT**，非工具失效）。
- 判定：**已证实**。这是「可发现性」而非「检索速度」问题。

### 🟡 P4 · 一字之差击穿内容检索

`第115t次会议`（多一个 `t`）使 `grep 第115次会议` 在唯一目标文件上 **0 命中**，而文件名侧一眼命中。

- 推论：**文件名/路径枚举不是备选，必须作为第一入口**。
- 判定：**已证实**（我直读 `:41` 复核）。

### 🟡 P5 · 大结果集的传输/序列化成本可远超扫描成本

`glob **/*.md @ .eureka-self-iteration`：工具内部 `elapsed_ms=326`，外层墙钟 **5.32 s**（16 倍），返回 200 条深路径；`budget.result_max_bytes = 204,800`。

- 判定：**已证实（观测层面）**，归因（是序列化还是回传管道）**推断**，未拆解。

### 🟡 P6 · 每次工具调用存在约 1.9 s 恒定往返税

量化叶自设打点夹测：每项 `outer ≈ tool_ms + 1.9 s`（`list` tool=0 ms 而 outer=2.16 s 最典型）。

- 推论：103 次调用 ≈ **200 s 通信开销 > 全部工具执行时间之和**。**「2 分钟找到 4 个目标」里 96% 是策略 + 通信，不是检索算力。**
- 判定：**已证实（该叶会话内测量）**；跨会话是否同量级 = 未测。

### 🟡 P7 · 默认排除区占 91.5% 文件，形成覆盖灰区

`test_reports` 独占 1,311,343 / 1,433,287。排除它让 grep 还能存活，代价是：

- 「证据可能就在被排除区」时，必须靠代理**记得显式把 path 指入**（本次叶 3、叶 4 做到了）；
- 一旦指入，20 s 内必 INCOMPLETE（12,658 files 扫完、0 命中、**仍未证负**）。
- 判定：**已证实**。这是合理的工程取舍，但需在工具描述里显式提示「排除区 = 已知覆盖缺口」。

### 🟢 P8 · 语义多义时权威性分辨成本高

「搜索工具链」双义（A 工程检索机制 / B 产品侧搜索功能）。叶 2 花 **25 次调用**才完成双义分辨与权威性排序（其余叶 20–32 次）。

- 判定：**已证实**（调用计数）。属语义覆盖问题，非工具缺陷。

### 🟢 P9 · 历史快照缺时点标注，易被当现状引用

`20261129_..._缺陷诊断` 的「工具面只有 7 个」是 **2026-11-29 的缺陷快照**，WFTS 文档 `:151` 已记 grep/glob 落地，工具面现状 ≠ 7 个。

- 独立核验叶主动点出此风险。判定：**已证实**（核验叶发现，非我自述）。

### 🟢 P10 · 亚毫秒被取整，无法做精细基准

`list` 自报 `elapsed_ms=0`。判定：**已证实**，影响面小（只影响基准精度）。

---

## 五、本次实测自身的方法学局限（问题也要报自己）

| # | 局限 | 影响 |
|---|---|---|
| **M1** | **子代理摘要层会漂移**：独立核验纠出 3 处 —— ① 一条标「逐字核对」的引文丢了 `**` 粗体标记（轻微夸大）；② 「宣发 12 处命中」未点明**全部在归档、活跃 0 处**（有误导风险）；③ 把 11-29 的 7 工具快照当现状 | **工具层诚实 ≠ 结论层诚实**。端到端可信度必须靠独立核验叶，不能靠工具自报 |
| **M2** | 核验仍使用**同一套被测工具** | 独立性来自**执行者隔离 + 双通道对账（grep vs python os.walk）**，不来自工具本身。pytest 类外部验证未做 |
| **M3** | 叶自报 elapsed 为**外层墙钟**（含 ~2 s 往返税） | 不可当工具性能；本报告 §三 一律以工具自报 `elapsed_ms` 为准，外层值单列 |
| **M4** | 重复 n=3，抖动 ±35%（冷启 / manifest 冷热） | 不足以做分布结论；本报告只给中位与量级，不给 p95 |
| **M5** | 单机单次断面（generation `v2:3:...`） | manifest 冷热状态已固定，跨断面不可外推 |

---

## 六、未闭合项（三值，不掩盖）

- **P0 的修复面**：`glob` 侧已证「花括号 → 假 ABSENT」；**`grep` 侧是否有同类静默不支持** = **未测（当前不可判定）**（grep 走 regex，`{}` 语义不同，不能推定）。
- **其他静默不支持语法**（`!` 否定、大小写敏感、`**` 与非 `**` 层级语义）= **当前不可判定**，建议单列一轮专项。
- **`test_reports` / `.eureka-self-iteration` / 第三方参考仓内是否存在「宣发调研」内容** = **当前不可判定（INCOMPLETE）**；但**文件名全仓 glob 已证 0**（`ABSENT` 成立）。
- **无内容索引**（WFTS 第二章明确「P2 内容索引 / watcher daemon 本轮不做」）= **设计边界**，不是 bug。其后果：本轮之后「某概念是否存在于本仓任意位置」这类问题，**不可能在 20 s 内给出可信 ABSENT**。
- **P5 的归因**（序列化 vs 回传管道）= 推断，未拆解。

---

## 七、建议（按 ROI 排序，供裁决；本报告不擅自落实现）

1. **【最高优先 · 成本极低 · 风险极高】为 `glob` 增加 pattern 预校验**：凡含不支持的语法（`{}` 等）→ 立即返回 `state=INCOMPLETE` + `error_code=unsupported_pattern` + `next_action=narrow`，**禁止构造 ABSENT**。约一次语法白名单即可消除 P0，且不触碰任何既有语义。
2. **大范围 grep 前置降级**：目标未给 `path` 且 `include=None` 时，先返 `next_action=narrow` + 可用目录清单，别先烧 20 s。消掉最高频浪费（P1）。
3. **查询侧同义词/别名扩展**：维护「意图词 → 实现词」小词典（加速搜索→WFTS/文件发现路由）；或在工具描述里钉一句「仓内用词以实现名为准」（P3）。
4. **把 `coverage.path_complete` + `stop_reason` 提为一等消费判据**：`ok`/`state` 组合已被实测证明会误导（`FOUND` 但仅扫 490 文件）；模块8 搜索回执与 agent 侧都应对齐（P2）。
5. **工具描述补一行**：「默认排除区 = 已知覆盖缺口，需显式指定 path 进入」（P7）；并给历史文档加时点标注规范（P9）。

---

## 八、三段交接（工程过程 / 交接状态 / 最终结果）

**(1) 工程过程**：主线程加载 G0(lelouch)+M1 → 定拓扑（4 检索叶并行 + 2 独立核验叶）→ 4 叶并发检索（18:50:27–18:52:32）→ 独立核验（18:53:17–18:54:24）+ 性能量化（18:54:49–18:56:06）→ 主线程直读复核两处关键原文 → P0 补测（19:03）→ 落盘本文档。

**(2) 交接状态**：**未闭合**。已闭合 = 四目标检索结论 + 时间账 + 性能数字 + P0 实证；未闭合 = 六节所列 5 项（`grep` 侧同类缺陷、其他静默语法、排除区内容、内容索引边界、P5 归因）。

**(3) 最终结果**：产出物 = 本报告（含 4 目标内容摘要、6 分 47 秒时间账、性能实测表、10 条问题、5 条方法学局限、5 条未闭合项、5 条 ROI 建议）。执行者隔离 + 双通道对账成立；**唯一需要立即行动的结论 = P0 假 ABSENT**。

---

## 九、证据坐标索引（可复现）

| 用途 | 路径 |
|---|---|
| 检索契约正本 | `.trae/documents/20261208_模块i_文件发现WPD_WFTS.md`（`:41` `:45` `:61` `:62` `:63` `:65` `:263` `:299` `:94`） |
| 缺陷诊断（历史快照） | `.trae/documents/20261129_模块i_新核搜索能力缺陷诊断与修复设计.md`:44 |
| 实现落账 | `.trae/documents/20261130_模块i_新核搜索能力补齐.md`:42 |
| 产品接线 | `.trae/documents/20261208_模块8_搜索回执产品接线.md`:21 |
| 目标 1 原文 | `彗星计划第115次会议(marp验证).md`（`:41` `:54–60` `:78` `:109` `:123–199`） |
| 宣传口径纪律 | `.trae/documents/20261123_模块0_R17plus旧核root与宣传报告指导.md`:34 `:132` |
| 宣发复现核定义 | `modules/模块i_EurekaProkaryon/_freeze/E2B_20261111/FREEZE.md`:29 |
| 产品侧全局搜索设计 | `.trae/documents/20260902_模块0_IDE集成设计书_v2.md`:128 |

**P0 复现命令**（三条即可，57 ms 内完成，无副作用）：

```
glob pattern="*会议*"             path="."  → FOUND   1 路径
glob pattern="*{会议,纪要}*"       path="."  → ABSENT  0 路径 + next_action=trust   ← 假 ABSENT
glob pattern="*{AGENTS,README}*"  path="."  → ABSENT  0 路径 + next_action=trust   ← 假 ABSENT
```

---

**30 秒复述版**：四个目标三个真找到（115 次会议 = 一份 Marp 议程大纲；搜索工具链正本 = `20261208_模块i_文件发现WPD_WFTS.md` 四件套；加速手法 = 同文档 16 条 WFTS 性能层）、一个真没有（宣发调研：仓内只有「宣传口径」纪律与「宣发复现核」定义，活跃文档 0 处提及「宣发」）；实测端到端 6 分 47 秒、103 次调用；**最重要的发现不是慢，而是 `glob` 的花括号语法会静默返回「假 ABSENT」并建议消费者 trust —— 这正好击穿了 WPD 改造的核心承诺，必须优先修。**

---

## 十、追加复核：通讯 / 往返税（2026-12-08 独立复核）

> **性质**：本篇为**复核追加**（报告分析叶 · 只读）。**不改动上文任何段落与原结论**；仅对 §四 P5/P6「通讯/往返税」补独立复核与更正。**本复核不自闭合**（不宣称任何 Case/P5/P6 已修，仅提供数据）。
> **数据源**：真值库 `modules/模块i_EurekaProkaryon/data/truth_eureka.db`（`mode=ro` 只读），2026-12-08 18:50–19:05 的 4 检索叶 + 2 独立核验叶共 6 会话（全部 `state=terminal`）。
> **证据包**：`test_reports/search_capability/live_retrieval_20261208/comm_analysis_20261208_190952/`（`comm_analysis.json` / `decomposition.json` / `derived_tables.txt` / `probe_comm.py` / `README.md`，可复算）。

### 10.1 事件模型（复核前提，实测）

从真值库事件流可还原精确时序：`message.assistant` 事件在**该 turn 生成结束时**落账，其 `latency_ms` = 该 turn 模型耗时（TTFT+decode）；`ASST.appended_at ≈ 上一条 tool.result.ms + latency_ms`。`tool.result` 与该 turn 的 `tool.call` 按 `tool_call_id` 配对。据此可把墙钟**逐段对账**：

> `session_wall ≈ Σ model_latency(每 turn) + Σ tool_exec(每批) + ~230 ms 事件开销` —— 4 检索叶逐 leaf 残差仅 **230–261 ms**，**不存在隐藏的「通讯税」**。

### 10.2 时间线样本表（工具耗时 vs 下一 assistant gap）

| 会话 / 样本 | 工具（CALL→RES）耗时 | 下一 assistant gap（RES→ASST） | 备注 |
|---|---|---|---|
| q3a · 单批 read+grep（seq81–87） | read 139ms（实例）/ grep 143ms（self_el=127） | **3129ms**（下一 turn latency=5119） | 批末同时落账（res_spread 6ms） |
| q3a · 双 grep（seq87–93） | grep self_el=16199 / grep self_el=12410，批墙钟 **28621ms ≈ Σ(28609)** | **2570ms**（next lat=2560） | 结果同时落账（res_spread 3ms）；批墙≈**求和** |
| perf · 35KB glob（seq134–137） | glob 333ms（self_el=326，**bytes=35,882**） | **3948ms**（next lat=3936，prompt 119,086→131,620 / +12,534 tok） | 见 §10.3 P5 |

**关键**：`tool.result → 下一 assistant` 的间隔 = **该 turn 的模型耗时（latency_ms）**，是模型 turn 级成本（TTFT+decode），**不是结果回传的序列化/管道时间**。

### 10.3 P5 更正：5.32s 外层 = 工具耗时 + 模型下一 turn，不是序列化/回传管道

`glob **/*.md @ .eureka-self-iteration`（perf 叶，35KB payload）精确打点：

```
CALL 18:56:02.487 → RES 18:56:02.820   call→res = 333ms   self_elapsed=326ms   bytes=35,882
RES  → 下一 ASST 18:56:06.768          gap = 3,948ms      next_latency=3,936ms
=> 5.32s 外层 ≈ 333ms（工具，含 35KB 回传） + 3,948ms（模型下一 turn） + ~1.0s（叶自身计时余量）
```

- **更正**：5.32s 的主体是**模型下一 turn（3,948ms）**，工具本身（含把 35KB 返回）仅 **333ms**；**不是序列化/回传管道成本**。
- **35KB payload 不是主因**：全 84 个 glob/grep 结果显示 `pearson_r(result_bytes, 下一turn_latency) = −0.055`（≈零相关）；分桶下一 turn 中位平（<2KB 2990ms / 2–10KB 2831ms / 10–25KB 3290ms / ≥25KB 3506ms），且最小 payload（1.6KB）反而对应最大 turn（24,895ms，末段长输出）。payload 确实把该 turn 的 prompt 抬高 ~12.5k tok，但**主导项是模型的 turn 推理/decode，不是 payload 传输**。

### 10.4 P6 更正：「1.9s/调用」是模型 turn 级，不是网络往返；结果落账毫秒级

- **更正**：原「每次工具调用约 1.9s 恒定往返税，103 次≈200s 通信」应改为——**~1.9–2.1s 是模型 turn 级延迟**（`verify-perf` 叶 `model_turn_per_tool=2117ms`，因其**每 turn 只发 1 个工具、41 turn/42 工具**，使「每调用」≈「每 turn」，把模型 turn 成本当作每调用开销计入了）。它是**叶自计时把『下一 turn 才看到结果』的模型耗时**算进了 outer，**不是网络/序列化往返**。
- **结果落账是毫秒级**：`landing_overhead = 批墙钟 − Σself_elapsed`，4 检索叶 **103 次调用合计仅 1121ms（≈11ms/次）**；结果事件与工具完成几乎同刻（批内 res_spread 3–17ms）。

**4 检索叶时间预算（对账后）**：

| leaf | wall(ms) | tools | turns | Σmodel(ms) | Σtool_exec(ms) | landing(ms) | model% / tool% |
|---|---|---|---|---|---|---|---|
| retrieval-zmm | 83682 | 20 | 11 | 47062 | 36377 | 206 | 56.2% / 43.5% |
| retrieval-txp | 72596 | 25 | 13 | 47324 | 25011 | 285 | 65.2% / 34.5% |
| retrieval-uab | 121837 | 26 | 16 | 79898 | 41702 | 320 | 65.6% / 34.2% |
| retrieval-q3a | 151520 | 32 | 17 | 75760 | 75530 | 310 | 50.0% / 49.8% |
| **合计** | — | **103** | **57** | **250044** | **178620** | **1121** | — |

> 结论修正如上：墙钟由「**模型 turn（~250s）＋工具执行（~179s）＋落账（~1.1s）**」构成。原「200s 是通信」应重分配为「**200s 量级是模型 turn**」；真正的「通讯/落账」≈ **1.1s（占 ~0.3%）**。

### 10.5 批内多 tool：串行执行、结果同时落账（非真并行）

多组双工具批实测 `批墙钟 ≈ Σ 各工具 self_elapsed（SUM），而非 max`（例：16199+12410=28609、墙 28630；2210+2251=4461、墙 4487；4966+1173=6139、墙 6169）；同批 `tool.call` 成组齐发（call_spread 2–11ms）、`tool.result` 批末同刻落账（res_spread 3–17ms）。→ **执行呈串行语义、结果成批落账；未观察到工具并行重叠**（若并行，批墙应≈max）。

> 衍生杠杆（属运行时实现面，非「通讯」）：若对**互不依赖**的调用做真并行，可把该批工具耗时从 Σ 压到 max（如 28609→16199ms）。

### 10.6 「通讯加速」的现实边界（用数据说话）

- **不改 HTTP/SSE 传输层**——落账已是毫秒级（~11ms/次），没有可省的传输税。
- **可省的只有「turn 次数」与「每 turn prefill」**：
  - **减少往返次数**：同一条 assistant 消息**批处理独立调用**（一个 turn 发 N 个 call，一个 turn 消费 N 个结果）→ 省的是**模型 turn**（每省 1 turn ≈ 省 0.7–3.9s）。注意：因工具串行，批处理**不等于**工具加速，只省模型 turn。
  - **避免全仓盲扫 / 先 glob·list / narrow·include**：直接削的是 `tool_exec`（P1 的 5 次空转全仓 grep 白耗 ~60–90s）与随之的 turn 数。
  - **收缩结果 / 提示缓存**：降每 turn prefill（本批 prompt 已到 13 万 tok，靠 cache.read 撑住 TTFT ~0.9s；结果收缩可再降）。
- **不能消除 provider 的 0.7–3.9s turn 延迟**（`latency` 中位 1316–3993ms、`ttft` 中位 ~870–951ms）：这部分是模型侧，随 turn 数线性叠加，只能靠「少 turn + 缓存」稀释。

### 10.7 增强项与预期效果

| 线 | 增强项 | 针对 | 预期效果（据本数据） |
|---|---|---|---|
| A 线 | `scan_incomplete / message`（超墙/超预算改为早期明确回执，不静默） | P1 全仓盲扫空转 | 省掉 5 次全仓 grep 的 ~60–90s `tool_exec` 与相应 turn |
| A 线 | 批处理 hint（独立调用合入同一 assistant 消息） | 模型 turn 次数 | 把 1.88 tools/turn（q3a）往更高推；每多合 1 call 省 ~1 个 turn（≈2.4s） |
| A 线 | 可选全仓 grep 预检（先估值/计数再决定是否开扫） | 20s+ INCOMPLETE 空转 | fail-fast 去 P1/P7 的 20s 级白耗 |
| B 线 | UI 显示每步「工具耗时 vs 模型 turn」 | 归因可见性 | 人/agent 不再把 turn 延迟误读为「工具慢」，策略更少盲扫 |

### 10.8 残余（本复核未闭合）

1. **provider turn 延迟**：0.7–3.9s/turn 属模型侧，未消除；仅靠少 turn + 缓存稀释。
2. **内容索引未建**（WFTS 设计边界）：无法在 20s 内给可信 ABSENT（沿用原报告未闭合项）。
3. **跨会话/跨断面未测**：本次仅同一日同一机断面（与原 §五 M5 同限），「1.9s」的跨断面可迁移性仍未证。
4. **批内串行 vs 真并行**：本复核只观测到「串行语义」；是否能安全并行、并行后收益，需运行时侧另测（不在本复核范围）。
5. **附带观察（需对账，未归因）**：原报告 §二「各叶 elapsed 49.6/66.2/92/125s」与真值库 `created→updated` 墙钟「83.7/72.6/121.8/151.5s」不一致（疑为「叶自报活跃时长」vs「会话全程 span」口径差），**归因未定**，列为本复核附带未闭合项，不改原时间账结论。

### 10.9 三段交接

- **(1) 工程过程**：只读查询真值库事件流 → 还原 turn/tool 时序 → 对 4 检索叶 + 2 核验叶做逐段分解（model_latency / tool_exec / landing）→ P5 精确打点 + payload 相关性 + 批内串行判定 → 落证据包并追加本节。
- **(2) 交接状态**：**未闭合**（复核性质，不宣称修）。已证 = P5/P6 归因更正、落账毫秒级、批内串行、payload 非主因；未闭合 = §10.8 五条。
- **(3) 最终结果**：关键数字 = 103 次调用 / 57 turn / Σmodel 250,044ms / Σtool 178,620ms / 落账合计 1,121ms（≈11ms/次）；P5 35KB = 333ms 工具 + 3,948ms 模型 turn；P6「1.9s/调用」= 模型 turn 级（非网络）。证据 = `comm_analysis_20261208_190952/`。

> §10.1 已更新 post-fix（见下）。

## 10.1 追加：只读工具批并行化已落地（post-fix）

> **性质**：post-fix 追加复核（只读）。上文 §十 的「批内串行 / 非真并行」是 **pre-fix** 观测；E 线已落地只读工具批并行。**不改 §一–§十 原文**；本节**不自闭合**。
> **证据**：变更档 `.trae/documents/20261208_模块i_工具批并行.md`；度量 `tool_parallel_20261208_192029/`；实现 `modules/模块i_EurekaProkaryon/session/execution.py`；本复核 `comm_analysis_20261208_192228/POSTFIX_REVIEW.md`。

### 10.1.1 pre-fix vs post-fix 范围（时间边界）

- §十 的样本取自真值库 **2026-12-08 18:50–19:05**，早于变更档时间戳 **19:20:29** → 其「批墙 ≈ Σ self_elapsed、非真并行」是 **pre-fix 观测**，在新实现下**仅对混合批仍成立**。
- **post-fix**（`execution.py`）：**仅当** 批内 `len>1` 且**全部**工具 ∈ `{glob,grep,list,read}`（`PARALLEL_SAFE_TOOLS`, `:284`）且 `EUREKA_TOOL_PARALLEL` 开 且 `MAX>=2` → `ThreadPoolExecutor` 并行（`:2690-2808`）；**含 bash / write / edit / patch / task / question / skill 的混合批整批顺序**（逐字保留原路径 `:2701-2723`）。

### 10.1.2 before / after 数字（合成 + 真实理论）

合成两慢安全工具（sleep 0.6s + 0.4s，模拟 I/O 等待；`measure_result.json`）：

| 模式 | tool_span | max_active | turn_wall | worker 线程 | RSS |
|---|---|---|---|---|---|
| before（`EUREKA_TOOL_PARALLEL=0`） | 1.001s（=Σ） | 1 | 1.0974s | 主线程（峰值 7） | ≤39.5 MB |
| after（默认并行） | **0.6005s（=max）** | 2 | **0.6328s** | tool-par_0/1（峰值 9） | ≤39.6 MB（+0.1） |
| 节省 | **0.4005s** | — | **0.4646s** | +2 | — |

真实（本复核用 `decomposition.json` 亲算，独立于变更档）：
- 变更档引用的真实批 `grep+grep selfsum=28609 / max=16199` —— **两工具均 grep（安全集合）→ post-fix 可并行**；理论墙 ≈ **16.2s**、省 ≈ **12.4s**，与变更档一致。
- 6 会话多工具批共 **50 个**：**40 个 all-safe（现可并行）/ 10 个混合（含 bash/skill → 仍串行）**；40 个 all-safe 批 `Σ(selfsum−max)=31550ms≈31.55s`（= 并行化对这 6 会话工具墙的**理论上界**回收）。

### 10.1.3 GIL 边界 / 安全边界 / 开关回滚

- **GIL**：收益主体是 **I/O 等待重叠**（磁盘/遍历）；纯 CPU 的匹配段仍受 GIL 竞争，真实回收落在 `[max, Σ]`（合成 sleep 因纯等待近完美重叠 = Σ−max；真实以 I/O 占比介于两者间）。
- **安全边界**：worker 只算 result，**不写事件 / 不写缓存 / 不 append**（`_dispatch_tool_safe:2810`）；缓存命中在主线程解析；结果按 `calls_to_run` **原序回填**（`results_by_pos`→`executed`，消息顺序稳定）；单工具失败隔离（`tool_dispatch_exception`，不影响同批其余）。
- **开关 / 回滚**：`EUREKA_TOOL_PARALLEL=0`（或 `EUREKA_TOOL_PARALLEL_MAX=1`）即时回顺序、零代码改动；默认开、`MAX=4`（钳 1..8）。
- **取消**：0.1s 周期查 `_turn_cancelled`，halt → 取消未启动 future；**运行中工具不可中断**（等自带上限：search 20s / 子进程 kill）。

### 10.1.4 「通讯加速」结论更正

- **网络 / SSE 仍不是瓶颈**（§十：结果落账 ~11ms/次，无传输税）——本改动同样不碰 HTTP/SSE。
- **真正的隐藏缺口 = 批内工具串行**（pre-fix 批墙 = Σ）：已用**安全只读并行**消除（安全批 Σ→max）。这是 §十 未覆盖的「工具执行侧」加速，与「减少 turn / prefill」是两把正交的刀。
- **模型 turn 0.7–3.9s 仍由 provider 决定**，本改动不触及；减 turn 次数靠 **batching hint**（同 assistant 消息批处理独立调用），与批内并行**可叠加**。

### 10.1.5 与 P0 / scan_incomplete 的关系

- 并行**不改变 WPD 三态 / 完备性语义**：各工具独立算 `coverage/state/claim`，互不感知；结果**原序回填**，顺序与 before 一致。
- `scan_incomplete/message`（A 线）**逐工具生效、与批内并行正交**；并行不吞、不改其回执；不触碰 **P0 假 ABSENT** 的 pattern 判定路径。
- 唯一变化面 = 工具**墙钟**（Σ→max）；P0 缺陷、`ok/state` 语义均不受影响。

### 10.1.6 残余（未闭合）

- **混合批仍顺序**：含 bash/write/edit/patch/task/question/skill 的批不并行（按设计）。
- **长工具不可中断**：halt 时运行中工具不可强停，等其自带上限。
- **GIL**：纯 CPU 段仍有竞争；收益以 I/O 重叠为主。
- **模型 turn**：0.7–3.9s 由 provider 定，本改动不影响。
- **内容索引未建**：与并行无关，仍不可 20s 内可信 ABSENT。
- **度量口径**：合成为 sleep、真实库为理论 `max` 上界；**未见真实 post-fix 活测断面**（待独立活测证实端到端）。

> §10.2 已补 post-fix 活测（见下）。

## 10.2 追加：post-fix 活测（P0 / 不完整说明 / 批处理）

> **性质**：post-fix **活测追加**（只读核对）。依据 `test_reports/search_capability/live_retrieval_20261208/final_live_addon_20261208T192953/`；本复核**直读原始** `judge.json` / `case_result.json` / `raw_frames` 重算关键字段（见 `comm_analysis_20261208_193604/POSTFIX_LIVE_REVIEW.md`）。**不改 §一–§10.1 原文**；本节**不自闭合**（待人类 [V]）。本节即补上 §10.1.6「未见真实 post-fix 活测断面」这一残余。

### 10.2.1 新栈起栈（加载 19:xx 代码）

- 重启前核 owner **pid 31636 @19:07:51**，早于三处代码 mtime（`builtin_tools.py` **19:10:49** / `prompt_assembly.py` **19:10:55** / `execution.py` **19:18:29**）→ 旧核未加载；经 `start_dev --stop`（精确 PID/端口）→ `start_dev --json` 新起。
- 重启后核 **pid 18724 @19:30:36**（`reused=false`），**晚于**全部 mtime → 加载 19:xx 代码；桥 19108 / vite 34712 / electron 18256（CDP 9333·API 23334）/ HSG 30860。
- 健康全 200：核 `/healthz`、桥 `/healthz`(kernelChannel=up)、vite、CDP `/json/version`、桥 `/api/madoka/state`（核无此路由 404 属正常）。
- 会话 `workspace_root=D:\eureka_agent`、model `deepseek-flash`、`terminal=completed`（terminal metadata 亦确证根目录）。

### 10.2.2 P0（花括号 pattern）— PASS

会话 `ses_shgk4hhbcyk3a6ecak4kbgsx`，`glob pattern=*{会议,纪要}* path=.`（`pattern_verbatim=true`）返回：
`ok=false` / `error_code=unsupported_pattern` / `state=INCOMPLETE` / `claim=no_match_not_proven` / `next_action=narrow` / `scan_incomplete=true` / `coverage.path_complete=false` / `content_complete=false` / `stop_reason=unsupported_pattern` / `message` 非空 / `scanned_files=0`。
→ **假 ABSENT / trust 已消除**，不再误报「不存在」；明确「未执行扫描 ≠ 不存在」。

### 10.2.3 不完整说明（无 include grep）— PASS

会话 `ses_hhokn2aqnhl4osbpfqc726en`，`grep pattern=宣发 path=test_reports`（无 include）返回：
`state=INCOMPLETE` / `scan_incomplete=true` / `next_action=continue` / `coverage.path_complete=false` / `stop_reason=budget` / `match_count=0` / `scanned_files=20000` / `message` 非空。
→ budget-incomplete 如实：`message + scan_incomplete + path_complete=false` 同时出现，未扫完诚实标注；`next_action=continue`（有 resume）为合法非-trust 值。
> 口径：`content.elapsed_ms=11061`（工具内部）；REPORT 记外测 `≈15003`（含往返）——不同口径，非矛盾。

### 10.2.4 批处理（同一 assistant 消息两独立调用）— PASS

会话 `ses_kudectmuyfs7m72hf4dz62oc`，本复核直读 `raw_frames/batching_kernel.jsonl`：

```
t=3.7131 ASST(msg …g5sk2kza)
t=3.7145 CALL grep  call_00  (governance_submit @ modules)
t=3.7149 CALL glob  call_01  (*.md @ .)          ← 同 msg，Δ=0.38ms
t=4.3993 RES  grep  call_00  (content.elapsed_ms=798)
t=4.4568 RES  glob  call_01  (content.elapsed_ms=32)
```

- **同批 = 硬证据**：两 `tool.call` 共享 `message_id`、Δ≈0.38ms，且均在任何 result 之前。
- **并行 = 软证据**：批墙 `4.4568−3.7145 = 742.3ms`；`self_sum = 798+32 = 830ms`；`overlap_ratio = 830/742.3 = 1.118 > 1`（重叠迹象）。`max_active` **非直读**，由同刻双 call + overlap **推断 ≥2**（`execution.py` join-then-append-in-order 亦与「结果批末同刻落账」一致）。
- **结论**：模型把两个只读发现工具并入同一消息并同批执行（并行 live 已达；按契约并行不强制成功）。

### 10.2.5 新代码加载的行为级三角

`builtin_tools.py`(19:10) → P0 返回 `unsupported_pattern/INCOMPLETE/scan_incomplete`（旧=假 ABSENT/trust）；`prompt_assembly.py`(19:10) → eureka 把两工具并入一条消息（`DISCOVERY_BATCHING_HINT` eureka-only）；`execution.py`(19:18) → 同批两读工具时间重叠（overlap_ratio 1.118）。

### 10.2.6 残余（如实，未闭合）

- **R1**：incomplete 仅覆盖 **budget 路径**（扫 20000），未采 `complete` 样例（非必需，字段诚实）。
- **R2**：批并行 `max_active` 为**推断非直读**；`overlap_ratio` 因工具极快而**粗**（软证据）。
- **R3**：create 响应未回显 `workspace_root`(null)，但会话 terminal metadata `workspace_root=D:\eureka_agent` 确证正确。
- **R4（文档偏差）**：本单栈 `start_dev --stop` 会随 dev 树一并停核/桥/HSG（它们在本实例树内）；STARTUP 文本称「永不杀核/共享桥」——因本环境**无独立 bridge/HSG guardian 树**，表述与实际有偏差；未影响他栈。
- **R5**：模型配合的并行 live 已观察到（非强求项）；**不自闭合**，待人类 [V] 验收。

> 本节与 §10.1 的关系：§10.1 的「安全只读批并行」是**代码/隔离度量**层；§10.2 是**真实默认栈的端到端活测**层（P0 + 不完整说明 + 批处理三项均 PASS）。二者合读：并行不改变 P0 三态 / 完备性（§10.1.5 已述，§10.2 P0/incomplete 实证）。

> §10.3 已补 R1/R2（见下）。

## 10.3 追加：R1 同族残余修复 + R2 澄清

> **性质**：post-fix 追加复核（只读）。依据 `r1_fix_20261208/`（A 线改前/改后）、`verify_r1_20261208_195436/`（V5 独立复核）、变更档 `20261208_模块i_文件发现WPD_WFTS.md` §「R1 同族残余」（:399-426）；本复核**直读原始** `probe_output_utf8.log` / `pytest_*.log` / `red_probe_independent.log` 重算（见 `comm_analysis_20261208_200826/POSTFIX_R1_REVIEW.md`）。**不改 §一–§10.2 原文**；本节**不自闭合**。

### 10.3.1 R1：fresh manifest 分页「FOUND 却 trust」— 已证实并修复

- **旧行为（pre-fix，已证）**：`_apply_claim(path_complete=True, has_more=True, has_witness=True)` → `scan_incomplete=false` / `next_action=trust` / `message="找到匹配（扫描完整）。"`——把「分页未取完」误当「完整」并劝 trust。
- **根因**：`scan_incomplete` 未并入 `has_more` / `truncated`（分支不一致：fresh manifest 分页走 trust，`*[AR]*.md` 走 walk `path_complete=false` 看似正常）。
- **修复**：`scan_incomplete = (not path_complete) or (not content_complete) or bool(has_more) or bool(truncated) or state==INCOMPLETE`；`FOUND && scan_incomplete` → `continue`（有 has_more/resume）否则 `narrow`（**只要 has_more/truncated 绝不 trust**）；`ABSENT complete` → `trust`；`INCOMPLETE` → continue/narrow。`_claim_message` 增 `truncated` 参数区分「分页/截断」/「扫描不完整」/「完整无匹配」。
- **V5 独立 probe 实证**（`probe_output_utf8.log`）：`paged→FOUND/scan_incomplete=true/continue`、`truncated_no_more→narrow`、`FOUND_partial_no_more→narrow`、`ABSENT_complete→scan_incomplete=false/trust`、`INCOMPLETE_zero→narrow+message`；`_run_glob` fresh manifest page1 与 `[!A]`/`[AR]` charclass page1 → 均 `continue`。

### 10.3.2 数字（V5 独立复核）+ 方法学前提

- 新测试 `test_search_claim_completeness.py`：**9 passed**。
- V5 搜索集：**170 passed**（V5 取更广集；A 线自跑 162）。
- 全量 session（wall270）：**1214 passed, 1 skipped**（219.43s）。
- **方法学前提**：默认 **120s 整轮墙**下全量 session 于 ~29% 中断（`full.log`/`full2.log` 仅 452B、无 summary，疑 **exit 98**）；**须 `EUREKA_TEST_WHOLE_WALL_S=270`** 才能跑完 1214——属方法学前提，非产品失败。
- 红先证（`red_probe_independent.log`）：注入 legacy `_apply_claim` 后 `paged` 与 `truncated_no_more` 两例 **RED**（trust/scan_incomplete=false），其余 GREEN → 判据非恒真、可红。

### 10.3.3 R2 澄清：grep 花括号是 Python regex 语义，非假 ABSENT

- `grep {会议,纪要}`：`{` 为字面/非法量词，作 pattern 即 0 命中 → `ABSENT/trust`（V5 `5a`）——**语义正确，不是假 ABSENT**。
- `a{2,3}`：合法量词，**不被误判**为不支持（V5 `5b` 走正常完整搜索 → ABSENT 无匹配，而非 error）。
- 修复**仅在 grep 工具描述加一行提示**（`NOTE (regex, not glob): … for alternatives use (a|b)`），**不改行为**。→ 与 §4 P0（glob `{}` 假 ABSENT）区分：P0 是 glob brace-expansion 缺陷；R2 是 grep 本就 regex、语义无误。

### 10.3.4 残余（如实，未闭合）

- **共享栈仍是 R1 前代码**：代码修复后**未擅自重启**共享核/桥（避免影响他路），需**跨线协调**后重启方可让运行栈生效。
- **list/summary manifest 快路无显式 `has_more`**：本轮按 `_apply_claim` 统一，后续新增查询快路须保证调用前 `has_more/truncated` 已就位（本 bug 根因）。
- **变更档 `related_files` 已补**（含 `test_search_claim_completeness.py`，本复核读 :5-12 确认）。
- **`public/` 零改动**仅能靠写面交叉印证（无 git 基线可 diff）。
