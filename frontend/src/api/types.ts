/**
 * Hand-written contract describing the RunState payload shared across the frontend
 * (mock data, API client, App state, and screen components).
 * Once FastAPI schemas (backend/src/poketower/api/schemas.py) are ready, these types
 * will be replaced by types.gen.ts generated from OpenAPI via openapi-typescript.
 */

export type RunScreen =
  | 'LINEUP' // Screen where the player can edit the lineup and bench, buy from the shop, and see the next opponents
  | 'BOSS_BENCH_OVERFLOW' // Screen when the player wins a boss battle and receives the Pokemon as a reward but has no space for it on the bench
  | 'BOSS_REWARD' // Screen when the player wins a boss battle and has to choose a reward
  | 'VICTORY' // Screen when the player clears all the floors
  | 'GAME_OVER' // Screen when the player loses all lives

export type TowerStage = 1 | 2 | 3 | 4 | 5 // Stage that determines the bosses and the maximum tier

export type EnemyType = 'TRAINER' | 'BOSS'

export interface LineupUnit { // unit in the player's lineup
  uid: string
  species_id: string
  is_shiny: boolean
  pending_evolution: boolean
}

export interface BenchStack { // stack of pokemon on the bench
  stack_id: string
  species_id: string
  is_shiny: boolean
  uids: string[] // list of unique identifiers of the pokemon in the stack
  pending_evolution: boolean
}

export interface ShopOffer { // offer in the shop
  index: number
  species_id: string
  cost: number
  is_shiny: boolean
  sold: boolean
}

export interface NextEnemy {
  type: EnemyType
  slots: (string | null)[]
}

export interface RunStats {
  battles_won: number
  battles_lost: number
  rerolls_used: number
  merges_done: number
}

export interface RunState { // current state of a single run
  id: string
  trainer_name: string
  screen: RunScreen
  stage: TowerStage
  seed: number
  rng_state: string
  floor: number
  lives: number
  coins: number
  max_shop_tier: number
  active_lineup_slots: number
  bench_capacity: number
  lineup: (LineupUnit | null)[]
  bench: BenchStack[]
  modifiers: string[]
  shop_offers: ShopOffer[]
  shop_locked: boolean
  boss_plan: Record<string, string>
  next_enemy: NextEnemy
  defeated_bosses: string[]
  pending_boss_rewards: string[]
  stats: RunStats
}
