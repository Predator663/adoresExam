"use client";
import { useEffect, useMemo, useRef, useState } from "react";
import ExamPlan from "@/components/ExamPlan";
import WeeklyRecap from "@/components/WeeklyRecap";
import Link from "next/link";
import Shell from "@/components/Shell";
import { Frame } from "@/components/personal";
import { ProfilePhoto } from "@/components/PhotoPicker";
import { PageSkeleton } from "@/components/student";
import { CountUp, ErrorNote } from "@/components/ui";
import { useMine } from "@/lib/mine";
import { AVATAR_EMOJI, BADGE_EMOJI, FRAME_GLYPH } from "@/lib/emoji";
import { useSession } from "@/lib/session";
import { BG_THEMES, getBg, setBg } from "@/lib/themes";
import { makeCard, shareCard } from "@/lib/sharecard";
import { sfx } from "@/lib/sfx";
import "./me.css";

/** My journey: where she is, where she is going and what she has done, in one calm page. */
export default function Journey() {
  const { lang } = useSession();
  const L = (en: string, sw: string) => (lang === "sw" ? sw : en);
  const me = useMine<any>("/gamification/me/");
  const j = useMine<any>("/gamification/journey/");
  const badges = useMine<any[]>("/gamification/badges/");
  const [bg, setBgState] = useState(""), [note, setNote] = useState(""), [recap, setRecap] = useState(false);
  useEffect(() => setBgState(getBg()), []);
  const nowRef = useRef<HTMLDivElement | null>(null);
  const railRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {  // centre the current level on the road (inside the rail only, the page does not jump)
    const rail = railRef.current, el = nowRef.current;
    if (rail && el) rail.scrollLeft = el.offsetLeft - rail.clientWidth / 2 + el.clientWidth / 2;
  }, [j.data]);

  const cal = useMemo(() => {
    if (!j.data) return [];
    const [y, m, d] = j.data.today.split("-").map(Number);
    const today = new Date(y, m - 1, d);
    const on = new Set<string>(j.data.days);
    const start = new Date(today); start.setDate(start.getDate() - (j.data.heatmap_days - 1));
    const cells: { key: string; on: boolean; today: boolean; pad: boolean }[] = [];
    for (let i = 0; i < (start.getDay() + 6) % 7; i++) cells.push({ key: `p${i}`, on: false, today: false, pad: true });
    for (let t = new Date(start); t <= today; t.setDate(t.getDate() + 1)) {
      const k = `${t.getFullYear()}-${String(t.getMonth() + 1).padStart(2, "0")}-${String(t.getDate()).padStart(2, "0")}`;
      cells.push({ key: k, on: on.has(k), today: t.getTime() === today.getTime(), pad: false });
    }
    return cells;
  }, [j.data]);

  const shelf = (badges.data || []).filter((b) => b.earned).sort((a, b) => b.tier_index - a.tier_index || 0).slice(0, 14);
  const s = j.data?.stats;
  const lvl = me.data?.level;
  const tiles: [string, string | number, string][] = s ? [
    ["🔥", s.current_streak, L("Day streak", "Siku mfululizo")], ["🏅", `${s.badges_earned}/${s.badges_total}`, L("Badges", "Beji")],
    ["📝", s.exams_completed, L("Exams done", "Mitihani")], ["💯", s.perfect_scores, L("Perfect scores", "Alama kamili")],
    ["✏️", s.practice_quizzes, L("Practice quizzes", "Mazoezi")], ["❓", s.questions_answered, L("Questions answered", "Maswali")],
    ["⚔️", `${s.tournament_wins}/${s.tournaments_played}`, L("Duels won", "Ushindi")], ["📅", s.active_days, L("Learning days", "Siku za kujifunza")],
    ["🏆", s.best_streak, L("Best streak", "Mfululizo bora")], ["✨", s.total_xp, "XP"],
  ] : [];

  async function share() {
    if (!me.data) return;
    sfx.pick();
    const blob = await makeCard({ name: me.data.profile.display_name || L("My profile", "Wasifu wangu"), title: me.data.profile.title || lvl.name, level: lvl.level, xp: me.data.xp,
      streak: s?.current_streak || 0, badges: shelf.map((b: any) => BADGE_EMOJI[b.code] || "🏅"), avatar: AVATAR_EMOJI[me.data.profile.avatar] || "🦉", app: location.hostname, lang: lang === "sw" ? "sw" : "en" });
    if (!blob) return;
    const r = await shareCard(blob, me.data.profile.display_name || "");
    setNote(r === "saved" ? L("Picture saved to your phone.", "Picha imehifadhiwa kwenye simu yako.") : "");
  }

  return (
    <Shell title={L("My journey", "Safari yangu")}>
      {(me.loading || j.loading) && !j.data ? <PageSkeleton rows={5} /> : (me.error || j.error) ? <ErrorNote error={me.error || j.error} retry={() => { me.reload(); j.reload(); }} /> : me.data && j.data && (
        <div className="jr pg-stagger">
          <section className="jr-hero" aria-label={L("My level", "Ngazi yangu")}>
            <div className="jr-top">
              <Frame frame={me.data.profile.frame}><ProfilePhoto photo={me.data.profile.photo} fallback={AVATAR_EMOJI[me.data.profile.avatar] || "🦉"} size={84} className="sx-hero-avatar" /></Frame>
              <div className="jr-who">
                <h1 className="jr-name">{me.data.profile.display_name || L("My profile", "Wasifu wangu")}</h1>
                <span className="jr-title">{L(`Level ${lvl.level}`, `Ngazi ${lvl.level}`)} · {me.data.profile.title || lvl.name}</span>
              </div>
              <div className="jr-actions"><Link className="btn ghost" href="/settings/">{L("Customise", "Badilisha")}</Link><button type="button" className="btn ghost" onClick={share}>📤 {L("Share", "Shiriki")}</button><button type="button" className="btn ghost" onClick={() => setRecap(true)}>📈 {L("My week", "Wiki yangu")}</button></div>
            </div>
            {note && <p className="small" role="status">{note}</p>}
            <div className="jr-xpbar">
              <div className="track" role="progressbar" aria-valuenow={Math.round(lvl.progress_percent)} aria-valuemin={0} aria-valuemax={100} aria-label="XP"><div className="fill" style={{ width: `${lvl.progress_percent}%` }} /></div>
              <div className="cap"><span>{me.data.xp} XP</span><span>{lvl.next_name ? L(`${lvl.xp_to_next} XP to ${lvl.next_name}`, `XP ${lvl.xp_to_next} hadi ${lvl.next_name}`) : L("Top level reached 🎉", "Umefika ngazi ya juu 🎉")}</span></div>
            </div>
          </section>

          <ExamPlan mastery={j.data.mastery || []} />

          <div className="jr-tiles">{tiles.map(([e, v, l]) => <div key={l} className="jr-tile"><i aria-hidden>{e}</i><b>{typeof v === "number" ? <CountUp to={v} /> : v}</b><span>{l}</span></div>)}</div>

          <section className="jr-card">
            <h2>{L("Level road", "Njia ya ngazi")}</h2>
            <div className="jr-road" ref={railRef}>
              {j.data.levels.map((lv: any) => {
                const now = lv.level === lvl.level, next = lv.level === lvl.level + 1;
                return (
                  <div key={lv.level} ref={now ? nowRef : undefined} className={`jr-lv ${lv.reached ? "done" : ""} ${now ? "now" : ""} ${next ? "next" : ""}`}>
                    <span className="n">{lv.reached && !now ? "✓" : lv.level}</span>
                    <b>{lv.name}</b><small>{lv.xp} XP</small>
                    {(lv.frames.length > 0 || lv.avatars.length > 0) && (
                      <div className="un" aria-label={L("Unlocks", "Hufungua")}>
                        {lv.frames.map((f: string) => <span key={f} title={f}>{FRAME_GLYPH[f] || "🖼️"}</span>)}
                        {lv.avatars.map((a: string) => <span key={a} title={a}>{AVATAR_EMOJI[a]}</span>)}
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
          </section>

          <section className="jr-card">
            <h2>{L("Last 12 weeks", "Wiki 12 zilizopita")}</h2>
            <div className="jr-cal" role="img" aria-label={L(`${j.data.days.length} learning days in the last 12 weeks`, `Siku ${j.data.days.length} za kujifunza katika wiki 12`)}>
              {cal.map((c) => <span key={c.key} className={`jr-d ${c.on ? "on" : ""} ${c.today ? "today" : ""} ${c.pad ? "pad" : ""}`} title={c.pad ? undefined : c.key} />)}
            </div>
            <div className="jr-legend"><span>{L(`${j.data.days.length} learning days`, `Siku ${j.data.days.length} za kujifunza`)}</span></div>
          </section>

          {j.data.mastery?.length > 0 && (
            <section className="jr-card">
              <h2>{L("Mastery map", "Ramani ya ujuzi")}</h2>
              <div className="jr-mastery">
                {j.data.mastery.slice(0, 6).map((m: any) => (
                  <div key={m.subject_id} className="jr-ms">
                    <div className="jr-ms-h"><b>{m.subject}</b><small className="muted">{m.percent}% · {m.answered} {L("answers", "majibu")}</small></div>
                    <div className="jr-ms-bar" aria-hidden><i style={{ width: `${m.percent}%` }} /></div>
                    <div className="jr-topics">
                      {m.topics.map((tp: any) => (
                        <Link key={tp.topic} href={`/practice/?subject=${m.subject_id}&topic=${encodeURIComponent(tp.topic)}`} className={`jr-tp s${tp.stars} ${tp.ready ? "" : "new"}`} title={L(`${tp.percent}% · tap to practise`, `${tp.percent}% · bonyeza ufanye mazoezi`)}>
                          {tp.topic}<em aria-label={L(`${tp.stars} of 3 stars`, `nyota ${tp.stars} kati ya 3`)}>{tp.ready ? "★".repeat(tp.stars) + "☆".repeat(3 - tp.stars) : "·"}</em>
                        </Link>
                      ))}
                    </div>
                    {m.focus && <Link className="jr-focus" href={`/practice/?subject=${m.subject_id}&topic=${encodeURIComponent(m.focus)}`}>🎯 {L(`Practise next: ${m.focus}`, `Fanya mazoezi: ${m.focus}`)}</Link>}
                  </div>
                ))}
              </div>
            </section>
          )}

          <section className="jr-card">
            <h2>{L("Backgrounds", "Mandhari")}</h2>
            <div className="jr-bgs" role="radiogroup" aria-label={L("Backgrounds", "Mandhari")}>
              {BG_THEMES.map((th) => {
                const open = th.level <= lvl.level;
                return (
                  <button key={th.key || "classic"} type="button" role="radio" aria-checked={bg === th.key} disabled={!open} className={`jr-bg ${bg === th.key ? "on" : ""}`}
                    title={open ? undefined : L(`Unlocks at level ${th.level}`, `Hufunguka ngazi ya ${th.level}`)} onClick={() => { sfx.snap(); setBg(th.key); setBgState(th.key); }}>
                    <i style={{ background: th.swatch }} aria-hidden>{open ? "" : "🔒"}</i><small>{open ? L(th.en, th.sw) : L(`Level ${th.level}`, `Ngazi ${th.level}`)}</small>
                  </button>
                );
              })}
            </div>
          </section>

          <section className="jr-card">
            <h2>{L("Badge shelf", "Rafu ya beji")} <Link className="small" href="/badges/">{L("See all", "Ona zote")}</Link></h2>
            {!shelf.length ? <p className="muted">{L("Your first badge is one quiz away.", "Beji yako ya kwanza iko karibu.")}</p> : (
              <div className="jr-shelf">{shelf.map((b: any, i: number) => (
                <div key={`${b.code}-${i}`} className={`jr-bd t${b.tier_index}`}><span className="em" aria-hidden>{BADGE_EMOJI[b.code] || "🏅"}</span><small><b>{b.name}</b></small><small className="muted">{b.tier_label}</small></div>
              ))}</div>
            )}
          </section>
        </div>
      )}
      {recap && <WeeklyRecap open onClose={() => setRecap(false)} />}
    </Shell>
  );
}
