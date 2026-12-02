import type { Register } from 'claude-code'

export const register: Register = (on, options) => {
  // `label` is the words the engine's own row draws beside the agent's name.
  on('ui.render', { component: 'AgentRow' }, ($, e, next) => {
    const model = e.props.model?.replace(/^claude-/, '')

    return model === undefined || model === ''
      ? next(e)
      : next({ ...e, props: { ...e.props, label: `(${model}) ${e.props.label}` } })
  })
}
