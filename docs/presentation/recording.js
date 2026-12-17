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
  bullets(s, ["For any billing business, getting paid on time is a top priority: it is the cash flow.", "Customers already get ample time to pay. Even so, some invoices end up late.", "Often there is a reason we could have seen earlier: a dispute, a billing question, a missing PO."], { x: 0.5, y: 1.2, w: 8.6, h: 2.3, fontSize: 17, paraSpaceAfter: 12 });
  T(s, "Our question: can we spot those invoices early and act before the due date, so the payment comes in on time?", { x: 0.5, y: 3.7, w: 8.8, h: 0.8, fontSize: 17, bold: true, color: TEAL });
  s.addNotes("When we looked for an idea with real business potential, cash flow stood out.\n\nFor any billing business, getting paid on time matters a lot. Customers already get plenty of time to pay, but some invoices still end up late. And when you look into them, there's often a reason we could have seen earlier: a dispute, a question about the bill, or a missing purchase order.\n\nSo our question was simple: can we spot those invoices early, and act before the due date, so the payment comes in on time?");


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
  [["Cash arrives later than planned", RED], ["Cash forecasts are less certain", AMB], ["Effort spent on low-risk invoices", SLATE], ["Disputes and missing POs found late", NAVY]].forEach(([t, col], i) => { const x = 0.5 + i * 2.28; card(s, x, 4.05, 2.1, 0.85, MIST); s.addShape(pres.shapes.OVAL, { x: x + 0.15, y: 4.33, w: 0.28, h: 0.28, fill: { color: col }, line: { type: "none" } }); T(s, t, { x: x + 0.55, y: 4.05, w: 1.45, h: 0.85, fontSize: 12, valign: "middle" }); });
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
  s.addNotes("So the app does three things.\n\nIt predicts the chance that each open invoice will be paid late. It explains why, in plain words, based on the customer's own history. And it helps the team act early, with a ranked worklist and a reminder or call brief that a person approves.");

  s = content("What's different", "Main");
  bullets(s, ["It checks each invoice twice: on the day it's created, and again 10 days before it's due.", "It reads the collector notes, so a dispute or missing PO raises the risk before the payment is late.", "It explains every score in plain words, not just a number.", "Machine learning does the prediction. Generative AI only writes: a reminder email, or a call brief for the collector.", "A person approves everything. Nothing is sent automatically."], { x: 0.5, y: 1.15, w: 8.8, h: 3.8, fontSize: 17, paraSpaceAfter: 12 });
  s.addNotes("A few things make this different.\n\nWe check each invoice twice, not once: on the day it's created, and again ten days before it's due.\n\nWe use the collector notes. If a customer raises a dispute or says a PO is missing, the risk goes up before the payment is late.\n\nEvery score comes with reasons in plain words.\n\nAnd we use each kind of AI for what it's good at. Machine learning makes the prediction, because we can measure it. Generative AI only writes the reminder or the call brief, and a person approves everything.");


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
  s.addNotes("On invoice day, all we know is the customer's payment history, so that's what the first check uses. Ten days before the due date, we check again with everything that's happened since, especially the collector notes, and ten days still leaves enough time to fix the issue and get paid on time.\n\nHere's a real example from the app, and then I'll show it live.\n\nThis invoice scored 48 percent on the day it was created, so Medium risk, just monitor it. Ten days before the due date, the notes show a dispute, and the score goes up to 83 percent, High risk.\n\nOne honest point: the notes in this dataset are synthetic, built around real dispute events, so this gain is on the optimistic side.\n\n[Alt+Tab to the browser. The IBM set is locked and today's batch has run.]\nThis is today's run. Every open invoice gets a score and a High, Medium or Low label.\n\n[Go to Invoices.]\nThis is the worklist, riskiest first. Let's open the top one, invoice 8401420623.\n\n[Invoice detail.]\nYou can see the 48 percent on invoice day and the 83 percent today. And here's why: a note says the customer thinks they were billed twice.\n\nBecause there's an open dispute, the app doesn't suggest a payment reminder. That would be the wrong move.\n\n[Zoom in. Click Write call brief, open the call brief.]\nInstead, it writes a call brief for the collector: why it's high risk, what the issue is, and what to ask. Only masked details go to the AI, and the app checks the text before showing it.\n\n[Zoom back. Open invoice 3922850581, ninth in the list. Click AI draft.]\nThis one has no dispute, so the app drafts a reminder email. It mentions the invoice, the amount and the due date, and nothing about risk scores.\n\n[Click Approve, then Send (simulated).]\nA person approves it and sends it. In the prototype, sending is simulated.\n\n[Go to Actions.]\nAnd everything is logged here.\n\n[Alt+Tab back to PowerPoint. Type 7, Enter.]");

  // 4 Stakeholders
  s = content("Who benefits, and what is measured so far", "Main");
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
  s.addNotes("Does it work? We tested it on about twelve and a half thousand invoices the model had never seen.\n\nIf the team works the riskiest twenty percent of the list, they reach sixty-four percent of the invoices that were actually paid late. A simple rule, 'they were late last time', gets forty-nine percent.\n\nSo with the same effort, the team finds about a third more of the late payments.");

  s = content("What it means for the client, and for us", "Main");
  T(s, "For the client", { x: 0.5, y: 1.05, w: 4.3, h: 0.4, fontSize: 16, bold: true, color: TEAL });
  bullets(s, ["Cash comes in earlier, and fewer policies get a cancellation notice", "Collectors spend their time on the invoices that need it", "Disputes and missing POs are sorted before the due date", "A steadier, more predictable cash flow"], { x: 0.5, y: 1.5, w: 4.3, h: 2.9, fontSize: 15, paraSpaceAfter: 10 });
  T(s, "For Cognizant", { x: 5.2, y: 1.05, w: 4.3, h: 0.4, fontSize: 16, bold: true, color: NAVY });
  bullets(s, ["A new AI service we can offer in billing accounts we already support", "A reusable build, so the next team starts faster", "A working example of machine learning and generative AI used together, with controls"], { x: 5.2, y: 1.5, w: 4.3, h: 2.9, fontSize: 15, paraSpaceAfter: 10 });
  T(s, "The ranking is measured. The cash and cost effects need a pilot to measure.", { x: 0.5, y: 4.6, w: 9, h: 0.3, fontSize: 11, italic: true, color: SLATE });
  s.addNotes("For the client, the main benefit is cash coming in earlier, and in insurance, fewer cancellation notices. Collectors spend their time where it's needed, and disputes get sorted before the due date.\n\nFor Cognizant, it's a new AI service we can offer in billing accounts we already support, and a build the next team can reuse.\n\nTo be clear, the ranking result is measured. The cash and cost benefits are what a pilot would measure.");


  s = content("Where the industry is going", "Main");
  bullets(s, ["Finance teams are adopting AI assistants and agents. Gartner says 57% are implementing or planning agentic AI.", "Collections are moving from chasing late payments to predicting them.", "The expectation is controlled AI: it suggests, a person decides, and everything is logged."], { x: 0.5, y: 1.15, w: 8.8, h: 2.4, fontSize: 17, paraSpaceAfter: 14 });
  T(s, "This app follows all three, on a small scale.", { x: 0.5, y: 3.7, w: 9, h: 0.4, fontSize: 15, bold: true, color: TEAL });
  T(s, "Gartner figure as cited by Billtrust, 2026.", { x: 0.5, y: 4.8, w: 9, h: 0.25, fontSize: 9, color: SLATE });
  s.addNotes("This fits where the industry is heading.\n\nFinance teams are adopting AI assistants and agents. Collections are moving from chasing late payments to predicting them. And companies want AI that suggests, while a person decides.\n\nOur app does all three, on a small scale.");


  s = content("Where it fits", "Main");
  bullets(s, ["Large receivables platforms, such as HighRadius and Microsoft Dynamics 365, already predict late payments. They are full platforms, licensed and set up separately.", "This is a lighter layer beside the billing system the client already runs. It is built around insurance billing (insured or broker, cancellation notices) and uses the collector notes.", "What's hard to copy is the domain knowledge and the access to the client's data, in accounts where Cognizant already supports billing."], { x: 0.5, y: 1.1, w: 9, h: 2.9, fontSize: 15, paraSpaceAfter: 10 });
  card(s, 0.5, 4.05, 9.0, 0.75, MIST);
  T(s, [{ text: "Market: ", options: { bold: true, color: NAVY } }, { text: "receivables automation is about a $5 billion market, growing around 13% a year (Grand View Research). Banking, financial services and insurance is its largest user group." }], { x: 0.7, y: 4.05, w: 8.6, h: 0.75, fontSize: 12.5, valign: "middle" });
  s.addNotes("There are already big receivables platforms that predict late payments, like HighRadius or Microsoft Dynamics. They're full platforms that a company licenses and sets up.\n\nOurs is a lighter layer that sits beside the billing system the client already has. It's built around insurance billing, and it uses the collector notes.\n\nWhat's hard to copy is the domain knowledge and the access to the client's data, in accounts where we already support billing.\n\nAnd the market is real: receivables automation is around a five-billion-dollar market, growing about thirteen percent a year.");


  s = content("Can other teams use it?", "Main");
  bullets(s, ["Yes. The app and the model are separate, and the settings (reason words, message templates, AI prompts, cut-offs) live in files.", "It already runs on two different public datasets.", "For a new team: map their invoice fields, set their grace period, retrain on their history, and pilot with one group.", "It fits any team that bills by invoice: other insurers, utilities, telecom, distribution."], { x: 0.5, y: 1.15, w: 8.8, h: 3.6, fontSize: 17, paraSpaceAfter: 14 });
  s.addNotes("Can other teams use it? Yes.\n\nThe app and the model are separate, and the settings, like the reason wording, message templates and AI prompts, are in files. It already runs on two different datasets.\n\nFor a new team, we'd map their invoice fields, set their grace period, retrain on their history, and pilot it with one group. It works for any business that bills by invoice.");

  // 26 Conclusion
    s = pres.addSlide({ masterName: "DARK", sectionTitle: "Main" });
  T(s, "Conclusion and business opportunity", { x: 0.6, y: 0.35, w: 8.8, h: 0.6, fontSize: 26, bold: true, color: WHITE, fontFace: "Cambria" });
  T(s, "“We have developed an application that helps identify payment risks before invoices become overdue. By combining predictive insights, invoice-level explanations, and updated risk assessments, the solution creates an opportunity to move from reactive collections toward proactive receivables management. With appropriate client data integration, security, validation, and operational controls, the application can be evaluated for enterprise deployment.”", { x: 0.6, y: 1.0, w: 8.8, h: 1.55, fontSize: 13, italic: true, color: "CADCE8", fontFace: "Cambria" });
  [["Demonstrated", "Ranking that beats a simple rule on unseen invoices; 64% of late invoices in the riskiest 20%", "7FD1B9"], ["Implemented", "Working app: two checks, reasons, bands, reminder and call brief with human approval", "A8DC8F"], ["Needed for production", "Client data, connectors, security, MLOps, real notes, fairness fixes", AMB], ["Opportunity", "A pilot with one team to measure cash and effort benefits", "8FB3D9"]].forEach(([h, b, col], i) => { const x = 0.6 + i * 2.25; s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: 2.8, w: 2.05, h: 2.1, rectRadius: 0.06, fill: { color: "13496D" }, line: { color: col, width: 1.5 } }); T(s, h, { x: x + 0.15, y: 2.9, w: 1.8, h: 0.35, fontSize: 13, bold: true, color: col }); T(s, b, { x: x + 0.15, y: 3.3, w: 1.8, h: 1.5, fontSize: 11, color: WHITE }); });
  s.addNotes("To sum up: we built a working app that predicts late payments before the due date, explains why, and helps a person act early.\n\nIt's tested on invoices it never saw, it beats a simple rule, and it uses only public and synthetic data.\n\nThe next step we'd suggest is a pilot with one billing team, on their own invoices and notes, to measure the cash and effort saved.\n\nThank you.");

  pres.addSection({ title: "Backup" });
  s = pres.addSlide({ masterName: "DIVIDER", sectionTitle: "Backup" });
  s.addText("Backup slides", { placeholder: "title" });
  s.addText("For questions: architecture, how the reasons work, what changes for a real client, ROI, and risks.", { placeholder: "body" });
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

  // ROI method
  s = content("How we estimate ROI, without client figures", "Backup");
  tag(s, PROP);
  const rf = [["3 IT figures", "Notices sent, premium on notices, late-payment accounts", "ext"], ["Model accuracy", "Test result: 60% flagged, 46% correct", "int"], ["Planning assumptions", "Low, middle, high; each labelled", "prop"], ["Excel calculator", "Formulas, no client data stored here", "key"], ["Outputs", "Net benefit, ROI, break-even success rate", "navy"]];
  rf.forEach(([h, b, k], i) => { const x = 0.5 + i * 1.84; box(s, x, 1.3, 1.62, 0.95, h, b, k); if (i < 4) arr(s, x + 1.63, 1.775, x + 1.83, 1.775); });
  T(s, [{ text: "ROI = ", options: { bold: true, color: NAVY } }, { text: "(admin savings + earlier cash + bad debt avoided \u2212 extra follow-up \u2212 running cost) \u00f7 running cost" }], { x: 0.5, y: 2.42, w: 9, h: 0.3, fontSize: 12 });
  card(s, 0.5, 2.85, 3.0, 2.1, "DCEFEA");
  bullets(s, [{ text: "Why break-even leads", options: { bold: true, color: TEAL } }, "Answers \"what must be true for this to pay off?\"", "Needs no client totals in the deck", "Example: pays off if early contact prevents 13% of flagged notices (sample inputs)"], { x: 0.65, y: 2.92, w: 2.75, h: 2.0, fontSize: 11 });
  card(s, 3.7, 2.85, 5.8, 2.1, MIST);
  bullets(s, [{ text: "Conditions and caveats", options: { bold: true, color: AMB } }, "Client agrees which business is in scope", "Early contact allowed by regulation and broker agreements", "Built from IT data plus typical planning assumptions, each labelled; not yet confirmed by Finance", "Accuracy from public B2B invoices: re-measured on client data", "Final ROI recalculated from pilot results at the last gate", "Client figures entered offline, inside company systems"], { x: 3.85, y: 2.92, w: 5.55, h: 2.0, fontSize: 10.5, paraSpaceAfter: 2 });
  s.addNotes("How we estimate return without showing any client totals. Three yearly figures come from IT systems: cancellation notices sent, premium on those notices and accounts with at least one late payment. They are entered offline into an Excel calculator, together with the model's test accuracy and planning assumptions in low, middle and high cases: early-contact success, cost per notice and per reinstatement, cost of capital, write-off rate, collector time and running cost. Each assumption is labelled; only cost of capital and agency fees are common rules of thumb, the rest are planning assumptions to replace in the pilot. The calculator returns net benefit, ROI and the break-even success rate. We lead with break-even because it answers what must be true for the solution to pay off without exposing client figures. The conditions on the right matter: the client must agree the scope of business, early contact must be allowed, and the final ROI is recalculated from measured pilot results.");

  // 25 Risks
  s = content("Risks, limitations and mitigations", "Backup");
  s.addTable([[{ text: "Risk", options: { bold: true, color: WHITE, fill: { color: HEX.navy } } }, { text: "Existing control (prototype)", options: { bold: true, color: WHITE, fill: { color: HEX.teal } } }, { text: "Future recommendation", options: { bold: true, color: WHITE, fill: { color: HEX.amber } } }],
    ["New customers, thin history", "History group input; none and limited routed to review", "Per-group cut-offs or a separate model"], ["Changing payment behaviour, drift", "Time-based test on later months", "Drift monitoring, scheduled retraining"], ["Data quality problems", "Quality rules Q1 to Q13; run fails on bad data", "Pipeline monitoring and quarantine"], ["False alarms and misses", "Person approves; cut-offs adjustable", "Feedback from outcomes; pilot review"], ["Unfair treatment of groups", "Fairness check; 5 groups routed to review", "Fix the gaps per group, then re-test"], ["Integration failures", "None (no connectors yet)", "Retry, alerts, keep last scores"], ["Security and access", "Password gate, masking, no auto-send", "SSO, roles, encryption, audit"], ["Adoption by collectors", "Plain words, reasons, walkthrough", "Pilot, training, collector feedback"], ["Synthetic notes", "Labelled as an upper bound everywhere", "Real notes; B must beat A"]],
    { x: 0.5, y: 1.05, w: 9.0, colW: [2.4, 3.3, 3.3], fontSize: 10, color: HEX.ink, border: { type: "solid", color: HEX.grid, pt: 0.5 }, rowH: 0.38, fontFace: "Calibri" });
  s.addNotes("Each row pairs a realistic risk with what the prototype already does and what we recommend next. Thin history: the model knows when history is missing, and those invoices are routed to review. Drift: the test on later months shows it held up over time, but production needs monitoring and retraining. Data quality: rules already stop the run on bad data. False predictions: a person approves every action and cut-offs are adjustable. Fairness: five groups fail our rule today; we route them to review rather than hide it, and the fix is per-group cut-offs or retraining with fairness limits. Integration has no control today because there are no connectors. Security today is a password gate, masking and no automatic sending. Adoption depends on a pilot with real collectors. Synthetic notes are the biggest caveat for Stage 2.");

  await pres.writeFile({ fileName: "/home/claude/deck/late_payment_recording.pptx" });
  await applyTheme("/home/claude/deck/late_payment_recording.pptx", THEME);
  console.log("ok");
})().catch(e => { console.error(e); process.exit(1); });
