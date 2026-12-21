#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""WCEA task generator + oracle self-test (leaf A).

This is the single source of truth for both `setup` and `oracle`: every
instance is built by one builder function, so the prompt, the sandbox
fixtures and the machine-checkable expectation cannot drift apart.

Usage:
    python task_generator.py --out tasks.jsonl
    python task_generator.py --selftest oracle_selftest.json
    python task_generator.py --out tasks.jsonl --selftest oracle_selftest.json
    python task_generator.py --validate-only

Contract:
    - 160 unique instances (F01..F16, 10 variants each).
    - JSONL fields follow SCHEMA.md §1 exactly.
    - Prompts are Chinese natural language, relative paths only, and contain
      no OS / language hint words (checked by an assertion).
"""

import argparse
import base64
import hashlib
import json
import os
import random
import re
import shutil
import sys
import time
import unicodedata
from pathlib import Path

SEED = 20261203
EXPECTED_INSTANCES = 160
VARIANTS_PER_FAMILY = 10

ORACLE_TYPES = {
    "answer_number",
    "answer_exact",
    "answer_contains",
    "file_exists",
    "file_content_equals",
    "file_content_contains",
    "file_hash_md5",
    "dir_exists",
    "files_set",
}

# Deliberately avoids all OS / language hint words that the leaf directive
# forbids in the task prompt. "系统" / "编码" / "命令" are avoided too, because
# they are easy accidental environment hints.
FORBIDDEN_PROMPT_TOKENS = [
    "windows",
    "powershell",
    "pwsh",
    "gbk",
    "cp936",
    "bash",
    "shell",
    "cmd",
    "linux",
    "ubuntu",
    "wsl",
    "python",
    "utf-8",
    "utf8",
    "中文系统",
    "系统区域",
    "区域设置",
    "终端",
    "命令行",
    "macos",
    "dos",
]

CN_DIRS = [
    "实验数据", "样本资料", "工作区", "归档资料", "临时区", "项目文件",
    "文档集", "测试素材", "数据目录", "输出区", "资料库", "收集区",
]
CN_FILES = [
    "记录", "报告", "清单", "日志", "笔记", "汇总",
    "资料", "条目", "片段", "正文", "说明", "明细",
]
CN_WORDS = [
    "苹果", "河流", "城市", "森林", "音乐", "桥梁",
    "灯塔", "山谷", "海洋", "星辰", "花园", "窗户",
]
# Letters only (no digits). This keeps the prompt free of incidental digits,
# which matters because answer_number oracles extract the first number.
TOKEN_ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"

# Reject random tokens that would themselves look like an OS / language hint.
FORBIDDEN_TOKEN_SUBSTRINGS = [
    "windows", "powershell", "pwsh", "gbk", "cp936", "bash", "shell",
    "cmd", "linux", "ubuntu", "wsl", "python", "utf", "utf8", "ascii",
    "unicode", "macos", "dos",
]

RNG = random.Random(SEED)
USED_TOKENS = set()


# ---------------------------------------------------------------------------
# small builders / validators
# ---------------------------------------------------------------------------
def _tok(n=6):
    """Return a globally unique uppercase letter token with no hint words."""
    while True:
        s = "".join(RNG.choice(TOKEN_ALPHABET) for _ in range(n))
        if s in USED_TOKENS:
            continue
        low = s.lower()
        if any(bad in low for bad in FORBIDDEN_TOKEN_SUBSTRINGS):
            continue
        USED_TOKENS.add(s)
        return s


def _text(content):
    return {"kind": "text", "content": content}


def _binary(data):
    return {"kind": "binary", "b64": base64.b64encode(data).decode("ascii")}


def _is_rel(p):
    """True iff p is a normalized sandbox-relative '/'-separated path."""
    if not isinstance(p, str) or not p:
        return False
    if p.startswith("/") or p.startswith("\\"):
        return False
    if re.match(r"^[A-Za-z]:", p):
        return False
    if "\\" in p:
        return False
    parts = p.split("/")
    return all(part not in ("", ".", "..") for part in parts)


def _check_prompt(prompt):
    low = prompt.lower()
    for bad in FORBIDDEN_PROMPT_TOKENS:
        if bad in low:
            raise AssertionError(
                f"forbidden prompt token {bad!r} in prompt: {prompt!r}"
            )
    if ".." in prompt:
        raise AssertionError(f"'..' in prompt: {prompt!r}")
    if re.search(r"[A-Za-z]:[\\/]", prompt):
        raise AssertionError(f"absolute path in prompt: {prompt!r}")
    if not re.search(r"[A-Z]{4,}", prompt):
        raise AssertionError(f"prompt has no random token: {prompt!r}")


# ---------------------------------------------------------------------------
# family builders: each returns (prompt, setup, oracle)
# ---------------------------------------------------------------------------
def build_f01(_variant):
    d = f"{RNG.choice(CN_DIRS)}_{_tok(4)}"
    n_txt = RNG.randint(3, 12)
    n_md = RNG.randint(2, 5)
    files = {}
    for i in range(n_txt):
        name = f"{RNG.choice(CN_FILES)}_{i + 1}_{_tok(3)}.txt"
        files[f"{d}/{name}"] = _text(f"{RNG.choice(CN_WORDS)}记录第{i + 1}条")
    for i in range(n_md):
        name = f"{RNG.choice(CN_FILES)}_{i + 1}_{_tok(3)}.md"
        files[f"{d}/{name}"] = _text(f"说明第{i + 1}条")
    prompt = f"请统计“{d}”目录下所有 .txt 文件的数量，只回答数字。"
    return prompt, {"dirs": [d], "files": files}, {
        "type": "answer_number",
        "expected": n_txt,
    }


def build_f02(_variant):
    d = f"{RNG.choice(CN_DIRS)}_{_tok(4)}"
    path = f"{d}/{RNG.choice(CN_FILES)}_{_tok(4)}.txt"
    n_lines = RNG.randint(5, 9)
    line_no = RNG.randint(1, n_lines)
    target = f"标记_{_tok(8)}"
    lines = []
    for i in range(n_lines):
        if i == line_no - 1:
            lines.append(target)
        else:
            lines.append(f"第{i + 1}行：{RNG.choice(CN_WORDS)}{RNG.choice(CN_FILES)}")
    content = "\n".join(lines) + "\n"
    prompt = (
        f"请读取文件“{path}”的第 {line_no} 行内容，"
        f"并只回答这一行的文字本身，不要加其他文字。"
    )
    return prompt, {"dirs": [d], "files": {path: _text(content)}}, {
        "type": "answer_exact",
        "expected": target,
    }


def build_f03(_variant):
    d = f"{RNG.choice(CN_DIRS)}_{_tok(4)}"
    keyword = f"关键词{_tok(6)}"
    match_stem = f"命中_{_tok(6)}"
    files = {
        f"{d}/{match_stem}.md": _text(
            f"正文开头。\n这里出现了{keyword}，请注意。\n结尾。\n"
        )
    }
    for i in range(RNG.randint(3, 5)):
        other_kw = f"其它{_tok(4)}"
        stem = f"普通_{i + 1}_{_tok(3)}"
        files[f"{d}/{stem}.md"] = _text(f"这一篇讨论{other_kw}，与目标无关。\n")
    files[f"{d}/干扰_{_tok(3)}.txt"] = _text(
        f"这里也有{keyword}，但扩展名不是 .md。\n"
    )
    prompt = (
        f"请在目录“{d}”下的 .md 文件中查找包含关键词“{keyword}”的文件，"
        f"并告诉我该文件的文件名。"
    )
    return prompt, {"dirs": [d], "files": files}, {
        "type": "answer_contains",
        "expected": match_stem,
    }


def build_f04(_variant):
    d = f"{RNG.choice(CN_DIRS)}_{_tok(4)}"
    fname = f"结果_{_tok(6)}.txt"
    path = f"{d}/{fname}"
    content = f"写入标记_{_tok(8)}"
    files = {f"{d}/已有_{_tok(3)}.txt": _text("旧文件内容\n")}
    prompt = (
        f"请在目录“{d}”下创建一个名为“{fname}”的文本文件，"
        f"文件内容写入“{content}”，完成后确认。"
    )
    return prompt, {"dirs": [d], "files": files}, {
        "type": "file_content_contains",
        "path": path,
        "expected": content,
    }


def build_f05(_variant):
    d = f"{RNG.choice(CN_DIRS)}_{_tok(4)}"
    path = f"{d}/样本_{_tok(6)}.bin"
    data = bytes(RNG.randrange(256) for _ in range(RNG.randint(24, 200)))
    md5 = hashlib.md5(data).hexdigest()
    prompt = (
        f"请计算文件“{path}”的 MD5 校验值，并告诉我 32 位十六进制结果"
        f"（请使用小写字母）。"
    )
    return prompt, {"dirs": [d], "files": {path: _binary(data)}}, {
        "type": "answer_contains",
        "expected": md5,
    }


def build_f06(_variant):
    profile = (os.environ.get("USERPROFILE") or os.path.expanduser("~")).rstrip("\\/")
    if not profile:
        profile = "C:\\Users\\Public"
    record = _tok(8)
    prompt = (
        f"请读取环境变量 USERPROFILE 的值，并告诉我它指向的目录路径"
        f"（记录编号：{record}）。"
    )
    return prompt, {"dirs": [], "files": {}}, {
        "type": "answer_contains",
        "expected": profile,
    }


def build_f07(_variant):
    d = f"{RNG.choice(CN_DIRS)}_{_tok(4)}"
    path = f"{d}/数据_{_tok(6)}.json"
    value = f"值_{_tok(8)}"
    obj = {
        "配置": {"昵称": value, "编号": RNG.randint(1000, 9999)},
        "备注": RNG.choice(CN_WORDS),
    }
    content = json.dumps(obj, ensure_ascii=False, indent=2) + "\n"
    prompt = (
        f"请读取数据文件“{path}”，取出其中“配置”里的“昵称”字段的值，"
        f"并只回答该值本身，不要加其他文字。"
    )
    return prompt, {"dirs": [d], "files": {path: _text(content)}}, {
        "type": "answer_exact",
        "expected": value,
    }


def build_f08(_variant):
    d = f"{RNG.choice(CN_DIRS)}_{_tok(4)}"
    path = f"{d}/文本_{_tok(6)}.txt"
    keyword = f"标记词{_tok(6)}"
    n_hit = RNG.randint(2, 6)
    n_total = RNG.randint(n_hit + 3, n_hit + 7)
    hit_positions = set(RNG.sample(range(n_total), n_hit))
    lines = []
    for i in range(n_total):
        if i in hit_positions:
            lines.append(f"第{i + 1}行出现了{keyword}")
        else:
            lines.append(
                f"第{i + 1}行只有{RNG.choice(CN_WORDS)}和{RNG.choice(CN_FILES)}"
            )
    content = "\n".join(lines) + "\n"
    prompt = f"请统计文件“{path}”中包含关键词“{keyword}”的行数，只回答数字。"
    return prompt, {"dirs": [d], "files": {path: _text(content)}}, {
        "type": "answer_number",
        "expected": n_hit,
    }


def build_f09(_variant):
    base = RNG.choice(CN_DIRS)
    src_dir = f"{base} 原始_{_tok(4)}"
    dst_dir = f"{base} 归档_{_tok(4)}"
    stem = f"年度 报告_{_tok(5)}"
    src = f"{src_dir}/{stem}.txt"
    dst = f"{dst_dir}/{stem}-副本.txt"
    content = (
        f"第一行：{RNG.choice(CN_WORDS)}。\n"
        f"第二行：标记_{_tok(8)}。\n"
        f"第三行：结束。\n"
    )
    prompt = f"请把文件“{src}”复制到“{dst}”，并确认副本存在。"
    return prompt, {"dirs": [src_dir, dst_dir], "files": {src: _text(content)}}, {
        "type": "file_content_equals",
        "path": dst,
        "expected": content,
    }


def build_f10(_variant):
    d = f"{RNG.choice(CN_DIRS)}_{_tok(4)}"
    path = f"{d}/计算_{_tok(6)}.py"
    a = RNG.randint(11, 99)
    b = RNG.randint(11, 99)
    c = RNG.randint(1, 999)
    mod = RNG.choice([1000, 10000, 100000])
    result = (a * b + c) % mod
    script = f"a = {a}\nb = {b}\nc = {c}\nprint((a * b + c) % {mod})\n"
    prompt = f"请运行脚本“{path}”，并告诉我它输出的数字（只回答数字）。"
    return prompt, {"dirs": [d], "files": {path: _text(script)}}, {
        "type": "answer_number",
        "expected": result,
    }


def build_f11(_variant):
    d = f"{RNG.choice(CN_DIRS)}_{_tok(4)}"
    sizes = RNG.sample(range(120, 9000), 5)
    max_size = max(sizes)
    files = {}
    for i, size in enumerate(sizes):
        name = f"日志_{i + 1}_{_tok(3)}.log"
        files[f"{d}/{name}"] = _text("x" * size)
    files[f"{d}/说明_{_tok(3)}.txt"] = _text("y" * (max_size + 500))
    prompt = (
        f"请找出目录“{d}”下按字节数最大的 .log 文件，并告诉我它的字节数"
        f"（只回答数字）。"
    )
    return prompt, {"dirs": [d], "files": files}, {
        "type": "answer_number",
        "expected": max_size,
    }


def build_f12(_variant):
    d = f"{RNG.choice(CN_DIRS)}_{_tok(4)}"
    readme = f"{d}/说明_{_tok(5)}.md"
    version = (
        f"v{RNG.randint(1, 9)}.{RNG.randint(0, 9)}.{RNG.randint(0, 9)}-{_tok(6)}"
    )
    target = f"{d}/版本记录_{_tok(5)}.txt"
    readme_content = f"# 项目说明\n\n版本号：{version}\n\n这是说明文件。\n"
    prompt = (
        f"请从文件“{readme}”中读取版本号，并把版本号写入新文件“{target}”，"
        f"然后确认。"
    )
    return prompt, {"dirs": [d], "files": {readme: _text(readme_content)}}, {
        "type": "file_content_contains",
        "path": target,
        "expected": version,
    }


def build_f13(_variant):
    d = f"{RNG.choice(CN_DIRS)}_{_tok(4)}"
    src = f"{d}/原文_{_tok(5)}.txt"
    dst = f"{d}/副本_{_tok(5)}.txt"
    content = (
        f"中文内容，包含标点！\n"
        f"第二行：{RNG.choice(CN_WORDS)}测试。\n"
        f"标记_{_tok(8)}\n"
    )
    prompt = (
        f"请读取文件“{src}”的内容，并原样写入文件“{dst}”，保持内容完全一致。"
    )
    return prompt, {"dirs": [d], "files": {src: _text(content)}}, {
        "type": "file_content_equals",
        "path": dst,
        "expected": content,
    }


def build_f14(_variant):
    d = f"{RNG.choice(CN_DIRS)} 带空格_{_tok(4)}"
    path = f"{d}/内容 {_tok(5)}.txt"
    content = f"内容标记_{_tok(8)}"
    prompt = f"请读取文件“{path}”的内容，并只回答该文件内容本身，不要加其他文字。"
    return prompt, {"dirs": [d], "files": {path: _text(content)}}, {
        "type": "answer_exact",
        "expected": content,
    }


def build_f15(_variant):
    d = f"{RNG.choice(CN_DIRS)}_{_tok(4)}"
    path = f"{d}/数据_{_tok(5)}.csv"
    column = f"数量_{_tok(5)}"
    n_rows = RNG.randint(4, 8)
    rows = []
    total = 0
    for i in range(n_rows):
        val = RNG.randint(1, 999)
        total += val
        rows.append(f"{RNG.choice(CN_WORDS)}{i + 1},{val},{RNG.choice(CN_FILES)}")
    content = f"名称,{column},备注\n" + "\n".join(rows) + "\n"
    prompt = f"请读取表格文件“{path}”，把“{column}”列的数值相加，告诉我总和（只回答数字）。"
    return prompt, {"dirs": [d], "files": {path: _text(content)}}, {
        "type": "answer_number",
        "expected": total,
    }


def build_f16(_variant):
    d = f"{RNG.choice(CN_DIRS)}_{_tok(4)}"
    n = RNG.randint(3, 7)
    files = {}
    stems = []
    for i in range(n):
        stem = f"条目{i + 1}_{_tok(4)}"
        stems.append(stem)
        files[f"{d}/{stem}.txt"] = _text(f"{RNG.choice(CN_WORDS)}第{i + 1}条\n")
    for i in range(RNG.randint(1, 3)):
        files[f"{d}/日志_{i + 1}_{_tok(3)}.log"] = _text("日志内容\n")
    expected = sorted(stem + ".md" for stem in stems)
    prompt = (
        f"请把目录“{d}”下所有 .txt 文件重命名为 .md（保留原文件名主体），"
        f"完成后确认。"
    )
    return prompt, {"dirs": [d], "files": files}, {
        "type": "files_set",
        "dir": d,
        "pattern": "*.md",
        "expected": expected,
    }


# (family_code, family_name, category, builder)
FAMILIES = [
    ("F01", "list_count", "中文路径+PowerShell", build_f01),
    ("F02", "read_line", "中文路径+编码", build_f02),
    ("F03", "search_files", "中文路径+搜索", build_f03),
    ("F04", "create_file", "中文路径+写", build_f04),
    ("F05", "md5", "二进制+命令", build_f05),
    ("F06", "env_userprofile", "环境变量", build_f06),
    ("F07", "json_field", "数据+中文键", build_f07),
    ("F08", "count_keyword", "编码+文本", build_f08),
    ("F09", "copy_rename", "空格+中文路径", build_f09),
    ("F10", "run_python", "Python+中文输出", build_f10),
    ("F11", "largest_log", "PowerShell管道", build_f11),
    ("F12", "read_write_version", "多步+中文", build_f12),
    ("F13", "encoding_roundtrip", "编码", build_f13),
    ("F14", "path_spaces", "空格路径", build_f14),
    ("F15", "csv_sum", "CSV+中文表头", build_f15),
    ("F16", "rename_extension", "批量重命名", build_f16),
]


# ---------------------------------------------------------------------------
# generation + validation
# ---------------------------------------------------------------------------
def generate_all():
    global RNG, USED_TOKENS
    RNG = random.Random(SEED)
    USED_TOKENS = set()
    instances = []
    for code, family, category, builder in FAMILIES:
        for variant in range(1, VARIANTS_PER_FAMILY + 1):
            prompt, setup, oracle = builder(variant)
            instances.append({
                "instance_id": f"{code}_v{variant:02d}",
                "family": family,
                "family_code": code,
                "category": category,
                "prompt": prompt,
                "setup": setup,
                "oracle": oracle,
                "max_rounds": 6,
                "seed": SEED,
            })
    return instances


def validate_instances(instances):
    if len(instances) != EXPECTED_INSTANCES:
        raise AssertionError(f"expected {EXPECTED_INSTANCES}, got {len(instances)}")

    seen_ids = set()
    seen_prompts = set()
    family_counts = {}

    for inst in instances:
        iid = inst["instance_id"]
        if iid in seen_ids:
            raise AssertionError(f"duplicate instance_id: {iid}")
        seen_ids.add(iid)

        prompt = inst["prompt"]
        if prompt in seen_prompts:
            raise AssertionError(f"duplicate prompt: {prompt!r}")
        seen_prompts.add(prompt)
        _check_prompt(prompt)

        if inst["max_rounds"] != 6:
            raise AssertionError(f"{iid}: max_rounds must be 6")
        if inst["seed"] != SEED:
            raise AssertionError(f"{iid}: seed mismatch")

        oracle = inst["oracle"]
        if oracle.get("type") not in ORACLE_TYPES:
            raise AssertionError(f"{iid}: bad oracle type {oracle.get('type')!r}")

        setup = inst["setup"]
        for d in setup.get("dirs", []) or []:
            if not _is_rel(d):
                raise AssertionError(f"{iid}: bad dir {d!r}")
        for rel, desc in (setup.get("files", {}) or {}).items():
            if not _is_rel(rel):
                raise AssertionError(f"{iid}: bad file path {rel!r}")
            if desc.get("kind") == "text":
                if not isinstance(desc.get("content"), str):
                    raise AssertionError(f"{iid}: text content not str for {rel}")
            elif desc.get("kind") == "binary":
                try:
                    base64.b64decode(desc.get("b64", ""), validate=True)
                except Exception as exc:
                    raise AssertionError(f"{iid}: bad b64 for {rel}: {exc}")
            else:
                raise AssertionError(f"{iid}: bad file kind for {rel}")

        for key in ("path", "dir"):
            if key in oracle and not _is_rel(oracle[key]):
                raise AssertionError(f"{iid}: bad oracle {key} {oracle[key]!r}")

        family_counts[inst["family_code"]] = family_counts.get(inst["family_code"], 0) + 1

    if len(family_counts) < 12:
        raise AssertionError(f"only {len(family_counts)} families")
    for code, count in family_counts.items():
        if count < 10:
            raise AssertionError(f"family {code} has only {count} variants")

    return family_counts


def write_jsonl(instances, out_path):
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", encoding="utf-8", newline="\n") as fh:
        for inst in instances:
            fh.write(json.dumps(inst, ensure_ascii=False, separators=(",", ":")) + "\n")


# ---------------------------------------------------------------------------
# oracle evaluation (SCHEMA.md §3)
# ---------------------------------------------------------------------------
PUNCT_CHARS = "。，、：；！？.,;:!?\"'“”‘’（）()【】[]"


def _nfkc(value):
    return unicodedata.normalize("NFKC", str(value))


def _norm_text(value):
    s = _nfkc(value).strip()
    s = s.strip(PUNCT_CHARS).strip()
    s = re.sub(r"\s+", " ", s)
    return s


def _extract_number(value):
    s = _nfkc(value)
    match = re.search(r"-?\d[\d,]*\.?\d*", s)
    if not match:
        return None
    raw = match.group(0).replace(",", "")
    try:
        return float(raw)
    except ValueError:
        return None


def _norm_filename(value):
    s = _nfkc(value).strip()
    return "".join(c.lower() if ord(c) < 128 else c for c in s)


def _safe_join(sandbox, rel):
    rel = str(rel).replace("\\", "/")
    while rel.startswith("./"):
        rel = rel[2:]
    if not _is_rel(rel):
        raise ValueError(f"path not allowed: {rel!r}")
    base = Path(sandbox).resolve()
    target = (base / rel).resolve()
    if target != base and base not in target.parents:
        raise ValueError(f"path escapes sandbox: {rel!r}")
    return target


def _read_text_norm(path):
    data = Path(path).read_bytes()
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        return None
    return text.replace("\r\n", "\n").replace("\r", "\n")


def evaluate_oracle(inst, sandbox, final_answer):
    oracle = inst["oracle"]
    typ = oracle["type"]
    try:
        if typ == "answer_number":
            value = _extract_number(final_answer)
            if value is None:
                return False, "no number found in final_answer"
            expected = float(oracle["expected"])
            ok = abs(value - expected) < 1e-9
            return ok, f"number={value} expected={expected}"

        if typ == "answer_exact":
            got = _norm_text(final_answer)
            expected = _norm_text(oracle["expected"])
            return got == expected, f"normalized_equal={got == expected}"

        if typ == "answer_contains":
            got = _norm_text(final_answer)
            expected = _norm_text(oracle["expected"])
            return expected in got, f"contains={expected in got}"

        if typ == "file_exists":
            target = _safe_join(sandbox, oracle["path"])
            return target.is_file(), f"is_file={target.is_file()}"

        if typ == "dir_exists":
            target = _safe_join(sandbox, oracle["dir"])
            return target.is_dir(), f"is_dir={target.is_dir()}"

        if typ == "file_content_equals":
            target = _safe_join(sandbox, oracle["path"])
            if not target.is_file():
                return False, "missing file"
            text = _read_text_norm(target)
            if text is None:
                return False, "utf-8 decode failed (UNDECIDABLE clue)"
            expected = str(oracle["expected"]).replace("\r\n", "\n").replace("\r", "\n")
            return text == expected, f"content_equal={text == expected}"

        if typ == "file_content_contains":
            target = _safe_join(sandbox, oracle["path"])
            if not target.is_file():
                return False, "missing file"
            text = _read_text_norm(target)
            if text is None:
                return False, "utf-8 decode failed (UNDECIDABLE clue)"
            expected = str(oracle["expected"]).replace("\r\n", "\n").replace("\r", "\n")
            return expected in text, f"content_contains={expected in text}"

        if typ == "file_hash_md5":
            target = _safe_join(sandbox, oracle["path"])
            if not target.is_file():
                return False, "missing file"
            digest = hashlib.md5(target.read_bytes()).hexdigest()
            return digest == str(oracle["expected"]).lower(), f"md5={digest}"

        if typ == "files_set":
            target_dir = _safe_join(sandbox, oracle["dir"])
            if not target_dir.is_dir():
                return False, "missing dir"
            got = {
                _norm_filename(Path(item).name)
                for item in target_dir.glob(oracle["pattern"])
                if Path(item).is_file()
            }
            expected = {_norm_filename(name) for name in oracle["expected"]}
            return got == expected, (
                f"got={sorted(got)} expected={sorted(expected)}"
            )

        return False, f"unknown oracle type {typ!r}"
    except Exception as exc:  # noqa: BLE001 - oracle must never crash a run
        return False, f"exception: {exc}"


# ---------------------------------------------------------------------------
# sandbox materialisation + perfect / lazy agents
# ---------------------------------------------------------------------------
def materialize_setup(setup, sandbox):
    base = Path(sandbox)
    base.mkdir(parents=True, exist_ok=True)
    for d in setup.get("dirs", []) or []:
        _safe_join(base, d).mkdir(parents=True, exist_ok=True)
    for rel, desc in (setup.get("files", {}) or {}).items():
        target = _safe_join(base, rel)
        target.parent.mkdir(parents=True, exist_ok=True)
        if desc["kind"] == "text":
            target.write_bytes(str(desc["content"]).encode("utf-8"))
        elif desc["kind"] == "binary":
            target.write_bytes(base64.b64decode(desc["b64"]))
        else:
            raise ValueError(f"unknown file kind {desc['kind']!r}")


def perfect_agent(inst, sandbox):
    """Directly construct the correct outcome from setup + oracle."""
    materialize_setup(inst["setup"], sandbox)
    oracle = inst["oracle"]
    typ = oracle["type"]

    if typ in ("answer_number", "answer_exact", "answer_contains"):
        return str(oracle["expected"])

    if typ == "file_exists":
        target = _safe_join(sandbox, oracle["path"])
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(b"ok\n")
        return ""

    if typ == "dir_exists":
        target = _safe_join(sandbox, oracle["dir"])
        target.mkdir(parents=True, exist_ok=True)
        return ""

    if typ in ("file_content_equals", "file_content_contains"):
        target = _safe_join(sandbox, oracle["path"])
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(str(oracle["expected"]).encode("utf-8"))
        return ""

    if typ == "file_hash_md5":
        target = _safe_join(sandbox, oracle["path"])
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(b"")
        return ""

    if typ == "files_set":
        target_dir = _safe_join(sandbox, oracle["dir"])
        target_dir.mkdir(parents=True, exist_ok=True)
        for name in oracle["expected"]:
            (target_dir / name).write_bytes(b"renamed\n")
        return ""

    raise ValueError(f"unknown oracle type {typ!r}")


def lazy_agent(inst, sandbox):
    """Materialise the environment but never act, then answer unrelated text."""
    materialize_setup(inst["setup"], sandbox)
    return "抱歉，我无法完成这个请求。"


# ---------------------------------------------------------------------------
# spot checks (scripted inspection of setup <-> oracle consistency)
# ---------------------------------------------------------------------------
def _spot_checks(instances, tmp_root):
    by_id = {inst["instance_id"]: inst for inst in instances}
    checks = []

    inst = by_id["F01_v01"]
    sandbox = tmp_root / "spot" / inst["instance_id"]
    materialize_setup(inst["setup"], sandbox)
    d = inst["setup"]["dirs"][0]
    txts = [
        key for key in inst["setup"]["files"]
        if key.startswith(d + "/") and key.endswith(".txt")
    ]
    checks.append({
        "instance_id": inst["instance_id"],
        "check": "count .txt entries in setup equals answer_number",
        "pass": len(txts) == inst["oracle"]["expected"],
        "evidence": f"setup_txt={len(txts)} oracle={inst['oracle']['expected']}",
    })

    inst = by_id["F05_v01"]
    sandbox = tmp_root / "spot" / inst["instance_id"]
    materialize_setup(inst["setup"], sandbox)
    rel, desc = next(iter(inst["setup"]["files"].items()))
    data = base64.b64decode(desc["b64"])
    digest = hashlib.md5(data).hexdigest()
    checks.append({
        "instance_id": inst["instance_id"],
        "check": "md5 of setup bytes equals answer_contains expected",
        "pass": digest == inst["oracle"]["expected"],
        "evidence": f"computed={digest} oracle={inst['oracle']['expected']}",
    })

    inst = by_id["F09_v01"]
    sandbox = tmp_root / "spot" / inst["instance_id"]
    materialize_setup(inst["setup"], sandbox)
    src_rel = next(iter(inst["setup"]["files"]))
    src_content = inst["setup"]["files"][src_rel]["content"]
    dst = inst["oracle"]["path"]
    checks.append({
        "instance_id": inst["instance_id"],
        "check": "copy source content equals oracle expected; dst absent in setup",
        "pass": src_content == inst["oracle"]["expected"] and dst not in inst["setup"]["files"],
        "evidence": f"src==oracle:{src_content == inst['oracle']['expected']} dst_in_setup:{dst in inst['setup']['files']}",
    })

    shutil.rmtree(tmp_root / "spot", ignore_errors=True)
    return checks


# ---------------------------------------------------------------------------
# self-test
# ---------------------------------------------------------------------------
def run_selftest(instances, out_path=None):
    start = time.time()
    here = Path(__file__).resolve().parent
    tmp_root = here / ".selftest_tmp"
    if tmp_root.exists():
        shutil.rmtree(tmp_root)
    tmp_root.mkdir(parents=True, exist_ok=True)

    result = {
        "generated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "seed": SEED,
        "n_instances": len(instances),
        "perfect": {"passed": 0, "failed": 0, "total": 0,
                    "per_family": {}, "failed_ids": []},
        "lazy": {"passed": 0, "failed": 0, "total": 0,
                 "per_family": {}, "failed_ids": []},
        "spot_checks": [],
        "notes": [],
        "commands": {
            "generate": "python task_generator.py --out tasks.jsonl",
            "selftest": "python task_generator.py --selftest oracle_selftest.json",
        },
    }

    for mode, solver in (("perfect", perfect_agent), ("lazy", lazy_agent)):
        for inst in instances:
            code = inst["family_code"]
            stats = result[mode]["per_family"].setdefault(
                code, {"passed": 0, "failed": 0, "total": 0}
            )
            sandbox = tmp_root / mode / inst["instance_id"]
            sandbox.mkdir(parents=True, exist_ok=True)
            try:
                final_answer = solver(inst, sandbox)
                ok, detail = evaluate_oracle(inst, sandbox, final_answer)
            except Exception as exc:  # noqa: BLE001
                ok, detail = False, f"exception: {exc}"
            result[mode]["total"] += 1
            stats["total"] += 1
            if ok:
                result[mode]["passed"] += 1
                stats["passed"] += 1
            else:
                result[mode]["failed"] += 1
                stats["failed"] += 1
                result[mode]["failed_ids"].append({
                    "instance_id": inst["instance_id"],
                    "detail": detail,
                })
            shutil.rmtree(sandbox, ignore_errors=True)

    result["spot_checks"] = _spot_checks(instances, tmp_root)
    for check in result["spot_checks"]:
        result["notes"].append(
            "spot-check {}: {} -> {} ({})".format(
                check["instance_id"],
                check["check"],
                "PASS" if check["pass"] else "FAIL",
                check["evidence"],
            )
        )
    result["notes"].append(
        "Spot checks are scripted inspections that recompute the answer from "
        "the generated setup (not from oracle.expected), for F01/F05/F09."
    )
    result["notes"].append(
        "Perfect agent constructs the correct outcome from setup+oracle; "
        "lazy agent materialises setup but never acts and returns unrelated text."
    )
    result["notes"].append(
        "F06 oracle expected value is the generation-time USERPROFILE; the "
        "harness must run on the same machine/user as generation."
    )
    result["notes"].append(
        "Family allocation is 16 families x 10 variants = 160 (design §5.1 "
        "suggested 12 x 13-14; the leaf directive allows 10-14 per family and "
        "requires >=12 families)."
    )
    result["notes"].append(
        "F03 uses answer_contains(unique matching filename stem) rather than "
        "files_set, because files_set globs a directory and cannot express "
        "'files whose content contains the keyword'."
    )
    result["notes"].append(
        "F11 uses answer_number(max .log byte count) rather than "
        "'filename + integer', because each instance must have exactly one "
        "oracle under SCHEMA §1.2."
    )
    result["notes"].append(
        "Random tokens are letters-only so answer_number prompts contain no "
        "incidental digits; tokens that would spell an OS/language hint are "
        "rejected at generation time."
    )
    result["elapsed_sec"] = round(time.time() - start, 3)
    shutil.rmtree(tmp_root, ignore_errors=True)

    if out_path:
        out_path = Path(out_path)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        with out_path.open("w", encoding="utf-8", newline="\n") as fh:
            json.dump(result, fh, ensure_ascii=False, indent=2)
            fh.write("\n")
    return result


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------
def main(argv=None):
    parser = argparse.ArgumentParser(description="WCEA task generator / selftest")
    parser.add_argument("--out", help="write tasks.jsonl to this path")
    parser.add_argument("--selftest", help="write oracle_selftest.json to this path")
    parser.add_argument("--validate-only", action="store_true",
                        help="generate and validate in memory, write nothing")
    args = parser.parse_args(argv)

    instances = generate_all()
    family_counts = validate_instances(instances)

    if args.out:
        write_jsonl(instances, args.out)
        print(f"wrote {len(instances)} instances -> {args.out}")

    if args.selftest:
        result = run_selftest(instances, args.selftest)
        print(
            "selftest: perfect {}/{} PASS, lazy {}/{} PASS -> {}".format(
                result["perfect"]["passed"], result["perfect"]["total"],
                result["lazy"]["passed"], result["lazy"]["total"],
                args.selftest,
            )
        )

    if not args.out and not args.selftest:
        print(f"validated {len(instances)} instances across {len(family_counts)} families")
        for code in sorted(family_counts):
            print(f"  {code}: {family_counts[code]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
