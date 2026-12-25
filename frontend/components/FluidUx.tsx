"use client";
import { useEffect, useRef, useState } from "react";
import { usePathname, useRouter } from "next/navigation";
import { SWIPE_TABS, refreshAll, tabIndex } from "@/lib/fluid";
import { motionOk, sfx } from "@/lib/sfx";

/** Two touch gestures for student screens: swipe left or right to move between the bottom-bar tabs, and pull down from the very
 *  top to refresh what is on screen. Neither starts on something that scrolls sideways, on a form field, or during an exam. */
const BLOCK = "input, textarea, select, [data-noswipe], .jr-road, .jr-shelf, .jr-cal, .sx-badges, table, .tabs, .qpanel";

function scrollsSideways(el: HTMLElement | null) {
  for (let n: HTMLElement | null = el; n && n !== document.body; n = n.parentElement) {
    if (n.scrollWidth > n.clientWidth + 4 && /(auto|scroll)/.test(getComputedStyle(n).overflowX)) return true;
  }
  return false;
}

export default function FluidUx() {
  const router = useRouter();
  const path = usePathname() || "/";
  const pathRef = useRef(path); pathRef.current = path;
  const [pull, setPull] = useState(0);        // 0..1 while pulling
  const [spin, setSpin] = useState(false);

  useEffect(() => {
    let x0 = 0, y0 = 0, t0 = 0, mode: "" | "swipe" | "pull" | "none" = "", dy = 0;
    const down = (e: TouchEvent) => {
      if (e.touches.length !== 1) { mode = "none"; return; }
      const t = e.touches[0], el = e.target as HTMLElement | null;
      x0 = t.clientX; y0 = t.clientY; t0 = Date.now(); dy = 0;
      mode = el?.closest?.(BLOCK) || scrollsSideways(el) ? "none" : "";
    };
    const move = (e: TouchEvent) => {
      if (mode === "none" || e.touches.length !== 1) return;
      const t = e.touches[0], dx = t.clientX - x0;
      dy = t.clientY - y0;
      if (!mode) {
        if (Math.abs(dx) > 14 && Math.abs(dx) > Math.abs(dy) * 1.6) mode = tabIndex(pathRef.current) >= 0 ? "swipe" : "none";
        else if (dy > 12 && Math.abs(dx) < dy && window.scrollY <= 0) mode = "pull";
        else if (Math.abs(dy) > 18) mode = "none";
      }
      if (mode === "pull" && motionOk()) setPull(Math.min(1, Math.max(0, dy - 12) / 90));
    };
    const up = (e: TouchEvent) => {
      const end = e.changedTouches[0], dx = end ? end.clientX - x0 : 0;
      if (mode === "swipe" && Math.abs(dx) > 70 && Math.abs(end.clientY - y0) < 60 && Date.now() - t0 < 700) {
        const i = tabIndex(pathRef.current), next = SWIPE_TABS[i + (dx < 0 ? 1 : -1)];
        if (next) { sfx.tap(); router.push(next); }
      } else if (mode === "pull" && dy > 100) {
        sfx.tap(); setSpin(true); refreshAll();
        setTimeout(() => setSpin(false), 900);
      }
      setPull(0); mode = "";
    };
    document.addEventListener("touchstart", down, { passive: true });
    document.addEventListener("touchmove", move, { passive: true });
    document.addEventListener("touchend", up, { passive: true });
    document.addEventListener("touchcancel", up, { passive: true });
    return () => {
      document.removeEventListener("touchstart", down); document.removeEventListener("touchmove", move);
      document.removeEventListener("touchend", up); document.removeEventListener("touchcancel", up);
    };
  }, [router]);

  const show = spin || pull > 0.05;
  return show ? (
    <div className={`ptr ${spin ? "spin" : ""}`} style={{ transform: `translate(-50%, ${spin ? 18 : pull * 54 - 30}px) rotate(${pull * 300}deg)`, opacity: spin ? 1 : pull }} role="status" aria-label="Refreshing">↻</div>
  ) : null;
}
