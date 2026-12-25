"use client";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { useSession } from "@/lib/session";
import { sfx } from "@/lib/sfx";
import "./engage.css";

type Recap = { week: string; xp: number; xp_last_week: number; days: number; streak: number; quizzes: number; questions: number; duels: number; wins: number; quests: number;
  best_subject: string | null; best_percent: number | null; badges: string[]; rank: number | null; is_sunday: boolean };

/** "My week": XP, learning days, best subject, badges and rank, next to last week. Shows by itself once on Sunday (Home);
 *  `open` shows it any time (the button on My journey). Fetched only when it is going to be shown, to save data. */
export default function WeeklyRecap({ auto, open, onClose }: { auto?: boolean; open?: boolean; onClose?: () => void }) {
  const { user, lang } = useSession();
  const L = (en: string, sw: string) => (lang === "sw" ? sw : en);
  const [r, setR] = useState<Recap | null>(null), [show, setShow] = useState(false);
  const uid = user?.id ?? 0;

  useEffect(() => {
    if (!uid) return;
    if (open) { api<Recap>("/gamification/recap/").then((x) => { setR(x); setShow(true); }).catch(() => onClose?.()); return; }
    if (!auto || new Date().getDay() !== 0) return;  // Sunday only
    let seen = "";
    try { seen = localStorage.getItem(`amani_recap:${uid}`) || ""; } catch { /* shown again: harmless */ }
    api<Recap>("/gamification/recap/").then((x) => { if (x.week !== seen && (x.days > 0 || x.xp > 0)) { setR(x); setShow(true); } }).catch(() => {});
  }, [uid, open, auto]);  // eslint-disable-line react-hooks/exhaustive-deps

  if (!show || !r) return null;
  const close = () => { try { localStorage.setItem(`amani_recap:${uid}`, r.week); } catch { /* ignore */ } setShow(false); onClose?.(); };
  const diff = r.xp - r.xp_last_week;
  const rows: [string, string | number][] = [
    ["📅", L(`${r.days} learning day${r.days === 1 ? "" : "s"}`, `Siku ${r.days} za kujifunza`)], ["✏️", L(`${r.quizzes} practice quizzes · ${r.questions} questions`, `Mazoezi ${r.quizzes} · maswali ${r.questions}`)],
    ...(r.duels ? [["⚔️", L(`${r.duels} duel${r.duels === 1 ? "" : "s"}, ${r.wins} won`, `Mapambano ${r.duels}, ushindi ${r.wins}`)] as [string, string]] : []),
    ...(r.quests ? [["📜", L(`${r.quests} quest${r.quests === 1 ? "" : "s"} done`, `Majukumu ${r.quests} yamekamilika`)] as [string, string]] : []),
    ...(r.best_subject ? [["🌟", L(`Best subject: ${r.best_subject} (${r.best_percent}%)`, `Somo bora: ${r.best_subject} (${r.best_percent}%)`)] as [string, string]] : []),
    ...(r.rank ? [["🏁", L(`#${r.rank} in your class this week`, `Nafasi ya ${r.rank} darasani wiki hii`)] as [string, string]] : []),
  ];
  return (
    <div className="wr" role="dialog" aria-modal="true" aria-labelledby="wr-t" onKeyDown={(e) => e.key === "Escape" && close()}>
      <div className="wr-card">
        <div className="wr-top" aria-hidden>📈</div>
        <h2 id="wr-t">{L("Your week", "Wiki yako")}</h2>
        <p className="wr-xp"><b>+{r.xp.toLocaleString()}</b> XP</p>
        <p className="wr-diff">{diff > 0 ? L(`▲ ${diff} more than last week`, `▲ ${diff} zaidi ya wiki iliyopita`) : diff < 0 ? L(`${-diff} less than last week. You can beat it next week!`, `${-diff} chini ya wiki iliyopita. Wiki ijayo unaweza kuzidi!`) : L("Same as last week", "Sawa na wiki iliyopita")}</p>
        <ul>{rows.map(([e, txt], i) => <li key={i}><span aria-hidden>{e}</span>{txt}</li>)}</ul>
        {r.badges.length > 0 && <p className="wr-b">🏅 {L("New badges", "Beji mpya")}: {r.badges.join(", ")}</p>}
        {r.streak > 0 && <p className="wr-b">🔥 {L(`${r.streak}-day streak. Keep it going!`, `Mfululizo wa siku ${r.streak}. Endelea!`)}</p>}
        <button type="button" className="btn primary" autoFocus onClick={() => { sfx.snap(); close(); }}>{L("Great!", "Safi!")}</button>
      </div>
    </div>
  );
}
