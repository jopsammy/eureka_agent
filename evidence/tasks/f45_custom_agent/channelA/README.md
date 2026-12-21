# channelA · 通道 A（过饱和机械化测试）证据落点

> 归属：P1–P13 的通道 A 单测 / HTTP 契约 / 红先证两跑证据。
> P14 只建目录与约定，**不写具体测试**（各实现点自建；本叶不覆盖产品代码）。

## 落点约定

- 每次 run 一个唯一子目录：`channelA/run-<UTC>_<pid>/`。
- 每点为子目录：`channelA/run-<UTC>_<pid>/<point>/`（如 `p1/`、`p2/`、`p14/`）。
- 唯一入口：`test_reports/_harness/test_entry_adapter.py`（`--mdlt-gate off` 用于通道 A）。
- 红先证两跑：`red_first.json`（RED=期望 `AssertionError`；GREEN=通过）。

## 判据

- 见 `spec.md §三`（FC1–FC15）与 `checklist.md §一`（判据 → 证据映射）。
- 适配器只执行墙/资源/证据，不是 oracle；脚本自判四值。

## GUI renderer-browser 拆分（B7a）

- 整包无法进 120s 单案墙 ⇒ 按测试文件拆：`split_renderer_browser.py` 解析 cherry
  `vitest.config.ts` 的 `renderer-browser` include，每文件一个适配器 case。
- 产物：`gui_split/plan.json` / `plan.jsonl` / `run_gui_channelA.ps1`。
- 单文件执行器：`_drivers/run_vitest_file.py`（Python subprocess 调 node.exe + vitest.mjs，
  内建 watchdog；超时=UNDECIDABLE、rc≠0=FAIL）。不改产品代码。
- 单文件仍 >120s 的登记为 gap（手工 `-t` 再拆），不合并成大批。
