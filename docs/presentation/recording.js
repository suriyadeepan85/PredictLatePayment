const pptxgen = require("pptxgenjs");
const React = require("react");
const RDS = require("react-dom/server");
const sharp = require("sharp");
const fa = require("react-icons/fa");
const { applyTheme } = require("/root/.claude/skills/synced/29c87fef-4e6d-4f6d-babe-73a5fe5e3946_bd276197-1ca0-4e90-bb64-c5ca1767a622/pptx/scripts/apply_theme.js");

const HEX = { navy: "0B3C5D", teal: "1D7874", amber: "E09F3E", red: "B5462F", green: "2A8C6E", slate: "5C7A94", ink: "1B2A3A", mist: "EEF3F6", grid: "D5DEE5", white: "FFFFFF", cream: "FBEFD9" };
const THEME = { name: "Receivables", headFontFace: "Cambria", bodyFontFace: "Calibri",
  colors: { dk1: HEX.ink, lt1: HEX.white, dk2: HEX.navy, lt2: HEX.mist, accent1: HEX.teal, accent2: HEX.amber, accent3: HEX.red, accent4: HEX.green, accent5: HEX.slate, accent6: "E9C46A", hlink: HEX.teal, folHlink: HEX.slate } };
const CROPS = "/home/claude/deck/crops/";
const SIZE = { today: [1650, 1320], inv_table: [1650, 1080], inv_detail: [1650, 960], evid_bars: [1650, 1060], evid_curve: [1650, 1280], ibm_detail: [1650, 1080], trust: [1650, 1500], start: [2130, 1300], actions: [1020, 1120] };
const PROP = "PROPOSED FOR ENTERPRISE IMPLEMENTATION";
const NC = "NOT CONFIRMED IN PROJECT MATERIALS";

async function icon(Comp, color) {
  const svg = RDS.renderToStaticMarkup(React.createElement(Comp, { color: "#" + color, size: 256 }));
  return "image/png;base64," + (await sharp(Buffer.from(svg)).png().toBuffer()).toString("base64");
}

(async () => {
  const pres = new pptxgen();
  pres.layout = "LAYOUT_16x9";
  pres.title = "AI-Powered Late Payment Prediction: business, technical and enterprise view";
  pres.theme = { headFontFace: "Cambria", bodyFontFace: "Calibri" };
  const C = pres.SchemeColor;
  const RED = C.accent3, AMB = C.accent2, GRN = C.accent4, TEAL = C.accent1, NAVY = C.text2, INK = C.text1, MIST = C.background2, WHITE = C.background1, SLATE = C.accent5;

  pres.defineSlideMaster({ title: "DARK", background: { color: NAVY },
    objects: [{ placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.9, w: 5.6, h: 1.95, fontFace: "Cambria", fontSize: 34, bold: true, color: WHITE, valign: "bottom", align: "left", margin: 0 }, text: "" } }] });
  pres.defineSlideMaster({ title: "DIVIDER", background: { color: NAVY },
    objects: [{ placeholder: { options: { name: "title", type: "title", x: 1.9, y: 1.9, w: 7.4, h: 0.9, fontFace: "Cambria", fontSize: 32, bold: true, color: WHITE, valign: "middle", align: "left", margin: 0 }, text: "" } },
      { placeholder: { options: { name: "body", type: "body", x: 1.9, y: 2.85, w: 7.2, h: 1.0, fontFace: "Calibri", fontSize: 16, color: "CADCE8", valign: "top", align: "left", margin: 0 }, text: "" } }] });
  pres.defineSlideMaster({ title: "CONTENT", background: { color: WHITE },
    objects: [{ placeholder: { options: { name: "title", type: "title", x: 0.5, y: 0.22, w: 9.0, h: 0.7, fontFace: "Cambria", fontSize: 24, bold: true, color: NAVY, valign: "middle", align: "left", margin: 0 }, text: "" } },
      { text: { text: "Late payment prediction · hackathon prototype · public and synthetic data only", options: { x: 0.5, y: 5.28, w: 6.5, h: 0.22, fontSize: 9, color: SLATE, margin: 0 } } }],
    slideNumber: { x: 9.0, y: 5.28, w: 0.5, h: 0.22, fontSize: 9, color: SLATE, align: "right" } });

  const I = {};
  const want = { chart: fa.FaChartLine, search: fa.FaSearch, bolt: fa.FaBolt, user: fa.FaUserCheck, sync: fa.FaSyncAlt, warn: fa.FaExclamationTriangle, users: fa.FaUsers, money: fa.FaMoneyBillWave, hand: fa.FaHandshake, briefcase: fa.FaBriefcase, headset: fa.FaHeadset, invoice: fa.FaFileInvoiceDollar, play: fa.FaPlay };
  for (const [k, comp] of Object.entries(want)) I[k] = await icon(comp, HEX.white);
  I.invoiceNavy = await icon(fa.FaFileInvoiceDollar, HEX.navy);

  const T = (s, text, o) => s.addText(text, Object.assign({ isTextBox: true, fontSize: 14, color: INK, margin: 0, valign: "top" }, o));
  const card = (s, x, y, w, h, fill, name) => s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.06, fill: { color: fill || MIST }, line: { type: "none" }, objectName: name });
  const disc = (s, x, y, d, fill, img) => { s.addShape(pres.shapes.OVAL, { x, y, w: d, h: d, fill: { color: fill }, line: { type: "none" } }); s.addImage({ data: img, x: x + d * 0.25, y: y + d * 0.25, w: d * 0.5, h: d * 0.5 }); };
  const arr = (s, x1, y1, x2, y2, col, dash) => s.addShape(pres.shapes.LINE, { x: Math.min(x1, x2), y: Math.min(y1, y2), w: Math.abs(x2 - x1), h: Math.abs(y2 - y1), flipH: x2 < x1, flipV: y2 < y1, line: { color: col || SLATE, width: 1.25, endArrowType: "triangle", dashType: dash || "solid" } });
  const pill = (s, x, y, w, text, fill, fs) => { s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h: 0.28, rectRadius: 0.14, fill: { color: fill }, line: { type: "none" } }); T(s, text, { x, y, w, h: 0.28, fontSize: fs || 10, bold: true, color: WHITE, align: "center", valign: "middle" }); };
  const tag = (s, text, col) => { const w = text.length * 0.068 + 0.3; s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 9.5 - w, y: 0.95, w, h: 0.24, rectRadius: 0.05, fill: { color: WHITE }, line: { color: col || AMB, width: 1, dashType: "dash" } }); T(s, "[" + text + "]", { x: 9.5 - w, y: 0.95, w, h: 0.24, fontSize: 9, bold: true, color: col || AMB, align: "center", valign: "middle" }); };
  // kind: int = built, ext = external system, prop = proposed, key = emphasised
  const box = (s, x, y, w, h, title, sub, kind) => {
    const k = kind || "int";
    const st = { int: { fill: MIST, line: { color: TEAL, width: 1 } }, ext: { fill: WHITE, line: { color: SLATE, width: 1, dashType: "dash" } }, prop: { fill: WHITE, line: { color: AMB, width: 1.25, dashType: "dash" } }, key: { fill: TEAL, line: { type: "none" } }, navy: { fill: NAVY, line: { type: "none" } } }[k];
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.05, fill: { color: st.fill }, line: st.line, objectName: title });
    const tc = k === "key" || k === "navy" ? WHITE : NAVY, sc = k === "key" || k === "navy" ? "E3EEF3" : INK;
    if (sub) { T(s, title, { x: x + 0.06, y: y + 0.04, w: w - 0.12, h: h * 0.45, fontSize: 11, bold: true, color: tc, align: "center", valign: "bottom" }); T(s, sub, { x: x + 0.06, y: y + h * 0.5, w: w - 0.12, h: h * 0.47, fontSize: 9.5, color: sc, align: "center", valign: "top" }); }
    else T(s, title, { x: x + 0.06, y, w: w - 0.12, h, fontSize: 11, bold: true, color: tc, align: "center", valign: "middle" });
  };
  const bound = (s, x, y, w, h, label, col) => { s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.04, fill: { type: "none" }, line: { color: col || SLATE, width: 0.75, dashType: "sysDash" } }); T(s, label, { x: x + 0.1, y: y + 0.04, w: w - 0.2, h: 0.22, fontSize: 9.5, bold: true, color: col || SLATE }); };
  const legend = (s, y) => { const yy = y || 5.02; [["Built in the prototype", "int"], ["External system", "ext"], ["Proposed", "prop"]].forEach(([l, k], i) => { const x = 0.5 + i * 2.2; box(s, x, yy + 0.03, 0.3, 0.16, "", null, k); T(s, l, { x: x + 0.38, y: yy, w: 1.75, h: 0.22, fontSize: 9.5, color: SLATE, valign: "middle" }); }); };
  const shot = (s, name, x, y, w, maxH) => { const [W, H] = SIZE[name]; let ww = w, hh = w * H / W; if (maxH && hh > maxH) { hh = maxH; ww = hh * W / H; } s.addImage({ path: CROPS + name + ".png", x, y, w: ww, h: hh, altText: "Screenshot of the app: " + name.replace("_", " ") }); s.addShape(pres.shapes.RECTANGLE, { x, y, w: ww, h: hh, fill: { type: "none" }, line: { color: HEX.grid, width: 0.75 } }); return [ww, hh]; };
  const bullets = (s, items, o) => T(s, items.map((t, i) => (typeof t === "string" ? { text: t, options: { bullet: true, breakLine: i < items.length - 1 } } : { text: t.text, options: Object.assign({ breakLine: i < items.length - 1 }, t.options) })), Object.assign({ fontSize: 13, paraSpaceAfter: 4 }, o));
  const content = (title, sec) => { const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: sec }); s.addText(title, { placeholder: "title" }); return s; };
  const divider = (letter, title, body, sec) => { pres.addSection({ title: sec }); const s = pres.addSlide({ masterName: "DIVIDER", sectionTitle: sec }); T(s, letter, { x: 0.6, y: 1.75, w: 1.1, h: 1.2, fontSize: 66, bold: true, color: AMB, fontFace: "Cambria", valign: "middle" }); s.addText(title, { placeholder: "title" }); s.addText(body, { placeholder: "body" }); return s; };

  const crit = (s, text) => { const w = text.length * 0.062 + 0.3; s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 8.85 - w, y: 5.24, w, h: 0.26, rectRadius: 0.13, fill: { color: NAVY }, line: { type: "none" }, objectName: "criterion" }); T(s, text, { x: 8.85 - w, y: 5.24, w, h: 0.26, fontSize: 9, bold: true, color: WHITE, align: "center", valign: "middle" }); };

  pres.addSection({ title: "Main story" });
  // ============ 1 TITLE
    let s = pres.addSlide({ masterName: "DARK", sectionTitle: "Main story" });
  s.addText("AI-Powered Late Payment Prediction", { placeholder: "title" });
  T(s, "From reactive collections to proactive receivables management", { x: 0.6, y: 2.95, w: 5.6, h: 0.7, fontSize: 16, color: "CADCE8" });
  T(s, "Problem · What is new · Live demo · Business case · Reuse", { x: 0.6, y: 3.7, w: 5.6, h: 0.4, fontSize: 12, color: "9FB6C8" });
  s.addShape(pres.shapes.LINE, { x: 6.4, y: 4.1, w: 3.1, h: 0, line: { color: "6C8EAD", width: 2 } });
  [[6.5, "Invoice"], [7.6, "Early warning"], [8.7, "Due date"]].forEach(([x, l], i) => { s.addShape(pres.shapes.OVAL, { x: x + 0.12, y: 3.98, w: 0.24, h: 0.24, fill: { color: i === 1 ? AMB : "6C8EAD" }, line: { type: "none" } }); T(s, l, { x: x - 0.3, y: 4.3, w: 1.1, h: 0.3, fontSize: 11, color: "CADCE8", align: "center" }); });
  card(s, 6.45, 1.55, 1.15, 1.5, WHITE); s.addImage({ data: I.invoiceNavy, x: 6.75, y: 1.8, w: 0.55, h: 0.55 });
  T(s, "INV", { x: 6.45, y: 2.5, w: 1.15, h: 0.3, fontSize: 11, bold: true, color: NAVY, align: "center" });
  disc(s, 7.85, 2.75, 0.7, AMB, I.warn);
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 0.6, y: 4.3, w: 5.6, h: 0.42, rectRadius: 0.06, fill: { color: "13496D" }, line: { color: AMB, width: 1 } });
  T(s, [{ text: "Try the live app: ", options: { bold: true, color: "FFFFFF" } }, { text: "late-payment-risk-app.streamlit.app", options: { color: "F2C27B", bold: true, hyperlink: { url: "https://late-payment-risk-app.streamlit.app/" } } }, { text: "   ·   Password: demo2026", options: { bold: true, color: "FFFFFF" } }], { x: 0.75, y: 4.3, w: 5.4, h: 0.42, fontSize: 12, valign: "middle" });
  T(s, "Working prototype on public and synthetic data · December 2026", { x: 0.6, y: 4.85, w: 6, h: 0.3, fontSize: 11, color: "9FB6C8" });
  s.addNotes("Hello, I'm Suriya. This is AI-Powered Late Payment Prediction.\n\nIn the next ten minutes I'll cover the problem, what's new about our approach, a live demo of the working app, the business case, and how it scales to other teams.");

  // 2 Problem
  s = content("The problem: delays are found only after the due date", "Main story");
  const life = ["Invoice created", "Invoice delivered", "Payment due date", "Paid or delayed", "Collections follow-up"];
  life.forEach((t, i) => { const x = 0.5 + i * 1.84; box(s, x, 1.15, 1.6, 0.55, t, null, i >= 3 ? "navy" : "int"); if (i < 4) arr(s, x + 1.62, 1.425, x + 1.82, 1.425); });
  T(s, "Invoice-to-payment lifecycle", { x: 0.5, y: 0.93, w: 4, h: 0.2, fontSize: 9.5, color: SLATE });
  const lane = (y, label, col, cells, hi) => {
    T(s, label, { x: 0.5, y: y, w: 1.5, h: 0.75, fontSize: 13, bold: true, color: col, valign: "middle" });
    cells.forEach((t, i) => { const x = 2.1 + i * 1.88; s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: y + 0.08, w: 1.72, h: 0.6, rectRadius: 0.05, fill: { color: hi.includes(i) ? (col === RED ? "F6E1DC" : "DCEFEA") : MIST }, line: { type: "none" } }); T(s, t, { x: x + 0.06, y: y + 0.08, w: 1.6, h: 0.6, fontSize: 11, align: "center", valign: "middle" }); if (i < 3) arr(s, x + 1.73, y + 0.38, x + 1.87, y + 0.38); });
  };
  lane(2.0, "Before: reactive", RED, ["Invoice goes out, no risk view", "Team waits for the due date", "Payment is late", "Investigation starts after the fact"], [2, 3]);
  lane(2.95, "After: proactive", TEAL, ["Risk estimated on invoice day", "Re-checked 10 days before due", "Riskiest invoices worked first", "Blockers found before the due date"], [0, 1]);
  [["Cash arrives later than planned", RED], ["Cash forecasts are less certain", AMB], ["Effort spent on low-risk invoices", SLATE], ["Disputes and missing POs found late", NAVY]].forEach(([t, col], i) => { const x = 0.5 + i * 2.28; card(s, x, 4.05, 2.1, 0.85, MIST); s.addShape(pres.shapes.OVAL, { x: x + 0.15, y: 4.33, w: 0.28, h: 0.28, fill: { color: col }, line: { type: "none" } }); T(s, t, { x: x + 0.55, y: 4.05, w: 1.45, h: 0.85, fontSize: 12, valign: "middle" }); });
  crit(s, "Criterion 4 · Industry constraint");
  s.addNotes("Let's start with the problem.\n\nIn billing today, nobody looks at payment risk until the due date has passed. An invoice goes out, the team waits, the payment is late, and only then does anyone ask why.\n\nBy that point the cash is already late, and the cause, usually a dispute or a missing purchase order, is found too late to fix. In insurance it's worse: a late payment can lead to a cancellation notice, and a lost policy.\n\nThis isn't one client's problem. Every billing and collections team faces it, which is why the solution has to be reusable.");

  // 3 Solution
  s = content("Our solution: predict, understand, act early", "Main story");
  [["Predict", "A probability of late payment for every open invoice, on invoice day and again 10 days before due", I.chart, TEAL], ["Understand", "The reasons behind each estimate, in plain words, from the customer's own history", I.search, NAVY], ["Act early", "A ranked worklist, a suggested action, and an AI-written reminder or call brief that a person approves", I.bolt, AMB]].forEach(([h, b, img, col], i) => {
    const x = 0.5 + i * 3.05; card(s, x, 1.15, 2.85, 2.85, MIST); disc(s, x + 1.0, 1.35, 0.8, col, img);
    T(s, h, { x: x + 0.2, y: 2.25, w: 2.45, h: 0.4, fontSize: 19, bold: true, color: NAVY, align: "center", fontFace: "Cambria" });
    T(s, b, { x: x + 0.25, y: 2.7, w: 2.35, h: 1.2, fontSize: 13, align: "center" });
    if (i < 2) arr(s, x + 2.87, 2.55, x + 3.03, 2.55);
  });
  card(s, 0.5, 4.2, 9.0, 0.8, "DCEFEA");
  T(s, [{ text: "Reactive → proactive: ", options: { bold: true, color: TEAL } }, { text: "the question changes from \"who is late?\" to \"who is likely to be late, why, and what should we do first?\"" }], { x: 0.75, y: 4.2, w: 8.5, h: 0.8, fontSize: 14, valign: "middle" });
  crit(s, "Criterion 1 · Innovativeness");
  s.addNotes("So we flipped the question.\n\nInstead of asking who is late, we ask who is likely to be late, why, and what should we do first.\n\nThe app does three things. It predicts the chance of late payment for every open invoice. It explains the reasons in plain words. And it helps the team act early, with a ranked worklist and a reminder or call brief written by AI, which a person always approves.");

  s = content("What is new: four ideas working together", "Main story");
  [["Predict before the due date, twice", "Score on invoice day, then re-check 10 days before due with everything that has changed since.", I.sync, TEAL],
   ["Notes become signals", "Collector notes are turned into signals (dispute, missing PO, promise to pay, tone) that move the score.", I.search, NAVY],
   ["ML predicts, generative AI writes", "A trained model gives a measurable score. Claude writes the reminder or call brief from masked facts; code checks every reply.", I.bolt, AMB],
   ["Safe by design", "Plain-word reasons for every score, a fairness rule that routes groups to review, and a person who approves every message.", I.user, GRN]].forEach(([h, b, img, col], i) => {
    const x = 0.5 + (i % 2) * 4.55, y = 1.05 + Math.floor(i / 2) * 1.5; card(s, x, y, 4.45, 1.35, MIST); disc(s, x + 0.15, y + 0.3, 0.7, col, img);
    T(s, h, { x: x + 1.0, y: y + 0.1, w: 3.35, h: 0.4, fontSize: 14, bold: true, color: NAVY, valign: "middle" });
    T(s, b, { x: x + 1.0, y: y + 0.5, w: 3.35, h: 0.8, fontSize: 11.5 });
  });
  card(s, 0.5, 4.1, 9.0, 0.85, "DCEFEA");
  T(s, [{ text: "The difference: ", options: { bold: true, color: TEAL } }, { text: "most tools tell you who might pay late. Ours also says why, re-checks as things change, and hands the collector the next step, written and ready to approve." }], { x: 0.75, y: 4.1, w: 8.5, h: 0.85, fontSize: 13, valign: "middle" });
  crit(s, "Criterion 1 · Innovativeness");
  s.addNotes("What's genuinely new here is how four ideas work together.\n\nFirst, we predict twice: on the day the invoice is created, and again ten days before it's due, with everything that has changed since.\n\nSecond, collector notes become signals. A note about a dispute or a missing purchase order actually moves the score.\n\nThird, each kind of AI does what it's best at. Machine learning makes the prediction, because it's measurable and consistent. Generative AI writes the message, from masked facts only, and code checks every reply.\n\nAnd fourth, it's safe by design: reasons for every score, a fairness rule, and a person in control.");


  // 8 Two-stage lifecycle
  s = content("Two-stage prediction lifecycle", "Main story");
  const st8 = [["Invoice created", SLATE], ["Stage 1 check", TEAL], ["Processing period", SLATE], ["10 days before due", SLATE], ["Stage 2 re-check", AMB], ["Due date (+3 days grace)", SLATE], ["Payment outcome", NAVY]];
  s.addShape(pres.shapes.LINE, { x: 0.8, y: 1.35, w: 8.4, h: 0, line: { color: HEX.grid, width: 3 } });
  st8.forEach(([t, col], i) => { const x = 0.8 + i * 1.4; s.addShape(pres.shapes.OVAL, { x: x - 0.13, y: 1.22, w: 0.26, h: 0.26, fill: { color: col }, line: { type: "none" } }); T(s, t, { x: x - 0.68, y: 1.55, w: 1.36, h: 0.45, fontSize: 10.5, bold: col !== SLATE, align: "center", color: col === SLATE ? INK : col }); });
  T(s, "Real example from the app (IBM set): Customer 1435, invoice 8401420623", { x: 0.5, y: 2.15, w: 9, h: 0.3, fontSize: 13, bold: true, color: NAVY });
  const cmp = (x, head, col, pct, band, bandCol, act, note) => { card(s, x, 2.5, 3.0, 1.75, MIST); T(s, head, { x: x + 0.2, y: 2.6, w: 2.6, h: 0.3, fontSize: 12, bold: true, color: col }); T(s, pct, { x: x + 0.2, y: 2.95, w: 1.3, h: 0.6, fontSize: 32, bold: true, color: bandCol, fontFace: "Cambria" }); pill(s, x + 1.55, 3.12, 1.25, band, bandCol); T(s, act, { x: x + 0.2, y: 3.6, w: 2.6, h: 0.25, fontSize: 11, bold: true }); T(s, note, { x: x + 0.2, y: 3.85, w: 2.65, h: 0.35, fontSize: 10, color: SLATE }); };
  cmp(0.5, "Stage 1: history only", TEAL, "48%", "Medium risk", AMB, "Action: monitor", "Scored on its invoice day");
  arr(s, 3.55, 3.37, 4.1, 3.37, SLATE);
  cmp(4.15, "Stage 2: history plus notes", AMB, "83%", "High risk", RED, "Action: chase", "Today, notes logged up to today");
  card(s, 7.4, 2.5, 2.1, 1.75, "FBEFD9");
  T(s, "Risk can rise (this case), fall or stay the same. Notes can move a single score the wrong way.", { x: 7.5, y: 2.55, w: 1.9, h: 1.65, fontSize: 11, valign: "middle" });
  T(s, "Stage 2 notes are synthetic, anchored to real dispute events: the Stage 2 gain is an upper bound. In the prototype, Stage 1 on the invoice set and Stage 2 on the IBM set are separate datasets; this IBM invoice shows both checks.", { x: 0.5, y: 4.4, w: 9, h: 0.6, fontSize: 10.5, color: SLATE });
  crit(s, "Criterion 1 · Innovativeness");
  s.addNotes("Here's that idea on a real invoice from the app.\n\nOn the day it was created, based on history alone, the model gave it 48 percent: Medium risk, just monitor it.\n\nTen days before the due date, the notes tell a different story. The customer has raised a dispute. The re-check now says 83 percent: High risk, act now.\n\nThat's ten days of warning the team wouldn't have had. One honest point: the notes in this dataset are synthetic, built around real dispute events, so treat this gain as an upper bound.");

  // Demo (recording)
  s = content("Live demo: one invoice, end to end", "Main story");
  const demo = [["Lock the 10-day check (IBM set), run today's batch", "Built"], ["Invoices: the worklist, riskiest first", "Built"], ["Open invoice 8401420623", "Built"], ["Invoice day 48%, 10 days before due 83%", "Built"], ["Why: a note says the customer was billed twice", "Built"], ["Reminder held back: open dispute", "Built"], ["AI call brief from masked facts, checked by code", "Built: AI"], ["Invoice 3922850581: AI reminder draft", "Built: AI"], ["A person approves, sends (simulated)", "Built: simulated"], ["Actions: worklist, outbox, action log", "Built"]];
  T(s, [{ text: "App: ", options: { bold: true, color: NAVY } }, { text: "late-payment-risk-app.streamlit.app", options: { bold: true, hyperlink: { url: "https://late-payment-risk-app.streamlit.app/" } } }, { text: "  ·  Password: demo2026", options: { bold: true, color: NAVY } }], { x: 0.5, y: 4.88, w: 9, h: 0.3, fontSize: 12 });
  demo.forEach(([t, st], i) => { const col = i < 5 ? 0 : 1, row = i % 5, x = 0.5 + col * 4.6, y = 1.1 + row * 0.75; card(s, x, y, 4.4, 0.62, MIST); s.addShape(pres.shapes.OVAL, { x: x + 0.12, y: y + 0.13, w: 0.36, h: 0.36, fill: { color: TEAL }, line: { type: "none" } }); T(s, String(i + 1), { x: x + 0.12, y: y + 0.13, w: 0.36, h: 0.36, fontSize: 12, bold: true, color: WHITE, align: "center", valign: "middle" }); T(s, t, { x: x + 0.6, y, w: 2.6, h: 0.62, fontSize: 11.5, valign: "middle" }); T(s, st, { x: x + 3.2, y, w: 1.1, h: 0.62, fontSize: 10, bold: true, color: st === "Built" ? GRN : AMB, valign: "middle", align: "right" }); });
  crit(s, "Criteria 1 and 6");
  s.addNotes("Let me show you this live.\n\n[Alt+Tab to the browser. The IBM set is locked and today's batch has run.]\nThis is today's run. Every open invoice is scored and placed in High, Medium, or Low risk.\n\n[Go to Invoices.]\nThis is the collector's worklist, riskiest first, each with a suggested action. Let's open the top one, invoice 8401420623.\n\n[Invoice detail.]\nOn invoice day it was 48 percent. Today, ten days before the due date, it's 83 percent.\n\nWhy? A collector's note says the customer thinks they were billed twice. The model doesn't read the text itself. The app turns the note into a signal, an open dispute, and the model scores that.\n\nNotice the app holds back the payment reminder. Chasing someone who says they've been billed twice is the wrong move.\n\n[Zoom in. Click Write call brief.]\nInstead, it writes the collector a call brief: why it's high risk, the open issue, and what to ask on the call. Only masked fields go to the AI, and code checks the reply before anyone sees it.\n\n[Zoom back. Open invoice 3922850581, ninth in the list.]\nHere's an invoice with no dispute.\n\n[Click AI draft.]\nThis time the app drafts a polite reminder email. It names the invoice, the amount and the due date, and never mentions risk scores to the customer.\n\n[Click Approve, then Send (simulated).]\nA person approves it, and sends it. Sending is simulated in the prototype.\n\n[Go to Actions.]\nAnd everything is logged here: the worklist, the outbox, and every action, ready for audit.\n\n[Alt+Tab back to PowerPoint. Type 7, Enter.]");

  // 4 Stakeholders
  s = content("Results: what is measured so far", "Main story");
  T(s, "Potential benefits by role (not yet measured in a live business)", { x: 0.5, y: 0.98, w: 6, h: 0.25, fontSize: 11, italic: true, color: SLATE });
  [["Receivables team", "Works the riskiest invoices first", I.briefcase], ["Collections team", "Spends calls and emails where they matter", I.headset], ["Finance managers", "Sees money at risk, not just overdue totals", I.money], ["Business leaders", "Gets an early view of payment risk", I.users], ["Customer-facing teams", "Clears disputes and missing POs sooner", I.hand]].forEach(([h, b, img], i) => {
    const y = 1.3 + i * 0.73; card(s, 0.5, y, 5.6, 0.62, MIST); disc(s, 0.6, y + 0.08, 0.46, i % 2 ? NAVY : TEAL, img);
    T(s, h, { x: 1.2, y, w: 1.9, h: 0.62, fontSize: 13, bold: true, color: NAVY, valign: "middle" });
    T(s, b, { x: 3.1, y, w: 2.9, h: 0.62, fontSize: 12, valign: "middle" });
  });
  card(s, 6.35, 1.3, 3.15, 3.55, NAVY);
  T(s, "Measured on unseen test invoices", { x: 6.55, y: 1.42, w: 2.8, h: 0.4, fontSize: 12, bold: true, color: "CADCE8" });
  T(s, "64%", { x: 6.55, y: 1.85, w: 2.8, h: 0.75, fontSize: 44, bold: true, color: WHITE, fontFace: "Cambria" });
  T(s, "of late invoices sit in the riskiest 20% of the list (1,078 of 1,690)", { x: 6.55, y: 2.6, w: 2.8, h: 0.7, fontSize: 12, color: WHITE });
  T(s, "49%", { x: 6.55, y: 3.35, w: 2.8, h: 0.55, fontSize: 28, bold: true, color: AMB, fontFace: "Cambria" });
  T(s, "for a simple rule: \"late last time\" (821 of 1,690)", { x: 6.55, y: 3.9, w: 2.8, h: 0.6, fontSize: 12, color: WHITE });
  crit(s, "Criterion 6 · Benefit to the customer");
  s.addNotes("Now, does it work?\n\nWe tested the model on twelve and a half thousand invoices it had never seen. If the team works the riskiest twenty percent of the list, they reach sixty-four percent of all the invoices that were actually paid late.\n\nA simple rule, 'they were late last time', reaches forty-nine percent.\n\nSo the same effort finds about a third more of the late payments. On the left are the roles that benefit; those benefits are expected, and a pilot would measure them.");

  s = content("Benefit to the customer, from highest impact down", "Main story");
  s.addTable([[{ text: "Impact", options: { bold: true, color: WHITE, fill: { color: HEX.navy } } }, { text: "How this solution delivers it", options: { bold: true, color: WHITE, fill: { color: HEX.teal } } }, { text: "Evidence today", options: { bold: true, color: WHITE, fill: { color: HEX.amber } } }],
    [{ text: "Revenue for the client", options: { bold: true } }, "Cash arrives earlier; fewer cancellation notices, so more policies and premium are kept", "Expected; measured in a pilot"],
    [{ text: "Cost reduction for the client", options: { bold: true } }, "Collectors work the riskiest invoices first; fewer notices, reinstatements and write-offs", "Ranking measured: 64% vs 49%"],
    [{ text: "Performance for the client", options: { bold: true } }, "Disputes and missing POs found before the due date; steadier cash forecast; consistent, reviewed messages", "Shown in the working app"],
    [{ text: "Revenue or cost for Cognizant", options: { bold: true } }, "A new AI service in billing accounts we already support; a reusable build cuts delivery effort", "Proposed"],
    [{ text: "Performance for Cognizant", options: { bold: true } }, "Faster, tested delivery; a proven pattern of machine learning plus generative AI for other teams", "Built: 410 automated tests"]],
    { x: 0.5, y: 1.05, w: 9.0, colW: [2.3, 4.6, 2.1], fontSize: 11, color: HEX.ink, border: { type: "solid", color: HEX.grid, pt: 0.5 }, rowH: 0.56, fontFace: "Calibri", valign: "middle" });
  T(s, "Business effects on cash and cost are expected, not yet measured: a pilot with one team measures them.", { x: 0.5, y: 4.7, w: 9, h: 0.28, fontSize: 10.5, italic: true, color: SLATE });
  crit(s, "Criterion 6 · Benefit to the customer");
  s.addNotes("Here's the benefit, from the highest impact down.\n\nFor the client's revenue: cash comes in earlier, and fewer cancellation notices means more policies, and premium, are kept.\n\nFor the client's cost: collectors spend their time on the riskiest invoices, with fewer notices, reinstatements and write-offs.\n\nFor the client's performance: disputes and missing purchase orders surface before the due date, and every message is consistent and reviewed.\n\nAnd for Cognizant: a new AI service in accounts we already support, and a reusable build that cuts delivery effort.\n\nTo be clear, the ranking result is measured. The cash and cost effects are what a pilot would measure.");


  s = content("Industry trends: where receivables are heading", "Main story");
  [["AI agents enter finance", ["57% of finance teams are implementing or planning agentic AI (Gartner)", "54% of CFOs call AI agents a top 2026 priority (Deloitte)"], TEAL],
   ["Collections turn predictive", ["Leading receivables tools now predict late payment per invoice", "53% of late B2B payments come from invoice errors or disputes (HighRadius)"], NAVY],
   ["Governed AI, people in control", ["Industry guidance: permissions before autonomy", "AI recommends, a person approves, every step is logged"], AMB]].forEach(([h, items, col], i) => {
    const x = 0.5 + i * 3.05; card(s, x, 1.05, 2.85, 2.65, MIST);
    s.addShape(pres.shapes.OVAL, { x: x + 0.2, y: 1.22, w: 0.3, h: 0.3, fill: { color: col }, line: { type: "none" } });
    T(s, h, { x: x + 0.6, y: 1.15, w: 2.15, h: 0.45, fontSize: 14, bold: true, color: NAVY, valign: "middle" });
    bullets(s, items, { x: x + 0.2, y: 1.75, w: 2.5, h: 1.9, fontSize: 12, paraSpaceAfter: 6 });
  });
  card(s, 0.5, 3.85, 9.0, 0.8, "DCEFEA");
  T(s, [{ text: "Where we fit: ", options: { bold: true, color: TEAL } }, { text: "prediction plus a generative AI assistant for collectors, with a person approving every action. That is all three trends in one working app." }], { x: 0.75, y: 3.85, w: 8.5, h: 0.8, fontSize: 13, valign: "middle" });
  T(s, "Sources: Billtrust, Autonomous Agents for AR (citing Gartner and Deloitte), 2026; HighRadius blog and product pages; Microsoft Dynamics 365 payment predictions; Straive, 2026 Outlook: AI-Powered Collections; Zuora, AI Agents for AR, 2026.", { x: 0.5, y: 4.7, w: 9, h: 0.4, fontSize: 8.5, color: SLATE });
  crit(s, "Criterion 2 · Industry trends");
  s.addNotes("This lines up with where the industry is going.\n\nFirst, AI agents are entering finance. Gartner reports that most finance teams are implementing or planning agentic AI, and Deloitte says AI agents are a top priority for CFOs this year.\n\nSecond, collections are becoming predictive. The leading tools now predict late payment invoice by invoice, and about half of late B2B payments trace back to invoice errors or disputes, exactly what our notes signals catch.\n\nThird, the industry wants governed AI: AI recommends, a person approves, and everything is logged.\n\nOur app brings all three together, in one working prototype.");


  s = content("Competitors, and our advantage", "Main story");
  card(s, 0.5, 1.05, 4.0, 3.9, MIST);
  T(s, "Already in this space", { x: 0.7, y: 1.15, w: 3.6, h: 0.35, fontSize: 14, bold: true, color: NAVY });
  bullets(s, ["HighRadius: payment-date prediction, AI worklist, AR agents", "Billtrust: agentic receivables, payment signals", "Microsoft Dynamics 365 Finance: late-payment probability per invoice", "Quadient, Zuora: receivables automation with AI"], { x: 0.7, y: 1.55, w: 3.65, h: 2.4, fontSize: 12, paraSpaceAfter: 6 });
  T(s, "Strong vendors: we do not compete as a platform.", { x: 0.7, y: 4.25, w: 3.6, h: 0.55, fontSize: 11.5, italic: true, color: SLATE });
  card(s, 4.7, 1.05, 4.8, 3.9, "DCEFEA");
  T(s, "Our advantage", { x: 4.9, y: 1.15, w: 4.4, h: 0.35, fontSize: 14, bold: true, color: TEAL });
  bullets(s, ["Built for insurance billing: insured or broker, cancellation notices, voluntary book", "Designed to run inside the client's own environment, on its own data", "Notes-driven re-check 10 days before due, with plain reasons and a call brief", "A light layer beside the existing billing system: no platform replacement", "Hard to copy: insurance billing know-how plus access to the client's data and notes, where Cognizant already supports billing. No patent claimed."], { x: 4.9, y: 1.55, w: 4.45, h: 3.35, fontSize: 12, paraSpaceAfter: 5 });
  crit(s, "Criterion 3 · Competitive advantage");
  s.addNotes("Let's be honest about competition.\n\nThis space has strong players. HighRadius, Billtrust, and Microsoft Dynamics already predict late payments. We're not trying to be another platform.\n\nOur advantage is focus. It's built for insurance billing: insured or broker, cancellation notices, the voluntary book. It's designed to run inside the client's own environment, on their data. It re-checks with collector notes before the due date, and hands the collector a written next step. And it sits beside the existing billing system, so nothing gets replaced.\n\nWhat makes it hard to copy isn't a patent. It's insurance billing know-how, plus access to the client's data and notes, in accounts where Cognizant already supports billing.");


  s = content("Business opportunity and market potential", "Main story");
  [["$4.8 to 5.5 billion", "receivables automation market in 2025 (Grand View Research; Fortune Business Insights)"], ["About 13% a year", "expected growth into the early 2030s (same sources)"], ["23%", "of that market is banking, financial services and insurance, the largest user group (Mordor Intelligence)"]].forEach(([v, l], i) => {
    const y = 1.05 + i * 1.25; card(s, 0.5, y, 4.2, 1.1, i === 0 ? NAVY : MIST);
    T(s, v, { x: 0.7, y: y + 0.08, w: 3.8, h: 0.5, fontSize: 22, bold: true, color: i === 0 ? WHITE : NAVY, fontFace: "Cambria", valign: "middle" });
    T(s, l, { x: 0.7, y: y + 0.58, w: 3.8, h: 0.48, fontSize: 10.5, color: i === 0 ? "E3EEF3" : INK });
  });
  card(s, 4.9, 1.05, 4.6, 3.6, MIST);
  T(s, "How Cognizant could earn from it", { x: 5.1, y: 1.15, w: 4.2, h: 0.35, fontSize: 14, bold: true, color: NAVY });
  bullets(s, ["An add-on AI service in billing and application-support work we already deliver", "A reusable accelerator, priced per client deployment", "Discovery, pilot and implementation projects", "An outcome-based fee, linked to cash collected earlier or notices avoided"], { x: 5.1, y: 1.6, w: 4.25, h: 2.4, fontSize: 12, paraSpaceAfter: 6 });
  T(s, "A new revenue stream: AI-enabled receivables for insurance and other billing clients.", { x: 5.1, y: 3.95, w: 4.25, h: 0.6, fontSize: 11.5, bold: true, color: TEAL });
  T(s, "Monetization options are proposals for discussion; pricing is not set.", { x: 0.5, y: 4.75, w: 9, h: 0.25, fontSize: 10.5, italic: true, color: SLATE });
  crit(s, "Criterion 5 · Business opportunity");
  s.addNotes("The market is real and growing.\n\nReceivables automation is roughly a five-billion-dollar market today, growing about thirteen percent a year. And banking, financial services and insurance is its largest user group, at around a quarter of the market.\n\nFor Cognizant, there are four ways to earn from this: an add-on AI service in billing work we already deliver; a reusable accelerator priced per client; discovery, pilot and implementation projects; or an outcome-based fee, tied to cash collected earlier or notices avoided.\n\nThat's a new revenue stream: AI-enabled receivables, starting with insurance.");


  // ROI method
  s = content("How we estimate ROI, without client figures", "Main story");
  tag(s, PROP);
  const rf = [["3 IT figures", "Notices sent, premium on notices, late-payment accounts", "ext"], ["Model accuracy", "Test result: 60% flagged, 46% correct", "int"], ["Planning assumptions", "Low, middle, high; each labelled", "prop"], ["Excel calculator", "Formulas, no client data stored here", "key"], ["Outputs", "Net benefit, ROI, break-even success rate", "navy"]];
  rf.forEach(([h, b, k], i) => { const x = 0.5 + i * 1.84; box(s, x, 1.3, 1.62, 0.95, h, b, k); if (i < 4) arr(s, x + 1.63, 1.775, x + 1.83, 1.775); });
  T(s, [{ text: "ROI = ", options: { bold: true, color: NAVY } }, { text: "(admin savings + earlier cash + bad debt avoided \u2212 extra follow-up \u2212 running cost) \u00f7 running cost" }], { x: 0.5, y: 2.42, w: 9, h: 0.3, fontSize: 12 });
  card(s, 0.5, 2.85, 3.0, 2.1, "DCEFEA");
  bullets(s, [{ text: "Why break-even leads", options: { bold: true, color: TEAL } }, "Answers \"what must be true for this to pay off?\"", "Needs no client totals in the deck", "Example: pays off if early contact prevents 13% of flagged notices (sample inputs)"], { x: 0.65, y: 2.92, w: 2.75, h: 2.0, fontSize: 11 });
  card(s, 3.7, 2.85, 5.8, 2.1, MIST);
  bullets(s, [{ text: "Conditions and caveats", options: { bold: true, color: AMB } }, "Client agrees which business is in scope", "Early contact allowed by regulation and broker agreements", "Built from IT data plus typical planning assumptions, each labelled; not yet confirmed by Finance", "Accuracy from public B2B invoices: re-measured on client data", "Final ROI recalculated from pilot results at the last gate", "Client figures entered offline, inside company systems"], { x: 3.85, y: 2.92, w: 5.55, h: 2.0, fontSize: 10.5, paraSpaceAfter: 2 });
  crit(s, "Criterion 5 · Business opportunity");
  s.addNotes("How do we put a number on the return, without exposing client figures?\n\nWe built an Excel calculator. A client enters just three figures from their own IT systems, offline: notices sent, premium on those notices, and accounts with a late payment. Everything else, the model's tested accuracy and the planning assumptions, is pre-filled and labelled.\n\nIt returns the net benefit, the ROI, and most usefully, the break-even point: what must be true for this to pay off. With sample inputs, it pays for itself if early contact prevents about thirteen percent of the flagged notices.");

  s = content("Scalable and reusable: configure, do not rebuild", "Main story");
  [["Already reusable in the build", ["One score() function: swap the model, keep the app", "Data contract and quality rules for any invoice source", "Settings in files: reason words, masking, message templates, AI prompts", "Cut-offs and grace period adjustable", "Already runs on two different public datasets"], TEAL, "DCEFEA"],
   ["To set up a new business", ["Map its fields to the data contract", "Set grace period, cut-offs and labels", "Retrain on its own invoice history", "Switch on notes only if they beat history alone", "Pilot with one team, then scale"], NAVY, MIST],
   ["Where it applies", ["Other insurance carriers and lines of business", "Utilities, telecom, distribution: any invoice-based billing", "Other Cognizant teams facing late payments", "Path to a packaged asset: connectors, training pipeline, app and the guarded AI module"], AMB, "FBEFD9"]].forEach(([h, items, col, fill], i) => {
    const x = 0.5 + i * 3.05; card(s, x, 1.05, 2.85, 3.9, fill);
    T(s, h, { x: x + 0.18, y: 1.12, w: 2.5, h: 0.5, fontSize: 13.5, bold: true, color: col, valign: "middle" });
    bullets(s, items, { x: x + 0.18, y: 1.65, w: 2.55, h: 3.25, fontSize: 11.5, paraSpaceAfter: 5 });
  });
  crit(s, "Criterion 7 · Scalable and reusable");
  s.addNotes("Finally, it's built to be reused, by configuring, not rebuilding.\n\nThe app talks to the model through one function, so the model can change without touching the app. The data contract and quality rules work for any invoice source. Reason words, masking, message templates and AI prompts all sit in settings files. And it already runs on two different public datasets.\n\nTo set up a new business, you map its fields, set its grace period and cut-offs, retrain on its history, and pilot with one team.\n\nThe same pattern fits other insurers, utilities, telecom, any invoice-based billing, and other Cognizant teams. That's the path to a packaged asset.");

  // 26 Conclusion
    s = pres.addSlide({ masterName: "DARK", sectionTitle: "Main story" });
  T(s, "Conclusion and business opportunity", { x: 0.6, y: 0.35, w: 8.8, h: 0.6, fontSize: 26, bold: true, color: WHITE, fontFace: "Cambria" });
  T(s, "“We have developed an application that helps identify payment risks before invoices become overdue. By combining predictive insights, invoice-level explanations, and updated risk assessments, the solution creates an opportunity to move from reactive collections toward proactive receivables management. With appropriate client data integration, security, validation, and operational controls, the application can be evaluated for enterprise deployment.”", { x: 0.6, y: 1.0, w: 8.8, h: 1.55, fontSize: 13, italic: true, color: "CADCE8", fontFace: "Cambria" });
  [["Demonstrated", "Ranking that beats a simple rule on unseen invoices; 64% of late invoices in the riskiest 20%", "7FD1B9"], ["Implemented", "Working app: two checks, reasons, bands, AI reminder and call brief with human approval", "A8DC8F"], ["Needed for production", "Client data, connectors, security, MLOps, real notes, fairness fixes", AMB], ["Opportunity", "A pilot with one team to measure cash and effort benefits", "8FB3D9"]].forEach(([h, b, col], i) => { const x = 0.6 + i * 2.25; s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: 2.8, w: 2.05, h: 2.1, rectRadius: 0.06, fill: { color: "13496D" }, line: { color: col, width: 1.5 } }); T(s, h, { x: x + 0.15, y: 2.9, w: 1.8, h: 0.35, fontSize: 13, bold: true, color: col }); T(s, b, { x: x + 0.15, y: 3.3, w: 1.8, h: 1.5, fontSize: 11, color: WHITE }); });
  s.addNotes("To wrap up.\n\nWe've shown a working app that predicts late payment before the due date, explains why, and helps a person act early, with machine learning for the prediction and generative AI for the writing.\n\nIt's measured on unseen invoices, it beats a simple rule, and it's built on public and synthetic data only, with no client data.\n\nThe next step is a pilot with one billing team, on their own invoices and notes, to measure the cash and the effort saved.\n\nThank you.");

  divider("1", "Appendix 1: the application", "Pages, dashboard, invoice detail and the Actions page.", "B Application");
  // 5 Overview
  s = content("Application overview: six pages, two views", "B Application");
  bound(s, 0.5, 1.05, 4.4, 3.9, "Streamlit app (built)", TEAL);
  box(s, 0.7, 1.38, 4.0, 0.42, "Sidebar: dataset lock · IT or Business View · date", null, "navy");
  [["Start here", "Walkthrough, what \"late\" means"], ["Today's run", "Score tonight's batch, run log, summary"], ["Invoices", "Ranked table, detail, why, draft"], ["Actions", "Worklist, simulated Outbox, action log"], ["Evidence and charts", "Test-set results, 11 charts"], ["Trust and limits", "Fairness, limits, what it cannot do"]].forEach(([h, b], i) => box(s, 0.7, 1.9 + i * 0.44, 4.0, 0.38, h + ": " + b, null, "int"));
  box(s, 0.7, 4.65 - 0.05, 1.9, 0.3, "score() model hook", null, "key"); box(s, 2.8, 4.6, 1.9, 0.3, "Precomputed files", null, "key");
  shot(s, "start", 5.15, 1.05, 4.35, 3.0);
  T(s, "Actual app: Start here page with the dataset lock", { x: 5.15, y: 4.0, w: 4.35, h: 0.25, fontSize: 10, color: SLATE });
  bullets(s, ["Invoice-day check: public invoice set", "10-day check: IBM set plus synthetic notes"], { x: 5.15, y: 4.3, w: 4.35, h: 0.65, fontSize: 12 });
  s.addNotes("This is the module structure of the real app. The user first locks one dataset in the sidebar: the invoice set for the invoice-day check, or the IBM set for the 10-day check. Every page then shows only that dataset. Five pages: Start here explains the app and what late means; Today's run scores tonight's batch and shows the summary; Invoices is the ranked worklist with the invoice detail and the 'why this invoice' panel; Evidence and charts shows test-set results; Trust and limits states fairness results and what the app cannot do yet. Underneath, every score goes through one function, score(), which is the hook a production prediction service would replace. The screenshot on the right is the real app. Likely question: is this the dashboard? Yes; the 'dashboard' is the Today's run summary, next slide.");

  // 6 Dashboard
  s = content("The risk dashboard: Today's run summary", "B Application");
  shot(s, "today", 0.5, 1.05, 4.9, 3.95);
  [["9,654", "invoices in tonight's batch", NAVY], ["1,189 · 2,777 · 5,688", "High risk · Medium risk · Low risk", RED], ["$312.1M", "total outstanding value", NAVY], ["$31.2M", "estimated late-payment exposure (all bands)", TEAL], ["$18.8M", "exposure in High risk alone", RED]].forEach(([v, l, col], i) => {
    const y = 1.05 + i * 0.66; T(s, v, { x: 5.7, y, w: 3.8, h: 0.36, fontSize: 18, bold: true, color: col, fontFace: "Cambria" }); T(s, l, { x: 5.7, y: y + 0.34, w: 3.8, h: 0.26, fontSize: 11 });
  });
  card(s, 5.7, 4.4, 3.8, 0.6, MIST);
  T(s, "Exposure = amount × probability, a ranking aid, not expected loss. Risk trends over time: not implemented.", { x: 5.8, y: 4.4, w: 3.6, h: 0.6, fontSize: 10.5, valign: "middle" });
  s.addNotes("This is the real Today's run screen after pressing 'Run today's batch'. The app replays February to May 2020 invoices from the public set as if they arrived today; the scores are exactly what they were on the real dates. 9,654 invoices are scored: 1,189 High risk, 2,777 Medium risk, 5,688 Low risk. Total outstanding value is $312.1 million. Estimated late-payment exposure is the sum of amount times probability: $31.2 million in all, $18.8 million in the High risk band. Say clearly: exposure ranks invoices by cash impact; it is not a forecast of money lost, because a late invoice is usually still paid. High risk, Medium risk and Low risk are the app's words for high, medium and low risk. Trends over time are not built. Transition: open one invoice.");

  // 7 Invoice detail
  s = content("Invoice-level prediction: one invoice, opened", "B Application");
  shot(s, "inv_detail", 0.5, 1.05, 5.4, 3.95);
  [["Invoice", "Customer 0400 · CAD 265,502 (USD 199,127) · due in 19 days"], ["Probability", "73%, about 7 in 10: an estimate, not a guarantee"], ["Risk band", "High risk (cut-off 14.1%)"], ["Action", "Review, not chase: this business unit fails our fairness check, so a person checks first"], ["Stage", "Invoice-day check, scored in today's run"], ["Follow-up", "Reminder drafts are offered only for chase invoices"]].forEach(([h, b], i) => {
    const y = 1.05 + i * 0.66; T(s, h, { x: 6.15, y, w: 3.35, h: 0.25, fontSize: 11, bold: true, color: TEAL }); T(s, b, { x: 6.15, y: y + 0.24, w: 3.35, h: 0.42, fontSize: 11 });
  });
  s.addNotes("This is the real invoice detail for the top invoice in the replay: Customer 0400, masked. The amount is 265,502 Canadian dollars, shown as 199,127 US dollars at our 0.75 rate. The estimate is 73%, in the High risk band. Notice the action: 'review: check before acting', not 'chase'. That is our fairness rule at work: this business unit fails the fairness check, so the app routes it to a person instead of a direct chase. Reminder drafts are offered only for chase invoices, so none is offered here. The 'why this invoice' panel is next slide. Likely question: why is the probability shown as 'about 7 in 10'? Because plain words help people treat it as an estimate.");

  // 9 Prediction to action
  s = content("From prediction to business action", "B Application");
  const rows9 = [["Late-payment history", "History reasons in \"why this invoice\"", "Chase: early reminder"], ["Missing purchase order", "Signal S2 from notes (10-day check)", "Contact customer for the PO"], ["Open invoice dispute", "Signal S1 with reason", "Review with billing or sales"], ["Customer promise to pay", "Signal S3 with promised date", "Review: does the risk still hold?"], ["Unresolved communication", "Contacts in 30 days, tone (S5, S6)", "Review and follow up"]];
  [["Situation", 0.5, 2.2], ["What the app shows", 2.8, 3.3], ["Suggested follow-up", 6.2, 3.3]].forEach(([h, x, w]) => T(s, h, { x, y: 1.0, w, h: 0.28, fontSize: 11, bold: true, color: SLATE }));
  rows9.forEach((r, i) => { const y = 1.3 + i * 0.44; card(s, 0.5, y, 9.0, 0.38, i % 2 ? WHITE : MIST); T(s, r[0], { x: 0.6, y, w: 2.1, h: 0.38, fontSize: 11.5, bold: true, color: NAVY, valign: "middle" }); T(s, r[1], { x: 2.8, y, w: 3.3, h: 0.38, fontSize: 11.5, valign: "middle" }); T(s, r[2], { x: 6.2, y, w: 3.2, h: 0.38, fontSize: 11.5, valign: "middle" }); });
  [["Automated", "Scoring, ranking, risk band, reasons, exposure", TEAL], ["Suggested", "Action (chase, review, monitor), a reminder draft or call brief, from a template or AI", AMB], ["Needs an employee", "Approve or reject the draft, send it (simulated Outbox), set follow-up status", NAVY]].forEach(([h, b, col], i) => { const x = 0.5 + i * 3.05; s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: 3.65, w: 2.85, h: 1.3, rectRadius: 0.06, fill: { color: WHITE }, line: { color: col, width: 1.5 } }); T(s, h, { x: x + 0.15, y: 3.75, w: 2.55, h: 0.3, fontSize: 13, bold: true, color: col }); T(s, b, { x: x + 0.15, y: 4.1, w: 2.55, h: 0.8, fontSize: 11.5 }); if (i < 2) arr(s, x + 2.87, 4.3, x + 3.03, 4.3); });
  s.addNotes("The table maps typical situations to what the app shows and what a collector would do. History-driven risk appears in the 'why this invoice' panel. The note signals S1 to S7 appear only in the 10-day check. The three boxes at the bottom are the line between machine and person. Automated: scoring, ranking, bands, reasons and exposure. Suggested: the action word and a reminder draft filled from a template; the prototype makes no AI call to write it, and it limits drafts to five per session. Needs an employee: approving or rejecting the draft, sending it to the simulated Outbox and setting a follow-up status on the Actions page. Nothing ever leaves the app. Transition: here is how we will demo it live.");

  // Actions page
  s = content("The Actions page: from draft to follow-up", "B Application");
  shot(s, "actions", 0.5, 1.05, 4.3, 3.95);
  bullets(s, [{ text: "What a collector does here", options: { bold: true, color: NAVY } }, "Worklist: High risk invoices with no follow-up yet, oldest due date first (1,119 in the replay)", "Open one in Invoices: approve or reject its reminder draft", "Send (simulated): the draft moves to the Outbox; nothing leaves the app", "Set status: Contacted, Promised to pay, Disputed or Resolved, with a date and a note", "Action log: every step, newest first, with a CSV download (masked names only)"], { x: 5.0, y: 1.1, w: 4.5, h: 3.2, fontSize: 12.5 });
  card(s, 5.0, 4.35, 4.5, 0.65, "FBEFD9");
  T(s, "Kept for the browser session only. In a client deployment this becomes real sending with an audit log and a database.", { x: 5.12, y: 4.35, w: 4.3, h: 0.65, fontSize: 10.5, valign: "middle" });
  s.addNotes("This is the real Actions page, added after the first demo cut. The worklist lists High risk invoices that nobody has acted on yet, oldest due date first. From here a collector opens the invoice, approves or rejects the reminder draft, presses Send (simulated) so the draft lands in the Outbox, and records a follow-up status such as Promised to pay with a date and a short note. Every step lands in the action log, which can be downloaded as a CSV with masked customer labels only. Be clear: this is simulated and kept for the browser session only; in a client deployment the same flow sends real emails after approval and stores everything in a database with an audit trail.");

  // ============ C
  divider("2", "Appendix 2: technical build", "How the system works inside: data, features, model, thresholds, explanations and evidence.", "C Technical");

  // 11 Architecture
  s = content("Overall technical architecture (as built)", "C Technical");
  bound(s, 0.5, 1.05, 4.15, 3.85, "Offline build (Python notebooks, local)", TEAL);
  [["Public data download", "SHA-256 checked; raw data never in git"], ["Validate and clean", "Quality rules Q1 to Q13"], ["Build features", "Customer history as of scoring time"], ["Train and evaluate", "scikit-learn, XGBoost (compare), MLflow"], ["Freeze models", "joblib + model card JSON"]].forEach(([h, b], i) => { box(s, 0.7, 1.35 + i * 0.7, 3.75, 0.58, h, b); if (i < 4) arr(s, 2.575, 1.93 + i * 0.7, 2.575, 2.05 + i * 0.7); });
  box(s, 4.85, 2.55, 1.0, 1.0, "Pre-compute", "checks, parquet, JSON", "key");
  arr(s, 4.45, 4.44, 5.35, 4.44); arr(s, 5.35, 4.44, 5.35, 3.57);
  bound(s, 6.05, 1.05, 3.45, 3.85, "Streamlit app on Community Cloud", TEAL);
  [["UI pages", "Streamlit 1.67"], ["score() prediction", "src/model/predict.py"], ["Risk band", "thresholds.json cut-offs"], ["Reasons", "logistic terms per invoice"], ["Drafts and call brief", "template, or Claude API (masked)"]].forEach(([h, b], i) => { box(s, 6.25, 1.35 + i * 0.7, 3.05, 0.58, h, b); });
  arr(s, 5.87, 3.05, 6.23, 3.05);
  T(s, "No database in the prototype: the app reads pre-computed files. Its only outside call is the optional Claude API, with masked fields.", { x: 0.5, y: 4.95, w: 9, h: 0.25, fontSize: 10.5, italic: true, color: RED });
  s.addNotes("This is the real architecture. Left, the offline build runs in Python notebooks: public data is downloaded and checked by SHA-256, validated against quality rules Q1 to Q13, turned into features using only history available at scoring time, trained and evaluated with scikit-learn (XGBoost was trained only for comparison, runs are tracked in MLflow), then frozen as joblib files with a model card in JSON. Middle, a pre-compute step checks that cut-offs match, copies charts and writes the parquet and JSON files the app needs. Right, the Streamlit app on Streamlit Community Cloud, deployed from a private GitHub repo. Its pages call score() in src/model/predict.py, apply cut-offs from thresholds.json, show logistic-regression reasons, and write reminder drafts and call briefs, from a template or through the Claude API using masked fields only. Important for technical reviewers: there is no API layer, no backend service and no database; API endpoints and a database schema are not confirmed in project materials because they do not exist yet. Likely question: why no database? The prototype is read-only and single-session; a database belongs in the enterprise design.");

  // 12 Data pipeline
  s = content("Data sources and pipeline", "C Technical");
  [["Invoice set (Kaggle)", "50,000 rows · CC BY-NC", "ext"], ["IBM AR set", "2,466 invoices", "ext"], ["Synthetic notes", "seed 42, masked", "int"]].forEach(([h, b, k], i) => box(s, 0.5, 1.1 + i * 0.72, 1.85, 0.6, h, b, k));
  const pipe = [["Validate", "1,161 duplicates, 6 non-RV, 131 bad due dates dropped"], ["Clean", "Rare codes → OTHER · CAD at 0.75 · names masked"], ["History as of scoring time", "Only invoices already paid before it"], ["Model-ready row", "11 inputs (Stage 1)"]];
  pipe.forEach(([h, b], i) => { const x = 2.7 + i * 1.73; box(s, x, 1.45, 1.55, 1.1, h, b, i === 3 ? "key" : "int"); if (i < 3) arr(s, x + 1.57, 2.0, x + 1.71, 2.0); });
  arr(s, 2.37, 1.4, 2.68, 1.8); arr(s, 2.37, 2.12, 2.68, 2.0); arr(s, 2.37, 2.84, 2.68, 2.2);
  T(s, "Example: raw columns → model input (invoice 2960628914)", { x: 0.5, y: 3.35, w: 9, h: 0.25, fontSize: 11.5, bold: true, color: NAVY });
  s.addTable([[{ text: "Raw", options: { bold: true, color: WHITE, fill: { color: HEX.slate } } }, { text: "Value", options: { bold: true, color: WHITE, fill: { color: HEX.slate } } }, { text: "Model input", options: { bold: true, color: WHITE, fill: { color: HEX.teal } } }, { text: "Value", options: { bold: true, color: WHITE, fill: { color: HEX.teal } } }],
    ["total_open_amount, invoice_currency", "265,502.04 CAD", "log_amount", "log of amount"], ["cust_payment_terms", "CA10", "payment_terms, terms_days", "CA10, 10"], ["name_customer", "(masked)", "Customer 0400", "display only"], ["217 earlier paid invoices", "clear dates", "hist_late_share, hist_n_paid", "0.89, 217"]],
    { x: 0.5, y: 3.62, w: 9.0, colW: [2.5, 1.8, 2.7, 2.0], fontSize: 10, color: HEX.ink, border: { type: "solid", color: HEX.grid, pt: 0.5 }, rowH: 0.27, fontFace: "Calibri" });
  s.addNotes("Three sources: the public Kaggle invoice set, 50,000 rows under a non-commercial licence; the IBM accounts-receivable set, 2,466 invoices; and synthetic collector notes generated with a fixed seed and masked. Validation drops 1,161 exact duplicates, 6 rows with a document type other than RV and 131 rows whose due date is before the invoice date; other rules fail the run instead of dropping data. Cleaning groups rare payment-term codes into OTHER, converts CAD at an approximate 0.75 and masks customer names. Customer history uses only invoices already paid before the scoring time. The table traces one real invoice from raw columns to model inputs. Known limitations: the CAD rate is approximate; the IBM set does not state its currency; notes are synthetic. Transition: what exactly are we predicting?");

  // 13 Target
  s = content("Defining the prediction target", "C Technical");
  s.addShape(pres.shapes.LINE, { x: 0.8, y: 1.9, w: 8.4, h: 0, line: { color: HEX.grid, width: 3 } });
  s.addShape(pres.shapes.RECTANGLE, { x: 4.0, y: 1.72, w: 1.6, h: 0.36, fill: { color: "DCEFEA" }, line: { type: "none" } });
  T(s, "3 calendar days grace", { x: 4.0, y: 1.25, w: 1.6, h: 0.4, fontSize: 11, bold: true, color: TEAL, align: "center" });
  [[1.0, "Invoice date"], [4.0, "Contractual due date"], [5.6, "Due + 3 days"]].forEach(([x, l]) => { s.addShape(pres.shapes.LINE, { x, y: 1.65, w: 0, h: 0.5, line: { color: NAVY, width: 1.5 } }); T(s, l, { x: x - 0.8, y: 2.2, w: 1.6, h: 0.3, fontSize: 11, bold: true, align: "center", color: NAVY }); });
  [[4.9, "Paid day 2: on time", GRN], [7.4, "Paid day 5: late", RED]].forEach(([x, l, col]) => { s.addShape(pres.shapes.OVAL, { x: x - 0.12, y: 1.78, w: 0.24, h: 0.24, fill: { color: col }, line: { type: "none" } }); T(s, l, { x: x - 0.9, y: 2.55, w: 1.8, h: 0.3, fontSize: 11, align: "center", color: col, bold: true }); });
  card(s, 0.5, 3.05, 4.35, 1.9, MIST);
  bullets(s, [{ text: "Rule", options: { bold: true, color: NAVY } }, "Late = paid more than 3 calendar days after the contractual due date", "Label 1 = late, 0 = not late: binary classification", "Open invoices have no label and are never in any metric"], { x: 0.7, y: 3.15, w: 4.0, h: 1.75, fontSize: 12 });
  card(s, 5.15, 3.05, 4.35, 1.9, MIST);
  bullets(s, [{ text: "Why it matters", options: { bold: true, color: NAVY } }, "Late rate: 14.6% training, 13.5% test (invoice set); 35.9% test (IBM set)", "The 3-day grace is a business assumption; changing it means relabel, retrain, re-test", "Sensitivity at 0, 5 and 7 days reported only as support"], { x: 5.35, y: 3.15, w: 4.0, h: 1.75, fontSize: 12 });
  s.addNotes("The business definition becomes the label. An invoice is late if it is paid more than 3 calendar days after its contractual due date; calendar days, not business days, as fixed in the data contract (D-012, D-056). Paid on day 2 after the due date counts as on time; day 5 counts as late. That makes this binary classification. Open invoices have no outcome yet, so they are never used in any metric. Why it matters: the label sets the late rate the model learns, 14.6% in training and 13.5% in the test period for the invoice set. The 3-day grace is our business assumption, not something in the data; a client might choose another, and that would mean relabelling, retraining and re-testing. Transition: what goes into the model?");

  // 14 Features
  s = content("Feature engineering: actual model inputs", "C Technical");
  const fcol = (x, w, head, col, items) => { card(s, x, 1.05, w, 2.75, MIST); T(s, head, { x: x + 0.15, y: 1.12, w: w - 0.3, h: 0.45, fontSize: 12, bold: true, color: col }); bullets(s, items, { x: x + 0.15, y: 1.6, w: w - 0.3, h: 2.15, fontSize: 10.5, paraSpaceAfter: 2 }); };
  fcol(0.5, 2.85, "Invoice (Stage 1)", TEAL, ["log_amount: invoice amount", "payment_terms: terms code", "terms_days: days to due", "business_code: business unit"]);
  fcol(3.5, 2.95, "Customer history (Stage 1 and 2)", NAVY, ["hist_n_paid: paid invoices on record", "hist_late_share: share paid late", "hist_avg_days_late: capped ±90", "hist_std_days_late, hist_last_late", "hist_days_since_last_late", "hist_group: none, limited, enough"]);
  fcol(6.6, 2.9, "Added at Stage 2 (IBM set)", AMB, ["paperless, country_code", "has_invoice_note", "S1 dispute · S2 missing PO", "S3 promise to pay (+ date gap)", "S4 escalation · S5 contacts 30 days", "S6 tone · S7 open claim"]);
  card(s, 0.5, 3.95, 9.0, 1.05, "FBEFD9");
  bullets(s, [{ text: "Leakage prevention (automated tests on every run)", options: { bold: true, color: NAVY } }, "Clear date, days late and the label are never inputs for the same invoice · History uses only invoices paid before the scoring time · The Disputed flag is never a deployed input · Time-based split, never random"], { x: 0.65, y: 4.0, w: 8.7, h: 0.95, fontSize: 11 });
  s.addNotes("These are the exact inputs from the saved model cards. Stage 1 uses 11 inputs: four about the invoice and seven about the customer's payment history. History is computed only from invoices already paid before the scoring time, and a customer with no history is marked explicitly rather than given an average lateness of zero; that is the history group. Stage 2, on the IBM set, adds paperless billing, country, whether a note exists and the seven note signals S1 to S7. Leakage prevention is the part technical reviewers care about most: the payment date, days late and the label are never inputs for the same invoice; history uses only earlier paid invoices; the Disputed flag from the IBM set is used only to anchor synthetic notes and an evaluation-only ceiling model, never as a deployed input; and the split is by time. Automated tests enforce these rules. Transition: how was the model built?");

  // 15 Model development
  s = content("Model development: from training to prediction", "C Technical");
  const md = [["Training data", "Invoices before Oct 1, 2019 · 24,634"], ["Rolling validation", "Time-ordered folds"], ["Compare models", "Logistic vs XGBoost"], ["Select and freeze", "Logistic (D-119) · joblib + card"], ["Test once", "Oct 2019 to Feb 2020 · 12,526"], ["Pre-compute and score", "score() in the app"]];
  md.forEach(([h, b], i) => { const x = 0.5 + i * 1.53; box(s, x, 1.1, 1.38, 0.95, h, b, i === 3 ? "key" : "int"); if (i < 5) arr(s, x + 1.39, 1.575, x + 1.52, 1.575); });
  T(s, "Why logistic regression", { x: 0.5, y: 2.3, w: 4.4, h: 0.3, fontSize: 13, bold: true, color: NAVY });
  s.addTable([[{ text: "", options: { fill: { color: HEX.mist } } }, { text: "Logistic (chosen)", options: { bold: true, fill: { color: HEX.mist } } }, { text: "XGBoost", options: { bold: true, fill: { color: HEX.mist } } }],
    ["Validation: top-20% catch", "63.4%", "62.8%"], ["Validation: AUC", "0.82", "0.83"], ["Test: AUC (seen once)", "0.845", "0.850"], ["Test: late in top 20%", "1,078", "1,097"]], { x: 0.5, y: 2.65, w: 4.4, colW: [2.0, 1.25, 1.15], fontSize: 11, color: HEX.ink, border: { type: "solid", color: HEX.grid, pt: 0.5 }, rowH: 0.3, fontFace: "Calibri" });
  bullets(s, ["Supervised binary classification: late or not", "Chosen on validation, before the test: similar accuracy, simpler reasons", "Test set used once; XGBoost's small edge there did not reopen the choice", "Hyperparameter search: [" + NC + "]", "Inference: the frozen model scores each row in the app; one probability per invoice"], { x: 5.2, y: 2.3, w: 4.3, h: 2.7, fontSize: 11.5 });
  s.addNotes("Supervised binary classification: each past invoice is labelled late or not late. Training uses invoices posted before October 1, 2019, 24,634 of them. Choices were made on time-ordered rolling validation folds. We compared logistic regression with XGBoost; on validation they were close, and logistic regression caught slightly more late invoices in the riskiest 20% (63.4% versus 62.8%), while XGBoost had a slightly higher AUC. We chose logistic regression (decision D-119) because its reasons are simple and exact. The model is frozen with joblib and a JSON model card holding the data's SHA-256, then tested once on October 2019 to February 2020. On the test, XGBoost was marginally better (1,097 versus 1,078 in the top 20%); we report it and did not change the choice, because re-choosing on the test set would make the test meaningless. Whether a hyperparameter search was run is not confirmed in project materials. At inference the app loads the frozen model and score() returns one probability per invoice.");

  // 16 Classification
  s = content("From probability to risk band", "C Technical");
  T(s, "73%", { x: 0.5, y: 1.1, w: 1.6, h: 0.75, fontSize: 40, bold: true, color: RED, fontFace: "Cambria" });
  T(s, "model estimate for invoice 2960628914", { x: 2.1, y: 1.2, w: 2.3, h: 0.6, fontSize: 11 });
  s.addTable([[{ text: "Risk band", options: { bold: true, fill: { color: HEX.mist } } }, { text: "Business View gloss", options: { bold: true, fill: { color: HEX.mist } } }, { text: "Action: IT / Business", options: { bold: true, fill: { color: HEX.mist } } }],
    [{ text: "High risk", options: { bold: true, color: HEX.red } }, "likely late", "chase / Contact early"], [{ text: "Medium risk", options: { bold: true, color: HEX.amber } }, "watch", "review / Check first"], [{ text: "Low risk", options: { bold: true, color: HEX.green } }, "likely on time", "monitor / Keep an eye on"]],
    { x: 4.6, y: 0.98, w: 4.4, colW: [1.1, 1.3, 2.0], fontSize: 9.5, color: HEX.ink, border: { type: "solid", color: HEX.grid, pt: 0.5 }, rowH: 0.22, fontFace: "Calibri" });
  const bandsx = [["Low risk", "below 5.9%", GRN, "Monitor", 0.5, 3.2], ["Medium risk", "5.9% to 14.1%", AMB, "Review", 3.75, 2.6], ["High risk", "14.1% and above", RED, "Chase (or review if fairness flag)", 6.4, 3.1]];
  bandsx.forEach(([h, r, col, act, x, w]) => { s.addShape(pres.shapes.RECTANGLE, { x, y: 2.05, w, h: 0.55, fill: { color: col }, line: { type: "none" } }); T(s, h + " · " + r, { x: x + 0.1, y: 2.05, w: w - 0.2, h: 0.55, fontSize: 12, bold: true, color: WHITE, valign: "middle" }); T(s, act, { x, y: 2.65, w, h: 0.3, fontSize: 11, color: INK }); });
  arr(s, 9.2, 1.75, 9.2, 2.0, RED);
  card(s, 0.5, 3.15, 4.35, 1.85, MIST);
  bullets(s, [{ text: "How the cut-offs were set", options: { bold: true, color: NAVY } }, "On validation data: riskiest 20% = High risk, next 30% = Medium risk (D-105)", "Low numbers because only about 1 in 7 invoices is late", "Stage 2 cut-offs: 74.0% and 37.0%"], { x: 0.65, y: 3.22, w: 4.1, h: 1.75, fontSize: 11.5 });
  card(s, 5.15, 3.15, 4.35, 1.85, MIST);
  bullets(s, [{ text: "Effect on precision and recall", options: { bold: true, color: NAVY } }, "At 14.1%: precision 46%, recall 60% (test)", "Raise the cut-off: fewer false alarms, more misses", "Users can move cut-offs in Today's run; a probability never changes"], { x: 5.3, y: 3.22, w: 4.1, h: 1.75, fontSize: 11.5 });
  s.addNotes("The model outputs a probability, for example 73% for our sample invoice. Bands are our own cut-offs on that probability, not labels from the data. They were fixed on validation data before the test: the riskiest 20% of invoices are High risk (from 14.1%), the next 30% Medium risk (from 5.9%), the rest Low risk. The numbers look low because only about one invoice in seven is late, so 14% is already double the average risk. Stage 2 has its own cut-offs, 74.0% and 37.0%, because the IBM set's late rate is higher. Threshold trade-off: at 14.1% the test precision is 46% and recall 60%; raising the cut-off means fewer false alarms but more missed late invoices. Users can move the cut-offs with sliders on Today's run; that changes bands and actions, never the probability itself. Two overrides: invoices due on receipt are shown as monitor because there is no time to act early, and groups that fail the fairness check are routed to review.");

  // 17 Explainability
  s = content("Explainability: global influence and invoice-level reasons", "C Technical");
  s.addChart(pres.charts.BAR, [{ name: "Average influence", labels: ["Payment terms code", "Business unit", "History group", "Share paid late", "Days since last late", "Paid invoices on record", "Invoice amount", "Last invoice late"], values: [0.677, 0.596, 0.42, 0.364, 0.309, 0.156, 0.111, 0.074] }], {
    x: 0.5, y: 1.05, w: 4.4, h: 3.2, barDir: "bar", chartColors: [HEX.navy], showTitle: true, title: "Global: average influence across 9,654 invoices", titleFontSize: 11, titleColor: HEX.navy, titleFontFace: "+mn-lt",
    catAxisLabelColor: HEX.ink, catAxisLabelFontSize: 10, catAxisLabelFontFace: "+mn-lt", valAxisHidden: true, valGridLine: { style: "none" }, catGridLine: { style: "none" }, showLegend: false, catAxisOrientation: "maxMin", showValue: false });
  s.addChart(pres.charts.BAR, [{ name: "Push toward late", labels: ["Paid late on 194 of last 217", "Payment terms code CA10", "Most recent invoice paid late", "Past invoices 6 days late on average", "217 paid invoices on record"], values: [2.11, 0.56, 0.14, 0.06, 0.02] }], {
    x: 5.1, y: 1.05, w: 4.4, h: 3.2, barDir: "bar", chartColors: [HEX.red], showTitle: true, title: "Local: why invoice 2960628914 is 73%", titleFontSize: 11, titleColor: HEX.navy, titleFontFace: "+mn-lt",
    catAxisLabelColor: HEX.ink, catAxisLabelFontSize: 10, catAxisLabelFontFace: "+mn-lt", valAxisHidden: true, valGridLine: { style: "none" }, catGridLine: { style: "none" }, showLegend: false, catAxisOrientation: "maxMin", showValue: false });
  card(s, 0.5, 4.35, 9.0, 0.65, MIST);
  T(s, "Method: logistic-regression terms (weight × input) per invoice. The app lists terms that push toward late; terms that push toward on time appear on the Evidence page. Association, not cause.", { x: 0.65, y: 4.35, w: 8.7, h: 0.65, fontSize: 11, valign: "middle" });
  s.addNotes("Two different views. Left, global: the average size of each input's push across the 9,654 replay invoices, from the logistic terms. Payment terms code and business unit move estimates most on average, then the history group and the share of past invoices paid late. Right, local: the reasons for one invoice, the same five the app shows in 'why this invoice'. For invoice 2960628914 the customer's record of paying late on 194 of the last 217 invoices dominates. Method: because the model is logistic regression, each input's contribution is exactly its weight times its scaled value, so no approximation method such as SHAP is needed (SHAP is installed but not used by the app). The app lists the terms that push toward late; the terms that push toward on time, such as some payment-term codes, appear in the Evidence page chart. Say clearly: these are associations in past data, not proof of cause.");

  // 18 Evaluation
  s = content("Model evaluation on unseen test invoices", "C Technical");
  T(s, "Stage 1, invoice set: 12,526 test invoices, 1,690 late, cut-off 14.1%", { x: 0.5, y: 1.0, w: 5, h: 0.28, fontSize: 11.5, bold: true, color: NAVY });
  const cm = [["", "Actually late", "Actually on time"], ["Flagged High risk", "1,020 correct", "1,184 false alarms"], ["Not flagged", "670 missed", "9,652 correctly cleared"]];
  cm.forEach((r, i) => r.forEach((t, j) => { const x = 0.5 + j * 1.5, y = 1.35 + i * 0.62, w = 1.45, h = 0.56; const fill = i === 0 || j === 0 ? WHITE : ((i === 1 && j === 1) || (i === 2 && j === 2)) ? "DCEFEA" : "F6E1DC"; s.addShape(pres.shapes.RECTANGLE, { x, y, w, h, fill: { color: fill }, line: { color: HEX.grid, width: 0.5 } }); T(s, t, { x: x + 0.05, y, w: w - 0.1, h, fontSize: 10.5, bold: i === 0 || j === 0, align: "center", valign: "middle", color: INK }); }));
  s.addTable([[{ text: "Measure", options: { bold: true, fill: { color: HEX.mist } } }, { text: "Result", options: { bold: true, fill: { color: HEX.mist } } }, { text: "In plain words", options: { bold: true, fill: { color: HEX.mist } } }],
    ["Accuracy", "85.2%", "Misleading here: \"all on time\" scores 86.5%"], ["Precision", "46.3%", "Of flagged invoices, how many were late"], ["Recall", "60.4%", "Of late invoices, how many were flagged"], ["F1 score", "0.52", "Balance of precision and recall"], ["ROC-AUC", "0.845", "Ranking quality; rule baseline 0.685"], ["Top-20% catch", "1,078 vs 821", "Model vs \"late last time\" rule"], ["Calibration", "12.7% vs 13.5%", "Average predicted vs actual"]],
    { x: 5.2, y: 1.0, w: 4.3, colW: [1.05, 1.0, 2.25], fontSize: 10, color: HEX.ink, border: { type: "solid", color: HEX.grid, pt: 0.5 }, rowH: 0.33, fontFace: "Calibri" });
  card(s, 0.5, 3.35, 4.45, 1.65, MIST);
  bullets(s, [{ text: "Stage 2, IBM set (320 test invoices)", options: { bold: true, color: NAVY } }, "AUC 0.750 history only → 0.787 with notes", "+3.7 points, 95% interval +0.4 to +7.3", "Synthetic notes: an upper bound", "Fairness: 5 groups fail our rule; routed to review"], { x: 0.65, y: 3.42, w: 4.2, h: 1.55, fontSize: 11 });
  s.addNotes("All figures are real, from reports/evaluation/metrics.json, computed once on the frozen models. The confusion matrix uses the High risk cut-off: 1,020 late invoices caught, 1,184 false alarms, 670 missed and 9,652 correctly cleared. From those counts: accuracy 85.2%, precision 46.3%, recall 60.4%, F1 0.52. Explain why accuracy is a trap: because only 13.5% are late, a model that calls everything on time would score 86.5%. ROC-AUC 0.845 measures ranking quality; the simple rule scores 0.685. The business measure we prefer is the top-20% catch: 1,078 late invoices versus 821 for the rule. Calibration is good: average estimate 12.7% versus 13.5% actual. Stage 2 on the IBM set: AUC rises from 0.750 to 0.787, +3.7 points with a 95% interval of 0.4 to 7.3, but notes are synthetic so this is a best case, and on precision-style measures the gain is not statistically reliable. Fairness: five groups fail our D-102 rule (business units CA02, U002, U013, and the limited and no-history groups); the app routes them to review.");

  divider("3", "Appendix 3: enterprise rollout", "How a client could adopt it. Everything here is proposed unless marked as built.", "D Enterprise");
  // 19 Current vs target
  s = content("Current prototype vs proposed enterprise architecture", "D Enterprise");
  tag(s, PROP);
  bound(s, 0.5, 1.25, 3.3, 3.7, "1 · Current prototype (built)", TEAL);
  [["Public data files", "ext"], ["Notebooks: clean, features, train", "int"], ["Frozen models + pre-computed files", "int"], ["Private GitHub repo", "ext"], ["Streamlit Community Cloud app", "key"]].forEach(([t, k], i) => { box(s, 0.7, 1.58 + i * 0.66, 2.9, 0.48, t, null, k); if (i < 4) arr(s, 2.15, 2.07 + i * 0.66, 2.15, 2.23 + i * 0.66); });
  bound(s, 4.0, 1.25, 5.5, 3.7, "2 · Proposed enterprise target", AMB);
  [["ERP / billing", 4.2], ["Customer master", 5.5], ["CRM / collections", 6.8], ["Payment history", 8.1]].forEach(([t, x]) => box(s, x, 1.58, 1.2, 0.45, t, null, "ext"));
  box(s, 4.2, 2.25, 5.1, 0.42, "Integration + data platform / warehouse", null, "prop");
  box(s, 4.2, 2.85, 2.45, 0.48, "Feature preparation", null, "prop"); box(s, 6.85, 2.85, 2.45, 0.48, "Prediction service (API)", null, "prop");
  box(s, 4.2, 3.55, 2.45, 0.48, "App frontend", null, "prop"); box(s, 6.85, 3.55, 2.45, 0.48, "Enterprise database", null, "prop");
  box(s, 4.2, 4.25, 2.45, 0.48, "Identity: SSO + roles", null, "prop"); box(s, 6.85, 4.25, 2.45, 0.48, "Monitoring + audit", null, "prop");
  [4.8, 6.1, 7.4, 8.7].forEach(x => arr(s, x, 2.04, x, 2.23));
  arr(s, 5.4, 2.68, 5.4, 2.83); arr(s, 6.67, 3.09, 6.83, 3.09); arr(s, 8.05, 3.34, 8.05, 3.53); arr(s, 6.83, 3.79, 6.67, 3.79);
  legend(s);
  s.addNotes("Two diagrams. Left is what exists: public files, notebooks that clean the data and train, frozen models with pre-computed files, a private GitHub repo and the Streamlit app on Streamlit Community Cloud. Right is a proposed target inside a client's IT estate; none of it exists yet. Source systems such as ERP or billing, customer master, CRM or collections and payment history feed an integration layer and the client's data platform or warehouse. Feature preparation uses the same rules as the prototype. A prediction service exposes score() as an API, the app frontend reads it, and an enterprise database keeps scores, actions and outcomes. Identity with single sign-on and roles, and monitoring with an audit trail, wrap around everything. We do not assume a technology stack: the boxes are roles that map onto whatever the client already runs.");

  // What changes for a real client
  s = content("What changes in a real client application", "D Enterprise");
  tag(s, PROP);
  s.addTable([[{ text: "Area", options: { bold: true, color: WHITE, fill: { color: HEX.navy } } }, { text: "Prototype (built)", options: { bold: true, color: WHITE, fill: { color: HEX.teal } } }, { text: "Client application", options: { bold: true, color: WHITE, fill: { color: HEX.amber } } }],
    ["Default view", "IT View, for the judge", "By role: collectors on Business View, IT and model owners on IT View"],
    ["Data", "Two public datasets, replayed dates", "One client dataset, nightly extract; real dates; voluntary book only"],
    ["Terms", "Generic invoices", "Insurance terms: policy, broker, endorsement, cancellation notice"],
    ["Models and notes", "Trained on public data; synthetic notes", "Retrained on client data with real notes; notes model only if it beats history only"],
    ["Sending", "Simulated Outbox", "Real email after approval, through the client's mail system, audited"],
    ["Storage and access", "Browser session; one password", "Database for drafts, statuses, outcomes; single sign-on with roles"],
    ["Outcomes", "Totals on the Evidence page", "Per-invoice paid date vs prediction; drift monitoring, retraining"],
    [{ text: "Client-specific features", options: { bold: true } }, "Not built", { text: "Chosen in discovery per client (examples): broker or agency portal feed, payment-plan offers, cancellation-notice workflow aligned to the client's rules, multi-currency, regional or state rules, link to the client's collections or CRM tool", options: { italic: true } }]],
    { x: 0.5, y: 1.25, w: 9.0, colW: [1.7, 2.6, 4.7], fontSize: 9.5, color: HEX.ink, border: { type: "solid", color: HEX.grid, pt: 0.5 }, rowH: 0.36, fontFace: "Calibri" });
  T(s, "The core stays the same for every client: scoring, reasons, worklist and a person approving every action.", { x: 0.5, y: 4.95, w: 9, h: 0.25, fontSize: 10.5, italic: true, color: SLATE });
  s.addNotes("This slide answers the judge's most likely question: what would be different for a real client? Left is what the prototype does today; right is what a client deployment would need. Defaults change by role: collectors would start in Business View. Data comes from the client's own billing, payment and CRM systems every night, limited to the voluntary book. Models are retrained on that data, and the notes model is switched on only if real notes beat history alone. Sending becomes real, after approval, through the client's mail system. A database keeps drafts, statuses and outcomes, and single sign-on replaces the shared password. The last row matters: further features are chosen per client in discovery, and the examples are only examples. The core, meaning scoring, reasons, the worklist and human approval, stays the same everywhere.");

  // 20 Integration
  s = content("Client data integration strategy", "D Enterprise");
  tag(s, PROP);
  box(s, 0.5, 1.35, 1.75, 0.6, "ERP billing", "invoices, terms, amounts", "ext");
  box(s, 0.5, 2.15, 1.75, 0.6, "Payment history", "cash application, clear dates", "ext");
  box(s, 0.5, 2.95, 1.75, 0.6, "CRM / collections", "notes, disputes, promises", "ext");
  box(s, 2.6, 1.35, 1.7, 2.2, "Connector", "Nightly batch extract (default) · REST API · read replica · events only where justified", "prop");
  [1.65, 2.45, 3.25].forEach(y => arr(s, 2.27, y, 2.58, y));
  const ig = [["Staging", "raw copy, kept 30 days or per policy", "prop"], ["Validate", "quality rules Q1 to Q13 (built)", "int"], ["Match", "customer ID + invoice ID", "prop"], ["Features", "same code as prototype (built)", "int"]];
  ig.forEach(([h, b, k], i) => { const x = 4.65 + i * 1.23; box(s, x, 1.85, 1.1, 1.2, h, b, k); if (i < 3) arr(s, x + 1.11, 2.45, x + 1.22, 2.45); });
  arr(s, 4.32, 2.45, 4.63, 2.45);
  box(s, 4.65, 3.35, 4.85, 0.45, "On failure: quarantine bad rows · alert · keep yesterday's scores · retry", null, "prop");
  s.addTable([[{ text: "Data", options: { bold: true, fill: { color: HEX.mist } } }, { text: "Origin", options: { bold: true, fill: { color: HEX.mist } } }, { text: "Frequency", options: { bold: true, fill: { color: HEX.mist } } }, { text: "Match key", options: { bold: true, fill: { color: HEX.mist } } }],
    ["Open and paid invoices", "ERP / billing", "Nightly", "Invoice ID"], ["Clear dates", "Payment history", "Nightly", "Invoice ID"], ["Customer terms, segment", "Customer master", "Daily or on change", "Customer ID"], ["Collector notes", "CRM / collections", "Nightly (for the 10-day check)", "Customer + invoice ID"]],
    { x: 0.5, y: 3.95, w: 9.0, colW: [2.4, 2.1, 2.5, 2.0], fontSize: 10, color: HEX.ink, border: { type: "solid", color: HEX.grid, pt: 0.5 }, rowH: 0.25, fontFace: "Calibri" });
  s.addNotes("This is proposed; the prototype has no connectors. Example: an ERP billing system provides invoices, terms and amounts; a payment-history source provides clear dates; CRM or collections provides notes for the 10-day check. Our default recommendation is a nightly read-only batch extract, because the model scores once a day; REST APIs or a database read replica fit where the client prefers them, and event-driven feeds only where same-day re-scoring is justified. Data lands in staging, then passes the same quality rules Q1 to Q13 we already run in code, then records are matched on customer ID and invoice ID, then features are built with the same code as the prototype. Failure handling: bad rows are quarantined, the team is alerted, yesterday's scores stay visible and the load retries. The table lists what data is needed, where it comes from, how often and how it is matched. Retention periods are placeholders for the client's policy.");

  // 21 Deployment
  s = content("Enterprise deployment architecture", "D Enterprise");
  tag(s, PROP);
  [["Cloud", "Managed hosting in the client's cloud account"], ["On-premises", "Client data centre, inside its network"], ["Hybrid", "Data stays on-premises; app or model in cloud"]].forEach(([h, b], i) => { const x = 0.5 + i * 1.5; card(s, 0.5, 1.3 + i * 1.2, 2.8, 1.05, MIST); T(s, h, { x: 0.65, y: 1.36 + i * 1.2, w: 2.5, h: 0.3, fontSize: 13, bold: true, color: NAVY }); T(s, b, { x: 0.65, y: 1.68 + i * 1.2, w: 2.5, h: 0.6, fontSize: 11 }); });
  bound(s, 3.55, 1.25, 5.95, 3.7, "Logical deployment (any of the three)", AMB);
  box(s, 3.75, 1.6, 1.4, 0.5, "Users (SSO)", null, "ext");
  box(s, 5.35, 1.6, 1.6, 0.5, "Load balancer (if needed)", null, "prop");
  box(s, 7.15, 1.6, 2.15, 0.5, "App hosting", null, "prop");
  box(s, 7.15, 2.45, 2.15, 0.5, "Inference service", null, "prop");
  box(s, 7.15, 3.3, 2.15, 0.5, "Database + backups", null, "prop");
  box(s, 3.75, 2.45, 3.2, 1.35, "Secure connectivity", "Private network link to client data sources; no public endpoints for data", "prop");
  arr(s, 5.17, 1.85, 5.33, 1.85); arr(s, 6.97, 1.85, 7.13, 1.85); arr(s, 8.22, 2.12, 8.22, 2.43); arr(s, 8.22, 2.97, 8.22, 3.28); arr(s, 6.97, 3.12, 7.13, 2.75);
  [["Dev", SLATE], ["Test", AMB], ["Prod", TEAL]].forEach(([e, col], i) => pill(s, 3.75 + i * 1.1, 4.15, 0.95, e, col));
  T(s, "Separate environments; promote only after gates pass", { x: 7.1, y: 4.1, w: 2.3, h: 0.45, fontSize: 10, color: SLATE });
  T(s, "Final choice depends on client infrastructure, regulation, data residency, security policy and operations. No provider is assumed.", { x: 0.5, y: 4.98, w: 9, h: 0.25, fontSize: 10.5, italic: true, color: SLATE });
  s.addNotes("Three deployment patterns, all proposed. Cloud: managed hosting in the client's own cloud account. On-premises: inside the client's data centre. Hybrid: data stays on-premises and only the app or the model runs in the cloud, a common answer to data-residency rules. The logical deployment on the right is the same for all three: users sign in through single sign-on, an optional load balancer, the app host, an inference service that runs score(), and a database with backups, connected to client data over a private link. Dev, test and production environments are separate, and a change moves forward only after its gates pass. We do not assume a provider: the current prototype runs on Streamlit Community Cloud only because it uses public data. Likely question: how big does it need to be? A nightly batch of tens of thousands of invoices is small; sizing is not confirmed in project materials and belongs in discovery.");

  // 22 Security
  s = content("Enterprise security and governance", "D Enterprise");
  tag(s, PROP);
  const rings = [["Identity and access", "SSO · role-based access: collector, manager, admin, model owner", NAVY], ["Application", "Human approval for actions · audit log of drafts and decisions", TEAL], ["Data", "Encryption in transit and at rest · masking · retention policy", "1D5F74"], ["Network and secrets", "Private network · secrets vault · access monitoring", SLATE]];
  rings.forEach(([h, b, col], i) => { const inset = i * 0.28; s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 0.5 + inset, y: 1.25 + inset, w: 5.0 - 2 * inset, h: 3.7 - 2 * inset, rectRadius: 0.08, fill: { color: i === 3 ? MIST : WHITE }, line: { color: col, width: 1.25 } }); T(s, h + ": " + b, { x: 0.62 + inset, y: 1.28 + inset, w: 4.75 - 2 * inset, h: 0.27, fontSize: 9.5, bold: true, color: col }); });
  box(s, 1.95, 2.95, 2.1, 0.75, "Model governance", "model cards, approval, fairness check", "key");
  card(s, 5.75, 1.25, 3.75, 1.75, "DCEFEA");
  bullets(s, [{ text: "Already in the prototype", options: { bold: true, color: TEAL } }, "Password gate from a secret, not in code", "Customer names masked; no raw data in git", "Simulated send only; a person approves each draft", "Model cards with data SHA-256; fairness check"], { x: 5.9, y: 1.3, w: 3.5, h: 1.68, fontSize: 10.5, paraSpaceAfter: 2 });
  card(s, 5.75, 3.15, 3.75, 1.8, MIST);
  bullets(s, [{ text: "Needed for a client", options: { bold: true, color: AMB } }, "SSO and role-based access", "Encryption, key management, secrets vault", "Audit log, retention, access monitoring", "Model approval board before each release"], { x: 5.9, y: 3.2, w: 3.5, h: 1.72, fontSize: 10.5, paraSpaceAfter: 2 });
  s.addNotes("Read the rings from the outside in: network and secrets, data, application, identity and access, with model governance at the core. Controls a client deployment would need: single sign-on with roles for collectors, managers, administrators and the model owner; encryption in transit and at rest with managed keys; a secrets vault; private networking; masking of customer data; retention rules; access monitoring; an audit log of every draft, approval and decision; model governance with model cards, an approval step and the fairness check; and human approval for any customer contact. What already exists in the prototype is on the green card: a password gate whose secret is set outside the code, masked names and no raw data in git, drafts only with nothing sent, and model cards with data hashes plus a fairness report. Everything else is proposed.");

  // 23 MLOps
  s = content("MLOps and application operations", "D Enterprise");
  tag(s, PROP);
  const loop = [["Train", 0.7, 1.4], ["Register", 2.3, 1.4], ["Validate", 3.9, 1.4], ["Deploy", 3.9, 2.85], ["Monitor", 2.3, 2.85], ["Collect outcomes", 0.7, 2.85]];
  loop.forEach(([t, x, y], i) => box(s, x, y, 1.35, 0.62, t, ["data + code version", "version + model card", "time split, fairness, sign-off", "promote, keep previous", "drift, calibration, data", "paid date vs prediction"][i], i === 0 || i === 2 ? "int" : "prop"));
  arr(s, 2.07, 1.71, 2.28, 1.71); arr(s, 3.67, 1.71, 3.88, 1.71); arr(s, 4.575, 2.04, 4.575, 2.83); arr(s, 3.88, 3.16, 3.67, 3.16); arr(s, 2.28, 3.16, 2.07, 3.16); arr(s, 1.375, 2.83, 1.375, 2.04);
  T(s, "Rollback: re-deploy the previous registered version", { x: 0.7, y: 3.65, w: 4.6, h: 0.3, fontSize: 10.5, italic: true, color: AMB });
  T(s, "Retrain monthly or when drift is detected", { x: 0.7, y: 3.95, w: 4.6, h: 0.3, fontSize: 10.5, italic: true, color: SLATE });
  card(s, 5.6, 1.25, 3.9, 1.7, "DCEFEA");
  bullets(s, [{ text: "Built today", options: { bold: true, color: TEAL } }, "MLflow experiment tracking", "Frozen models with cards and hashes", "Single, frozen test evaluation", "281 automated tests incl. leakage rules"], { x: 5.75, y: 1.3, w: 3.6, h: 1.62, fontSize: 10.5, paraSpaceAfter: 2 });
  card(s, 5.6, 3.1, 3.9, 1.85, MIST);
  bullets(s, [{ text: "Application operations (proposed)", options: { bold: true, color: AMB } }, "App and API health, error logging", "Data pipeline monitoring and alerts", "Fallback when scoring fails: show last scores", "Database backup, recovery, availability targets"], { x: 5.75, y: 3.15, w: 3.6, h: 1.78, fontSize: 10.5, paraSpaceAfter: 2 });
  legend(s);
  s.addNotes("The loop on the left is the model lifecycle. Train with versioned data and code; register the model with its version and model card; validate on a time split with the fairness check and a sign-off; deploy while keeping the previous version ready; monitor drift, calibration and data quality; collect actual payment outcomes and compare them with what was predicted, which is the evidence for retraining. Rollback means re-deploying the previous registered version. Built today: MLflow tracking, frozen models with cards and hashes, a single frozen test evaluation and 281 automated tests, including the leakage rules. Proposed: a model registry, monitoring, alerts, the outcome feedback loop and the operational items on the right. The monthly retraining cadence is a starting point to agree with the client.");

  // 24 Roadmap
  s = content("Production implementation roadmap", "D Enterprise");
  tag(s, PROP);
  const ph = [["Discovery", "Scope, owners, success measures"], ["Data assessment", "Source systems, quality, history depth"], ["Integration + validation", "Connectors, quality rules"], ["Security + architecture", "Design approved"], ["Client customization", "Settings + client features, chosen in discovery"], ["Model validation", "Retrain + test on client data"], ["Integration testing", "End to end, failures"], ["User acceptance", "Collectors try it"], ["Controlled pilot", "One team, measure outcomes"], ["Production", "Go-live, support"], ["Monitor + improve", "Drift, retraining"]];
  ph.forEach(([h, b], i) => { const row = Math.floor(i / 4), col = i % 4, x = 0.5 + col * 2.3, y = 1.3 + row * 1.2; box(s, x, y, 2.05, 0.85, (i + 1) + ". " + h, b, i === 8 ? "key" : "prop"); if (col < 3 && i < 10) arr(s, x + 2.06, y + 0.425, x + 2.29, y + 0.425); });
  arr(s, 7.4, 2.17, 7.4, 2.3); arr(s, 7.4, 2.3, 1.5, 2.3); arr(s, 1.5, 2.3, 1.5, 2.48);
  arr(s, 7.4, 3.37, 7.4, 3.5); arr(s, 7.4, 3.5, 1.5, 3.5); arr(s, 1.5, 3.5, 1.5, 3.68);
  [["Gate: security approval", 4], ["Gate: model beats rule on client data", 6], ["Gate: UAT sign-off", 8], ["Gate: pilot results", 9]].forEach(([g, after], i) => pill(s, 7.4, 3.62 + i * 0.33, 2.1, g, NAVY, 9));
  T(s, "No dates or costs: these depend on discovery.", { x: 0.5, y: 4.68, w: 4.3, h: 0.3, fontSize: 10.5, italic: true, color: SLATE });
  s.addNotes("Eleven phases from the brief, in order, with no dates or costs because those depend on discovery. Discovery and data assessment come first: which systems hold invoices, payments and notes, how clean they are and how much history exists. Then integration and validation, using the quality rules we already have. Gate one: security and architecture approval. Customization covers the client's payment terms, grace period and labels. Model validation retrains and tests on the client's own recent invoices; gate two is that the model beats a simple rule on their data, and that the notes model beats the history-only model before it is switched on. Integration testing and user acceptance follow, with a UAT sign-off gate. The controlled pilot with one collections team is where business benefits are finally measured; its results are the last gate before production. Then monitoring and continuous improvement.");

  // 25 Risks
  s = content("Risks, limitations and mitigations", "D Enterprise");
  s.addTable([[{ text: "Risk", options: { bold: true, color: WHITE, fill: { color: HEX.navy } } }, { text: "Existing control (prototype)", options: { bold: true, color: WHITE, fill: { color: HEX.teal } } }, { text: "Future recommendation", options: { bold: true, color: WHITE, fill: { color: HEX.amber } } }],
    ["New customers, thin history", "History group input; none and limited routed to review", "Per-group cut-offs or a separate model"], ["Changing payment behaviour, drift", "Time-based test on later months", "Drift monitoring, scheduled retraining"], ["Data quality problems", "Quality rules Q1 to Q13; run fails on bad data", "Pipeline monitoring and quarantine"], ["False alarms and misses", "Person approves; cut-offs adjustable", "Feedback from outcomes; pilot review"], ["Unfair treatment of groups", "Fairness check; 5 groups routed to review", "Fix the gaps per group, then re-test"], ["Integration failures", "None (no connectors yet)", "Retry, alerts, keep last scores"], ["Security and access", "Password gate, masking, no auto-send", "SSO, roles, encryption, audit"], ["Adoption by collectors", "Plain words, reasons, walkthrough", "Pilot, training, collector feedback"], ["Synthetic notes", "Labelled as an upper bound everywhere", "Real notes; B must beat A"]],
    { x: 0.5, y: 1.05, w: 9.0, colW: [2.4, 3.3, 3.3], fontSize: 10, color: HEX.ink, border: { type: "solid", color: HEX.grid, pt: 0.5 }, rowH: 0.38, fontFace: "Calibri" });
  s.addNotes("Each row pairs a realistic risk with what the prototype already does and what we recommend next. Thin history: the model knows when history is missing, and those invoices are routed to review. Drift: the test on later months shows it held up over time, but production needs monitoring and retraining. Data quality: rules already stop the run on bad data. False predictions: a person approves every action and cut-offs are adjustable. Fairness: five groups fail our rule today; we route them to review rather than hide it, and the fix is per-group cut-offs or retraining with fairness limits. Integration has no control today because there are no connectors. Security today is a password gate, masking and no automatic sending. Adoption depends on a pilot with real collectors. Synthetic notes are the biggest caveat for Stage 2.");

  // ============ APPENDIX
  divider("4", "Appendix 4: evidence and ROI", "Screens, sample ROI inputs and the technology actually used.", "Appendix");
  s = content("Evidence screens from the app", "Appendix");
  shot(s, "evid_curve", 0.5, 1.0, 4.4, 3.9); shot(s, "evid_bars", 5.1, 1.0, 4.4, 3.9);
  T(s, "Left: catch curve on the test set. Right: what pushes estimates toward late (red) or on time (green).", { x: 0.5, y: 4.95, w: 9, h: 0.25, fontSize: 10, color: SLATE });
  s.addNotes("Two real screens from the Evidence and charts page. Left: if the team works invoices from riskiest to least risky, the solid line shows the share of late invoices reached; at 20% of invoices it reaches 64%, against 20% for random order. Right: the model's own weights, showing which inputs push toward late and which toward on time across the model. Both use the test set with real outcomes.");

  s = content("ROI calculator, illustrative sample inputs", "Appendix");
  s.addImage({ path: "/home/claude/roi/ROI_snapshot_example.png", x: 2.2, y: 0.98, w: 5.6, h: 5.6 * 1091 / 1572, altText: "ROI calculator with sample inputs" });
  s.addShape(pres.shapes.RECTANGLE, { x: 2.2, y: 0.98, w: 5.6, h: 5.6 * 1091 / 1572, fill: { type: "none" }, line: { color: HEX.grid, width: 0.75 } });
  T(s, "Illustrative example with sample inputs, not client figures. Actual figures are entered offline from IT data.", { x: 0.5, y: 5.3 - 0.32, w: 9, h: 0.25, fontSize: 10, italic: true, color: SLATE, align: "center" });
  s.addNotes("The Excel calculator itself, filled with sample inputs only: 10,000 notices, $50 million premium and 8,000 late-payment accounts. Blue cells are assumptions, yellow cells are the three inputs, results are formulas. With these sample inputs the middle case returns about $107,000 net benefit a year and breaks even at 13% early-contact success; the low case is negative, which shows when the solution would not pay. Real client figures stay offline.");

  s = content("Technology, files and open gaps", "Appendix");
  card(s, 0.5, 1.05, 4.35, 3.95, MIST);
  bullets(s, [{ text: "Technology actually used", options: { bold: true, color: NAVY } }, "Python, pandas, NumPy", "scikit-learn 1.9 (logistic regression)", "XGBoost 3.4 (comparison only)", "MLflow 3.18 (experiment tracking)", "Streamlit 1.67 (app), joblib (models)", "Anthropic Claude API (Haiku) for drafts and call briefs, masked fields only", "pytest: 410 tests", "Hosting: Streamlit Community Cloud from a private GitHub repo", "Key files: src/model/predict.py, app/precompute.py, docs/data_contract.md, reports/evaluation/metrics.json"], { x: 0.65, y: 1.12, w: 4.1, h: 3.85, fontSize: 11, paraSpaceAfter: 2 });
  card(s, 5.15, 1.05, 4.35, 3.95, "FBEFD9");
  bullets(s, [{ text: "[" + NC + "]", options: { bold: true, color: AMB } }, "API endpoints: none exist", "Database schema: none exists", "Hyperparameter search details", "Per-invoice outcome view in the app", "Risk trends over time", "Infrastructure sizing for a client", "Real collector notes and their effect", "Business impact (cash, effort): needs a pilot"], { x: 5.3, y: 1.12, w: 4.1, h: 3.85, fontSize: 11, paraSpaceAfter: 2 });
  s.addNotes("For technical reviewers: the left card lists only technology the project actually uses, with versions from requirements.txt. boto3 and SHAP are listed in requirements but not used by the app. The right card lists gaps we have deliberately not filled with assumptions: there are no API endpoints or database schema because the prototype has neither; hyperparameter search details, a per-invoice outcome view, trends over time and client sizing are not confirmed; and the effect of real notes and the business impact can only be measured with client data in a pilot.");

  await pres.writeFile({ fileName: "/home/claude/deck/late_payment_recording.pptx" });
  await applyTheme("/home/claude/deck/late_payment_recording.pptx", THEME);
  console.log("ok");
})().catch(e => { console.error(e); process.exit(1); });
