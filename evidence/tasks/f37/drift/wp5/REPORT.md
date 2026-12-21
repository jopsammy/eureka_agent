# f37 漂移修复 · WP5 叶报告（捕获 → 拼接 → 注入 + E9 空转修复）

> 范围：仅本 WP。`[V]-1` 已批。**只写** `modules/模块0_核适配层/{u0_hsg_signal.py,u0_http_bridge.py}` 与
> `test_reports/f37/drift/wp5/**`；未写 `public/**`、`.eureka/**`、`.anchors/**`、cherry、`.trae/**`、
> `modules/模块13|模块2/**`；未改 fold / notary / 账本；未跑 dev / live。

---

## 一、实现摘要

### 1.1 `modules/模块0_核适配层/u0_hsg_signal.py`（新增段 L276–L722，`prepare_prompt` 扩展 L742）

| 符号 | 作用 |
|---|---|
| `HEADER_SEGMENT_MAX_LINES=20` / `CARD_SEGMENT_MAX_LINES=62` / `INJECTION_MAX_LINES=82` | 预算三常数（20 + 62 = 82，代码内 `A-D7-03_budget_invariant` 断言） |
| `HEADER_DOC_LIMIT=3` | 至多展开 3 个 header 文档 |
| `_load_header_modules()` | 惰性载入模块13 `extractors.header_declared` / `extractors.scope_hint` / `core.retired_carriers`（只读） |
| `session_scope()` | 会话 scope 绑定：`configure(header_scope=)` 钉值 > `EUREKA_HSG_SCOPE`；空 → 候选集为空（不注入） |
| `registry_scope_prefixes()` | 只从 `core/scopes.yaml` 取 `allowed_path_prefixes`（不写死枚举、不读正式清单） |
| `enumerate_scope_documents()` | 按 scope 前缀有界枚举 `.md`（`os.walk` 深度/数量上限、跳隐藏目录与 `__pycache__`） |
| `capture_declared_docs()` | **数据源 = 文件**：`extract_declared(path)` → `DeclaredDoc`；剔除 `RETIRED_CARRIERS`、`archive_exempt`（默认关）；带 `stats`（scanned / retired_skipped / archive_skipped / header_docs / claims …） |
| `header_records()` | 每 claim 一行：`scope \| claim id \| asserted_status \| authority \| body_hash[0:12] \| path`；去重键 `(path, body_hash, generation)`；**不产出 meaning/action** |
| `build_header_segment()` / `format_header_context()` | 预算内拼接；超预算写 `还有 K 个声明未展开`（不静默截断） |
| `header_context()` | 拼接 + **会话内首次见到时注入**的去重；`off` 直接空段（注入级回退）；`record=False` 供只读观测 |
| `header_log_entries()` / `header_state()` | 证据面（注入台账 + 去重键计数） |
| `prepare_prompt()` | 段序 **声明头段 → 卡片段 → 用户原文**；`header_budget = min(20, 82 - card_lines)` |

`_format_injection()` **未改动**（卡片段逐字节不变，见 `A-D8-02`）。

### 1.2 `modules/模块0_核适配层/u0_http_bridge.py`（仅最小接线，2 处）

| 位置 | 改动 |
|---|---|
| `_ROUTES`（L3100–3101，尾部 append） | 新增 `GET /api/hsg/header/context` |
| `_handle_hsg_header_context`（L4425） | 只读观测：`header_context(session_id, scope, record=False)`，不消耗去重键集、不改写 prompt |

prompt 调用点（L3410 `_hsg_signal.prepare_prompt(session_id, text)`）语义不变——空转修复发生在被调方，
而非新增旁路（`bridge_prompt_callsite` 断言钉死该调用点仍在）。

---

## 二、判据结果（通道 A，经 F40 适配器）

适配器实跑：`test_reports/f37/drift/wp5/adapter_final/summary.json`
`run_id=20261111T130440Z_34516`，`counts={"PASS":2,"FAIL":0,"BLOCKED":0,"UNDECIDABLE":0,"STALL":0,"TIMEOUT":0}`，
`exit_code=0`，`wall_actual_total=4.702s`。

| 判据 | 结果 | 证据文件 | 关键断言（共 62 项全绿） |
|---|---|---|---|
| **A-D7** 注入契约 | PASS | `inject_contract.json` / `candidate_source.json` | 5 字段 + hash12 长度；9 claim 全见；去重（同 session 二次空、新 session 再注入、键 = 3 文档级）；预算（≤20 / 4 文档仅展 3 / `还有 3 个声明未展开`；25 claim → 恰 20 行 + `还有 8 个声明未展开`；`max_lines=5` → 5 行 remainder=7）；段序 `header < card < user`；豁免（retired=0、archive 默认=0、`EUREKA_HSG_INJECT_ARCHIVE=1` 切换生效、`.eureka/` 前缀不出现在 `f37/homura-s-gun` 候选中） |
| **A-D8** 不重算 | PASS | `no_rereg.json` | header 段无 `meaning:` / `action:`；卡片段与冻结的旧格式化函数**逐字节相等**（≤62 行）；fold root 前后一致且 `fold_constellation` 调用增量 = 0 |
| **A-D11** off 回退 | PASS | `rollback_off.json` | `policy=off` → 段空、`docs=0`、零捕获；有卡时输出 == 冻结卡片段 + 原文（`diff=0`）；无卡时 prompt 原文返回 |
| E9 空转修复 | PASS | `e9_idle_fix.json` | `leaf_provider` 未接线（`() `）下仍注入；旧形（OK 卡不可注入）保持；`scanned=4 / header_docs=4`（文件实读） |
| 器械自检 | PASS | `selfcheck.json` | `extract_declared` 调用 52 次、`policy` 11 次、`fold` 2 次（探针自身）、fixture 文件非空、路由注册 + handler 属性 + 调用点；handler **实执行**返回 claims=9 / policy∈{warn,enforce} / 段非空，且只读不消耗去重键 |

### 红先证（6/6 确认，见 `red_first_result.json`）

| # | 反事实断言 | 结果 |
|---|---|---|
| R1 | 4 个 header 文档全部展开 | `RED_CONFIRMED`（实际只展 3） |
| R2 | 段序 `card < header` | `RED_CONFIRMED`（实际 header 在前） |
| R3 | claim 行 5 列（缺 authority） | `RED_CONFIRMED`（实际 6 列） |
| R4 | 同 session 第二轮再注入同一键 | `RED_CONFIRMED`（实际第二轮空） |
| R5 | `EUREKA_HSG_HEADER=off` 仍出现声明头横幅 | `RED_CONFIRMED`（实际不出现） |
| R6 | 25 claim 文档超 20 行 | `RED_CONFIRMED`（实际恰 20 行 + remainder） |

回归：`modules/模块0_核适配层/test_u0_hsg_signal.py` → **12 passed**（`python -m pytest`，3.54s）。

---

## 三、E9 空转修复证据链

1. **旧空转机理**：注入判据只看 `push_boundary(leaves=...)`；`leaf_provider` 生产从未接线 → `leaves=()` →
   `fold_constellation(())` → nominal OK 卡 → `_injectable()` 为假 → 永不注入（spec §4.2）。
2. **新数据源**：`capture_declared_docs()` 从**文件**读 `DeclaredDoc`（`extract_declared`），与 `leaf_provider` 解耦。
3. **可执行证据**：`E9-idle-fix` 在 `leaf_provider == ()` 下 `prepare_prompt` 产出非空声明头段；
   计数 `extract_declared=52 / policy=11`（观测动作确实发生）。
4. **只读端点**：`GET /api/hsg/header/context` 实执行 handler 返回 `claims=9 / segment 非空`，且 key 计数不变（只读）。

---

## 四、未闭合项（诚实登记）

1. **通道 B（MDLT）本叶未跑** —— 按派发约定由 WP7 另派（dev 实例 + offset + 前置门）。
2. **会话 spec 侧 scope 绑定未实现**：module0 无会话 spec 存储，当前仅支持 `EUREKA_HSG_SCOPE` /
   `configure(header_scope=)`；spec §4.1 "会话 spec 中 `scope`" 的第二来源待 WP6/WP7 接线。
3. **生产语料尚无 `anchor-header` 文档**（迁移未执行），故以真实 registry 跑 `f37/homura-s-gun` 时候选集非空但
   header 文档数为 0 → 声明头段为空（迁移落地后自然生效）。本叶的注入正确性以 fixture 文档 + 迁移目标形态证明，
   未以"今天的生产语料"伪造绿。
4. **桥端点仅做路由/处理器/实执行验证**，未起真实 HTTP 桥（B 通道职责）。
5. **`off` 承诺边界**：`off` 只回退**注入行为**（声明头段），不回退校验器（AH-* 由其自身 policy 决定）。

---

## 五、复算命令

```powershell
python modules\模块0_核适配层\test_u0_hsg_signal.py            # 或 -m pytest（12 passed）
python test_reports\f37\drift\wp5\build_fixtures.py
python test_reports\_harness\test_entry_adapter.py `
  --script test_reports\f37\drift\wp5\wp5_probe.py `
  --script test_reports\f37\drift\wp5\wp5_red_first.py `
  --evidence-dir test_reports\f37\drift\wp5\adapter_final `
  --case-timeout-s 120 --whole-timeout-s 120
```

预期：适配器 `exit_code=0`，`counts.PASS=2`；`wp5_result.json.overall=PASS`（62/62）；
`red_first_result.json.overall=PASS`（6/6 `RED_CONFIRMED`）。
