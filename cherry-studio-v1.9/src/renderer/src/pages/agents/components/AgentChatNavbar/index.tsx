import { NavbarHeader } from '@renderer/components/app/Navbar'
import SearchPopup from '@renderer/components/Popups/SearchPopup'
import { useShortcut } from '@renderer/hooks/useShortcuts'
import type { AgentEntity } from '@renderer/types'
import { cn } from '@renderer/utils'

import AgentContent from './AgentContent'
import { AgentChatSearchContext } from './Tools'

interface Props {
  activeAgent: AgentEntity
  className?: string
  onOpenContentSearch?: () => void
}

const AgentChatNavbar = ({ activeAgent, className, onOpenContentSearch }: Props) => {
  useShortcut('search_message', () => {
    void SearchPopup.show()
  })

  return (
    <NavbarHeader className={cn('agent-navbar h-(--navbar-height)', className)}>
      <AgentChatSearchContext.Provider value={onOpenContentSearch ?? null}>
        <div className="flex h-full min-w-0 flex-1 shrink items-center overflow-auto">
          <AgentContent activeAgent={activeAgent} />
        </div>
      </AgentChatSearchContext.Provider>
    </NavbarHeader>
  )
}

export default AgentChatNavbar
