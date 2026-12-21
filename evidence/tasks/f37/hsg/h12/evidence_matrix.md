# C-HSG-1..19 证据矩阵（H-12）
> **指标由实体读取**（H-01/H-02/H-03a/H-03b/H-04/H-05/H-06/H-07/H-08/H-09/H-10/H-11/H-12 的 JSON）；**证据路径机检**。
> **checklist 状态解析 = 最左显式状态词**（通过/部分/未执行/未闭合），非全文子串；红先证见 `matrix_red_first.json`。
> 不是“全自动语义判定”：三值状态与缺失项仍需人工/GN-004 判读。**F37 未闭合**；不代 GN-004 T3 / 人类签收。

## 统计

| 状态 | 数量 |
|---|---|
| 通过 | 14 |
| 部分 | 1 |
| 未执行 | 1 |
| 未闭合 | 3 |
| **合计** | **19** |

## 明细（指标来自实体）

| # | 判据 | 状态 | owner | 实体指标 | 缺失项 | 残余/边界 |
|---|---|---|---|---|---|---|
| C-HSG-1 | 四锚 + 价值意图 + 架构经 GN-004 + 人类批准 | **部分** | GL-0 | G-HSG-0 r4 = CAUTION-PASS (P0=0)；人类门 H1 已批准；G-HSG-2 T3 = 首轮 BLOCKED（P0-1）；修复后待复审 | G-HSG-2 (W5 收口 T3) 未闭合；人类最终签收未发生（H2）；四锚当前仍标『未闭合』 | — |
| C-HSG-2 | 文档级声明块 schema + 正反 fixture | **通过** | H-01 | valid 4/4；invalid 22/22；mismatches=0；verdict=PASS | — | public 正式落位未执行（归 CH-HSG-2，需 s0601 + Geass + 人类） |
| C-HSG-3 | 校验器 8 规则 / 批量 / <100ms / 必终止 / 精确 pointer | **通过** | H-02 | L-01~L-08；4 文件批 p95 11.8ms（target 100ms）；legacy86 p95 72.0ms；strict all 0 violations | — | — |
| C-HSG-4 | Homura 11 条硬规则 + 写后强制校验 + 补写责任 + 写面/权限迁移 | **通过** | H-03a/H-03b | 11/11 规则（11/11）；三族聚合 82 passed / 0 failed；target 20 passed / 0 failed | — | 四层工具残余（modules config deny vs a3 透传、内核 fallback、Geass catch-all）；spec §6.3 validator 工具通道形态未闭合；per-family validator 证据；写后 block 回滚闭环未 live 实测；直出卡未接入写流程 |
| C-HSG-5 | scope 注册表 + 跨 scope 覆盖规则 | **通过** | H-04 | positive 28/28；negative 13/13；scope=14 / 派生规则=37；result=PASS | — | — |
| C-HSG-6 | legacy 86 分类守恒 + 人类复核 | **未闭合** | H-05 | 三桶 62 + 12 + 12 = 86；status 74/8/4；归档草案 86 claims / 0 violations | 人类复核/批准分类表（A-C5-01 / C-HSG-6）未发生 | — |
| C-HSG-7 | 真相模型：L0 唯一权威；无自指；claim≠fact | **通过** | H-06/H-07 | H-06 L0 4/L1 5/L2 3/L3 3；H-07a 106/106；H-07b PASS；自指排除 | — | — |
| C-HSG-8 | 星座折叠：O(1) 卡、关键簇保留、无静默截断 | **通过** | H-08 | 131/131；fold==replay 60/60；red 15/15；all_ok=True | — | — |
| C-HSG-9 | signal push/pull 自描述 + 四视图 API + 边界推送 | **通过** | H-09 | 119/119；push 边界 4；pull_all_ok=True；red 16/16；组合 2520 例外 0 | — | — |
| C-HSG-10 | UI 宝石星座 + 四视图 + 语义缩放 | **未闭合** | H-10 | H-10 56/56；node 27/27；red 27/27；status=PASS；H-11 B 22/22 + 2 declared-only；DOM 用例 13 | 真实 Electron/Cherry 产品渲染层 live 未执行；人类观感/体感/可读性/动画节流未判；真实 86 legacy 会话数据接入未验证（当前为 H-10 确定性 fixture） | — |
| C-HSG-11 | 通道 A/B + 红先证 + 器械自检 | **通过** | H-11 | 通道 A 67/67 + 2 declared-only（不计绿）；通道 B 22/22 + 2 declared-only；red 42/42（A 29/B 13）；instrument_ok=True；selfcheck_ok=True | — | C-HSG-16 live 不在 H-11 范围（见 C-HSG-16，本地 harness 不代签） |
| C-HSG-12 | GN-004 T3 + 人类签收；迁移/回滚演练 | **未闭合** | H-12 | dry-run：归档 claims 86 / tombstone 86 / reopen 86；字节恢复相等=True；.anchors 不变=True；账本不变=True；seal 未 --apply | G-HSG-2 (GN-004 T3) 未闭合；人类签收（H2）未发生；真实 .anchors 封存 / tombstone U1 单写（人类窗口）未执行；真实迁移/回滚演练未在人类窗口执行（本叶仅 dry-run） | — |
| C-HSG-13 | 信任锚：能力令牌/回滚纪元/证据依赖失效（回滚=新世代+supersedes） | **通过** | H-07 | 令牌 14/14；回滚 8/8；valid_until 24/24 | — | — |
| C-HSG-14 | 结构：Merkle 包含证明 / refines roll-up / 范围偏序 | **通过** | H-07 | H-07a 106/106；Merkle 错根/错证/篡改失败；范围偏序不写 registry；root 单源 | — | — |
| C-HSG-15 | 提取 L2/L3 永不产生 SUPPORTED；无 scope/证据不影响闭合 | **通过** | H-06 | L0 4/L1 5/L2 3/L3 3；L2/L3 proposal_only；SUPPORTED 机判 []/[]；verdict=PASS | — | — |
| C-HSG-16 | push 四类边界确实发生；零上下文模型可据卡行动 | **未执行** | H-09 | 119/119；push 边界 4；pull_all_ok=True；red 16/16；组合 2520 例外 0 | live 真实会话边界：session_start / resume / pre_closure / pre_high_risk 实际触发（未执行）；零上下文模型据卡行动（未执行） | — |
| C-HSG-17 | 迁移 940/995/20/6,480 只读归因；写侧 CH 未批不宣称治愈 | **通过** | H-05 | 复算：960=20+940；940=205/394/1/340；1032=995+37；6498=6486+12；cured=False | — | 写侧 CH-HSG-1 未批准/未实施；940/995 未治愈（不得宣称治愈） |
| C-HSG-18 | 模块13 已登记到工程目录拓扑（所有权/依赖/启用） | **通过** | H-00 | 模块13 在 §一/§二；总数 15；实存 15、未登记 0；verdict=GREEN | — | — |
| C-HSG-19 | 档 A 单 scope 直出卡（不依赖 notary/fold） | **通过** | H-03b | direct/1；claims 2；notary_required=False；fold_required=False；validate_errors=0 | — | — |

## 证据路径检查

全部证据路径存在（0 missing）。

## 与 checklist 对齐

- 一致：19 / 19；差异：0（本脚本不改四锚）。
- 解析器红先证：5/5 RED 真抛出、5/5 GREEN 通过；`instrument_ok=True`（`matrix_red_first.json`）。


指标注记：

- parser：状态解析 = 最左显式状态词（通过|部分|未执行|未闭合），非全文子串；红先证见 matrix_red_first.json

## 全局未执行/未闭合项（显式）

| 项 | 状态 | 内容 |
|---|---|---|
| CH-HSG-1 | **未执行** | checkpoint_ref 空值 / per_* 写侧收紧（s0601 + Geass + 人类）；未批前 940/995 只读归因，不宣称治愈 |
| CH-HSG-2 | **未执行** | anchor/v1 + signal + adapter schema 正式落 public（s0601 + Geass + 人类） |
| C-HSG-16-live | **未执行** | 真实会话 push 四边界 + 零上下文模型行动；需人类活测窗口 |
| G-HSG-2-T3 | **未闭合** | W5 收口 GN-004 T3；首轮 BLOCKED 后待修复复审 |
| human-H2 | **未执行** | 人类最终签收（迁移分类表批准 + 档 C 收口） |
| real-migration/seal | **未执行** | 真实 .anchors 封存 + tombstone U1 单写 + 回滚演练（人类授权窗口）；本叶仅 dry-run |
| R9-L2-LIVE | **暂停** | R9 L2-LIVE 继续暂停；B7 不代 R9 闭合，R9 不代 B7 闭合 |
| four-layer-tools | **未闭合** | 四层工具残余 + spec §6.3 validator 工具通道形态 |

## 边界说明

- C-HSG-1：设计签收（G-HSG-0 r4 + 人类门 H1）已发生；W5 T3 与最终人类签收未发生。
- C-HSG-16：仅库级 + 本地 harness 证据；live 边界 = 未执行/待人类活测。
- C-HSG-12：迁移/回滚仅 dry-run；真实封存/人类签收/GN-004 T3 未发生。
- CH-HSG-1 / CH-HSG-2：均未执行；940/995 未治愈；public 落位未执行。
- C-HSG-11：H-11 的 2+2 declared-only 不计入绿；只算 machine counts。
- 任何『部分/未执行/未闭合』均不得写成通过；本叶不代 GN-004/人类签收。

**F37 闭合状态：未闭合。**
