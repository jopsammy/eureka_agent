# f28 C8 · messageMenubar.eureka i18n 回退冒烟（live smoke）

> 窗口：2026-11-06 23:20（本地），dev-45 真实渲染层（CDP 9378 / vite 5218）。
> 边界：只做回退最小口径，不扩面；未改产品码。

## 方法

HOME chat（`#/`）当前为空 topic，无 message menubar 节点可选；改用**真实 renderer i18n 模块**（Vite dev 动态 `import('/src/i18n/index.ts')`）在页面内实测三语 key 解析，并静态核对三份 locale 文件的 `messageMenubar.eureka` 顶层 key。

## 结果：PASS

| 项 | zh-CN | en-US | zh-TW |
|---|---|---|---|
| `messageMenubar.eureka.compact` | 压缩会话 | Compact conversation | 壓縮對話 |
| `messageMenubar.eureka.failed` | 操作失败 | Operation failed | 操作失敗 |
| `messageMenubar.eureka.fork` | 分叉会话 | Fork session | 分叉會話 |
| `messageMenubar.eureka.revert` | 回滚到此处 | Revert to here | 回滾到此處 |
| `messageMenubar.eureka.undo` | 子树可解析（`undo.title` 等） | 同 | 同 |

- 三语 locale 顶层 key 均 = `[compact, failed, fork, revert, undo]`。
- 无 Missing key；语言最终恢复 zh-CN。

## 证据

- `c8_i18n_live.json`（机器可读：逐语言逐 key 的 value / missing / undo 子树类型）
- 复跑：`python test_reports/f39/w7/live_20261105/probe_f28_c8_final.py`

## 未做 / 限制

- 未打开 HOME message menubar 的 eureka 下拉菜单（空 topic 无消息节点）；菜单级 UI 证据需先有含消息的 HOME topic。
- 未扩面到 undo 回执/对话框的完整渲染。
