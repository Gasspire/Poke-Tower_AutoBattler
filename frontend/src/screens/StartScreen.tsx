interface StartScreenProps {
  onStartNewRun: () => void
  onContinueRun: () => void
}

export function StartScreen({ onStartNewRun, onContinueRun }: StartScreenProps) {
  return (
    <main>
      <h1>PokéTower Autobattler</h1>
      <p>
        Fan-made, non-commercial autobattler built for the Software Quality and Project
        Development course.
      </p>

      <div>
        <button type="button" onClick={onStartNewRun}>
          PLAY
        </button>
        <button type="button" onClick={onContinueRun}>
          CONTINUE
        </button>
        <button type="button" disabled>
          CREDITS
        </button>
      </div>
    </main>
  )
}
