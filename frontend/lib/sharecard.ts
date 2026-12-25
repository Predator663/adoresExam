/** A picture of her progress, drawn on her own phone (nothing is uploaded), ready to share or save. */
export type CardData = { name: string; title: string; level: number; xp: number; streak: number; badges: string[]; avatar: string; app: string; lang: "en" | "sw" };

export async function makeCard(c: CardData): Promise<Blob | null> {
  const W = 1080, H = 1350, cv = document.createElement("canvas");
  cv.width = W; cv.height = H;
  const g = cv.getContext("2d");
  if (!g) return null;
  const bg = g.createLinearGradient(0, 0, W, H);
  bg.addColorStop(0, "#0b6b4f"); bg.addColorStop(0.55, "#0f3d5e"); bg.addColorStop(1, "#2a1a5e");
  g.fillStyle = bg; g.fillRect(0, 0, W, H);
  for (let i = 0; i < 5; i++) { const r = g.createRadialGradient(200 + i * 190, 150 + (i % 2) * 900, 10, 200 + i * 190, 150 + (i % 2) * 900, 380); r.addColorStop(0, "rgba(255,255,255,.16)"); r.addColorStop(1, "rgba(255,255,255,0)"); g.fillStyle = r; g.fillRect(0, 0, W, H); }
  // the glass panel
  const rr = (x: number, y: number, w: number, h: number, r: number) => { g.beginPath(); g.moveTo(x + r, y); g.arcTo(x + w, y, x + w, y + h, r); g.arcTo(x + w, y + h, x, y + h, r); g.arcTo(x, y + h, x, y, r); g.arcTo(x, y, x + w, y, r); g.closePath(); };
  rr(70, 110, W - 140, H - 220, 56); g.fillStyle = "rgba(255,255,255,.12)"; g.fill(); g.strokeStyle = "rgba(255,255,255,.4)"; g.lineWidth = 3; g.stroke();
  g.textAlign = "center"; g.fillStyle = "#fff";
  g.font = "200px system-ui, 'Apple Color Emoji', 'Noto Color Emoji', sans-serif"; g.fillText(c.avatar, W / 2, 360);
  g.font = "700 76px system-ui, sans-serif"; g.fillText(c.name.slice(0, 22), W / 2, 500);
  g.font = "500 46px system-ui, sans-serif"; g.fillStyle = "rgba(255,255,255,.85)"; g.fillText(`${c.lang === "sw" ? "Ngazi" : "Level"} ${c.level} · ${c.title}`.slice(0, 40), W / 2, 570);
  const stats: [string, string][] = [[c.xp.toLocaleString(), "XP"], [String(c.streak), c.lang === "sw" ? "Siku mfululizo 🔥" : "Day streak 🔥"], [String(c.badges.length), c.lang === "sw" ? "Beji" : "Badges"]];
  stats.forEach(([v, l], i) => { const x = 220 + i * 320; g.fillStyle = "#fff"; g.font = "800 90px system-ui, sans-serif"; g.fillText(v, x, 760); g.fillStyle = "rgba(255,255,255,.8)"; g.font = "500 36px system-ui, 'Apple Color Emoji', sans-serif"; g.fillText(l, x, 815); });
  g.font = "90px 'Apple Color Emoji', 'Noto Color Emoji', system-ui, sans-serif";
  c.badges.slice(0, 6).forEach((b, i, a) => g.fillText(b, W / 2 + (i - (a.length - 1) / 2) * 130, 1010));
  g.fillStyle = "rgba(255,255,255,.85)"; g.font = "600 44px system-ui, sans-serif"; g.fillText(c.app, W / 2, 1190);
  return await new Promise((res) => cv.toBlob((b) => res(b), "image/png"));
}

/** Share through the phone's share sheet when it can carry a picture; otherwise save the picture. */
export async function shareCard(blob: Blob, name: string) {
  const file = new File([blob], "my-progress.png", { type: "image/png" });
  const nav = navigator as any;
  if (nav.canShare?.({ files: [file] })) { try { await nav.share({ files: [file], title: name }); return "shared"; } catch { return "cancelled"; } }
  const a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = "my-progress.png"; a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 4000);
  return "saved";
}
