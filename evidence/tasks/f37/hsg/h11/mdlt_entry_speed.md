# W5.1 · 叶 B · MDLT 入口速度对比（真实 headless Chromium）

- **status**: `executed` · ok=`True` · checks 16/16
- **generated_at**: 2026-10-30T22:28:19+08:00
- **browser**: Playwright Chromium (headless) 140.0.7339.16 (`headless=True`) · viewport 1280x900 · locale zh-CN
- **UI**: http://127.0.0.1:8779/（给定静态服务）· snapshot 145604 B · default gems 6
- **baseline**: 真实 H-05 86 legacy 数据生成的静态预渲染平铺页 · 30346 B · 临时回环端口 3197
- **load_sensitive**: 是（本机共享后台/并发未隔离；p95 为 n=7 线性插值；仅相对指示，非产品预算）

## 1. 对比表（旧平铺 vs 新星座）

| 指标 | 旧平铺 86 行 | 新星座 | Δ（新−旧） | 倍率（新/旧） |
|---|---:|---:|---:|---:|
| navigation -> first interactive p50 (ms) | 98.542 | 154.317 | 55.775 | 1.566 |
| navigation -> first interactive p95 (ms) | 118.634 | 183.69 | 65.056 | 1.548 |
| DOM nodes (median) | 714 | 129 | -585 | 0.181 |
| first-screen visible text lines (median) | 30 | 22 | -8 | 0.733 |
| first-screen visible text bytes (median, UTF-8) | 2703 | 1329 | -1374 | 0.492 |
| full rendered text bytes (median, UTF-8) | 7720 | 1362 | -6358 | 0.176 |
| visible data units on first screen (median) | 26 | 5 | -21 | 0.192 |
| total transfer bytes (median, browser-reported) | 30646 | 200179 | 169533 | 6.532 |

口径：
- `navigation -> first interactive` = Playwright `goto(commit)` 起至就绪谓词首次为真（新 UI：默认星座 `.gem`>0 + 5 标签 + push/badge 关键卡 + 详情面板 + 空态隐藏；旧平铺：86 行 `tr[data-anchor-row]` 就绪），同一浏览器/视口/HTTP，逐轮新 context。
- DOM 节点数 = `document.querySelectorAll('*').length`；取 7 轮中位数。
- 首屏可见文本行 = 视口内直接文本元素按垂直中心聚类（±4px 视为同一行）；首屏可见字节 = 上述文本 UTF-8 字节；全文字节 = `body.innerText` UTF-8 字节。
- 旧平铺为**静态预渲染无 JS**；新星座为静态壳 + `snapshot.json` 拉取 + 客户端渲染，两者同为 HTTP、同浏览器、同视口。

## 2. 7 轮原始数据（负载敏感）

| 轮 | 顺序 | 新星座 nav→interactive (ms) | 旧平铺 nav→interactive (ms) | 新 DOM | 旧 DOM | 新首屏行/字节 | 旧首屏行/字节 |
|---:|---|---:|---:|---:|---:|---|---|
| 1 | ui / baseline | 171.684 | 123.122 | 129 | 714 | 22 / 1329 | 30 / 2703 |
| 2 | baseline / ui | 112.76 | 94.197 | 129 | 714 | 22 / 1329 | 30 / 2703 |
| 3 | ui / baseline | 120.191 | 82.111 | 129 | 714 | 22 / 1329 | 30 / 2703 |
| 4 | baseline / ui | 188.835 | 81.377 | 129 | 714 | 22 / 1329 | 30 / 2703 |
| 5 | ui / baseline | 154.317 | 108.161 | 129 | 714 | 22 / 1329 | 30 / 2703 |
| 6 | baseline / ui | 136.774 | 98.542 | 129 | 714 | 22 / 1329 | 30 / 2703 |
| 7 | ui / baseline | 157.244 | 105.406 | 129 | 714 | 22 / 1329 | 30 / 2703 |

- 新星座：p50 **154.317 ms** / p95 **183.69 ms** (min 112.76 / max 188.835)
- 旧平铺：p50 **98.542 ms** / p95 **118.634 ms** (min 81.377 / max 123.122)
- 差值：p50 55.775 ms · p95 65.056 ms · p50 倍率 1.566x
- 负载敏感说明：本机（共享后台/并发未隔离）墙钟测量；p95 在 n=7 上为线性插值；仅作两呈现方式的相对指示，不是产品预算/门禁阈值。

## 3. 红先证 / 器械自检

| 用例 | RED 输入 | 检测结果 | GREEN 对照 | 判定 |
|---|---|---|---|---|
| RF-UI-EMPTY | 副本 UI + 空 snapshot（临时回环端口，不改产品） | ready=False · ready predicate false + explicit empty state (当前无簇) · red_detected=True | ready=True | PASS |
| RF-UI-BADJSON | 副本 UI + 坏 JSON snapshot（临时回环端口，不改产品） | ready=False · ready predicate false + explicit load error (无法读取) · red_detected=True | ready=True | PASS |
| RF-BASE-85 | 85 行平铺页（真实 86 行去掉 1 行） | ready=False · 86-row readiness predicate false on an 85-row page · red_detected=True | ready=True | PASS |

- 红先证：3/3 RED 检出；3/3 GREEN 通过；非恒真 = **True**

| 自检项 | 结果 |
|---|---|
| UI 服务 HTTP 200 | True ({'status': 200, 'bytes_sampled': 3305, 'url': 'http://127.0.0.1:8779/'}) |
| 页面实际加载（readyState=complete） | True |
| 页面标题 | Homura-s-gun · 宝石星座, Legacy anchors · 86 flat list |
| UI 选择器命中 | {'app': 1, 'tabs': 5, 'gems': 6, 'detail': 1, 'legend': 1, 'table': 0, 'rows': 0} |
| 旧平铺行数 | 86 |
| DOM 真实节点数（UI / 旧） | 129 / 714 |
| snapshot 请求发生 | True（7 次）|
| 基线页请求发生 | True（7 次）|
| 端口 / host | ports=[3197, 8779] · hosts=['127.0.0.1'] |
| 共享核/桥 4096/8770 | 未触碰 |
| 可见窗口（页面标题维） | 无 (before=18, after=18) |
| headless | True |
| 可点击探针 | {'tab_click_to_task': True, 'tab_click_back': True, 'gem_click': True, 'breadcrumb_before': '全部', 'breadcrumb_after': '全部\n›\nf27::closure', 'gem_click_effect': True, 'ok': True} |
| 保护区未改动（public/.anchors/module ui） | True |
| 内存（前/后, MB） | 9578 / 9230 |
| 内部 deadline / 实测耗时 | 110.0 s / 17.216 s |

## 4. 未执行 / 阻断项

- **product-live** · 未执行 · 产品真实会话 / dev UI live / 共享核桥 —— 本叶按指令仅测静态 UI 服务 8779 与本地基线；不启动 dev、不跑产品 live、不碰共享核/桥 (counted_as_green=False)
- **external-window-observation** · 部分执行（页面标题维） · 全运行期外部观察者级无窗证明 —— 已用 EnumWindows 检查可见顶层窗口标题未出现 Homura-s-gun / Legacy anchors；未对浏览器进程全生命周期做独立外部观察 (counted_as_green=False)

## 5. 边界与产物

- 未启动 dev / 未跑产品 live / 未提交 git：dev=False · live=False · git=False
- 共享核/桥端口 [4096, 8770]：未触碰；UI 8779 = 任务给定的静态服务（非共享核/桥）
- 写面：test_reports/f37/hsg/h11/mdlt_entry_speed.json, test_reports/f37/hsg/h11/mdlt_entry_speed.md, test_reports/f37/hsg/h11/tools/**
- 产物：`D:\eureka_agent\test_reports\f37\hsg\h11\mdlt_entry_speed.json` · `D:\eureka_agent\test_reports\f37\hsg\h11\mdlt_entry_speed.md` · 基线页 `D:\eureka_agent\test_reports\f37\hsg\h11\tools\leaf_b_baseline\legacy_flat.html` · 脚本 `D:\eureka_agent\test_reports\f37\hsg\h11\tools\run_leaf_b_speed.py` / `D:\eureka_agent\test_reports\f37\hsg\h11\tools\leaf_b_baseline.py`

