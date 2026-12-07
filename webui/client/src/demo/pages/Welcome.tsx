/* The welcome screen: what MycoWave is in one sentence, the recordings, and the ways in: the tour, exploring, and
   three one-tap shortcuts to what nothing else offers (7 Dec): hear a mushroom's heartbeat, draw a shape and find it,
   see the heartbeat's two kinds of beat. */
import type { CSSProperties } from 'react'
import { Trace } from '../charts'
import { armAudio } from '../sound'
import { defaultThread, go, useDemo } from '../store'
import { startTour } from '../tour'

export function WelcomePage() {
  const { m, reset, set } = useDemo()
  return (
    <div className="page-body welcome">
      <div className="hero card">
        <h1>Myco<span>Wave</span></h1>
        <p className="lede">Mushrooms talk in electrical spikes. MycoWave finds them in days of recordings, sorts them into
          families, and lets you search for more like any one you pick.</p>
        <div className="hero-actions">
          <button className="btn primary big" data-testid="tour-start" onClick={() => { reset(); startTour(); go('explore') }}>Take the 3-minute tour</button>
          <button className="btn big" data-testid="explore-free" onClick={() => go('explore')}>Explore on my own</button>
        </div>
        <div className="jumps">
          <span className="muted">Or go straight to:</span>
          <button className="jump" data-testid="jump-hear" onClick={() => {
            armAudio()                         // the sound starts on the next page, from this tap
            const d = defaultThread(m)
            set({ slice: d.slice, view: d.view, span: null, autoOn: true })
            go('explore')
          }}>
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round"><path d="M3 18v-6a9 9 0 0 1 18 0v6" /><path d="M21 19a2 2 0 0 1-2 2h-1v-6h3zM3 19a2 2 0 0 0 2 2h1v-6H3z" /></svg>
            Hear a mushroom's heartbeat</button>
          <button className="jump" data-testid="jump-draw" onClick={() => { set({ seed: 'sketch' }); go('seed') }}>
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M12 20h9" /><path d="M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4z" /></svg>
            Draw a shape, find it in a mushroom</button>
          <button className="jump" data-testid="jump-beats" onClick={() => { set({ openTrain: 'rhythm' }); go('library') }}>
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round"><path d="M3 12h3l2-6 3 12 3-9 2 3h5" /></svg>
            The heartbeat's two kinds of beat</button>
        </div>
      </div>
      <div className="species" style={{ '--n': m.datasets.length } as CSSProperties}>
        {m.datasets.map(d => {
          const s = m.slices.find(x => x.dataset === d.key)!
          return (
            <div key={d.key} className="card sp-card">
              <div className="sp-head"><b>{d.name}</b> <i>{d.latin}</i></div>
              <Trace sid={s.id} fs={s.fs} a={0} b={s.n} height={70} axis={false} color="#4f7dbd" />
              <p>{d.blurb}</p>
              <div className="muted small">{d.channels.length} electrodes · 24 hours</div>
            </div>
          )
        })}
      </div>
    </div>
  )
}
