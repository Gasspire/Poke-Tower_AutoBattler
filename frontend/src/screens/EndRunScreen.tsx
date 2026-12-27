import type { RunState } from '../api/types'

interface EndRunScreenProps {
  run: RunState
  onBackToMenu: () => void
}

export function EndRunScreen({ run, onBackToMenu }: EndRunScreenProps) {
  const isVictory = run.screen === 'VICTORY'

  return (
    <main>
      <h1>{isVictory ? 'TOWER CLEARED!' : 'GAME OVER'}</h1>
      <p>Trainer: {run.trainer_name}</p>
      <p>Floor Reached: {run.floor} / 50</p>

      <section>
        <h2>Run Summary</h2>
        <ul>
          <li>Battles Won: {run.stats.battles_won}</li>
          <li>Battles Lost: {run.stats.battles_lost}</li>
          <li>Rerolls Used: {run.stats.rerolls_used}</li>
          <li>Merges Done: {run.stats.merges_done}</li>
          <li>Bosses Defeated: {run.defeated_bosses.length}</li>
        </ul>
      </section>

      <button type="button" onClick={onBackToMenu}>
        Back to Main Menu
      </button>
    </main>
  )
}
