# H-10 · 宝石星座 + 四视图 UI

只读前端：**不接产品运行时、不写 public/.anchors、不跑 live**。数据全部来自 H-09
导出的 `data/snapshot.json`；UI 不计算 fold / root / state / meaning / action。

## 技术栈

| 层 | 选型 | 说明 |
|---|---|---|
| 页面 | 静态 `index.html` + `styles.css` | 无框架、无构建、无外部字体/CDN |
| 逻辑 | 原生 ES modules（`src/*.js`） | `state.js` 状态机、`scene.js` 纯场景、`layout.js` 确定性布局、`dom.js` DOM 适配、`main.js` 入口 |
| 运行时依赖 | **无** | `package.json` 仅声明 `"type": "module"`，无 dependencies |
| Node | 仅测试用 | `node --test` 纯逻辑/渲染函数测试；不建 vite/webpack |
| Python | 导出 + 本地静态 harness | `test_reports/f37/hsg/h10/tools/export_snapshot.py`、`ui/serve.py`（stdlib） |

## 生成 snapshot

```powershell
python test_reports/f37/hsg/h10/tools/export_snapshot.py
```

- 调用 **H-08** `core.fold_epoch.ConstellationFolder`（根由 H-07a `MerkleDAG` 产生）
  折叠确定性 fixture；
- 调用 **H-09** `views.registry.build_view` 生成五视图（`ViewGraph.to_dict()`）；
- 调用 **H-09** `signal_api.push.push` 生成 `pre_closure` 卡；
- 原样写入 `ui/data/snapshot.json`（固定时间戳，重复导出字节一致）。

字段：`constellation`（clusters/state/root/proof_ref/epoch）、`views`（五视图）、
`push`（完整 PushCard）、`ui`（默认视图/缩放、hot_keys、critical/conflict keys、预算计数）。

## 本地打开 / 运行

浏览器禁止 `file://` 页面 fetch 本地 JSON，请用本地静态服务器：

```powershell
python modules/模块13_Homura-s-gun锚点契约/ui/serve.py
# 打开 http://127.0.0.1:8779/
```

`serve.py` 只监听 `127.0.0.1`、无外部依赖、`Cache-Control: no-store`（重新导出后刷新即可）。

## 交互

- **默认宝石星座**：簇=星团、锚点=宝石；颜色=状态、大小=影响、亮度=覆盖、脉冲=变化；
- **语义缩放**：远=簇 / 中=热锚点+异常 / 近=单宝石 + 卡 + 证明（不一次性铺开）；
- **五视图标签**：星座（默认）/ 任务 / 证据 / 时间 / 责任；
- **点击下钻**：簇 → 成员 → claim/evidence/root（右侧详情卡）；返回按 trail 回退；
- **高亮**：冲突（虚线环）、回滚纪元（点线环 + rollback 边）、关键簇；
- **空态**：无节点时显示「当前无簇」；**超预算**：显示 H-09 的「还有 K 个」原文；
- **视图错误态**：视图缺失或数据结构异常时清空旧画布并显示「视图不可用：&lt;kind&gt;」，切回可用视图即恢复；不抛未捕获异常；
- 键盘：`1–5` 切视图、`+ / -` 缩放、`Esc` 返回、`0` 回到远景。

## 测试

```powershell
python test_reports/f37/hsg/h10/tools/run_h10.py
```

一次跑：确定性导出 + 源一致性（snapshot vs H-08/H-09 重建）+ 静态 HTML/JS 审计 +
fixture 计数 + `node --test`（27 项）+ 红先证两跑（27 案）+ 本地静态 harness +
有界性能探针。证据写入 `test_reports/f37/hsg/h10/`（`summary.json` / `red_first.json` /
`node_tests.txt` / `static_check.json` / `selfcheck.json` / `perf.json`）。

纯前端测试也可直接跑：

```powershell
node --test test_reports/f37/hsg/h10/tests/state.test.mjs test_reports/f37/hsg/h10/tests/scene.test.mjs
```

## 边界

- 真实浏览器 DOM / 双通道 / live 归 **H-11**；本叶只做静态 HTML 解析与纯函数测试。
- 不修改 `core/**`、`views/**`、`signal_api/**`、`validators/**`，不写 `public/`、`.anchors`。
- 不宣称 W5 / F37 闭合。
