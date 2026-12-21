# SPLIT_V9 W34 报告（可复现划分 + 独立自证）

> 执行叶：f38-b W34-A（叶；G0 点名锚定 #1）。范围：仅 SPLIT_V9 可复现划分 + 独立自证（四维重算归 W34-B/C）。

## 0. 一句话
**独立自证 110/110 窗 100% 一致**（重算只读 PREREG 规则+输入窗表，不读 assignment 派生）；PREREG body sha `c6d18c52eaeab52b6ddcf860d4dc4cf7a316d037ab63f0937b64bb52bebdb448`；110 窗 → **holdout 47 / calib 63**；**S2 臂 holdout 窗 = 24**（S3=15, S0=8）。

## 1. V8 缺陷标注
- `SPLIT_V8` **DEFECT(irreproducible_rule)**：文档规则 `sha256(window_key)[-1] < 128` 复现不出冻结 41/38（W33 `split_rule_verify` 实测 ≈random 41/79）。旧读数**保留不改**，仅标注缺陷。V9 取代之。

## 2. V9 规则（先冻结后应用）
- 冻结文件：`execution/E3/SPLIT_V9_PREREG.md`（body sha `c6d18c52…`，stamp 校验通过）。
- **window_key 规范化**：原样 `<arm>|<session_id>|<window_index>`，不改大小写/不重排/UTF-8；哈希字节 = `(salt + "|" + window_key).encode("utf-8")`。
- **分层键**：`(arm, empty_class)`。
- **盐**：`SPLIT_V9_SALT_f38b_20261126`；**比例**：calib:holdout = 55:45（holdout_frac=0.45）。
- **层内算法**：按 `(int(sha256(salt+"|"+k).hexdigest(),16), k)` 升序，取前 `floor(0.45*N)` 为 holdout，其余 calib。

### 可独立重算伪代码
```text
h(k) := int(sha256((salt + "|" + k).encode("utf-8")).hexdigest(), 16)
for (arm, empty_class), W in groupby(all_windows, key=(arm, empty_class)):
    R = sorted(W, key=lambda k: (h(k), k))
    n_hold = floor(0.45 * len(W))
    for i, k in enumerate(R):
        split[k] = "holdout" if i < n_hold else "calibration"
```

## 3. 应用结果（110 窗）
| arm | holdout | calib | 总 |
|---|---|---|---|
| S0 | 8 | 13 | 21 |
| S2 | **24** | 31 | 55 |
| S3 | 15 | 19 | 34 |
| **合计** | **47** | **63** | **110** |

- assignment：`execution/E3/split_v9_assignment.jsonl`（每行 `window_key,arm,empty_class,split,regime="V9"`）。
- 输入窗表快照：`test_reports/f38/f38b_w34_split_20261126T143106Z/input_windows.jsonl`（110 行）。

## 4. 独立自证（100% 一致）
- 独立脚本：`test_reports/f38/f38b_w34_split_20261126T143106Z/recompute_from_prereg.py`（**只读 PREREG 规则 salt/frac + input_windows 列表重算**，不读 assignment 派生；重算完成**之后**才载入 assignment 比对）。
- 结果 `verify.json`：**recomputed_total=110, match=110, mismatch=0, extra=0, identical_100pct=True**；PREREG body sha stamp ok=True。
- artifact sha：`prereg_sha256` / `assignment_sha256` / `prereg_body_sha256` 均在 `verify.json`。

## 5. 证据路径
- `execution/E3/SPLIT_V9_PREREG.md`（冻结规则；body sha c6d18c52…）
- `execution/E3/split_v9_assignment.jsonl`（110 行）
- `test_reports/f38/f38b_w34_split_20261126T143106Z/{input_windows.jsonl, recompute_from_prereg.py, verify.json, w34_split_build.py}`

## 6. 召回记录（逐节点三项点名）
- N1 读入：①M4=叶（不建代表/不裁定）②TSL 卡4 只读 ③lelouch=叶。
- N2 设计/冻结：①M4 §四-4 只做门 ②TSL 只读、仅写 V9 面 ③lelouch 真可复现+先冻结后应用。
- N3 应用/自证：①M4 §四-5 门证据 ②TSL run-scoped ③lelouch 独立重算 100% 一致。
- N4 成文：①M4 §四-6 ②TSL I-5 ③lelouch 四值不压扁、不宣称产品；产物 本报告+assignment+verify。
