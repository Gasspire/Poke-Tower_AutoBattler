#!/usr/bin/env node
/**
 * Repeatable importer for PokéTower sprites from a local PMDCollab SpriteCollab `sprite/` directory.
 *
 * Usage:
 *   node frontend/scripts/import-sprites.mjs /path/to/SpriteCollab/sprite
 */

import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const DEX_TO_SPECIES = {
  '0001': 'bulbasaur',
  '0002': 'ivysaur',
  '0003': 'venusaur',
  '0004': 'charmander',
  '0005': 'charmeleon',
  '0006': 'charizard',
  '0007': 'squirtle',
  '0008': 'wartortle',
  '0009': 'blastoise',
  '0010': 'caterpie',
  '0011': 'metapod',
  '0012': 'butterfree',
  '0015': 'beedrill',
  '0016': 'pidgey',
  '0017': 'pidgeotto',
  '0018': 'pidgeot',
  '0019': 'rattata',
  '0020': 'raticate',
  '0022': 'fearow',
  '0025': 'pikachu',
  '0026': 'raichu',
  '0027': 'sandshrew',
  '0028': 'sandslash',
  '0031': 'nidoqueen',
  '0034': 'nidoking',
  '0037': 'vulpix',
  '0038': 'ninetales',
  '0041': 'zubat',
  '0042': 'golbat',
  '0045': 'vileplume',
  '0047': 'parasect',
  '0051': 'dugtrio',
  '0053': 'persian',
  '0055': 'golduck',
  '0056': 'mankey',
  '0057': 'primeape',
  '0059': 'arcanine',
  '0062': 'poliwrath',
  '0065': 'alakazam',
  '0066': 'machop',
  '0067': 'machoke',
  '0068': 'machamp',
  '0071': 'victreebel',
  '0073': 'tentacruel',
  '0074': 'geodude',
  '0075': 'graveler',
  '0076': 'golem',
  '0077': 'ponyta',
  '0078': 'rapidash',
  '0080': 'slowbro',
  '0081': 'magnemite',
  '0082': 'magneton',
  '0086': 'seel',
  '0087': 'dewgong',
  '0089': 'muk',
  '0091': 'cloyster',
  '0092': 'gastly',
  '0093': 'haunter',
  '0094': 'gengar',
  '0095': 'onix',
  '0099': 'kingler',
  '0100': 'voltorb',
  '0101': 'electrode',
  '0102': 'exeggcute',
  '0103': 'exeggutor',
  '0105': 'marowak',
  '0106': 'hitmonlee',
  '0107': 'hitmonchan',
  '0110': 'weezing',
  '0112': 'rhydon',
  '0114': 'tangela',
  '0115': 'kangaskhan',
  '0120': 'staryu',
  '0121': 'starmie',
  '0122': 'mr-mime',
  '0123': 'scyther',
  '0124': 'jynx',
  '0125': 'electabuzz',
  '0126': 'magmar',
  '0127': 'pinsir',
  '0128': 'tauros',
  '0130': 'gyarados',
  '0131': 'lapras',
  '0134': 'vaporeon',
  '0135': 'jolteon',
  '0136': 'flareon',
  '0139': 'omastar',
  '0141': 'kabutops',
  '0142': 'aerodactyl',
  '0143': 'snorlax',
  '0144': 'articuno',
  '0145': 'zapdos',
  '0146': 'moltres',
  '0149': 'dragonite',
  '0150': 'mewtwo',
  '0151': 'mew',
}

const TARGET_ANIMS = [
  { xmlName: 'Idle', key: 'idle' },
  { xmlName: 'Attack', key: 'attack' },
  { xmlName: 'Hurt', key: 'hurt' },
  { xmlName: 'Sleep', key: 'sleep' },
]

function readPngDimensions(filePath) {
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

function parseAnimDataXml(xmlText) {
  const animBlocks = [...xmlText.matchAll(/<Anim>([\s\S]*?)<\/Anim>/g)].map((m) => m[1])
  const byName = new Map()
  for (const block of animBlocks) {
    const name = block.match(/<Name>([^<]+)<\/Name>/)?.[1]
    if (!name) continue
    const copyOf = block.match(/<CopyOf>([^<]+)<\/CopyOf>/)?.[1] ?? null
    const frameWidth = Number(block.match(/<FrameWidth>(\d+)<\/FrameWidth>/)?.[1] ?? 0)
    const frameHeight = Number(block.match(/<FrameHeight>(\d+)<\/FrameHeight>/)?.[1] ?? 0)
    const durations = [...block.matchAll(/<Duration>(\d+)<\/Duration>/g)].map((m) =>
      Number(m[1]),
    )
    byName.set(name, { name, copyOf, frameWidth, frameHeight, durations })
  }
  return byName
}

function resolveAnim(byName, xmlName) {
  let current = byName.get(xmlName)
  if (!current) {
    throw new Error(`Animation "${xmlName}" not found in AnimData.xml`)
  }
  while (current.copyOf) {
    const target = byName.get(current.copyOf)
    if (!target) {
      throw new Error(`CopyOf target "${current.copyOf}" not found in AnimData.xml`)
    }
    current = target
  }
  return current
}

function loadCreditNames(creditNamesPath) {
  const byId = new Map()
  if (!fs.existsSync(creditNamesPath)) {
    throw new Error(`Missing credit_names.txt at ${creditNamesPath}`)
  }
  const lines = fs.readFileSync(creditNamesPath, 'utf8').split(/\r?\n/).slice(1)
  for (const line of lines) {
    if (!line.trim()) continue
    const [rawName = '', rawId = '', rawContact = ''] = line.split('\t')
    const id = rawId.trim()
    if (!id) continue
    byId.set(id, {
      name: rawName.trim(),
      contact: rawContact.trim(),
    })
  }
  return byId
}

function formatArtistCredit(rawId, creditNames) {
  const entry = creditNames.get(rawId)
  const name = entry?.name || 'Anonymous'
  const rawContact = entry?.contact || ''
  const hasDistinctContact = Boolean(rawContact && !rawContact.startsWith('<@'))
  const idSuffix = name === rawId ? '' : ` [${rawId}]`
  const contactPart = hasDistinctContact ? ` (${rawContact})` : ''
  return `${name}${contactPart}${idSuffix}`
}

function formatCreditsBlock(rawCreditsText, creditNames) {
  return rawCreditsText
    .trim()
    .split(/\r?\n/)
    .map((line) => {
      const cols = line.split('\t')
      if (cols.length >= 2) {
        cols[1] = formatArtistCredit(cols[1].trim(), creditNames)
      }
      return cols.join('\t')
    })
    .join('\n')
}

function main() {
  const sourceDir = process.argv[2]
  if (!sourceDir) {
    console.error('Usage: node frontend/scripts/import-sprites.mjs <SpriteCollab/sprite>')
    process.exit(1)
  }

  const scriptDir = path.dirname(fileURLToPath(import.meta.url))
  const frontendDir = path.resolve(scriptDir, '..')
  const outSpritesDir = path.join(frontendDir, 'public', 'sprites')
  const outManifestPath = path.join(frontendDir, 'src', 'data', 'spriteManifest.ts')
  const creditNamesPath = path.resolve(sourceDir, '..', 'credit_names.txt')
  const creditNames = loadCreditNames(creditNamesPath)

  fs.mkdirSync(outSpritesDir, { recursive: true })
  fs.mkdirSync(path.dirname(outManifestPath), { recursive: true })

  const manifestEntries = []
  const creditSections = [
    '# Sprite Credits (PMDCollab SpriteCollab)',
    '# Sprites imported for educational, non-commercial use.',
    '# Source: https://sprites.pmdcollab.org/',
    '',
  ]

  for (const [dexId, speciesId] of Object.entries(DEX_TO_SPECIES)) {
    const normalDir = path.join(sourceDir, dexId)
    const shinyDir = path.join(normalDir, '0000', '0001')

    if (!fs.existsSync(normalDir) || !fs.existsSync(shinyDir)) {
      throw new Error(`Missing source folder for ${dexId} (${speciesId})`)
    }

    const normalAnims = parseAnimDataXml(
      fs.readFileSync(path.join(normalDir, 'AnimData.xml'), 'utf8'),
    )
    const shinyAnims = parseAnimDataXml(
      fs.readFileSync(path.join(shinyDir, 'AnimData.xml'), 'utf8'),
    )

    const destSpeciesDir = path.join(outSpritesDir, speciesId)
    fs.mkdirSync(destSpeciesDir, { recursive: true })

    const speciesAnimMeta = {}
    for (const { xmlName, key } of TARGET_ANIMS) {
      const resolvedNormal = resolveAnim(normalAnims, xmlName)
      const resolvedShiny = resolveAnim(shinyAnims, xmlName)

      const srcNormalPng = path.join(normalDir, `${resolvedNormal.name}-Anim.png`)
      const srcShinyPng = path.join(shinyDir, `${resolvedShiny.name}-Anim.png`)

      const destNormalPng = path.join(destSpeciesDir, `${key}.png`)
      const destShinyPng = path.join(destSpeciesDir, `${key}-shiny.png`)

      fs.copyFileSync(srcNormalPng, destNormalPng)
      fs.copyFileSync(srcShinyPng, destShinyPng)

      const { width, height } = readPngDimensions(destNormalPng)
      const shinyDims = readPngDimensions(destShinyPng)
      const rows = height / resolvedNormal.frameHeight
      const expectedWidth = resolvedNormal.frameWidth * resolvedNormal.durations.length
      if (!Number.isInteger(rows) || width !== expectedWidth) {
        throw new Error(`Dimension mismatch on ${speciesId}/${key}.png`)
      }
      if (
        shinyDims.width !== width ||
        shinyDims.height !== height ||
        resolvedShiny.durations.length !== resolvedNormal.durations.length
      ) {
        throw new Error(`Shiny dimension/frame mismatch on ${speciesId}/${key}-shiny.png`)
      }

      speciesAnimMeta[key] = {
        frameWidth: resolvedNormal.frameWidth,
        frameHeight: resolvedNormal.frameHeight,
        rows,
        durations: resolvedNormal.durations,
      }
    }

    manifestEntries.push([speciesId, speciesAnimMeta])

    const normalCredits = formatCreditsBlock(
      fs.readFileSync(path.join(normalDir, 'credits.txt'), 'utf8'),
      creditNames,
    )
    const shinyCredits = formatCreditsBlock(
      fs.readFileSync(path.join(shinyDir, 'credits.txt'), 'utf8'),
      creditNames,
    )
    creditSections.push(`[${speciesId}] (#${dexId})`)
    creditSections.push(`normal:\n${normalCredits}`)
    creditSections.push(`shiny:\n${shinyCredits}`)
    creditSections.push('')
  }

  fs.writeFileSync(
    path.join(outSpritesDir, 'CREDITS.txt'),
    `${creditSections.join('\n').trimEnd()}\n`,
    'utf8',
  )

  const lines = [
    '// Auto-generated by scripts/import-sprites.mjs — do not edit by hand.',
    '',
    "export const SPRITE_ANIMATIONS = ['idle', 'attack', 'hurt', 'sleep'] as const",
    'export type SpriteAnimation = (typeof SPRITE_ANIMATIONS)[number]',
    '',
    'export interface SpriteAnimMeta {',
    '  frameWidth: number',
    '  frameHeight: number',
    '  rows: number',
    '  durations: readonly number[]',
    '}',
    '',
    'export type SpeciesSpriteMeta = Record<SpriteAnimation, SpriteAnimMeta>',
    '',
    'export const SPRITE_MANIFEST: Record<string, SpeciesSpriteMeta> = {',
  ]

  for (const [speciesId, animMap] of manifestEntries) {
    const keyExpr = /^[a-z0-9_]+$/.test(speciesId) ? speciesId : `'${speciesId}'`
    lines.push(`  ${keyExpr}: {`)
    for (const { key } of TARGET_ANIMS) {
      const m = animMap[key]
      lines.push(
        `    ${key}: { frameWidth: ${m.frameWidth}, frameHeight: ${m.frameHeight}, rows: ${m.rows}, durations: [${m.durations.join(', ')}] },`,
      )
    }
    lines.push('  },')
  }
  lines.push('}')
  lines.push('')

  fs.writeFileSync(outManifestPath, lines.join('\n'), 'utf8')
  console.log(`Imported ${manifestEntries.length} species into ${outSpritesDir}`)
}

main()
