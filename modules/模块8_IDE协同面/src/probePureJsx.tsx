import { useState } from 'react'

export function PureJsx() {
  const [v] = useState(9)
  return <div data-testid="pure">{v}</div>
}
