"use client";
/** Holiday music player docked under everything, including the bottom menu. It survives page changes, and resumes after a full reload. */
import { useEffect, useRef, useState } from "react";
import { PLAYLISTS, toWav } from "@/lib/festiveMusic";

type Loop = "all" | "one" | "off";
type Mode = keyof typeof PLAYLISTS;
const KEY = "fx:player";
const ICON = {
  prev: "M6 5h2v14H6zm12 0v14L9 12z", next: "M16 5h2v14h-2zM6 5l9 7-9 7z", play: "M8 5v14l11-7z", pause: "M7 5h4v14H7zm6 0h4v14h-4z",
  shuffle: "M16 3l5 4-5 4V8c-4 0-5 9-10 9H3v-2h3c4 0 4-9 10-9zM3 7h3c2 0 3 1 4 3l-1 2C8 10 7 9 6 9H3zm13 6 5 4-5 4v-3c-2 0-3-1-4-2l1-2c1 1 2 2 3 2z",
  repeat: "M7 6h11v3l4-4-4-4v3H5v7h2zm10 12H6v-3l-4 4 4 4v-3h13v-7h-2z", close: "M6 4.6 12 10.6l6-6L19.4 6l-6 6 6 6-1.4 1.4-6-6-6 6L4.6 18l6-6-6-6z",
};
const Ic = ({ d }: { d: keyof typeof ICON }) => <svg viewBox="0 0 24 24" aria-hidden><path d={ICON[d]} /></svg>;

/** mode: the school theme (null = off). hold: pause and hide, e.g. on exam screens, then carry on afterwards. */
export default function MusicBar({ mode, hold }: { mode: Mode | null; hold: boolean }) {
  const audio = useRef<HTMLAudioElement | null>(null);
  const cache = useRef(new Map<string, string>());
  const [open, setOpen] = useState(false);
  const [index, setIndex] = useState(0);
  const [playing, setPlaying] = useState(false);
  const [loop, setLoop] = useState<Loop>("all");
  const [shuffle, setShuffle] = useState(false);
  const [done, setDone] = useState(0);
  const st = useRef({ index, loop, shuffle, mode, hold, held: false });
  Object.assign(st.current, { index, loop, shuffle, mode, hold });
  const el = () => audio.current || (audio.current = new Audio());

  const urlFor = (m: Mode, n: number) => {
    const key = m + n;
    if (!cache.current.has(key)) cache.current.set(key, URL.createObjectURL(toWav(PLAYLISTS[m][n])));
    return cache.current.get(key)!;
  };
  const start = (i: number, from = 0) => {  // synchronous, so phones accept it as part of the tap
    const m = st.current.mode;
    if (!m || st.current.hold) return;
    const count = PLAYLISTS[m].length, n = ((i % count) + count) % count, a = el();
    a.src = urlFor(m, n);
    a.currentTime = from;
    a.play().catch(() => { setPlaying(false); addEventListener("pointerdown", () => { if (a.src && a.paused) a.play().catch(() => {}); }, { once: true }); });
    st.current.index = n; setIndex(n); setDone(0); setOpen(true);
    if ("mediaSession" in navigator) navigator.mediaSession.metadata = new MediaMetadata({ title: PLAYLISTS[m][n].title, artist: "Holiday music" });
    setTimeout(() => {  // get the next song ready, and free the others
      const ahead = (n + 1) % count;
      urlFor(m, ahead);
      cache.current.forEach((url, key) => { if (key !== m + n && key !== m + ahead) { URL.revokeObjectURL(url); cache.current.delete(key); } });
    }, 800);
  };
  const next = (step = 1) => {
    const { index: i, shuffle: random, mode: m } = st.current, count = m ? PLAYLISTS[m].length : 1;
    start(random ? i + 1 + Math.floor(Math.random() * (count - 1)) : i + step);
  };
  const toggle = () => { const a = el(); if (!a.src) start(st.current.index); else if (a.paused) a.play().catch(() => {}); else a.pause(); };
  const forget = () => { try { sessionStorage.removeItem(KEY); } catch { /* private mode */ } };
  const close = () => { const a = audio.current; if (a) { a.pause(); a.removeAttribute("src"); } forget(); setPlaying(false); setOpen(false); };

  useEffect(() => {
    const a = el();
    let saved = 0;
    const save = () => { if (a.src) try { sessionStorage.setItem(KEY, JSON.stringify({ i: st.current.index, t: a.currentTime, on: !a.paused, m: st.current.mode })); } catch { /* private mode */ } };
    a.onplay = () => { setPlaying(true); save(); };
    let leaving = false;
    addEventListener("pagehide", () => { save(); leaving = true; });
    addEventListener("pageshow", () => { leaving = false; });
    a.onpause = () => { setPlaying(false); if (!st.current.held && !leaving) save(); };
    a.ontimeupdate = () => { setDone(a.duration ? a.currentTime / a.duration : 0); if (Math.abs(a.currentTime - saved) > 2) { saved = a.currentTime; save(); } };
    a.onended = () => {
      const { index: i, loop: l, shuffle: random, mode: m } = st.current;
      if (l === "one") start(i);
      else if (l === "all" || random || (m && i < PLAYLISTS[m].length - 1)) next();
    };
    const request = () => (el().src ? toggle() : start(st.current.index));
    addEventListener("fx:music", request);
    if ("mediaSession" in navigator) {
      const ms = navigator.mediaSession;
      ms.setActionHandler("play", toggle); ms.setActionHandler("pause", toggle);
      ms.setActionHandler("nexttrack", () => next()); ms.setActionHandler("previoustrack", () => next(-1));
    }
    return () => { removeEventListener("fx:music", request); a.pause(); };
  }, []);
  useEffect(() => {  // theme arrives (first load or switch): pick up where a reload left off
    if (!mode) return;
    try { const s = JSON.parse(sessionStorage.getItem(KEY) || "null"); if (s?.on && s.m === mode && !st.current.hold) start(s.i, s.t); } catch { /* ignore */ }
    return () => close();
  }, [mode]);
  useEffect(() => {
    const a = el();
    if (hold) { st.current.held = !a.paused; a.pause(); }
    else if (st.current.held) { st.current.held = false; a.play().catch(() => {}); }
  }, [hold]);
  const visible = open && !!mode && !hold;
  useEffect(() => {
    const h = document.documentElement;
    if (visible) h.dataset.player = "on"; else delete h.dataset.player;
    if (visible && playing) h.dataset.music = "playing"; else delete h.dataset.music;
  }, [visible, playing]);

  if (!visible) return null;
  const list = PLAYLISTS[mode!];
  const seconds = audio.current?.duration || 0;
  const clock = (x: number) => `${Math.floor(x / 60)}:${String(Math.floor(x % 60)).padStart(2, "0")}`;
  return (
    <div className={`fx-player ${playing ? "on" : ""}`} role="region" aria-label="Music player">
      <input type="range" min={0} max={1000} value={Math.round(done * 1000)} aria-label="Song position" style={{ ["--p" as string]: `${done * 100}%` }}
        onChange={(e) => { const a = el(); if (a.duration) a.currentTime = (+e.target.value / 1000) * a.duration; }} />
      <span className="fx-disc" aria-hidden>{mode === "christmas" ? "🎄" : "🎆"}</span>
      <span className="fx-song"><b>{list[index]?.title}</b><small><span className="fx-eq" aria-hidden><i /><i /><i /><i /></span>{index + 1} / {list.length} · {clock(done * seconds)} / {clock(seconds)}</small></span>
      <button className="x" aria-label="Shuffle" aria-pressed={shuffle} onClick={() => setShuffle(!shuffle)}><Ic d="shuffle" /></button>
      <button aria-label="Previous song" onClick={() => next(-1)}><Ic d="prev" /></button>
      <button className="main" aria-label={playing ? "Pause" : "Play"} onClick={toggle}><Ic d={playing ? "pause" : "play"} /></button>
      <button aria-label="Next song" onClick={() => next()}><Ic d="next" /></button>
      <button className="x" aria-label={`Repeat: ${loop}`} aria-pressed={loop !== "off"} onClick={() => setLoop(loop === "all" ? "one" : loop === "one" ? "off" : "all")}><Ic d="repeat" />{loop === "one" && <sup>1</sup>}</button>
      <button aria-label="Close player" onClick={close}><Ic d="close" /></button>
    </div>
  );
}
