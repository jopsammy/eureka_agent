# O4 互注核验报告——closure2「R4b_live: FAIL/检查」与 panel_closure PASS 的「两件均真」核验

> **Skill 调用声明（首步已执行）**：本核验第一步经 `skill` 工具显式调用 **`popper-sword-coding`**（2026-10-07，agent 会话内），并按骨架组织：①定标尺 = 把两个判定字符串的「复合判定式 + 器械门控」原文找出（先定「红/绿如何生成」，再看结果）；②布探针 = 观测面取「判定式脚本源码 + JSON faces + 运行日志 + 独立真值（agents.db / 主进程日志）」，基线取「reload 世界线 vs 无 reload 世界线」对照与「修复前 legacy 行数」；③证据勘察 = 逐行读脚本与 JSON，file:line 记录；④器械自检 = 按「观测动作发生性断言」核查五项自检是否足以证观测发生；⑤红先证 = 核查新增判据的「能红」证据（含 234228 的真实降级实例）；⑥收口 = 假红/假绿对抗分析后出「两件均真」结论与互注文本。核验对象 = 证据工件及其判定式（复核场景：声称的作出方 = 探针脚本与判定表达式，非被描写对象），全程**零进程操作**、只读不改（除本报告）。
>
> **任务**：F19 支线 Task 10.3（GN-004 观察项 O4 收口）。**核验范围**：`test_reports/f19_live/` 下 closure2 / panel_closure / e9r4b 系列证据与 `.trae/documents/20261006_模块0_F19R4嵌套呈现三缺口.md` §5.5b / §5.6（只读）的叙述一致性。

---

## 一、核验结论（GN-004「两件均真」成立）

| # | 声称 | 核验结论 | 关键依据 |
|---|------|---------|---------|
| 1 | closure2 的 `"R4b_live":"FAIL/检查"` = **未测量/需检查**，非产品失败 | ✅ 成立（并作精确化，见 §二/§五.1） | 判定式复合 else（脚本 L900-903）；expand 锚缺席 + 点击 TimeoutError（JSON L524-550）——展开腿从未执行 |
| 2 | panel_closure 的 `R4b_live=PASS` 为真（非器械假绿） | ✅ 成立 | 自检五项全 true + timeOrigin 22:27→23:00 实变 + 默认/展开差分量 + agents.db 三行独立真值（JSON L29-118） |
| 3 | e9r4b_summary 与三跑 PASS + 234228 不可判定的取代关系 | ✅ 成立（含一处版本漂移登记，见 §四） | 四份 JSON 时间序与判定式核验（脚本 L215-241） |

**一句话**：closure2 的 FAIL/检查与 panel_closure 的 PASS **不矛盾、两件均真**；前者是「该 run 未做 reload → 展开腿未测量」的器械口径，后者是「reload 世界线下 R4b 语义实测通过」。互注文本见 §六。

---

## 二、closure2 核验（`e9_nest2_live_closure2_20261006_230325`）

### 2.1 「FAIL/检查」的语义 = 复合判定 else 分支（未测量/需检查）

判定式计算原文（`e9_nest2_live_closure2.py:900-903`）：

```python
"R4b_live": ("PASS" if (_pd.get("L1_visible") and _pd.get("L2_absent")
                       and (_pd.get("expand_L1") or {}).get("expanded") == "false"
                       and _pe.get("L2_visible") and _pe.get("L2_depth") == "2"
                       and _pe.get("expand_L1_state") == "true") else "FAIL/检查")
```

该 run 的实际 faces（JSON L524-550）：

- `panel_default_assert`：`L1_visible=true`、`L2_absent=true`（**可测的默认态子项实测通过**）；但 `expand_L1=null`，且 `panel_default.expands=[]`（**DOM 中根本没有 `[data-delegation-expand]` 锚**）。
- `expand_click_err`：`TimeoutError: Locator.scroll_into_view_if_needed: Timeout 5000ms exceeded... waiting for locator("[data-delegation-expand=\"session_1791299027074_db..."`（L532）——点击动作从未发生。
- `panel_expanded_assert`：`L2_visible=false / L2_depth=null / expand_L1_state=null`（L546-550）——展开后的三个断言项全部因动作未发生而无值。

⇒ 复合式因「展开腿缺失」落入 else，输出「FAIL/检查」。**没有任何一条产品断言观察到错误行为**；同 run 内可测子项（默认态两项）反而通过。**正确读法 = 展开腿未测量/需检查（器械限制），不是产品失败**；从「判定证据强度」看，该字段只能支撑「部分测量（默认态✓ / 展开态未测）」，不能支撑任何产品红。

### 2.2 锚缺席为何属器械/数据源而非渲染缺陷（对抗性预答，详见 §五.1）

- 探针选择器形式无缺陷：同一 `[data-delegation-expand="{key}"]` 选择器在 panel_closure 中实测可用（同代码族、同锚族）。
- 面板组件语义（`cherry-studio-v1.9/src/renderer/src/pages/agents/components/Sessions.tsx`）：`hasChildren = parentKeys.has(entry.key)`（L271），`parentKeys` 来自**面板已载入条目集**（L255-260）；expand 开关仅在 `hasChildren` 时渲染（L560-564）。⇒ **面板数据源不含 L1 的子条目（L2）时，开关按设计不出现**。
- 本 run 为无 reload 流（页面自 22:27 起未重载；`panel_default` 呈现 L1 新行但无子孙数据）——R4b-1 的「全量子树」数据只在 reload 路径（change doc §5.1 R4b-1）；run 1 已把同型现象登记为器械缺口②（§5.5b L207：「面板 expand 锚未现（未 reload 数据源陈旧）」）。

### 2.3 同 JSON 内 R4a/R4c 的 PASS 项（核对）

- **R4c PASS**（JSON L708-722）：`reg_row_L1_s=0.80`、`reg_row_L2_s=0.41`、`block_L1_s=1.81`、`running_sampled=true`、`kernel_stable_in_window=true`（S9）；对照旧路径 15.83s / 26.98s。
- **R4a PASS（三面齐产）**（JSON L723-748）：L1 子视图 store 1 块 `done`、Dexie `agent-session:<L1 row>`=1、DOM `delegated_blocks=1`；decision 原文「核态对账：task 类子会话回合已收口（kernel idle）」。
- 运行例新鲜度（JSON L683-704）：`hot watch started`（22:55:54 / 23:02:42 / 23:03:41）与 `restore emitted`（含 23:04:00 / 23:04:13）为**运行期实证**，非 mtime 推断——支撑 R4a/R4c PASS 的代码在跑性。
- 自检（JSON L767-777）：`S1_connect / S4_kernel / S4_agents_db / S2_store / S5_session_A2 / S7_trusted_A2 / S_inject_A2 / S9_kernel_stable_A2 / S9_no_kernel_restart` 全 true。

---

## 三、panel_closure 核验（`e9_nest2_panel_closure_20261006_230039`）

### 3.1 器械自检五项全 true（JSON L29-35）

`S1_connect / S_reload_timeOrigin_changed / S_reload_nav_type / S_active_main / S_panel_anchor_n_gt0` 全 true。对应脚本语义（`e9_nest2_panel_closure.py`）：

- `S_reload_timeOrigin_changed`（L127）= reload 前后 `performance.timeOrigin` 实变；
- `S_reload_nav_type`（L128）= reload 后 `navigation.type == "reload"`；
- `S_active_main`（L135）= 激活主会话成功（点击 + store `activeSessionIdMap` 等待，L95-101）；
- `S_panel_anchor_n_gt0`（L147）= 面板条目锚命中数 > 0；
- `S1_connect`（L115）= CDP 附着成功。

### 3.2 reload 前后 timeOrigin 实变（JSON L43-52）

`before.t=1791296822377.8`（页面自 22:27:02 起持有）→ `after.t=1791298848873.2`（23:00:48.9），Δ≈2026.5s，`nav=reload`。⇒ **reload 观测动作确已发生**（直击 D-3a' 教训：reload 被静默吞掉则一切下游断言无效——本探针把该检查**接进 verdict 门控**（L182-183），reload 未发生不可能判绿）。

### 3.3 默认/展开断言 = reload 后的差分量（JSON L57-118）

- 默认态：L1 在场（depth=1）、`expand_L1.expanded="false"`、L2 缺席（`depths=["1"]`）。
- 点击 expand 后：`expand_click.ok=true`；L2 在场且 `depth=2`、`expand_L1.expanded="true"`。
- 独立真值：`db_truth` 三行父链（main → L1 → L2，JSON L9-28）与面板条目 id 一致。

### 3.4 它真测了什么（与「去重语义」的分工）

- panel_closure 实测的是 **reload 世界线下的 R4b 面板树呈现语义**：reload → 全量子树数据源 → 默认折叠（L2 缺席）→ 展开见孙辈（depth=2）。同 run 未涉及落库行数——**「reload-restore 落库去重」语义由 e9r4b 链覆盖**（§四）；两腿共享同一条链（child=`session_1791298564612_iceaqi15p`），共同构成 R4b 的 PASS 依据。
- 另有更早同型 PASS 佐证：`e9_nest2_panel.json`（19:47:48，自检五项同全 true、default/expanded 断言同型）——两次独立 PASS 均属 reload 世界线。

---

## 四、e9r4b 链核验（summary + 四跑）

### 4.1 总账与单元证据（`e9r4b_summary.json`）

单元红 4/4（`e9r4b_red1.log`）→ 绿 4/4（`e9r4b_final_unit2.log`）→ 消融 B 摘确定性键 4 红 / C 摘同身份收敛仅 T2 红（两修复点可分离）→ 回归 jsdom 219/219、browser 62/62（F18 受面 39/39）→ typecheck node/web exit=0。终态文件 SHA256 在 `e9r4b_sha256_postfix.json`（**本轮未逐位复算，见 §七**）。

### 4.2 四跑时间序、判定与取代关系

| 跑 | 时间 | 判定 | 自检关键项 | 行数观测 | 说明 |
|----|------|------|-----------|---------|------|
| 233932 | 23:39:32–23:40:36 | **PASS** | 全 true（该版无 `S_resub_c2` 键） | **2 legacy（22b12b81 / 8f726204）→ 1 确定性行**；c2 1→1 | 纯 reload 流；「2→1」= 去重收口首证 |
| 234228 | 23:42:28–23:43:36 | **当前不可判定（器械自检未过）** | `S_restore_emitted_c1=false`（c1 目标会话 restore 发射未观测到；fresh 仅旁会话 `0zwrq6w98`@23:42:45） | 行数无变化但该循环**未被采信** | 根因 = 主进程 `activeSubscriptions` 进程生命周期缓存早退 + 该版 c1 无 force resub；**被后续取代** |
| 000224 | 00:02:24–00:03:25 | **PASS** | 全 true（两循环均 force_resubscribe） | 1→1→1（确定性 id） | 探针迭代版；lint 消毒前 |
| 000720 | 00:07:20–00:08:28 | **PASS** | 全 true（两循环目标发射均观测到：00:07:50 / 00:08:19） | **1→1→1 稳定** | 终态代码；汇总认定的 verdict 依据 |

判定式（终态脚本 `e9r4b_live_reload_dedup.py:234-241`）：器械自检任一项 false ⇒ **先降「当前不可判定（器械自检未过）」**；自检全过才进入 `no_growth_c1(a1≤b1) ∧ stable_c2(a2≤a1) ∧ deterministic_id` → PASS，否则 FAIL。⇒ 234228 的降级是**机制性**的（自检未过即不得报绿），非人工裁量。

### 4.3 版本漂移登记（低）

233932 跑所用探针为早期版：其 c2 `fresh` 列表仅含旁会话而 `S_restore_emitted_c2=true`，且自检键集无 `S_resub_c2`——推定该版该检查口径较宽（非目标会话特定）。终态口径（目标会话发射校验、两循环 force resub）由 000224/000720 满足，**「三次 PASS」结论不受影响**；仅提示 233932 的自检语义不宜按终态脚本复算。

---

## 五、对抗性分析（§4.13 器械自检 / 窗口化断言视角）

### 5.1 closure2 的「FAIL/检查」是否可能掩盖真实失败？

**结论：不掩盖产品失败；但它也绝不是对该世界线的 PASS——准确语义 = 「默认态子项通过 + 展开腿未测（器械口径）」**。推理链：

1. 无产品断言报错：展开腿从未执行（locator 等待超时 = 观测动作未发生；§4.13「器械自检纪律」意义上，该腿无结论可言）。
2. 锚缺席可归因到数据源设计而非渲染缺陷（三支柱）：① `Sessions.tsx:271/560` 语义——无子条目则无开关；② 唯一「有子孙数据」的 reload 世界线两次实测锚均在（panel_closure + e9_nest2_panel）；③ run 1 同型现象已按器械缺口登记（§5.5b L207）。该三支柱之外残留 = 「无 reload 的 live 路径是否应把孙辈并入面板数据源」——**属 R4b 设计范围外（R4b-1 明示全长子树在 reload 路径），未测、未主张**（登记 §七）。
3. 反推矛盾检验：若把 FAIL/检查 读作「产品失败」，则必须假设「同一实现、reload 后正确、不 reload 时开关消失」是缺陷——但这正是数据源范围差异的预期形态（无数据 ⇒ 无开关），且与 R4a/R4c 同 run 全 PASS 的其余产品面不冲突。**「两件均真」的可信读法由此闭环**。

### 5.2 panel_closure 的 PASS 是否可能器械假绿？

逐向量排查（对照本工程已实证的器械假红/假绿案例）：

| 假绿向量 | 防护 | 结论 |
|---------|------|------|
| reload 被静默吞掉（D-3a' 型） | `timeOrigin` 实变（Δ≈33.8min）+ `nav=reload`，且**二者接进 verdict 门控**（脚本 L182-183） | 防住 |
| 选择器永不匹配（D-B5-1 型） | 同锚族在其他两次 live 均命中；`S_panel_anchor_n_gt0` 门控 | 防住 |
| 旧代码陈旧 DOM（无 toggle 的旧实现） | `data-delegation-expand` 属性仅 R4b 代码产生；差分（false→true）不可能来自旧 bundle；run 前已 reload 取新渲染 | 防住 |
| 会话错位（看的是别的会话面板） | `S_active_main`（点击+store 等待）+ L1/L2 行 id + agents.db 三行父链独立真值 | 防住 |
| L2 出现≠由展开驱动 | 同 run 内差分量：默认 keys 无 L2 → 点击后 keys 含 L2 且 depth=2、开关属性翻转 false→true | 防住 |

**自检五项是否足以证「观测发生」**：reload 类（timeOrigin+nav）✓；DOM 类（锚命中>0，且 L1_visible 本身在 PASS 门控内）✓；进程类不适用（本腿为 UI/reload 触发形态，无进程断言需求）；注入类不适用（提示词注入范式的行为腿 = R4a/R4c，由 closure/closure2 的 A1/A2 注入承载）。⇒ **足以**。残余边界：live 探针级「判据能红」无反事实两跑存档（红先证在单元/消融层），见 §七。

### 5.3 自检区分力实证（防「恒真判据」）

- 234228：`S_restore_emitted_c1=false` → 判定**真实降级**为「当前不可判定（器械自检未过）」，未被写成 PASS——同族证据内存在一次真实的非绿降级。
- closure2：面板腿锚缺席 → 复合判定 else，未被写成 PASS。
- ⇒ 两套自检/门控均非恒真，具备最低区分为（能判「未测」而非一律绿）。

---

## 六、互注文本（两条，可直接粘贴）

### (a) 供写入 R4 档 §5.5b（closure2 字段语义 + PASS 依据链）

> **O4 互注（2026-10-07）**：本文引用的 `e9_nest2_live_closure2_20261006_230325.json` 中 `"R4b_live":"FAIL/检查"` 系探针复合判定的 else 分支——该 run 为无 reload 流（面板数据源陈旧、`[data-delegation-expand]` 锚缺席、expand 点击 TimeoutError），**R4b 展开腿从未执行 = 未测量/需检查，非产品失败**；同 JSON 内 R4b 默认态可测子项（L1 在场 / L2 缺席）与 R4a（三面齐产）/ R4c（登记 0.80 / 0.41s、块首见 1.81s）均 PASS。R4b 的 PASS 依据链 = `e9_nest2_panel_closure_20261006_230039.json`（reload 版：自检五项全 true + timeOrigin 22:27→23:00 实变 + 默认折叠/展开见 L2 depth=2）＋ `e9r4b_live_reload_dedup_*` 三跑 PASS（落库去重腿）——「FAIL/检查」与上述两件不矛盾，后续读者不得把它读作产品失败。

### (b) 供写入 R4b 相关段（e9r4b_summary 与 panel_closure 的关系）

> **O4 互注（2026-10-07）**：R4b 的 live 依据为两腿互补——`e9_nest2_panel_closure_20261006_230039`（reload 后**面板树呈现语义**：默认折叠 / 展开见孙辈 depth=2，自检五项全 true）与 `e9r4b_live_reload_dedup_*`（reload+restore 重放后**落库幂等**；总账 `e9r4b_summary.json`：233932 首跑 2 legacy→1 确定性行、000224、000720 终态 1→1→1，三跑 PASS；234228 因 `S_restore_emitted_c1=false` 判「当前不可判定」并被后续运行取代）。两腿针对同一条链（child=`session_1791298564612_iceaqi15p`，topic=`agent-session:session_1791298543056_f6x9tf1xm`）：前者证「呈现形态」、后者证「落库去重」，互不替代、缺一不可。

---

## 七、未验证项 / 边界登记

1. **live 探针级红先证未见独立存档**：面板复合判定式与 dedup 判据的反事实 RED 跑（live 层两跑制）未做；现有红先证在单元/消融层（`e9_red_sessions.log` 2 failed/9、`e9_abl_b_sessions.log`；`e9r4b_red1.log` 4/4 + 消融 B/C）。§4.13 严格口径下此为覆盖缺口——本次不阻断 O4（O4 命题为「两件均真」而非「R4b 全判据红先证完备」），建议登记由 F19 主线评估补跑。
2. **closure2 世界线（无 reload 新链）的锚缺席归因**未经注入式反事实验证（如在该世界线注入子孙数据观察开关是否出现）；现有依据 = 组件语义 + reload 世界线两侧 PASS + run1 器械缺口登记（三支柱，§五.1）。
3. **无 reload live 路径下「孙辈条目是否应并入面板数据源」未测**——R4b-1 设计范围明示全长子树在 reload 路径；若后续要求覆盖该路径，属新测试设计（按 §4.13 新事物扩展纪律评估），非 O4 范围。
4. **SHA256 链条未逐位复算**：`e9r4b_presnap.json` / `e9r4b_sha256_postfix.json` 与单元日志未在本轮逐字复算（O4 范围外；本报告只核 JSON/脚本/汇总语义与时间序）。
5. **版本漂移（低）**：233932 的自检语义按当版探针为准（c2 只含旁会话 fresh 而该版记 true；无 `S_resub_c2` 键）；终态口径由 000224/000720 满足（§四.3）。
6. **汇总未列 234228 一行（低）**：`e9r4b_summary.json` 的 `evidence` 未列该不可判定跑；四份 JSON 在盘可溯，无证据丢失；本轮不擅自改汇总文件，留主线酌情补注。

---

## 八、附：核验所用证据清单（只读）

| 证据 | 用途 |
|------|------|
| `e9_nest2_live_closure2_20261006_230325.json` + `.log` + `.py` | 判定式/faces/自检/日志 |
| `e9_nest2_panel_closure_20261006_230039.json` + `.log` + `.py` | 五项自检/reload 实测/断言/判定门控 |
| `e9_nest2_panel.json`（19:47:48） | 同型独立 PASS 佐证 |
| `e9r4b_summary.json` + `e9r4b_live_reload_dedup_{233932,234228,000224,000720}.json` + `e9r4b_live_reload_dedup.py` | 四跑判定/取代关系/自检语义 |
| `.trae/documents/20261006_模块0_F19R4嵌套呈现三缺口.md` §5.5b/§5.6 | 现行叙述对照（只读） |
| `cherry-studio-v1.9/.../Sessions.tsx` L196-330, L505-573 | `hasChildren`/`isTreeVisible`/toggle 渲染条件（只读） |

**报告状态**：已闭合（两件均真经核验成立；互注文本就绪；未验证项 6 条显式登记）。零进程操作；除本报告外未改任何文件。
