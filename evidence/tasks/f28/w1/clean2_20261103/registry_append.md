## 三、f28 clean2 残余登记（2026-11-04）

> 只读汇总；不构成闭合声明。证据入口 = `test_reports/f28/w1/clean2_20261103/README.md`。

| 项 | 三值 | 残余 / 待办 | 责任 | 触发条件 |
|---|---|---|---|---|
| C1 WP0 正式收口 | 未闭合 | 能力矩阵穷尽机判 + 意图对齐设计冻结 + 契约判定 | f28 规划叶 | 人类 Q1 裁决 |
| C2 模块3 能力语义/运行时幂等 | 未闭合 | `capability_semantics*` 未落；f26→f28 令牌未释放 | f28 | 令牌释放 |
| C4 | 未闭合 | C4-e 会话标题归 f29；判据范围口径待裁 | f28 + 人类 | Q4（rev.2） |
| C5 | 未闭合 | 项集合一致性 / reload 持久化 / f29 命名链对账 | f28 + f29 | 追加批 |
| C6 账本失效边 | 未闭合 | 删除 fork child 后同 key 仍回放已删 id | f28 | 追加批（Q3） |
| C6 跨层其余能力幂等 | 未闭合 | revert/compact 等重复触发未端到端机判 | f28 | 追加批（Q3） |
| C7 public 半项 | 当前不可判定 | 无 pre-f28 基线；git 无 commit（public 未跟踪） | 人类/f28 | Q4 |
| C8 全局全绿 | 未闭合（本支线达成） | 他车道 `message.subagent` i18n 红 + typecheck 既有 2 错 | 对应车道 | Q5 |
| 回退演练假绿（上一轮） | 已修正登记 | `clean_20261103/rollback_drill.py` 无切割即通过；本批 `rollback_drill2.py` 严格判定 verdict=true | f28 | Q6 |

- **C3 机器面**：生产桥已消费全量路由表，真机 200/403 矩阵在案；待 GN-004 T3。
- **C6 fork 子项**：真实 UI 头取证 + 同 key 同 child + 旧桥两 child 红先证在案。
