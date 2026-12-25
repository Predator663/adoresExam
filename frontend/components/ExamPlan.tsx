"use client";
import Link from "next/link";
import { useMemo } from "react";
import { useMine } from "@/lib/mine";
import { useSession } from "@/lib/session";
import type { ExamCard } from "@/lib/types";
import "./engage.css";

type Mastery = { subject: string; subject_id: number; topics: { topic: string; percent: number; ready: boolean; stars: number }[] }[];

/** Exam countdown: for the next exam inside 14 days, one short job per day left, weakest topics first (from her practice answers).
 *  Everything is worked out on the phone from two small lists she already loads. */
export default function ExamPlan({ mastery }: { mastery: Mastery }) {
  const { lang } = useSession();
  const L = (en: string, sw: string) => (lang === "sw" ? sw : en);
  const exams = useMine<ExamCard[]>("/student/exams/");
  const plan = useMemo(() => {
    const now = Date.now(), day = 86400000;
    const next = (exams.data || []).filter((c) => c.state === "upcoming" && new Date(c.start_at).getTime() - now < 14 * day).sort((a, b) => +new Date(a.start_at) - +new Date(b.start_at))[0];
    if (!next) return null;
    const left = Math.max(1, Math.min(7, Math.ceil((new Date(next.start_at).getTime() - now) / day)));
    const m = mastery.find((x) => x.subject === next.subject);
    const weak = (m?.topics || []).filter((t) => t.ready).sort((a, b) => a.percent - b.percent).filter((t) => t.stars < 3);
    const days = Array.from({ length: left }, (_, i) => {
      const last = i === left - 1;
      const t = weak[i % Math.max(1, weak.length)];
      return { i, last, topic: last ? "" : weak.length ? t.topic : "", sid: m?.subject_id };
    });
    return { next, left, days, hasSubject: !!m };
  }, [exams.data, mastery]);
  if (!plan) return null;
  const { next, left, days } = plan;
  return (
    <section className="jr-card ep" aria-label={L("Exam countdown", "Hesabu ya mtihani")}>
      <h2>⏳ {L(`${next.title}: ${left} day${left === 1 ? "" : "s"} to go`, `${next.title}: siku ${left} zimebaki`)}</h2>
      <ol className="ep-list">
        {days.map((d) => (
          <li key={d.i} className={d.i === 0 ? "now" : ""}>
            <span className="ep-d">{d.i === 0 ? L("Today", "Leo") : L(`Day ${d.i + 1}`, `Siku ${d.i + 1}`)}</span>
            <span className="ep-t">{d.last ? L("Rest well and read your exam rules 😴", "Pumzika vizuri na usome kanuni za mtihani 😴") : d.topic ? L(`Practise ${d.topic}`, `Fanya mazoezi: ${d.topic}`) : L(`A quick ${next.subject} quiz`, `Zoezi fupi la ${next.subject}`)}</span>
            {!d.last && d.sid && <Link className="btn sm" href={`/practice/?subject=${d.sid}${d.topic ? `&topic=${encodeURIComponent(d.topic)}` : ""}`}>{L("Go", "Anza")}</Link>}
          </li>
        ))}
      </ol>
      {!plan.hasSubject && <p className="small muted">{L("Do a few practice quizzes in this subject and the plan will aim at your weak topics.", "Fanya mazoezi machache katika somo hili na mpango utalenga mada dhaifu.")}</p>}
    </section>
  );
}
