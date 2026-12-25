/** Mirror of exams/mathmatch.py: change both together. */
const POINTS = [1.3, 2.7, 0.6, 3.1, 1.9, 0.45, 2.2, 1.1, 3.7, 0.85, 2.9];
type F = (e: Record<string, number>) => number;

export function stripUnit(s: unknown, unit?: string): string {
  const t = String(s).trim();
  return unit ? t.replace(new RegExp("(?<=[\\d)])\\s*" + unit.replace(/[.*+?^${}()|[\]\\]/g, "\\$&") + "\\.?$", "i"), "") : t;
}

export function number(s: unknown, unit?: string): number | null {
  let t = stripUnit(s, unit).replace(/\u2212/g, "-").trim().replace(/\.+$/, "");
  const m = t.match(/^(-)?(?:(\d+)\s+)?(\d+)\s*\/\s*(\d+)$/);
  if (m) return +m[4] ? (m[1] ? -1 : 1) * (+(m[2] || 0) + +m[3] / +m[4]) : null;
  t = t.replace(/ /g, "");
  t = t.split(",").length === 2 && !/,\d{3}(?!\d)/.test(t) ? t.replace(",", ".") : t.replace(/,/g, "");
  const n = Number(t);
  return t && Number.isFinite(n) ? n : null;
}

export function roundedScore(value: number, exact: number, rule: { by: string; n: number; half?: boolean }): number {
  const rnd = (x: number) => {
    const places = rule.by === "dp" ? rule.n : rule.n - 1 - (x ? Math.floor(Math.log10(Math.abs(x))) : 0);
    const f = 10 ** places;
    return (Math.sign(x) * Math.round(Math.abs(x) * f * (1 + 1e-12))) / f;
  };
  const target = rnd(exact), close = (a: number, b: number) => Math.abs(a - b) <= 1e-9 * Math.max(1, Math.abs(b));
  if (close(value, target)) return 1;
  return rule.half && close(rnd(value), target) && Math.abs(value - exact) < Math.abs(target - exact) ? 0.5 : 0;
}

function parse(text: string): F {
  const tokens = text.match(/\d+(?:\.\d+)?|\.\d+|\S/g) || [];
  let pos = 0;
  const peek = () => tokens[pos] || "";
  const expr = (): F => {
    let f = term();
    while (peek() === "+" || peek() === "-") {
      const op = tokens[pos++], a = f, b = term();
      f = op === "+" ? (e) => a(e) + b(e) : (e) => a(e) - b(e);
    }
    return f;
  };
  const term = (): F => {
    let f = unary();
    while (/^([*/(]|[A-Za-z])$/.test(peek())) {
      const op = peek() === "*" || peek() === "/" ? tokens[pos++] : "*", a = f, b = unary();
      f = op === "*" ? (e) => a(e) * b(e) : (e) => a(e) / b(e);
    }
    return f;
  };
  const unary = (): F => {
    if (peek() === "-") { pos++; const a = unary(); return (e) => -a(e); }
    const a = atom();
    if (peek() !== "^") return a;
    pos++;
    const b = unary();
    return (e) => { const y = b(e); return Math.abs(y) > 12 ? NaN : a(e) ** y; };
  };
  const atom = (): F => {
    const t = tokens[pos++] || "";
    if (t === "(") { const f = expr(); if (tokens[pos++] !== ")") throw new Error(); return f; }
    if (/^[\d.]/.test(t) && !Number.isNaN(+t)) return () => +t;
    if (/^[A-Za-z]$/.test(t)) return (e) => e[t];
    throw new Error();
  };
  const f = expr();
  if (pos !== tokens.length) throw new Error();
  return f;
}

function shape(s: string) {
  let depth = 0, terms = 1, factors = 0;
  for (let i = 0; i < s.length; i++) {
    const c = s[i], prev = i ? s[i - 1] : "";
    if (c === "(") { if (depth === 0 && prev !== "^") factors++; depth++; }
    else if (c === ")") depth--;
    else if (depth === 0) {
      if ((c === "+" || c === "-") && i && !"*/^(+-".includes(prev)) terms++;
      else if (/[A-Za-z0-9]/.test(c) && prev !== "^" && !(/\d/.test(c) && /\d/.test(prev)) && s.slice(i) !== "1") factors++;
    }
  }
  const inside = (s.match(/\([^()]*\)/g) || []).join(" ");
  return { terms, factors, brackets: s.split("(").length - 1, power: Math.max(1, ...Array.from(inside.matchAll(/\^(\d+)/g), (m) => +m[1])) };
}

const clean = (s: unknown) => String(s).replace(/[⁰¹²³⁴⁵⁶⁷⁸⁹]+/g, (m) => "^" + m.normalize("NFKC")).normalize("NFKC")
  .replace(/[–—−]/g, "-").replace(/×/g, "*").replace(/÷/g, "/").replace(/\*\*/g, "^").replace(/\s/g, "").replace(/\.+$/, "");

export function sameAlgebra(given: unknown, accepted: unknown, form = "any"): boolean {
  let g = clean(given), a = clean(accepted);
  if (g.includes("=") || a.includes("=")) {
    const gl = g.slice(0, g.lastIndexOf("=") + 1), al = a.slice(0, a.lastIndexOf("=") + 1);
    if (gl && gl !== al) return false;
    g = g.slice(gl.length); a = a.slice(al.length);
  }
  if (g.length > 80 || /[A-Za-z]{4}/.test(g)) return false;
  let fg: F, fa: F;
  try { fg = parse(g); fa = parse(a); } catch { return false; }
  const names = Array.from(new Set((g + a).match(/[A-Za-z]/g) || []));
  let tested = 0;
  for (let i = 0; i < 8; i++) {
    const env = Object.fromEntries(names.map((v) => [v, POINTS[(i * 7 + v.charCodeAt(0)) % POINTS.length]]));
    const x = fg(env), y = fa(env);
    if (!Number.isFinite(x) || !Number.isFinite(y)) continue;
    if (Math.abs(x - y) > 1e-8 * Math.max(1, Math.abs(x), Math.abs(y))) return false;
    tested++;
  }
  if (tested < 3) return false;
  const s = shape(g), t = shape(a);
  if (form === "expanded") return s.brackets === 0 && s.terms <= t.terms;
  if (form === "factorised") return s.terms === 1 && s.brackets >= 1 && s.factors >= t.factors && s.power <= t.power;
  return true;
}
