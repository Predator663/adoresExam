"use client";
import { useMemo, useState } from "react";
import QuestionView, { hasAnswer, initialValue } from "@/components/QuestionView";
import { Bar, ErrorNote, Loading, useLoad } from "@/components/ui";
import { api, friendly } from "@/lib/api";
import type { Question } from "@/lib/types";
import "./selftest.css";

/** Admin: answer an exam yourself, exactly as a student sees it, then see the result at once.
 *  Nothing is saved: the server marks the answers inside a transaction it rolls back. Backend: GET/POST /exams/<id>/manual-test/. */

type Opt = { id: number; title: string; subject: string; status: string; questions: number };
type Paper = { seed: number; exam: { id: number; title: string; subject: string; duration_minutes: number; allow_skip: boolean; questions: number; total_marks: number; rules_text: string }; questions: Question[] };
type Row = { id: number; number: number; type: string; prompt: string; marks: number; topic: string; your_answer: string; key: string; explanation: string; awarded: number; expected: number; ok: boolean; answered: boolean; state: "full" | "part" | "none" };
type Report = {
  result: { score: number; total: number; percent: number; grade: string; points: number; passed: boolean; pass_mark: number; answered: number; questions: number };
  rows: Row[]; agrees: boolean; problems: string[]; key_audit: { level: string; number: number; text: string }[]; partial: boolean; negative: boolean;
};

export default function ManualTest() {
  const opts = useLoad(() => api<{ exams: Opt[] }>("/exams/selftest/options/"));
  const [exam, setExam] = useState(""), [paper, setPaper] = useState<Paper | null>(null), [i, setI] = useState(0), [vals, setVals] = useState<Record<number, any>>({});
  const [busy, setBusy] = useState(false), [err, setErr] = useState(""), [rep, setRep] = useState<Report | null>(null), [filter, setFilter] = useState<"all" | "wrong">("all");

  async function start() {
    if (!exam) return;
    setBusy(true); setErr(""); setRep(null);
    try {
      const p = await api<Paper>(`/exams/${exam}/manual-test/`);
      const v: Record<number, any> = {};
      p.questions.forEach((q) => { v[q.id] = initialValue(q); });
      setPaper(p); setVals(v); setI(0);
    } catch (e) { setErr(friendly(e)); } finally { setBusy(false); }
  }

  const answered = useMemo(() => (paper ? paper.questions.filter((q) => hasAnswer(q, vals[q.id])).length : 0), [paper, vals]);

  async function submit() {
    if (!paper) return;
    setBusy(true); setErr("");
    try {
      const answers: Record<string, any> = {};
      paper.questions.forEach((q) => { if (hasAnswer(q, vals[q.id])) answers[String(q.id)] = vals[q.id]; });
      const r = await api<Report>(`/exams/${paper.exam.id}/manual-test/`, { body: { answers, order: paper.questions.map((q) => q.id) } });
      setRep(r); setPaper(null); setFilter("all");
      if (typeof window !== "undefined") window.scrollTo({ top: 0 });
    } catch (e) { setErr(friendly(e)); } finally { setBusy(false); }
  }

  if (opts.loading) return <Loading />;
  if (opts.error) return <ErrorNote error={opts.error} retry={opts.reload} />;

  // ---- 3. the result
  if (rep) {
    const r = rep.result, shown = rep.rows.filter((x) => filter === "all" || x.state !== "full");
    return (
      <div className="st">
        <section className={`st-card st-score ${r.passed ? "good" : "bad"}`} role="status">
          <span className="small muted">Your result (shown at once, as a student would see it)</span>
          <b className="st-big">{r.score} / {r.total}</b>
          <span>{r.percent}% · Grade {r.grade} · {r.passed ? "Pass" : `Below the pass mark (${r.pass_mark}%)`}</span>
          <span className="small muted">{r.answered} of {r.questions} answered</span>
        </section>
        <section className={`st-card st-verdict ${rep.agrees ? "good" : "bad"}`}>
          <b>{rep.agrees ? "✅ The marking agrees with an independent calculation" : "❌ The marking does not agree with the independent calculation"}</b>
          {rep.problems.map((p, k) => <span key={k} className="small bad">{p}</span>)}
          <span className="small muted">Nothing was saved. This attempt is not in any report, ranking or student record.</span>
        </section>
        <section className="st-card">
          <div className="st-toolbar">
            <h2>Question by question</h2>
            <div className="st-seg" role="group" aria-label="Show">
              <button type="button" aria-pressed={filter === "all"} onClick={() => setFilter("all")}>All</button>
              <button type="button" aria-pressed={filter === "wrong"} onClick={() => setFilter("wrong")}>Not fully right</button>
            </div>
          </div>
          <div className="st-q">
            {shown.length === 0 && <p className="muted">Every answer was fully right.</p>}
            {shown.map((x) => (
              <article key={x.id} className={`st-r ${x.state}`}>
                <header><b>Q{x.number}</b><span className="st-mk">{x.awarded} / {x.marks}</span>{x.topic && <small className="muted">{x.topic}</small>}{!x.ok && <span className="st-pill bad">marks differ: expected {x.expected}</span>}</header>
                <p className="st-prompt">{x.prompt}</p>
                <dl>
                  <dt>Your answer</dt><dd className={x.state === "full" ? "good" : "bad"}>{x.your_answer}</dd>
                  {x.state !== "full" && <><dt>Correct answer</dt><dd>{x.key}</dd></>}
                  {x.explanation && <><dt>Explanation</dt><dd className="muted">{x.explanation}</dd></>}
                </dl>
              </article>
            ))}
          </div>
        </section>
        {rep.key_audit.length > 0 && (
          <section className="st-card"><h2>Answer key notes</h2><ul className="st-list">{rep.key_audit.map((k, n) => <li key={n} className={k.level === "error" ? "bad" : ""}><b>Q{k.number}</b> {k.level === "error" ? "🔴" : "🟡"} {k.text}</li>)}</ul></section>
        )}
        <div className="st-actions"><button type="button" className="btn primary" onClick={start} disabled={busy}>↻ Take it again</button><button type="button" className="btn" onClick={() => { setRep(null); setPaper(null); }}>Choose another exam</button></div>
      </div>
    );
  }

  // ---- 2. answering
  if (paper) {
    const q = paper.questions[i], total = paper.questions.length, last = i === total - 1;
    return (
      <div className="st">
        <section className="st-card st-head">
          <div><b>{paper.exam.title}</b><div className="small muted">Question {i + 1} of {total} · {q.marks} mark{q.marks === 1 ? "" : "s"} · admin test, no time limit</div></div>
          <Bar value={(answered / total) * 100} label="Answered" />
          <div className="st-dots" role="group" aria-label="Jump to a question">
            {paper.questions.map((x, k) => <button key={x.id} type="button" className={`${k === i ? "now" : ""} ${hasAnswer(x, vals[x.id]) ? "done" : ""}`} aria-label={`Question ${k + 1}${hasAnswer(x, vals[x.id]) ? ", answered" : ""}`} onClick={() => setI(k)}>{k + 1}</button>)}
          </div>
        </section>
        <section className="st-card" key={q.id}>
          <QuestionView q={q} value={vals[q.id]} onChange={(v) => setVals((s) => ({ ...s, [q.id]: v }))} />
        </section>
        {err && <p className="bad" role="alert">{err}</p>}
        <div className="st-actions">
          <button type="button" className="btn" disabled={i === 0} onClick={() => setI(i - 1)}>← Back</button>
          {!last ? <button type="button" className="btn primary" onClick={() => setI(i + 1)}>Next →</button>
            : <button type="button" className="btn primary" disabled={busy} onClick={submit}>{busy ? "Marking…" : "Submit and see my result"}</button>}
        </div>
        {!last && <button type="button" className="btn st-finish" disabled={busy} onClick={submit}>Submit now ({answered} of {total} answered)</button>}
      </div>
    );
  }

  // ---- 1. choose
  const exams = opts.data?.exams.filter((e) => e.questions > 0) || [];
  return (
    <div className="st">
      <section className="st-card">
        <h1>Take an exam yourself</h1>
        <p className="muted">Answer an exam on screen exactly as a student does, with the same question screens, then see your marks, the correct answers and the explanations at once. Nothing is saved, so no result, ranking or points are created.</p>
        <label className="st-pick">Exam
          <select value={exam} onChange={(e) => setExam(e.target.value)}>
            <option value="">Choose an exam…</option>
            {exams.map((e) => <option key={e.id} value={e.id}>{e.title} · {e.subject} · {e.questions} questions · {e.status}</option>)}
          </select>
        </label>
        <button type="button" className="btn primary st-run" disabled={!exam || busy} onClick={start}>{busy ? "Opening…" : "▶ Start"}</button>
        {err && <p className="bad" role="alert">{err}</p>}
      </section>
    </div>
  );
}
