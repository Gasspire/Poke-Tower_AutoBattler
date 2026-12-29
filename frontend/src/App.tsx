import { useState } from 'react'
import { createMockNewRun, MOCK_RUN_STATE } from './api/mock'
import type { StarterSpeciesId } from './api/mock'
import type { RunState } from './api/types'
import { BattleScreen } from './screens/BattleScreen'
import { EndRunScreen } from './screens/EndRunScreen'
import { LineupAndStoreScreen } from './screens/LineupAndStoreScreen'
import { StartScreen } from './screens/StartScreen'
import './App.css'

function App() {
  const [run, setRun] = useState<RunState | null>(null) // RunState decide what screen to display (null == StartScreen)
  const [isBattling, setIsBattling] = useState(false) // Temporary client-only state while playing back a battle replay

  function handleStartNewRun(trainerName: string, starterId: StarterSpeciesId) {
    setRun(createMockNewRun(trainerName, starterId))
    setIsBattling(false)
  }

  function handleContinueRun() {
    setRun(MOCK_RUN_STATE)
    setIsBattling(false)
  }

  function handleBackToMenu() {
    setRun(null)
    setIsBattling(false)
  }

  function handleEndRun(screen: 'VICTORY' | 'GAME_OVER') {
    setIsBattling(false)
    setRun((current) => (current ? { ...current, screen } : null))
  }

  if (!run) {
    return (
      <StartScreen
        onStartNewRun={handleStartNewRun}
        onContinueRun={handleContinueRun}
      />
    )
  }

  if (isBattling) {
    return (
      <BattleScreen
        run={run}
        onFinishBattle={() => setIsBattling(false)}
        onEndRun={handleEndRun}
      />
    )
  }

  if (run.screen === 'VICTORY' || run.screen === 'GAME_OVER') {
    return <EndRunScreen run={run} onBackToMenu={handleBackToMenu} />
  }

  return (
    <LineupAndStoreScreen
      run={run}
      onFight={() => setIsBattling(true)}
      onBackToMenu={handleBackToMenu}
    />
  )
}

export default App
