import type { RunState } from './types'

// Simple mock used to display the UI screens before the FastAPI backend endpoints are ready.
export const MOCK_RUN_STATE: RunState = {
  id: 'run_8f92a1',
  trainer_name: 'Red',
  screen: 'LINEUP',
  stage: 2,
  seed: 42,
  rng_state: 'mock_rng_state',
  floor: 12,
  lives: 3,
  coins: 10,
  max_shop_tier: 3,
  active_lineup_slots: 4,
  bench_capacity: 4,
  lineup: [
    { uid: 'u_01', species_id: 'charmeleon', is_shiny: false, pending_evolution: false },
    { uid: 'u_02', species_id: 'onix', is_shiny: false, pending_evolution: false },
    null,
    null,
  ],
  bench: [
    {
      stack_id: 'stk_01',
      species_id: 'pikachu',
      is_shiny: false,
      uids: ['u_03', 'u_04'],
      pending_evolution: true,
    },
  ],
  modifiers: ['status_fire_burn', 'reroll_discount'],
  shop_offers: [
    { index: 0, species_id: 'squirtle', cost: 1, is_shiny: false, sold: false },
    { index: 1, species_id: 'geodude', cost: 1, is_shiny: false, sold: false },
    { index: 2, species_id: 'vulpix', cost: 2, is_shiny: false, sold: false },
  ],
  shop_locked: false,
  boss_plan: {
    '10': 'onix',
    '20': 'gyarados',
    '30': 'snorlax',
    '40': 'zapdos',
    '50': 'mewtwo',
  },
  next_enemy: {
    type: 'TRAINER',
    slots: ['gastly', null, 'zubat', null],
  },
  defeated_bosses: ['onix'],
  pending_boss_rewards: [],
  stats: {
    battles_won: 11,
    battles_lost: 0,
    rerolls_used: 4,
    merges_done: 2,
  },
}
