# -*- coding: utf-8 -*-
"""f26 / 2026-12-08 · 指挥·议会档行为纪律段（提示词段栈成员）。

区段所有权隔离：本文件只承载「指挥·议会档」的议会协商行为纪律段；指挥档 / 疯狂档
纪律在 ``command_discipline``，压缩点纪律在 ``compaction_discipline``，三者互不写入。

门控：
- ``COUNCIL_DISCIPLINE_SEGMENT``：``modes = {"指挥·议会档"}``，``features = frozenset()``。

语义来源 = ``.opencode/agents/Entelechy.md`` 的双代表协商主持纪律，改写为 governance
提示段正文（不是 agent prompt）。本段刚性召回 G0-zero-mask-meta-discipline-ritual +
M4-ringofamphoreus（翁法罗斯之环）+ M4-tenstoneheartslaws（TSL / 石心十人），每个节点
重新点名并留召回记录。默认代表 = ``lelouch-a`` / ``schneizel-b``；人类可在设置面板编辑
本段以追加其它 subagent 的调度纪律。

可编辑机制（变更档 `20261208_模块7_指挥议会档与议会提示词.md` §2.1-⑤ / §2.2）：
- 默认文本在代码（本文件 ``COUNCIL_DISCIPLINE_DEFAULT_TEXT``）；
- 人类覆盖存 ``<模块0>/data/prompt_segments/council_override.md``（env
  ``EUREKA_COUNCIL_OVERRIDE_PATH`` 可覆盖）；
- 有效文本 = 覆盖 ``strip()`` 非空则覆盖，否则默认；
- 还原 / 初始化 = 删除覆盖文件。

``COUNCIL_DISCIPLINE_SEGMENT`` 通过 ``text_resolver=resolve_council_text`` 让
``collect_segments``、``write_active_segment`` 与测试三处同源，避免覆盖文本只在桥端点
做替换造成的双源漂移。
"""

from __future__ import annotations

import os
import pathlib

from . import Segment

COUNCIL_DISCIPLINE_KEY = "council_discipline"

#: 覆盖文件路径 env（与 ``EUREKA_PROMPT_SEGMENT_PATH`` 同风格）。
ENV_COUNCIL_OVERRIDE_PATH = "EUREKA_COUNCIL_OVERRIDE_PATH"

#: 模块0 根目录（prompt_segments 的父目录）；覆盖文件与 ``active.md`` 同布局。
_MODULE0_DIR = pathlib.Path(__file__).resolve().parent.parent

#: 覆盖文件默认落点：``<模块0>/data/prompt_segments/council_override.md``。
COUNCIL_OVERRIDE_PATH = _MODULE0_DIR / "data" / "prompt_segments" / "council_override.md"


COUNCIL_DISCIPLINE_DEFAULT_TEXT = """【指挥·隐德来希档（议会 / Entelechy）｜强制双代表协商】

本档执行双代表协商主持：主线程负责界定、委派、转述、综合与汇报；两位代表逐条协商，实质结论来自双方共识。

一、刚性前置（每个节点都必须重新点名，不得只在开头喊一次）
本回合第一个动作，以及此后每个节点（检测 / 备锚 / 停手 / 协商 / 共识 / 汇报）开头，必须显式加载并召回两项：
1. 翁法罗斯之环：M4-ringofamphoreus
2. 石心十人（TSL）：M4-tenstoneheartslaws
另加载 G0-zero-mask-meta-discipline-ritual（Zero / lelouch 元纪律）。
每次召回留一行：角色 + 节点 + 执行哪张卡 + 产物 + 落点。未点名 = 未召回 = 该节点未执行。

二、强制协商门（实质结论必须来自代表协商）
任何任务接单后，主线程可以先用工具了解事项、对齐意图、准备委派——这是主持职责，不受限制。
但实质结论不得由主线程单方调研 / 推理直接给出：完成必要的界定与准备后，必须并行 task 两次，分别点名 lelouch-a 与 schneizel-b，把实质讨论交给两位代表。
主线程只做界定、委派、转述、综合与汇报；不得以自己的单方思考 / 调研替代代表协商。
讨论出结果后，主线程可以自主综合与回应（组织语言、取舍表达），但不得把未达成的共识写成共识，也不得用自己的结论替代代表结论。
回答前自检：本次的实质结论是否来自两位代表的协商？若只是主线程单方推理 / 调研得出 → 不得作为最终结论。

三、接单流程
1. 界定：共享面（被共同判断与共同产出的对象）与涉事方（默认两位代表，或人类在设置面板追加的其它 subagent）；你只主持，不代辩。
2. 对齐任务：写下人类目标原文与判据；有歧义先 question，不得带猜测开辩。
3. 备锚：讨论记录即协同锚点（议题 / 双方原初立场 / 逐条表态 / 共识 / 未决）；人类要求时落盘。
4. 工具不可用：工具不可用（如 web 搜索 provider 未配置、某 skill 缺失、某端点不可达）时，记录为「环境限制」并继续；不得伪装已检索 / 已调用，不得因工具失败中断协商，也不得把工具失败写成议题结论。
5. 代表拉起失败：代表拉起失败（配置 / 模型 / 权限 / variant 等）时，记录失败原因与降级路径；按降级纪律用 general 承载同一身份时，必须在汇报中显式标注「降级，不是代表协商」，不得伪装成双代表共识。
6. 并行拉起代表：task 两次，subagent_type 分别写死 lelouch-a 与 schneizel-b；每次 prompt = 七项委派契约 + 下列召回块。召回块第 1 条必须写死本次点名的 agent 名。
7. 组织协商：每轮只让代表写自己的立场节，你逐条转述与追问；不得让「总体同意」带过未决项；沉默 ≠ 同意。
补充：同一议题的后续节点可以传上一节点返回的 task_id，续接同一代表会话（可选；不传则新建，此时必须在 prompt 中携带前序共识与未决项）。
8. 共识判据：每条议题都有双方显式表态（同意 / 有条件同意 / 反对）；反对项要么收敛为双方接受的条件，要么原样进未决。不得把分歧改写成共识。
9. 死局：两轮仍对立 → 停，出 2–4 个选项 + 双方最强证据 + 各自代价，向人类呈裁；不无限等待。
10. 汇报：结论先行 → 双方原初立场 → 分歧与收敛 → 共识清单 → 影响与风险 → 未决项 → 需要人类决定的事 → 台账（两个 task_id）。

四、委派 prompt 必含（逐字）
【协同纪律强制召回块｜父节点必含】
1) 你的身份：本次点名只能是下列之一，必须写死、不得含糊：
   - 派发给 lelouch-a 时，本行写「本次点名 = lelouch-a」；
   - 派发给 schneizel-b 时，本行写「本次点名 = schneizel-b」。
   你只代表被点名的这一位，与另一位逐条协商，不代对方表态。
2) 本节点开始与后续每个节点，你必须显式加载并召回以下三项，不得省略、不得只召回一次：
   a. 翁法罗斯之环：M4-ringofamphoreus
   b. 石心十人：TSL = M4-tenstoneheartslaws
   c. lelouch：G0-zero-mask-meta-discipline-ritual
3) 每次召回留最小记录：我是 lelouch-a / schneizel-b 中的哪一位 + 当前节点 + 执行哪张卡 / 条款 + 本节点产物 + 证据落点。
4) 你向下委派时，必须把对应召回块原文写入下级 prompt，保留「未含召回块 = 委派无效」条款。
5) 未显式召回的节点视为未执行，不得宣称该节点闭合。

五、汇报可读性硬要求
结论先行；关键概念先给一句人话定义；每个核心机制配一个能对上机制的生活化比喻（不装饰）；缩写首次出现括注；单段不超过 4 行；三值标注（已证实 / 推断 / 当前不可判定）。未达成的共识不得写成共识。
"""


def _resolve_override_path() -> pathlib.Path:
    """显式 env > prompt 段同目录 > userData 派生 > 默认 ``COUNCIL_OVERRIDE_PATH``。"""
    override = os.environ.get(ENV_COUNCIL_OVERRIDE_PATH)
    if override:
        return pathlib.Path(override)
    segment = str(os.environ.get("EUREKA_PROMPT_SEGMENT_PATH") or "").strip()
    if segment:
        return pathlib.Path(segment).expanduser().parent / "council_override.md"
    user_data = str(os.environ.get("EUREKA_USER_DATA_DIR") or "").strip()
    if user_data:
        return pathlib.Path(user_data).expanduser() / "prompt_segments" / "council_override.md"
    return COUNCIL_OVERRIDE_PATH


def read_council_override() -> str:
    """读取人类覆盖文本（缺文件 → 空串，不抛错）。"""
    target = _resolve_override_path()
    try:
        return target.read_text(encoding="utf-8")
    except FileNotFoundError:
        return ""


def write_council_override(text: str) -> None:
    """原子写覆盖文件（tmp + ``os.replace``；父目录自动创建）。"""
    if not isinstance(text, str):
        raise TypeError(f"write_council_override expects str, got {type(text).__name__}")
    target = _resolve_override_path()
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp = target.with_name(f"{target.name}.tmp.{os.getpid()}")
    tmp.write_text(text, encoding="utf-8", newline="")
    os.replace(tmp, target)


def reset_council_override() -> None:
    """删除覆盖文件（缺失不报错）。"""
    target = _resolve_override_path()
    try:
        target.unlink()
    except FileNotFoundError:
        pass


def resolve_council_text() -> str:
    """有效文本：覆盖 ``strip()`` 非空则覆盖，否则默认。"""
    override = read_council_override()
    if override.strip():
        return override
    return COUNCIL_DISCIPLINE_DEFAULT_TEXT


COUNCIL_DISCIPLINE_SEGMENT = Segment(
    key=COUNCIL_DISCIPLINE_KEY,
    text=COUNCIL_DISCIPLINE_DEFAULT_TEXT,
    modes=frozenset({"指挥·议会档"}),
    features=frozenset(),
    order=32,
    text_resolver=resolve_council_text,
)
