/** Mirror of exams/textmatch.py (offline practice marking): change both together. */
const SWAP: Record<string, string> = { "’": "'", "‘": "'", "´": "'", "`": "'", "“": '"', "”": '"', "«": '"', "»": '"', "–": "-", "—": "-", "‐": "-", "‑": "-", "−": "-", "×": "*", "÷": "/" };
const MATHS = /[0-9=+*/^<>%√π|_°]|^-|(?<!\p{L})\p{L}\s*[-!']|-\s*\p{L}(?!\p{L})|\(.*,.*\)/u;
const NUMBER = /^[+-]?(\d{1,3}(,\d{3})+(\.\d+)?|\d+([.,]\d+)?|\.\d+)$/;

const SPELL: Record<string, string> = Object.fromEntries("colour=color colours=colors centre=center centres=centers metre=meter metres=meters litre=liter litres=liters fibre=fiber neighbour=neighbor labour=labor favour=favor honour=honor behaviour=behavior vapour=vapor harbour=harbor theatre=theater defence=defense programme=program grey=gray sulphur=sulfur aluminium=aluminum haemoglobin=hemoglobin oesophagus=esophagus foetus=fetus travelling=traveling travelled=traveled modelling=modeling analyse=analyze catalyse=catalyze".split(" ").map((p) => p.split("=")));
for (const s of "organis recognis realis summaris memoris fertilis oxidis crystallis neutralis ionis magnetis vaporis minimis maximis civilis colonis industrialis".split(" ")) for (const e of ["e", "es", "ed", "ing", "ation"]) SPELL[s + e] = s.slice(0, -1) + "z" + e;
const ONES = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split(" "), TENS = "twenty thirty forty fifty sixty seventy eighty ninety".split(" "), ORD = "first second third fourth fifth sixth seventh eighth ninth tenth".split(" ");
const CONTRACT: [RegExp, string][] = [[/\bwon't\b/gi, "will not"], [/\bshan't\b/gi, "shall not"], [/\bcan't\b|\bcan not\b/gi, "cannot"], [/n't\b/gi, " not"], [/'re\b/gi, " are"], [/'ve\b/gi, " have"], [/'ll\b/gi, " will"], [/'m\b/gi, " am"]];

function number(words: string[]): number | null {
  let total = 0, part = 0;
  for (const w of words) {
    if (ONES.includes(w)) part += ONES.indexOf(w);
    else if (TENS.includes(w)) part += 20 + 10 * TENS.indexOf(w);
    else if (w === "hundred" && part) part *= 100;
    else if (w === "thousand" && part) { total += part * 1000; part = 0; }
    else if (w !== "and") return null;
  }
  return words.length && words[0] !== "and" && words[words.length - 1] !== "and" ? total + part : null;
}

const base = (s: unknown, cs: boolean) => {
  const t = String(s).replace(/[⁰¹²³⁴⁵⁶⁷⁸⁹]+/g, (m) => "^" + m.normalize("NFKC")).normalize("NFKC")
    .replace(/[’‘´`“”«»–—‐‑−×÷]/g, (c) => SWAP[c]).replace(/[\u200b-\u200d\ufeff]/g, "").split(/\s+/).filter(Boolean).join(" ");
  return cs ? t : t.toLowerCase().replace(/ß/g, "ss");
};

function keys(s: unknown, cs: boolean): string[] {
  const b = base(s, cs);
  let t = /^["']/.test(b) ? b.replace(/^["' ]+|["' ]+$/g, "") || b : b;
  if (t.length > 1 && ".,;:?".includes(t.slice(-1)) && t.slice(-2, -1) !== ".") t = t.slice(0, -1).replace(/["' ]+$/, "") || t;
  if (!t) return [t];
  if (MATHS.test(t)) {
    t = t.replace(/(?<!\d) | (?!\d)/g, "");
    if (!NUMBER.test(t)) return [t];
    const n = /,\d{3}(?!\d)/.test(t) || t.split(",").length > 2 ? t.replace(/,/g, "") : t.replace(",", ".");
    return ["#" + n.replace(/^\+/, "").replace(/^(-?)0+(?=\d)/, "$1").replace(/^(-?)\./, "$10.").replace(/(\.\d*?)0+$/, "$1").replace(/\.$/, "")];
  }
  const plain = t.normalize("NFD").replace(/\p{M}/gu, "");
  const full = CONTRACT.reduce((s, [r, to]) => s.replace(r, to), plain).replace(/&/g, " and ");
  const out = [" ", ""].flatMap((j) => {
    let w = full.replace(/[-/]/g, j).replace(/\p{P}/gu, "").split(/\s+/).filter(Boolean);
    if (w.length > 1 && ["a", "an", "the"].includes(w[0].toLowerCase())) w = w.slice(1);
    w = w.map((x) => SPELL[x] ?? x);
    const text = w.join(" "), n = number(w.map((x) => x.toLowerCase())), o = ORD.indexOf(text.toLowerCase());
    return [n === null ? text : "#" + n, ...(o >= 0 ? [o + 1 + ["st", "nd", "rd", "th"][Math.min(o, 3)]] : [])];
  }).filter(Boolean);
  return out.length ? out : [t];
}

function close(x: string, y: string): boolean {
  const stem = (s: string) => { s = s.replace(/^to /, ""); return s.endsWith("ies") ? s.slice(0, -3) + "y" : s.replace(/(?<=[sxz]|[cs]h)es$|(?<!s)s$/, ""); };
  const a = stem(x), b = stem(y);
  if (a === b) return true;
  if (Math.min(a.length, b.length) < 5 || Math.abs(a.length - b.length) > 1 || a[0] === "#" || b[0] === "#" || MATHS.test(a + " " + b)) return false;
  let i = 0;
  while (i < Math.min(a.length, b.length) && a[i] === b[i]) i++;
  return a.slice(i + 1) === b.slice(i + 1) || a.slice(i) === b.slice(i + 1) || a.slice(i + 1) === b.slice(i) || (a[i] === b[i + 1] && a[i + 1] === b[i] && a.slice(i + 2) === b.slice(i + 2));
}

export function matches(given: unknown, accepted: unknown[], cs = false, exact = false, lenient = false): boolean {
  if (exact) return accepted.some((a) => base(given, cs) === base(a, cs));
  const g = keys(given, cs);
  return accepted.some((a) => keys(a, cs).some((k) => g.includes(k) || (lenient && g.some((x) => close(x, k)))));
}
