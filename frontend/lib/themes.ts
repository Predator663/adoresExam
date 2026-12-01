/** Unlockable app backgrounds, earned by level. The choice lives on this phone only (localStorage); the level check is on the picker. */
export type BgTheme = { key: string; level: number; en: string; sw: string; swatch: string };
export const BG_THEMES: BgTheme[] = [
  { key: "", level: 1, en: "Classic", sw: "Kawaida", swatch: "linear-gradient(135deg,#dce8e1,#f6f8f6)" },
  { key: "sunrise", level: 3, en: "Sunrise", sw: "Macheo", swatch: "linear-gradient(135deg,#fde68a,#fb923c)" },
  { key: "ocean", level: 5, en: "Ocean", sw: "Bahari", swatch: "linear-gradient(135deg,#67e8f9,#2563eb)" },
  { key: "forest", level: 7, en: "Forest", sw: "Msitu", swatch: "linear-gradient(135deg,#86efac,#166534)" },
  { key: "galaxy", level: 10, en: "Galaxy", sw: "Galaksi", swatch: "linear-gradient(135deg,#a78bfa,#1e1b4b)" },
  { key: "gold", level: 13, en: "Gold", sw: "Dhahabu", swatch: "linear-gradient(135deg,#fde047,#b45309)" },
];
const KEY = "amani_bg";
export const getBg = () => { try { return localStorage.getItem(KEY) || ""; } catch { return ""; } };
export function applyBg(key = getBg()) {
  try { if (key) document.documentElement.setAttribute("data-bg", key); else document.documentElement.removeAttribute("data-bg"); } catch { /* no document */ }
}
export function setBg(key: string) { try { if (key) localStorage.setItem(KEY, key); else localStorage.removeItem(KEY); } catch { /* private mode: applies for this visit only */ } applyBg(key); }
