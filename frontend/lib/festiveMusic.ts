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
const RATE = 22050;

export function toWav(song: Song): Blob {
  const notes = song.notes.split(" ").map((t) => {
    const m = t.match(/^([A-G])([#b]?)(\d)(?::(.+))?$/)!;
    const semi = SEMI[m[1]] + (m[2] === "#" ? 1 : m[2] === "b" ? -1 : 0) + 12 * (+m[3] - 4);
    return { f: 440 * 2 ** (semi / 12), n: Math.round((+(m[4] || 1) * 60 / song.bpm) * RATE) };
  });
  const length = notes.reduce((a, x) => a + x.n, RATE);
  const view = new DataView(new ArrayBuffer(44 + length * 2)), data = new Float32Array(length);
  let at = 0;
  for (const { f, n } of notes) {
    const w = (2 * Math.PI * f) / RATE;
    for (let i = 0; i < n + RATE / 3 && at + i < length; i++) {  // the bell rings a little into the next note
      const env = Math.min(1, i / 200) * Math.exp(-i / (RATE * 0.45)) * Math.min(1, (n + RATE / 3 - i) / 600);
      data[at + i] += env * (0.32 * Math.sin(w * i) + 0.1 * Math.sin(2 * w * i) + 0.05 * Math.sin(3 * w * i) + 0.09 * Math.sin(0.5 * w * i));
    }
    at += n;
  }
  const text = (o: number, t: string) => [...t].forEach((c, i) => view.setUint8(o + i, c.charCodeAt(0)));
  text(0, "RIFF"); view.setUint32(4, 36 + length * 2, true); text(8, "WAVEfmt ");
  view.setUint32(16, 16, true); view.setUint16(20, 1, true); view.setUint16(22, 1, true);
  view.setUint32(24, RATE, true); view.setUint32(28, RATE * 2, true); view.setUint16(32, 2, true); view.setUint16(34, 16, true);
  text(36, "data"); view.setUint32(40, length * 2, true);
  for (let i = 0; i < length; i++) view.setInt16(44 + i * 2, Math.max(-1, Math.min(1, data[i])) * 32767, true);
  return new Blob([view.buffer], { type: "audio/wav" });
}
