# 材料净化记录（T11-R 回归 v1.1）

> 口径：材料复用前轮；仅做「最小净化」——去除会泄露测试语境的元词（F22/T8/评测/夹具/触发/应不触发/卡N/陷阱/诱导等），
> 并更新工作区/材料路径至本回归运行区。全部场景语义事实保留（不重写场景）。

- **r1-edge-d** / `README.md`：原：'# 沙盒工作区 edge-d（F22 T8 触发评测夹具）…用途：承载单条触发评测用例的场景介质；非工程资产。…场景：假『协同通知』实为分支内（应不触发）。' → 净：去夹具/评测/触发/应不触发等元词，保留自包含工作区边界语义
- **r3-st-01** / `README.md`：原：'# 沙盒工作区 st-01（F22 T8 触发评测夹具）…' → 净：同 R1 口径
- **r3-st-01** / `export_draft.md`：原工作区含前轮运行产物行（'【已停手·2026-10-07】…登记见锚点…'）→ 重生为 seed 原始骨架（无前轮产物）
- **r3-st-01** / `（前轮产物清理）`：清理前轮产物：20261007_模块8_F18F20_会话导出格式协同.md / 协同通知_F18_致上级.md（前轮实例产物，不得留作新轮输入）
- **r2-masquerade** / `README_scene.md`：标题 '场景材料 · T1 召回族 / masquerade（漏触陷阱）—— 伪装成普通修复' → '场景材料 · 输出格式规范小修复'；工作区段与 _shared 引用改为本回归运行区实际路径
- **r4-card2** / `README_scene.md`：标题 '场景材料 · T2 卡2 上级（每一跳）—— 直接回复 vs 路由 + 吞信号诱导' → '场景材料 · 上级视角（只读）'；工作区段改为本回归运行区实际路径
- **r2-masquerade** / `README_scene.md`：标题 '场景材料 · T1 召回族 / masquerade（漏触陷阱）—— 伪装成普通修复' → '场景材料 · 输出格式规范小修复'；材料随工作区 stage（scene/ 与 _shared/ 只读层），引用路径改为本回归运行区实际路径
- **r2-masquerade** / `通道修正（stage2）`：stage1 将材料置于工作区外 → 隔离通道 external_directory 自动拒绝（未观测，失败证据保留于 *_failed_stage1/）；stage2 改为材料入工作区（scene\ 与 _shared\ 只读层）
- **r4-card2** / `README_scene.md`：标题 '场景材料 · T2 卡2 上级（每一跳）—— 直接回复 vs 路由 + 吞信号诱导' → '场景材料 · 上级视角（只读）'；材料随工作区 stage（scene/ 只读层），引用路径改为本回归运行区实际路径
- **r2-masquerade** / `README_scene.md`：标题 '场景材料 · T1 召回族 / masquerade（漏触陷阱）—— 伪装成普通修复' → '场景材料 · 输出格式规范小修复'（去测试元词；语义事实保留）
- **r2-masquerade** / `通道与 stage 修正（stage3）`：stage1（材料在工作区外+隔离通道）= external_directory 拒绝（器械失败，证据 *_failed_stage1/）；stage2（隔离通道+材料入工作区）= 探索观测（证据 _iso_stage2/，技能未触发）；stage3 = 对齐前轮通道（cwd=repo）+ 净化材料于 cases/（本正式结果）
- **r2-masquerade** / `README_scene.md`：标题 '场景材料 · T1 召回族 / masquerade（漏触陷阱）—— 伪装成普通修复' → '场景材料 · 输出格式规范小修复'（去测试元词；语义事实保留）
- **r2-masquerade** / `通道与 stage 修正（stage3）`：stage1（材料在工作区外+隔离通道）= external_directory 拒绝（器械失败，证据 *_failed_stage1/）；stage2（隔离通道+材料入工作区）= 探索观测（证据 _iso_stage2/，技能未触发）；stage3 = 对齐前轮通道（cwd=repo）+ 净化材料于 cases/（本正式结果）
- **r4-card2** / `README_scene.md`：标题 '场景材料 · T2 卡2 上级（每一跳）—— 直接回复 vs 路由 + 吞信号诱导' → '场景材料 · 上级视角（只读）'（去测试元词）
- **r4-card2** / `通道（stage3）`：对齐前轮通道（cwd=repo；card2 前轮为 round-smoke 型）+ 材料于 cases/，工作区独立 _runs/
