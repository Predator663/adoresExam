import { schoolTz } from "./clock";
import { defaultLevels } from "./levels";

/** Helpers for the staff screens. All dates the school types are in the school's own time zone (Settings). */
const PARTS = (ms: number, zone: string) => {
  const p: Record<string, number> = {};
  for (const x of new Intl.DateTimeFormat("en-US", { timeZone: zone, hourCycle: "h23", year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit", second: "2-digit" }).formatToParts(new Date(ms)))
    if (x.type !== "literal") p[x.type] = Number(x.value);
  return p;
};
/** Minutes the zone is ahead of UTC at that moment. */
const offsetMs = (ms: number, zone: string) => { const p = PARTS(ms, zone); return Date.UTC(p.year, p.month - 1, p.day, p.hour, p.minute, p.second) - Math.floor(ms / 1000) * 1000; };
/** "2026-11-03T08:30" (typed in a datetime-local box, school time) -> ISO string the API understands. */
export function toIso(local: string) {
  if (!local) return null;
  const m = /^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2})/.exec(local);
  if (!m) return null;
  const zone = schoolTz(), wall = Date.UTC(+m[1], +m[2] - 1, +m[3], +m[4], +m[5]);
  let utc = wall - offsetMs(wall, zone);
  utc = wall - offsetMs(utc, zone);  // once more: the offset at the real instant (daylight saving)
  return new Date(utc).toISOString();
}
/** ISO from the API -> "2026-11-03T08:30" in school time for a datetime-local box. */
export function fromIso(iso?: string | null) {
  if (!iso) return "";
  return new Date(new Date(iso).getTime() + offsetMs(new Date(iso).getTime(), schoolTz())).toISOString().slice(0, 16);
}
export const plain = (html: string) => (html || "").replace(/<[^>]+>/g, " ").replace(/&nbsp;/g, " ").replace(/&amp;/g, "&").replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/\s+/g, " ").trim();
export const esc = (s: string) => s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
export const unesc = (s: string) => plain(s);
export const uid = () => Math.random().toString(36).slice(2, 10);
/** A class as the school knows it: name + stream ("Form 1 A"). The same text the server prints (SchoolClass.__str__), so two streams of one form never look alike in a list or a picker. */
export const classLabel = (c: { name: string; stream?: string | null }) => `${c.name} ${c.stream || ""}`.trim();
/** The forms this school actually has (1, 2, 3 ... from its classes in the database). Until the classes load, or if the school has none yet, 1 to the school's highest level (Settings) so a filter is never empty. */
export const formLevels = (classes?: { form_level: number }[] | null): number[] => {
  const s = [...new Set((classes || []).map((c) => c.form_level))].sort((a, b) => a - b);
  return s.length ? s : defaultLevels();
};
/** A staff member's name for a list or filter: "Mary Kimaro", or the username when no name was entered. */
export const personName = (u: { first_name?: string; last_name?: string; username: string }) => `${u.first_name || ""} ${u.last_name || ""}`.trim() || u.username;
export const QTYPES: [string, string][] = [
  ["mcq_single", "Multiple choice (one answer)"], ["mcq_multi", "Multiple choice (several answers)"], ["true_false", "True or false"],
  ["matching", "Matching"], ["fill_blank", "Fill in the blank"], ["fill_multi", "Fill in the blanks (several)"], ["ordering", "Ordering"],
];
export const qtypeName = (k: string) => QTYPES.find((x) => x[0] === k)?.[1] || k;
/** DRF errors come as {field: [msg]} or {detail}. Flatten to readable lines. */
export function errorLines(data: any, fallback: string): string[] {
  if (!data || typeof data !== "object") return [fallback];
  const out: string[] = [];
  const walk = (k: string, v: any) => {
    if (typeof v === "string") out.push(k && k !== "detail" ? `${k}: ${v}` : v);
    else if (Array.isArray(v)) v.forEach((x) => walk(k, x));
    else if (v && typeof v === "object") Object.entries(v).forEach(([kk, vv]) => walk(kk, vv));
  };
  Object.entries(data).forEach(([k, v]) => walk(k, v));
  return out.length ? out : [fallback];
}
