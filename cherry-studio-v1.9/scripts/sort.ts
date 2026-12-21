// https://github.com/Gudahtt/prettier-plugin-sort-json/blob/main/src/index.ts
/**
 * Lexical sort function for strings, meant to be used as the sort
 * function for `Array.prototype.sort`.
 *
 * @param a - First element to compare.
 * @param b - Second element to compare.
 * @returns A number indicating which element should come first.
 */
export function lexicalSort(a: string, b: string): number {
  if (a > b) {
    return 1
  }
  if (a < b) {
    return -1
  }
  return 0
}

/**
 * 对对象的键按照字典序进行排序（支持嵌套对象）
 * @param obj 需要排序的对象
 * @returns 返回排序后的新对象
 */
export function sortedObjectByKeys(obj: object): object {
  const sortedKeys = Object.keys(obj).sort(lexicalSort)

  const sortedObj = {}
  for (const key of sortedKeys) {
    let value = obj[key]
    // 如果值是对象，递归排序
    if (typeof value === 'object' && value !== null && !Array.isArray(value)) {
      value = sortedObjectByKeys(value)
    }
    sortedObj[key] = value
  }

  return sortedObj
}

/**
 * 递归排序 JSON 值中的对象键（数组保持元素顺序，数组内的对象同样排序）。
 * 与 `sortedObjectByKeys` 的区别：会下钻数组元素，供 canonical serializer 使用。
 *
 * @param value 任意 JSON 值
 * @returns 排序后的新值（不修改入参）
 */
export function sortJsonKeys<T>(value: T): T {
  if (Array.isArray(value)) {
    return value.map((item) => sortJsonKeys(item)) as unknown as T
  }
  if (value !== null && typeof value === 'object') {
    const source = value as Record<string, unknown>
    const sorted: Record<string, unknown> = {}
    for (const key of Object.keys(source).sort(lexicalSort)) {
      sorted[key] = sortJsonKeys(source[key])
    }
    return sorted as T
  }
  return value
}

/** locale canonical form v1 的缩进宽度。 */
export const LOCALE_CANONICAL_INDENT = 2

/**
 * 校验 locale 值只含规范允许的叶子类型（string / safe integer / object / array）。
 * locale canonical form v1 禁止 null / boolean / float / 非安全整数。
 *
 * @param value 待校验值
 * @param path 出错时用于定位的路径
 * @throws {Error} 遇到不允许的叶子类型时抛出
 */
export function assertLocaleValue(value: unknown, path = '<root>'): void {
  if (typeof value === 'string') {
    return
  }
  if (typeof value === 'number') {
    if (Number.isSafeInteger(value)) {
      return
    }
    throw new Error(`locale canonical form 禁止 float / 非安全整数（${path}）`)
  }
  if (Array.isArray(value)) {
    value.forEach((item, index) => assertLocaleValue(item, `${path}[${index}]`))
    return
  }
  if (value !== null && typeof value === 'object') {
    for (const [key, child] of Object.entries(value as Record<string, unknown>)) {
      assertLocaleValue(child, path === '<root>' ? key : `${path}.${key}`)
    }
    return
  }
  throw new Error(`locale canonical form 不接受 ${value === null ? 'null' : typeof value} 值（${path}）`)
}

/**
 * locale canonical form v1：键按 `lexicalSort`（UTF-16 code unit）排序，
 * 2 空格缩进，LF 换行，文件末尾恰好一个 `\n`，非 ASCII 字符不转义。
 *
 * @param value 已解析的 locale JSON
 * @returns canonical 字节串
 * @throws {Error} 值不符合 locale canonical form 时抛出
 */
export function canonicalizeLocale(value: unknown): string {
  assertLocaleValue(value)
  return JSON.stringify(sortJsonKeys(value), null, LOCALE_CANONICAL_INDENT) + '\n'
}

/**
 * 扫描原始 JSON 文本中的重复键。
 * `JSON.parse` 会静默合并重复键，故必须在解析前对原文做结构扫描。
 *
 * @param raw 原始 JSON 文本
 * @returns 重复键的点路径列表（无重复则为空数组）
 */
export function findDuplicateKeys(raw: string): string[] {
  const duplicates: string[] = []
  interface Context {
    isObject: boolean
    keys: Set<string>
    path: string
    valuePath: string
  }
  const stack: Context[] = []
  let expectKey = false
  let i = 0

  while (i < raw.length) {
    const ch = raw[i]

    if (ch === '{') {
      const parent = stack[stack.length - 1]
      const basePath = parent ? parent.valuePath : ''
      stack.push({ isObject: true, keys: new Set(), path: basePath, valuePath: basePath })
      expectKey = true
      i += 1
      continue
    }

    if (ch === '[') {
      const parent = stack[stack.length - 1]
      const basePath = parent ? parent.valuePath : ''
      stack.push({ isObject: false, keys: new Set(), path: basePath, valuePath: basePath })
      expectKey = false
      i += 1
      continue
    }

    if (ch === '}' || ch === ']') {
      stack.pop()
      i += 1
      continue
    }

    if (ch === ',') {
      const top = stack[stack.length - 1]
      if (top && top.isObject) {
        expectKey = true
      }
      i += 1
      continue
    }

    if (ch === ':') {
      expectKey = false
      i += 1
      continue
    }

    if (ch === '"') {
      let j = i + 1
      let content = ''
      while (j < raw.length) {
        const current = raw[j]
        if (current === '\\') {
          content += raw[j + 1] ?? ''
          j += 2
          continue
        }
        if (current === '"') {
          break
        }
        content += current
        j += 1
      }
      const top = stack[stack.length - 1]
      if (top && top.isObject && expectKey) {
        const fullPath = top.path ? `${top.path}.${content}` : content
        if (top.keys.has(content)) {
          if (!duplicates.includes(fullPath)) {
            duplicates.push(fullPath)
          }
        } else {
          top.keys.add(content)
        }
        top.valuePath = fullPath
        expectKey = false
      }
      i = j + 1
      continue
    }

    i += 1
  }

  return duplicates
}
