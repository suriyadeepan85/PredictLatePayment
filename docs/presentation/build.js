const pptxgen = require("pptxgenjs");
const React = require("react");
const ReactDOMServer = require("react-dom/server");
const sharp = require("sharp");
const fa = require("react-icons/fa");
const { applyTheme } = require("/root/.claude/skills/synced/29c87fef-4e6d-4f6d-babe-73a5fe5e3946_bd276197-1ca0-4e90-bb64-c5ca1767a622/pptx/scripts/apply_theme.js");

const HEX = { navy: "0B3C5D", teal: "1D7874", amber: "E09F3E", red: "B5462F", green: "2A8C6E", slate: "5C7A94", ink: "1B2A3A", mist: "EEF3F6", grid: "D5DEE5", white: "FFFFFF" };
const THEME = {
  name: "Receivables",
  headFontFace: "Cambria",
  bodyFontFace: "Calibri",
  colors: { dk1: HEX.ink, lt1: HEX.white, dk2: HEX.navy, lt2: HEX.mist, accent1: HEX.teal, accent2: HEX.amber, accent3: HEX.red, accent4: HEX.green, accent5: HEX.slate, accent6: "E9C46A", hlink: HEX.teal, folHlink: HEX.slate },
};

async function icon(Comp, color) {
  const svg = ReactDOMServer.renderToStaticMarkup(React.createElement(Comp, { color: "#" + color, size: 256 }));
  const buf = await sharp(Buffer.from(svg)).png().toBuffer();
  return "image/png;base64," + buf.toString("base64");
}

(async () => {
  const pres = new pptxgen();
  pres.layout = "LAYOUT_16x9";
  pres.title = "AI-Powered Late Payment Prediction";
  pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
  const C = pres.SchemeColor;
  const RED = C.accent3, AMB = C.accent2, GRN = C.accent4, TEAL = C.accent1, NAVY = C.text2, INK = C.text1, MIST = C.background2, WHITE = C.background1, SLATE = C.accent5;

  pres.defineSlideMaster({
    title: "DARK", background: { color: NAVY },
    objects: [{ placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.9, w: 5.5, h: 1.95, fontFace: "Cambria", fontSize: 36, bold: true, color: WHITE, valign: "bottom", align: "left", margin: 0 }, text: "" } }],
  });
  pres.defineSlideMaster({
    title: "DARK_CLOSE", background: { color: NAVY },
    objects: [{ placeholder: { options: { name: "title", type: "title", x: 0.65, y: 0.4, w: 8.8, h: 0.9, fontFace: "Cambria", fontSize: 30, bold: true, color: WHITE, valign: "middle", align: "left", margin: 0 }, text: "" } }],
  });
  pres.defineSlideMaster({
    title: "CONTENT", background: { color: WHITE },
    objects: [
      { placeholder: { options: { name: "title", type: "title", x: 0.5, y: 0.25, w: 9.0, h: 0.75, fontFace: "Cambria", fontSize: 26, bold: true, color: NAVY, valign: "middle", margin: 0 }, text: "" } },
      { text: { text: "Late payment prediction · hackathon prototype · public data only", options: { x: 0.5, y: 5.25, w: 6, h: 0.25, fontSize: 9, color: SLATE, margin: 0 } } },
    ],
    slideNumber: { x: 9.0, y: 5.25, w: 0.5, h: 0.25, fontSize: 9, color: SLATE, align: "right" },
  });

  const I = {};
  const want = { invoice: [fa.FaFileInvoiceDollar, HEX.white], search: [fa.FaSearch, HEX.white], bolt: [fa.FaBolt, HEX.white], chart: [fa.FaChartLine, HEX.white], user: [fa.FaUserCheck, HEX.white], sync: [fa.FaSyncAlt, HEX.white], warn: [fa.FaExclamationTriangle, HEX.white], clock: [fa.FaClock, HEX.white], eye: [fa.FaEye, HEX.white], bullseye: [fa.FaBullseye, HEX.white], users: [fa.FaUsers, HEX.white], money: [fa.FaMoneyBillWave, HEX.white], hand: [fa.FaHandshake, HEX.white], unlock: [fa.FaUnlockAlt, HEX.white], list: [fa.FaListOl, HEX.white], bell: [fa.FaBell, HEX.white], invoiceNavy: [fa.FaFileInvoiceDollar, HEX.navy], warnAmber: [fa.FaExclamationTriangle, HEX.amber] };
  for (const [k, [comp, col]] of Object.entries(want)) I[k] = await icon(comp, col);

  const T = (s, text, o) => s.addText(text, Object.assign({ isTextBox: true, fontSize: 14, color: INK, margin: 0, valign: "top" }, o));
  const card = (s, x, y, w, h, fill, name) => s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.08, fill: { color: fill || MIST }, line: { type: "none" }, objectName: name });
  const disc = (s, x, y, d, fill, img, name) => { s.addShape(pres.shapes.OVAL, { x, y, w: d, h: d, fill: { color: fill }, line: { type: "none" }, objectName: name }); s.addImage({ data: img, x: x + d * 0.25, y: y + d * 0.25, w: d * 0.5, h: d * 0.5 }); };
  const arrow = (s, x1, y1, x2, y2, col) => s.addShape(pres.shapes.LINE, { x: x1, y: y1, w: x2 - x1, h: y2 - y1, line: { color: col || SLATE, width: 1.5, endArrowType: "triangle" } });
  const pill = (s, x, y, w, text, fill) => { s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h: 0.32, rectRadius: 0.16, fill: { color: fill }, line: { type: "none" } }); T(s, text, { x, y, w, h: 0.32, fontSize: 11, bold: true, color: WHITE, align: "center", valign: "middle" }); };
  const content = (title, sec) => { const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: sec }); s.addText(title, { placeholder: "title" }); return s; };

  // 1 Title
  pres.addSection({ title: "Why" });
  let s = pres.addSlide({ masterName: "DARK", sectionTitle: "Why" });
  s.addText("AI-Powered Late Payment Prediction", { placeholder: "title" });
  T(s, "Identifying payment risks early. Taking action before payments become overdue.", { x: 0.6, y: 2.95, w: 5.6, h: 0.8, fontSize: 16, color: "CADCE8" });
  s.addShape(pres.shapes.LINE, { x: 6.4, y: 4.1, w: 3.1, h: 0, line: { color: "6C8EAD", width: 2 } });
  [[6.5, "Invoice"], [7.6, "Early warning"], [8.7, "Due date"]].forEach(([x, l], i) => {
    s.addShape(pres.shapes.OVAL, { x: x + 0.12, y: 3.98, w: 0.24, h: 0.24, fill: { color: i === 1 ? AMB : "6C8EAD" }, line: { type: "none" } });
    T(s, l, { x: x - 0.3, y: 4.3, w: 1.1, h: 0.3, fontSize: 11, color: "CADCE8", align: "center" });
  });
  card(s, 6.45, 1.55, 1.15, 1.5, WHITE, "invoice-card"); s.addImage({ data: I.invoiceNavy, x: 6.75, y: 1.8, w: 0.55, h: 0.55 });
  T(s, "INV", { x: 6.45, y: 2.5, w: 1.15, h: 0.3, fontSize: 11, bold: true, color: NAVY, align: "center" });
  disc(s, 7.85, 2.75, 0.7, AMB, I.warn, "warning");
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 0.6, y: 4.3, w: 5.6, h: 0.42, rectRadius: 0.06, fill: { color: "13496D" }, line: { color: AMB, width: 1 } });
  T(s, [{ text: "Try the live app: ", options: { bold: true, color: "FFFFFF" } }, { text: "late-payment-risk-app.streamlit.app", options: { color: "F2C27B", bold: true, hyperlink: { url: "https://late-payment-risk-app.streamlit.app/" } } }, { text: "   ·   Password: demo2026", options: { bold: true, color: "FFFFFF" } }], { x: 0.75, y: 4.3, w: 5.4, h: 0.42, fontSize: 12, valign: "middle" });
  T(s, "Prototype built on public and synthetic data · November 2026", { x: 0.6, y: 4.85, w: 6, h: 0.3, fontSize: 11, color: "9FB6C8" });
  s.addNotes("This deck explains a working prototype that flags invoices likely to be paid late, early enough to act. It was built and tested on public invoice data and synthetic collector notes; no client data was used. Every figure in this deck comes from the prototype's test results, except where a slide says 'illustrative'.");

  // 2 Challenge
  s = content("Are we finding out about payment delays too late?", "Why");
  const tl = (y, label, steps, hiIdx, col) => {
    T(s, label, { x: 0.5, y: y - 0.05, w: 1.6, h: 0.5, fontSize: 14, bold: true, color: col });
    s.addShape(pres.shapes.LINE, { x: 2.2, y: y + 0.2, w: 7.2, h: 0, line: { color: HEX.grid, width: 2 } });
    steps.forEach((t, i) => {
      const x = 2.2 + i * 1.75;
      s.addShape(pres.shapes.OVAL, { x: x - 0.11, y: y + 0.09, w: 0.22, h: 0.22, fill: { color: hiIdx.includes(i) ? col : SLATE }, line: { type: "none" } });
      T(s, t, { x: x - 0.75, y: y + 0.42, w: 1.5, h: 0.6, fontSize: 12, align: "center", color: INK });
    });
  };
  tl(1.35, "Today: reactive", ["Invoice issued", "Payment due date", "Payment is late", "Collections notices", "Follow-up begins"], [2, 3, 4], RED);
  tl(2.75, "Opportunity: proactive", ["Invoice issued, risk checked", "10 days before due, risk re-checked", "Payment due date", "Fewer surprises", "Follow-up already under way"], [0, 1], TEAL);
  card(s, 0.5, 4.15, 9.0, 0.85, MIST, "key-message");
  T(s, [{ text: "Key message: ", options: { bold: true, color: NAVY } }, { text: "by the time an invoice is overdue, the chance to step in early may already be gone." }], { x: 0.75, y: 4.15, w: 8.5, h: 0.85, valign: "middle", fontSize: 15 });
  s.addNotes("Illustrative scenario: a company issues 1,000 invoices worth $5 million. Most customers pay on time, some usually pay late, and some invoices carry disputes or missing purchase orders. Without a risk signal, the team cannot tell which invoices deserve attention first, so it learns about problems only after the due date. The costs: cash arrives later than planned, forecasts are less certain, collectors spend time on low-risk invoices, and disputes surface late. These figures are illustrative, not project results.");

  // 3 Solution
  pres.addSection({ title: "How it works" });
  s = content("Predict. Understand. Act early.", "How it works");
  [["Predict", "Estimate which invoices are likely to be paid late, and how likely.", I.chart, TEAL],
   ["Understand", "Show the reasons behind each risk, in plain words.", I.search, NAVY],
   ["Act", "Rank follow-up, draft reminders, and flag disputes or missing purchase orders.", I.bolt, AMB]].forEach(([h, b, img, col], i) => {
    const x = 0.6 + i * 3.05;
    card(s, x, 1.35, 2.75, 3.3, MIST, "cap-" + h);
    disc(s, x + 0.95, 1.6, 0.85, col, img, "icon-" + h);
    T(s, h, { x: x + 0.2, y: 2.6, w: 2.35, h: 0.45, fontSize: 20, bold: true, color: NAVY, align: "center", fontFace: "Cambria" });
    T(s, b, { x: x + 0.25, y: 3.1, w: 2.25, h: 1.3, fontSize: 14, align: "center" });
    if (i < 2) arrow(s, x + 2.78, 3.0, x + 3.02, 3.0, SLATE);
  });
  s.addNotes("Three capabilities. Predict: every invoice gets a probability of late payment. Understand: the app lists the factors that pushed the estimate up or down. Act: invoices are ranked so the team works the riskiest first, and the app can draft a reminder that an employee reviews and sends. The app never contacts a customer by itself.");

  // 4 Workflow
  s = content("How the application works, step by step", "How it works");
  const steps = [["Invoice and payment history", "What we know about the invoice and how this customer has paid before"],
    ["AI estimate", "The model compares it with thousands of past invoices"],
    ["Late-payment probability", "For example 74%: the chance it is paid more than 3 days late"],
    ["Risk band", "High risk, Medium risk or Low risk"],
    ["Money at risk", "Invoice amount × probability, to rank by cash impact"],
    ["Employee review and action", "Chase, review or monitor; a person decides"],
    ["Outcome and re-check", "New information triggers a second look; outcomes improve the next model"]];
  steps.forEach(([h, b], i) => {
    const row = i < 4 ? 0 : 1, col = row ? i - 4 : i;
    const x = row ? 1.65 + col * 2.3 : 0.5 + col * 2.3, y = row ? 3.25 : 1.3;
    card(s, x, y, 2.0, 1.65, i === 3 ? "FBEFD9" : MIST, "step-" + (i + 1));
    T(s, String(i + 1), { x: x + 0.15, y: y + 0.12, w: 0.4, h: 0.35, fontSize: 18, bold: true, color: TEAL, fontFace: "Cambria" });
    T(s, h, { x: x + 0.15, y: y + 0.45, w: 1.75, h: 0.5, fontSize: 13, bold: true, color: NAVY });
    T(s, b, { x: x + 0.15, y: y + 0.95, w: 1.75, h: 0.65, fontSize: 11, color: INK });
    if (i < 3) arrow(s, x + 2.02, y + 0.82, x + 2.28, y + 0.82);
    if (i >= 4 && i < 6) arrow(s, x + 2.02, y + 0.82, x + 2.28, y + 0.82);
  });
  s.addShape(pres.shapes.LINE, { x: 8.0, y: 2.95, w: -0.0, h: 0.15, line: { color: SLATE, width: 1.5 } });
  s.addShape(pres.shapes.LINE, { x: 2.65, y: 3.1, w: 5.35, h: 0, line: { color: SLATE, width: 1.5, beginArrowType: "triangle" } });
  s.addShape(pres.shapes.LINE, { x: 2.65, y: 3.1, w: 0, h: 0.13, line: { color: SLATE, width: 1.5, endArrowType: "triangle" } });
  s.addNotes("Plain-language walk-through. 1: the inputs are the invoice itself and the customer's payment record up to the invoice date. 2: the model compares this invoice with past invoices whose outcome is known. 3: it gives a probability; late means paid more than 3 calendar days after the due date. 4: the probability is turned into a band. Bands are our own cut-offs on the probability, not labels from the data: the riskiest 20% of invoices are High risk, the next 30% Medium risk. 5: amount times probability gives money at risk, used only for ranking; it is not expected loss. 6: an employee decides. 7: outcomes are recorded for retraining.");

  // 5 Two stages
  s = content("Two opportunities to identify payment risk", "How it works");
  s.addShape(pres.shapes.LINE, { x: 0.8, y: 1.75, w: 8.4, h: 0, line: { color: HEX.grid, width: 3 } });
  [[0.8, "Invoice created", "Stage 1 check", TEAL], [4.4, "10 days before due", "Stage 2 re-check", AMB], [6.6, "Due date", "", SLATE], [7.5, "+3 days grace", "", SLATE], [9.2, "Paid: on time or late", "", NAVY]].forEach(([x, a, b, col]) => {
    s.addShape(pres.shapes.OVAL, { x: x - 0.14, y: 1.61, w: 0.28, h: 0.28, fill: { color: col }, line: { type: "none" } });
    T(s, a, { x: x - 0.8, y: 1.15, w: 1.6, h: 0.35, fontSize: 12, bold: true, align: "center", color: INK });
    if (b) T(s, b, { x: x - 0.8, y: 1.98, w: 1.6, h: 0.3, fontSize: 12, align: "center", color: col, bold: true });
  });
  const stage = (x, col, head, lines) => {
    card(s, x, 2.55, 4.35, 2.45, MIST, head);
    pill(s, x + 0.25, 2.72, 1.6, head.split(":")[0], col);
    T(s, head.split(": ")[1], { x: x + 2.0, y: 2.72, w: 2.2, h: 0.32, fontSize: 13, bold: true, color: NAVY, valign: "middle" });
    T(s, lines.map((t, i) => ({ text: t, options: { bullet: true, breakLine: i < lines.length - 1 } })), { x: x + 0.25, y: 3.15, w: 3.95, h: 1.8, fontSize: 13, paraSpaceAfter: 4 });
  };
  stage(0.5, TEAL, "Stage 1: at invoice creation", ["Uses the invoice and the customer's payment history", "Flags risk on day one, so the team can plan", "Tested on unseen months of real public invoices"]);
  stage(5.15, AMB, "Stage 2: an updated view", ["Adds what has happened since: disputes, missing POs, promises to pay, escalations", "Can raise, lower or keep the risk", "Tested with synthetic notes: a best case until real notes are used"]);
  s.addNotes("Stage 2 is not a repeat of Stage 1. It adds operational information that did not exist on the invoice date, taken from collector notes: open disputes and their reason, missing purchase orders or wrong contacts, promises to pay, escalations, recent contact count, tone of the latest note and open claims. Important: the prototype's notes are synthetic, generated and anchored to real dispute events in the public data, so the Stage 2 gain is an upper bound. Late means paid more than 3 calendar days after the contractual due date; the 3-day grace period is a business assumption.");

  // 6 Dashboard
  pres.addSection({ title: "Using it" });
  s = content("Risk dashboard: where should the business focus?", "Using it");
  [["9,654", "invoices monitored", "$312.1M face value", NAVY], ["1,189", "High risk", "$42.0M face value", RED], ["2,777", "Medium risk", "$90.6M face value", AMB], ["$18.8M", "money at risk, High risk", "amount × probability", TEAL]].forEach(([v, l, sub, col], i) => {
    const x = 0.5 + i * 2.3;
    card(s, x, 1.2, 2.1, 1.3, MIST, "kpi-" + i);
    T(s, v, { x: x + 0.15, y: 1.3, w: 1.8, h: 0.55, fontSize: 28, bold: true, color: col, fontFace: "Cambria" });
    T(s, l, { x: x + 0.15, y: 1.85, w: 1.85, h: 0.3, fontSize: 12, bold: true, color: INK });
    T(s, sub, { x: x + 0.15, y: 2.13, w: 1.85, h: 0.3, fontSize: 11, color: SLATE });
  });
  s.addChart(pres.charts.BAR, [{ name: "Invoices", labels: ["High risk", "Medium risk", "Low risk"], values: [1189, 2777, 5688] }], {
    x: 0.5, y: 2.7, w: 4.6, h: 2.35, barDir: "bar", chartColors: [HEX.red, HEX.amber, HEX.green], invertedColors: [HEX.red, HEX.amber, HEX.green],
    showTitle: true, title: "Invoices by risk band", titleFontSize: 12, titleColor: HEX.navy, titleFontFace: "+mn-lt",
    showValue: true, dataLabelPosition: "outEnd", dataLabelFontSize: 11, dataLabelColor: HEX.ink, dataLabelFontFace: "+mn-lt", dataLabelFormatCode: "#,##0",
    catAxisLabelColor: HEX.ink, catAxisLabelFontSize: 11, catAxisLabelFontFace: "+mn-lt", valAxisHidden: true, valGridLine: { style: "none" }, catGridLine: { style: "none" }, showLegend: false, catAxisOrientation: "maxMin",
  });
  T(s, [{ text: "How to read it", options: { bold: true, color: NAVY, breakLine: true } },
    { text: "High risk (likely late): chase these first", options: { bullet: true, breakLine: true } },
    { text: "Medium risk (watch): review before the due date", options: { bullet: true, breakLine: true } },
    { text: "Low risk (likely on time): monitor only", options: { bullet: true, breakLine: true } },
    { text: "Money at risk ranks by cash impact; it is not expected loss", options: { bullet: true } }], { x: 5.4, y: 2.75, w: 4.1, h: 1.75, fontSize: 13, paraSpaceAfter: 4 });
  T(s, "Figures: the prototype's replay of February to May 2020 invoices from the public set; USD, CAD at 0.75.", { x: 5.4, y: 4.6, w: 4.1, h: 0.45, fontSize: 10, color: SLATE });
  s.addNotes("These are real outputs of the prototype on its replay period (public invoice set, February to May 2020), not illustrative numbers. 9,654 invoices are monitored. 1,189 fall in High risk with $42.0 million face value; 2,777 in Medium risk. Money at risk is each invoice's amount times its probability of being late: $18.8 million for the High risk band. It is a way to rank by cash impact, not a forecast of cash lost: a late invoice is usually still paid, just later. The app's own labels are High risk, Medium risk and Low risk, which correspond to high, medium and low risk.");

  // 7 Why
  s = content("Understanding why an invoice is at risk", "Using it");
  card(s, 0.5, 1.2, 4.3, 3.85, MIST, "sample-invoice");
  T(s, "Sample invoice", { x: 0.75, y: 1.33, w: 2, h: 0.3, fontSize: 11, color: SLATE });
  T(s, "Customer 0756 · $21,000.72 · 60-day terms", { x: 0.75, y: 1.6, w: 3.9, h: 0.35, fontSize: 14, bold: true, color: NAVY });
  T(s, "74%", { x: 0.75, y: 2.0, w: 1.3, h: 0.6, fontSize: 32, bold: true, color: RED, fontFace: "Cambria" });
  T(s, "chance of paying late", { x: 2.0, y: 2.12, w: 1.5, h: 0.45, fontSize: 11, color: INK });
  pill(s, 3.45, 2.12, 1.15, "High risk", RED);
  T(s, "Why", { x: 0.75, y: 2.75, w: 2, h: 0.3, fontSize: 12, bold: true, color: NAVY });
  [["Paid late on 18 of the last 21 invoices", 2.0], ["Payment terms code NAVQ", 1.25], ["Most recent invoice was paid late", 0.14], ["Past invoices 10 days late on average", 0.13]].forEach(([t, v], i) => {
    const y = 3.05 + i * 0.36;
    T(s, t, { x: 0.75, y, w: 2.7, h: 0.3, fontSize: 11, valign: "middle" });
    s.addShape(pres.shapes.RECTANGLE, { x: 3.5, y: y + 0.07, w: Math.max(0.06, v * 0.55), h: 0.16, fill: { color: RED }, line: { type: "none" } });
  });
  T(s, [{ text: "Suggested follow-up: ", options: { bold: true } }, { text: "chase with an early reminder" }], { x: 0.75, y: 4.55, w: 3.9, h: 0.35, fontSize: 12, color: INK });
  const col2 = (x, head, col, items) => {
    T(s, head, { x, y: 1.25, w: 2.2, h: 0.55, fontSize: 13, bold: true, color: col });
    T(s, items.map((t, i) => ({ text: t, options: { bullet: true, breakLine: i < items.length - 1 } })), { x, y: 1.85, w: 2.2, h: 2.4, fontSize: 13, paraSpaceAfter: 4 });
  };
  col2(5.1, "From history (Stage 1, at invoice date)", TEAL, ["How often this customer paid late", "How late, on average", "Most recent payment", "Invoice amount", "Payment terms"]);
  col2(7.4, "From new information (Stage 2)", AMB, ["Open dispute and reason", "Missing purchase order", "Promise to pay", "Escalation", "Recent contacts and tone"]);
  card(s, 5.1, 4.35, 4.4, 0.7, "FBEFD9", "caveat");
  T(s, "Each invoice shows only the factors that moved its own estimate. Not every factor applies to every invoice.", { x: 5.25, y: 4.35, w: 4.15, h: 0.7, fontSize: 12, valign: "middle" });
  s.addNotes("This is a real invoice from the prototype's replay, with the customer name masked. The estimate is 74%, in the High risk band, so the suggested action is to chase. The bars show how strongly each factor pushed the estimate up; the customer's record of paying late on 18 of the last 21 invoices matters most. Stage 1 factors come from history available on the invoice date. Stage 2 adds new operational information from notes. The app shows only the factors that apply to the invoice in front of you.");

  // 8 Action
  s = content("Helping employees decide what to do next", "Using it");
  [["A", "High risk: previous late payments", "Review payment history and consider an early reminder", RED],
   ["B", "High risk: missing purchase order", "Contact the customer to get the purchase order", RED],
   ["C", "Medium risk: open dispute", "Work with the billing or sales team to resolve it", AMB],
   ["D", "New promise to pay", "Check the new information and see whether the risk still holds", SLATE]].forEach(([k, h, a, col], i) => {
    const x = 0.5 + (i % 2) * 4.6, y = 1.2 + Math.floor(i / 2) * 1.3;
    card(s, x, y, 4.4, 1.15, MIST, "scenario-" + k);
    s.addShape(pres.shapes.OVAL, { x: x + 0.2, y: y + 0.3, w: 0.55, h: 0.55, fill: { color: col }, line: { type: "none" } });
    T(s, k, { x: x + 0.2, y: y + 0.3, w: 0.55, h: 0.55, fontSize: 18, bold: true, color: WHITE, align: "center", valign: "middle" });
    T(s, h, { x: x + 0.95, y: y + 0.15, w: 3.35, h: 0.35, fontSize: 13, bold: true, color: NAVY });
    T(s, [{ text: "Action: ", options: { bold: true } }, { text: a }], { x: x + 0.95, y: y + 0.5, w: 3.35, h: 0.55, fontSize: 12 });
  });
  const flow = [["App suggests and drafts", "Reminder draft from a template", TEAL], ["Employee reviews and edits", "Approves or rejects", NAVY], ["Employee sends (simulated)", "Outbox in the app; nothing leaves it", GRN]];
  flow.forEach(([h, b, col], i) => {
    const x = 0.5 + i * 3.1;
    card(s, x, 3.95, 2.8, 1.05, WHITE, "flow-" + i);
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: 3.95, w: 2.8, h: 1.05, rectRadius: 0.08, fill: { type: "none" }, line: { color: col, width: 1.5 } });
    T(s, h, { x: x + 0.15, y: 4.05, w: 2.5, h: 0.35, fontSize: 13, bold: true, color: col });
    T(s, b, { x: x + 0.15, y: 4.4, w: 2.5, h: 0.55, fontSize: 12 });
    if (i < 2) arrow(s, x + 2.83, 4.47, x + 3.07, 4.47);
  });
  T(s, "Scenarios are illustrative.", { x: 7.0, y: 3.7, w: 2.5, h: 0.22, fontSize: 10, color: SLATE, align: "right" });
  s.addNotes("Four illustrative scenarios showing how a risk becomes an action. The app maps bands to actions: High risk means chase, Medium risk means review, Low risk means monitor. For flagged invoices it can prepare a reminder draft, filled from a template in the prototype. The employee reviews it, approves or rejects it, and can send it to a simulated Outbox on the Actions page and set a follow-up status. Nothing leaves the app; real sending is a pilot step.");

  // 9 Not static
  s = content("Payment risk is not static", "Using it");
  card(s, 0.5, 1.35, 2.6, 2.9, MIST, "before");
  T(s, "Stage 1, invoice day", { x: 0.7, y: 1.5, w: 2.3, h: 0.3, fontSize: 12, color: SLATE });
  pill(s, 0.8, 1.95, 2.0, "High risk", RED);
  T(s, "Customer often paid late in the past", { x: 0.7, y: 2.5, w: 2.25, h: 0.8, fontSize: 13 });
  T(s, "New information arrives", { x: 3.3, y: 1.4, w: 2.2, h: 0.3, fontSize: 13, bold: true, color: NAVY, align: "center" });
  [["Customer confirms a payment date", 1.85], ["Missing PO received", 2.35], ["Dispute resolved or newly opened", 2.85], ["New emails or call notes", 3.35]].forEach(([t, y]) => {
    card(s, 3.35, y, 2.1, 0.4, WHITE);
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 3.35, y, w: 2.1, h: 0.4, rectRadius: 0.08, fill: { type: "none" }, line: { color: HEX.grid, width: 1 } });
    T(s, t, { x: 3.45, y, w: 1.95, h: 0.4, fontSize: 11, valign: "middle", align: "center" });
  });
  arrow(s, 3.12, 2.8, 3.32, 2.8); arrow(s, 5.48, 2.8, 5.95, 2.8);
  [["Risk goes down", "e.g. PO received, firm payment date", GRN, "Low risk"], ["Risk stays", "e.g. no reply, no change", RED, "High risk"], ["Risk goes up", "e.g. new dispute opened", RED, "High risk, higher"]].forEach(([h, b, col, band], i) => {
    const y = 1.35 + i * 1.0;
    card(s, 6.0, y, 3.5, 0.9, MIST, "after-" + i);
    T(s, h, { x: 6.15, y: y + 0.08, w: 1.7, h: 0.35, fontSize: 13, bold: true, color: NAVY });
    T(s, b, { x: 6.15, y: y + 0.43, w: 1.9, h: 0.4, fontSize: 11 });
    pill(s, 8.0, y + 0.29, 1.4, band.replace(", higher", ""), col);
  });
  T(s, "Stage 2 re-check, 10 days before due", { x: 6.0, y: 4.35, w: 3.5, h: 0.3, fontSize: 12, color: SLATE, align: "center" });
  T(s, "Illustrative example. The updated estimate can go down, stay the same or go up.", { x: 0.5, y: 4.65, w: 9, h: 0.35, fontSize: 12, italic: true, color: INK });
  s.addNotes("Illustrative example, not a real invoice. On invoice day the customer's history puts the invoice in High risk. Over the next weeks, new information arrives. Ten days before the due date, the Stage 2 re-check reads it. The estimate can fall (purchase order received, firm payment date), stay the same, or rise (a dispute is opened). In the prototype's tests, notes moved some individual invoices the wrong way, which is one reason a person always reviews.");

  // 10 Evidence
  pres.addSection({ title: "Trust" });
  s = content("Measuring whether the application gets it right", "Trust");
  T(s, "Stage 1 on 12,526 invoices it never saw in training (1,690 were late)", { x: 0.5, y: 1.1, w: 9, h: 0.3, fontSize: 13, color: SLATE });
  [["1,020", "late invoices correctly flagged", "Precision 46%: of 2,204 flagged, 1,020 were late", GRN],
   ["1,184", "flagged but paid on time", "False alarms: worth a check, not a chase", AMB],
   ["670", "late invoices missed", "Recall 60%: it caught 1,020 of 1,690", RED],
   ["12.7% vs 13.5%", "predicted vs actual late rate", "Calibration: estimates match reality closely", TEAL]].forEach(([v, l, sub, col], i) => {
    const x = 0.5 + (i % 2) * 2.45, y = 1.5 + Math.floor(i / 2) * 1.55;
    card(s, x, y, 2.3, 1.4, MIST, "metric-" + i);
    T(s, v, { x: x + 0.15, y: y + 0.1, w: 2.05, h: 0.45, fontSize: i === 3 ? 19 : 24, bold: true, color: col, fontFace: "Cambria", valign: "middle" });
    T(s, l, { x: x + 0.15, y: y + 0.55, w: 2.05, h: 0.3, fontSize: 11, bold: true });
    T(s, sub, { x: x + 0.15, y: y + 0.85, w: 2.05, h: 0.5, fontSize: 10, color: SLATE });
  });
  s.addChart(pres.charts.BAR, [{ name: "Late invoices caught", labels: ["Simple rule: late last time", "AI model"], values: [821, 1078] }], {
    x: 5.5, y: 1.45, w: 4.0, h: 2.5, barDir: "col", chartColors: [HEX.slate, HEX.teal], invertedColors: [HEX.slate, HEX.teal],
    showTitle: true, title: "Late invoices in the riskiest 20% (of 1,690)", titleFontSize: 11, titleColor: HEX.navy, titleFontFace: "+mn-lt",
    showValue: true, dataLabelPosition: "outEnd", dataLabelFontSize: 12, dataLabelColor: HEX.ink, dataLabelFontFace: "+mn-lt", dataLabelFormatCode: "#,##0",
    catAxisLabelColor: HEX.ink, catAxisLabelFontSize: 10, catAxisLabelFontFace: "+mn-lt", valAxisHidden: true, valGridLine: { style: "none" }, catGridLine: { style: "none" }, showLegend: false,
  });
  T(s, [{ text: "Stage 2 (synthetic notes, 320 invoices): ", options: { bold: true } }, { text: "ranking improved 3.7 points; a best case." , options: { breakLine: true } }, { text: "Accuracy: not used. With 13.5% late, calling everything \"on time\" scores 86.5%.", options: {} }], { x: 5.5, y: 4.05, w: 4.0, h: 1.0, fontSize: 11 });
  s.addNotes("All figures are real test results on months the model never saw. Of 12,526 invoices, 1,690 were paid late. At the High risk cut-off the model flagged 2,204; 1,020 of them were late (precision 46%), 1,184 were paid on time (false alarms), and it missed 670 late invoices (recall 60%). Calibration: average estimate 12.7% against an actual late rate of 13.5%. Against a simple rule (customers who were late last time), the riskiest 20% by the model holds 1,078 late invoices versus 821 for the rule. Stage 2 on the IBM set with synthetic notes improved ranking quality by 3.7 points (95% interval 0.4 to 7.3); treat it as an upper bound. Accuracy is not reported because it flatters rare outcomes. Fairness: five customer groups are flagged unevenly; in the app they go to human review. Conclusion: good enough to prioritise attention, not to automate decisions.");

  // 11 Responsible use
  s = content("Supporting decisions, not replacing people", "Trust");
  T(s, [{ text: "What can go wrong", options: { bold: true, color: NAVY, breakLine: true } },
    { text: "Some flagged invoices are paid on time", options: { bullet: true, breakLine: true } },
    { text: "Some late invoices are not flagged", options: { bullet: true, breakLine: true } },
    { text: "Customer circumstances change", options: { bullet: true, breakLine: true } },
    { text: "Some customer groups are flagged less fairly; they go to human review", options: { bullet: true, breakLine: true } },
    { text: "Estimates, not guarantees", options: { bullet: true } }], { x: 0.5, y: 1.3, w: 4.0, h: 3.5, fontSize: 14, paraSpaceAfter: 6 });
  const loop = [["AI estimate", I.chart, TEAL, 5.3, 1.3], ["Employee review", I.user, NAVY, 7.6, 1.3], ["Action and outcome", I.hand, GRN, 7.6, 3.35], ["New information, re-check", I.sync, AMB, 5.3, 3.35]];
  loop.forEach(([h, img, col, x, y]) => { disc(s, x + 0.55, y, 0.7, col, img, h); T(s, h, { x: x - 0.1, y: y + 0.75, w: 2.0, h: 0.5, fontSize: 13, bold: true, align: "center", color: NAVY }); });
  arrow(s, 6.75, 1.65, 8.05, 1.65); arrow(s, 8.5, 2.35, 8.5, 3.25); arrow(s, 8.05, 3.7, 6.75, 3.7); arrow(s, 6.2, 3.25, 6.2, 2.35);
  T(s, "A person approves every action", { x: 5.5, y: 4.7, w: 4.0, h: 0.3, fontSize: 12, italic: true, align: "center", color: SLATE });
  s.addNotes("The model will be wrong sometimes: about half of flagged invoices are paid on time, and about 40% of late invoices are not flagged. Circumstances change, and the re-check helps catch that. Our fairness check found five customer groups where flag rates are uneven; the app routes those to human review rather than hiding the issue. The working rule: the app proposes, a person decides, and outcomes feed back into the next model.");

  // 12 Value
  pres.addSection({ title: "Value" });
  s = content("From reactive collections to proactive receivables", "Value");
  T(s, "Intended benefits: not yet measured in a live business", { x: 0.5, y: 1.05, w: 9, h: 0.3, fontSize: 13, italic: true, color: SLATE });
  [["Earlier visibility of delays", I.eye], ["Better prioritisation of effort", I.list], ["Clearer cash exposure", I.money], ["Faster discovery of blockers", I.unlock], ["More focused customer follow-up", I.bullseye], ["Better use of team time", I.users]].forEach(([h, img], i) => {
    const x = 0.5 + (i % 3) * 3.05, y = 1.55 + Math.floor(i / 3) * 1.75;
    card(s, x, y, 2.85, 1.5, MIST, "benefit-" + i);
    disc(s, x + 0.2, y + 0.4, 0.7, i % 2 ? NAVY : TEAL, img, "b-icon-" + i);
    T(s, h, { x: x + 1.05, y: y + 0.25, w: 1.65, h: 1.0, fontSize: 14, bold: true, color: NAVY, valign: "middle" });
  });
  s.addNotes("These are intended benefits. The prototype measures prediction quality, not business outcomes such as days sales outstanding or collector hours; those need a pilot with client data. The evidence so far: the model concentrates late invoices in the top of the worklist far better than a simple rule (1,078 versus 821 of 1,690 in the riskiest 20%).");

  // What changes for a client
  s = content("What changes for a real client", "Value");
  s.addTable([[{ text: "Area", options: { bold: true, color: "FFFFFF", fill: { color: HEX.navy } } }, { text: "Today (prototype)", options: { bold: true, color: "FFFFFF", fill: { color: HEX.teal } } }, { text: "At a client", options: { bold: true, color: "FFFFFF", fill: { color: HEX.amber } } }],
    ["Data", "Public invoices, replayed dates", "The client's own billing and payment data, nightly; voluntary book only"],
    ["Models and notes", "Public data; synthetic notes", "Retrained on client data with real collector notes"],
    ["Sending", "Simulated Outbox", "Real email after a person approves, fully logged"],
    ["Access and storage", "One password; browser session", "Sign-in with roles; a database keeps every action"],
    ["Client-specific features", "Not built", "Chosen per client in discovery, e.g. broker portal feed, payment plans, cancellation-notice workflow"]],
    { x: 0.5, y: 1.25, w: 9.0, colW: [2.0, 2.6, 4.4], fontSize: 12, color: HEX.ink, border: { type: "solid", color: HEX.grid, pt: 0.5 }, rowH: 0.55, fontFace: "Calibri" });
  T(s, "The core stays the same: risk scores, reasons, a ranked worklist and a person approving every action.", { x: 0.5, y: 4.75, w: 9, h: 0.3, fontSize: 12, italic: true, color: SLATE });
  s.addNotes("What a client would see differently. The prototype runs on public data with synthetic notes and a simulated Outbox. At a client it runs on the client's own billing and payment data, voluntary book only, with real collector notes, real sending after approval, sign-in with roles and a database. Further features are chosen per client during discovery; the ones listed are examples, not commitments. The core stays the same.");

  // ROI method (business)
  s = content("How we estimate the return", "Value");
  const st = [["Three yearly figures from IT", "Notices sent, premium on them, late-payment accounts"], ["Planning assumptions", "Low, middle and high cases, each labelled"], ["Excel calculator", "Benefit, cost, return and break-even"]];
  st.forEach(([h, d], i) => { const x = 0.5 + i * 3.05; card(s, x, 1.2, 2.8, 1.35, MIST); T(s, h, { x: x + 0.15, y: 1.3, w: 2.5, h: 0.45, fontSize: 15, bold: true, color: NAVY }); T(s, d, { x: x + 0.15, y: 1.8, w: 2.5, h: 0.7, fontSize: 13 }); if (i < 2) arrow(s, x + 2.82, 1.87, x + 3.03, 1.87); });
  card(s, 0.5, 2.8, 4.35, 1.95, "DCEFEA");
  T(s, [{ text: "The question we answer first", options: { bold: true, color: TEAL, breakLine: true } }, { text: "How often must early contact prevent a cancellation notice for this to pay for itself? With sample inputs: about 13% of flagged notices." }], { x: 0.7, y: 2.9, w: 4.0, h: 1.8, fontSize: 14 });
  card(s, 5.15, 2.8, 4.35, 1.95, MIST);
  T(s, [{ text: "Conditions", options: { bold: true, color: AMB, breakLine: true } }, { text: "Client agrees which business is in scope", options: { bullet: true, breakLine: true } }, { text: "Early contact is allowed by regulation and broker agreements", options: { bullet: true, breakLine: true } }, { text: "Final return measured in the pilot", options: { bullet: true } }], { x: 5.3, y: 2.9, w: 4.05, h: 1.8, fontSize: 13, paraSpaceAfter: 3 });
  T(s, "No client figures are shown: real numbers are entered offline, inside company systems.", { x: 0.5, y: 4.85, w: 9, h: 0.3, fontSize: 11, italic: true, color: SLATE });
  s.addNotes("We estimate the return from three yearly figures available in IT systems, entered offline into a spreadsheet with labelled planning assumptions in low, middle and high cases. Rather than claim a dollar figure, we lead with break-even: how often early contact must prevent a cancellation notice for the solution to pay for itself. With sample inputs that is about 13%. The client must agree the scope of business, early contact must be allowed, and the real return is measured in the pilot.");

  // 13 Close
  s = pres.addSlide({ masterName: "DARK_CLOSE", sectionTitle: "Value" });
  s.addText("See the risk before the payment becomes late", { placeholder: "title" });
  ["Spot likely delays early", "Know which invoices need attention", "See why an invoice is risky", "Re-check when new information arrives", "Act in time, with a person in charge"].forEach((t, i) => {
    s.addShape(pres.shapes.OVAL, { x: 0.65, y: 1.75 + i * 0.45, w: 0.2, h: 0.2, fill: { color: AMB }, line: { type: "none" } });
    T(s, t, { x: 1.0, y: 1.67 + i * 0.45, w: 4.2, h: 0.35, fontSize: 15, color: WHITE, valign: "middle" });
  });
  T(s, "“We cannot control when every customer pays. But we can improve how early we identify payment risks, how intelligently we prioritise our attention, and how proactively we respond.”", { x: 5.6, y: 1.65, w: 3.9, h: 2.4, fontSize: 16, italic: true, color: "CADCE8", fontFace: "Cambria" });
  T(s, [{ text: "Try it: ", options: { bold: true, color: "FFFFFF" } }, { text: "late-payment-risk-app.streamlit.app", options: { bold: true, color: "F2C27B", hyperlink: { url: "https://late-payment-risk-app.streamlit.app/" } } }, { text: "  ·  Password: demo2026", options: { bold: true, color: "FFFFFF" } }], { x: 0.65, y: 4.08, w: 8.8, h: 0.3, fontSize: 12 });
  T(s, "Next with client data: retrain on their invoices, use real collector notes, fix fairness gaps, pilot with one team.", { x: 0.65, y: 4.5, w: 8.8, h: 0.5, fontSize: 12, color: "9FB6C8" });
  s.addNotes("Close on the five things the application does and the closing statement. The next step is a pilot on client data: retrain on their invoices, use real collector notes for the 10-day check, address the fairness gaps per group, and measure business outcomes with one collections team.");

  await pres.writeFile({ fileName: "/home/claude/deck/late_payment_prediction.pptx" });
  await applyTheme("/home/claude/deck/late_payment_prediction.pptx", THEME);
  console.log("ok");
})().catch(e => { console.error(e); process.exit(1); });
