"use client";
import { useState } from "react";
import ExamSelfTest from "@/components/ExamSelfTest";
import ManualTest from "@/components/ManualTest";
import Shell from "@/components/Shell";
import StaffNav from "@/components/StaffNav";
import { useSession } from "@/lib/session";

/** Administrators: test an exam. "Robot test": a robot student sits it and the marking is checked. "Take it yourself": the administrator answers it on screen. */
export default function SelfTestPage() {
  const { user } = useSession();
  const admin = user?.role === "admin" || user?.role === "super_admin";
  const [tab, setTab] = useState<"robot" | "manual">(() => (typeof window !== "undefined" && new URLSearchParams(window.location.search).get("mode") === "manual" ? "manual" : "robot"));
  return (
    <Shell bare title="Test an exam">
      <StaffNav />
      {admin ? (
        <>
          <div className="tabs" role="tablist" aria-label="How to test">
            <button type="button" role="tab" aria-selected={tab === "robot"} className={`tab ${tab === "robot" ? "on" : ""}`} onClick={() => setTab("robot")}>🤖 Robot test</button>
            <button type="button" role="tab" aria-selected={tab === "manual"} className={`tab ${tab === "manual" ? "on" : ""}`} onClick={() => setTab("manual")}>✍️ Take it yourself</button>
          </div>
          {tab === "robot" ? <ExamSelfTest /> : <ManualTest />}
        </>
      ) : <p>Only administrators can test an exam.</p>}
    </Shell>
  );
}
