# run1 快照（2026-10-18 16:24:09 轮）· 状态:provenance 说明

> 本目录 = L4 首轮完整执行（run1，16:24:09 → 16:26:41）的**轮次级产物快照**，
> 在首次「器械校正复跑」（run2 尝试）前手工固化，防覆写丢失。

## 来源与真实性标注（逐文件）

| 文件 | 来源 | 备注 |
|---|---|---|
| `l4_golden.txt` | **run1 原样** | g3 主路径原始输出（FAIL: k2c=1 瞬态，见下文归因） |
| `l4_golden_g1.txt` / `l4_golden_g2.txt` | **run1 原样** | g1=PASS / g2=PASS（核侧绿；UI 环待核登记） |
| `cases/g1.json` `g2.json` `g3.json`（+ `*_dom.txt`） | **run1 原样** | 含 verdict / session_id / marker / K2C 数值 / 逐环证据；`g3_dom.txt` 缺席（run1 案尾 DOM 快照静默失败——探针 `except: pass`；g3 的 DOM 证据仍在 `g3.json.dom_post` 内） |
| `red.json` / `green.json` / `redproof.json` / `redproof.md` / `redproof_*.txt` | **run1 原样** | RED 6/6 如期 AssertionError；GREEN C2/C3 器械假红（案间连跑窗口重叠）+ C6 与 k2c 记录值联动 |
| `selfcheck.json` / `selfcheck.md` / `numbers.json` / `run_l4_results.json` | **⚠ 非 run1；为 run2（16:30 资源门中止尝试）覆写版** | 中止尝试在 preflight 资源门失败（avail 6091MB < 硬门 6144MB）后仍写了结账文件 = **器械缺陷**；已在 run_l4.py 修正（中止路径不再写 numbers/selfcheck）。run1 的 selfcheck 结论（3/3 成立）佐证 = 控制台记录 + `cases/g3.json.selfcheck` 字段；run1 的 numbers 数值可自 `l4_golden*.txt`（rc/elapsed）+ `cases/*.json`（verdict）+ `redproof.json` 复算 |

## 归因台账（run1 异常项 → 根因）

1. **g3 verdict FAIL（k2c=1）**: 会话级差集单条 `ses_eb1e33718ffe8thchvHkUO8E9T` = 并发外部支线
   f23_live（temp 工作区 `f23_live/proj_c`，agent `e6ctl`）于 16:24:31.7 创建；核镜像登记
   （`configuration={"kind":"kernel-mirror"}`）于 16:24:51.2 完成（**登记延迟 19.5s**）→ run1 检查时点
   （16:24:43 前后）快照捕获「已创建未登记」窗口。复核重查（16:26:50 起）：**k2c=0**（自愈/追平）。
   实测延迟谱（同批 10 条）：0.1s（近实况）~ 198s（批量追赶期）——镜像登记为批量式、
   并发活动下存在瞬态窗口；逐条已归因。
2. **GREEN C2/C3 失败 = 器械假红（窗口重叠）**: run1 三案背靠背连跑（案隙 26.5s）；g2 注入实测
   落入 g1 红先证有界窗 [t0−2.5s, t0+31.1s] 内（g2 首条 user 消息 dT1=+28.0s）→ g1 窗内 user 计数=2、
   末条 assistant=非 g1 回合 → C2/C3 如期报错。**判据函数未改动**；修正 = run_l4.py 增加案间冷却
   25s（使案隙 > 窗宽），复跑复核。
3. **C6 失败**: 与 1 联动（C6 断言案件记录的会话级 K2C=0；run1 记录值为 1）。
4. **run2 中止轮覆写结账文件（器械缺陷）**: 已修（中止路径仅写 run_l4_results.json）。

## 复算入口

- 重算 k2c 现状: `python -c`（见 `attribution_notes.md`，或直接 `b01_golden.py` 内 `k2c_c2k_full` 逻辑）
- run1 全链复算: `python test_reports/f24/channelA/L4/run_l4.py`（新一轮；本轮记录见本目录）
