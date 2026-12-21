/**
 * EurekaProjectInitDialog — W6-C（f29 追加波）工程仓初始化确认框。
 *
 * 定位：当工程根六对标物不全（未初始化；仅 `.eureka` 空壳如只有 sessions.index.db 也算缺失）
 *      且未记忆「仅使用 Agent」时弹出；只产出人类选择
 *      （初始化 / 仅使用 Agent / 关闭），执行由 hook/控制器承担。
 * 边界：纯展示 + 选择；不直接调用 IPC；不写 i18n key（沿用 f29 叶子字面量口径）。
 * 机判锚：`[data-eureka-init-dialog]` / `-approve` / `-decline` / `-remember` / `-root` / `-close`
 *        + 六对标物 `[data-eureka-init-pair="<key>"]`。
 */
import type { EurekaProjectProbePairs } from '@renderer/hooks/agents/useEurekaProjectInit'
import { EUREKA_PROJECT_PAIR_KEYS } from '@renderer/hooks/agents/useEurekaProjectInit'
import { X } from 'lucide-react'
import type { FC } from 'react'
import { useEffect, useState } from 'react'
import { createPortal } from 'react-dom'
import styled from 'styled-components'

export interface EurekaProjectInitDialogProps {
  open: boolean
  root: string | null
  pairs: EurekaProjectProbePairs | null
  approveBusy?: boolean
  error?: string | null
  onApprove: () => void
  onDecline: (options: { remember: boolean }) => void
  onClose: () => void
}

const Overlay = styled.div`
  position: fixed;
  inset: 0;
  z-index: 3000;
  display: flex;
  align-items: center;
  justify-content: center;
  background: rgba(0, 0, 0, 0.36);
  -webkit-app-region: no-drag;
`

const Panel = styled.section`
  width: min(440px, calc(100vw - 48px));
  display: flex;
  flex-direction: column;
  gap: 12px;
  padding: 20px;
  border-radius: 12px;
  border: 1px solid var(--color-border);
  background: var(--color-background);
  color: var(--color-text-1);
  box-shadow: 0 18px 48px rgba(0, 0, 0, 0.28);
  font-size: 13px;
`

const TitleRow = styled.div`
  display: flex;
  align-items: center;
  justify-content: space-between;
`

const Title = styled.strong`
  font-size: 15px;
`

const CloseButton = styled.button`
  display: inline-flex;
  align-items: center;
  justify-content: center;
  padding: 4px;
  border: none;
  border-radius: 6px;
  background: transparent;
  color: var(--color-text-2);
  cursor: pointer;

  &:hover {
    background: var(--color-background-soft);
    color: var(--color-text-1);
  }
`

const Hint = styled.p`
  margin: 0;
  color: var(--color-text-2);
  font-size: 12px;
  line-height: 1.6;
`

const RootRow = styled.div`
  display: flex;
  gap: 6px;
  padding: 8px 10px;
  border-radius: 8px;
  background: var(--color-background-soft);
  font-size: 12px;
  word-break: break-all;
`

const PairGrid = styled.div`
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 6px;
`

const PairChip = styled.span<{ $present: boolean }>`
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 4px 8px;
  border-radius: 999px;
  border: 1px solid var(--color-border);
  font-size: 12px;
  color: ${(p) => (p.$present ? 'var(--color-text-1)' : 'var(--color-text-2)')};
  opacity: ${(p) => (p.$present ? 1 : 0.72)};

  &::before {
    content: '';
    width: 7px;
    height: 7px;
    border-radius: 50%;
    background: ${(p) => (p.$present ? '#16a34a' : 'var(--color-text-3, #9ca3af)')};
  }
`

const RememberRow = styled.label`
  display: inline-flex;
  align-items: center;
  gap: 8px;
  font-size: 12px;
  color: var(--color-text-2);
  cursor: pointer;
`

const ErrorText = styled.div`
  color: var(--color-error, #e5484d);
  font-size: 12px;
  line-height: 1.5;
`

const Footer = styled.div`
  display: flex;
  justify-content: flex-end;
  gap: 8px;
  margin-top: 2px;
`

const Button = styled.button<{ $primary?: boolean }>`
  padding: 6px 14px;
  border-radius: 7px;
  border: 1px solid ${(p) => (p.$primary ? 'transparent' : 'var(--color-border)')};
  background: ${(p) => (p.$primary ? '#c2410c' : 'var(--color-background-soft)')};
  color: ${(p) => (p.$primary ? '#fff' : 'var(--color-text-1)')};
  font-size: 13px;
  cursor: pointer;
  opacity: ${(p) => (p.disabled ? 0.55 : 1)};

  &:disabled {
    cursor: not-allowed;
  }
`

const EurekaProjectInitDialog: FC<EurekaProjectInitDialogProps> = ({
  open,
  root,
  pairs,
  approveBusy = false,
  error,
  onApprove,
  onDecline,
  onClose
}) => {
  const [remember, setRemember] = useState(false)

  useEffect(() => {
    if (open) setRemember(false)
  }, [open])

  if (!open || typeof document === 'undefined') return null

  return createPortal(
    <Overlay data-eureka-init-overlay="true">
      <Panel role="dialog" aria-modal="true" aria-label="初始化 EurekaAgent 系统？" data-eureka-init-dialog="true">
        <TitleRow>
          <Title>初始化 EurekaAgent 系统？</Title>
          <CloseButton type="button" data-eureka-init-close="true" aria-label="关闭" title="关闭" onClick={onClose}>
            <X size={16} />
          </CloseButton>
        </TitleRow>

        <Hint>
          将在当前工程根创建 <code>.eureka</code> 目录并放置 rules / skills / agents；不会覆盖既有文件。缺失项如下：
        </Hint>

        <RootRow>
          <span>当前工程根：</span>
          <span data-eureka-init-root={root ?? ''}>{root ?? '（未解析）'}</span>
        </RootRow>

        <PairGrid>
          {EUREKA_PROJECT_PAIR_KEYS.map((key) => {
            const present = pairs?.[key] === true
            return (
              <PairChip
                key={key}
                $present={present}
                data-eureka-init-pair={key}
                data-present={present ? 'true' : 'false'}>
                {key}
              </PairChip>
            )
          })}
        </PairGrid>

        {error ? <ErrorText data-eureka-init-error="true">{error}</ErrorText> : null}

        <RememberRow>
          <input
            type="checkbox"
            data-eureka-init-remember="true"
            checked={remember}
            onChange={(event) => setRemember(event.target.checked)}
          />
          不再提醒（记住仅使用 Agent）
        </RememberRow>

        <Footer>
          <Button type="button" data-eureka-init-decline="true" disabled={approveBusy} onClick={() => onDecline({ remember })}>
            仅使用 Agent（否）
          </Button>
          <Button
            type="button"
            $primary
            data-eureka-init-approve="true"
            disabled={approveBusy || !root}
            onClick={onApprove}>
            初始化
          </Button>
        </Footer>
      </Panel>
    </Overlay>,
    document.body
  )
}

export default EurekaProjectInitDialog
