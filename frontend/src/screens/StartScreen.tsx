import { useState } from 'react'
import type { StarterSpeciesId } from '../api/mock'
import { PokemonSprite } from '../components/PokemonSprite'

interface StarterOption {
  id: StarterSpeciesId
  name: string
  types: string
}

const STARTER_OPTIONS: StarterOption[] = [
  { id: 'bulbasaur', name: 'Bulbasaur', types: 'Grass / Poison' },
  { id: 'charmander', name: 'Charmander', types: 'Fire' },
  { id: 'squirtle', name: 'Squirtle', types: 'Water' },
]

interface StartScreenProps {
  onStartNewRun: (trainerName: string, starterId: StarterSpeciesId) => void
  onContinueRun: () => void
}

export function StartScreen({ onStartNewRun, onContinueRun }: StartScreenProps) {
  const [isSetupOpen, setIsSetupOpen] = useState(false)
  const [trainerName, setTrainerName] = useState('Red')
  const [selectedStarter, setSelectedStarter] = useState<StarterSpeciesId>('charmander')

  const activeStarter = STARTER_OPTIONS.find((option) => option.id === selectedStarter)

  function handleConfirmStart() {
    onStartNewRun(trainerName, selectedStarter)
  }

  return (
    <main>
      <h1>PokéTower Autobattler</h1>
      <p>
        Fan-made, non-commercial autobattler built for the Software Quality and Project
        Development course.
      </p>

      <div>
        <button type="button" onClick={() => setIsSetupOpen(true)}>
          PLAY
        </button>
        <button type="button" onClick={onContinueRun}>
          CONTINUE
        </button>
        <button type="button" disabled>
          CREDITS
        </button>
      </div>

      {isSetupOpen && (
        <section aria-label="New Run Setup">
          <h2>New Run</h2>

          <label>
            Trainer Name{' '}
            <input
              type="text"
              value={trainerName}
              onChange={(event) => setTrainerName(event.target.value)}
            />
          </label>

          <fieldset>
            <legend>Choose your starter</legend>
            {STARTER_OPTIONS.map((starter) => (
              <button
                key={starter.id}
                type="button"
                aria-pressed={selectedStarter === starter.id}
                onClick={() => setSelectedStarter(starter.id)}
              >
                <PokemonSprite speciesId={starter.id} boxSize={48} decorative />
                <span>
                  {starter.name} ({starter.types})
                </span>
              </button>
            ))}
          </fieldset>

          {activeStarter && (
            <p>
              Selected: <strong>{activeStarter.name}</strong> — {activeStarter.types}
            </p>
          )}

          <div>
            <button type="button" onClick={handleConfirmStart}>
              Start Run
            </button>
            <button type="button" onClick={() => setIsSetupOpen(false)}>
              Cancel
            </button>
          </div>
        </section>
      )}
    </main>
  )
}
