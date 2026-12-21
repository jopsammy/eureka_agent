/**
 * EurekaMigrationDialog — f29 WP2（FC2）迁移编排选择面
 *
 * 定位：六对标物分项多选 + 只读源提示 + 确认/取消；本组件**只产出结构化选择**
 *       （`onConfirm(selection)`），不执行任何迁移、不读写源配置、不拉起模型/skill。
 * 边界：写面 = `AGENTS.md §4.2.1 D 组` 列名文件；契约 = `.eureka/config/migration.schema.json`
 *       （1.0.0，selection-only，`mode` 恒 `pending`）。
 * 文案：走 `settings.eureka.migration.*`；目标标签复用 `settings.eureka.probe.pair<Key>`。
 * 机判锚：`[data-eureka-migration-dialog]` / `[data-migration-pair]` /
 *       `[data-migration-confirm]` / `[data-migration-cancel]`。
 */
import type { CSSProperties, FC } from 'react'
import { useMemo, useState } from 'react'
import { useTranslation } from 'react-i18next'

export const MIGRATION_PAIR_KEYS = ['rules', 'skills', 'agents', 'specs', 'config', 'documents'] as const
export const MIGRATION_SOURCE_KEYS = ['trae', 'opencode'] as const

export type MigrationPairKey = (typeof MIGRATION_PAIR_KEYS)[number]
export type MigrationSourceKey = (typeof MIGRATION_SOURCE_KEYS)[number]

export interface MigrationSelection {
  schema_version: '1.0.0'
  mode: 'pending'
  sources: MigrationSourceKey[]
  pairs: MigrationPairKey[]
  source_policy: 'readonly'
}

export interface EurekaMigrationDialogProps {
  root?: string
  sources?: readonly MigrationSourceKey[]
  initialPairs?: readonly MigrationPairKey[]
  onConfirm: (selection: MigrationSelection) => void
  onCancel?: () => void
}

const PAIR_LABEL_KEYS: Record<MigrationPairKey, string> = {
  rules: 'pairRules',
  skills: 'pairSkills',
  agents: 'pairAgents',
  specs: 'pairSpecs',
  config: 'pairConfig',
  documents: 'pairDocuments'
}

const isPairKey = (value: unknown): value is MigrationPairKey =>
  typeof value === 'string' && (MIGRATION_PAIR_KEYS as readonly string[]).includes(value)

const isSourceKey = (value: unknown): value is MigrationSourceKey =>
  typeof value === 'string' && (MIGRATION_SOURCE_KEYS as readonly string[]).includes(value)

export const normalizePairs = (input: readonly unknown[]): MigrationPairKey[] => {
  const seen = new Set<MigrationPairKey>()
  for (const item of input) {
    if (isPairKey(item)) seen.add(item)
  }
  return MIGRATION_PAIR_KEYS.filter((key) => seen.has(key))
}

export const normalizeSources = (input: readonly unknown[] | undefined): MigrationSourceKey[] => {
  const seen = new Set<MigrationSourceKey>()
  for (const item of input ?? MIGRATION_SOURCE_KEYS) {
    if (isSourceKey(item)) seen.add(item)
  }
  return MIGRATION_SOURCE_KEYS.filter((key) => seen.has(key))
}

export const togglePair = (selected: readonly MigrationPairKey[], key: MigrationPairKey): MigrationPairKey[] => {
  const next = new Set(selected)
  if (next.has(key)) next.delete(key)
  else next.add(key)
  return MIGRATION_PAIR_KEYS.filter((pair) => next.has(pair))
}

export const isConfirmable = (selected: readonly MigrationPairKey[]): boolean => selected.length > 0

export const buildMigrationSelection = (
  selected: readonly unknown[],
  sources?: readonly unknown[]
): MigrationSelection | null => {
  const pairs = normalizePairs(selected)
  const normalizedSources = normalizeSources(sources)
  if (pairs.length === 0 || normalizedSources.length === 0) return null
  return {
    schema_version: '1.0.0',
    mode: 'pending',
    sources: normalizedSources,
    pairs,
    source_policy: 'readonly'
  }
}

const panelStyle: CSSProperties = {
  display: 'flex',
  flexDirection: 'column',
  gap: 10,
  padding: 16,
  borderRadius: 8,
  border: '0.5px solid var(--color-border)',
  background: 'var(--color-background)',
  color: 'var(--color-text-1)',
  fontSize: 13
}

const rowStyle: CSSProperties = { display: 'flex', alignItems: 'center', gap: 8 }
const hintStyle: CSSProperties = { color: 'var(--color-text-2)', fontSize: 12, lineHeight: 1.5 }
const footerStyle: CSSProperties = { display: 'flex', justifyContent: 'flex-end', gap: 8, marginTop: 4 }
const buttonStyle: CSSProperties = {
  padding: '5px 12px',
  borderRadius: 6,
  border: '0.5px solid var(--color-border)',
  background: 'var(--color-background-soft)',
  color: 'var(--color-text-1)',
  fontSize: 13,
  cursor: 'pointer'
}

const EurekaMigrationDialog: FC<EurekaMigrationDialogProps> = ({
  root,
  sources,
  initialPairs,
  onConfirm,
  onCancel
}) => {
  const { t } = useTranslation()
  const [selected, setSelected] = useState<MigrationPairKey[]>(() =>
    normalizePairs(initialPairs ?? MIGRATION_PAIR_KEYS)
  )
  const normalizedSources = useMemo(() => normalizeSources(sources), [sources])
  const confirmable = isConfirmable(selected)
  const sourcesText = normalizedSources
    .map((source) => `\`.${source}/**\``)
    .join(` ${t('settings.eureka.migration.sourcesJoin')} `)

  const handleConfirm = (): void => {
    const selection = buildMigrationSelection(selected, normalizedSources)
    if (selection) onConfirm(selection)
  }

  return (
    <section data-eureka-migration-dialog="true" style={panelStyle}>
      <strong>{t('settings.eureka.migration.title')}</strong>
      <div style={hintStyle} data-migration-readonly-hint="true">
        {t('settings.eureka.migration.readonlyHint', { sources: sourcesText })}
      </div>
      {root ? (
        <div style={hintStyle} data-migration-root={root}>
          {t('settings.eureka.migration.rootLabel', { root })}
        </div>
      ) : null}
      <div
        role="group"
        aria-label={t('settings.eureka.migration.groupLabel')}
        style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
        {MIGRATION_PAIR_KEYS.map((key) => (
          <label key={key} style={rowStyle}>
            <input
              type="checkbox"
              data-migration-pair={key}
              checked={selected.includes(key)}
              onChange={() => setSelected((current) => togglePair(current, key))}
            />
            <span>{t(`settings.eureka.probe.${PAIR_LABEL_KEYS[key]}`)}</span>
          </label>
        ))}
      </div>
      <div style={hintStyle} data-migration-selection-summary="true">
        {t('settings.eureka.migration.summary', { selected: selected.length, total: MIGRATION_PAIR_KEYS.length })}
      </div>
      <div style={footerStyle}>
        <button type="button" data-migration-cancel="true" style={buttonStyle} onClick={() => onCancel?.()}>
          {t('settings.eureka.migration.cancel')}
        </button>
        <button
          type="button"
          data-migration-confirm="true"
          style={{ ...buttonStyle, opacity: confirmable ? 1 : 0.5, cursor: confirmable ? 'pointer' : 'not-allowed' }}
          disabled={!confirmable}
          onClick={handleConfirm}>
          {t('settings.eureka.migration.confirm')}
        </button>
      </div>
    </section>
  )
}

export default EurekaMigrationDialog
