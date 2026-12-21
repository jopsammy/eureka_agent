# f37-anchor-discovery · 实验组结论登记（GL-EXP）

- 日期：2026-11-12
- 角色：实验组中层 lead（GL-EXP）
- 性质：对**已固定方案**的本机小规模实验验证与澄清；**不改架构方向、不裁决开放问题、不宣称闭合**
- 主交付：`test_reports/f37/drift/anchor-discovery/report/index.html`（中文）+ `report/charts/*.png`
- 原始数据与脚本：`test_reports/f37/drift/anchor-discovery/exp/**`
- 独立核验：`exp/verify/**`（11 PASS / 0 MISMATCH / 1 GAP）
- 纪律：唯一测试入口 F40 适配器；单案 ≤120s、整轮 ≤300s、stall 30s；不弹窗；不跑 dev/live；不写产品面

---

## 1. 实验结论摘要（四值）

| 实验 | 结论 | 关键实测 |
|---|---|---|
| E1 基线 + 头部探针 | **PASS** | 1e4：枚举 38ms / 全文 1.61s / 探针 1.55s；探针对 2KB 小文档几乎无收益（命中文件双重打开更慢） |
| E2 USN Journal | **BLOCKED** | `CreateFileW(\\.\D:, GENERIC_READ)` → WinError 5（非管理员）；未产生任何 Δ 数字；元数据 `queryjournal` 可读但记录不可读 |
| E3 写路径自注册（SQLite） | **PASS** | 1e5：写入 10,860 行/s、按 id 71.6µs（有效 O(1)）、312 B/行（29.8MiB）；有/无索引 count 48.8× |
| E4 MMR / roaring | **PASS** | MMR 5000 叶 58.8ms（摊还 11.8µs/次）；旧 Merkle 1000 叶 7.81s（500→1000=4.74×，O(n²)），5000 外推 219s；MMR 根与旧 Merkle 根全串等价 |
| E5 组合端到端 | **PASS** | 1e4 基线 2.49s；Δ=1/10/100：全扫 123/125/154ms vs Δ 路径 0.52/2.06/24.8ms（234.6×/61.0×/6.22×）；检测 3.45µs（与 N 无关） |

## 2. 对已固定方案的澄清（非改向）

1. **D1/D3 的稳态主张成立**：变更信号路径处理数严格 = Δ，耗时与 N 解耦；O(1) 检测为 µs 级常数。前提是「变更信号可用」。
2. **D2 头部探针需要限定适用面**：收益来自「大文档跳过剩余读取」与「单次打开续读」；对大量 2KB 小文档几乎无收益，甚至因重复打开而略慢。建议后续实现采用「同一句柄读前 4KB，命中后继续读」并按文档大小阈值启用。
3. **索引层（S4）收益确定**：MMR 直接消掉旧 `MerkleDAG.add_leaf` 的 O(n²)（1000 叶 7.81s → MMR 毫秒级；5000 叶 58.8ms vs 外推 219s）；roaring 位图 A=1e5 单查询 4.7µs。MMR/roaring 用标准库最小实现即可，无需第三方依赖。
4. **A2 USN 是能力面门控**：本机非提权环境不可用。若以 A2 为主变更源，必须接受「提升权限的发现 worker」这一部署前提；否则走 A3/A4 降级并显式标 DEGRADED。
5. **首次/重建 O(N) 无法消除**：1e4≈2.5s、1e5≈16–25s、1e6≈166–249s（外推）。这是诚实下界，不应包装成 O(1)。

## 3. 外推口径与不确定度

- 1e4 及以下为实测；1e5/1e6 为模型外推（线性 per-file / 幂律拟合）。
- E5 Δ=1 的模型值（0.248ms）低于实测（0.524ms）约 2.1×（固定开销未计入）——核验叶指出，报告已按「1e4 实测 + 模型下界」表述。
- 外推未计目录遍历/页缓存/NTFS 元数据的非线性，故 1e5/1e6 耗时为乐观下界；不改变量级结论。

## 4. 需人类裁的开放问题（与 decision.md 联动）

- **OQ-A**：是否允许「一次性全量基线 O(N) + 增量位点」，并把 `drift:220` 改述为「禁止把全仓扫描作为每回合枚举源」？（E5 证明首次基线不可避免）
- **OQ-C**：A2 USN 是否作为主变更源（需提权 worker）？还是 A1+A4 为主、A2 可选？
- **OQ-D**：加权口径是否以「覆盖率/性能」优先（S2+S4）？
- **R5**：D2 探针是否改为「单次打开续读 + 大文档阈值」？
- **OQ-F**：索引落点 L3 单库 + U2 投影器 vs 独立库/worker？
- **R3**：USN 回绕的 rebaseline 阈值（本机 Max 652.8MB / Delta 81.5MB，阈值未定）。

## 5. 建议下一步（不越权）

1. **P1 索引层先行**：落 MMR + roaring 最小标准库实现，替换旧 MerkleDAG 的 O(n²)（收益确定、契约零冲突）。
2. **P2 写路径自注册**：配「旁路/存量漏检 → DEGRADED」显式语义。
3. **P3 USN 可行性验证**：在**提权上下文**重跑 `exp/e2/run_e2.py`，确认 `FSCTL_READ_USN_JOURNAL` 稳定可用后再落 worker。
4. **P4 Git 兜底**：非 NTFS / 无卷权限环境。

## 6. 证据索引

| 对象 | 路径 |
|---|---|
| 中文 HTML 报告 | `test_reports/f37/drift/anchor-discovery/report/index.html` |
| 图表（6 张） | `test_reports/f37/drift/anchor-discovery/report/charts/*.png` |
| 图表生成器 | `test_reports/f37/drift/anchor-discovery/report/make_charts.py` |
| E1–E5 原始结果 | `test_reports/f37/drift/anchor-discovery/exp/eN/result.json` + `runs/**` |
| 独立核验 | `test_reports/f37/drift/anchor-discovery/exp/verify/{result.json,VERIFY.md,runs/**}` |
| 共享基线 | `test_reports/f37/drift/anchor-discovery/exp/_harness/common.py` |

## 7. task_id 台账（逐字）

| 阶段 | subagent_type | task_id |
|---|---|---|
| E4 | general | `ses_e3036e700ffe53V7hUGRVW9eMA` |
| E1 | general | `ses_e30319efbffe4YgzcWc0Vc5qwa` |
| E3 | general | `ses_e302ddf9effeVNN4lCGpzSlEEm` |
| E5 | general | `ses_e302b4897ffepVQR2eo3VYaRcS` |
| E2 | general | `ses_e3025f5d3ffeLZuVPqheXKzfzI` |
| D-Verify | general | `ses_e3021e77bffeER2UhuQnJm7k3K` |
