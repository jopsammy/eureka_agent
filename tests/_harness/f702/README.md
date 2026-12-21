# F702 面-A · 1-02 夹具脚本预建（SKELETON · 未闭合 · authoring only）

> 本目录为 F702 面-A 叶 1-02 交付的 **MDLT 夹具骨架**（36 点 manifest + probe + fixtures 说明 + F40 接线）。
> **性质**：authoring only；**不宣称可跑、不宣称闭合**；点级三值 = `未闭合`。本波**禁 live 执行**。
> 上游：`_BASELINE.md`（中层冻结，组级基线，本叶只读消费）；36 点 roster = tasks §二（已核对一致）。

## 一、目录

```
tests/_harness/f702/
  _BASELINE.md            # 中层冻结（只读）
  README.md               # 本文件（F40 接线）
  manifests/<point>.md     # 36 份 manifest 骨架
  manifests/INDEX.md       # 36 recipe_id 清单
  probes/<point>.py        # 36 份 probe 骨架（main 仅打印 NOT_RUNNABLE）
  probes/INDEX.md          # 36 probe_id 清单
  fixtures/                # 提示词集 / 断言模板 / 样本构造器说明（骨架，未铺满）
```

## 二、F40 适配器接线（真实 argparse 实参，禁臆造）

> 已核对 `tests/_harness/test_entry_adapter.py::argparse`（只读）。**不存在 `--out`**：汇总走 `--json-out`，证据根走 `--evidence-dir`。

真实可用参数（节选，均实测存在于 argparse）：

| 参数 | 含义 |
|---|---|
| `--script`（可重复，每个 = 一 case） | 要执行的探针脚本 |
| `--script-arg`（可重复，绑定**最后一个** `--script`） | 传给该脚本的参数 |
| `--cwd` | 子进程工作目录（亦用于相对 `--script` 解析） |
| `--case-id`（可重复） | case 标识 |
| `--evidence-dir` | 证据根（默认 `evidence/runs/f40_test_adapter/runs/<utc>_<pid>`） |
| `--json-out` | 汇总 summary 路径（默认 `<evidence-dir>/summary.json`） |
| `--case-timeout-s`（默认 120） | 单案时间墙 |
| `--whole-timeout-s`（默认 300） | 整轮时间墙 |
| `--step-timeout-s`（默认 30） | 单步时间墙 |
| `--stall-s`（默认 30） | 无心跳停滞判定 |
| `--approved-overrun` | 批准 case/whole 墙在 (120s,300s] |
| `--human-approved` | 人类批准 case/whole 墙 >300s |
| `--approval-ref` | 超墙审批引用（须与 overrun/human 同用） |
| `--rss-limit-mb`（默认 1024） | 适配器 + 子树 RSS 上限 |
| `--avail-floor-mb`（默认 6144） | 系统可用内存门 |
| `--mdlt-gate {off,warn,hard}`（默认 off） | manifest 结构闸门模式 |
| `--manifest PATH` | manifest 路径（warn/hard 用） |
| `--allow-existing-evidence-dir` | 允许复用既有证据目录 |

### 2.1 authoring 期直连模板（`--mdlt-gate off`）

```powershell
python tests/_harness/test_entry_adapter.py `
  --script tests/_harness/f702/probes/<point>.py `
  --evidence-dir evidence/f702/<group>/<point>/<UTCstamp>_<pid>__<point> `
  --json-out evidence/f702/<group>/<point>/<UTCstamp>_<pid>__<point>/summary.json `
  --case-timeout-s 120 --whole-timeout-s 300 --step-timeout-s 30 --stall-s 30 `
  --mdlt-gate off
```

**为何 authoring 期只能用 `--mdlt-gate off`**：36 份骨架的 `recipe_id = f702_<point>` **尚未登记 `references/recipes.yaml`**。若此时改 `warn|hard` + `--manifest .../manifests/<point>.md`，适配器会因 `recipe_unknown:<recipe_id>` 判 `BLOCKED` —— **这是 run 期前置条件缺失（G-B lead 登记 recipes.yaml），不是产品红**。故 authoring 期一律 `off`；本目录骨架**不产正式证据**。

### 2.2 run 期晋升（下游任务，非本波）

1. G-B lead 在 `recipes.yaml` 登记 `f702_<point>` v1.0.0；
2. manifest `version` 由 `0.0.0` 对齐 `1.0.0`；
3. 以 `--mdlt-gate hard` 放行结构闸门（recipe 已登记 + version 一致）。

`<entry> --recipe` 形态（`mdlt_runner.py` 包装器，缺省 `hard` 并自动解析 `--manifest`）：

```powershell
python .opencode/skills/mdlt-machinery/scripts/mdlt_runner.py --recipe f702_<point> --script tests/_harness/f702/probes/<point>.py
```

> 该形态**须 recipe 已登记后**方可用；authoring 期不适用。

### 2.3 超墙授权口径

- `>120s` 单案：`--approved-overrun --approval-ref <ref>`；
- `>300s` 整轮：`--human-approved --approval-ref <ref>`；
- `>5min` 单轮：另需**人类跑前显式授权**（审批门参数不替代跑前授权）。

## 三、纪律

- 点级三值 = `未闭合`；机测四值（run 期）= `PASS/FAIL/BLOCKED/UNDECIDABLE`，**两者不得混用**；`BLOCKED` 不得写 `PASS`。
- 本波 **authoring only**：禁 live 执行、禁无界循环、不重启共享核/桥、不改产品码、不写产品路径。
- 探针骨架不 import 产品码、不触网、不起子进程；`main()` 仅打印 `SKELETON <ID> NOT_RUNNABLE`。
- 证据目录 **run-scoped 唯一**：`<evidence_root>/<UTCstamp>_<pid>__<point>/`，禁固定文件名跨 run 覆盖。
