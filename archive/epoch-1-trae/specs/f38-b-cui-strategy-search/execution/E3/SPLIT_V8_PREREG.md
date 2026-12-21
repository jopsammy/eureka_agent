# f38-b · SPLIT_V8 预注册（W22-B · 当前协议语料上 (arm,empty-class) 分层 · 先冻后拟合）

> **角色**：W22-B 执行叶（叶；不建代表、不主持协商、不裁定；G0 点名锚定固定叶）。不写 note / current-note。
> **性质**：在当前协议语料（PROTOCOL_ATTRIBUTION：W14+W18）上做**分层重划分**——划分键 `(arm, empty-class)`，层内确定性哈希 + 平衡半切，**保证空窗率对齐（calib≈holdout）**。先冻结后拟合；holdout 不入参数估计。
> **claim 上限（硬）**：`product_conclusion=NOT_RUN`、`is_g3_evidence=false`、`mdlt_gate=off`。

---

## §0 召回记录（逐节点三项点名；未点名 = 未召回）

> 角色 = **W22-B 执行叶**（G0 点名锚定 #1 例外）；未向下委派；lelouch 固定**叶**。

| 节点 | ① M4 | ② TSL | ③ lelouch（G0） | 产物/证据 |
|---|---|---|---|---|
| N1 读入/备锚 | 叶：只读供料，不主持 | 卡4：I-1 锚点先行（PROTOCOL_ATTRIBUTION 当前协议 = W14+W18），无涉争/停手 | 叶 ref：判闭合/接口/验收 | 本文件 §0–§2 |
| N2 冻结 | 叶：不自闭合 | 卡4：证据带路径 | 叶 §二：先冻后拟合 | 本文件冻结 body + SHA |
| N3 落盘/拟合 | 叶：只写自身写面 | 卡4：不产产品红绿 | 叶 §二：层内哈希确定 | assignment.jsonl |
| N4 收口 | 叶：交回，不宣称 G2–G7/全局闭合 | I-5 未跑显式保留；I-7 各锚其锚 | 叶 §二：交付+证据+残差 | `<ts>/**` + 报告 |

---

## §1 语料

- **当前协议语料**（`PROTOCOL_ATTRIBUTION` §2）= **W14 + W18**，去重 `(arm,session,window)` = **79 窗**，分臂 **S0 21 / S2 24 / S3 34**。
- `OTHER_PROTOCOL`（W11/W12/W13）保留、不参与本参照。

---

## §2 冻结 body（**SHA256 覆盖本块 strip 后内容，UTF-8；不含 BEGIN/END 标记行**）

<!-- SPLIT-V8-BEGIN -->
SPLIT_V8 当前协议语料分层重划分冻结件（(arm,empty-class) 层内确定性哈希 + 平衡半切；先冻后拟合）

[R1] 语料：当前协议批次（PROTOCOL_ATTRIBUTION：W14+W18）的窗，按 (arm, session, window) 去重；共 79 窗（S0 21 / S2 24 / S3 34）。
[R2] empty-class 定义：empty = (n_writes == 0)；nonempty = (n_writes > 0)。
[R3] 分层键：stratum = (arm, empty-class)。
[R4] 划分键（层内确定性哈希 + 平衡半切）：window_key = "<arm>|<session>|<window>"；在每个 stratum 内，按 sha256(window_key).hexdigest() 升序排序；0-based 偶数下标 → calibration，奇数下标 → holdout（每层 50/50 保证）。
[R5] 比例：层内 ~50/50（平衡半切）。预期（deterministic）：calib = 41，holdout = 38；空窗率 calib ≈ 0.561 / holdout ≈ 0.553（**对齐**）。
[R6] 纪律：划分键在拟合前固定；calib/holdout 同协议同分布（(arm,empty-class) 分层保证空窗率对齐）；holdout 不参与任何参数估计。
[R7] 旧划分：SPLIT_V7（(wave,arm) 分层）标 `DEFECT(heterogeneous_corpus + empty-residual)`；其读数（W21）保留并列、不回填。
[R8] 归属清单：`split_v8_assignment.jsonl`（每行：window_key, arm, empty_class, split）。
[R9] 不可变：不改判据/阈值/J/产品默认；本划分仅用于 v6.7 参数估计（calib）与泛化检验（holdout）。
<!-- SPLIT-V8-END -->

---

## §3 冻结指纹（SHA256 self-description）

> 冻结 body = `<!-- SPLIT-V8-BEGIN -->` 与 `<!-- SPLIT-V8-END -->` 之间内容（不含标记行）；口径 = `sha256(body.strip().encode("utf-8"))`。
>
> **冻结 body SHA256 = `eeab72d533c7e9704f984f47944349dc0eb1c27b3aaaa0688bd14ec9705dc431`**
>
> 旧划分标注：**`DEFECT(heterogeneous_corpus + empty-residual)`**（SPLIT_V7 (wave,arm) 混异质语料、空窗残留不均）。
>
> 复算：
> ```
> python -c "import hashlib;s=open(r'.trae/specs/f38-b-cui-strategy-search/execution/E3/SPLIT_V8_PREREG.md',encoding='utf-8').read();b=s.split('<!-- SPLIT-V8-BEGIN -->')[1].split('<!-- SPLIT-V8-END -->')[0].strip();print(hashlib.sha256(b.encode('utf-8')).hexdigest())"
> ```

---

## §4 执行与结果（冻结后填写）

- **证据**：`test_reports/f38/f38b_w22_split_20261125T164049Z/report/split_v8_assignment.jsonl` + `protocol_split_meta.json`。
- **当前协议语料**：79 窗（S0 21 / S2 24 / S3 34；`PROTOCOL_ATTRIBUTION`）。
- **实际窗数**：**calib 41 / holdout 38**（与冻结预期一致）。
- **三方对比（calib≈holdout 判据）**：

  | 项 | calib(41) | holdout(38) | \|Δ\| |
  |---|---|---|---|
  | 空窗率 | **0.561** | **0.553** | **0.0083 ≤0.10 ⇒ 对齐** |
  | tools 中位（非空） | 3 | 2 | 接近 |
  | n_writes incl0 | {0:23,1:6,2:2,3:3,4:3,6:3,18:1} | {0:21,1:5,2:6,5:1,6:3,12:2} | 形状相近 |

- **分层成功判定**：**calib 空窗率 ≈ holdout（Δ0.0083）⇒ (arm,empty-class) 分层成功、同源同分布达成**（相对 SPLIT_V7 的 0.565/0.378 残留不均）。
- **归属清单路径**：`test_reports/f38/f38b_w22_split_20261125T164049Z/report/split_v8_assignment.jsonl`。
- **冻结纪律**：划分键在拟合前冻结、由 fixture_v6_7 拟合前应用；每 (arm,empty-class) 层内按 sha256 升序、偶数下标→calib 平衡半切。
