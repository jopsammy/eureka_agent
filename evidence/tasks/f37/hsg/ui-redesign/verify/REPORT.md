# HSG UI 重设计样张 · 验证报告

> 日期：2026-10-31。范围：`samples/A_triage`、`samples/B_focus`、`samples/C_ledger` 三个单文件样张。
> 方式：Playwright headless Chromium，`file://` 直开，无 server、无网络、无可见窗；只写 `ui-redesign/**`。
> 结论：**216 / 216 断言通过，0 失败**；红先证 5 条全部 RED 拿到 `AssertionError`、GREEN 通过。

## 1. 环境与方法

| 项 | 值 |
|---|---|
| Playwright | Python `playwright.sync_api`，Chromium headless |
| 视口 | 1600×980、1100×760（DPR=1） |
| 页面 | `file:///.../samples/<A|B|C>/index.html` |
| 数据 | `../../data/archive86.js`（真实 archive 86） |
| 截图 | 3 案 × 2 视口 × {默认, 详情/筛选} = 12 张 |
| 时限 | 脚本内建 240s deadline；本次实测 18.66s |
| 外部请求 | 0（脚本断言 `http/https` 请求数 = 0） |

命令：

```powershell
python D:\eureka_agent\test_reports\f37\hsg\ui-redesign\verify\verify_samples.py
python D:\eureka_agent\test_reports\f37\hsg\ui-redesign\verify\redgreen.py
```

## 2. 断言结果（216/216）

每案 × 每视口均覆盖：

- `console` error = 0；`pageerror` = 0；外部请求 = 0。
- `docOverflow = false`（`scrollWidth<=clientWidth+1` 且 `scrollHeight<=clientHeight+1`）。
- archive 86 可点达：`[data-total="86"]` 存在；`archive.source=archive`；`claim.status=active` 数 = 0。
- 计数精确：74 / 8 / 4；62 / 12 / 12；authority/evidence 86；supported 0；启动时逐条复算。
- 首屏三问文本存在且三问条位于首屏内（`.qa` / `.qbar` bottom ≤ viewport 高度）。
- 首屏含 74/8/4、62/12、authority none、evidence 86/86。
- 实例标记 ≤12：A=8（矩阵前 2 条 × 4 非空格）、B=12（关键 claim 宝石）、C=0（账本为列表）。
- 手动远/中/近控件 = 0；`data-mode` = 0。
- 0 个 `text-overflow: ellipsis` / `-webkit-line-clamp`；0 个 radial-gradient；0 个紫蓝背景/fill/stroke；0 个 star/neon/glow class；0 个 drop-shadow。
- 下钻：
  - A：矩阵格 `未闭合 × open` → 8 行；8 未闭合 → 8 行；12 unbacked → 12 行。
  - B：外环「未闭合」段 → 8 行；内环「unbacked」段 → 12 行；选中宝石标签在画布内；放大 4 档进入 auto LOD full，12 条标签显示。
  - C：8 未闭合 → 8 行；12 unbacked → 12 行；选中行 → 卷宗含 claim id。
- 选中后返回保留：A/C 筛选 chip 仍在且仍为 8 行；B 面包屑仍为「状态：未闭合」且仍为 8 行。
- B 自动 LOD 属性存在（dot / compact / full，由屏幕半径推导，无档位按钮）。

机器可读结果：`verify/report.json`。

## 3. 红先证（两跑制）

日志：`verify/redgreen_log.txt`（原文，含命令）。摘要：

| # | 判据 | RED（必须 AssertionError） | GREEN |
|---|---|---|---|
| 1 | archive 不得写成 active | `source='active'` / claim `status='active'` → AssertionError: source must be archive | 真实数据 source=archive、全部 status=archived |
| 2 | 首屏必须有 74 | 把 `data-count="74"` 改为 `0` → AssertionError: first screen missing 74 | A 首屏含 74 |
| 3 | 26 个等价点必须拒绝 | `check_marker_budget(26)` → AssertionError: more than 12 equivalent instance markers: 26 | DOM 实测 A=8、B=12、C=0 均 ≤12 |
| 4 | 计数不得漂移 | 74→75 → AssertionError（status_counts 不等） | 真实 74/8/4、62/12/12 |
| 5 | 不得有手动档位 | 注入 `<button>远</button>` → AssertionError: manual far/mid/near control found: ['远'] | A/B/C 均无 |

结果：`# RESULT: PASS | DOM markers: {'A_triage': 8, 'B_focus': 12, 'C_ledger': 0}`。

## 4. 器械自检

- 浏览器成功 launch（headless），页面 `goto(file://...)` 成功，`readyState=complete`（load 事件）。
- 选择器命中：`[data-total="86"]` = 1；`[data-marker="claim"]` A=8 / B=12 / C=0；首屏三问条存在。
- 交互动作确实发生：过滤后行数 8/12 与选中后卷宗标题出现（非 0 命中空断言）。
- 受保护面未触碰：本次只写 `test_reports/f37/hsg/ui-redesign/{samples,verify}/**`；未改 `modules/`、`cherry-studio-v1.9/`、`public/`、`.anchors/`；未启动 dev/核/桥。
- 截图非空白：12 张 PNG 均已生成（见下），波峰/文字可见。

## 5. 截图索引

```
verify/shots/A_triage-1600x980-default.png / -detail.png
verify/shots/A_triage-1100x760-default.png / -detail.png
verify/shots/B_focus-1600x980-default.png  / -detail.png
verify/shots/B_focus-1100x760-default.png  / -detail.png
verify/shots/C_ledger-1600x980-default.png / -detail.png
verify/shots/C_ledger-1100x760-default.png / -detail.png
```

- `default` = 首屏 / 默认聚合态。
- `detail` = 已点「8 未闭合」过滤并选中第一条 claim 的卷宗态。

## 6. 限制与不可判定项

1. 机器绿 ≠ 人类批准：5 秒可读性、视觉观感、价值取舍仍需人类审查；本报告不替代 `[V]` 与 GN-004。
2. 截图 DPR=1；未做 150% / 200% 缩放与 380px 窄屏；未做高对比度/键盘全链路遍历（仅 Enter/Space 行打开）。
3. B 的相机放大时，边缘宝石会移出视口（相机行为）；已断言“选中标签在画布内”与“放大后 LOD=full 且 12 条标签显示”，未断言放大后全部标签都在视口内。
4. `authority=none` / `0 supported` 是归档级结论，`archive86.js` 无 per-claim authority/support 字段；样张未伪造逐条值，已在 NOTES 标注。
5. 批量导入时间 2026-10-30 09:40 来自审计证据（86 条 anchor 同一时间戳）；数据文件只带 snapshot `generated_at`，页面同时标注两者。
6. 未启动真实 dev / 未连接核/桥 / 未跑 live；三案是设计样张，不是生产实现，不宣称 F37/B7/R9 闭合。
