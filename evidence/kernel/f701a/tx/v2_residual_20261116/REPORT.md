# V2 落盘残留修正报告（public/schema/terminal）

- **执行者**：Geass（唯一授权写 `public/` 的治理 subagent）
- **授权**：人类 W9 明确指令（2026-11-16，限定项清单）
- **执行时间**：2026-11-16 18:43 +08:00
- **性质**：doc-only 校正 + 非契约缓存清理；**schema 语义零变更**

---

## (1) 工程过程（按序完成）

1. 加载 `G0-zero-mask-meta-discipline-ritual`（Zero/lelouch）+ `G1-geass-contract-forge`（Geass 受理前置）。
2. 只读核对：`public/schema/terminal/` 目录清单、族内 `CHANGELOG.md`、`V2_LANDING_PACKAGE/MANIFEST.json`、`verify_package.py`、`VALIDATION_COMMANDS.md`。
3. 改前取证：CHANGELOG `sha256=6bd732872f72752803db7406f2dfda1fbf27b283768c752c2ac6b1caf33f757f` / `size=3232`（与 MANIFEST 记录逐字一致）；`__pycache__` 内 1 个文件（`validate_contract.cpython-313.pyc`，`size=16545`，`sha256=c59c787c…34d5`）。
4. 修正 1：`CHANGELOG.md` 头部 `:1` / `:3` 改为已落盘事实；原首发条目逐字保留（append-only）；文末追加「2026-11-16 后置校正（doc-only）」条目。
5. 修正 2：删除 `__pycache__/validate_contract.cpython-313.pyc` 并移除清空后的空目录。
6. 改后取证 + 校验（见 (3)）。
7. 落盘留痕：`PRE_POST.json`、`REPORT.md`、`V2_LANDING_PACKAGE/POST_LANDING_CORRECTION.json`。

**未执行**：未跑 live、未触碰共享核/桥、未 spawn dev、未改任何 schema / error_codes / `validate_contract.py` / `U0_kernel_adapter.pyi` / 根 `CHANGELOG.md`。

---

## (2) 交接状态：**已闭合**（本任务范围内）

- 两项修正均已完成并复核；无遗留 public 写入待办。
- 唯一非绿项为**预期 doc-only 偏差**（`verify_package --landed` 的 CHANGELOG 哈希行），已在 `POST_LANDING_CORRECTION.json` 登记解释与判绿口径。
- 未闭合项：无（不含下游消费方对「12/12」口径的引用更新——不在 Geass 域）。

---

## (3) 最终结果

### 3.1 CHANGELOG 改前 / 改后

| | sha256 | size |
|---|---|---|
| 改前 | `6bd732872f72752803db7406f2dfda1fbf27b283768c752c2ac6b1caf33f757f` | 3232 |
| 改后 | `3909a2965d8571f6f10451ed64c24c08e215ff9395b7dd21df2851ae288fc635` | 4516 |

改动内容（doc-only）：`:1` 状态标记 →「1.0.0，已落盘」；`:3` 落位说明 → 已落盘事实（S0601 item 10，2026-11-16；回滚见 `MANIFEST.json` `rollback` 段）；文末追加 doc-only 校正条目。历史条目（1.0.0 首发表 / 语义要点 / 测试证据 / 回滚段）逐字保留。

### 3.2 删除清单

| 路径 | size | sha256 |
|---|---|---|
| `public/schema/terminal/__pycache__/validate_contract.cpython-313.pyc` | 16545 | `c59c787c68ac606b952c01d61edb5a41f069b61155311848d886b9880b6534d5` |
| `public/schema/terminal/__pycache__/`（清空后删除空目录） | — | — |

校验后复查：`__pycache__` **未重新生成**（`Test-Path` = `False`）。

### 3.3 `verify_package.py --landed`（如实报告）

```
{"mode": "landed", "total": 12, "failed": 1, "verdict": "FAIL"}
FAIL landed:public/schema/terminal/CHANGELOG.md
```

- **11/12 通过**：9 个契约文件哈希（7 schema + `terminal_error_codes.json` + `validate_contract.py`）+ `landed:pyi_version`（`# @version 2.1.0`）+ `landed:root_changelog`（含 `2026-11-16` / `schema/terminal/`）。
- **1 项 FAIL = 预期 doc-only 偏差**：该行判据为「目标文件 sha256 == MANIFEST 记录值」，doc-only 校正必然改变哈希。
- **不凑绿**：未改 schema、未改 `MANIFEST.json` 历史条目、未回滚 CHANGELOG。判绿口径 = 「11 行哈希/断言通过 + CHANGELOG 行为登记的 doc-only 偏差」，明细见 `V2_LANDING_PACKAGE/POST_LANDING_CORRECTION.json` 的 `landed_verify_interpretation`。
- 原始输出：`landed_verify_after.json`（未覆盖历史 `landed_verify.json`）。

### 3.4 `validate_contract.py`（只读校验，确认 schema 语义不变）

| 用例 | 期望 | 实测 | rc |
|---|---|---|---|
| 扁平布局合法例 `examples/terminal_event_null_causation.json` | `ok=true` | `ok=true, errors=[]` | 0 |
| 空串反例 `fixtures/invalid/event_empty_causation.json` | `ok=false` | `ok=false, errors=["causation_id: '' should be non-empty"]` | 1 |
| 显式 `--schema-dir public/schema/terminal` | `ok=true` | `ok=true, errors=[]` | 0 |
| `Draft7Validator.check_schema` 全 7 schema | 7/7 | `meta ok: 7/7` | 0 |

结论：契约语义、错误语义与错误文本均与落盘时一致（本次未改任何被校验文件）。

### 3.5 回滚路径

- **CHANGELOG**：回拷改前字节 → `sha256 6bd732872f72752803db7406f2dfda1fbf27b283768c752c2ac6b1caf33f757f` / `size 3232`。改前字节在包内完好保留：`test_reports/f701a/tx/V2_LANDING_PACKAGE/terminal/CHANGELOG.md`（未改动，可直接覆盖）。
- **pycache**：可弃，无需恢复（字节码缓存）。
- 回滚不影响 `MANIFEST.json` 及其 `rollback` 段；`--landed` 将因回滚恢复为 12/12。

### 3.6 写入边界自检

**是否只改了上述 public 项：是。**

`public/` 下仅 2 处变更：`CHANGELOG.md`（doc-only）与 `__pycache__/`（缓存删除）。其余 `public/**` 文件（7 schema、`terminal_error_codes.json`、`validate_contract.py`、`U0_kernel_adapter.pyi`、根 `CHANGELOG.md`）字节未变——已由 `--landed` 的 11 行哈希/断言间接证明。

### 3.7 决策依据与排除的替代方案（软回滚可追溯）

- **为什么改**：落盘后头部仍声称「草案，未落盘」「public/ 零写入」，会把已冻结契约误导为未落盘草案；pycache 属非契约字节码缓存，污染契约目录面。
- **否决方案**：① 改 `MANIFEST.json` 哈希凑 12/12（篡改历史物证）；② 回滚 CHANGELOG 至原字节（保留已知错误陈述）；③ 推族版本 1.0.0→1.0.1（无语义变化，按 rules-3 §六 仅需记录）；④ 保留 pycache（持续噪声）。
