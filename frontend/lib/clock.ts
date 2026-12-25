/** The school's own time zone (Staff > Settings). BrandProvider sets it once the school's identity has loaded; the last
 *  value is kept on the device so the very first screen is already right. Every date on screen reads it through schoolTz(). */
let SCHOOL_TZ = "Africa/Dar_es_Salaam";
try { const z = typeof localStorage !== "undefined" ? localStorage.getItem("school_tz") : null; if (z) SCHOOL_TZ = z; } catch { /* private mode */ }
export const schoolTz = () => SCHOOL_TZ;
export function setSchoolTz(z?: string) {
  if (!z || z === SCHOOL_TZ) return;
  try { new Intl.DateTimeFormat("en", { timeZone: z }); } catch { return; }  // an unknown zone name: keep the old one
  SCHOOL_TZ = z;
  try { localStorage.setItem("school_tz", z); } catch { /* private mode */ }
}
/** BR-03: the server owns the clock. We only measure how far this phone is from the server and display the difference. */
export function makeOffset(serverTimeIso: string): number {
  return new Date(serverTimeIso).getTime() - Date.now();
}
/** The offset for one server timestamp, measured ONCE (the first time that timestamp is seen) and then kept.
 *  `makeOffset` compares the server time with the phone's clock *right now*, so calling it again on every tick gives
 *  "server_time" back each time and a countdown that never moves. Countdowns must use this instead. */
const seen = new Map<string, number>();
export function stableOffset(serverTimeIso: string): number {
  let o = seen.get(serverTimeIso);
  if (o === undefined) { o = makeOffset(serverTimeIso); seen.set(serverTimeIso, o); if (seen.size > 300) seen.delete(seen.keys().next().value as string); }
  return o;
}
export const serverNow = (offset: number) => Date.now() + offset;
export function pad(n: number) { return String(Math.floor(n)).padStart(2, "0"); }
export function clock(ms: number) {
  const s = Math.max(0, Math.floor(ms / 1000));
  const h = Math.floor(s / 3600), m = Math.floor((s % 3600) / 60);
  return h > 0 ? `${h}:${pad(m)}:${pad(s % 60)}` : `${pad(m)}:${pad(s % 60)}`;
}
export function eatDate(iso: string, opts: Intl.DateTimeFormatOptions = { weekday: "short", day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" }, lang = "en") {
  return new Intl.DateTimeFormat(lang === "sw" ? "sw-TZ" : "en-GB", { timeZone: SCHOOL_TZ, ...opts }).format(new Date(iso));
}
/** "5 min ago", "2 h ago", "3 d ago" (falls back to the date after a week). */
export function ago(iso: string, lang = "en") {
  const s = Math.max(0, (Date.now() - new Date(iso).getTime()) / 1000), sw = lang === "sw";
  if (s < 60) return sw ? "sasa hivi" : "just now";
  const m = Math.floor(s / 60); if (m < 60) return sw ? `dak ${m} zilizopita` : `${m} min ago`;
  const h = Math.floor(m / 60); if (h < 24) return sw ? `saa ${h} zilizopita` : `${h} h ago`;
  const d = Math.floor(h / 24); if (d < 8) return sw ? `siku ${d} zilizopita` : `${d} d ago`;
  return eatDate(iso, { day: "numeric", month: "short" }, lang);
}
export const DATETIME: Intl.DateTimeFormatOptions = { weekday: "short", day: "numeric", month: "short", year: "numeric", hour: "2-digit", minute: "2-digit" };
