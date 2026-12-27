import { useState } from 'react'
import { MOCK_RUN_STATE } from './api/mock'
import type { RunState } from './api/types'
import { BattleScreen } from './screens/BattleScreen'
import { EndRunScreen } from './screens/EndRunScreen'
import { LineupAndStoreScreen } from './screens/LineupAndStoreScreen'
import { StartScreen } from './screens/StartScreen'
import './App.css'

function App() {
  const [run, setRun] = useState<RunState | null>(null) // RunState decide what screen to display (null == StartScreen)
  const [isBattling, setIsBattling] = useState(false) // Temporary client-only state while playing back a battle replay

  function handleLoadMockRun() {
    setRun(MOCK_RUN_STATE)
    setIsBattling(false)
  }

  function handleBackToMenu() {
    setRun(null)
    setIsBattling(false)
  }

  function handleEndRun(screen: 'VICTORY' | 'GAME_OVER') {
    setIsBattling(false)
    setRun((current) => (current ? { ...current, screen } : null)) // Update the run state to the end screen
  }

  if (!run) { // No run is currently loaded, show the start screen
    return (
      <StartScreen
        onStartNewRun={handleLoadMockRun} // Mock run for testing
        onContinueRun={handleLoadMockRun} // Mock run for testing
      />
    )
  }

  if (isBattling) { // Show the battle screen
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
    <LineupAndStoreScreen // Main game screen
      run={run}
      onFight={() => setIsBattling(true)}
      onBackToMenu={handleBackToMenu}
    />
  )
}

export default App
