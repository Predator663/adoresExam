/** The public landing page of the platform (/welcome/). Markup is a fixed, trusted string (no user input); behaviour is plain DOM code so it
 *  can be tested without React. page.tsx renders LANDING_HTML once and calls initLanding(root) in an effect. Every animation is switched
 *  off for people who asked their device for reduced motion: they see the finished state instead. */

const I = {
  check: '<svg viewBox="0 0 24 24" width="1em" height="1em" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12.5l4.5 4.5L19 7"/></svg>',
  cap: '<svg viewBox="0 0 24 24" width="1em" height="1em" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M2 9l10-5 10 5-10 5z"/><path d="M6 11.5V16c0 1.4 2.7 3 6 3s6-1.6 6-3v-4.5"/><path d="M22 9v6"/></svg>',
  arrow: '<svg viewBox="0 0 24 24" width="1em" height="1em" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12h14M13 6l6 6-6 6"/></svg>',
  flame: '<svg viewBox="0 0 24 24" width="1em" height="1em" fill="currentColor"><path d="M12 2c1 3.5-1.5 5-3 7-1.4 1.8-2 3.3-2 5a5 5 0 0010 0c0-2-1-3.4-2-4.6-.3 1.2-.9 1.9-1.8 2.3C14 9 13.6 5.2 12 2z"/></svg>',
  star: '<svg viewBox="0 0 24 24" width="1em" height="1em" fill="currentColor"><path d="M12 2l2.9 6.3 6.9.8-5.1 4.7 1.4 6.8L12 17l-6.1 3.6 1.4-6.8L2.2 9.1l6.9-.8z"/></svg>',
  shield: '<svg viewBox="0 0 24 24" width="1em" height="1em" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3l8 3v6c0 4.5-3.2 7.8-8 9-4.8-1.2-8-4.5-8-9V6z"/><path d="M9 12l2.2 2.2L15.5 10"/></svg>',
};

const MARQUEE = ["Auto-marked in seconds", "Android & iPhone", "Works on a laptop", "Installable like an app", "English & Kiswahili", "Offline copy of your results", "Streaks, XP & badges", "SMS to parents", "Question bank", "Accessible themes", "One platform, many schools"];

const NODES = [[250, 40, "Your school"], [420, 135, "Your school"], [420, 275, "Your school"], [250, 370, "Your school"], [80, 275, "Your school"], [80, 135, "Your school"]];

const hub = () => {
  const lines = NODES.map(([x, y], i) => `<path class="mh-line" d="M250 205 L${x} ${y}" style="--i:${i}"/><circle class="mh-pkt" r="4" style="--i:${i}"><animateMotion dur="${3 + (i % 3) * 0.6}s" begin="${i * 0.5}s" repeatCount="indefinite" path="M250 205 L${x} ${y}"/></circle>`).join("");
  const nodes = NODES.map(([x, y, t], i) => `<g class="mh-node" style="--i:${i}" transform="translate(${x} ${y})"><circle r="30" class="mh-ring"/><circle r="22" class="mh-dot"/><g transform="translate(-9 -9)" class="mh-ic">${I.cap.replace('width="1em" height="1em"', 'width="18" height="18"')}</g><text y="48" text-anchor="middle">${t}</text></g>`).join("");
  return `<svg class="mh" viewBox="0 0 500 410" role="img" aria-label="One platform connected to many separate schools">${lines}<g transform="translate(250 205)"><circle r="62" class="mh-pulse"/><circle r="62" class="mh-pulse p2"/><circle r="44" class="mh-core"/><text y="5" text-anchor="middle" class="mh-t">Platform</text></g>${nodes}</svg>`;
};

export const LANDING_HTML = `
<a class="lp-skip" href="#lp-main">Skip to content</a>
<header class="lp-nav" id="lp-nav">
  <div class="lp-wrap lp-nav-in">
    <a class="lp-logo" href="/welcome/" aria-label="Online Exams home"><span class="lp-logo-mark">${I.cap}</span><b>Online Exams</b></a>
    <nav class="lp-links" id="lp-links" aria-label="Main">
      <a href="#features">Features</a><a href="#how">How it works</a><a href="#schools">For many schools</a><a href="#trust">Why schools trust it</a>
    </nav>
    <div class="lp-nav-cta"><a class="lp-btn ghost" href="#find">Sign in</a><a class="lp-btn solid" href="/register-school/">Register<span class="lp-long"> your school</span></a></div>
    <button class="lp-burger" id="lp-burger" aria-label="Menu" aria-expanded="false" aria-controls="lp-links"><i></i><i></i><i></i></button>
  </div>
</header>

<main id="lp-main">
<section class="lp-hero" id="top">
  <div class="lp-aurora" aria-hidden="true"><i class="a1"></i><i class="a2"></i><i class="a3"></i></div>
  <div class="lp-grid" aria-hidden="true"></div>
  <canvas class="lp-sparks" id="lp-sparks" aria-hidden="true"></canvas>
  <div class="lp-wrap lp-hero-in">
    <div class="lp-hero-copy">
      <a class="lp-badge rv" href="/register-school/"><span class="lp-pulse-dot"></span>Now open to every school <span class="lp-badge-arrow">${I.arrow}</span></a>
      <h1 class="lp-h1" aria-label="Exams your whole school can sit from home.">
        <span class="w" style="--w:0">Exams</span> <span class="w" style="--w:1">your</span> <span class="w" style="--w:2">whole</span> <span class="w" style="--w:3">school</span>
        <span class="w grad" style="--w:4">can</span> <span class="w grad" style="--w:5">sit</span> <span class="w grad" style="--w:6">from</span> <span class="w grad" style="--w:7">home.</span>
      </h1>
      <p class="lp-lead rv" style="--d:.5">Teachers write the questions once. Students sit the exam on any phone. Marking, results, streaks and reports happen by themselves, for every class in every school.</p>
      <div class="lp-cta rv" style="--d:.65">
        <a class="lp-btn solid big shimmer" href="/register-school/">Register your school ${I.arrow}</a>
        <a class="lp-btn ghost big" href="#find">Find my school</a>
      </div>
      <form class="lp-find rv" id="find" style="--d:.8" autocomplete="off" novalidate>
        <label for="lp-host">Already registered? Go to your school's sign-in</label>
        <div class="lp-find-row"><input id="lp-host" name="host" inputmode="url" autocapitalize="none" spellcheck="false" placeholder="your-school.example.com"><button class="lp-btn solid" type="submit">Go ${I.arrow}</button></div>
        <p class="lp-find-msg" id="lp-find-msg" role="status" aria-live="polite"></p>
      </form>
    </div>

    <div class="lp-stage rv" style="--d:.35" id="lp-stage">
      <div class="lp-chip c1"><span class="ci ok">${I.check}</span>Marked instantly</div>
      <div class="lp-chip c2"><span class="ci fire">${I.flame}</span>7-day streak</div>
      <div class="lp-chip c3"><span class="ci star">${I.star}</span>+20 XP</div>
      <div class="lp-device" id="lp-device" role="img" aria-label="Animation: a student answers a question, submits it and sees the result straight away">
        <div class="dv-top"><span class="dv-live"></span><span class="dv-sub" id="dv-sub">Biology</span><span class="dv-timer" id="dv-timer">09:42</span></div>
        <div class="dv-prog"><i id="dv-prog"></i></div>
        <div class="dv-body" id="dv-body">
          <p class="dv-q" id="dv-q"></p>
          <div class="dv-opts" id="dv-opts"></div>
          <button class="dv-submit" id="dv-submit" tabindex="-1">Submit answer</button>
        </div>
        <div class="dv-result" id="dv-result"><div class="dv-ring"><svg viewBox="0 0 80 80"><circle cx="40" cy="40" r="34" class="r0"/><circle cx="40" cy="40" r="34" class="r1" id="dv-arc"/></svg><b id="dv-score">0%</b></div>
          <div class="dv-res-t"><strong>Correct!</strong><span>Marked instantly</span></div><div class="dv-xp" id="dv-xp">+20 XP</div></div>
        <div class="dv-cursor" id="dv-cursor"><svg viewBox="0 0 24 24" width="22" height="22"><path d="M4 2l15 9-6.5 1.6L9.8 19z" fill="#fff" stroke="#0b1d16" stroke-width="1.4" stroke-linejoin="round"/></svg><i></i></div>
        <div class="dv-burst" id="dv-burst" aria-hidden="true"></div>
      </div>
    </div>
  </div>
  <div class="lp-marquee" aria-hidden="true"><div class="lp-mq-track">${[0, 1].map(() => MARQUEE.map((m) => `<span><i></i>${m}</span>`).join("")).join("")}</div></div>
</section>

<section class="lp-sec" id="features">
  <div class="lp-wrap">
    <p class="lp-eyebrow rv">Everything an exam day needs</p>
    <h2 class="lp-h2 rv">One calm place for the whole exam, <span class="grad">from question to report.</span></h2>
    <div class="lp-bento">
      <article class="bn big rv" style="--d:0">
        <div><h3>Marked the moment it ends</h3><p>Multiple choice, true or false, matching, short answers and numbers are marked automatically with the same rules every time. Results are published when the school decides, with the right answers explained.</p></div>
        <div class="bn-vis v-mark" aria-hidden="true">${[1, 2, 3, 4, 5].map((n) => `<div class="mk" style="--i:${n}"><em>${n}</em><span></span><b>${I.check}</b></div>`).join("")}<div class="mk-total"><small>Score</small><strong>5 / 5</strong></div></div>
      </article>
      <article class="bn rv" style="--d:.08">
        <div class="bn-vis v-shield" aria-hidden="true"><div class="sh">${I.shield}</div><i></i><i></i><i></i></div>
        <h3>Fair, secure sittings</h3><p>Leaving the page, copying and sharing screens are noticed and logged. Teachers watch the room live and can pause or lock a sitting.</p>
      </article>
      <article class="bn rv" style="--d:.16">
        <div class="bn-vis v-xp" aria-hidden="true"><div class="xpbar"><i></i></div><div class="fl">${I.flame}</div><div class="bd b1">${I.star}</div><div class="bd b2">${I.star}</div></div>
        <h3>Students want to come back</h3><p>Streaks, XP, badges, practice and friendly tournaments turn revision into a habit, with a personal journey page for each student.</p>
      </article>
      <article class="bn rv" style="--d:.08">
        <div class="bn-vis v-sms" aria-hidden="true"><div class="msg m1">Your child scored 82% in Mathematics.</div><div class="msg m2">Results for Geography are ready.</div></div>
        <h3>Parents stay in the loop</h3><p>Results and reminders reach parents by SMS, with numbers kept private and masked on screen.</p>
      </article>
      <article class="bn rv" style="--d:.16">
        <div class="bn-vis v-bank" aria-hidden="true"><div class="cd c1"></div><div class="cd c2"></div><div class="cd c3"><i></i><i></i><i></i></div></div>
        <h3>A bank of ready questions</h3><p>Start from thousands of practice questions by subject, topic and difficulty, then add your own with images.</p>
      </article>
      <article class="bn rv" style="--d:.24">
        <div class="bn-vis v-test" aria-hidden="true"><div class="tr"><span></span>All correct</div><div class="tr"><span></span>All wrong</div><div class="tr"><span></span>Half right</div></div>
        <h3>Test before you publish</h3><p>A built-in robot sits your exam in every way a student could, then proves the marks add up before anyone else sees it.</p>
      </article>
      <article class="bn wide rv" style="--d:.08">
        <div><h3>Made for real classrooms, not ideal ones</h3><p>Works on low-cost Android phones and iPhones, installs like an app, keeps a copy of results for patchy networks, and speaks English and Kiswahili. Large text, high contrast and colour-blind themes are built in.</p></div>
        <div class="bn-vis v-theme" aria-hidden="true"><span class="t1"></span><span class="t2"></span><span class="t3"></span><span class="t4"></span><div class="th-card"><i></i><i></i><i></i></div></div>
      </article>
    </div>
  </div>
</section>

<section class="lp-sec dark" id="how">
  <div class="lp-wrap">
    <p class="lp-eyebrow rv">From sign-up to first result</p>
    <h2 class="lp-h2 rv">Ready in an afternoon, <span class="grad">not a term.</span></h2>
    <ol class="lp-steps" id="lp-steps">
      <li class="rv"><span class="num">1</span><div><h3>Register your school</h3><p>Tell us about your school in a short form. We review it and answer by email. You can follow progress with your reference number.</p></div></li>
      <li class="rv"><span class="num">2</span><div><h3>Get your own address and accounts</h3><p>Your school gets its own web address and its own private space. Upload your students from a spreadsheet and every student has an account with a first password to change.</p></div></li>
      <li class="rv"><span class="num">3</span><div><h3>Set an exam, then let it run</h3><p>Write questions, choose the time window and who may sit. Students sit from home, results arrive after the exam ends, and reports are one tap away.</p></div></li>
    </ol>
  </div>
</section>

<section class="lp-sec" id="schools">
  <div class="lp-wrap lp-split">
    <div>
      <p class="lp-eyebrow rv">Built for many schools</p>
      <h2 class="lp-h2 rv">One platform. <span class="grad">Every school stays its own.</span></h2>
      <p class="lp-p rv">Each school has its own address, students, teachers, exams and results, kept apart from every other school. Your school keeps its own name, logo, time zone, language and class names, whether you say Form, Grade or Year.</p>
      <ul class="lp-ticks rv">
        <li>${I.check}<span><b>Separate by design.</b> One school can never see another school's data.</span></li>
        <li>${I.check}<span><b>Your settings.</b> Time zone, phone country code and class levels are yours.</span></li>
        <li>${I.check}<span><b>Simple to start.</b> Register, wait for approval, then sign in.</span></li>
      </ul>
      <div class="lp-cta rv"><a class="lp-btn solid big" href="/register-school/">Register your school ${I.arrow}</a></div>
    </div>
    <div class="lp-hub rv" style="--d:.15">${hub()}</div>
  </div>
</section>

<section class="lp-sec dark" id="trust">
  <div class="lp-wrap">
    <p class="lp-eyebrow rv">Why schools trust it</p>
    <h2 class="lp-h2 rv">Careful with children's data, <span class="grad">calm on exam day.</span></h2>
    <div class="lp-facts">
      <div class="ft rv"><b>Private</b><p>Student information stays inside the student's own school. Gender is optional and never changes what a student can do.</p></div>
      <div class="ft rv" style="--d:.06"><b>Fair</b><p>Every answer is marked by the same rules. Teachers can correct a wrong answer key and results update for everyone.</p></div>
      <div class="ft rv" style="--d:.12"><b>Accessible</b><p>Big touch targets, dyslexia-friendly text, high contrast and colour-blind themes, and plain language.</p></div>
      <div class="ft rv" style="--d:.18"><b>Resilient</b><p>Handles a whole school sitting at once, with queues and automatic retries when the network is busy.</p></div>
    </div>
  </div>
</section>

<section class="lp-final">
  <div class="lp-aurora small" aria-hidden="true"><i class="a1"></i><i class="a2"></i></div>
  <div class="lp-wrap lp-final-in">
    <h2 class="lp-h2 rv">Give every student a fair exam, <span class="grad">wherever they are.</span></h2>
    <p class="lp-p rv">Registration is free to ask for and reviewed by a person. You will hear back by email.</p>
    <div class="lp-cta center rv"><a class="lp-btn solid big shimmer" href="/register-school/">Register your school ${I.arrow}</a><a class="lp-btn ghost big" href="#find">Sign in to my school</a></div>
  </div>
</section>
</main>

<footer class="lp-foot">
  <div class="lp-wrap lp-foot-in">
    <div class="lp-logo"><span class="lp-logo-mark">${I.cap}</span><b>Online Exams</b></div>
    <nav aria-label="Footer"><a href="/register-school/">Register a school</a><a href="/register-school/">Check my application</a><a href="/about/">About</a><a href="/privacy/">Privacy</a><a href="/terms/">Terms</a><a href="/accessibility/">Accessibility</a></nav>
  </div>
</footer>
`;

/* ------------------------------------------------------------------ behaviour */

type Q = { subject: string; q: string; o: string[]; ok: number; wrong: number };
const QS: Q[] = [
  { subject: "Biology", q: "Which gas do plants take in for photosynthesis?", o: ["Oxygen", "Carbon dioxide", "Nitrogen", "Hydrogen"], ok: 1, wrong: 0 },
  { subject: "Mathematics", q: "Solve for x:  3x + 5 = 20", o: ["x = 3", "x = 5", "x = 15", "x = 25/3"], ok: 1, wrong: 2 },
  { subject: "Geography", q: "Which line of latitude is 0°?", o: ["The Equator", "Tropic of Cancer", "Prime Meridian", "Arctic Circle"], ok: 0, wrong: 2 },
];

export function cleanHost(v: string, base = ""): string {
  let h = String(v || "").trim().toLowerCase();
  h = h.replace(/^[a-z][a-z0-9+.-]*:\/\//, "").split(/[/?#]/)[0].replace(/:\d+$/, "").replace(/\.$/, "");
  if (!h) return "";
  if (!h.includes(".") && base) h = `${h}.${base}`;
  return /^[a-z0-9]([a-z0-9.-]*[a-z0-9])?$/.test(h) && h.includes(".") ? h : "";
}

export function initLanding(root: HTMLElement, opts: { baseDomain?: string } = {}): () => void {
  const $ = <T extends HTMLElement = HTMLElement>(s: string) => root.querySelector(s) as T | null;
  const $$ = (s: string) => Array.from(root.querySelectorAll<HTMLElement>(s));
  const still = typeof matchMedia !== "undefined" && matchMedia("(prefers-reduced-motion: reduce)").matches;
  const undo: (() => void)[] = [];
  const on = <K extends keyof WindowEventMap>(t: Window | HTMLElement | Document, ev: string, fn: (e: any) => void, o?: AddEventListenerOptions) => { t.addEventListener(ev, fn, o); undo.push(() => t.removeEventListener(ev, fn, o)); };
  if (still) root.classList.add("lp-still");

  /* reveal on scroll */
  const rv = $$(".rv");
  if (still || typeof IntersectionObserver === "undefined") rv.forEach((e) => e.classList.add("in"));
  else {
    const io = new IntersectionObserver((es) => es.forEach((e) => { if (e.isIntersecting) { const el = e.target as HTMLElement; el.classList.add("in"); io.unobserve(el); window.setTimeout(() => el.classList.add("done"), 1400); } }), { threshold: 0.12, rootMargin: "0px 0px -6% 0px" });
    rv.forEach((e) => io.observe(e));
    undo.push(() => io.disconnect());
  }
  requestAnimationFrame(() => root.classList.add("lp-ready"));

  /* nav: glass on scroll, mobile menu, scroll progress of the steps, hero parallax */
  const nav = $("#lp-nav"), steps = $("#lp-steps"), links = $("#lp-links"), burger = $("#lp-burger");
  let ticking = false;
  const onScroll = () => {
    if (ticking) return; ticking = true;
    requestAnimationFrame(() => {
      ticking = false;
      const y = window.scrollY || 0;
      nav?.classList.toggle("scrolled", y > 12);
      if (!still) root.style.setProperty("--sy", String(Math.min(y, 900)));
      if (steps) { const r = steps.getBoundingClientRect(), h = window.innerHeight; steps.style.setProperty("--p", String(Math.max(0, Math.min(1, (h * 0.62 - r.top) / Math.max(1, r.height))))); }
    });
  };
  on(window, "scroll", onScroll, { passive: true }); on(window, "resize", onScroll); onScroll();
  on(burger!, "click", () => { const o = !nav!.classList.contains("open"); nav!.classList.toggle("open", o); burger!.setAttribute("aria-expanded", String(o)); });
  on(links!, "click", () => { nav!.classList.remove("open"); burger!.setAttribute("aria-expanded", "false"); });

  /* hero: mouse parallax + spotlight on cards */
  const stage = $("#lp-stage");
  if (!still && stage) {
    on(root.querySelector<HTMLElement>(".lp-hero")!, "pointermove", (e: PointerEvent) => {
      const r = stage.getBoundingClientRect();
      stage.style.setProperty("--px", String(((e.clientX - r.left) / r.width - 0.5).toFixed(3)));
      stage.style.setProperty("--py", String(((e.clientY - r.top) / r.height - 0.5).toFixed(3)));
    });
  }
  $$(".bn, .ft").forEach((c) => on(c, "pointermove", (e: PointerEvent) => { const r = c.getBoundingClientRect(); c.style.setProperty("--mx", `${e.clientX - r.left}px`); c.style.setProperty("--my", `${e.clientY - r.top}px`); }));

  /* "find my school" */
  const form = $<HTMLFormElement>("#find"), msg = $("#lp-find-msg"), input = $<HTMLInputElement>("#lp-host");
  on(form!, "submit", (e: Event) => {
    e.preventDefault();
    const h = cleanHost(input!.value, opts.baseDomain || "");
    if (!h) { msg!.textContent = "Type the full address your school gave you, for example school-name.example.com"; msg!.className = "lp-find-msg bad"; input!.focus(); return; }
    msg!.className = "lp-find-msg"; msg!.textContent = `Opening ${h} ...`;
    location.href = `${location.protocol}//${h}${/localhost$/.test(h) && location.port ? ":" + location.port : ""}/login/`;  // same scheme as this page; on your own computer keep the port
  });

  /* sparks canvas (soft rising dots) */
  const cv = $<HTMLCanvasElement>("#lp-sparks");
  if (cv && !still && cv.getContext) {
    const ctx = cv.getContext("2d")!; let w = 0, h = 0, raf = 0, vis = true;
    const N = window.innerWidth < 700 ? 22 : 46;
    const P = Array.from({ length: N }, () => ({ x: Math.random(), y: Math.random(), r: Math.random() * 1.6 + 0.5, s: Math.random() * 0.00006 + 0.00002, a: Math.random() * 0.5 + 0.15 }));
    const size = () => { const d = Math.min(window.devicePixelRatio || 1, 2); w = cv.clientWidth; h = cv.clientHeight; cv.width = w * d; cv.height = h * d; ctx.setTransform(d, 0, 0, d, 0, 0); };
    size(); on(window, "resize", size);
    let last = performance.now();
    const tick = (t: number) => {
      raf = requestAnimationFrame(tick); if (!vis) return;
      const dt = Math.min(48, t - last); last = t;
      ctx.clearRect(0, 0, w, h);
      for (const p of P) { p.y -= p.s * dt; if (p.y < -0.02) { p.y = 1.02; p.x = Math.random(); } ctx.globalAlpha = p.a * (0.5 + 0.5 * Math.sin(t / 900 + p.x * 9)); ctx.fillStyle = "#7ff0c3"; ctx.beginPath(); ctx.arc(p.x * w, p.y * h, p.r, 0, 6.283); ctx.fill(); }
    };
    raf = requestAnimationFrame(tick);
    const vio = new IntersectionObserver((es) => { vis = es[0].isIntersecting; }); vio.observe(cv);
    undo.push(() => { cancelAnimationFrame(raf); vio.disconnect(); });
  }

  /* the demo: a student answers, submits, and is marked at once */
  const dev = $("#lp-device"), body = $("#dv-body"), qEl = $("#dv-q"), optsEl = $("#dv-opts"), sub = $("#dv-sub"), prog = $("#dv-prog"), cursor = $("#dv-cursor"),
        submit = $("#dv-submit"), result = $("#dv-result"), arc = root.querySelector("#dv-arc") as SVGCircleElement | null, score = $("#dv-score"), burst = $("#dv-burst"), timer = $("#dv-timer");
  const timers: number[] = []; let running = false, idx = 0, secs = 9 * 60 + 42;
  const later = (fn: () => void, ms: number) => { timers.push(window.setTimeout(fn, ms)); };
  const clear = () => { timers.splice(0).forEach(clearTimeout); };
  const mmss = (s: number) => `${String(Math.floor(s / 60)).padStart(2, "0")}:${String(s % 60).padStart(2, "0")}`;
  const moveTo = (el: HTMLElement | null, dx = 0.55, dy = 0.5) => {
    if (!el || !dev || !cursor) return;
    const d = dev.getBoundingClientRect(), r = el.getBoundingClientRect();
    cursor.style.transform = `translate(${r.left - d.left + r.width * dx}px, ${r.top - d.top + r.height * dy}px)`;
  };
  const tap = () => { cursor?.classList.remove("tap"); void cursor?.offsetWidth; cursor?.classList.add("tap"); };
  const load = (i: number, final = false) => {
    const q = QS[i % QS.length];
    sub!.textContent = q.subject; qEl!.textContent = q.q;
    optsEl!.innerHTML = q.o.map((t, n) => `<button class="dv-opt" data-n="${n}" tabindex="-1" style="--i:${n}"><i>${"ABCD"[n]}</i><span>${t}</span><b>${I.check}</b></button>`).join("");
    body!.classList.remove("done"); result!.classList.remove("show"); submit!.classList.remove("on", "ready"); burst!.innerHTML = "";
    prog!.style.width = `${((i % QS.length) + 1) / QS.length * 100}%`;
    if (final) { const o = optsEl!.querySelectorAll<HTMLElement>(".dv-opt")[q.ok]; o.classList.add("sel", "right"); body!.classList.add("done"); showResult(true); }
  };
  const showResult = (instant = false) => {
    result!.classList.add("show");
    const to = 100, c = 2 * Math.PI * 34;
    arc!.style.strokeDasharray = String(c);
    if (instant) { arc!.style.strokeDashoffset = "0"; score!.textContent = "100%"; return; }
    arc!.style.strokeDashoffset = String(c);
    requestAnimationFrame(() => requestAnimationFrame(() => { arc!.style.strokeDashoffset = "0"; }));
    const t0 = performance.now(); const step = (t: number) => { const k = Math.min(1, (t - t0) / 900); score!.textContent = `${Math.round(to * (1 - Math.pow(1 - k, 3)))}%`; if (k < 1 && running) requestAnimationFrame(step); }; requestAnimationFrame(step);
    burst!.innerHTML = Array.from({ length: 16 }, (_, n) => `<i style="--a:${(n / 16) * 360}deg;--r:${50 + (n % 4) * 14}px;--c:${["#5fd4a5", "#fbbf24", "#60a5fa", "#f472b6"][n % 4]}"></i>`).join("");
  };
  const run = () => {
    if (!running) return;
    const q = QS[idx % QS.length]; load(idx);
    const opts = Array.from(optsEl!.querySelectorAll<HTMLElement>(".dv-opt"));
    moveTo(qEl as HTMLElement, 0.2, 1.1);
    later(() => { moveTo(opts[q.wrong]); opts[q.wrong].classList.add("hov"); }, 1100);
    later(() => { opts[q.wrong].classList.remove("hov"); moveTo(opts[q.ok]); opts[q.ok].classList.add("hov"); }, 2200);
    later(() => { tap(); opts[q.ok].classList.remove("hov"); opts[q.ok].classList.add("sel"); submit!.classList.add("on"); }, 3000);
    later(() => { moveTo(submit); }, 3500);
    later(() => { tap(); submit!.classList.add("ready"); }, 4300);
    later(() => { opts[q.ok].classList.add("right"); body!.classList.add("done"); showResult(); moveTo(result as HTMLElement, 0.86, 0.5); }, 4600);
    later(() => { idx++; result!.classList.remove("show"); body!.classList.remove("done"); later(run, 450); }, 8200);
  };
  const tickTimer = window.setInterval(() => { if (running && timer) { secs = secs > 0 ? secs - 1 : 9 * 60 + 42; timer.textContent = mmss(secs); } }, 1000);
  undo.push(() => { clearInterval(tickTimer); clear(); running = false; });
  if (dev) {
    if (still) { load(0, true); }
    else if (typeof IntersectionObserver !== "undefined") {
      const dio = new IntersectionObserver((es) => {
        const v = es[0].isIntersecting;
        if (v && !running) { running = true; load(idx); later(run, 500); }
        if (!v && running) { running = false; clear(); }
      }, { threshold: 0.25 });
      dio.observe(dev); undo.push(() => dio.disconnect());
    } else load(0, true);
  }

  return () => { undo.splice(0).forEach((f) => f()); };
}
