# 验证命令（可直接复制）

> 全部离线；不启动 dev/核/桥。工作目录 = 仓库根 `D:\eureka_agent`。
> F40 唯一入口；`case/whole/step/stall = 120/120/30/30`。

## §1 契约套件（草案字节；F40）

```powershell
python test_reports\_harness\test_entry_adapter.py `
  --script test_reports\f701a\tx\contract\tests\tx1_contract_redgreen.py `
  --script-arg --out --script-arg test_reports\f701a\tx\contract\evidence\TX1-E9-FINAL\TX1-E9-FINAL `
  --case-id TX1-E9-FINAL --evidence-dir test_reports\f701a\tx\contract\evidence\TX1-E9-FINAL `
  --case-timeout-s 120 --whole-timeout-s 120 --step-timeout-s 30 --stall-s 30
```

期望：`status=PASS`；`red_green.json` = **RED 17/17 + GREEN 22/22**；SC-3 明细
`{"schemas":7,"examples":11,"invalid":33,"c1":3,"v2":4,"oracle_pairs":25}`。

## §2 落盘哈希一致性（**Geass 落盘后**）

```powershell
python test_reports\f701a\tx\V2_LANDING_PACKAGE\verify_package.py --landed `
  --out test_reports\f701a\tx\V2_LANDING_PACKAGE\landed_verify.json
```

期望：`{"mode":"landed","total":12,"failed":0,"verdict":"PASS"}`（10 文件哈希 + pyi 版本 + 根 CHANGELOG = **12** 行）。

> **F-1 更正（2026-11-16 修订轮）**：原写 `total=13` 为笔误。`verify_package.py:59-72` 的 `check_landed()` 只产生 `10 + 1(pyi_version) + 1(root_changelog)` 行；实测（落盘前跑 `--landed`）输出 `total=12`（`failed=12` 因目标尚不存在）。**判绿口径 = `total=12, failed=0`**；`total` 期望不得再写 13。脚本未改。

落盘**前**（TX 侧可跑）：`python test_reports\f701a\tx\V2_LANDING_PACKAGE\verify_package.py` → `total=14, failed=0`。

## §3 规范性校验器（**四种**调用方式）

```powershell
# 3.1 扁平布局（落盘后目标形态）
python public\schema\terminal\validate_contract.py --kind event `
  --file test_reports\f701a\tx\contract\examples\terminal_event_null_causation.json
# 期望：ok=true, schema_dir=...\public\schema\terminal, exit 0

# 3.2 空串必须拒
python public\schema\terminal\validate_contract.py --kind event `
  --file test_reports\f701a\tx\contract\fixtures\invalid\event_empty_causation.json
# 期望：ok=false；errors = ["causation_id: '' should be non-empty"]；exit 1

# 3.3 显式 --schema-dir（与布局无关）
python public\schema\terminal\validate_contract.py --kind event `
  --file test_reports\f701a\tx\contract\examples\parent_terminal_event.json `
  --schema-dir public\schema\terminal
# 期望：ok=true, exit 0

# 3.4 环境变量
$env:EUREKA_TERMINAL_SCHEMA_DIR = "public\schema\terminal"
python public\schema\terminal\validate_contract.py --kind event `
  --file test_reports\f701a\tx\contract\examples\parent_terminal_event.json
# 期望：ok=true, exit 0
# ⚠ F-3：该 env 会留在当前 PowerShell 会话，影响后续命令的 schema 解析 —— 必须复原
Remove-Item Env:\EUREKA_TERMINAL_SCHEMA_DIR
# 期望：（无输出）；$env:EUREKA_TERMINAL_SCHEMA_DIR -eq $null → True
```

> 草案子目录布局（`contract/` + `contract/schema/`）已由 `G5_RECHECK.json` 覆盖（自动回落 `./schema`）。

> **F-2 更正（2026-11-16 修订轮）**：3.2 原写「errors 含 `causation_id` 的 `minLength`」——实际消息文本**不含**字面 `minLength`。实测（草案目录 + `--schema-dir`）：
> ```json
> {"ok": false, "errors": ["causation_id: '' should be non-empty"], "schema_dir": "...\\contract\\schema"}
> ```
> `rc=1`。**判据仍为「`ok=false` + errors 含 `causation_id` + rc=1」**，仅期望文本改按实际。

> **F-3 更正（2026-11-16 修订轮）**：本节标题原写「三种」而正文有 4 段（3.1–3.4），已改为「四种」；3.4 的 `EUREKA_TERMINAL_SCHEMA_DIR` 会**留在会话**，故在段末补 `Remove-Item Env:\EUREKA_TERMINAL_SCHEMA_DIR`（实测复原后 `$env:... -eq $null` = `True`）。

## §4 schema meta（落盘后）

```powershell
python -c "import glob,json,jsonschema;[jsonschema.Draft7Validator.check_schema(json.load(open(p,encoding='utf-8'))) for p in glob.glob(r'public/schema/terminal/*.schema.json')];print('meta ok: 7/7')"
```

## §5 pyi 追加断言（落盘后）

```powershell
Select-String -Path public\interface_stub\U0_kernel_adapter.pyi -Pattern '^# @version'
# 期望：# @version 2.1.0（仅一次 → 另用 Measure-Object 断言 Count = 1）
(Select-String -Path public\interface_stub\U0_kernel_adapter.pyi -Pattern '^# @version' | Measure-Object).Count
# 期望：1
(Select-String -Path public\interface_stub\U0_kernel_adapter.pyi -Pattern '^async def (request_termination|fetch_session_state|fetch_terminal|replay_session_events)\(' | Measure-Object).Count
# 期望：4
# 另：与 pre_snapshot 的 2.0.0 文件 diff，应只有新增行 + 头部 @version 一行
```

> **F-9 更正（2026-11-16 修订轮）**：原用裸 `def (…|…)` 计数且无锚定，`Select-String` 是**逐行**匹配——凡在行内任意位置（续行、docstring、注释）出现函数名都会被计入，属**偏松判据**（多计 → 假绿）。已收紧为 `^async def (…|…)\(`：
> - 仅匹配**顶格**声明行，且要求函数名后紧跟 `(`（排除 `def fetch_terminal_impl`、`# async def fetch_terminal(...)` 之类）；
> - 器械自检 + 红先证见 `geass_ready_20261116/verification_rerun_20261116/regex_selftest.py`（构造件 GREEN=4；把一行改成注释的 RED 样本：新判据 3 / 旧判据 4 → 证明**非恒真且旧判据确会多计**）；
> - 落盘前实测（`public/.../U0_kernel_adapter.pyi` 仍为 2.0.0）：`^async def …(` = **0**、旧判据 = **0**、`^# @version` = 1。
>
> **F-10 约束**：`verify_package.py --landed` 的 pyi 判定是子串 `"# @version 2.1.0" in text`（弱判据：旧行残留 + 新行并存时仍会通过）。**故 §5 的 `Count = 1` 必须与本命令联合判定**，二者同时成立才算 pyi 版本断言通过；脚本未改（不在修订轮边界内）。

## §6 G-5 门（本包自有检查器；**仅落盘前有效**）

```powershell
python test_reports\f701a\tx\V2_LANDING_PACKAGE\v2_landing_check.py
# 落盘前期望：{"verdict":"PASS","total":25,"failed":0,"post_landing_skip":false,"mode":"pre_landing"}
# 落盘后：`public untouched` 行自动 skip（post_landing_skip=true / mode=post_landing_skip）；
#         不得把「total=25, failed=0」当作落盘后 G-5 全绿证据。
# 明细：V2_LANDING_PACKAGE/G5_RECHECK.json（落盘前）
# 落盘后差异解释：V2_LANDING_PACKAGE/POST_LANDING_CORRECTION.json
```

> **后置口径（2026-11-16）**：`v2_landing_check.py` 的 `public untouched (no public/schema/terminal)` 是**落盘前不变量**。落盘后该目录存在，脚本会输出 `post_landing_skip=true` 并跳过该行；`--landed` 的 CHANGELOG 哈希行也会因 doc-only 头修正产生 11/12 预期偏差（见 `POST_LANDING_CORRECTION.json`）。**落盘后不得以 G-5 25/25 或 `--landed` 12/12 作为判绿口径。**

## §7 落盘后总校验顺序（建议）

1. §6（G-5 **仅落盘前**；落盘后看 `post_landing_skip=true`，不得当 25/25 全绿）
2. §1（草案套件 PASS；确认未被脚本改动）
3. §2（10 文件哈希 MATCH；pyi/CHANGELOG 断言；CHANGELOG 按 `POST_LANDING_CORRECTION.json` 解释 11/12）
4. §3（校验器四例）
5. §4 / §5
6. 写落盘报告（含 `validate_contract.py` 哈希变化留痕：`95db8a9c…` → `bc074033…`）
