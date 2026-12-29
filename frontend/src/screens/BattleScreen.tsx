import type { RunState } from '../api/types'

interface BattleScreenProps {
  run: RunState
  onFinishBattle: () => void
  onEndRun: (result: 'VICTORY' | 'GAME_OVER') => void
}

export function BattleScreen({ run, onFinishBattle, onEndRun }: BattleScreenProps) {
  return (
    <main>
      <header>
        <p>
          Floor {run.floor} / 50 · Battle ({run.next_enemy.type})
        </p>
      </header>

      <h1>Battle Replay</h1>
      <p>Deterministic replay will be rendered here from server events.</p>

      <div>
        <button type="button" onClick={onFinishBattle}>
          Return to Lineup
        </button>
        <button type="button" onClick={() => onEndRun('VICTORY')}>
          Preview Victory
        </button>
        <button type="button" onClick={() => onEndRun('GAME_OVER')}>
          Preview Game Over
        </button>
      </div>
    </main>
  )
}
