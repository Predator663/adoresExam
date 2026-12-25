"use client";
/** Holiday music player docked under everything, including the bottom menu. Open it with window.dispatchEvent(new Event("fx:music")). */
import { useEffect, useRef, useState } from "react";
import { PLAYLISTS, toWav } from "@/lib/festiveMusic";

type Loop = "all" | "one" | "off";

export default function MusicBar({ mode }: { mode: keyof typeof PLAYLISTS | null }) {
  const audio = useRef<HTMLAudioElement | null>(null);
  const url = useRef("");
  const [open, setOpen] = useState(false);
  const [index, setIndex] = useState(0);
  const [playing, setPlaying] = useState(false);
  const [loop, setLoop] = useState<Loop>("all");
  const [shuffle, setShuffle] = useState(false);
  const [done, setDone] = useState(0);
  const state = useRef({ index, loop, shuffle, mode });
  Object.assign(state.current, { index, loop, shuffle, mode });

  const el = () => audio.current || (audio.current = new Audio());
  const start = (i: number) => {  // synchronous, so phones accept it as part of the tap
    const list = state.current.mode && PLAYLISTS[state.current.mode];
    if (!list) return;
    const n = (i + list.length) % list.length, a = el();
    URL.revokeObjectURL(url.current);
    url.current = URL.createObjectURL(toWav(list[n]));
    a.src = url.current;
    a.play().catch(() => setPlaying(false));
    state.current.index = n; setIndex(n); setDone(0); setOpen(true);
    if ("mediaSession" in navigator) navigator.mediaSession.metadata = new MediaMetadata({ title: list[n].title, artist: "Holiday music" });
  };
  const next = (step = 1) => {
    const { index: i, shuffle: random, mode: m } = state.current;
    const count = m ? PLAYLISTS[m].length : 1;
    start(random ? i + 1 + Math.floor(Math.random() * (count - 1)) : i + step);
  };
  const toggle = () => { const a = el(); if (!a.src) start(state.current.index); else if (a.paused) a.play().catch(() => {}); else a.pause(); };
  const close = () => { const a = audio.current; if (a) { a.pause(); a.removeAttribute("src"); } setPlaying(false); setOpen(false); };

  useEffect(() => {
    const a = el();
    a.onplay = () => setPlaying(true);
    a.onpause = () => setPlaying(false);
    a.ontimeupdate = () => setDone(a.duration ? a.currentTime / a.duration : 0);
    a.onended = () => {
      const { index: i, loop: l, shuffle: random, mode: m } = state.current;
      if (l === "one") start(i);
      else if (l === "all" || random || (m && i < PLAYLISTS[m].length - 1)) next();
    };
    const request = () => (el().src ? toggle() : start(state.current.index));
    window.addEventListener("fx:music", request);
    if ("mediaSession" in navigator) {
      const ms = navigator.mediaSession;
      ms.setActionHandler("play", toggle); ms.setActionHandler("pause", toggle);
      ms.setActionHandler("nexttrack", () => next()); ms.setActionHandler("previoustrack", () => next(-1));
    }
    return () => { window.removeEventListener("fx:music", request); a.pause(); };
  }, []);
  useEffect(() => { close(); state.current.index = 0; setIndex(0); }, [mode]);  // theme off, switched, or an exam opened
  useEffect(() => {
    const h = document.documentElement;
    if (open && mode) h.dataset.player = "on"; else delete h.dataset.player;
  }, [open, mode]);

  if (!open || !mode) return null;
  return (
    <div className="fx-player" role="region" aria-label="Music player">
      <progress max={1} value={done} aria-label="Song progress" />
      <span className="fx-song">{PLAYLISTS[mode][index]?.title}<small>{index + 1} of {PLAYLISTS[mode].length}</small></span>
      <button aria-label="Previous song" onClick={() => next(-1)}>⏮</button>
      <button aria-label={playing ? "Pause" : "Play"} onClick={toggle}>{playing ? "⏸" : "▶"}</button>
      <button aria-label="Next song" onClick={() => next()}>⏭</button>
      <button aria-label="Shuffle" aria-pressed={shuffle} onClick={() => setShuffle(!shuffle)}>🔀</button>
      <button aria-label={`Repeat: ${loop}`} aria-pressed={loop !== "off"} onClick={() => setLoop(loop === "all" ? "one" : loop === "one" ? "off" : "all")}>{loop === "one" ? "🔂" : "🔁"}</button>
      <button aria-label="Close player" onClick={close}>✕</button>
    </div>
  );
}
