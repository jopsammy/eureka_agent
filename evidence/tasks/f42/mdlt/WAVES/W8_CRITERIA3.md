# W8 · 判据第三波：toast `region_bounds` 由右上浮层改为 footer/hint 行（f42 支线 7J-2 叶）

> 波次：f42 支线 **7J-2 叶（判据）** ｜ 生成：2026-11-27
> 依据：`WAVES/W8_FINAL.md`（`sh4.home_toast` / `sh4.error_event_toast` 内容断言全过，仅 `region_bounds` 失败）+ 产品已把 toast 从右上浮层移到 footer 提示行（`modules/模块16_TUI终端面/src/ui/layout.rs:233-240,905-916`）。
> 纪律：**内容断言保持不变**，只改 `region_bounds` 区域；红先证（旧右上区域必须 FAIL）→ 改后 PASS。
> 硬约束：不改产品代码、不跑全量、不碰 8770、不打印密钥；单跑经 `harness/runner.py`（内建 `run_with_wall`，代码级墙 ≤300s / 案内 ≤120s）。

## 〇、写面说明（一处与派单不符，据实更正）

派单写面记为 `recipes/shell_w4_a.yaml`（仅这两个 case）；经核，两案实际分属两份 recipe：

| case | 实际所在文件 |
|---|---|
| `sh4.home_toast` | `recipes/shell_w4_a.yaml` |
| `sh4.error_event_toast` | **`recipes/shell_w4_b.yaml`** |

故本叶改动的写面 = **上述两文件中各自那一个 case 的 `region_bounds` 行**（各 +1 行注释），未触碰任何其它 case、其它文件。这是让两案都正确的唯一最小改动。

---

## 一、坐标依据（不臆测：`layout.rs` 规则 + harness 实测帧双证）

**渲染规则（`ui/layout.rs`）**：
- 整屏纵向 4 段：`[Min(1)=main_area, Length(composer_h)=composer_area, Length(1)=hint_area, Length(1)=status_area]`（`layout.rs:144-156`）。
- `composer_h = composer.text().split('\n').count().clamp(1,8)`（`layout.rs:143`）；空输入 → `1`。
- 段序：`hint_area` = **倒数第 2 行**（`y = rows-2`），`status_area` = 最后一行（`layout.rs:155-156`）。
- toast 不再浮动，改画进 `hint_area`：`render_toast(frame, view, msg, hint_area)`（`layout.rs:233-240`）；`render_toast` 先 `Clear(area)` 再写 `"提示: {msg}"` 到该行（`layout.rs:905-916`）。toast 后渲染覆盖本行 hint 文案，故 `提示` 从 **第 0 列** 起。

**推得坐标**：`rows=30` → hint 行 = `30-2 = 28`；toast 文本取 `clip(...)` 铺满该行 → `提示` 所在 cell = `(28, 0)`。区域取整行：`r0=r1=28`，`c0=0`，`c1=cols-1`。

**实测帧（harness 真实 VT 网格，非猜测）**：
- 旧基线（W8_FINAL 7I-4）屏 100×30：`28|提示: 主题: light`；屏 120×30：`28|提示: ERRTOAST42`。
- 本轮改后单跑绿屏同样落在 `row 28, col 0`（§三证据目录内 `screen`）。

> 故原 `r0:0,c0:70,r1:2` / `r0:0,c0:80,r1:2` 的「右上浮层」假设已与产品现状不符（toast 已迁 footer），这正是唯一失败项。

---

## 二、改动前后（内容断言一字未动）

| case | 文件 | before（旧·右上） | after（新·footer/hint 行） |
|---|---|---|---|
| `sh4.home_toast` | `shell_w4_a.yaml` | `r0:0, c0:70, r1:2, c1:99` | **`r0:28, c0:0, r1:28, c1:99`** |
| `sh4.error_event_toast` | `shell_w4_b.yaml` | `r0:0, c0:80, r1:2, c1:119` | **`r0:28, c0:0, r1:28, c1:119`** |

- `mode: contains`、`text: "提示"`、`screen` 均不变；两案其余断言（`提示` / `主题:` 或 `会话错误: ERRTOAST42` / `⚠` / `›` / `idle`）全部保留。
- 各案上方补一行注释标注 `hint_area = row (rows-2)` 的来源（`layout.rs:155,905`），便于后续复算。

---

## 三、红先证（旧右上区域必须 FAIL → 改后 PASS）

单跑命令（`runner.py` 内建代码级墙；`bridge=dead` 或 replay，**未触 8770**）：

```powershell
$env:PYTHONPATH="D:\eureka_agent\test_reports\f42\mdlt"; $env:PYTHONIOENCODING="utf-8"
python test_reports\f42\mdlt\harness\runner.py --cases test_reports\f42\mdlt\recipes\shell_w4_a.yaml --case-id sh4.home_toast       --out <run-dir>
python test_reports\f42\mdlt\harness\runner.py --cases test_reports\f42\mdlt\recipes\shell_w4_b.yaml --case-id sh4.error_event_toast --out <run-dir>
```

**RED（改前，旧右上区域）** — 只 `region_bounds` 失败：

| case | verdict | 断言 | 失败项 | 证据目录 |
|---|---|---|---|---|
| `sh4.home_toast` | **FAIL** | 4/5 | `region_bounds`：`region contains '提示'=False`（非空白 cell=32 全在右上 transcript 区） | `runs/w8c3_red_home_20261127_212137` |
| `sh4.error_event_toast` | **FAIL** | 6/7 | `region_bounds`：`region contains '提示'=False`（非空白 cell=49） | `runs/w8c3_red_err_20261127_212137` |

**GREEN（改后，footer 行 r=28）**：

| case | verdict | 断言 | `region_bounds` 结果 | 证据目录 |
|---|---|---|---|---|
| `sh4.home_toast` | **PASS** | 5/5 | `region contains '提示'=True` | `runs/w8c3_green_home_20261127_212209` |
| `sh4.error_event_toast` | **PASS** | 7/7 | `region contains '提示'=True` | `runs/w8c3_green_err_20261127_212209` |

> 红先证成立：同一 `region_bounds` 在旧坐标下确实能红（探针有效，非恒真），改到实测 footer 行后转绿；内容断言两跑均通过，证明产品内容未变、只是区域变了。

---

## 四、单跑两案四值（本叶执行结果）

| case | 四值 | passed/total | elapsed |
|---|---|---|---|
| `sh4.home_toast`（改后） | **PASS** | 5/5 | 6.22s |
| `sh4.error_event_toast`（改后） | **PASS** | 7/7 | 5.62s |

（改前对照：两案均 `FAIL`，passed 4/5 与 6/7，仅 `region_bounds`。）

---

## 五、自检与边界

- YAML 结构：两文件 `yaml.safe_load` 通过；`shell_w4_a.yaml`=14 案、`shell_w4_b.yaml`=15 案；两案 `region_bounds` 落值分别为 `{r0:28,c0:0,r1:28,c1:99}` / `{r0:28,c0:0,r1:28,c1:119}`。
- 器械自检：绿跑捕获屏实测 `提示` 在 `(28,0)`（§一），观测动作确已发生。
- 未改产品代码；未跑全量；未碰 8770（两案 `bridge=dead` / 本地 replay）；未打印密钥。
- 残余：本叶只负责「判据钉到真实 footer 行」；是否整体批次转绿由复跑批次认定，本叶不宣称全局闭合。
