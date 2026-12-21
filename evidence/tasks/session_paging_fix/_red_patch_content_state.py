# -*- coding: utf-8 -*-
"""临时红先证补丁（用后立即由备份还原，不留在工作区）。"""
import io

TYPES = r"D:\eureka_agent\cherry-studio-v1.9\src\renderer\src\types\agent.ts"
ITEM = r"D:\eureka_agent\cherry-studio-v1.9\src\renderer\src\pages\agents\components\SessionItem.tsx"
SESSIONS = r"D:\eureka_agent\cherry-studio-v1.9\src\renderer\src\pages\agents\components\Sessions.tsx"

blk = "  content_state: z.enum(['available', 'archived']).optional(),\n"
s = io.open(TYPES, encoding="utf-8").read()
assert blk in s, "types block not found"
io.open(TYPES, "w", encoding="utf-8", newline="").write(s.replace(blk, ""))
print("RED types: content_state removed")

old_flag = "const isArchived = session.content_state === 'archived'"
s2 = io.open(ITEM, encoding="utf-8").read()
assert old_flag in s2, "item flag not found"
io.open(ITEM, "w", encoding="utf-8", newline="").write(
    s2.replace(old_flag, "const isArchived = false as boolean")
)
print("RED SessionItem: isArchived forced false")

guard = (
    "                if (session.content_state === 'archived') {\n"
    "                  window.toast.info('该历史会话仅保留摘要，原始内容/内核映射已丢失')\n"
    "                  return\n"
    "                }\n"
)
s3 = io.open(SESSIONS, encoding="utf-8").read()
assert guard in s3, "sessions guard not found"
io.open(SESSIONS, "w", encoding="utf-8", newline="").write(s3.replace(guard, ""))
print("RED Sessions: archived guard removed")
