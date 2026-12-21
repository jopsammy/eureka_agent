# f31 CP6 收口材料 · 器械自检与写面校验（E3 · 2026-11-13）

> **用途**：证明本叶的「绿」来自**确实发生的观测动作**，以及**未写禁写面**（尤其 `opencode/**` 零写）。
> **纪律**：器械自检不成立 → 结论只能是「当前不可判定」，不得报产品绿；红先证两跑制（RED = 反事实断言期望 `AssertionError`；GREEN = 正向断言）。
> **证据根**：`test_reports/s5_parallel_20261113/f31_closeout/**`（唯一写面）。

---

## 一、器械自检（观测动作确实发生）

| # | 自检项 | 证据 | 结果 |
|---|---|---|---|
| I1 | 适配器真实 spawn（非 preflight 拒绝） | 各轮 `cmd.json` 含 argv；`preflight.json` 记录通过 | **PASS** |
| I2 | 观测输出确实产生 | `stdout.log` 含 `CHECK S1..S13/S14 ... PASS`（GREEN/FINAL）；含 `RED_CAPTURED ×5`（RED） | **PASS** |
| I3 | 53 个对象锚点命中 > 0 | S9 `missing=[]`；S10 `outside=[]`；计数 53/53 | **PASS** |
| I4 | 16 项 no_exposure 扫描动作发生 | S12 `code_files_scanned=948`（>0）、`hits=0` | **PASS** |
| I5 | 构建输入锚点可解析 | S11 4/4 `file_exists=true` 且 `line_contains_token=true` | **PASS** |
| I6 | 无残留进程 | 各轮 `orphans.json = []` | **PASS** |
| I7 | 无可见窗 | 适配器默认 `CREATE_NO_WINDOW`（`--no-window` 默认开） | **PASS** |
| I8 | 时间墙未触发 | `time_wall.json`：`wall_trigger=natural_exit`、`wall_violation=false` | **PASS** |
| I9 | 资源远低于阈值 | 适配器 RSS ≈ 27.5MB（<1024）、child ≈ 11.4MB、avail ≈ 9.8GB（>6144） | **PASS** |
| I10 | 判据非恒真（红先证） | RED 5/5 全部捕获 `AssertionError` | **PASS** |

> 器械自检结论：上述观测动作均**确实发生**；因此 GREEN / FINAL 的 PASS 不是器械假绿。

### 1.1 红先证（两跑制）

| 反事实断言（RED） | 期望 | 实际 |
|---|---|---|
| R1 伪造 ID `P1-A-999` 存在 | `AssertionError` | **捕获** |
| R2 static 计数 = 54 | `AssertionError` | **捕获**（实测 53） |
| R3 上游简写 `opencode/script/build.ts` 存在 | `AssertionError` | **捕获**（不存在） |
| R4 cherry 路径位于 `opencode/**` 内 | `AssertionError` | **捕获**（不在） |
| R5 快照比对器对合成改变返回「无变化」 | `AssertionError` | **捕获**（检出变化） |

> `stdout.log` 逐行：`RED_CAPTURED R1..R5` + `RED_TOTAL 5/5 captured`。
> GREEN（正向断言）：S1–S13 全 PASS（`f40_green`）；FINAL S1–S14 全 PASS（`f40_final`）。

---

## 二、写面校验（实际写了什么）

**唯一写面**：`test_reports/s5_parallel_20261113/f31_closeout/**`。

| 产物 | 说明 |
|---|---|
| `verify_closeout.py` | 只读核验器（本叶） |
| `disposition.json` | 53 条逐项处置表 |
| `counts_check.json` | 三源计数复核 |
| `REPORT.md` / `human_items.md` / `selfcheck.md` | 结论 / 人类门材料 / 本文件 |
| `green_result.json` | GREEN 轮脚本输出 |
| `mtime_snapshot_t0.json` / `mtime_snapshot_t1.json` | 53 对象 T0/T1 快照 |
| `f40_red/**` / `f40_t0/**` / `f40_green/**` / `f40_final/**` | 适配器证据（result/time_wall/preflight/cmd/stdout/stderr/progress/resources/orphans） |

> 未在脚本工作目录之外创建/修改任何文件；适配器证据目录亦在本写面内。

---

## 三、禁写面校验（逐项）

| 禁写面 | 本叶动作 | 证据 |
|---|---|---|
| **`opencode/**`** | **0 写**（只读） | S10：53/53 位于该面且处置=无动作；S14：53 对象 mtime + 递归指纹 + git status 摘要 T0→T1 无变化；`opencode/script/build.ts` 等仅读取 |
| `cherry-studio-v1.9/**` | 0 写 | 仅 `res59` 引用与 `exists` 检查；未打开写 |
| `public/**` / `modules/**` | 0 写 | 未写；`modules/**` 仅代码级 grep 扫描（948 文件） |
| `.trae/specs/**` 正文 | 0 写 | 四锚 / note 仅读取；**未 append note**（组 lead 统一执行） |
| `current-note.md` | 0 写 | 未读改写（主线程写权） |
| `.eureka/**` / `.trae/rules/**` / 根 `AGENTS.md` | 0 写 | 未触 |
| F34 / `r12_equiv3/**` / `_freeze/**` | 0 写 | 未触 |
| 共享核 4096 / 桥 8770 / Cherry 23333 | 0 触 | 未启停、未 `/config`、未重启 |

> **「零写」的证明方式**：对 53 个对象在 T0 取 `mtime_ns` + 文件 `sha256` / 目录递归 `(relpath|size|mtime_ns)` 指纹；FINAL 轮重取 T1 并逐项比对；同时比对 `git --no-optional-locks status --porcelain` 摘要与 HEAD。全部一致 ⇒ 核验窗口内 `opencode/**` 未被本叶写入。
> 说明：`git status` 使用 `--no-optional-locks`，经实测不刷新 `.git/index`（mtime/size 不变）。

---

## 四、复算命令（逐字，经 F40 唯一入口）

```powershell
# 1) RED（红先证 5/5）
python test_reports\_harness\test_entry_adapter.py --script test_reports\s5_parallel_20261113\f31_closeout\verify_closeout.py --script-arg=--mode --script-arg=red --case-timeout-s 100 --whole-timeout-s 120 --stall-s 30 --evidence-dir test_reports\s5_parallel_20261113\f31_closeout\f40_red

# 2) T0 快照
python test_reports\_harness\test_entry_adapter.py --script test_reports\s5_parallel_20261113\f31_closeout\verify_closeout.py --script-arg=--mode --script-arg=t0 --case-timeout-s 100 --whole-timeout-s 120 --stall-s 30 --evidence-dir test_reports\s5_parallel_20261113\f31_closeout\f40_t0

# 3) GREEN（13 检查 + 生成 disposition.json / counts_check.json）
python test_reports\_harness\test_entry_adapter.py --script test_reports\s5_parallel_20261113\f31_closeout\verify_closeout.py --script-arg=--mode --script-arg=green --script-arg=--emit-json --script-arg=D:\eureka_agent\test_reports\s5_parallel_20261113\f31_closeout\green_result.json --case-timeout-s 100 --whole-timeout-s 120 --stall-s 30 --evidence-dir test_reports\s5_parallel_20261113\f31_closeout\f40_green

# 4) FINAL（14 检查 + T0/T1 比对）
python test_reports\_harness\test_entry_adapter.py --script test_reports\s5_parallel_20261113\f31_closeout\verify_closeout.py --script-arg=--mode --script-arg=final --script-arg=--emit-json --script-arg=D:\eureka_agent\test_reports\s5_parallel_20261113\f31_closeout\final_result.json --case-timeout-s 100 --whole-timeout-s 120 --stall-s 30 --evidence-dir test_reports\s5_parallel_20261113\f31_closeout\f40_final
```

---

## 五、F40 跑次汇总

| 轮次 | run_id | 状态 | wall | 关键证据 |
|---|---|---|---|---|
| RED | `20261112T235802Z_40784` | **PASS** | 0.551s | `f40_red/01_verify_closeout.py/stdout.log`（5/5 captured） |
| T0 | `20261112T235809Z_25796` | **PASS** | 0.548s | `f40_t0/**` + `mtime_snapshot_t0.json` |
| GREEN | `20261113T000256Z_21304` | **PASS** | 0.551s | `f40_green/**`（S1–S13 PASS） |
| FINAL | `20261113T000301Z_27464` | **PASS** | 1.063s | `f40_final/**`（S1–S14 PASS，T0=T1） |

### 5.1 FINAL 轮实证（T0 → T1）

| 项 | 值 |
|---|---|
| T0 快照时间 | `2026-11-13T07:58:09+0800` |
| T1 快照时间 | `2026-11-13T08:03:01+0800` |
| 53 对象 mtime / 递归指纹变化 | **0**（`mtime_changed_items = []`） |
| `git status --porcelain` 摘要变化 | **无**（`git_status_unchanged = true`） |
| git HEAD | `1882c33827cf0ce5c948b69ab5a87ed8f6790cf8` |
| status 行数 / 摘要 sha1 | 39 / `88467ff1fb5c10e19f263135169aac1dab14ac51` |
| FINAL 检查数 | **14 / 14 PASS** |
| FINAL 脚本 wall | 0.256s（适配器 total 1.063s，远低于 120s 单案 / 300s 整轮墙） |

> 说明：报告/人类门/自检等 `.md` 在 T1 之后写入，但它们位于**允许写面** `f31_closeout/**`，不在 `opencode/**` 保护集内；53 对象与 git 摘要的 T0→T1 比对已覆盖本叶核验窗口。

---

## 六、自检结论

- 器械自检 10/10 成立；红先证 5/5 捕获；GREEN / FINAL 判据非恒真。
- 写面 = `test_reports/s5_parallel_20261113/f31_closeout/**` 单一目录；禁写面逐项 0 触；`opencode/**` 0 写（mtime/fingerprint/git 摘要三重）。
- **不宣称** CP6 / f31 闭合：自检证明的是「本叶材料可信 + 未越界」，**不是**「CP6 已关」。
