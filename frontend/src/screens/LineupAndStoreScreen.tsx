import type { RunState } from '../api/types'
import { PokemonSprite } from '../components/PokemonSprite'

interface LineupAndStoreScreenProps {
  run: RunState
  onFight: () => void
  onBackToMenu: () => void
}

export function LineupAndStoreScreen({
  run,
  onFight,
  onBackToMenu,
}: LineupAndStoreScreenProps) {
  return (
    <main>
      <header>
        <p>
          Floor {run.floor} / 50 · Stage {run.stage}
        </p>
        <button type="button" onClick={onBackToMenu}>
          Main Menu
        </button>
      </header>

      {run.screen === 'BOSS_BENCH_OVERFLOW' && (
        <section>
          <h2>Bench Full</h2>
          <p>Free 1 bench slot to make room for the defeated boss.</p>
        </section>
      )}

      {run.screen === 'BOSS_REWARD' && (
        <section>
          <h2>Boss Reward</h2>
          <p>Choose 1 of 3 rewards to continue.</p>
        </section>
      )}

      <section>
        <h2>Lineup ({run.active_lineup_slots} active slots)</h2>
        <ul>
          {run.lineup.map((unit, index) => (
            <li key={unit ? unit.uid : `empty-${index}`}>
              {unit && (
                <PokemonSprite
                  speciesId={unit.species_id}
                  isShiny={unit.is_shiny}
                  facing="right"
                  boxSize={48}
                  decorative
                />
              )}{' '}
              Slot {index + 1}: {unit ? unit.species_id : 'Empty'}
            </li>
          ))}
        </ul>
      </section>

      <section>
        <h2>Next Enemy ({run.next_enemy.type})</h2>
        <ul>
          {run.next_enemy.slots.map((enemySpeciesId, index) => (
            <li key={enemySpeciesId ? `${enemySpeciesId}-${index}` : `enemy-empty-${index}`}>
              {enemySpeciesId && (
                <PokemonSprite
                  speciesId={enemySpeciesId}
                  facing="left"
                  boxSize={48}
                  decorative
                />
              )}{' '}
              Slot {index + 1}: {enemySpeciesId ?? 'Empty'}
            </li>
          ))}
        </ul>
      </section>

      <section>
        <h2>
          Bench ({run.bench.length} / {run.bench_capacity})
        </h2>
        <ul>
          {run.bench.map((stack) => (
            <li key={stack.stack_id}>
              <PokemonSprite
                speciesId={stack.species_id}
                isShiny={stack.is_shiny}
                facing="down"
                boxSize={48}
                decorative
              />{' '}
              {stack.species_id} x{stack.uids.length}
              {stack.pending_evolution ? ' (Ready to evolve after Boss)' : ''}
            </li>
          ))}
        </ul>
      </section>

      <section>
        <h2>
          Shop · {run.coins} Coins · {run.lives} / 3 Lives
        </h2>
        <ul>
          {run.shop_offers.map((offer) => (
            <li key={offer.index}>
              <PokemonSprite
                speciesId={offer.species_id}
                isShiny={offer.is_shiny}
                facing="down"
                boxSize={48}
                decorative
              />{' '}
              {offer.species_id} — {offer.cost} Coin{offer.cost === 1 ? '' : 's'}
            </li>
          ))}
        </ul>
      </section>

      <button type="button" onClick={onFight} disabled={run.screen !== 'LINEUP'}>
        FIGHT
      </button>
    </main>
  )
}
