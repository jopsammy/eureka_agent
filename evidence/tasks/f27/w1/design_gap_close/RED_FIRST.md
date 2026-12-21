# f27 · 红先证两跑记录（Design 补齐批 · 2026-11-02）

> **纪律**：`AGENTS.md §4.13` 红先证全案强制——任何新增/修改判据，用于判绿前必须先证明**能红**。
> **两跑制**：**RED = 反事实断言**（故意断言错的期望，**期望 `AssertionError`**）+ **GREEN = 正向断言**（期望通过）；两者同时成立才判「判据非恒真」。
> **范围**：本文件记录**判据算法/静态选择器**的红先证；**不是产品运行态红绿**（本批未起实例，见 §四）。

---

## 一、命令与复算

```powershell
python "D:\eureka_agent\test_reports\f27\w1\design_gap_close\run_probe.py"
python "D:\eureka_agent\test_reports\f27\w1\design_gap_close\verify_selfcheck.py"
# 落盘：probe_output.json（结构化）、probe_console.txt（§三 原文 + 2026-11-02 复审修正批追加段）
```

- 脚本：`test_reports/f27/w1/design_gap_close/run_probe.py`
- 输入：`CP_V_SAMPLES_V2.json` + 生产源码只读扫描（module12 + cherry renderer）
- 退出码：`0` = 所有 RED 都抛预期异常且所有 GREEN 通过；非 0 = 有判据失真。

---

## 二、两跑配对（判据 → RED / GREEN）

| 判据 | RED（期望 `AssertionError`） | GREEN（期望通过） |
|---|---|---|
| 旧锚点缺席（node-kind） | `STATIC-RED-01`：`data-r9-node-kind` 生产 >0 → 实为 0 ⇒ 抛 | `STATIC-GREEN-01`：新结构锚点全 >0 |
| 旧锚点缺席（turn-visibility） | `STATIC-RED-02`：生产 >0 → 实为 0 ⇒ 抛 | `STATIC-GREEN-06`：`scene/replay` 存在 |
| 旧锚点缺席（error-boundary） | `STATIC-RED-03`：生产 >0 → 实为 0 ⇒ 抛 | `STATIC-GREEN-07`：`action-error` 存在 |
| 负向锚点（message-input=0） | `STATIC-RED-04`：JSX 出现 → 实为 0 ⇒ 抛 | `STATIC-GREEN-07`：JSX=0 |
| V2 无未实现依赖 | `V2-RED-01`：注入 `node-kind` → 抛 | `V2-GREEN-02`：真实 V2 无禁用 token |
| V2 selector 可解析 | `V2-RED-02`：注入不存在 token → 抛 | `V2-GREEN-03`：真实 V2 全解析 |
| V2 结构（11/machine/≥4/≥3） | `V2-RED-03`：注入 `undecidable` → 抛 | `V2-GREEN-01`：真实 V2 通过 |
| 同帧替换（overlap） | `FRAME-RED-01`：插入 (1,1) 帧 → 抛 | `FRAME-GREEN-01`：相邻帧 (1,0)→(0,1) 通过 |
| 同帧替换（hole） | `FRAME-RED-02`：插入 (0,0) 帧 → 抛 | `FRAME-GREEN-01` 同上 |
| 位置 ≤2px | `FRAME-RED-03`：5px → 抛 | `FRAME-GREEN-02`：1px 通过 |
| 同 intent 共存 <120ms | `FRAME-RED-04`：130ms → 抛 | `FRAME-GREEN-03`：无共存通过 |
| reload 不闪 preparing | `FRAME-RED-05`：1 帧 preparing → 抛 | `FRAME-GREEN-04`：0 帧通过 |
| 移除原因 | `FRAME-RED-06`：cancelled 当 timeout → 抛 | `FRAME-GREEN-05`：timeout 通过 |
| 注入反向对照（P1-3） | `STATIC-RED-05`：临时副本注入 `data-r9-node-kind` → 扫描器命中 → 抛 | `STATIC-GREEN-01`：真实生产无旧锚点 |
| **gapMs 上限（P0-1-1）** | `FRAME-RED-07`：gapMs=56.6 > cap=24.9 → 抛 | `FRAME-GREEN-06`：gapMs=16.6 ≤ cap → 通过 |
| **样本数下限（P0-1-2）** | `FRAME-RED-08`：前/后各 3 帧、窗口 99.6ms → **`Undecidable`** | `FRAME-GREEN-07`：前/后各 20 帧、窗口 664ms → 通过 |
| **P95 高抖动（P0-1-3）** | `FRAME-RED-09`：P95=50ms > 33.4ms → 抛 | `FRAME-GREEN-08`：P95=16.6ms → 通过 |
| **S2-C15 首两帧 opacity（P0-1-4）** | `FRAME-RED-10`：首帧 0.0（现 700ms grow）→ 抛 | `FRAME-GREEN-09`：首两帧 1.0 → 通过 |
| **S5 restored no_removing（P0-1-5）** | `FRAME-RED-11`：restored 后进入 removing → 抛 | `FRAME-GREEN-10`：restored 后 ghost 缺席 → 通过 |

---

## 三、真实输出（`probe_console.txt` 原文）

> 下面这段是**上一轮（29 case）**输出，保留为历史；**本轮（40 case）追加输出**在同文件末段「=== 2026-11-02 复审修正批…」。权威计数以 §二 / 结论为准。

```text
[OK] RED  STATIC-RED-01                                        expected=AssertionError   actual=AssertionError: data-r9-node-kind production count = 0
[OK] RED  STATIC-RED-02                                        expected=AssertionError   actual=AssertionError: data-r9-turn-visibility production count = 0
[OK] RED  STATIC-RED-03                                        expected=AssertionError   actual=AssertionError: data-r9-error-boundary production count = 0
[OK] GREEN STATIC-GREEN-01                                      expected=pass             actual=pass
[OK] GREEN STATIC-GREEN-02                                      expected=pass             actual=pass
[OK] GREEN STATIC-GREEN-03                                      expected=pass             actual=pass
[OK] GREEN STATIC-GREEN-04                                      expected=pass             actual=pass
[OK] GREEN STATIC-GREEN-05                                      expected=pass             actual=pass
[OK] GREEN STATIC-GREEN-06                                      expected=pass             actual=pass
[OK] GREEN STATIC-GREEN-07                                      expected=pass             actual=pass
[OK] RED  STATIC-RED-04                                        expected=AssertionError   actual=AssertionError: message-input JSX count = 0
[OK] GREEN V2-GREEN-01                                          expected=pass             actual=pass
[OK] RED  V2-RED-01                                            expected=AssertionError   actual=AssertionError: forbidden deps remain: ['CPV-S1/S1-C1/data-r9-node-kind']
[OK] RED  V2-RED-02                                            expected=AssertionError   actual=AssertionError: unresolved positive selectors: ['CPV-S1/S1-C1/data-r9-does-not-exist']
[OK] RED  V2-RED-03                                            expected=AssertionError   actual=AssertionError: CPV-S1
[OK] GREEN V2-GREEN-02                                          expected=pass             actual=pass
[OK] GREEN V2-GREEN-03                                          expected=pass             actual=pass
[OK] RED  FRAME-RED-01                                         expected=AssertionError   actual=AssertionError: same-intent overlap frame(s): [1]
[OK] RED  FRAME-RED-02                                         expected=AssertionError   actual=AssertionError: empty frame(s) between ghost and real: [1]
[OK] GREEN FRAME-GREEN-01                                       expected=pass             actual=pass
[OK] RED  FRAME-RED-03                                         expected=AssertionError   actual=AssertionError: position delta dx=5 dy=0 > 2
[OK] GREEN FRAME-GREEN-02                                       expected=pass             actual=pass
[OK] RED  FRAME-RED-04                                         expected=AssertionError   actual=AssertionError: same-intent co-occurrence 130ms >= 120ms
[OK] GREEN FRAME-GREEN-03                                       expected=pass             actual=pass
[OK] RED  FRAME-RED-05                                         expected=AssertionError   actual=AssertionError: preparing frames=1
[OK] GREEN FRAME-GREEN-04                                       expected=pass             actual=pass
[OK] RED  FRAME-RED-06                                         expected=AssertionError   actual=AssertionError: removal reasons=['cancelled'] expected=timeout
[OK] GREEN FRAME-GREEN-05                                       expected=pass             actual=pass
[OK] GREEN SELFCHECK-01                                         expected=pass             actual=pass

files=1744 bytes=12776188 anchors=173
results total=29 red=13 green=16 ok=29 failed=0
```

**上轮（历史）结论**：**13/13 RED 真的抛出 `AssertionError`**（异常文本见上，不是「预期失败但实际通过」）；**16/16 GREEN 通过**；`failed=0`。判据非恒真。

**本轮（2026-11-02 复审修正批）唯一权威值**：`total=40 / red=19 / green=21 / failed=0`。19 RED 全部抛预期异常（18 个 `AssertionError` + `FRAME-RED-08` 的采样不足 `Undecidable` 第三值）；21 GREEN 全通过。追加两跑（`rc1=0 rc2=0`）原文见 `probe_console.txt` 末段「=== 2026-11-02 复审修正批…」；**本计数为全仓唯一权威值**，与 `README.md` / `MACHINE_JUDGEABLE.md` / `DISCRIMINATOR_MAP.md` / `frame_probe_design.md` / `SELFCHECK.md` 一致。

---

## 四、诚实边界

1. **这是判据级红先证**（静态选择器 + 合成帧），**不是产品运行态红绿**。本批未起 offset 24 / 未连 CDP 9357 / 未碰共享核 4096 / 桥 8770，故产品运行态三值 = **当前不可判定**。
2. **合成帧不是 live 证据**：`FRAME-*` 用例只证明「判定算法能红能绿」，不证明「产品在某次委派中同帧替换」。
3. **负载敏感**：`gapMs` 判据已标 `load_sensitive: true`；实跑时须按 `AGENTS.md §4.13 R-04-4` 做隔离复跑 ≥2 次。
4. **静态预期红**：`S2-C15`（淡入首两帧 opacity）按现产品代码预期红（`clusterGrowIn` 700ms、svg 0% opacity=0），不是判据恒假；该判据已由 `FRAME-RED-10`（反事实：首帧 0.0 → `AssertionError`）+ `FRAME-GREEN-09`（正向：首两帧 1.0 → 通过）证明有区分力。该红属 SUP-R9-05 实现缺口。
