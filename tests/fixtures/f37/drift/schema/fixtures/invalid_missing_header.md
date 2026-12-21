# F37 WP1 反例：无 header 也无旧 anchor

本文档只有标题与正文，既没有 anchor-header 块也没有旧 anchor 块。

期望主码 AH-MISSING（warn 档 warn / enforce 档 block；本 fixture 不在 archive 豁免路径内）。

正文第二段：AH-MISSING 与 AH-RETIRED 的区分靠载体：无载体 = MISSING；仅旧载体 = RETIRED（且 MISSING 记入 also[]，被主码优先级抑制）。
