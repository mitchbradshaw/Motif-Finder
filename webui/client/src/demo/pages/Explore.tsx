/* Stop 1 · Explore: one channel of one species, 24 hours. Auto-detect draws the drops it finds (the 24 Nov drop
   pool, v4, drops only); a drag marks a stretch to analyse or to search for. */
import { useEffect, useMemo, useRef, useState } from 'react'
import { Overview, Trace, type Box } from '../charts'
import { audioContext, controlPoints, noteFreqs, play, playSeconds, takeArmedAudio } from '../sound'
import { api, fmtDur, fmtH, fmtHms, go, numWord, useAsync, useDemo } from '../store'
import { onTourSkip, tourSignal } from '../tour'

const ZOOMS: [string, number][] = [['24 h', 24 * 3600], ['6 h', 6 * 3600], ['2 h', 2 * 3600], ['30 min', 1800], ['5 min', 300]]

const SEED_MIN_S = 30, SEED_MAX_S = 300
export type SeedHow = 'as marked' | 'deepest drop' | 'middle' | 'widened'

/** What "Find more like this" searches for a marked stretch [p, q] (D4, 7 Dec). A stretch over 5 minutes, which most
 *  drags at the 4 h view are, is searched by its deepest Auto-detect drop, as if that drop were tapped, else by its
 *  middle 5 minutes. A seed under 30 s grows to 30 s around its middle: shorter ones almost never beat chance. */
export function seedWindow(n: number, fs: number, p: number, q: number,
  drops: { s: number; e: number; depth_mv: number | null }[]): { a: number; b: number; how: SeedHow } {
  let a = p, b = q
  let how: SeedHow = 'as marked'
  const around = (c: number, sec: number) => { const h = Math.round(sec * fs / 2); a = Math.round(c) - h; b = Math.round(c) + h }
  if ((q - p) / fs > SEED_MAX_S) {
    let deep: { s: number; e: number; depth_mv: number | null } | null = null
    for (const d of drops) if (d.e > p && d.s < q && (!deep || Math.abs(d.depth_mv ?? 0) > Math.abs(deep.depth_mv ?? 0))) deep = d
    if (deep) { const pad = Math.round((deep.e - deep.s) * 0.4); a = Math.max(p, deep.s - pad); b = Math.min(q, deep.e + pad); how = 'deepest drop' }
    else { around((p + q) / 2, SEED_MAX_S); how = 'middle' }
    if ((b - a) / fs > SEED_MAX_S) around((a + b) / 2, SEED_MAX_S)
  }
  if ((b - a) / fs < SEED_MIN_S) { around((a + b) / 2, SEED_MIN_S); if (how === 'as marked') how = 'widened' }
  if (a < 0) { b -= a; a = 0 }                  // inside the recording, same length
  if (b > n) { a = Math.max(0, a - (b - n)); b = n }
  return { a, b, how }
}

const SEED_HINT: Record<SeedHow, string> = {
  'as marked': '',
  'deepest drop': 'Your stretch is long: the search uses its deepest drop.',
  middle: 'Your stretch is long: the search uses its middle 5 minutes.',
  widened: 'The search uses 30 s around your stretch: shorter shapes are too common to stand out.',
}

export function ExplorePage() {
  const { m, thread, set, slice } = useDemo()
  const s = slice(thread.slice)
  const ds = m.datasets.find(d => d.key === s.dataset)!
  const [a, b] = thread.view
  const auto = useAsync(() => api.auto(s.id), [s.id])
  // machine vs human (7 Dec): the researcher's accepted drops (green) beside Auto-detect's (purple)
  const lib = useAsync(() => thread.libOn ? api.library() : Promise.resolve(null), [thread.libOn])
  const agree = useAsync(() => api.agreement(s.id), [s.id])
  const autoBoxes: Box[] = useMemo(() => !thread.autoOn || !auto.data ? [] :
    auto.data.events.map(e => ({ s: e.s, e: e.e, tone: 'auto', alpha: Math.max(0.35, e.confidence ?? 0.5), mark: e.extremum })), [thread.autoOn, auto.data])
  const libBoxes: Box[] = useMemo(() => !thread.libOn || !lib.data ? [] :
    lib.data.events.filter(e => e.slice === s.id).map(e => ({ s: e.top, e: e.recovery ?? e.bottom + 2, tone: 'lib', alpha: 0.95, mark: e.bottom, row: 'bottom' })),
  [thread.libOn, lib.data, s.id])
  const boxes = useMemo(() => [...autoBoxes, ...libBoxes], [autoBoxes, libBoxes])
  const inView = autoBoxes.filter(x => x.e > a && x.s < b).length
  const width = b - a

  const setView = (c: number, w = width) => {
    const half = Math.round(w / 2)
    let p = Math.round(c) - half, q = p + w
    if (p < 0) { p = 0; q = Math.min(s.n, w) }
    if (q > s.n) { q = s.n; p = Math.max(0, s.n - w) }
    set({ view: [p, q] })
  }
  const zoom = (sec: number) => setView((a + b) / 2, Math.min(s.n, Math.round(sec * s.fs)))
  const pickSlice = (id: number) => {
    // keep the same stretch of TIME: the species are recorded at different rates (2 Hz, 1 Hz)
    const t = slice(id)
    const k = t.fs / s.fs
    const w = Math.min(t.n, Math.round(width * k))
    const p = Math.max(0, Math.min(Math.round(a * k), t.n - w))
    set({ slice: id, span: null, view: [p, p + w] })
  }
  const span = thread.span
  const spanS = span ? (span[1] - span[0]) / s.fs : 0
  const seedWin = span ? seedWindow(s.n, s.fs, span[0], span[1], auto.data?.events ?? []) : null

  // Listen (10 Dec): the view as Dwij's MycoKit sound (higher voltage, higher note; a drop is a fall in pitch), with a
  // playhead on the trace. Auto-detect's drops are drawn while it plays, so a fall can be seen as it is heard.
  const [playhead, setPlayhead] = useState<number | null>(null)
  const [starting, setStarting] = useState(false)
  const [soundErr, setSoundErr] = useState<string | null>(null)
  const stopRef = useRef<(() => void) | null>(null)
  useEffect(() => () => stopRef.current?.(), [])
  useEffect(() => { stopRef.current?.() }, [s.id, a, b])
  const listen = (pre?: AudioContext) => {
    if (stopRef.current) { stopRef.current(); if (pre) void pre.close(); return }
    const ctx = pre ?? audioContext()    // inside the tap: iPad Safari plays only what a tap started
    if (!ctx) { setSoundErr('This browser cannot play sound.'); return }
    if (!thread.autoOn) set({ autoOn: true })
    tourSignal('listen')
    setStarting(true)
    setSoundErr(null)
    const [p, q] = [a, b]
    const secs = playSeconds((q - p) / s.fs / 3600)
    api.sound(s.id, p, q, controlPoints(secs)).then(r => {
      setStarting(false)
      stopRef.current = play(ctx, noteFreqs(r.values, r.lo, r.hi), secs,
        f => setPlayhead(p + f * (q - p)), () => { stopRef.current = null; setPlayhead(null) })
    }, e => { setStarting(false); setSoundErr(String(e?.message || e)); void ctx.close() })
  }
  const playLen = playSeconds(width / s.fs / 3600)
  // arrived from the welcome screen's "Hear the heartbeat": play as soon as the drops are known
  useEffect(() => {
    if (!auto.data) return
    const ctx = takeArmedAudio()
    if (ctx) listen(ctx)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [auto.data])
  useEffect(() => { if (span) tourSignal('span') }, [span])
  // the tour's "Mark a stretch" skipped: mark one around the first drop in view (or the middle of the view)
  useEffect(() => onTourSkip('span', () => {
    const ev = auto.data?.events.find(e => e.e > a && e.s < b)
    const pad = Math.round(90 * s.fs)
    set({ span: ev ? [Math.max(0, ev.s - pad), Math.min(s.n, ev.e + pad)] : [Math.round(a + width * 0.45), Math.round(a + width * 0.55)] })
  }), [auto.data, a, b, width, s.fs, s.n, set])

  return (
    <div className="page-body explore">
      <div className="toolbar">
        <div className="seg" data-tour="datasets">
          {m.datasets.map(d => {
            const first = m.slices.find(x => x.dataset === d.key)!
            return <button key={d.key} className={d.key === s.dataset ? 'on' : ''} onClick={() => pickSlice(first.id)} data-testid={`ds-${d.key}`}>{d.name}</button>
          })}
        </div>
        <div className="chips">
          {m.slices.filter(x => x.dataset === s.dataset).map(x =>
            <button key={x.id} className={`chip${x.id === s.id ? ' on' : ''}`} onClick={() => pickSlice(x.id)} data-testid={`ch-${x.id}`}>{x.label}</button>)}
        </div>
        <span className="grow" />
        <span className="muted small">{ds.latin} · 24 h at {s.fs} Hz</span>
      </div>

      <div className="explore-grid">
        <div className="card trace-card">
          <Overview sid={s.id} fs={s.fs} n={s.n} view={thread.view} onMove={c => setView(c)} boxes={boxes} />
          <div className="zoombar">
            {ZOOMS.map(([l, sec]) => <button key={l} className={`zoom${Math.abs(width - sec * s.fs) < 2 ? ' on' : ''}`} onClick={() => zoom(sec)}>{l}</button>)}
            <button className={`zoom listen${playhead != null ? ' on' : ''}`} onClick={() => listen()} data-testid="listen-btn" data-tour="listen"
              title="Hear this stretch: higher voltage plays a higher note, so a drop is a fall in pitch (Dwij's MycoKit sound)">
              <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                <path d="M11 5 6 9H2v6h4l5 4V5z" />{playhead == null && <path d="M15.5 8.5a5 5 0 0 1 0 7M18.5 5.5a9 9 0 0 1 0 13" />}</svg>
              {starting ? 'Starting…' : playhead != null ? 'Stop' : 'Listen'}</button>
            {playhead != null && <span className="muted small" data-testid="listen-note">{fmtDur(width / s.fs)} played
              in {playLen} s, {Math.round(width / s.fs / playLen)}× faster than real time</span>}
            {soundErr && <span className="error-line small" data-testid="listen-error">{soundErr}</span>}
            <span className="grow" />
            <button className="zoom" onClick={() => setView(a + width / 2 - width * 0.75)} aria-label="earlier">◀</button>
            <span className="muted small">{fmtH(a, s.fs)} – {fmtH(b, s.fs)}</span>
            <button className="zoom" onClick={() => setView(a + width / 2 + width * 0.75)} aria-label="later">▶</button>
          </div>
          <Trace sid={s.id} fs={s.fs} a={a} b={b} height={330} boxes={boxes} span={span} testid="explore-trace" tour="trace" playhead={playhead}
            onSpan={(p, q) => set({ span: [p, q] })}
            onBox={i => { const x = boxes[i]; const pad = Math.round((x.e - x.s) * 0.4); set({ span: [Math.max(0, x.s - pad), Math.min(s.n, x.e + pad)] }) }} />
          <p className="hint">Drag across the trace to mark a stretch{thread.autoOn ? ', or tap a drop' : ''}.</p>
        </div>

        <div className="side">
          <div className="card">
            <h3>Auto-detect</h3>
            <button className={`btn ${thread.autoOn ? 'ghost' : 'primary'}`} data-tour="auto" data-testid="auto-btn"
              onClick={() => { set({ autoOn: !thread.autoOn }); tourSignal('auto') }}>
              {thread.autoOn ? 'Hide drops' : 'Auto-detect drops'}
            </button>
            {thread.autoOn && auto.data && <div className="stat-line" data-testid="auto-count">
              <b>{auto.data.n}</b> drops in 24 h · <b>{inView}</b> in view
              {span && <> · <b>{autoBoxes.filter(x => x.e > span[0] && x.s < span[1]).length}</b> in your stretch</>}
            </div>}
            {thread.autoOn && <p className="hint">Darker means more confident.</p>}
            {auto.error && <div className="error-line">{auto.error.message}</div>}
          </div>

          <div className="card" data-tour="human">
            <h3>The researcher's drops</h3>
            <button className={`btn ${thread.libOn ? 'ghost' : 'lib-btn'}`} data-testid="lib-btn"
              onClick={() => set({ libOn: !thread.libOn })}>{thread.libOn ? 'Hide accepted drops' : 'Show accepted drops'}</button>
            {agree.data && <div className="stat-line" data-testid="agreement">{agree.data.accepted > 1
              ? <><b>{agree.data.accepted}</b> accepted on {s.label} that day. Auto-detect found <b>{agree.data.found}</b> of them
                ({Math.round(100 * agree.data.found / agree.data.accepted)}%).</>
              : agree.data.accepted === 1
                ? <>One drop accepted on {s.label} that day. Auto-detect {agree.data.found ? 'found it' : 'missed it'}.</>
                : <>No drops accepted on {s.label} that day.</>}
              {agree.data.merging > 0 && <> Where the researcher saw {numWord(agree.data.merged)} drops, Auto-detect saw {numWord(agree.data.merging)}.</>}
              {agree.data.auto_judged === 1 && <> The one Auto-detect drop the researcher also judged was
                {agree.data.auto_accepted ? ' accepted.' : ' turned down.'}</>}
              {agree.data.auto_judged > 1 && <> Of the {agree.data.auto_judged} Auto-detect drops the researcher also judged,
                <b> {Math.round(100 * agree.data.auto_accepted / agree.data.auto_judged)}%</b> were accepted.</>}</div>}
            {thread.libOn && <p className="hint lib-legend" data-testid="lib-legend">
              {thread.autoOn && <span><i className="tri tri-down" /> along the top: Auto-detect</span>}
              <span><i className="tri tri-up" /> along the bottom: the researcher</span>
              {thread.autoOn && <span className="muted">A pair, one above the other, is a drop both found.</span>}</p>}
          </div>

          <div className="card">
            <h3>Your stretch</h3>
            {span ? <>
              <div className="stat-line" data-testid="span-label">{spanS < 120
                ? <>{fmtHms(span[0], s.fs)} – {fmtHms(span[1], s.fs)}</> : <>{fmtH(span[0], s.fs)} – {fmtH(span[1], s.fs)}</>} · {fmtDur(spanS)}</div>
              <button className="btn primary" data-tour="analyse-btn" data-testid="analyse-btn" onClick={() => { tourSignal('analyse'); go('analyse') }}>Analyse this stretch</button>
              <button className="btn" data-testid="seed-btn" disabled={!seedWin}
                onClick={() => { if (!seedWin) return; set({ seed: 'live', seedAt: [s.id, seedWin.a, seedWin.b] }); go('seed') }}>Find more like this</button>
              {seedWin && SEED_HINT[seedWin.how] && <p className="hint" data-testid="seed-hint">{SEED_HINT[seedWin.how]}</p>}
              <button className="link" onClick={() => set({ span: null })}>clear</button>
            </> : <p className="hint">Nothing marked yet.</p>}
          </div>
        </div>
      </div>
    </div>
  )
}
