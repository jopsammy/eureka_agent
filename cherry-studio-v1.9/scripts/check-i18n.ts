import * as fs from 'fs'
import * as path from 'path'

import { canonicalizeLocale, findDuplicateKeys } from './sort'

const DEFAULT_TRANSLATIONS_DIR = path.join(__dirname, '../src/renderer/src/i18n/locales')
const DEFAULT_BASE_LOCALE = 'zh-cn'

type I18NValue = string | { [key: string]: I18NValue }
export type I18N = { [key: string]: I18NValue }

export interface CheckI18NOptions {
  translationsDir?: string
  baseLocale?: string
  fix?: boolean
}

export interface CheckI18NResult {
  ok: boolean
  fixed: string[]
  errors: string[]
}

/**
 * 递归检查并同步目标对象与模板对象的键值结构
 * 1. 如果目标对象缺少模板对象中的键，抛出错误
 * 2. 如果目标对象存在模板对象中不存在的键，抛出错误
 * 3. 对于嵌套对象，递归执行同步操作
 *
 * @param target 需要检查的目标翻译对象
 * @param template 作为基准的模板对象（通常是中文翻译文件）
 * @throws {Error} 当发现键值结构不匹配时抛出错误
 */
export function checkRecursively(target: I18N, template: I18N): void {
  for (const key in template) {
    if (!(key in target)) {
      throw new Error(`缺少属性 ${key}`)
    }
    if (key.includes('.')) {
      throw new Error(`应该使用严格嵌套结构 ${key}`)
    }
    if (typeof template[key] === 'object' && template[key] !== null) {
      if (typeof target[key] !== 'object' || target[key] === null) {
        throw new Error(`属性 ${key} 不是对象`)
      }
      checkRecursively(target[key], template[key])
    }
  }

  for (const targetKey in target) {
    if (!(targetKey in template)) {
      throw new Error(`多余属性 ${targetKey}`)
    }
  }
}

/**
 * 校验 locale 目录：解析 -> 重复键 -> canonical 形式 -> 与 base 结构等价。
 * `fix=true` 时对非 canonical 文件写回 canonical 字节；CI 默认只检查不写回。
 *
 * @param options 目录 / base locale / 是否写回
 * @returns 检查结果（含已规范化文件与错误列表）
 */
export function checkTranslations(options: CheckI18NOptions = {}): CheckI18NResult {
  const translationsDir = options.translationsDir ?? DEFAULT_TRANSLATIONS_DIR
  const baseLocale = options.baseLocale ?? process.env.BASE_LOCALE ?? DEFAULT_BASE_LOCALE
  const fix = options.fix ?? false
  const fixed: string[] = []
  const errors: string[] = []
  const loaded: Record<string, I18N> = {}

  const baseFileName = `${baseLocale}.json`
  const baseFilePath = path.join(translationsDir, baseFileName)
  if (!fs.existsSync(baseFilePath)) {
    return { ok: false, fixed, errors: [`主模板文件 ${baseFileName} 不存在，请检查路径或文件名`] }
  }

  const files = fs
    .readdirSync(translationsDir)
    .filter((file) => file.endsWith('.json'))
    .sort()

  for (const file of files) {
    const filePath = path.join(translationsDir, file)
    let raw: string
    let parsed: I18N
    try {
      raw = fs.readFileSync(filePath, 'utf-8')
      parsed = JSON.parse(raw)
    } catch (error) {
      errors.push(`解析 ${file} 出错。${(error as Error).message}`)
      continue
    }

    const duplicateKeys = findDuplicateKeys(raw)
    if (duplicateKeys.length > 0) {
      errors.push(`${file} 存在以下重复键：\n${duplicateKeys.join('\n')}`)
      continue
    }

    loaded[file] = parsed

    let canonical: string
    try {
      canonical = canonicalizeLocale(parsed)
    } catch (error) {
      errors.push(`${file} 不符合 locale canonical form：${(error as Error).message}`)
      continue
    }

    if (raw === canonical) {
      continue
    }

    if (!fix) {
      errors.push(`${file} 未符合 canonical 形式（键序 / 缩进 / 换行 / 末尾换行），运行 --fix 可规范化。`)
      continue
    }

    fs.writeFileSync(filePath, canonical, 'utf-8')
    fixed.push(file)
  }

  const base = loaded[baseFileName]
  if (!base) {
    if (errors.length === 0) {
      errors.push(`主模板文件 ${baseFileName} 未能加载，无法执行结构检查。`)
    }
    return { ok: false, fixed, errors }
  }

  for (const [file, target] of Object.entries(loaded)) {
    if (file === baseFileName) {
      continue
    }
    try {
      checkRecursively(target, base)
    } catch (error) {
      errors.push(`在检查 ${path.join(translationsDir, file)} 时出错：${(error as Error).message}`)
    }
  }

  return { ok: errors.length === 0, fixed, errors }
}

/**
 * CLI 入口。`--fix` / `--write` 写回 canonical 字节；`--dir` / `--base` 覆盖目录与模板。
 *
 * @param argv 命令行参数（默认取 process.argv.slice(2)）
 * @throws {Error} 检查未通过时抛出（令进程以非零码退出）
 */
export function main(argv: string[] = process.argv.slice(2)): void {
  const fix = argv.includes('--fix') || argv.includes('--write')
  const options: CheckI18NOptions = { fix }

  const dirIndex = argv.findIndex((arg) => arg === '--dir' || arg === '-d')
  if (dirIndex >= 0 && argv[dirIndex + 1]) {
    options.translationsDir = path.resolve(argv[dirIndex + 1])
  }
  const baseIndex = argv.findIndex((arg) => arg === '--base' || arg === '-b')
  if (baseIndex >= 0 && argv[baseIndex + 1]) {
    options.baseLocale = argv[baseIndex + 1]
  }

  const result = checkTranslations(options)

  for (const file of result.fixed) {
    console.log(`已规范化 ${file}`)
  }

  if (!result.ok) {
    for (const error of result.errors) {
      console.error(error)
    }
    throw new Error(
      '检查未通过。运行 `pnpm i18n:check --fix` 可规范化键序/格式；结构差异请运行 `pnpm i18n:sync`。'
    )
  }

  console.log('i18n 检查已通过')
}

const isDirectRun =
  !process.env.VITEST && typeof require !== 'undefined' && typeof module !== 'undefined' && require.main === module

if (isDirectRun) {
  main()
}
