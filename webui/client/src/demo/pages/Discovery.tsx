/* Stop 4 · Discovery: the visitor's detector on every demo channel at once, against chance (the same detector on
   10 noise copies of each channel, which keep the channel's spectrum and lose its events), beside the three
   detectors the researcher prepared. */
import { useEffect } from 'react'
import { Strip } from '../charts'
import { api, breadth, comboLabel, fmtNum, go, plural, useAsync, useDemo } from '../store'
import { tourSignal } from '../tour'

/* `nullN` is what the noise copies found in all. A ratio of null with nullN 0 is the best answer there is (the copies
   found nothing at all), not a missing one: only a run with no noise copies (Auto-detect) has no null drawn. */
export function ratioTone(r: number | null, nullN?: number | null): string {
  if (r === null) return nullN === 0 ? 'good' : 'grey'
  return r >= 3 ? 'good' : r >= 1.5 ? 'ok' : 'bad'
}

export function ratioText(r: number | null, nullN?: number | null): string {
  if (r === null) return nullN === 0 ? 'none on noise copies' : 'no null drawn'
  if (r < 1) return 'no better than chance'
  // when the noise copies find almost nothing the ratio runs into the thousands; past 100 it says nothing more
  if (r >= 100) return 'over 100× chance'
  return `${r >= 10 ? Math.round(r) : r.toFixed(1)}× chance`
}

/** One recording's verdict: how its events compare with what its noise copies found. */
export function recordingBadge(n: number, nullN: number | null): [string, string] {
  if (n === 0) return ['grey', 'nothing found']
  const r = nullN !== null && nullN > 0 ? n / nullN : null
  return [ratioTone(r, nullN), ratioText(r, nullN)]
}

export function DiscoveryPage() {
  const { m, thread, slice } = useDemo()
  const combo = thread.ran ?? thread.combo
  const sum = useAsync(() => api.discovery(combo), [combo])
  const refs = useAsync(() => api.references(), [])
  useEffect(() => { api.addRun(combo).catch(() => { /* the run list is a convenience; the page reads the store */ }) }, [combo])
  const d = sum.data

  return (
    <div className="page-body discovery">
      <div className="toolbar">
        <span className="src-chip">Your detector: <b>{comboLabel(m, combo)}</b></span>
        <button className="link" onClick={() => go('build')}>change it</button>
      </div>

      {sum.error && <div className="card error-line">{sum.error.message}</div>}
      {d && <div className="card big-stat" data-tour="chance" data-testid="disc-summary">
        <div><div className="num">{d.n.toLocaleString()}</div><div className="lab">events on {breadth(m).channels} channels, {breadth(m).species} species</div></div>
        <div><div className="num muted">{fmtNum(d.null, 0)}</div><div className="lab">on noise copies of the same channels</div></div>
        <div className={`badge ${ratioTone(d.ratio, d.null)}`} data-testid="disc-ratio">{ratioText(d.ratio, d.null)}</div>
      </div>}

      {/* D2 (7 Dec): one pooled ratio hid where a detector works (the thesis default: lion's mane ~5x, chocolate
          oyster ~60x, oyster ~1x, split gill 0.7x), so each recording gets its own, and the rows say what they count */}
      {d && m.datasets.map(ds => {
        const bd = d.by_dataset[ds.key]
        const [tone, text] = recordingBadge(bd?.n ?? 0, bd?.null ?? null)
        return (
          <div key={ds.key} className="card ds-block">
            <div className="ds-head"><b>{ds.name}</b> <i className="muted">{ds.latin}</i>
              <span className="grow" /><span className="muted small">{plural(bd?.n ?? 0, 'event')} · {fmtNum(bd?.null ?? null, 0)} on noise copies</span>
              <span className={`badge small ${tone}`} data-testid={`ds-ratio-${ds.key}`}>{text}</span></div>
            <div className="ch-row ch-head"><span /><span>found / on noise</span><span>when, over the 24 h</span></div>
            {d.per_slice.filter(p => slice(p.slice).dataset === ds.key).map(p => {
              const s = slice(p.slice)
              return (
                <div key={p.slice} className="ch-row">
                  <span className="ch-lab">{s.label}</span>
                  <span className="ch-n"><b>{p.n}</b> <span className="muted">/ {fmtNum(p.null_mean, 0)}</span></span>
                  <Strip n={s.n} spans={p.spans} />
                </div>
              )
            })}
          </div>
        )
      })}

      <div className="card">
        <h3>Against the researcher's detectors</h3>
        <table className="cmp" data-testid="disc-compare">
          <thead><tr><th></th>{m.datasets.map(ds => <th key={ds.key}>{ds.name}</th>)}<th>vs chance</th></tr></thead>
          <tbody>
            {d && <tr className="mine"><td>Your detector</td>{m.datasets.map(ds => <td key={ds.key}>{d.by_dataset[ds.key]?.n ?? 0}</td>)}
              <td><span className={`badge small ${ratioTone(d.ratio, d.null)}`}>{ratioText(d.ratio, d.null)}</span></td></tr>}
            {refs.data?.map(r => <tr key={r.key}><td>{r.label}</td>{m.datasets.map(ds => <td key={ds.key}>{r.by_dataset[ds.key]?.n ?? 0}</td>)}
              <td><span className={`badge small ${r.combo === null ? 'grey' : ratioTone(r.ratio, r.null)}`}>{r.combo === null ? 'no null drawn' : ratioText(r.ratio, r.null)}</span></td></tr>)}
          </tbody>
        </table>
      </div>

      <div className="cta-bar">
        <span className="muted">Are these real events? Judge five of them.</span>
        <span className="grow" />
        <button className="btn primary big" data-tour="judge-btn" data-testid="judge-btn" onClick={() => { tourSignal('judge'); go('judge') }}>Judge five</button>
      </div>
    </div>
  )
}
