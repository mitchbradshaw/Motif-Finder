/* Inside a train (7 Dec): its drops in order, by kind when there are two kinds of drop; what follows what, against a
   shuffled order; the gap to the next drop; and the train as sound, thin drops ticking high and wide ones low.
   Lion's mane CH14's train is thin and wide drops that take turns (the 23 Nov finding, rhythm.py). */
import { useEffect, useRef, useState } from 'react'
import { Spark, useWidth } from '../charts'
import type { LibEv, Library, Rhythm, Train } from '../api'
import { audioContext, play } from '../sound'
import { api, fmtDur, fmtNum, useDemo } from '../store'

const KIND_COL = ['#a78bfa', '#5b21b6']        // thin: light, wide: dark

export function rhythmVerdict(r: Rhythm): string {
  const c = r.changes ?? 0, e = r.changes_expected ?? 0, p = r.p ?? 1
  const pw = p < 0.001 ? 'p < 0.001' : `p = ${p.toFixed(3)}`
  if (r.pattern === 'alternate')
    return `Thin and wide drops take turns: from one drop to the next the kind changes ${c} times, where a shuffled order changes about ${Math.round(e)} (${pw}).`
  if (r.pattern === 'runs')
    return `Drops of one kind come in runs: the kind changes only ${c} times, where a shuffled order changes about ${Math.round(e)} (${pw}).`
  return `No pattern in their order: the kind changes ${c} times, about as often as a shuffled order would (${Math.round(e)}, ${pw}).`
}

export function TrainDetail({ t, L }: { t: Train; L: Library }) {
  const { slice } = useDemo()
  const s = slice(t.slice)
  const byId = new Map(L.events.map(e => [e.id, e]))
  const mem = t.members.map(id => byId.get(id)).filter((e): e is LibEv => !!e)
  const r = t.rhythm ?? null
  const [frac, setFrac] = useState<number | null>(null)
  const [starting, setStarting] = useState(false)
  const stopRef = useRef<(() => void) | null>(null)
  useEffect(() => () => stopRef.current?.(), [])
  const listen = () => {
    if (stopRef.current) { stopRef.current(); return }
    const ctx = audioContext()            // inside the tap (iPad Safari)
    if (!ctx) return
    const p = t.start, q = Math.max(t.end, t.start + 2)
    let dmax = 1e-9
    for (const e of mem) dmax = Math.max(dmax, Math.abs(e.depth_mv ?? 0))
    const events = mem.map((e, i) => ({ at: (e.bottom - p) / (q - p), depth: Math.abs(e.depth_mv ?? 0) / dmax,
      pitch: r?.kinds ? (r.kinds[i] === 0 ? 1500 : r.kinds[i] === 1 ? 480 : 900) : 900 }))
    const secs = Math.max(6, Math.min(30, mem.length * 0.2))
    setStarting(true)
    api.signal(s.id, p, q, 400).then(env => {
      const mid = env.lo.map((v, i) => (v + env.hi[i]) / 2)
      let lo = Infinity, hi = -Infinity
      for (const v of mid) { if (v < lo) lo = v; if (v > hi) hi = v }
      setStarting(false)
      stopRef.current = play(ctx, mid.map(v => (v - lo) / ((hi - lo) || 1)), events, secs,
        f => setFrac(f), () => { stopRef.current = null; setFrac(null) })
    }, () => { setStarting(false); void ctx.close() })
  }
  // how far through the train the sound is, in drops
  const played = frac === null ? null : mem.filter(e => (e.bottom - t.start) / Math.max(1, t.end - t.start) <= frac).length
  return (
    <div className="train-detail" data-testid={`train-detail-${t.id}`}>
      <div className="train-head">
        <b>{s.label}: {t.n} drops, one every {fmtDur(t.median_interval_s ?? 0)}</b>
        {t.cv != null && <span className="muted small">gaps vary by {Math.round(t.cv * 100)}% (CV {fmtNum(t.cv, 2)})</span>}
        <span className="grow" />
        <button className={`btn small listen-btn${frac !== null ? ' on' : ''}`} onClick={listen} data-testid="train-listen">
          {starting ? 'Starting…' : frac !== null ? 'Stop' : r?.two_kinds ? 'Listen: thin ticks, wide tocks' : 'Listen to it'}</button>
      </div>
      {r?.two_kinds && r.kinds && <>
        <div className="kinds">
          {[0, 1].map(k => {
            const ex = byId.get(r.kind_examples?.[k] ?? '')
            return <div key={k} className="kind-card" style={{ borderColor: KIND_COL[k] }}>
              <div className="kind-name" style={{ color: KIND_COL[k] }}>{r.kind_n?.[k]} {r.kind_names?.[k]} drops</div>
              {ex && <Spark snip={ex.snip} width={170} height={52} color={KIND_COL[k]} />}
              <div className="muted small">about {fmtDur(r.kind_width_s?.[k] ?? 0)} wide · {fmtNum(r.kind_depth_mv?.[k] ?? null)} mV deep</div>
            </div>
          })}
          <p className="kind-verdict" data-testid="rhythm-verdict">{rhythmVerdict(r)}</p>
        </div>
        <div className="sub-h">In order, one bar a drop (height: depth)</div>
        <Sequence kinds={r.kinds} depths={mem.map(e => Math.abs(e.depth_mv ?? 0))} played={played} />
        <div className="sub-h">What follows what, against a shuffled order</div>
        <FollowTable r={r} />
      </>}
      {!r?.two_kinds && t.n >= 20 && <p className="hint">One kind of drop: their widths do not split into two groups.</p>}
      <div className="sub-h">Gap to the next drop</div>
      <Gaps intervals={r?.intervals_s ?? []} kinds={r?.two_kinds ? r.kinds : null} />
    </div>
  )
}

function Sequence({ kinds, depths, played }: { kinds: number[]; depths: number[]; played: number | null }) {
  const [ref, w] = useWidth<HTMLDivElement>()
  const H = 54
  const dmax = Math.max(1e-9, ...depths)
  const bw = w / Math.max(1, kinds.length)
  return <div ref={ref} className="seq">{w > 0 && <svg width={w} height={H}>
    {kinds.map((k, i) => {
      const h = 6 + (H - 8) * (depths[i] / dmax)
      return <rect key={i} x={i * bw + bw * 0.12} y={H - h} width={Math.max(1, bw * 0.76)} height={h} rx={1}
        fill={k < 0 ? '#d1d5db' : KIND_COL[k]} opacity={played === null || i < played ? 1 : 0.25} />
    })}
  </svg>}</div>
}

function FollowTable({ r }: { r: Rhythm }) {
  const names = r.kind_names ?? ['thin', 'wide']
  const cell = (a: string, b: string) => {
    const c = r.transitions?.[`${a}->${b}`]
    if (!c) return <td key={b}>–</td>
    const tone = c.ratio == null ? '' : c.ratio >= 1.2 ? 'more' : c.ratio <= 0.8 ? 'less' : ''
    return <td key={b} className={`follow ${tone}`}><b>{c.obs}</b> <span className="muted">vs {fmtNum(c.exp, 0)} shuffled</span>
      {c.ratio != null && <span className="ratio"> · {c.ratio.toFixed(2)}×</span>}</td>
  }
  return <table className="cmp follow-table" data-testid="follow-table">
    <thead><tr><th></th>{names.map(n => <th key={n}>then a {n} drop</th>)}</tr></thead>
    <tbody>{names.map(a => <tr key={a}><td>after a {a} drop</td>{names.map(b => cell(a, b))}</tr>)}</tbody>
  </table>
}

function Gaps({ intervals, kinds }: { intervals: number[]; kinds: number[] | null }) {
  const [ref, w] = useWidth<HTMLDivElement>()
  const H = 120, padL = 62, padB = 18, padT = 6
  if (!intervals.length) return <div className="empty-chart" style={{ height: 60 }}>too few drops</div>
  const mins = intervals.map(v => v / 60)
  const sorted = [...mins].sort((x, y) => x - y)
  const top = sorted[Math.floor(sorted.length * 0.98)] * 1.1 || 1
  const med = sorted[Math.floor(sorted.length / 2)]
  const X = (i: number) => padL + (i / Math.max(1, mins.length - 1)) * (w - padL - 8)
  const Y = (v: number) => padT + (1 - Math.min(v, top) / top) * (H - padT - padB)
  return <div ref={ref} className="gaps">{w > 0 && <svg width={w} height={H}>
    <line x1={padL} x2={w - 8} y1={Y(med)} y2={Y(med)} stroke="#9ca3af" strokeDasharray="4 3" />
    <text x={padL - 4} y={Y(med) + 4} textAnchor="end" className="axis-t">{fmtNum(med, 1)} min</text>
    <text x={padL - 4} y={padT + 8} textAnchor="end" className="axis-t">{fmtNum(top, 0)} min</text>
    {mins.map((v, i) => <circle key={i} cx={X(i)} cy={Y(v)} r={2.6}
      fill={!kinds ? '#0a84ff' : kinds[i] >= 0 ? KIND_COL[kinds[i]] : '#9ca3af'} opacity={0.85} />)}
    <text x={padL} y={H - 4} className="axis-t">first drop</text>
    <text x={w - 8} y={H - 4} textAnchor="end" className="axis-t">last</text>
  </svg>}</div>
}
