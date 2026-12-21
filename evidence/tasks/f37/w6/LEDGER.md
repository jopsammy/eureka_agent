# W6 批次台账（第二落点）

> 位置性质：`test_reports/f37/w6/LEDGER.md` = W6 的 `task_id` / 派发 / 偏差登记落点
> （rules-7 §四「第二落点」；与本目录 `README.md`、`redgreen/evidence/redgreen_summary.json` 互为交叉引用）。

## 1. 本批派发

| 项 | 值 |
|---|---|
| 批次 | f37 · W6 · **P0**（harness + 10k 语料） |
| 本组 lead | W6（主线程拉起；**本组 lead 的 `task_id` 由主线程从 task 工具结果捕获并回填 `tasks.md`**，本文件不自称 ID） |
| 时间（本机） | 2026-10-29 |
| 派叶 | **0 个**（指令：默认不派叶；如需最多 1 并发） |
| 叶 `task_id` | 无（未派叶） |
| 并发重实例 | 0（未启 dev；仅 Python 进程，秒级结束） |

## 2. 交付清单与证据指针

| ID | 交付物 | 证据 | 状态 |
|---|---|---|---|
| W6-01 | `corpus/gen_corpus.py` + `corpus_10k.jsonl`(+manifest) | `corpus/evidence/gen_corpus_10k.json`、`gen_corpus_self_test.json` | 装置绿；100k/1M 未生成 |
| W6-02 | `diff/run_diff.py` | `diff/evidence/diff_self_test.json` | 装置绿；真实适配 P1 |
| W6-03 | `crash/run_crash.py`（10 点） | `crash/evidence/*.json` + `summary.json` | 装置绿；真实路径 P1 |
| W6-04 | `fault/run_fault.py`（8 类） | `fault/evidence/*.json` + `summary.json` | 装置绿；真实路径 P1 |
| W6-05 | `concurrency/run_concurrency.py`（3 案） | `concurrency/evidence/*.json` + `summary.json` | 装置绿；真实路径 P1 |
| W6-06 | `perf/run_perf.py` | `perf/evidence/perf_self_test.json` | 装置绿；**无产品性能结论** |
| W6-07 | `redgreen/`（3 模板 + 校验器） | `redgreen/evidence/redgreen_summary.json` | 装置绿；矩阵 43（product=0） |
| W6-08 | `regression/run_regression.py` | `regression/evidence/regression_self_test.json` | 装置绿；产品套件执行 0 |

## 3. 三值状态（rules-5 §二）

- **已闭合**：W6 P0 的装置层（26 条 `harness-self-test` 证据全绿，逐条带 `self_checks` + `red_first`）。
- **未闭合**：43 条 checklist 通道 A 用例（`product-case` = 0）；1M 语料；真实适配；live 类。
- **当前不可判定**：无（本批所有装置自检均成立；无「观测动作未发生」的案例）。

**明确不宣称**：B7 闭合、通道 A 全绿、C-f37-8 达成、R9 任何结论。

## 4. 偏差 / 风险登记（不沉默）

| # | 事项 | 处置 |
|---|---|---|
| 1 | `.trae/documents/` 变更档：本批新增了 harness 代码，但写面被限定为 `test_reports/f37/w6/**` | 按 topology §三（W6 owner）执行；变更留痕 = 本文件 + `README.md` + 各案 evidence。**登记为知悉偏差**，供 GN-004 判定；如需补档由上级决定在 `w6/` 内补写，不越界写 `.trae/documents/` |
| 2 | W2/W3 的 P0 代码（`b7_readmodel.py` 等，2026-10-29 03:0x 落地）已出现 | **本批不消费**：接口仍在漂移，接未冻结接口产出的证据不可复核。真实适配留 P1（钩子契约已写进 `diff/run_diff.py` 的 `REAL_ADAPTER_REQUIREMENTS` 与 README §5.1） |
| 3 | W2 在其 `EVIDENCE.md` 自称 A-L1-01 / A-L7-02 等为 ✅ | **组级不采信自述**：`check_redgreen.py` 只采信 `evidence_kind=product-case` 的结构化证据；Markdown 自述不进矩阵。P2 由 W6 复核后转成 product-case 证据 |
| 4 | 差分/故障/并发 harness 的 `green` 是 toy 上的绿 | 已在每条证据 `notes` 与 README §4 显式标注「装置有效 ≠ 产品结论」，防 W7 门误引 |
| 5 | perf 的 `fast p95≈1.7 ms` 是 **mock 全扫**，不是产品 replay | 同上；产品阈值表 `PRODUCT_THRESHOLDS` 只登记不代跑 |
| 6 | 语料 `rationale` 内嵌 `[b7:<key>]` 比例默认 1/4 | 供 basis/去重用例复用；W4 若需不同分布用 `--b7-key-mod` 复算（不改生成器） |

## 5. 复算入口（一次跑完）

```powershell
cd D:\eureka_agent
python test_reports/f37/w6/corpus/gen_corpus.py --rows 10000 --out test_reports/f37/w6/corpus/corpus_10k.jsonl --validate-schema
python test_reports/f37/w6/diff/run_diff.py --self-test
python test_reports/f37/w6/crash/run_crash.py --self-test
python test_reports/f37/w6/fault/run_fault.py --self-test
python test_reports/f37/w6/concurrency/run_concurrency.py --self-test
python test_reports/f37/w6/perf/run_perf.py --self-test --runs 50
python test_reports/f37/w6/regression/run_regression.py --self-test
python test_reports/f37/w6/redgreen/check_redgreen.py
```

## 6. 下一批入口

1. **P1**：`--adapter real` 接 W2；`crash/fault/concurrency` 的 toy 换真实路径（断言不变）；
   只有 `evidence_kind=product-case` 才能进 C-f37-8 矩阵。
2. **P2**：1M 分片生成 + 拼接 sha256 等值校验；`check_redgreen.py --strict-product` 作为门。
3. **W7**：`G-F37-3 live 门` 需要的红先证汇总由 `redgreen/` 提供，但 live 类判据（桥 healthz p99 /
   CPU 回落）不在 W6 P0 范围。

---

## 7. P2 批次（2026-10-29，真实链路）

| 项 | 值 |
|---|---|
| 批次 | f37 · W6 · **P2（真实产品链路验证，只读/临时副本）** |
| 派叶 | **0 个**（未派叶，无 `task_id`） |
| 并发重实例 | 0（未启 dev；仅短命 Python 进程与 worker 子进程） |
| 结论 | 通道 A **38 绿 / 2 红 / 2 未执行 / 1 仅装置就绪**；**不宣称 B7 闭合** |

### 7.1 三值状态

- **已闭合（本批可判部分）**：38 条通道 A 用例（见 `redgreen/REPORT.md` §8）。
- **红（真实缺陷/未落地）**：
  - `A-L5-02`：位翻转（JSON 合法）时 worker `integrity` 仍为 `ok`，证据静默丢失；W1 manifest 未接入输出层。
  - `A-L0-04`：`public/interface_stub/U1_governance_ledger.pyi` 缺 `replay_fold` / `watermark`（CH-1 s0601 未提交）。
- **未执行**：`A-L4-03`（legacy 回滚，需桥）、`A-L8-03`（桥 healthz p99，需单窗口）。
- **仅装置就绪**：`A-L10-03`（缺 VCS 基线）。
- **当前不可判定**：无（所有已执行用例的器械自检均成立）。

### 7.2 偏差 / 发现登记

| # | 事项 | 处置 |
|---|---|---|
| 1 | 1M `full_replay` 的 `list()` 物化触发 `avail 6084MB < 6144MB` 护栏 | 已停手；1M 差分改 harness 流式 oracle（O(1) 内存），偏差写入证据 |
| 2 | 1M 差分 5 组（非 50 组） | 50 组必超 5 min 硬上限；已在证据与报告登记 |
| 3 | 100k 冷建 12 前缀 + 38 全量 | 前缀语义（独立冷建）与 5 min 上限折中；组数仍为 50 |
| 4 | 真实账本 0 条【锚点域】肯定裁决 ⇒ mask 全 0 | 真实数据事实；四值上半部由 support-rich 合成语料覆盖（100k/1M） |
| 5 | 跨进程 `last_generation` 不持久（同代重跑多 1 趟） | 判据钉「outbox 不增长」；建议落侧车（未改产品） |
| 6 | 真实账本 live 增长（10,107→10,123） | 所有证据以运行时快照为准（sha/行数/字节均记录） |

### 7.3 复算入口（P2）

```powershell
python test_reports/f37/w6/live_once/run_real_once.py
python test_reports/f37/w6/live_once/run_stability.py
python test_reports/f37/w6/live_once/run_history_spans.py
python test_reports/f37/w6/live_once/run_closure_event.py
python test_reports/f37/w6/diff/run_diff_real.py --case 10k_real
python test_reports/f37/w6/diff/run_diff_real.py --case 100k
python test_reports/f37/w6/diff/run_diff_real.py --case 1m
python test_reports/f37/w6/perf/run_perf_real.py
python test_reports/f37/w6/crash/run_crash_real.py
python test_reports/f37/w6/fault/run_fault_real.py
python test_reports/f37/w6/concurrency/run_conc_real.py
python test_reports/f37/w6/contract/run_contract_real.py
python test_reports/f37/w6/regression/run_regression_real.py
python test_reports/f37/w6/redgreen/check_redgreen.py
```

### 7.4 复跑更正（2026-10-29，W3 完整性门落地后；覆盖 §7.1 的三值计数）

| 项 | 复跑前 | 复跑后 |
|---|---|---|
| A-L5-02 | 红（worker `integrity=ok`，证据静默丢失） | **绿**：`integrity=failed`（`tail_sha_mismatch`）、outbox **0**、supported 0；对照完整侧车 ok/12 |
| A-L0-04 | 红（存根缺签名） | **仍红**：**实现已落地**（`U1.replay_fold/watermark` 可调用）、**契约未提交**（pyi 仍 1.0.0，s0601 待提交） |
| A-L10-03 | 仅装置就绪 | **绿（哈希+mtime 窗口）**：`public/**` 48 文件最新 mtime 2026-10-24、`.anchors/**` 87 文件最新 2026-10-21，均早于批次起点 2026-10-29T03:19:15；两个 public 文件 P2 期 sha256 与当前一致；两棵树全量 sha256 已存为结束快照。**限制**：无 VCS 基线、mtime 可伪造，只证明本批窗口内未写入 |
| 矩阵 | 38 绿 / 2 红 / 2 未执行 / 1 仅装置就绪 | **40 绿 / 1 红（A-L0-04）/ 2 未执行（A-L4-03、A-L8-03）** |

复跑命令与计数：

```powershell
python test_reports/f37/w6/fault/run_fault_real.py            # 9/9 绿（bit_flip-e2e 红→绿），3.9 s
python test_reports/f37/w6/contract/run_contract_real.py      # 契约绿；ch1-stub 红（impl=True / contract=False）
python test_reports/f37/w6/contract/run_write_surface.py      # 绿（A-L10-03）
python -m pytest modules/模块0_核适配层/test_b7_worker.py `
                 modules/模块0_核适配层/test_b7_bridge_integration.py -q   # 33 passed, 17.44 s
python test_reports/f37/w6/redgreen/check_redgreen.py         # 59 条证据，matrix 40/1/2
```

未闭合项（复跑后）：**A-L0-04**（CH-1 s0601 未提交，契约面红）、**A-L4-03**（legacy 回滚，留 W7）、
**A-L8-03**（桥 healthz p99，留 W7）。**不宣称 B7 闭合。**
