"use client";
import { ErrorNote, useLoad } from "@/components/ui";
import { api } from "@/lib/api";
import { BADGE_EMOJI } from "@/lib/emoji";

type Row = { label: string; n: number; pct: number };

function Bars({ title, hint, rows }: { title: string; hint: string; rows: Row[] }) {
  return (
    <div className="card gm-card">
      <h3>{title}</h3><p className="muted small">{hint}</p>
      {rows.map((r) => (
        <div key={r.label} className="eb-row"><span>{r.label}</span><div className="eb-bar" role="img" aria-label={`${r.label}: ${r.n} students, ${r.pct}%`}><i style={{ width: `${r.pct}%` }} /></div><b>{r.n} <small className="muted">({r.pct}%)</small></b></div>
      ))}
    </div>
  );
}

/** For administrators: how many students come back, which features they use, and which badges nobody has earned (too hard? or never reachable?). Counts only. */
export default function EngagementBoard() {
  const d = useLoad(() => api<any>("/gamification/admin/engagement/"), []);
  if (d.error) return <ErrorNote error={d.error} retry={d.reload} />;
  if (!d.data) return null;
  const e = d.data;
  return (
    <>
      <div className="gm-two">
        <Bars title="Coming back" hint={`Out of ${e.students} students.`} rows={e.funnel} />
        <Bars title="What they use" hint="In the last 7 days." rows={e.features} />
      </div>
      <div className="card gm-card">
        <h3>Badges nobody has earned yet</h3>
        <p className="muted small">{e.never_earned.length ? "If a badge stays here for weeks, its target may be too high. Change its tiers in Settings below." : "Every badge has been earned by at least one student."}</p>
        <div className="eb-chips">{e.never_earned.map((b: any) => <span key={b.code} className="eb-chip">{BADGE_EMOJI[b.code] || "🏅"} {b.name}</span>)}</div>
      </div>
    </>
  );
}
