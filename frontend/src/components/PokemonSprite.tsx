import { useEffect, useState } from 'react'
import type { SpriteAnimation } from '../data/spriteManifest'
import { getFrameOffset, resolveSpriteSheet } from './spriteUtils'
import type { ResolvedSpriteSheet, SpriteFacing } from './spriteUtils'

const PMD_TICK_MS = 1000 / 60

export interface PokemonSpriteProps {
  speciesId: string
  isShiny?: boolean
  animation?: SpriteAnimation
  facing?: SpriteFacing
  paused?: boolean
  boxSize?: number
  decorative?: boolean
}

interface AnimatedSpriteFrameProps {
  sheet: ResolvedSpriteSheet
  label: string
  paused: boolean
  boxSize?: number
  decorative: boolean
}

function AnimatedSpriteFrame({
  sheet,
  label,
  paused,
  boxSize,
  decorative,
}: AnimatedSpriteFrameProps) {
  const [activeFrame, setActiveFrame] = useState(0)

  const frameCount = sheet.meta.durations.length
  const currentDurationTicks = sheet.meta.durations[activeFrame] ?? 6

  useEffect(() => {
    if (paused || frameCount <= 1) {
      return
    }
    const delayMs = Math.max(1, currentDurationTicks) * PMD_TICK_MS
    const timerId = window.setTimeout(() => {
      setActiveFrame((prev) => (prev + 1) % frameCount)
    }, delayMs)

    return () => window.clearTimeout(timerId)
  }, [activeFrame, currentDurationTicks, frameCount, paused])

  const { frameWidth, frameHeight } = sheet.meta
  const offset = getFrameOffset(activeFrame, sheet.row, frameWidth, frameHeight)

  const a11yProps = decorative
    ? ({ 'aria-hidden': true } as const)
    : ({ role: 'img', 'aria-label': label } as const)

  const spriteFrame = (
    <span
      {...a11yProps}
      style={{
        display: 'inline-block',
        verticalAlign: 'middle',
        width: frameWidth,
        height: frameHeight,
        backgroundImage: `url(${sheet.url})`,
        backgroundPosition: `${offset.x}px ${offset.y}px`,
        backgroundRepeat: 'no-repeat',
        imageRendering: 'pixelated',
        flexShrink: 0,
      }}
    />
  )

  if (!boxSize) {
    return spriteFrame
  }

  return (
    <span
      style={{
        display: 'inline-flex',
        alignItems: 'center',
        justifyContent: 'center',
        verticalAlign: 'middle',
        minWidth: boxSize,
        minHeight: boxSize,
      }}
    >
      {spriteFrame}
    </span>
  )
}

export function PokemonSprite({
  speciesId,
  isShiny = false,
  animation = 'idle',
  facing = 'down',
  paused = false,
  boxSize,
  decorative = false,
}: PokemonSpriteProps) {
  const sheet = resolveSpriteSheet(speciesId, animation, isShiny, facing)
  const label = `${speciesId}${isShiny ? ' (shiny)' : ''}`

  if (!sheet) {
    const fallbackA11y = decorative
      ? ({ 'aria-hidden': true } as const)
      : ({ role: 'img', 'aria-label': label } as const)

    return (
      <span
        {...fallbackA11y}
        style={{
          display: 'inline-flex',
          alignItems: 'center',
          justifyContent: 'center',
          verticalAlign: 'middle',
          minWidth: boxSize ?? 40,
          minHeight: boxSize ?? 40,
          fontSize: '0.75rem',
        }}
      >
        {speciesId}
      </span>
    )
  }

  return (
    <AnimatedSpriteFrame
      key={`${sheet.speciesId}:${animation}:${String(paused)}`}
      sheet={sheet}
      label={label}
      paused={paused}
      boxSize={boxSize}
      decorative={decorative}
    />
  )
}
