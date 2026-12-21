# f37 · W6 / H-13d · UI 产品化验证 / MDLT（叶级证据 · archive 86 版）

> **叶**：H-13d（W6 / ui-verify/1）。**性质**：叶级证据，不宣称 W6 / F37 闭合；GN-004 与人类签收未发生。
> **边界**：只写 `test_reports/f37/hsg/h13/d/**`；**未发送任何会话消息、未跑产品回合**；未重启/关闭/kill dev；未碰共享核/桥/b7/public/.anchors；未提交 git。本轮按授权对产品 dev 做**只读 UI 活测（仅点击 UI）**。
> **本轮新事实**：H-13a/H-13c 已补 archive 86 可视化并重建 dist（663,661 bytes）。本轮验证基于该新 dist + 新快照。
> **结论**：通道 A **24/24 全绿**（GREEN+RED）；本地真实 dist harness 全绿；**产品 dev 只读 UI 活测 PASS**：archive 86、五视图 87/88/173/87/88、详情 claim/evidence/root、Esc/X 关闭与焦点归还全部成立；**P0（archive 86 无法呈现）不成立**。仍**不宣称 W6/F37 闭合**（无 GN-004 / 人类签收；未跑产品回合）。
> **task_id**：当前不可判定（本叶未收到 `task` 工具返回的真实 `task_id`，按 rules-7 不臆造；由 GL-0 捕获后回填 `tasks.md` + 第二落点）。

---

## 一、交付摘要

| 产物 | 说明 |
|---|---|
| `channel_a.json` | 通道 A：H-13b 既有 renderer-browser 复跑 + H-13d 真实浏览器 harness（**24 条判据**） |
| `channel_b.json` | 通道 B：产品 dev 只读探查 + 本地真实 dist harness MDLT |
| `product_dev_archive.json` | **产品 dev 只读 UI 活测**（CDP 9333 现有页面；trigger/tabs/gem/Esc/X）+ 截图 + 自检 |
| `red_first.json` | 红先证：12 类检测项 GREEN/RED 两跑（含 archive 四类负向） |
| `selfcheck.json` | 器械自检：页面加载 / 选择器 / pointer / gems=86 / headless / 受保护面 / 端口 / dev 进程 |
| `perf.json` | 负载敏感性能观测（不作单独通过判据） |
| `shots/**` | **20 张**截图 = 13 张本地 harness + **7 张产品 dev**（`product-archive-*.png`） |

| 通道 | 结果 |
|---|---|
| A 机械化（受控） | **PASS**（24/24 checks；H-13b 2 files / 12 tests passed） |
| B 机械活测（MDLT） | **PASS（本地 harness）+ PASS（产品 dev 只读 UI 活测）**；产品回合仍未跑 |

---

## 二、archive 86 真实数据（H-13c）

| 字段 | 期望（`ui/snapshots/live_snapshot.json`） | UI 实测 |
|---|---|---|
| schema | `hsg-ui-snapshot/v1` | 契约校验通过 |
| source | `archive` | badge/文本/属性均 `archive` |
| seq | `10161` | `data-hsg-seq=10161`，顶部「seq 10161」 |
| generated_at | `2026-10-31T03:52:48+08:00` | 属性一致；顶部「生成 2026-10-31 03:52」 |
| counts | active 0 / archived 86 / total 86 | 底部「活跃 0 · 归档 86 · 总 86」 |
| archive.total / claims / clusters | 86 / 86 / 1 | `data-hsg-archive-total=86`；DOM gems **86**、clusters **1**、nodes **87** |
| archive.root | `sha256:2f0ed115…6ea699c` | `data-hsg-archive-root` 与详情 root 一致；**≠ 空活跃集 root** |
| archive 五视图节点数 | 87 / 88 / 173 / 87 / 88 | 五 tab 文本依次 **87 / 88 / 173 / 87 / 88** |

- **banner**：`[data-hsg-archive-banner]` = 「归档（非活跃）· 86」+ `archive root: sha256:2f0e…`；顶部/底部 archive label 亦为「归档（非活跃）· 86」。
- **无水印缺失**：`[data-hsg-archive-watermark]` = 「ARCHIVED · 非活跃（只读）」。
- **无「当前无簇」**：真实 archive 画布非空（87/87 节点 · 86 边），`[data-hsg-empty]` 计数 0。
- **底部诚实态**：`[data-hsg-no-active]` = 「无活跃锚点 / 归档 86」；旧 `[data-hsg-no-active-body]` 被 archive banner 取代（0 个）。
- **禁止 fixture**：dist 内嵌真实 `seq/generated_at/archive.root`；不含旧 `data/snapshot.json` 的 `2026-10-30T00:00:00`；旧 fixture 本身 `would_pass_assertSnapshot=false`。
- 截图：`shots/archive-default-86.png`。

---

## 三、五视图（真实 archive，全部非空）

真实点击 tab；每个视图节点数与 archive 投影完全一致：

| 视图 | tab 计数 | layout | 节点形状 | 图例（互异） | 截图 |
|---|---|---|---|---|---|
| 星座 | 87 | `orbit` | `gem` ×87 | 大小=影响 · 亮度=覆盖 · 脉冲=变化 · 虚线=缺失/过期 | `archive-view-constellation.png` |
| 任务 | 88 | `layered` | `card` ×88 | 分层=范围深度 · 右移=子范围 | `archive-view-task.png` |
| 证据 | 173 | `bipartite` | `diamond` ×86 | 左=锚点 · 右=证据 · 虚线=缺失/过期 | `archive-view-evidence.png` |
| 时间 | 87 | `timeline` | `tick` ×87 | 横轴=时间 · 泳道=对象类型 · 顶部=回滚 | `archive-view-time.png` |
| 责任 | 88 | `grouped` | `owner` ×88 | 列=owner/authority · 虚线环=冲突 | `archive-view-responsibility.png` |

- 断言：5 个 layout、5 个 legend 互不相同；每视图 `nodeCount` 等于 archive 投影真实节点数且 > 0；均无「当前无簇」。
- 截图逐张留证（见上表）。

---

## 四、真实 pointer 三事件 + 归档详情

- 在真实 archive 画布用真实鼠标点击首个宝石（`anchor:E28:r2:webfetch-repro@1`）：
  - `pointerdown` → `pointerState="down"`
  - `pointerup` → `pointerState="up"`、`armed="true"`
  - `click` → `armed=null`（被下钻消费）
- 下钻结果：`data-hsg-selected="anchor:E28:r2:webfetch-repro@1"`；面包屑「全部›E28:r2:webfetch-repro」。
- 详情（`data-hsg-detail-archived="true"`）：
  - chip：`archived · 非活跃（只读）`
  - claim：`E28:r2:webfetch-repro`
  - evidence：`.anchors/E28_r2_webfetch-repro.json`
  - root：`sha256:2f0ed115…6ea699c`（= archive.root）
  - labels：`closure / legacy / none`
- 截图：`shots/archive-detail-anchor.png`。

---

## 五、archive 负向 / 空态（红先证配套）

| 用例 | 结果 | 证据 |
|---|---|---|
| archive claim 写成 `active` | **拒绝**：`snapshot.archive.claims[].status must be 'archived' (got active)`，错误面板，0 宝石、无 banner | `mutation.archive_as_active` |
| archive 丢 1 条（86→85） | **拒绝**：`snapshot.archive.claims length (85) must equal archive.total (86)` | `mutation.archive_lost_claim` |
| archive 视图为空（total=86） | **拒绝**：`snapshot.archive.views.constellation must be non-empty for archive.total > 0` | `mutation.archive_empty_view` |
| archive=0 | **诚实空态**：「当前无簇」+ 0 宝石 + 无 archive banner + 底部「无活跃锚点 / 归档 0」 | `archive.empty_honest`；`shots/archive-empty-honest.png` |

> 负向用例均为**真实快照的受控变异**（页面 `window.__dataKind=negative-mutation:*`），仅用于验证契约拒绝；不冒充产品数据。

---

## 六、入口 / overlay / 关闭 / 焦点

- `madokaEnabled=true` → 恰 1 个 `button[data-hsg-trigger]`（含「星座」+ aria）；false → 0；无 agent/session 上下文仍出现（全局）。
- 真实鼠标点击 → 应用内 `[data-hsg-overlay]`；`window.open` 调用数 **0**。
- `role=dialog`、`aria-modal=true`、z-index **2100**、全屏 1440×900。
- 初始焦点在 `[data-hsg-close]`；**Esc** 与 **X** 均关闭且焦点归还 trigger。
- 截图：`shots/entry-trigger.png`、`shots/entry-overlay.png`。

---

## 七、loading / error / refresh / boundary

| 场景 | 结果 |
|---|---|
| loading | `data-hsg-state="loading"` + `[data-hsg-loading]`；Esc 可关闭（`shots/state-loading.png`） |
| error + retry | loader 抛错 → `[data-hsg-error]`；重试再次调用 loader（`state.error.retry`，`shots/state-error.png`） |
| refresh | `[data-hsg-refresh]` → loader 1→2，保持 ready + 真实 archive 数据 |
| 局部 boundary | 子树崩溃 → `[data-hsg-boundary="tombstone"]`；主聊天标记仍在；`pageErrors=[]`（`shots/boundary-tombstone.png`） |

---

## 八、产品 dev 只读 UI 活测（archive 86，CDP 9333）

本叶**未发送任何会话消息、未跑产品回合、未重启/关闭/kill dev、未新建页面**；仅在现有 dev 渲染页上点击 UI。证据 = `product_dev_archive.json`（**不引用 dist harness**）。

**连接方式**：先尝试 Playwright `connect_over_cdp` → 8s 超时（Electron 浏览器 WS 可连但枚举不到 page）；按授权回退到**等价原始 CDP WebSocket** 附着既有页面 `http://127.0.0.1:5173/#/agents`（target `DAED0F2A…`）；前后 app page 集合不变（**未新建页面**）。

| 项 | 实测 |
|---|---|
| 点击 `[data-hsg-trigger]` | `[data-hsg-overlay]` = **1**，`state=ready` |
| source / seq / generated_at | `archive` / **10161** / **2026-10-31T03:52:48+08:00** |
| archive total / root | **86** / `sha256:2f0ed115…6ea699c`（与详情 root 一致） |
| banner | 「归档（非活跃）· 86」+ `archive root: …`（label 3 处一致） |
| 节点 | anchor **86**、cluster **1**、nodes **87**、archived nodes **87** |
| 空态 | `[data-hsg-empty]` = **0**；正文无「当前无簇」；底部「无活跃锚点 / 归档 86」 |
| 五 tabs（真实点击） | 星座 **87** / 任务 **88** / 证据 **173** / 时间 **87** / 责任 **88**；layout = orbit / layered / bipartite / timeline / grouped；各视图均无「当前无簇」 |
| 点一个宝石 | pointer 三事件均发生；选中 `anchor:E28:r2:webfetch-repro@1`；详情 `archived` chip、claim=`E28:r2:webfetch-repro`、evidence=`.anchors/E28_r2_webfetch-repro.json`、root=archive.root |
| Esc 关闭 | overlay 消失，焦点归还 trigger |
| 再次打开 → X 关闭 | overlay 消失，焦点归还 trigger |
| 结束状态 | `overlay=0`、`trigger=1`、焦点在 trigger（现场已恢复） |

**截图（产品 dev，7 张）**：`product-archive-default-86.png`、`product-archive-view-{constellation,task,evidence,time,responsibility}.png`、`product-archive-detail-anchor.png`。

**自检**：页面 `readyState=complete`；选择器命中 overlay 1 / anchors 86 / clusters 1 / nodes 87 / banner 1 / watermark 1 / tabs 5；pointer 三事件齐；未新建 CDP 页面；`.anchors`/`public`/账本/`ui/dist`/快照 SHA256 前后一致；4096/8770/5173/9333 端口 owner 不变；dev PID 27360/39016 create_time 不变且存活；无会话消息、无产品回合。

**P0 判定**：**archive 86 无法呈现的 P0 不成立**——产品 dev 内 86 宝石 + 1 簇、banner、五视图与详情均真实可见。
**非阻断观察（P2）**：底部 HUD 状态行与图例在当前 dev 宽度（≈1449px）下出现文字重叠（截图右下角），不影响 archive 计数/交互；建议后续排版修正。

> 资源说明：本轮为 CDP 附着，**未 spawn 浏览器/dev**；运行期间系统可用内存约 5.45–5.86GB（低于重实例 spawn 门 6GB），仅运行了短命 Node CDP 客户端。未以该测试触发任何重实例。

---

## 九、红先证 / 器械自检

### 9.1 红先证（`red_first.json` = **RED_FIRST_CONFIRMED**）

方法：每条判据 GREEN（正向必须通过）+ RED（反向故意期望必须抛 `AssertionError`）。

| 检测项 | check_id |
|---|---|
| 入口不存在 | `entry.trigger.present` |
| overlay 不出现 | `entry.open.overlay` |
| 焦点不归还 | `entry.close.esc.focus_return` |
| archive 空 / 丢 86（默认不显示 86 宝石） | `data.archive.gems` |
| archive 写成 active | `mutation.archive_as_active` |
| archive 丢 86 条 claim | `mutation.archive_lost_claim` |
| archive 空视图 | `mutation.archive_empty_view` |
| archive banner / 无「当前无簇」缺失 | `data.archive.banner` |
| 五 tabs 计数不 >0 | `data.tabs.counts` |
| 真实数据 badge 缺失 | `data.badge.real_archive` |
| 旧 fixture 冒充真实 | `data.no_fixture_masquerade` |
| 五视图语义混同 | `views.switch_semantic` |
| pointer 未发生 / 详情不 archived | `pointer.archive_anchor_detail` |
| boundary 炸主聊天 | `boundary.isolation` |
| loading/error/refresh 失真 | `state.error.retry` |

全部 GREEN+RED 双通过；24/24 checks pass。

**产品 dev 自身的红先证**（`product_dev_archive.json.red_first`，3/3）：overlay 已开时反向断言“不存在”抛错；anchor=86 时反向断言“0 个宝石”抛错；焦点已归还时反向断言“未归还”抛错。→ `RED_FIRST_CONFIRMED`。

### 9.2 器械自检（`selfcheck.json` ok=**true**）

| 项 | 证据 |
|---|---|
| 页面加载 | `readyState=complete`、`harnessReady=true`、`navType=navigate` |
| 选择器命中 | overlay 1 / stage 1 / **node 87** / **gems 86** / **clusters 1** / tab 5 / close 1 / detail 1 / banner 1 / watermark 1 |
| pointer 实测 | 3 条事件：`pointerdown(down) → pointerup(up,armed=true) → click(armed=null)` |
| 无可见窗 | Playwright `headless: true` |
| 受保护面 | `.anchors` / `public` / 账本 / `ui/dist` / `live_snapshot.json` 前后 SHA256 全一致 |
| 共享面 | 4096/8770/5173/9333/23333 端口 owner 前后一致；dev 进程存活且 create_time 不变 |
| 真实数据 | dist 内嵌真实 seq/generated_at/**archive.root**；不含旧 fixture generated_at；无旧静态 fixture 冒充 |
| 资源门 | 启动前 avail **6213.6MB** ≥ 6144MB（本轮前多次因 <6144 被门禁挡住，未降低阈值） |

---

## 十、性能（负载敏感，非恒真）

| 指标 | 值 |
|---|---|
| H-13b vitest（2 files / 12 tests） | 4.46s |
| harness Vite build | 134ms |
| trigger → overlay ready | 73.3ms |
| 五视图切换（archive 87/88/173/87/88） | 26.2 / 55.6 / 88.8 / 75.5 / 60.9ms |
| browser probe 总耗时 | 6.07s |

> AGENTS §4.13 R-04 #4：负载敏感，单次观测，不作为产品红/绿判定。

---

## 十一、未执行 / 阻断 / 风险

1. **产品 dev 只读 UI 活测已执行并通过**（trigger/tabs/gem/Esc/X）；但**产品回合未跑**，最终价值/观感仍需**人类签收**。
2. **未发送会话消息 / 未跑产品 live 回合**；未重启/关闭 dev；未碰共享核/桥/b7/public/.anchors。
3. **GN-004 / 人类签收未发生**：叶级证据，不宣称 W6/F37 闭合。
4. **archive 负向用例基于真实快照受控变异**：用于证明契约拒绝，不冒充产品数据。
5. **dist 为构建期快照**：`seq=10161 / generated_at=03:52:48`；H-13c 再生成后需重建 dist 才能反映新值。
6. **P2 观察**：产品 dev 底部 HUD 状态行与图例在当前宽度下文字重叠（不影响 archive 计数/交互），建议后续排版修正。
7. **task_id 缺位**：由 GL-0 捕获后回填。

---

## 十二、复跑命令

```powershell
python test_reports/f37/hsg/h13/d/tools/run_h13d.py
python test_reports/f37/hsg/h13/d/tools/run_product_live.py
```

内部依次执行（Python `subprocess` + `creationflags=0x08000000`，无可见窗）：

```text
pnpm.cmd exec vitest run --project renderer-browser ^
  src/renderer/src/pages/agents/components/__tests__/HsgEntry.h13b.test.tsx ^
  src/renderer/src/pages/agents/components/__tests__/HsgAlias.h13b.test.ts
node test_reports/f37/hsg/h13/d/tools/browser_probe.mjs <d> <d>/tmp/expected.json
node test_reports/f37/hsg/h13/d/tools/dev_cdp_probe.mjs <d>
node test_reports/f37/hsg/h13/d/tools/product_dev_archive_probe.mjs <d>
```

> 资源门：`avail < 6144MB` 时 `run_h13d.py` 会拒绝 spawn 浏览器（本轮曾多次因此中止，等待恢复后运行；未降低阈值）。`run_product_live.py` 为 CDP 附着，不 spawn 浏览器/dev。

---

## 十三、证据索引

- `test_reports/f37/hsg/h13/d/REPORT.md`（本文件）
- `.../d/channel_a.json` / `channel_b.json` / `red_first.json` / `selfcheck.json` / `perf.json`
- `.../d/product_dev_archive.json`（**产品 dev 只读 UI 活测**）
- `.../d/tmp/product_dev_archive.raw.json` + `product_dev_archive.log`
- `.../d/tmp/vitest_h13b.log`（12 passed）
- `.../d/tmp/browser_probe.raw.json` + `browser_probe.log`
- `.../d/tmp/dev_cdp_probe.raw.json` + `dev_cdp_probe.log`
- `.../d/tmp/expected.json`（含 archive total/claims/clusters/root/五视图节点数）
- `.../d/shots/**`（20 张：13 张本地 harness + 7 张产品 dev `product-archive-*.png`）
- `.../d/harness/{index.html,main.js}`、`.../d/tools/{browser_probe.mjs,dev_cdp_probe.mjs,run_h13d.py,product_dev_archive_probe.mjs,run_product_live.py}`
