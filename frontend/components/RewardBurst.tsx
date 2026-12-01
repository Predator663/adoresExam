"use client";
import { useEffect, useId, useMemo, useRef, useState, type PointerEvent as RPointerEvent } from "react";
import { useSession } from "@/lib/session";
import { motionOk, reward, soundOn } from "@/lib/sfx";
import "./reward.css";

/** The big celebration screen for a level up, a new badge or a streak milestone (like a game's "LEVEL UP!").
 *  It takes over the screen: a white flash, a shake, rays, a shockwave, a title that slams in, stars that land one by one
 *  (each with a buzz and a rising note) and a burst of sparks. One card per reward; she taps to see the next, then it closes.
 *  Everything obeys her settings: Reduce motion (app or phone) turns the flash, shake and flying parts off, the Vibration switch
 *  stops the buzzing, the Sound switch stops the sounds. The words are always on screen, so nothing depends on seeing the animation. */
export type Reward = {
  kind: "level" | "badge" | "streak" | "stars";
  emoji: string;
  title: string;          // the big words, for example "LEVEL UP!"
  name?: string;          // what she got, for example "Level 4 · Explorer"
  detail?: string;
  stars?: number;         // 0 to 3
  tier?: "bronze" | "silver" | "gold";
  unlocks?: string[];     // emojis of the frames and avatars this reward opened
  unlockedLabel?: string;
  href?: string;          // "Try it now" goes here
  hrefLabel?: string;
};

const T = {
  en: { next: "Next", go: "Continue", of: "{a} of {b}", stars: "{n} of 3 stars" },
  sw: { next: "Endelea", go: "Endelea", of: "{a} kati ya {b}", stars: "Nyota {n} kati ya 3" },
};
const COLORS = ["#ffd23f", "#ff7a1a", "#ff3d5a", "#4fd1ff", "#9b5cff", "#3ddc97", "#ffffff"];

export function Star({ on, i = 0, size = 56 }: { on: boolean; i?: number; size?: number }) {
  const id = useId().replace(/:/g, "");  // each star has its own gradients, so ids never clash
  const path = "M12 2.2l2.9 6.2 6.8.8-5 4.7 1.3 6.7L12 17.1 6 20.6l1.3-6.7-5-4.7 6.8-.8z";
  return (
    <span className={`rb-star3d ${on ? "on" : "off"}`} style={{ ["--i" as any]: i, width: size, height: size }} aria-hidden>
      <svg viewBox="0 0 24 24" width={size} height={size}>
        <defs>
          <linearGradient id={`g${id}`} x1="0.2" y1="0" x2="0.8" y2="1"><stop offset="0" stopColor="#fff6b0" /><stop offset="0.45" stopColor="#ffc928" /><stop offset="1" stopColor="#e07b00" /></linearGradient>
          <radialGradient id={`h${id}`} cx="0.35" cy="0.25" r="0.7"><stop offset="0" stopColor="#fff" stopOpacity="0.95" /><stop offset="1" stopColor="#fff" stopOpacity="0" /></radialGradient>
        </defs>
        <path d={path} className="rb-star-edge" transform="translate(0 0.9)" />
        <path d={path} className="rb-star-face" fill={on ? `url(#g${id})` : undefined} />
        {on && <path d={path} fill={`url(#h${id})`} transform="translate(12 12) scale(.8) translate(-12 -12)" />}
      </svg>
    </span>
  );
}

/** A plain row of three stars (used on result screens); `animate` makes them land one after another. */
export function StarRow({ stars, animate = true, size = 40 }: { stars: number; animate?: boolean; size?: number }) {
  const { lang } = useSession();
  const word = T[lang === "sw" ? "sw" : "en"].stars.replace("{n}", String(stars));
  return (
    <div className={`rb-row ${animate ? "anim" : ""}`} role="img" aria-label={word}>
      {[0, 1, 2].map((i) => <Star key={i} i={i} on={i < stars} size={size} />)}
    </div>
  );
}

export default function RewardBurst({ items, onClose }: { items: Reward[]; onClose: () => void }) {
  const { lang } = useSession();
  const d = T[lang === "sw" ? "sw" : "en"];
  const [i, setI] = useState(0);
  const [lit, setLit] = useState(0);              // stars landed so far on this card
  const [calm] = useState(() => !motionOk());     // Reduce motion: no flash, shake or flying parts
  const btn = useRef<HTMLButtonElement>(null);
  const tilt = useRef<HTMLDivElement>(null);
  // the glass card leans toward her finger or mouse, so it feels like a solid object in front of the screen
  const lean = (e: RPointerEvent) => {
    const el = tilt.current;
    if (!el || calm) return;
    const b = e.currentTarget.getBoundingClientRect();
    const x = ((e.clientX - b.left) / b.width - 0.5) * 2, y = ((e.clientY - b.top) / b.height - 0.5) * 2;
    el.style.setProperty("--ry", `${(x * 16).toFixed(1)}deg`);
    el.style.setProperty("--rx", `${(-y * 12).toFixed(1)}deg`);
  };
  const level = () => { tilt.current?.style.setProperty("--ry", "0deg"); tilt.current?.style.setProperty("--rx", "0deg"); };
  const r = items[i];
  const sparks = useMemo(() => Array.from({ length: 34 }, (_, k) => {
    const a = (k / 34) * Math.PI * 2 + Math.random() * 0.4, dist = 120 + Math.random() * 190;
    return { dx: `${Math.round(Math.cos(a) * dist)}px`, dy: `${Math.round(Math.sin(a) * dist)}px`, rot: `${Math.round(Math.random() * 720 - 360)}deg`, c: COLORS[k % COLORS.length], dl: (Math.random() * 0.12).toFixed(2), w: 6 + Math.round(Math.random() * 7) };
  }), [i]);  // eslint-disable-line react-hooks/exhaustive-deps

  // the sequence for each card: slam, then the stars one by one, then the finish
  useEffect(() => {
    if (!r) return;
    setLit(0);
    const timers: ReturnType<typeof setTimeout>[] = [];
    reward.slam();
    const n = Math.max(0, Math.min(3, r.stars ?? 0));
    for (let k = 0; k < n; k++) timers.push(setTimeout(() => { setLit(k + 1); reward.star(k); }, 900 + k * 420));
    if (n > 0) timers.push(setTimeout(() => reward.finish(), 900 + n * 420 + 150));
    const f = setTimeout(() => btn.current?.focus(), 400);
    return () => { timers.forEach(clearTimeout); clearTimeout(f); };
  }, [i]);  // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => {
    const prev = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    return () => { document.body.style.overflow = prev; };
  }, []);

  if (!r) return null;
  const last = i === items.length - 1;
  const advance = () => (last ? onClose() : setI(i + 1));
  const n = Math.max(0, Math.min(3, r.stars ?? 0));

  return (
    <div className={`rb ${calm ? "calm" : ""} rb-${r.kind} ${r.tier ? `rb-t-${r.tier}` : ""}`} role="alertdialog" aria-modal="true" aria-labelledby="rb-title"
      onKeyDown={(e) => { if (e.key === "Escape") onClose(); }} key={i}>
      {!calm && <i className="rb-flash" aria-hidden />}
      <div className="rb-stage" onPointerMove={lean} onPointerLeave={level} onPointerUp={level}>
        {!calm && <i className="rb-rays" aria-hidden />}
        {!calm && <i className="rb-wave" aria-hidden />}
        {!calm && <div className="rb-sparks" aria-hidden>{sparks.map((s, k) => <i key={k} style={{ ["--dx" as any]: s.dx, ["--dy" as any]: s.dy, ["--rot" as any]: s.rot, background: s.c, color: s.c, width: s.w, height: s.w, animationDelay: `${s.dl}s` }} />)}</div>}
        <div className="rb-tilt" ref={tilt}><div className="rb-card">
          <div className="rb-emoji" aria-hidden>{r.emoji}</div>
          <h2 id="rb-title" className="rb-title">{r.title}</h2>
          {r.name && <p className="rb-name">{r.name}</p>}
          {n > 0 && <div className="rb-row" role="img" aria-label={d.stars.replace("{n}", String(n))}>{[0, 1, 2].map((k) => <Star key={k} i={k} on={k < lit} size={64} />)}</div>}
          {r.detail && <p className="rb-detail">{r.detail}</p>}
          {r.unlocks && r.unlocks.length > 0 && <div className="rb-unlocks"><small>{r.unlockedLabel}</small><span>{r.unlocks.map((u, k) => <i key={k} style={{ animationDelay: `${1.2 + k * 0.12}s` }}>{u}</i>)}</span></div>}
          {r.href && <a className="rb-try" href={r.href} onClick={onClose}>{r.hrefLabel}</a>}
          <button ref={btn} type="button" className="rb-btn" onClick={advance}>{last ? d.go : d.next}</button>
          {items.length > 1 && <small className="rb-count">{d.of.replace("{a}", String(i + 1)).replace("{b}", String(items.length))}</small>}
        </div></div>
      </div>
      <span className="sr-only" aria-live="assertive">{r.title} {r.name || ""}</span>
    </div>
  );
}
