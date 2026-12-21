# WP5 复算命令（唯一入口：F40 适配器）

> 工作目录 = `D:\eureka_agent`。所有命令单次 ≤120s，无 dev/live，无网络。

## 1. 重建 fixture（幂等）

```powershell
python "test_reports\f37\drift\wp5\build_fixtures.py"
```

产出：`fixtures/{registry.yaml,scope_a/doc_a..d.md,big/doc_big.md,legacy/legacy_doc.md}` + `fixtures_manifest.json`。

## 2. 通道 A（正式执行，经 F40 适配器）

```powershell
python "test_reports\_harness\test_entry_adapter.py" `
  --script "test_reports\f37\drift\wp5\wp5_probe.py" `
  --script "test_reports\f37\drift\wp5\wp5_red_first.py" `
  --evidence-dir "test_reports\f37\drift\wp5\adapter_final" `
  --case-timeout-s 120 --whole-timeout-s 120
```

判定：`summary.json.exit_code=0` 且 `counts={"PASS":2,...}`。

## 3. 判据独立复算（不经适配器，仅供本地复核；不作为闭合证据，P1-12 口径）

```powershell
python "test_reports\f37\drift\wp5\wp5_probe.py"      # exit 0；写 wp5_result.json 等
python "test_reports\f37\drift\wp5\wp5_red_first.py"  # exit 0；写 red_first_result.json
```

> 上述直跑只用于开发期自查；闭合证据、委派证据与审查证据一律取 §2 的适配器目录
> （`adapter_final/{01_wp5_probe.py,02_wp5_red_first.py}/`：`result.json` / `time_wall.json` /
> `preflight.json` / `cmd.json` / `stdout.log` / `stderr.log` / `progress.txt` / `resources.json` / `orphans.json`）。

## 4. 回归（模块0 既有 HSG 测试）

```powershell
python -m pytest "modules\模块0_核适配层\test_u0_hsg_signal.py" -q
```

预期：`12 passed`。

## 5. 证据位置

| 文件 | 内容 |
|---|---|
| `inject_contract.json` | A-D7-01/02/03/05 |
| `candidate_source.json` | A-D7-04 枚举源与豁免 |
| `no_rereg.json` | A-D8-01/02/03（含 fold root） |
| `rollback_off.json` | A-D11a（off，diff=0） |
| `e9_idle_fix.json` | E9 空转修复 |
| `selfcheck.json` | 器械自检（计数 + 桥端点实执行） |
| `red_first_result.json` | R1–R6 红先证 |
| `wp5_result.json` | 汇总（overall / cases / checks） |
| `adapter_final/**` | F40 证据契约九件套 |
