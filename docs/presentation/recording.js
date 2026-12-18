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

  pres.addSection({ title: "Main" });
  // ============ 1 TITLE
    let s = pres.addSlide({ masterName: "DARK", sectionTitle: "Main" });
  s.addText("AI-Powered Late Payment Prediction", { placeholder: "title" });
  T(s, "From reactive collections to proactive receivables management", { x: 0.6, y: 2.95, w: 5.6, h: 0.7, fontSize: 16, color: "CADCE8" });
    s.addShape(pres.shapes.LINE, { x: 6.4, y: 4.1, w: 3.1, h: 0, line: { color: "6C8EAD", width: 2 } });
  [[6.5, "Invoice"], [7.6, "Early warning"], [8.7, "Due date"]].forEach(([x, l], i) => { s.addShape(pres.shapes.OVAL, { x: x + 0.12, y: 3.98, w: 0.24, h: 0.24, fill: { color: i === 1 ? AMB : "6C8EAD" }, line: { type: "none" } }); T(s, l, { x: x - 0.3, y: 4.3, w: 1.1, h: 0.3, fontSize: 11, color: "CADCE8", align: "center" }); });
  card(s, 6.45, 1.55, 1.15, 1.5, WHITE); s.addImage({ data: I.invoiceNavy, x: 6.75, y: 1.8, w: 0.55, h: 0.55 });
  T(s, "INV", { x: 6.45, y: 2.5, w: 1.15, h: 0.3, fontSize: 11, bold: true, color: NAVY, align: "center" });
  disc(s, 7.85, 2.75, 0.7, AMB, I.warn);
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 0.6, y: 4.3, w: 5.6, h: 0.42, rectRadius: 0.06, fill: { color: "13496D" }, line: { color: AMB, width: 1 } });
  T(s, [{ text: "Try the live app: ", options: { bold: true, color: "FFFFFF" } }, { text: "late-payment-risk-app.streamlit.app", options: { color: "F2C27B", bold: true, hyperlink: { url: "https://late-payment-risk-app.streamlit.app/" } } }, { text: "   ·   Password: demo2026", options: { bold: true, color: "FFFFFF" } }], { x: 0.75, y: 4.3, w: 5.4, h: 0.42, fontSize: 12, valign: "middle" });
  T(s, "Working prototype on public and synthetic data · December 2026", { x: 0.6, y: 4.85, w: 6, h: 0.3, fontSize: 11, color: "9FB6C8" });
  s.addNotes("Hi, I'm Suriya. Our idea is AI-powered late payment prediction: finding the invoices that are likely to be paid late, early enough to do something about it.\n\nI'll explain why we picked this, show the working app, and then talk about the value and how other teams could use it.");

  s = content("Why we built this", "Main");
  bullets(s, ["For any billing business, getting paid on time is a top priority: it is the cash flow.", "Customers already get ample time to pay. Even so, some invoices end up late.", "Often there is a reason we could have seen earlier: a dispute, a billing question, or a concern that was never logged."], { x: 0.5, y: 1.2, w: 8.6, h: 2.3, fontSize: 17, paraSpaceAfter: 12 });
  T(s, "Our question: can we spot those invoices early and act before the due date, so the payment comes in on time?", { x: 0.5, y: 3.7, w: 8.8, h: 0.8, fontSize: 17, bold: true, color: TEAL });
  s.addNotes("When we looked for an idea with real business potential, cash flow stood out.\n\nFor any billing business, getting paid on time matters a lot. Customers already get plenty of time to pay, but some invoices still end up late. And when you look into them, there's often a reason we could have seen earlier: a dispute, a question about the bill, or a concern raised on a call that was never logged.\n\nSo our question was simple: can we spot those invoices early, and act before the due date, so the payment comes in on time?");


  // 2 Problem
  s = content("The problem: delays are found only after the due date", "Main");
  const life = ["Invoice created", "Invoice delivered", "Payment due date", "Paid or delayed", "Collections follow-up"];
  life.forEach((t, i) => { const x = 0.5 + i * 1.84; box(s, x, 1.15, 1.6, 0.55, t, null, i >= 3 ? "navy" : "int"); if (i < 4) arr(s, x + 1.62, 1.425, x + 1.82, 1.425); });
  T(s, "Invoice-to-payment lifecycle", { x: 0.5, y: 0.93, w: 4, h: 0.2, fontSize: 9.5, color: SLATE });
  const lane = (y, label, col, cells, hi) => {
    T(s, label, { x: 0.5, y: y, w: 1.5, h: 0.75, fontSize: 13, bold: true, color: col, valign: "middle" });
    cells.forEach((t, i) => { const x = 2.1 + i * 1.88; s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: y + 0.08, w: 1.72, h: 0.6, rectRadius: 0.05, fill: { color: hi.includes(i) ? (col === RED ? "F6E1DC" : "DCEFEA") : MIST }, line: { type: "none" } }); T(s, t, { x: x + 0.06, y: y + 0.08, w: 1.6, h: 0.6, fontSize: 11, align: "center", valign: "middle" }); if (i < 3) arr(s, x + 1.73, y + 0.38, x + 1.87, y + 0.38); });
  };
  lane(2.0, "Before: reactive", RED, ["Invoice goes out, no risk view", "Team waits for the due date", "Payment is late", "Investigation starts after the fact"], [2, 3]);
  lane(2.95, "After: proactive", TEAL, ["Risk estimated on invoice day", "Re-checked 10 days before due", "Riskiest invoices worked first", "Blockers found before the due date"], [0, 1]);
  [["Cash arrives later than planned", RED], ["Cash forecasts are less certain", AMB], ["Effort spent on low-risk invoices", SLATE], ["Disputes and billing issues found late", NAVY]].forEach(([t, col], i) => { const x = 0.5 + i * 2.28; card(s, x, 4.05, 2.1, 0.85, MIST); s.addShape(pres.shapes.OVAL, { x: x + 0.15, y: 4.33, w: 0.28, h: 0.28, fill: { color: col }, line: { type: "none" } }); T(s, t, { x: x + 0.55, y: 4.05, w: 1.45, h: 0.85, fontSize: 12, valign: "middle" }); });
  s.addNotes("Today, the process is reactive. The invoice goes out, the team waits for the due date, the payment is late, and only then does anyone start looking into it.\n\nBy then the cash is already late, and the reason is found too late to fix. In insurance, that can also mean a cancellation notice.\n\nWhat we want is the 'after' row: check the risk on invoice day, check again ten days before the due date, and work the riskiest invoices first.");

  // 3 Solution
  s = content("Our solution: predict, understand, act early", "Main");
  [["Predict", "A probability of late payment for every open invoice, on invoice day and again 10 days before due", I.chart, TEAL], ["Understand", "The reasons behind each estimate, in plain words, from the customer's own history", I.search, NAVY], ["Act early", "A ranked worklist, a suggested action, and a reminder or call brief that a person approves", I.bolt, AMB]].forEach(([h, b, img, col], i) => {
    const x = 0.5 + i * 3.05; card(s, x, 1.15, 2.85, 2.85, MIST); disc(s, x + 1.0, 1.35, 0.8, col, img);
    T(s, h, { x: x + 0.2, y: 2.25, w: 2.45, h: 0.4, fontSize: 19, bold: true, color: NAVY, align: "center", fontFace: "Cambria" });
    T(s, b, { x: x + 0.25, y: 2.7, w: 2.35, h: 1.2, fontSize: 13, align: "center" });
    if (i < 2) arr(s, x + 2.87, 2.55, x + 3.03, 2.55);
  });
  card(s, 0.5, 4.2, 9.0, 0.8, "DCEFEA");
  T(s, [{ text: "Reactive → proactive: ", options: { bold: true, color: TEAL } }, { text: "the question changes from \"who is late?\" to \"who is likely to be late, why, and what should we do first?\"" }], { x: 0.75, y: 4.2, w: 8.5, h: 0.8, fontSize: 14, valign: "middle" });
  s.addNotes("So the app does three things.\n\nIt predicts the chance that each open invoice will be paid late. It explains why, in plain words, based on the customer's own history. And it helps the team act early, with a ranked worklist and a reminder or call brief that a person approves.\n\nThe main user is the receivables analyst, who works this list every day. Finance managers use the dashboard to see where cash is at risk.");

  s = content("What's different", "Main");
  bullets(s, ["It checks each invoice twice: on the day it's created, and again 10 days before it's due.", "Where they exist, it also reads customer interaction notes, so a dispute or an untracked concern raises the risk before the payment is late.", "It explains every score in plain words, not just a number.", "Machine learning does the prediction. Generative AI only writes: a reminder email, or a call brief for the receivables team.", "A person approves everything. Nothing is sent automatically."], { x: 0.5, y: 1.15, w: 8.8, h: 3.8, fontSize: 17, paraSpaceAfter: 12 });
  s.addNotes("A few things make this different.\n\nWe check each invoice twice, not once: on the day it's created, and again ten days before it's due.\n\nIt works on payment history alone; that's where our tested result comes from. Where a client has customer interaction notes, about the invoice or the customer's account, they add earlier warning: if a customer raises a dispute or mentions a billing problem, the risk goes up before the payment is late.\n\nEvery score comes with reasons in plain words.\n\nAnd we use each kind of AI for what it's good at. Machine learning makes the prediction, because we can measure it. Generative AI only writes the reminder or the call brief, and a person approves everything.\n\nFormal disputes often have their own process already, and this doesn't replace it. What it adds is one ranked list across all open invoices, including concerns that were never logged and invoices where nobody has raised anything, so the team knows which ones are likely to miss the due date and starts there.");


  s = content("How the model works, in plain terms", "Main");
  T(s, "Learned once, ahead of time", { x: 0.5, y: 1.05, w: 4.3, h: 0.3, fontSize: 12, bold: true, color: SLATE, align: "center" });
  T(s, "Run every day", { x: 5.2, y: 1.05, w: 4.3, h: 0.3, fontSize: 12, bold: true, color: SLATE, align: "center" });
  box(s, 0.5, 1.45, 1.95, 1.15, "Past invoices", "Already paid, so we know which were late", "int");
  arr(s, 2.47, 2.025, 2.83, 2.025);
  box(s, 2.85, 1.45, 1.95, 1.15, "The model learns", "Which patterns usually come before a late payment", "key");
  arr(s, 4.82, 2.025, 5.18, 2.025);
  box(s, 5.2, 1.45, 1.95, 1.15, "Today's open invoices", "Not paid yet, outcome unknown", "int");
  arr(s, 7.17, 2.025, 7.53, 2.025);
  box(s, 7.55, 1.45, 1.95, 1.15, "For each invoice", "Chance of late payment, with the reasons", "navy");
  bullets(s, ["Patterns are things like how often this customer paid late before, their payment terms, and what the notes say.", "The model is not changed when it scores today's invoices; it only applies what it learned.", "We checked it on later invoices it had never seen. That is where the results come from."], { x: 0.5, y: 2.95, w: 9, h: 1.9, fontSize: 14, paraSpaceAfter: 9 });
  s.addNotes("Before the demo, a quick word on how the model works, in plain terms.\n\nFirst, it learns from the past. We gave it thousands of invoices that were already paid, so we know which ones were late. From those, it learns which patterns usually come before a late payment, like a customer who has often paid late, or certain payment terms. That learning happens once, ahead of time.\n\nThen every day, the app runs that trained model on today's open invoices, where we don't know the outcome yet, and gives each one a chance of being late, with the reasons.\n\nTo make sure it's not just memorizing, we tested it on later invoices it had never seen. That's where the results come from.");


  // 8 Two-stage lifecycle
  s = content("Two-stage prediction lifecycle", "Main");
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
  s.addNotes("On invoice day, all we know is the customer's payment history, so that's what the first check uses. Ten days before the due date, we check again with everything that's happened since, especially the customer interaction notes, about this invoice or the customer's account, up to that day, and ten days still leaves enough time to fix the issue and get paid on time.\n\nHere's a real example from the app, and then I'll show it live.\n\nThis invoice scored 48 percent on the day it was created, so Medium risk. History alone already flagged it as worth watching, and across all our test invoices, history alone is what found 64 percent of the late payments. Ten days before the due date, the notes catch a dispute, and the score goes up to 83 percent, High risk.\n\nOne honest point: the notes in this dataset are synthetic, built around real dispute events, so this gain is on the optimistic side.\n\n[Alt+Tab to the browser. The IBM set is locked and today's batch has run.]\nThis is today's run. Every open invoice gets a score and a High, Medium or Low label.\n\n[Go to Invoices.]\nThis is the worklist, riskiest first. Let's open the top one, invoice 8401420623.\n\n[Invoice detail.]\nYou can see the 48 percent on invoice day and the 83 percent today. And here's why: a note says the customer thinks they were billed twice.\n\nBecause there's an open dispute, the app doesn't suggest a payment reminder. That would be the wrong move.\n\n[Zoom in. Click Write call brief, open the call brief.]\nInstead, it writes a call brief for the analyst: why it's high risk, what the issue is, and what to ask. Only masked details go to the AI, and the app checks the text before showing it.\n\n[Zoom back. Open invoice 3922850581, ninth in the list. Click AI draft.]\nThis one has no dispute, so the app drafts a reminder email. It mentions the invoice, the amount and the due date, and nothing about risk scores.\n\n[Click Approve, then Send (simulated).]\nA person approves it and sends it. In the prototype, sending is simulated.\n\n[Go to Actions.]\nAnd everything is logged here.\n\n[Alt+Tab back to PowerPoint. Type 8, Enter.]");

  // 4 Stakeholders
  s = content("Who benefits, and what is measured so far", "Main");
  T(s, "Potential benefits by role (not yet measured in a live business)", { x: 0.5, y: 0.98, w: 6, h: 0.25, fontSize: 11, italic: true, color: SLATE });
  [["Receivables team", "Works the riskiest invoices first", I.briefcase], ["Collections team", "Spends calls and emails where they matter", I.headset], ["Finance managers", "Sees money at risk, not just overdue totals", I.money], ["Business leaders", "Gets an early view of payment risk", I.users], ["Customer-facing teams", "Clears disputes and billing issues sooner", I.hand]].forEach(([h, b, img], i) => {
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
  s.addNotes("Does it work? We tested it on about twelve and a half thousand invoices the model had never seen.\n\nIf the team works the riskiest twenty percent of the list, they reach sixty-four percent of the invoices that were actually paid late. A simple rule, 'they were late last time', gets forty-nine percent.\n\nSo with the same effort, the team finds about a third more of the late payments.");

  s = content("What it means for the client, and for us", "Main");
  T(s, "For the client", { x: 0.5, y: 1.05, w: 4.3, h: 0.4, fontSize: 16, bold: true, color: TEAL });
  bullets(s, ["Cash comes in earlier, and fewer policies get a cancellation notice", "The receivables team works the invoices that need it first", "Disputes and billing issues are sorted before the due date", "A steadier, more predictable cash flow"], { x: 0.5, y: 1.5, w: 4.3, h: 2.9, fontSize: 15, paraSpaceAfter: 10 });
  T(s, "For Cognizant", { x: 5.2, y: 1.05, w: 4.3, h: 0.4, fontSize: 16, bold: true, color: NAVY });
  bullets(s, ["A new AI service we can offer in billing accounts we already support", "A method and playbook, so the next team starts faster", "A working example of machine learning and generative AI used together, with controls"], { x: 5.2, y: 1.5, w: 4.3, h: 2.9, fontSize: 15, paraSpaceAfter: 10 });
  T(s, "The ranking is measured. The cash and cost effects need a pilot to measure.", { x: 0.5, y: 4.6, w: 9, h: 0.3, fontSize: 11, italic: true, color: SLATE });
  s.addNotes("For the client, the main benefit is cash coming in earlier, and in insurance, fewer cancellation notices. The analysts spend their time where it's needed, and disputes and billing issues get sorted before the due date.\n\nFor Cognizant, it's a new AI service we can offer in billing accounts we already support, and a method the next team can follow.\n\nTo be clear, the ranking result is measured. The cash and cost benefits are what a pilot would measure.");


  // ROI method
  s = content("How we estimate ROI, without client figures", "Main");
  tag(s, PROP);
  const rf = [["3 IT figures", "Notices sent, premium on notices, late-payment accounts", "ext"], ["Model accuracy", "Test result: 60% flagged, 46% correct", "int"], ["Planning assumptions", "Low, middle, high; each labelled", "prop"], ["Excel calculator", "Formulas, no client data stored here", "key"], ["Outputs", "Net benefit, ROI, break-even success rate", "navy"]];
  rf.forEach(([h, b, k], i) => { const x = 0.5 + i * 1.84; box(s, x, 1.3, 1.62, 0.95, h, b, k); if (i < 4) arr(s, x + 1.63, 1.775, x + 1.83, 1.775); });
  T(s, [{ text: "ROI = ", options: { bold: true, color: NAVY } }, { text: "(admin savings + earlier cash + bad debt avoided \u2212 extra follow-up \u2212 running cost) \u00f7 running cost" }], { x: 0.5, y: 2.42, w: 9, h: 0.3, fontSize: 12 });
  card(s, 0.5, 2.85, 3.0, 2.1, "DCEFEA");
  bullets(s, [{ text: "Why break-even leads", options: { bold: true, color: TEAL } }, "Answers \"what must be true for this to pay off?\"", "Needs no client totals in the deck", "Example: pays off if early contact prevents 13% of flagged notices (sample inputs)"], { x: 0.65, y: 2.92, w: 2.75, h: 2.0, fontSize: 11 });
  card(s, 3.7, 2.85, 5.8, 2.1, MIST);
  bullets(s, [{ text: "Conditions and caveats", options: { bold: true, color: AMB } }, "Client agrees which business is in scope", "Early contact allowed by regulation and broker agreements", "Built from IT data plus typical planning assumptions, each labelled; not yet confirmed by Finance", "Accuracy from public B2B invoices: re-measured on client data", "Final ROI recalculated from pilot results at the last gate", "Client figures entered offline, inside company systems"], { x: 3.85, y: 2.92, w: 5.55, h: 2.0, fontSize: 10.5, paraSpaceAfter: 2 });
  s.addNotes("How do we estimate the return?\n\nWe built an ROI template in Excel, designed for insurance billing. The client gives three yearly figures from their IT systems: notices sent, the premium on those notices, and the number of accounts with at least one late payment. The model's tested accuracy and the planning assumptions are already filled in, in three cases: low, middle and high.\n\nWe've tried it with real yearly figures, offline, inside company systems, and those numbers stay out of this deck.\n\nBut I want to be clear: this is an estimate, not a promise. The most useful output is the break-even point, what has to be true for this to pay off. The real ROI should come from a pilot.");

  s = content("Before investing: prove it in a pilot", "Main");
  bullets(s, [{"text": "Confirm the team's current workflow, and where invoices, payments and notes live", "options": {"bullet": {"type": "number"}}}, {"text": "Get access to a data science workspace inside the client's environment", "options": {"bullet": {"type": "number"}}}, {"text": "Build the dataset from the client's systems; extra analysis for their data fields", "options": {"bullet": {"type": "number"}}}, {"text": "Train on past invoices, then test on recent invoices the model has never seen", "options": {"bullet": {"type": "number"}}}, {"text": "Check it beats the team's current method, and whether the notes add value", "options": {"bullet": {"type": "number"}}}, {"text": "Run it with one team, measure cash and effort, re-run the ROI, then decide", "options": {"bullet": {"type": "number"}}}], { x: 0.5, y: 1.1, w: 9, h: 3.0, fontSize: 16, paraSpaceAfter: 10 });
  T(s, "Client data stays inside the client's environment and is not given to outside AI tools.", { x: 0.5, y: 4.1, w: 9, h: 0.35, fontSize: 14, color: INK });
  T(s, "Each step is a go or no-go, so little is spent until the client's own data shows it works.", { x: 0.5, y: 4.6, w: 9, h: 0.4, fontSize: 14, bold: true, color: TEAL });
  s.addNotes("And that's how we'd suggest going about it: prove it before investing.\n\nFirst, confirm how the team works today, and where the invoices, payments and notes live. Then get access to a data science workspace inside the client's environment.\n\nOne important point: we built this prototype quickly, with AI-assisted development, on public data. With client data, that's not how it works. The data stays inside the client's environment and isn't given to outside AI tools, so the data work is done by the team, largely by hand, and it will need extra analysis depending on the client's data fields.\n\nThen we train on past invoices and test on recent ones the model has never seen. We check that it beats the method the team uses today, and whether the notes really add value. If it does, we run it with one team, measure the cash and effort, re-run the ROI, and decide.\n\nEach step is a go or no-go, so very little is spent until the client's own data shows it works.\n\n[If asked, things to settle during the pilot: where the data lives, access approvals, how many years of history exist, what counts as late, rules on contacting customers or brokers, which AI service is approved, and data quality.]");


  s = content("Where the industry is going", "Main");
  bullets(s, ["Finance teams are adopting AI assistants and agents. Gartner says 57% are implementing or planning agentic AI.", "Collections are moving from chasing late payments to predicting them.", "The expectation is controlled AI: it suggests, a person decides, and everything is logged."], { x: 0.5, y: 1.15, w: 8.8, h: 2.4, fontSize: 17, paraSpaceAfter: 14 });
  T(s, "This app follows all three, in a working prototype on public data.", { x: 0.5, y: 3.7, w: 9, h: 0.4, fontSize: 15, bold: true, color: TEAL });
  T(s, "Gartner figure as cited by Billtrust, 2026.", { x: 0.5, y: 4.8, w: 9, h: 0.25, fontSize: 9, color: SLATE });
  s.addNotes("This fits where the industry is heading.\n\nFinance teams are adopting AI assistants and agents. Collections are moving from chasing late payments to predicting them. And companies want AI that suggests, while a person decides.\n\nOur app does all three, in a working prototype, on public data.");


  s = content("Where it fits", "Main");
  bullets(s, ["Large receivables platforms, such as HighRadius and Microsoft Dynamics 365, already predict late payments. They are full platforms, licensed and set up separately.", "This is a lighter layer beside the billing system the client already runs. It is built around insurance billing (insured or broker, cancellation notices) and uses customer interaction notes, where the client records them.", "What's hard to copy is the domain knowledge and the access to the client's data, in accounts where Cognizant already supports billing."], { x: 0.5, y: 1.1, w: 9, h: 2.9, fontSize: 15, paraSpaceAfter: 10 });
  card(s, 0.5, 4.05, 9.0, 0.75, MIST);
  T(s, [{ text: "Market: ", options: { bold: true, color: NAVY } }, { text: "we address one part of receivables automation: predicting and prioritizing collections. The overall market is about $5 billion, growing around 13% a year (Grand View Research)." }], { x: 0.7, y: 4.05, w: 8.6, h: 0.75, fontSize: 12.5, valign: "middle" });
  s.addNotes("There are already big receivables platforms that predict late payments, like HighRadius or Microsoft Dynamics. They're full platforms that a company licenses and sets up. Adopting one means a licence, an integration project and a new way of working for the team. Ours starts inside the process the team already has.\n\nOurs is a lighter layer that sits beside the billing system the client already has. It's built around insurance billing, and it can use customer interaction notes, where the client records them.\n\nWhat's hard to copy is the domain knowledge and the access to the client's data, in accounts where we already support billing.\n\nOn the market: we address one part of receivables automation, predicting and prioritizing collections. The overall market is around five billion dollars, growing about thirteen percent a year.");


  s = content("Can other teams use it?", "Main");
  bullets(s, ["Yes, as a method: a playbook covering the data checklist, the two checks, testing on unseen invoices, safe use of AI, and the pilot steps.", "It needs invoice and payment data that any billing system has; notes are optional. So it is not tied to one system.", "The prototype is a working reference. Each team builds in its own tools and platform.", "It fits any team that bills by invoice: other insurers, utilities, telecom, distribution."], { x: 0.5, y: 1.15, w: 8.8, h: 3.6, fontSize: 17, paraSpaceAfter: 14 });
  s.addNotes("Can other teams use it? Yes, as a method.\n\nWhat transfers is the approach: the data checklist, the two checks, how to train on paid invoices and test on unseen ones, plain reasons, using notes only where they help, safe use of generative AI, and the pilot steps. The next step is to write that up as a short playbook.\n\nIt only needs invoice and payment data, which every billing system has, so it isn't tied to one system. The prototype is a working reference; each team would build in its own tools.\n\nIt fits any business that bills by invoice.");


  // 26 Conclusion
    s = pres.addSlide({ masterName: "DARK", sectionTitle: "Main" });
  T(s, "Conclusion and business opportunity", { x: 0.6, y: 0.35, w: 8.8, h: 0.6, fontSize: 26, bold: true, color: WHITE, fontFace: "Cambria" });
  T(s, "“We have developed an application that helps identify payment risks before invoices become overdue. By combining predictive insights, invoice-level explanations, and updated risk assessments, the solution creates an opportunity to move from reactive collections toward proactive receivables management. With appropriate client data integration, security, validation, and operational controls, the application can be evaluated for enterprise deployment.”", { x: 0.6, y: 1.0, w: 8.8, h: 1.55, fontSize: 13, italic: true, color: "CADCE8", fontFace: "Cambria" });
  [["Demonstrated", "Ranking that beats a simple rule on unseen invoices; 64% of late invoices in the riskiest 20%", "7FD1B9"], ["Implemented", "Working app: two checks, reasons, bands, reminder and call brief with human approval", "A8DC8F"], ["Needed for production", "Client data, connectors, security, MLOps, real notes, fairness fixes", AMB], ["Opportunity", "A pilot with one team to measure cash and effort benefits", "8FB3D9"]].forEach(([h, b, col], i) => { const x = 0.6 + i * 2.25; s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: 2.8, w: 2.05, h: 2.1, rectRadius: 0.06, fill: { color: "13496D" }, line: { color: col, width: 1.5 } }); T(s, h, { x: x + 0.15, y: 2.9, w: 1.8, h: 0.35, fontSize: 13, bold: true, color: col }); T(s, b, { x: x + 0.15, y: 3.3, w: 1.8, h: 1.5, fontSize: 11, color: WHITE }); });
  s.addNotes("To sum up: we built a working app that predicts late payments before the due date, explains why, and helps a person act early.\n\nIt's tested on invoices it never saw, it beats a simple rule, and it uses only public and synthetic data.\n\nThe next step we'd suggest is a pilot with one billing team, on their own invoices and notes, to measure the cash and effort saved.\n\nThank you.");

  pres.addSection({ title: "Backup" });
  s = pres.addSlide({ masterName: "DIVIDER", sectionTitle: "Backup" });
  s.addText("Backup slides", { placeholder: "title" });
  s.addText("For questions: the app pages, the technical build, enterprise rollout, risks and evidence.", { placeholder: "body" });
  s = content("ROI calculation: worked example (sample inputs)", "Backup");
  T(s, "Sample inputs (replace with your figures): 10,000 notices a year · $50M premium on those notices · 8,000 accounts with a late payment", { x: 0.5, y: 1.0, w: 9, h: 0.4, fontSize: 11, bold: true, color: AMB });
  const rr = (l, a, b, c, bold) => [bold ? { text: l, options: { bold: true } } : l, ...[a, b, c].map(v => ({ text: v, options: { align: "right", bold: !!bold } }))];
  s.addTable([[{ text: "Result per year", options: { bold: true, color: WHITE, fill: { color: HEX.navy } } }, ...["Low", "Middle", "High"].map(h => ({ text: h, options: { bold: true, color: WHITE, fill: { color: HEX.navy }, align: "right" } }))],
    rr("Notices avoided", "400", "1,200", "2,100"), rr("Total benefit", "$69K", "$324K", "$915K"), rr("Extra follow-up effort", "$240K", "$117K", "$69K"),
    rr("Running cost", "$150K", "$100K", "$75K"), rr("Net benefit", "-$321K", "$107K", "$771K", true), rr("ROI", "-214%", "107%", "1,028%", true),
    rr("Break-even: early-contact success needed", "56%", "13%", "5%")],
    { x: 0.5, y: 1.5, w: 9.0, colW: [4.2, 1.6, 1.6, 1.6], fontSize: 12, color: HEX.ink, border: { type: "solid", color: HEX.grid, pt: 0.5 }, rowH: 0.38, fontFace: "Calibri", valign: "middle" });
  T(s, "Estimate only. Low and high are sensitivity cases; the real ROI comes from the pilot.", { x: 0.5, y: 4.75, w: 9, h: 0.3, fontSize: 11, italic: true, color: SLATE });
  s.addNotes("Backup. Worked example from the ROI template, using its sample inputs. Replace the figures and these notes with your own.");

  // 5 Overview
  s = content("Application overview: six pages, two views", "Backup");
  bound(s, 0.5, 1.05, 4.4, 3.9, "Streamlit app (built)", TEAL);
  box(s, 0.7, 1.38, 4.0, 0.42, "Sidebar: dataset lock · IT or Business View · date", null, "navy");
  [["Start here", "Walkthrough, what \"late\" means"], ["Today's run", "Score tonight's batch, run log, summary"], ["Invoices", "Ranked table, detail, why, draft"], ["Actions", "Worklist, simulated Outbox, action log"], ["Evidence and charts", "Test-set results, 11 charts"], ["Trust and limits", "Fairness, limits, what it cannot do"]].forEach(([h, b], i) => box(s, 0.7, 1.9 + i * 0.44, 4.0, 0.38, h + ": " + b, null, "int"));
  box(s, 0.7, 4.65 - 0.05, 1.9, 0.3, "score() model hook", null, "key"); box(s, 2.8, 4.6, 1.9, 0.3, "Precomputed files", null, "key");
  shot(s, "start", 5.15, 1.05, 4.35, 3.0);
  T(s, "Actual app: Start here page with the dataset lock", { x: 5.15, y: 4.0, w: 4.35, h: 0.25, fontSize: 10, color: SLATE });
  bullets(s, ["Invoice-day check: public invoice set", "10-day check: IBM set plus synthetic notes"], { x: 5.15, y: 4.3, w: 4.35, h: 0.65, fontSize: 12 });
  s.addNotes("This is the module structure of the real app. The user first locks one dataset in the sidebar: the invoice set for the invoice-day check, or the IBM set for the 10-day check. Every page then shows only that dataset. Five pages: Start here explains the app and what late means; Today's run scores tonight's batch and shows the summary; Invoices is the ranked worklist with the invoice detail and the 'why this invoice' panel; Evidence and charts shows test-set results; Trust and limits states fairness results and what the app cannot do yet. Underneath, every score goes through one function, score(), which is the hook a production prediction service would replace. The screenshot on the right is the real app. Likely question: is this the dashboard? Yes; the 'dashboard' is the Today's run summary, next slide.");

  // 6 Dashboard
  s = content("The risk dashboard: Today's run summary", "Backup");
  shot(s, "today", 0.5, 1.05, 4.9, 3.95);
  [["9,654", "invoices in tonight's batch", NAVY], ["1,189 · 2,777 · 5,688", "High risk · Medium risk · Low risk", RED], ["$312.1M", "total outstanding value", NAVY], ["$31.2M", "estimated late-payment exposure (all bands)", TEAL], ["$18.8M", "exposure in High risk alone", RED]].forEach(([v, l, col], i) => {
    const y = 1.05 + i * 0.66; T(s, v, { x: 5.7, y, w: 3.8, h: 0.36, fontSize: 18, bold: true, color: col, fontFace: "Cambria" }); T(s, l, { x: 5.7, y: y + 0.34, w: 3.8, h: 0.26, fontSize: 11 });
  });
  card(s, 5.7, 4.4, 3.8, 0.6, MIST);
  T(s, "Exposure = amount × probability, a ranking aid, not expected loss. Risk trends over time: not implemented.", { x: 5.8, y: 4.4, w: 3.6, h: 0.6, fontSize: 10.5, valign: "middle" });
  s.addNotes("This is the real Today's run screen after pressing 'Run today's batch'. The app replays February to May 2020 invoices from the public set as if they arrived today; the scores are exactly what they were on the real dates. 9,654 invoices are scored: 1,189 High risk, 2,777 Medium risk, 5,688 Low risk. Total outstanding value is $312.1 million. Estimated late-payment exposure is the sum of amount times probability: $31.2 million in all, $18.8 million in the High risk band. Say clearly: exposure ranks invoices by cash impact; it is not a forecast of money lost, because a late invoice is usually still paid. High risk, Medium risk and Low risk are the app's words for high, medium and low risk. Trends over time are not built. Transition: open one invoice.");

  // 7 Invoice detail
  s = content("Invoice-level prediction: one invoice, opened", "Backup");
  shot(s, "inv_detail", 0.5, 1.05, 5.4, 3.95);
  [["Invoice", "Customer 0400 · CAD 265,502 (USD 199,127) · due in 19 days"], ["Probability", "73%, about 7 in 10: an estimate, not a guarantee"], ["Risk band", "High risk (cut-off 14.1%)"], ["Action", "Review, not chase: this business unit fails our fairness check, so a person checks first"], ["Stage", "Invoice-day check, scored in today's run"], ["Follow-up", "Reminder drafts are offered only for chase invoices"]].forEach(([h, b], i) => {
    const y = 1.05 + i * 0.66; T(s, h, { x: 6.15, y, w: 3.35, h: 0.25, fontSize: 11, bold: true, color: TEAL }); T(s, b, { x: 6.15, y: y + 0.24, w: 3.35, h: 0.42, fontSize: 11 });
  });
  s.addNotes("This is the real invoice detail for the top invoice in the replay: Customer 0400, masked. The amount is 265,502 Canadian dollars, shown as 199,127 US dollars at our 0.75 rate. The estimate is 73%, in the High risk band. Notice the action: 'review: check before acting', not 'chase'. That is our fairness rule at work: this business unit fails the fairness check, so the app routes it to a person instead of a direct chase. Reminder drafts are offered only for chase invoices, so none is offered here. The 'why this invoice' panel is next slide. Likely question: why is the probability shown as 'about 7 in 10'? Because plain words help people treat it as an estimate.");

  // 9 Prediction to action
  s = content("From prediction to business action", "Backup");
  const rows9 = [["Late-payment history", "History reasons in \"why this invoice\"", "Chase: early reminder"], ["Missing purchase order", "Signal S2 from notes (10-day check)", "Contact customer for the PO"], ["Open invoice dispute", "Signal S1 with reason", "Review with billing or sales"], ["Customer promise to pay", "Signal S3 with promised date", "Review: does the risk still hold?"], ["Unresolved communication", "Contacts in 30 days, tone (S5, S6)", "Review and follow up"]];
  [["Situation", 0.5, 2.2], ["What the app shows", 2.8, 3.3], ["Suggested follow-up", 6.2, 3.3]].forEach(([h, x, w]) => T(s, h, { x, y: 1.0, w, h: 0.28, fontSize: 11, bold: true, color: SLATE }));
  rows9.forEach((r, i) => { const y = 1.3 + i * 0.44; card(s, 0.5, y, 9.0, 0.38, i % 2 ? WHITE : MIST); T(s, r[0], { x: 0.6, y, w: 2.1, h: 0.38, fontSize: 11.5, bold: true, color: NAVY, valign: "middle" }); T(s, r[1], { x: 2.8, y, w: 3.3, h: 0.38, fontSize: 11.5, valign: "middle" }); T(s, r[2], { x: 6.2, y, w: 3.2, h: 0.38, fontSize: 11.5, valign: "middle" }); });
  [["Automated", "Scoring, ranking, risk band, reasons, exposure", TEAL], ["Suggested", "Action (chase, review, monitor), a reminder draft or call brief, from a template or AI", AMB], ["Needs an employee", "Approve or reject the draft, send it (simulated Outbox), set follow-up status", NAVY]].forEach(([h, b, col], i) => { const x = 0.5 + i * 3.05; s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: 3.65, w: 2.85, h: 1.3, rectRadius: 0.06, fill: { color: WHITE }, line: { color: col, width: 1.5 } }); T(s, h, { x: x + 0.15, y: 3.75, w: 2.55, h: 0.3, fontSize: 13, bold: true, color: col }); T(s, b, { x: x + 0.15, y: 4.1, w: 2.55, h: 0.8, fontSize: 11.5 }); if (i < 2) arr(s, x + 2.87, 4.3, x + 3.03, 4.3); });
  s.addNotes("The table maps typical situations to what the app shows and what a collector would do. History-driven risk appears in the 'why this invoice' panel. The note signals S1 to S7 appear only in the 10-day check. The three boxes at the bottom are the line between machine and person. Automated: scoring, ranking, bands, reasons and exposure. Suggested: the action word and a reminder draft or call brief, from a template or written by the Claude API from masked fields, with code checks and a session limit. Needs an employee: approving or rejecting the draft, sending it to the simulated Outbox and setting a follow-up status on the Actions page. Nothing ever leaves the app. Transition: here is how we will demo it live.");

  // Actions page
  s = content("The Actions page: from draft to follow-up", "Backup");
  shot(s, "actions", 0.5, 1.05, 4.3, 3.95);
  bullets(s, [{ text: "What a collector does here", options: { bold: true, color: NAVY } }, "Worklist: High risk invoices with no follow-up yet, oldest due date first (1,119 in the replay)", "Open one in Invoices: approve or reject its reminder draft", "Send (simulated): the draft moves to the Outbox; nothing leaves the app", "Set status: Contacted, Promised to pay, Disputed or Resolved, with a date and a note", "Action log: every step, newest first, with a CSV download (masked names only)"], { x: 5.0, y: 1.1, w: 4.5, h: 3.2, fontSize: 12.5 });
  card(s, 5.0, 4.35, 4.5, 0.65, "FBEFD9");
  T(s, "Kept for the browser session only. In a client deployment this becomes real sending with an audit log and a database.", { x: 5.12, y: 4.35, w: 4.3, h: 0.65, fontSize: 10.5, valign: "middle" });
  s.addNotes("This is the real Actions page, added after the first demo cut. The worklist lists High risk invoices that nobody has acted on yet, oldest due date first. From here a collector opens the invoice, approves or rejects the reminder draft, presses Send (simulated) so the draft lands in the Outbox, and records a follow-up status such as Promised to pay with a date and a short note. Every step lands in the action log, which can be downloaded as a CSV with masked customer labels only. Be clear: this is simulated and kept for the browser session only; in a client deployment the same flow sends real emails after approval and stores everything in a database with an audit trail.");

  // 11 Architecture
  s = content("Overall technical architecture (as built)", "Backup");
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
  s = content("Data sources and pipeline", "Backup");
  [["Invoice set (Kaggle)", "50,000 rows · CC BY-NC", "ext"], ["IBM AR set", "2,466 invoices", "ext"], ["Synthetic notes", "seed 42, masked", "int"]].forEach(([h, b, k], i) => box(s, 0.5, 1.1 + i * 0.72, 1.85, 0.6, h, b, k));
  const pipe = [["Validate", "1,161 duplicates, 6 non-RV, 131 bad due dates dropped"], ["Clean", "Rare codes → OTHER · CAD at 0.75 · names masked"], ["History as of scoring time", "Only invoices already paid before it"], ["Model-ready row", "11 inputs (Stage 1)"]];
  pipe.forEach(([h, b], i) => { const x = 2.7 + i * 1.73; box(s, x, 1.45, 1.55, 1.1, h, b, i === 3 ? "key" : "int"); if (i < 3) arr(s, x + 1.57, 2.0, x + 1.71, 2.0); });
  arr(s, 2.37, 1.4, 2.68, 1.8); arr(s, 2.37, 2.12, 2.68, 2.0); arr(s, 2.37, 2.84, 2.68, 2.2);
  T(s, "Example: raw columns → model input (invoice 2960628914)", { x: 0.5, y: 3.35, w: 9, h: 0.25, fontSize: 11.5, bold: true, color: NAVY });
  s.addTable([[{ text: "Raw", options: { bold: true, color: WHITE, fill: { color: HEX.slate } } }, { text: "Value", options: { bold: true, color: WHITE, fill: { color: HEX.slate } } }, { text: "Model input", options: { bold: true, color: WHITE, fill: { color: HEX.teal } } }, { text: "Value", options: { bold: true, color: WHITE, fill: { color: HEX.teal } } }],
    ["total_open_amount, invoice_currency", "265,502.04 CAD", "log_amount", "log of amount"], ["cust_payment_terms", "CA10", "payment_terms, terms_days", "CA10, 10"], ["name_customer", "(masked)", "Customer 0400", "display only"], ["217 earlier paid invoices", "clear dates", "hist_late_share, hist_n_paid", "0.89, 217"]],
    { x: 0.5, y: 3.62, w: 9.0, colW: [2.5, 1.8, 2.7, 2.0], fontSize: 10, color: HEX.ink, border: { type: "solid", color: HEX.grid, pt: 0.5 }, rowH: 0.27, fontFace: "Calibri" });
  s.addNotes("Three sources: the public Kaggle invoice set, 50,000 rows under a non-commercial licence; the IBM accounts-receivable set, 2,466 invoices; and synthetic collector notes generated with a fixed seed and masked. Validation drops 1,161 exact duplicates, 6 rows with a document type other than RV and 131 rows whose due date is before the invoice date; other rules fail the run instead of dropping data. Cleaning groups rare payment-term codes into OTHER, converts CAD at an approximate 0.75 and masks customer names. Customer history uses only invoices already paid before the scoring time. The table traces one real invoice from raw columns to model inputs. Known limitations: the CAD rate is approximate; the IBM set does not state its currency; notes are synthetic. Transition: what exactly are we predicting?");

  s = content("The two datasets we used", "Backup");
  s.addTable([[{ text: "", options: { fill: { color: HEX.navy } } }, { text: "Invoice set", options: { bold: true, color: WHITE, fill: { color: HEX.navy } } }, { text: "IBM set", options: { bold: true, color: WHITE, fill: { color: HEX.teal } } }],
    [{ text: "Source", options: { bold: true } }, "Kaggle, public: payment date prediction for invoices", "IBM, public sample: accounts receivable payment histories"],
    [{ text: "Size", options: { bold: true } }, "50,000 business invoices", "2,466 invoices, 100 customers"],
    [{ text: "Used for", options: { bold: true } }, "Invoice-day check (payment history only); open invoices for the demo", "10-day check (history plus notes); the demo invoice"],
    [{ text: "Train and test", options: { bold: true } }, "Split by date at Oct 1, 2019; 12,526 test invoices", "Split by date at Jul 1, 2013; 320 test invoices"],
    [{ text: "Real or synthetic", options: { bold: true } }, "All real public data; no notes", "Invoices real; 2,319 notes synthetic, built around real dispute flags"],
    [{ text: "Main limit", options: { bold: true } }, "Not insurance data", "Small; the notes gain is an upper bound and not yet statistically reliable on the riskiest-20% measure"]],
    { x: 0.5, y: 1.05, w: 9.0, colW: [1.7, 3.65, 3.65], fontSize: 11, color: HEX.ink, border: { type: "solid", color: HEX.grid, pt: 0.5 }, rowH: 0.5, fontFace: "Calibri", valign: "middle" });
  T(s, "The 64% result comes from the invoice set, using payment history only.", { x: 0.5, y: 4.75, w: 9, h: 0.3, fontSize: 11, italic: true, color: SLATE });
  s.addNotes("Backup. Two public datasets. The invoice set is used for the invoice-day check, history only, and that's where the 64 percent result comes from. The IBM set is used for the 10-day check with notes; its notes are synthetic, built around real dispute flags, so the gain from notes is an upper bound.");


  // 13 Target
  s = content("Defining the prediction target", "Backup");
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
  s = content("Feature engineering: actual model inputs", "Backup");
  const fcol = (x, w, head, col, items) => { card(s, x, 1.05, w, 2.75, MIST); T(s, head, { x: x + 0.15, y: 1.12, w: w - 0.3, h: 0.45, fontSize: 12, bold: true, color: col }); bullets(s, items, { x: x + 0.15, y: 1.6, w: w - 0.3, h: 2.15, fontSize: 10.5, paraSpaceAfter: 2 }); };
  fcol(0.5, 2.85, "Invoice (Stage 1)", TEAL, ["log_amount: invoice amount", "payment_terms: terms code", "terms_days: days to due", "business_code: business unit"]);
  fcol(3.5, 2.95, "Customer history (Stage 1 and 2)", NAVY, ["hist_n_paid: paid invoices on record", "hist_late_share: share paid late", "hist_avg_days_late: capped ±90", "hist_std_days_late, hist_last_late", "hist_days_since_last_late", "hist_group: none, limited, enough"]);
  fcol(6.6, 2.9, "Added at Stage 2 (IBM set)", AMB, ["paperless, country_code", "has_invoice_note", "S1 dispute · S2 missing PO", "S3 promise to pay (+ date gap)", "S4 escalation · S5 contacts 30 days", "S6 tone · S7 open claim"]);
  card(s, 0.5, 3.95, 9.0, 1.05, "FBEFD9");
  bullets(s, [{ text: "Leakage prevention (automated tests on every run)", options: { bold: true, color: NAVY } }, "Clear date, days late and the label are never inputs for the same invoice · History uses only invoices paid before the scoring time · The Disputed flag is never a deployed input · Time-based split, never random"], { x: 0.65, y: 4.0, w: 8.7, h: 0.95, fontSize: 11 });
  s.addNotes("These are the exact inputs from the saved model cards. Stage 1 uses 11 inputs: four about the invoice and seven about the customer's payment history. History is computed only from invoices already paid before the scoring time, and a customer with no history is marked explicitly rather than given an average lateness of zero; that is the history group. Stage 2, on the IBM set, adds paperless billing, country, whether a note exists and the seven note signals S1 to S7. Leakage prevention is the part technical reviewers care about most: the payment date, days late and the label are never inputs for the same invoice; history uses only earlier paid invoices; the Disputed flag from the IBM set is used only to anchor synthetic notes and an evaluation-only ceiling model, never as a deployed input; and the split is by time. Automated tests enforce these rules. Transition: how was the model built?");

  // 15 Model development
  s = content("Model development: from training to prediction", "Backup");
  const md = [["Training data", "Invoices before Oct 1, 2019 · 24,634"], ["Rolling validation", "Time-ordered folds"], ["Compare models", "Logistic vs XGBoost"], ["Select and freeze", "Logistic (D-119) · joblib + card"], ["Test once", "Oct 2019 to Feb 2020 · 12,526"], ["Pre-compute and score", "score() in the app"]];
  md.forEach(([h, b], i) => { const x = 0.5 + i * 1.53; box(s, x, 1.1, 1.38, 0.95, h, b, i === 3 ? "key" : "int"); if (i < 5) arr(s, x + 1.39, 1.575, x + 1.52, 1.575); });
  T(s, "Why logistic regression", { x: 0.5, y: 2.3, w: 4.4, h: 0.3, fontSize: 13, bold: true, color: NAVY });
  s.addTable([[{ text: "", options: { fill: { color: HEX.mist } } }, { text: "Logistic (chosen)", options: { bold: true, fill: { color: HEX.mist } } }, { text: "XGBoost", options: { bold: true, fill: { color: HEX.mist } } }],
    ["Validation: top-20% catch", "63.4%", "62.8%"], ["Validation: AUC", "0.82", "0.83"], ["Test: AUC (seen once)", "0.845", "0.850"], ["Test: late in top 20%", "1,078", "1,097"]], { x: 0.5, y: 2.65, w: 4.4, colW: [2.0, 1.25, 1.15], fontSize: 11, color: HEX.ink, border: { type: "solid", color: HEX.grid, pt: 0.5 }, rowH: 0.3, fontFace: "Calibri" });
  bullets(s, ["Supervised binary classification: late or not", "Chosen on validation, before the test: similar accuracy, simpler reasons", "Test set used once; XGBoost's small edge there did not reopen the choice", "Hyperparameter search: [" + NC + "]", "Inference: the frozen model scores each row in the app; one probability per invoice"], { x: 5.2, y: 2.3, w: 4.3, h: 2.7, fontSize: 11.5 });
  s.addNotes("Supervised binary classification: each past invoice is labelled late or not late. Training uses invoices posted before October 1, 2019, 24,634 of them. Choices were made on time-ordered rolling validation folds. We compared logistic regression with XGBoost; on validation they were close, and logistic regression caught slightly more late invoices in the riskiest 20% (63.4% versus 62.8%), while XGBoost had a slightly higher AUC. We chose logistic regression (decision D-119) because its reasons are simple and exact. The model is frozen with joblib and a JSON model card holding the data's SHA-256, then tested once on October 2019 to February 2020. On the test, XGBoost was marginally better (1,097 versus 1,078 in the top 20%); we report it and did not change the choice, because re-choosing on the test set would make the test meaningless. Whether a hyperparameter search was run is not confirmed in project materials. At inference the app loads the frozen model and score() returns one probability per invoice.");

  // 16 Classification
  s = content("From probability to risk band", "Backup");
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
  s = content("Explainability: global influence and invoice-level reasons", "Backup");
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
  s = content("Model evaluation on unseen test invoices", "Backup");
  T(s, "Stage 1, invoice set: 12,526 test invoices, 1,690 late, cut-off 14.1%", { x: 0.5, y: 1.0, w: 5, h: 0.28, fontSize: 11.5, bold: true, color: NAVY });
  const cm = [["", "Actually late", "Actually on time"], ["Flagged High risk", "1,020 correct", "1,184 false alarms"], ["Not flagged", "670 missed", "9,652 correctly cleared"]];
  cm.forEach((r, i) => r.forEach((t, j) => { const x = 0.5 + j * 1.5, y = 1.35 + i * 0.62, w = 1.45, h = 0.56; const fill = i === 0 || j === 0 ? WHITE : ((i === 1 && j === 1) || (i === 2 && j === 2)) ? "DCEFEA" : "F6E1DC"; s.addShape(pres.shapes.RECTANGLE, { x, y, w, h, fill: { color: fill }, line: { color: HEX.grid, width: 0.5 } }); T(s, t, { x: x + 0.05, y, w: w - 0.1, h, fontSize: 10.5, bold: i === 0 || j === 0, align: "center", valign: "middle", color: INK }); }));
  s.addTable([[{ text: "Measure", options: { bold: true, fill: { color: HEX.mist } } }, { text: "Result", options: { bold: true, fill: { color: HEX.mist } } }, { text: "In plain words", options: { bold: true, fill: { color: HEX.mist } } }],
    ["Accuracy", "85.2%", "Misleading here: \"all on time\" scores 86.5%"], ["Precision", "46.3%", "Of flagged invoices, how many were late"], ["Recall", "60.4%", "Of late invoices, how many were flagged"], ["F1 score", "0.52", "Balance of precision and recall"], ["ROC-AUC", "0.845", "Ranking quality; rule baseline 0.685"], ["Top-20% catch", "1,078 vs 821", "Model vs \"late last time\" rule"], ["Calibration", "12.7% vs 13.5%", "Average predicted vs actual"]],
    { x: 5.2, y: 1.0, w: 4.3, colW: [1.05, 1.0, 2.25], fontSize: 10, color: HEX.ink, border: { type: "solid", color: HEX.grid, pt: 0.5 }, rowH: 0.33, fontFace: "Calibri" });
  card(s, 0.5, 3.35, 4.45, 1.65, MIST);
  bullets(s, [{ text: "Stage 2, IBM set (320 test invoices)", options: { bold: true, color: NAVY } }, "AUC 0.750 history only → 0.787 with notes", "+3.7 points, 95% interval +0.4 to +7.3", "Synthetic notes: an upper bound", "Fairness: 5 groups fail our rule; routed to review"], { x: 0.65, y: 3.42, w: 4.2, h: 1.55, fontSize: 11 });
  s.addNotes("All figures are real, from reports/evaluation/metrics.json, computed once on the frozen models. The confusion matrix uses the High risk cut-off: 1,020 late invoices caught, 1,184 false alarms, 670 missed and 9,652 correctly cleared. From those counts: accuracy 85.2%, precision 46.3%, recall 60.4%, F1 0.52. Explain why accuracy is a trap: because only 13.5% are late, a model that calls everything on time would score 86.5%. ROC-AUC 0.845 measures ranking quality; the simple rule scores 0.685. The business measure we prefer is the top-20% catch: 1,078 late invoices versus 821 for the rule. Calibration is good: average estimate 12.7% versus 13.5% actual. Stage 2 on the IBM set: AUC rises from 0.750 to 0.787, +3.7 points with a 95% interval of 0.4 to 7.3, but notes are synthetic so this is a best case, and on precision-style measures the gain is not statistically reliable. Fairness: five groups fail our D-102 rule (business units CA02, U002, U013, and the limited and no-history groups); the app routes them to review.");

  // 19 Current vs target
  s = content("Current prototype vs proposed enterprise architecture", "Backup");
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
  s = content("What changes in a real client application", "Backup");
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
  s = content("Client data integration strategy", "Backup");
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
  s = content("Enterprise deployment architecture", "Backup");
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
  s = content("Enterprise security and governance", "Backup");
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
  s = content("MLOps and application operations", "Backup");
  tag(s, PROP);
  const loop = [["Train", 0.7, 1.4], ["Register", 2.3, 1.4], ["Validate", 3.9, 1.4], ["Deploy", 3.9, 2.85], ["Monitor", 2.3, 2.85], ["Collect outcomes", 0.7, 2.85]];
  loop.forEach(([t, x, y], i) => box(s, x, y, 1.35, 0.62, t, ["data + code version", "version + model card", "time split, fairness, sign-off", "promote, keep previous", "drift, calibration, data", "paid date vs prediction"][i], i === 0 || i === 2 ? "int" : "prop"));
  arr(s, 2.07, 1.71, 2.28, 1.71); arr(s, 3.67, 1.71, 3.88, 1.71); arr(s, 4.575, 2.04, 4.575, 2.83); arr(s, 3.88, 3.16, 3.67, 3.16); arr(s, 2.28, 3.16, 2.07, 3.16); arr(s, 1.375, 2.83, 1.375, 2.04);
  T(s, "Rollback: re-deploy the previous registered version", { x: 0.7, y: 3.65, w: 4.6, h: 0.3, fontSize: 10.5, italic: true, color: AMB });
  T(s, "Retrain monthly or when drift is detected", { x: 0.7, y: 3.95, w: 4.6, h: 0.3, fontSize: 10.5, italic: true, color: SLATE });
  card(s, 5.6, 1.25, 3.9, 1.7, "DCEFEA");
  bullets(s, [{ text: "Built today", options: { bold: true, color: TEAL } }, "MLflow experiment tracking", "Frozen models with cards and hashes", "Single, frozen test evaluation", "410 automated tests incl. leakage rules"], { x: 5.75, y: 1.3, w: 3.6, h: 1.62, fontSize: 10.5, paraSpaceAfter: 2 });
  card(s, 5.6, 3.1, 3.9, 1.85, MIST);
  bullets(s, [{ text: "Application operations (proposed)", options: { bold: true, color: AMB } }, "App and API health, error logging", "Data pipeline monitoring and alerts", "Fallback when scoring fails: show last scores", "Database backup, recovery, availability targets"], { x: 5.75, y: 3.15, w: 3.6, h: 1.78, fontSize: 10.5, paraSpaceAfter: 2 });
  legend(s);
  s.addNotes("The loop on the left is the model lifecycle. Train with versioned data and code; register the model with its version and model card; validate on a time split with the fairness check and a sign-off; deploy while keeping the previous version ready; monitor drift, calibration and data quality; collect actual payment outcomes and compare them with what was predicted, which is the evidence for retraining. Rollback means re-deploying the previous registered version. Built today: MLflow tracking, frozen models with cards and hashes, a single frozen test evaluation and 281 automated tests, including the leakage rules. Proposed: a model registry, monitoring, alerts, the outcome feedback loop and the operational items on the right. The monthly retraining cadence is a starting point to agree with the client.");

  // 24 Roadmap
  s = content("Production implementation roadmap", "Backup");
  tag(s, PROP);
  const ph = [["Discovery", "Scope, owners, success measures"], ["Data assessment", "Source systems, quality, history depth"], ["Integration + validation", "Connectors, quality rules"], ["Security + architecture", "Design approved"], ["Client customization", "Settings + client features, chosen in discovery"], ["Model validation", "Retrain + test on client data"], ["Integration testing", "End to end, failures"], ["User acceptance", "Collectors try it"], ["Controlled pilot", "One team, measure outcomes"], ["Production", "Go-live, support"], ["Monitor + improve", "Drift, retraining"]];
  ph.forEach(([h, b], i) => { const row = Math.floor(i / 4), col = i % 4, x = 0.5 + col * 2.3, y = 1.3 + row * 1.2; box(s, x, y, 2.05, 0.85, (i + 1) + ". " + h, b, i === 8 ? "key" : "prop"); if (col < 3 && i < 10) arr(s, x + 2.06, y + 0.425, x + 2.29, y + 0.425); });
  arr(s, 7.4, 2.17, 7.4, 2.3); arr(s, 7.4, 2.3, 1.5, 2.3); arr(s, 1.5, 2.3, 1.5, 2.48);
  arr(s, 7.4, 3.37, 7.4, 3.5); arr(s, 7.4, 3.5, 1.5, 3.5); arr(s, 1.5, 3.5, 1.5, 3.68);
  [["Gate: security approval", 4], ["Gate: model beats rule on client data", 6], ["Gate: UAT sign-off", 8], ["Gate: pilot results", 9]].forEach(([g, after], i) => pill(s, 7.4, 3.62 + i * 0.33, 2.1, g, NAVY, 9));
  T(s, "No dates or costs: these depend on discovery.", { x: 0.5, y: 4.68, w: 4.3, h: 0.3, fontSize: 10.5, italic: true, color: SLATE });
  s.addNotes("Eleven phases from the brief, in order, with no dates or costs because those depend on discovery. Discovery and data assessment come first: which systems hold invoices, payments and notes, how clean they are and how much history exists. Then integration and validation, using the quality rules we already have. Gate one: security and architecture approval. Customization covers the client's payment terms, grace period and labels. Model validation retrains and tests on the client's own recent invoices; gate two is that the model beats a simple rule on their data, and that the notes model beats the history-only model before it is switched on. Integration testing and user acceptance follow, with a UAT sign-off gate. The controlled pilot with one collections team is where business benefits are finally measured; its results are the last gate before production. Then monitoring and continuous improvement.");

  // 25 Risks
  s = content("Risks, limitations and mitigations", "Backup");
  s.addTable([[{ text: "Risk", options: { bold: true, color: WHITE, fill: { color: HEX.navy } } }, { text: "Existing control (prototype)", options: { bold: true, color: WHITE, fill: { color: HEX.teal } } }, { text: "Future recommendation", options: { bold: true, color: WHITE, fill: { color: HEX.amber } } }],
    ["New customers, thin history", "History group input; none and limited routed to review", "Per-group cut-offs or a separate model"], ["Changing payment behaviour, drift", "Time-based test on later months", "Drift monitoring, scheduled retraining"], ["Data quality problems", "Quality rules Q1 to Q13; run fails on bad data", "Pipeline monitoring and quarantine"], ["False alarms and misses", "Person approves; cut-offs adjustable", "Feedback from outcomes; pilot review"], ["Unfair treatment of groups", "Fairness check; 5 groups routed to review", "Fix the gaps per group, then re-test"], ["Integration failures", "None (no connectors yet)", "Retry, alerts, keep last scores"], ["Security and access", "Password gate, masking, no auto-send", "SSO, roles, encryption, audit"], ["Adoption by collectors", "Plain words, reasons, walkthrough", "Pilot, training, collector feedback"], ["Synthetic notes", "Labelled as an upper bound everywhere", "Real notes; B must beat A"]],
    { x: 0.5, y: 1.05, w: 9.0, colW: [2.4, 3.3, 3.3], fontSize: 10, color: HEX.ink, border: { type: "solid", color: HEX.grid, pt: 0.5 }, rowH: 0.38, fontFace: "Calibri" });
  s.addNotes("Each row pairs a realistic risk with what the prototype already does and what we recommend next. Thin history: the model knows when history is missing, and those invoices are routed to review. Drift: the test on later months shows it held up over time, but production needs monitoring and retraining. Data quality: rules already stop the run on bad data. False predictions: a person approves every action and cut-offs are adjustable. Fairness: five groups fail our rule today; we route them to review rather than hide it, and the fix is per-group cut-offs or retraining with fairness limits. Integration has no control today because there are no connectors. Security today is a password gate, masking and no automatic sending. Adoption depends on a pilot with real collectors. Synthetic notes are the biggest caveat for Stage 2.");

  s = content("Evidence screens from the app", "Backup");
  shot(s, "evid_curve", 0.5, 1.0, 4.4, 3.9); shot(s, "evid_bars", 5.1, 1.0, 4.4, 3.9);
  T(s, "Left: catch curve on the test set. Right: what pushes estimates toward late (red) or on time (green).", { x: 0.5, y: 4.95, w: 9, h: 0.25, fontSize: 10, color: SLATE });
  s.addNotes("Two real screens from the Evidence and charts page. Left: if the team works invoices from riskiest to least risky, the solid line shows the share of late invoices reached; at 20% of invoices it reaches 64%, against 20% for random order. Right: the model's own weights, showing which inputs push toward late and which toward on time across the model. Both use the test set with real outcomes.");

  s = content("ROI calculator, illustrative sample inputs", "Backup");
  s.addImage({ path: "/home/claude/roi/ROI_snapshot_example.png", x: 2.2, y: 0.98, w: 5.6, h: 5.6 * 1091 / 1572, altText: "ROI calculator with sample inputs" });
  s.addShape(pres.shapes.RECTANGLE, { x: 2.2, y: 0.98, w: 5.6, h: 5.6 * 1091 / 1572, fill: { type: "none" }, line: { color: HEX.grid, width: 0.75 } });
  T(s, "Illustrative example with sample inputs, not client figures. Actual figures are entered offline from IT data.", { x: 0.5, y: 5.3 - 0.32, w: 9, h: 0.25, fontSize: 10, italic: true, color: SLATE, align: "center" });
  s.addNotes("The Excel calculator itself, filled with sample inputs only: 10,000 notices, $50 million premium and 8,000 late-payment accounts. Blue cells are assumptions, yellow cells are the three inputs, results are formulas. With these sample inputs the middle case returns about $107,000 net benefit a year and breaks even at 13% early-contact success; the low case is negative, which shows when the solution would not pay. Real client figures stay offline.");

  s = content("Technology, files and open gaps", "Backup");
  card(s, 0.5, 1.05, 4.35, 3.95, MIST);
  bullets(s, [{ text: "Technology actually used", options: { bold: true, color: NAVY } }, "Python, pandas, NumPy", "scikit-learn 1.9 (logistic regression)", "XGBoost 3.4 (comparison only)", "MLflow 3.18 (experiment tracking)", "Streamlit 1.67 (app), joblib (models)", "Anthropic Claude API (Haiku) for drafts and call briefs, masked fields only", "pytest: 410 tests", "Hosting: Streamlit Community Cloud from a private GitHub repo", "Built with the help of AI coding tools; I reviewed and approved each step. The model was tested on invoices it had never seen, and the app is checked automatically by more than 400 tests.", "Key files: src/model/predict.py, app/precompute.py, docs/data_contract.md, reports/evaluation/metrics.json"], { x: 0.65, y: 1.12, w: 4.1, h: 3.85, fontSize: 11, paraSpaceAfter: 2 });
  card(s, 5.15, 1.05, 4.35, 3.95, "FBEFD9");
  bullets(s, [{ text: "[" + NC + "]", options: { bold: true, color: AMB } }, "API endpoints: none exist", "Database schema: none exists", "Hyperparameter search details", "Per-invoice outcome view in the app", "Risk trends over time", "Infrastructure sizing for a client", "Real collector notes and their effect", "Business impact (cash, effort): needs a pilot"], { x: 5.3, y: 1.12, w: 4.1, h: 3.85, fontSize: 11, paraSpaceAfter: 2 });
  s.addNotes("For technical reviewers: the left card lists only technology the project actually uses, with versions from requirements.txt. boto3 and SHAP are listed in requirements but not used by the app. The right card lists gaps we have deliberately not filled with assumptions: there are no API endpoints or database schema because the prototype has neither; hyperparameter search details, a per-invoice outcome view, trends over time and client sizing are not confirmed; and the effect of real notes and the business impact can only be measured with client data in a pilot.");
  await pres.writeFile({ fileName: "/home/claude/deck/late_payment_recording.pptx" });
  await applyTheme("/home/claude/deck/late_payment_recording.pptx", THEME);
  console.log("ok");
})().catch(e => { console.error(e); process.exit(1); });
