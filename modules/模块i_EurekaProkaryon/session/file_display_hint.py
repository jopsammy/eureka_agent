"""文件展示格式提示（最短注入段）：引导模型用反引号包裹工作区根相对完整路径。

只产出固定短文本、纯函数、无 I/O、无死循环。默认开启；``EUREKA_FILE_DISPLAY_HINT``
（``on/off/true/false/1/0`` 等）与 config 属性 ``file_display_hint_enabled``（缺省
``True``）任一可关；关闭返回 ``None``。文本不含主机名 / 用户名等隐私。
"""

from __future__ import annotations

import os

_TRUE_TOKENS = {"on", "true", "1", "yes"}
_FALSE_TOKENS = {"off", "false", "0", "no"}

# 固定短文本（约 2 行）：示例路径本身用反引号包裹，自证格式。
_FILE_DISPLAY_HINT = (
    "【文件展示】向人类展示或引用文件时，用反引号包裹相对工作区根的完整路径"
    "（含目录和扩展名），例如 `模块8_IDE协同面/src/idePanelStore.ts`、"
    "`.trae/documents/xxx.md`；UI 会把它渲染成可点击并跳转 IDE"
    "（编辑器 + 资源树定位）。只写文件名或纯文本路径不可点。"
)


def resolve_enabled(config) -> bool:
    """开关解析：env 优先，其次 config 属性，缺省 True。"""
    raw = os.environ.get("EUREKA_FILE_DISPLAY_HINT")
    if raw is not None:
        token = str(raw).strip().lower()
        if token in _TRUE_TOKENS:
            return True
        if token in _FALSE_TOKENS:
            return False
    return bool(getattr(config, "file_display_hint_enabled", True))


def get_file_display_hint(config) -> str | None:
    """返回固定提示文本；关闭时返回 ``None``。"""
    if not resolve_enabled(config):
        return None
    return _FILE_DISPLAY_HINT
