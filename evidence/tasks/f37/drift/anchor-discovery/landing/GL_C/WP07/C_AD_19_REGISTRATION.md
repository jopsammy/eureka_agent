# C-AD-19 注册建议文本（修订版 · O-R3；交主线程并入 `.trae/specs`）

- 日期：2026-11-15（O-R3 修订）
- 依据：人类裁决「C-AD-19 = 顺序两实例 + 锁关闭反事实；空库 40 / seed 41；关锁旧覆盖 21 RED；开锁 reload 40/41；第二写者 busy；不承诺真实多写者」。
- 性质：**提案文本**；`.trae/specs/{checklist,topology,spec}.md` 由主线程合并（本组不写 `.trae/**`）。

## 0. 证据指针（实际落盘；无悬空路径）

- 结果 JSON（**实际**）：`impl/wp07/cad19/results_{GREEN_EMPTY,GREEN_SEED,RED_OLD,CONTROL_RELOAD,BUSY,SCALE_1E4}.json`
- F40 九件套（**实际**）：`impl/wp07/cad19/evidence_f40/run_all_final/**`（另有逐 case 目录 `evidence_f40/<CASE>/**`）
- 独立核验：`impl/wp07/cad19/verify/{VERIFY_CAD19.md,independent_result.json,out/*.json}` + `verify/evidence/**`
- 组包结果：`landing/GL_C/WP07/C_AD_19_RESULT.md`
- **O-R3-1 修正**：旧文本中的 `two_instance_40_41.json` 为**悬空指针，已删除**；以上述实际文件为准。

## 1. 判据（冻结建议，含前提）

**C-AD-19（WP-07/08 · W-VERIFY-1）**：顺序两实例（`ShardedIndex`）A 写 20、B 写 20：
- **顺序/读侧前提**（O-R3-2/6）：GREEN 的「顺序」= **A 写完并 `close()` 后 B 才 `open()`**。`ShardedIndex` 构造即取写锁，因此首写者存活期间**第二实例（含被当作"读者"的实例）也会 `IDX-E-BUSY`**——本判据不提供"只读并发实例"。
- **GREEN**：开锁 + reload；持久 `mmr_state.leaf_count` == 并集（**空库 40 / seed 1 时 41**）；行真值与 root 与单实例同序 replay 一致。
- **RED_OLD**（旧覆盖反事实）：lock **off** + reload **off**；seed 1；**A、B 均先 `open()`（同一 base）后写**（O-R3-2）；A 写 20、B 写 20 ⇒ 持久 `leaf_count` == **21**。
- **CONTROL_RELOAD**：与 RED_OLD **同构造、仅 reload 开关不同** ⇒ **41**。
- **GREEN 承重说明**（O-R3-4）：**GREEN 单独不证明 reload**——锁开且顺序（A close 后 B open）时，B 的 `_open_shard` 已载入 A 的 tail；reload 的**承重证据是 RED↔CONTROL（仅 reload 开关）21 vs 41**。
- **BUSY**：开锁时第二写者显式 busy（index `IDX-E-BUSY`；storage 侧 `CUI-E-206`）。
- **不承诺真实并发多写者**；跨片 2PC（R4）仍残差。

## 2. 主线程合并文本（最终，可复制）

### 2.1 `checklist.md`

```markdown
| **C-AD-19** | 顺序两实例 + 锁关闭反事实（W-VERIFY-1）：GREEN=开锁+reload、A close 后 B open，持久 `mmr_state.leaf_count`==并集（空库 40 / seed 41）、root/行真值一致；RED=lock off+reload off 且 A/B 均先 open 后写，seed=21；CONTROL=仅 reload 开 → 41（GREEN 承重）；开锁第二写者 busy（`IDX-E-BUSY`/`CUI-E-206`，构造即取写锁、无只读并发实例）；不承诺真实并发多写者；R4 跨片 2PC 残差 | WP-07/08 | 两实例 RED/GREEN + CONTROL + busy + 独立核验（`impl/wp07/cad19/**`） | 待并 |
```

### 2.2 `topology.md` §10.5 / §10.6

```markdown
- §10.5（WP-07）：C-AD-19（W-VERIFY-1）——GREEN 顺序两实例（A close 后 B open）并集 40/41；RED_OLD（lock off+reload off、A/B 均先 open）21；CONTROL_RELOAD（仅 reload 开）41；第二写者 busy（构造即取写锁）。证据 `impl/wp07/cad19/results_*.json` + `evidence_f40/run_all_final/**`。
- §10.6（WP-08）：C-AD-19 作为 W-VERIFY-1 预注册判据；GREEN 承重 = RED↔CONTROL（仅 reload 开关）；**不承诺真实并发多写者**；R4 残差。
```

### 2.3 `spec.md` §13.5

```markdown
| **C-AD-19** | 顺序两实例 + 锁关闭反事实（W-VERIFY-1）：开锁+reload（A close 后 B open）持久 MMR 叶数==并集（空库 40 / seed 41）、root/行真值一致；lock off+reload off（A/B 均先 open）seed=21（RED）；仅 reload 开 →41（CONTROL，GREEN 承重）；开锁第二写者 busy；不承诺真实并发多写者；R4 跨片 2PC 残差 | WP-07/08 | RED/GREEN+CONTROL+busy+独立核验 | PASS/FAIL |
```

## 3. 适用范围 / 不承诺（O-R3-5）

- 本判据**不**宣称「多写者下 root/MMR 承诺安全」，也**不**宣称「无条件无静默丢写」；范围 = **单写者（开锁）+ 顺序两实例 reload** 与 **旧覆盖反事实**。
- 反事实（lock off / reload off）为**测试内 monkeypatch**，不代表产品提供关锁模式。
- W-VERIFY-1 的修复归属 WP-08（MMR 重载）；C-AD-19 是其**顺序/反事实**下的验收判据。

## 4. O-R3 修正记录

| 项 | 处置 |
|---|---|
| O-R3-1 | 删除悬空 `two_instance_40_41.json`；改指实际 `results_*.json` + `evidence_f40/run_all_final/**`（§0/§2）。 |
| O-R3-2 | RED 前置写明「A/B 均先 open 后写」；顺序/读侧前提（A close 后 B open；构造即取写锁、读者也 busy）写入 §1。 |
| O-R3-4 | 写明 GREEN 承重 = **RED↔CONTROL（仅 reload 开关）**；锁开顺序 open 时 B 已载入 A tail，GREEN 不单独证明 reload（§1/§2）。 |
| O-R3-5 | 组包 ledger/RESULTS/CLOSEOUT 的 `W-VERIFY-1 open` 与「无条件无静默丢写」矛盾已修正；标注 C-AD-19 scope（见各文件 O-R3-5 注）。 |
| O-R3-6 | 读侧/顺序前提写入 §1（与 O-R3-2 同条）。 |
