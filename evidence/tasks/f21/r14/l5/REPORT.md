# F21 R14-L5 案4「自动跟随下拉」报告

一、现状（红证）：发消息后置底（dtb≈0.5）；输出渲染+454px 时 scrollTop 恒 8965.5（dtb→454.5），流末仍不跟随。根因：跟随仅挂 AgentSessionMessages.tsx:681-699（deps=displayMessages.length），流式增长不改条数；:473-478 遇 messages 变化即重置末页5条 ⇒ 长会话 length 稳定、锚底失效。主/子共用同组件（AgentChat.tsx:720/:728）。

二、侦测面（本机实证）：wheel trusted 冒泡至容器；底部 overscroll 有 wheel 无 scroll；滚动条拖拽=容器 pointerdown/mousedown→up（无 mousemove）+ 拖中 scroll trusted；程序性滚动与用户同链（须标记排除）；有 scrollend；overflow-anchor=auto。规则：wheel 上滚/触摸上滑→立即释放；滚动条+未标记 scroll 下降（内容安静期）→兜底释放；程序性动作 WeakMap 标记。

三、策略：内容增高侦测 RO+rAF 合并 → 跟随态置 scrollTop=scrollHeight；吸底≤80px 供恢复口径。恢复：①SEND_MESSAGE ②切换/remount ③子会话新流（loadingMap 边沿）；口径=armed、首增长帧锚底、静态不强跳。边界：resize 同锚；子→主=remount；重置/loadMore 标程序性。

四、挂点/判据：新 hook useStickToBottom 挂 :749-753、替换 :681-699、扩展 :649-661/:737-740。A 通道单测+红先证两跑（反事实「wheel-up 后仍跟随⇒AssertionError」）；B 通道复跑基线（Δst≈Δsh、dtb≤80）。

五、未闭合：①回底恢复/切换强跳口径待人类确认；②:473-478 重置跳变是否并入修复；③E1~E5 受他 lane 探针（12:42:37）混淆（事件链不受影响）；④touch/键盘未实测；⑤后台~1Hz 节流、验证需前台。证据：test_reports/f21/r14/l5/
