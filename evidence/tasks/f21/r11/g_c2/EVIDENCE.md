# F21 R11 G-C2 红先证与回归证据索引

> 变更档：`.trae/documents/20261010_模块8_R11会话改动缓存与轮次diff.md`（模块8-20261010-02）。
> 调研依据：`../r11_perf_report.md` 案2 + 登记档 §2.5/2.6。本批零 dev 启动、零活测（通道 B 归收口批）。

## 红先证两跑（RED=改前 / GREEN=改后）

| 文件 | 内容 |
|------|------|
| `red_module8.txt` | 模块8 三套改前跑：**r11gc2SessionDiffCache 6/6 红**（无 loading/重挂清单丢/切会话残留/无 revalidate/无轮分组/无合并入口——每例红因即判据文案）+ r11gc2DiffRounds、r11gc2RoundNav 两新模块 collect 红（模块不存在） |
| `red_cherry.txt` | cherry `idePanelIpc.r11gc2.test.ts` 改前跑：**2 failed / 3 passed**——TTL 窗内陈旧断言红（改前无缓存恒真值重算返回 deleted）+ TTL seam 导出缺失红；fs 标脏/错误不缓存/零契约锚 3 例绿（正控制——证判据方向非恒真） |
| `green_module8.txt` | 模块8 三套改后跑：**17/17 passed**（6+5+6） |
| `green_cherry.txt` | cherry 改后跑：**5/5 passed** |

## 判据明细（对照任务书 a-f）

- **a) 二次打开同会话清单**：卸载重挂 → 清单即时在场（store 缓存）且 sessionDiff 调用数=1（RED=改前 diffResult 本地态随卸载丢失）。
- **b) loading 态在场**：点击后结果未回 → `ide-panel-diff-loading` 骨架在场；在飞重复点击不重发（1 笔）；放行后清单替代 loading。
- **c) 换文件回来（组件级变体）**= a 的卸载重挂命中 store；另钉 sessionId 切换旧清单不残留（RED=改前残留）。
- **d) 陈旧缓存重挂 revalidate**（30s 门槛；新鲜缓存零 IPC）。
- **e) 轮分组**：3 文件 mtime 跨 2 轮 + 1 deleted → 2 轮组头 + 未知尾组；最新轮默认展开、旧轮折叠可点开。
- **f) 跨文件导航**：IdeDiffView 边界移交（末处 next → onNavOverflow 不调 monaco；首处 prev 同；中部正常 goToDiff；**单文件模式现状保持负向钉**）+ IdeDiffRoundView 2 文件轮流转（0→1、1→0 环回、× 退出）+ 整轮合并看入口（data-file-count + 「第 1/2 文件」指示）。
- **fs 标脏**：watcher 帧 root 命中 → 缓存失效 → 真值重算（deleted）；TTL=0 → 恒重算；错误不缓存；payload 零契约锚（非字符串 → INVALID_PAYLOAD）。

## 回归与 typecheck

| 文件 | 内容 |
|------|------|
| `regression_module8_full.txt` | 模块8 全量：**42 文件 / 314 测试全绿**（G-C1 基线 39/297 + 本批 +3 文件/+17 测试） |
| `regression_cherry_idepanel.txt` | cherry main idepanel 全目录：**30 文件 / 318 测试全绿**（基线 29/313 + 本批 +1/+5） |
| `typecheck_module8.txt` | 模块8 `tsc --noEmit`：EXIT 0 |
| `typecheck_cherry_node.txt` | cherry `tsgo --noEmit -p tsconfig.node.json --composite false`（typecheck:node 同款）：EXIT 0 |

既有红登记：无（零新增；Markdown.test 9 红属 cherry renderer 域不在本批回归面）。

## 轮边界源选择与理由（任务书「先探明哪个源零契约可得」）

- ① cherry 消息时间轴 → **不可得**（消息在渲染层 redux/Dexie；模块8 唯一通道 = idePanelHost
  host-dep 注入，`idePanelHost.ts` 不在本组允许改动面）；
- ② contextBus affectedFiles → **不可得**（`Ec7AffectedFile` 无时间/会话字段）；
- **采用**：既有 readFile IPC `stat.mtimeMs`（零契约）× 时间窗聚类（`DIFF_ROUND_GAP_MS=10min`
  标定口 [V]）；deleted/不可读 → 时间未知尾组（不伪造）；K≤1 优雅降级平铺。
- ⚠️ 任务书前提勘误：「sessionDiff 条目自带 mtimeMs」与契约事实不符（SessionDiffChangedEntry
  = {path,kind}，additionalProperties:false，零契约禁改）⇒ 渲染层逐条补采（并发 ≤8、≤50 条）。
