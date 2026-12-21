# F35 生成脚本重构 —— 证据（scripts_split）

叶任务：把 `scripts/gen_soundscape.py` 拆为「逐音脚本 + 共享核心库」，音频逐字节不变。
本目录只放证据，不宣称 F35 闭合。

## 环境

```
python  = D:\miniconda3\python.exe (3.13.5)
numpy   = 2.3.1
scipy   = 1.16.0
PYTHONPATH = C:\Users\jopsa\AppData\Local\Temp\opencode\pytheory_inspect\site   # pytheory 0.57.13 (--no-deps)
```

## 重构前基线（旧单脚本，2 跑）

```
$env:PYTHONPATH=...
python modules/模块15_音景资产/scripts/gen_soundscape.py --out <tmp>\run1
python modules/模块15_音景资产/scripts/gen_soundscape.py --out <tmp>\run2
# run1/run2 均 20/20 SHA 命中现 manifest，且 manifest 与现 manifest 完全相等（基线可复现）
```

## 重构后验证

全量装配驱动：

```
python modules/模块15_音景资产/scripts/gen_soundscape.py --out <tmp>\full1
# 结果：manifest identical=True；SHA 20/20
```

逐音独立（抽检 / 全量见 verify）：

```
python modules/模块15_音景资产/scripts/sounds/gen_madoka_engage.py --out <tmp>\single_madoka
# sha256 = C333068956D7281FEB88F9CAF6A63E0CB10D3D64FA14B4E3DB4867B0B1111092（= manifest）
```

一键复现校验（全量 + 逐音独立）：

```
python modules/模块15_音景资产/scripts/verify_repro.py
# 退出码 0；见 verify_repro.log：VERDICT: PASS (20/20 full + 20/20 independent)
```

## 证据文件

- `verify_repro.log`：`verify_repro.py` 完整输出（FULL 20/20 + INDEP 20/20 + manifest identical + VERDICT PASS）。
- `full_sha_report.json`：全量 20 音 expected/actual SHA + 逐音独立 20 音 expected/actual SHA + `manifest_identical`。
- `full_manifest.json`：重构后全量重跑产出的 manifest（与模块根 manifest 相等）。
- `manifest_diff.txt`：参考 manifest 与 `full_manifest.json` 的 diff（应为空）。
- `assets_unchanged.txt`：磁盘 20 个 WAV 与重构前基线逐字节比对（20/20 不变）。

## 结论

- 全量生成 SHA：20/20 一致。
- 逐音独立生成 SHA：20/20 一致。
- manifest：结构/数值/排序与现 manifest 完全相等（可 diff）。
- 未改 `assets/audio/*.wav`、未改 manifest 证据值。
