/**
 * IDE 面板终端实例标签条（F21 B1 · 多终端「标签页」——B1 形态：会话分组 + 调用级 tab）。
 *
 * 变更文档：.trae/documents/20261006_模块8_多终端标签页与invocation契约.md。
 * 人类终裁（2026-10-06）：「B1 会话分组+调用级 tab ✓；否决分屏；每个终端有最大化按钮，
 * 覆盖整个 IDE，类似编辑器全屏」。
 *
 * F21 R10 W3（2026-10-08，五轮不通过 #2 修复——变更档 20261008_模块8_终端聚合会话隔离与收纳.md）：
 * 人类反馈「一大堆小标签内都不知道谁跟谁」「其他会话终端应隔离展示」。本组件升级为
 * **归属分区**呈现：
 * - 有 scope：`本会话（含子会话链）` 分区（根在前 + 子链 BFS 序，默认展开）+
 *   `其他会话` 分区（活跃度降序，组默认折叠）——组头含 会话名/agent + 归属色标 + 计数；
 * - 无 scope（旧宿主/测试/未落库）：平铺降级（B1 行为逐字节等价——首见序、全展开）；
 * - 组头可点击折叠/展开（折叠态入 store 记忆；折叠 = tab 行不渲染 = 大规模收纳）；
 * - 每终端最大化钮 / 关闭钮语义不变（复用 R1-A terminalMaximized / B1 关桶语义）。
 * 纯呈现组件（零 store 访问——scope/折叠覆盖/回调上抛由 IdePanel 接线；C 项 memo 纪律）。
 */
import { Maximize2, Minimize2 } from 'lucide-react'
import { useMemo } from 'react'
import { useTranslation } from 'react-i18next'
import styled from 'styled-components'

import {
  organizeTerminalBuckets,
  type IdeTerminalBucket,
  type IdeTerminalGroupView,
  type IdeTerminalScope
} from './idePanelStore'

export interface IdeTerminalTabsProps {
  /** 实例桶序（seq 序——store.terminalBuckets）。 */
  buckets: IdeTerminalBucket[]
  /** 选定桶键（派生解析后——resolveActiveTerminalKey）。 */
  activeKey: string | null
  /** 终端区最大化态（R1-A 语义——active 桶的钮转为还原）。 */
  terminalMaximized: boolean
  /** F21 R10 W3：会话归属 scope（null/缺省 = 无归属信息 → 平铺降级）。 */
  scope?: IdeTerminalScope | null
  /** F21 R10 W3：组折叠显式覆盖（session_id → collapsed；缺省 = 组默认）。 */
  collapsedOverrides?: Record<string, boolean>
  /** F21 R10 W3：组折叠切换（persist 到 store；session_id + 目标折叠态）。 */
  onToggleGroup?: (sessionId: string, collapsed: boolean) => void
  onSelect: (key: string) => void
  onClose: (key: string) => void
  onMaximize: (key: string) => void
  onRestore: () => void
}

const TAB_TITLE_MAX = 24

/** tab 标题 = 命令截断（导出供测试与复用）。 */
export function truncateTerminalCommand(command: string): string {
  return command.length > TAB_TITLE_MAX ? `${command.slice(0, TAB_TITLE_MAX)}…` : command
}

export function IdeTerminalTabs({
  buckets,
  activeKey,
  terminalMaximized,
  scope,
  collapsedOverrides,
  onToggleGroup,
  onSelect,
  onClose,
  onMaximize,
  onRestore
}: IdeTerminalTabsProps) {
  const { t } = useTranslation()
  const organized = useMemo(() => organizeTerminalBuckets(buckets, scope ?? null), [buckets, scope])

  const renderGroup = (group: IdeTerminalGroupView) => {
    const collapsed = collapsedOverrides?.[group.session_id] ?? group.defaultCollapsed
    const kindLabel =
      group.kind === 'self'
        ? t('agent.idePanel.terminalKindSelf', '本会话')
        : group.kind === 'child'
          ? t('agent.idePanel.terminalKindChild', '子会话')
          : group.kind === 'other'
            ? t('agent.idePanel.terminalKindOther', '其他会话')
            : ''
    return (
      <TabGroup
        key={group.session_id}
        data-testid="ide-panel-terminal-group"
        data-session-id={group.session_id}
        data-kind={group.kind}
        data-collapsed={collapsed ? 'true' : 'false'}
        data-color={group.color}
        data-count={group.buckets.length}>
        <GroupHeader
          type="button"
          data-testid="ide-panel-terminal-group-header"
          title={group.session_id}
          onClick={() => onToggleGroup?.(group.session_id, !collapsed)}>
          <GroupFoldArrow $collapsed={collapsed}>▾</GroupFoldArrow>
          <ColorDot $color={group.color} />
          {kindLabel ? <KindTag>{kindLabel}</KindTag> : null}
          <GroupLabel>{group.label}</GroupLabel>
          <GroupSid>{group.session_id.slice(0, 10)}</GroupSid>
          <GroupCount>{group.buckets.length}</GroupCount>
        </GroupHeader>
        {!collapsed && (
          <TabRow>
            {group.buckets.map((bucket) => {
              const isActive = bucket.key === activeKey
              const isMaximized = terminalMaximized && isActive
              const isUnlabeled = bucket.invocation_id === null
              const status = bucket.finished ? (bucket.exitCode === 0 ? 'done' : 'failed') : 'running'
              return (
                <TabItem
                  key={bucket.key}
                  data-testid="ide-panel-terminal-tab"
                  data-key={bucket.key}
                  data-active={isActive ? 'true' : 'false'}
                  data-finished={bucket.finished ? 'true' : 'false'}
                  data-exit={bucket.exitCode === null ? '' : String(bucket.exitCode)}
                  data-unlabeled={isUnlabeled ? 'true' : 'false'}
                  $active={isActive}>
                  <TabSelect
                    data-testid="ide-panel-terminal-tab-select"
                    onClick={() => onSelect(bucket.key)}
                    title={isUnlabeled ? t('agent.idePanel.terminalUnlabeled') : bucket.command}>
                    <StatusDot $status={status}>
                      {status === 'running' ? '●' : status === 'done' ? '✓' : '✗'}
                    </StatusDot>
                    <TabLabel>
                      {isUnlabeled ? t('agent.idePanel.terminalUnlabeled') : truncateTerminalCommand(bucket.command)}
                    </TabLabel>
                    <TabSeq>#{bucket.seq}</TabSeq>
                  </TabSelect>
                  <TabIconButton
                    data-testid="ide-panel-terminal-tab-maximize"
                    data-maximized={isMaximized ? 'true' : 'false'}
                    onClick={() => (isMaximized ? onRestore() : onMaximize(bucket.key))}
                    title={isMaximized ? '还原终端' : '最大化此终端'}
                    aria-label={isMaximized ? '还原终端' : '最大化此终端'}>
                    {isMaximized ? <Minimize2 size={11} /> : <Maximize2 size={11} />}
                  </TabIconButton>
                  <TabIconButton
                    data-testid="ide-panel-terminal-tab-close"
                    onClick={() => onClose(bucket.key)}
                    title="关闭此终端"
                    aria-label="关闭此终端">
                    ×
                  </TabIconButton>
                </TabItem>
              )
            })}
          </TabRow>
        )}
      </TabGroup>
    )
  }

  return (
    <TabsBox data-testid="ide-panel-terminal-tabs" data-count={buckets.length} data-active-key={activeKey ?? ''}>
      {buckets.length === 0 ? (
        <TabsEmpty data-testid="ide-panel-terminal-tabs-empty">{t('agent.idePanel.terminalEmpty')}</TabsEmpty>
      ) : (
        <>
          {/* F21 M4-B2：人类终端组恒置顶（有/无 scope 两形态——organize 单点收口） */}
          {organized.human && renderGroup(organized.human)}
          {organized.hasScope ? (
            <>
              {organized.self.length > 0 && (
                <Section data-testid="ide-panel-terminal-section" data-kind="self" data-count={organized.self.length}>
                  <SectionLabel>{t('agent.idePanel.terminalSectionSelf', '本会话（含子会话）')}</SectionLabel>
                  {organized.self.map(renderGroup)}
                </Section>
              )}
              {organized.others.length > 0 && (
                <Section data-testid="ide-panel-terminal-section" data-kind="others" data-count={organized.others.length}>
                  <SectionLabel>
                    {t('agent.idePanel.terminalSectionOthers', '其他会话')} · {organized.others.length}
                  </SectionLabel>
                  {organized.others.map(renderGroup)}
                </Section>
              )}
            </>
          ) : (
            organized.flat.map(renderGroup)
          )}
        </>
      )}
    </TabsBox>
  )
}

const TabsBox = styled.div`
  display: flex;
  flex-direction: column;
  gap: 2px;
  padding: 2px 6px 2px;
  flex-shrink: 0;
  min-height: 0;
  max-height: 110px;
  overflow-y: auto;
`

const TabsEmpty = styled.div`
  font-size: 10px;
  color: var(--color-text-3, var(--color-text-2));
  padding: 2px 0 4px;
`

const Section = styled.div`
  display: flex;
  flex-direction: column;
  gap: 1px;
  min-width: 0;
`

const SectionLabel = styled.span`
  font-size: 9px;
  color: var(--color-text-3, var(--color-text-2));
  padding-top: 1px;
`

const TabGroup = styled.div`
  display: flex;
  flex-direction: column;
  gap: 1px;
  min-width: 0;
`

const GroupHeader = styled.button`
  display: flex;
  align-items: center;
  gap: 4px;
  border: none;
  background: transparent;
  padding: 0;
  cursor: pointer;
  min-width: 0;
  max-width: 100%;
  text-align: left;
`

const GroupFoldArrow = styled.span<{ $collapsed: boolean }>`
  flex-shrink: 0;
  font-size: 9px;
  color: var(--color-text-3, var(--color-text-2));
  transform: rotate(${(props) => (props.$collapsed ? '-90deg' : '0deg')});
  transition: transform 120ms ease;
`

const ColorDot = styled.span<{ $color: string }>`
  flex-shrink: 0;
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: ${(props) => props.$color};
`

const KindTag = styled.span`
  flex-shrink: 0;
  font-size: 9px;
  padding: 0 3px;
  border-radius: 3px;
  color: var(--color-text-2);
  background: var(--color-list-item-hover, rgba(0, 0, 0, 0.05));
`

const GroupLabel = styled.span`
  flex-shrink: 1;
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-size: 9px;
  color: var(--color-text-3, var(--color-text-2));
  max-width: 140px;
`

const GroupSid = styled.span`
  flex-shrink: 0;
  font-size: 9px;
  color: var(--color-text-3, var(--color-text-2));
  opacity: 0.7;
`

const GroupCount = styled.span`
  flex-shrink: 0;
  font-size: 9px;
  padding: 0 3px;
  border-radius: 6px;
  color: var(--color-text-3, var(--color-text-2));
  background: var(--color-list-item-hover, rgba(0, 0, 0, 0.04));
`

/**
 * R11 #9（2026-10-10 人类裁决默认口径）：单行横滚——TabRow nowrap + overflow-x:auto
 * （多 tab 不换行撑高标签区，横向滚动收纳）；tab flex-shrink:0（不压缩变形）。
 * 组折叠既有语义不动（折叠 = tab 行不渲染 = 大规模收纳，与单行横滚叠加生效）。
 * 滚动条细显（scrollbar-width: thin，仓库 styled 习惯——InputbarTools 等先例）。
 */
const TabRow = styled.div`
  display: flex;
  align-items: center;
  gap: 3px;
  flex-wrap: nowrap;
  overflow-x: auto;
  scrollbar-width: thin;
  min-width: 0;
  padding-left: 11px;
`

const TabItem = styled.div<{ $active: boolean }>`
  display: inline-flex;
  align-items: center;
  border: 1px solid var(--color-border);
  border-radius: 4px;
  padding: 0 2px 0 4px;
  min-width: 0;
  flex-shrink: 0;

  ${(props) =>
    props.$active &&
    `border-color: var(--color-primary, #1677ff);
     background: var(--color-list-item-hover, rgba(0, 0, 0, 0.04));`}
`

const TabSelect = styled.button`
  display: inline-flex;
  align-items: center;
  gap: 3px;
  border: none;
  background: transparent;
  color: var(--color-text-1);
  font-size: 10px;
  padding: 2px 0;
  cursor: pointer;
  min-width: 0;
  max-width: 170px;
`

const TabLabel = styled.span`
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  min-width: 0;
`

const TabSeq = styled.span`
  flex-shrink: 0;
  font-size: 9px;
  color: var(--color-text-3, var(--color-text-2));
`

const StatusDot = styled.span<{ $status: 'running' | 'done' | 'failed' }>`
  flex-shrink: 0;
  font-size: 9px;
  color: ${(props) => (props.$status === 'running' ? '#faad14' : props.$status === 'done' ? '#52c41a' : '#ff4d4f')};
`

const TabIconButton = styled.button`
  flex-shrink: 0;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 16px;
  height: 16px;
  border: none;
  background: transparent;
  color: var(--color-text-2);
  font-size: 11px;
  line-height: 1;
  cursor: pointer;
  border-radius: 3px;

  &:hover {
    color: var(--color-primary, #1677ff);
    background: var(--color-list-item-hover, rgba(0, 0, 0, 0.06));
  }
`
