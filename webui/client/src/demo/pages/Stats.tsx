/* Stop 8 · Spike statistics: the events as a population, one column per recording, side by side. The same measures
   for whichever events you choose: your detector's, the researcher's accepted ones, or Auto-detect's. */
import type { CSSProperties, ReactNode } from 'react'
import { Bars, Hist, Icicles, Rose, Scatter, useWidth } from '../charts'
import type { Stats } from '../api'
import { api, comboLabel, fmtDur, fmtNum, useAsync, useDemo } from '../store'

const DS_COL: Record<string, string> = { lions_mane: '#6b3fd4', oyster: '#0066d6', chocolate_oyster: '#7a4a26', split_gill: '#c27a0e' }

/** How regular each recording's beat is (7 Dec): every recording on one line, by LV, from a metronome (0) through
 *  random timing (1, like raindrops) to bursts (2 and over). LV compares each gap with the next, so a slow change of
 *  pace does not count as irregular. */
function RegularityScale({ S }: { S: Stats }) {
  const { m } = useDemo()
  const [ref, w] = useWidth<HTMLDivElement>()
  const pts = m.datasets.map(ds => ({ key: ds.key, name: ds.name, lv: S[ds.key]?.lv ?? null }))
    .filter((p): p is { key: string; name: string; lv: number } => p.lv !== null)
    .sort((a, b) => a.lv - b.lv)
  const H = 112, padL = 30, padR = 30, axisY = 78
  const X = (v: number) => padL + (Math.min(v, 2) / 2) * (w - padL - padR)
  // each label on the lowest of three rows where it clears the label before it (a visitor's own detector can put
  // every recording within a few pixels of the others)
  const ends = [-1e9, -1e9, -1e9]
  const placed = pts.map(p => {
    const x = X(p.lv), half = (7.2 * `${p.name} ${p.lv.toFixed(2)}`.length + 8) / 2
    const cx = Math.max(padL - 20 + half, Math.min(w - half, x))
    let r = ends.findIndex(e => e + 6 < cx - half)
    if (r < 0) r = ends.indexOf(Math.min(...ends))
    ends[r] = cx + half
    return { ...p, x, cx, y: axisY - 16 - 18 * r }
  })
  return <div className="card regularity" data-testid="regularity">
    <div className="block-h">How regular is each mushroom's beat?<span className="info"
      title="LV compares each gap between drops with the next one: 0 for a metronome, 1 for random timing like raindrops, above 1 for bursts with long silences.">i</span></div>
    <div ref={ref}>{w > 0 && <svg width={w} height={H}>
      <defs><linearGradient id="regGrad" x1="0" x2="1"><stop offset="0" stopColor="#22a06b" /><stop offset="0.5" stopColor="#d1d5db" />
        <stop offset="1" stopColor="#e8900c" /></linearGradient></defs>
      <rect x={padL} y={axisY - 3} width={w - padL - padR} height={6} rx={3} fill="url(#regGrad)" opacity={0.7} />
      <text x={padL} y={axisY + 24} className="axis-t">0 · like a clock</text>
      <text x={X(1)} y={axisY + 24} textAnchor="middle" className="axis-t">1 · random, like rain</text>
      <text x={w - padR} y={axisY + 24} textAnchor="end" className="axis-t">2+ · in bursts</text>
      {placed.map(p => <g key={p.key}>
        <line x1={p.x} x2={p.x} y1={p.y + 3} y2={axisY - 7} stroke={DS_COL[p.key] ?? '#6b7280'} strokeWidth={1} opacity={0.5} />
        <circle cx={p.x} cy={axisY} r={7} fill={DS_COL[p.key] ?? '#6b7280'} stroke="#fff" strokeWidth={2} />
      </g>)}
      {/* the labels last, with a white halo, so no stem crosses a name */}
      {placed.map(p => <text key={p.key} x={p.cx} y={p.y} textAnchor="middle" className="reg-lab" fill={DS_COL[p.key] ?? '#374151'}>
        {p.name} {p.lv.toFixed(2)}</text>)}
    </svg>}</div>
  </div>
}

export function StatsPage() {
  const { m, thread, set } = useDemo()
  const mine = thread.ran ?? thread.combo
  const source = thread.source === 'mine' ? mine : thread.source
  const st = useAsync(() => api.stats(source), [source])
  const S = st.data
  const refSlope = (() => {
    if (!S) return 1
    const all = Object.values(S).flatMap(d => d.slopes_mv_s).filter(v => v > 0).sort((a, b) => a - b)
    return all.length ? all[Math.floor(all.length / 2)] : 1
  })()
  const opts: [string, string][] = [['library', "The researcher's accepted drops"], ['mine', 'Your detector'], ['auto', 'Auto-detect']]
  return (
    <div className="page-body stats">
      <div className="toolbar">
        <div className="seg" data-tour="stats-source">
          {opts.map(([k, l]) => <button key={k} className={thread.source === k ? 'on' : ''} onClick={() => set({ source: k })} data-testid={`src-${k}`}>{l}</button>)}
        </div>
        {thread.source === 'mine' && <span className="muted small">{comboLabel(m, mine)}</span>}
      </div>
      {st.error && <div className="card error-line">{st.error.message}</div>}
      {!S && !st.error && <div className="skeleton" style={{ height: 500 }} />}
      {S && <RegularityScale S={S} />}
      {S && <div className="stats-grid" data-testid="stats-grid" style={{ '--n': m.datasets.length } as CSSProperties}>
        {m.datasets.map(ds => {
          const d = S[ds.key]
          return (
            <div key={ds.key} className="card stats-col">
              <div className="ds-head"><b>{ds.name}</b> <i className="muted">{ds.latin}</i></div>
              <div className="num-row"><b>{d?.n ?? 0}</b> {d?.n === 1 ? 'event' : 'events'} in 24 h on {ds.channels.length} electrodes</div>
              {!d || d.n === 0 ? <div className="empty-chart" style={{ height: 120 }}>no events</div> : <>
                <Block title="Events per hour"><Bars values={d.rate_per_h} labels={d.rate_per_h.map((_, i) => i % 6 === 0 ? `${i} h` : '')} /></Block>
                <Block title="Gaps between events" foot={<>median {fmtDur(d.median_interval_s ?? 0)} · CV {fmtNum(d.cv, 2)} · LV {fmtNum(d.lv, 2)}</>}
                  info="CV is spread over mean: 1 for random timing, below 1 for a regular rhythm. LV compares each gap with the next: under 1 means a steady beat.">
                  {d.intervals ? <Hist edges={d.intervals.edges_s} series={[{ counts: d.intervals.counts, color: '#0a84ff', label: 'gaps' }]} logX height={120} /> : <div className="empty-chart" style={{ height: 120 }}>too few events</div>}
                </Block>
                <Block title="Depth against width"><Scatter pts={d.scatter} /></Block>
                <Block title="Every event at its own size" info="Each drop from its onset, unscaled. Normalising would hide that big and small drops share one shape.">
                  <Icicles rows={d.icicles} height={170} /></Block>
                <Block title="How steep the fastest fall is" info="An angle per event: 45° is the typical steepness across every recording here.">
                  <Rose slopes={d.slopes_mv_s} refSlope={refSlope} /></Block>
              </>}
            </div>
          )
        })}
      </div>}
    </div>
  )
}

function Block({ title, children, foot, info }: { title: string; children: ReactNode; foot?: ReactNode; info?: string }) {
  return (
    <div className="block">
      <div className="block-h">{title}{info && <span className="info" title={info}>i</span>}</div>
      {children}
      {foot && <div className="block-foot">{foot}</div>}
    </div>
  )
}
