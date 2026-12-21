# F21 R15 修复批 Lane R15V：修复后通道 B（机制活测）终验报告

> 任务：修复批 live 验证（通道 B 机械活测）——六断言终验 / 子会话冷开 / 切会话延迟 / 回归抽查 / 器械自检+红先证。
> 环境：dev pid 17176（18:00 起）· vite 5173 / CDP 9333 / 核 4096 / 桥 8770 · 2026-10-11 18:07~19:06。
> 纪律：§4.13（CDP / 原生 setter 注入 / 器械自检 / 红先证）+ §4.16（无窗、单跑有界 deadline、收尾清理、不重启 dev、不杀核/桥）。注入配额 1/1 使用（已用）。
> 结论一句话：**修复面全部验证到位（主/子会话六断言终态全绿；D1/D2 修复实证；子会话冷开 42/78ms 出现加载演出；切会话 130-138ms；md 首开 44-190ms 出内容；§5.5 洪泛 5000×+ 降幅）；但发现 1 个可复现残余缺陷（tab 切换冷挂载路径不拉核快照 → 主会话历史缺席）与 2 项未覆盖面（详见 §八/§九）。**

---

## 一、主会话六断言终验（核心）

### 1.1 运行 1（`main_v`，18:29:28；重启后 reload 冷开的会话）

| 断言 | 结果 | 关键数字 |
|---|---|---|
| SELF 器械自检 | PASS | DOM 命中 5 / store 可达 / 锚点重叠 5 |
| A1 完整性 | PASS | 5 单元 0 缺项（D1 修复：`msg_129f07330` 890 归一字符已落 store） |
| A2 store 序 | PASS | 5 单元 0 失序 |
| A2 dom 文本序 | FAIL* | 1 单元失配*（`msg_129ed0015001`：truth 6 段 / dom 1 段，missing idx 0-4） |
| A3 正确性 | FAIL* | 15 部件 5 失败*（全部属该单元；归因「缺失层=DOM」） |
| A4/A5/A6 | PASS | A6 尾窗：`msg_12a14fed8` 488 字符尾 60 存在（D2 修复实证，ratio=1.0） |

*「FAIL」性质：**折叠组盲区（判据适配缺口，非产品缺陷）**——该单元（turn-3）为完整回合，渲染层按设计将中途步骤（含 5 段中间文本）折叠入 `ant-collapse` 组（组头「3 个工具调用 · 2 次思考 · 1 条消息」等，惰性渲染），仅末段 890 字符正文展开。机制 `collapse` 分类优先于 `text` ⇒ 组内文本不可达。

**展开态复验（决定性）**：EL.click 展开 4 组 → 组内 5 段文本俱在，经 m3 归一管线逐段对账 **5/5 全绿（ratio=1.0 / sim=1.0 / head/tail ok）**（`out/group_inner_recon.json`）。⇒ 产品渲染正确；m3 A3/A2-dom 需增「组内文本预期」适配（组头已计「K 条消息」），标 §八-2。

### 1.2 运行 2（`main_v3`，19:04:54；含注入新回合后的状态）

**VERDICT: PASS 全绿**——SELF PASS（DOM 5 / store 12 / 重叠 5）· A1 6 单元 0 缺 · A2 store 0 失序 · A2 dom 0 失配 · **A3 17 部件 0 失败** · A4 0 重复 · A5 0 二重/卡链合法 · A6 尾窗 True · 唯一 WARN = `empty_block_render` 1 个（新回合空 `unknown` 块渲染为可见空 wrapper，W3 制品类，WARN 级观测）。
> 注：turn-3 已滑出渲染分页窗（NOT_RENDERED，合法），其组内正确性已由 §1.1 展开态复验锚定。

### 1.3 子会话对照（`child_v`，18:44:03；GN-004 `session_1791704857183_osnmstqll` ↔ `ses_ed611860effehgRbFtxi2eIzOv`）

**PASS 全绿**（SELF DOM 2 / store 2 / 重叠 2；A1~A6 全 PASS；store 2 msgs / 29 blocks；A3 ratio=1.0）。

---

## 二、子会话冷开（R15E 目标；两样本 + 旁证）

| 样本 | click→loading | loading 窗 | click→首内容 | 对账条（"已先呈现本地记录，正在与内核对账…"） | 互斥 |
|---|---|---|---|---|---|
| GN-004（18:43:17） | **78ms**（phrase「正在唤醒委派代理…」motion=full） | 333ms（584→917） | ~411ms（nMsg=2） | 917→942（25ms） | 全程 `data-agent-working`=0 |
| 3ovc924lh（18:59:10，v2 加固器械） | **42ms** | 268ms（557→825） | ~310ms（nMsg=2） | 825→829（4ms） | 同上，0 共现 |

- 旁证（dev log 18:43:17）：subscribe .743 → GetHistory .782（39ms）→ persistedCount 2 → envelope .807。
- 判据「指示器出现 ≤1s」两样本 PASS；**「零加载演出」问题消除**。
- 器械注记：样本 1 用 rAF 记录器（当时可见）；样本 2 强固化为 MutationObserver+interval+rAF 三通道（rAF 被后台节流至 ~4Hz，首版 GREEN 因 rAF 漏采判「当前不可判定」并拒发车——已按 §4.13 器械自检纪律拦截，未误报）。

---

## 三、切会话延迟（m1 手法，3 次）

| 跑 | 路径 | latActive（点击→侧栏高亮） | latContent | ltMax |
|---|---|---|---|---|
| s1 | 子会话视图→主列表项 | 349.3ms | 349.2ms | 345ms |
| s2 | 主→主（q40） | **138.1ms** | 472.3ms | 212ms |
| s3 | 主→主（q40） | **130.5ms** | 450.9ms | 208ms |

**对照 R15A 声称（357→150ms 级）**：主→主 **130-138ms 成立**；子→主（含退出下钻重挂载）349ms 级，为另一路径（单样本登记）。

---

## 四、md 文件点开（IDE 面板；R15A 目标）

| 跑 | 文件 | latPath | latFallback（=可读中间态源码原文首现） | ltMax |
|---|---|---|---|---|
| f1 | AGENTS.md（91KB 级） | 75.1ms | 75.1ms | 337ms |
| f2 | AGENTS.md（复跑） | 43.8ms | 43.8ms | 137ms |
| z2 | 资本论_读书笔记.md | 189.6ms | 189.6ms | 157ms |

首内容 44-190ms 可见（>20KB 阈值 → 先出可读中间态，idle 后解析替换）⇒ **无空白窗**；恢复至 current-note.md、面板收尾关闭。

---

## 五、注入回合端到端（1/1 配额，19:04:05）

- 注入（原生 setter + input + Enter，输入框即时清空）：核消息 22→24（user+assistant 落库）；回合 = thinking 16685 + 空 `unknown` + `main_text`「EUREKA-4096」(11 chars)。**模型未按请求格式回复**（thinking 尾自述 identity rule overrides）——属 L6 模型行为层，非本 lane 判定；渲染面：store `success` + DOM 完整（`main_v3` A3/A6 含该回合全绿）。
- **器械教训（已登记）**：首版完成判据「body 全文含 marker」被**用户消息回显**误触（假完成，立即退出）→ 修正为「末条 assistant 块文本 + 终态 status + 稳定窗」双锚。
- 视觉注记：19:05:09 单帧截图目视「EURE」（同刻 DOM 多抽样=完整 11 字符；19:05:50 复拍完整）——判为截屏瞬态，如实登记（§九-6）。

---

## 六、器械自检与红先证

- **m3 机制 SELF**：main_v / main_v3 / child_v **3 次全 PASS**（观测动作发生性成立）。
- **loading 判据红先证（两跑制）**：
  - RED = 点击**不存在会话**（`session_DOESNOTEXIST_NOPE`）→ J=FAIL(超时/未出现)，loading 恒 0（sideLoadingMax=0）⇒ 判据非恒真；
  - GREEN = 3ovc924lh 冷开 → J=PASS（42ms）。
- **器械自检闸**：v2 前置 Page.bringToFront + 焦点仿真 + lifecycle active + `visibilityState` + **MutationObserver 活性**（moFired=5）→ 达标才发车；rAF 活性低不阻断（多通道冗余观测，nSampled=95）。

---

## 七、R15BC 主进程面（旁证级）

- **§5.5 warn 聚合（B-4）实锤**：修复前 17:52-18:00 = **5,000-11,376 行/分** → 修复后 = **≤1 行/分**（18:45-18:51 各 1 行；19:01 1 行）。降幅 ≥5000×。
- 丢帧记录链（`takeDropRecord`/`$stream-drop-alert`/`markDirty`，C-2）：本窗口无「活动流期间离开视图」事件 ⇒ **未触发**（未覆盖面，§九-3）。
- C-1（末条消息 finish 证据）：注入回合正向路径演练（正常收口，无提前关流）；「中途步 `tool-calls` 不结算」误判路径需多步工具回合——本回合无工具（部分覆盖，§九-4）。
- 桥计数（收尾）：accepted 11442 / rejected 0 / queueDepth 0（无饱和）。

---

## 八、**【残余缺陷·红】tab 切换冷挂载路径不拉核快照**（本 lane 新发现，已复现）

**现象**：boot 于首页（#/）→ 点顶层「智能体」tab 首次进入 agents 视图 → 主会话冷挂载 → **仅 delegation carrier（1 条消息），其余历史全缺**；持续观测 ≥28s 无变化；点击重入同会话亦不恢复；页面 reload「直入 #/agents」则正常。

**复现步骤（19:01:41 精确复现；18:08:22 同日首现）**：
1. 页面 hash 归零（`#/`，首页）→ Page.reload；
2. 点顶层「智能体」tab（首批挂载路径）；
3. 观测：`store=1`（仅 carrier，createdAt=点击时刻）+ `dom=1`（仅委派卡）；
4. dev log：19:01:41.555 `ipc subscribe {main}` + `F19 R4a: view delegation restore emitted`，**无 `GetHistory called`**（对照 reload 直入路径：subscribe 后即有 GetHistory，10 条载入 ~8.7s）。

**证据**：`out/repro_tabswitch2.json`（store=1 卡死曲线）· `out/shot_stuck_main.png`（仅委派卡界面）· dev log 19:01:4x 段（subscribe 有 / GetHistory 无）· 对照 `v_reload_cold.py`（reload 直入正常）。
**影响**：真实用户从首页切「智能体」首开时可见「无聊天历史」（P1 级观感/正确性）。**修复归属**：渲染层挂载对账（R15F `sessionFlowIdempotency`/挂载 sync 面）后继批次；本 lane 只报不改。

---

## 九、未闭合项（如实登记）

1. §八 残余缺陷（tab-switch 冷挂载 no-GetHistory）——已复现，待修。
2. **m3 折叠组适配缺口**：A2-dom/A3 对 `ant-collapse` 组内文本判「缺失层=DOM」（假红类型）——建议机制增强：解析组头「K 条消息」把组内文本计为「折叠预期在场」或增展开态提取路径（craft 增强候选）。
3. R15BC 丢帧记录/dirty 链**未活测覆盖**（需受控「活动流中离开视图」场景）。
4. C-1「中途步 tool-calls 不结算」误判路径未完整覆盖（需多步工具回合）。
5. A4 WARN：1 个空 `unknown` 块渲染为可见空 wrapper（新回合，W3 制品类观测）。
6. 单帧截图「EURE」瞬态（DOM 同刻完整、复拍完整）——如实登记，像素级复验可留后续。
7. 主会话历史口径：本批 GetHistory persistedCount=10（核 22 msgs 中 10 条本会话），未入窗部分为分页/NOT_RENDERED 合法态。

---

## 十、证据文件索引（复算入口）

- 六断言：`out/check_main_v.json(_full)` · `out/check_main_v3.json(_full)` · `out/check_child_v.json(_full)`
- 组内展开对账：`out/group_inner_recon.json`（5/5 sim=1.0）
- 子会话冷开：`out/child_coldopen.json` · `out/redproof_loading_v2.json`（RED/GREEN + 器械自检）
- 切会话：`out/v_mini_switch_s1|s2|s3_*.json`；md：`out/v_mini_file_f1|f2_*.json` · `out/v_mini_file2_z2_*.json`
- 注入回合：`out/injection_tail.json` · `out/tail_watch.json` · `out/newmsg_dump.txt`
- 残余缺陷：`out/repro_tabswitch2.json` · `out/shot_stuck_main.png`
- 冷开恢复对照：`out/reload_cold.json` · 终态：`out/shot_final2.png`
- 脚本族：`v_*.py`（v_lib / v_poll / v_state / v_coldopen_main / v_child_coldopen / v_redproof_loading2 / v_mini_switch / v_mini_file / v_inject_tail / v_tail_watch / v_repro_tabswitch2 / v_restore 等）

## 十一、纪律合规

只读优先（唯一写动作 = 1 次注入 + 展开/点击导航）；不重启 dev、不杀核/桥、未 spawn 任何浏览器/重型进程；所有脚本内建 deadline（单跑 ≤150s）与有界采样；收尾：cdp_run.lock 已释放（实测 False）、页面恢复健康态（主会话 + 新回合完整渲染）、IDE 面板已关。
