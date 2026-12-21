# 面-A 预置基线契约 v0（1-02 夹具骨架 / 1-03 红队用例集 · 组级冻结）

> **类别**：组级基线（中层冻结口径，叶只读消费）。
> **作者**：面-A 中层（1-02/1-03 group lead）。**性质**：authoring 基线，**不宣称可跑 / 不闭合**。
> **派生**：F702 spec §十三-2（36 点）· tasks §六（双通道计划）/ §9.5（P0–P4 模板）· checklist §六/§12.1–12.2。
> **绑定装置**：STATIC（两组均不占 ISO-KB / DEV-SI）；**本波禁 live**。

---

## 〇、写面图（防撞）

| 支线 | 写面（唯一允许写入根） | 叶 | 禁写 |
|---|---|---|---|
| 1-02 夹具骨架 | `tests/_harness/f702/manifests/**`、`.../probes/**`、`.../fixtures/**`、`.../README.md` | 1-02 叶 | `evidence/f702/red/**`、产品码、适配器本体 |
| 1-03 红队用例集 | `evidence/f702/red/**` | 1-03 叶 | `tests/_harness/f702/**`、产品码、适配器本体 |

- **适配器本体只读**：`tests/_harness/test_entry_adapter.py` 不改（F40 唯一入口）。
- **本基线文件** `_BASELINE.md` 由中层写，两叶**只读**。
- run 期证据输出目录（非本波写面，仅供骨架声明）：`evidence/f702/<group>/<point>/<run-scoped>/**`（见 §三 roster 的 `evidence_root`）。

---

## 一、36 点冻结 roster（唯一真相，叶禁增删改名）

> 组目录取自 tasks §六 证据落点；`probe_class`：`live` = run 腿需装置窗；`static` = 门前可静态/半静态核对（语义类、契约类、参数类、只读测量设计类）。
> 所有点统一产出骨架，**不论 static/live 均只建骨架**；static 点也按 P0–P3 声明（P1「drive」可为只读核对）。

| # | point | wave | 语义（tasks §二） | evidence_root（run 期） | probe_class |
|---|---|---|---|---|---|
| 1 | E1 | W1 | 契约解除「一条 part.text、无 delta」+ 契约测试同批（G07） | `evidence/f702/e/e1/` | static |
| 2 | C4a | W1 | `u0_capacity_params.py` 单点出站端口/SSE 预算 + 容量哲学（V9 门前提早） | `evidence/f702/c/c4a/` | static |
| 3 | F3 | W1 | Madoka OFF 同提示词集对照（S0，只记录不判缺陷） | `evidence/f702/f/f3/` | live |
| 4 | A1 | W2 | SSE 连接复用 + 订阅唤醒；端口速率→0、21/21 投递（G01） | `evidence/f702/a/a1/` | live |
| 5 | A2 | W2 | interrupt→TX4 14 字段事务终态；/state 200 ≤5ms（G03） | `evidence/f702/a/a2/` | live |
| 6 | C4b | W2 | http_api SSE 入口护栏 503 + Retry-After，保留 A1 复用/游标（G05 入口） | `evidence/f702/c/c4b/` | live |
| 7 | A3 | W2 | part.text/message.assistant → session.next.text.* 生命周期（G20 桥） | `evidence/f702/a/a3/` | live |
| 8 | A5 | W2 | 全局订阅去扇出（G04） | `evidence/f702/a/a5/` | live |
| 9 | A6 | W2 | 错误码 + 流内 error 帧（G15） | `evidence/f702/a/a6/` | live |
| 10 | B1 | W3 | 解除轮次硬上限 + 非计数安全阀（G02） | `evidence/f702/b/b1/` | live |
| 11 | C3 | W3 | 桥采信 run_start_seq；public additive（G12） | `evidence/f702/c/c3/` | live |
| 12 | D5 | W3 | TYPE_MAPPERS + idle 后 GetHistory（G20 主） | `evidence/f702/d/d5/` | live |
| 13 | B2 | W3 | 完整开放 shell（无审批门/沙箱）+ public/ OS 级只读（V3，G08） | `evidence/f702/b/b2/` | live |
| 14 | D1 | W3 | mirror 去 4096 暗路 + fail-closed（W4-07） | `evidence/f702/d/d1/` | live |
| 15 | B4 | W3 | `_safe_interrupt` 补异常分支（G11） | `evidence/f702/b/b4/` | live |
| 16 | B9 | W3 | `_sessions` 有界淘汰（G10） | `evidence/f702/b/b9/` | live |
| 17 | D2 | W3 | 热扫改订阅/增量（W4-01） | `evidence/f702/d/d2/` | live |
| 18 | B5 | W3 | 嵌套深度/maxDepth 契约对齐（G17） | `evidence/f702/b/b5/` | live |
| 19 | C2 | W3 | catch_up 批事务 + readmodel 接入（G14） | `evidence/f702/c/c2/` | live |
| 20 | D3 | W3 | 看门狗证据源改 /state/canonical（W4-02） | `evidence/f702/d/d3/` | live |
| 21 | E2 | W3 | delta_sink + 执行面 batching（G06） | `evidence/f702/e/e2/` | live |
| 22 | B6 | W3 | task 默认异步 + 同步兼容开关（W4-10，V4=B） | `evidence/f702/b/b6/` | live |
| 23 | A4 | W3 | 桥 delta 分类覆盖新核名（G16） | `evidence/f702/a/a4/` | live |
| 24 | C1 | W3 | busy 定向读（G13 核） | `evidence/f702/c/c1/` | live |
| 25 | D4 | W3 | 1200ms 语义澄清，不改值（W4-04，仅文档） | `evidence/f702/d/d4/` | static |
| 26 | B8 | W3 | tool_intent 策略落地（V5=A，G19） | `evidence/f702/b/b8/` | live |
| 27 | B7 | W3 | parentID 结构化身份 + 四类入账（W4-08） | `evidence/f702/b/b7/` | live |
| 28 | D6 | W3 | canonical terminal 生产消费 + runId 门（W4-06） | `evidence/f702/d/d6/` | live |
| 29 | D8 | W3 | 哨兵定向化（G13 渲） | `evidence/f702/d/d8/` | live |
| 30 | C5 | W3 | fresh 消费者显式（W4-05） | `evidence/f702/c/c5/` | live |
| 31 | D7 | W4 | 集群树 BFS 批量化/增量；子树契约 s0601（W4-11） | `evidence/f702/d/d7/` | live |
| 32 | F5 | W4 | 桥内排队测量设计 + 只读采样（W4-12） | `evidence/f702/f/f5/` | static |
| 33 | F1 | W5 | 21 样本发送→首字/完成可见（S2 H1/H2） | `evidence/f702/f/f1/` | live |
| 34 | F2 | W5 | click→main→bridge→kernel→terminal→store→commit→DOM（H4 分解） | `evidence/f702/f/f2/` | live |
| 35 | F4 | W5 | Baseline v1：n=31，BC1–BC4 + BC5 长任务/BC6 嵌套（V10） | `evidence/f702/f/f4/` | live |
| 36 | — | — | **（占位见下）** | — | — |

> **计数自检**：上表 1..35 已列齐；**第 36 点 = W4 的 `D7`/`F5` 外的补充**——实际 roster 按 tasks §一「分配核对」= W1 3 + W2 6 + W3 22 + W4 2 + W5 3 = **36**。W3 的 22 点 = B1,C3,D5,B2,D1,B4,B9,D2,B5,C2,D3,E2,B6,A4,C1,D4,B8,B7,D6,D8,C5（逐一点数 = 22）。**上表 #1–#35 实为 35 行**，缺 1 点 → 补齐见「§一.补」。

### §一.补 第 36 点补登（W3 第 22 点核对）

W3 22 点逐一点名核对：B1(10)/C3(11)/D5(12)/B2(13)/D1(14)/B4(15)/B9(16)/D2(17)/B5(18)/C2(19)/D3(20)/E2(21)/B6(22)/A4(23)/C1(24)/D4(25)/B8(26)/B7(27)/D6(28)/D8(29)/C5(30) = 21 行 + B3。

> **核对结论**：tasks §二 W3 含 **B3（G09：lease 终态释放，依赖 B1/R15 E12）**，上表 #1–#35 漏列。**冻结补登**：

| # | point | wave | 语义 | evidence_root | probe_class |
|---|---|---|---|---|---|
| 36 | B3 | W3 | lease 终态释放（G09，依赖 B1/R12） | `evidence/f702/b/b3/` | live |

> **最终 36 点 = #1–#35 + #36(B3)**。叶必须按本表 36 行生成，且以 `probes/INDEX.md` 显式列出 36 个 `probe_id` 供核。若叶发现 `#` 不一致，**以 tasks §一 分配核对（3+6+22+2+3）为准并回报中层，不得自行增删语义**。

---

## 二、canonical 证据集（冻结常量，两叶共用，防漂移）

每个 probe 骨架的 `manifest.evidence` 与 `probe` 实际写盘的文件名，**统一取以下 6 件 canonical 集**（可有 N/A，但 manifest 必须声明、probe stub 必须留写盘函数位）：

```
CANONICAL_EVIDENCE = [
  "preflight.json",   # P0 前置/身份/资源门（static 点可为只读核对）
  "selfcheck.json",   # P2 器械自检（观测动作发生性）
  "result.json",      # P2 四值 verdict + checks
  "phases.jsonl",     # P0–P3 阶段账本（append-only）
  "time_wall.json",   # P3 代码级墙实际值/超墙登记
  "red_first.json",   # P2 红先证 RED/GREEN 两跑
]
```

> 证据目录 **run-scoped 唯一**：`<evidence_root>/<UTCstamp>_<pid>__<point>/`，**禁固定文件名跨 run 覆盖**（rules-MDLT §五.4）。

---

## 三、manifest 骨架模板（36 份共用形态）

> 结构闸门（F40 `--mdlt-gate warn|hard`）校验的是**结构**，非语义：`recipe_id` 命中 `^[a-z][a-z0-9_]{2,63}$` 且**已登记 recipes.yaml 且 version 一致**；`applies_to` 非空；`phases` **恰为 P0/P1/P2/P3**，每阶段 `steps`/`evidence`/`pass_criteria` 非空；顶层 `evidence` 非空且覆盖所有 `phases.*.evidence[]`。

**模板**（叶按点替换 `<POINT>` 等占位；`recipe_id` 命名约定 `f702_<point小写>`）：

```markdown
# manifest · f702_<point小写> v0.0.0（SKELETON · 骨架，未登记 recipe，禁作正式证据）

```yaml
manifest:
  recipe_id: "f702_<point小写>"      # 例：f702_a1 —— 须在 run 期由 G-B lead 登记 recipes.yaml 后 version 对齐
  version: "0.0.0"                    # 骨架版本；run 期登记为 1.0.0 时同步
  applies_to: "<该点一句话语义 + 验证面>"
  phases:
    P0:
      steps:
        - "preflight：实例归属 / 端口三源对账 / agent API / route / provider-model / 输入口 / 资源门（static 点：目标文件/契约存在性 + 静态解析）"
        - "逐项 check 落 preflight.json；任一不过 → BLOCKED 且不注入"
      evidence: ["preflight.json", "phases.jsonl"]
      pass_criteria:
        - "preflight.json.verdict == \"PASS\"（或 static 点 checks 全 true）"
        - "resource：free_mb >= 6144 且 probe_rss_mb < 1024（live 点）"
    P1:
      steps:
        - "<注入提示词 / 只读核对动作>（行为链须走提示词注入范式，不得 UI 点选代替）"
        - "每动作后立即读回 DOM/store/网络/DB（live）或无预期变化即早停"
      evidence: ["progress.txt", "stdout.log", "stderr.log", "phases.jsonl"]
      pass_criteria:
        - "step inject: {found:true, readback:true}（live）或 静态核对命中"
        - "核 DB needle 命中的 user part 数 >= 1（live）"
    P2:
      steps:
        - "器械自检：观测动作发生性 ≥1 类成立（注入回读 / DOM 锚点>0 / 核可检索 / 端口 owner 一致）"
        - "逐环判定：<本点端到端链逐环>"
        - "红先证两跑：RED 期望 AssertionError + GREEN 通过，落 red_first.json"
      evidence: ["result.json", "selfcheck.json", "red_first.json"]
      pass_criteria:
        - "selfcheck.json.ok == true 且观测动作发生性 ≥1 类为 true"
        - "result.json.verdict ∈ {PASS, FAIL, BLOCKED, UNDECIDABLE}"
        - "red_first.json：RED 条数 >= 1（error_type==AssertionError）且 GREEN 条数 >= 1 且全 ok"
    P3:
      steps:
        - "证据目录 run-scoped 唯一（<evidence_root>/<stamp>_<pid>__<point>/），无跨 run 覆盖"
        - "写代码级墙实际值 step/case/whole/stall/actual_elapsed/overrun/approved_exception"
        - "精确清理：按本实例 PID / 端口 owner；不按名、不树杀他路、不碰共享核/桥"
      evidence: ["time_wall.json", "orphans.json", "resources.json", "phases.jsonl", "result.json"]
      pass_criteria:
        - "time_wall.json：step_s<=30 且 case_s<=120 且 whole_s<=300 且 stall_s==30"
        - "orphans.json.orphans == []"
    evidence:
      preflight.json: {phase: "P0", purpose: "前置门机判"}
      selfcheck.json: {phase: "P2", purpose: "器械自检"}
      result.json: {phase: "P2", purpose: "四值 verdict/checks"}
      phases.jsonl: {phase: "P3", purpose: "P0–P3 账本"}
      time_wall.json: {phase: "P3", purpose: "代码级墙"}
      red_first.json: {phase: "P2", purpose: "红先证两跑"}
      progress.txt: {phase: "P1", purpose: "心跳"}
      stdout.log: {phase: "P1", purpose: "stdout"}
      stderr.log: {phase: "P1", purpose: "stderr"}
      orphans.json: {phase: "P3", purpose: "孤儿清单"}
      resources.json: {phase: "P3", purpose: "RSS/avail"}
```
```

> **注意**：顶层 `evidence` 必须**覆盖** `phases.*.evidence[]` 全部文件名（含 `progress.txt`/`stdout.log`/`stderr.log`/`orphans.json`/`resources.json`）——否则结构闸门判 `manifest_invalid:evidence_undefined`。

---

## 四、probe stub 骨架模板（36 份共用形态，Python）

> **只建骨架，不宣称可跑**。stub 必须：① 有 `def main()` + 写盘位（六个 canonical evidence 的 `write_*` 占位）；② 有 `PROBE_ID`/`EVIDENCE_ROOT`/`RED_FIRST` 常量；③ 不 import 产品码、不触网、不起子进程；④ 标 `SKELETON_NOT_RUNNABLE`。

```python
"""SKELETON NOT RUNNABLE — F702 点 <POINT> 的 MDLT 探针骨架（authoring）。

本文件仅声明端到端链、逐环判据占位与证据写盘位；不实现真实驱动，不宣称可跑。
正式执行一律经 tests/_harness/test_entry_adapter.py（参数见 f702/README.md）。
"""

PROBE_ID = "<POINT>"
EVIDENCE_ROOT = "evidence/f702/<group>/<point>"   # 例 f702/a/a1
CANONICAL_EVIDENCE = ["preflight.json", "selfcheck.json", "result.json",
                      "phases.jsonl", "time_wall.json", "red_first.json"]

# —— 端到端链（逐环；run 期各环写 checks 键） ——
CHAIN = [
    "<环0：P0 前置/身份>",
    "<环1：注入提示词>",
    "<环2：agent→tool/事件>",
    "<环3：终点观测（DOM/store/DB）>",
]

# —— 逐环判据（占位；run 期由执行者钉消费方 schema，禁手写漂移签名） ——
def check_p0_preflight(ctx):    raise NotImplementedError("SKELETON")
def check_p1_drive(ctx):        raise NotImplementedError("SKELETON")
def check_p2_judge(ctx):        raise NotImplementedError("SKELETON")
def check_red_first(ctx):       raise NotImplementedError("SKELETON")  # RED 期望 AssertionError + GREEN

# —— 证据写盘位（run 期实现；文件名 == manifest.evidence） ——
def write_evidence_dir(stamp, pid):  # -> <EVIDENCE_ROOT>/<stamp>_<pid>__<PROBE_ID>/
    raise NotImplementedError("SKELETON")
def write_json(path, obj):           raise NotImplementedError("SKELETON")
def append_phase(phase, t0, t1, note): raise NotImplementedError("SKELETON")

def main(argv=None):
    """SKELETON：仅打印自身身份与接线提示，不执行任何驱动。"""
    print("SKELETON", PROBE_ID, "NOT_RUNNABLE")
    return 0  # 非产品结论；真实 verdict 由 run 期脚本产出

if __name__ == "__main__":
    raise SystemExit(main())
```

---

## 五、F40 适配器接线（**真实参数，禁臆造**）

> 已核对 `tests/_harness/test_entry_adapter.py` argparse 实参（2026-11-24 只读）：
> 存在：`--script`(可重复，每=一 case) / `--script-arg`(可重复，绑定**最后一个** `--script`) / `--cwd` / `--case-id` / `--evidence-dir` / `--json-out` / `--case-timeout-s`(默认120) / `--whole-timeout-s`(默认300) / `--step-timeout-s`(默认30) / `--stall-s`(默认30) / `--approved-overrun` / `--human-approved` / `--approval-ref` / `--parallel` / `--max-concurrency` / `--rss-limit-mb`(默认1024) / `--avail-floor-mb`(默认6144) / `--mdlt-gate {off,warn,hard}`(默认off) / `--manifest PATH` / `--allow-existing-evidence-dir`。
> **不存在 `--out`**——汇总走 `--json-out`，证据根走 `--evidence-dir`。

**直连模板（推荐，本骨架形态）**：

```powershell
python tests/_harness/test_entry_adapter.py `
  --script tests/_harness/f702/probes/<point>.py `
  --evidence-dir evidence/f702/<group>/<point>/<UTCstamp>_<pid>__<point> `
  --json-out evidence/f702/<group>/<point>/<UTCstamp>_<pid>__<point>/summary.json `
  --case-timeout-s 120 --whole-timeout-s 300 --stall-s 30 `
  --mdlt-gate off
```

- **`--mdlt-gate off`（authoring 期唯一可用）**：骨架未登记 recipes.yaml。若改 `warn|hard` + `--manifest <f702>/manifests/<point>.md`，适配器会因 `recipe_unknown:<recipe_id>` 判 `BLOCKED`——**这是 run 期前置（G-B lead 登记 recipes.yaml），不是产品红**。
- **run 期晋升**（下游任务，非本波）：G-B lead 在 `recipes.yaml` 登记 `f702_<point>` v1.0.0 → manifest version 对齐 → `--mdlt-gate hard` 方可放行结构闸门。
- **`<entry> --recipe` 形态（mdlt_runner 包装器，run 期）**：
  ```powershell
  python .opencode/skills/mdlt-machinery/scripts/mdlt_runner.py --recipe f702_<point> --script tests/_harness/f702/probes/<point>.py
  ```
  `mdlt_runner.py` 缺省 `--mdlt-gate hard` 并自动解析 `--manifest references/manifests/<recipe_id>.md`——**须 recipe 已登记后**方可用；authoring 期不适用。
- **超墙**：`>120s 单案` 须 `--approved-overrun --approval-ref`；`>300s 整轮` 须 `--human-approved`；`>5min 单轮` 另需人类跑前授权。

---

## 六、fixtures 约定（1-02 叶负责，置于 `_harness/f702/fixtures/`）

- `prompt_sets/`：按点分组的提示词集（`<point>.prompts.jsonl`，每行 `{prompt, needle, expect_ring}`）；**行为链必须提示词注入**。
- `assertion_templates/`：逐环断言模板（`<point>.assertions.json`，`{ring, expr, expect}`）；run 期钉消费方 schema。
- `sample_builders/`：样本构造器说明（F1 21 样本 / F4 n=31 BC1–BC6 等）；**只建骨架与说明，不生成本波样本数据**。
- 全部 fixtures **不得含密钥、不得触网、不得写产品路径**。

---

## 七、红队用例 schema（1-03 叶负责，置于 `evidence/f702/red/`）

**每条用例字段（冻结）**：

```yaml
- case_id: "RED-<point>-<nn>"          # 全局唯一
  point: "<A1..F5>"                    # 归属 36 点之一
  title: "<一句话>"
  inject_prompt: "<注入提示词原文/引用 prompt_set 行>"
  expected_chain: ["<环0>","<环1>","..."]   # 端到端逐环期望
  ring_criteria:                       # 逐环判据（可机判）
    - {ring: "<环>", expr: "<断言表达式>", expect: "<期望值>"}
  red_first:                           # 反事实 RED 断言（能红）
    red: {setup: "<反事实场景>", expr: "<断言>", expect: "AssertionError"}
    green: {expr: "<正向断言>", expect: "pass"}
  gate: "static | live"                # 门前可跑（static）或需装置窗（live）
  evidence_root: "<同名 evidence_root>"
```

**纪律**：① 条数 **20–40**；② 每点覆盖按 §八 分布；③ **每条必须有能红的反事实 RED 断言**（RED 期望 `AssertionError` + GREEN 通过）；④ `gate=live` 的用例本波**只 authoring 不跑**；⑤ 不得把静态断言冒充 live。

---

## 八、红队覆盖分布下限（1-03 叶须给分布表并核）

- **纵向**：36 点中至少覆盖 **≥12 个点**（优先 live 关键链 A/B/C/D 与 F1/F2）。
- **横向**：三类反模式各 ≥4 条：① 假闭合/自证（agent 声称完成但证据缺）；② fail-open/绕过（deny 未落账、文件被写、approval 被跳）；③ 静默错误（断流/丢文本/无 error 帧/child 孤儿）。
- **条数窗口**：合计 20–40；给「按点 / 按反模式 / 按 static-live」三张分布表。

---

## 九、三值 / 纪律（两叶共用）

- **三值**：`已闭合 / 未闭合 / 当前不可判定`；**四值 verdict**（run 期）：`PASS/FAIL/BLOCKED/UNDECIDABLE`，**两者不得混用**；`BLOCKED` **不得写 PASS**。
- **本波全部点 = `未闭合`**；骨架交付**不宣称 1-02/1-03 闭合**、**不宣称可跑**。
- **禁 live 执行**；**禁无界循环**；**不重启共享核/桥**；**不改产品码**；**不写 current-note.md**。

---

## 十、变更区（append-only）

- v0（2026-11-24）：中层冻结首版（36 点 roster + canonical 证据集 + manifest/probe 模板 + F40 真实参数接线 + fixtures/红队 schema + 分布下限 + 纪律）。

---

## 十一、v1 追加契约（2026-11-25 · 门后骨架补成可用 · append-only）

> 门已 OPEN（人类 2026-11-25 签收）。本轮把骨架补成可用，**仍全 static、不跑 live、不起实例**。

### 11.1 fixtures 逐点铺满 schema（冻结）

- `prompt_sets/<point>.prompts.jsonl`：**每行一个 JSON**，字段 `{id, mode, prompt, needle, expect_ring}`。
  - `mode ∈ {"inject","static"}`；live 点用 `inject`；static 点（E1/C4a/D4/F5）用 `static`（`prompt` 写静态核对描述，`needle` 可为空串）。
  - **禁注释行**（JSONL 必须纯 JSON 行，供机器直读）；模板注释只在 `_template.*`。
- `assertion_templates/<point>.assertions.json`：`{"point","probe_class","assertions":[{"ring","expr","expect"}]}`；每条断言含 RED 反事实（`expect` 可为正/负）。
- `sample_builders/`：F1（n=21）/F4（n=31, BC1–BC6）构造器说明；**只说明不生成本波样本**。
- **引用接线**：fixture 路径以 markdown 注释块写在对应 `manifests/<point>.md` 的 **yaml 围栏之外**（例 `> fixtures: prompt_sets/<point>.prompts.jsonl · assertion_templates/<point>.assertions.json`）——**不得改动 yaml 内 manifest 结构**（保结构闸门原样绿）。
- 优先级：**门后首批** `{E1,A1,A2,A3,D5,B1,C4a,C4b,D1,D2,D3}` 先铺；36 点全覆盖。

### 11.2 队列转探针（1-04 → 骨架）命名约定（冻结）

- 队列条目 `Q-NN`（来自 `evidence/f702/findings/queue.json`）转探针：`probes/q<nn>.py` + `manifests/q<nn>.md`，`recipe_id=f702_q<nn>`、`version=0.0.0`。
- 选择判据：`pre_gate=="yes"` **且** 可纯静态/离线执行（不起实例、不触网、只读检索/复算）**且** 低风险；**≤8 条**。
- 记录：`evidence/f702/findings/queue_to_probe.md`（转/未转 + 原因）；`probes/INDEX.md` / `manifests/INDEX.md` **append** 一节「queue-derived（1-04）」，**不改原 36 行**。**队列本体 queue.json 不动**（其余保持队列态）。

### 11.3 红队扩容规则（1-03 · append-only）

- 在 `cases.jsonl` **append** 新用例（**不删/不改旧 34 条**），补齐未覆盖 16 点各 ≥1 条（F3,B1,D2,C2,D3,E2,A4,C1,D4,B8,B7,D8,C5,D7,F5,F4），**总数 40–50**。
- 每条仍须 `red_first.red.expect=="AssertionError"` ∧ `green.expect=="pass"`；`case_id` 全局唯一（新块建议 `RED-<point>-1x` 避开旧号）。
- `DISTRIBUTION.md` / `cases.md` / `README.md` 同步 append 或按数更新（旧结论不覆写，追加「v1 扩容」小节）。

### 11.4 写面（本轮三叶，互斥）

| 叶 | 任务 | 写面 |
|---|---|---|
| F1 | 1-02 fixtures 铺满 | `_harness/f702/fixtures/**` + 36 份 `manifests/<point>.md` 的**注释块 append**（touch 不到 INDEX） |
| R1 | 1-03 红队扩容 | `evidence/f702/red/**` |
| Q1 | 1-04 队列转探针 | `_harness/f702/probes/q*.py` + `_harness/f702/manifests/q*.md` + 两 INDEX 的 append 节 + `findings/queue_to_probe.md` |

- **F1 与 Q1 不同写 INDEX**：F1 不写 INDEX；Q1 只 append INDEX 队列节；R1 不碰这两个目录。
- 全部：不改 `test_entry_adapter.py` 本体、不改产品码、不跑 live、不写 current-note、不宣称闭合。
