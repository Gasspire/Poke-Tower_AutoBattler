import { SPRITE_MANIFEST } from '../data/spriteManifest.ts'
import type { SpriteAnimMeta, SpriteAnimation } from '../data/spriteManifest.ts'

export type SpriteFacing = 'down' | 'right' | 'left'

export interface ResolvedSpriteSheet {
  speciesId: string
  url: string
  meta: SpriteAnimMeta
  row: number
}

const DIRECTION_ROW_MAP: Record<SpriteFacing, number> = {
  down: 0,
  right: 2,
  left: 6,
}

export function normalizeSpeciesId(rawSpeciesId: string): string {
  return rawSpeciesId
    .trim()
    .toLowerCase()
    .replace(/[. _]+/g, '-')
}

export function getSpriteUrl(
  normalizedSpeciesId: string,
  animation: SpriteAnimation,
  isShiny: boolean,
): string {
  const suffix = isShiny ? '-shiny' : ''
  return `/sprites/${normalizedSpeciesId}/${animation}${suffix}.png`
}
// Helper functions to get the frame offset for a given frame and row
export function getDirectionRow(facing: SpriteFacing, rows: number): number {
  const desiredRow = DIRECTION_ROW_MAP[facing]
  return desiredRow < rows ? desiredRow : 0
}

export function getFrameOffset(
  frameIndex: number,
  row: number,
  frameWidth: number,
  frameHeight: number,
): { x: number; y: number } {
  const x = frameIndex === 0 ? 0 : -frameIndex * frameWidth
  const y = row === 0 ? 0 : -row * frameHeight
  return { x, y }
}

export function resolveSpriteSheet(
  speciesId: string,
  animation: SpriteAnimation,
  isShiny: boolean,
  facing: SpriteFacing,
): ResolvedSpriteSheet | null {
  const normalized = normalizeSpeciesId(speciesId)
  if (!Object.hasOwn(SPRITE_MANIFEST, normalized)) {
    return null
  }
  const speciesEntry = SPRITE_MANIFEST[normalized]
  const meta = speciesEntry[animation]
  return {
    speciesId: normalized,
    url: getSpriteUrl(normalized, animation, isShiny),
    meta,
    row: getDirectionRow(facing, meta.rows),
  }
}
