/* Hear it (7 Dec): a stretch of recording played as sound, many times faster than life. A soft tone follows the
   voltage (higher voltage, higher pitch) and every drop is a short "tock", louder the deeper it is. Regular trains
   sound like a heartbeat; bursty ones stumble. Plain Web Audio: nothing to load, works offline, and the context is
   made inside the click (browsers only allow sound that a tap started). */

/** at: 0..1 through the stretch; depth: 0..1; pitch: the tock's starting frequency (Hz), e.g. high for a thin drop
 *  and low for a wide one, so a train's alternation can be heard */
export type SoundEvent = { at: number; depth: number; pitch?: number }

type Ctx = typeof AudioContext

/** How long a stretch plays: about 4 s an hour, at least 6 s and at most 24 s. */
export function playSeconds(hours: number): number {
  return Math.max(6, Math.min(24, hours * 4))
}

/** The audio context, made and resumed right inside the tap (iPad Safari allows sound only from the tap's own call,
 *  not after a fetch). Null where the browser has no Web Audio. */
export function audioContext(): AudioContext | null {
  const AC: Ctx | undefined = window.AudioContext ?? (window as unknown as { webkitAudioContext?: Ctx }).webkitAudioContext
  if (!AC) return null
  const ctx = new AC()
  void ctx.resume()
  return ctx
}

let armed: AudioContext | null = null

/** A tap that leads to sound on the next page (the welcome screen's "Hear the heartbeat"): the context is made inside
 *  that tap and handed to the page that plays. */
export function armAudio() {
  if (armed) void armed.close()
  armed = audioContext()
}

export function takeArmedAudio(): AudioContext | null {
  const c = armed
  armed = null
  return c
}

/** Play `curve` (0..1, any length) as a tone and `events` as tocks over `seconds`; returns a stop function. `onTick`
 *  is called every frame with how far it has played (0..1); `onEnd` once, when it stops for any reason. */
export function play(ctx: AudioContext, curve: number[], events: SoundEvent[], seconds: number,
  onTick: (frac: number) => void, onEnd: () => void): () => void {
  const master = ctx.createGain()
  master.gain.value = 0.9
  master.connect(ctx.destination)
  const t0 = ctx.currentTime + 0.12
  // the tone: the voltage as pitch, quiet, under the tocks
  if (curve.length >= 2) {
    const tone = ctx.createOscillator()
    tone.type = 'triangle'
    const f = new Float32Array(curve.map(v => 140 + 260 * Math.max(0, Math.min(1, v))))
    tone.frequency.setValueAtTime(f[0], t0)
    tone.frequency.setValueCurveAtTime(f, t0, seconds)
    const g = ctx.createGain()
    g.gain.setValueAtTime(0, t0)
    g.gain.linearRampToValueAtTime(0.05, t0 + 0.3)
    g.gain.setValueAtTime(0.05, t0 + seconds - 0.3)
    g.gain.linearRampToValueAtTime(0, t0 + seconds)
    tone.connect(g).connect(master)
    tone.start(t0)
    tone.stop(t0 + seconds + 0.05)
  }
  // a tock per drop: a quick downward chirp, its loudness the drop's depth
  for (const e of events) {
    if (e.at < 0 || e.at > 1) continue
    const t = t0 + e.at * seconds
    const o = ctx.createOscillator()
    o.type = 'sine'
    const f0 = e.pitch ?? 900
    o.frequency.setValueAtTime(f0, t)
    o.frequency.exponentialRampToValueAtTime(f0 / 5, t + 0.12)
    const g = ctx.createGain()
    const peak = 0.08 + 0.32 * Math.max(0, Math.min(1, e.depth))
    g.gain.setValueAtTime(0.0001, t)
    g.gain.exponentialRampToValueAtTime(peak, t + 0.006)
    g.gain.exponentialRampToValueAtTime(0.0001, t + 0.22)
    o.connect(g).connect(master)
    o.start(t)
    o.stop(t + 0.25)
  }
  let raf = 0
  let done = false
  const stop = () => {
    if (done) return
    done = true
    cancelAnimationFrame(raf)
    try { master.gain.setTargetAtTime(0, ctx.currentTime, 0.02) } catch { /* closing anyway */ }
    window.setTimeout(() => { void ctx.close() }, 120)
    onEnd()
  }
  const tick = () => {
    const frac = (ctx.currentTime - t0) / seconds
    if (frac >= 1) { onTick(1); stop(); return }
    onTick(Math.max(0, frac))
    raf = requestAnimationFrame(tick)
  }
  raf = requestAnimationFrame(tick)
  return stop
}
