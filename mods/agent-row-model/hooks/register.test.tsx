import { expect, test } from 'claude-code/testing'

const ROW = (props: Record<string, unknown>) =>
  ({
    plugin: 'agent-row-model',
    component: 'AgentRow',
    requestId: 'a1',
    surface: 'terminal',
    props: { id: 'a1', name: 'explorer', label: 'Demo', rowIds: ['a1'], isHidden: false, ...props },
  }) as never

test('the row label gains the model, minus claude-', async ($, on) => {
  // The hook beneath the plugin stands for the engine: it draws the label it is handed.
  on('ui.render', ($, e) => {
    const { Text } = $.ui.resolve(e)

    return <Text>{(e.props as { label: string }).label}</Text>
  })

  const ui = await $.ui.mount(ROW({ model: 'claude-haiku-5-5' }))
  expect((await ui.find({ type: 'Text' }))?.text).toBe('(haiku-5-5) Demo')
  await ui.unmount()
})

test('a row with no model is unchanged', async ($, on) => {
  on('ui.render', ($, e) => {
    const { Text } = $.ui.resolve(e)

    return <Text>{(e.props as { label: string }).label}</Text>
  })

  const ui = await $.ui.mount(ROW({}))
  expect((await ui.find({ type: 'Text' }))?.text).toBe('Demo')
  await ui.unmount()
})
