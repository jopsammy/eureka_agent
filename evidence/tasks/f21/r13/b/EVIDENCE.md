# R13 Lane B（案2）证据索引 —— IDE 编辑器陈旧缓存（改动后点开文件显示改动前画面）

> 变更档：`.trae/documents/20261011_模块8_R13B_编辑器陈旧缓存.md`（模块8-20261011-02）
> 执行体：general subagent（R13 批 Lane B）；纪律：popper-sword-coding 六步 + rules-6 + 零 public/ + 不重启 dev
> 场景锚：dev vite 5173 / CDP 9333 / 核 4096；会话 `session_1791654234141_t185ukkd8`；目标文件 `sandbox/相对论速览.md`（中二版 5173B / md5 6820dca1…）

## 一、live 红复现（改前）

| 证据 | 文件 | 关键数据 |
|---|---|---|
| 红主轮 console | `repro_red_console.txt` / JSON `repro_red.json` | S3 非 active 无泄漏→S4b 点回 `v2_mark_in_ui=false`（仍是旧内容「终焉天启录」）→S5 对照 active 改盘 `v3_mark_in_ui=true`（证明 watcher/fs 链路活性，排除「链路死」解释）→S6 恢复 |
| 人类路径红 | `repro_reveal_console.txt` / `repro_reveal_red.json` | 点消息区 `role=link`（`D:\…`）→ toolbarPath 变 **`D:/…`（大写新键）** 显示**初版**（非中二版）＝缓存键大小写分裂 + 陈旧回放实锤 |

## 二、单测红先证（改前 RED → 改后 GREEN）

- RED 第一跑：`red_r13b_newtests.txt` —— 5 红锚全按预期失败：
  ① readFile 无第二次调用（缓存命中不重读）；② 非 active 帧丢弃 `v1≠v2-fs`；③ 双键并存 `2≠1`；④ reveal 不重读 `v1≠v2-reveal`；④b reveal.path 大写与缓存键分裂；⑤（守卫）fs 帧不误建缓存=绿（防过度修复）。
- GREEN 第二跑：`green_r13b_newtests.txt` —— 6/6 绿。

## 三、回归

| 面 | 文件 | 结果 |
|---|---|---|
| 模块8 全量 vitest | `regression_module8_full.txt` | 45 文件 / **323 passed**（含 e21/e25/r11gc2/m4s/w4 等既有断言） |
| 模块8 typecheck | `typecheck_r13b_m8.txt` | tsc --noEmit rc=0 |
| cherry renderer-browser idepanel 套件（dist 消费面） | `regression_cherry_idepanel_browser.txt` | 4 文件 / **30 passed** |
| dist 重建 | `r13b_build.log` | vite build exit=0（7.29s，index.js 525.91 kB） |

## 四、live 绿复测（修复后 + dist 重建 + reload）

- 器械自检：`reload_nav_console.txt` —— timeOrigin `1791654010446.7 → 1791656804795.8` + `nav_type=reload`（观测动作确实发生）；面板经 toggle 展开（`expand_panel_console.txt`、`toggle_diag_console.txt`）。
- 绿主轮：`repro_green3_console.txt` / `repro_green.json` —— summary 全绿：`S4_opened_path_is_target=true`、`S4_v2_mark_visible=true`、`S3_nonambient_no_leak=true`、`S5_control_v3_visible=true`；S6 磁盘恢复 md5 一致。
- 人类路径绿：`repro_reveal_green_console.txt` / `repro_reveal.json` —— 点消息区链接后 toolbarPath=`D:/…`（**已存在键**，不分裂）且 `v4_in_ui=true`（渲染头行 `[R13B_MARK_V4_reveal_023328]`＝磁盘真值）。
- 磁盘终态 = 原中二版（md5 `6820dca1ce313e2e6e182760cd5bc73a`，逐轮 S6/F 恢复校验）。

## 五、根因（file:line）

1. `modules/模块8_IDE协同面/src/IdePanel.tsx:369-373`（改前）`handleOpenFile` 缓存命中即 `setActiveFile` 返回，不重读磁盘；reveal 链路 `:337-341` 同险；`openDiffEntry.openCurrent` `:600-650` 同链。
2. `IdePanel.tsx:299-307`（改前）`onFsEvent` 仅 `frame.path === activeFile` 时刷写 → 已打开非 active 文件的内容帧被丢弃（主进程 `idePanelBridge.ts:39-51`+`fileViewGuard.ts:59-91` 已推送带 content 的帧）。
3. 缓存键大小写分裂：`requestJump` 归一 `D:\→D:/` 保持大写盘符 + `openFile` 以原样路径为键 ⇒ `D:/…`（reveal 建立、停留初版）与 `d:/…`（树建立、被 fs 刷新）双键分叉。

## 六、修复（模块8 src，最小侵入）

- `idePanelStore.ts`：新增 `findIdeFileKey`（大小写不敏感键查找）；`openFile` 变体键合并（保留首键）；`closeFile/setActiveFile` 键收口；新增 `refreshFileContent`（fs 帧刷新任意已打开文件，不抢 active，未打开 no-op，oversize 排除）；`requestJump` 键形态对齐已存在键；新增 `isFileDirty` 守卫。
- `IdePanel.tsx`：`onFsEvent` → `refreshFileContent`（全缓存面）；`handleOpenFile` 缓存命中仍 readFile 磁盘核对（oversize/dirty 守卫，读失败降级保缓存）；reveal「已打开」分支并入 `handleOpenFile`（单源）。

## 七、残余（登记）

- oversize（>2MB）缓存命中不重读（stat-only 无全文；保持原语义）。
- fs 帧契约无 mtimeMs/size（`public/schema` 冻结），`refreshFileContent` 不更新两字段（refChip 快照时间戳可能滞后于内容刷新）。
- unlink 帧不清理已打开缓存（原行为保持）。
- 历史分裂键的合并发生在「下一次打开/帧刷新」，非后台批处理（可接受——用户可见路径全治愈）。
