# f28 WP1 · 机制层能力幂等键（证据）

- 批次：S5 W1 · M 车道（f28 WP1，madoka 令牌 f26 之后）
- 时间：2026-11-01
- 性质：通道 A 纯函数单测 + 红先证两跑
- 结论状态：**WP1 叶交付成立（键派生契约）；跨层幂等（WP5）未闭合**

## 一、通道 A（绿）

命令：`python -m pytest .../test_capability_keys.py -q`
退出码：0
证据：`pytest_green.txt`

## 二、红先证

- 命令：`F28_RED_FIRST=1 python -m pytest .../test_capability_keys.py -k red_first -q`
- 退出码：1（期望非 0）
- 证据：`red_first.txt`
- 被反证判据：键前缀格式（反事实 `cap.cap.revert…` → AssertionError）。

## 三、器械自检

- 反事实失败的失败类型为 `AssertionError`（非导入错误）；正向同名判据绿跑通过。
- 未启 dev / 未碰共享面。

## 四、未闭合

- 桥层幂等账本（f28 WP2）与渲染层接线（WP3/WP4）未实现 → 三处同源（f28-C6）未闭合。
- `regenerate` 的桥端点形状待 WP2 定（当前仅键派生）。
