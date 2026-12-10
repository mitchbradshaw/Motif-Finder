/* Shapes with names (10 Dec). The lab catalogue's names for shapes (sharkfin, crested wave, furry caterpillar,
   halfdome...), shown with Dwij's MycoKit listen pages: his graph of each and its sound (./dwij/, his files unchanged),
   his playhead running over the graph while it plays. "Find more like this" shows the single shape searched over every
   electrode here. The search ran in advance with the live search's own code (scripts/neurips_demo/precompute_named.py),
   so it gives the same answer a live search would. Graphs 1-10 are cut from M2_aug, the recording shown here as
   Oyster. Dwij traced 11 and 12 from another recording, so they can be heard but not searched. */
import { useEffect, useRef, useState, type ReactNode } from 'react'
import type { NamedClip, NamedShape } from './api'
import { tourSignal } from './tour'

const FILES = import.meta.glob('./dwij/*.{png,mp3}', { eager: true, query: '?url', import: 'default' }) as Record<string, string>

/** A file of Dwij's in the build. A missing one is a red card, not a blank graph. */
function dwij(name: string): string {
  const u = FILES[`./dwij/${name}`]
  if (!u) throw new Error(`Dwij's ${name} is not in the build (webui/client/src/demo/dwij/)`)
  return u
}

/** The clip a shape's card and search use: the single shape when there is one, else its first clip. */
export function leadClip(sh: NamedShape): NamedClip {
  return sh.clips.find(c => c.n === sh.seed?.clip) ?? sh.clips[0]
}

/** Dwij's graph cropped to the inside of its plot (no axes): the shape alone, for a card. */
export function GraphThumb({ clip, width = 130, height = 60 }: { clip: NamedClip; width?: number; height?: number }) {
  const f = clip.frame
  const inset = 0.6                                   // % of the image: keeps the plot's frame line out of the crop
  const left = f.left + inset, w = f.width - 2 * inset, top = f.top + inset, h = 100 - f.top - f.bottom - 2 * inset
  const iw = width / (w / 100), ih = height / (h / 100)
  return <div className="graph-thumb" role="img" aria-label={clip.title} style={{
    width, height, backgroundImage: `url(${dwij(clip.graph)})`, backgroundSize: `${iw}px ${ih}px`,
    backgroundPosition: `${-(left / 100) * iw}px ${-(top / 100) * ih}px` }} />
}

/** The "Shapes with names" shelf: a card for each name. */
export function NamedShelf({ shapes, current, onPick }: { shapes: NamedShape[]; current: string | null; onPick: (key: string) => void }) {
  return (
    <div className="shelf named-shelf" data-testid="named-shelf">
      {shapes.map(sh => <button key={sh.key} className={`seed-card named-card${current === sh.key ? ' on' : ''}`}
        onClick={() => onPick(sh.key)} data-testid={`named-${sh.key}`}>
        <div className="seed-name">{sh.name}</div>
        <div className="muted small">{sh.clips.length === 1 ? 'one clip' : `${sh.clips.length} clips`}{sh.seed ? '' : ' · listen only'}</div>
        <GraphThumb clip={leadClip(sh)} />
      </button>)}
    </div>
  )
}

/** One shape: Dwij's clips of it, each with a play button and his playhead, then the search (children) or why there
 *  is none. Remount it per shape (key) so a clip never plays on under another shape's name. */
export function NamedPanel({ shape, credit, searchedWhere, children }: { shape: NamedShape; credit: string; searchedWhere: string; children?: ReactNode }) {
  const [now, setNow] = useState<{ n: number; frac: number } | null>(null)
  const [err, setErr] = useState<string | null>(null)
  const [found, setFound] = useState(false)
  const audio = useRef<HTMLAudioElement | null>(null)
  const raf = useRef(0)
  const stop = () => {
    cancelAnimationFrame(raf.current)
    const a = audio.current
    audio.current = null
    if (a) { a.onended = null; a.onerror = null; a.pause() }
    setNow(null)
  }
  useEffect(() => stop, [])
  const play = (c: NamedClip) => {
    const same = now?.n === c.n
    stop()
    if (same) return                                   // the playing clip's button stops it
    setErr(null)
    const a = new Audio(dwij(c.sound))                 // a media element: the iPhone ring switch does not mute it
    a.setAttribute('playsinline', '')
    audio.current = a
    setNow({ n: c.n, frac: 0 })
    const tick = () => {
      const d = Number.isFinite(a.duration) && a.duration > 0 ? a.duration : c.sound_s
      setNow({ n: c.n, frac: Math.min(1, a.currentTime / d) })
      raf.current = requestAnimationFrame(tick)
    }
    a.onended = () => { if (audio.current === a) stop() }
    a.onerror = () => { if (audio.current === a) { stop(); setErr(`${c.title} did not load: try again`) } }
    a.play().then(() => { if (audio.current === a) raf.current = requestAnimationFrame(tick) },
      e => { if (audio.current === a) { stop(); setErr(`${c.title} did not play (${e instanceof Error ? e.message : String(e)})`) } })
  }
  // the answer to "Find more like this" sits under the clips: bring it into view, and tell the tour a seed is open
  useEffect(() => {
    if (!found || !shape.seed) return
    tourSignal('seed')
    const t = window.setTimeout(() => document.querySelector('[data-testid="seed-summary"]')?.scrollIntoView({ behavior: 'smooth', block: 'start' }), 80)
    return () => window.clearTimeout(t)
  }, [found, shape.seed])
  const lead = shape.seed ? leadClip(shape) : null
  return (
    <div className="named-wrap">
      <div className="card named-panel" data-testid="named-panel">
        <h3>{shape.name}</h3>
        <p className="named-blurb">{shape.blurb}</p>
        <div className="named-clips">
          {shape.clips.map(c => {
            const on = now?.n === c.n
            return <figure key={c.n} className={`named-clip${on ? ' on' : ''}`}>
              <div className="named-graph">
                <img src={dwij(c.graph)} alt={`${c.title}: Dwij's graph`} draggable={false} />
                {on && now && <div className="named-playhead" style={{ left: `${c.frame.left + c.frame.width * now.frac}%`, top: `${c.frame.top}%`, bottom: `${c.frame.bottom}%` }} />}
              </div>
              <figcaption>
                <button className={`btn small listen-btn${on ? ' on' : ''}`} onClick={() => play(c)} data-testid={`clip-play-${String(c.n).padStart(2, '0')}`}>
                  {on ? 'Stop' : 'Listen'}</button>
                <span><b>{c.title}</b>. {c.length} of signal played in {c.sound_s} seconds, {c.speed}× faster than real time.
                  <span className="muted"> {c.where}.</span></span>
              </figcaption>
            </figure>
          })}
        </div>
        {err && <p className="error-line small" data-testid="named-error">{err}</p>}
        <div className="named-foot">
          {shape.seed && !found && <button className="btn primary" onClick={() => setFound(true)} data-testid="named-find">Find more like this</button>}
          {shape.seed && lead && <span className="muted small" data-testid="named-note">{found ? 'Searched' : 'Searches'} {searchedWhere} for the shape in the clip of {lead.length}{found ? ', with the same search as a marked stretch. The matches are below.' : '.'}</span>}
          {!shape.seed && <p className="hint" data-testid="named-why">{shape.why_no_search}</p>}
        </div>
        <p className="named-credit muted small">{credit}</p>
      </div>
      {found && children}
    </div>
  )
}
