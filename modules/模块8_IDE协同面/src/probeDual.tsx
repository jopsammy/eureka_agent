import * as R from 'react'

/** F21 基建攻坚双实例探针（closeout_prep，勿合流）：暴露 src 侧 react namespace。 */
export const srcReactNS = R
export const srcInternals = (R as unknown as {
  __CLIENT_INTERNALS_DO_NOT_USE_OR_WARN_USERS_THEY_CANNOT_UPGRADE: unknown
}).__CLIENT_INTERNALS_DO_NOT_USE_OR_WARN_USERS_THEY_CANNOT_UPGRADE
export const renderState: { dispatcherAtRender: unknown; threw: unknown } = {
  dispatcherAtRender: 'NOT_RENDERED',
  threw: null
}

export function ProbeDual() {
  const internals = (R as unknown as {
    __CLIENT_INTERNALS_DO_NOT_USE_OR_WARN_USERS_THEY_CANNOT_UPGRADE: { ReactCurrentDispatcher: { current: unknown } }
  }).__CLIENT_INTERNALS_DO_NOT_USE_OR_WARN_USERS_THEY_CANNOT_UPGRADE
  renderState.dispatcherAtRender = internals?.ReactCurrentDispatcher?.current ?? 'MISSING'
  try {
    const [v] = R.useState(9)
    return <div data-testid="pure">{v}</div>
  } catch (e) {
    renderState.threw = String(e)
    throw e
  }
}
