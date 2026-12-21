# f28 收口预审包 / 闸门包（2026-11-03，rev.2）

> **性质**：S5 W1 f28 支线**收口准备叶**产出。本叶判定 f28 **未达全绿**，按闸门协议转为**闸门包**（证据 + 选项 + 待决问题），**不自宣闭合、不代人类签收**。
> **rev.2（2026-11-03）**：承接 GN-004 首轮复核（`阻断`，见 §八），按 F1–F8 修正三值判定与闸门包：**C3 由「已闭合」下调为「未闭合（部分达成）」、C5 由「已闭合」下调为「未闭合（三面呈现成立）」**；新增 C3/C5 裁决项；修正 i18n 归因；修正 public 聚合复算。
> **范围**：只读四锚 + `test_reports/f28/**` + `current-note.md`；**未起 dev、未碰共享核 4096 / 桥 8770 / 人类 Cherry 23333、未改 `public/` / cherry / `opencode/`、未 git 提交**。
> **重要口径**：**C5 三面（数据链 / home 注入式呈现 / agents 呈现）成立 ≠ C5 判据整体闭合，更 ≠ f28 支线闭合**。f28 目前**无一条判据可判整条「已闭合」**。

---

## 一、结论摘要

| 项 | 结论 |
|---|---|
| f28 支线整体 | **未闭合**（不可呈人类签收 `[V]f28-1`） |
| 整条判据「已闭合」 | **无** |
| 部分成立（子项/子面） | **C3**：revert/unrevert/fork/title 真机 200 + 12 路由映射；**C5**：数据链 + home（注入式）+ agents 呈现 |
| 未闭合判据 | **C1、C2、C3、C4、C5、C6、C8**（C3/C5 含部分成立，但**整条判据未闭合**） |
| 当前不可判定 | **C7 的 `public/` 指纹半项**（触核半项弱闭合：仅 `session.ts` 单文件） |
| 产品红 | **无已实测回归红**；但存在**代码级产品缺口**：C6 重复 fork 未去重（与 I2 冲突）、C3 compact 参数缺口（未 live）、C8 `i18n:check` f28 自身红（静态复算）——须登记，不得以「无实测红」掩盖 |
| 需人类裁决 | **C1 / C2 / C3 / C4 / C5 / C6 / C7-C8** 七组（见 §五） |

---

## 二、逐项三值表（C1–C8）

> 三值定义：`已闭合` / `未闭合` / `当前不可判定`。判据原文见 `.trae/specs/f28-capability-fusion/spec.md §三`。

| 判据 | 三值 | 已成立证据 | 证据缺口 / 未闭合原因 |
|---|---|---|---|
| **C1** 能力矩阵与融汇设计 | **未闭合** | `w0/f28_w0_capability_matrix.md`（核×cherry×三处落点×幂等键草案）；`w0/f28_w0_interface_and_patch_drafts.md`（WP1/2/3/4 接口与意图对齐草案）；`wp6_kernel/kernel_decision.json`（不触核判定） | ① WP0 **未正式收口**（w0 自述「设计基线 / 待正式核对 payload 与语义」）；② **矩阵穷尽性无机判断言**（无 `wp0_design/` 证据落点，实际在 `w0/`）；③ 契约定论「未发现必需新契约」为初步；④ 用户意图对齐设计停留在草案，未冻结 |
| **C2** 机制层能力语义与幂等 | **未闭合** | `modules/模块3_控制面闸门/capability_keys.py`（键派生唯一派生点）；`test_capability_keys.py`（20 passed / 2 skipped）；`wp1_mechanism/` 红先证成立 | ① **「能力语义」未落模块3 运行时**（仅键派生纯函数，无 `capability_semantics*` 文件）；② **运行时重复触发幂等未测**（现测同输入同键，不是能力副作用收敛）；③ 语义与 WP0 矩阵逐项一致性无机判；④ **键派生在生产桥无消费者**（见 C6/F2） |
| **C3** 桥层核能力贯通 | **未闭合（部分达成）**〔rev.2 由「已闭合」下调〕 | **测试契约/设计面**：① `u0_session_capability_bridge.py` 12 能力路由表 + 异常分型，`test_u0_session_capability_bridge.py` + `test_u0_capability_exposure.py`（27 passed / 2 skipped）；**生产/真机面**：② 桥 handler 真实存在：`u0_http_bridge.py:2742-2762` 路由、`:3204-3277` handler；③ **真机共享桥新码四能力**：`wp3_chatbox/f28_c3_real_messages.json` — messages 200 / revert 200 / fork 200 / unrevert 200；`f28_e2e.json` create 200 / title 200 | ① **compact 无任何 200 证据**；核 `SummarizePayload` 强制 `providerID/modelID`（`session.ts`），渲染层 `compact()` 不带 body → command/madness 档按 schema 有 400 风险（**代码级推断，未 live**）；② **桥 handler 是裸 `_forward_kernel` 直通**，**不 import / 不消费** `u0_session_capability_bridge` 与 `capability_keys` → 12 路由表 ≠ 实际生产行为；③ **桥层持久化幂等账本未实现**；④ `wp2_bridge/SUMMARY.md` 自述「f28-C3 实际接入与渲染层接线未闭合」、`tasks.md` WP2 仍「进行中 / 共享桥未重启→真机 404」——**旧证据与新证据时间错位**（后续真机 200 见 note §十一/§十三） |
| **C4** 渲染层 chatbox 融汇 | **未闭合** | **C4-a**：sage `[revert,fork]`、command `[revert,compact,fork]`（`ui_live_20261103/`）；**C4-b/C4-c**：UI revert/fork 桥 **200**（`ui_fix_20261103/f28_fix_live.json`）；**C4-d**：sage 无 compact + `/summarize=403`，command 含 compact（`sage_gating.json`） | ① **C4-e 为口径问题**：「会话标题」不在 C4 判据文本内、菜单无该项、重命名归 f29 → 不计产品缺口，须人类裁定归 f29；② **判据范围未对齐**：判据列「回滚/编辑/删除/导出/多选/分支/重生成」，实际只新增 revert/compact/fork 三项并接桥，原生项保持 cherry 原生、未接桥——须裁定「收窄判据」还是「扩大实现」；③ 菜单项集合=矩阵子集仅静态测试（16 passed），无 live 全集机判 |
| **C5** 渲染层会话栏融汇 | **未闭合（三面呈现成立）**〔rev.2 由「已闭合」下调〕 | ① **数据链**：UI revert/fork 桥 200，`metadata.eurekaTopicState` 实测 `revert`/`fork`（`c5_wire_20261103/c5_live.json`）；② **agents 呈现**：真实 UI 两态 `[data-eureka-topic-state]` 命中 **1**、仅活动行（`c5_agents_20261103/`）；③ **home 呈现**：注入 `agent-session:<id>` topic 后 anchor=1 两态（`c5_home_*_badge.png`）；④ 红先证 + 器械自检齐；⑤ `useTopic.ts` 零改动（SHA256 `D940EF5C…`） | ① **项集合一致性无独立断言**：判据首项「编辑话题名/导出/重新生成/固定/清除 与矩阵一致」仅「既有行为零回归（静态）」（`wp4_topics/SUMMARY.md`），未做矩阵↔菜单项集合机判；② **home 面是注入式**，非有机 home 用户路径；③ **状态为内存 Redux metadata**（`useMessageOperations.ts:578-601`），无持久化 → reload 后 badge 预计丢失（**代码级推断，未 live**）；④ `useTopic.ts` 零改动只能证明 f28 未写该文件，**不能单独证明 f29 命名链无撞面**（f29 侧未对账） |
| **C6** 跨层幂等贯通 + 三处一致性 | **未闭合** | 机制↔桥测试同源：`wp5_idempotency/`（8 passed / 1 skipped，桥模块源码无 `cap.` 字面量；compact 映射反事实红先证）；渲染层调用桥端点（`callEurekaCapability`） | ① **渲染层不传幂等键**（`useMessageOperations.ts:531-570` body 仅 `{messageID}`）；② **桥层无持久化能力账本**（能力 handler 纯转发）；③ **生产桥不 import `capability_keys` / `u0_session_capability_bridge`** → 「机制↔桥同源」仅为**测试契约**，运行期无消费者；④ **跨层重复触发端到端幂等未测**；⑤ **重复 fork 无 requestID 去重**（每次新建 child，与 `spec.md` I2「重复触发不产生重复副作用」冲突）；⑥ `wp5_idempotency/SUMMARY.md` 自述渲染层/账本/桥 handler 未闭合 |
| **C7** 触核可控 + 契约零未授权改动 | **当前不可判定** | **触核半项（弱闭合）**：`wp6_kernel/kernel_decision.json` = 「不适用（设计不触核）」+ `session.ts` sha256 `e7cd3f89…47c75`（22734 B）；groups 目录 10-31 后无改动（mtime） | **public 指纹半项缺改前基线**：本叶快照仅当前值；且窗口内 `public/` 有**他车道** mtime 变动（`config_template/*` 11-01、`schema/anchor/*` 11-03 07:56 等）→ 单快照不能证明 f28 未改；**触核半项**仅单文件哈希 + 自述，`opencode/` 全树未做基线 → 分开表述 |
| **C8** 双通道全绿 + 回退可执行 | **未闭合** | 通道 A：各 WP 单测/契约/静态断言多数绿；通道 B：C4-b/C4-c/C5 已做真实 UI 活测（revert/fork 200 + 两态 + 器械自检 + 红先证）；`wp7_closure/SUMMARY.md` 记部分达成 | ① **回退演练未执行**；② **全局回退清单过期/不完整**：`wp7_rollback/SUMMARY.md` 仅「删除新增 5 个 Python 文件」，未含 f28 渲染层 7 文件 + i18n；③ **双通道未按「机制→桥→渲染→核」聚合**；④ **通道 A 有 f28 自身红**：`messageMenubar.eureka` 键序 `[revert, compact, fork, failed]` 未按字典序 → `i18n:check` 红（**rev.2 已纠正首轮「他车道既有」误归因**；本叶受「不改 cherry」约束未修）；⑤ `typecheck:web` 2 条既有测试错误（非 f28 引入，但「全绿」字面未满足）；⑥ `wp7_closure/SUMMARY.md` 为 11-01 旧态 |

---

## 三、工作包三值

| WP | 三值 | 依据 |
|---|---|---|
| WP0 | **未闭合** | `w0/` 设计基线与初步判定在案；未正式收口（同 C1） |
| WP1 | **未闭合** | 键派生纯函数 + 测试绿；能力语义/运行时幂等未落（同 C2） |
| WP2 | **未闭合（部分达成）** | 形状适配 + handler 接入 + 四能力真机 200；compact/账本/生产同源接线缺（同 C3） |
| WP3 | **未闭合** | C4-a~d 已成立；C4-e 与判据口径未决（同 C4） |
| WP4 | **未闭合（三面呈现成立）** | C5 数据链/home 注入式/agents 三面成立；项集合/持久化/f29 对账缺（同 C5） |
| WP5 | **未闭合** | 机制↔桥测试同源；生产无消费者 + 渲染幂等键/账本/跨层重复触发缺（同 C6） |
| WP6 | **当前不可判定** | 触核判定已落 + `session.ts` 单文件指纹留痕；**全树指纹无基线**（同 C7 触核半项） |
| WP7 | **未闭合** | 无回退演练、无双通道端到端聚合、回退清单不完整（同 C8） |

---

## 四、证据索引（可复算）

### 4.1 设计 / 机制 / 桥层
- `test_reports/f28/w0/f28_w0_capability_matrix.md`
- `test_reports/f28/w0/f28_w0_interface_and_patch_drafts.md`
- `test_reports/f28/wp1_mechanism/`（`SUMMARY.md` / `pytest_green.txt` / `red_first.txt`）
- `test_reports/f28/wp2_bridge/`（`SUMMARY.md` / `pytest.txt` / `red_first.txt` / `regression_module0.txt` / `si_route_hit.json`）**注：SUMMARY 为 11-01 阶段快照；11-02 晚真机 200 见 note §十一/§十三**
- `test_reports/f28/wp5_idempotency/`（`SUMMARY.md` / `pytest.txt` / `red_first.txt`）
- `test_reports/f28/wp6_kernel/kernel_decision.json`
- 生产接线事实：`modules/模块0_核适配层/u0_http_bridge.py:2742-2762`、`:3204-3277`（裸 `_forward_kernel`）；生产 bridge **不 import** `u0_session_capability_bridge` / `capability_keys`

### 4.2 渲染层 / UI 活测（C4/C5）
- `test_reports/f28/w1/ui_live_20261103/`（README / `f28_live_round.json` / `f28_gate_and_fork.json` / `f28_fork_evidence.json` / 两跑 / 截图）
- `test_reports/f28/w1/ui_fix_20261103/`（README / `f28_fix_live.json` / `sage_gating.json` / 两跑 / `diff.patch` / `pre`+`post` 哈希 / `dev25_cleanup.json`）
- `test_reports/f28/w1/c5_wire_20261103/`（README / `c5_live.json` / `check_c5.py` / 两跑 / 截图 / `pre` + `diff` + 哈希 / cleanup）
- `test_reports/f28/w1/c5_agents_20261103/`（README / `c5_agents_live.json` / `check_c5_agents.py` / 两跑 / 4 图 / `pre` + `diff` + SHA256 / cleanup）
- `test_reports/f28/wp3_chatbox/`（`SUMMARY.md` / `pytest.txt` / `red_first_RED.txt` / `f28_c3_real_messages.json` / `f28_cdp_anchors.json`）
- `test_reports/f28/wp4_topics/`（`SUMMARY.md` / `pytest.txt` / `red_first.txt` / `i18n_check.txt` / `typecheck_web.txt`）

### 4.3 收口 / 回退
- `test_reports/f28/wp7_closure/SUMMARY.md`（11-01 旧态）
- `test_reports/f28/wp7_rollback/SUMMARY.md`（仅 5 个 Python 文件，**不完整**）

### 4.4 public 指纹快照（rev.2 修正聚合）
- `test_reports/f28/public_fingerprint_snapshot_20261103.json`
- 口径：`public/` 排除 `__pycache__`，46 文件；逐文件 SHA256 已由 GN-004 独立重算**一致**。
- 聚合（rev.2 复算）：`CACF582FC3508C7598FEF383C155484CA7C85C85355E37D5404695C2B6BF7830`
- 复算命令（Python，UTF-8）：
  ```python
  import hashlib, os
  rows = []
  for dp, dn, fn in os.walk('public'):
      if '__pycache__' in dp: continue
      for f in fn:
          p = os.path.relpath(os.path.join(dp, f), '.').replace(os.sep, '/')
          h = hashlib.sha256(open(os.path.join(dp, f), 'rb').read()).hexdigest().upper()
          rows.append((p, h))
  rows.sort()
  s = '\n'.join(f'{h}  {p}' for p, h in rows)
  print(len(rows), hashlib.sha256(s.encode('utf-8')).hexdigest().upper())
  ```
- **限定**：仅当前快照，无 f28 改前基线 → 不能单独闭合 C7 的「逐字节未变」。

### 4.5 本叶判定所依据的锚点
- `.trae/specs/f28-capability-fusion/{spec,topology,tasks,checklist,note}.md`
- `.trae/specs/s5-finalization/tasks.md`（f28 行）
- `current-note.md`（2026-11-03 f28 C4/C5 段）

---

## 五、闸门包（待人类裁决）

> 以下均为**选择题**，不是开放填空。**选项文字须如实标注「这是降低判据 / 接受价值损失」，不得用「最小收口」掩盖实现缺口。**

### Q1 — C1：WP0 正式收口与证据落点
| 选项 | 内容 | 代价 / 风险 |
|---|---|---|
| **A（建议）** | 授权把 `test_reports/f28/w0/` 认定为 `wp0_design/` 等价证据，补「WP0 正式收口记录」（矩阵穷尽断言 + 三处落点 + 幂等键 + 契约判定；文档面，不改代码） | 低；需确认 w0 草案即最终设计 |
| B | 重跑 WP0 盘点（补 payload/语义核对与机判穷尽断言） | 中；需重新核对源材料 |
| C | 维持 C1 未闭合 | 0 |

### Q2 — C2：机制层「能力语义」范围
| 选项 | 内容 | 代价 / 风险 |
|---|---|---|
| A | 补 `modules/模块3` 能力语义模块（令牌内）+ 运行时重复触发幂等两跑 | 中；触及 `模块3` 共享面 |
| **B（建议）** | 人类裁定 C2 判据**收窄**为「幂等键派生 + 语义文档」；运行时幂等移入追加批——**这是降低判据，不是完成实现** | 低；需改判据口径 |
| C | 维持 C2 未闭合 | 0 |

### Q3 — C3：桥层「贯通」的范围与生产接线
| 选项 | 内容 | 代价 / 风险 |
|---|---|---|
| **A（建议）** | 补 compact 参数来源（桥补齐 providerID/modelID 或渲染透传或 f26 gate 三选一，**具体来源由实现方在 A 内定，不预设**）、把 `u0_session_capability_bridge`/`capability_keys` 接入生产 handler、补桥层幂等账本、刷新证据 SUMMARY | 中高；触及 `模块0`，需与 f26 协调 compact 参数 |
| B | 人类裁定 C3 **收窄**为「revert/unrevert/fork/title 四能力真机 200 + 12 路由形状映射」；compact/账本/生产同源转追加批——**这是降低判据** | 中；需改判据口径 |
| C | 维持 C3 未闭合 | 0 |

### Q4 — C4：菜单判据口径（C4-e 与原生项）
| 选项 | 内容 | 代价 / 风险 |
|---|---|---|
| **A（建议）** | 裁定 C4 范围为「eureka 新增融汇项 = revert/compact/fork 接桥」+「原生项 edit/delete/export/multiselect/branch/regenerate 零回归」；C4-e「会话标题」改记「不适用（归 f29）」——**这是判据口径澄清，不是实现补齐** | 低；只改判据口径，不改代码 |
| B | 扩大实现：把原生项也接桥（需写面授权与设计） | 高；跨 f29/原生链路 |
| C | 维持 C4 未闭合 | 0 |

### Q5 — C5：会话栏判据整体
| 选项 | 内容 | 代价 / 风险 |
|---|---|---|
| A | 补项集合↔矩阵机判、reload 后 badge 持久化（或明确定义不持久）、f29 命名链侧对账 | 中；需 f29 协同与持久化设计 |
| **B（建议）** | 人类裁定 C5 **收窄**为「呈现三面（数据链 / home 注入式 / agents）成立」；项集合一致性、reload 持久化、f29 撞面对账转追加批——**这是降低判据** | 中；需改判据口径并登记残余 |
| C | 维持 C5 未闭合 | 0 |

### Q6 — C6：跨层幂等范围（价值取舍，非普通范围）
| 选项 | 内容 | 代价 / 风险 |
|---|---|---|
| **A（价值对齐基线，建议）** | 实现渲染层幂等键透传 + 桥层持久化去重账本 + 跨层重复触发端到端机判（对齐 I2「重复点同一按钮不产生两份会话」） | 高；触及 `模块0`/cherry 写面 |
| B | 人类**接受幂等价值损失**：裁定 C6 降为「机制↔桥键同源（测试契约）+ 渲染单次成功投影」；跨层重复触发幂等移入追加批——**明确标注：这放弃 I2 的核心用户价值，不是「最小收口」** | 中；需改判据并登记价值损失 |
| C | 维持 C6 未闭合 | 0 |

### Q7 — C7 / C8：指纹基线与回退
| 选项 | 内容 | 代价 / 风险 |
|---|---|---|
| **A（建议）** | C7：接受「无改前 public 基线」为已登记证据缺口，保留当前快照（逐文件可复算）；C8：**先补全全局回退 manifest**（渲染层 7 文件 + i18n + `pre/` 路径）并登记「未演练」，再评估静态回退论证 | 低；C7 仍不能字面闭合，需人类认可 |
| B | 要求找历史 public 基线 + 做真实回退演练（需起 dev / 写回滚） | 中高；需资源与会话 |
| C | 维持 C7 当前不可判定 / C8 未闭合 | 0 |

### 总体选项（f28 去向）
| 选项 | 内容 |
|---|---|
| **A（建议）** | **分阶段**：P0 先裁 Q1/Q4/Q7 + 修 C3/C5 的台账与证据表述（含 i18n 自身红登记）；P1 视授权补 C2/C3 生产接线/C5 断言/C6 幂等/**C8 双通道聚合**/C8 回退；**i18n 4-key 重排需单独授权**（本轮受「不改 cherry」约束未修，若不授权则作为残余接受并登记）。f28 保持未闭合，不呈签收。 |
| B | 人类裁定**收窄本轮 f28 交付范围**（如只认 C3 四能力真机 + C4-a~d + C5 三面呈现 + C7 触核），其余转追加批；以「部分闭合」交付（须逐项写明价值损失）。 |
| C | 维持现状，f28 重开前不再推进。 |

---

## 六、复算命令

```powershell
# 机制层
python -m pytest modules/模块3_控制面闸门/test_capability_keys.py -q
# 桥层
python -m pytest modules/模块0_核适配层/test_u0_session_capability_bridge.py modules/模块0_核适配层/test_u0_capability_exposure.py -q
python -m pytest modules/模块0_核适配层/test_f28_cross_layer_idempotency.py -q
# UI 红先证 / 正跑
python test_reports/f28/w1/ui_fix_20261103/check_fix.py red
python test_reports/f28/w1/ui_fix_20261103/check_fix.py green
python test_reports/f28/w1/c5_wire_20261103/check_c5.py red
python test_reports/f28/w1/c5_wire_20261103/check_c5.py green
python test_reports/f28/w1/c5_agents_20261103/check_c5_agents.py red
python test_reports/f28/w1/c5_agents_20261103/check_c5_agents.py green
# 通道 A 红（f28 自身）：i18n 键序
python run_pnpm.py run i18n:check
```

> 本叶**未执行**上述复算（只读证据与文档）；上述命令供 GN-004 / 人类复算。

---

## 七、本叶边界声明

- **未起 dev**；未连 CDP；未重启/触碰共享核 4096、桥 8770、人类 Cherry 23333。
- **未改** `public/`、`cherry-studio-v1.9/`、`opencode/`、`modules/`；未 git 提交。
- **未修** `messageMenubar.eureka` 键序（受「不改 cherry」约束）→ 该项作为 C8 自身通道 A 红如实登记。
- 新增仅本包 + `public_fingerprint_snapshot_20261103.json`；锚点回填见 f28 四锚 / s5 tasks / current-note。
- **本叶不自宣 f28 闭合，不代人类签收。**

---

## 八、GN-004 复核

### 8.1 首轮（2026-11-03）— **阻断**

- `task_id = ses_e5e5d6337ffed6elt5cQizdkcV`（`subagent_type='GN-004'`，真实拉起）。
- 结论：**阻断**（SB-B 假闭合证据 + SB-A 方向偏离）；同时确认「f28 未闭合、不代签」的总体方向正确。
- 关键发现 → 本包处置：

| # | 级别 | 发现 | rev.2 处置 |
|---|---|---|---|
| F1 | HARD | C3「已闭合」假绿：compact 无 200、`wp2_bridge/SUMMARY.md` 自述未闭合、`tasks.md` WP2 进行中 | **C3 下调为「未闭合（部分达成）」**；新增 Q3（compact 参数 + 生产接线 + 账本） |
| F2 | HARD | `u0_session_capability_bridge` / `capability_keys` 仅测试 import；生产 handler 裸转发 → 「同源」为测试孤儿 | 写入 C3/C6 缺口；Q3/Q6 要求生产接线或明示注销「同源」主张 |
| F3 | SOFT | C5 判据整体过 claim（项集合无断言 / home 注入式 / 内存态 / f29 仅零改动） | **C5 下调为「未闭合（三面呈现成立）」**；新增 Q5 |
| F4 | SOFT | C8 i18n 红归因错误：`messageMenubar.eureka` 是 f28 自身键序红 | 已纠正；C8 证据如实登记（本叶未修，受不改 cherry 约束） |
| F5 | SOFT | public 聚合不可复算 | 已修正为 `CACF58…` + 复算命令（§四-4.4） |
| F6 | SOFT | 全局回退清单过期（仅 5 Python，缺渲染层 7 文件 + i18n） | 写入 C8 缺口；Q7-A 要求先补 manifest 再谈接受 |
| F7 | SOFT | 执行台账与 closeout 不一致 | rev.2 包内 WP 表已同步；四锚/tasks 回填见本次叶后续写入 |
| F8 | SOFT / SB-A | 闸门包建议系统性偏向收窄；Q4-B 放弃 I2 价值 | Q6 改写：实现型为价值对齐基线，降级选项**明示「接受价值损失」**；其余收窄选项均标注「降低判据」 |
| F9–F12 | 观察 | 变更档状态未填、C7 全树基线、C4-e 口径、旧证据时间错位 | 已在证据索引与 C7/C4 中标注；变更档状态与旧证据刷新列为后续动作 |

### 8.2 复审（rev.2）— **警示放行**

- 同一 `task_id = ses_e5e5d6337ffed6elt5cQizdkcV`（resume）真实复审。
- 结论：**警示放行**（不再是阻断）。F1–F8 已如实处置；F5 聚合值 `CACF58…7830` 由 GN-004 独立复算通过（46 文件逐文件 0 mismatch）。
- 复审仍确认：**f28 无一条判据整体已闭合；不可签收**；本闸门包**可呈人类裁决（附条件）**。
- 复审提出的交付前条件与处置：

| # | 条件 | rev.2 处置 |
|---|---|---|
| 1 | F7 四锚/tasks 回填（WP2/WP4 状态与证据） | **已回填**：`spec.md §十二/§十三`、`topology.md §十四 v5`、`tasks.md v4 + WP2/4/5/7 + GN-004 行`、`checklist.md §三 注 + §十九`、`note.md §〇 + §二十`、`s5-finalization/tasks.md` f28 行、`current-note.md`；本包 §三 WP 表同步 |
| 2 | WP6 标签改三值 | **已改**：WP6 = `当前不可判定`（全树指纹无基线） |
| 3 | C8 双通道聚合 + i18n 排期 | **已补**：总体 A 的 P1 明列「C8 双通道聚合」；i18n 4-key 重排标注「需单独授权，否则作为残余接受」 |
| 4 | C3 证据栏区分测试契约 / 真机 | **已改**：C3 证据拆「测试契约/设计面」与「生产/真机面」 |

> **警示放行登记口径**：本包可交人类裁决 Q1–Q7，但**人类裁决「部分闭合/收窄」不等于 f28 闭合**；f28 签收仍须全部判据闭合。
> **交付前条件落实（2026-11-03）**：上述 1–4 项均已落实（四锚/tasks 回填完成；WP6 改 `当前不可判定`；C8 双通道聚合与 i18n 排期已补；C3 证据栏已拆测试契约/真机）。**本闸门包按 rev.2 交付人类裁决；f28 仍不可签收。**

---

## 九、三段交接

- **(1) 工程过程**：读 f28 五档 + `test_reports/f28/**`（w0 / wp1~wp7 / w1 四批）+ `current-note.md` 最新 f28 段 → 逐项对照 C1–C8 → 首轮包 → GN-004 首轮（阻断）→ 按 F1–F8 修正为 rev.2（C3/C5 下调、i18n 归因纠正、public 聚合复算、闸门包补 Q3/Q5、Q6 价值损失明示）。
- **(2) 交接状态**：**未闭合**。f28 不可呈人类签收；GN-004 rev.2 = **警示放行**（可呈人类裁决，附条件）；待人类裁 Q1–Q7 与总体选项。
- **(3) 最终结果**：本包 rev.2 + public 指纹快照；无产品代码改动；无 dev；无共享面触碰；GN-004 首轮阻断 + rev.2 警示放行均已登记（`ses_e5e5d6337ffed6elt5cQizdkcV`）。

---

## 十、rev.3 · 做干净批（2026-11-04）

> 人类 2026-11-03：**f28 不签收，做干净再说**。执行叶产出全部在
> `test_reports/f28/w1/clean_20261103/`（`README.md` 为总入口）。

### 10.1 三值变化

| 判据 | rev.2 | rev.3（本轮后） | 依据 |
|---|---|---|---|
| C3 compact | 未闭合（部分） | **未闭合（compact 已达成；C3 整条仍缺 C2 语义/生产同源全量）** | 私有桥→共享核 `summarize` 无 body **200 true**（`channel_b_live.json`） |
| C3 账本 | 未落 | **最小落地** | `u0_capability_ledger.py` + `capability_ledger.jsonl`（3 行） |
| C6 重复 fork | 未去重 | **已去重（桥+渲染键）** | 同 key 两次 fork → 同 child；旧桥两 child（红先证） |
| C8 i18n f28 红 | 红 | **f28 自身已清零** | `i18n_order_compare.txt`：f28 未排序 3→0；剩余 `message.subagent` 为他车道 |
| C8 回退 | 清单不全/未演练 | **清单补全 + 沙箱演练 verdict=true** | `rollback_manifest.md` / `rollback_drill.json` |
| C8 双通道 | 未聚合 | **已聚合（机制→桥→渲染→核）** | `README.md §三` |
| C7 public | 当前不可判定 | **强化：与 11-03 快照逐文件一致；仍无 pre-f28 基线** | `c7_fingerprint.json` |
| C7 触核 | 弱 | **强化：opencode 自 11-01 零修改（newest 10-24）；仍弱闭合** | `c7_fingerprint.json` |

### 10.2 事故登记

共享核 4096 于 2026-11-04 01:22:19 由 guardian respawn（pid 17984 → 25096）：guardian 连续 3 次 probe_miss 后自愈；本叶在 01:20:55 启动了真实 eureka 回合，**未执行 kill/restart**，但负载间接触发。详见 `clean_20261103/README.md §六`。

### 10.3 结论

**f28 仍未闭合、不可签收**。本轮把 C3 compact、C6 fork 去重、C8 回退/双通道/i18n 自身红推进到可复核状态；C1/C2/C4/C5/C7 残余见 `clean_20261103/README.md §四/§五`；渲染层 UI 头取证因 dev-26 主进程 `kernel/bridge fetch failed` 未完成（边界登记）。
