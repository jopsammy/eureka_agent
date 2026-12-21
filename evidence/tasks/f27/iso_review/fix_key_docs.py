from pathlib import Path

# f34 live report
p = Path(r'D:\eureka_agent\test_reports\f34\f34e\live\REPORT.md')
s = p.read_text(encoding='utf-8')
old = """## 四、当时的一次波动（如实登记）

- 本文件生成前，曾对 `.com` 直接请求得到 401；随后同一 key 的 `/models` 与 `/v1/chat/completions` 均为 200，真实 eureka 会话返回 `EUREKA-4096`，真实 task 树成功建立。
- 结论：401 属**当时端点/凭据瞬时不可用**，不是当前常态；后续以真实调用为准，不再把 401 当结构性阻塞。
"""
new = """## 四、401 根因（已定位并修复）

- 根因不在 API/key 本身：`~/.config/opencode/opencode.json` 的 `Cherry-deepseek.options.apiKey` 带**前导空格**（36 字符；文件 key 为 35 字符）。
- 直接请求使用无空格 key → 200；核 provider 使用带空格 key → 401 `Authentication Fails ... invalid`。
- 修复：trim 后写回 config（备份 `opencode.json.bak_before_keytrim_20261021`）→ `POST /config/reload` 200 → 真实 eureka 会话返回 `EUREKA-4096`。
- 结论：此前 401 = **配置值污染**，不是 key 失效/网络/端点问题；不再把 401 当结构性阻塞。
"""
if old in s:
    s = s.replace(old, new)
    p.write_text(s, encoding='utf-8')
    print('report fixed')
else:
    print('report old section not found')

# f34 checklist row
p2 = Path(r'D:\eureka_agent\.trae\specs\f34-subagent-hang-guard\checklist.md')
s2 = p2.read_text(encoding='utf-8')
old2 = '| 主进程优先动作（C-2-B） | **通道 A 已实现**：主进程 loopback action server + guard 优先/降级；8 TS passed + 17 Python passed；真实主进程优先链待跑 |'
new2 = '| 主进程优先动作（C-2-B） | **通道 A 已实现**：主进程 loopback action server + guard 优先/降级；8 TS passed + 17 Python passed；真实主进程优先链待跑 |'
# Append key fix note if absent
if '前导空格' not in s2:
    s2 += "\n\n- **2026-10-21 凭据根因更正**：`Cherry-deepseek.apiKey` 带前导空格（36→35）导致核 401；trim + F4 reload 后真实 eureka 返回 `EUREKA-4096`。"
    p2.write_text(s2, encoding='utf-8')
    print('checklist note added')

# current-note: append correction after our update paragraph
p3 = Path(r'D:\eureka_agent\current-note.md')
s3 = p3.read_text(encoding='utf-8')
marker = '模型凭据当前已通（真实 eureka 返回 EUREKA-4096；此前 401 = 瞬时/端点波动）。'
replacement = '模型凭据 401 根因已定位 = 全局 config 的 `Cherry-deepseek.apiKey` 带前导空格（36 字符，文件 key 35）；trim + F4 reload 后真实 eureka 返回 `EUREKA-4096`（备份 `opencode.json.bak_before_keytrim_20261021`）。'
if marker in s3:
    s3 = s3.replace(marker, replacement)
    p3.write_text(s3, encoding='utf-8')
    print('current-note fixed')
else:
    print('current-note marker not found')
