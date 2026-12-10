/* Stop 7 · Seed search: "find more like this one". A shelf of seeds searched in advance over every channel, and
   the stretch the visitor marked in Explore, searched live. A match counts when it is closer than chance allows:
   the cut is set where the same search on noise copies of the channels would rarely reach. Under the shelf, shapes
   with names (10 Dec, named.tsx): the lab's named shapes with Dwij's graphs and sound, each searched in advance. */
import { useEffect, useMemo, useState } from 'react'
import { Hist, Spark } from '../charts'
import { api, breadth, fmtDur, fmtH, go, numWord, useDemo } from '../store'
import type { Named, Seed, SeedIndexEntry } from '../api'
import { tourSignal } from '../tour'
import { PRESETS, SKETCH_LENGTHS, SketchPad, isFlat, preset } from '../sketch'
import { NamedPanel, NamedShelf } from '../named'

/** Live results by stretch, for the life of the page: coming back to the Seed page does not search again. */
const LIVE = new Map<string, Seed>()

const sketchKey = (v: number[], seconds: number) => `sketch:${seconds}:${v.join(',')}`

export function SeedPage() {
  const { m, thread, set, slice } = useDemo()
  const [seeds, setSeeds] = useState<Seed[] | null>(null)
  const [index, setIndex] = useState<SeedIndexEntry[] | null>(null)
  const [live, setLive] = useState<Seed | null>(null)
  const [err, setErr] = useState<string | null>(null)
  const [searching, setSearching] = useState(false)
  useEffect(() => { api.seeds().then(r => setSeeds(r.seeds), e => setErr(String(e.message || e))) }, [])
  useEffect(() => { api.seedIndex().then(setIndex, () => { /* the full seeds draw the shelf then */ }) }, [])
  // shapes with names (10 Dec): a store made before then has none, and says so on the page
  const [named, setNamed] = useState<Named | null>(null)
  const [namedErr, setNamedErr] = useState<string | null>(null)
  useEffect(() => { api.named().then(setNamed, e => setNamedErr(String(e.message || e))) }, [])
  const namedKey = thread.seed?.startsWith('named:') ? thread.seed.slice('named:'.length) : null
  const shape = namedKey ? named?.shapes.find(x => x.key === namedKey) ?? null : null
  // a shape picked from its shelf opens under both shelves: bring it into view
  useEffect(() => {
    if (!shape) return
    const t = window.setTimeout(() => document.querySelector('[data-testid="named-panel"]')?.scrollIntoView({ behavior: 'smooth', block: 'start' }), 80)
    return () => window.clearTimeout(t)
  }, [shape?.key])
  // the stretch searched live: the one the visitor asked about, else (an older thread) the marked one. It is a seed
  // only when it can be searched: 8 samples to 5 minutes
  const at: [number, number, number] | null = thread.seedAt ?? (thread.span ? [thread.slice, thread.span[0], thread.span[1]] : null)
  const sl = slice(at ? at[0] : thread.slice)
  const span: [number, number] | null = at && at[2] - at[1] >= 8 && (at[2] - at[1]) / sl.fs <= 300 ? [at[1], at[2]] : null
  const liveKey = span ? `${sl.id}:${span[0]}:${span[1]}` : null
  useEffect(() => {
    if (thread.seed !== 'live' || !span || !liveKey) return
    if (live && `${live.slice}:${live.a}:${live.b}` === liveKey) return
    const hit = LIVE.get(liveKey)
    if (hit) { setLive(hit); return }
    setSearching(true); setErr(null)
    api.liveSeed(sl.id, span[0], span[1]).then(r => { LIVE.set(liveKey, r); setLive(r); setSearching(false) },
      e => { setErr(String(e.message || e)); setSearching(false) })
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [thread.seed, liveKey])
  // draw a shape (7 Dec): the drawing searched is kept in the thread, so Back and a reload show its results again
  const [drawn, setDrawn] = useState<Seed | null>(null)
  const sk = thread.sketch ?? null
  const skKey = sk ? sketchKey(sk.values, sk.seconds) : null
  useEffect(() => {
    if (thread.seed !== 'sketch' || !sk || !skKey) return
    const hit = LIVE.get(skKey)
    if (hit) { setDrawn(hit); return }
    setSearching(true); setErr(null)
    api.sketchSeed(sk.values, sk.seconds).then(r => { LIVE.set(skKey, r); setDrawn(r); setSearching(false) },
      e => { setErr(String(e.message || e)); setSearching(false) })
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [thread.seed, skKey])
  // the drawing panel sits above the answer: bring the answer into view when it arrives
  useEffect(() => {
    if (thread.seed !== 'sketch' || !drawn) return
    const t = window.setTimeout(() => document.querySelector('[data-testid="seed-summary"]')?.scrollIntoView({ behavior: 'smooth', block: 'start' }), 80)
    return () => window.clearTimeout(t)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [drawn])
  // a family's own seed, opened from the Library, is answered even when it is not on the shelf (the shelf keeps the
  // seeds with at least 3 matches closer than chance): "none closer than chance" is an answer too, a blank page is not
  const chosen: Seed | null = thread.seed === 'live' ? live : thread.seed === 'sketch' ? (sk ? drawn : null)
    : (seeds?.find(s => s.id === thread.seed) ?? null)
  // the shelf is laid out from the 1 KB index (fetched when the app opens), so it has its final size at once and
  // nothing under it moves when the seeds' waveforms arrive: a stroke on the drawing pad used to jump 137 px mid-draw
  const shelf = useMemo(() => {
    const base: (Seed | SeedIndexEntry)[] | null = seeds ?? index
    const on = base?.filter(s => s.n_kept >= 3) ?? null
    return on && chosen && thread.seed !== 'live' && thread.seed !== 'sketch' && !on.some(s => s.id === chosen.id) ? [chosen, ...on] : on
  }, [seeds, index, chosen, thread.seed])
  useEffect(() => { if (chosen) tourSignal('seed') }, [chosen?.id])

  const drawing = thread.seed === 'sketch'
  const panel = drawing && <DrawPanel onSearch={(values, seconds) => set({ seed: 'sketch', sketch: { values, seconds } })} start={sk} />
  const answer = <>
    {err && <div className="card error-line">{err}</div>}
    {searching && <div className="card searching" data-testid="seed-searching"><span className="spinner" /> Searching {breadth(m).channels} channels in {numWord(breadth(m).species)} species…</div>}
    {namedKey ? (shape && named
      ? <NamedPanel key={shape.key} shape={shape} credit={named.credit}
          searchedWhere={`all ${breadth(m).channels} electrodes of the ${numWord(breadth(m).recordings)} recordings`}>
          {shape.seed && <SeedResult s={shape.seed} />}
        </NamedPanel>
      : !namedErr && <div className="card searching"><span className="spinner" /> Opening the shape…</div>)
      : <>
        {!chosen && !searching && !err && !drawing && <div className="card hint-card">Pick a seed above{span ? ', or search for your marked stretch' : ''}, or draw your own.</div>}
        {chosen && !searching && <SeedResult s={chosen} />}
      </>}
  </>
  // drawing: the pad comes first, its answer right under it, and the shelf after both. Nothing that loads later sits
  // above the pad, so it cannot move under a finger mid-stroke.
  return (
    <div className="page-body seed">
      {panel}
      {drawing && answer}
      {drawing && <div className="sub-h shelf-h">Or pick a seed</div>}
      <div className="shelf" data-tour="shelf">
        <button className={`seed-card draw-card${thread.seed === 'sketch' ? ' on' : ''}`} onClick={() => set({ seed: 'sketch' })} data-testid="seed-draw" data-tour="seed-draw">
          <div className="seed-name">Draw a shape</div>
          <div className="muted small">and find it in every mushroom</div>
          {sk ? <Spark snip={{ dt: 1, v: sk.values }} width={130} height={40} color="#0d9488" />
            : <svg width={130} height={40}><path d="M4 30 C 30 30, 34 8, 52 22 S 90 34, 126 10" fill="none" stroke="#9ca3af" strokeWidth={2} strokeDasharray="4 4" /></svg>}
        </button>
        {span && <button className={`seed-card${thread.seed === 'live' ? ' on' : ''}`} onClick={() => set({ seed: 'live', seedAt: [sl.id, span[0], span[1]] })} data-testid="seed-live">
          <div className="seed-name">Your marked stretch</div>
          <div className="muted small">{sl.label} · {fmtH(span[0], sl.fs)}</div>
          {live ? <Spark snip={live.exemplar} width={130} height={40} color="#0d9488" /> : <svg width={130} height={40} />}
        </button>}
        {shelf?.map(s => {
          const ds = m.datasets.find(d => d.key === s.dataset)
          return <button key={s.id} className={`seed-card${thread.seed === s.id ? ' on' : ''}`} onClick={() => set({ seed: s.id })} data-testid={`seed-${s.id}`}>
            <div className="seed-name">{s.name}</div>
            <div className="muted small">{ds?.name ?? ''}</div>
            {'exemplar' in s ? <Spark snip={s.exemplar} width={130} height={40} color="#0d9488" /> : <svg width={130} height={40} />}
          </button>
        })}
      </div>
      <div className="sub-h shelf-h named-h">Shapes with names <span className="muted">· names from the lab's catalogue; graphs and sound from Dwij's MycoKit</span></div>
      {named && <NamedShelf shapes={named.shapes} current={namedKey} onPick={key => set({ seed: `named:${key}` })} />}
      {namedErr && <div className="card error-line" data-testid="named-error">Shapes with names: {namedErr}</div>}

      {!drawing && answer}
    </div>
  )
}

/** The drawing pad, how long the shape lasts, shapes to start from, and the search button. */
function DrawPanel({ onSearch, start }: { onSearch: (values: number[], seconds: number) => void; start: { values: number[]; seconds: number } | null }) {
  const [draft, setDraft] = useState<number[] | null>(start?.values ?? null)
  const [seconds, setSeconds] = useState(start?.seconds ?? 60)
  const [hint, setHint] = useState<string | null>(null)
  return (
    <div className="card draw-panel" data-tour="draw-panel">
      <h3>Draw a shape. MycoWave looks for it in all four recordings.</h3>
      <div className="draw-grid">
        <SketchPad values={draft} onChange={(v, h) => { setDraft(v); setHint(h ?? null) }} />
        <div className="draw-side">
          <div className="notches">
            <div className="notch-label">How long does it last?</div>
            <div className="notch-row">{SKETCH_LENGTHS.map(([l, s]) =>
              <button key={s} className={seconds === s ? 'on' : ''} onClick={() => setSeconds(s)} data-testid={`sketch-len-${s}`}>{l}</button>)}</div>
          </div>
          <div className="notches">
            <div className="notch-label">Or start from</div>
            <div className="preset-row">{PRESETS.map(p =>
              <button key={p.key} className="chip" onClick={() => { setDraft(preset(p.key)); setSeconds(p.seconds); setHint(null) }} data-testid={`sketch-preset-${p.key}`}>{p.label}</button>)}</div>
          </div>
          <button className="btn primary" disabled={!draft || isFlat(draft)} data-testid="sketch-search"
            onClick={() => { if (draft) onSearch(draft, seconds) }}>Search for it</button>
          {hint && <p className="hint" data-testid="sketch-hint">{hint}</p>}
          {draft && <button className="link" onClick={() => { setDraft(null); setHint(null) }}>clear</button>}
        </div>
      </div>
    </div>
  )
}

function SeedResult({ s }: { s: Seed }) {
  const { m, set, slice } = useDemo()
  const ds = s.dataset ? m.datasets.find(d => d.key === s.dataset) ?? null : null
  const len = s.seconds ? (SKETCH_LENGTHS.find(([, sec]) => sec === s.seconds)?.[0] ?? fmtDur(s.seconds)) : ''
  const label = ds ? ds.name : len ? `${len} long` : ''
  const hist = useMemo(() => {
    const all = [...s.matches.map(x => x.distance), ...s.null]
    if (!all.length) return null
    const lo = Math.min(...all), hi = Math.max(...s.matches.map(x => x.distance), ...(s.null.length ? [s.null[Math.floor(s.null.length * 0.6)]] : []))
    const nb = 28
    const edges = Array.from({ length: nb + 1 }, (_, i) => lo + (i / nb) * (hi - lo || 1))
    const bin = (v: number[]) => { const c = new Array(nb).fill(0); for (const x of v) { const i = Math.floor((x - lo) / ((hi - lo) || 1) * nb); if (i >= 0 && i < nb) c[i]++ } return c }
    const perDraw = Math.max(1, s.null_draws / Math.max(1, m.slices.length))
    return { edges, mine: bin(s.matches.map(x => x.distance)), noise: bin(s.null).map(c => c / perDraw) }
  }, [s, m.slices.length])
  const cut = s.cut
  return (
    <div className="seed-result">
      <div className="card big-stat" data-tour="seed-result" data-testid="seed-summary">
        <div className="exemplar"><Spark snip={s.exemplar} width={170} height={64} color="#0d9488" /><div className="lab">{s.name} · {label}</div></div>
        <div><div className="num">{s.n_kept}</div><div className="lab">matches closer than chance</div></div>
        {m.datasets.map(d => <div key={d.key}><div className="num small-num">{s.kept_by_dataset[d.key] ?? 0}</div><div className="lab">in {d.name.toLowerCase()}</div></div>)}
        {s.elapsed_s != null && <div className="muted small">searched live in {s.elapsed_s.toFixed(2)} s</div>}
        <div className="verdict-line" data-testid="seed-verdict">{s.n_kept === 0
          ? 'None closer than chance: noise makes shapes like this as often as the mushrooms do.'
          : s.n_kept <= 3 ? 'A rare shape: only a few stretches in these four days come closer than chance.'
          : (() => {
            const where = m.datasets.filter(d => (s.kept_by_dataset[d.key] ?? 0) > 0)
            return where.length === 1 ? `Only ${where[0].name.toLowerCase()} makes this shape.`
              : `${where.length} of the ${m.datasets.length} recordings make this shape.`
          })()}</div>
      </div>
      {/* D3 (7 Dec): the matches first. The waveforms are the answer people see at a glance; the histogram below
          explains why some count (they are closer than anything on the noise copies) */}
      <div className="card">
        <h3>The closest matches</h3>
        <div className="gallery" data-testid="seed-gallery">
          {s.matches.slice(0, 24).map((x, i) => {
            const sl = slice(x.slice)
            const d = m.datasets.find(q => q.key === x.dataset)!
            const kept = cut != null && x.distance <= cut
            return <button key={i} className={`match${kept ? ' kept' : ''}`} title="open in Explore" onClick={() => {
              const pad = Math.round(1800 * sl.fs)
              set({ slice: x.slice, view: [Math.max(0, x.index - pad), Math.min(sl.n, x.index + x.length + pad)], span: [x.index, x.index + x.length] }); go('explore')
            }}>
              {x.snip && <Spark snip={x.snip} width={120} height={40} color={kept ? '#0d9488' : '#9ca3af'}
                shade={x.pad != null ? [x.pad / Math.max(1, x.snip.dt * sl.fs), (x.pad + x.length) / Math.max(1, x.snip.dt * sl.fs)] : undefined} />}
              <div className="match-meta"><span className={`sp sp-${x.dataset}`}>{d.name}</span> {sl.label}</div>
            </button>
          })}
        </div>
        <p className="hint">Coloured ones are closer than chance allows; grey ones are not. Tap one to see it in its recording.</p>
      </div>
      {hist && <div className="card">
        <h3>How close each match is</h3>
        <Hist edges={hist.edges} cut={cut} testid="seed-hist" series={[
          { counts: hist.noise, color: '#c7cbd1', label: 'on noise copies' }, { counts: hist.mine, color: '#0d9488', label: 'on the recordings' }]} xLabel="distance (smaller = closer)" />
      </div>}
      <div className="cta-bar"><span className="grow" />
        <button className="btn primary big" data-testid="to-stats" onClick={() => go('stats')}>See the spike statistics</button></div>
    </div>
  )
}
