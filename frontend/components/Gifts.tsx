"use client";
/** Three mystery gifts with random, personalised surprises. Only transforms and opacity animate, so it stays smooth on small phones. */
import { useState } from "react";

type Mode = "christmas" | "newyear";
const WISHES = [
  "{n}, may your {h} be as bright as your mind.", "{n}, you worked hard. Rest, laugh and enjoy every moment.",
  "{n}, may your home be full of peace, good food and people who love you.", "{n}, the best gift this school has is a student like you.",
  "{n}, {y} is a clean page. Write something brave on it.", "{n}, may the subject you find hardest become your strength in {y}.",
  "{n}, small steps every day will take you very far.", "{n}, we believe in you. Make {y} your year.",
  "{n}, someone is proud of you today, even if they have not said it.", "{n}, may your questions be bold and your answers be clear.",
];
const POWERS = ["Super Focus", "Fearless Questions", "Lightning Recall", "Calm in Exams", "Neat Working", "Never Give Up", "Kind Heart", "Sharp Thinking"];
const DARES = [
  "Thank one person who helped you this year.", "Write down one goal for {y} and put it where you can see it.",
  "Teach a friend one thing you understand well.", "Read ten pages of something you enjoy today.", "Help at home before anyone asks.",
];
const KINDS = [
  { tag: "A wish for you", icon: "💌", pool: WISHES },
  { tag: "Your {y} superpower", icon: "⚡", pool: POWERS.map((p) => `{n}, you unlock: ${p}.`) },
  { tag: "Holiday challenge", icon: "🎯", pool: DARES },
  { tag: "Golden star", icon: "🌟", pool: ["{n}, this golden star is for every time you tried again.", "{n}, {c} shines brighter with you in it."] },
];
const COLORS = ["#ef4444", "#10b981", "#8b5cf6", "#f59e0b", "#06b6d4", "#ec4899"];
const pick = <T,>(a: T[]) => a[Math.floor(Math.random() * a.length)];

const deal = () => [...KINDS].sort(() => Math.random() - 0.5).slice(0, 3).map((k) => ({ ...k, text: pick(k.pool), color: pick(COLORS) }));

export default function Gifts({ mode, name, klass, year }: { mode: Mode; name: string; klass?: string | null; year: number }) {
  const [gifts, setGifts] = useState(deal);
  const [shown, setShown] = useState<number | null>(null);
  const [used, setUsed] = useState<number[]>([]);
  const fill = (t: string) => t.replaceAll("{n}", name).replaceAll("{y}", String(year)).replaceAll("{c}", klass || "your class").replaceAll("{h}", mode === "christmas" ? "Christmas" : "New Year");
  const g = shown === null ? null : gifts[shown];
  return (
    <div className="fx-giftzone">
      <div className="fx-gifts">
        {gifts.map((x, i) => (
          <button key={x.tag} type="button" className={`fx-gift ${used.includes(i) ? "open" : ""}`} style={{ ["--c" as string]: x.color, animationDelay: `${i * -0.5}s` }}
            aria-label={`Gift ${i + 1}`} onClick={() => { setShown(i); setUsed((u) => [...u, i]); navigator.vibrate?.(25); }}>
            <b className="lid" /><b className="box" />
          </button>
        ))}
      </div>
      <div aria-live="polite">
        {g ? (
          <div className="fx-card" key={shown} style={{ ["--c" as string]: g.color }}>
            <span className="fx-icon">{g.icon}</span><small>{fill(g.tag)}</small><p>{fill(g.text)}</p>
            {Array.from({ length: 24 }, (_, i) => <i key={i} style={{ background: COLORS[i % 6], ["--x" as string]: `${Math.cos(i * 0.262) * (80 + (i % 4) * 30)}px`, ["--y" as string]: `${Math.sin(i * 0.262) * (70 + (i % 3) * 30)}px` }} />)}
          </div>
        ) : <p>Pick a gift, {name}.</p>}
      </div>
      {used.length > 0 && <button type="button" className="fx-pill" onClick={() => { setGifts(deal()); setShown(null); setUsed([]); }}>🔄 New surprises</button>}
    </div>
  );
}
