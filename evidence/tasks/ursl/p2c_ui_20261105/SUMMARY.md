# URSL P2c 一等撤销 UI —— 执行证据摘要（2026-11-05）

> 三值：**本批执行态完成；P2c / U3–U8 呈现面 / URSL 整体 = 未闭合**（待桥端点 + GN-004 + G2）。本文件不代 GN-004、不代人类签收。

## 一、范围与写面

| 项 | 路径 |
|---|---|
| 入口 + 收据面板 | `cherry-studio-v1.9/src/renderer/src/pages/home/Messages/MessageMenubar.tsx` |
| 意图构造 / 传输 / 收据投影 / hook | `cherry-studio-v1.9/src/renderer/src/hooks/useMessageOperations.ts` |
| i18n（仅 `messageMenubar.eureka.undo.*` 追加） | `.../i18n/locales/{zh-cn,en-us,zh-tw}.json` |
| browser-mode 测试（12 例，2026-11-05 P0-1 迁出 cherry） | 本目录 `MessageMenubar.ursl.p2c.test.tsx`（cherry 副本已删除） |
| 证据 runner | 本目录 `vitest.p2c.config.ts` / `red_first.py` / `self_check.py` |
| 变更档 | `.trae/documents/20261105_模块0_URSLP2c一等撤销UI.md` |

未写：`public/**`、模块0/3/14、`current-note.md`、S5 四锚、F28/F38 既有代码。未起 dev、未碰共享核/桥、未 git。

## 二、UI 入口

- `more-menu` → `撤销` 子菜单：
  - `撤销上一回合`（默认 `turn`）
  - `撤销此消息`（`kind=action` + `scope.kind=action` + 核消息 id）
  - `撤销到检查点…`（`kind=action` + `scope.kind=checkpoint` + `{seq,root}`）
  - `撤销选区…`（`kind=sparse` + `scope.kind=selection` + 非空 `paths`）
  - `撤销上一回合（抢占优先）`（`policy.priority=preempt`）
- `重做上次撤销`（`kind=redo` + `scope.kind=action` + 上一 `receipt_id`，`mode=branch`）
- `恢复到安全点`（`RecoveryIntent`，`target=last_safe`，`authority=human`，`reason=operator`）
- 所有撤销/重做/恢复动作先经 `Modal.confirm` 显式确认（显示 scope label）；`preempt` 经专门菜单项写入 `policy.priority=preempt`。
- 机判锚：`data-eureka-undo="menu"`、`data-eureka-undo-scope`、`data-eureka-undo-priority`、`data-eureka-undo-redo`、`data-eureka-recovery`、`data-eureka-undo-dialog`。

## 三、收据面板（不重算语义）

呈现字段（原样投影，不做 verdict 重算）：

- `verdict / status / coverage / receipt_id / target{seq,root,coverage}`
- `applied / conflict / skipped / residuals / undecidable`
- `cancelled / preempted`
- `RecoveryReceipt`: `quarantine / rto_ms / sa`
- `OUT_OF_SCOPE`：非空时渲染独立区块 `data-eureka-undo-out-of-scope="1"`，容器带 `data-eureka-undo-out-of-scope-count`；文案明确「原理上不可覆盖：未承诺撤销，也不阻断本次撤销」。**不伪装成 complete。**
- `BlockedOutcome`：独立终态面板 `data-eureka-undo-blocked="1"` + `reason`；不与 receipt 混用。

## 四、接线方式

```
MessageMenubar (menu)
  → useUrslUndoActions (useMessageOperations.ts)
    → buildUrslUndoIntent / buildUrslRecoveryIntent   (DTO only)
    → POST {bridgeBaseURL}/api/session/:sid/undo|recovery
      → (期望) 模块0 桥 → URSL 编译器/执行器 → Receipt/BlockedOutcome
    → toUrslReceiptView / extractUrslBlocked          (projection only)
  → UrslReceiptPanel / UrslBlockedPanel
```

- 渲染层**不**计算 τ/R/D(R)/verdict，**不**回滚文件/会话；只发 intent、只投影收据（UM-3/UM-4）。
- 无 base URL / 无 session / 网络失败 / 响应非法 → 不伪造收据，直接 toast 失败。
- `BlockedOutcome` 是可审计终态，UI 显示原因，不当作产品失败。

## 五、测试与红先证

| 项 | 结果 | 证据 |
|---|---|---|
| browser-mode GREEN | **12 passed / 1 file** | `green_after_move.txt` |
| 红先证 RED（反事实断言） | **6 failed / 12 tests**（rc=1） | `red_output.txt`、`red_first.json` |
| 红先证 GREEN（正向断言） | **12 passed**（rc=0） | `red_first.json` |
| 器械自检 | **PASS**（collect=12 / green=12 passed / red>0 failed / 锚点全在 / cherry 副本不存在 / 临时文件已清 / public 指纹清单在盘） | `self_check.json` |
| i18n | `pnpm i18n:check` rc=0 | `commands.txt` |
| biome | 6 文件 `biome check` rc=0 | `commands.txt` |
| eslint | 3 个 TS/TSX 文件 rc=0 | `commands.txt` |
| typecheck:web | rc=2，但错误仅 `R2C1DetailSafe.r2c1.test.tsx` 的既有两个导出缺失（与本批文件无关） | `commands.txt` |

> 红先证覆盖：OUT_OF_SCOPE 分离投影、BlockedOutcome 独立、面板 OUT_OF_SCOPE 区块、residuals 与 OUT_OF_SCOPE 分区，以及真实菜单 `/undo` `/recovery` 端点断言与 turn intent 形状。
>
> **P1-4 真实菜单行为（2026-11-05）**：迁移后文件追加 2 例——渲染真实 `MessageMenubar`，点击 `[data-eureka-undo="menu"]` 子菜单项 → `Modal.confirm` → mock fetch 捕获 `POST /api/session/ses_ui/undo`（intent `kind=action` / `scope.kind=turn` / `policy.priority=normal`）与 `POST /api/session/ses_ui/recovery`（`RecoveryIntent`：`target=last_safe` / `authority=human` / `reason=operator`）。非源码 grep 冒充。

## 六、公共契约指纹（未改证明）

`self_check.json.public_manifest` 记录 `public/schema/undo/**` 11 个文件的 MD5（10 schema + CHANGELOG）。本批未对 `public/` 发起任何写操作（工具路径同时受 deny 规则约束）。

## 七、未闭合 / 闸门

| # | 项 | 性质 | 处置 |
|---|---|---|---|
| P2C-O1 / G-P2C-1 | 桥无 `POST /api/session/:sid/undo|recovery` | 真实运行断链 | 见 `gate_package.md`；交 f28 WP2 / 模块0 owner |
| P2C-O2 / G-P2C-2 | ~~`vitest.config.ts` browser include 未登记本测试~~ | **已解（P0-1 移出 cherry）** | 测试改由本目录 `vitest.p2c.config.ts` 绝对 include + `server.fs.allow` 运行；cherry 副本已删除，不再需要 A 组 include 登记 |
| P2C-O3 | live MDLT 未执行 | 前置 BLOCKED（无桥端点） | 端点就绪后按 MDLT v2 前置门执行 |
| P2C-O4 | 最近 `receipt_id` 仅当前组件实例内（redo 不跨实例/reload） | UI 投影缓存 | 后续统一 receipt store |

**结论**：P2c UI 入口/收据面板/传输边界 = 本批执行态完成；**P2c / URSL 整体未闭合**，live 未执行且不报假绿。
