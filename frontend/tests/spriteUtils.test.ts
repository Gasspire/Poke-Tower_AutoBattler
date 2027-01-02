import assert from 'node:assert/strict'
import fs from 'node:fs'
import path from 'node:path'
import { describe, it } from 'node:test'
import { fileURLToPath } from 'node:url'
import {
  getDirectionRow,
  getFrameOffset,
  getSpriteUrl,
  normalizeSpeciesId,
  resolveSpriteSheet,
} from '../src/components/spriteUtils.ts'
import { SPRITE_ANIMATIONS, SPRITE_MANIFEST } from '../src/data/spriteManifest.ts'

const CURRENT_DIR = path.dirname(fileURLToPath(import.meta.url))
const PUBLIC_SPRITES_DIR = path.resolve(CURRENT_DIR, '../public/sprites')

function readPngDimensions(filePath: string): { width: number; height: number } {
  const header = Buffer.alloc(24)
  const fd = fs.openSync(filePath, 'r')
  try {
    fs.readSync(fd, header, 0, 24, 0)
  } finally {
    fs.closeSync(fd)
  }
  return {
    width: header.readUInt32BE(16),
    height: header.readUInt32BE(20),
  }
}

describe('Sprite import & manifest integrity', () => {
  it('imports all 96 PokéTower species with 8 PNG files each and CREDITS.txt', () => {
    // Arrange
    const speciesIds = Object.keys(SPRITE_MANIFEST)
    const creditsPath = path.join(PUBLIC_SPRITES_DIR, 'CREDITS.txt')

    // Act
    const creditsText = fs.readFileSync(creditsPath, 'utf8')

    // Assert
    assert.equal(speciesIds.length, 96)
    for (const speciesId of speciesIds) {
      for (const anim of SPRITE_ANIMATIONS) {
        assert.equal(
          fs.existsSync(path.join(PUBLIC_SPRITES_DIR, speciesId, `${anim}.png`)),
          true,
          `Missing ${speciesId}/${anim}.png`,
        )
        assert.equal(
          fs.existsSync(path.join(PUBLIC_SPRITES_DIR, speciesId, `${anim}-shiny.png`)),
          true,
          `Missing ${speciesId}/${anim}-shiny.png`,
        )
      }
      assert.equal(
        creditsText.includes(`[${speciesId}]`),
        true,
        `Missing [${speciesId}] section in CREDITS.txt`,
      )
    }
    assert.equal(
      creditsText.includes('SilverDeoxys563 (https://www.reddit.com/user/SilverDeoxys563)'),
      true,
      'Expected resolved artist name and contact from credit_names.txt',
    )
    assert.equal(
      /\t<@!\d+>\t/.test(creditsText),
      false,
      'Expected no raw unannotated Discord IDs in CREDITS.txt',
    )
  })

  it('resolves <CopyOf> animations such as Beedrill idle -> Walk', () => {
    // Arrange & Act
    const beedrillIdle = SPRITE_MANIFEST.beedrill?.idle

    // Assert
    assert.ok(beedrillIdle)
    assert.equal(beedrillIdle.frameWidth, 32)
    assert.equal(beedrillIdle.frameHeight, 48)
    assert.equal(beedrillIdle.rows, 8)
    assert.deepEqual(beedrillIdle.durations, [4, 4, 4, 4])
  })

  it('matches manifest frame dimensions and durations to PNG widths and heights', () => {
    // Arrange
    const entries = Object.entries(SPRITE_MANIFEST)

    // Act & Assert
    for (const [speciesId, animMap] of entries) {
      for (const anim of SPRITE_ANIMATIONS) {
        const meta = animMap[anim]
        const expectedWidth = meta.frameWidth * meta.durations.length
        const expectedHeight = meta.frameHeight * meta.rows

        for (const filename of [`${anim}.png`, `${anim}-shiny.png`]) {
          const pngPath = path.join(PUBLIC_SPRITES_DIR, speciesId, filename)
          const actual = readPngDimensions(pngPath)
          assert.equal(
            actual.width,
            expectedWidth,
            `${speciesId}/${filename} width mismatch`,
          )
          assert.equal(
            actual.height,
            expectedHeight,
            `${speciesId}/${filename} height mismatch`,
          )
        }
      }
    }
  })
})

describe('Sprite resolution & frame helpers', () => {
  it('normalizes species slugs including Mr. Mime aliases', () => {
    // Arrange & Act & Assert
    assert.equal(normalizeSpeciesId('Pikachu'), 'pikachu')
    assert.equal(normalizeSpeciesId('mr_mime'), 'mr-mime')
    assert.equal(normalizeSpeciesId('Mr. Mime'), 'mr-mime')
    assert.equal(normalizeSpeciesId('mr-mime'), 'mr-mime')
  })

  it('builds normal and shiny sprite URLs', () => {
    // Arrange & Act
    const normalUrl = getSpriteUrl('pikachu', 'idle', false)
    const shinyUrl = getSpriteUrl('pikachu', 'idle', true)

    // Assert
    assert.equal(normalUrl, '/sprites/pikachu/idle.png')
    assert.equal(shinyUrl, '/sprites/pikachu/idle-shiny.png')
  })

  it('maps facing directions to PMD rows and clamps single-row animations to row 0', () => {
    // Arrange & Act & Assert
    assert.equal(getDirectionRow('down', 8), 0)
    assert.equal(getDirectionRow('right', 8), 2)
    assert.equal(getDirectionRow('left', 8), 6)
    assert.equal(getDirectionRow('right', 1), 0)
    assert.equal(getDirectionRow('left', 1), 0)
  })

  it('calculates negative pixel background offsets for a given frame and row', () => {
    // Arrange & Act
    const origin = getFrameOffset(0, 0, 40, 56)
    const frame3East = getFrameOffset(3, 2, 40, 56)

    // Assert
    assert.deepEqual(origin, { x: 0, y: 0 })
    assert.deepEqual(frame3East, { x: -120, y: -112 })
  })

  it('resolves sprite sheet data for known species and returns null for unknown species', () => {
    // Arrange & Act
    const pikachu = resolveSpriteSheet('pikachu', 'idle', false, 'down')
    const shinyPikachu = resolveSpriteSheet('pikachu', 'idle', true, 'down')
    const mrMime = resolveSpriteSheet('mr_mime', 'sleep', true, 'left')
    const unknown = resolveSpriteSheet('unknown_mon', 'idle', false, 'down')
    const protoKey = resolveSpriteSheet('constructor', 'idle', false, 'down')

    // Assert
    assert.ok(pikachu)
    assert.equal(pikachu.url, '/sprites/pikachu/idle.png')
    assert.equal(pikachu.meta.frameWidth, 40)
    assert.equal(pikachu.meta.frameHeight, 56)
    assert.equal(pikachu.row, 0)

    assert.ok(shinyPikachu)
    assert.equal(shinyPikachu.url, '/sprites/pikachu/idle-shiny.png')

    assert.ok(mrMime)
    assert.equal(mrMime.url, '/sprites/mr-mime/sleep-shiny.png')
    assert.equal(mrMime.row, 0)

    assert.equal(unknown, null)
    assert.equal(protoKey, null)
  })
})
