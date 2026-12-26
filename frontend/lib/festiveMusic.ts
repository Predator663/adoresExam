/** Holiday songs: public-domain melodies, turned into WAV in the browser (no files to host, works offline, keeps playing in the background). */
export type Song = { title: string; bpm: number; notes: string };
const s = (title: string, bpm: number, notes: string): Song => ({ title, bpm, notes });

const jingle = s("Jingle Bells", 180, "E5 E5 E5:2 E5 E5 E5:2 E5 G5 C5:1.5 D5:.5 E5:4 F5 F5 F5:1.5 F5:.5 F5 E5 E5 E5:.5 E5:.5 E5 D5 D5 E5 D5:2 G5:2 E5 E5 E5:2 E5 E5 E5:2 E5 G5 C5:1.5 D5:.5 E5:4 F5 F5 F5:1.5 F5:.5 F5 E5 E5 E5:.5 E5:.5 G5 G5 F5 D5 C5:4");
const wish = s("We Wish You a Merry Christmas", 150, "G4 C5 C5:.5 D5:.5 C5:.5 B4:.5 A4 A4 A4 D5 D5:.5 E5:.5 D5:.5 C5:.5 B4 G4 G4 E5 E5:.5 F5:.5 E5:.5 D5:.5 C5 A4 G4:.5 G4:.5 A4 D5 B4 C5:3");
const deck = s("Deck the Halls", 140, "G5:1.5 F5:.5 E5 D5 C5 D5 E5 C5 D5:.5 E5:.5 F5:.5 D5:.5 E5:1.5 D5:.5 C5 B4 C5:2 G5:1.5 F5:.5 E5 D5 C5 D5 E5 C5 D5:.5 E5:.5 F5:.5 D5:.5 E5:1.5 D5:.5 C5 B4 C5:2 D5:1.5 E5:.5 F5 D5 E5:1.5 F5:.5 G5 D5 E5:.5 F#5:.5 G5 A5:.5 B5:.5 C6 B5 A5 G5:2 G5:1.5 F5:.5 E5 D5 C5 D5 E5 C5 A5:.5 A5:.5 A5:.5 A5:.5 G5:1.5 F5:.5 E5 D5 C5:2");
const joy = s("Joy to the World", 110, "C5:2 B4:1.5 A4:.5 G4:3 F4 E4:2 D4:2 C4:3 G4 A4:3 A4 B4:3 B4 C5:4");
const ode = s("Ode to Joy", 120, "E4 E4 F4 G4 G4 F4 E4 D4 C4 C4 D4 E4 E4:1.5 D4:.5 D4:2 E4 E4 F4 G4 G4 F4 E4 D4 C4 C4 D4 E4 D4:1.5 C4:.5 C4:2");
const auld = s("Auld Lang Syne", 100, "C4 F4:1.5 F4:.5 F4 A4 G4:1.5 F4:.5 G4 A4 F4:1.5 F4:.5 A4 C5 D5:3 D5 C5:1.5 A4:.5 A4 F4 G4:1.5 F4:.5 G4 A4 F4:1.5 D4:.5 D4 C4 F4:4");
const jolly = s("For He’s a Jolly Good Fellow", 160, "C4 E4:2 E4 E4 D4 E4 F4:2 E4 E4 D4:2 D4 D4 C4 D4 E4:3 C4:2 D4 E4:2 E4 E4 D4 E4 F4:2 A4 G4:2 G4 F4 D4 B3 C4:4");

export const PLAYLISTS = {
  christmas: [jingle, wish, deck,
    s("Silent Night", 100, "G4:1.5 A4:.5 G4 E4:3 G4:1.5 A4:.5 G4 E4:3 D5:2 D5 B4:3 C5:2 C5 G4:3 A4:2 A4 C5:1.5 B4:.5 A4 G4:1.5 A4:.5 G4 E4:3 A4:2 A4 C5:1.5 B4:.5 A4 G4:1.5 A4:.5 G4 E4:3 D5:2 D5 F5:1.5 D5:.5 B4 C5:3 E5:3 C5 G4 E4 G4:1.5 F4:.5 D4 C4:4"),
    joy,
    s("O Christmas Tree", 100, "C4 F4:.75 F4:.25 F4:2 G4 A4:.75 A4:.25 A4:2 A4 G4 A4 Bb4:2 E4:2 G4:2 F4:3"),
    s("Jolly Old Saint Nicholas", 150, "B4 B4 B4 B4 A4 A4 A4:2 G4 G4 G4 G4 B4:4 E4 E4 E4 E4 D4 D4 G4:2 A4 G4 A4 B4 A4:4 B4 B4 B4 B4 A4 A4 A4:2 G4 G4 G4 G4 B4:4 E4 E4 E4 E4 D4 D4 G4:2 A4 G4 A4 B4 G4:4"),
    s("Hark! The Herald Angels Sing", 110, "G4 C5 C5:1.5 B4:.5 C5 E5 E5 D5:2 G5 G5 G5:1.5 F5:.5 E5 D5 E5:2 G4 C5 C5:1.5 B4:.5 C5 E5 E5 D5:2 G5 D5 D5:1.5 B4:.5 B4 A4 G4:2"),
    s("The First Noel", 100, "E4:.5 D4:.5 C4:1.5 D4:.5 E4:.5 F4:.5 G4:2 A4:.5 B4:.5 C5 B4 A4 G4:2 A4:.5 B4:.5 C5 B4 A4 G4 A4 B4 C5 G4 F4 E4:3"),
  ],
  newyear: [auld, deck, ode, wish, jolly, joy, jingle],
};

const SEMI: Record<string, number> = { C: -9, D: -7, E: -5, F: -4, G: -2, A: 0, B: 2 };
const RATE = 16000;
export const MIN_SECONDS = 120;
/** Each verse gets the next sound, so a two-minute song keeps changing. [octave, then the level of each overtone: below, main, 2x, 3x, 4x] */
const VOICES = [
  { octave: 0, mix: [0.08, 0.32, 0.1, 0.05, 0], decay: 0.45 },  // bells
  { octave: 1, mix: [0, 0.24, 0.02, 0, 0.07], decay: 0.3 },     // music box
  { octave: 0, mix: [0.14, 0.26, 0.04, 0.09, 0], decay: 1.1 },  // warm organ
  { octave: -1, mix: [0.05, 0.3, 0.16, 0.06, 0.04], decay: 0.6 },  // low chimes
];

export function toWav(song: Song): Blob {
  const notes = song.notes.split(" ").map((t) => {
    const m = t.match(/^([A-G])([#b]?)(\d)(?::(.+))?$/)!;
    const semi = SEMI[m[1]] + (m[2] === "#" ? 1 : m[2] === "b" ? -1 : 0) + 12 * (+m[3] - 4);
    return { f: 440 * 2 ** (semi / 12), n: Math.round((+(m[4] || 1) * 60 / song.bpm) * RATE) };
  });
  const verse = notes.reduce((a, x) => a + x.n, 0), breath = RATE / 2;
  const verses = Math.ceil((MIN_SECONDS * RATE) / (verse + breath));
  const length = verses * (verse + breath) + RATE;
  const data = new Float32Array(length);
  const made = new Map<string, Float32Array>();  // each different note is calculated once, then copied: fast on small phones
  const tone = (f: number, n: number, v: number) => {
    const key = `${f}:${n}:${v}`;
    let t = made.get(key);
    if (!t) {
      const { mix, decay, octave } = VOICES[v], w = (2 * Math.PI * f * 2 ** octave) / RATE, size = n + Math.round(RATE / 3);
      t = new Float32Array(size);
      for (let i = 0; i < size; i++) {
        const env = Math.min(1, i / 150) * Math.exp(-i / (RATE * decay)) * Math.min(1, (size - i) / 450);
        t[i] = env * (mix[0] * Math.sin(0.5 * w * i) + mix[1] * Math.sin(w * i) + mix[2] * Math.sin(2 * w * i) + mix[3] * Math.sin(3 * w * i) + mix[4] * Math.sin(4 * w * i));
      }
      made.set(key, t);
    }
    return t;
  };
  let at = 0;
  for (let verseNo = 0; verseNo < verses; verseNo++) {
    for (const { f, n } of notes) {
      const t = tone(f, n, verseNo % VOICES.length);
      for (let i = 0; i < t.length && at + i < length; i++) data[at + i] += t[i];
      at += n;
    }
    at += breath;
  }
  const view = new DataView(new ArrayBuffer(44 + length * 2));
  const text = (o: number, t: string) => [...t].forEach((c, i) => view.setUint8(o + i, c.charCodeAt(0)));
  text(0, "RIFF"); view.setUint32(4, 36 + length * 2, true); text(8, "WAVEfmt ");
  view.setUint32(16, 16, true); view.setUint16(20, 1, true); view.setUint16(22, 1, true);
  view.setUint32(24, RATE, true); view.setUint32(28, RATE * 2, true); view.setUint16(32, 2, true); view.setUint16(34, 16, true);
  text(36, "data"); view.setUint32(40, length * 2, true);
  const pcm = new Int16Array(view.buffer, 44);  // every phone and browser in use is little-endian
  for (let i = 0; i < length; i++) pcm[i] = Math.max(-1, Math.min(1, data[i])) * 32767;
  return new Blob([view.buffer], { type: "audio/wav" });
}
