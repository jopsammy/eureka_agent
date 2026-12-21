# D8（B4-i18n）· 更新相关文案清理 —— 证据小结

> 执行：f30 收尾批 i18n 令牌链第一段（2026-10-19）。写面 = `src/renderer/src/i18n/**`（12 文件）。
> 背景：D7（B4-非 i18n）已移除三处 `UpdateAppButton` 挂载并禁用 `AppUpdater`（`UPDATES_DISABLED = true`）。
> 工具：`../d8/i18n_usage_audit.py`（key 引用审计，renderer+main 全 src 文字引用：`'k'` / `"k"` / `` `k` ``）。

## 1. 死键删除（`遗留的更新文案 key` → 删）

| # | key | 依据 | 处置 |
|---|---|---|---|
| 1 | `settings.about.checkingUpdate` | 0 引用（153 文件全 src 审计；旧 UI 遗留） | **删除**（3 主 locale + 9 translate = 12 文件） |
| 2 | `message.upgrade.success.title` | 0 引用（旧升级成功弹窗遗留） | **删除**（12 文件） |
| 3 | `message.upgrade.success.content` | 同上 | **删除**（12 文件） |
| 4 | `message.upgrade.success.button` | 同上 | **删除**（12 文件） |

- 删除实例合计 **48 key-instances**（4 key × 12 文件）；`message.upgrade` 父子节点随删只剩空壳 → 整对象删除。
- 删除保持 zh-cn `i18n:check` 字典序约束（删除不改变键序；排序审计前后违例集合一致）。

## 2. 存活键（`删不掉的` → 保留 + 记录；均无 cherry 品牌内容）

| key（族） | 仍被引用处 | 处置/理由 |
|---|---|---|
| `button.update_available` | `hooks/useUpdateHandler.ts`（通知模板，live）；`pages/home/components/UpdateAppButton.tsx`（组件已无挂载 = **D7 遗留死件**） | 保留（键仍 live）；组件死件登记 → 残余观察 |
| `update.title/message/later/install/noReleaseNotes/saveDataError` | `components/Popups/UpdateDialogPopup.tsx` | 保留（弹窗仍被 About 页 `update.downloaded` 分支引用；文案中性无品牌） |
| `settings.about.checkUpdate.available/label`、`settings.about.downloading`、`settings.about.updateAvailable/updateError/updateNotAvailable` | `pages/settings/AboutSettings.tsx`、`hooks/useUpdateHandler.ts` | 保留（About 页更新区仍挂载——结构性移除不在本批写面）→ **闸门项 A** |
| `settings.general.auto_check_update.title`、`settings.general.test_plan.*` | `AboutSettings.tsx`（开关/测试计划） | 保留（同上，闸门项 A 协同） |
| `appMenu.releases` | `src/main/services/AppMenuService.ts`（macOS 菜单，live） | 保留（主进程面；其外链 `github.com/CherryHQ/...releases` 在 src/main → 残余观察） |

- **未做「中性/空处理」的说明**：逐键核查后，存活键的值**均无 cherry 品牌/更新源指向**（纯中性更新文案），且删除会破坏仍挂载 UI 的显示（空按钮/裸 key）。故「删不掉的」一律**保留 + 记录**，不置空；结构性处置归闸门项 A（真实阻塞上报）。

## 3. 附带（同批 i18n 顺带处理，D9 范围）

`settings.about.{careers,contact,enterprise,feedback,releases,website}` + `docs` 顶层对象 = 组件链清理后死键 → 随 D9 删除（7 对象 × 12 文件 = 84 key-instances）。见 `../d9/apply_report.json`。

## 4. 闸门项（A）

**About 页更新区（检查更新按钮 + 自动更新开关 + 测试计划 + 更新弹窗）仍在挂载**，D7 断言未覆盖（其 15 项断言 = electron-builder/dev-app-update/AppUpdater/三挂载点）。C-U「无更新入口/弹窗」在 renderer 侧因此**未完全闭合**——本批不擅动结构（禁改逻辑行为），呈上级裁决：D7 追加移除 or 后续批。
