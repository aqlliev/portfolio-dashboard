// Python Panthers final deck, 13 slides + 3 backup, hand-drawn doodle style.
const fs = require("fs");
const path = require("path");
const pptxgen = require("pptxgenjs");
const sharp = require("sharp");

process.chdir(__dirname); // images and data live next to this script
const D = JSON.parse(fs.readFileSync("slide_data.json", "utf8"));
const K = D.kpi;
const INK = "1A1A1A", OR = "F47B20", BG = "F4F2EE", MUTED = "6E6A66", GREY = "A9A5A0";
const HF = "Arial Rounded MT Bold", BF = "Calibri";
const usd = (x) => `$${Math.round(x).toLocaleString("en-US")}`;

// ---------- hand-drawn helpers (SVG -> PNG) ----------
let seed = 7;
const rnd = () => { seed = (seed * 9301 + 49297) % 233280; return seed / 233280; };
const j = (a) => (rnd() - 0.5) * a;
const PX = 120; // px per inch

function wobblyRectPath(w, h, r, amp) {
  const p = [];
  const m = 6;
  p.push(`M ${m + r + j(amp)} ${m + j(amp)}`);
  p.push(`Q ${w / 2 + j(amp)} ${m + j(amp * 1.5)} ${w - m - r + j(amp)} ${m + j(amp)}`);
  p.push(`Q ${w - m + j(amp)} ${m + j(amp)} ${w - m + j(amp)} ${m + r + j(amp)}`);
  p.push(`Q ${w - m + j(amp * 1.5)} ${h / 2} ${w - m + j(amp)} ${h - m - r + j(amp)}`);
  p.push(`Q ${w - m + j(amp)} ${h - m + j(amp)} ${w - m - r + j(amp)} ${h - m + j(amp)}`);
  p.push(`Q ${w / 2 + j(amp)} ${h - m + j(amp * 1.5)} ${m + r + j(amp)} ${h - m + j(amp)}`);
  p.push(`Q ${m + j(amp)} ${h - m + j(amp)} ${m + j(amp)} ${h - m - r + j(amp)}`);
  p.push(`Q ${m + j(amp * 1.5)} ${h / 2} ${m + j(amp)} ${m + r + j(amp)}`);
  p.push(`Q ${m + j(amp)} ${m + j(amp)} ${m + r + 4 + j(amp)} ${m + j(amp)}`);
  return p.join(" ");
}
async function sketchBox(wIn, hIn, { fill = "none", stroke = INK, sw = 3.2, r = 14 } = {}) {
  const w = Math.round(wIn * PX), h = Math.round(hIn * PX);
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${h}">
    <path d="${wobblyRectPath(w, h, r, 3)}" fill="${fill === "none" ? "none" : "#" + fill}" stroke="#${stroke}" stroke-width="${sw}" stroke-linecap="round" stroke-linejoin="round"/>
    <path d="${wobblyRectPath(w, h, r, 4)}" fill="none" stroke="#${stroke}" stroke-width="${sw * 0.45}" stroke-linecap="round" opacity="0.7"/>
  </svg>`;
  return "image/png;base64," + (await sharp(Buffer.from(svg)).png().toBuffer()).toString("base64");
}
async function sketchCircle(dIn, { fill = "none", stroke = INK, sw = 3.4 } = {}) {
  const d = Math.round(dIn * PX), c = d / 2, R = c - 8;
  const pts = (amp, start) => {
    let s = "";
    for (let i = 0; i <= 40; i++) {
      const a = start + (i / 40) * Math.PI * 2.08;
      const rr = R + j(amp);
      s += `${i ? "L" : "M"} ${c + rr * Math.cos(a)} ${c + rr * Math.sin(a)} `;
    }
    return s;
  };
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="${d}" height="${d}">
    ${fill !== "none" ? `<circle cx="${c}" cy="${c}" r="${R}" fill="#${fill}"/>` : ""}
    <path d="${pts(2.5, -1.2)}" fill="none" stroke="#${stroke}" stroke-width="${sw}" stroke-linecap="round" stroke-linejoin="round"/>
    <path d="${pts(3.5, -0.4)}" fill="none" stroke="#${stroke}" stroke-width="${sw * 0.4}" opacity="0.6"/>
  </svg>`;
  return "image/png;base64," + (await sharp(Buffer.from(svg)).png().toBuffer()).toString("base64");
}
async function squiggle(wIn) {
  const w = Math.round(wIn * PX), h = 30;
  let d = `M 4 ${h / 2}`;
  const n = Math.max(4, Math.round(wIn * 3.2));
  for (let i = 0; i < n; i++) {
    const x0 = 4 + (i / n) * (w - 8), x1 = 4 + ((i + 1) / n) * (w - 8);
    d += ` Q ${(x0 + x1) / 2} ${i % 2 ? h - 4 : 4} ${x1} ${h / 2}`;
  }
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${h}"><path d="${d}" fill="none" stroke="#${OR}" stroke-width="5" stroke-linecap="round"/></svg>`;
  return "image/png;base64," + (await sharp(Buffer.from(svg)).png().toBuffer()).toString("base64");
}
async function handLine(wIn, hIn, { stroke = INK, sw = 3, dash = false, arrow = false } = {}) {
  const w = Math.max(12, Math.round(wIn * PX)), h = Math.max(12, Math.round(hIn * PX));
  const horiz = wIn >= hIn;
  const x1 = 6, y1 = horiz ? h / 2 : 6, x2 = horiz ? w - 6 : w / 2, y2 = horiz ? h / 2 : h - 6;
  const xs = horiz ? x1 : w / 2;
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${h}">
    <path d="M ${xs} ${y1} Q ${(xs + x2) / 2 + j(3)} ${(y1 + y2) / 2 + j(3)} ${x2} ${y2}" fill="none" stroke="#${stroke}" stroke-width="${sw}" stroke-linecap="round" ${dash ? 'stroke-dasharray="10 9"' : ""}/>
    ${arrow ? `<path d="M ${x2 - 14} ${y2 - 9} L ${x2} ${y2} L ${x2 - 14} ${y2 + 9}" fill="none" stroke="#${stroke}" stroke-width="${sw}" stroke-linecap="round" stroke-linejoin="round"/>` : ""}
  </svg>`;
  return "image/png;base64," + (await sharp(Buffer.from(svg)).png().toBuffer()).toString("base64");
}
async function arrowIcon() {
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="80" height="40"><path d="M 6 21 Q 36 17 70 20" fill="none" stroke="#${OR}" stroke-width="5" stroke-linecap="round"/><path d="M 56 9 L 72 20 L 56 31" fill="none" stroke="#${OR}" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/></svg>`;
  return "image/png;base64," + (await sharp(Buffer.from(svg)).png().toBuffer()).toString("base64");
}
async function dotIcon() {
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="40" height="40"><path d="M 20 6 C 34 6 36 20 28 26 C 22 31 10 30 8 22 C 6 14 14 12 22 16" fill="none" stroke="#${OR}" stroke-width="5" stroke-linecap="round"/></svg>`;
  return "image/png;base64," + (await sharp(Buffer.from(svg)).png().toBuffer()).toString("base64");
}
const imgSize = (f) => { const b = fs.readFileSync(f); return { w: b.readUInt32BE(16), h: b.readUInt32BE(20) }; };

(async () => {
  const pres = new pptxgen();
  pres.layout = "LAYOUT_WIDE"; // 13.333 x 7.5
  pres.title = "Python Panthers: Korea vs US Tech";
  pres.author = "Team 6 Python Panthers";
  const ARROW = await arrowIcon(), DOT = await dotIcon();
  let page = 0;

  function newSlide(notes) {
    const s = pres.addSlide();
    s.background = { color: BG };
    page++;
    if (page > 1) s.addText(String(page <= 14 ? page : "B" + (page - 14)), { x: 12.45, y: 6.95, w: 0.6, h: 0.35, fontFace: HF, fontSize: 11, color: MUTED, align: "right" });
    if (notes) s.addNotes(notes);
    return s;
  }
  async function titleBox(s, text, w = 6.4) {
    const x = (13.333 - w) / 2;
    s.addImage({ data: await sketchBox(w, 0.66, { r: 10, sw: 3 }), x, y: 0.4, w, h: 0.66 });
    s.addText(text, { x, y: 0.4, w, h: 0.66, fontFace: HF, fontSize: 22, color: INK, align: "center", valign: "middle", margin: 0 });
  }
  async function circleStat(s, x, y, d, value, { fill = "none", size = 28, color = INK } = {}) {
    s.addImage({ data: await sketchCircle(d, { fill }), x, y, w: d, h: d });
    s.addText(value, { x, y, w: d, h: d, fontFace: HF, fontSize: size, color, align: "center", valign: "middle", margin: 0 });
  }
  const fig = (s, f, x, y, h) => { const { w: iw, h: ih } = imgSize(f); s.addImage({ path: f, x, y, w: h * iw / ih, h }); return h * iw / ih; };
  const txt = (s, t, o) => s.addText(t, Object.assign({ fontFace: BF, fontSize: 16, color: INK, margin: 0, valign: "top" }, o));

  // ---------- 1 Title ----------
  {
    const s = newSlide("QODIRIY (0:20)\nGood afternoon. We're Team 6, the Python Panthers: Diyorbek, Saidakhror, and I'm Qodiriy. Our topic: Korean versus US tech stocks over the last five years.");
    fig(s, "fig_coin.png", 1.0, 1.2, 4.6);
    txt(s, "Korea vs US Tech:", { x: 5.0, y: 1.35, w: 7.9, h: 0.95, fontFace: HF, fontSize: 46 });
    s.addImage({ data: await squiggle(4.15), x: 5.05, y: 2.22, w: 4.15, h: 0.25 });
    txt(s, "What $1,000 Became", { x: 5.0, y: 2.45, w: 7.9, h: 0.95, fontFace: HF, fontSize: 46 });
    txt(s, "Real prices, Nov 2021 to Nov 2026", { x: 5.0, y: 3.6, w: 7.9, h: 0.45, fontSize: 19, color: MUTED });
    s.addImage({ data: DOT, x: 5.0, y: 4.45, w: 0.28, h: 0.28 });
    txt(s, "December 10, 2026", { x: 5.38, y: 4.42, w: 2.6, h: 0.36, fontFace: HF, fontSize: 16 });
    s.addImage({ data: DOT, x: 8.1, y: 4.45, w: 0.28, h: 0.28 });
    txt(s, "Team 6 · Python Panthers", { x: 8.48, y: 4.42, w: 4.2, h: 0.36, fontFace: HF, fontSize: 16 });
    txt(s, "Qodiriy Aqlliev · Diyorbek Davlatov · Saidakhror Saidkamolov", { x: 5.0, y: 5.15, w: 7.9, h: 0.36, fontSize: 15, color: MUTED });
    txt(s, "Programming for Data Analysis · Instructor Otabek Juraev", { x: 5.0, y: 5.55, w: 7.9, h: 0.36, fontSize: 15, color: MUTED });
  }


  // ---------- 2 Our Team ----------
  {
    const s = newSlide("QODIRIY (0:10)\nThis is our team: I'm Qodiriy, the team leader, with Diyorbek and Saidakhror.");
    await titleBox(s, "Our Team", 4.2);
    const team = [
      { n: "Qodiriy Aqlliev", id: "25200695", ph: "ph_qodiriy.jpg", lead: true },
      { n: "Diyorbek Davlatov", id: "26200769", ph: "ph_diyorbek.jpg" },
      { n: "Saidakhror Saidkamolov", id: "26200274", ph: "ph_saidakhror.jpg" },
    ];
    const cw = 3.7, ch = 4.95, gap = 0.42, x0 = (13.333 - 3 * cw - 2 * gap) / 2, y0 = 1.45;
    for (let i = 0; i < 3; i++) {
      const m = team[i], x = x0 + i * (cw + gap), pd = 2.3, px = x + (cw - pd) / 2;
      s.addImage({ data: await sketchBox(cw, ch, { r: 16 }), x, y: y0, w: cw, h: ch });
      s.addImage({ path: m.ph, x: px, y: y0 + 0.3, w: pd, h: pd });
      s.addImage({ data: await sketchBox(pd + 0.1, pd + 0.1, { r: 6, sw: 3 }), x: px - 0.05, y: y0 + 0.25, w: pd + 0.1, h: pd + 0.1 });
      const tw = 2.2, tx = x + (cw - tw) / 2, ty = y0 + 2.85;
      s.addImage({ data: await sketchBox(tw, 0.4, { r: 8, sw: 2.6, fill: m.lead ? OR : "none" }), x: tx, y: ty, w: tw, h: 0.4 });
      s.addText(m.lead ? "TEAM LEADER" : "TEAM MEMBER", { x: tx, y: ty, w: tw, h: 0.4, fontFace: HF, fontSize: 12, color: m.lead ? "FFFFFF" : INK, charSpacing: 2, align: "center", valign: "middle", margin: 0 });
      txt(s, m.n, { x: x + 0.2, y: y0 + 3.4, w: cw - 0.4, h: 0.45, fontFace: HF, fontSize: 17, align: "center", valign: "middle", fit: "shrink" });
      s.addShape(pres.shapes.LINE, { x: x + 0.45, y: y0 + 3.98, w: cw - 0.9, h: 0, line: { color: GREY, width: 1.25 } });
      txt(s, "Student ID", { x: x + 0.2, y: y0 + 4.08, w: cw - 0.4, h: 0.3, fontSize: 12, color: MUTED, align: "center" });
      txt(s, m.id, { x: x + 0.2, y: y0 + 4.38, w: cw - 0.4, h: 0.42, fontFace: HF, fontSize: 20, color: m.lead ? OR : INK, align: "center" });
    }
  }

  // ---------- 2 Question ----------
  {
    const s = newSlide("QODIRIY (0:40)\nWe act as junior analysts at an investment firm. A client asks: if I had put $1,000 into Korean and US stocks in November 2021, what would I have today, and how risky was the ride?\nShort answer first: a mix of nine Korean and US stocks turned $1,000 into $3,229, about twice the S&P 500. The price was a 34% fall at the worst point. Diyorbek will start with our data.");
    await titleBox(s, "Our Question");
    s.addImage({ data: await sketchBox(7.2, 4.5), x: 0.8, y: 1.6, w: 7.2, h: 4.5 });
    txt(s, "A CLIENT ASKS", { x: 1.25, y: 1.95, w: 6.2, h: 0.35, fontFace: HF, fontSize: 13, color: OR, charSpacing: 2 });
    txt(s, "“If I had put $1,000 into Korean and US stocks in Nov 2021, what would I have today, and how bumpy was the ride?”", { x: 1.25, y: 2.4, w: 6.0, h: 2.4, fontFace: HF, fontSize: 25, lineSpacingMultiple: 1.1 });
    txt(s, "We answer as junior analysts, with real prices and a dashboard the client can try.", { x: 1.25, y: 5.0, w: 5.9, h: 0.75, fontSize: 15, color: MUTED });
    fig(s, "fig_think.png", 7.35, 3.55, 2.9);
    await circleStat(s, 9.1, 1.6, 3.1, "$3,229", { fill: OR, size: 40 });
    txt(s, "Our answer, in one number", { x: 8.75, y: 4.85, w: 3.8, h: 0.4, fontFace: HF, fontSize: 17, align: "center" });
    txt(s, "About 2× the S&P 500 ($1,563)", { x: 8.75, y: 5.3, w: 3.8, h: 0.4, fontSize: 16, color: MUTED, align: "center" });
  }

  // ---------- 3 Data ----------
  {
    const s = newSlide(`DIYORBEK (1:00)\nWe used nine stocks: Samsung Electronics, SK Hynix, Naver and KB Financial from Korea; Apple, Nvidia, Microsoft, JPMorgan and Exxon Mobil from the US. Daily prices from Yahoo Finance, ${D.period.start} to ${D.period.end}, ${D.period.days.toLocaleString()} trading days, compared with the S&P 500 and KOSPI.\nCleaning took eight logged steps. Korea and the US have different holidays, so we forward-filled gaps of up to five days: a closed market keeps its last price. We flagged three daily moves above 25%; the whole Korean market moved those days, so they are real and we kept them. Korean prices are converted to dollars with each day's exchange rate.`);
    await titleBox(s, "Our Data");
    const cs = [["9", "stocks, 2 countries"], [D.period.days.toLocaleString(), "trading days"], ["8", "cleaning steps, logged"]];
    for (let i = 0; i < 3; i++) {
      const x = 0.85 + i * 2.2;
      await circleStat(s, x, 1.55, 1.85, cs[i][0], { fill: i === 2 ? OR : "none", size: i === 1 ? 26 : 34 });
      txt(s, cs[i][1], { x: x - 0.2, y: 3.45, w: 2.25, h: 0.35, fontSize: 14, align: "center", color: MUTED });
    }
    s.addImage({ data: await sketchBox(3.05, 2.05), x: 0.8, y: 4.2, w: 3.05, h: 2.05 });
    txt(s, [{ text: "Korea\n", options: { fontFace: HF, fontSize: 16, color: OR } }, { text: "Samsung Electronics\nSK Hynix\nNaver\nKB Financial", options: { fontSize: 14 } }], { x: 1.1, y: 4.4, w: 2.6, h: 1.75 });
    s.addImage({ data: await sketchBox(3.05, 2.05), x: 4.05, y: 4.2, w: 3.05, h: 2.05 });
    txt(s, [{ text: "USA\n", options: { fontFace: HF, fontSize: 16, color: OR } }, { text: "Apple · Nvidia\nMicrosoft\nJPMorgan Chase\nExxon Mobil", options: { fontSize: 14 } }], { x: 4.35, y: 4.4, w: 2.6, h: 1.75 });
    const rows = [
      "Daily prices from Yahoo Finance, Nov 29, 2021 to Nov 25, 2026",
      "Benchmarks: S&P 500 (USA) and KOSPI (Korea)",
      `Korean prices in US$ with the daily rate (₩${D.period.fx_start.toLocaleString()} → ₩${D.period.fx_end.toLocaleString()})`,
      "Holiday gaps filled with the last price, up to 5 days",
      "3 moves above 25% checked against KOSPI and kept",
    ];
    for (let i = 0; i < rows.length; i++) {
      const y = 1.6 + i * 0.93;
      s.addImage({ data: ARROW, x: 7.75, y: y + 0.1, w: 0.5, h: 0.25 });
      txt(s, rows[i], { x: 8.45, y, w: 4.3, h: 0.7, fontSize: 16, valign: "middle" });
      if (i < rows.length - 1) s.addImage({ data: await handLine(5.0, 0.1, { sw: 2.4 }), x: 7.75, y: y + 0.78, w: 5.0, h: 0.1 });
    }
  }

  // ---------- 4 Single stocks ----------
  {
    const st = [...D.stocks].sort((a, b) => b.k1000 - a.k1000);
    const s = newSlide(`DIYORBEK (0:50)\nEach bar is what $1,000 grew to. Two chip makers did most of the work: SK Hynix turned $1,000 into ${usd(st[0].k1000)} and Nvidia into ${usd(st[1].k1000)}, because both make chips AI needs. At the other end, Naver shrank $1,000 to ${usd(st[8].k1000)}. The dashed line is the S&P 500 at $1,563: seven of nine stocks beat it. `);
    await titleBox(s, "Two Chip Makers Did the Work", 7.2);
    const x0 = 3.0, W = 7.7, max = st[0].k1000, y0 = 1.55, step = 0.55, bh = 0.36;
    for (let i = 0; i < st.length; i++) {
      const v = st[i], y = y0 + i * step, w = Math.max(0.12, (v.k1000 / max) * W);
      txt(s, `${v.name} (${v.market})`, { x: 0.4, y, w: 2.45, h: bh, fontSize: 14, align: "right", valign: "middle" });
      const fill = i < 2 ? OR : "FFFFFF";
      s.addImage({ data: await sketchBox(w + 0.06, bh + 0.08, { fill, r: 5, sw: 2.6 }), x: x0 - 0.03, y: y - 0.04, w: w + 0.06, h: bh + 0.08 });
      txt(s, usd(v.k1000), { x: x0 + w + 0.12, y, w: 1.3, h: bh, fontFace: HF, fontSize: 15, valign: "middle", color: i < 2 ? OR : INK });
    }
    const xs = x0 + (K.spx.k1000 / max) * W;
    s.addImage({ data: await handLine(0.12, 5.15, { dash: true, sw: 2.6, stroke: MUTED }), x: xs - 0.06, y: 1.4, w: 0.12, h: 5.15 });
    txt(s, "S&P 500: $1,563", { x: xs + 0.08, y: 6.5, w: 2.2, h: 0.35, fontSize: 13, color: MUTED });
    s.addImage({ data: await sketchBox(2.7, 1.25), x: 10.2, y: 5.35, w: 2.7, h: 1.25 });
    txt(s, [{ text: "7 of 9", options: { fontFace: HF, fontSize: 20, color: OR } }, { text: "\nbeat the S&P 500", options: { fontSize: 14 } }], { x: 10.35, y: 5.5, w: 2.4, h: 1.0, align: "center" });
  }

  // ---------- 5 US vs Korea tech ----------
  {
    const s = newSlide(`DIYORBEK (0:50)\nOur main comparison. $1,000 split across Apple, Nvidia and Microsoft became ${usd(D.tech.us)}. Split across Samsung, SK Hynix and Naver, it became ${usd(D.tech.kr)}. US tech won, and both beat the S&P 500's $1,563.`);
    await titleBox(s, "US Tech Beat Korean Tech", 6.6);
    txt(s, "$1,000 split equally across three tech stocks", { x: 2.0, y: 1.3, w: 9.3, h: 0.4, fontSize: 16, color: MUTED, align: "center" });
    const cs = [
      { d: 1.75, x: 1.3, v: usd(K.spx.k1000), l: "S&P 500 index", sub: "the market", fill: "none", size: 24 },
      { d: 2.4, x: 4.3, v: usd(D.tech.kr), l: "Korean tech", sub: "Samsung · SK Hynix · Naver", fill: "none", size: 30 },
      { d: 3.15, x: 8.0, v: usd(D.tech.us), l: "US tech", sub: "Apple · Nvidia · Microsoft", fill: OR, size: 40 },
    ];
    const base = 5.25;
    for (const c of cs) {
      await circleStat(s, c.x, base - c.d, c.d, c.v, { fill: c.fill, size: c.size });
      txt(s, c.l, { x: c.x + c.d / 2 - 1.7, y: base + 0.15, w: 3.4, h: 0.4, fontFace: HF, fontSize: 17, align: "center" });
      txt(s, c.sub, { x: c.x + c.d / 2 - 1.7, y: base + 0.55, w: 3.4, h: 0.4, fontSize: 14, color: MUTED, align: "center" });
    }
    s.addImage({ data: await handLine(0.8, 0.35, { arrow: true, stroke: OR }), x: 3.2, y: 3.95, w: 0.8, h: 0.35 });
    s.addImage({ data: await handLine(0.9, 0.35, { arrow: true, stroke: OR }), x: 6.85, y: 3.6, w: 0.9, h: 0.35 });
  }

  // ---------- 6 Portfolio ----------
  {
    const s = newSlide(`DIYORBEK (1:00)\nThen we split $1,000 equally across all nine, about $111 each, kept equal every day, no fees. It ended at ${usd(K.eq.k1000)}, versus ${usd(K.spx.k1000)} for the S&P 500 and ${usd(K.kospi.k1000)} for KOSPI. That's ${(K.eq.cagr * 100).toFixed(1)}% a year against ${(K.spx.cagr * 100).toFixed(1)}%, with a Sharpe ratio of ${K.eq.sharpe} against ${K.spx.sharpe}. Sharpe is return per unit of risk, with a 3% safe rate. So the extra return was not just extra risk. Saidakhror will show what the risk looked like.`);
    await titleBox(s, "All 9 Together Turned $1,000 Into $3,229", 8.0);
    const labels = D.money_labels;
    const names = ["Equal-weight portfolio", "S&P 500", "KOSPI"];
    const disp = ["Our 9-stock mix", "S&P 500", "KOSPI"];
    s.addImage({ data: await sketchBox(8.3, 5.2), x: 0.6, y: 1.45, w: 8.3, h: 5.2 });
    s.addChart(pres.charts.LINE, names.map((n, i) => ({ name: disp[i], labels, values: D.money[n] })), {
      x: 0.8, y: 1.6, w: 7.9, h: 4.9, chartColors: [OR, INK, GREY], lineSize: 3, lineDataSymbol: "none",
      catAxisLabelFontFace: BF, catAxisLabelFontSize: 11, catAxisLabelColor: MUTED, catAxisLineShow: true, catAxisLineColor: INK,
      valAxisLabelFontFace: BF, valAxisLabelFontSize: 11, valAxisLabelColor: MUTED, valAxisLabelFormatCode: "$#,##0", valAxisLineShow: false,
      valGridLine: { color: "DDD9D4", size: 0.75 }, catGridLine: { style: "none" }, catAxisLabelFrequency: 12,
      showLegend: true, legendPos: "t", legendFontFace: HF, legendFontSize: 13, legendColor: INK, plotArea: { fill: { color: BG } },
    });
    await circleStat(s, 9.45, 1.5, 1.75, `${(K.eq.cagr * 100).toFixed(1)}%`, { fill: OR, size: 26 });
    txt(s, [{ text: "growth a year\n", options: { fontFace: HF, fontSize: 15 } }, { text: `S&P 500: ${(K.spx.cagr * 100).toFixed(1)}%`, options: { fontSize: 14, color: MUTED } }], { x: 11.3, y: 1.95, w: 1.9, h: 0.9 });
    await circleStat(s, 9.45, 3.55, 1.75, String(K.eq.sharpe), { size: 30 });
    txt(s, [{ text: "Sharpe ratio\n", options: { fontFace: HF, fontSize: 15 } }, { text: `S&P 500: ${K.spx.sharpe}`, options: { fontSize: 14, color: MUTED } }], { x: 11.3, y: 4.0, w: 1.9, h: 0.9 });
    txt(s, "About $111 in each stock, kept equal daily, no fees", { x: 9.4, y: 5.65, w: 3.6, h: 0.7, fontSize: 13, color: MUTED });
  }

  // ---------- 7 Risk ----------
  {
    const s = newSlide(`SAIDAKHROR (1:05)\nThe price of that growth. Two risk numbers.\nWorst fall, or maximum drawdown: the biggest drop from a high point to the next low. We wrote this function ourselves: track the running peak, measure the distance below it each day, take the minimum. Our portfolio fell ${Math.abs(K.eq.mdd * 100).toFixed(1)}% from ${D.port_dd.peak} to ${D.port_dd.trough}, and was back at its peak by ${D.port_dd.recovery}.\nVolatility is the typical yearly swing. SK Hynix swung about ±59%. Our portfolio swung ±${(K.eq.vol * 100).toFixed(1)}%, close to the S&P 500's ±${(K.spx.vol * 100).toFixed(1)}% and calmer than almost every single stock inside it.`);
    await titleBox(s, "The Price: A Bumpy Ride", 6.4);
    fig(s, "fig_worried.png", 0.8, 1.75, 4.2);
    await circleStat(s, 5.7, 1.55, 2.6, `−${Math.abs(K.eq.mdd * 100).toFixed(1)}%`, { fill: OR, size: 36 });
    txt(s, [{ text: "Worst fall\n", options: { fontFace: HF, fontSize: 18 } }, { text: `${D.port_dd.peak} → ${D.port_dd.trough}\nBack to its peak by ${D.port_dd.recovery}`, options: { fontSize: 15, color: MUTED } }], { x: 5.35, y: 4.3, w: 3.3, h: 1.2, align: "center" });
    await circleStat(s, 9.4, 1.55, 2.6, `±${(K.eq.vol * 100).toFixed(1)}%`, { size: 36 });
    txt(s, [{ text: "Typical yearly swing\n", options: { fontFace: HF, fontSize: 18 } }, { text: `S&P 500 ±${(K.spx.vol * 100).toFixed(1)}%\nSK Hynix alone ±59%`, options: { fontSize: 15, color: MUTED } }], { x: 9.05, y: 4.3, w: 3.3, h: 1.2, align: "center" });
    txt(s, "The mix was calmer than almost every stock inside it.", { x: 5.35, y: 5.95, w: 7.0, h: 0.45, fontFace: HF, fontSize: 17, align: "center" });
  }

  // ---------- 8 Correlation ----------
  {
    const s = newSlide(`SAIDAKHROR (0:50)\nWhy was the mix calmer? Correlation: do two stocks move together? Korean stocks move together at ${D.corr.kr} on average, US stocks at ${D.corr.us}. A Korean and a US stock: only ${D.corr.kr_us}. Different economies, and time zones: Seoul closes before New York opens. So a bad day in New York is usually not a bad day in Seoul.`);
    await titleBox(s, "Korea and US Rarely Fall Together", 7.6);
    const x0 = 1.3, W = 10.6, yl = 3.05;
    s.addImage({ data: await handLine(W, 0.16, { sw: 3.4 }), x: x0, y: yl - 0.08, w: W, h: 0.16 });
    for (const [v, l] of [[0, "0  no link"], [0.5, "0.5"], [1, "1  always together"]]) {
      const x = x0 + v * W;
      s.addShape(pres.shapes.LINE, { x, y: yl - 0.15, w: 0, h: 0.3, line: { color: INK, width: 2.5 } });
      txt(s, l, { x: v === 1 ? x - 2.2 : v === 0 ? x - 0.05 : x - 0.5, y: yl + 0.25, w: v === 0.5 ? 1.0 : 2.3, h: 0.35, fontSize: 13, color: MUTED, align: v === 1 ? "right" : v === 0 ? "left" : "center" });
    }
    const marks = [
      { v: D.corr.kr_us, l: `Korea ↔ US: ${D.corr.kr_us.toFixed(2)}`, d: 0.62, fill: OR, ly: 2.0 },
      { v: D.corr.us, l: `Within US: ${D.corr.us.toFixed(2)}`, d: 0.42, fill: "FFFFFF", ly: 1.45 },
      { v: D.corr.kr, l: `Within Korea: ${D.corr.kr.toFixed(2)}`, d: 0.42, fill: "FFFFFF", ly: 2.0 },
    ];
    for (const m of marks) {
      const cx = x0 + m.v * W;
      s.addImage({ data: await sketchCircle(m.d, { fill: m.fill }), x: cx - m.d / 2, y: yl - m.d / 2, w: m.d, h: m.d });
      txt(s, m.l, { x: m.v < 0.1 ? cx - 0.3 : cx - 1.2, y: m.ly, w: 2.4, h: 0.4, fontFace: HF, fontSize: 16, color: m.fill === OR ? OR : INK, align: m.v < 0.1 ? "left" : "center" });
      s.addShape(pres.shapes.LINE, { x: cx, y: m.ly + 0.42, w: 0, h: yl - m.d / 2 - m.ly - 0.5, line: { color: MUTED, width: 1.25, dashType: "dash" } });
    }
    const boxes = [["Why?", "Different economies and investors. And time zones: Seoul closes before New York opens."], ["So what?", "A bad day in New York is usually not a bad day in Seoul. That calms the mix."]];
    for (let i = 0; i < 2; i++) {
      const x = 0.9 + i * 5.1;
      s.addImage({ data: await sketchBox(4.8, 2.1), x, y: 4.15, w: 4.8, h: 2.1 });
      txt(s, [{ text: boxes[i][0] + "\n", options: { fontFace: HF, fontSize: 18, color: OR } }, { text: boxes[i][1], options: { fontSize: 16 } }], { x: x + 0.3, y: 4.35, w: 4.2, h: 1.75 });
    }
    fig(s, "fig_think.png", 11.25, 3.7, 3.0);
  }

  // ---------- 9 Beta ----------
  {
    const pick = ["Nvidia", "SK Hynix", "Samsung Electronics", "JPMorgan Chase", "Exxon Mobil"].map((n) => D.stocks.find((x) => x.name === n));
    const s = newSlide(`SAIDAKHROR (1:00)\nOur model is beta. We ran a linear regression with scikit-learn of each stock's daily returns on its market's daily returns; beta is the slope. Nvidia's beta is 2.23: when the S&P 500 rose 1%, Nvidia tended to rise about 2.2%, and it falls the same way. Exxon is 0.34, much calmer. Korean stocks are measured against KOSPI, because the two markets are never open at the same time. We also fitted beta on the first 80% of days and tested on the last 20%: it held up well for only ${D.beta_stable} of nine stocks, so use one beta number with care. Qodiriy will show this live.`);
    await titleBox(s, "Nvidia Moves 2.2× as Much as Its Market", 8.2);
    const base = 6.1, sc = 1.75, bw = 1.05, gap = 0.4, x0 = 1.0;
    for (let i = 0; i < pick.length; i++) {
      const p = pick[i], h = p.beta * sc, x = x0 + i * (bw + gap);
      s.addImage({ data: await sketchBox(bw, h, { fill: i === 0 ? OR : "FFFFFF", r: 5, sw: 2.6 }), x, y: base - h, w: bw, h });
      const inside = h > 0.8;
      txt(s, p.beta.toFixed(2), { x: x - 0.2, y: inside ? base - h + 0.12 : base - h - 0.45, w: bw + 0.4, h: 0.4, fontFace: HF, fontSize: 18, align: "center", color: inside ? INK : INK });
      txt(s, p.name.replace(" Electronics", "").replace(" Chase", "") + `\n(${p.market === "KR" ? "vs KOSPI" : "vs S&P"})`, { x: x - 0.25, y: base + 0.08, w: bw + 0.5, h: 0.6, fontSize: 12, align: "center" });
    }
    const yl = base - sc;
    s.addImage({ data: await handLine(7.4, 0.12, { dash: true, sw: 2.6, stroke: MUTED }), x: 0.7, y: yl - 0.06, w: 7.4, h: 0.12 });
    txt(s, "1 = moves like the market", { x: 5.6, y: yl - 0.42, w: 2.5, h: 0.35, fontSize: 12, color: MUTED, align: "right" });
    s.addImage({ data: await sketchBox(4.3, 4.6), x: 8.65, y: 1.5, w: 4.3, h: 4.6 });
    txt(s, [
      { text: "How to read it\n", options: { fontFace: HF, fontSize: 17, color: OR } },
      { text: "When the S&P 500 rose 1%, Nvidia tended to rise about 2.2%, and fell the same way.\n\n", options: { fontSize: 15 } },
      { text: "Our model\n", options: { fontFace: HF, fontSize: 17, color: OR } },
      { text: "Linear regression of daily returns (scikit-learn). Beta is the slope. Korean stocks are measured against KOSPI.", options: { fontSize: 15 } },
    ], { x: 8.95, y: 1.75, w: 3.75, h: 4.2 });
  }

  // ---------- 10 Demo ----------
  {
    const s = newSlide(`QODIRIY (2:15)\nThis is our dashboard, live on Streamlit Cloud, built on the same analysis.py engine as the notebook, with unit tests. Open it in a browser tab 10 minutes before class, since the free hosting sleeps. If Wi-Fi fails, talk over this screenshot.\nDemo path:\n1. 'The answer' page: the client's question and our answer up top, $1,000 becomes $3,229, same as our report.\n2. Side menu, 'Korea only': the cards update and the swing goes up.\n3. 'Split the money', 'Calm': more money in calmer stocks, swing and worst fall drop.\n4. 'How market-sensitive?' tab: the regression line we just explained.\n5. Display, switch $ to won: a Korean investor sees different numbers because of the exchange rate.\nSo the client can test any mix themselves. Saidakhror, what would we tell them?`);
    await titleBox(s, "Live Demo: Try Any Mix", 6.2);
    const { w: iw, h: ih } = imgSize("dashboard_demo.png");
    const W = 7.4, H = W * ih / iw;
    s.addImage({ data: await sketchBox(W + 0.3, H + 0.3, { r: 8 }), x: 0.6, y: 1.5, w: W + 0.3, h: H + 0.3 });
    s.addImage({ path: "dashboard_demo.png", x: 0.75, y: 1.65, w: W, h: H });
    txt(s, "panthers-portfolio-dashboard.streamlit.app", { x: 0.6, y: 1.5 + H + 0.45, w: W + 0.3, h: 0.4, fontFace: HF, fontSize: 15, color: OR, align: "center", hyperlink: { url: "https://panthers-portfolio-dashboard.streamlit.app" } });
    const steps = ["Pick “Korea only”", "Choose “Calm”", "Open “Market-sensitive?”", "Switch $ to ₩"];
    for (let i = 0; i < steps.length; i++) {
      const y = 1.6 + i * 0.78;
      await circleStat(s, 8.75, y, 0.55, String(i + 1), { size: 15, fill: i === 0 ? OR : "none" });
      txt(s, steps[i], { x: 9.45, y: y + 0.05, w: 3.6, h: 0.45, fontSize: 17, valign: "middle" });
    }
    fig(s, "fig_present.png", 9.5, 4.75, 2.05);
  }

  // ---------- 11 Advice ----------
  {
    const s = newSlide(`SAIDAKHROR (1:00)\nFour points, each backed by a number.\nOne: mix both markets. Korea alone swung ±36% and the US alone ±22%, but the mix only ±20%, and it grew faster.\nTwo: for a careful client, use 'Calm' weighting. The swing drops to ±17.7% and the worst fall to 29.5%, for about 2.3 points less growth a year.\nThree: limit SK Hynix. Moving 20% of the money from it to JPMorgan cuts the swing to ±18.0%, though growth falls to 20.8%. Less risk usually means less return.\nFour: know your betas. Hold more low-beta stocks if deep drops scare you.`);
    await titleBox(s, "Our Advice to the Client", 6.2);
    fig(s, "fig_happy.png", 1.0, 1.75, 4.1);
    const rows = [
      ["Mix both markets", "Korea alone swung ±36%, US alone ±22%. The mix: ±20%, and it grew faster."],
      ["Careful client? Use “Calm”", "Swing ±17.7%, worst fall 29.5%, for 2.3 points less growth a year."],
      ["Limit the riskiest stock", "Move 20% from SK Hynix to JPMorgan: swing ±18.0%, growth 20.8% not 25.6%."],
      ["Know your betas", "Nvidia (2.23) magnifies market moves. Exxon Mobil (0.34) softens them."],
    ];
    for (let i = 0; i < rows.length; i++) {
      const y = 1.5 + i * 1.18;
      s.addImage({ data: ARROW, x: 4.5, y: y + 0.12, w: 0.5, h: 0.25 });
      txt(s, [{ text: rows[i][0] + "\n", options: { fontFace: HF, fontSize: 18 } }, { text: rows[i][1], options: { fontSize: 15, color: MUTED } }], { x: 5.2, y, w: 7.6, h: 0.95 });
      if (i < rows.length - 1) s.addImage({ data: await handLine(8.3, 0.1, { sw: 2.4 }), x: 4.5, y: y + 1.04, w: 8.3, h: 0.1 });
    }
    txt(s, "Based on the past five years only, no fees. Not investment advice.", { x: 4.5, y: 6.35, w: 8.3, h: 0.35, fontSize: 12, color: MUTED });
  }

  // ---------- 12 Limitations ----------
  {
    const s = newSlide(`SAIDAKHROR (0:40)\nBefore we finish, what our numbers can't tell you. One: we picked nine famous companies today, so the past looks better than a random pick would. Two: no fees or taxes, and we rebalanced every day, which a real client wouldn't do. Three: everything is in dollars, so a Korean investor in won sees different numbers. Four: beta and correlation change over time; our train/test check showed beta held up for only ${D.beta_stable} of nine stocks. And five years is just one market cycle. Qodiriy will wrap up.`);
    await titleBox(s, "What Our Numbers Can't Tell You", 7.6);
    const rows = [
      ["Hindsight in our picks", "We chose nine famous companies today, so the past looks better than a random pick."],
      ["No fees, daily rebalancing", "Real trading costs and taxes would lower every return shown."],
      ["Everything in US dollars", "A Korean investor in won sees different numbers because of the exchange rate."],
      ["Risk numbers move", `Beta held up out of sample for only ${D.beta_stable} of 9 stocks. Five years is one market cycle.`],
    ];
    for (let i = 0; i < rows.length; i++) {
      const y = 1.5 + i * 1.18;
      s.addImage({ data: ARROW, x: 1.0, y: y + 0.12, w: 0.5, h: 0.25 });
      txt(s, [{ text: rows[i][0] + "\n", options: { fontFace: HF, fontSize: 18 } }, { text: rows[i][1], options: { fontSize: 15, color: MUTED } }], { x: 1.7, y, w: 7.6, h: 0.95 });
      if (i < rows.length - 1) s.addImage({ data: await handLine(8.3, 0.1, { sw: 2.4 }), x: 1.0, y: y + 1.04, w: 8.3, h: 0.1 });
    }
    fig(s, "fig_worried.png", 9.7, 2.0, 3.6);
    txt(s, "Past data only. Not investment advice.", { x: 1.0, y: 6.35, w: 8.3, h: 0.35, fontSize: 12, color: MUTED });
  }

  // ---------- 13 Thank you ----------
  {
    const s = newSlide(`QODIRIY (0:20)\nOur answer: $1,000 in the mix became $3,229, about twice the market. US tech beat Korean tech, but the stars were single chip stocks. The price was a 34% fall at the worst point. This is past data, not investment advice. Thank you. We're happy to take questions. Scan the code to try the dashboard.`);
    txt(s, "Thank You", { x: 0.9, y: 0.9, w: 6.5, h: 1.1, fontFace: HF, fontSize: 54 });
    s.addImage({ data: await squiggle(3.6), x: 0.95, y: 1.95, w: 3.6, h: 0.25 });
    const take = [
      "$1,000 became $3,229, about 2× the S&P 500",
      "US tech beat Korean tech, but chip stocks were the stars",
      "The price: a 34% fall at the worst point",
    ];
    for (let i = 0; i < take.length; i++) {
      const y = 2.6 + i * 0.7;
      s.addImage({ data: DOT, x: 0.95, y: y + 0.08, w: 0.3, h: 0.3 });
      txt(s, take[i], { x: 1.4, y, w: 7.4, h: 0.5, fontSize: 19, valign: "middle" });
    }
    txt(s, [
      { text: "Dashboard: ", options: { fontFace: HF } }, { text: "panthers-portfolio-dashboard.streamlit.app\n", options: { color: OR, hyperlink: { url: "https://panthers-portfolio-dashboard.streamlit.app" } } },
      { text: "Code: ", options: { fontFace: HF } }, { text: "github.com/aqlliev/portfolio-dashboard", options: { color: OR, hyperlink: { url: "https://github.com/aqlliev/portfolio-dashboard" } } },
    ], { x: 0.95, y: 5.0, w: 7.2, h: 0.9, fontSize: 15 });
    s.addImage({ data: await sketchBox(3.3, 3.3), x: 9.0, y: 1.5, w: 3.3, h: 3.3 });
    s.addImage({ path: "qr.png", x: 9.25, y: 1.75, w: 2.8, h: 2.8 });
    s.addImage({ data: await handLine(0.9, 0.4, { arrow: true, stroke: OR }), x: 8.0, y: 4.55, w: 0.9, h: 0.4 });
    txt(s, "Try it yourself", { x: 9.0, y: 5.0, w: 3.3, h: 0.45, fontFace: HF, fontSize: 18, align: "center" });
  }

  // ---------- B1 glossary ----------
  {
    const s = newSlide("BACKUP for Q&A. The seven numbers we use, in plain words.");
    await titleBox(s, "Backup: Our Seven Numbers", 6.6);
    const rows = [
      ["$1,000 became", "What $1,000 grew to by Nov 2026"],
      ["Growth per year (CAGR)", "The steady yearly rate that gives the same end value"],
      ["Volatility (±)", "Typical yearly swing around the average"],
      ["Worst fall (max drawdown)", "Biggest drop from a high point to the next low"],
      ["Sharpe ratio", "Return above a 3% safe rate, per unit of swing"],
      ["Correlation", "Do two stocks move together? 0 none, 1 always"],
      ["Beta", "How much a stock moves when its market moves 1%"],
    ];
    const opts = { fontFace: BF, fontSize: 15, color: INK, border: { type: "solid", color: "CFCAC4", pt: 1 }, valign: "middle" };
    s.addTable([[{ text: "Number", options: { fontFace: HF, color: OR } }, { text: "In plain words", options: { fontFace: HF, color: OR } }], ...rows.map((r) => [{ text: r[0], options: { fontFace: HF } }, r[1]])],
      Object.assign({ x: 1.4, y: 1.5, w: 10.5, colW: [3.6, 6.9], rowH: 0.6 }, opts));
  }

  // ---------- B2 shocks ----------
  {
    const s = newSlide("BACKUP. Daily moves checked in our own data and against news reports (Korea Herald, Edaily, Korea Times for July 2026).");
    await titleBox(s, "Backup: Five Market Shocks", 6.6);
    const ev = D.events.map((e) => {
      const d = new Date(e.date + "T00:00:00");
      const m = d.toLocaleString("en-US", { month: "short" }) + " " + d.getFullYear();
      const k = Math.abs(e.kospi) > Math.abs(e.spx) && Math.abs(e.kospi) > Math.abs(e.nvda) ? ["KOSPI", e.kospi] : Math.abs(e.nvda) > Math.abs(e.spx) ? ["Nvidia", e.nvda] : ["S&P 500", e.spx];
      return { m, l: e.label.replace(/'([^']+)'/g, "“$1”"), v: `${k[0]} ${k[1] >= 0 ? "+" : "−"}${Math.abs(k[1] * 100).toFixed(1)}%` };
    });
    const x0 = 0.9, W = 11.5, yl = 3.9;
    s.addImage({ data: await handLine(W, 0.16, { sw: 3.2, arrow: true }), x: x0, y: yl - 0.08, w: W, h: 0.16 });
    for (let i = 0; i < ev.length; i++) {
      const cx = x0 + 0.7 + i * (W - 1.4) / (ev.length - 1);
      s.addImage({ data: await sketchCircle(0.36, { fill: i >= 4 ? OR : "FFFFFF" }), x: cx - 0.18, y: yl - 0.18, w: 0.36, h: 0.36 });
      const up = i % 2 === 0, y = up ? 1.65 : 4.35;
      txt(s, [{ text: ev[i].m + "\n", options: { fontFace: HF, fontSize: 15, color: OR } }, { text: ev[i].l + "\n", options: { fontSize: 13 } }, { text: ev[i].v, options: { fontFace: HF, fontSize: 14 } }], { x: cx - 1.0, y, w: 2.0, h: 1.75, align: "center", valign: up ? "bottom" : "top" });
    }
    txt(s, "Our $1,000 still ended at $3,229.", { x: 0.9, y: 6.4, w: 11.5, h: 0.4, fontFace: HF, fontSize: 16, align: "center" });
  }

  // ---------- B3 time zones ----------
  {
    const sam = D.stocks.find((x) => x.name === "Samsung Electronics"), sk = D.stocks.find((x) => x.name === "SK Hynix");
    const s = newSlide(`BACKUP. If asked why Korean betas use KOSPI: the markets are never open at the same time, so same-date returns against the S&P 500 miss the next-day reaction. Out-of-sample check: beta fitted on the first 80% of days held up well on the last 20% for only ${D.beta_stable} of 9 stocks.`);
    await titleBox(s, "Backup: Why Korean Betas Use KOSPI", 7.6);
    const items = [[sam, "Samsung"], [sk, "SK Hynix"]];
    for (let i = 0; i < 2; i++) {
      const [st, n] = items[i], x = 1.0 + i * 4.2;
      txt(s, n, { x, y: 1.6, w: 3.8, h: 0.45, fontFace: HF, fontSize: 20, align: "center" });
      await circleStat(s, x + 0.1, 2.2, 1.7, st.beta.toFixed(2), { fill: OR, size: 26 });
      await circleStat(s, x + 2.0, 2.2, 1.7, st.beta_spx.toFixed(2), { size: 26 });
      txt(s, "vs KOSPI", { x: x + 0.1, y: 4.0, w: 1.7, h: 0.35, fontSize: 14, align: "center", color: MUTED });
      txt(s, "vs S&P 500", { x: x + 2.0, y: 4.0, w: 1.7, h: 0.35, fontSize: 14, align: "center", color: MUTED });
    }
    s.addImage({ data: await sketchBox(3.6, 3.1), x: 9.4, y: 1.6, w: 3.6, h: 3.1 });
    txt(s, [{ text: "Why the gap?\n", options: { fontFace: HF, fontSize: 17, color: OR } }, { text: "Seoul closes before New York opens. Same-day returns miss Korea’s next-day reaction.", options: { fontSize: 15 } }], { x: 9.7, y: 1.85, w: 3.05, h: 2.7 });
    txt(s, `Beta fitted on the first 80% of days held up on the last 20% for only ${D.beta_stable} of 9 stocks.`, { x: 1.0, y: 5.2, w: 11.9, h: 0.5, fontFace: HF, fontSize: 17, align: "center" });
  }

  await pres.writeFile({ fileName: "slides.pptx" });
  console.log("ok", page);
})();
