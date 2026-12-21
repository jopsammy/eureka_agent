#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
极简格式性校验脚本（LaTeX / Marp）。

目标
-
对用户提供的 `.tex`（LaTeX）与 `.md`（Marp）做最低限度机械性格式预检：
- 导言区宏包基础风险
- 编译链基础约束
- Overfull/Underfull 信号（含严重程度分级：重度>50pt→error）
- 表格列数/宽度风险（LaTeX: >5列+窄列说明符；Marp: >4列）
- 图片居中/宽度检查
- Marp 分页纪律与 front matter 完整性
- 文字密度风险（Marp: 中文>150字 or 总字符>400）
- Marp 单页内容高度估算（静态防溢出检测）
- TikZ 包围盒重叠检测（pdftotext -bbox，需 xelatex/pdflatex + pdftotext）
- 图例位置校验（图例应在图表外侧而非内侧）
- Playwright 视觉溢出检测（默认自动运行，依赖 playwright + marp CLI；--skip-visual 跳过）
- 生成报告：JSON + Markdown
- 退出码：存在 hard error → 2；否则 0

约束
-
- Python 3，静态检查零第三方依赖；视觉检查（默认自动运行）需 playwright + marp CLI，--skip-visual 跳过
- 仅覆盖机械性格式风险，不替代人工审查，不评价内容质量
- 不继承品牌约束（无配色/Logo/模板锚点检查）
- "高密度但仍可接受"不自动判定为错误
"""

from __future__ import annotations

import argparse
import datetime as _dt
import itertools
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from typing import Dict, List, Optional, Sequence, Tuple


# ---------------------------------------------------------------------------
# 声明常量
# ---------------------------------------------------------------------------

DECLARATION = "本报告仅代表最低限度格式性预检，不替代人工审查，不评价内容质量"

RECOMMENDED_LATEX_PACKAGES = [
    "geometry",
    "amsmath",
    "graphicx",
    "booktabs",
    "hyperref",
]

# ---------------------------------------------------------------------------
# 工具函数
# ---------------------------------------------------------------------------


def _normpath(p: str) -> str:
    return os.path.normpath(os.path.abspath(p))


def _read_text(path: str) -> str:
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        return f.read()


def _now_iso() -> str:
    return _dt.datetime.now().isoformat()


def _line_no_from_offset(text: str, offset: int) -> int:
    return text.count("\n", 0, max(0, offset)) + 1


def _collect_targets(target: str) -> List[str]:
    """收集目标文件：单文件直接返回（含 \\input 引用展开）；目录递归扫描 .tex/.md。"""
    p = _normpath(target)
    if os.path.isfile(p):
        results = [p]
        # 对 .tex 文件，展开 \\input{} 引用的子文件
        ext = os.path.splitext(p)[1].lower()
        if ext == ".tex":
            try:
                tex_text = _read_text(p)
                tex_dir = os.path.dirname(p)
                for m in re.finditer(r"\\input\{([^}]+)\}", tex_text):
                    input_path = m.group(1).strip()
                    candidates = [
                        os.path.join(tex_dir, input_path),
                        os.path.join(tex_dir, input_path + ".tex"),
                    ]
                    for c in candidates:
                        if os.path.exists(c):
                            results.append(_normpath(c))
                            break
            except Exception:
                pass
        return results
    if os.path.isdir(p):
        results: List[str] = []
        for root, _dirs, files in os.walk(p):
            for fn in files:
                ext = os.path.splitext(fn)[1].lower()
                if ext in {".tex", ".md"}:
                    # 跳过自身生成的报告文件
                    if fn.startswith("format_guard_report") or fn.startswith("format_check"):
                        continue
                    results.append(_normpath(os.path.join(root, fn)))
        return sorted(set(results))
    # 路径不存在
    return [p]


def _is_remote_url(path: str) -> bool:
    return bool(re.match(r"^(https?://|data:)", path.strip(), flags=re.IGNORECASE))


def _count_chinese_chars(text: str) -> int:
    """统计中文字符数（CJK统一表意文字区间）。"""
    return len(re.findall(r"[\u4e00-\u9fff\u3400-\u4dbf\uf900-\ufaff]", text))


# ---------------------------------------------------------------------------
# 消息与报告结构
# ---------------------------------------------------------------------------


class CheckMessage:
    def __init__(self, severity: str, code: str, message: str, line: Optional[int] = None):
        self.severity = severity  # "error" | "warning" | "pass" | "info"
        self.code = code
        self.message = message
        self.line = line

    def to_dict(self) -> Dict:
        d = {"severity": self.severity, "code": self.code, "message": self.message, "line": self.line}
        return d


class FileReport:
    def __init__(self, path: str, file_type: str):
        self.path = path
        self.file_type = file_type  # "latex" | "marp" | "unknown"
        self.messages: List[CheckMessage] = []

    def add(self, severity: str, code: str, message: str, line: Optional[int] = None) -> None:
        self.messages.append(CheckMessage(severity, code, message, line))

    def add_error(self, code: str, message: str, line: Optional[int] = None) -> None:
        self.add("error", code, message, line)

    def add_warning(self, code: str, message: str, line: Optional[int] = None) -> None:
        self.add("warning", code, message, line)

    def add_pass(self, code: str, message: str, line: Optional[int] = None) -> None:
        self.add("pass", code, message, line)

    def add_info(self, code: str, message: str, line: Optional[int] = None) -> None:
        self.add("info", code, message, line)

    @property
    def error_count(self) -> int:
        return sum(1 for m in self.messages if m.severity == "error")

    @property
    def warning_count(self) -> int:
        return sum(1 for m in self.messages if m.severity == "warning")

    @property
    def pass_count(self) -> int:
        return sum(1 for m in self.messages if m.severity == "pass")

    def to_dict(self) -> Dict:
        return {
            "path": self.path,
            "file_type": self.file_type,
            "messages": [m.to_dict() for m in self.messages],
            "summary": {
                "errors": self.error_count,
                "warnings": self.warning_count,
                "passes": self.pass_count,
            },
        }


# ---------------------------------------------------------------------------
# Marp 辅助函数
# ---------------------------------------------------------------------------


def _split_front_matter(text: str) -> Tuple[Optional[str], str]:
    """返回 (front_matter_content, body)。front_matter_content 不包含分隔符。"""
    if not text.startswith("---"):
        return None, text
    m = re.match(r"^---\s*\r?\n([\s\S]*?)\r?\n---\s*\r?\n?", text)
    if not m:
        return None, text
    return m.group(1), text[m.end():]


def _parse_simple_front_matter(fm: str) -> Dict[str, str]:
    """极简 front matter 解析：key: value。"""
    out: Dict[str, str] = {}
    for line in fm.splitlines():
        m = re.match(r"^\s*([A-Za-z0-9_-]+)\s*:\s*(.*?)\s*$", line)
        if m:
            out[m.group(1)] = m.group(2)
    return out


def _split_marp_slides(text: str) -> List[str]:
    """按 --- 分隔符切页。先剥离 front matter。"""
    _fm, body = _split_front_matter(text)
    parts = re.split(r"(?m)^\s*---\s*$", body)
    return [p.strip("\r\n") for p in parts if p.strip("\r\n").strip()]


def _extract_markdown_image_paths(text: str) -> List[Tuple[str, Optional[int]]]:
    """提取 ![](path) 和 <img src='path'> 中的路径，返回 (path, line)。"""
    results: List[Tuple[str, Optional[int]]] = []

    # Markdown image: ![alt](path)
    for m in re.finditer(r"!\[[^\]]*\]\(([^)]+)\)", text):
        raw = m.group(1).strip()
        token = raw.split()[0].strip() if raw else ""
        token = token.strip("<>").strip()
        if token:
            line = _line_no_from_offset(text, m.start())
            results.append((token, line))

    # HTML img src
    for m in re.finditer(r"<img[^>]+src=[\"']([^\"']+)[\"']", text, flags=re.IGNORECASE):
        token = m.group(1).strip().strip("<>").strip()
        if token:
            line = _line_no_from_offset(text, m.start())
            results.append((token, line))

    return results


def _extract_marp_tables(slide_md: str) -> List[Tuple[int, int, List[str]]]:
    """
    提取 Marp slide 中的表格。
    返回 [(row_count, col_count, cells), ...]
    cells 为所有单元格的原始文本列表。
    """
    tables: List[Tuple[int, int, List[str]]] = []
    lines = slide_md.splitlines()
    in_table = False
    table_rows: List[str] = []
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("|") and "|" in stripped[1:]:
            # 跳过仅含分隔符的行（如 |---|---|）
            if re.match(r"^\|[\s\-:|]+\|$", stripped):
                if table_rows:
                    # 分隔行不计数，但保留表头
                    pass
                continue
            if not in_table:
                in_table = True
                table_rows = []
            table_rows.append(stripped)
        else:
            if in_table and table_rows:
                # 解析表格
                cols = max(len([c for c in row.split("|") if c.strip()]) for row in table_rows)
                cells: List[str] = []
                for row in table_rows:
                    parts = [c.strip() for c in row.split("|")]
                    # 去掉首尾空元素
                    if parts and not parts[0]:
                        parts = parts[1:]
                    if parts and not parts[-1]:
                        parts = parts[:-1]
                    cells.extend(parts)
                tables.append((len(table_rows), cols, cells))
            in_table = False
            table_rows = []
    # 处理文件末尾的表格
    if in_table and table_rows:
        cols = max(len([c for c in row.split("|") if c.strip()]) for row in table_rows)
        cells: List[str] = []
        for row in table_rows:
            parts = [c.strip() for c in row.split("|")]
            if parts and not parts[0]:
                parts = parts[1:]
            if parts and not parts[-1]:
                parts = parts[:-1]
            cells.extend(parts)
        tables.append((len(table_rows), cols, cells))
    return tables


def _has_centering_after_image(text: str, img_end_pos: int) -> bool:
    """检查图片后是否紧跟居中指令（<center> 或 style 含 margin:auto）。"""
    after = text[img_end_pos:img_end_pos + 200]
    if re.search(r"<center>|display\s*:\s*block.*margin\s*:\s*.*auto|margin\s*:\s*.*auto", after, flags=re.IGNORECASE):
        return True
    return False


def _extract_style_from_fm(fm: str) -> Optional[str]:
    """从 front matter 字符串中提取 style 块标量的 CSS 内容。

    支持 YAML 块标量语法：
    - style: |  （字面量块标量，保留换行）
    - style: >  （折叠块标量）

    返回缩进块的内容文本；若未找到 style 块则返回 None。
    """
    lines = fm.splitlines()
    for i, line in enumerate(lines):
        m = re.match(r'^\s*style\s*:\s*[|>]\s*$', line)
        if m:
            # 收集后续缩进行作为 style 内容
            style_lines: List[str] = []
            for j in range(i + 1, len(lines)):
                next_line = lines[j]
                # 空行或缩进行均视为块标量内容的一部分
                if next_line.strip() == '' or next_line.startswith(' ') or next_line.startswith('\t'):
                    style_lines.append(next_line)
                else:
                    # 遇到非缩进行（下一个 YAML 键），块结束
                    break
            return '\n'.join(style_lines)
    return None


def _parse_slide_class_directive(slide: str) -> Optional[str]:
    """从 Marp slide 的 <!-- _class: ... --> 注释指令中提取 CSS 类名。

    支持空格分隔的多类名（如 <!-- _class: center-statement custom -->），
    返回第一个类名（Marp 常用模式即单类名）。
    """
    m = re.search(r'<!--\s*_class\s*:\s*(\S+)', slide)
    if m:
        return m.group(1).strip()
    return None


def _extract_class_font_overrides(style_content: str, class_name: str) -> Dict[str, float]:
    """从 CSS 样式块中提取指定类的字号/行高覆写（单位 em）。

    支持选择器:
      section.className h1 { font-size: 3em; line-height: 1.2; }
      section.className p  { font-size: 1.5em; }

    返回 {element_tag: font_size_em, element_tag_lh: line_height, ...}
    若无匹配则返回空 dict。
    """
    if not style_content or not class_name:
        return {}

    result: Dict[str, float] = {}
    escaped_class = re.escape(class_name)

    # 匹配: [section.]className ELEMENT { body }
    # 处理 body 中不含嵌套花括号的简单规则
    pattern = rf'(?:section\s*\.\s*)?{escaped_class}\s+(\w+)\s*\{{([^}}]*)\}}'

    for m in re.finditer(pattern, style_content):
        element = m.group(1).lower()
        body = m.group(2)

        fs_match = re.search(r'font-size\s*:\s*([\d.]+)\s*em', body)
        if fs_match:
            result[element] = float(fs_match.group(1))

        lh_match = re.search(r'line-height\s*:\s*([\d.]+)', body)
        if lh_match:
            result[f"{element}_lh"] = float(lh_match.group(1))

    return result


# ---------------------------------------------------------------------------
# LaTeX 检查
# ---------------------------------------------------------------------------


def _extract_tex_usepackages(tex: str) -> List[Tuple[str, int]]:
    """提取 \\usepackage{...} 声明，返回 [(包名, 行号), ...]"""
    pkgs: List[Tuple[str, int]] = []
    for m in re.finditer(r"\\usepackage(?:\[[^\]]*\])?\{([^}]+)\}", tex):
        group = m.group(1).strip()
        line = _line_no_from_offset(tex, m.start())
        for p in group.split(","):
            name = p.strip()
            if name:
                pkgs.append((name, line))
    return pkgs


def _count_tabular_cols(tex: str, tabular_start: int) -> int:
    """从 \\begin{tabular} 位置开始，统计列数（按第一数据行 & 计数）。

    先跳过 column specification {col spec}，再扫描第一数据行。
    """
    i = tabular_start
    n = len(tex)

    # --- Step 1: 跳过 column specification {col spec} ---
    if i < n and tex[i] == "{":
        brace_depth = 1
        i += 1
        while i < n and brace_depth > 0:
            ch = tex[i]
            if ch == "{":
                brace_depth += 1
            elif ch == "}":
                brace_depth -= 1
            i += 1
        # i 现在指向 column spec 结束 } 之后

    # --- Step 2: 跳过空白/换行和 LaTeX 命令行（如 \hline, \cline），到达第一数据行 ---
    while i < n:
        while i < n and tex[i] in (" ", "\t", "\r", "\n"):
            i += 1
        if i < n and tex[i] == "\\":
            # 跳过以 \ 开头的命令行（\hline, \cline 等）
            while i < n and tex[i] != "\n":
                i += 1
            if i < n:
                i += 1  # skip the newline
        else:
            break

    # --- Step 3: 计数第一数据行的 & ---
    amp_count = 0
    while i < n:
        ch = tex[i]
        if ch == "&":
            amp_count += 1
        elif ch == "\\":
            # 检查是否是 \\ 行尾（不是如 \\hline 等命令）
            if i + 1 < n and tex[i + 1] == "\\":
                i += 1  # skip second backslash
            break
        elif tex[i:i + 4] == "\\end":
            break
        i += 1

    return amp_count + 1  # N 个 & 表示 N+1 列


# ---------------------------------------------------------------------------
# 工具箱：CLI 工具探测
# ---------------------------------------------------------------------------


def _find_tool(cmd_name: str) -> Optional[str]:
    """探测 CLI 工具是否可用。返回命令路径或名称，不可用返回 None。"""
    tool_path = shutil.which(cmd_name)
    if tool_path:
        return tool_path
    # Windows: 尝试 .exe / .bat / .cmd 后缀
    for ext in (".exe", ".bat", ".cmd"):
        candidate = shutil.which(cmd_name + ext)
        if candidate:
            return candidate
    return None


# ---------------------------------------------------------------------------
# TikZ 图片环境定位
# ---------------------------------------------------------------------------


def _find_tikzpictures(text: str) -> List[Tuple[int, int, int]]:
    """查找所有 \\begin{tikzpicture}...\\end{tikzpicture} 区间。

    通过手动计数嵌套 \\begin{...} \\end{...} 来正确处理嵌套的 tikzpicture。
    返回 [(start_offset, end_offset, line_no), ...]。
    """
    results: List[Tuple[int, int, int]] = []
    env_start_tag = "\\begin{tikzpicture}"
    env_end_tag = "\\end{tikzpicture}"

    i = 0
    n = len(text)
    while i < n:
        pos = text.find(env_start_tag, i)
        if pos == -1:
            break
        line = _line_no_from_offset(text, pos)
        # 向前搜索，跳过注释行上的 \\begin{tikzpicture}
        line_start = text.rfind("\n", 0, pos) + 1
        prefix = text[line_start:pos]
        if "%" in prefix:
            i = pos + len(env_start_tag)
            continue

        # 括号计数：遍历 \\begin{...} 和 \\end{...}
        depth = 1
        j = pos + len(env_start_tag)
        while j < n and depth > 0:
            # 查找下一个 \\begin 或 \\end
            next_begin = text.find("\\begin{", j)
            next_end = text.find("\\end{", j)

            if next_begin == -1 and next_end == -1:
                # 未闭合
                i = pos + 1
                break

            if next_end != -1 and (next_begin == -1 or next_end < next_begin):
                # \\end{...} 在当前
                brace_open = text.find("{", next_end)
                brace_close = text.find("}", brace_open) if brace_open != -1 else -1
                if brace_close != -1:
                    env_name = text[brace_open + 1:brace_close]
                    if env_name == "tikzpicture":
                        depth -= 1
                        if depth == 0:
                            results.append((pos, brace_close + 1, line))
                            i = brace_close + 1
                            break
                j = brace_close + 1 if brace_close != -1 else next_end + 5
            elif next_begin != -1:
                # \\begin{...}
                brace_open = text.find("{", next_begin)
                brace_close = text.find("}", brace_open) if brace_open != -1 else -1
                if brace_close != -1:
                    env_name = text[brace_open + 1:brace_close]
                    if env_name == "tikzpicture":
                        depth += 1
                j = brace_close + 1 if brace_close != -1 else next_begin + 7
        else:
            # while 正常退出但未找到闭合 → 跳过
            i = pos + 1
    return results


def _extract_preamble_packages(text: str) -> str:
    """从 LaTeX 源文件中提取 tikz/pgf 相关 preamble 行，用于 standalone 编译。

    返回可插入 standalone 文档 preamble 的文本块（\\usepackage、\\usetikzlibrary、
    \\definecolor、\\pgfplotsset 等）。
    """
    lines: List[str] = []
    # 仅取 \\begin{document} 之前的内容
    doc_start = text.find("\\begin{document}")
    if doc_start == -1:
        preamble = text
    else:
        preamble = text[:doc_start]

    for raw_line in preamble.splitlines():
        stripped = raw_line.strip()
        # 跳过注释行
        if stripped.startswith("%"):
            continue
        # 匹配相关命令
        if re.match(
            r"\\(?:usepackage|usetikzlibrary|definecolor|pgfplotsset|colorlet|tikzset|tikzstyle)\b",
            stripped,
        ):
            lines.append(stripped)
    return "\n".join(lines)


def _build_standalone_tex(preamble_pkgs: str, tikz_body: str) -> str:
    """将 TikZ 片段包装为 standalone 文档类单页 PDF 的源文件内容。

    preamble_pkgs: 提取的 preamble 包/库行
    tikz_body:     \\begin{tikzpicture}...\\end{tikzpicture} 完整代码
    """
    return f"""\\documentclass[preview, border=2pt]{{standalone}}
\\usepackage{{tikz}}
\\usepackage{{pgfplots}}
\\usepackage{{xcolor}}
\\pgfplotsset{{compat=1.18}}
{preamble_pkgs}
\\begin{{document}}
{tikz_body}
\\end{{document}}
"""


# ---------------------------------------------------------------------------
# TEX016: TikZ 文字重叠检测（pdftotext -bbox）
# ---------------------------------------------------------------------------


def _parse_pdftotext_bbox(bbox_xml: str) -> List[Dict]:
    """解析 pdftotext -bbox 输出的 XML，返回结构化包围盒列表。

    每个包围盒: {word, xmin, ymin, xmax, ymax}（坐标单位：pt，原点在左下角）。
    忽略空白字符（仅含 \\n、\\t、空格等）。
    """
    boxes: List[Dict] = []
    try:
        root = ET.fromstring(bbox_xml)
        for word_elem in root.iter("word"):
            text = word_elem.text or ""
            # 跳过纯空白文本（pdftotext 有时也会输出空白字）
            if not text.strip():
                continue
            try:
                box = {
                    "word": text,
                    "xmin": float(word_elem.get("xMin", "0")),
                    "ymin": float(word_elem.get("yMin", "0")),
                    "xmax": float(word_elem.get("xMax", "0")),
                    "ymax": float(word_elem.get("yMax", "0")),
                }
                boxes.append(box)
            except (ValueError, TypeError):
                continue
    except ET.ParseError:
        return []
    return boxes


def _rect_overlap(r1: Dict, r2: Dict, tolerance: float = 0.1) -> bool:
    """判定两个包围盒矩形区域是否相交（含容差 tolerance pt）。

    不相交条件：r1 完全在 r2 的左侧/右侧/上方/下方。
    容差用于忽略亚像素级近似接触。
    """
    return not (
        r1["xmax"] <= r2["xmin"] + tolerance
        or r1["xmin"] >= r2["xmax"] - tolerance
        or r1["ymax"] <= r2["ymin"] + tolerance
        or r1["ymin"] >= r2["ymax"] - tolerance
    )


def _check_tikz_overlap(path: str, text: str) -> List["CheckMessage"]:
    """对 LaTeX 文件中的所有 TikZ 图片进行包围盒重叠检测。

    流程：
    1. 定位所有 tikzpicture 环境
    2. 为每个 tikzpicture 构建 standalone 文档
    3. 用 xelatex/pdflatex 编译为单页 PDF
    4. 用 pdftotext -bbox 提取包围盒
    5. 检查任意两个包围盒是否相交
    6. 报告重合的文字对及位置

    返回 CheckMessage 列表。
    """
    messages: List["CheckMessage"] = []

    # --- 检查必要工具 ---
    latex_cmd: Optional[str] = None
    for candidate in ("xelatex", "pdflatex"):
        if _find_tool(candidate):
            latex_cmd = candidate
            break

    if latex_cmd is None:
        messages.append(CheckMessage(
            "info", "TEX016",
            "xelatex/pdflatex 不可用，跳过 TikZ 包围盒重叠检测"
        ))
        return messages

    if _find_tool("pdftotext") is None:
        messages.append(CheckMessage(
            "info", "TEX016",
            "pdftotext 不可用（需 poppler-utils），跳过 TikZ 包围盒重叠检测"
        ))
        return messages

    # --- 定位 tikzpicture ---
    tikz_ranges = _find_tikzpictures(text)
    if not tikz_ranges:
        # 无 tikzpicture，无需检测
        return messages

    # --- 提取 preamble 包/库 ---
    preamble_pkgs = _extract_preamble_packages(text)

    # --- 使用临时目录处理 ---
    file_dir = os.path.dirname(path)
    with tempfile.TemporaryDirectory(prefix="tikz_bbox_") as tmpdir:
        for idx, (start, end, line) in enumerate(tikz_ranges, start=1):
            tikz_body = text[start:end].strip()
            if not tikz_body:
                continue

            # --- 构建 standalone .tex ---
            standalone_tex = _build_standalone_tex(preamble_pkgs, tikz_body)
            tex_path = os.path.join(tmpdir, f"tikz_{idx}.tex")
            pdf_path = os.path.join(tmpdir, f"tikz_{idx}.pdf")
            with open(tex_path, "w", encoding="utf-8") as f:
                f.write(standalone_tex)

            # --- 编译 standalone PDF ---
            try:
                compile_result = subprocess.run(
                    [latex_cmd, "-interaction=nonstopmode", "-output-directory", tmpdir, tex_path],
                    capture_output=True, text=True, timeout=120,
                    cwd=file_dir,
                    shell=(sys.platform == "win32"),
                    encoding="utf-8", errors="replace",
                )
                if compile_result.returncode != 0 or not os.path.exists(pdf_path):
                    messages.append(CheckMessage(
                        "info", "TEX016",
                        f"TikZ 图 #{idx} (行 {line}): standalone 编译失败，跳过重叠检测",
                        line=line,
                    ))
                    continue
            except (subprocess.TimeoutExpired, OSError) as e:
                messages.append(CheckMessage(
                    "info", "TEX016",
                    f"TikZ 图 #{idx} (行 {line}): standalone 编译异常 ({e})，跳过重叠检测",
                    line=line,
                ))
                continue

            # --- pdftotext -bbox ---
            try:
                bbox_result = subprocess.run(
                    ["pdftotext", "-bbox", pdf_path, "-"],
                    capture_output=True, text=True, timeout=30,
                    encoding="utf-8", errors="replace",
                )
                if bbox_result.returncode != 0:
                    messages.append(CheckMessage(
                        "info", "TEX016",
                        f"TikZ 图 #{idx} (行 {line}): pdftotext -bbox 失败，跳过重叠检测",
                        line=line,
                    ))
                    continue
            except (subprocess.TimeoutExpired, OSError):
                messages.append(CheckMessage(
                    "info", "TEX016",
                    f"TikZ 图 #{idx} (行 {line}): pdftotext -bbox 异常，跳过重叠检测",
                    line=line,
                ))
                continue

            # --- 解析包围盒并检测重叠 ---
            boxes = _parse_pdftotext_bbox(bbox_result.stdout)
            if len(boxes) < 2:
                messages.append(CheckMessage(
                    "pass", "TEX016",
                    f"TikZ 图 #{idx} (行 {line}): 包围盒 < 2 个，无重叠风险",
                    line=line,
                ))
                continue

            overlaps: List[Tuple[Dict, Dict]] = []
            for bi, bj in itertools.combinations(boxes, 2):
                if _rect_overlap(bi, bj):
                    overlaps.append((bi, bj))

            if overlaps:
                # 报告前 5 处重叠（避免输出过多）
                for ri, (b1, b2) in enumerate(overlaps[:5]):
                    w1 = b1["word"]
                    w2 = b2["word"]
                    messages.append(CheckMessage(
                        "error", "TEX016",
                        f"TikZ 图 #{idx} (行 {line}) 文字重叠 #{ri+1}: "
                        f"'{w1}' @({b1['xmin']:.0f},{b1['ymin']:.0f})-({b1['xmax']:.0f},{b1['ymax']:.0f}) "
                        f"× '{w2}' @({b2['xmin']:.0f},{b2['ymin']:.0f})-({b2['xmax']:.0f},{b2['ymax']:.0f})",
                        line=line,
                    ))
                if len(overlaps) > 5:
                    messages.append(CheckMessage(
                        "error", "TEX016",
                        f"TikZ 图 #{idx} (行 {line}): 共 {len(overlaps)} 处文字重叠（以上仅列前 5 处）",
                        line=line,
                    ))
            else:
                messages.append(CheckMessage(
                    "pass", "TEX016",
                    f"TikZ 图 #{idx} (行 {line}): {len(boxes)} 个包围盒，无文字重叠",
                    line=line,
                ))

    return messages


# ---------------------------------------------------------------------------
# TEX017: 图例位置校验（图例应在图表外而非图表内）
# ---------------------------------------------------------------------------


def _check_legend_placement(path: str, text: str) -> FileReport:
    """检查 LaTeX 中 TikZ/PGFPlots 图表的图例是否在绘图区外侧。

    返回包含 TEX017 消息的 FileReport。核心逻辑：
    1. 查找 \\begin{tikzpicture}...\\end{tikzpicture}
    2. 查找其中的 \\legend{...} / \\addlegendentry{...} 等图例指令
    3. 检查 axis 选项或 legend 选项中是否使用了外部定位
       （legend pos=outer ..., legend style={at={(outside coords)}}）
    4. 若图例存在但未明确声明外部定位，报 warning
    """
    rep = FileReport(path=path, file_type="latex")

    # 图例指令正则（\\legend{...} / \\addlegendentry{...} / legend entries={...}）
    legend_cmd_re = re.compile(
        r"\\(?:legend|addlegendentry|addlegendimage)\b"
    )
    legend_pos_re = re.compile(r"legend\s*pos\s*=\s*outer")
    # 匹配 legend style={at={(x,y)}, ...} 模式（可能使用外部定位）
    legend_style_at_re = re.compile(r"legend\s+style\s*=\s*\{[^}]*at\s*=\s*\{")

    tikz_ranges = _find_tikzpictures(text)
    if not tikz_ranges:
        return rep

    for idx, (start, end, line) in enumerate(tikz_ranges, start=1):
        tikz_body = text[start:end]

        # 是否有图例指令？
        has_legend_cmd = bool(legend_cmd_re.search(tikz_body))
        if not has_legend_cmd:
            # 无图例，跳过
            continue

        # 检查是否有外部定位声明
        has_outer_pos = bool(legend_pos_re.search(tikz_body))

        # legend style={at={...}} 也视为外部定位（但需判定坐标是否在绘图区外）
        # PGFPlots 默认绘图区在 (rel axis cs:0,0) 到 (1,1) 之间
        # 若 at 坐标 y<0 或 y>1 或 x<0 或 x>1，则视为外部
        has_style_at = False
        at_match = re.search(
            r"legend\s+style\s*=\s*\{[^}]*at\s*=\s*\{\(([^)]+)\)\}", tikz_body
        )
        if at_match:
            coords_str = at_match.group(1)
            # 尝试提取 y 坐标数值
            y_match = re.search(r"[, ]+(-?[\d.]+)\s*$", coords_str)
            if y_match:
                try:
                    y_val = float(y_match.group(1))
                    # y < 0 或 y > 1 → 典型外部定位
                    if y_val < -0.01 or y_val > 1.01:
                        has_outer_pos = True
                except ValueError:
                    pass
            # 同时检查 x 坐标（如 x > 1.5）
            x_match = re.search(r"^\s*(-?[\d.]+)\s*[, ]", coords_str)
            if x_match and not has_outer_pos:
                try:
                    x_val = float(x_match.group(1))
                    if x_val < -0.01 or x_val > 1.4:
                        has_outer_pos = True
                except ValueError:
                    pass

        if has_outer_pos:
            rep.add_pass(
                "TEX017",
                f"TikZ 图 #{idx} (行 {line}): 图例已声明外部定位",
                line=line,
            )
        else:
            rep.add_warning(
                "TEX017",
                f"TikZ 图 #{idx} (行 {line}): 图例未声明外部定位（legend pos=outer ...）"
                "，可能覆盖图表正文内容——建议将图例移至图表外侧",
                line=line,
            )

    # 同时检查 \\includegraphics 图：若有 caption 但无 subcaption/legend 布局
    # 一般外部图无法自动判定，仅做 info 提示
    img_with_caption = len(re.findall(
        r"\\begin\{figure\}.*?\\includegraphics.*?\\caption", text, re.DOTALL
    ))
    if img_with_caption > 0:
        rep.add_info(
            "TEX017",
            f"检测到 {img_with_caption} 处 \\includegraphics + \\caption 组合"
            "——\\caption 默认在图表外侧，无需额外检查",
        )

    return rep


def _check_latex(path: str, text: str, skip_tikz_overlap: bool = False,
                 skip_legend_check: bool = False) -> FileReport:
    rep = FileReport(path=path, file_type="latex")

    # --- TEX001: 缺少推荐宏包 ---
    pkgs = _extract_tex_usepackages(text)
    pkg_names = [p[0] for p in pkgs]
    missing = [p for p in RECOMMENDED_LATEX_PACKAGES if p not in pkg_names]
    if missing:
        rep.add_warning("TEX001", f"缺少推荐宏包：{', '.join(missing)}（仅警告，不影响编译判定）")
    else:
        rep.add_pass("TEX001", "推荐宏包齐全（geometry/amsmath/graphicx/booktabs/hyperref）")

    # --- TEX002: hyperref 加载顺序 ---
    if "hyperref" in pkg_names:
        hyperref_idx = pkg_names.index("hyperref")
        hyperref_line = pkgs[hyperref_idx][1]
        later_pkgs = [p for p in pkg_names[hyperref_idx + 1:] if p not in ("hyperref",)]
        if later_pkgs:
            rep.add_warning(
                "TEX002",
                f"hyperref 不是最后加载的宏包（后续还有：{', '.join(later_pkgs)}），建议将 hyperref 放在导言区末尾",
                line=hyperref_line,
            )
        else:
            rep.add_pass("TEX002", "hyperref 作为最后宏包加载，顺序正确")

    # --- TEX003: ctex 与 fontspec 冲突 ---
    has_ctex = "ctex" in pkg_names or any("ctex" in p for p in pkg_names)
    has_fontspec = "fontspec" in pkg_names or any("fontspec" in p for p in pkg_names)
    if has_ctex and has_fontspec:
        rep.add_warning("TEX003", "ctex 与 fontspec 同时加载，可能存在字体配置冲突（ctex 已内置 fontspec 调用）")

    # --- TEX004: [H] 与 float 宏包一致性 ---
    has_float = "float" in pkg_names
    has_H = bool(re.search(r"(?<!\\)\[H\]", text))
    if has_H and not has_float:
        rep.add_warning("TEX004", "使用了 [H] 浮动锚定但未加载 \\usepackage{float}，请确认")
    elif has_float and not has_H:
        # 有 float 宏包但未使用 [H]，只是提醒但不警告
        pass
    elif has_float and has_H:
        rep.add_pass("TEX004", "\\usepackage{float} 与 [H] 使用一致")

    # --- TEX005: 文件以 \end{document} 结尾 ---
    # 先判断是否为主文件（含 \documentclass），片段文件跳过此检查
    # 仅匹配非注释行上的 \end{document}（排除 % \end{document} 等）
    if re.search(r"\\documentclass", text):
        if not re.search(r"^[^%\n]*\\end\{document\}", text, re.MULTILINE):
            rep.add_error("TEX005", "文件不以 \\end{document} 结尾，编译将失败")
        else:
            rep.add_pass("TEX005", "文件以 \\end{document} 结尾")
    else:
        rep.add_info("TEX005", "文件无 \\documentclass，跳过 \\end{document} 检查（视为 \\input 子文件片段）")

    # --- TEX006: \input{ 路径可解析性 ---
    file_dir = os.path.dirname(path)
    for m in re.finditer(r"\\input\{([^}]+)\}", text):
        input_path = m.group(1).strip()
        line = _line_no_from_offset(text, m.start())
        # 尝试解析
        if os.path.isabs(input_path):
            resolved = input_path
        else:
            # 支持带扩展名和不带扩展名的引用
            candidates = [
                os.path.join(file_dir, input_path),
                os.path.join(file_dir, input_path + ".tex"),
            ]
            resolved = None
            for c in candidates:
                if os.path.exists(c):
                    resolved = c
                    break
        if resolved and os.path.exists(resolved):
            rep.add_pass("TEX006", f"\\input{{{input_path}}} 路径可解析", line=line)
        else:
            rep.add_warning("TEX006", f"\\input{{{input_path}}} 引用的文件无法解析（请确认文件存在且路径正确）", line=line)

    # --- TEX007: biblatex 配置完整性 ---
    has_biblatex = "biblatex" in pkg_names or any("biblatex" in p for p in pkg_names)
    if has_biblatex:
        has_backend = bool(re.search(r"backend\s*=", text))
        has_bib = bool(re.search(r"\\addbibresource\{", text)) or bool(re.search(r"\\bibliography\{", text))
        if not has_backend:
            rep.add_warning("TEX007", "使用了 biblatex 但未声明 backend（如 backend=biber）")
        if not has_bib:
            rep.add_warning("TEX007", "使用了 biblatex 但未声明 .bib 资源文件（\\addbibresource 或 \\bibliography）")
        if has_backend and has_bib:
            rep.add_pass("TEX007", "biblatex 配置完整（backend + bib 资源）")

    # --- TEX008/TEX009: Overfull/Underfull 信号（含严重程度分级） ---
    log_path = os.path.splitext(path)[0] + ".log"
    if os.path.exists(log_path):
        try:
            log_text = _read_text(log_path)
            overfull_lines = re.findall(r"Overfull.*", log_text)
            underfull_lines = re.findall(r"Underfull.*", log_text)

            # 解析 overfull 严重程度：提取 pt 值并分级
            overfull_severe = 0   # >50pt
            overfull_moderate = 0  # 20-50pt
            overfull_mild = 0      # <20pt
            overfull_unknown = 0   # 无法解析 pt 值
            for line in overfull_lines:
                m = re.search(r"\((\d+\.?\d*)pt too wide\)", line)
                if m:
                    pt_val = float(m.group(1))
                    if pt_val > 50:
                        overfull_severe += 1
                    elif pt_val >= 20:
                        overfull_moderate += 1
                    else:
                        overfull_mild += 1
                else:
                    overfull_unknown += 1

            if overfull_lines or underfull_lines:
                detail_parts = []
                if overfull_lines:
                    severity_parts = []
                    if overfull_severe:
                        severity_parts.append(f"重度(>50pt): {overfull_severe}")
                    if overfull_moderate:
                        severity_parts.append(f"中度(20-50pt): {overfull_moderate}")
                    if overfull_mild:
                        severity_parts.append(f"轻度(<20pt): {overfull_mild}")
                    if overfull_unknown:
                        severity_parts.append(f"未分级: {overfull_unknown}")
                    detail_parts.append(f"Overfull: {len(overfull_lines)} 处（{', '.join(severity_parts)}）")
                if underfull_lines:
                    detail_parts.append(f"Underfull: {len(underfull_lines)} 处")
                msg = f".log 文件中存在溢出信号：{', '.join(detail_parts)}"
                if overfull_severe > 0:
                    rep.add_error("TEX008", msg + "——重度溢出(>50pt)必须修复")
                else:
                    rep.add_warning("TEX008", msg + "（请人工判断是否可接受）")
            else:
                rep.add_pass("TEX008", ".log 文件中未检测到 Overfull/Underfull 信号")
        except Exception:
            rep.add_info("TEX009", "无法读取 .log 文件，请运行 xelatex 后重检")
    else:
        rep.add_info("TEX009", "未找到 .log 文件，请运行 xelatex 后重检（编译后会在同目录生成 .log）")

    # --- TEX010: \includegraphics 缺少 width 参数 ---
    for m in re.finditer(r"\\includegraphics(?:\[([^\]]*)\])?\{", text):
        opts = m.group(1)
        line = _line_no_from_offset(text, m.start())
        if not opts or "width" not in opts:
            rep.add_warning("TEX010", "\\includegraphics 缺少 width 参数（可能导致图片超出页面）", line=line)

    # --- TEX011: tabular 列数 > 5 且未使用 tabularx ---
    has_tabularx = "tabularx" in pkg_names or any("tabularx" in p for p in pkg_names)
    for m in re.finditer(r"\\begin\{tabular\}", text):
        cols = _count_tabular_cols(text, m.end())
        line = _line_no_from_offset(text, m.start())
        if cols > 5 and not has_tabularx:
            rep.add_warning(
                "TEX011",
                f"tabular 列数 {cols} > 5 且未加载 tabularx 宏包（超宽风险）",
                line=line,
            )

    # --- TEX012: \resizebox{\textwidth} 强制缩放 ---
    for m in re.finditer(r"\\resizebox\{\\textwidth\}", text):
        line = _line_no_from_offset(text, m.start())
        rep.add_warning("TEX012", "使用了 \\resizebox{\\textwidth} 强制缩放（可能导致字体不一致）", line=line)

    # --- TEX013: table/figure 环境缺少 \centering ---
    for env_name in ("table", "figure", "figure*", "table*"):
        for m in re.finditer(rf"\\begin\{{{env_name}\}}", text):
            start = m.start()
            # 查找对应的 \end{...} 位置
            end_m = re.search(rf"\\end\{{{env_name}\}}", text[start:])
            if end_m:
                env_body = text[start:start + end_m.end()]
                if "\\centering" not in env_body:
                    line = _line_no_from_offset(text, start)
                    rep.add_warning(
                        "TEX013",
                        f"{{{env_name}}} 环境缺少 \\centering（可能导致内容左偏）",
                        line=line,
                    )

    # --- TEX014: tabular 使用窄列说明符（l/c/r）且列数 ≥ 5，未使用 p{width} 或 tabularx ---
    has_tabularx_14 = "tabularx" in pkg_names or any("tabularx" in p for p in pkg_names)
    for m in re.finditer(r"\\begin\{tabular\}\{([^}]*)\}", text):
        spec = m.group(1)
        line = _line_no_from_offset(text, m.start())
        # 统计列数
        col_count = len(re.findall(r"[lcr]", spec))
        # 检查是否使用了 p{...} 列
        has_p_col = bool(re.search(r"p\{", spec))
        if col_count >= 5 and not has_p_col and not has_tabularx_14:
            rep.add_warning(
                "TEX014",
                f"tabular 有 {col_count} 列且全部使用固定宽度说明符（l/c/r），未使用 p{{width}} 或 tabularx（溢出高风险）",
                line=line,
            )

    # --- TEX015: tabular 不在 table/table* 环境内且缺少居中机制 ---
    # 先收集所有 table/table* 环境的起止位置区间
    table_intervals: List[Tuple[int, int]] = []
    for env in ("table", "table*"):
        for m in re.finditer(rf"\\begin\{{{env}\}}", text):
            start = m.start()
            end_m = re.search(rf"\\end\{{{env}\}}", text[start:])
            if end_m:
                end = start + end_m.end()
                table_intervals.append((start, end))

    for m in re.finditer(r"\\begin\{tabular\}", text):
        t_start = m.start()
        line = _line_no_from_offset(text, t_start)

        # 如果该 tabular 位于某个 table/table* 环境内，跳过（TEX013 已处理）
        inside_table = any(start <= t_start < end for start, end in table_intervals)
        if inside_table:
            continue

        # 不在 table 环境内：向前搜索最多 300 字符，检查是否存在居中机制
        search_start = max(0, t_start - 300)
        prefix = text[search_start:t_start]
        if "\\centering" in prefix or "\\begin{center}" in prefix:
            continue

        rep.add_warning(
            "TEX015",
            "tabular 不在 table 环境内且缺少 \\centering 或 \\begin{center} 居中机制（可能左偏）",
            line=line,
        )

    # --- TEX016: TikZ 文字重叠检测（pdftotext -bbox） ---
    # 此检查需要 xelatex/pdflatex + pdftotext，工具不可用时退化为 info
    if not skip_tikz_overlap:
        tikz_overlap_msgs = _check_tikz_overlap(path, text)
        if tikz_overlap_msgs:
            rep.messages.extend(tikz_overlap_msgs)
    else:
        rep.add_info("TEX016", "已通过 --skip-tikz-overlap 跳过 TikZ 包围盒重叠检测")

    # --- TEX017: 图例位置校验 ---
    if not skip_legend_check:
        legend_rep = _check_legend_placement(path, text)
        rep.messages.extend(legend_rep.messages)
    else:
        rep.add_info("TEX017", "已通过 --skip-legend-check 跳过图例位置校验")

    return rep


# ---------------------------------------------------------------------------
# Marp 检查
# ---------------------------------------------------------------------------


def _check_marp(path: str, text: str) -> FileReport:
    rep = FileReport(path=path, file_type="marp")
    file_dir = os.path.dirname(path)

    # --- MARP003: 是否以 --- 开始（容忍前导空白） ---
    stripped_start = text.lstrip()
    if not stripped_start.startswith("---"):
        rep.add_error("MARP003", "文件不以 front matter '---' 开始（Marp 要求顶部 front matter）")
    elif not text.startswith("---"):
        rep.add_warning("MARP003", "front matter 前有非空白字符（建议删除前导空白行）")

    # --- Front matter 解析（尝试去除前导空白后解析） ---
    fm, body = _split_front_matter(text)
    if fm is None and stripped_start.startswith("---"):
        # 前导空白导致解析失败，尝试从剔除空白的位置重新解析
        fm, body = _split_front_matter(stripped_start)
        if fm is not None:
            # 调整 body 偏移：stripped_start.body 对应 text 的剩余部分
            fm_end_in_stripped = len(stripped_start) - len(body)
            body = text[text.find(stripped_start) + fm_end_in_stripped:]
    if fm is None:
        # 无有效 front matter，后续 body 级检查仍执行
        rep.add_error("MARP004", "front matter 缺少 marp: true")
        rep.add_error("MARP005", "front matter 缺少 theme:")
        body = text  # 以全文作为 body 继续检查
        meta = {}
    else:
        meta = _parse_simple_front_matter(fm)

    # --- MARP004: marp: true ---
    marp_val = meta.get("marp", "").strip().lower()
    if marp_val not in {"true", "yes", "1"}:
        rep.add_error("MARP004", "front matter 缺少 marp: true")
    else:
        rep.add_pass("MARP004", "front matter 包含 marp: true")

    # --- MARP005: theme: ---
    if "theme" not in meta:
        rep.add_error("MARP005", "front matter 缺少 theme: 声明")
    else:
        rep.add_pass("MARP005", f"front matter 包含 theme: {meta['theme']}")

    # --- MARP016: front matter 中 table 元素的居中样式检查 ---
    # Marp 表格默认 width: 100% 且左对齐，需在 style 块中设置 margin: 0 auto 等居中属性
    if fm is not None:
        style_content = _extract_style_from_fm(fm)
        if style_content is not None and style_content.strip():
            # 检查 style 块中是否定义了 table 相关的 CSS 规则
            table_match = re.search(r'table\s*\{([^}]*)\}', style_content)
            if table_match:
                # 已定义 table 规则 → 在该规则块内检查是否包含居中属性
                table_body = table_match.group(1)
                has_centering = (
                    re.search(r'margin\s*:\s*0\s+auto', table_body) is not None
                    or (
                        re.search(r'margin-left\s*:\s*auto', table_body) is not None
                        and re.search(r'margin-right\s*:\s*auto', table_body) is not None
                    )
                )
                if has_centering:
                    rep.add_pass(
                        "MARP016",
                        "front matter 中 table 样式已包含居中属性（margin: 0 auto 或等效样式）",
                    )
                else:
                    rep.add_warning(
                        "MARP016",
                        "front matter 中 table 样式缺少居中属性"
                        "（建议添加 margin: 0 auto 或 margin-left: auto; margin-right: auto）",
                    )
            else:
                # style 块存在但未定义 table 规则
                rep.add_warning(
                    "MARP016",
                    "front matter 缺少 table 元素的居中样式"
                    "（Marp 表格默认左对齐，建议添加 table { margin: 0 auto; } 或等效样式）",
                )
        else:
            # style 块不存在或为空
            rep.add_warning(
                "MARP016",
                "front matter 缺少 table 元素的居中样式"
                "（Marp 表格默认左对齐，建议添加 table { margin: 0 auto; } 或等效样式）",
            )

    # --- MARP001: --- 分隔符与内容同行的非法情况 ---
    # 合法：--- 独占一行（前后内容在不同行，含可选前后空白）
    # 非法：--- 与内容在同一行（如 "text ---" / "--- <!-- comment -->" / "---text"）
    # 排除表格行（以 | 开头），避免表格分隔行 |---|---| 误触发
    body_start_offset = len(text) - len(body)
    for i, line in enumerate(body.splitlines()):
        stripped = line.strip()
        if stripped == '---':
            continue  # valid: --- alone on the line
        if '---' in stripped and not stripped.startswith('|'):
            # find position in original text for line number
            pos = body.find(line, 0 if i == 0 else body.find('\n'.join(body.splitlines()[:i])) + 1 if i > 0 else 0)
            if pos >= 0:
                line_no = _line_no_from_offset(text, body_start_offset + pos)
            else:
                line_no = None
            rep.add_error("MARP001", f"分隔符 '---' 与内容同行：'{stripped[:50]}'", line=line_no)

    # --- MARP002: 连续 --- 分隔符 ---
    for m in re.finditer(r"(?ms)^\s*---\s*$\s*^\s*---\s*$", body):
        line_no = _line_no_from_offset(text, len(text) - len(body) + m.start())
        rep.add_error("MARP002", "检测到连续 '---' 分隔符（会产生空白页）", line=line_no)

    # --- MARP006: EOF newline ---
    if text and not text.endswith("\n"):
        rep.add_warning("MARP006", "文件末尾缺少换行（EOF newline），建议补一个换行")

    # --- 提取 CSS 样式块供 MARP015 高度估算使用 ---
    style_content: Optional[str] = None
    if fm is not None:
        style_content = _extract_style_from_fm(fm)

    # --- 按 slide 检查（MARP007-MARP015） ---
    slides = _split_marp_slides(text)
    slide_start_positions: List[int] = []
    # 计算每个 slide 在原文中的起始位置（用于行号）
    search_from = len(text) - len(body)
    parts = re.split(r"(?m)^\s*---\s*$", body)
    pos = search_from
    for part in parts:
        stripped = part.strip("\r\n")
        if stripped.strip():
            # 在 body 中找到此 part 的起始
            idx = body.find(stripped, pos - search_from if pos > search_from else 0)
            if idx >= 0:
                slide_start_positions.append(search_from + idx)
        pos += len(part) + len("\n---\n")

    for slide_idx, (slide, start_pos) in enumerate(zip(slides, slide_start_positions[:len(slides)]), start=1):
        # --- MARP007: 图片路径可解析性 ---
        image_paths = _extract_markdown_image_paths(slide)
        for img_path, img_line in image_paths:
            if _is_remote_url(img_path):
                rep.add_info("MARP014", f"slide {slide_idx}: 远程 URL 图片跳过路径检查：{img_path}", line=img_line)
                continue
            # 尝试相对路径解析
            resolved = os.path.join(file_dir, img_path)
            if os.path.exists(resolved):
                rep.add_pass("MARP007", f"slide {slide_idx}: 图片路径可解析：{img_path}", line=img_line)
            else:
                rep.add_error("MARP007", f"slide {slide_idx}: 图片路径不可解析：{img_path}", line=img_line)

        # --- MARP008: 文字密度 ---
        # 去除 Markdown 标记后统计纯文字
        plain = re.sub(r"<[^>]+>", "", slide)  # 去 HTML
        plain = re.sub(r"!\[.*?\]\(.*?\)", "", plain)  # 去图片
        plain = re.sub(r"\[([^\]]*)\]\(.*?\)", r"\1", plain)  # 链接取文字
        plain = re.sub(r"[#*`>\[\]|_~\-]", "", plain)  # 去 Markdown 标记
        plain = re.sub(r"\s+", "", plain)  # 去空白
        chinese_count = _count_chinese_chars(plain)
        total_chars = len(plain)
        if chinese_count > 150:
            rep.add_warning("MARP008", f"slide {slide_idx}: 中文字数 {chinese_count} > 150（密度偏高，建议考虑拆页）")
        elif total_chars > 400:
            rep.add_warning("MARP008", f"slide {slide_idx}: 总字符数 {total_chars} > 400（密度偏高，建议考虑拆页）")

        # --- MARP009: 单页表格过大（行>8 或 列>5） ---
        tables = _extract_marp_tables(slide)
        for rows, cols, _cells in tables:
            if rows > 8 or cols > 5:
                rep.add_warning("MARP009", f"slide {slide_idx}: 表格 {rows}×{cols} 过大（建议简化或拆分）")
            # --- MARP012: 表格列数 > 4 ---
            if cols > 4:
                rep.add_warning("MARP012", f"slide {slide_idx}: 表格列数 {cols} > 4（存在溢出风险）")
            # --- MARP013: 单元格字符 > 60 ---
            for ci, cell in enumerate(_cells):
                if len(cell) > 60:
                    rep.add_warning(
                        "MARP013",
                        f"slide {slide_idx}: 表格单元格[{ci+1}]字符数 {len(cell)} > 60（'{cell[:30]}...'）",
                    )
                    break  # 每表格只报告一次

        # --- MARP010: <img> 标签缺少居中 ---
        for m in re.finditer(r"<img[^>]*>", slide, flags=re.IGNORECASE):
            tag = m.group(0)
            if "margin" not in tag and "text-align" not in tag and "display:block" not in tag:
                line_no = _line_no_from_offset(text, start_pos + m.start())
                rep.add_warning("MARP010", f"slide {slide_idx}: <img> 标签缺少居中样式", line=line_no)

        # --- MARP011: ![]() 无后续居中指令 ---
        for m in re.finditer(r"!\[([^\]]*)\]\(([^)]+)\)", slide):
            end_pos = m.end()
            if not _has_centering_after_image(slide, end_pos):
                line_no = _line_no_from_offset(text, start_pos + m.start())
                rep.add_warning(
                    "MARP011",
                    f"slide {slide_idx}: Markdown 图片 '![]()' 后缺少居中指令（建议加 <center> 或 style=\"display:block;margin:auto\"）",
                    line=line_no,
                )

        # --- MARP015: 单页内容高度估算（静态防溢出检测） ---
        # 基于 1280x720 视口、32px 字号、80px padding 推算可用高度 ≈ 560px
        lines = slide.splitlines()
        non_empty_lines = [l for l in lines if l.strip() and not l.strip().startswith("<!--")]
        # 统计标题和文本行
        h1_count = sum(1 for l in non_empty_lines if re.match(r"^#\s", l))
        h2_count = sum(1 for l in non_empty_lines if re.match(r"^##\s", l))
        h3_count = sum(1 for l in non_empty_lines if re.match(r"^###\s", l))
        list_item_count = sum(1 for l in non_empty_lines if re.match(r"^[\s]*[-*+]\s", l))
        # 统计表格行
        table_rows_total = sum(rows for rows, _, _ in _extract_marp_tables(slide))
        # 普通文本行 = 非标题、非列表、非表格分隔行、非注释
        text_lines = sum(
            1 for l in non_empty_lines
            if not re.match(r"^#{1,3}\s", l)
            and not re.match(r"^[\s]*[-*+]\s", l)
            and not re.match(r"^\|", l)
            and not re.match(r"^[\s]*---", l)
            and not re.match(r"^\$\$", l)
        )
        # 高度估算（单位 px）
        # 基准值：1280×720 视口、32px 字号、80px padding、可用高度 ≈ 560px
        base_fs = 32  # section 基准字号
        lh = 1.6  # 基准行高

        # --- 检测 slide CSS class 并应用字号/行高覆写 ---
        slide_class = _parse_slide_class_directive(slide)
        font_overrides: Dict[str, float] = {}
        if slide_class and style_content is not None:
            font_overrides = _extract_class_font_overrides(style_content, slide_class)

        # 各元素字号（em），默认值来自 section CSS 规则
        h1_fs_em = font_overrides.get("h1", 2.5)
        h2_fs_em = font_overrides.get("h2", 1.8)
        h3_fs_em = font_overrides.get("h3", 1.3)
        text_fs_em = font_overrides.get("p", 1.0)  # <p> 标签默认继承 section 字号
        h1_lh = font_overrides.get("h1_lh", lh)
        h2_lh = font_overrides.get("h2_lh", lh)
        h3_lh = font_overrides.get("h3_lh", lh)
        text_lh = font_overrides.get("p_lh", lh)

        # 应用覆写后的实际像素字号
        h1_fs_px = h1_fs_em * base_fs
        h2_fs_px = h2_fs_em * base_fs
        h3_fs_px = h3_fs_em * base_fs
        text_fs_px = text_fs_em * base_fs

        est_height = 0
        est_height += h1_count * (h1_fs_px * h1_lh + 0.6 * h1_fs_px)  # h1: font-size + margin-bottom
        est_height += h2_count * (h2_fs_px * h2_lh + 0.8 * h2_fs_px)
        est_height += h3_count * (h3_fs_px * h3_lh + 0.5 * h3_fs_px)
        est_height += list_item_count * (text_fs_px * text_lh + 0.8 * text_fs_px)
        est_height += text_lines * text_fs_px * text_lh
        est_height += table_rows_total * 28  # 表格行高不受 class 覆写影响
        # 可用高度 = 720 - 80*2 padding = 560
        avail = 560
        if est_height > avail * 0.95:  # >532px
            sev = "error" if est_height > avail else "warning"
            pct = int(est_height / avail * 100)
            rep_msg = (
                f"slide {slide_idx}: 估算内容高度 {int(est_height)}px / 可用 {avail}px ({pct}%)"
                f" —— h1×{h1_count} h2×{h2_count} h3×{h3_count} 列表×{list_item_count}"
                f" 文本行×{text_lines} 表格行×{table_rows_total}"
            )
            if est_height > avail:
                rep.add_error("MARP015", rep_msg + "（高度溢出，必须拆页或精简内容）")
            else:
                rep.add_warning("MARP015", rep_msg + "（接近溢出边界，建议拆页或精简）")

    return rep


# ---------------------------------------------------------------------------
# Playwright 视觉溢出检测（默认自动运行，--skip-visual 跳过）
# ---------------------------------------------------------------------------


def _find_marp_cli() -> Optional[str]:
    """定位 marp CLI 可执行文件路径。"""
    # 优先 npx
    try:
        result = subprocess.run(
            ["npx", "marp", "--version"], capture_output=True, text=True, timeout=30,
            shell=(sys.platform == "win32"),
        )
        if result.returncode == 0:
            return "npx marp"
    except Exception:
        pass
    # 其次直接 marp
    try:
        result = subprocess.run(
            ["marp", "--version"], capture_output=True, text=True, timeout=30,
            shell=(sys.platform == "win32"),
        )
        if result.returncode == 0:
            return "marp"
    except Exception:
        pass
    return None


def _check_marp_visual(path: str, text: str, timeout_ms: int = 30000) -> List[CheckMessage]:
    """
    使用 Playwright 渲染 Marp HTML 并检测每页视觉溢出。
    返回 CheckMessage 列表。

    流程：
    1. marp CLI 导出 HTML 到临时文件
    2. Playwright 无头浏览器打开 HTML
    3. 对每个 <section> 测量内容边界 vs 视口
    4. 报告溢出
    """
    messages: List[CheckMessage] = []

    # --- 检查 Playwright 是否可用 ---
    try:
        from playwright.sync_api import sync_playwright  # type: ignore[import-untyped]
    except ImportError:
        messages.append(CheckMessage(
            "info", "VISUAL001",
            "Playwright 未安装，跳过视觉溢出检测。安装：pip install playwright && python -m playwright install chromium"
        ))
        return messages

    # --- 检查 marp CLI 是否可用 ---
    marp_cmd = _find_marp_cli()
    if marp_cmd is None:
        messages.append(CheckMessage(
            "error", "VISUAL002",
            "marp CLI 不可用，无法进行视觉溢出检测。安装：npm install -g @marp-team/marp-cli"
        ))
        return messages

    # --- 导出 HTML ---
    file_dir = os.path.dirname(path)
    with tempfile.TemporaryDirectory(prefix="marp_visual_") as tmpdir:
        html_path = os.path.join(tmpdir, "slide.html")
        marp_args = marp_cmd.split() + [path, "-o", html_path]
        try:
            result = subprocess.run(
                marp_args, capture_output=True, text=True, timeout=60,
                cwd=file_dir,
                shell=(sys.platform == "win32"),
            )
            if result.returncode != 0:
                messages.append(CheckMessage(
                    "error", "VISUAL003",
                    f"marp HTML 导出失败：{result.stderr[:200]}"
                ))
                return messages
        except subprocess.TimeoutExpired:
            messages.append(CheckMessage("error", "VISUAL003", "marp HTML 导出超时"))
            return messages
        except Exception as e:
            messages.append(CheckMessage("error", "VISUAL003", f"marp HTML 导出异常：{e}"))
            return messages

        if not os.path.exists(html_path) or os.path.getsize(html_path) == 0:
            messages.append(CheckMessage("error", "VISUAL003", "marp HTML 导出文件为空"))
            return messages

        # --- Playwright 渲染检测 ---
        try:
            with sync_playwright() as p:
                browser = p.chromium.launch(headless=True)
                page = browser.new_page(viewport={"width": 1280, "height": 720})
                page.goto(f"file:///{html_path.replace(os.sep, '/')}", wait_until="networkidle",
                          timeout=timeout_ms)

                # 等待渲染完成
                page.wait_for_timeout(1000)

                # 获取所有 slide sections
                slides_info = page.evaluate("""() => {
                    const sections = document.querySelectorAll('section');
                    const results = [];
                    sections.forEach((sec, i) => {
                        const rect = sec.getBoundingClientRect();
                        const vw = window.innerWidth;
                        const vh = window.innerHeight;
                        // 检测内容是否超出 section 可视范围
                        const children = sec.children;
                        let maxBottom = 0;
                        let maxRight = 0;
                        for (const child of children) {
                            const cr = child.getBoundingClientRect();
                            if (cr.bottom > maxBottom) maxBottom = cr.bottom;
                            if (cr.right > maxRight) maxRight = cr.right;
                        }
                        // 如果没子元素，用 section 自身
                        if (children.length === 0) {
                            maxBottom = rect.bottom;
                            maxRight = rect.right;
                        }
                        const overflowBottom = Math.max(0, maxBottom - vh);
                        const overflowRight = Math.max(0, maxRight - vw);
                        results.push({
                            index: i + 1,
                            sectionTop: Math.round(rect.top),
                            sectionHeight: Math.round(rect.height),
                            maxBottom: Math.round(maxBottom),
                            maxRight: Math.round(maxRight),
                            overflowBottom: Math.round(overflowBottom),
                            overflowRight: Math.round(overflowRight),
                            viewportWidth: vw,
                            viewportHeight: vh
                        });
                    });
                    return results;
                }""")

                for si in slides_info:
                    idx = si["index"]
                    ob = si["overflowBottom"]
                    o_r = si["overflowRight"]

                    if ob > 5 or o_r > 5:
                        detail = (
                            f"slide {idx}: 视觉溢出 —— "
                            f"底部溢出 {ob}px, 右侧溢出 {o_r}px "
                            f"(内容底边 {si['maxBottom']}px / 视口高 {si['viewportHeight']}px, "
                            f"内容右边 {si['maxRight']}px / 视口宽 {si['viewportWidth']}px)"
                        )
                        if ob > 20 or o_r > 20:
                            messages.append(CheckMessage(
                                "error", "VISUAL004",
                                detail + "（重度视觉溢出，必须修复）"
                            ))
                        else:
                            messages.append(CheckMessage(
                                "warning", "VISUAL004",
                                detail + "（轻度溢出，建议调整）"
                            ))
                    else:
                        messages.append(CheckMessage(
                            "pass", "VISUAL004",
                            f"slide {idx}: 视觉检测通过（底部溢出 {ob}px，右侧溢出 {o_r}px）"
                        ))

                browser.close()
        except Exception as e:
            messages.append(CheckMessage(
                "error", "VISUAL005",
                f"Playwright 视觉检测异常：{str(e)[:200]}"
            ))

    return messages


# ---------------------------------------------------------------------------
# 报告生成
# ---------------------------------------------------------------------------


def _render_json_report(target: str, reports: List[FileReport]) -> Dict:
    files_data = [r.to_dict() for r in reports]
    total_errors = sum(r.error_count for r in reports)
    total_warnings = sum(r.warning_count for r in reports)

    return {
        "script": "acp-traetune-kerrigan-s-tex-marp-necklace/format_guard",
        "declaration": DECLARATION,
        "target": target,
        "generated_at": _now_iso(),
        "files": files_data,
        "overall": {
            "errors": total_errors,
            "warnings": total_warnings,
            "files_scanned": len(reports),
        },
    }


def _render_markdown_report(data: Dict) -> str:
    lines: List[str] = []
    lines.append("# format_guard 报告")
    lines.append("")
    lines.append(f"> ⚠️ {DECLARATION}")
    lines.append("")
    lines.append(f"- **生成时间**: {data.get('generated_at', '')}")
    lines.append(f"- **扫描目标**: {data.get('target', '')}")
    lines.append(f"- **文件数**: {data.get('overall', {}).get('files_scanned', 0)}")
    lines.append(f"- **Error**: {data.get('overall', {}).get('errors', 0)}")
    lines.append(f"- **Warning**: {data.get('overall', {}).get('warnings', 0)}")
    lines.append("")

    for f in data.get("files", []):
        ftype = f.get("file_type", "unknown").upper()
        fpath = f.get("path", "")
        summary = f.get("summary", {})
        msgs = f.get("messages", [])

        lines.append(f"## {ftype} | {os.path.basename(fpath)}")
        lines.append(f"  - 路径: {fpath}")
        lines.append(f"  - Error: {summary.get('errors', 0)} | Warning: {summary.get('warnings', 0)} | Pass: {summary.get('passes', 0)}")
        lines.append("")

        if msgs:
            lines.append("| 级别 | 代码 | 行号 | 消息 |")
            lines.append("|------|------|------|------|")
            for m in msgs:
                sev_icon = {"error": "🔴", "warning": "🟡", "pass": "🟢", "info": "ℹ️"}.get(m["severity"], "")
                line_str = str(m["line"]) if m["line"] is not None else "-"
                msg_text = m["message"].replace("|", "\\|")
                lines.append(f"| {sev_icon} {m['severity']} | {m['code']} | {line_str} | {msg_text} |")
            lines.append("")

    return "\n".join(lines).rstrip() + "\n"


# ---------------------------------------------------------------------------
# 主入口
# ---------------------------------------------------------------------------


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(
        prog="format_guard.py",
        description="极简格式性校验脚本（LaTeX .tex / Marp .md）——仅覆盖机械性格式风险，不替代人工审查",
    )
    ap.add_argument(
        "target",
        help="输入文件或目录（目录将递归扫描 .tex/.md）",
    )
    ap.add_argument(
        "--out-dir",
        default="",
        help="报告输出目录（默认：当前工作目录）",
    )
    ap.add_argument(
        "--out-prefix",
        default="format_guard_report",
        help="报告文件名前缀（默认：format_guard_report）",
    )
    ap.add_argument(
        "--skip-visual",
        action="store_true",
        default=False,
        help="跳过 Playwright 视觉溢出检测（默认自动运行，依赖 playwright + marp CLI）",
    )
    ap.add_argument(
        "--visual-timeout",
        type=int,
        default=30000,
        help="Playwright 视觉检测超时毫秒数（默认：30000）",
    )
    ap.add_argument(
        "--skip-tikz-overlap",
        action="store_true",
        default=False,
        help="跳过 TikZ 包围盒重叠检测（TEX016，需耗时编译，在 CI 或无 LaTeX 环境时可跳过）",
    )
    ap.add_argument(
        "--skip-legend-check",
        action="store_true",
        default=False,
        help="跳过图例位置校验（TEX017）",
    )
    args = ap.parse_args(argv)

    # 收集目标文件
    targets = _collect_targets(args.target)

    # 处理每个文件
    reports: List[FileReport] = []
    for t in targets:
        if not os.path.exists(t):
            rep = FileReport(path=t, file_type="unknown")
            rep.add_error("INPUT001", "输入路径不存在")
            reports.append(rep)
            continue

        ext = os.path.splitext(t)[1].lower()
        try:
            text = _read_text(t)
        except Exception:
            rep = FileReport(path=t, file_type="unknown")
            rep.add_error("INPUT002", "无法读取文件（编码或权限问题）")
            reports.append(rep)
            continue

        if ext == ".tex":
            rep = _check_latex(t, text, skip_tikz_overlap=args.skip_tikz_overlap,
                               skip_legend_check=args.skip_legend_check)
        elif ext == ".md":
            rep = _check_marp(t, text)
        else:
            rep = FileReport(path=t, file_type="unknown")
            rep.add_warning("TYPE001", f"不支持的文件类型（仅检查 .tex/.md）：{ext}")
        reports.append(rep)

    # --- Playwright 视觉溢出检测（默认自动运行，依赖可用时） ---
    if not args.skip_visual:
        # 探测依赖可用性
        _visual_available = True
        try:
            from playwright.sync_api import sync_playwright  # noqa: F811
        except ImportError:
            _visual_available = False
        _marp_available = _find_marp_cli() is not None
        if not _marp_available:
            _visual_available = False

        if not _visual_available:
            # 依赖不可用 → 为第一个 Marp 文件附加 info 消息
            marp_reports = [r for r in reports if r.file_type == "marp"]
            if marp_reports:
                missing = []
                try:
                    from playwright.sync_api import sync_playwright  # noqa: F811
                except ImportError:
                    missing.append("playwright (pip install playwright && python -m playwright install chromium)")
                if not _marp_available:
                    missing.append("marp CLI (npm install -g @marp-team/marp-cli)")
                marp_reports[0].add_info(
                    "VISUAL001",
                    f"视觉溢出检测跳过：缺少依赖——{'; '.join(missing)}",
                )
        else:
            for t in targets:
                ext = os.path.splitext(t)[1].lower()
                if ext == ".md" and os.path.exists(t):
                    try:
                        text = _read_text(t)
                    except Exception:
                        continue
                    fm, _body = _split_front_matter(text)
                    if fm is not None:
                        visual_msgs = _check_marp_visual(t, text, timeout_ms=args.visual_timeout)
                        existing = [r for r in reports if r.path == _normpath(t)]
                        if existing:
                            existing[0].messages.extend(visual_msgs)
                        else:
                            vrep = FileReport(path=_normpath(t), file_type="marp")
                            vrep.messages.extend(visual_msgs)
                            reports.append(vrep)

    # 计算退出码
    total_errors = sum(r.error_count for r in reports)
    exit_code = 2 if total_errors > 0 else 0

    # 输出目录
    out_dir = _normpath(args.out_dir) if args.out_dir else _normpath(os.getcwd())
    os.makedirs(out_dir, exist_ok=True)

    # 生成报告
    data = _render_json_report(args.target, reports)

    json_path = os.path.join(out_dir, f"{args.out_prefix}.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")

    md_path = os.path.join(out_dir, f"{args.out_prefix}.md")
    with open(md_path, "w", encoding="utf-8") as f:
        f.write(_render_markdown_report(data))

    # 终端摘要
    total_warnings = sum(r.warning_count for r in reports)
    sys.stdout.write(f"[format_guard] files={len(reports)} errors={total_errors} warnings={total_warnings}\n")
    sys.stdout.write(f"[format_guard] report_md={md_path}\n")
    sys.stdout.write(f"[format_guard] report_json={json_path}\n")
    sys.stdout.write(f"[format_guard] exit_code={exit_code}\n")

    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
