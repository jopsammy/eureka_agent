# figures/

本目录由 `analysis/analyze.py` 在真实数据就绪后生成：

- `forest_family.png` —— 按 family 分层的 `call_hard_fail` 风险差（B−A）森林图（探索性，bootstrap 95% CI）。

运行：

```bash
python analyze.py --raw ../runs/main/raw.jsonl --blind-map ../runs/main/blind_map.json --out-dir .
```

若 matplotlib 不可用，`report_tables.md` 的 §5 family 表即为等价表格替代；脚本不会因此中断。

## 当前

真实数据（P3 主跑）尚未产出，故此处暂无真实森林图。为证明绘图链路可用，
附一张**合成数据 demo**：`forest_family_SYNTHETIC_DEMO.png`（来自 `_selftest_fixture/eff15/`，
**非真实实验结论**，仅用于验证绘图管线）。
