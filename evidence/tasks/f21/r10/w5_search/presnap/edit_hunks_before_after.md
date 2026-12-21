# W5 改前快照（hunk 级）与 SHA256 清单

> 2026-10-08 · F21 R10 W5 工作区搜索修复 · 证据落点 `test_reports/f21/r10/w5_search/`
>
> **快照方式说明**：本修复的源码编辑发生在独立快照导出之前（并行工作流中即时编辑）。
> 替代证据 = ① **hunk 级 before/after 对照**（下表；before 文本由 edit 工具精确匹配保证——
> 编辑成功即证明 before 与改前盘上原文逐字一致）② **旧 dist 编译快照**
> （`presnap/dist_0203/`，02:03:57 构建，含改前行为编译证据：`agent.idePanel.searchNoRoot`
> 单 root 形态 + `allSettled` 计数 0）。回滚 = 依 hunk 对照逆向替换即可（4+1+1 处）。
>
> **并行共享面提示**：旧 dist 快照同时是 W3/W4 修复后的构建（2:03 构建时点 = W3/W4 已改、W5 未改）。

## Hunk 明细（文件 × 6）

### 1. modules/模块8_IDE协同面/src/IdeSearchBar.tsx — 头部注释（W5 新增 R10 段）

**BEFORE**（改前）:
```tsx
/**
 * IDE 面板搜索面（S4.5 T14 Batch 3 · E19 工作区内全局搜索——阅读器完整性 R5 裁决）。
 *
 * 设计书出处：E19「结果列表面板（文件分组 + 行级命中 + 点击跳转 E5 同链路）；
 * 防抖 300ms；maxHits 默认 1000 截断标注」；翻车点「rg 缺失环境 → 降级 Node
 * 遍历 + 性能警示横幅（不静默慢）」——降级引擎不在契约响应（hits/truncated）内，
 * 渲染层以耗时阈值提示（响应 >2s 显示警示，不静默慢）。
 */
```
**AFTER**（改后）: 同前缀 + 追加段
```tsx
 * F21 R10-W5（2026-10-08，多 root 联合搜索）：人类活测缺陷——多 root 会话
 * （[工作目录, sandbox]）中文件（sandbox/eureka_probe_note.md）位于非 active root 时
 * 搜 probe_note 永远未命中（旧实现只搜 activeRoot ?? roots[0] 单 root）。修复 =
 * props 升级为 roots: string[]，全量 fan-out + 合并（跨 root 文件名命中置首 =
 * R6 语义在合并面的推广；truncated 任一聚合；单 root 失败不拖垮全量）。
 */
```

### 2. IdeSearchBar.tsx — props 接口 + toRelativePath 签名

**BEFORE**:
```tsx
export interface IdeSearchBarProps {
  /** 搜索 root（面板 activeRoot）。 */
  root: string | null
  /** 搜索执行（window.api.idePanel.search）。 */
  onSearch: (root: string, pattern: string) => Promise<{ hits: IdePanelSearchHit[]; truncated: boolean }>
  /** 点击命中跳转（E5 同链路）。 */
  onJump: (ref: ChatRefJump) => void
}
```
```tsx
/** root 相对路径（目录上下文——F21 R6：裸 basename 同名命中不可辨认）。 */
function toRelativePath(path: string, root: string | null): string {
  const norm = path.replaceAll('\\', '/')
  const rn = (root ?? '').replaceAll('\\', '/').replace(/\/+$/, '')
  if (rn && norm.toLowerCase().startsWith(`${rn.toLowerCase()}/`)) {
    return norm.slice(rn.length + 1)
  }
  return norm
}
```
**AFTER**:
```tsx
export interface IdeSearchBarProps {
  /** 搜索 roots（面板全部工作区 root——多 root 联合搜索；空数组 = 无工作区禁用）。 */
  roots: string[]
  /** 搜索执行（window.api.idePanel.search——单 root 契约，组件内 fan-out）。 */
  onSearch: (root: string, pattern: string) => Promise<{ hits: IdePanelSearchHit[]; truncated: boolean }>
  /** 点击命中跳转（E5 同链路）。 */
  onJump: (ref: ChatRefJump) => void
}
```
```tsx
/** root 相对路径（目录上下文——F21 R6：裸 basename 同名命中不可辨认；多 root 取首个包含者）。 */
function toRelativePath(path: string, roots: string[]): string {
  const norm = path.replaceAll('\\', '/')
  for (const root of roots) {
    const rn = (root ?? '').replaceAll('\\', '/').replace(/\/+$/, '')
    if (rn && norm.toLowerCase().startsWith(`${rn.toLowerCase()}/`)) {
      return norm.slice(rn.length + 1)
    }
  }
  return norm
}
```

### 3. IdeSearchBar.tsx — 组件主体（搜索 effect：单 root → 全量 fan-out 合并）

**BEFORE**（关键段）:
```tsx
export function IdeSearchBar({ root, onSearch, onJump }: IdeSearchBarProps) {
  ...
  // 防抖 300ms（E19）
  useEffect(() => {
    if (timerRef.current) clearTimeout(timerRef.current)
    const trimmed = pattern.trim()
    if (!trimmed || !root) {
      setState({ hits: [], truncated: false, slow: false, searching: false, searched: false })
      return
    }
    timerRef.current = setTimeout(async () => {
      const seq = ++seqRef.current
      const startedAt = Date.now()
      setState((prev) => ({ ...prev, searching: true }))
      try {
        const result = await onSearch(root, trimmed)
        if (seq !== seqRef.current) return
        const elapsed = Date.now() - startedAt
        setState({ hits: result.hits, truncated: result.truncated, slow: elapsed > 2000, searching: false, searched: true })
      } catch {
        if (seq !== seqRef.current) return
        setState({ hits: [], truncated: false, slow: false, searching: false, searched: true })
      }
    }, 300)
    return () => {
      if (timerRef.current) clearTimeout(timerRef.current)
    }
  }, [pattern, root, onSearch])
```
**AFTER**（关键段）:
```tsx
export function IdeSearchBar({ roots, onSearch, onJump }: IdeSearchBarProps) {
  ...
  // roots 值键：deps 稳定锚（数组引用随渲染变化，join 后按值比较）
  const rootsKey = roots.join('|')

  // 防抖 300ms（E19）；F21 R10-W5：全部 roots fan-out（多 root 联合）
  useEffect(() => {
    if (timerRef.current) clearTimeout(timerRef.current)
    const trimmed = pattern.trim()
    const rootsList = rootsKey ? rootsKey.split('|') : []
    if (!trimmed || rootsList.length === 0) {
      setState({ hits: [], truncated: false, slow: false, searching: false, searched: false })
      return
    }
    timerRef.current = setTimeout(async () => {
      const seq = ++seqRef.current
      const startedAt = Date.now()
      setState((prev) => ({ ...prev, searching: true }))
      try {
        // F21 R10-W5：单 root 失败不拖垮全量（allSettled）；全失败 = 既有失败态
        const results = await Promise.allSettled(rootsList.map((root) => onSearch(root, trimmed)))
        if (seq !== seqRef.current) return
        const fulfilled = results
          .filter((r): r is PromiseFulfilledResult<{ hits: IdePanelSearchHit[]; truncated: boolean }> => r.status === 'fulfilled')
          .map((r) => r.value)
        if (fulfilled.length === 0) throw new Error('所有 root 搜索均失败')
        const merged = fulfilled.flatMap((r) => r.hits)
        // 跨 root 文件名命中置首（R6 语义推广；stable 过滤保持 root 内既有顺序）
        const hits = [...merged.filter((h) => h.text === ''), ...merged.filter((h) => h.text !== '')]
        const truncated = fulfilled.some((r) => r.truncated)
        const elapsed = Date.now() - startedAt
        setState({ hits, truncated, slow: elapsed > 2000, searching: false, searched: true })
      } catch {
        if (seq !== seqRef.current) return
        setState({ hits: [], truncated: false, slow: false, searching: false, searched: true })
      }
    }, 300)
    return () => {
      if (timerRef.current) clearTimeout(timerRef.current)
    }
  }, [pattern, rootsKey, onSearch])
```

### 4. IdeSearchBar.tsx — JSX（input 禁用/placeholder）与相对路径调用

**BEFORE**:
```tsx
          placeholder={root ? t('agent.idePanel.searchPlaceholder') : t('agent.idePanel.searchNoRoot')}
          disabled={!root}
```
**AFTER**:
```tsx
          placeholder={roots.length > 0 ? t('agent.idePanel.searchPlaceholder') : t('agent.idePanel.searchNoRoot')}
          disabled={roots.length === 0}
```

**BEFORE**:
```tsx
              const rel = toRelativePath(hit.path, root)
```
**AFTER**:
```tsx
              const rel = toRelativePath(hit.path, roots)
```

### 5. modules/模块8_IDE协同面/src/IdePanel.tsx — IdeSearchBar 调用（root → roots）

**BEFORE**:
```tsx
      <IdeSearchBar
        root={activeRoot ?? roots[0] ?? null}
        onSearch={(root, pattern) => idePanelApi().search(root, pattern, { maxHits: 200 })}
        onJump={(ref) => idePanelStore.requestJump(ref, 'search')}
      />
```
**AFTER**:
```tsx
      <IdeSearchBar
        roots={roots}
        onSearch={(root, pattern) => idePanelApi().search(root, pattern, { maxHits: 200 })}
        onJump={(ref) => idePanelStore.requestJump(ref, 'search')}
      />
```

### 6. modules/模块8_IDE协同面/src/__tests__/f21R6SearchBar.test.tsx — 既有测试接口迁移

**BEFORE**:
```tsx
    root!.render(<IdeSearchBar root={ROOT} onSearch={onSearch} onJump={() => undefined} />)
```
**AFTER**:
```tsx
    root!.render(<IdeSearchBar roots={[ROOT]} onSearch={onSearch} onJump={() => undefined} />)
```

## 新增文件（非改动）

- `modules/模块8_IDE协同面/src/__tests__/w5SearchMultiRoot.test.tsx`（新增，通道 A 多 root 判据）

## 改后 SHA256（2026-10-08 02:4x 实测）

见同目录 `SHA256.txt`（由脚本生成，含改后三文件 + 新增测试 + 旧 dist 关键件）。
