# 剧本库与 runner（cui-panguan-system · 04 配套）

> **性质**：规划期测试剧本库 + 可执行骨架。**不宣称闭合**；未落地的产品实现一律 `UNDECIDABLE`，不冒充 `PASS`。
> **契约**：字段与判定见 [`schema.md`](./schema.md)；体系说明见 [`../04_测试与红队.md`](../04_测试与红队.md)；阈值/样本/null/停止规则以 [`../03_实验预注册.md`](../03_实验预注册.md) 为预注册正本。

---

## §1 怎么跑

> 环境事实：本机 PowerShell 直接调 `node.exe` 会被拦截；`runner.py` 是纯 Python 标准库，直接 `python runner.py ...` 即可。所有命令单次 ≤5min。

```powershell
# 1) 列全部 case 与 category 分布（不执行任何测试）
python .trae\specs\cui-panguan-system\scenarios\runner.py --list

# 2) 通道 A 计划态（不物化执行）
python ...\runner.py --channel A --dry-run

# 3) 通道 A 在系统临时仓执行 builtin 断言（external 项 → UNDECIDABLE）
python ...\runner.py --channel A

# 4) 通道 B 默认 dry-run：只生成注入计划与断言计划（不连 4096/8770）
python ...\runner.py --channel B

# 5) 通道 B live：必须显式 --offset；runner 仅做 offset CDP 端口可达性自检
python ...\runner.py --channel B --live --offset 0

# 6) 单案 / 多案 + JSON
python ...\runner.py --channel A --case A-SEC-01,A-SEC-02 --json

# 7) 指定 temp（禁止项目根内）
python ...\runner.py --channel A --temp-dir "$env:TEMP\cui-runner"
```

**CLI 清单**：`--list` / `--channel A|B` / `--case` / `--deadline`（秒，默认 300）/ `--json` / `--dry-run` / `--live`（B 必须显式 + `--offset`）/ `--temp-dir`。

---

## §2 dry-run / live 语义

| 模式 | 行为 | verdict |
|---|---|---|
| 通道 A `--dry-run` | 解析 + schema + builtin 计划；不判产品 | `SKIP`（builtin 失败则 `FAIL`） |
| 通道 A 默认（execute） | 在系统 temp 仓物化 `setup`，执行 builtin；`external` 只记录 | 全 builtin 通过 → `PASS`；有 external → `UNDECIDABLE` |
| 通道 B 默认（dry） | 生成注入计划（`plan_sha256`）与断言计划；**不连 4096/8770、不 kill、不发 prompt** | `SKIP` |
| 通道 B `--live --offset N` | 仅 `127.0.0.1:9333+N` TCP 可达性自检；**不发 prompt** | `UNDECIDABLE`（执行器待接线） |

> **为什么 live 只做端口自检**：本 runner 仅标准库，未内置 CDP/WS 注入器；为避免「假绿」与越界操作，live 明确返回 `UNDECIDABLE`。真实注入由执行期专用探针承载（见 `04_测试与红队.md §2`）。

---

## §3 评分与覆盖

- **verdict**：`PASS / FAIL / UNDECIDABLE / SKIP`（定义见 `schema.md §3.1`）。
- **红先证**：runner 对 builtin assertion 自动跑 RED（反向期望，必须失败）+ GREEN（正向，必须通过），`pair_ok` 落 `redgreen`。
- **覆盖计算**：`coverage.by_category` / `by_channel` / `by_tag` + `uncovered_dimensions`。必需维度：A 八类（contract/property/integration/performance/fault/concurrency/security/calibration）+ B（destructive/scenario）+ 红队 H0/H1/H2/H3/NEW；缺一即列入 `uncovered_dimensions`，**不得省略**。
- **证据落点**：规划期只给逻辑路径；执行期落 `test_reports/investigation/cui_panguan_<...>_<YYYYMMDD>/`（**runner 不写**）。

---

## §4 安全边界（强制）

1. **不写项目目录**：`--temp-dir` 位于项目根内 → 拒绝；默认 `tempfile.mkdtemp`。
2. **不碰共享面**：不连共享核 4096 / 桥 8770；`--live` 只连 offset CDP 口做 TCP 可达性。
3. **不 kill / 不重启**：runner 无 kill/restart 代码路径。
4. **资源**：单次 ≤5min（`--deadline`）；无无界循环；无 spawn 可见窗；并发 ≤256（本 runner 顺序执行）。
5. **schema 子集**：禁 tab 缩进；禁行内 `{...}` map（用嵌套 map）。
6. **安全解析**：`safe_join` 拒绝 `..`、绝对路径、UNC、盘符、ADS（`file:stream`）、symlink 逃逸。

---

## §5 统一底座细化轮（v3 · append-only，2026-11-04）

> **性质**：v4 R2 已把本轮 **32 case 落盘到 `scenarios/refine/*.yaml` 并注册 runner**；`refine_unified_plan.md` 只保留**剩余 68 计划**（未落盘）。旧 138/167 为未落盘投影，**不作实测**。
> **依据**：`04_测试与红队.md §10` + `14_统一底座_验证与红队.md` + `20_测试与红队升级.md §6.3`。

| 项 | 当前实测 | 说明 |
|---|---|---|
| `--list` 总数 | **102**（A=77 / B=25） | 落盘前 70 + 本轮 32；`load_errors=0` |
| 本轮落盘 | **32**（A=29 / B=3；6 YAML） | `A-ROOT-13..17`(5) + `A-ALG-01..05`(5) + `A-GIT-01..11`(11) + `A-FIX-01..02`(2) + `RT-U-15..20`(6) + `B-U-06..08`(3) |
| 剩余计划 | **68** | `refine_unified_plan.md` §1–§5（未落盘） |
| 全量投影（若 68 也落盘） | **170**（A=138 / B=32） | 102 + 68；**投影，不作实测** |
| 新 category | `root` / `algorithm` / `git` / `fix` | 已注册；`core`/`adapter`/`native`/`ide`/`oss`/`migration` 仍属 68 计划 |
| 新红队组 | `U`（`RT-U-01..20`） | `RT-U-15..20` 已落盘 |

**纪律**：
- 本轮 32 已注册，但 `external/live` 执行仍 `UNDECIDABLE`；注册 ≠ 产品通过。
- 剩余 68 未写入 runner 前**不得**计入 `uncovered_dimensions==[]`；一律标 `planned_not_in_runner`。
- `--list` **102 是实测**；`170` 是全量投影，**不得写成实测**。
- runner 安全边界不变：stdlib、不连 4096/8770、不 kill、≤5min、temp 在项目根外、无可见窗。
- 真实注入执行器未接线前，通道 B 一律 `UNDECIDABLE`；**仅 UI 点选 ≠ 通过**。
- 新增/修改判据必须先红先证（RED=`AssertionError` ∧ GREEN=通过）+ 器械自检。

**新 case 清单与 oracle** → [`refine_unified_plan.md`](./refine_unified_plan.md)。
