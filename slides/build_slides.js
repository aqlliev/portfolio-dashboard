/*
 * build_slides.js - builds slides/slides.pptx (about 12 minutes, speaker notes included).
 *
 *   python slides/export_slide_data.py   # numbers from analysis.py -> slides/slide_data.json
 *   node slides/build_slides.js          # this script -> slides/slides.pptx
 *   python slides/pattern_fills.py       # gives the bar charts their hatch / dot patterns
 *
 * Style: minimal corporate deck. Light grey paper, black type, one red accent,
 * thin black outlines, line illustrations, hatched and dotted bars.
 * Every number comes from slide_data.json, so the deck always matches the notebook,
 * the report and the dashboard (US dollars, same data).
 * Needs Node with: pptxgenjs, react, react-dom, react-icons, sharp.
 */
const path = require("path");
const fs = require("fs");
const pptxgen = require("pptxgenjs");
const React = require("react");
const ReactDOMServer = require("react-dom/server");
const sharp = require("sharp");
const tb = require("react-icons/tb");

const D = JSON.parse(fs.readFileSync(path.join(__dirname, "slide_data.json"), "utf8"));
const FIG = path.join(__dirname, "..", "report", "figures");
const OUT = path.join(__dirname, "slides.pptx");

const THEME = {
  name: "Panthers Minimal",
  headFontFace: "Arial",
  bodyFontFace: "Arial",
  colors: {
    dk1: "111111", lt1: "FFFFFF", dk2: "6B6B6B", lt2: "F4F4F2",
    accent1: "D52B1E", accent2: "111111", accent3: "9A9A9A", accent4: "D9D9D6",
    accent5: "2E7D32", accent6: "D52B1E", hlink: "111111", folHlink: "6B6B6B",
  },
};
const INK = "111111", MUTED = "6B6B6B", RED = "D52B1E", PAPER = "F4F4F2", LINE = "111111", SOFT = "E6E6E3";

const pct = (x, d = 0) => `${(x * 100).toFixed(d)}%`;
const spct = (x, d = 0) => `${x >= 0 ? "+" : "−"}${Math.abs(x * 100).toFixed(d)}%`;
const usd = (x) => `$${Math.round(x).toLocaleString("en-US")}`;
const K = D.kpi;

// ---------------------------------------------------------------------------
// Pictures: icons and line illustrations drawn here (no stock art)
// ---------------------------------------------------------------------------
async function svgPng(svg, w, h) {
  const png = await sharp(Buffer.from(svg)).resize(w, h).png().toBuffer();
  return "image/png;base64," + png.toString("base64");
}
async function iconPng(Comp, color = INK, size = 512) {
  // thin strokes, to match the line illustrations
  const svg = ReactDOMServer.renderToStaticMarkup(React.createElement(Comp, { color: `#${color}`, size }))
    .replace(/stroke-width="2"/g, 'stroke-width="0.85"');
  return svgPng(svg, size, size);
}

// Cover illustration: a small line-drawn city (two markets) and a rising chart, red accents
const COVER_SVG = `<svg xmlns="http://www.w3.org/2000/svg" width="900" height="620" viewBox="0 0 900 620">
 <g fill="none" stroke="#111" stroke-width="6" stroke-linejoin="round" stroke-linecap="round">
  <line x1="40" y1="540" x2="860" y2="540"/>
  <rect x="110" y="190" width="150" height="350" fill="#fff"/>
  ${[0, 1, 2, 3, 4, 5].map((r) => [0, 1, 2].map((c) => `<rect x="${132 + c * 42}" y="${220 + r * 50}" width="22" height="28"/>`).join("")).join("")}
  <line x1="185" y1="190" x2="185" y2="120"/>
  <rect x="185" y="120" width="62" height="38" fill="#fff"/>
  <rect x="300" y="300" width="170" height="240" fill="#fff"/>
  <polygon points="290,300 385,230 480,300" fill="#D52B1E"/>
  ${[0, 1, 2].map((r) => [0, 1, 2].map((c) => `<rect x="${325 + c * 48}" y="${330 + r * 56}" width="26" height="30"/>`).join("")).join("")}
  <line x1="385" y1="230" x2="385" y2="170"/>
  <rect x="385" y="170" width="62" height="38" fill="#fff"/>
  <line x1="540" y1="470" x2="540" y2="160"/>
  <line x1="540" y1="470" x2="850" y2="470"/>
  <polyline points="560,440 620,410 670,425 720,350 765,370 820,230"/>
  <polygon points="820,205 842,250 800,245" fill="#D52B1E" stroke="#D52B1E"/>
  <ellipse cx="640" cy="525" rx="48" ry="14" fill="#fff"/>
  <path d="M592,525 v-22 a48,14 0 0 0 96,0 v22"/>
  <ellipse cx="640" cy="503" rx="48" ry="14" fill="#fff"/>
  <path d="M592,503 v-22 a48,14 0 0 0 96,0 v22" fill="#fff"/>
  <ellipse cx="640" cy="481" rx="48" ry="14" fill="#D52B1E"/>
  <circle cx="770" cy="520" r="18" fill="#fff"/>
  <line x1="770" y1="502" x2="770" y2="460"/>
  <circle cx="770" cy="445" r="24" fill="#fff"/>
 </g>
 <g font-family="Arial, Helvetica, sans-serif" font-weight="700" font-size="24" fill="#111">
  <text x="198" y="147">KR</text><text x="398" y="197">US</text>
 </g>
</svg>`;

// Diagonal hatch tile (used behind box headers, like the reference deck)
const HATCH_SVG = `<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="60">
 <defs><pattern id="h" width="10" height="10" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
  <rect width="10" height="10" fill="#fff"/><line x1="0" y1="0" x2="0" y2="10" stroke="#111" stroke-width="2.2"/></pattern></defs>
 <rect width="1200" height="60" fill="url(#h)"/></svg>`;

(async () => {
  const pres = new pptxgen();
  pres.layout = "LAYOUT_WIDE";                     // 13.33 x 7.5 in
  pres.author = "Team 6, Python Panthers";
  pres.company = "Sejong University";
  pres.title = "Korea vs US tech: five years after COVID";
  pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
  const C = pres.SchemeColor;

  const ART = {
    cover: await svgPng(COVER_SVG, 1350, 930),
    hatch: await svgPng(HATCH_SVG, 1200, 60),
  };
  const ICONS = {};
  for (const [k, comp] of Object.entries({
    question: tb.TbMessageQuestion, chart: tb.TbChartLine, pulse: tb.TbActivityHeartbeat,
    screen: tb.TbDeviceDesktopAnalytics, coins: tb.TbCoins,
  })) ICONS[k] = await iconPng(comp);

  // ---------------- Layouts ----------------
  const brand = [
    { text: { text: "PANTHERS", options: { x: 10.25, y: 0.3, w: 1.75, h: 0.4, fontSize: 17, bold: true, color: C.text1,
      align: "right", margin: 0, charSpacing: 1 } } },
    { text: { text: "KOREA VS US\n5-YEAR BACKTEST", options: { x: 12.08, y: 0.31, w: 1.0, h: 0.38, fontSize: 7, bold: true,
      color: C.text1, margin: 0, valign: "middle" } } },
    { text: { text: "Copyright © 2026 Team 6 · Python Panthers, Sejong University. Educational analysis, not investment advice.",
      options: { x: 0.6, y: 7.02, w: 9, h: 0.28, fontSize: 8, color: C.text2, margin: 0 } } },
  ];
  pres.defineSlideMaster({ title: "COVER", background: { color: PAPER }, objects: [] });
  pres.defineSlideMaster({ title: "DIVIDER", background: { color: PAPER }, objects: brand,
    slideNumber: { x: 12.45, y: 7.0, w: 0.5, h: 0.3, fontSize: 8, color: C.text2, align: "right" } });
  pres.defineSlideMaster({
    title: "CONTENT", background: { color: PAPER },
    margin: [0.4, 0.6, 0.6, 0.6],
    objects: [
      ...brand,
      { placeholder: { options: { name: "section", type: "body", x: 0.6, y: 0.33, w: 6, h: 0.35, fontSize: 13, bold: true,
        color: C.text1, margin: 0, valign: "middle" }, text: "" } },
      { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.72, w: 12.1, h: 0.75, fontSize: 28,
        bold: true, color: C.text1, align: "left", valign: "middle", margin: 0 }, text: "" } },
    ],
    slideNumber: { x: 12.45, y: 7.0, w: 0.5, h: 0.3, fontSize: 8, color: C.text2, align: "right" },
  });

  // ---------------- Pieces ----------------
  function box(slide, x, y, w, h, name, fill = C.background1) {
    slide.addShape(pres.shapes.RECTANGLE, { x, y, w, h, fill: { color: fill }, line: { color: LINE, width: 1 }, objectName: name });
  }
  function hatchHeader(slide, x, y, w, text, name) {
    slide.addImage({ data: ART.hatch, x, y, w, h: 0.42, altText: "hatched header", objectName: `${name} hatch` });
    slide.addShape(pres.shapes.RECTANGLE, { x, y, w, h: 0.42, fill: { type: "none" }, line: { color: LINE, width: 1 },
      objectName: `${name} header frame` });
    const tw = Math.min(w - 0.6, 0.13 * text.length + 0.5);
    slide.addText(text, { x: x + w / 2 - tw / 2, y: y + 0.06, w: tw, h: 0.3, fontSize: 14, bold: true,
      color: C.text1, align: "center", valign: "middle", fill: { color: C.background1 }, margin: 0, isTextBox: true,
      objectName: `${name} header` });
  }
  function readBox(slide, x, y, w, h, text, name = "how to read", label = "HOW TO READ THIS") {
    box(slide, x, y, w, h, `${name} box`, C.background1);
    slide.addText([
      { text: label, options: { bold: true, fontSize: 11, color: C.accent1, breakLine: true } },
      { text, options: { fontSize: 13, color: C.text1 } },
    ], { x: x + 0.2, y: y + 0.15, w: w - 0.4, h: h - 0.3, margin: 0, valign: "top", paraSpaceAfter: 4, isTextBox: true,
      objectName: `${name} text` });
  }
  function bigNumber(slide, x, y, w, value, unit, label, name, color = C.text1, valueSize = 34) {
    box(slide, x, y, w, 1.55, `${name} box`, C.background1);
    slide.addText([
      { text: value, options: { fontSize: valueSize, bold: true, color } },
      { text: unit ? ` ${unit}` : "", options: { fontSize: 14, bold: true, color: C.text1 } },
    ], { x: x + 0.2, y: y + 0.1, w: w - 0.4, h: 0.75, margin: 0, valign: "middle", isTextBox: true, objectName: `${name} value` });
    slide.addText(label, { x: x + 0.2, y: y + 0.88, w: w - 0.4, h: 0.6, fontSize: 12, color: C.text2, margin: 0, valign: "top",
      isTextBox: true, objectName: `${name} label` });
  }
  function divider(n, name, iconKey, note) {
    const s = pres.addSlide({ masterName: "DIVIDER", sectionTitle: name });
    s.addText(n, { x: 1.2, y: 2.55, w: 3, h: 0.9, fontSize: 44, bold: true, color: C.text1, margin: 0, isTextBox: true,
      objectName: "section number" });
    s.addText(name, { x: 1.2, y: 3.45, w: 6, h: 0.7, fontSize: 30, bold: true, color: C.text1, margin: 0, isTextBox: true,
      objectName: "section name" });
    s.addShape(pres.shapes.OVAL, { x: 9.55, y: 3.85, w: 1.1, h: 1.1, fill: { color: C.accent1 }, line: { type: "none" },
      objectName: "red accent" });
    s.addImage({ data: ICONS[iconKey], x: 7.9, y: 1.9, w: 2.9, h: 2.9, altText: `${name} illustration`, objectName: "section icon" });
    s.addNotes(note);
    return s;
  }
  const chartText = {
    catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt", dataLabelFontFace: "+mn-lt", legendFontFace: "+mn-lt",
    titleFontFace: "+mn-lt", catAxisLabelColor: INK, valAxisLabelColor: MUTED, catAxisLabelFontSize: 12,
    valAxisLabelFontSize: 11, dataLabelFontSize: 12, legendFontSize: 12, dataLabelColor: INK,
    valGridLine: { color: "D9D9D6", size: 0.75, style: "dash" }, catGridLine: { style: "none" },
    catAxisLineColor: INK, valAxisLineShow: false, titleColor: INK, titleFontSize: 14, showTitle: true,
    plotArea: { fill: { color: "FFFFFF" } }, chartArea: { fill: { color: "FFFFFF" } },
  };
  const content = (section, title) => {
    const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: section.split("  ")[1] });
    s.addText(section, { placeholder: "section" });
    s.addText(title, { placeholder: "title" });
    return s;
  };

  const st = D.stocks, best = st[0], worst = st[st.length - 1];
  const kr = st.filter((x) => x.market === "KR"), us = st.filter((x) => x.market === "US");
  const byVol = [...st].sort((a, b) => b.vol - a.vol), byBeta = [...st].sort((a, b) => b.beta - a.beta);
  const samsung = st.find((x) => x.ticker === "005930.KS");
  const beatSpx = st.filter((x) => x.k1000 > K.spx.k1000).length;
  const ev = D.events;

  // =========================================================================
  // 1. Cover
  // =========================================================================
  pres.addSection({ title: "Opening" });
  let s = pres.addSlide({ masterName: "COVER", sectionTitle: "Opening" });
  s.addText("PANTHERS", { x: 0.9, y: 1.75, w: 6.6, h: 1.3, fontSize: 76, bold: true, color: C.text1, margin: 0, charSpacing: 2,
    isTextBox: true, objectName: "wordmark" });
  s.addText("Korea vs US tech: five years after COVID", { x: 0.9, y: 3.15, w: 6.6, h: 0.6, fontSize: 24, bold: true,
    color: C.text1, margin: 0, isTextBox: true, objectName: "deck title" });
  s.addText("What would $1,000 invested in November 2021 be worth today?", { x: 0.9, y: 3.75, w: 6.6, h: 0.5,
    fontSize: 16, color: C.text1, margin: 0, isTextBox: true, objectName: "deck subtitle" });
  s.addText([
    { text: "FOR PRESENTATION · PROGRAMMING FOR BUSINESS ANALYTICS · DECEMBER 2026", options: { bold: true, breakLine: true } },
    { text: "Team 6 Python Panthers: Qodiriy Aqlliev, Diyorbek Davlatov, Saidakhror Saidkamolov · Instructor Otabek Juraev" },
  ], { x: 0.9, y: 4.6, w: 7.2, h: 0.7, fontSize: 10, color: C.text1, margin: 0, paraSpaceAfter: 4, isTextBox: true,
    objectName: "cover details" });
  s.addImage({ data: ART.cover, x: 7.7, y: 1.5, w: 5.0, h: 5.0 * 930 / 1350, altText: "Line drawing of a Korean and a US building next to a rising chart",
    objectName: "cover illustration" });
  s.addNotes(`(~30 s) Hello everyone. I'm Qodiriy, presenting for Team 6, the Python Panthers, together with Diyorbek and Saidakhror. Our project asks a simple question that any investor, or anyone with savings, might ask: if I had put $1,000 into Korean and US stocks in November 2021, what would it be worth today, and how bumpy was the ride? All numbers in this video are in US dollars and come from real daily prices from Yahoo Finance.`);

  // =========================================================================
  // 2. Hook
  // =========================================================================
  s = pres.addSlide({ masterName: "DIVIDER", sectionTitle: "Opening" });
  s.addText("If you had invested $1,000 five years ago, what would you have today?", { x: 0.9, y: 1.4, w: 5.6, h: 1.9,
    fontSize: 30, bold: true, color: C.text1, margin: 0, valign: "top", isTextBox: true, objectName: "hook question" });
  s.addShape(pres.shapes.OVAL, { x: 2.75, y: 4.35, w: 0.9, h: 0.9, fill: { color: C.accent1 }, line: { type: "none" }, objectName: "hook accent" });
  s.addImage({ data: ICONS.coins, x: 0.9, y: 3.6, w: 2.4, h: 2.4, altText: "Stack of coins", objectName: "hook icon" });
  s.addText([
    { text: "We are three MBA students acting as junior analysts at an investment firm.", options: { breakLine: true } },
    { text: " ", options: { breakLine: true } },
    { text: "A client wants to know how a mix of Korean and US stocks would have done over the last five years, before deciding how to invest.", options: { breakLine: true } },
    { text: " ", options: { breakLine: true } },
    { text: "We answer with real prices, a few simple measures, and a dashboard the client can play with.", options: { breakLine: true } },
    { text: " ", options: { breakLine: true } },
    { text: "Our answer in one line: ", options: { bold: true } },
    { text: `a 9-stock mix turned $1,000 into ${usd(K.eq.k1000)}, about twice what the US market gave (${usd(K.spx.k1000)}).`, options: { bold: true, color: C.accent1 } },
  ], { x: 7.1, y: 1.45, w: 5.5, h: 4.8, fontSize: 16, color: C.text1, margin: 0, valign: "top", isTextBox: true, objectName: "hook text" });
  s.addNotes(`(~45 s) Here is our setting. We play junior analysts at an investment advisory firm. A client asks: how would a mix of Korean and US stocks have done over five years, and how risky was it?

We give the short answer right away, so you know where we are going: a portfolio of nine stocks turned $1,000 into ${usd(K.eq.k1000)}. The same $1,000 in the S&P 500, the main US stock market index, became ${usd(K.spx.k1000)}. So roughly twice as much. The rest of this video explains where that came from and what the risks were.`);

  // =========================================================================
  // 3. Agenda
  // =========================================================================
  s = pres.addSlide({ masterName: "DIVIDER", sectionTitle: "Opening" });
  [["01", "Our question and data"], ["02", "How the stocks did"], ["03", "How risky it was"], ["04", "Our dashboard and advice"]]
    .forEach(([n, t], i) => {
      s.addText([
        { text: `${n}  `, options: { fontSize: 34, bold: true, color: C.text1 } },
        { text: t, options: { fontSize: 26, bold: true, color: C.text1 } },
      ], { x: 1.2, y: 1.45 + i * 1.15, w: 8, h: 0.9, margin: 0, valign: "middle", isTextBox: true, objectName: `agenda ${n}` });
    });
  s.addShape(pres.shapes.OVAL, { x: 11.05, y: 4.45, w: 0.95, h: 0.95, fill: { color: C.accent1 }, line: { type: "none" }, objectName: "agenda accent" });
  s.addImage({ data: ICONS.chart, x: 9.3, y: 2.4, w: 2.6, h: 2.6, altText: "Line chart icon", objectName: "agenda icon" });
  s.addNotes(`(~15 s) Our presentation has four parts: the question and our data, how the stocks did, how risky it was, and finally our dashboard and our advice to the client.`);

  // =========================================================================
  // 01 Question and data
  // =========================================================================
  pres.addSection({ title: "Our question and data" });
  divider("01", "Our question and data", "question", "(~5 s) Part one: what we looked at, and how we measure it.");

  // 5. Stock table
  s = content("01  Our question and data", "We tested 9 well-known stocks from 2 countries");
  const head = (t) => ({ text: t, options: { bold: true, fill: { color: SOFT } } });
  const tRows = [[head("Market"), head("Company"), head("What it does"), head("Sector")]];
  [...kr, ...us].forEach((x) => tRows.push([head(x.market === "KR" ? "Korea" : "USA"), { text: x.name }, { text: x.what }, { text: x.sector }]));
  s.addTable(tRows, { x: 0.6, y: 1.7, w: 8.2, colW: [1.2, 2.5, 3.3, 1.2], rowH: 0.46, fontSize: 14, color: INK,
    fill: { color: "FFFFFF" }, border: { type: "solid", pt: 0.75, color: LINE }, margin: [0, 0.1, 0, 0.12], valign: "middle",
    objectName: "stock table" });
  box(s, 9.2, 1.7, 3.5, 4.6, "data facts box");
  s.addText([
    { text: "THE DATA", options: { bold: true, fontSize: 11, color: C.accent1, breakLine: true } },
    { text: `Daily prices, ${D.period.start} to ${D.period.end}`, options: { bullet: true, breakLine: true } },
    { text: `${D.period.days.toLocaleString()} trading days`, options: { bullet: true, breakLine: true } },
    { text: "Compared with 2 market indices: S&P 500 (USA) and KOSPI (Korea)", options: { bullet: true, breakLine: true } },
    { text: `Korean prices turned into dollars with the daily exchange rate (${D.period.fx_start.toLocaleString()} → ${D.period.fx_end.toLocaleString()} won per $1)`, options: { bullet: true, breakLine: true } },
    { text: `Cleaned in ${D.clean_steps} logged steps (holidays, gaps, errors)`, options: { bullet: true } },
  ], { x: 9.4, y: 1.85, w: 3.1, h: 4.3, fontSize: 13, color: C.text1, margin: 0, valign: "top", paraSpaceAfter: 8,
    isTextBox: true, objectName: "data facts" });
  s.addNotes(`(~1 min) These are our nine stocks: four from Korea and five from the US. Six are tech companies, because our story is Korean tech against US tech, and three are banks or energy, so we also see other sectors.

We compare everything with two market indices. An index is like the average of a whole market: the S&P 500 for the US and KOSPI for Korea.

We used ${D.period.days.toLocaleString()} days of real prices. Korean prices are in won, so we converted them to dollars with the exchange rate of each day. That way we compare apples with apples. Cleaning took ${D.clean_steps} steps, because Korea and the US have different holidays.`);

  // 6. Measures table
  s = content("01  Our question and data", "Seven numbers we use, in plain words");
  const mRows = [
    ["$1,000 became", "What your money would be worth at the end", `S&P 500: $1,000 → ${usd(K.spx.k1000)}`],
    ["Growth per year", "Average yearly growth, with compounding (CAGR)", `S&P 500: ${pct(K.spx.cagr, 1)} a year`],
    ["Volatility", "How much the price swings in a typical year", `S&P 500: about ±${pct(K.spx.vol)}`],
    ["Worst fall", "Biggest drop from a high point to the next low (max drawdown)", `S&P 500: ${pct(K.spx.mdd, 1)}`],
    ["Sharpe ratio", `Extra return per unit of risk, after a safe ${pct(D.risk_free)} rate. Above 1 is good`, `S&P 500: ${K.spx.sharpe.toFixed(2)}`],
    ["Correlation", "Do two stocks move together? 1 = always, 0 = no link", `Korea vs US: ${D.corr.kr_us.toFixed(2)}`],
    ["Beta", "If the market moves 1%, how much does the stock move?", `Nvidia: ${byBeta[0].beta.toFixed(2)}`],
  ];
  s.addTable([[head("Number"), head("What it tells you"), head("Example from our data")],
    ...mRows.map(([a, b, c]) => [head(a), { text: b }, { text: c }])],
  { x: 0.6, y: 1.7, w: 12.1, colW: [2.3, 6.4, 3.4], rowH: 0.6, fontSize: 14, color: INK, fill: { color: "FFFFFF" },
    border: { type: "solid", pt: 0.75, color: LINE }, margin: [0, 0.12, 0, 0.12], valign: "middle", objectName: "measures table" });
  s.addNotes(`(~1 min) Before we show results, here are the seven numbers we use, so nobody gets lost.

"$1,000 became" is simply what your money is worth at the end. Growth per year is the average yearly growth, with compounding. Volatility is how much the price jumps around in a typical year: the S&P 500 swings about plus or minus ${pct(K.spx.vol)}. Worst fall is the biggest drop from a high point to the next low. The Sharpe ratio tells you how much return you got for each unit of risk; above 1 is good. Correlation tells you if two stocks move together. And beta tells you how strongly a stock reacts when its market moves.`);

  // =========================================================================
  // 02 Results
  // =========================================================================
  pres.addSection({ title: "How the stocks did" });
  divider("02", "How the stocks did", "chart", "(~5 s) Part two: the results.");

  // 8. $1,000 per stock
  s = content("02  How the stocks did", "Two chip makers did most of the work");
  s.addChart(pres.charts.BAR, [
    { name: "Korea", labels: st.map((x) => x.name), values: st.map((x) => (x.market === "KR" ? x.k1000 : 0)) },
    { name: "USA", labels: st.map((x) => x.name), values: st.map((x) => (x.market === "US" ? x.k1000 : 0)) },
  ], {
    x: 0.6, y: 1.65, w: 8.2, h: 5.15, barDir: "bar", barGrouping: "stacked", chartColors: ["111111", "111111"],
    title: "What $1,000 invested in Nov 2021 became (US dollars)", showValue: true, dataLabelPosition: "inEnd",
    dataLabelFormatCode: '"$"#,##0;;;', valAxisLabelFormatCode: '"$"#,##0', catAxisOrientation: "maxMin", valAxisMinVal: 0,
    showLegend: true, legendPos: "b", barGapWidthPct: 40, ...chartText, objectName: "money per stock chart",
  });
  readBox(s, 9.2, 1.7, 3.5, 2.35, `Each bar is what $1,000 grew (or shrank) to. Above $1,000 = profit. For comparison, the S&P 500 index turned $1,000 into ${usd(K.spx.k1000)}.`);
  bigNumber(s, 9.2, 4.3, 3.5, usd(best.k1000), "", `${best.name}, the best stock (${spct(best.total)})`, "best", C.accent1);
  s.addText(`${beatSpx} of 9 stocks beat the S&P 500. ${worst.name} lost money: $1,000 → ${usd(worst.k1000)}.`, { x: 9.2, y: 6.0, w: 3.5,
    h: 0.75, fontSize: 12, color: C.text1, margin: 0, valign: "top", isTextBox: true, objectName: "worst note" });
  s.addNotes(`(~1 min) This chart shows what $1,000 in each single stock became. Striped bars are Korean stocks, dotted bars are US stocks.

The clear winners are two chip makers: SK Hynix turned $1,000 into ${usd(best.k1000)}, and Nvidia into ${usd(st[1].k1000)}. Both make chips that AI needs. ${beatSpx} of the 9 stocks beat the S&P 500, which gave ${usd(K.spx.k1000)}.

But look at the bottom: Naver, a Korean internet company, shrank $1,000 to ${usd(worst.k1000)}. So the same country gave us the best and the worst stock. That's our first lesson: picking one stock is a gamble.`);

  // 9. Korea tech vs US tech
  s = content("02  How the stocks did", "US tech beat Korean tech, and both beat the market");
  bigNumber(s, 0.6, 1.75, 3.9, usd(D.tech.us), "", "$1,000 split across Apple, Nvidia and Microsoft", "us tech", C.accent1);
  bigNumber(s, 0.6, 3.5, 3.9, usd(D.tech.kr), "", "$1,000 split across Samsung, SK Hynix and Naver", "kr tech");
  bigNumber(s, 0.6, 5.25, 3.9, usd(K.spx.k1000), "", "$1,000 in the S&P 500 index", "spx");
  s.addChart(pres.charts.BAR, [
    { name: "US tech", labels: ["US tech", "Korea tech", "S&P 500"], values: [D.tech.us, 0, 0] },
    { name: "Korea tech", labels: ["US tech", "Korea tech", "S&P 500"], values: [0, D.tech.kr, 0] },
    { name: "S&P 500", labels: ["US tech", "Korea tech", "S&P 500"], values: [0, 0, K.spx.k1000] },
  ], {
    x: 4.9, y: 1.75, w: 7.8, h: 5.05, barDir: "col", barGrouping: "stacked", chartColors: ["111111", "111111", "FFFFFF"],
    title: "What $1,000 became (equal split, US dollars)", showValue: true, dataLabelPosition: "inEnd",
    dataLabelFormatCode: '"$"#,##0;;;', valAxisLabelFormatCode: '"$"#,##0', valAxisMinVal: 0, showLegend: false,
    barGapWidthPct: 60, ...chartText, objectName: "tech basket chart",
  });
  s.addNotes(`(~45 s) Now our main comparison: Korean tech against US tech. If you split $1,000 equally across Apple, Nvidia and Microsoft, you would have ${usd(D.tech.us)}. Split across Samsung, SK Hynix and Naver, ${usd(D.tech.kr)}. Both beat the S&P 500's ${usd(K.spx.k1000)}.

So US tech won. One honest detail: these numbers are in dollars. The won got weaker against the dollar over these five years, from ${D.period.fx_start.toLocaleString()} to ${D.period.fx_end.toLocaleString()} won per dollar, which made Korean stocks look a bit worse for a dollar investor.`);

  // 10. Portfolio vs market
  s = content("02  How the stocks did", `Mixing all 9 stocks turned $1,000 into ${usd(K.eq.k1000)}`);
  s.addChart(pres.charts.LINE, [
    { name: "Our 9-stock portfolio", labels: D.money_labels, values: D.money["Equal-weight portfolio"] },
    { name: "S&P 500 (USA)", labels: D.money_labels, values: D.money["S&P 500"] },
    { name: "KOSPI (Korea)", labels: D.money_labels, values: D.money["KOSPI"] },
  ], {
    x: 0.6, y: 1.65, w: 8.2, h: 5.15, chartColors: [RED, INK, "9A9A9A"], lineSize: 2.25, lineDataSymbol: "none",
    title: "Value of $1,000 invested in Nov 2021 (US dollars, end of each month)", valAxisLabelFormatCode: '"$"#,##0',
    showLegend: true, legendPos: "b", catAxisLabelFrequency: 12, ...chartText, catAxisLabelFontSize: 11, objectName: "money chart",
  });
  bigNumber(s, 9.2, 1.7, 3.5, pct(K.eq.cagr, 1), "a year", `Growth per year. S&P 500: ${pct(K.spx.cagr, 1)}`, "cagr", C.accent1);
  bigNumber(s, 9.2, 3.4, 3.5, K.eq.sharpe.toFixed(2), "Sharpe", `Return per unit of risk. S&P 500: ${K.spx.sharpe.toFixed(2)}`, "sharpe");
  readBox(s, 9.2, 5.1, 3.5, 1.7, "\"Portfolio\" = $1,000 split equally across the 9 stocks (about $111 each), kept equal every day, no fees.");
  s.addNotes(`(~1 min) Now the portfolio. We split $1,000 equally across all nine stocks, about $111 each, and kept those weights every day.

The red line is our portfolio, black is the S&P 500, grey is KOSPI. We end at ${usd(K.eq.k1000)}, versus ${usd(K.spx.k1000)} and ${usd(K.kospi.k1000)}. That is ${pct(K.eq.cagr, 1)} growth per year, against ${pct(K.spx.cagr, 1)} for the S&P 500.

The Sharpe ratio on the right says we didn't just take more risk: we got ${K.eq.sharpe.toFixed(2)} units of return per unit of risk, the S&P 500 only ${K.spx.sharpe.toFixed(2)}. But notice the dips in 2022 and in 2026. That's part three.`);

  // =========================================================================
  // 03 Risk
  // =========================================================================
  pres.addSection({ title: "How risky it was" });
  divider("03", "How risky it was", "pulse", "(~5 s) Part three: the price we paid for those returns, which is risk.");

  // 12. Timeline
  s = content("03  How risky it was", "Five years, five big market shocks");
  const tl = [
    { d: "Nov 2021", t: "We start with $1,000", m: "" },
    { d: "Jun 2022", t: "US stocks enter a bear market", m: `S&P 500 ${spct(ev[0].spx, 1)} in a day` },
    { d: "Aug 2024", t: "Yen carry-trade sell-off", m: `KOSPI ${spct(ev[1].kospi, 1)} in a day` },
    { d: "Jan 2025", t: "DeepSeek AI news", m: `Nvidia ${spct(ev[2].nvda, 1)} in a day` },
    { d: "Apr 2025", t: "US tariff shock", m: `S&P 500 ${spct(ev[3].spx, 1)} in a day` },
    { d: "Jul 2026", t: "KOSPI 'Black Tuesday', then a record rebound", m: `${spct(ev[4].kospi, 1)}, then ${spct(ev[5].kospi, 1)}` },
    { d: "Nov 2026", t: `Our $1,000 is worth ${usd(K.eq.k1000)}`, m: "" },
  ];
  const tx0 = 0.7, tw = 11.9 / tl.length;
  tl.forEach((e, i) => {
    s.addShape(pres.shapes.CHEVRON, { x: tx0 + i * tw, y: 3.85, w: tw - 0.05, h: 0.55, fill: { color: i === 5 ? RED : "FFFFFF" },
      line: { color: LINE, width: 1 }, objectName: `timeline step ${i + 1}` });
    const up = i % 2 === 0;
    const y = up ? 1.75 : 4.68;
    s.addShape(pres.shapes.LINE, { x: tx0 + i * tw + 0.15, y: up ? 3.35 : 4.4, w: 0, h: up ? 0.5 : 0.22, line: { color: LINE, width: 1 },
      objectName: `timeline tick ${i + 1}` });
    s.addText([
      { text: e.d, options: { bold: true, fontSize: 18, breakLine: true } },
      { text: e.t, options: { fontSize: 12, breakLine: !!e.m } },
      ...(e.m ? [{ text: e.m, options: { fontSize: 12, bold: true, color: C.accent1 } }] : []),
    ], { x: tx0 + i * tw + 0.05, y, w: tw + 0.35, h: 1.55, color: C.text1, margin: 0, valign: up ? "bottom" : "top",
      paraSpaceAfter: 2, isTextBox: true, objectName: `timeline text ${i + 1}` });
  });
  s.addText("Daily moves checked in our own data and against news reports (Korea Herald, Edaily, Korea Times for July 2026).",
    { x: 0.7, y: 6.45, w: 11.9, h: 0.35, fontSize: 11, color: C.text2, margin: 0, isTextBox: true, objectName: "timeline source" });
  s.addNotes(`(~1 min 15 s) Prices don't go up in a straight line. Here are five big shocks in our five years, and how much the market moved on that single day.

In June 2022 US stocks entered a bear market, which means 20 percent below their high. In August 2024 a currency trade in Japan unwound and KOSPI fell ${pct(-ev[1].kospi, 1)} in one day. In January 2025, news about the Chinese AI model DeepSeek knocked ${pct(-ev[2].nvda, 0)} off Nvidia in a day. In April 2025 came the US tariff shock.

The biggest one is in red: July 2026. On the 28th KOSPI fell ${pct(-ev[4].kospi, 1)}, people called it Black Tuesday, and three days later it jumped ${pct(ev[5].kospi, 1)}, the biggest one-day gain in its history. We checked these dates in our data and in news reports.`);

  // 13. Volatility
  s = content("03  How risky it was", "The biggest winners also swung the hardest");
  s.addChart(pres.charts.BAR, [
    { name: "Korea", labels: byVol.map((x) => x.name), values: byVol.map((x) => (x.market === "KR" ? Math.round(x.vol * 100) : 0)) },
    { name: "USA", labels: byVol.map((x) => x.name), values: byVol.map((x) => (x.market === "US" ? Math.round(x.vol * 100) : 0)) },
  ], {
    x: 0.6, y: 1.65, w: 8.2, h: 5.15, barDir: "col", barGrouping: "stacked", chartColors: ["111111", "111111"],
    title: `Volatility: typical yearly swing (%). S&P 500: ±${pct(K.spx.vol)}`, showValue: true, dataLabelPosition: "inEnd",
    dataLabelFormatCode: '"±"0"%";;;', valAxisLabelFormatCode: '0"%"', valAxisMinVal: 0, showLegend: true, legendPos: "b",
    barGapWidthPct: 45, ...chartText, catAxisLabelFontSize: 10, objectName: "volatility chart",
  });
  readBox(s, 9.2, 1.7, 3.5, 2.5, `Volatility ±${pct(byVol[0].vol)} means ${byVol[0].name}'s yearly return typically landed up to ${pct(byVol[0].vol)} above or below its average. Bigger number = bumpier ride.`);
  bigNumber(s, 9.2, 4.45, 3.5, `±${pct(K.eq.vol, 1)}`, "", `Our 9-stock portfolio: much calmer than most single stocks, close to the S&P 500 (±${pct(K.spx.vol, 1)})`, "port vol", C.accent1);
  s.addNotes(`(~1 min) Volatility measures how bumpy the ride is. Think of it as the typical yearly swing.

The two winners, SK Hynix and Nvidia, are also the two bumpiest, at about plus or minus ${pct(byVol[0].vol)} and ${pct(byVol[1].vol)}. The calmest stock, ${byVol[byVol.length - 1].name}, swings about ${pct(byVol[byVol.length - 1].vol)}.

Here is the interesting part, on the right: our portfolio only swings about ${pct(K.eq.vol, 1)}, close to the whole US market, even though most of its stocks swing 25 to 60 percent. The stocks don't all go down on the same days, so their bumps partly cancel out.`);

  // 14. Worst fall
  s = content("03  How risky it was", `At its worst, our portfolio was ${pct(-K.eq.mdd, 1)} below its peak`);
  const dd = [["Our portfolio", K.eq.mdd], ["S&P 500", K.spx.mdd], ["KOSPI", K.kospi.mdd], [best.name, best.mdd], [worst.name, worst.mdd]];
  s.addChart(pres.charts.BAR, [
    { name: "Our portfolio", labels: dd.map((x) => x[0]), values: dd.map((x, i) => (i === 0 ? Math.round(x[1] * 1000) / 10 : 0)) },
    { name: "Others", labels: dd.map((x) => x[0]), values: dd.map((x, i) => (i === 0 ? 0 : Math.round(x[1] * 1000) / 10)) },
  ], {
    x: 0.6, y: 1.65, w: 7.2, h: 5.15, barDir: "col", barGrouping: "stacked", chartColors: [RED, "111111"],
    title: "Worst fall from a high point to the next low (%)", showValue: true, dataLabelPosition: "inEnd",
    dataLabelFormatCode: '0.0"%";-0.0"%";;', valAxisLabelFormatCode: '0"%"', valAxisMaxVal: 0, showLegend: false, barGapWidthPct: 55,
    ...chartText, dataLabelColor: "FFFFFF", objectName: "worst fall chart",
  });
  box(s, 8.2, 1.7, 4.5, 2.75, "drawdown diagram box");
  s.addText("HOW TO READ THIS", { x: 8.4, y: 1.82, w: 4, h: 0.3, fontSize: 11, bold: true, color: C.accent1, margin: 0, isTextBox: true,
    objectName: "diagram label" });
  const pts = [[8.5, 3.7], [9.1, 3.2], [9.6, 2.45], [10.3, 3.85], [10.95, 3.3], [11.5, 2.65], [12.3, 2.3]];
  for (let i = 0; i < pts.length - 1; i++) {
    const [x1, y1] = pts[i], [x2, y2] = pts[i + 1];
    s.addShape(pres.shapes.LINE, { x: x1, y: Math.min(y1, y2), w: x2 - x1, h: Math.abs(y2 - y1), flipV: y2 < y1,
      line: { color: INK, width: 2 }, objectName: `diagram line ${i + 1}` });
  }
  s.addShape(pres.shapes.LINE, { x: 9.6, y: 2.45, w: 0.7, h: 0, line: { color: RED, width: 1, dashType: "dash" }, objectName: "peak level" });
  s.addShape(pres.shapes.LINE, { x: 10.3, y: 2.45, w: 0, h: 1.4, line: { color: RED, width: 2, endArrowType: "triangle" }, objectName: "fall arrow" });
  s.addText("high point", { x: 9.05, y: 2.1, w: 1.2, h: 0.3, fontSize: 11, color: C.text1, margin: 0, isTextBox: true, objectName: "peak label" });
  s.addText("worst fall", { x: 9.0, y: 3.25, w: 1.2, h: 0.3, align: "right", fontSize: 11, bold: true, color: C.accent1, margin: 0, isTextBox: true,
    objectName: "fall label" });
  bigNumber(s, 8.2, 4.7, 4.5, `${D.port_dd.peak} → ${D.port_dd.trough}`, "", `The portfolio fell ${pct(-K.eq.mdd, 1)} from its high, then fully recovered by ${D.port_dd.recovery}.`, "dd dates", C.text1, 28);
  s.addNotes(`(~1 min) Worst fall, or maximum drawdown, answers the scary question: if you bought at the worst possible moment, how much would you have lost on paper? The small drawing on the right shows the idea: we measure from a high point down to the next low.

Our portfolio's worst fall was ${pct(-K.eq.mdd, 1)}, between ${D.port_dd.peak} and ${D.port_dd.trough}. The S&P 500 fell ${pct(-K.spx.mdd, 1)}, so our higher returns came with deeper falls. Single stocks were much worse: SK Hynix fell ${pct(-best.mdd)} and Naver ${pct(-worst.mdd)}. The good news: the portfolio fully recovered by ${D.port_dd.recovery}. We wrote this drawdown calculation ourselves in Python, without a library shortcut.`);

  // 15. Correlation
  s = content("03  How risky it was", "Korean and US stocks rarely fall on the same day");
  box(s, 0.6, 1.75, 12.1, 2.6, "scale box");
  s.addText("Correlation scale: do two stocks move together?", { x: 0.85, y: 1.9, w: 8, h: 0.35, fontSize: 14, bold: true,
    color: C.text1, margin: 0, isTextBox: true, objectName: "scale title" });
  const sx0 = 1.2, sx1 = 12.0, sy = 3.45;
  s.addShape(pres.shapes.LINE, { x: sx0, y: sy, w: sx1 - sx0, h: 0, line: { color: INK, width: 2 }, objectName: "scale line" });
  [[0, "0 = no link"], [0.5, "0.5"], [1, "1 = always together"]].forEach(([v, l], i) => {
    const x = sx0 + v * (sx1 - sx0);
    s.addShape(pres.shapes.LINE, { x, y: sy - 0.1, w: 0, h: 0.2, line: { color: INK, width: 2 }, objectName: `scale tick ${i}` });
    s.addText(l, { x: Math.min(x - 1.1, 10.4), y: sy + 0.18, w: 2.2, h: 0.3, fontSize: 11, color: C.text2, align: i === 2 ? "right" : "center",
      margin: 0, isTextBox: true, objectName: `scale label ${i}` });
  });
  [[D.corr.kr_us, "Korea ↔ US", RED, 0], [D.corr.us, "Within the US", INK, 1], [D.corr.kr, "Within Korea", INK, 0]].forEach(([v, l, col, lift]) => {
    const x = sx0 + v * (sx1 - sx0);
    s.addShape(pres.shapes.OVAL, { x: x - 0.14, y: sy - 0.14, w: 0.28, h: 0.28, fill: { color: col }, line: { color: col },
      objectName: `marker ${l}` });
    s.addText(`${l}: ${v.toFixed(2)}`, { x: x - 0.15, y: sy - 0.6 - lift * 0.4, w: 2.4, h: 0.3, fontSize: 12, bold: true,
      color: col === RED ? C.accent1 : C.text1, margin: 0, isTextBox: true, objectName: `marker label ${l}` });
  });
  bigNumber(s, 0.6, 4.65, 3.9, D.corr.kr_us.toFixed(2), "", "Average correlation between a Korean and a US stock: almost no link", "corr big", C.accent1);
  readBox(s, 4.8, 4.65, 3.95, 1.55, "Different economies and investors, and time zones: Seoul closes before New York opens.", "why", "WHY?");
  readBox(s, 9.05, 4.65, 3.65, 1.55, "A bad day in New York is usually not a bad day in Seoul. That calms the mix.", "so what", "SO WHAT?");
  s.addNotes(`(~1 min) This is why the mix was calmer. Correlation tells you whether two stocks move together: 1 means always together, 0 means no link at all.

Korean stocks move with each other a bit, ${D.corr.kr.toFixed(2)}. US stocks too, ${D.corr.us.toFixed(2)}. But a Korean stock and a US stock: ${D.corr.kr_us.toFixed(2)}, basically no link on the same day.

Partly that's real, different economies and investors. Partly it's time zones: Seoul is closed when New York trades, so Korea reacts to US news a day later. For the client, it means a bad day in one market is usually not a bad day in the other, so holding both smooths the ride.`);

  // 16. Beta
  s = content("03  How risky it was", `Nvidia moves ${byBeta[0].beta.toFixed(1)}× as much as its market`);
  const bl = byBeta.map((x) => x.name);
  s.addChart([
    { type: pres.charts.BAR, data: [
      { name: "Moves more than the market", labels: bl, values: byBeta.map((x) => (x.beta > 1 ? x.beta : 0)) },
      { name: "Moves less than the market", labels: bl, values: byBeta.map((x) => (x.beta <= 1 ? x.beta : 0)) }],
      options: { barGrouping: "stacked", chartColors: [RED, "111111"], barGapWidthPct: 45 } },
    { type: pres.charts.LINE, data: [{ name: "Market = 1", labels: bl, values: bl.map(() => 1) }],
      options: { chartColors: [INK], lineSize: 1.5, lineDash: "dash", lineDataSymbol: "none", showValue: false } },
  ], {
    x: 0.6, y: 1.65, w: 8.2, h: 5.15, title: "Beta against each stock's home market (Korea: KOSPI, US: S&P 500)", showValue: true,
    dataLabelPosition: "inEnd", dataLabelFormatCode: '0.00;-0.00;;', valAxisMinVal: 0, showLegend: true,
    legendPos: "b", ...chartText, catAxisLabelFontSize: 10, dataLabelColor: "FFFFFF", objectName: "beta chart",
  });
  readBox(s, 9.2, 1.7, 3.5, 2.3, `Beta ${byBeta[0].beta.toFixed(2)}: on a day the S&P 500 rose 1%, Nvidia tended to rise about ${byBeta[0].beta.toFixed(1)}% (and fall the same way). Below 1 = calmer than the market.`);
  box(s, 9.2, 4.25, 3.5, 2.55, "beta method box");
  s.addText([
    { text: "OUR MODEL", options: { bold: true, fontSize: 11, color: C.accent1, breakLine: true } },
    { text: "Linear regression of daily returns (scikit-learn). Beta is the slope.", options: { breakLine: true } },
    { text: `Fair test: ${samsung.name} is ${samsung.beta.toFixed(2)} vs KOSPI but only ${samsung.beta_spx.toFixed(2)} vs the S&P 500, because the markets open at different hours.` },
  ], { x: 9.4, y: 4.4, w: 3.1, h: 2.3, fontSize: 12, color: C.text1, margin: 0, valign: "top", paraSpaceAfter: 6, isTextBox: true,
    objectName: "beta method" });
  s.addNotes(`(~1 min) Our required model is beta, estimated with linear regression in scikit-learn. Beta answers: when the market moves 1 percent, how much does this stock move?

Red bars move more than their market. Nvidia's beta is ${byBeta[0].beta.toFixed(2)}: when the S&P 500 went up 1 percent, Nvidia went up about ${byBeta[0].beta.toFixed(1)} percent on average, and the same on the way down. Black bars move less; Exxon is only ${byBeta[byBeta.length - 1].beta.toFixed(2)}.

One detail we are proud of: we measure Korean stocks against KOSPI, not the S&P 500. Against the S&P 500 on the same date, Samsung's beta looks like ${samsung.beta_spx.toFixed(2)}, which would wrongly suggest it's very safe. It's just that Seoul is closed when New York trades.`);

  // =========================================================================
  // 04 Dashboard and advice
  // =========================================================================
  pres.addSection({ title: "Our dashboard and advice" });
  divider("04", "Our dashboard and advice", "screen", "(~5 s) Part four: our dashboard, and what we would tell the client.");

  // 18. Dashboard
  s = content("04  Our dashboard and advice", "The client can test any mix in our dashboard");
  const dW = 8.2, dH = dW * 1350 / 2160;
  s.addImage({ path: path.join(__dirname, "dashboard_demo.png"), x: 0.6, y: 1.7, w: dW, h: dH,
    altText: "Screenshot of the Panthers Portfolio Dashboard", objectName: "dashboard screenshot" });
  s.addShape(pres.shapes.RECTANGLE, { x: 0.6, y: 1.7, w: dW, h: dH, fill: { type: "none" }, line: { color: LINE, width: 1 },
    objectName: "screenshot frame" });
  hatchHeader(s, 9.2, 1.7, 3.5, "Live demo in the browser", "demo");
  box(s, 9.2, 2.12, 3.5, 4.0, "demo box");
  ["Portfolio: pick “Korea only”", "Strategy: choose “Calm”", "Stocks view: one card per company",
    "Display: switch $ to ₩", "Live Market: today's moves", "Beta view: the regression line"].forEach((t, i) => {
    const y = 2.25 + i * 0.63;
    s.addText(String(i + 1).padStart(2, "0"), { x: 9.35, y, w: 0.55, h: 0.55, fontSize: 18, bold: true, color: C.accent1, margin: 0,
      valign: "middle", isTextBox: true, objectName: `step ${i + 1} number` });
    s.addText(t, { x: 9.9, y, w: 2.7, h: 0.6, fontSize: 13, color: C.text1, margin: 0, valign: "middle", isTextBox: true,
      objectName: `step ${i + 1} text` });
  });
  s.addText("panthers-portfolio-dashboard.streamlit.app", { x: 9.2, y: 6.3, w: 3.6, h: 0.35, fontSize: 12, bold: true,
    color: C.text1, margin: 0, isTextBox: true, hyperlink: { url: "https://panthers-portfolio-dashboard.streamlit.app/" },
    objectName: "dashboard link" });
  s.addNotes(`(~2 min, live demo) BEFORE RECORDING: open the link in a browser tab and wait for it to load; the free hosting sleeps after 12 hours without visitors.

Say: "Now let me show you our dashboard live." Switch to the browser tab.

This is our dashboard. We built it with Streamlit, and it runs on the same Python code as our report, so the numbers always match. On the overview, $10,000 became about $32,300, and every card compares the portfolio with the S&P 500. The client doesn't have to trust our nine stocks:
1. Side menu, Portfolio: pick "Korea only". Every number updates, and Korea alone was much bumpier.
2. Pick "All 9 stocks" again. Strategy: choose "Calm", which puts more money in calmer stocks. Risk goes down, growth goes down a little. Then set it back to "Equal".
3. Click the Stocks view: every company is a card with its best year, worst year and biggest fall.
4. Display: switch the currency to won, the same stocks from a Korean investor's view. Switch back to dollars.
5. Click Live Market at the top right: today's moves for all our stocks.
6. Click the Beta view: the regression line behind our beta numbers.

Switch back to the slides: "Now, what would we tell the client?"`);

  // 19. Recommendations
  s = content("04  Our dashboard and advice", "Our advice to the client, in four points");
  const recs = [
    ["Mix both markets", `Korea only: ±${pct(D.only.kr_vol)} swings. US only: ±${pct(D.only.us_vol)}. The mix: ±${pct(K.eq.vol)}, and it grew faster (${pct(K.eq.cagr, 1)} a year).`],
    ["Careful client? Use “Calm”", `Putting more money in calmer stocks cuts swings to ±${pct(K.iv.vol, 1)} and the worst fall to ${pct(-K.iv.mdd, 1)}, for ${((K.eq.cagr - K.iv.cagr) * 100).toFixed(1)} points less growth a year.`],
    ["Limit the riskiest stock", `Moving 20% from ${D.shift.from} to ${D.shift.to} cuts swings to ±${pct(D.shift.vol, 1)}. Growth would have been ${pct(D.shift.cagr, 1)} instead of ${pct(K.eq.cagr, 1)}.`],
    ["Know your high-beta names", `${byBeta[0].name} (beta ${byBeta[0].beta.toFixed(2)}) magnifies market moves; ${byBeta[byBeta.length - 1].name} (beta ${byBeta[byBeta.length - 1].beta.toFixed(2)}) softens them.`],
  ];
  recs.forEach(([h, b], i) => {
    const x = 0.6 + (i % 2) * 6.15, y = 1.7 + Math.floor(i / 2) * 2.45;
    hatchHeader(s, x, y, 5.95, `${String(i + 1).padStart(2, "0")}  ${h}`, `rec ${i + 1}`);
    box(s, x, y + 0.42, 5.95, 1.75, `rec ${i + 1} box`);
    s.addText(b, { x: x + 0.25, y: y + 0.6, w: 5.45, h: 1.45, fontSize: 15, color: C.text1, margin: 0, valign: "top", isTextBox: true,
      objectName: `rec ${i + 1} text` });
  });
  s.addText("Based on the past five years only, daily rebalancing, no fees. Past results don't guarantee future ones. Not investment advice.",
    { x: 0.6, y: 6.6, w: 12.1, h: 0.3, fontSize: 10, italic: true, color: C.text2, margin: 0, isTextBox: true, objectName: "disclaimer" });
  s.addNotes(`(~1 min) Our four pieces of advice, each backed by a number.

One: mix both markets. Korea alone swung about ${pct(D.only.kr_vol)} a year, the US alone ${pct(D.only.us_vol)}, the mix only ${pct(K.eq.vol)}, and it grew faster.

Two: for a careful client, use the "Calm" weighting. Swings drop to ${pct(K.iv.vol, 1)} and the worst fall to ${pct(-K.iv.mdd, 1)}, for about ${((K.eq.cagr - K.iv.cagr) * 100).toFixed(1)} points less growth per year.

Three: limit the riskiest stock. To be honest, in hindsight this would have cost growth, because SK Hynix was also the best performer. That's the trade-off between risk and return.

Four: know which stocks magnify the market, like Nvidia. And of course, past results don't guarantee the future.`);

  // 20. Closing
  s = pres.addSlide({ masterName: "DIVIDER", sectionTitle: "Our dashboard and advice" });
  s.addText("Our answer", { x: 0.9, y: 0.95, w: 8, h: 0.8, fontSize: 34, bold: true, color: C.text1, margin: 0, isTextBox: true,
    objectName: "closing title" });
  [[`$1,000 in a 9-stock Korea + US mix became ${usd(K.eq.k1000)}`, `about twice the S&P 500 (${usd(K.spx.k1000)}), growing ${pct(K.eq.cagr, 1)} a year`],
    ["US tech beat Korean tech", `${usd(D.tech.us)} vs ${usd(D.tech.kr)} from $1,000, but the stars were single chip stocks`],
    [`The price: a ${pct(-K.eq.mdd)} fall at the worst point`, "and shocks like July 2026. Mixing markets made the ride smoother."]]
    .forEach(([a, b], i) => {
      const y = 2.0 + i * 1.2;
      s.addText(String(i + 1).padStart(2, "0"), { x: 0.9, y, w: 0.8, h: 0.9, fontSize: 28, bold: true, color: C.accent1, margin: 0,
        valign: "top", isTextBox: true, objectName: `answer ${i + 1} number` });
      s.addText([{ text: a, options: { bold: true, fontSize: 20, breakLine: true } }, { text: b, options: { fontSize: 15, color: C.text2 } }],
        { x: 1.8, y, w: 7.0, h: 1.0, color: C.text1, margin: 0, valign: "top", isTextBox: true, objectName: `answer ${i + 1} text` });
    });
  s.addText("Thank you for watching", { x: 0.9, y: 5.75, w: 6, h: 0.6, fontSize: 24, bold: true, color: C.text1, margin: 0, isTextBox: true,
    objectName: "questions" });
  s.addText([
    { text: "Dashboard: panthers-portfolio-dashboard.streamlit.app", options: { breakLine: true, hyperlink: { url: "https://panthers-portfolio-dashboard.streamlit.app/" } } },
    { text: "Code: github.com/aqlliev/portfolio-dashboard", options: { hyperlink: { url: "https://github.com/aqlliev/portfolio-dashboard" } } },
  ], { x: 0.9, y: 6.3, w: 7, h: 0.6, fontSize: 11, color: C.text1, margin: 0, isTextBox: true, objectName: "links" });
  s.addImage({ data: ART.cover, x: 8.6, y: 2.3, w: 4.2, h: 4.2 * 930 / 1350, altText: "Line drawing of a Korean and a US building next to a rising chart",
    objectName: "closing illustration" });
  s.addNotes(`(~45 s) So, our answer to the client. One: $1,000 in a mix of nine Korean and US stocks became ${usd(K.eq.k1000)}, about twice the S&P 500. Two: US tech beat Korean tech, but the real stars were single chip stocks, which is risky to bet on. Three: the price was a ${pct(-K.eq.mdd)} fall at the worst point and shocks like July 2026, and mixing two markets that rarely fall together made it smoother.

Our limits: this is a US-dollar view, we picked famous stocks with hindsight, five years is one cycle, and we ignored fees and taxes. Thank you for watching.`);

  await pres.writeFile({ fileName: OUT });
  const { applyTheme } = require(path.join(__dirname, "apply_theme.js"));
  await applyTheme(OUT, THEME);
  console.log("wrote", OUT);
})().catch((e) => { console.error(e); process.exit(1); });
