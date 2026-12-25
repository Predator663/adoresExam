"use client";
import { useEffect, useRef } from "react";
import { LANDING_HTML, initLanding } from "./landing";
import "./welcome.css";

/** Public landing page of the platform. Open to everyone, no sign-in, no school needed.
 *  Set NEXT_PUBLIC_SCHOOL_BASE_DOMAIN (for example exams.example.com) to let people type just their school's short name in "Find my school". */
export default function Welcome() {
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    document.title = "Online Exams for schools";
    return ref.current ? initLanding(ref.current, { baseDomain: process.env.NEXT_PUBLIC_SCHOOL_BASE_DOMAIN || "" }) : undefined;
  }, []);
  return <div ref={ref} className="lp" dangerouslySetInnerHTML={{ __html: LANDING_HTML }} />;
}
