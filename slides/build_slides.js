/*
 * build_slides.js - builds slides/slides.pptx (12-minute talk, speaker notes included).
 *
 *   python slides/export_slide_data.py   # numbers from analysis.py -> slides/slide_data.json
 *   node slides/build_slides.js          # this script -> slides/slides.pptx
 *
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
const md = require("react-icons/md");

const D = JSON.parse(fs.readFileSync(path.join(__dirname, "slide_data.json"), "utf8"));
const FIG = path.join(__dirname, "..", "report", "figures");
const OUT = path.join(__dirname, "slides.pptx");

// ---------------------------------------------------------------------------
// Theme: same colour jobs as the dashboard (blue = portfolio, grey = benchmark,
// aqua = Korea, orange = USA, green/red = gain/loss)
// ---------------------------------------------------------------------------
const THEME = {
  name: "Panthers",
  headFontFace: "Arial",
  bodyFontFace: "Arial",
  colors: {
    dk1: "18181B", lt1: "FFFFFF", dk2: "52525B", lt2: "F5F5F4",
    accent1: "257DE0", accent2: "00A888", accent3: "F47230", accent4: "6B7280",
    accent5: "0A9F22", accent6: "DC3C3D", hlink: "257DE0", folHlink: "7E22CE",
  },
};
const HEX = { blue: "257DE0", aqua: "00A888", orange: "F47230", grey: "6B7280", ink: "18181B",
  muted: "52525B", line: "E7E5E4", soft: "F5F5F4", green: "0A9F22", red: "DC3C3D" };

const pct = (x, d = 0) => `${(x * 100).toFixed(d)}%`;
const spct = (x, d = 0) => `${x >= 0 ? "+" : ""}${(x * 100).toFixed(d)}%`;
const usd = (x) => `$${Math.round(x).toLocaleString("en-US")}`;
const K = D.kpi;

async function icon(Comp, color) {
  const svg = ReactDOMServer.renderToStaticMarkup(React.createElement(Comp, { color: `#${color}`, size: 256 }));
  const png = await sharp(Buffer.from(svg)).resize(256, 256).png().toBuffer();
  return "image/png;base64," + png.toString("base64");
}

async function imgSize(file) {
  const m = await sharp(file).metadata();
  return { w: m.width, h: m.height };
}

(async () => {
  const pres = new pptxgen();
  pres.layout = "LAYOUT_WIDE";                       // 13.33 x 7.5 in
  pres.author = "Team 6, Python Panthers";
  pres.company = "Sejong University";
  pres.title = "Korea vs US tech since COVID";
  pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
  const C = pres.SchemeColor;

  // ---------------- Layouts (frames) ----------------
  const footer = [
    { text: { text: "Team 6 · Python Panthers  |  Korea vs US tech since COVID",
      options: { x: 0.6, y: 7.0, w: 8, h: 0.3, fontSize: 10, color: C.text2 } } },
  ];
  pres.defineSlideMaster({
    title: "TITLE_DARK",
    background: { color: "18181B" },
    objects: [],
    slideNumber: { x: 12.2, y: 7.0, w: 0.6, h: 0.3, fontSize: 10, color: "A1A1AA" },
  });
  pres.defineSlideMaster({
    title: "CONTENT",
    background: { color: "FFFFFF" },
    margin: [0.4, 0.6, 0.6, 0.6],
    objects: [
      ...footer,
      { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.35, w: 12.1, h: 0.85,
        fontSize: 34, bold: true, color: C.text1, align: "left", valign: "middle", margin: 0 }, text: "" } },
    ],
    slideNumber: { x: 12.2, y: 7.0, w: 0.6, h: 0.3, fontSize: 10, color: C.text2 },
  });

  // ---------------- Reusable pieces ----------------
  const ICON = {};
  for (const [k, comp, col] of [
    ["savings", md.MdSavings, HEX.blue], ["trend", md.MdTrendingUp, HEX.blue], ["balance", md.MdBalance, HEX.blue],
    ["down", md.MdTrendingDown, HEX.red], ["data", md.MdStorage, HEX.blue], ["clean", md.MdCleaningServices, HEX.aqua],
    ["fx", md.MdCurrencyExchange, HEX.orange], ["hub", md.MdHub, HEX.aqua], ["speed", md.MdSpeed, HEX.orange],
    ["bulb", md.MdLightbulb, "F2A600"], ["warn", md.MdWarningAmber, HEX.red], ["public", md.MdPublic, HEX.aqua],
    ["waves", md.MdWaves, HEX.orange], ["shield", md.MdShield, HEX.blue], ["split", md.MdCallSplit, HEX.aqua],
    ["bolt", md.MdBolt, HEX.orange], ["touch", md.MdTouchApp, HEX.blue], ["quote", md.MdFormatQuote, HEX.blue],
    ["code", md.MdCode, HEX.muted], ["link", md.MdLink, "93C5FD"],
  ]) ICON[k] = await icon(comp, col);

  function card(slide, x, y, w, h, name, fill = C.background2) {
    slide.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.12, fill: { color: fill },
      line: { color: "E7E5E4", width: 0.75 }, objectName: name });
  }
  function iconDot(slide, x, y, key, name, size = 0.5) {
    slide.addShape(pres.shapes.OVAL, { x, y, w: size, h: size, fill: { color: C.background1 },
      line: { color: "E7E5E4", width: 0.75 }, objectName: `${name} circle` });
    const pad = size * 0.2;
    slide.addImage({ data: ICON[key], x: x + pad, y: y + pad, w: size - 2 * pad, h: size - 2 * pad,
      altText: name, objectName: `${name} icon` });
  }
  function stat(slide, x, y, w, h, key, value, label, sub, name) {
    card(slide, x, y, w, h, `${name} card`);
    iconDot(slide, x + 0.25, y + 0.25, key, name);
    slide.addText(value, { x: x + 0.25, y: y + 0.85, w: w - 0.5, h: 0.75, fontSize: 32, bold: true,
      color: C.text1, margin: 0, isTextBox: true, objectName: `${name} value` });
    slide.addText(label, { x: x + 0.25, y: y + 1.6, w: w - 0.5, h: 0.4, fontSize: 14, color: C.text1,
      margin: 0, isTextBox: true, objectName: `${name} label` });
    if (sub) slide.addText(sub, { x: x + 0.25, y: y + 1.98, w: w - 0.5, h: 0.35, fontSize: 12, color: C.text2,
      margin: 0, isTextBox: true, objectName: `${name} sub` });
  }
  const chartText = { catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt", dataLabelFontFace: "+mn-lt",
    legendFontFace: "+mn-lt", titleFontFace: "+mn-lt", catAxisLabelColor: "52525B", valAxisLabelColor: "52525B",
    catAxisLabelFontSize: 11, valAxisLabelFontSize: 11, dataLabelFontSize: 11, legendFontSize: 11,
    valGridLine: { color: "E7E5E4", size: 0.75 }, catGridLine: { style: "none" }, titleColor: "18181B",
    titleFontSize: 13, showTitle: true };

  // Split one list into two series (Korea / USA) so each bar takes its market's colour.
  function byMarket(values) {
    return [
      { name: "Korea", labels: D.stocks.map((s) => s.name), values: D.stocks.map((s, i) => (s.market === "KR" ? values[i] : 0)) },
      { name: "USA", labels: D.stocks.map((s) => s.name), values: D.stocks.map((s, i) => (s.market === "US" ? values[i] : 0)) },
    ];
  }

  const best = D.stocks[0], worst = D.stocks[D.stocks.length - 1];
  const byVol = [...D.stocks].sort((a, b) => b.vol - a.vol);
  const volRange = `${Math.round(byVol[byVol.length - 1].vol * 100)}-${pct(byVol[0].vol)}`;
  const byBeta = [...D.stocks].sort((a, b) => b.beta - a.beta);
  const samsung = D.stocks.find((s) => s.ticker === "005930.KS");
  const beatCount = D.stocks.filter((s) => s.total > (s.market === "KR" ? K.kospi.k1000 : K.spx.k1000) / 1000 - 1).length;

  // =========================================================================
  // 1. Title
  // =========================================================================
  pres.addSection({ title: "Introduction" });
  let s = pres.addSlide({ masterName: "TITLE_DARK", sectionTitle: "Introduction" });
  s.addText("PROGRAMMING FOR BUSINESS ANALYTICS  ·  TEAM 6, PYTHON PANTHERS", { x: 0.8, y: 0.9, w: 11, h: 0.4,
    fontSize: 13, bold: true, color: "93C5FD", charSpacing: 2, margin: 0, isTextBox: true, objectName: "kicker" });
  s.addText("Korea vs US tech since COVID", { x: 0.8, y: 1.6, w: 8.2, h: 1.9, fontSize: 48, bold: true,
    color: "FFFFFF", margin: 0, valign: "top", isTextBox: true, objectName: "deck title" });
  s.addText("What would a 5-year portfolio have done?", { x: 0.8, y: 3.55, w: 8.2, h: 0.6, fontSize: 24,
    color: "D4D4D8", margin: 0, isTextBox: true, objectName: "deck subtitle" });
  s.addText([
    { text: "Qodiriy Aqlliev  ·  Diyorbek Davlatov  ·  Saidakhror Saidkamolov", options: { breakLine: true } },
    { text: `Instructor Otabek Juraev  ·  Data: Yahoo Finance, ${D.period.start} to ${D.period.end}` },
  ], { x: 0.8, y: 5.4, w: 8.5, h: 0.9, fontSize: 14, color: "A1A1AA", margin: 0, paraSpaceAfter: 4,
    isTextBox: true, objectName: "team" });
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 9.3, y: 1.6, w: 3.3, h: 3.0, rectRadius: 0.15,
    fill: { color: "27272A" }, line: { color: "3F3F46", width: 0.75 }, objectName: "headline card" });
  s.addText("$1,000 became", { x: 9.6, y: 1.9, w: 2.8, h: 0.4, fontSize: 14, color: "A1A1AA", margin: 0,
    isTextBox: true, objectName: "headline label" });
  s.addText(usd(K.eq.k1000), { x: 9.6, y: 2.35, w: 2.8, h: 0.9, fontSize: 44, bold: true, color: "60A5FA",
    margin: 0, isTextBox: true, objectName: "headline value" });
  s.addText(`in our 9-stock portfolio\nvs ${usd(K.spx.k1000)} in the S&P 500`, { x: 9.6, y: 3.3, w: 2.8, h: 0.9,
    fontSize: 13, color: "D4D4D8", margin: 0, isTextBox: true, objectName: "headline sub" });
  s.addNotes(`(~45 s) Good morning. We are Team 6, the Python Panthers. Our project answers one question a real client could ask an investment advisor: if I had put money into Korean and US tech stocks five years ago, right after COVID, what would have happened?

Spoiler on the right: one thousand dollars in our nine-stock portfolio became ${usd(K.eq.k1000)}. The same money in the S&P 500 became ${usd(K.spx.k1000)}. In the next eleven minutes we show how we got that number, how risky the ride was, and what we would tell the client. All figures are in US dollars, from Yahoo Finance daily prices.`);

  // =========================================================================
  // 2. Question and answer
  // =========================================================================
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Introduction" });
  s.addText("Our answer: the mix beat the market", { placeholder: "title" });
  card(s, 0.6, 1.55, 5.2, 4.9, "client question card", C.background2);
  iconDot(s, 0.9, 1.85, "quote", "quote");
  s.addText("“If I had put money into a mix of Korean and US stocks five years ago, how would it have done, and how risky was it?”",
    { x: 0.9, y: 2.55, w: 4.6, h: 2.2, fontSize: 20, italic: true, color: C.text1, margin: 0, valign: "top",
      isTextBox: true, objectName: "client quote" });
  s.addText("Us: junior analysts at an advisory firm. 9 stocks, 3 sectors, 2 markets, benchmarked against the S&P 500 and KOSPI.",
    { x: 0.9, y: 4.95, w: 4.6, h: 1.2, fontSize: 14, color: C.text2, margin: 0, valign: "top",
      isTextBox: true, objectName: "our role" });
  const gx = 6.2, gw = 3.15, gh = 2.35, gap = 0.2;
  stat(s, gx, 1.55, gw, gh, "savings", usd(K.eq.k1000), "what $1,000 became", `S&P 500: ${usd(K.spx.k1000)}`, "money");
  stat(s, gx + gw + gap, 1.55, gw, gh, "trend", pct(K.eq.cagr, 1), "growth per year", `S&P 500: ${pct(K.spx.cagr, 1)}`, "cagr");
  stat(s, gx, 1.55 + gh + gap, gw, gh, "balance", K.eq.sharpe.toFixed(2), "Sharpe ratio", `S&P 500: ${K.spx.sharpe.toFixed(2)}`, "sharpe");
  stat(s, gx + gw + gap, 1.55 + gh + gap, gw, gh, "down", pct(K.eq.mdd, 1), "worst fall", `S&P 500: ${pct(K.spx.mdd, 1)}`, "drawdown");
  s.addNotes(`(~1 min) The client's question is on the left. We played junior analysts at an advisory firm and picked a story: Korean tech, meaning Samsung, SK Hynix and Naver, against US tech, meaning Apple, Nvidia and Microsoft. We added KB Financial, JPMorgan and Exxon so we cover three sectors.

The answer is on the right. An equal-weight portfolio of all nine stocks grew ${pct(K.eq.cagr, 1)} a year, against ${pct(K.spx.cagr, 1)} for the S&P 500. The Sharpe ratio, which is return per unit of risk, was ${K.eq.sharpe.toFixed(2)} against ${K.spx.sharpe.toFixed(2)}. But notice the bottom right: at its worst the portfolio was down ${pct(-K.eq.mdd, 0)}. Higher reward came with a deeper fall than the index.`);

  // =========================================================================
  // 3. Data and method
  // =========================================================================
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Introduction" });
  s.addText("Data and method", { placeholder: "title" });
  const cols = [
    ["data", "Data", [`9 stocks + 2 indices from Yahoo Finance (yfinance)`, `${D.period.days.toLocaleString()} trading days, ${D.period.start.slice(0, 7)} to ${D.period.end.slice(0, 7)}`,
      "Saved to CSV, so everything runs offline"]],
    ["clean", "Cleaning", [`${D.clean_steps} logged steps: dtypes, duplicates, holidays, gaps`, "Korean and US calendars aligned",
      `${D.outliers} moves above 25% checked and kept (whole market moved)`]],
    ["fx", "One currency", [`All returns in US dollars`, `Korean prices ÷ daily USD/KRW (${D.period.fx_start.toLocaleString()} → ${D.period.fx_end.toLocaleString()} won)`,
      `Risk-free rate ${pct(D.risk_free)}, daily rebalancing, no fees`]],
  ];
  cols.forEach(([ic, head, lines], i) => {
    const x = 0.6 + i * 4.1;
    card(s, x, 1.55, 3.9, 3.55, `${head} card`);
    iconDot(s, x + 0.3, 1.85, ic, head, 0.6);
    s.addText(head, { x: x + 0.3, y: 2.6, w: 3.3, h: 0.5, fontSize: 22, bold: true, color: C.text1, margin: 0,
      isTextBox: true, objectName: `${head} heading` });
    s.addText(lines.map((t, j) => ({ text: t, options: { bullet: true, breakLine: j < lines.length - 1 } })),
      { x: x + 0.3, y: 3.2, w: 3.35, h: 1.8, fontSize: 15, color: C.text1, margin: 0, valign: "top",
        paraSpaceAfter: 10, isTextBox: true, objectName: `${head} points` });
  });
  card(s, 0.6, 5.3, 12.1, 1.2, "universe card");
  s.addText([
    { text: "Korea  ", options: { bold: true, color: C.accent2 } },
    { text: "Samsung Electronics · SK Hynix · Naver · KB Financial", options: { color: C.text1, breakLine: true } },
    { text: "USA  ", options: { bold: true, color: C.accent3 } },
    { text: "Apple · Nvidia · Microsoft · JPMorgan Chase · Exxon Mobil      ", options: { color: C.text1 } },
    { text: "Benchmarks  ", options: { bold: true, color: C.accent4 } },
    { text: "S&P 500 · KOSPI", options: { color: C.text1 } },
  ], { x: 0.9, y: 5.4, w: 11.6, h: 1.0, fontSize: 15, margin: 0, valign: "middle", paraSpaceAfter: 4,
    isTextBox: true, objectName: "universe" });
  s.addNotes(`(~1 min) Quickly on data. We downloaded five years of daily prices for nine stocks and two indices with yfinance and saved them to CSV, so the notebook and the app still work if the download fails.

Korean and US markets have different holidays, so cleaning was real work: ${D.clean_steps} logged steps, each with a reason and the row count before and after. Three daily moves were bigger than 25 percent. We checked them: the whole market moved those days, so they are real and we kept them.

Last point, currency. To compare Korean and US stocks fairly we put everything in US dollars, using the daily won-dollar rate. Beta is the one exception: there we use local currency so exchange-rate noise doesn't blur the market link.`);

  // =========================================================================
  // 4. Q1 performance
  // =========================================================================
  pres.addSection({ title: "Analysis" });
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Analysis" });
  s.addText("Q1 · SK Hynix and Nvidia carried the five years", { placeholder: "title" });
  s.addChart(pres.charts.BAR, byMarket(D.stocks.map((x) => Math.round(x.total * 100))), {
    x: 0.6, y: 1.45, w: 7.6, h: 5.3, barDir: "bar", barGrouping: "stacked", chartColors: [HEX.aqua, HEX.orange],
    title: "Total return over 5 years (%, US dollars)", showValue: true, dataLabelPosition: "inEnd",
    dataLabelColor: "FFFFFF", dataLabelFormatCode: '0"%";-0"%";;', valAxisLabelFormatCode: '0"%"',
    catAxisOrientation: "maxMin", catAxisLabelPos: "low", valAxisMinVal: -100, showLegend: true, legendPos: "b", barGapWidthPct: 45,
    ...chartText, objectName: "total return chart",
  });
  card(s, 8.6, 1.55, 4.1, 2.45, "tech card");
  s.addText("Korea tech vs US tech", { x: 8.9, y: 1.75, w: 3.6, h: 0.4, fontSize: 15, bold: true, color: C.text1,
    margin: 0, isTextBox: true, objectName: "tech heading" });
  s.addText([
    { text: `${usd(D.tech.kr)}  `, options: { bold: true, color: C.accent2, fontSize: 26 } },
    { text: "Korea tech basket", options: { color: C.text2, fontSize: 14, breakLine: true } },
    { text: `${usd(D.tech.us)}  `, options: { bold: true, color: C.accent3, fontSize: 26 } },
    { text: "US tech basket", options: { color: C.text2, fontSize: 14 } },
  ], { x: 8.9, y: 2.2, w: 3.6, h: 1.2, margin: 0, isTextBox: true, objectName: "tech values" });
  s.addText("from $1,000 each, equal weights", { x: 8.9, y: 3.45, w: 3.6, h: 0.35, fontSize: 12, color: C.text2,
    margin: 0, isTextBox: true, objectName: "tech note" });
  card(s, 8.6, 4.2, 4.1, 2.3, "spread card");
  iconDot(s, 8.9, 4.45, "split", "spread");
  s.addText(`Huge spread inside Korea: ${best.name} ${spct(best.total)}, ${worst.name} ${spct(worst.total)}. ${beatCount} of 9 stocks beat their home index.`,
    { x: 8.9, y: 5.05, w: 3.6, h: 1.3, fontSize: 14, color: C.text1, margin: 0, valign: "top", isTextBox: true,
      objectName: "spread text" });
  s.addNotes(`(~1 min) Question one: performance. Each bar is one stock's total return over five years in dollars, aqua for Korea, orange for the US.

Two names did most of the work: SK Hynix ${spct(best.total)} and Nvidia ${spct(D.stocks[1].total)}, both riding the AI chip boom. At the bottom, Naver lost ${pct(-worst.total)}.

Our headline comparison is on the right. A thousand dollars split equally across the three Korean tech stocks became ${usd(D.tech.kr)}; across the three US tech stocks, ${usd(D.tech.us)}. So US tech won. But look at the spread inside Korea, from plus ${pct(best.total)} to minus ${pct(-worst.total)}. That spread is the first argument for not betting on a single stock.`);

  // =========================================================================
  // 5. Q2 volatility
  // =========================================================================
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Analysis" });
  s.addText("Q2 · The big winners swung the hardest", { placeholder: "title" });
  s.addChart(pres.charts.BAR, [
    { name: "Korea", labels: byVol.map((x) => x.name), values: byVol.map((x) => (x.market === "KR" ? Math.round(x.vol * 100) : 0)) },
    { name: "USA", labels: byVol.map((x) => x.name), values: byVol.map((x) => (x.market === "US" ? Math.round(x.vol * 100) : 0)) },
  ], {
    x: 0.6, y: 1.45, w: 7.6, h: 5.3, barDir: "bar", barGrouping: "stacked", chartColors: [HEX.aqua, HEX.orange],
    title: `Annual volatility (%). S&P 500: ${pct(K.spx.vol)}`, showValue: true, dataLabelPosition: "inEnd",
    dataLabelColor: "FFFFFF", dataLabelFormatCode: '0"%";-0"%";;', valAxisLabelFormatCode: '0"%"',
    catAxisOrientation: "maxMin", valAxisMinVal: 0, showLegend: true, legendPos: "b", barGapWidthPct: 45,
    ...chartText, objectName: "volatility chart",
  });
  stat(s, 8.6, 1.55, 4.1, 2.35, "waves", pct(byVol[0].vol), `${byVol[0].name}: most volatile`,
    `worst fall ${pct(byVol[0].mdd)} from its peak`, "most volatile");
  card(s, 8.6, 4.1, 4.1, 2.4, "drawdown code card");
  s.addText("Max drawdown: our own function", { x: 8.9, y: 4.25, w: 3.6, h: 0.4, fontSize: 14, bold: true,
    color: C.text1, margin: 0, isTextBox: true, objectName: "code heading" });
  s.addText("peak = values[0]; worst = 0\nfor v in values:\n    peak = max(peak, v)\n    worst = min(worst, v/peak - 1)",
    { x: 8.9, y: 4.7, w: 3.6, h: 1.25, fontFace: "Courier New", fontSize: 12, color: C.text1, margin: 0,
      valign: "top", isTextBox: true, objectName: "code" });
  s.addText("No library shortcut, one pass through the data", { x: 8.9, y: 6.0, w: 3.6, h: 0.35, fontSize: 12,
    color: C.text2, margin: 0, isTextBox: true, objectName: "code note" });
  s.addNotes(`(~1 min) Question two: risk. Volatility is how much a stock swings in a typical year. The S&P 500 swung about ${pct(K.spx.vol)}.

The two winners from the last slide are also the most volatile: SK Hynix ${pct(byVol[0].vol)} a year, Nvidia ${pct(byVol[1].vol)}. SK Hynix at one point fell ${pct(-byVol[0].mdd)} from its peak. An investor who bought at the top had to sit through that.

Max drawdown is the largest fall from a previous peak. We wrote that function ourselves, shown simplified on the right: walk through the prices once, remember the highest value so far, and keep the deepest drop below it. The calmest stock was ${byVol[byVol.length - 1].name} at ${pct(byVol[byVol.length - 1].vol)}.`);

  // =========================================================================
  // 6. Q3 correlation
  // =========================================================================
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Analysis" });
  s.addText("Q3 · Korea and the US rarely fall together", { placeholder: "title" });
  const hm = await imgSize(path.join(FIG, "08_correlation_heatmap.png"));
  const hmH = 5.3, hmW = hmH * hm.w / hm.h;
  s.addImage({ path: path.join(FIG, "08_correlation_heatmap.png"), x: 0.6, y: 1.45, w: hmW, h: hmH,
    altText: "Correlation heatmap of daily returns for the nine stocks", objectName: "correlation heatmap" });
  const cx = 0.6 + hmW + 0.4, cw = 12.7 - cx;
  [["public", D.corr.kr.toFixed(2), "within Korea", HEX.aqua], ["public", D.corr.us.toFixed(2), "within the US", HEX.orange],
    ["hub", D.corr.kr_us.toFixed(2), "Korea ↔ US", HEX.blue]].forEach(([ic, v, lbl], i) => {
    const y = 1.55 + i * 1.25;
    card(s, cx, y, cw, 1.1, `corr ${lbl} card`);
    iconDot(s, cx + 0.25, y + 0.3, ic, `corr ${lbl}`);
    s.addText(v, { x: cx + 0.95, y: y + 0.15, w: 1.6, h: 0.8, fontSize: 30, bold: true, color: C.text1, margin: 0,
      valign: "middle", isTextBox: true, objectName: `corr ${lbl} value` });
    s.addText(`average correlation ${lbl}`, { x: cx + 2.6, y: y + 0.15, w: cw - 2.8, h: 0.8, fontSize: 14,
      color: C.text2, margin: 0, valign: "middle", isTextBox: true, objectName: `corr ${lbl} label` });
  });
  s.addText("Part of it is real (different economies and investors), part is time zones: Seoul closes before New York opens.",
    { x: cx, y: 5.4, w: cw, h: 1.1, fontSize: 14, color: C.text1, margin: 0, valign: "top", isTextBox: true,
      objectName: "time zone note" });
  s.addNotes(`(~1 min) Question three: do these stocks move together? Correlation runs from minus one to plus one. For diversification we want low numbers.

Korean stocks move with each other, average ${D.corr.kr.toFixed(2)}. US stocks with each other, ${D.corr.us.toFixed(2)}. But between Korea and the US the average is just ${D.corr.kr_us.toFixed(2)}, basically zero on the same day.

Part of that is real: different economies and investors. Part is time zones. Seoul closes before New York opens, so Korea reacts to US news a day later. Either way, for the client it means a bad day in New York is usually not a bad day in Seoul, and that is what makes the mix smoother.`);

  // =========================================================================
  // 7. Q4 money chart
  // =========================================================================
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Analysis" });
  s.addText(`Q4 · $1,000 became ${usd(K.eq.k1000)}`, { placeholder: "title" });
  s.addChart(pres.charts.LINE, [
    { name: "Equal-weight portfolio", labels: D.money_labels, values: D.money["Equal-weight portfolio"] },
    { name: "S&P 500", labels: D.money_labels, values: D.money["S&P 500"] },
    { name: "KOSPI", labels: D.money_labels, values: D.money["KOSPI"] },
  ], {
    x: 0.6, y: 1.45, w: 7.5, h: 5.3, chartColors: [HEX.blue, HEX.grey, HEX.aqua], lineSize: 2, lineDataSymbol: "none",
    title: "Value of $1,000 invested in Nov 2021 (US dollars, month-end)", valAxisLabelFormatCode: '"$"#,##0',
    showLegend: true, legendPos: "b", catAxisLabelFrequency: 12, ...chartText, objectName: "money chart",
  });
  const rows = [["", "Return/yr", "Volatility", "Sharpe"],
    ["Equal weight", pct(K.eq.cagr, 1), pct(K.eq.vol, 1), K.eq.sharpe.toFixed(2)],
    ["Inverse vol.", pct(K.iv.cagr, 1), pct(K.iv.vol, 1), K.iv.sharpe.toFixed(2)],
    ["S&P 500", pct(K.spx.cagr, 1), pct(K.spx.vol, 1), K.spx.sharpe.toFixed(2)],
    ["KOSPI", pct(K.kospi.cagr, 1), pct(K.kospi.vol, 1), K.kospi.sharpe.toFixed(2)]];
  s.addTable(rows.map((r, i) => r.map((c, j) => ({ text: c, options: {
    bold: i === 0 || j === 0, color: i === 0 ? C.text2 : C.text1, fontSize: 13,
    fill: { color: i === 1 ? "EFF6FF" : "FFFFFF" }, align: j === 0 ? "left" : "right" } }))), {
    x: 8.4, y: 1.6, w: 4.3, colW: [1.45, 1.0, 1.0, 0.85], rowH: 0.48, margin: [0, 0.05, 0, 0.05],
    border: { type: "solid", pt: 0.75, color: "E7E5E4" }, objectName: "kpi table" });
  card(s, 8.4, 4.35, 4.3, 2.15, "diversification card");
  iconDot(s, 8.65, 4.6, "shield", "diversification");
  s.addText(`Single stocks swung ${volRange} a year, but the mix swung only ${pct(K.eq.vol, 1)}, close to the S&P 500.`,
    { x: 8.65, y: 5.2, w: 3.85, h: 1.15, fontSize: 14, color: C.text1, margin: 0, valign: "top", isTextBox: true,
      objectName: "diversification text" });
  s.addNotes(`(~1 min 15 s) Question four, the money chart. The blue line is one thousand dollars in our equal-weight portfolio, rebalanced daily. Grey is the S&P 500, aqua is KOSPI, all in dollars.

We end at ${usd(K.eq.k1000)}, versus ${usd(K.spx.k1000)} for the S&P 500 and ${usd(K.kospi.k1000)} for KOSPI. You can also see the cost: the big dip in 2022 and the sharp swings in 2026.

The table compares our second weighting rule, inverse volatility, which gives calmer stocks more money. It earns a bit less, ${pct(K.iv.cagr, 1)} a year, with lower volatility, ${pct(K.iv.vol, 1)}, and a slightly better Sharpe of ${K.iv.sharpe.toFixed(2)}. And the key insight at the bottom right: individual stocks swung ${volRange.replace("-", " to ")} a year, but the portfolio only ${pct(K.eq.vol, 1)}. That is diversification working.`);

  // =========================================================================
  // 8. Beta
  // =========================================================================
  pres.addSection({ title: "Model" });
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Model" });
  s.addText(`Beta · Nvidia moves ${byBeta[0].beta.toFixed(1)}× the market`, { placeholder: "title" });
  const bl = byBeta.map((x) => x.name);
  s.addChart([
    { type: pres.charts.BAR, data: [
      { name: "Amplifies the market (beta > 1)", labels: bl, values: byBeta.map((x) => (x.beta > 1 ? x.beta : 0)) },
      { name: "Dampens the market (beta < 1)", labels: bl, values: byBeta.map((x) => (x.beta <= 1 ? x.beta : 0)) }],
      options: { barGrouping: "stacked", chartColors: [HEX.orange, HEX.blue], barGapWidthPct: 45 } },
    { type: pres.charts.LINE, data: [{ name: "Market (beta = 1)", labels: bl, values: bl.map(() => 1) }],
      options: { chartColors: [HEX.ink], lineSize: 1.5, lineDash: "dash", lineDataSymbol: "none", showValue: false } },
  ], {
    x: 0.6, y: 1.45, w: 7.9, h: 5.3, title: "Beta vs home index (Korea: KOSPI, US: S&P 500)", showValue: true,
    dataLabelPosition: "inEnd", dataLabelColor: "FFFFFF", dataLabelFormatCode: '0.00;-0.00;;', valAxisMinVal: 0,
    showLegend: true, legendPos: "b", ...chartText, catAxisLabelFontSize: 10, objectName: "beta chart",
  });
  card(s, 8.8, 1.55, 3.9, 2.0, "beta formula card");
  s.addText("Linear regression of daily returns", { x: 9.05, y: 1.7, w: 3.45, h: 0.4, fontSize: 14, bold: true,
    color: C.text1, margin: 0, isTextBox: true, objectName: "formula heading" });
  s.addText("stock = α + β × market", { x: 9.05, y: 2.15, w: 3.45, h: 0.5, fontFace: "Courier New", fontSize: 16,
    color: C.text1, margin: 0, isTextBox: true, objectName: "formula" });
  s.addText("β 1.5: market moves 1%, stock tends to move 1.5%", { x: 9.05, y: 2.7, w: 3.45, h: 0.7, fontSize: 12,
    color: C.text2, margin: 0, valign: "top", isTextBox: true, objectName: "formula note" });
  card(s, 8.8, 3.75, 3.9, 2.75, "home index card");
  iconDot(s, 9.05, 4.0, "public", "home index");
  s.addText([
    { text: `${samsung.name}: β ${samsung.beta.toFixed(2)} vs KOSPI, only ${samsung.beta_spx.toFixed(2)} vs the S&P 500 on the same date.`,
      options: { breakLine: true } },
    { text: `Different trading hours, so each stock is measured against its home index. Beta held up out of sample (80/20 split) for ${D.beta_stable} of 9 stocks.`,
      options: { color: C.text2, fontSize: 12 } },
  ], { x: 9.05, y: 4.6, w: 3.45, h: 1.8, fontSize: 14, color: C.text1, margin: 0, valign: "top", paraSpaceAfter: 6,
    isTextBox: true, objectName: "home index text" });
  s.addNotes(`(~1 min 15 s) Now the required model: beta. Beta answers: when the market moves one percent, how much does this stock move? We estimate it with scikit-learn's LinearRegression, regressing each stock's daily returns on its market's daily returns. The slope is beta.

Orange bars amplify the market. Nvidia's beta is ${byBeta[0].beta.toFixed(2)}: on a day the S&P 500 rose one percent, Nvidia tended to rise about ${byBeta[0].beta.toFixed(1)} percent, and the same on the way down. Blue bars dampen it; Exxon is only ${byBeta[byBeta.length - 1].beta.toFixed(2)}.

One important detail on the right: Samsung's beta is ${samsung.beta.toFixed(2)} against KOSPI but only ${samsung.beta_spx.toFixed(2)} against the S&P 500 on the same date. That is not because Samsung is safe. Seoul is closed when New York trades. So we measure Korean stocks against KOSPI and US stocks against the S&P 500. We also checked stability by fitting on the first 80 percent of days and testing on the last 20: beta held up for ${D.beta_stable} of the 9 stocks.`);

  // =========================================================================
  // 9. Q5 rolling volatility and events
  // =========================================================================
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Model" });
  s.addText("Q5 · When did risk rise?", { placeholder: "title" });
  s.addChart(pres.charts.LINE, [
    { name: "Equal-weight portfolio", labels: D.roll_labels, values: D.roll["Equal-weight portfolio"] },
    { name: "S&P 500", labels: D.roll_labels, values: D.roll["S&P 500"] },
    { name: "KOSPI", labels: D.roll_labels, values: D.roll["KOSPI"] },
  ], {
    x: 0.6, y: 1.45, w: 7.0, h: 5.3, chartColors: [HEX.blue, HEX.grey, HEX.aqua], lineSize: 2, lineDataSymbol: "none",
    title: "60-day rolling volatility (% per year, month-end)", valAxisLabelFormatCode: '0"%"',
    showLegend: true, legendPos: "b", catAxisLabelFrequency: 12, ...chartText, objectName: "rolling volatility chart",
  });
  s.addText("Verified events (daily close, checked against news)", { x: 7.95, y: 1.5, w: 4.8, h: 0.4, fontSize: 14,
    bold: true, color: C.text1, margin: 0, isTextBox: true, objectName: "events heading" });
  D.events.forEach((e, i) => {
    const y = 2.0 + i * 0.78;
    const big = Math.abs(e.kospi) >= Math.abs(e.spx) ? ["KOSPI", e.kospi] : ["S&P 500", e.spx];
    const move = e.label.startsWith("DeepSeek") ? ["Nvidia", e.nvda] : big;
    card(s, 7.95, y, 4.75, 0.66, `event ${i + 1} card`, i >= 4 ? "FEF2F2" : C.background2);
    s.addText(e.date.slice(0, 7), { x: 8.1, y: y + 0.08, w: 1.0, h: 0.5, fontSize: 12, bold: true, color: C.text2,
      margin: 0, valign: "middle", isTextBox: true, objectName: `event ${i + 1} date` });
    s.addText(e.label, { x: 9.05, y: y + 0.08, w: 2.3, h: 0.5, fontSize: 12, color: C.text1, margin: 0,
      valign: "middle", isTextBox: true, objectName: `event ${i + 1} label` });
    s.addText(`${move[0]} ${spct(move[1], 1)}`, { x: 11.3, y: y + 0.08, w: 1.3, h: 0.5, fontSize: 12, bold: true,
      color: move[1] >= 0 ? C.accent5 : C.accent6, align: "right", margin: 0, valign: "middle", isTextBox: true,
      objectName: `event ${i + 1} move` });
  });
  s.addNotes(`(~1 min) Extra-credit question five: when did risk rise? This is 60-day rolling volatility. Because it looks back 60 days, a peak shows up shortly after the shock.

We matched spikes to well-documented events and checked each date in our own data, in local currency, instead of guessing: the 2022 bear market, the August 2024 yen carry-trade sell-off where KOSPI fell ${pct(-D.events[1].kospi, 1)} in a day, the DeepSeek day when Nvidia lost ${pct(-D.events[2].nvda, 0)}, and the April 2025 tariff shock.

The biggest spike is July 2026. On the 28th, KOSPI fell ${pct(-D.events[4].kospi, 1)}, so-called Black Tuesday, as chip stocks sold off on AI peak-out fears. Three days later it posted its largest one-day gain on record, ${spct(D.events[5].kospi, 1)}. Our data matches what the Korea Herald, Edaily and the Korea Times reported.`);

  // =========================================================================
  // 10. Dashboard
  // =========================================================================
  pres.addSection({ title: "Product" });
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Product" });
  s.addText("The dashboard · the client can test any mix", { placeholder: "title" });
  const dimg = await imgSize(path.join(FIG, "16_dashboard_overview.png"));
  const dW = 7.9, dH = dW * dimg.h / dimg.w;
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 0.55, y: 1.4, w: dW + 0.1, h: dH + 0.1, rectRadius: 0.1,
    fill: { color: C.background2 }, line: { color: "E7E5E4", width: 0.75 }, objectName: "screenshot frame" });
  s.addImage({ path: path.join(FIG, "16_dashboard_overview.png"), x: 0.6, y: 1.45, w: dW, h: dH,
    altText: "Screenshot of the Panthers Portfolio Dashboard overview page", objectName: "dashboard screenshot" });
  s.addText("Live demo", { x: 8.9, y: 1.5, w: 3.8, h: 0.45, fontSize: 18, bold: true, color: C.text1, margin: 0,
    isTextBox: true, objectName: "demo heading" });
  const steps = ["Quick pick “Korea only”: every number updates", "Strategy “Calm” (inverse volatility)",
    "Stocks tab: one card per company", "Currency $ → ₩: the won investor's view", "Beta tab: the regression, explained"];
  steps.forEach((t, i) => {
    const y = 2.1 + i * 0.82;
    s.addShape(pres.shapes.OVAL, { x: 8.9, y, w: 0.5, h: 0.5, fill: { color: C.text1 }, objectName: `step ${i + 1} dot` });
    s.addText(String(i + 1), { x: 8.9, y, w: 0.5, h: 0.5, fontSize: 14, bold: true, color: C.background1,
      align: "center", valign: "middle", margin: 0, isTextBox: true, objectName: `step ${i + 1} number` });
    s.addText(t, { x: 9.55, y: y - 0.05, w: 3.2, h: 0.6, fontSize: 14, color: C.text1, margin: 0, valign: "middle",
      isTextBox: true, objectName: `step ${i + 1} text` });
  });
  s.addText("panthers-portfolio-dashboard.streamlit.app", { x: 8.9, y: 6.3, w: 3.9, h: 0.35, fontSize: 12,
    color: C.accent1, margin: 0, isTextBox: true, objectName: "dashboard link",
    hyperlink: { url: "https://panthers-portfolio-dashboard.streamlit.app/" } });
  s.addNotes(`(~2 min, live) This is our Streamlit dashboard. Open the link a minute before presenting, because the free hosting sleeps after 12 hours without visitors.

Demo script:
1. Quick pick "Korea only". The KPI cards, insights and charts all update. Point out that Korea alone was much more volatile.
2. Go back to all 9 stocks. Switch Strategy to "Calm", that's inverse volatility. Volatility drops, return drops a little.
3. Open the Stocks tab. Each company is a card with its best year, worst year and biggest fall. Group by sector to show it is interactive.
4. Switch currency from dollars to won. US stocks look even better to a Korean investor because the dollar strengthened.
5. Open the Beta tab and show the regression line for one stock.
If anything fails, the screenshot on this slide shows the same overview.`);

  // =========================================================================
  // 11. Recommendations
  // =========================================================================
  pres.addSection({ title: "Wrap-up" });
  s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Wrap-up" });
  s.addText("What we would tell the client", { placeholder: "title" });
  const recs = [
    ["split", "Mix Korean and US stocks", `Mix: ${pct(K.eq.vol, 1)} volatility. Korea only: ${pct(D.only.kr_vol, 1)}, US only: ${pct(D.only.us_vol, 1)}. The mix also earned more (${pct(K.eq.cagr, 1)} a year).`],
    ["shield", "Cautious client? Weight by volatility", `Volatility ${pct(K.eq.vol, 1)} → ${pct(K.iv.vol, 1)}, worst fall ${pct(-K.eq.mdd, 1)} → ${pct(-K.iv.mdd, 1)}, for ${((K.eq.cagr - K.iv.cagr) * 100).toFixed(1)} points less return a year.`],
    ["warn", `Cap the riskiest stock (${D.shift.from})`, `Moving 20% from ${D.shift.from} to ${D.shift.to}: volatility ${pct(K.eq.vol, 1)} → ${pct(D.shift.vol, 1)}, return ${pct(K.eq.cagr, 1)} → ${pct(D.shift.cagr, 1)} a year.`],
    ["speed", "Watch the high-beta names", `${byBeta[0].name} (β ${byBeta[0].beta.toFixed(2)}) amplifies market swings; ${byBeta[byBeta.length - 1].name} (β ${byBeta[byBeta.length - 1].beta.toFixed(2)}) dampens them.`],
  ];
  recs.forEach(([ic, head, body], i) => {
    const x = 0.6 + (i % 2) * 6.15, y = 1.55 + Math.floor(i / 2) * 2.45;
    card(s, x, y, 5.95, 2.25, `rec ${i + 1} card`);
    iconDot(s, x + 0.3, y + 0.3, ic, `rec ${i + 1}`, 0.6);
    s.addText(head, { x: x + 1.1, y: y + 0.3, w: 4.6, h: 0.6, fontSize: 18, bold: true, color: C.text1, margin: 0,
      valign: "middle", isTextBox: true, objectName: `rec ${i + 1} heading` });
    s.addText(body, { x: x + 1.1, y: y + 1.0, w: 4.6, h: 1.1, fontSize: 14, color: C.text2, margin: 0, valign: "top",
      isTextBox: true, objectName: `rec ${i + 1} text` });
  });
  s.addText("Based on the past five years, daily rebalancing, no costs. Educational analysis, not investment advice.",
    { x: 0.6, y: 6.5, w: 12.1, h: 0.35, fontSize: 11, italic: true, color: C.text2, margin: 0, isTextBox: true,
      objectName: "disclaimer" });
  s.addNotes(`(~1 min 15 s) Four recommendations, each tied to a number.

One: mix the two markets. Korea alone had ${pct(D.only.kr_vol, 0)} volatility, the US alone ${pct(D.only.us_vol, 0)}; the mix ${pct(K.eq.vol, 0)}, and it earned more than either.

Two: for a cautious client, use inverse-volatility weights. Volatility falls to ${pct(K.iv.vol, 1)} and the worst fall improves from ${pct(-K.eq.mdd, 0)} to ${pct(-K.iv.mdd, 0)}, for about ${((K.eq.cagr - K.iv.cagr) * 100).toFixed(1)} points of return a year.

Three: cap the riskiest stock. Moving 20 percent from ${D.shift.from} to ${D.shift.to} cuts volatility to ${pct(D.shift.vol, 1)}. Honest caveat: in hindsight that would also have cost return, because ${D.shift.from} was the best performer.

Four: high-beta stocks like ${byBeta[0].name} are the risk drivers. As always, past performance does not guarantee future results.`);

  // =========================================================================
  // 12. Conclusion
  // =========================================================================
  s = pres.addSlide({ masterName: "TITLE_DARK", sectionTitle: "Wrap-up" });
  s.addText("The answer", { x: 0.8, y: 0.8, w: 11.7, h: 0.9, fontSize: 40, bold: true, color: "FFFFFF", margin: 0,
    isTextBox: true, objectName: "conclusion title" });
  const take = [
    ["bulb", `US tech beat Korean tech (${usd(D.tech.us)} vs ${usd(D.tech.kr)}), but the winners were single chip stocks.`],
    ["split", `A Korea + US mix turned $1,000 into ${usd(K.eq.k1000)} with S&P-like volatility: the two markets rarely fall together.`],
    ["warn", `The price was deep falls (${pct(K.eq.mdd)} at worst) and violent spikes like July 2026.`],
  ];
  take.forEach(([ic, t], i) => {
    const y = 2.0 + i * 1.15;
    s.addShape(pres.shapes.OVAL, { x: 0.8, y, w: 0.6, h: 0.6, fill: { color: "27272A" }, line: { color: "3F3F46", width: 0.75 },
      objectName: `takeaway ${i + 1} circle` });
    s.addImage({ data: ICON[ic], x: 0.92, y: y + 0.12, w: 0.36, h: 0.36, altText: `takeaway ${i + 1}`, objectName: `takeaway ${i + 1} icon` });
    s.addText(t, { x: 1.65, y: y - 0.1, w: 10.8, h: 0.8, fontSize: 20, color: "F4F4F5", margin: 0, valign: "middle",
      isTextBox: true, objectName: `takeaway ${i + 1} text` });
  });
  s.addText("Limits: US-dollar view, hindsight in stock choice, one market cycle, no fees or taxes.", { x: 0.8, y: 5.55,
    w: 11.7, h: 0.4, fontSize: 13, color: "A1A1AA", margin: 0, isTextBox: true, objectName: "limits" });
  s.addText("Questions?", { x: 0.8, y: 6.15, w: 4, h: 0.6, fontSize: 28, bold: true, color: "60A5FA", margin: 0,
    isTextBox: true, objectName: "questions" });
  s.addText([
    { text: "Dashboard: panthers-portfolio-dashboard.streamlit.app", options: { breakLine: true,
      hyperlink: { url: "https://panthers-portfolio-dashboard.streamlit.app/" } } },
    { text: "Code: github.com/aqlliev/portfolio-dashboard", options: { hyperlink: { url: "https://github.com/aqlliev/portfolio-dashboard" } } },
  ], { x: 6.4, y: 6.05, w: 6.3, h: 0.8, fontSize: 13, color: "D4D4D8", align: "right", margin: 0, isTextBox: true,
    objectName: "links" });
  s.addNotes(`(~45 s) To answer the client: US tech beat Korean tech over these five years, but the real winners were two single chip stocks, which is a risky way to invest.

A mix of Korean and US stocks turned one thousand dollars into ${usd(K.eq.k1000)}, with volatility close to the S&P 500, because the two markets rarely fall on the same day.

The price was real: a ${pct(-K.eq.mdd)} fall at the worst point and violent swings like July 2026.

Our limits: this is the US-dollar view, the nine stocks were chosen with hindsight, five years is one market cycle, and we ignore fees and taxes. Thank you. We are happy to take questions, and the dashboard and code are linked here.`);

  await pres.writeFile({ fileName: OUT });
  const { applyTheme } = require(process.env.PPTX_APPLY_THEME || path.join(__dirname, "apply_theme.js"));
  await applyTheme(OUT, THEME);
  console.log("wrote", OUT);
})().catch((e) => { console.error(e); process.exit(1); });
