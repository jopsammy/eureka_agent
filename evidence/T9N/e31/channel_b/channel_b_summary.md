# E31 通道 B 补跑汇总（T9-O 收尾 dev 窗口，2026-09-30 04:33~05:0x）

## 判定总表

| 腿 | 版本 | 结果 | 关键产出 |
|---|---|---|---|
| 主活测（reload→包A→成功提交→注入→包B） | v3 `test_reports/f13_e31_live.py` | **部分 PASS** | 成功三值真值全绿 + 包A 未提交态 + 8 包 schemaVersion=1.6.0；失败腿未达（见下） |
| 等流静止后重试 Enter | v4 `channel_b/f13_e31_channel_b_failleg.py` | FAIL | 流静止（messageCount=11 稳定）后 Enter 仍无 intent |
| 发送钮 click 直击 | v5 `channel_b/f13_e31_channel_b_clickleg.py` | FAIL | **发送钮 aria-disabled=true / not-allowed / tabIndex=-1**——click 无 intent（L428 短路） |
| CDP Input.insertText 真实输入管线 | v6 `channel_b/f13_e31_channel_b_v6.py` | FAIL | DOM 值 19 字符在、钮仍锁 → inputEmpty 假设首次受挫；设置顶层页自愈无效 |
| 设置子页挂载自愈 | v7 `channel_b/f13_e31_channel_b_v7.py` | FAIL | `#/settings/api-server` 导航未解锁 |
| reload 后跳过成功提交直击注入 | v8 `channel_b/f13_e31_channel_b_v8.py` | FAIL | **reload 后全新生命周期 pre_fill 即锁**（空输入正常锁）；fill 后 DOM=19 仍锁 |
| 设置页开关 UI 拨开 | v9 `channel_b/f13_e31_channel_b_v9.py` | FAIL | 设置子页未真挂载（role=switch 零元素，hash 导航对懒加载路由无效） |

## 归因链（三面夹逼，铁证）

1. **sendDisabled=true**：发送钮（`<i.icon-ic_send role=button>`——非 `<button>`，此前面 24 按钮清单不含它）aria-disabled=true；Enter 与 click 双路均无 intent = `AgentSessionInputbar.tsx:428` 短路（在 noteIntent 之前，E31 档 1.3 预告路径）。
2. **inputEmpty=false**：`diag_fiber_value.json`——textarea fiber 链 hops 0-9 全部 `value={len:19, head:'T9-E31 负例…'}`（React state/props 已接住文本）+ onChange/onKeyDown 在场 + disabled=false。CDP `Input.insertText` 真实管线与合成 fill 双证 DOM/state 均非空。
3. **⇒ `!apiServer.enabled` 为唯一剩余变量**（`AgentSessionInputbar.tsx:347` 排除法）= **运行期 `settings.apiServer.enabled=false`**。
4. **分叉证据**：`diag_persist.json`——persist(`localStorage:cherry-studio`) `enabled:true` + `window.api.apiServer.getStatus()` `running:true, config.enabled:true`（主进程侧）。**翻转仅存于渲染层运行期 store，未落盘**。
5. **翻转源未定位**：`setApiServerEnabled(false)` 代码路径仅 3 处（useApiServer.ts:98 stop 成功 / :115 restart 失败 / 设置页开关人工）——无自动调用方；翻转时刻两次 reload 不一致（v3 reload 后 +27s 提交仍成功、+32s 已锁；v8 reload 后 +12s 已锁）= 受前置状态影响的异步翻转。候选源：启动期 `GlobalEventStream connect failed HTTP 500`（start_dev_latest.log 04:34:01/04:34:04 两帧）串联的某失败处理；确证需插桩批（见建议）。

## 时序规律（对 OB-30/E24 家族有价值）

- v3 完整时间线：reload 04:37:47 → 提交1 成功 04:38:14.2（probe `atMs=fire_1 时刻`精确吻合，Enter 链当刻健康）→ **5.6s 后 fire_2 即失效**（提交1 后 setText('') 与 enabled 翻转的时间耦合）。
- 前窗「五路全断/reload 不复」与本窗口「reload 后可提交一次」的差异：前窗主进程半死（23334 缺席+日志停写 5h+，本窗口清场时实杀其残留进程树 11 个）；本窗口主进程全程健康（23333 openapi/health 200 + 日志持续写）。

## 已固化成果（本窗口）

1. **成功三值真值**：`../t9e31_live.json`（v3）`case_success` 全绿——`{intent:true, accepted:true, error:null, atMs:1790714294249, submitCount:1, failCount:0}` + I7 reload 双证 + precheck 四绿。
2. **schemaVersion=1.6.0 归位**（E31 残留②闭合）：v3 双包 + v4-v8 全部导出包 meta 均 1.6.0（本窗口共 8 包：043813/043840/044134/044726?/044946/045326?/045620 等，见各腿 json `export_facts`）。
3. **未提交包A'**：`../export_no_submit/blackbox_20260930_043813/`（promptSubmit 缺席 + rendererProbe 活）。
4. **帧预算/隐私**：所有包 snapshot ≤22958B ≪ 49152；`privacy_probe`（无 prompt 文本/无 sk- 键）全绿。
5. **失败注入腿 = 当前不可判定**（popper-sword State Protocol 合法状态）：器械五路+insertText 真实管线+设置页自愈/开关共 7 路全部无法把「运行期 enabled=false」翻回，判据未达成也不降级。

## 三值可分性现状（判据1）

并排双包路径成立：**未提交**（包A'：键缺席/rendererProbe 活）+ **成功**（v3 obs_submit1 真值）+ **失败**（通道 A 隔离负例 B 已红绿证 + 本窗口注入未达）。产品观测面本身在场且组帧正常（rendererProbe 全键 + promptSubmit 组帧已由成功真值证）——缺的只是本窗口注入形态的活测复现。

## 下一步建议（交主线程）

1. **插桩批定位翻转源**（最小成本）：`settings.ts:887 setApiServerEnabled` reducer 加 dev-only `console.trace`（或 redux middleware 捕调用栈）→ 一窗定位谁在翻 false。候选：useApiServer.ts:115 restart 失败路径（restart 的自动调用方待挖）/ GES 500 串联处理。
2. 翻转源修复后重跑 `python test_reports/f13_e31_live.py`（或本目录 v8 腿）即可补失败注入终包。
3. 「成功提交后输入区劣化」与「reload 后 12s 内即锁」两个时序现象建议随插桩批一并观察（可能是同一翻转的两次采样）。
4. 若属 dev-only 环境态（CDP/GES 相关），人工键盘活测可作旁证：enabled=false 时人工输入同样过不了 sendDisabled 门（预期同样锁死）——若人工可发则翻转与器械无关，指向产品 bug，另立变更档。

## 复算命令

```powershell
# v3 主活测（含成功真值）
python d:\eureka_agent\test_reports\f13_e31_live.py
# 各腿（channel_b 目录内）
python d:\eureka_agent\evidence\T9N\e31\channel_b\f13_e31_channel_b_v8.py
# 诊断
python d:\eureka_agent\evidence\T9N\e31\channel_b\diag_fiber_value.py
python d:\eureka_agent\evidence\T9N\e31\channel_b\diag_persist.py
python d:\eureka_agent\evidence\T9N\e31\channel_b\diag_apiserver.py
```
