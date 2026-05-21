import { useEffect, useRef } from 'react'

interface Props {
  active?: boolean
  color?: string
  height?: number
}

export function AudioWaveform({ active = true, color = '#ff4d2d', height = 48 }: Props) {
  const canvasRef = useRef<HTMLCanvasElement>(null)
  const animRef = useRef<number>(0)
  const timeRef = useRef(0)

  useEffect(() => {
    const canvas = canvasRef.current
    if (!canvas) return
    const ctx = canvas.getContext('2d')!
    const W = canvas.width
    const H = canvas.height

    const draw = (t: number) => {
      ctx.clearRect(0, 0, W, H)

      if (!active) {
        // Flat line when inactive
        ctx.beginPath()
        ctx.moveTo(0, H / 2)
        ctx.lineTo(W, H / 2)
        ctx.strokeStyle = 'rgba(255,255,255,0.1)'
        ctx.lineWidth = 1.5
        ctx.stroke()
        return
      }

      const bars = 40
      const barW = W / bars
      const grad = ctx.createLinearGradient(0, 0, W, 0)
      grad.addColorStop(0, color + '44')
      grad.addColorStop(0.5, color)
      grad.addColorStop(1, color + '44')

      ctx.fillStyle = grad

      for (let i = 0; i < bars; i++) {
        const phase = i / bars
        // Composite sine wave simulates real audio variance
        const amp =
          Math.abs(
            Math.sin(t * 2.3 + phase * Math.PI * 4) * 0.5 +
            Math.sin(t * 3.7 + phase * Math.PI * 6) * 0.3 +
            Math.sin(t * 1.1 + phase * Math.PI * 2) * 0.2
          ) * (H / 2 - 4)

        const x = i * barW + barW * 0.15
        const bw = barW * 0.7
        const y = H / 2 - amp
        const bh = amp * 2

        ctx.beginPath()
        ctx.roundRect(x, y, bw, Math.max(2, bh), 2)
        ctx.fill()
      }
    }

    const animate = () => {
      timeRef.current += 0.016
      draw(timeRef.current)
      animRef.current = requestAnimationFrame(animate)
    }

    animate()
    return () => cancelAnimationFrame(animRef.current)
  }, [active, color])

  return (
    <canvas
      ref={canvasRef}
      width={300}
      height={height}
      style={{ width: '100%', height }}
    />
  )
}
