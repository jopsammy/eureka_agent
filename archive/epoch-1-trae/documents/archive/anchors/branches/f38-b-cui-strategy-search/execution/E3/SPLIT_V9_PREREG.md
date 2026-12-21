# SPLIT_V9 PREREG（跑前冻结）

<!-- SPLIT-V9-BEGIN -->
## SPLIT_V9 冻结规则（先冻结后应用）

- 版本: V9
- 版本意图: 替代 SPLIT_V8（V8 文档规则 `sha256(window_key)[-1] < 128` 复现不出冻结 41/38）
- 目标比例: calib:holdout = 55:45（holdout_frac = 0.45）
- 盐(salt): `SPLIT_V9_SALT_f38b_20261126`

### window_key 规范化
- 原样使用源字符串 `window_key`（格式 `<arm>|<session_id>|<window_index>`）；**不改大小写、不重排、编码=UTF-8**。
- 哈希输入字节 = `(salt + "|" + window_key).encode("utf-8")`。

### 分层键
- `stratum = (arm, empty_class)`，`arm ∈ {S0,S2,S3}`，`empty_class ∈ {empty, nonempty}`（源给定；缺失时由 `n_writes==0 ⇒ empty` 推）。

### 层内分配算法（完全可复现）
1. 取该层全部 `window_key` 集合 `W`。
2. 对每个 `k ∈ W` 计算 `h(k) = int(sha256((salt + "|" + k).encode("utf-8")).hexdigest(), 16)`。
3. 按 `(h(k), k)` 升序排序得有序表 `R`（`k` 作 tiebreak，保证全序确定）。
4. `n_hold = floor(0.45 * |W|)`。
5. `R[0:n_hold]` → **holdout**；`R[n_hold:]` → **calibration**。

### 可独立重算伪代码
```text
h(k) := int(sha256((salt + "|" + k).encode("utf-8")).hexdigest(), 16)
for (arm, empty_class), W in groupby(all_windows, key=(arm, empty_class)):
    R = sorted(W, key=lambda k: (h(k), k))
    n_hold = floor(0.45 * len(W))
    for i, k in enumerate(R):
        split[k] = "holdout" if i < n_hold else "calibration"
```

### 机器可读规则块（apply / 独立重算均读取此块）
```json
{"salt": "SPLIT_V9_SALT_f38b_20261126", "holdout_frac": 0.45, "algo": "sha256int_rank", "tiebreak": "window_key", "regime": "V9"}
```

<!-- SPLIT-V9-END -->

> frozen_body_sha256 = c6d18c52eaeab52b6ddcf860d4dc4cf7a316d037ab63f0937b64bb52bebdb448
