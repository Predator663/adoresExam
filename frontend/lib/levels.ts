/** What this school calls its class levels ("Form" 0-4, "Grade" 1-12 ...). Set by BrandProvider from Staff > Settings and kept on
 *  the device so the first screen is already right. Pure module, no imports, so any file may use it. */
let LABEL = "Form", MAX = 4;
try {
  if (typeof localStorage !== "undefined") {
    const s = JSON.parse(localStorage.getItem("school_levels") || "null");
    if (s?.label) { LABEL = String(s.label); MAX = Number(s.max) || 4; }
  }
} catch { /* private mode */ }

export const levelLabel = () => LABEL;
export const levelMax = () => MAX;
export function setLevels(label?: string, max?: number) {
  if (!label || !max || (label === LABEL && max === MAX)) return;
  LABEL = label; MAX = max;
  try { localStorage.setItem("school_levels", JSON.stringify({ label, max })); } catch { /* private mode */ }
}
/** Level 0 is the pre-form year ("Pre-Form"); with another word it is simply "Grade 0". */
export const levelName = (n: number) => (n === 0 && LABEL === "Form" ? "Pre-Form" : `${LABEL} ${n}`);
/** 0 .. highest level, for a drop-down. */
export const levelRange = () => Array.from({ length: MAX + 1 }, (_, i) => i);
/** The levels a school has before its classes exist: 1 .. highest. */
export const defaultLevels = () => Array.from({ length: MAX }, (_, i) => i + 1);
