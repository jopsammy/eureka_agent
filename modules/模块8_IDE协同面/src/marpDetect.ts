/**
 * Marp 幻灯片识别（纯函数，零依赖）。
 *
 * 变更档：.trae/documents/20261207_模块8_Marp预览.md（模块8-20261207-01）。
 *
 * 判定口径：
 * - 路径以 `.marp.md` 结尾（大小写不敏感）；或
 * - 文件开头 YAML front-matter 内出现 `marp: true`（允许 `"true"` / `'true'`）。
 *   **只在前导 `---` 区块内判断**，不得全文任意命中；`marp: false` / `marp: trueish` 不算。
 */

/** 路径是否 `.marp.md`（大小写不敏感）。 */
export function isMarpFilePath(path: string): boolean {
  if (!path) return false
  return path.toLowerCase().endsWith('.marp.md')
}

/**
 * 文件开头 front-matter 是否声明 `marp: true`。
 *
 * 规则：
 * - 允许 BOM 与开头空行；首条非空行必须是 `---`；
 * - 仅扫描到下一个 `---` / `...` 收尾的区块；
 * - 区块内逐行匹配 `marp: true`（值允许裸 `true` / `"true"` / `'true'`，大小写不敏感，
 *   允许行尾 `#` 注释）。
 */
export function hasMarpFrontMatter(content: string): boolean {
  if (!content) return false
  const normalized = content.charCodeAt(0) === 0xfeff ? content.slice(1) : content
  const lines = normalized.split(/\r?\n/)

  let start = 0
  while (start < lines.length && lines[start].trim() === '') start += 1
  if (start >= lines.length || lines[start].trim() !== '---') return false

  for (let i = start + 1; i < lines.length; i += 1) {
    const line = lines[i].trim()
    // 收尾分隔符：未命中 marp: true 即结束
    if (line === '---' || line === '...') return false
    if (/^marp\s*:\s*(?:true|"true"|'true')\s*(?:#.*)?$/i.test(line)) return true
  }
  return false
}

/** 组合判定：路径或内容任一命中即为 Marp 源文件。 */
export function isMarpSource(path: string, content: string): boolean {
  return isMarpFilePath(path) || hasMarpFrontMatter(content)
}
