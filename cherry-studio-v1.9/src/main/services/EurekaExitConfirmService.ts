export type EurekaExitChoice = 'hide' | 'quit' | 'cancel'

export type EurekaExitTranslate = (key: string) => string

export interface EurekaExitConfirmOption {
  choice: EurekaExitChoice
  label: string
}

export interface EurekaExitConfirmOptions {
  title: string
  message: string
  buttons: string[]
  choices: EurekaExitConfirmOption[]
  defaultId: number
  cancelId: number
}

export interface EurekaExitChoiceHandlers {
  hide?: () => void | Promise<void>
  quit?: () => void | Promise<void>
}

export type ShowEurekaExitConfirm = (options: EurekaExitConfirmOptions) => Promise<number>

export const EUREKA_EXIT_CONFIRM_KEYS = {
  title: 'eureka.exit.confirm.title',
  message: 'eureka.exit.confirm.message',
  hide: 'eureka.exit.confirm.hide',
  quit: 'eureka.exit.confirm.quit',
  cancel: 'eureka.exit.confirm.cancel'
} as const

export const EUREKA_EXIT_CHOICE_ORDER: readonly EurekaExitChoice[] = ['hide', 'quit', 'cancel']

export function buildExitConfirmOptions(t: EurekaExitTranslate): EurekaExitConfirmOptions {
  const choices = EUREKA_EXIT_CHOICE_ORDER.map((choice) => ({
    choice,
    label: t(EUREKA_EXIT_CONFIRM_KEYS[choice])
  }))

  return {
    title: t(EUREKA_EXIT_CONFIRM_KEYS.title),
    message: t(EUREKA_EXIT_CONFIRM_KEYS.message),
    buttons: choices.map((option) => option.label),
    choices,
    defaultId: 0,
    cancelId: EUREKA_EXIT_CHOICE_ORDER.indexOf('cancel')
  }
}

export function closeOptions(t: EurekaExitTranslate): EurekaExitConfirmOptions {
  return buildExitConfirmOptions(t)
}

export function trayQuitOptions(t: EurekaExitTranslate): EurekaExitConfirmOptions {
  return buildExitConfirmOptions(t)
}

export function choiceFromButtonIndex(index: number): EurekaExitChoice {
  return EUREKA_EXIT_CHOICE_ORDER[index] ?? 'cancel'
}

export async function confirmEurekaExit(
  t: EurekaExitTranslate,
  show: ShowEurekaExitConfirm
): Promise<EurekaExitChoice> {
  const options = buildExitConfirmOptions(t)
  const response = await show(options)
  return choiceFromButtonIndex(response)
}

export async function applyEurekaExitChoice(
  choice: EurekaExitChoice,
  handlers: EurekaExitChoiceHandlers = {}
): Promise<void> {
  if (choice === 'hide') {
    await handlers.hide?.()
    return
  }
  if (choice === 'quit') {
    await handlers.quit?.()
  }
}
