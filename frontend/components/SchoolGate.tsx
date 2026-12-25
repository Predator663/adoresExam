"use client";
import { useEffect, useState } from "react";

/** Full-screen notice when the address does not belong to a registered school, or the school's access is suspended.
 *  api.ts raises "amani:school" for the server answers unknown_school (404) and school_suspended (403). */
export default function SchoolGate() {
  const [why, setWhy] = useState<"" | "unknown_school" | "school_suspended">("");
  useEffect(() => {
    // The sign-up page is opened on the platform's own address, which is not a school: it must stay usable.
    const on = (e: Event) => {
      const p = location.pathname, code = (e as CustomEvent).detail?.code;
      if (p.startsWith("/register-school") || p.startsWith("/welcome")) return;
      // The platform's own address is not a school: anyone who opens the front door (or the sign-in) there gets the landing page.
      if (code === "unknown_school" && (p === "/" || p.startsWith("/login"))) { location.replace("/welcome/"); return; }
      setWhy((code as any) || "");
    };
    window.addEventListener("amani:school", on);
    return () => window.removeEventListener("amani:school", on);
  }, []);
  if (!why) return null;
  const suspended = why === "school_suspended";
  return (
    <div role="alertdialog" aria-live="assertive" style={{ position: "fixed", inset: 0, zIndex: 10000, background: "#0f172a", color: "#e2e8f0", display: "grid", placeItems: "center", padding: "1.2rem", textAlign: "center" }}>
      <div style={{ maxWidth: 520 }}>
        <div style={{ fontSize: "3rem" }} aria-hidden>{suspended ? "⏸️" : "🏫"}</div>
        <h1 style={{ margin: ".3rem 0" }}>{suspended ? "This school's access is paused" : "We could not find this school"}</h1>
        <p>{suspended
          ? "Please contact your school administrator. Nothing has been lost."
          : "Check that you opened the address your school gave you. If your school is new, you can ask to register it."}</p>
        {!suspended && <p><a href="/register-school/" style={{ color: "#fbbf24", fontWeight: 700 }}>Register a school</a></p>}
      </div>
    </div>
  );
}
