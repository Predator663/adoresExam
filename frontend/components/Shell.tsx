"use client";
import HolidayButtons from "./HolidayButtons";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { ReactNode, useEffect, useRef, useState } from "react";
import { api } from "@/lib/api";
import { useMessages } from "@/lib/messages";
import { useSession } from "@/lib/session";
import { prefetch, WARM } from "@/lib/swr";
import { sfx } from "@/lib/sfx";
import { useAppName } from "@/lib/brand";
import type { ExamCard } from "@/lib/types";
import A11yPanel from "./A11yPanel";
import Footer from "./Footer";
import FluidUx from "./FluidUx";
import { navDir } from "@/lib/fluid";
import { applyBg } from "@/lib/themes";
import { applyLite } from "@/lib/lite";
import { isProctoring } from "@/lib/proctor";
import Icon from "./Icon";
import Logo from "./Logo";
import MessageBanner from "./MessageBanner";
import { InviteBanner } from "./TournamentInvites";
import AnnouncementToast from "./AnnouncementToast";
import ReturnedExamPopup from "./ReturnedExamPopup";
import ScreenGuard from "./ScreenGuard";
import { Dropdown, Loading, Modal } from "./ui";

/** HOME-04: during an exam window every page shows how many students are online (a number, never names, BR-08). */
function useOnline(enabled: boolean) {
  const [online, setOnline] = useState<number | null>(null);
  useEffect(() => {
    if (!enabled) return;
    let live = false, stop = false, offset = 0;
    const check = async () => {
      try {
        const cards = await api<ExamCard[]>("/student/exams/");
        offset = cards[0] ? new Date(cards[0].server_time).getTime() - Date.now() : 0;
        live = cards.some((c) => { const n = Date.now() + offset; return new Date(c.start_at).getTime() <= n && n <= new Date(c.end_at).getTime(); });
        if (!live) setOnline(null);
      } catch { /* offline: keep the last state */ }
    };
    const beat = async () => {
      if (!live || stop || isProctoring()) return;  // during her own exam the location report is the heartbeat
      try { const r = await api<{ online: number }>("/presence/", { method: "POST", body: {} }); if (typeof r?.online === "number") setOnline(r.online); } catch { /* ignore */ }
    };
    check().then(beat);
    const a = setInterval(check, 60_000), b = setInterval(beat, 30_000);
    return () => { stop = true; clearInterval(a); clearInterval(b); };
  }, [enabled]);
  return online;
}

/** Tells the server this person has the app open (every 60 s while the tab is visible, the first one after a random 0-20 s so a whole class logging in together does not call in the same second), with the kind of phone or browser, so
 *  administrators can see who is online. Sends nothing while the tab is hidden or the phone has no signal. */
function usePresence(enabled: boolean, path: string) {
  const where = useRef(path);
  where.current = path;
  useEffect(() => {
    if (!enabled) return;
    let model = "", pv = "";
    const hints = (navigator as any).userAgentData;
    const ready = hints?.getHighEntropyValues ? hints.getHighEntropyValues(["model", "platformVersion"]).then((h: any) => { model = h?.model || ""; pv = h?.platformVersion || ""; }).catch(() => {}) : Promise.resolve();
    const beat = async () => {
      if (document.visibilityState === "hidden" || navigator.onLine === false || isProctoring()) return;  // during her own exam the location report is the heartbeat
      try {
        await ready;
        await api("/presence/", { method: "POST", body: {
          model, platform_version: pv, screen: `${window.screen.width}x${window.screen.height}`, connection: (navigator as any).connection?.effectiveType || "",
          language: navigator.language, standalone: window.matchMedia("(display-mode: standalone)").matches || (navigator as any).standalone === true, page: where.current,
        } });
      } catch { /* presence is best effort */ }
    };
    const first = setTimeout(beat, Math.random() * 20_000);
    const id = setInterval(beat, 60_000), vis = () => { if (document.visibilityState === "visible") beat(); };
    document.addEventListener("visibilitychange", vis);
    return () => { clearTimeout(first); clearInterval(id); document.removeEventListener("visibilitychange", vis); };
  }, [enabled]);
}

function useUnread(enabled: boolean) {
  const [n, setN] = useState(0);
  useEffect(() => {
    if (!enabled) return;
    const load = () => api<{ unread: number }>("/notifications/?unread=1").then((r) => setN(r.unread)).catch(() => {});
    load();
    const i = setInterval(load, 90_000);
    window.addEventListener("amani:notifications", load);
    return () => { clearInterval(i); window.removeEventListener("amani:notifications", load); };
  }, [enabled]);
  return n;
}

type Item = { href: string; icon: string; label: string };
type Group = { title?: string; items: Item[] };

export default function Shell({ children, bare, title }: { children: ReactNode; bare?: boolean; title?: string }) {
  const { user, ready, t, lang, logout, savePrefs } = useSession();
  const appName = useAppName();
  const path = usePathname() || "/";
  const [panel, setPanel] = useState(false), [drawer, setDrawer] = useState(false);
  const isStudent = user?.role === "student";
  const admin = user?.role === "admin" || user?.role === "super_admin";
  const online = useOnline(isStudent);
  usePresence(!!user, path);
  const unread = useUnread(!!user);
  const msgs = useMessages(!!user);
  const focus = !!bare && !path.startsWith("/staff");  // exam, first password, demo: no menus, nothing to distract
  const side = !!user && !focus;
  const prevPath = useRef(path), dirRef = useRef<"" | "pg-r" | "pg-l">("");
  if (prevPath.current !== path) { dirRef.current = navDir(prevPath.current, path); prevPath.current = path; }
  const dir = isStudent ? dirRef.current : "";
  useEffect(() => {  // Lite mode follows the Data saver switch
    applyLite();
    window.addEventListener("amani:datasaver", applyLite);
    return () => window.removeEventListener("amani:datasaver", applyLite);
  }, []);
  useEffect(() => { if (isStudent) applyBg(); }, [isStudent]);  // her chosen background, if she unlocked and picked one

  // Student screens feel instant: touching or hovering a menu item starts loading its data before the tap lands, and every tap on a
  // button, tab or menu item gives a tiny haptic tick (the Haptics switch in Settings turns it off). Not during an exam.
  useEffect(() => {
    if (!isStudent || focus || !user) return;
    const uid = user.id;
    const warm = (e: Event) => {
      const a = (e.target as HTMLElement | null)?.closest?.("a[href]") as HTMLAnchorElement | null;
      if (!a) return;
      const href = new URL(a.href, location.href).pathname.replace(/\/?$/, "/");
      WARM[href]?.forEach((p) => prefetch(uid, p));
    };
    const tick = (e: Event) => {
      const el = (e.target as HTMLElement | null)?.closest?.(".btn, .tab, .chip, .side-link, .bottom a, .ux-card, .dd-item, button");
      if (el && !(el as HTMLButtonElement).disabled) sfx.tap();
    };
    document.addEventListener("pointerover", warm, { passive: true });
    document.addEventListener("touchstart", warm, { passive: true });
    document.addEventListener("focusin", warm);
    document.addEventListener("pointerdown", tick, { passive: true });
    return () => {
      document.removeEventListener("pointerover", warm); document.removeEventListener("touchstart", warm);
      document.removeEventListener("focusin", warm); document.removeEventListener("pointerdown", tick);
    };
  }, [isStudent, focus, user]);

  useEffect(() => {
    if (!ready) return;
    if (!user) location.replace("/login/");
    else if (user.must_change_password && !path.startsWith("/change-password")) location.replace("/change-password/");
  }, [ready, user, path]);
  useEffect(() => { setDrawer(false); }, [path]);
  // the menu is taller than a short laptop screen: bring the current page's link into view (e.g. Page visits, near the bottom)
  useEffect(() => { const t = setTimeout(() => document.querySelector(".side .side-link.on")?.scrollIntoView({ block: "nearest", inline: "nearest" }), 80); return () => clearTimeout(t); }, [path]);
  useEffect(() => {
    if (!drawer) return;
    const prev = document.body.style.overflow; document.body.style.overflow = "hidden";
    const esc = (e: KeyboardEvent) => e.key === "Escape" && setDrawer(false);
    document.addEventListener("keydown", esc);
    return () => { document.body.style.overflow = prev; document.removeEventListener("keydown", esc); };
  }, [drawer]);

  // Phones: tables with a header row turn into cards. Each cell gets its column name (see "table.stack" in globals.css).
  useEffect(() => {
    const main = document.getElementById("main");
    if (!main) return;
    let queued = false;
    const label = () => {
      queued = false;
      main.querySelectorAll<HTMLTableElement>(".tbl-wrap table").forEach((tb) => {
        const heads = Array.from(tb.querySelectorAll("thead th")).map((h) => (h.textContent || "").trim());
        if (!heads.length) return;
        tb.classList.add("stack");
        tb.querySelectorAll("tbody tr").forEach((tr) => Array.from(tr.children).forEach((td, i) => {
          if (td.getAttribute("data-label") !== (heads[i] || "")) td.setAttribute("data-label", heads[i] || "");
        }));
      });
    };
    const mo = new MutationObserver(() => { if (!queued) { queued = true; requestAnimationFrame(label); } });
    mo.observe(main, { childList: true, subtree: true });
    label();
    return () => mo.disconnect();
  }, [path, ready, user]);

  if (!ready || !user) return <Loading />;

  const student: Group[] = [
    { items: [
      { href: "/", icon: "home", label: t("nav_home") }, { href: "/results/", icon: "chart", label: t("nav_results") },
      { href: "/practice/", icon: "pencil", label: t("nav_practice") }, { href: "/badges/", icon: "medal", label: t("nav_badges") }, { href: "/me/", icon: "star", label: lang === "sw" ? "Safari yangu" : "My journey" },
      { href: "/leaderboard/", icon: "trophy", label: t("leaderboard") }, { href: "/tournaments/", icon: "zap", label: t("nav_tournaments") }, { href: "/progress/", icon: "trend", label: t("my_analytics") } ] },
    { title: t("nav_more"), items: [
      { href: "/notifications/", icon: "bell", label: t("notifications") }, { href: "/messages/", icon: "mail", label: t("messages") },
      { href: "/settings/", icon: "sliders", label: t("nav_settings") },
      { href: "/install/", icon: "download", label: t("install_app") } ] },
  ];
  const staff: Group[] = [
    { title: "Teaching", items: [
      { href: "/staff/", icon: "home", label: "Overview" }, { href: "/staff/questions/", icon: "file", label: "Questions" }, { href: "/staff/exams/", icon: "calendar", label: "Exams" },
      { href: "/staff/monitor/", icon: "activity", label: "Live monitor" }, { href: "/staff/analytics/", icon: "chart", label: "Analytics" },
      ...(admin ? [] : [{ href: "/messages/", icon: "mail", label: "Messages" }]) ] },
    ...(admin ? [{ title: "Administration", items: [
      { href: "/staff/people/", icon: "users", label: "People" }, { href: "/staff/guardians/", icon: "phone", label: "Parents" }, { href: "/staff/messages/", icon: "mail", label: "Messages" }, { href: "/staff/school/", icon: "building", label: "School analytics" }, { href: "/staff/gamification/", icon: "trophy", label: "Gamification" }, { href: "/staff/tournaments/", icon: "zap", label: "Tournaments" }, { href: "/staff/online/", icon: "radar", label: "Who is online" }, { href: "/staff/logins/", icon: "activity", label: "Login activity" }, { href: "/staff/visits/", icon: "eye", label: "Page visits" }, ...(user.role === "super_admin" ? [{ href: "/staff/lockouts/", icon: "lock", label: "Locked accounts" }] : []), { href: "/staff/reports/", icon: "download", label: "Download results" }, { href: "/staff/not-submitted/", icon: "file", label: "Not submitted" }, { href: "/staff/retakes/", icon: "shield", label: "Retake & extra time" }, { href: "/staff/selftest/", icon: "check", label: "Test an exam" }, { href: "/staff/paper/", icon: "file", label: "Home packages" },
      { href: "/staff/audit/", icon: "shield", label: "Audit log" }, { href: "/staff/settings/", icon: "sliders", label: "Settings" } ] }] : []),
    { title: "App", items: [{ href: "/install/", icon: "download", label: "Install the app" }] },
  ];
  const groups = isStudent ? student : staff;
  const active = (h: string) => (h === "/" ? path === "/" : h === "/staff/" ? path === "/staff/" || path === "/staff" : path.startsWith(h.replace(/\/$/, "")));
  const bottom = student[0].items.slice(0, 4).concat(student[1].items.find((i) => i.href === "/settings/")!);
  const name = `${user.first_name || ""} ${user.last_name || ""}`.trim() || user.username;
  const initials = (user.first_name || user.last_name ? `${(user.first_name || "")[0] || ""}${(user.last_name || "")[0] || ""}` : user.username.slice(0, 2)).toUpperCase();
  const role = user.role === "student" ? t("role_student") : user.role === "teacher" ? "Teacher" : user.role === "super_admin" ? "Super admin" : "Admin";

  return (
    <div className={`app ${side ? "with-side" : "focus"} ${isStudent && side ? "is-student" : ""}`}>
      <MessageBanner items={msgs.items} onClose={msgs.dismiss} />
      {isStudent && <InviteBanner />}
      {isStudent && <AnnouncementToast />}
      {user?.role === "teacher" && <ReturnedExamPopup />}
      {isStudent && <ScreenGuard />}
      {isStudent && !focus && <FluidUx />}
      <a href="#main" className="skip">{t("skip_to_content")}</a>
      {side && (
        <>
          <aside className={`side ${drawer ? "open" : ""}`} aria-label={t("main_menu")}>
            <div className="side-head">
              <Link href={isStudent ? "/" : "/staff/"} className="brand" aria-label={appName}><Logo size={38} /><span className="brand-name">{appName}</span></Link>
              <button type="button" className="side-close" onClick={() => setDrawer(false)} aria-label={t("close")}><Icon n="x" /></button>
            </div>
            <nav className="side-nav">
              {groups.map((g, gi) => (
                <div key={gi} className="side-group">
                  {g.title && <div className="side-title">{g.title}</div>}
                  {g.items.map((n) => (
                    <Link key={n.href} href={n.href} className={`side-link ${active(n.href) ? "on" : ""}`} aria-current={active(n.href) ? "page" : undefined}>
                      <Icon n={n.icon} /><span>{n.label}</span>
                      {n.href === "/notifications/" && unread > 0 && <b className="side-count">{unread > 9 ? "9+" : unread}</b>}
                      {n.href === "/messages/" && msgs.unseen > 0 && <b className="side-count">{msgs.unseen > 9 ? "9+" : msgs.unseen}</b>}
                    </Link>
                  ))}
                </div>
              ))}
            </nav>
            <div className="side-foot"><span className="avatar">{initials}</span><span className="who"><b>{name}</b><small>{role}</small></span></div>
          </aside>
          {drawer && <div className="scrim" onClick={() => setDrawer(false)} aria-hidden />}
        </>
      )}
      <div className="main-col">
        <header className="top">
          {side && <button type="button" className="btn icon menu-btn" onClick={() => setDrawer(true)} aria-label={t("open_menu")} aria-expanded={drawer}><Icon n="menu" /></button>}
          <Link href="/" className={`brand ${side ? "top-brand" : ""}`} aria-label={appName}><Logo size={38} /><span className="brand-name">{appName}</span></Link>
          <div className="top-right">
            <HolidayButtons />
            {online !== null && <span className="pill live" role="status" aria-label={t("online_n", { n: online })}><i className="live-dot" aria-hidden />{online}<span className="live-label"> {t("online_n", { n: online }).replace(String(online), "").trim()}</span></span>}
            <button type="button" className="btn icon ghost a11y-btn" onClick={() => setPanel(true)} aria-label={t("accessibility")} title={t("accessibility")}><Icon n="access" /></button>
            <Link href="/notifications/" className="btn icon ghost bell" aria-label={`${t("notifications")}${unread ? `: ${unread}` : ""}`}><Icon n="bell" />{unread > 0 && <b className="badge-dot">{unread > 9 ? "9+" : unread}</b>}</Link>
            {side && (
              <Dropdown label={name} button={<><span className="avatar sm">{initials}</span><span className="dd-name">{name}</span><Icon n="chevron" size={16} /></>}>
                <div className="dd-head"><b>{name}</b><small>{role}</small></div>
                {(isStudent || admin) && <Link role="menuitem" className="dd-item" href={isStudent ? "/settings/" : "/staff/settings/"}><Icon n="sliders" />{t("nav_settings")}</Link>}
                <Link role="menuitem" className="dd-item" href="/change-password/"><Icon n="key" />{t("change_password")}</Link>
                <button role="menuitem" type="button" className="dd-item" onClick={() => setPanel(true)}><Icon n="access" />{t("accessibility")}</button>
                <div className="dd-sep" role="separator" />
                <div className="dd-label"><Icon n="globe" size={14} />{t("language_menu")}</div>
                {([["en", "English"], ["sw", "Kiswahili"]] as const).map(([l, label]) => (
                  <button key={l} role="menuitemradio" aria-checked={lang === l} type="button" className="dd-item sub" onClick={() => savePrefs({ language: l })}>{label}{lang === l && <Icon n="check" size={16} />}</button>
                ))}
                <div className="dd-sep" role="separator" />
                <button role="menuitem" type="button" className="dd-item danger" onClick={() => logout()}><Icon n="logout" />{t("log_out")}</button>
              </Dropdown>
            )}
          </div>
        </header>
        <main id="main" className="page" tabIndex={-1}>
          <div key={path} className={`pg-in ${dir}`}>
            {title && <h1 className="page-title">{title}</h1>}
            {children}
          </div>
        </main>
        {!focus && <Footer />}
      </div>
      {isStudent && side && (
        <nav className="bottom" aria-label={t("main_menu")}>
          {bottom.map((n) => (
            <Link key={n.href} href={n.href} className={active(n.href) ? "on" : ""} aria-current={active(n.href) ? "page" : undefined}>
              <Icon n={n.icon} size={22} /><small>{n.label}</small>
            </Link>
          ))}
        </nav>
      )}
      {panel && (
        <Modal label={t("accessibility")} onClose={() => setPanel(false)}>
          <h2>{t("accessibility")}</h2>
          <A11yPanel compact />
          <button className="btn primary" onClick={() => setPanel(false)}>{t("done")}</button>
        </Modal>
      )}
    </div>
  );
}
