# D1 (W4-07) · P0 取证 — 去 4096 暗路 + fail-closed

> run = `20261125T172608Z`；叶 = D1；文件 = `EurekaAgentService.ts`(EAS, 10198 行 post) + `OpenCodeKernelManager.ts`(OCM, 1051 行，未改)。
> 静态可复算：`p0/static_4096_and_consumption.txt`（由 `p0_static.py` 生成）。

## 1. 4096 出现点分类（活 / 死）

### EAS（post 改动，9 处：**0 活暗路**）
| file:line | 判定 | 说明 |
|---|---|---|
| EAS:12 | 死（注释） | 历史 invoke 通路注释 |
| EAS:4105 | 死（容量常量，非端口） | `GATE_CHILD_NEGATIVE_CACHE_MAX = 4096` |
| EAS:8177 | 死（注释） | `:4096 先例` 历史说明 |
| EAS:9696 | 死（注释） | 变更档子件③历史引文 |
| EAS:9698/9700/9706 | 死（注释/文档串） | D1 解析器注释（描述"不回落 4096"） |
| EAS:9711 | 活（fail-closed 错误串） | resolver 拒绝时抛「不回落 4096」——**非连接/非默认** |
| EAS:9888 | 死（注释） | 函数入口解析注释 |

- **结论**：`?? 'http://127.0.0.1:4096'` 静默默认已删除；`LIVE_DARKPATH_COUNT = 0`（见 §3）。
- 注：改前唯一活暗路 = 旧 EAS:9697 `process.env.EUREKA_KERNEL_BASE_URL ?? 'http://127.0.0.1:4096'`（D-pre 已证）。

### OCM（20 处：全部注释 / 非端口 / 身份字面量 / 合法单探，**未改**）
- 注释/文档：4/36/40/55/74/218/220/247/330/348/380/381/660；错误文案：274/387/394/398/716。
- **457/459**：`EUREKA-4096` = 身份谓词暗号字面量，**不是端口**。
- 端点解析 = `kernelPort()`→lease 健康校验→canonical 4096 单次身份探测→fail-loud；prokaryon 后端缺/空 `EUREKA_KERNEL_BASE_URL` → fail-closed 抛错（380-398）。**已达标，本叶只读核对。**

## 2. `KERNEL_MIRROR_BASE_URL` 消费点（D-pre 报 8195/9806/9864/9902/9912；post 重定位为函数内 baseUrl）

| 消费点（post 行） | 函数 | 消费 endpoint |
|---|---|---|
| EAS:8194 | `childrenOfKernelSession` | `/session/:id/children` |
| EAS:9856 | `listKernelSessionsLegacy` | `/session?limit=` |
| EAS:9889 | `listKernelSessionsFromKernel` | `/api/session?...`(v2 分页) |
| EAS:9954 | `listKernelSessionsHotFromKernel` | `/api/session?limit=200` |
| EAS:9966 | `fetchKernelSessionFromKernel` | `/session/:id` |

- 全部改为**函数入口 `const baseUrl = requireKernelMirrorBaseUrl()`**（定义 EAS:9707），单源解析、无旁路；`KERNEL_MIRROR_BASE_URL` 常量已删除，残留仅注释。**≥5 点同源成立。**

## 3. 三输入解析——当前（改前 vs 改后）

| env 输入 | 改前（暗路，RED 实证） | 改后（fail-closed，GREEN 实证） |
|---|---|---|
| 未设 | 回落 `http://127.0.0.1:4096`（静默）；`listKernelSessionsFromKernel` 经 mock 成功返回 `[]`（RED：`resolved`） | 抛 `EUREKA_KERNEL_BASE_URL 未设置或为空`；**零请求**；`rejected++` |
| 空串 `'   '` | 取值 `'   '`（脏值，非 4096）→ 拼成 `'   /api/…'` 仍发请求（RED：`resolved`，urls=1） | 抛错（trim 后空）→ fail-closed；零请求；`rejected++` |
| 非法 `'not-a-url'` | 取值 `'not-a-url'` → `'not-a-url/api/…'` 发请求（RED） | `new URL` 失败 / 非 http(s) → 抛错；零请求；`rejected++` |
| 合法 `http://127.0.0.1:4555` | base=4555，命中（GREEN 同态） | 规范化（trim + 去尾 `/`）→ 命中；`succeeded++` |

## 4. 现有 fail 行为与计数器现状（改前）
- EAS：无计数器、无 fail-closed；env 未设静默 4096（唯一暗路）。
- OCM：prokaryon 后端 fail-closed（380-398）；无「基址解析」计数器。
- 改后：新增 `requireKernelMirrorBaseUrl()` + `__get/__reset/__resolveKernelMirrorBaseUrlForTest`（计数器 `rejected`/`succeeded`），命名沿用仓内 `__getKernelBusyMirror…ForTest` 风格。

## 5. 复算命令
见 `commands.txt` §A（静态）/§B（单测 RED/GREEN）。原文件 sha256 重建校验见 `p4/integrity.md`。
