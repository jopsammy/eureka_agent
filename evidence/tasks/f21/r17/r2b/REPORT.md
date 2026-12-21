# F21 R17 lane R2b 报告：4 红之二——f19e5 R2C + DelegationGroup.f18a5 ×3 修复（renderer-browser）

> 执行 = 2026-10-12 00:55~01:15 · 人类批「4 红全修」· 依据 = R15R 定性归档（`test_reports/f21/r15/r/REPORT.md` §二-3/§二-4）。
> 变更档 = `.trae/documents/20261011_模块8_R17_f19e5与f18a5修复.md`（rules-6 doc-first，s0401 ALLOWED：工程交接锚点格式合规 + 测试档属免检通行区）。
> 纪律：node 经 Python subprocess（`run_r2b.py`，无窗 `creationflags=0x08000000`）；单跑 deadline ≤290s（实测最长 ~25s）；**未启动 dev/核/桥**（live 留 R17 收口批）；收尾零残留进程（25 分钟窗口实测无新 chromium/node）。
> 改动面：**仅 2 个测试档**（f19e5 / f18a5）；生产代码零改动（`turnCoalesce.ts` / `DelegationGroup.tsx` 仅只读依据）。

## 一、两案根因与修复决策

### 案一 f19e5 R2C（1 例）——R13D 合并语义下的测试基线陈旧（改测试，理由见下）

- 红：`expected [ 'a-empty', 'u1' ] to include 'a-content'`。
- 根因：R13D（10-11）引入渲染层回合合并（`turnCoalesce.ts` 接入 `AgentSessionMessages.tsx:176`），同回合相邻 assistant 碎片合并为单一消息、**锚 = 首片段**（核 `round_<首条 record>` 同口径）。R2C 夹具 `[u1, a-empty(UNKNOWN), a-content(MAIN_TEXT)]` 两片段相邻 ⇒ 合并体 id=`a-empty`（blocks=[blk-unknown-1, blk-text-1]）⇒ 渲染 `a-empty`（携带内容、过可见性），`a-content` 不再独立成泡。R15F 消融已钉死红因 = R13D 语义（非缺陷）。
- **决策 = 更新测试到 R13D 语义（不禁用/不放宽）**：不动 coalesce——锚首片段为有意设计（锚 id 稳定性防流式期重挂载 + 核同构）；改锚会连带击穿 `turnCoalesce.r13d/r15f` + `AgentSessionMessages.r13d/r15f` 四套件。重基线保留全部原关注点并**增强**：① user 恒渲染；② 合并锚渲染（在场即蕴含过可见性过滤）；③ 次片段不独立成泡；④ 恰 2 泡防重复；⑤ **合并体载内容块**（`data-msg-blocks` 观测面新增，原「空泡不得渲染」的合并语义置换断言——防「合并丢内容」）。

### 案二 f18a5 G1/G2/G4（3 例）——观测面重合致命中翻倍（16 = 8×2），改测试夹具

- 红：`expected [ 'A5-0', 'A5-0', 'A5-1', …(13) ] to have a length of 8 but got 16`（相邻成对签名）。
- 定位（DOM 实拍 + 源码）：每条目恰两处 `[data-block-id]`——① 生产包装层 `GroupItem data-block-id={block.id}`（`DelegationGroup.tsx:228`，与 ToolBlockGroup 同型包装锚；live 探针通用消费），② 测试轻桩根同携该属性（f18a5 mock）。**非组件双渲染**（sections 每条目恰一渲染；真 SubagentBlock 根锚 = `data-gov-block="delegated-block"`、无 `data-block-id` ⇒ 生产每条目恰一命中）；**非数据双份**；**非 R13C 族**（R13C = store 同块双实体，本档 = 同块单实体双属性命中）。红窗口起点：10-05 该档 4/4 绿（F18A5 落档）→ 10-07 R8 已见红（包装层属性为 10-05 后某飞线追加、未留档）。
- **决策 = 轻桩归还 `data-block-id`**（断言零修改、强度不变；生产锚保留——包装层定位锚既定模式 + 有 live 探针消费 + 非产品缺陷；若真双渲染（同 id 双包装）仍被长度/成员断言抓住）。

## 二、红先证两跑制（§4.13）

| 跑 | 文件 | 结果 |
|---|---|---|
| 修前红（复现） | `out/red_repro_both.txt` | 4 红（R2C + G1/G2/G4）；DOM 实拍含嵌套 `GroupItem > 桩` 双份结构 |
| RED（反事实篡改 4 处：R2C 旧期望 + G1 9 / G2 A5-9 / G4 7） | `out/red_counterfactual_r2b.txt` | **4 AssertionError**（期望红侧）；且长度实况 = 8（每条目一命中复核） |
| 字节还原 | `out/sha256_green.json` + `SHA256_FINAL.txt` | 还原后 SHA 与修复态逐字节 MATCH |
| GREEN（还原后正向） | `out/green_both_final.txt` | **2 档 11/11** |

## 三、回归（定向四跑 + typecheck）

| # | 面 | 文件 | 结果 |
|---|---|---|---|
| ① | `AgentSessionMessages.*` 族 | `out/reg_agentsessionmessages.txt` | **10 档 47/47** |
| ② | Blocks 族 + `Sessions.f18a5`（相邻面） | `out/reg_blocks_and_sessions.txt` | **9 档 105/105**（含 NxM 18 / ExecutionGroup / F20B6C1 / R14E / SubagentBlock / AbortBadge / ThinkingBlock.nearEmpty / f18a5×2） |
| ③ | jsdom：`turnCoalesce`×2 + `AgentSessionMessages.r13d` + `e19Banner` | `out/reg_jsdom_family.txt` | **4 档 17/17** |
| ④ | typecheck web（tsgo） | `out/typecheck_web_r2b.txt` | **exit=0（零输出）** |

## 四、证据索引

| 用途 | 文件 |
|---|---|
| 跑批器（browser / renderer-jsdom / tc-web；deadline+无窗） | `run_r2b.py` |
| 修前红复现 | `out/red_repro_both.txt` |
| 修后绿 v1 / 红先证 RED / GREEN（还原后） | `out/green_both_v1.txt` / `out/red_counterfactual_r2b.txt` / `out/green_both_final.txt` |
| 改前 SHA / 修复态 SHA / 最终复核 | `out/sha256_pre.json` / `out/sha256_green.json` / `out/SHA256_FINAL.txt` |
| 回归①②③ + typecheck | `out/reg_*.txt` / `out/typecheck_web_r2b.txt` |
| 反事实篡改前字节备份（可复现还原） | `out/pre_cf_backup/{f19e5,f18a5}.bak` |
| 改前原档回滚资产（反演重建 · SHA 逐字节 MATCH 验证） | `out/rollback_pre/{f19e5,f18a5}.orig.tsx` + `out/rollback_verify.txt` |

## 五、未闭合 / 传递项

- **live 验证（通道 B）不在本 lane 范围**（R17 收口批统一执行；本 lane 未启 dev）。
- f19e5 档与 R13D/R15F 套件对「碎片合并」覆盖有部分重叠（登记未重构，见变更档 §5.4）。
- f18a5 包装层 `data-block-id` 的引入方未留档（R8 期「并行在飞域」疑似；建议后续 lane 补登）。
