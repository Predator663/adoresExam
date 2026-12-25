"use client";
import { useState } from "react";
import { ErrorNote, Loading, useLoad } from "@/components/ui";
import { api, friendly } from "@/lib/api";
import { eatDate } from "@/lib/clock";
import "./selftest.css";

/** Admin: "Test an exam". A robot student sits the exam (the real start / answer / submit / marking code, on a throwaway copy that is never saved)
 *  and the result is compared with an independent calculation. Backend: GET /exams/selftest/options/, POST /exams/<id>/self-test/. */

type Opt = { id: number; title: string; subject: string; status: string; questions: number; start_at: string | null };
type Row = { number: number; type: string; given: string; expected: number; awarded: number; ok: boolean };
type Scn = { key: string; label: string; ok: boolean; error?: string; score?: number; total?: number; percent?: number; grade?: string; passed?: boolean; expected_score?: number; seconds?: number; mismatches: string[]; rows: Row[] };
type Key = { level: "error" | "warn"; number: number; text: string };
type Report = {
  ok: boolean; marking_ok: boolean; seconds: number; seed: number; ran_at: string; key_errors: number; key_warnings: number; problems: string[]; key_audit: Key[]; scenarios: Scn[];
  exam: { id: number; title: string; subject: string; status: string; questions: number; voided: number; total_marks: number; partial: boolean; negative: boolean };
};

const TYPE: Record<string, string> = { mcq_single: "Choose one", mcq_multi: "Choose several", true_false: "True / false", matching: "Matching", fill_blank: "Fill in", fill_multi: "Several blanks", ordering: "Ordering" };

export default function ExamSelfTest() {
  const opts = useLoad(() => api<{ exams: Opt[]; scenarios: { key: string; label: string }[] }>("/exams/selftest/options/"));
  const [exam, setExam] = useState(""), [busy, setBusy] = useState(false), [err, setErr] = useState(""), [rep, setRep] = useState<Report | null>(null), [open, setOpen] = useState<string>("");

  async function run() {
    if (!exam) return;
    setBusy(true); setErr(""); setRep(null);
    try {
      const r = await api<Report>(`/exams/${exam}/self-test/`, { body: {} });
      setRep(r); setOpen(r.scenarios.find((s) => !s.ok)?.key || "");
    } catch (e) { setErr(friendly(e)); } finally { setBusy(false); }
  }

  if (opts.loading) return <Loading />;
  if (opts.error) return <ErrorNote error={opts.error} retry={opts.reload} />;
  const exams = opts.data?.exams || [];

  return (
    <div className="st">
      <section className="st-card">
        <h1>Test an exam</h1>
        <p className="muted">A robot student sits the exam, answers it in several ways, and the system checks every mark, the grade and the answer key. Nothing is saved: no real results, rankings or points are touched.</p>
        <label className="st-pick">Exam
          <select value={exam} onChange={(e) => { setExam(e.target.value); setRep(null); }}>
            <option value="">Choose an exam…</option>
            {exams.map((e) => <option key={e.id} value={e.id}>{e.title} · {e.subject} · {e.questions} questions · {e.status}</option>)}
          </select>
        </label>
        <button type="button" className="btn primary st-run" disabled={!exam || busy} onClick={run}>{busy ? "Testing…" : "▶ Run the test"}</button>
        {busy && <p className="small muted" role="status">The robot is answering. This takes a few seconds for a long exam.</p>}
        {err && <p className="bad" role="alert">{err}</p>}
      </section>

      {rep && (
        <>
          <section className={`st-card st-verdict ${rep.ok ? "good" : "bad"}`} role="status">
            <b>{rep.ok ? "✅ All checks passed" : rep.marking_ok ? "⚠️ Marking is right, but the answer key has problems" : "❌ Some marks are wrong"}</b>
            <span className="small">{rep.exam.title} · {rep.exam.questions} questions · {rep.exam.total_marks} marks · {rep.seconds}s · {eatDate(rep.ran_at, { hour: "2-digit", minute: "2-digit", second: "2-digit" })}</span>
            <span className="small muted">
              {rep.exam.partial ? "Partial marks on" : "Partial marks off"} · {rep.exam.negative ? "Negative marking on" : "No negative marking"}{rep.exam.voided ? ` · ${rep.exam.voided} voided question(s) left out` : ""}
            </span>
          </section>

          {rep.problems.length > 0 && <section className="st-card"><h2>What went wrong</h2><ul className="st-list">{rep.problems.map((p, i) => <li key={i}>{p}</li>)}</ul></section>}

          <section className="st-card">
            <h2>How the robot did</h2>
            <p className="small muted">“Expected” comes from a separate calculation. Each line is the robot's result as a student would see it, shown at once.</p>
            <div className="st-scn">
              {rep.scenarios.map((s) => (
                <div key={s.key} className={`st-s ${s.ok ? "ok" : "no"}`}>
                  <button type="button" className="st-sh" aria-expanded={open === s.key} onClick={() => setOpen(open === s.key ? "" : s.key)}>
                    <span className="st-ic" aria-hidden>{s.ok ? "✓" : "✗"}</span>
                    <span className="st-lab">{s.label}</span>
                    <span className="st-sc">{s.error ? "could not run" : <>{s.score}/{s.total} · {s.percent}% · {s.grade}</>}</span>
                  </button>
                  {open === s.key && (
                    <div className="st-sb">
                      {s.error && <p className="bad">{s.error}</p>}
                      {s.mismatches.length > 0 && <ul className="st-list bad">{s.mismatches.map((m, i) => <li key={i}>{m}</li>)}</ul>}
                      {s.expected_score !== undefined && <p className="small">Expected score {s.expected_score} · system score {s.score} · {s.passed ? "pass" : "fail"}</p>}
                      <div className="tbl-wrap">
                        <table className="st-t"><thead><tr><th>#</th><th>Type</th><th>Robot's answer</th><th>Expected</th><th>Given</th></tr></thead>
                          <tbody>{s.rows.map((r) => <tr key={r.number} className={r.ok ? "" : "st-bad"}><td>{r.number}</td><td>{TYPE[r.type] || r.type}</td><td className="st-ans">{r.given}</td><td>{r.expected}</td><td>{r.awarded}</td></tr>)}</tbody>
                        </table>
                      </div>
                    </div>
                  )}
                </div>
              ))}
            </div>
          </section>

          <section className="st-card">
            <h2>Answer key check {rep.key_errors + rep.key_warnings === 0 && <span className="st-pill ok">clean</span>}</h2>
            {rep.key_audit.length === 0 ? <p className="muted">No problems found in the questions or answers.</p> : (
              <ul className="st-list">{rep.key_audit.map((k, i) => <li key={i} className={k.level === "error" ? "bad" : ""}><b>Q{k.number}</b> {k.level === "error" ? "🔴" : "🟡"} {k.text}</li>)}</ul>
            )}
            <p className="small muted">This looks for answers that cannot work: a correct answer that is not an option, two identical options, empty blanks, a wrong order key. It cannot know whether the teacher chose the right option, so also read the questions your students answered worst.</p>
          </section>
        </>
      )}
    </div>
  );
}
