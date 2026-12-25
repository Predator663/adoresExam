"use client";
import { FormEvent, useEffect, useState } from "react";
import { api, ApiError, friendly } from "@/lib/api";
import "./register.css";

/** Public: a school registers itself and waits for the platform owner's approval. Talks to /api/platform/* (no school, no login).
 *  Tab 1: the application form. Tab 2: check progress with the reference + e-mail (and answer a question from the owner). */

type St = { reference: string; status: string; status_text: string; school_name: string; note: string; address?: string; credentials_note?: string; submitted_at: string };
const F0 = { school_name: "", short_name: "", school_type: "", country: "Tanzania", region: "", address: "", contact_name: "", contact_role: "", email: "", phone: "", expected_students: "", levels: "", requested_domain: "", message: "", agree: false, website: "" };
const KEY = "school_application";

export default function RegisterSchool() {
  const [tab, setTab] = useState<"apply" | "status">("apply");
  const [f, setF] = useState(F0), [busy, setBusy] = useState(false), [err, setErr] = useState(""), [bad, setBad] = useState(""), [done, setDone] = useState<{ reference: string } | null>(null);
  const [q, setQ] = useState({ reference: "", email: "" }), [st, setSt] = useState<St | null>(null), [reply, setReply] = useState("");

  useEffect(() => { try { const s = JSON.parse(localStorage.getItem(KEY) || "null"); if (s?.reference) { setQ(s); setTab("status"); } } catch { /* nothing saved */ } }, []);
  useEffect(() => { if (tab === "status" && q.reference && q.email && !st) void check(); /* eslint-disable-next-line react-hooks/exhaustive-deps */ }, [tab]);

  const set = (k: keyof typeof F0, v: any) => { setF((s) => ({ ...s, [k]: v })); if (bad === k) setBad(""); };

  async function submit(e: FormEvent) {
    e.preventDefault(); setBusy(true); setErr(""); setBad("");
    try {
      const r = await api<{ reference: string }>("/platform/apply/", { body: { ...f, expected_students: f.expected_students || 0 } });
      setDone(r);
      const mine = { reference: r.reference, email: f.email.trim().toLowerCase() };
      setQ(mine); try { localStorage.setItem(KEY, JSON.stringify(mine)); } catch { /* private mode */ }
    } catch (x) { setErr(friendly(x)); const fld = (x as ApiError)?.data?.field; if (fld) { setBad(fld); document.getElementById(`f-${fld}`)?.focus(); } } finally { setBusy(false); }
  }

  async function check(e?: FormEvent) {
    e?.preventDefault(); setBusy(true); setErr(""); setSt(null);
    try { setSt(await api<St>("/platform/status/", { body: { reference: q.reference.trim(), email: q.email.trim() } })); try { localStorage.setItem(KEY, JSON.stringify({ reference: q.reference.trim().toUpperCase(), email: q.email.trim().toLowerCase() })); } catch { /* private mode */ } }
    catch (x) { setErr(friendly(x)); } finally { setBusy(false); }
  }

  async function sendReply(e: FormEvent) {
    e.preventDefault(); setBusy(true); setErr("");
    try { setSt(await api<St>("/platform/reply/", { body: { reference: q.reference.trim(), email: q.email.trim(), reply } })); setReply(""); } catch (x) { setErr(friendly(x)); } finally { setBusy(false); }
  }

  const field = (k: keyof typeof F0, label: string, o: { type?: string; req?: boolean; hint?: string; ph?: string; max?: number } = {}) => (
    <label className={`rs-f ${bad === k ? "bad" : ""}`}><span>{label}{o.req && <b aria-hidden> *</b>}</span>
      <input id={`f-${k}`} className="input" type={o.type || "text"} inputMode={o.type === "tel" ? "tel" : o.type === "number" ? "numeric" : undefined} value={String(f[k])} required={o.req}
        maxLength={o.max} placeholder={o.ph} autoComplete={k === "email" ? "email" : k === "phone" ? "tel" : "off"} onChange={(e) => set(k, e.target.value)} />
      {o.hint && <small className="muted">{o.hint}</small>}</label>
  );

  return (
    <div className="app focus public rs">
      <header className="top"><b className="brand-name">Register your school</b><div className="top-right"><a className="btn" href="/login/">Sign in</a></div></header>
      <main id="main" className="page rs-main" tabIndex={-1}>
        <div className="rs-tabs" role="tablist"><button role="tab" aria-selected={tab === "apply"} className={tab === "apply" ? "on" : ""} onClick={() => { setTab("apply"); setErr(""); }}>Apply</button>
          <button role="tab" aria-selected={tab === "status"} className={tab === "status" ? "on" : ""} onClick={() => { setTab("status"); setErr(""); }}>Check my application</button></div>

        {tab === "apply" && !done && (
          <form className="rs-card" onSubmit={submit} noValidate={false}>
            <h1>Bring your school online</h1>
            <p className="muted">Tell us about your school. We review every application. When it is approved your school gets its own private exam system, and the first login is sent to you. It takes a few minutes to fill in.</p>
            <h2>The school</h2>
            {field("school_name", "School name", { req: true, max: 200 })}
            {field("short_name", "Short name", { max: 40, hint: "Used in the app name, e.g. “Kilimo” gives “Kilimo Exams”." })}
            <div className="rs-row">
              <label className="rs-f"><span>Type of school</span><select className="input" value={f.school_type} onChange={(e) => set("school_type", e.target.value)}>
                <option value="">Choose…</option><option>Girls</option><option>Boys</option><option>Mixed (girls and boys)</option></select></label>
              {field("expected_students", "Number of students", { type: "number", hint: "A rough number is fine." })}
            </div>
            {field("levels", "Classes or levels", { max: 200, ph: "e.g. Form 1 to Form 4" })}
            <div className="rs-row">{field("country", "Country", { max: 60 })}{field("region", "Region / city", { max: 80 })}</div>
            {field("address", "Address", { max: 200 })}
            <h2>You</h2>
            <div className="rs-row">{field("contact_name", "Your name", { req: true, max: 120 })}{field("contact_role", "Your role", { max: 80, ph: "e.g. Head teacher" })}</div>
            <div className="rs-row">{field("email", "E-mail", { type: "email", req: true, max: 120, hint: "We write to this address." })}{field("phone", "Phone", { type: "tel", req: true, max: 40 })}</div>
            <h2>Web address <small className="muted">(optional)</small></h2>
            {field("requested_domain", "Address you would like", { max: 253, ph: "exams.myschool.ac.tz", hint: "If your school owns a web address and can add a DNS record, write it here. If you leave this empty we will give you one." })}
            <label className="rs-f"><span>Anything else we should know?</span><textarea className="input" rows={3} maxLength={1500} value={f.message} onChange={(e) => set("message", e.target.value)} /></label>
            <input className="rs-hp" tabIndex={-1} autoComplete="off" aria-hidden="true" value={f.website} onChange={(e) => set("website", e.target.value)} name="website" />
            <label className={`rs-check ${bad === "agree" ? "bad" : ""}`}><input id="f-agree" type="checkbox" checked={f.agree} onChange={(e) => set("agree", e.target.checked)} />
              <span>I am allowed to register this school and I accept the <a href="/terms/" target="_blank" rel="noreferrer">terms</a> and the <a href="/privacy/" target="_blank" rel="noreferrer">privacy policy</a>.</span></label>
            {err && <p className="bad" role="alert">⚠ {err}</p>}
            <button className="btn primary big" disabled={busy}>{busy ? "Sending…" : "Send my application"}</button>
          </form>
        )}

        {tab === "apply" && done && (
          <section className="rs-card rs-ok" role="status">
            <h1>✅ Application received</h1>
            <p>Your reference is <b className="rs-ref">{done.reference}</b>. Keep it: you need it, with your e-mail address, to check progress. We saved it on this phone too.</p>
            <p className="muted">We will review your school and write to <b>{q.email}</b>. You do not need to do anything else now.</p>
            <button className="btn primary" onClick={() => { setTab("status"); void check(); }}>Check progress</button>
          </section>
        )}

        {tab === "status" && (
          <section className="rs-card">
            <h1>Check my application</h1>
            <form onSubmit={check} className="rs-row">
              <label className="rs-f"><span>Reference</span><input className="input" value={q.reference} onChange={(e) => setQ({ ...q, reference: e.target.value.toUpperCase() })} maxLength={12} autoCapitalize="characters" required /></label>
              <label className="rs-f"><span>E-mail used</span><input className="input" type="email" value={q.email} onChange={(e) => setQ({ ...q, email: e.target.value })} required /></label>
              <button className="btn primary" disabled={busy}>{busy ? "Checking…" : "Check"}</button>
            </form>
            {err && <p className="bad" role="alert">⚠ {err}</p>}
            {st && (
              <div className={`rs-state s-${st.status}`} role="status">
                <b>{st.school_name}</b>
                <div className="rs-pill">{st.status_text}</div>
                {st.status === "pending" && <p>We have your application and will review it soon.</p>}
                {(st.status === "approved" || st.status === "provisioning") && <p>Approved! Your school is being set up. This takes a few minutes. Check again shortly.</p>}
                {st.status === "active" && <><p>🎉 Your school is ready: <a href={st.address}>{st.address}</a></p><p>{st.credentials_note}</p></>}
                {st.status === "failed" && <p>Your school was approved, but something went wrong while setting it up. We are looking at it.</p>}
                {st.status === "rejected" && <p>We are sorry, we could not approve this application.</p>}
                {st.note && <blockquote>{st.note}</blockquote>}
                {st.status === "info_needed" && (
                  <form onSubmit={sendReply}><label className="rs-f"><span>Your answer</span><textarea className="input" rows={3} value={reply} onChange={(e) => setReply(e.target.value)} required maxLength={2000} /></label>
                    <button className="btn primary" disabled={busy}>Send answer</button></form>
                )}
              </div>
            )}
          </section>
        )}
      </main>
    </div>
  );
}
