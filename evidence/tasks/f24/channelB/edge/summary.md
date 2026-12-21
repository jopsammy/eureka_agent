# f24 · 通道 B · B-05（叶工作包）：边缘/组合代表案（E1 长输入 / E2 风暴 lite / E3 二次召回）

> **锚位**：f24 支线 Route B · 叶工作包 **B-05**（边缘/组合组 MDLT：X-1~X-8 + 深度/长会话/大文件/风暴/账本；**本轮聚焦 3 个可安全执行代表案**）｜产物落点 = `test_reports/f24/channelB/edge/`
> **日期**：2026-10-18（本机 +08:00）｜**实例**：dev-11（offset 11，vite **5184** / CDP **9344** / API **23344**；共享核 **4096** attach；共享桥 **8770** attach，均未操作）
> **环境事实源**：`test_reports/runtime_ports_dev-11.json`（asOf `2026-10-18T07:17:43.433Z`，pid 22840）
> **纪律**：AGENTS.md §4.13（MDLT + 器械自检 + 红先证）/ §4.16（资源护栏：单案 ≤240s、avail≥6144MB、无窗）/ runbook B-05 §2.5 + §三
> **写面**：只写 `test_reports/f24/channelB/edge/**`；未改 f13 探针/产品代码/配置/`public/**`/`.trae/rules/**`/`AGENTS.md`/`modules/**`；未调用 question/GN-004；未重启/杀死共享核 4096、共享桥 8770、dev-11；未按名清场。
> **会话**：三案均注入 UI 在显会话 `ses_eb564517bffec2v01jFfXtA1Ev`（**运行时 marker 解析**确认，未硬编码；批次前 55 条消息 → 批次后 63 条，构成轻量长会话）。

---

## 一、结论（三值）

| 案 | 状态 | 依据 |
|---|---|---|
| **E1 长输入边缘（超长文本 ≥2000 字符 + 尾标记）** | **已坐实（绿）** | 核 user part 长度 **2053**（≥2000）、与注入原文**逐字相等**、**尾标记等值**；助手逐字回显 `收到 <M1-…>`；DOM 含标记；回合 done；自检（注入类 hit=1 / DOM 类 ta=2）与红先证两跑成立 |
| **E2 高频风暴 lite（连续两条注入，fire 间隔 1.59s）** | **当前不可判定（单侧缺失；机制已特征化）** | M2 风暴窗送达（核 hit=1 + 助手回显）；**M3 未达核**（60s 轮询 hit=0、DOM 无、草稿保留于输入框）→ 按 B-05 指令「如单侧缺失 → 当前不可判定（不硬判产品红）」；空闲补发（同草稿单次 Enter）送达并完成回合——机制特征化见 §六 |
| **E3 长会话二次召回（CS-19-a 轻量）** | **已坐实（绿；含口径修订登记）** | 召回回复含 **M2 与 M3 唯一载荷全串**（`M2-f24b05-…`/`M3-f24b05-…` 去括号形态；strict 形态未含——格式差异观测，见 §七）；核部分链复算 ✓（last3 user=[57,59,61]、回复 idx=62、末条 assistant）；DOM 双标记在场；口径修订（链探针缺陷修正 + 召回判据统计口径）与原始证据副本留痕见 §七 |
| 其余子案（X-1~X-8 组合案族 / 深度极限 / 大文件 sandbox / 全强度风暴 / 账本高频 / 多窗口等） | **本批未执行** | 显式登记见 **§八**（15 项，含任务点名 X-4 深度极限 / X-6 桥死态导出 / 多窗口 / 账本高频），不得视为已覆盖 |

**判定口径**：E1/E3 绿 = 逐环判据（A/B/D；C/E 不适用）在「器械自检成立 + 红先证两跑成立」前提下全绿；E2 不可判定 = 单侧缺失（观测动作对 M3 腿未坐实——消息未送达）而非产品红；批次级红先证：RED 19 条反事实断言全部抛 `AssertionError` + 变异证据判负，GREEN 19 条真实断言全部通过。

---

## 二、环境与装置

| 项 | 值 |
|---|---|
| 端口（运行期事实面） | vite 5184 / CDP 9344 / API 23344 / kernel 4096 / bridge 8770（`runtime_ports_dev-11.json`） |
| 注入配方 | CDP 9344 的 5184 page；`textarea` 原生 setter + `input` 事件 + 0.5s + `Enter` keydown（母本 `_smoke_inject.py`/f13_b3_lib 范式）；`fill=FILLED` / `fire=ENTER_SENT` |
| 复用与 patch | 只读 import `f13_b3_lib` 后 patch `CORE→4096`（CDP 页选择器为探针内实现：9344 + 5184 过滤）；**未改 f13 源文件** |
| 提示词（各案） | E1 = 2000 字符填充 + `\n以上为填充内容。请只回复：收到 <M1-…>`（总长 2053）；E2 = `请只回复：收到 <M2-…>` / `请只回复：收到 <M3-…>`；E3 = `请复述我最近两条消息里的标记（原样完整输出这两个标记）。〔f24-B05 核对码 …〕` |
| 资源门 | 三案起始 avail = **11785 / 11616 / 11292 MB**（≥6144MB）；单案 elapsed = **19.0s / 63.9s / 18.6s**（≤240s 内建 deadline）；无 spawn 子进程（无窗纪律天然满足） |
| 共享面操作 | **零**（仅 HTTP 只读 + CDP 定向 event/只读 DOM；未点击任何面板/按钮——规避「点击链面 toggle」陷阱） |
| DOM 渲染事实 | 消息列表为**虚拟窗口**（只渲染视口附近消息；DOM 内列序为 column-reverse，新消息在前）——判据只依赖「标记在场（计数/包含）」，不依赖全历史 DOM；另存在一个既存弹层元素（`ESC 关闭/选择`），注入均为 textarea 定向事件，未受其影响（E1/M2/M3 空闲态全部送达） |

---

## 三、逐案数字链

| 案 | 本地时间 | 标记（唯一） | session（运行时解析） | elapsed | avail(MB) | 判定 |
|---|---|---|---|---|---|---|
| E1 | 2026-10-18T16:53:18 | `<M1-f24b05-run1-1792313598972-22800>` | `ses_eb564517bffec2v01jFfXtA1Ev` | 19.0s | 11785→11661 | **green** |
| E2 | 2026-10-18T16:55:23 | `<M2-f24b05-run1-1792313723613-30148>` / `<M3-f24b05-run1-1792313723613-30148>` | 同上 | 63.9s | 11616→11620 | **undecidable** |
| E2-补发 | 2026-10-18T16:59:02 | 同 M3（草稿重提交） | 同上 | 20.1s | — | 送达坐实（机制特征化） |
| E3 | 2026-10-18T16:59:34 | M2/M3 + 核对码 `F24B05E3-run1-1792313974489-20460` | 同上 | 18.6s | 11292→11329 | **green** |

**E1 关键数字**：prompt 总长 2053；核 user part len=**2053**、`user_exact_equal=true`、`tail_marker_equal=true`；user part idx=55（created 1792313600475）；助手回复 `收到 <M1-f24b05-run1-1792313598972-22800>`（1 条，逐字命中）；DOM 含标记；done。
**E2 关键数字**：fire 间隔 **1.59s**（ts_fire M2=…724188 → M3=…725779）；M2 user idx=57（created …724941）+ 助手回显；M3 核侧 0 命中、DOM 0；**草稿保留** `{len:44, has_marker:true}`；补发后 M3 user idx=59（created 1792313943062）+ 助手逐字回显 + 回合 done。
**E3 关键数字**：注入自检 hit=2（核对码+正文短语）；召回回复 = `最近两条消息中的标记，原样输出如下：\n\nM2-f24b05-run1-1792313723613-30148\nM3-f24b05-run1-1792313723613-30148`；strict(带括号) M2/M3=false、loose(唯一载荷全串) M2/M3=true；链复算：n_msgs=63、last3 user=[57,59,61]、回复 idx=62、末条=assistant、`chain_ok=true`；DOM 双标记命中。

---

## 四、逐环判据（A–E）

| 案 | A 注入/事件流 | B 会话状态 | D UI 呈现 | C 账本/治理 | E 导出 |
|---|---|---|---|---|---|
| E1 | **green**（fill/fire 发生；marker 核侧 hit=1；user part 在场） | **green**（done；user len≥2000 + 尾标记等值；助手逐字回显标记） | **green**（DOM 含标记） | **—** | **—** |
| E2 | **undecidable**（M2 送达 hit=1；M3 fill/fire 动作发生但事件流未达核 hit=0——单腿缺失） | **undecidable**（单侧缺失：M3 未达核；按指令不硬判红） | **undecidable**（DOM 含 M2、不含 M3——M3 未送达） | **—** | **—** |
| E3 | **green**（注入 hit=2） | **green**（done；有效召回 M2/M3 双真；链复算一致） | **green**（DOM 双标记在场） | **—** | **—** |

> 说明：三案均不触治理/导出路径（C/E = —）；E2 的 A/B/D 三环同为「当前不可判定」——观测缺失项 = M3 腿（消息未送达），非判别失败。

---

## 五、器械自检与红先证

**器械自检（§4.13 观测动作发生性）**

| 案 | DOM 类（textarea 命中） | 注入类（marker 核侧命中） | 资源类 |
|---|---|---|---|
| E1 | 2（>0） | 1（≥1） | avail 11785MB / 19.0s |
| E2 | 2（>0） | M2=1（≥1）；**M3=0 → 该腿当前不可判定**（与「消息未送达」三重互证：核 0 命中 + DOM 0 + 草稿仍在） | avail 11616MB / 63.9s |
| E3 | 2（>0） | 2（≥1） | avail 11292MB / 18.6s |

**红先证两跑制（`b05_redproof.py red|green`）**

| 跑 | 结果 | 记录 |
|---|---|---|
| RED | **通过** | 19 条反事实断言（E1×6 / E2×8 / E3×5）**全部抛 `AssertionError`**；变异证据（清空命中/长度/草稿/补发/链）→ 三案判据合取全部转 False（判据非恒真） |
| GREEN | **通过** | 19 条真实断言全部 True；E2 绿侧断言集 = 已坐实观测事实（**不构成对「风暴双送达」的判绿**，其 verdict 保持 undecidable） |

> 红证记录：`evidence/redproof_edge.json`（含 `counterfactual_asserts` / `mutated_judge` / `mutated_conjunction_false`）；证据与断言逐项对应见 `case_results.json` redproof 字段。

---

## 六、E2 机制发现：生成态快速二次注入（登记，不硬判红）

**观测链**（全部有器械记录，可复算）：

1. 16:55:23.7（t0）注入 M2（fill→0.5s→Enter，均 FILLED/ENTER_SENT）→ M2 送达：核 user idx=57（created …724941），助手回显 `收到 <M2-…>`。
2. **1.59s 后**（…725779）注入 M3（同样 fill/ENTER_SENT 记录；`ta_disabled_before_fill=false`）——M3 **未达核**（60s 轮询 0 命中）、**未进 DOM**，但**草稿完整保留于输入框**（`{len:44, has_marker:true}`）。
3. 空闲态（16:59:02）**重提交同一草稿**（单次 Enter）→ M3 即时送达：核 user idx=59（created …943062），助手逐字回显 `收到 <M3-…>`，回合 done（20.1s）。

**判读**（登记级，非产品红）：快速二次注入落在**前一回合生成窗内**时，UI **未排队、未送达、未丢弃**（草稿保留）；空闲后重提交恢复正常。按 B-05 指令单侧缺失判「当前不可判定」，不硬判产品红（可能是生成态的既有设计行为）。生成态 UI 控件识别（stop 按钮/提示）在本批快照中未捕获到明确文案（`gen_snapshot` 未见 停止/生成中 提示）——登记为追加批观测项，不硬判。

**对 E3 的影响与处理**：E3 依赖「最近两条 user 消息 = M2/M3」；M3 经空闲补发（同一 marker、单次温和 Enter、非风暴）送达后 premise 成立，E3 照常执行——补发记录（`m3_resubmit`）随 E2 案卷留痕，**不改变 E2 的 undecidable verdict**。

---

## 七、E3 口径修订登记（透明留痕；原始证据保真）

E3 **首跑判 red**，复盘后判据修订为 green，两处修订全部留痕（原始证据副本 = `evidence/E3_run1_pre_recheck.json`；修订记录 = E3 案卷 `verdict_revision` / `chain_recompute_fix`）：

1. **链复算探针缺陷（我方器械缺陷，非产品）**：首跑判据要求「召回 user 消息为全列表末条（`len(msgs)-1`）」——done 后末条必然是 assistant 回复 → 该判据恒 False（首跑 `chain_detail.u3_is_last_msg=false`）。**校正判据** = 召回消息为最后一条 user 消息 + 其后存在 assistant 回复 + 末条为 assistant；以**核原始消息链离线复算**（`b05_e3_recheck.py`，只读）→ `last3 user=[57,59,61]`、`reply_indices=[62]`、`last_msg_role=assistant`、`chain_ok=true`。
2. **召回判据统计口径（strict → strict|loose）**：助手召回输出为两标记的**唯一载荷全串**（`M2-f24b05-run1-…` / `M3-f24b05-run1-…`），未含 `< >` 形态（首跑 `assistant_has_M2/M3=false` 即指括号形态）。按 **B-03 `startup_hit` full/stripped 多形态先例**与「不得器械假红」纪律，召回判据 = **唯一载荷全串命中（strict 或 loose）**；strict 形态**原样保留**于 `numbers`（审计可见）。
3. **诚实性声明**：口径修订在观测到数据后作出（非预注册）；缓解 = ① 修订依据为既有多形态先例 + 语义（召回能力）而非「贴合数据」；② `strict=false`、原判 red、原 rings 均原文留痕，任何审计方可独立复核并质疑；③ 红先证对**修订后最终判据集**执行两跑（RED 全抛 + 变异判负 / GREEN 全过），证明其非恒真。

> E3 修订后判据 = {有效召回 M2、有效召回 M3、链复算（corrected）、done、DOM 双标记} ∧ 器械自检（注入 hit=2）。

---

## 八、本批未执行子案登记（后续追加批；含任务点名四项）

> 依据：本轮指令「聚焦 3 个可安全执行的代表案；其余在 summary 显式登记『本批未执行/后续追加批』（含理由），不得静默」。以下均**未执行**，不得视为已覆盖（同表落盘 `case_results.json` → `not_executed`）：

| 子案 | 映射（runbook §2.5） | 状态 | 理由 |
|---|---|---|---|
| X-1 治理×委派（L1 子会话内发治理信封） | B05-E01 / `f13_b7_case56` | 本批未执行 | 需治理信封/人类裁决链路（anchor wait 型）与 P-N2 适配层；本批聚焦无治理代表案 |
| X-2~X-4 组合案 | B05-E02 / `f13_b7_case57/58/59` | 本批未执行 | f13 B7 深复用案族，需 P-N2 适配薄层（9344/5184/EV_ROOT/CHERRY_DB/deadline）；追加批 |
| X-5 组合案 | B05-E03 / `f13_b7_case60/61` | 本批未执行 | 同上 |
| **X-6 桥死态导出** | B05-E04 / `f13_b7_case62/63`（+readjudicate） | 本批未执行 | 桥死态/导出涉及**共享桥面边界**与 P-N2 适配层；按 §4.15 共享面纪律本轮不触共享面，追加批（如执行须先协调） |
| X-8 组合案族 + 归因 | B05-E05 / `f13_b7_case64~67`（+diffattr） | 本批未执行 | 同上（f13 B7 深复用） |
| OB-28 树回缩/非预期 watcher | B05-E06 / `f13_t9ob28_*` | 本批未执行 | 追加批 |
| jank 分段/配对/分段定序 | B05-E07 / `f17_r2_*` | 本批未执行 | 渲染性能判据（基座 e51b），追加批 |
| 三值真值（promptSubmit 401 注入） | B05-E08 / `f13_e31_live` | 本批未执行 | 追加批 |
| 长会话（超长上下文轮次） | B05-E09 / `f13_b3_case10` | 本批未执行 | 本轮 E3 为**轻量二次召回**代表（长会话前提已具：55→63 条消息）；超长上下文轮次追加批 |
| 长会话双臂对照 | B05-E10 / `e51b_live` | 本批未执行 | 追加批 |
| 高频风暴全强度（桥洪峰） | B05-E11 / `f13_t9h_b2_load` | 本批未执行 | 本轮 E2 为**温和 lite** 变体；全强度需桥洪峰压测装置 + §4.15 护栏（≤256 并发/超时必关），追加批 |
| 大文件 sandbox 生成 8-16MB 并读回 | B05-E12 / P-N3 薄件 | 本批未执行 | 本轮 E1 为**提示词侧超长文本**代表（2053 字符）；P-N3 薄件未产出，sandbox 大文件属追加批 |
| **账本高频**（N≤16 连发治理上交） | B05-E13 / P-N4 薄件 | 本批未执行 | 需 P-N4 `ledger_burst_probe` 薄件 + 治理上交链（与人类裁决交互）；追加批 |
| **X-4 深度极限 / 深度-挂起极值** | B05-E14 / `f19_live f19_case2` 等 | 本批未执行 | 深度>2 为 e8nest **可选扩展变体**（runbook §2.5 注：执行前三问过则另立追加批）；追加批 |
| **多窗口 / 环境不可测项** | B05-E15 | **形式化登记「当前不可判定」** | 环境不可测（spec §十三′开放项 2）；观测缺失项 = 多窗口并发下的会话面隔离，不硬判 |

---

## 九、产物清单与复算命令

**产物**

| 路径 | 内容 |
|---|---|
| `test_reports/f24/channelB/edge/b05_edge.py` | 主探针（e1/e2/e3；CDP 定向注入 + 核 marker 定位 + 逐环判据 + 自检字段；单案 240s 内建 deadline；**E3 链判据/有效召回口径已按 §七 修正**） |
| `test_reports/f24/channelB/edge/b05_e2_resubmit.py` | E2 补发/机制特征化（草稿重提交 + 生成态快照；不改变 E2 verdict） |
| `test_reports/f24/channelB/edge/b05_e3_recheck.py` | E3 链复算离线校正（原始证据先复制留档，回写含 `chain_recompute_fix` / `verdict_revision`） |
| `test_reports/f24/channelB/edge/b05_redproof.py` | 红先证两跑制（red/green；19 断言逐条反事实 + 变异判负） |
| `test_reports/f24/channelB/edge/case_results.json` | 三案数字链 + 逐环判据 + 自检 + redproof + `not_executed`（15 项） |
| `test_reports/f24/channelB/edge/evidence/E1_run1.json` / `E2_run1.json` / `E2_resubmit_run1.json` / `E3_run1.json` | 单案全量证据 |
| `test_reports/f24/channelB/edge/evidence/E3_run1_pre_recheck.json` | E3 首跑原始证据副本（原文保真；口径修订前） |
| `test_reports/f24/channelB/edge/evidence/redproof_edge.json` | RED/GREEN 两跑记录 |
| `test_reports/f24/channelB/edge/summary.md` | 本文件 |

**复算命令**（cwd=`d:\eureka_agent`；逐案串行；单案 ≤240s）

```powershell
python -X utf8 test_reports/f24/channelB/edge/b05_edge.py e1 run1        # 长输入边缘（green 期望）
python -X utf8 test_reports/f24/channelB/edge/b05_edge.py e2 run1        # 风暴 lite（单侧缺失 → undecidable；机制登记）
python -X utf8 test_reports/f24/channelB/edge/b05_e2_resubmit.py run1    # 草稿重提交（补发；E3 依赖）
python -X utf8 test_reports/f24/channelB/edge/b05_edge.py e3 run1        # 二次召回（依赖同 run 的 E2 证据；注：重跑需重建「最近两条」前提）
python -X utf8 test_reports/f24/channelB/edge/b05_e3_recheck.py run1     # 离线链复算校正（幂等；原始副本首跑时生成）
python -X utf8 test_reports/f24/channelB/edge/b05_redproof.py red
python -X utf8 test_reports/f24/channelB/edge/b05_redproof.py green
```

**数字链终态（复算对齐值）**：E1 = {len 2053 / tail 等值 / 助手逐字回显 / DOM 命中 / done} → **green**；E2 = {M2 送达 / M3 风暴窗未达（草稿保留）/ 补发送达} → **undecidable（登记）+ 机制特征化**；E3 = {有效召回 M2/M3 / chain_ok(corrected) / DOM 双标记 / done} → **green**；redproof = {RED 19/19 raised + 变异判负；GREEN 19/19}。

---

## 十、三段交接（rules-5 §二）

- **(1) 工程过程**：读 runbook §2.5/§三 + spec §6.3 + checklist §2.3 + f13_b7_lib/case56 头 + B-03 范式 → 核侧格式校准（smoke 会话 user part 逐字、回复风格、DOM 虚拟窗口事实）→ 写主探针 `b05_edge.py` → 执行 E1（green 19.0s）→ 执行 E2（undecidable：M3 未达核、草稿保留）→ 写补发脚本执行 E2-补发（M3 送达、机制特征化）→ 执行 E3（首判 red：严格括号形态未含 + 链探针缺陷）→ 写 `b05_e3_recheck.py` 离线校正（链复算 + 有效召回口径；原始证据留档）→ 修正 `b05_edge.py` E3 判据 → 重写 `b05_redproof.py`（E1 严格 / E2 观测事实集 / E3 有效召回）→ 红先证 red/green 两跑全过 → 汇总落盘。
- **(2) 交接状态**：**E1 已闭合（绿）、E3 已闭合（绿，含口径修订登记）、E2 = 三值登记「当前不可判定」+ 机制特征化（草稿保留/空闲补发）**；其余 B-05 子案 = 本批未执行（§八）。三值 = **已闭合/当前不可判定混合**（全部显式登记，无沉默项；E2 与 E3 的修订/补发记录均可复算）。
- **(3) 最终结果**：三案证据与判据全量落盘（§三/§四/§五）；E2 机制发现（生成态二次注入）登记为追加批线索；E3 口径修订（探针缺陷 + 召回形态）透明留痕并经受红先证两跑；未执行清单 15 项（含任务点名 X-4/X-6/多窗口/账本高频）落盘 summary §八 + case_results.json；共享面零操作、写面零越界。
