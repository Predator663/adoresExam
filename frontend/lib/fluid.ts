/** Student tabs in the order a swipe moves through them (the same as the bottom bar, then My journey). */
export const SWIPE_TABS = ["/", "/results/", "/practice/", "/badges/", "/me/"];
const norm = (p: string) => (p === "/" ? "/" : p.replace(/\/?$/, "/"));
export const tabIndex = (p: string) => SWIPE_TABS.indexOf(norm(p));

/** Which way a screen slides in: from the right when she moves to a tab further along, from the left when she goes back. */
export function navDir(from: string, to: string): "" | "pg-r" | "pg-l" {
  const a = tabIndex(from), b = tabIndex(to);
  return a < 0 || b < 0 || a === b ? "" : b > a ? "pg-r" : "pg-l";
}

/** Ask every open screen to quietly refresh what it shows (pull to refresh). */
export const REFRESH_EVENT = "amani:refresh";
export const refreshAll = () => { try { window.dispatchEvent(new Event(REFRESH_EVENT)); } catch { /* no window */ } };
