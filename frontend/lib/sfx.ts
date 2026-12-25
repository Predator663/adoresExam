/** Small sound effects made with the phone's own sound chip (no files to download). They respect the student's Sound switch
 *  (the same "amani_sound" choice the exam screen uses) and stay quiet and short. Browsers allow sound only after a tap or click,
 *  which is always the case here because every effect starts from a finger or mouse action. */
let ctx: AudioContext | null = null;
export const hapticsOn = () => { try { return localStorage.getItem("amani_haptics") !== "off"; } catch { return true; } };
export const soundOn = () => { try { return localStorage.getItem("amani_sound") !== "off"; } catch { return true; } };

function ac(): AudioContext | null {
  try {
    const Ctx = window.AudioContext || (window as any).webkitAudioContext;
    if (!Ctx) return null;
    ctx = ctx || new Ctx();
    if (ctx.state === "suspended") ctx.resume();
    return ctx;
  } catch { return null; }
}
function tone(freq: number, dur: number, vol: number, opts: { to?: number; type?: OscillatorType; at?: number } = {}) {
  const a = ac();
  if (!a) return;
  const t0 = a.currentTime + (opts.at || 0), osc = a.createOscillator(), gain = a.createGain();
  osc.type = opts.type || "sine";
  osc.frequency.setValueAtTime(freq, t0);
  if (opts.to) osc.frequency.exponentialRampToValueAtTime(opts.to, t0 + dur);
  gain.gain.setValueAtTime(0.0001, t0);
  gain.gain.exponentialRampToValueAtTime(vol, t0 + 0.012);
  gain.gain.exponentialRampToValueAtTime(0.0001, t0 + dur);
  osc.connect(gain).connect(a.destination);
  osc.start(t0); osc.stop(t0 + dur + 0.02);
}
const buzz = (ms: number) => { try { if (hapticsOn()) navigator.vibrate?.(ms); } catch { /* not on every phone */ } };

export const sfx = {
  /** any ordinary tap: a barely-there tick of the phone (no sound, so it never gets annoying) */
  tap() { buzz(4); },
  /** an item is picked up: a soft rising "pop" */
  pick() { buzz(10); if (soundOn()) { tone(420, 0.09, 0.07, { to: 700 }); tone(840, 0.05, 0.03, { at: 0.03, type: "triangle" }); } },
  /** the item passes another one: a tiny tick */
  tick() { buzz(5); if (soundOn()) tone(1000, 0.035, 0.04, { type: "triangle" }); },
  /** a word snaps into its blank: a short, bright "click-chime" */
  snap() { buzz(16); if (soundOn()) { tone(260, 0.07, 0.09, { to: 140 }); tone(784, 0.12, 0.06, { at: 0.04 }); tone(1175, 0.18, 0.045, { at: 0.09, type: "triangle" }); } },
  /** a word leaves a blank and goes back to the bank: a soft downward whoosh */
  back() { buzz(8); if (soundOn()) tone(620, 0.12, 0.05, { to: 260, type: "triangle" }); },
  /** every blank is filled: a little rising run of notes */
  done() { buzz(24); if (soundOn()) [523, 659, 784, 1047].forEach((f, i) => tone(f, 0.16, 0.05, { at: i * 0.07, type: "triangle" })); },
  /** a question's time ran out: two falling notes */
  timeup() { try { if (hapticsOn()) navigator.vibrate?.([120, 60, 120]); } catch { /* ignore */ } if (soundOn()) { tone(660, 0.16, 0.07, { type: "triangle" }); tone(440, 0.28, 0.07, { at: 0.16, type: "triangle" }); } },
  /** the item is put down: a soft thud and two bright notes */
  drop() { buzz(14); if (soundOn()) { tone(170, 0.13, 0.11, { to: 80 }); tone(660, 0.12, 0.05, { at: 0.05 }); tone(990, 0.2, 0.04, { at: 0.1 }); } },
};

/** Motion and buzzing are skipped when the student turned Reduce motion on (in the app or on the phone) or the Vibration switch off. */
export const motionOk = () => { try { return !document.documentElement.classList.contains("reduce-motion") && !window.matchMedia?.("(prefers-reduced-motion: reduce)").matches; } catch { return true; } };
const vib = (pattern: number | number[]) => { try { if (hapticsOn() && motionOk()) navigator.vibrate?.(pattern); } catch { /* not on every phone */ } };

/** The big reward moments (level up, new badge, streak): heavy and loud on purpose, but each still obeys the Sound and Vibration switches. */
export const reward = {
  /** the title slams onto the screen: a hard multi-hit buzz, a deep boom and a rising power chord */
  slam() {
    vib([110, 40, 110, 40, 300]);
    if (soundOn()) { tone(120, 0.55, 0.18, { to: 40 }); tone(240, 0.4, 0.09, { to: 120 }); [392, 523, 659, 784, 1047].forEach((f, i) => tone(f, 0.3, 0.06, { at: 0.12 + i * 0.07, type: "sawtooth" })); }
  },
  /** one star lands: a sharp tick that climbs higher with each star */
  star(n: number) {
    vib([60, 25, 60]);
    if (soundOn()) { tone(660 + n * 180, 0.22, 0.09, { type: "triangle" }); tone(1320 + n * 240, 0.32, 0.045, { at: 0.05 }); }
  },
  /** all stars are in: a short victory run */
  finish() {
    vib([40, 30, 40, 30, 160]);
    if (soundOn()) [523, 659, 784, 1047, 1319].forEach((f, i) => tone(f, 0.2, 0.06, { at: i * 0.08, type: "triangle" }));
  },
};
