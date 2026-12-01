import { dataSaverOn } from "./dataSaver";

/** Lite mode: no blur, no looping animations, no fancy backgrounds, no prefetching. It follows the Data saver switch in Settings,
 *  and turns itself on for phones that ask websites to save data or are on a very slow connection. */
export function liteOn(): boolean {
  try {
    const c = (navigator as any).connection;
    return dataSaverOn() || /(^|-)2g$/.test(c?.effectiveType || "");
  } catch { return false; }
}
export function applyLite() {
  try { document.documentElement.classList.toggle("lite", liteOn()); } catch { /* no document */ }
}
