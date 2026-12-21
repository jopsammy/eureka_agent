# W6 验证 / 1M / 混沌（组级索引 · P0）

> 支线：`f37-b7-reconcile-overhaul` · 工作组：**W6** · 本批：**P0（harness + 10k 语料）**
> 写面：`test_reports/f37/w6/**`（不含产品代码、不含 `.anchors`/`public/`/四锚）
> **本批不宣称 B7 闭合，也不宣称通道 A 全绿**：产品用例（`evidence_kind=product-case`）为 **0 条**。

## 1. 这一批做了什么（与没做什么）

| 项 | 做了什么 | 没做什么（留给后续） |
|---|---|---|
| W6-01 语料 | 确定性生成器 + **10k 产物**（10,000 行 / 3,476,337 B / sha256 `ed754007…`），逐行对真实 `public/schema/governance_event_log.schema.json` 校验 | **100k/1M 未生成**（P2 分片） |
| W6-02 差分 | harness：随机 `(L 前缀, A)` ≥50 组、五字段 + `support_mask`/`last_seq` 逐字比对、非平凡性检查、红先证 | **未接 W2 真实 fold**（P1，`--adapter real` 明确拒绝而非静默降级） |
| W6-03 崩溃 | 10 个崩溃点（outbox/append/manifest/DB/桥提交 前后）注入 + 恢复 + I1/I5/I6/I8 断言 | 未对真实 W1/W3 路径执行（P1） |
| W6-04 故障 | 8 类（撕裂尾/位翻转/schema 漂移/坏行/锚点半写/DB 损坏/账本替换/时钟回拨），每类 `correct` vs `degraded` 双实现 | 未对真实 W1/W2 路径执行（P1） |
| W6-05 并发 | 双 worker 单活、读中写、outbox 溢出 → `degraded` + 键幂等重发 | 未对真实 W3 worker/桥执行（P1） |
| W6-06 性能 | 计时/百分位/阈值断言装置（n≥50，负载敏感标注）；产品阈值登记不代跑 | **无产品性能结论**（P1/P2） |
| W6-07 红先证 | 3 份模板 + 汇总校验器（形状校验 + 43 条矩阵 + 自身红先证） | 不替代各案随案红先证 |
| W6-08 回归 | 10 个回归面的注册表 + 有界无窗执行器 + 失败感知 | **产品套件 0 条执行**（P1） |

## 2. 目录与产物

```
test_reports/f37/w6/
├── README.md                     # 本文件（组级索引）
├── LEDGER.md                     # 批次台账 / 派发 / 偏差登记（第二落点）
├── lib/w6_common.py              # deadline / Evidence / red_first / 指纹 / 无窗旗标
├── corpus/
│   ├── gen_corpus.py             # 确定性生成器（--start-ordinal 支持分片拼接）
│   ├── corpus_10k.jsonl          # 10,000 行
│   ├── corpus_10k.jsonl.manifest.json
│   └── evidence/{gen_corpus_10k.json,gen_corpus_self_test.json}
├── diff/run_diff.py              # fold vs 全量 replay 差分 harness
├── crash/run_crash.py            # 10 点崩溃注入
├── fault/run_fault.py            # 8 类故障
├── concurrency/run_concurrency.py# 双 worker / 读中写 / outbox 溢出
├── perf/run_perf.py              # 性能装置（P0 非产品结论）
├── regression/run_regression.py  # 回归注册表 + 执行器
└── redgreen/
    ├── REPORT_TEMPLATE.md        # 批次汇总模板
    ├── SELF_CHECK_TEMPLATE.md    # 器械自检模板
    ├── RED_FIRST_TEMPLATE.md     # 红先证两跑模板
    ├── check_redgreen.py         # 汇总校验器
    └── evidence/redgreen_summary.json
```

## 3. 复算命令（P0 全量 ≈ 秒级，均带 deadline、无可见窗、不启 dev）

```powershell
# 1) 语料（确定性；同 seed 逐字节一致）
python test_reports/f37/w6/corpus/gen_corpus.py --rows 10000 `
  --out test_reports/f37/w6/corpus/corpus_10k.jsonl --validate-schema
python test_reports/f37/w6/corpus/gen_corpus.py --self-test

# 2) 差分（mock 适配器；≥50 组；丢 1 bit 必红）
python test_reports/f37/w6/diff/run_diff.py --self-test

# 3) 混沌
python test_reports/f37/w6/crash/run_crash.py --self-test
python test_reports/f37/w6/fault/run_fault.py --self-test
python test_reports/f37/w6/concurrency/run_concurrency.py --self-test

# 4) 性能 / 回归装置
python test_reports/f37/w6/perf/run_perf.py --self-test --runs 50
python test_reports/f37/w6/regression/run_regression.py --self-test

# 5) 汇总（形状校验 + 43 条矩阵）
python test_reports/f37/w6/redgreen/check_redgreen.py            # P0
python test_reports/f37/w6/redgreen/check_redgreen.py --strict-product  # P2/W7 门
```

> Windows 控制台若出现中文乱码，只是 PowerShell 解码显示问题；证据 JSON 本身是 UTF-8。
> 需要控制台对齐可先 `$env:PYTHONIOENCODING="utf-8"`。

## 4. P0 实测结果（2026-10-29）

| 用例 | 结果 | 关键数字 |
|---|---|---|
| W6-01 语料 | 绿 | rows=10000 / bytes=3,476,337 / sha256=`ed75400795593c0f…` / 5×4×3 枚举全覆盖 / 12 条永久 ref 全覆盖 |
| W6-02 差分 | 绿（装置） | groups=60（distinct=60）/ mismatches=0 / 红侧（丢 1 bit）=59 组差异 |
| W6-03 崩溃 | 绿（装置） | 10/10 点；红侧 = 丢重算（I8 丢检测）/ 去重关闭（I5/I8 重复）均被断言抓住 |
| W6-04 故障 | 绿（装置） | 8/8 类；每类 `degraded` 实现被同一判据抓住 |
| W6-05 并发 | 绿（装置） | 3/3；双 worker 恰好 1 赢家；读中写 0 误解析；溢出 40 键全落地且无重复 |
| W6-06 性能 | 绿（装置） | n=50；mock 10k 全扫 p50/p95/p99 = 0.864/1.722/1.925 ms；+100 ms 注入后 p95=104 ms（判据必红） |
| W6-07 汇总 | 绿（装置） | evidence=26 / harness=26 / product=0 / matrix=43（装置就绪 20，未执行 23）/ shape 问题 0 |
| W6-08 回归 | 绿（装置） | 10 个回归面（10 存在）/ 产品套件执行 **0** |

**读法（防误读）**：以上「绿」全部是 `evidence_kind=harness-self-test` = **装置有效**，
不是产品结论。C-f37-8 要求的「通道 A 全绿」需要 43 条里有 `product-case` 证据，
当前 **0 条**，故本批状态 = **未闭合**。

## 5. 接续（P1 / P2）

### 5.1 接真实模块（P1）

`diff/run_diff.py --adapter real` 目前**显式拒绝**（退出码 2），避免静默降级。接入需要
W2 提供两个同签名调试钩子（或让 harness 用「拷贝账本前缀到临时目录 + 冷建」实现）：

```
fold_at(ref, prefix_bytes)   -> dict   # 增量读模型在给定字节水位的结果
replay_at(ref, prefix_bytes) -> dict   # 全量扫描 oracle
```

`crash/fault/concurrency` 的三个 toy（`ToyStore` / `correct|degraded` 函数 /
`ToyOutbox`）换成真实 W1/W3 路径即可，**断言函数保持不变**——这是 P0 设计时刻意保持的不变式。

### 5.2 1M 语料（P2，分片）

```powershell
foreach ($off in 0,250000,500000,750000) {
  python test_reports/f37/w6/corpus/gen_corpus.py --rows 250000 --start-ordinal $off `
    --allow-large --out test_reports/f37/w6/corpus/shard_$off.jsonl
}
# 按 offset 顺序拼接后 sha256 必须等于单次全量 --rows 1000000 的 sha256
```

`--start-ordinal` 已自检（自检项「分片切片与全域流逐字节一致」），故拼接等价不是假设。

## 6. 资源纪律留痕

- 未启 dev、未碰 4096/8770/baseline、未改产品代码 / `public/` / `.anchors` / f37 四锚。
- 每个脚本 `Deadline(≤300 s)`，循环全部有界（含 reader `max_iters`、join 超时）。
- 子进程统一 `creationflags=0x08000000`（`w6_common.no_window_kwargs`）。
- 本批未派叶 agent（并发 0）。

---

## 7. P2 真实产品链路验证（2026-10-29）

> 完整报告：`redgreen/REPORT.md`。本节只留索引与结论级数字。**不宣称 B7 闭合。**

- 真实单趟：outbox 12（全 `UNVERIFIED`）/ 第二趟 delta 0 / gauge `12·0·74`；
  账本副本只读、真实账本既有前缀未改、`.anchors` 既有文件未改。
- 差分：10k_real 50 组、100k 50 组、1M 5 组（偏差已登记），fold vs replay 与 W4 vs 独立 oracle 均 0 差异。
- 性能（负载敏感）：冷建 0.115 / 1.037 / 8.725 s；`replay_fold` p95 0.052 / 0.018 / 0.078 ms；
  单趟 0.274 s；100 submit → 2 趟；0 客户端 CPU 0.0%；1M 冷建 RSS 53 MB。
- 混沌：崩溃 6/6、故障 8/8（+1 端到端红）、并发 3/3；回归 899 passed / 0 failed。
- 通道 A：**38 绿 / 2 红（A-L0-04 CH-1 未落地、A-L5-02 完整性未接输出层）/ 2 未执行（A-L4-03、A-L8-03）/ 1 仅装置就绪（A-L10-03）**。
- 新增脚本：`live_once/run_real_once.py`、`run_stability.py`、`run_history_spans.py`、
  `run_closure_event.py`；`diff/run_diff_real.py`；`perf/run_perf_real.py`；
  `crash|fault|concurrency/run_*_real.py`；`regression/run_regression_real.py`；
  `contract/run_contract_real.py`；`lib/w6_real.py`。
- 运行纪律：全部临时副本、无 dev、每脚本 deadline ≤5 min、无可见窗、`ResourceGuard`
  （RSS 1 GB / avail 6144 MB）一次触发即停（1M `full_replay` 曾触发并改走流式 oracle）。
