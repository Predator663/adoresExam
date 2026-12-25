import { AVATAR_EMOJI, BADGE_EMOJI, FRAME_GLYPH } from "@/lib/emoji";
import type { Reward } from "@/components/RewardBurst";

/** Which reward cards to show, in her language. Stars: a level up is 3; a badge is 1 (bronze), 2 (silver) or 3 (gold); a streak milestone is 1, 2 or 3 by length. */
const W = {
  en: { level: "Level up!", unlocked: "Unlocked", tryit: "Try it now", lv: "Level {n} · {name}", badge: "New badge!", streak: "{n}-day streak!", streakNote: "Come back tomorrow to keep it going." },
  sw: { level: "Umepanda daraja!", unlocked: "Umefungua", tryit: "Jaribu sasa", lv: "Daraja {n} · {name}", badge: "Nishani mpya!", streak: "Mfululizo wa siku {n}!", streakNote: "Rudi kesho uendelee." },
};
const fill = (s: string, v: Record<string, string | number>) => s.replace(/\{(\w+)\}/g, (_, k) => String(v[k] ?? ""));

export const STREAK_MILESTONES = [3, 7, 14, 21, 30, 50, 75, 100, 150, 200, 365];
export const streakMilestone = (current: number) => STREAK_MILESTONES.filter((m) => m <= current).pop() || 0;
export const streakStars = (m: number) => (m >= 30 ? 3 : m >= 7 ? 2 : 1);
/** Stars for a score in a practice quiz: 90% and over 3, 70% 2, 50% 1. */
export const scoreStars = (percent: number) => (percent >= 90 ? 3 : percent >= 70 ? 2 : percent >= 50 ? 1 : 0);
const tierStars = (t?: string) => (t === "gold" ? 3 : t === "silver" ? 2 : 1);

export function buildRewards(lang: "en" | "sw", o: {
  level_up?: { to?: number; level?: number; name: string; unlocks?: { frames?: string[]; avatars?: string[] } } | null;
  badges?: { code: string; name: string; tier?: string; tier_label?: string; subject?: string | null }[];
  streakMilestone?: number;
}): Reward[] {
  const w = W[lang === "sw" ? "sw" : "en"], out: Reward[] = [];
  if (o.level_up) {
    const u = o.level_up.unlocks, gifts = [...(u?.frames || []).map((f) => FRAME_GLYPH[f] || "🖼️"), ...(u?.avatars || []).map((a) => AVATAR_EMOJI[a] || "🙂")];
    out.push({ kind: "level", emoji: "🚀", title: w.level, name: fill(w.lv, { n: o.level_up.to ?? o.level_up.level ?? "", name: o.level_up.name }), stars: 3,
      ...(gifts.length ? { unlocks: gifts, unlockedLabel: w.unlocked, href: "/settings/#profile", hrefLabel: w.tryit } : {}) });
  }
  for (const b of o.badges || []) out.push({ kind: "badge", emoji: BADGE_EMOJI[b.code] || "🏅", title: w.badge, name: b.subject ? `${b.name} · ${b.subject}` : b.name, detail: b.tier_label, stars: tierStars(b.tier), tier: (b.tier as Reward["tier"]) || undefined });
  if (o.streakMilestone) out.push({ kind: "streak", emoji: "🔥", title: fill(w.streak, { n: o.streakMilestone }), detail: w.streakNote, stars: streakStars(o.streakMilestone) });
  return out;
}
