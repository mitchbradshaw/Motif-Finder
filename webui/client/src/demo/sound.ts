/* Listen (10 Dec, the researcher: match the sonification and the output of Dwij's website). A stretch plays the way
   Dwij's MycoKit listen pages play their graphs (github.com/Dwij612/fungikit-website, listen/): one soft organ tone
   whose note follows the voltage. The stretch's lowest sample plays A4 and its highest F♯6, with the ten notes of the
   A major pentatonic between them (A B C♯ E F♯, twice). The tone takes 20 notes a second of sound, each the mean of
   its share of the samples. It glides into each new note (30 ms) and fades in and out over 0.3 s. Under an hour plays
   in 20 s, up to four hours in 40 s, longer in 45 s.

   Measured against his twelve clips (docs/neurips_demo/DECISIONS.md "2026-12-10"): from the same stretches of data
   this plays the notes his clips settle on 95-99% of the time. The rest is our 1 Hz copy against his 10 Hz file. It
   has the same four partials at the same loudness. His study pages' live player is different: a triangle tone scaled
   over the 2nd to 98th percentile. The listen pages are the output a visitor can now hear beside the demo's own.

   The context is made inside the tap: browsers allow only sound a tap started. On an iPhone or iPad the ring switch
   mutes web sound unless the page says it plays media (audioSession, Safari 16.4+) or plays a clip from the tap
   (older iOS). Both are Dwij's fix, from his sound.js. */

export const PENTA = [0, 2, 4, 7, 9]
export const ROOT_MIDI = 69                  // A4
export const STEPS = 10                      // two octaves of the pentatonic: A4 ... F♯6
export const CONTROL_HZ = 20                 // notes a second of sound
export const GLIDE_S = 0.03                  // the glide's time constant into a new note
export const FADE_S = 0.3
export const PARTIALS = [1, 0.35, 0.15, 0.06]   // harmonics 1-4 of his "soft organ", in sine phase
export const LEVEL = 0.571                   // his clips' peak, of full scale
const FLAT_MV = 0.05                         // his flat guard: a stretch narrower than this is widened around itself

/** How long a stretch plays, as his clips do: 16.8 min in 20 s, 2.5 h in 40 s, 9-19 h in 45 s. */
export function playSeconds(hours: number): number {
  return hours < 1 ? 20 : hours <= 4.001 ? 40 : 45
}

/** How many notes: 20 a second of sound, never fewer than 240 (his listen.js). */
export function controlPoints(seconds: number): number {
  return Math.max(240, Math.ceil(seconds * CONTROL_HZ))
}

/** A value's step on the scale lo..hi: 0 (A4) to STEPS-1 (F♯6), rounded half up, clamped. */
export function stepFor(v: number, lo: number, hi: number): number {
  const s = Math.round(((v - lo) / ((hi - lo) || 1)) * (STEPS - 1))
  return Math.max(0, Math.min(STEPS - 1, s))
}

export function midiOf(step: number): number {
  return ROOT_MIDI + PENTA[step % 5] + 12 * Math.floor(step / 5)
}

export function freqOf(midi: number): number {
  return 440 * 2 ** ((midi - 69) / 12)
}

/** The notes (Hz) for a stretch's values on the scale from its lowest sample (lo) to its highest (hi). */
export function noteFreqs(values: number[], lo: number, hi: number): number[] {
  if (hi - lo < FLAT_MV) { const c = (lo + hi) / 2; lo = c - FLAT_MV / 2; hi = c + FLAT_MV / 2 }
  return values.map(v => freqOf(midiOf(stepFor(v, lo, hi))))
}

/** The gain that brings the four partials' peak to his level. */
export function toneGain(): number {
  let peak = 0
  for (let i = 0; i < 8192; i++) {
    const p = (2 * Math.PI * i) / 8192
    let y = 0
    PARTIALS.forEach((a, k) => { y += a * Math.sin((k + 1) * p) })
    peak = Math.max(peak, Math.abs(y))
  }
  return LEVEL / peak
}

type Ctx = typeof AudioContext

let keepAlive: HTMLAudioElement | null = null

/** Half a second of silence as a WAV, for the older-iOS fix (a playing media element makes the page's sound media). */
function silentWav(): string {
  const n = 4000
  const buf = new Uint8Array(44 + n).fill(128)
  const str = (o: number, s: string) => { for (let i = 0; i < s.length; i++) buf[o + i] = s.charCodeAt(i) }
  const u = (o: number, v: number, bytes: number) => { for (let i = 0; i < bytes; i++) buf[o + i] = (v >>> (8 * i)) & 255 }
  str(0, 'RIFF'); u(4, 36 + n, 4); str(8, 'WAVE'); str(12, 'fmt '); u(16, 16, 4); u(20, 1, 2); u(22, 1, 2)
  u(24, 8000, 4); u(28, 8000, 4); u(32, 1, 2); u(34, 8, 2); str(36, 'data'); u(40, n, 4)
  let s = ''
  for (const b of buf) s += String.fromCharCode(b)
  return 'data:audio/wav;base64,' + btoa(s)
}

/** Inside the tap: tell iOS this page plays media, so the ring switch does not mute it (Dwij's sound.js). */
function asMedia() {
  try {
    const session = (navigator as unknown as { audioSession?: { type: string } }).audioSession
    if (session) session.type = 'playback'
  } catch { /* not supported: the silent clip below does the job */ }
  try {
    if (!keepAlive) {
      keepAlive = new Audio(silentWav())
      keepAlive.loop = true
      keepAlive.setAttribute('playsinline', '')
    }
    void keepAlive.play().catch(() => { /* a browser that refuses it needs no fix */ })
  } catch { /* no media elements: nothing to keep alive */ }
}

/** The audio context, made and resumed right inside the tap (iPad Safari allows sound only from the tap's own call,
 *  not after a fetch). Null where the browser has no Web Audio. */
export function audioContext(): AudioContext | null {
  const AC: Ctx | undefined = window.AudioContext ?? (window as unknown as { webkitAudioContext?: Ctx }).webkitAudioContext
  if (!AC) return null
  asMedia()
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

/** Play the notes `freqs` (Hz, CONTROL_HZ a second) over `seconds` as Dwij's tone; returns a stop function. `onTick`
 *  is called every frame with how far it has played (0..1); `onEnd` once, when it stops for any reason. */
export function play(ctx: AudioContext, freqs: number[], seconds: number,
  onTick: (frac: number) => void, onEnd: () => void): () => void {
  const master = ctx.createGain()
  master.gain.value = 1
  master.connect(ctx.destination)
  const t0 = ctx.currentTime + 0.12
  const n = freqs.length
  const osc = ctx.createOscillator()
  const real = new Float32Array(PARTIALS.length + 1)
  const imag = new Float32Array(PARTIALS.length + 1)
  PARTIALS.forEach((a, k) => { imag[k + 1] = a })
  osc.setPeriodicWave(ctx.createPeriodicWave(real, imag, { disableNormalization: true }))
  if (n) {
    osc.frequency.setValueAtTime(freqs[0], t0)
    for (let k = 1; k < n; k++) {
      if (freqs[k] !== freqs[k - 1]) osc.frequency.setTargetAtTime(freqs[k], t0 + (k * seconds) / n, GLIDE_S)
    }
  }
  const top = toneGain()
  const g = ctx.createGain()
  g.gain.setValueAtTime(0, t0)
  g.gain.linearRampToValueAtTime(top, t0 + FADE_S)
  g.gain.setValueAtTime(top, t0 + seconds - FADE_S)
  g.gain.linearRampToValueAtTime(0, t0 + seconds)
  osc.connect(g).connect(master)
  osc.start(t0)
  osc.stop(t0 + seconds + 0.05)
  let raf = 0
  let done = false
  const stop = () => {
    if (done) return
    done = true
    cancelAnimationFrame(raf)
    try { master.gain.setTargetAtTime(0, ctx.currentTime, 0.02) } catch { /* closing anyway */ }
    window.setTimeout(() => { void ctx.close() }, 120)
    keepAlive?.pause()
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
