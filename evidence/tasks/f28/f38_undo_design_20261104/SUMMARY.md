# F28/F38 撤销语义专项推演 · 机读摘要

```yaml
schema: eureka.f28f38.undo_design_summary/1
generated_at: "2026-11-04"
status: "design-only / 未闭合"
not: ["GN-004 verdict", "human [V]", "code change", "public contract"]
writes: [".trae/documents/20261104_模块0_F28F38撤销语义专项推演.md", "test_reports/f28/f38_undo_design_20261104/SUMMARY.md"]

essence: "撤销 = 让未来不继承过去；不是让过去消失。"
core: "URSL：检查点 DAG 上的语义回退 + 前向补偿 + 显式残留 + 认知投影；append-only；三值诚实。"
conflict_root_cause: "F38 把『抗灾是多数场景』的频率判断误当能力边界；F28 把『用户需要撤销』的语义需求误当全量闪回实现。频率定默认值，语义定能力集。"
```

## 1. 三类撤销

| 类 | 恢复对象 | 成功判据 | 目标选择者 |
|---|---|---|---|
| 行动回滚 | 消息/文件/片段 | 产物回前值或显式残留 | 人类指向 |
| 认知回滚 | 决策上下文（假设/替代/证据） | 未来不继承该决策，旧决策可追溯 | 决策边界 |
| 抗灾恢复 | 系统状态 | 目标 MD5 复原 + 邻域不变 + coverage 诚实 | 系统（最后安全点） |

## 2. URSL 分层

| 层 | 提供 | 不提供 |
|---|---|---|
| **F38 / cui.core** | journal、checkpoint(DAG)、root/CAS、rollback、coverage、retention、timeline/blame、anti-disaster(FC27) | 用户意图、UI、能力命名 |
| **F28** | revert/unrevert/compact/fork、幂等类（natural/convergent/replay/creative/terminal/local）、能力矩阵、意图对齐 | 存储/哈希/回滚原语 |
| **URSL** | intent→τ→R/D(R)→comp→residual→supersede→receipt | 第二套回滚实现 |

## 3. 形式化（要点）

```text
τ(I) = 最近 c ∈ ancestors(head)  s.t. c.seq ≤ lower(I) ∧ safe(c) ∧ dominates(W(I))
R = (W(τ,head) ∩ scope(I)) ∩ Eff_rev
X = Eff_irr(I)
Undo(state,I) = (guarded_apply(W,R), H⌢[undo/comp/residual], C∪{c_new: parents=[τ], supersedes=head}, receipt)
coverage: complete ⇔ conflict=∅ ∧ skipped=∅ ∧ X=∅ ∧ verify_all ∧ coverage(τ)=complete
          partial  ⇔ 有 conflict/skipped/X 或 τ.partial
          undecidable ⇔ 缺证据/外部未知/无安全点
idempotency: key = H(session, τ.seq, sorted(R), hash(I), policy_version)
```

## 4. 技术裁决（有自然答案，不需人类裁）

| # | 裁决 | 答案 |
|---|---|---|
| T1 | 历史可改写? | append-only，永不改写 |
| T2 | 前像存储 | content-addressed CAS + OID |
| T3 | 历史结构 | checkpoint DAG（多亲/分支/supersede） |
| T4 | 重复撤销 | 幂等键 |
| T5 | 删除 | tombstone→grace→sweep |
| T6 | 删除 vs 补偿 | 补偿优先 |
| T7 | 并发保护 | expected_post_image 守卫 |
| T8 | 完成状态 | 三值，skipped/conflict/residual 必降级 |
| T9 | 回滚权限 | capability 单次 + root/paths/TTL |
| T10 | 不可逆副作用 | 独立 residue ledger，用户可见 |
| T11 | 结果呈现 | UndoReceipt（机器+人话） |
| T12 | 创意动作撤销 | branch/tombstone，不删除 |
| T13 | 契约撤销 | 不自动；s0601/Geass + 人类 |
| T14 | 锚点 | 不重写；只追加更正投影 |
| T15 | 被撤销动作重放 | 禁止静默；幂等键 + supersede |
| T16 | 保留 | keep-set 含 receipt/open branch |
| T17 | 压缩撤销 | 从 journal 重展开；摘要 superseded |
| T18 | 重做 | 一等动作，对称 receipt |

## 5. 需人类裁的意图分叉（9 项）

| ID | 问题 | 选项 | 推荐 | 为什么是意图 |
|---|---|---|---|---|
| **F1** | 撤销作用域/默认粒度 | A 上一动作 / B 上一回合 / C 任意检查点 / D 选区 | A+B+C+D，默认 **B** | 定义「刚才」多大；产品承诺 |
| **F2** | 不可逆副作用 | A 阻断 / B 残留确认 / C 自动补偿 / D 风险分级 | **D** | 风险偏好与残留责任 |
| **F3** | 认知回滚边界 | A 产物 / B +对话决策 / C +锚点 / D +契约 | **B**；C 显式；D 永不自动 | 「让世界回去」vs「让人忘记」；制度层不可撤销 |
| **F4** | 就地 vs 分叉 | A 就地 / B 总分支 / C 混合 | **C** | 被撤销工作是销毁还是保留 |
| **F5** | 保留/GC 地平线 | A 永久 / B 时间+N+版本 / C 滑块 / D 分层 | **B+C+D**；receipt 不 GC | 承诺撤销多久；成本取舍 |
| **F6** | 是否一等动作 | A 一等 / B 上下文 / C 隐藏 | **A 目标，B 主入口** | 产品身份与用户心智 |
| **F7** | 完成语义 | A 尽力 / B 事务 / C 最终一致 | **B** | UI 说「已撤销」时能信什么 |
| **F8** | 压缩/分叉撤销 | 压缩 A 重展开/B 摘要+原文/C 禁止；分叉 D 删除/E abandoned | 压缩 **B**；分叉 **E** | 信息损失 vs 工作保留 |
| **F9** | 跨会话/共享面权限 | A 自由 / B capability+审批 / C 禁止 | A 本地，B 跨面，C 兜底 | 谁有权改写共同历史 |

## 6. 合并路线

```text
P0 URSL 语义契约（文档；人类裁 F1–F9）                    [归属: 主线程/人类]
P1 F38 V1.2 底座加固（G1/G2/G4/G5/G7/G8/G9/G10 + FC30）   [归属: F38]
P2 F28 映射/UI（revert 双腿 / unrevert redo / compact / fork / receipt） [归属: f28]
P3 C8（i18n canonicalizer 独立车道 + 回退演练=DR 面 P1–P4） [归属: 工具叶/f28 C8]
P4 I4 契约边界（UndoPlan schema 模板；public 走 s0601）      [归属: f28 I4 + Geass]
P5 一等撤销体验 + 人类 [V]                                 [归属: 产品/人类]
```

## 7. 三个位置判断（C8 / 回退 / I4）

| 项 | 自然位置 | 不是 |
|---|---|---|
| **C8 i18n** | 内容投影规范化（canonicalizer + 一次性迁移 + 值零变更证明） | 不是撤销语义；不是 f28 打补丁 |
| **C8 回退演练** | URSL 的 disaster-recovery 面（`restore(checkpoint_ref)`，系统选目标） | 不是 `undo(intent)`；不是产品撤销验收 |
| **I4** | 能力语义的契约边界（值权威/结构权威/投影三层），URSL 契约的模板 | 不是撤销功能；不是第二套语义源 |

## 8. 理论引用（最短清单）

```text
10_discrete.tex:20-49, 96-104, 121, 136-148
09_long_horizon.tex:63-71, 76-86
06_eukaryon.tex:188-204, 198-202
03_definition.tex:29-35
04_conditions.tex:21-27, 70-80, 143-151, 164-170
AC技术报告/09_limitations.tex:81-102
12_feedback.tex:61-63
14_discussion.tex:103
F38: _contract §4/§14.1-14.4; 00 §1.1-1.7; 14 FC27; spec.md:212
F28: spec §一 I2/I5, §三 C1-C8; wp0 capability_matrix §五; intent_alignment §二; c8 PROPOSAL; i4 BOUNDARY
```

## 9. 诚实边界

```yaml
unclosed:
  - "F1–F9 人类选择未定"
  - "F38 G1/G2/G4/G5/G7/G8/G9/G10 未修"
  - "F28 U1–U6 未接"
  - "FC27 RTO/SA/稀疏恢复 [未实测]"
  - "撤销 UI 延迟目标未定"
  - "跨会话/共享面治理路径未定"
  - "压缩后模型上下文丢失的残留归类未定"
  - "撤销是否自动更新锚点未定"
not_claimed: ["闭合", "GN-004 通过", "人类 [V]", "代码已改", "public 已改"]
```
