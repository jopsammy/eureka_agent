# -*- coding: utf-8 -*-
"""f26 WP3 · 自压缩压缩点纪律段（提示词段栈成员）。

区段所有权隔离：本文件只承载「压缩点纪律」段；指挥模式行为纪律段在
``command_discipline`` 中，两者不得互写（topology §4.4 段栈区段隔离）。

档位门控（双条件，缺一不命中）：

- ``modes = {"指挥档", "狂奔档"}`` —— 贤者档（契约键 ``常规档``）不暴露自压缩工具（I5）；
- ``features`` 必须含 ``"compaction"`` —— 只有该轮确实暴露了 compact 能力时才注入本段。

⚠️ 档位不得用 ``features`` 表达（features 是「能力是否暴露」，`modes` 才是档位）；
若把档位写进 features，贤者档一旦带上 compaction 特性就会错误命中本段。
"""

from . import Segment

COMPACTION_DISCIPLINE_KEY = "compaction_discipline"

COMPACTION_DISCIPLINE_TEXT = """【自压缩压缩点纪律】

自压缩是治理授权下的显式工具：指挥档与狂奔档暴露自压缩工具，贤者档不暴露，不得自行调用。
允许压缩的时机只有下列关键节点，且必须在该节点的工作真正收口之后：
1. 关键节点达成——一个波次/批次的目标已被交付物与证据确认；
2. 批准冻结后——契约、方案或设计已获人类批准并完成冻结留痕；
3. 批收口后——该批的交付物、证据与未闭合项均已登记入锚点。
除上述三类关键节点外，不得主动压缩上下文；不得在未收口时压缩——未收口的进行中判断、
待裁决项与未落盘证据一旦被压缩即不可恢复。
压缩前先自检：待裁决项已显式登记、证据已落盘、接续入口已写明；任一不成立即视为提前压缩。
"""

COMPACTION_DISCIPLINE_SEGMENT = Segment(
    key=COMPACTION_DISCIPLINE_KEY,
    text=COMPACTION_DISCIPLINE_TEXT,
    modes=frozenset({"指挥档", "狂奔档"}),
    features=frozenset({"compaction"}),
    order=20,
)
