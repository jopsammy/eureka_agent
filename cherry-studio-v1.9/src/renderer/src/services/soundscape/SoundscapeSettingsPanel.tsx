/**
 * f35 settings panel (D2). Mounted inside GeneralSettings' "声音" group.
 *
 * Every control is user-editable and persisted through the settings slice.
 * "试听" obeys master/class/event gains (and chatbox gains) but bypasses
 * cooldown/layer gates, matching the W3-F brief §4.4.
 */
import { SettingRow, SettingRowTitle } from '@renderer/pages/settings'
import { useAppDispatch, useAppSelector } from '@renderer/store'
import { resetSoundscape, setSoundscape } from '@renderer/store/settings'
import { Button, Divider, Select, Slider, Switch } from 'antd'
import type { FC } from 'react'

import { ALL_SOUNDS, soundsOfClass } from './catalog'
import { previewSoundscape } from './index'
import { createDefaultSoundscapeSettings } from './settings'
import type { SoundClass, SoundEventId, SoundLevel, SoundscapeSettings } from './types'

const CLASS_LABEL: Record<SoundClass, string> = {
  operation: '操作音',
  notification: '提示音',
  error: '错误音'
}

const SoundscapeSettingsPanel: FC = () => {
  const dispatch = useAppDispatch()
  // Old profiles that skipped/failed migration fall back to the 100% defaults
  // in memory; the panel never crashes on a missing slice.
  const soundscape = useAppSelector((state) => state.settings.soundscape ?? createDefaultSoundscapeSettings())

  const update = (next: SoundscapeSettings): void => {
    dispatch(setSoundscape(next))
  }

  const updateClass = (cls: SoundClass, patch: Partial<SoundLevel>): void => {
    update({
      ...soundscape,
      classes: {
        ...soundscape.classes,
        [cls]: { ...soundscape.classes[cls], ...patch }
      }
    })
  }

  const updateEvent = (id: SoundEventId, patch: Partial<SoundLevel>): void => {
    update({
      ...soundscape,
      events: {
        ...soundscape.events,
        [id]: { ...soundscape.events[id], ...patch }
      }
    })
  }

  const updateChatboxEvent = (semantic: 'turn_complete' | 'error', patch: Partial<SoundLevel>): void => {
    update({
      ...soundscape,
      chatbox: {
        ...soundscape.chatbox,
        events: {
          ...soundscape.chatbox.events,
          [semantic]: { ...soundscape.chatbox.events[semantic], ...patch }
        }
      }
    })
  }

  const levelRow = (
    key: string,
    label: string,
    level: SoundLevel,
    onChange: (patch: Partial<SoundLevel>) => void,
    onPreview: () => void
  ) => (
    <SettingRow key={key}>
      <SettingRowTitle style={{ minWidth: 220 }}>{label}</SettingRowTitle>
      <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
        <Switch
          size="small"
          checked={level.enabled}
          data-testid={`soundscape-${key}-enabled`}
          onChange={(enabled) => onChange({ enabled })}
        />
        <Slider
          style={{ width: 180 }}
          min={0}
          max={100}
          value={level.gain}
          data-testid={`soundscape-${key}-volume`}
          onChange={(gain) => onChange({ gain })}
        />
        <span style={{ width: 42, textAlign: 'right', color: 'var(--color-text-2)' }}>{level.gain}%</span>
        <Button size="small" onClick={onPreview}>
          试听
        </Button>
      </div>
    </SettingRow>
  )

  return (
    <div data-testid="f35-soundscape-settings">
      {levelRow(
        'master',
        '总开关 / 总音量',
        { enabled: soundscape.enabled, gain: soundscape.masterVolume },
        (patch) =>
          update({
            ...soundscape,
            ...(patch.enabled !== undefined ? { enabled: patch.enabled } : {}),
            ...(patch.gain !== undefined ? { masterVolume: patch.gain } : {})
          }),
        () => void previewSoundscape('turn_complete', 'eureka')
      )}
      <Divider style={{ margin: '8px 0' }} />
      {(['operation', 'notification', 'error'] as SoundClass[]).map((cls) => (
        <div key={cls}>
          {levelRow(
            `class-${cls}`,
            `${CLASS_LABEL[cls]}（分类）`,
            soundscape.classes[cls],
            (patch) => updateClass(cls, patch),
            () => void previewSoundscape(soundsOfClass(cls)[0]?.id ?? 'message_send', 'eureka')
          )}
        </div>
      ))}
      <Divider style={{ margin: '8px 0' }} />
      <SettingRow>
        <SettingRowTitle style={{ minWidth: 220 }}>焦点策略</SettingRowTitle>
        <Select
          style={{ width: 260 }}
          value={soundscape.focusPolicy}
          data-testid="soundscape-focus-policy"
          onChange={(focusPolicy) =>
            update({ ...soundscape, focusPolicy: focusPolicy as SoundscapeSettings['focusPolicy'] })
          }
          options={[
            { value: 'always', label: '始终播放（默认）' },
            { value: 'unfocused-only-for-notification', label: '仅失焦时播放提示音' }
          ]}
        />
      </SettingRow>
      <Divider style={{ margin: '8px 0' }} />
      <SettingRow>
        <SettingRowTitle style={{ minWidth: 220 }}>chatbox 基础反馈（两音）</SettingRowTitle>
        <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
          <Switch
            size="small"
            checked={soundscape.chatbox.enabled}
            data-testid="soundscape-chatbox-enabled"
            onChange={(enabled) => update({ ...soundscape, chatbox: { ...soundscape.chatbox, enabled } })}
          />
          <Slider
            style={{ width: 180 }}
            min={0}
            max={100}
            value={soundscape.chatbox.masterVolume}
            data-testid="soundscape-chatbox-volume"
            onChange={(masterVolume) =>
              update({ ...soundscape, chatbox: { ...soundscape.chatbox, masterVolume } })
            }
          />
          <span style={{ width: 42, textAlign: 'right', color: 'var(--color-text-2)' }}>
            {soundscape.chatbox.masterVolume}%
          </span>
        </div>
      </SettingRow>
      {levelRow(
        'chatbox-turn-complete',
        'chatbox · 输出完成',
        soundscape.chatbox.events.turn_complete,
        (patch) => updateChatboxEvent('turn_complete', patch),
        () => void previewSoundscape('turn_complete', 'chatbox')
      )}
      {levelRow(
        'chatbox-error',
        'chatbox · 异常',
        soundscape.chatbox.events.error,
        (patch) => updateChatboxEvent('error', patch),
        () => void previewSoundscape('turn_failed', 'chatbox')
      )}
      <Divider style={{ margin: '8px 0' }} />
      {(['operation', 'notification', 'error'] as SoundClass[]).map((cls) => (
        <div key={cls}>
          {soundsOfClass(cls).map((meta) => (
            <div key={meta.id}>
              {levelRow(
                `event-${meta.id}`,
                `${meta.label}（${meta.inventoryId}）`,
                soundscape.events[meta.id],
                (patch) => updateEvent(meta.id, patch),
                () => void previewSoundscape(meta.id, 'eureka')
              )}
            </div>
          ))}
        </div>
      ))}
      <SettingRow>
        <SettingRowTitle style={{ minWidth: 220 }}>恢复默认（100% 全开）</SettingRowTitle>
        <Button data-testid="soundscape-reset" onClick={() => dispatch(resetSoundscape())}>
          恢复默认
        </Button>
      </SettingRow>
      <div style={{ color: 'var(--color-text-3)', fontSize: 12, padding: '4px 0 8px' }}>
        共 {ALL_SOUNDS.length} 个声音；eureka 音效仅在 eureka 模式生效，chatbox 两音始终可用。
      </div>
    </div>
  )
}

export default SoundscapeSettingsPanel
