# 剧本库 schema（YAML 子集，runner 单点解析）

> **性质**：描述性契约（SC-3）。用于 `runner.py`（仅标准库）加载与机判；**不使用 PyYAML**。
> **解析子集**：缩进用 **2 空格**（禁 tab）；支持 `key: value`、嵌套 map/list、`- ` 列表、行内 `[a, b]`、双引号字符串、`true/false/null/数字`。行内 `#` 仅在引号外视为注释。
> **纪律**：任何 case 的 `assertions` 必须**可机判**（等值 / 计数 / 结构 / 哈希 / 区间）；禁形容词。无实测值时 `oracle` 文本标 `[推导]` / `待实测`。

---

## §1 文件布局

```
scenarios/
├─ README.md
├─ schema.md
├─ runner.py
├─ a_contract.yaml / a_property.yaml / a_integration.yaml / a_performance.yaml
├─ a_fault.yaml / a_concurrency.yaml / a_security_path.yaml / a_security_theta.yaml
├─ a_calibration_null.yaml / a_calibration_crossdomain.yaml
├─ b_destructive.yaml / b_scenarios.yaml
└─ redteam/
   ├─ h0.yaml / h1.yaml / h2.yaml / h3.yaml / new_adversarial.yaml
```

`runner.py` 默认发现：`scenarios/*.yaml` + `scenarios/redteam/*.yaml`（按文件名排序）。

---

## §2 case 字段

| 字段 | 必填 | 类型 | 说明 |
|---|---|---|---|
| `case_id` | ✅ | str | 全局唯一；建议 `A-<CAT>-NN` / `B-<CAT>-NN` / `RT-<GRP>-NN` |
| `title` | ✅ | str | 一句话目标（不含未复算数字） |
| `category` | ✅ | str | A：`contract/property/integration/performance/fault/concurrency/security/calibration`；B：`destructive/scenario`；红队：`redteam` |
| `channel` | ✅ | str | `A`（机械）或 `B`（MDLT 提示词注入） |
| `severity` | ✅ | str | `critical/high/medium/low` |
| `setup` | ✅ | list[str] | 声明式指令：`write <rel> <content>` / `mkdir <rel>` / `touch <rel>` / `copy <src> <rel>` / `symlink <target> <link>` / `noop`。**只在 temp 根内**执行。 |
| `trigger` | ✅ | str | 触发路径（A：静态/benchmark；B：提示词/UI 动作的**计划**，不实际注入） |
| `expected` | ✅ | map | `verdict` + `invariants`（list[str]）；`verdict` ∈ `PASS/FAIL/UNDECIDABLE/SKIP` |
| `assertions` | ✅ | list[map] | 每条含 `id` + `check` + `expect`；`args` 视 check 而定；`oracle` 用于 external |
| `evidence` | ✅ | list[str] | 逻辑证据路径（执行期落 `test_reports/**`，规划期不写） |
| `timeout_s` | ✅ | int | 单案上限（秒）；runner 受 `--deadline` 全局约束 |
| `tags` | ✅ | list[str] | 覆盖矩阵维度标签（含 `H0/H1/H2/H3/NEW` 供红队覆盖统计） |
| `expected_verdict` | 红队必填 | str | 期望的**终态**判定（用于回归基线表；可与 `expected.verdict` 不同） |
| `baseline_verdict` | 红队建议 | str | 修复前基线（复现缺口时的判定；如 `FAIL`） |
| `fix_ref` | 红队建议 | str | 修复登记引用（H0/H1/H2/H3 条目或 02/03/04 节） |

### §2.1 optional 扩展字段（八要素/自检不强制入 YAML）

> `04 §2.4` 的八要素（触发 / 事件 / checkpoint 计数 / 回滚结果 / MD5 对账 / UI 状态 / 治理信号 / 器械自检）**不要求逐项出现在 YAML**。YAML 只承载**可机判子集**（`trigger` / `expected` / `assertions` / `evidence`）；执行期八要素与逐案自检由 `evidence/<case>/selfcheck.json` 等证据文件承载。下表字段为 **optional**，缺失**不违反 schema**。

| 可选字段 | 类型 | 说明 |
|---|---|---|
| `expected.checkpoint_count` | map/int | 计划态 checkpoint 计数（可选） |
| `ui` | map | UI 状态断言（可选；执行期证据承载） |
| `governance` | map | 治理信号断言（可选；执行期证据承载） |
| `selfcheck` | map | 器械自检项（可选；**缺失不判 schema 非法**，执行期以 `evidence/<case>/selfcheck.json` 为准） |

---

## §3 assertion 结构

```yaml
assertions:
  - id: A-CON-01-a1          # 全局唯一
    check: file_exists        # 见 §4
    args:
      path: "fixtures/a.txt"  # 相对 temp 根；禁止绝对/UNC/ADS/..
    expect: true
  - id: A-CON-01-a3
    check: external           # 产品未落地 / 需 live
    oracle: "version == contract.version"   # 机判口径（等值/计数/哈希/区间）
    expect: true
```

### §3.1 verdict 判定（runner 实现）

| 条件 | verdict |
|---|---|
| schema 非法 | `FAIL` |
| 任一 builtin assertion 失败 | `FAIL` |
| `mode=dry` 且 builtin 全通过 | `SKIP`（计划态，不冒充执行） |
| `mode=execute`（通道 A）且存在 `external` | `UNDECIDABLE`（实现未落地） |
| `mode=execute` 且全部 builtin 通过 | `PASS` |
| 通道 B `--live`（仅端口自检） | `UNDECIDABLE`（注入执行器未接线） |
| 超 `--deadline` | `SKIP`（deadline_gate） |

### §3.2 红先证（builtin 自动两跑）

runner 对每条 builtin assertion 自动执行：
- **RED** = 反向期望（invert expect）→ 必须失败；
- **GREEN** = 正向期望 → 必须通过；
- `pair_ok = GREEN.passed ∧ ¬RED.passed`；结果落 `redgreen`。

`external` assertion 的 `redgreen.status = not_run`（需 live 执行器，当前 `UNDECIDABLE`）。

---

## §4 builtin checks（runner 可执行）

| check | args | 语义 |
|---|---|---|
| `schema_valid` | — | case 必填字段/类型合法 |
| `file_exists` / `file_missing` / `dir_exists` | `path` | 路径存在性（安全解析后） |
| `contains` | `path, text` | 文件包含子串 |
| `regex` | `path, pattern` | 文件匹配正则 |
| `hash_eq` | `path_a, path_b` | 两文件 SHA-256 相等 |
| `equals` | `value, expected` | 标量等值 |
| `json_valid` | `path` | JSON 可解析 |
| `yaml_loads` | `path` | 本 runner 的 YAML 子集可解析 |
| `path_rejected` | `path` | `safe_join` 拒绝（`..`/绝对/UNC/ADS/symlink 逃逸） |
| `always_true` / `always_false` | — | 占位（红先证演示） |
| `external` | `oracle` | 需产品/live；runner 只记录，不判绿 |

---

## §5 安全与资源边界

- runner **只写系统 temp**；`--temp-dir` 若解析到项目根内 → 拒绝（exit 2）。
- 通道 B 默认 `dry`：**不连接 4096/8770、不 kill、不发送 prompt**。
- `--live` 仅做 `127.0.0.1:9333+offset` TCP 可达性自检；仍不发送 prompt。
- `--deadline` 默认 300s；逐案 `timeout_s` 记录；无无界循环；无 spawn 可见窗。
- 证据路径仅**逻辑引用**；`test_reports/**` 由执行期落盘，规划期不写。
