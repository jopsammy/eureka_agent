import { HStack } from '@renderer/components/Layout'
import NavbarIcon from '@renderer/components/NavbarIcon'
import { Tooltip } from 'antd'
import { Search } from 'lucide-react'
import { createContext, useContext } from 'react'
import { useTranslation } from 'react-i18next'

import SettingsButton from './SettingsButton'

export const AgentChatSearchContext = createContext<(() => void) | null>(null)

const Tools = () => {
  const { t } = useTranslation()
  const onOpenContentSearch = useContext(AgentChatSearchContext)

  return (
    <HStack alignItems="center" gap={8}>
      <SettingsButton />
      {onOpenContentSearch && (
        <Tooltip title={t('chat.assistant.search.placeholder')}>
          <NavbarIcon onClick={onOpenContentSearch}>
            <Search size={18} />
          </NavbarIcon>
        </Tooltip>
      )}
    </HStack>
  )
}

export default Tools
