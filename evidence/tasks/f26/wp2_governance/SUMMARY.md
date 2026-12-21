# f26 WP2 · 档位注入治理运行时（证据）

- 批次：S5 W1 · M 车道（f26 WP2）
- 时间：2026-11-01
- 性质：通道 A（过饱和机械化）单测 + 红先证两跑 + 模块3 全量回归
- 结论状态：**WP2 叶交付成立；组级 WP2 仍未闭合（通道 B 活测未做；auto_continue 无运行时消费方）**

## 一、通道 A（绿）

命令：`python -m pytest D:\eureka_agent\modules\模块3_控制面闸门\test_u7_mode_runtime.py D:\eureka_agent\modules\模块3_控制面闸门\test_capability_keys.py -q`
退出码：0
输出尾部见 `pytest_green.txt`。

## 二、红先证（两跑制）

- 命令：`F26_RED_FIRST=1 python -m pytest .../test_u7_mode_runtime.py -k red_first -q`
- 退出码：1（期望非 0；反事实断言实抛 AssertionError）
- 证据：`red_first.txt`
- 被反证判据：常规档默认 ask（反事实期望 allow→失败）、指挥档默认 allow（反事实期望 ask→失败）、指挥档保留 ask（反事实期望 allow→失败）。

## 三、模块3 全量回归

- 命令：`python -m pytest modules/模块3_控制面闸门 -q`
- 退出码：0
- 证据：`module3_regression.txt`

## 四、器械自检

- 绿跑：测试实际被收集且计数 > 0（见 pytest_green.txt 汇总行）。
- 红跑：失败原因均为 `AssertionError`（非收集/导入错误），且同名正向判据在绿跑通过 ⇒ 判据非恒真。
- 未启 dev、未碰共享核 4096 / 桥 8770、未执行任何 live。

## 五、未闭合 / 不可判定

1. `review_court_active` 的**运行时在岗可观测**（GN-004 调度口/日志）→ 通道 B，未做。
2. `auto_continue` 的运行时消费方：U3/核侧**零命中**（现状），按 spec §十 属 S3 缺口，S5 不补 → 当前不可判定。
3. 「UI 拨动 → U3 生效」端到端：WP5 侧仅接口占位（无 cherry 主进程写面授权）→ 未闭合。
4. `ec7_enabled=false` 对规则派生 ask 的降级为全局语义选择，已在本叶测试覆盖；若后续要求区分「EC-7 ask」与「声明 ask」，须回 WP2 重定义。
