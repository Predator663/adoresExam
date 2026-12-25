"use client";
/** School-wide holiday theme (Staff > Settings). Never drawn on exam screens. */
import { usePathname } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import { api } from "@/lib/api";
import { isProctoring } from "@/lib/proctor";
import { useSession } from "@/lib/session";
import "./festive.css";

type Mode = "christmas" | "newyear";
const COLORS = ["#ffd166", "#ff5d5d", "#4ade80", "#7dd3fc", "#ffffff"];
const WISHES: Record<Mode, string[]> = {
  christmas: ["{n}, may your Christmas be as bright as your mind.", "{n}, you worked hard this year. Rest, laugh and enjoy every moment.", "{n}, may your home be full of peace, good food and people who love you.", "{n}, the best gift this school has is a student like you."],
  newyear: ["{n}, {y} is a clean page. Write something brave on it.", "{n}, may every subject you found hard become your strength in {y}.", "{n}, small steps every day will take you very far in {y}.", "{n}, we believe in you. Make {y} your year."],
};
// public-domain melodies, played by the browser: note[:beats]
const SONGS: Record<Mode, string[]> = {
  christmas: ["E5 E5 E5:2 E5 E5 E5:2 E5 G5 C5 D5 E5:4 F5 F5 F5 F5 F5 E5 E5 E5 E5 D5 D5 E5 D5:2 G5:2",
    "G4 C5 C5:.5 D5:.5 C5:.5 B4:.5 A4 A4 A4 D5 D5:.5 E5:.5 D5:.5 C5:.5 B4 G4 G4 E5 E5:.5 F5:.5 E5:.5 D5:.5 C5 A4 G4:.5 G4:.5 A4 D5 B4 C5:3"],
  newyear: ["C4 F4:1.5 F4:.5 F4 A4 G4:1.5 F4:.5 G4 A4 F4:1.5 F4:.5 A4 C5 D5:3 D5 C5:1.5 A4:.5 A4 F4 G4:1.5 F4:.5 G4 A4 F4:1.5 D4:.5 D4 C4 F4:3"],
};
const SEMI: Record<string, number> = { C: -9, D: -7, E: -5, F: -4, G: -2, A: 0, B: 2 };

function play(song: string, done: () => void) {
  const ac = new AudioContext();
  let t = ac.currentTime + 0.1;
  for (const token of song.split(" ")) {
    const [n, b = "1"] = token.split(":"), len = Number(b) * 0.34;
    const f = 440 * 2 ** ((SEMI[n[0]] + 12 * (Number(n[1]) - 4)) / 12);
    for (const [mult, vol] of [[1, 0.18], [2, 0.05]]) {  // bell: note plus a soft octave
      const o = ac.createOscillator(), g = ac.createGain();
      o.type = "triangle"; o.frequency.value = f * mult;
      g.gain.setValueAtTime(vol, t); g.gain.exponentialRampToValueAtTime(0.001, t + len);
      o.connect(g).connect(ac.destination); o.start(t); o.stop(t + len);
    }
    t += len;
  }
  const id = setTimeout(done, (t - ac.currentTime) * 1000);
  return () => { clearTimeout(id); ac.close(); };
}

const still = () => document.documentElement.classList.contains("reduce-motion") || matchMedia("(prefers-reduced-motion: reduce)").matches;

/** One canvas engine: "sky" = 3D snow or fireworks plus tap bursts; "tree" = rotating 3D light tree / globe. */
function Scene({ mode, tree }: { mode: Mode; tree?: boolean }) {
  const ref = useRef<HTMLCanvasElement>(null);
  useEffect(() => {
    const c = ref.current!, g = c.getContext("2d")!;
    if (still() && !tree) return;
    let W = 0, H = 0, raf = 0, frame = 0, px = 0, slow = 0, last = 0;
    const size = () => { const d = Math.min(devicePixelRatio || 1, 1.5); W = c.clientWidth; H = c.clientHeight; c.width = W * d; c.height = H * d; g.setTransform(d, 0, 0, d, 0, 0); };
    size();
    let count = (navigator.hardwareConcurrency || 4) <= 4 ? 60 : 130;
    const flakes = Array.from({ length: count }, () => ({ x: Math.random() * 2 - 1, y: Math.random() * 2 - 1, z: Math.random() + 0.2 }));
    let sparks: { x: number; y: number; vx: number; vy: number; life: number; c: string }[] = [];
    const burst = (x: number, y: number) => {
      const col = COLORS[Math.floor(Math.random() * 5)];
      for (let i = 0; i < 46; i++) { const a = Math.random() * 6.283, z = Math.random() * 2 - 1, v = 4.5 * Math.sqrt(1 - z * z); sparks.push({ x, y, vx: Math.cos(a) * v, vy: Math.sin(a) * v, life: 1, c: col }); }
    };
    const dot = (x: number, y: number, r: number, col: string, a: number) => { g.globalAlpha = a; g.fillStyle = col; g.beginPath(); g.arc(x, y, r, 0, 6.283); g.fill(); };
    const draw = (now: number) => {
      frame++; g.clearRect(0, 0, W, H);
      if (last && now - last > 34 && ++slow > 40 && count > 30) { count = count >> 1; slow = 0; }  // weak phone: draw less
      last = now;
      if (tree) {
        for (let i = 0; i < 220; i++) {
          const k = i / 220, a = i * (mode === "christmas" ? 0.42 : 2.4) + frame * 0.015;
          const r = mode === "christmas" ? k * W * 0.36 : Math.sin(k * Math.PI) * Math.min(W, H) * 0.38;
          const depth = (Math.sin(a) + 2) / 3;
          dot(W / 2 + Math.cos(a) * r, H * 0.08 + k * H * 0.82 + Math.sin(a) * r * 0.18, 1 + depth * 3, mode === "christmas" ? (i % 7 ? "#22c55e" : COLORS[i % 5]) : COLORS[i % 5], depth);
        }
        if (mode === "christmas") { g.globalAlpha = 1; g.fillStyle = "#ffd166"; g.font = "32px serif"; g.textAlign = "center"; g.fillText("★", W / 2, H * 0.1); }
      } else {
        if (mode === "christmas") {
          for (let i = 0; i < count; i++) {
            const f = flakes[i]; f.y += 0.0035 / f.z; if (f.y > 1.2) f.y = -1.2;
            dot(W / 2 + (f.x + Math.sin(frame / 90 + i) * 0.05 - px / f.z * 0.04) * W * 0.55 / f.z, H / 2 + f.y * H * 0.55, 2 / f.z, "#fff", 0.75);
          }
          const s = frame % 900;  // supersonic sleigh pass
          if (s < 90) { const x = s / 90 * (W + 300) - 150, y = H * 0.18 - Math.sin(s / 90 * 3.14) * 70; for (let i = 0; i < 20; i++) dot(x - i * 9, y + i * 1.5, 5 - i / 5, "#ffd166", 1 - i / 20); g.globalAlpha = 1; g.font = "30px serif"; g.fillText("🛷", x, y); }
        } else if (frame % 55 === 1) burst(Math.random() * W, H * (0.1 + Math.random() * 0.4));
        sparks = sparks.filter((p) => (p.life -= 0.016) > 0);
        for (const p of sparks) { p.x += p.vx; p.y += p.vy; p.vx *= 0.97; p.vy = p.vy * 0.97 + 0.05; dot(p.x, p.y, 2.4 * p.life, p.c, p.life); }
      }
      if (!still()) raf = requestAnimationFrame(draw);
    };
    raf = requestAnimationFrame(draw);
    const tap = (e: PointerEvent) => { if (!tree && sparks.length < 300) burst(e.clientX, e.clientY); };
    const move = (e: PointerEvent) => { px = e.clientX / innerWidth - 0.5; };
    addEventListener("pointerdown", tap); addEventListener("pointermove", move); addEventListener("resize", size);
    return () => { cancelAnimationFrame(raf); removeEventListener("pointerdown", tap); removeEventListener("pointermove", move); removeEventListener("resize", size); };
  }, [mode, tree]);
  return <canvas ref={ref} className={tree ? undefined : "fx-sky"} aria-hidden="true" />;
}

export default function Festive() {
  const { user } = useSession();
  const path = usePathname() || "";
  const [mode, setMode] = useState<Mode | null>(null);
  const [open, setOpen] = useState(false);
  const [opened, setOpened] = useState<number[]>([]);
  const [wish, setWish] = useState("");
  const [playing, setPlaying] = useState(false);
  const stop = useRef<() => void>(() => {});
  const songNo = useRef(0);
  const exam = path.startsWith("/exam") || isProctoring();
  const student = user?.role === "student";
  const active = exam ? null : mode;

  useEffect(() => {
    const load = () => { if (!document.hidden) api("/branding/", { auth: false }).then((d) => setMode(d.festive_theme === "christmas" || d.festive_theme === "newyear" ? d.festive_theme : null)).catch(() => {}); };
    load(); const id = setInterval(load, 60000); return () => clearInterval(id);
  }, [path]);
  useEffect(() => {
    const h = document.documentElement;
    if (active && student) h.dataset.festive = active; else delete h.dataset.festive;
    if (!active) { stop.current(); setPlaying(false); setOpen(false); }
    else if (student) {
      const key = `fx:${active}:${user!.id}:${new Date().toDateString()}`;
      try { if (!localStorage.getItem(key)) { localStorage.setItem(key, "1"); setOpened([]); setWish(""); setOpen(true); } } catch { /* no storage */ }
    }
  }, [active, student, user?.id]);
  useEffect(() => () => stop.current(), []);

  if (!active) return null;
  const now = new Date(), year = now.getFullYear() + (now.getMonth() > 5 ? 1 : 0);
  const days = Math.ceil((new Date(year, 0, 1).getTime() - now.getTime()) / 86400000);
  const name = user?.first_name || "friend";
  const title = active === "christmas" ? "Merry Christmas" : `Happy New Year ${year}`;
  const unwrap = (i: number) => {
    setOpened((o) => [...o, i]);
    setWish(WISHES[active][((user?.id || 0) + i + now.getDate()) % 4].replace("{n}", name).replaceAll("{y}", String(year)));
  };
  const music = () => {
    stop.current();
    if (playing) { setPlaying(false); return; }
    const list = SONGS[active];
    stop.current = play(list[songNo.current++ % list.length], () => setPlaying(false)); setPlaying(true);
  };
  const musicButton = <button onClick={music}>{playing ? "⏸ Stop music" : "♫ Play music"}</button>;
  return (
    <>
      <Scene mode={active} />
      {open ? (
        <div className="fx-stage" role="dialog" aria-label={title}>
          <Scene mode={active} tree />
          <h2 className="fx-title">{title}, {name}!</h2>
          {active === "newyear" && now.getMonth() > 5 && <p>{days} {days === 1 ? "day" : "days"} to {year}</p>}
          <div className="fx-gifts">
            {["#dc2626", "#16a34a", "#7c3aed"].map((col, i) => (
              <button key={col} className={`fx-box ${opened.includes(i) ? "open" : ""}`} style={{ ["--c" as string]: col }} aria-label={`Open gift ${i + 1}`} disabled={opened.includes(i)} onClick={() => unwrap(i)}>
                {["rotateY(0deg)", "rotateY(90deg)", "rotateY(180deg)", "rotateY(270deg)", "rotateX(90deg)", "rotateX(-90deg)"].map((r) => <i key={r} style={{ transform: `${r} translateZ(32px)` }} />)}
              </button>
            ))}
          </div>
          <p key={wish} className="fx-wish" aria-live="polite">{wish || "Tap a gift to open your wish."}</p>
          <div style={{ display: "flex", gap: 8 }}><span className="fx-dock" style={{ position: "static" }}>{musicButton}<button onClick={() => setOpen(false)}>Continue</button></span></div>
        </div>
      ) : (
        <div className="fx-dock">
          {user && <button onClick={() => { setOpened([]); setWish(""); setOpen(true); }}>🎁 My gifts</button>}
          {musicButton}
        </div>
      )}
    </>
  );
}
