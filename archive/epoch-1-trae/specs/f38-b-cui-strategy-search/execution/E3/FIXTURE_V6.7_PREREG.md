# f38-b · FIXTURE_V6.7 预注册（W22-C · 当前协议语料 SPLIT_V8 上的参数化 canvas 重估 · 先冻后跑）

> **角色**：W22-C 执行叶（叶；不建代表、不主持协商、不裁定；G0 点名锚定固定叶）。不写 note / current-note。
> **性质**：**v6.7 新版本预注册**——supersede v6.6；语料 = **当前协议**（W14+W18，PROTOCOL_ATTRIBUTION），按 **SPLIT_V8**（(arm,empty-class) 分层）的新 calibration 重估 canvas 结构参数；**只参数化、不 bootstrap、不 fit coverage**；S2/S3 机制沿用 v6.4；coverage 涌现。先冻后跑；holdout 不入参数估计。
> **claim 上限（硬）**：`product_conclusion=NOT_RUN`、`is_g3_evidence=false`、`mdlt_gate=off`。

---

## §0 召回记录（逐节点三项点名；未点名 = 未召回）

> 角色 = **W22-C 执行叶**（G0 点名锚定 #1 例外）；未向下委派；lelouch 固定**叶**。

| 节点 | ① M4 | ② TSL | ③ lelouch（G0） | 产物/证据 |
|---|---|---|---|---|
| N1 读入/备锚 | 叶：只读供料，不主持 | 卡4：I-1 锚点先行（PROTOCOL_ATTRIBUTION + SPLIT_V8 + v6.6 历史），无涉争/停手 | 叶 ref：判闭合/接口/验收 | 本文件 §0–§2 |
| N2 冻结 | 叶：不自闭合 | 卡4：证据带路径 | 叶 §二：先冻后跑 | 本文件冻结 body + SHA |
| N3 生成/跑 | 叶：只新增 fixture_v6_7 | 卡4：不产产品红绿 | 叶 §二：参数化采样、coverage 涌现 | `bench/f38b/fixture_v6_7.py` |
| N4 收口 | 叶：交回，不宣称 G2–G7/全局闭合 | I-5 未跑显式保留；I-7 各锚其锚 | 叶 §二：交付+证据+残差 | `<ts>/**` + 报告 |

---

## §1 背景：supersede v6.6 + 参数差异

- **被取代件**：v6.6 预注册（旧 body SHA `3577fb6104f12d35f7a29654f49a2b2aed20f1aeb4fa864b988f6795321f453a`）。历史引用保留。
- **与 v6.6 差异**：
  - **语料**：v6.6 用 SPLIT_V7（W11–W19 全 pooled，(wave,arm) 分层；混异质语料 ⇒ DEFECT）；v6.7 用 **当前协议语料（W14+W18，79 窗）** + **SPLIT_V8（(arm,empty-class) 分层）**（calib 41 / holdout 38；空窗率 0.561≈0.553 对齐）。
  - **canvas 参数重估**：从新 calib（41 窗，当前协议）重估 turn/tools/空窗/n_writes/per_write。
  - 双向 fidelity（fit gen/calib + 泛化 gen/holdout）；canvas 三方对比。
  - S2/S3 机制沿用 v6.4（dense/sparse）**不变**；coverage 涌现、不 fit。
- **预期定性（不写数值）**：calib≈holdout（同协议、空窗对齐）⇒ 泛化 fidelity 应改善；emergent S2/S3 由当前协议 canvas 涌现，向 real（S2 0.8929、S3 0.6897）方向；③ 门 CB-1 δ_abs=0.10。

---

## §2 冻结 body（**SHA256 覆盖本块 strip 后内容，UTF-8；不含 BEGIN/END 标记行**）

<!-- FIXTURE-V6.7-BEGIN -->
FIXTURE_V6.7（W22-C）当前协议语料 SPLIT_V8 上的参数化 canvas 重估 预注册（supersede v6.6 3577fb6104f12d35f7a29654f49a2b2aed20f1aeb4fa864b988f6795321f453a；冻结 body）

[S1] 口径：pure-logical 单写（GROUP_CONTRACT §4.2）；覆盖度量 §4.1；③ 门 §4.4.2 CB-1（δ_abs=0.10）；协议归属 §4.4.3。
[S2] 语料（只读）：当前协议批次 W14+W18（PROTOCOL_ATTRIBUTION），79 窗；按 SPLIT_V8 分层（(arm,empty-class)，calib 41 / holdout 38，空窗率 0.561≈0.553）。holdout 不入参数估计。
[S3] canvas 参数（仅从 SPLIT_V8 新 calib 估计，生成器采样；不 bootstrap）：turn 数分布 / 每窗 n_writes（含 0）/ tools=n_writes / 空窗率 / 窗序（会话内顺序，空窗逐窗独立）/ per_write 中位（网格用）。
[S4] 机制参数沿用 v6.4（不改）：S2 dense（每步）；S3 sparse（real S3 checkpoints 密度 + 窗内均匀 step + 逐窗节奏）。
[S5] emergent coverage：新参数化 canvas + 机制打点 + fault（各窗随机 step，crash）按 §4.1 计 A/B/C；coverage 涌现，严禁 fit。
[S6] 双向 fidelity（必报）：fit（gen vs 新 calib）+ 泛化（gen vs 新 holdout）；canvas 三方对比（calib/holdout/gen）。
[S7] 沿用：④ fail-closed 6/6；① 零噪声 ① 门；本波不改。
[S8] 预期定性（不写数值）：见 §1。
[S9] 证伪：F-a calib 不足 ⇒ UNDECIDABLE；F-b 参数化失真 ⇒ 如实报；F-c ③ 仍 |Δ|>0.10 ⇒ 如实报 FAIL，不得 fit/回填。
[S10] 不可变：不改 J_FROZEN/阈值/产品默认；不改 fixture*.py(v1-v6.6)/smoke_outcome/arms/inject/oracle_arms/consistency；holdout 不入参数估计；参数化非 bootstrap、coverage 涌现；四值不压扁；合成只筛不证；先冻结后跑，跑后不改本 body（改=新开 v6.8）。
[S11] 解释边界：本任务在当前协议语料上重估 canvas 参数，机制沿用 v6.4，coverage 涌现；不以「v6.7 也能 S0<oracle」证明区分力；网格四值仅器械核验；③ 带值 CB-1 δ_abs=0.10 不改。
<!-- FIXTURE-V6.7-END -->

---

## §3 冻结指纹（SHA256 self-description）

> 冻结 body = `<!-- FIXTURE-V6.7-BEGIN -->` 与 `<!-- FIXTURE-V6.7-END -->` 之间内容（不含标记行）；口径 = `sha256(body.strip().encode("utf-8"))`。
>
> **冻结 body SHA256 = `61da26ab9c61853c43085f85aafeca3647cde3c1726ab2967d5fcc57db334e62`**
>
> 复算：
> ```
> python -c "import hashlib;s=open(r'.trae/specs/f38-b-cui-strategy-search/execution/E3/FIXTURE_V6.7_PREREG.md',encoding='utf-8').read();b=s.split('<!-- FIXTURE-V6.7-BEGIN -->')[1].split('<!-- FIXTURE-V6.7-END -->')[0].strip();print(hashlib.sha256(b.encode('utf-8')).hexdigest())"
> ```

---

## §4 执行与结果（冻结之后填写）

- **证据**：`test_reports/f38/f38b_w22_split_20261125T164049Z/**`（`report/` summary + protocol_three_way + split_v8_assignment.jsonl；`adapter/` PASS）。适配器 `PASS`（网格可判读）、rc=0、wall≈0.6s、orphans=0、mdlt_gate=off；RSS child≈11.8MB。
- **冻结 body SHA256（实跑复算一致）**：`61da26ab9c61853c43085f85aafeca3647cde3c1726ab2967d5fcc57db334e62`（SPLIT_V8 SHA `eeab72d5…0dc431`）。
- **语料/划分**：当前协议 79 窗（S0 21/S2 24/S3 34）→ calib **41** / holdout **38**（SPLIT_V8；calib 空窗 0.561≈holdout 0.553，Δ0.0083）。
- **canvas 参数（新 calib 估计）**：turn `{1:4,2:9,3:5,4:1}`；n_writes incl0 `{0:23,1:6,2:2,3:3,4:3,6:3,18:1}`；空窗率 0.561；per_write 中位 4039.25。
- **canvas 三方对比**：calib 空窗 0.561 / holdout 0.553 / gen 0.569；n_writes 分布形状相近（见 evidence `protocol_three_way.json`）。
- **双向 fidelity**：**fit（gen vs calib）|Δempty|=0.0083 ⇒ PASS**；**泛化（gen vs holdout）|Δempty|=0.0166 ⇒ PASS**（SPLIT_V8 修复了 W21 的空窗不均）。
- **emergent coverage（机制涌现，非拟合；机制沿用 v6.4）**：

  | 臂 | d0 | d1 | d2/d5/d10 | real d1 | \|Δ\| d1 |
  |---|---|---|---|---|---|
  | S2 | 0.429 | **0.571** | 0.607 | 0.8929 | **0.3215** |
  | S3 | 0.375 | **0.518** | 0.571 | 0.6897 | **0.1718** |

- **判定**：`matches_prereg = **False**`（诚实，未调参/fit）。P1 参数化/机制沿用成立；**P2 fit fidelity PASS + 泛化 fidelity PASS（分层成功）**；P4 网格成立；**P3 ③ 门 CB-1：S2 FAIL（Δ0.3215）、S3 FAIL（Δ0.1718）** ⇒ 门 FALSE。
- **诚实解读**：SPLIT_V8 成功去除**语料/空窗混杂**（calib≈holdout、双向 fidelity PASS），但 **emergent S2/S3 仍显著低于 real**——根因从「混杂划分」转为 **canvas/coverage 估计器结构差异**：real 覆盖（W18-D/D2，S2=0.893/S3=0.690）在 **S2 写步灾点画布（n=84/29，灾点位于写步，稠密）** 上测得；而本波参数化 canvas（当前协议 79 窗，空窗 0.56、多数小窗）用 uniform-step fault，结构不同 ⇒ 低覆盖。**非 fit 失败**。
- **残差 / 下一跳**：① canvas 需对齐 real 覆盖估计器的灾点画布构造（灾点=写步）或直接以 S2 写步为 canvas（仍参数化）；② S2 dense 在小窗+高空的参数化 canvas 下偏低；③ 未 fit coverage、未回填、未改阈值。
