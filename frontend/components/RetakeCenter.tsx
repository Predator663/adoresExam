"use client";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { ErrorNote, Loading, Modal, useLoad } from "@/components/ui";
import { useToast } from "@/components/SubmitFlow";
import { api, friendly } from "@/lib/api";
import { eatDate } from "@/lib/clock";
import { errorLines, fromIso, toIso } from "@/lib/staff";
import "./retakes.css";

/** Admin: give a retake or extra time, with conditions, to any student.
 *  WHO: pick students, or a group (classes and/or a result: did not sit, still writing, time ran out, submitted, failed, below N%), or everyone.
 *  WHEN: opens now or later, expires never / after N hours or days / at a time.  HOW: the exam's own length or a custom one, extra minutes,
 *  1 to 5 sittings.  A preview shows exactly who would get it before anything is saved.  The second tab lists every permission and takes unused ones back.
 *  Backend: exams/grants.py (GET /exams/<id>/grants/, POST .../grants/preview/, .../grants/issue/, .../grants/revoke/). */

type ExamOpt = { id: number; title: string; subject: string; status: string; start_at: string; end_at: string | null; classes: string[] };
type Opts = { exams: ExamOpt[]; classes: { id: number; label: string }[] };
type Person = { id: number; name: string; class: string; index: string };
type Sample = { id: number; name: string; class: string; index: string; outcome: string; outcome_label: string; percent: number | null; action: "new" | "replace" | "skip" };
type Preview = {
  matched: number; not_eligible: number; will_get: number; will_replace: number; already_has: number;
  breakdown: { never_started: number; still_writing: number; finished: number }; sample: Sample[]; by_outcome: Record<string, number>;
};
type Row = {
  id: number; student_id: number; name: string; index: string; class: string; kind: "retake" | "extra_time"; status: "active" | "scheduled" | "expired" | "used" | "revoked";
  reason: string; extra_minutes: number; duration_minutes: number | null; attempts_allowed: number; uses: number;
  available_from: string | null; expires_at: string | null; created_at: string; used_at: string | null; revoked_at: string | null; granted_by: string;
};
type Listing = { summary: Record<string, number>; total: number; rows: Row[] };

const OUTCOMES: [string, string][] = [["not_started", "Did not sit"], ["writing", "Still writing"], ["timed_out", "Time ran out (auto-submitted)"], ["submitted", "Submitted"], ["failed", "Failed (below the pass mark)"]];
const STATUS: [string, string][] = [["active", "Can start now"], ["scheduled", "Opens later"], ["expired", "Expired"], ["used", "Used"], ["revoked", "Taken back"]];
const STATUS_LABEL: Record<string, string> = Object.fromEntries(STATUS);
const when = (iso: string | null) => (iso ? eatDate(iso, { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" }) : "");
const examLabel = (e: ExamOpt) => `${e.title} · ${e.subject} · ${eatDate(e.start_at, { day: "numeric", month: "short" })}${e.status === "live" ? " · LIVE" : ""}`;
const plural = (n: number, w: string) => `${n} ${w}${n === 1 ? "" : "s"}`;
const inAnHour = () => fromIso(new Date(Date.now() + 3600_000).toISOString());

/** The conditions of one permission, in words. */
function conditions(r: Row): string {
  const parts: string[] = [];
  if (r.kind === "extra_time") return `+${r.extra_minutes} min`;
  if (r.available_from) parts.push(`opens ${when(r.available_from)}`);
  if (r.expires_at) parts.push(`until ${when(r.expires_at)}`);
  parts.push(r.duration_minutes ? `${r.duration_minutes} min` : "exam length");
  if (r.extra_minutes) parts.push(`+${r.extra_minutes} min`);
  parts.push(r.attempts_allowed > 1 ? `${r.uses} of ${r.attempts_allowed} sittings used` : "1 sitting");
  return parts.join(" · ");
}

export default function RetakeCenter() {
  const opts = useLoad(() => api<Opts>("/exams/not-submitted/options/"));
  const [exam, setExam] = useState(""), [tab, setTab] = useState<"give" | "list">("give");
  const { toast, show } = useToast();
  const [listKey, setListKey] = useState(0);  // bumped after a change so the list reloads

  // The Not submitted screen and the exam page link here with ?exam=<id> (and &tab=list).
  useEffect(() => {
    const p = new URLSearchParams(location.search);
    if (p.get("exam")) setExam(p.get("exam") || "");
    if (p.get("tab") === "list") setTab("list");
  }, []);
  useEffect(() => { if (!exam && opts.data?.exams.length) setExam(String(opts.data.exams[0].id)); }, [opts.data, exam]);

  if (opts.loading) return <Loading />;
  if (opts.error || !opts.data) return <ErrorNote error={opts.error} retry={opts.reload} />;
  if (!opts.data.exams.length) return <div className="card"><p className="muted">No exam has started yet. This page fills in as soon as an exam begins.</p></div>;
  const current = opts.data.exams.find((e) => String(e.id) === exam);

  return (
    <div className="rc">
      <h1>Retake &amp; extra time</h1>
      <p className="muted">Let any student sit an exam again, or give her more minutes, under conditions you choose. Every permission is kept in the history and in the audit log.</p>
      <div className="card">
        <label className="field"><span>Exam</span>
          <select className="input" value={exam} onChange={(e) => setExam(e.target.value)}>
            {opts.data.exams.map((e) => <option key={e.id} value={e.id}>{examLabel(e)}</option>)}
          </select></label>
      </div>
      <div className="rc-tabs" role="tablist">
        <button type="button" role="tab" aria-selected={tab === "give"} className={tab === "give" ? "on" : ""} onClick={() => setTab("give")}>Give permission</button>
        <button type="button" role="tab" aria-selected={tab === "list"} className={tab === "list" ? "on" : ""} onClick={() => setTab("list")}>Given so far</button>
      </div>
      {current && tab === "give" && <Give key={exam} exam={current} classes={opts.data.classes} show={show} onDone={() => setListKey((k) => k + 1)} goList={() => setTab("list")} />}
      {current && tab === "list" && <Given key={exam + ":" + listKey} exam={current} classes={opts.data.classes} show={show} goGive={() => setTab("give")} />}
      {toast}
    </div>
  );
}

/* ------------------------------------------------------------------ give */

function Give({ exam, classes, show, onDone, goList }: { exam: ExamOpt; classes: Opts["classes"]; show: (k: "ok" | "err", t: string, x?: string) => void; onDone: () => void; goList: () => void }) {
  const [kind, setKind] = useState<"retake" | "extra_time">("retake");
  const [mode, setMode] = useState<"students" | "group" | "everyone">("students");
  const [picked, setPicked] = useState<Person[]>([]), [q, setQ] = useState(""), [found, setFound] = useState<Person[]>([]);
  const [classIds, setClassIds] = useState<number[]>([]), [outcomes, setOutcomes] = useState<string[]>([]), [below, setBelow] = useState("");
  const [opens, setOpens] = useState<"now" | "at">("now"), [opensAt, setOpensAt] = useState(inAnHour);
  const [expires, setExpires] = useState<"never" | "in" | "at">("never"), [expN, setExpN] = useState("24"), [expUnit, setExpUnit] = useState<"hours" | "days">("hours"), [expAt, setExpAt] = useState(inAnHour);
  const [useOwnLength, setUseOwnLength] = useState(false), [length, setLength] = useState("40");
  const [extra, setExtra] = useState("0"), [sittings, setSittings] = useState("1");
  const [onExisting, setOnExisting] = useState<"skip" | "replace">("skip"), [notify, setNotify] = useState(true);
  const [reason, setReason] = useState("");
  const [prev, setPrev] = useState<Preview | null>(null), [prevErr, setPrevErr] = useState(""), [prevBusy, setPrevBusy] = useState(false);
  const [ask, setAsk] = useState(false), [sure, setSure] = useState(false), [working, setWorking] = useState(false), [askErr, setAskErr] = useState("");
  const seq = useRef(0);

  // find students by name, username or index number
  useEffect(() => {
    if (q.trim().length < 2) { setFound([]); return; }
    const t = setTimeout(() => {
      api<any[]>(`/students/?q=${encodeURIComponent(q.trim())}`)
        .then((r) => setFound(r.slice(0, 8).map((s) => ({ id: s.id, name: `${s.first_name || ""} ${s.last_name || ""}`.trim() || s.username, class: s.class_name || s.school_class_name || "", index: s.index_number || "" }))))
        .catch(() => setFound([]));
    }, 350);
    return () => clearTimeout(t);
  }, [q]);

  const whoBody = useMemo(() => {
    if (mode === "students") return picked.length ? { student_ids: picked.map((p) => p.id) } : null;
    if (mode === "everyone") return { everyone: true };
    const b: Record<string, unknown> = {};
    if (classIds.length) b.class_ids = classIds;
    if (outcomes.length) b.outcomes = outcomes;
    if (below.trim()) b.below_percent = Number(below);
    return Object.keys(b).length ? b : null;
  }, [mode, picked, classIds, outcomes, below]);

  /** The conditions as the server wants them; `final` computes "in N hours" from this very moment. */
  const termsBody = useCallback((): Record<string, unknown> => {
    if (kind === "extra_time") return { kind, extra_minutes: Number(extra) || 0 };
    const b: Record<string, unknown> = { kind, on_existing: onExisting, notify, attempts_allowed: Number(sittings) || 1 };
    if (opens === "at" && opensAt) b.available_from = toIso(opensAt);
    if (expires === "in") b.expires_at = new Date(Date.now() + (Number(expN) || 0) * (expUnit === "days" ? 86_400_000 : 3_600_000)).toISOString();
    if (expires === "at" && expAt) b.expires_at = toIso(expAt);
    if (useOwnLength) b.duration_minutes = Number(length) || 0;
    if (Number(extra) > 0) b.extra_minutes = Number(extra);
    return b;
  }, [kind, extra, onExisting, notify, sittings, opens, opensAt, expires, expN, expUnit, expAt, useOwnLength, length]);

  /** Mistakes the person can fix before asking the server. */
  const problem = useMemo(() => {
    if (kind === "extra_time") return !(Number(extra) >= 1 && Number(extra) <= 240) ? "Extra minutes must be from 1 to 240." : "";
    if (opens === "at" && !opensAt) return "Choose when it opens.";
    if (expires === "at" && !expAt) return "Choose when it expires.";
    if (expires === "in" && !(Number(expN) > 0)) return "Say how long it stays open.";
    if (opens === "at" && expires === "at" && expAt <= opensAt) return "It must expire after it opens.";
    if (expires === "at" && expAt <= fromIso(new Date().toISOString())) return "The expiry time has already passed.";
    if (useOwnLength && !(Number(length) >= 5 && Number(length) <= 480)) return "The sitting must be from 5 to 480 minutes.";
    if (Number(extra) < 0 || Number(extra) > 240) return "Extra minutes must be from 0 to 240.";
    if (!(Number(sittings) >= 1 && Number(sittings) <= 5)) return "Sittings must be from 1 to 5.";
    if (mode === "group" && below.trim() && !(Number(below) >= 1 && Number(below) <= 100)) return "The percentage must be from 1 to 100.";
    return "";
  }, [kind, extra, opens, opensAt, expires, expAt, expN, useOwnLength, length, sittings, mode, below]);

  // the preview: who would get it, from the server, without saving anything
  const key = JSON.stringify([exam.id, whoBody, problem ? null : kind === "extra_time" ? { kind, e: extra } : { ...termsBody(), expires_at: expires === "in" ? `${expN}${expUnit}` : (termsBody() as any).expires_at }]);
  useEffect(() => {
    if (!whoBody || problem) { setPrev(null); setPrevErr(problem); return; }
    const mine = ++seq.current;
    setPrevBusy(true);
    const t = setTimeout(() => {
      api<Preview>(`/exams/${exam.id}/grants/preview/`, { body: { who: whoBody, ...termsBody() } })
        .then((r) => { if (seq.current === mine) { setPrev(r); setPrevErr(""); } })
        .catch((e: any) => { if (seq.current === mine) { setPrev(null); setPrevErr(errorLines(e?.data, friendly(e)).join(" ")); } })
        .finally(() => { if (seq.current === mine) setPrevBusy(false); });
    }, 450);
    return () => clearTimeout(t);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key]);

  const gets = (prev?.will_get || 0) + (prev?.will_replace || 0);
  const writingN = kind === "retake" ? prev?.breakdown.still_writing || 0 : 0;
  const ready = !!whoBody && !problem && !!prev && gets > 0 && reason.trim().length >= 3;

  async function submit() {
    if (!whoBody) return;
    setWorking(true); setAskErr("");
    try {
      const r = await api<{ granted: number; replaced: number; already_allowed: number; not_eligible: number }>(`/exams/${exam.id}/grants/issue/`, { body: { who: whoBody, reason: reason.trim(), ...termsBody() } });
      const bits = [r.replaced ? `${r.replaced} replaced the permission they had.` : "", r.already_allowed ? `${r.already_allowed} already had one and were skipped.` : "", r.not_eligible ? `${r.not_eligible} are not on this exam.` : "",
        kind === "retake" && notify ? "They were told in the app." : ""].filter(Boolean).join(" ");
      show("ok", `${plural(r.granted, "student")} ${kind === "retake" ? "allowed to sit again" : "given extra time"}`, bits);
      setAsk(false); setSure(false); setReason(""); setPicked([]); setQ(""); setFound([]); onDone();
    } catch (e: any) { setAskErr(errorLines(e?.data, friendly(e)).join(" ")); }
    setWorking(false);
  }

  const toggle = <T,>(list: T[], v: T, set: (l: T[]) => void) => set(list.includes(v) ? list.filter((x) => x !== v) : [...list, v]);
  const radio = (on: boolean, label: string, click: () => void, name: string) => <label className={on ? "on" : ""}><input type="radio" name={name} checked={on} onChange={click} />{label}</label>;

  const summary: string[] = [];
  if (kind === "retake") {
    summary.push(opens === "at" && opensAt ? `Opens ${eatDate(toIso(opensAt) || "", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" })}.` : "Can start right away.");
    summary.push(expires === "never" ? "Never expires." : expires === "in" ? `Expires ${expN} ${expUnit} from now.` : `Expires ${eatDate(toIso(expAt) || "", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" })}.`);
    summary.push(`${useOwnLength ? `${length} minutes` : "The exam's own length"}${Number(extra) > 0 ? `, plus ${extra} extra minutes` : ""}.`);
    summary.push(Number(sittings) > 1 ? `Covers ${sittings} sittings.` : "One sitting.");
  } else summary.push(`${extra} extra minutes: added at once for a student writing now, kept for her next start if she is not.`);

  return (
    <>
      <div className="card">
        <div className="rc-step"><b>1</b><h3>What do you want to give?</h3></div>
        <div className="rc-seg" role="radiogroup" aria-label="What to give">
          {radio(kind === "retake", "A retake: sit the exam again", () => setKind("retake"), "kind")}
          {radio(kind === "extra_time", "Extra time", () => setKind("extra_time"), "kind")}
        </div>
      </div>

      <div className="card">
        <div className="rc-step"><b>2</b><h3>Who?</h3></div>
        <div className="rc-seg" role="radiogroup" aria-label="Who">
          {radio(mode === "students", "Pick students", () => setMode("students"), "mode")}
          {radio(mode === "group", "A class or a result group", () => setMode("group"), "mode")}
          {radio(mode === "everyone", "Everyone on this exam", () => setMode("everyone"), "mode")}
        </div>
        {mode === "students" && (
          <>
            <label className="field"><span>Find a student (name, username or index number)</span><input className="input" value={q} onChange={(e) => setQ(e.target.value)} placeholder="Type at least 2 letters" /></label>
            <div className="rc-found">{found.filter((f) => !picked.some((p) => p.id === f.id)).map((f) => <button key={f.id} type="button" className="btn" onClick={() => setPicked([...picked, f])}>+ {f.name}{f.class ? ` · ${f.class}` : ""}</button>)}</div>
            {picked.length > 0 && (
              <div className="rc-chips" aria-label="Chosen students">
                {picked.map((p) => <span key={p.id} className="rc-chip">{p.name}<button type="button" aria-label={`Remove ${p.name}`} onClick={() => setPicked(picked.filter((x) => x.id !== p.id))}>✕</button></span>)}
              </div>
            )}
            {!picked.length && <p className="muted small">No student chosen yet. To choose many at once, use “A class or a result group”.</p>}
          </>
        )}
        {mode === "group" && (
          <>
            <p className="muted small">Choose one or more. A student matching ANY chosen result group is included, inside the classes you tick (none ticked = all classes). Her latest sitting decides.</p>
            <h4 style={{ margin: ".3rem 0" }}>Classes</h4>
            <div className="rc-checks">{classes.map((c) => <label key={c.id} className="switch"><input type="checkbox" checked={classIds.includes(c.id)} onChange={() => toggle(classIds, c.id, setClassIds)} />{c.label}</label>)}</div>
            <h4 style={{ margin: ".6rem 0 .3rem" }}>Result</h4>
            <div className="rc-checks">{OUTCOMES.map(([k, l]) => <label key={k} className="switch"><input type="checkbox" checked={outcomes.includes(k)} onChange={() => toggle(outcomes, k, setOutcomes)} />{l}{prev?.by_outcome && k in prev.by_outcome ? <small className="muted"> ({prev.by_outcome[k]})</small> : null}</label>)}</div>
            <label className="field"><span>Scored below this percentage (optional)</span><input className="input" type="number" min={1} max={100} value={below} onChange={(e) => setBelow(e.target.value)} placeholder="e.g. 40" style={{ maxWidth: 160 }} /></label>
          </>
        )}
        {mode === "everyone" && <p className="rc-warn">Everyone on this exam, up to 500 students at a time. Use a class if there are more.</p>}
      </div>

      <div className="card">
        <div className="rc-step"><b>3</b><h3>{kind === "retake" ? "Conditions" : "How many minutes?"}</h3></div>
        {kind === "extra_time" ? (
          <label className="field"><span>Extra minutes (1 to 240)</span><input className="input" type="number" min={1} max={240} value={extra} onChange={(e) => setExtra(e.target.value)} style={{ maxWidth: 160 }} /></label>
        ) : (
          <>
            <div className="rc-two">
              <div className="field"><span>When can she start?</span>
                <div className="rc-seg" role="radiogroup" aria-label="Opens">{radio(opens === "now", "Right away", () => setOpens("now"), "opens")}{radio(opens === "at", "From a time", () => setOpens("at"), "opens")}</div>
                {opens === "at" && <input className="input" type="datetime-local" value={opensAt} onChange={(e) => setOpensAt(e.target.value)} aria-label="Opens at" />}
              </div>
              <div className="field"><span>When does the permission end?</span>
                <div className="rc-seg" role="radiogroup" aria-label="Expires">{radio(expires === "never", "Never", () => setExpires("never"), "exp")}{radio(expires === "in", "After…", () => setExpires("in"), "exp")}{radio(expires === "at", "At a time", () => setExpires("at"), "exp")}</div>
                {expires === "in" && <div className="rc-inline"><input className="input" type="number" min={1} value={expN} onChange={(e) => setExpN(e.target.value)} aria-label="Amount" style={{ maxWidth: 100 }} />
                  <select className="input" value={expUnit} onChange={(e) => setExpUnit(e.target.value as "hours" | "days")} aria-label="Unit"><option value="hours">hours</option><option value="days">days</option></select></div>}
                {expires === "at" && <input className="input" type="datetime-local" value={expAt} onChange={(e) => setExpAt(e.target.value)} aria-label="Expires at" />}
                <small className="muted">A sitting she has already started is never cut short.</small>
              </div>
            </div>
            <div className="rc-two">
              <div className="field"><span>Length of the sitting</span>
                <div className="rc-seg" role="radiogroup" aria-label="Length">{radio(!useOwnLength, "Same as the exam", () => setUseOwnLength(false), "len")}{radio(useOwnLength, "Choose minutes", () => setUseOwnLength(true), "len")}</div>
                {useOwnLength && <input className="input" type="number" min={5} max={480} value={length} onChange={(e) => setLength(e.target.value)} aria-label="Minutes" style={{ maxWidth: 140 }} />}
              </div>
              <label className="field"><span>Extra minutes on top (0 to 240)</span><input className="input" type="number" min={0} max={240} value={extra} onChange={(e) => setExtra(e.target.value)} style={{ maxWidth: 140 }} /></label>
              <label className="field"><span>Sittings this permission covers</span>
                <select className="input" value={sittings} onChange={(e) => setSittings(e.target.value)} style={{ maxWidth: 220 }}>{[1, 2, 3, 4, 5].map((n) => <option key={n} value={n}>{n === 1 ? "1 (one retake)" : `${n} sittings`}</option>)}</select></label>
            </div>
            <label className="field"><span>If a student already has a permission</span>
              <div className="rc-seg" role="radiogroup" aria-label="Existing permission">{radio(onExisting === "skip", "Keep hers (skip her)", () => setOnExisting("skip"), "ex")}{radio(onExisting === "replace", "Replace it with this one", () => setOnExisting("replace"), "ex")}</div></label>
            <label className="switch"><input type="checkbox" checked={notify} onChange={(e) => setNotify(e.target.checked)} /> Tell the students in the app</label>
          </>
        )}
        {problem && <p className="no" role="alert">⚠ {problem}</p>}
      </div>

      <div className="card">
        <div className="rc-step"><b>4</b><h3>Check and confirm</h3></div>
        <div className="rc-preview" aria-live="polite">
          {!whoBody && <p className="muted">Choose who first. You will see exactly who would get it before anything is saved.</p>}
          {whoBody && prevBusy && !prev && <p className="muted">Checking…</p>}
          {whoBody && prevErr && !problem && <p className="no" role="alert">⚠ {prevErr}</p>}
          {prev && (
            <>
              <div className="rc-nums">
                <div className="rc-num"><b>{prev.will_get}</b><small>will get it</small></div>
                {prev.will_replace > 0 && <div className="rc-num"><b>{prev.will_replace}</b><small>replace theirs</small></div>}
                {prev.already_has > 0 && <div className="rc-num"><b>{prev.already_has}</b><small>already have one (skipped)</small></div>}
                {prev.not_eligible > 0 && <div className="rc-num"><b>{prev.not_eligible}</b><small>not on this exam</small></div>}
              </div>
              {kind === "retake" && (prev.breakdown.never_started > 0 || prev.breakdown.finished > 0 || writingN > 0) && (
                <ul className="small rc-summary">
                  {prev.breakdown.never_started > 0 && <li>{prev.breakdown.never_started} did not sit: they start for the first time.</li>}
                  {prev.breakdown.finished > 0 && <li>{prev.breakdown.finished} have finished: they sit again, and the new sitting is the latest one.</li>}
                  {writingN > 0 && <li><b>{writingN} are still writing:</b> they get the next sitting only after they finish the one they are on.</li>}
                </ul>
              )}
              <ul className="small rc-summary">{summary.map((s, i) => <li key={i}>{s}</li>)}</ul>
              {prev.sample.length > 0 && (
                <div className="rc-tablewrap">
                  <table className="rc-table"><thead><tr><th>Student</th><th>Class</th><th>Now</th><th>Action</th></tr></thead>
                    <tbody>{prev.sample.map((s) => <tr key={s.id}><td>{s.name}<br /><small>{s.index}</small></td><td>{s.class}</td><td>{s.outcome_label}{s.percent !== null ? <small> · {s.percent}%</small> : null}</td>
                      <td><span className="rc-act">{s.action === "new" ? "Gets it" : s.action === "replace" ? "Replaces hers" : "Skipped"}</span></td></tr>)}</tbody></table>
                  {prev.matched > prev.sample.length && <p className="muted small">Showing {prev.sample.length} of {prev.matched} students.</p>}
                </div>
              )}
            </>
          )}
        </div>
        <label className="field"><span>Reason (kept in the audit log)</span><input className="input" value={reason} maxLength={300} onChange={(e) => setReason(e.target.value)} placeholder="e.g. Was ill, phone broke, no network at home" /></label>
        <div className="row">
          <button type="button" className="btn primary" disabled={!ready} onClick={() => { setSure(false); setAskErr(""); setAsk(true); }}>{kind === "retake" ? "Allow to sit again…" : "Give extra time…"}</button>
          <button type="button" className="btn" onClick={goList}>See what was given</button>
        </div>
        {whoBody && prev && gets === 0 && <p className="muted small">Nobody would get anything new (everyone matched already has one).</p>}
      </div>

      {ask && (
        <Modal label="Confirm" onClose={() => !working && setAsk(false)}>
          <h2>{kind === "retake" ? `Allow ${plural(gets, "student")} to sit again?` : `Give ${extra} extra minutes to ${plural(gets, "student")}?`}</h2>
          <p>{exam.title}</p>
          <ul className="small rc-summary">{summary.map((s, i) => <li key={i}>{s}</li>)}{prev && prev.will_replace > 0 && <li>{prev.will_replace} will have their old permission taken back.</li>}</ul>
          <p className="small"><b>Reason:</b> {reason.trim()}</p>
          {writingN > 0 && <label className="switch"><input type="checkbox" checked={sure} onChange={(e) => setSure(e.target.checked)} /> I understand that {writingN} student{writingN === 1 ? "" : "s"} still writing will get a further sitting.</label>}
          {askErr && <p className="no" role="alert">⚠ {askErr}</p>}
          <div className="row">
            <button type="button" className="btn primary" disabled={working || (writingN > 0 && !sure)} onClick={submit}>{working ? "Working…" : "Confirm"}</button>
            <button type="button" className="btn" disabled={working} onClick={() => setAsk(false)}>Cancel</button>
          </div>
        </Modal>
      )}
    </>
  );
}

/* ------------------------------------------------------------------ given so far */

function Given({ exam, classes, show, goGive }: { exam: ExamOpt; classes: Opts["classes"]; show: (k: "ok" | "err", t: string, x?: string) => void; goGive: () => void }) {
  const [status, setStatus] = useState<string[]>([]), [kind, setKind] = useState(""), [klass, setKlass] = useState(""), [qBox, setQBox] = useState(""), [q, setQ] = useState("");
  const [sel, setSel] = useState<number[]>([]), [ask, setAsk] = useState(false), [working, setWorking] = useState(false), [err, setErr] = useState("");
  useEffect(() => { const t = setTimeout(() => setQ(qBox.trim()), 300); return () => clearTimeout(t); }, [qBox]);
  const list = useLoad(() => {
    const p = new URLSearchParams({ limit: "500" });
    if (status.length) p.set("status", status.join(","));
    if (kind) p.set("kind", kind);
    if (klass) p.set("class", klass);
    if (q) p.set("q", q);
    return api<Listing>(`/exams/${exam.id}/grants/?${p.toString()}`);
  }, [exam.id, status.join(","), kind, klass, q]);
  const d = list.data;
  const open = (r: Row) => r.status === "active" || r.status === "scheduled";  // can still be taken back
  const openRows = (d?.rows || []).filter(open);
  useEffect(() => { if (d) setSel((cur) => cur.filter((id) => d.rows.some((r) => r.id === id && open(r)))); }, [d]);  // eslint-disable-line react-hooks/exhaustive-deps

  async function takeBack() {
    setWorking(true); setErr("");
    try {
      const r = await api<{ revoked: number }>(`/exams/${exam.id}/grants/revoke/`, { body: { grant_ids: sel } });
      show("ok", `Taken back for ${plural(r.revoked, "student")}`, "A sitting a student already started is not affected.");
      setAsk(false); setSel([]); list.reload();
    } catch (e: any) { setErr(errorLines(e?.data, friendly(e)).join(" ")); }
    setWorking(false);
  }

  return (
    <div className="card">
      {d && (
        <div className="rc-filters" role="group" aria-label="Filter by status">
          <button type="button" className={`rc-fbtn ${!status.length ? "on" : ""}`} onClick={() => setStatus([])}>All <small>{d.summary.total}</small></button>
          {STATUS.map(([k, l]) => <button key={k} type="button" className={`rc-fbtn ${status.includes(k) ? "on" : ""}`} aria-pressed={status.includes(k)}
            onClick={() => setStatus(status.includes(k) ? status.filter((x) => x !== k) : [...status, k])}>{l} <small>{d.summary[k] || 0}</small></button>)}
        </div>
      )}
      <div className="rc-filters">
        <input className="input" value={qBox} onChange={(e) => setQBox(e.target.value)} placeholder="Search name or index number" aria-label="Search" />
        <select className="input" value={kind} onChange={(e) => setKind(e.target.value)} aria-label="Kind"><option value="">Retakes and extra time</option><option value="retake">Retakes only</option><option value="extra_time">Extra time only</option></select>
        <select className="input" value={klass} onChange={(e) => setKlass(e.target.value)} aria-label="Class"><option value="">All classes</option>{classes.map((c) => <option key={c.id} value={c.id}>{c.label}</option>)}</select>
      </div>
      {list.loading && !d ? <Loading /> : list.error && !d ? <ErrorNote error={list.error} retry={list.reload} /> : d && (
        d.rows.length === 0 ? (
          <div><p className="muted">{d.summary.total ? "Nothing matches these filters." : "Nothing has been given for this exam yet."}</p><button type="button" className="btn primary" onClick={goGive}>Give permission</button></div>
        ) : (
          <>
            <div className="rc-tablewrap">
              <table className="rc-table">
                <thead><tr><th style={{ width: 36 }}><input type="checkbox" aria-label="Select all that can be taken back" checked={!!openRows.length && openRows.every((r) => sel.includes(r.id))}
                  onChange={(e) => setSel(e.target.checked ? openRows.map((r) => r.id) : [])} disabled={!openRows.length} /></th><th>Student</th><th>Class</th><th>Kind</th><th>Status</th><th>Conditions</th><th>Reason</th><th>Given</th></tr></thead>
                <tbody>{d.rows.map((r) => (
                  <tr key={r.id}>
                    <td><input type="checkbox" aria-label={`Select ${r.name}`} disabled={!open(r)} checked={sel.includes(r.id)} onChange={() => setSel(sel.includes(r.id) ? sel.filter((x) => x !== r.id) : [...sel, r.id])} /></td>
                    <td>{r.name}<br /><small>{r.index}</small></td><td>{r.class}</td><td>{r.kind === "retake" ? "Retake" : "Extra time"}</td>
                    <td><span className={`rc-st rc-st-${r.status}`}>{STATUS_LABEL[r.status]}</span>{r.status === "used" && r.used_at ? <><br /><small>{when(r.used_at)}</small></> : null}{r.status === "revoked" && r.revoked_at ? <><br /><small>{when(r.revoked_at)}</small></> : null}</td>
                    <td>{conditions(r)}</td><td>{r.reason}</td><td>{r.granted_by}<br /><small>{when(r.created_at)}</small></td>
                  </tr>))}</tbody>
              </table>
            </div>
            {d.total > d.rows.length && <p className="muted small">Showing {d.rows.length} of {d.total}. Use the filters to narrow the list.</p>}
          </>
        )
      )}
      {sel.length > 0 && (
        <div className="rc-bar" role="region" aria-label="Selected">
          <b>{plural(sel.length, "permission")} selected</b>
          <button type="button" className="btn" onClick={() => { setErr(""); setAsk(true); }}>Take back…</button>
          <button type="button" className="btn" onClick={() => setSel([])}>Clear</button>
        </div>
      )}
      {ask && (
        <Modal label="Take back" onClose={() => !working && setAsk(false)}>
          <h2>Take back {plural(sel.length, "permission")}?</h2>
          <p>These students will no longer be able to use them. A sitting a student has already started keeps going. The history keeps a record that they were taken back.</p>
          {err && <p className="no" role="alert">⚠ {err}</p>}
          <div className="row">
            <button type="button" className="btn primary" disabled={working} onClick={takeBack}>{working ? "Working…" : "Take back"}</button>
            <button type="button" className="btn" disabled={working} onClick={() => setAsk(false)}>Cancel</button>
          </div>
        </Modal>
      )}
    </div>
  );
}
