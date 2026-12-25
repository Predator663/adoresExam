"use client";
import Link from "next/link";
import { useState } from "react";
import RewardBurst, { type Reward } from "@/components/RewardBurst";
import { CountUp } from "@/components/ui";
import { api } from "@/lib/api";
import { AVATAR_EMOJI, FRAME_GLYPH } from "@/lib/emoji";
import { useMine } from "@/lib/mine";
import { sfx } from "@/lib/sfx";
import { useSession } from "@/lib/session";
import { Frame } from "@/components/personal";
import "./engage.css";

type Engage = {
  daily: { done: boolean; questions: number; goal: number; percent: number };
  chest: { state: "locked" | "ready" | "opened"; points: number; rarity: string };
  quests: { week: string; quests: { id: string; text: string; progress: number; target: number; xp: number; done: boolean; claimed: boolean }[]; bonus_xp: number; bonus_claimed: boolean; all_claimed: boolean };
  season: { emoji: string; name: string; xp: number; tiers: number[]; tier: number; next: number | null; days_left: number; completed: number };
  class_goal: { class_name: string; xp: number; target: number; percent: number; reached: boolean; students: number; active: number } | null;
  rival: { user_id: number; name: string; avatar: string; frame: string; level: number; xp: number; gap: number; leading: boolean; my_xp: number } | null;
};
export type NextUnlock = { level: number; name: string; xp: number; frames: string[]; avatars: string[] } | null;

const RARITY: Record<string, { en: string; sw: string; stars: number; emoji: string }> = {
  common: { en: "Chest opened!", sw: "Sanduku limefunguliwa!", stars: 1, emoji: "🎁" },
  good: { en: "Nice find!", sw: "Zawadi nzuri!", stars: 1, emoji: "🎁" },
  rare: { en: "Rare find!", sw: "Zawadi adimu!", stars: 2, emoji: "💎" },
  epic: { en: "EPIC CHEST!", sw: "SANDUKU LA AJABU!", stars: 3, emoji: "👑" },
};

/** Home extras: what is next to unlock, today's goal and chest, this week's quests, the season, the class goal and a rival to chase. */
export default function EngageHome({ next, pct, xpToNext, onXp }: { next: NextUnlock; pct: number; xpToNext: number; onXp?: () => void }) {
  const { lang } = useSession();
  const L = (en: string, sw: string) => (lang === "sw" ? sw : en);
  const q = useMine<Engage>("/gamification/engage/");
  const [burst, setBurst] = useState<Reward[]>([]);
  const [busy, setBusy] = useState("");
  const d = q.data;

  async function openChest() {
    if (busy) return;
    setBusy("chest"); sfx.pick();
    try {
      const r = await api<{ points: number; rarity: string; new: boolean }>("/gamification/chest/open/", { method: "POST", body: {} });
      const m = RARITY[r.rarity] || RARITY.common;
      setBurst([{ kind: "stars", emoji: m.emoji, title: L(m.en, m.sw), name: `+${r.points} XP`, stars: m.stars }]);
      q.reload(); onXp?.();
    } catch { q.reload(); }
    setBusy("");
  }
  async function claim(id: string) {
    if (busy) return;
    setBusy(id); sfx.snap();
    try { await api(`/gamification/quests/${id}/claim/`, { method: "POST", body: {} }); q.reload(); onXp?.(); } catch { q.reload(); }
    setBusy("");
  }

  const gifts = next ? [...next.frames.map((f) => FRAME_GLYPH[f] || "🖼️"), ...next.avatars.map((a) => AVATAR_EMOJI[a] || "🙂")] : [];
  return (
    <div className="eg pg-stagger">
      {next && (
        <Link href="/me/" className="eg-chip" aria-label={L("See my journey", "Ona safari yangu")}>
          <span className="eg-chip-t"><b>{L(`${xpToNext.toLocaleString()} XP to level ${next.level}`, `XP ${xpToNext.toLocaleString()} hadi ngazi ${next.level}`)}</b> · {next.name}</span>
          {gifts.length > 0 && <span className="eg-gifts" aria-label={L("Unlocks", "Hufungua")}>{gifts.map((g, i) => <i key={i}>{g}</i>)}</span>}
          <span className="eg-chip-bar" aria-hidden><i style={{ width: `${Math.max(4, Math.min(100, pct))}%` }} /></span>
        </Link>
      )}

      {d && (
        <section className="eg-today" aria-label={L("Today", "Leo")}>
          <Link href="/practice/" className={`eg-ring ${d.daily.done ? "done" : ""}`} aria-label={L(`Daily goal ${d.daily.percent}%`, `Lengo la leo ${d.daily.percent}%`)}>
            <svg viewBox="0 0 36 36" aria-hidden><circle cx="18" cy="18" r="15.5" className="bg" /><circle cx="18" cy="18" r="15.5" className="fg" strokeDasharray={`${d.daily.percent * 0.974} 100`} /></svg>
            <span>{d.daily.done ? "✓" : `${d.daily.percent}%`}</span>
          </Link>
          <div className="eg-today-t">
            <b>{d.daily.done ? L("Today's goal done!", "Lengo la leo limekamilika!") : L("Today's goal", "Lengo la leo")}</b>
            <small>{d.daily.done ? L("Your chest is yours to open.", "Sanduku lako liko tayari.") : L(`Answer ${d.daily.goal} practice questions (${d.daily.questions} so far)`, `Jibu maswali ${d.daily.goal} ya mazoezi (umejibu ${d.daily.questions})`)}</small>
          </div>
          <button type="button" className={`eg-chest ${d.chest.state}`} disabled={d.chest.state !== "ready" || !!busy} onClick={openChest}
            aria-label={d.chest.state === "ready" ? L("Open your chest", "Fungua sanduku lako") : d.chest.state === "opened" ? L(`Chest opened: +${d.chest.points} XP`, `Sanduku limefunguliwa: +XP ${d.chest.points}`) : L("Chest locked: finish today's goal", "Sanduku limefungwa: kamilisha lengo la leo")}>
            <span aria-hidden>{d.chest.state === "opened" ? "📭" : d.chest.state === "ready" ? "🎁" : "🔒"}</span>
            <small>{d.chest.state === "opened" ? `+${d.chest.points}` : d.chest.state === "ready" ? L("Open", "Fungua") : L("Locked", "Imefungwa")}</small>
          </button>
        </section>
      )}

      {d && (
        <section className="eg-card" aria-label={L("Weekly quests", "Majukumu ya wiki")}>
          <div className="eg-head"><h2>📜 {L("Weekly quests", "Majukumu ya wiki")}</h2><small className="muted">{d.quests.quests.filter((x) => x.claimed).length}/3</small></div>
          {d.quests.quests.map((x) => (
            <div key={x.id} className={`eg-q ${x.done ? "done" : ""} ${x.claimed ? "claimed" : ""}`}>
              <div className="eg-q-t"><span>{x.text}</span><small className="muted">{x.progress}/{x.target}</small></div>
              <div className="eg-bar" aria-hidden><i style={{ width: `${Math.round((x.progress / x.target) * 100)}%` }} /></div>
              {x.claimed ? <b className="eg-ok">✓ +{x.xp}</b> : x.done ? <button className="btn primary sm" disabled={!!busy} onClick={() => claim(x.id)}>{L(`Claim +${x.xp} XP`, `Chukua +XP ${x.xp}`)}</button> : <small className="muted">+{x.xp} XP</small>}
            </div>
          ))}
          <p className="eg-note small muted">{d.quests.bonus_claimed ? L(`All done! Bonus +${d.quests.bonus_xp} XP collected.`, `Umemaliza! Bonasi +XP ${d.quests.bonus_xp} imechukuliwa.`) : L(`Finish all three for a +${d.quests.bonus_xp} XP bonus.`, `Kamilisha yote matatu upate bonasi ya +XP ${d.quests.bonus_xp}.`)}</p>
        </section>
      )}

      {d && (
        <section className="eg-card eg-season" aria-label={L("Season", "Msimu")}>
          <div className="eg-head"><h2>{d.season.emoji} {d.season.name}</h2><small className="muted">{L(`${d.season.days_left} days left`, `Siku ${d.season.days_left} zimebaki`)}</small></div>
          <div className="eg-tiers" role="img" aria-label={L(`${d.season.xp} season XP`, `XP ${d.season.xp} za msimu`)}>
            <div className="eg-track"><i style={{ width: `${Math.min(100, (d.season.xp / d.season.tiers[d.season.tiers.length - 1]) * 100)}%` }} /></div>
            {d.season.tiers.map((t, i) => <span key={t} className={`eg-mark ${d.season.xp >= t ? "on" : ""}`} style={{ left: `${(t / d.season.tiers[d.season.tiers.length - 1]) * 100}%` }}>{["🥉", "🥈", "🥇"][i]}</span>)}
          </div>
          <small className="muted"><b><CountUp to={d.season.xp} /></b> XP {d.season.next ? L(`· ${d.season.next - d.season.xp} to the next medal`, `· ${d.season.next - d.season.xp} hadi medali ijayo`) : L("· season complete!", "· msimu umekamilika!")}</small>
        </section>
      )}

      {d?.class_goal && (
        <section className={`eg-card eg-class ${d.class_goal.reached ? "reached" : ""}`} aria-label={L("Class goal", "Lengo la darasa")}>
          <div className="eg-head"><h2>🤝 {L("Class goal", "Lengo la darasa")}</h2><small className="muted">{d.class_goal.class_name}</small></div>
          <div className="eg-bar big" role="progressbar" aria-valuenow={d.class_goal.percent} aria-valuemin={0} aria-valuemax={100}><i style={{ width: `${d.class_goal.percent}%` }} /></div>
          <small className="muted">{d.class_goal.reached ? L("🎉 Your class reached this week's goal!", "🎉 Darasa lenu limefikia lengo la wiki hii!") : L(`${d.class_goal.xp.toLocaleString()} of ${d.class_goal.target.toLocaleString()} XP this week · ${d.class_goal.active}/${d.class_goal.students} classmates active`, `XP ${d.class_goal.xp.toLocaleString()} kati ya ${d.class_goal.target.toLocaleString()} wiki hii · wanafunzi ${d.class_goal.active}/${d.class_goal.students} wamefanya kazi`)}</small>
        </section>
      )}

      {d?.rival && (
        <section className="eg-card eg-rival" aria-label={L("Rival", "Mpinzani")}>
          <Frame frame={d.rival.frame}><span className="eg-rav" aria-hidden>{AVATAR_EMOJI[d.rival.avatar] || "🦉"}</span></Frame>
          <div className="eg-rival-t">
            <b>{d.rival.name}</b>
            <small className="muted">{d.rival.leading ? L(`${d.rival.gap} XP behind you this week`, `XP ${d.rival.gap} nyuma yako wiki hii`) : L(`${d.rival.gap} XP ahead of you this week`, `XP ${d.rival.gap} mbele yako wiki hii`)}</small>
          </div>
          <Link className="btn primary sm" href={`/tournaments/?vs=${d.rival.user_id}&name=${encodeURIComponent(d.rival.name)}&avatar=${encodeURIComponent(d.rival.avatar)}`}>⚔️ {L("Challenge", "Pambana")}</Link>
        </section>
      )}

      {burst.length > 0 && <RewardBurst items={burst} onClose={() => setBurst([])} />}
    </div>
  );
}
