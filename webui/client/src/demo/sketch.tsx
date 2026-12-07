/* Draw a shape (8 Dec): a pad a finger or a mouse draws on. The curve becomes a seed: the station searches every
   channel of every mushroom for it, with the same chance level as a marked stretch. The distance is z-normalised, so
   only the shape counts, not how tall or where it was drawn. */
import { useRef, useState, type PointerEvent as RPointerEvent } from 'react'
import { useWidth } from './charts'

export const SKETCH_N = 200
export const SKETCH_LENGTHS: [string, number][] = [['30 s', 30], ['1 min', 60], ['2 min', 120], ['5 min', 300]]

const H = 190

/** Points drawn on the pad (pixels) -> SKETCH_N values across the drawn width, up is up, about -1..1. Null when the
 *  stroke covers too little of the box to be a shape. */
export function toValues(pts: [number, number][], w: number, h = H): number[] | null {
  // two points are enough (a quick swipe can arrive as little more than its ends): the gaps are filled by straight lines
  if (pts.length < 2 || w <= 0) return null
  let x0 = Infinity, x1 = -Infinity
  for (const [x] of pts) { if (x < x0) x0 = x; if (x > x1) x1 = x }
  x0 = Math.max(0, x0); x1 = Math.min(w, x1)
  if (x1 - x0 < w * 0.25) return null
  const sum = new Array<number>(SKETCH_N).fill(0), cnt = new Array<number>(SKETCH_N).fill(0)
  for (const [x, y] of pts) {
    const k = Math.min(SKETCH_N - 1, Math.max(0, Math.round(((x - x0) / (x1 - x0)) * (SKETCH_N - 1))))
    sum[k] += y; cnt[k] += 1
  }
  const ys: (number | null)[] = sum.map((s, k) => (cnt[k] ? s / cnt[k] : null))
  let last = -1
  for (let k = 0; k < SKETCH_N; k++) {
    const yk = ys[k]
    if (yk === null) continue
    if (last < 0) for (let j = 0; j < k; j++) ys[j] = yk
    else for (let j = last + 1; j < k; j++) ys[j] = (ys[last] as number) + (yk - (ys[last] as number)) * (j - last) / (k - last)
    last = k
  }
  for (let j = last + 1; j < SKETCH_N; j++) ys[j] = ys[last]
  return ys.map(y => Math.round(((h / 2 - (y as number)) / (h / 2)) * 1000) / 1000)
}

/** Shapes to start from (functions of t in 0..1), each at the length that tells its story on these recordings
 *  (measured 8 Dec): a sharp drop with a slow recovery is everywhere (35 matches closer than chance, three species);
 *  a wave answers only in split gill (65); a step is oyster's (87); a quick spike is lion's mane's and split gill's
 *  (47); a slow, even dip is almost nowhere (1): these mushrooms fall fast and recover slowly. */
export const PRESETS: { key: string; label: string; seconds: number; f: (t: number) => number }[] = [
  { key: 'drop', label: 'A sharp drop', seconds: 120, f: t => (t < 0.3 ? 0 : -Math.exp(-(t - 0.3) / 0.15)) },
  { key: 'wave', label: 'A wave', seconds: 30, f: t => Math.sin(2 * Math.PI * 2 * t) },
  { key: 'step', label: 'A step down', seconds: 30, f: t => (t < 0.5 ? 0.5 : -0.5) },
  { key: 'spike', label: 'A quick spike', seconds: 60, f: t => -Math.exp(-((t - 0.5) ** 2) / 0.0008) },
  { key: 'dip', label: 'A slow, even dip', seconds: 60, f: t => -Math.exp(-((t - 0.5) ** 2) / 0.02) },
]

export function preset(key: string): number[] {
  const p = PRESETS.find(q => q.key === key) ?? PRESETS[0]
  return Array.from({ length: SKETCH_N }, (_, i) => Math.round(p.f(i / (SKETCH_N - 1)) * 1000) / 1000)
}

/** Too flat to be a shape (the server refuses it too, in words). */
export function isFlat(v: number[] | null): boolean {
  if (!v || !v.length) return true
  let lo = Infinity, hi = -Infinity
  for (const z of v) { if (z < lo) lo = z; if (z > hi) hi = z }
  return hi - lo < 0.05
}

export function SketchPad({ values, onChange }: { values: number[] | null; onChange: (v: number[] | null, hint?: string) => void }) {
  const [ref, w] = useWidth<HTMLDivElement>()
  const [stroke, setStroke] = useState<[number, number][] | null>(null)
  const pts = useRef<[number, number][]>([])
  const drawing = useRef(false)        // a ref, not the stroke state: a quick stroke ends before React re-renders
  const at = (e: RPointerEvent<SVGSVGElement>): [number, number] => {
    const r = e.currentTarget.getBoundingClientRect()
    return [e.clientX - r.left, Math.max(0, Math.min(H, e.clientY - r.top))]
  }
  const shown = stroke
    ? stroke.map(([x, y], i) => `${i ? 'L' : 'M'}${x.toFixed(1)},${y.toFixed(1)}`).join('')
    : values ? values.map((v, i) => `${i ? 'L' : 'M'}${((i / (values.length - 1)) * (w - 8) + 4).toFixed(1)},${(H / 2 - v * (H / 2 - 10)).toFixed(1)}`).join('') : ''
  return (
    <div ref={ref} className="sketch-pad" data-testid="sketch-pad">
      {w > 0 && <svg width={w} height={H} style={{ touchAction: 'none' }}
        onPointerDown={e => { (e.target as Element).setPointerCapture?.(e.pointerId); drawing.current = true; pts.current = [at(e)]; setStroke([...pts.current]) }}
        onPointerMove={e => {
          if (!drawing.current) return
          const p = at(e), q = pts.current[pts.current.length - 1]
          if (Math.abs(p[0] - q[0]) + Math.abs(p[1] - q[1]) < 1.5) return
          pts.current.push(p)
          setStroke([...pts.current])
        }}
        onPointerUp={() => {
          if (!drawing.current) return
          drawing.current = false
          const v = toValues(pts.current, w)
          setStroke(null)
          if (!v) onChange(values, 'Draw across the box, from left to right.')
          else if (isFlat(v)) onChange(values, 'Draw some ups and downs: a flat line is everywhere.')
          else onChange(v)
        }}>
        {[0.25, 0.5, 0.75].map(f => <line key={f} x1={0} x2={w} y1={H * f} y2={H * f} stroke="#eef0f3" />)}
        {[0.25, 0.5, 0.75].map(f => <line key={`v${f}`} x1={w * f} x2={w * f} y1={0} y2={H} stroke="#f3f4f6" />)}
        {shown && <path d={shown} fill="none" stroke="#0d9488" strokeWidth={3} strokeLinecap="round" strokeLinejoin="round" />}
        {!shown && <text x={w / 2} y={H / 2 + 5} textAnchor="middle" className="sketch-ph">Draw a shape here, left to right</text>}
      </svg>}
    </div>
  )
}
