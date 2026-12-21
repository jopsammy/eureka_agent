# 协同通告 · 模块12 TS6133 阻塞 PKG 规范构建门

> 发出方：F702 面-A · 1-01a PKG 执行叶
> 发出时间：2026-11-25 · run=`test_reports/f702/pkg/20261125T_faceA_101c/`
> 性质：**跨线协同通告**（非改码请求，非越界）——登记证据 + 请求事项 + 影响面 + 不变量。

---

## 一、证据（可复现）

| 项 | 值 |
|---|---|
| 失败命令 | `npm run build:unpack`（= `dotenv npm run build && electron-builder --dir`） |
| 失败环节 | `npm run typecheck` → `typecheck:web`（`tsgo --noEmit -p tsconfig.web.json`） |
| 报错原文 | `../modules/模块12_集群树可视化/src/view/ClusterTreeNode.tsx(41,3): error TS6133: 'canTerminateLifecycle' is declared but its value is never read.` |
| 文件 / 行 | `modules/模块12_集群树可视化/src/view/ClusterTreeNode.tsx` **第 41 行**（`canTerminateLifecycle,`，未使用的导入项） |
| 文件 mtime | **2026-11-18 12:31:31**（早于本轮 F702 执行，非本轮引入） |
| 文件 size | 16667 B |
| 复现证据 | `test_reports/f702/pkg/20261124T_faceA_build01/evidence/build_unpack.log`（`typecheck:web exited with code 2`） |
| 退出码 | `build:unpack` rc=1（`typecheck:node`=0、`aicore`=0，仅 web red） |

## 二、为何不在面-A 写面

- 该文件属 **`modules/模块12_集群树可视化`**（W1-β / f27 线，R15 W2-E2 相关注释在案）。
- 面-A 写面白名单**不含** `modules/模块12/**`；面-A 红线：**不改 cherry 源、不改 public、不代写他线产品码**。
- 故本叶**只登记、不修**（避免越界改他线产品码）。

## 三、请求事项（给模块12 owner）

1. 清理未使用导入：`ClusterTreeNode.tsx:41` 的 `canTerminateLifecycle`（若确为死导入，删除；若本应使用，补接线）。
2. 修后请跑 `pnpm typecheck:web` 自证 web 分片转绿（可贴输出）。

## 四、影响面

- **PKG 规范门**：`npm run build:unpack`（含 typecheck:web）**无法通过** → 当前安装产物仅经 gate-bypassed 路径（`electron-vite build` + `electron-builder --dir -c.npmRebuild=false`）取得。
- **4-02 发行**：签名/干净机发行若走规范 `build:unpack`，同样被此 typecheck 门阻塞。
- **不阻塞**：1-01a 结构可复现（已 PASS/结构口径）、1-01c 运行时冻结（已证 /healthz 200）；但 1-01 **整体闭合**受此门影响。

## 五、不变量（本通告承诺）

1. **不代写**：面-A 不修改 `modules/模块12/**` 任何文件。
2. **不越界**：不修改 cherry 源 / `public/**`；不重启共享核/桥。
3. **不静默**：证据与影响显式登记；待模块12 owner 修后，面-A 复跑 `npm run build:unpack` 复核（不在本通告内宣称已修）。

> 归属：模块12 线（W1-β / f27）。本通告仅登记协同事项，闭合由该线负责。
