# R13.5b · A0-static 扩展（dev 基线复用 / dev+nplus / prod build）

> 只写 `test_reports/f34/r13_5b/a0_static/**`。产品代码、模块12、cherry、public、`.eureka` **零改动**。
> 入口：`test_reports/_harness/test_entry_adapter.py`（F40，唯一入口）。三变体各 n=100。

## 1. 构造

| 文件 | 来源 | 改动 |
|---|---|---|
| `index.html` / `main.tsx` | 从 `f34/r13_5/harness/a0_static/` **原样复制**（micro-benchmark 不变） | 无 |
| `vite.config.mjs` | 重写（repo 根按本目录定位；新增 `preview` / `build`） | 仅服务端配置 |
| `run_a0b.mjs` | 新写（`A0_MODE=dev|prod|dev_nplus`；stderr 心跳） | 新增 |
| `run_a0b.py` | 新写（junction 幂等创建 + 2s 心跳 + 105s 硬墙 + finally 清理） | 新增 |

真值口径：被测组件为**真实 module-12** `ClusterTreePanel`（内部走 `ClusterTreeIso` → `ClusterTreeCanvas` → `LabelLayer`），
31 节点（root + 6 child × 4 leaf），单节点 `running → succeeded`，每样本**新建 React root + 重新挂载**。

## 2. 运行（F40）

```text
python test_reports\_harness\test_entry_adapter.py ^
  --script test_reports\f34\r13_5b\a0_static\run_a0b.py --script-arg <dev|dev_nplus|prod> ^
  --case-timeout-s 120 --whole-timeout-s 120 --step-timeout-s 30 --stall-s 30 ^
  --rss-limit-mb 1536 --approval-ref R13.5b-A0 ^
  --evidence-dir test_reports\f34\r13_5b\a0_static\f40\<arm>
```

| arm | 适配器墙实测 | 资源 | 结果 |
|---|---|---|---|
| `dev_nplus` | 16.72 s | avail min 11674→(运行中) ≥6144；child RSS ≤ 1GB | **PASS**（`f40/dev_nplus/summary.json`） |
| `prod` | 12.04 s | avail min 10735；child RSS max **960.0MB** < 1536 | **FAIL**（`red_first_failed`，见 §4） |
| `dev`（基线） | **未重跑** | — | **PASS（复用 P9 n=100）**，从 `r13_5/raw/a0_static/a0_static_20261113_115511.jsonl` 复算 |

两臂 `orphans.json` 均 `orphans: []`；清理按适配器记录的 PID。

## 3. 结果（n=100，均 n_ok=100，无截断）

| 变体 | commit/样本 | d_commit p50 / p95 / min / max | d_dom p50 / p95 / min / max | d_paint p50 / p95 / min / max |
|---|---:|---|---|---|
| dev 基线（P9 复用） | **2** | 16.85 / 44.61 / 10.3 / 80.3 | 21.00 / 58.30 / 14.9 / 68.3 | 58.80 / 71.21 / 33.7 / 87.4 |
| dev + `__eureka_r13_nplus` | **1** | 14.10 / 22.14 / 5.6 / 31.5 | 0.10 / 0.30 / 0.0 / 0.5 | 49.25 / 68.50 / 33.0 / 87.2 |
| prod build（minify:false） | 不可观测 | 7.10 / 11.21 / 5.0 / 32.5 | 5.15 / 9.02 / 3.5 / 11.5 | 52.60 / 63.99 / 41.7 / 80.4 |

原始：`analysis/a0_ext.json`；逐样本 jsonl：`raw/<arm>/samples_*.jsonl`。

## 4. 判定与限制（不得改写成因果）

| 变体 | 判定 | 说明 |
|---|---|---|
| dev 基线 | **PASS（复用）** | P9 红先证 `all_ok=true`（counterfactual commit=0 → AssertionError；measured=2 → pass） |
| dev_nplus | **PASS** | 红先证 `all_ok=true`（measured=1）；`switch_not_effective` 自检通过（`nplus_effective=true`） |
| prod | **FAIL（器械限制，非产品红）** | 生产构建中 **React `Profiler.onRender` 不触发**（React 生产版无 profiler）⇒ 100/100 `commit_count=0`，强制红先证的正向支（measured>0）不可得。`d_commit/d_dom/d_paint` 的 100 组读数与器械自检（anchor/total_nodes）均成立，但**在给定判据下不能判绿**。 |
| labels-off / rails-off 消融 | **UNDECIDABLE(no_faithful_switch)** | 产品无「不渲染标签」或「关 rail」开关：标签成员由 `labelBudgetFor` / `tierFor` / `LABEL_MAX_*`（硬编码）决定（`modules/模块12/src/domain/labelSolver.ts:23-75`；`LabelLayer.tsx:660-727`）。新增开关 = 改产品默认 ⇒ 按指令停手。**替代消融已执行**：`dev_nplus`（既有开关）隔离「Iso 几何 + 标签求解 重算 vs 结构复用」，但它**不是** labels-off。 |
| dev vs prod 差值 | **UNDECIDABLE（不可判为因果）** | prod 侧 commit 数不可观测；两侧树/构建/React 版本行为不同。仅可记「prod 更快」这一观察。 |
| dev vs dev_nplus 差值 | **UNDECIDABLE（语义漂移）** | commit 数 2→1；`d_dom` 21.0→0.1 是「等第二 commit」vs「同 commit 内翻转」的**量纲变化**，不是 DOM 写入加速 200×。**唯一硬结论**：dev 基线的 `d_dom` 含一次额外 commit 等待。 |

## 5. 异常候选（交给上层，不自行裁决）

1. **A0 基线每样本 2 次 commit**（`profilerCommits=500`/100 样本；`max_sample_commits=2`）。第二次 commit 的来源未定位（候选：
   `ClusterLabelLayer` 的 `setStage`/`viewport` 挂载效应、`ResizeObserver` 首测、或 `ClusterTreeIso` 的 ghost/replacement 状态）。
   ⇒ live 的 `D_DOM`（p50 36ms）与 dev 的 `d_dom`（21ms）**可能是同一现象**。
2. **prod 无法用 Profiler 计数**：后续若要 prod 的 commit 计数，需要产品侧其它计数源（不得为此改产品默认）。
3. `d_paint` 三变体接近（58.8 / 49.3 / 52.6 p50），提示 **paint 段 ≈ 2 帧底噪 + 少量**，不是优化主战场（候选）。
