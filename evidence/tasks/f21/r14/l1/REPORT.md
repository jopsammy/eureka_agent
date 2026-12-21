# F21 R14 L1 案1（diff 语义）调查报告

**1 机制实证**：live sessionDiff 该会话 9 条中，资本论=`added`/diffable=true；快照 readFile=NOT_FOUND（文件晚于基线捕获 2.4s 创建）。链路：added→openDiffEntry（IdePanel.tsx:610-611）baseline=''→Monaco original=空(1 行) vs current(707 行)；Monaco 真算法复算=1 处差异、+707 −1，与「全绿+顶上一红」吻合。⇒ 会话内新建文件，后续一切修改永远呈「vs 空」全绿。

**2 只改第三章轮工具链**：11:56:03 指令→11:56:06 `edit` 局部替换（old 140→new 1441 字符，存核）；前态=11:54:22 write（1307 字符）。后续轮：temp 草稿 write（存核）+ bash 合并落盘（无载荷，可由 partA/B 重建）+ 6 笔打磨 edit。

**3 修订源盘点**：

| 源 | 前态可用性 | 结论 |
|---|---|---|
| (a) 基线快照 | 无 | 文件创建晚于捕获 |
| (b) 核 DB/核 API（:4096、U0 桥 /message） | write/edit 载荷全文（桥实证 15 条；可重建全部 4 版） | 核域，产品侧无通道 |
| (c) 主进程 watcher 帧 | 带变化后新内容、零留存（只存指纹） | 不可回溯 |
| (d) 渲染层 store | 仅最新、覆盖无史 | 不可回溯 |
| (e) Dexie/agents.db | 820 blocks 中 tool=0；消息行=0 | 零持久 |

⇒ 产品侧无现成前态，必须新建保留机制。

**4 选项**：A 主进程缓存「最近一次变化前内容」—成本低，多轮写后失真；B 轮边界快照（runBeforeFirstPrompt 每轮已触发）—B1 轮起点 vs 当前／B2 轮起点 vs 轮终点=该轮净变化，最符期待（第三章轮→仅第三章红绿），成本中+s0601 MINOR；C 保留基线语义+added 标注「本会话新建」—最省零契约；D 渲染 edit 修改点（U0 桥载荷）—精确但 bash 缺口、成本高。

**5 推荐**：C 立即 + B2 为目标（含 A 帧留存作底座）；D 列远期。BFS 2000 截断：清单覆盖不全（本例 added 主因=创建晚于捕获，非截断）；B 按 fs 帧 dirty-set 逐路径留存可解耦；登记「清单窗口≠快照覆盖」。

**待决**：①基准=轮（B）or 最近变化（A）？②B2 净变化口径？③授权 s0601 MINOR？④快照预算（32MB/256KB/会话）？⑤added 停自动开 diff（C 配套）？

证据（原始 JSON/脚本）落 `test_reports/f21/r14/l1/`：p1 live sessionDiff、p1b DOM 态、p2abc 核时间线全文、p3/p7 持久反证、p4/p8 载荷实证、p5 Monaco 复算、p6 清单+edits 全文。未触产品代码、未重启/杀进程。
