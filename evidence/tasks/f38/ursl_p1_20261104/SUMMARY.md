# URSL P1（F38 底座加固）证据摘要

> 批次：`ursl_p1_20261104` · 写面：`modules/模块14_崔判官系统/**` + F38 四锚 + 本目录
> 三值口径：**P1 未过 GN-004 T2 前，全部 G 项 = 未闭合**；本目录只证明「实现 + 通道 A 证据已落」，不宣称全闭合。

## 1. 命令与结果

```powershell
python -m pytest D:\eureka_agent\modules\模块14_崔判官系统\tests -q
# 231 passed, 113 subtests passed in 57.86s
```

- 既有 208 tests 零回归；新增 23 tests（`tests/test_cui_ursl_p1.py`）。
- 抗灾 5/5 复跑：`anti_disaster.txt`（5 passed / 7 subtests / 12.75s）。
- 复算入口：`run_p1_evidence.py`（生成 `pytest_full.txt` + 全部 JSON）。
- 机器可读元信息：`run_meta.json`。

## 2. G 项（逐项三值 = 未闭合）

| 项 | 实现 | 证据文件 |
|---|---|---|
| G1 reverse delta 持久化 | CAS + journal `kind=reverse_delta` + attach 重放；真子进程撤销 | `fresh_process.json` |
| G2 protected 注入 | `protected_prefixes` 注入；`public/` 恒保护 | `red_first.json`（G1/U6/U9/U10/U11/G8 矩阵） |
| G4 skipped 降级 | `complete` 仅当 `applied==requested ∧ conflict==0 ∧ skipped==0` | `red_first.json` |
| G5 OID 归一 | `sha256:` / `md5:` 前缀统一 | `red_first.json` / 测试 |
| G7 checkpoint DAG | `parents` / `supersedes` / `branch_id`；`dag/node/parents_of/children_of/heads` | `red_first.json`（U9） |
| G8 residue ledger | `Residual` + `ResidualLedger` append-only；两 disposition 分列 | `red_first.json` |
| G9 control undo/restore | `cui.control/1.1.0`；`eureka.undo.receipt/1` / `eureka.restore.receipt/1` | `contract_roundtrip.json` / `ursl_fc30.json` |
| G10 keep-set | receipt/open branch pinned；version_drop 排除 pinned | `red_first.json`（U11） |

## 3. 红先证（两跑制）

`red_first.json` 六案，全部满足：

- RED = 反事实断言 → `AssertionError`；
- GREEN = 正向断言 → `pass`。

覆盖：G1 持久化、U6 guard、U9 旧分支保留、U10 skipped 降级、U11 receipt pinned、G8 AUDIT 不计失败。
`red_first_g4.json` 为 G4 单案补充。

## 4. 器械自检

`selfcheck.json` 观测动作均发生：

- checkpoint root 存在；
- reverse delta 存在；
- CAS 中 before 字节 = `old-a`；
- journal 记录数在 undo 后增长；
- undo receipt 已落 journal；
- 文件已复原为 `old-a`。

## 5. 契约回读（生产写 → 消费读）

`contract_roundtrip.json`：

- reverse_delta 字段集 = `kind/content_oid/before_hash/result_hash/post_hash`；
- undo receipt 字段集覆盖 `v/receipt_id/request_id/request_intent_key/undo_key/session_id/target/applied/conflict/skipped/legs/residuals/out_of_scope/undecidable/verdict/cognitive/status/ts`；
- journal 回读 root / verdict 与写入一致。

## 6. URSL-FC30（P1 范围）

`ursl_fc30.json`：

- U6 capability 单次（复用 → `CUI-E-401`）；
- U9 append-only + 旧分支保留；
- U10 `complete` / `partial`（全 skipped）/ `undecidable`（target coverage）；
- U11 `redo_ref` 指向旧 head；receipt/open branch keep-set 由 `red_first.json` U11 案覆盖。

**不替代 FC27 抗灾。**

## 7. 未闭合 / 接续

1. 全部 G1–G10：**未闭合**（GN-004 T2 未执行）。
2. `_contract` 的 `cui.control/1.1.0` MINOR append 未做（本轮写面不含 `_contract`，转 F38 owner）。
3. P2a-1 不在本批（URSL tasks §十 记录另一叶已实施、待独立复核）；P2b redo/compact/fork 未开始。
4. V-URSL-3 跨模块传输未裁（P1 不需要）。
5. 未起 dev、未碰共享核 4096 / 桥 8770、未 git。
