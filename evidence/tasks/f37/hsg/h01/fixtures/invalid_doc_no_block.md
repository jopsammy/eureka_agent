# invalid_doc_no_block（0 个 anchor 块 → DOC-UNIQUE）

- 期望判定：`DOC-UNIQUE` @ `/blocks`
- 说明：文档级唯一块规则：承载锚点的文档**恰好一个** fenced `anchor` 块；0 个同样拒绝（不能把“无块”当作“无声明、默认通过”）。

本文件故意不含任何 anchor 块。
