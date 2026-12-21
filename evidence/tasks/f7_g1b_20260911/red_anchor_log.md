# F7 G-1b 反向红锚记录（故意不配 asarUnpack/extraResources 的构建取证）

> 时间：2026-09-11；构建机：Windows 10.0.26200，electron-builder 26.8.1，Electron 41.2.1。
> 红态配置：`electron-builder.yml` 摘除 `@parcel/watcher` asarUnpack 行与模块9 host extraResources 段
> （全程留 `.g1b-bak` 备份，取证后字节级还原，绿构建重建）。
> 另尝试 `smartUnpack: false` 裸风险形态——**electron-builder 26.8.1 已移除该配置项**（schema 校验拒绝，
> 报错留痕），裸形态无法经配置构造，转而用 mini-asar 探针取证底层事实。

## 红锚 R-A：host bundle 未随包（成立，真风险）

红态 `electron-builder --dir`（exit 0）产物断言（build_assert.py pack-check red 实测输出）：

```
[PASS] win-unpacked 产物目录存在
[PASS] resources/app.asar 存在
[FAIL] 红锚：app.asar.unpacked 内无 watcher.node（.node 被封入 asar）   ← 见 R-B 证伪说明
[PASS] 红锚：app.asar 内含 watcher.node 条目 —— asar_contains=True
[PASS] 红锚：resources/watcher-host 缺失（fork 入口未随包）
```

风险传导实测（fork_probe_main.js，Electron 41.2.1 主进程，fork 红构建中不存在的
`resources/watcher-host/watcherHost.js`）：

```
ERR_MODULE_NOT_FOUND: file:///.../win-unpacked/resources/watcher-host/watcherHost.js
FORK_EXIT code=1 spawned=true
```

结论：**不配 extraResources → fork 入口缺失 → 子进程 spawned 后立即 exit 1（显性失败，看门狗可捕获）**。
此红锚成立：extraResources 是打包链的硬需求，不是可选项。

## 红锚 R-B：watcher.node 困于 asar（推演被工具链证伪——如实登记）

预期红形态「.node 封入 asar → 加载失败」**未显形**，三层实证：

1. **electron-builder 26.8.1 隐式自动 unpack 兜底**：红构建产物中
   `app.asar.unpacked/node_modules/@parcel/watcher/build/Release/watcher.node` 实际存在
   （不配 asarUnpack 也被自动 unpack）。
2. **Electron 41.2.1 asar 补丁对 .node 透明**：红构建上 `ELECTRON_RUN_AS_NODE` 下
   `require('.../app.asar/node_modules/@parcel/watcher')` → `LOAD_OK keys=writeSnapshot,getEventsSince,subscribe`。
3. **mini-asar 探针**（asar_dlopen_probe.js，@electron/asar 3.4.1 封包 watcher.node）：
   `ASAR_INTERNAL_LOAD {"ok":true}` vs `PLAIN_FS_LOAD {"ok":true}` —— process.dlopen 可直接
   从 asar 归档内加载 .node。同时顺带实证 **N-API 兼容（R3）**：watcher.node（napi v3）在
   Electron 41.2.1 内嵌 Node 24.14.1 下加载成功、导出符号齐全。

修正后结论：该风险的现实形态不是「不配必炸」，而是「**依赖隐式自动 unpack + Electron 版本 asar
能力的双重隐式兜底**」——显式 asarUnpack 行的价值 = 把行为钉成显式（防工具链升级/布局漂移吃掉
兜底），而非补救确定性翻车。yml 注释已按此实证改写。

## 附带实证：utilityProcess fork asar 内入口（P-5 推演证伪）

fork_probe_main.js 对照（同 mini-asar，内含 child.js 打印 CHILD_ALIVE）：

```
=== PLAIN ===  FORK_SPAWNED / CHILD_OUT CHILD_ALIVE / FORK_EXIT code=0
=== ASAR  ===  FORK_SPAWNED / CHILD_OUT CHILD_ALIVE / FORK_EXIT code=0
```

**utilityProcess.fork 对 asar 归档内 JS 入口在 Electron 41.2.1 上成功**——增强B P-5
「utilityProcess 无 asar 补丁（推演待实证）」证伪。设计档（v3 §十-1 / 增强B B1.3 P-5）
相应条目可由主线程按本实证修订（本 subagent 不改已定稿文档）。

## 环境排障留痕（复跑必需）

1. `electron-builder --dir` 在本机的硬阻塞 = Go app-builder rcedit 命令下载 legacy
   winCodeSign-2.6.0.7z → 7za 解包遇 darwin 符号链接 → 客户端无 SeCreateSymbolicLinkPrivilege
   → 每次重试换 hash 暂存目录重下，永不命中。
2. 解法：手工把任一完整暂存目录（含 rcedit-x64.exe / windows-10/x64/signtool.exe）robocopy 为
   `%LOCALAPPDATA%\electron-builder\Cache\winCodeSign\winCodeSign-2.6.0\`
   （Go CheckCache 命中即跳过下载解包）。本机已铺好，后续构建直接可用。
3. `CSC_IDENTITY_AUTO_DISCOVERY=false` 用于跳过签名（--dir 形态签名步骤的 winCodeSign
   再下载警告为无害噪音，exit 0）。
4. 本机安全层拦截向 sandbox 写入 .exe（rcedit 副本被拒）；向 cherry/dist 写 .node 未拦。
