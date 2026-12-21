# E12 · WIRING_F1_W64 — `ℱ₁(q)` 产品接线计划与证据（W64 中层）

> **任务**：把 `ℱ₁` 接成产品里能真跑的一条臂（新臂 `F1`，默认 off，可回 `S0`），并让产品栈能拉起 producer。
> **写面**：`modules/模块14_崔判官系统/**`、`modules/模块0_核适配层/**`、`execution/E12/**`、`test_reports/f38/f38b_w64_*`。未改 `public/**`、`.eureka/**`、模块i；未起实例/端口；未连/重启核·桥·Cherry。
> **三值口径**：本文件是**接线实现 + 模块内自检证据**，**不宣称闭合**；正式验收须经 `test_reports/_harness/test_entry_adapter.py`（通道 A/B）。claim 上限 `model-conditional`。
> **召回（每节点）**：`G0-zero-mask-meta-discipline-ritual`（已加载，中层 ref）· `M4-ringofamphoreus`（本支线执行面可写；模块0/模块14 属本支线授权；涉模块i/共享面返回闸门包）· `cross-branch-coordination`（TSL：共享面只读，不重启、不起实例）。
> **上游规格**：`execution/E12/F1_SPEC.md`（冻结）、`execution/E12/SIGNAL_OBSERVABILITY_W62B.md`、`execution/E8/WIRING_PLAN_X1.md`、`cui-panguan手写笔记.md` §117–§128。

---

## §0 交接摘要（三段）

- **(1) 工程过程**：读四份上游规格 → 冻结 W63 `F1Policy` 对接面 → 新增 `F1` 臂与适配器 → producer/core 接线（可审计存储字段）→ 模块0 入口 `--arm F1/--f1-snapshot` → 红先证 8 对 + S0/S2/S3/核心回归。
- **(2) 交接状态**：`未闭合`（实现 + 自检 OK；正式 MDLT 证据与产品栈自动拉起待裁）。
- **(3) 最终结果**：新臂 `F1` 默认 off 时可跑、可回 S0、fail-closed；S0 路径 byte-for-byte 不变；证据目录 `test_reports/f38/f38b_w64_wiring/20261130T195301Z/`。

---

## §1 新臂 `F1`（默认 off，可回 S0）

### 1.1 改动

| 文件 | 改动 |
|---|---|
| `cui/f1_strategy.py`（**新增**） | `F1Arm`（薄适配器）+ `load_f1_policy` + 不变量助手（`assert_scalar_features` / `assert_fixed_points_not_reduced`）+ 错误族 |
| `cui/strategy_arms.py` | `ARM_F1="F1"` 入 `KNOWN_ARMS`；`DECISION_RULE_F1="f1_probability"`；`is_strategy_active` 纳入 F1；`decide_f1(policy, features, rng)`（O(1)、记录真实 propensity） |
| `cui/producer.py` | F1 分支（每完成的可逆写调一次 `p()`→一次 Bernoulli→命中发 `step:`）；`fail-closed` 激活；`_f1_features`；存储 trace_fields |
| `modules/模块0_核适配层/u0_cui_producer.py` | `--arm` 增 `F1`、新增 `--f1-snapshot`；`--arm F1` 自动开启策略；post-exec write 剥离门纳入 F1 |

### 1.2 对接 W63 冻结接口（逐字）

```python
class F1Policy:
    def p(self, features: dict) -> float
    def observe(self, features: dict, hit: bool) -> None
    def snapshot(self) -> dict
    def load(self, snap: dict) -> None
    VERSION: str
```

- `F1Arm.p(features)`：单次 `policy.p()` + clamp 到 `[0,1]`；**O(1)**；**线程局部 `open()` 探针**在 `p()` 内一旦触发 IO 即抛 `F1IOViolation`（不影响其它线程/学习线程 IO）。
- `features` 只允许**标量**（`bool/int/float/str/None`）——`assert_scalar_features` 拒绝容器，杜绝“单步退化为遍历集合”。
- 学习在 `observe`（独立线程），**不在** `p()` 内。

### 1.3 每核步语义

- 每完成一个**可逆写**（`added_bytes is not None`）累计计数后：`p_t = F1Arm.p(features)` → `rng.random() < p_t` → 命中发 `step:` checkpoint，否则快速通过。
- 每决策点写入 `f1_decision` 历史（含真实 `propensity`、`p_calls`），与 S3 的 INV-P4 同构：**不伪造采样概率**。
- 特征向量（第一代最小标量子集，`F1_SPEC §11` 未冻结，待下游细化）：`tool_events_since_cp / bytes_since_cp / step_counter / turn_counter / added_bytes`——全是 `t` 时刻可见量，**无未来/信号泄漏**。

### 1.4 固定点不可减

- `F1` **只追加** `step:` 点；三族五时点基线（`cui_contract.FIVE_TIMEPOINTS` / `MANDATORY_CHECKPOINTS_BASELINE`）不被触碰，削减走 `CUI-E-407`。
- 回合编号（`turn_counter`）与 S0 一致（红先证 Pair 7 实测相等）。

---

## §2 存储字段改动清单（本模块自有存储，不动 public 契约）

> 结论：**不需要 s0601**——改的是模块14 内部 checkpoint **记录内容**，不是 `public/schema` 公共契约。

| 层 | 字段 | 语义 |
|---|---|---|
| `cui/core/checkpoint.py::_build_record` | `trace_fields`（**opt-in 新参数**） | 合并进 record；`None` 时不加任何键（S0/S2/S3 记录/digest 不变） |
| F1 记录新增 | `arm_id` | `"F1"` |
| F1 记录新增 | `decision_rule` | `"f1_probability"` |
| F1 记录新增 | `seed` | int |
| F1 记录新增 | `propensity` | **字符串**（`format(p,".12g")`）或 `null`——**不能存 float**（checkpoint digest 用 float-free canonical JSON，`Cbor canonical JSON` 禁 float，Pair 8 实证） |
| F1 记录新增 | `verified` / `counted` | **`null`**（见 §7 人类裁点 1：verify 在 publish 之后） |
| `cui/core/runtime.py::checkpoint/_checkpoint_locked` | `trace_fields` 透传 | 到 `publisher.publish` |
| `cui/producer.py::PublishResult` | 新增 `counted` 属性 + `to_dict()["counted"]`；`published` 历史加 `counted` | `counted ⟺ persisted ∧ verified`（persisted 由“返回了 result”蕴含）；`verified` 为 publish 后回读真值 |

- **S0 不漂移**：`trace_fields=None` 时 `checkpoints.jsonl` 记录/digest 与改前一致（`s0_regression` OK；Pair 6 断言 S0 记录无 `arm_id`/`counted` 键）。

---

## §3 producer 入口用法

```powershell
# 默认：S0 / off（零行为变化）
python -m 模块0_核适配层.u0_cui_producer --bridge-url http://127.0.0.1:<port> `
    --workspace <工作区> --data-dir <CUI 数据目录>

# F1：加载 W63 策略快照（--arm F1 自动开启策略）
python -m 模块0_核适配层.u0_cui_producer --bridge-url http://127.0.0.1:<port> `
    --workspace <工作区> --data-dir <CUI 数据目录> `
    --arm F1 --f1-snapshot <path\to\f1_snapshot.json> [--seed N]

# 回退：--arm S0（或省略 --arm）
```

- `--arm` 取值：`S0 | S2 | S3 | F1`，**默认 `S0`**；`--f1-snapshot` 默认空。
- **策略发现**：`F1Policy` 经 `cui.f1_policy.F1Policy`（首选）/ `cui.f1` / `cui_calibration` 探测，或 env `EUREKA_F1_POLICY_MODULE=<module>` 覆盖（W63 owner 待确认规范模块路径——§7 人类裁点 3）。
- **fail-closed**：`--arm F1` 但无策略 / 快照坏 / `load` 失败 → 自动降级 `S0` 并写 `f1_load_failed` 告警（`snapshot.arm.arm=="S0"`），**不伪造决策**（Pair 4/8 实证）。

---

## §4 产品栈拉起 producer 的最小方式（`start_dev.py` 最小 diff：**先不实施，等主线程裁**）

> 现状：`start_dev.py` 对 `u0_cui_producer` / `cui` **零引用**（E8 §1.1）。以下是最小增量，**默认 off**、无窗、可精确清理。

```python
# start_dev.py 新增（最小）——用现成的 _NO_WINDOW / 日志约定，默认 off
def _spawn_cui_producer(env, bridge_url, data_dir, log_path, *, arm="S0", f1_snapshot=None):
    """hidden 起 producer（默认 S0）；不新增端口。"""
    parent = os.path.dirname(log_path)
    if parent:
        os.makedirs(parent, exist_ok=True)
    log_handle = open(log_path, "a", encoding="utf-8", errors="replace")
    try:
        argv = [sys.executable, "-m", "模块0_核适配层.u0_cui_producer",
                "--bridge-url", bridge_url, "--workspace", ROOT,
                "--data-dir", data_dir, "--arm", arm,
                "--timeout", "86400"]  # 长驻；生命周期见注
        if f1_snapshot:
            argv += ["--f1-snapshot", f1_snapshot]
        return subprocess.Popen(argv, cwd=ROOT, env=env,
                                stdout=log_handle, stderr=subprocess.STDOUT,
                                stdin=subprocess.DEVNULL, creationflags=_NO_WINDOW)
    finally:
        log_handle.close()
```

- **触发门**：`if os.environ.get("EUREKA_CUI_PRODUCER") == "1":` 才拉起（默认不拉起，保持旁挂现状）。
- **PID 登记**：返回值纳入 `start_dev` 的状态/清理表，按 PID 树精确清理（禁按名）。
- **未决（人类裁点 2）**：`--timeout` 长驻值 / 崩溃重启策略 / `--terminal-poll` 选型，以及是否让 prod 栈默认拉起——属产品生命周期结构决策，本叶不擅定。

---

## §5 开关与回退

| 场景 | 行为 |
|---|---|
| 默认（无 flags / `--arm S0`） | 完全 S0 idle 路径，byte-for-byte 不变 |
| `--arm F1 --f1-snapshot X` + 可加载策略 | F1 生效，step 点追加，记录带 arm 溯源 |
| `--arm F1` 但策略/快照不可用 | **fail-closed 降级 S0** + `f1_load_failed` 告警 |
| 运行期 `p()` 异常 | 该步跳过并写 `f1_decision_failed`，不中断整轮，不伪造打点 |
| 回退 | `--arm S0`；无数据迁移；S0 读方忽略缺失 arm 字段 |

---

## §6 不变量自检

- **五时点不减**：`assert_fixed_points_not_reduced` + `cui_contract.validate_theta`（削减→`CUI-E-407`）；F1 不触碰基线（Pair 1/7）。
- **每核步 O(1)**：`p()` 单次 query + clamp；features 限标量（Pair 3）；`p()` 恰好每完成写一次。
- **无 IO 在 `p()` 内**：线程局部 `open()` 探针，`p()` 内 IO → `F1IOViolation`（Pair 2）。
- **只追加**：F1 只发 `step:`，`turn_counter` 与 S0 一致（Pair 7）。

---

## §7 需人类裁的点

1. **记录级 `verified`/`counted` 的落点**：verify 是 publish **之后**的回读，而 checkpoint 记录是 **digest 保护的不可变行**（fs/sqlite 均 append + digest 校验），事后 annotate 会破坏 digest 链。当前实现：记录里 `verified/counted = null`（占位），**权威真值**在 `PublishResult.to_dict()` / `published` 历史 / `--report`（已含 `verified` 与派生 `counted`）。
   - 选项：(a) 维持现状（null 占位 + report 权威，推荐）；(b) 新增 **post-publish 的 digest-aware 旁路 attestation store**（`checkpoints.verify.jsonl`，按 `(seq,root)` 键）；(c) 把 verify 前移到 core 的 publish 内、在 digest 计算前完成（改动核心 publish 路径，回归面大）。
   - **未决前不把 null 当“已验证”**。
2. **产品栈自动拉起**：§4 最小 diff 已给，但 `--timeout`/重启/默认是否拉起属生命周期结构决策，**先不实施**。
3. **W63 `F1Policy` 规范模块路径**：loader 目前探测 `cui.f1_policy`/`cui.f1`/`cui_calibration` + env 覆盖；待 W63 owner 确认落点（并确保 `p()` 冷启动不触发首次 import IO，否则会被 IO 探针拒绝）。
4. **strategy 模式下 turn-close 点**：step 打点会清空 pending changes，导致随后回合边界的 turn-close 可能不再发点（**S2/S3 既有行为**）。本叶把“固定点”界定为**五时点 + 回合编号**，turn-close 发点视为 S0 窗口机制（`WIRING_PLAN_X1 §1.8` 列为结构级待裁）。若人类要求 F1 下 turn-close 必发（真正“只追加”），需另行设计（例：step 不清 pending，或边界强制发 metadata-only 点）。

---

## §8 证据与 task_id

- 证据目录：`test_reports/f38/f38b_w64_wiring/20261130T195301Z/`
  - `test_f38b_wiring_f1.stdout.txt`（`Ran 8 tests` OK）
  - `s0_regression.stdout.txt`（`Ran 3 tests` OK）
  - `s2s3_strategy.stdout.txt`（`Ran 14 tests` OK）
  - `wp2_checkpoint_rollback.stdout.txt`（`Ran 9 tests` OK）
  - `SUMMARY.md`（红先证 8 对速览）
- 代码：`cui/f1_strategy.py`（新）、`cui/strategy_arms.py`、`cui/producer.py`、`cui/core/checkpoint.py`、`cui/core/runtime.py`、`modules/模块0_核适配层/u0_cui_producer.py`、`tests/test_f38b_wiring_f1.py`（新）。
- **task_id（逐字，由拉起方 W64 填入）**：`<待主线程回填 task 工具返回的 ses_…>`
