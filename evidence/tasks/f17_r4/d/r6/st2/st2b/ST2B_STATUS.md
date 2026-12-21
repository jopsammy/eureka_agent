# F17 R6-St2b 深化轮 STATUS（渲染成本攻坚：增量渲染 + 环境 churn + 判据复验）

> 更新：2026-10-07 19:35（定稿）
> 变更档：`.trae/documents/20261007_模块0_F17R6St2b渲染成本攻坚.md`；证据：本目录 + `../`（ZB19/20/21 卷宗与分析）+ `D:\eureka_agent\test_reports\f17_r5\st2b_*`（回归）
> 状态：**未达标（深化已推进两项主路径；下界未证——残余链已具名，呈主线程定下一轮）**

## 1. 本批实施（产品默认 = 修复态；旗标可退）

| 项 | 落点 | 内容 | 实测 |
|---|---|---|---|
| ① 渐进 markdown 块边界切分（增量渲染） | 新件 `pages/home/Markdown/segmentSplit.ts` + `Markdown.tsx` 分段渲染（`StableMarkdownSegment` memo：逐字相等 ⇒ 完全跳过重解析） | 仅空行为界（CommonMark 块边界）；围栏内/列表-引用延续/引用定义-脚注 ⇒ 保守回退；旗标 `featureFlag.segmentedMarkdown`（默认 ON，off=消融） | mdheavy：Markdown 全量 parse 34.5ms → **8ms**（ZB19）；单块长文本无界可切（inherent，登记） |
| ② 环境 churn 定位与处置 | `useBridgeBaseUrlSync` no-op 门控（+探针） | 4s poller 同值不派发（原无条件派发 ⇒ runtime 新对象 ⇒ 全体 useRuntime 订阅者随拍重渲染） | 已落地；契约测试（口变收敛/失败关闭）全绿 |
| ③ 探针补强（零产品） | hook：per-component **self-time**（actualDuration−Σchildren）+ seeds + 空闲 churn（dispatch×提交） | — | 见 §3 分解 |

## 2. 三列判据表（改前 / St2a / St2b）

| 指标 | 改前（St1a 基线） | St2a | St2b（ZB19/20/21） |
|---|---|---|---|
| 扇出（dispatch 提交 MB 数） | 4~5（全量） | 3（a2_off 对照 5） | 3（同；a2_off 5） |
| root_ms | 125~252 | 31~105 | **21.7~52.2**（ZB19 21.7 / ZB20 52.2 / ZB21 41.2） |
| mut_dt（census） | 227~350 | 69~134 | **46.5~78.7**（ZB19 46.5 / ZB20 78.7 / ZB21 68.8） |
| u2m_p50 | 157~293 | 94~153 | 106~122（ZB19） |
| 节奏 p95（主判据 ≤16.7） | 297~2173 | 378~1638 | **524~2478**（ZB19 r2 924〔n_act=4〕/ r3 2479；**未达标**） |
| drain_tail | 525~1374 | 233~2022 | 242~524 |
| longtask/轮 | 23~40 / Σ8~11s | 6~84 / Σ1.0~9.3s | **19~50 / Σ2.0~4.6s**（ZB21：r2 19/1959/max215；r3 50/4609/max231） |
| 帧拍 raf p95 | 9~11.6（120Hz） | 3.9~166 | 待判（ZB21 卷宗；流式重轮仍有停摆登记） |
| burst 容量（60 paced）/跳 | ~156~185ms | ~97~165ms | **90~97ms**（ZB19 90 / ZB20 97 / ZB21 94.6） |
| 平仓 | 无 | 实现+单测绿 | 同（live 计数仍未接探针——登记） |

## 3. 剩余成本分解（self-time，ZB19/20）

- **dispatch 提交组成（含 ambient 骑乘）**：`Tooltip 10~12ms + Trigger 7~9 + Dropdown 8.6 + styled.div/fn 6~7 + SessionItem 4.7~8.7 + Draggable/VirtualizedRow ≈ 10~20ms` + 消息面（`Markdown 5~34 + MessageMenubar 2.7`）——**侧栏组件（会话列表 Tooltip/Trigger/VirtualizedRow/Draggable）骑乘占提交 40~60%**（ZB20 SELF_TOP 逐项）。
- **空闲 churn（8s）**：**零派发、30~31 提交、单次 root 0.2~0.3ms**——空闲无风暴（此前的「5~8 commits/s 千级纤维」口径由 alternate-skew 与 `flags` 残留污染造成，didRender 修正后证伪；如实登记口径更正）。骑乘组件（VirtualizedRow/Tooltip/Draggable）存在**组件内部节拍**（无 dispatch 的微提交）。
- **分段消融（SEG_ABL）口径更正**：ZB20/21 的 SEG ON/OFF 单对为**无效对照**——两次 measure 派发的内容相同（base→mdHeavy 已由前一段完成 ⇒ OFF 测的是「同内容再派发」），muts 差异（240 vs 994）系平滑流队列状态；**不作为判向**（如实登记，器械教训：消融对照必须保证「变因唯一」）。分段机制有效性以：①单测 S1~S6（等价/安全）②ZB19 md 行 Markdown self-time（mdheavy 8ms vs 单块 34.5ms）为准。
- **单块长文本**：`a×6000` 无空行 ⇒ 不可安全切分 ⇒ tail=全文 ⇒ 全量 parse（34.5ms）——**inherent 到块边界切分法**（下一级需句级/流式 AST，属新路线，登记）。

## 4. 主判据差距与残余链（未证下界，具名）

- 60Hz ⇒ 单跳 ≤16.7ms；St2b 实测单跳 46.5~97ms（census mut_dt / burst 容量）——**差距 ~3~6×**。
- **残余链（按占比）**：①**侧栏骑乘**（提交 40~60%）——骑乘订阅/触发源未定位到根（空闲零派发 ⇒ 组件内部节拍；VirtualizedRow/Tooltip/Draggable 内部 timer/observer 嫌疑），**下一轮第一刀**；②**单块长文本全量 parse**（inherent，需新路线）；③消息面剩余（Markdown 尾段 + menubar + React 提交基线 ≈ 10~25ms）；④平仓/节拍组合。
- **本轮未穷尽项（不做不可达断言）**：骑乘源定位与治理（①）、单块尾处理新路线（②）、将 per-tick 预算与平滑流节拍显式联动的节拍方案（④）。

## 5. 红线复核

- 视觉语义：分段对照单测 S1~S6（含 HTML 等价，块间空白归一）全绿；**S6 等价基于 gfm 基准语料；全插件集（math/raw）下边界条目（跨段引用定义等）已由保守回退规则排除**（含引用定义/脚注即不切）。
- 不反压源：桥 trace 全档归档，无丢帧/反压证据；核事件密度未见变化。
- 无产品可见行为变化：分段输出 DOM 等价（块间空白节点差异为视觉惰性，登记）；poller 门控仅去冗余派发。

## 6. 回归（终版，全绿）

- combo 12 件（含新增 segmentSplit 6 例 + useBridgeBaseUrlSync 2 例 + MainTextBlock）：**114 passed / 13 skipped**（exit 0）
- thunk 目录：**60 passed / 3 skipped**（exit 0）
- browser（真 Chromium）：**6 passed**（exit 0）
- typecheck：**web 0（×2 轮）/ node 0**；lint（St2b 全改件）：**0**
- 红先证：segmentSplit S1~S5（安全守卫）+ S6（HTML 等价）；CF2/St2 判据族沿用（RED 恰反事实）

## 7. 未决项

① 骑乘源定位（VirtualizedRow/Tooltip/Draggable 内部节拍 → 归因 + 门控）；② 单块长文本 tail 新路线评估；③ live 平仓跳数探针（延续）；④ 委派轮可见面过滤（延续）；⑤ 别名挂载（延续）；⑥ SEG 消融需多对样本定论（当前单对噪声）。
