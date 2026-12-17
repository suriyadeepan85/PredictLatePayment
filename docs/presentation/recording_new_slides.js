// @@whatsnew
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
  s.addNotes(__NOTES__);

// @@benefits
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
  s.addNotes(__NOTES__);

// @@trends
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
  s.addNotes(__NOTES__);

// @@compete
  s = content("Competitors, and our advantage", "Main story");
  card(s, 0.5, 1.05, 4.0, 3.9, MIST);
  T(s, "Already in this space", { x: 0.7, y: 1.15, w: 3.6, h: 0.35, fontSize: 14, bold: true, color: NAVY });
  bullets(s, ["HighRadius: payment-date prediction, AI worklist, AR agents", "Billtrust: agentic receivables, payment signals", "Microsoft Dynamics 365 Finance: late-payment probability per invoice", "Quadient, Zuora: receivables automation with AI"], { x: 0.7, y: 1.55, w: 3.65, h: 2.4, fontSize: 12, paraSpaceAfter: 6 });
  T(s, "Strong vendors: we do not compete as a platform.", { x: 0.7, y: 4.25, w: 3.6, h: 0.55, fontSize: 11.5, italic: true, color: SLATE });
  card(s, 4.7, 1.05, 4.8, 3.9, "DCEFEA");
  T(s, "Our advantage", { x: 4.9, y: 1.15, w: 4.4, h: 0.35, fontSize: 14, bold: true, color: TEAL });
  bullets(s, ["Built for insurance billing: insured or broker, cancellation notices, voluntary book", "Designed to run inside the client's own environment, on its own data", "Notes-driven re-check 10 days before due, with plain reasons and a call brief", "A light layer beside the existing billing system: no platform replacement", "Hard to copy: insurance billing know-how plus access to the client's data and notes, where Cognizant already supports billing. No patent claimed."], { x: 4.9, y: 1.55, w: 4.45, h: 3.35, fontSize: 12, paraSpaceAfter: 5 });
  crit(s, "Criterion 3 · Competitive advantage");
  s.addNotes(__NOTES__);

// @@market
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
  s.addNotes(__NOTES__);

// @@reuse
  s = content("Scalable and reusable: configure, do not rebuild", "Main story");
  [["Already reusable in the build", ["One score() function: swap the model, keep the app", "Data contract and quality rules for any invoice source", "Settings in files: reason words, masking, message templates, AI prompts", "Cut-offs and grace period adjustable", "Already runs on two different public datasets"], TEAL, "DCEFEA"],
   ["To set up a new business", ["Map its fields to the data contract", "Set grace period, cut-offs and labels", "Retrain on its own invoice history", "Switch on notes only if they beat history alone", "Pilot with one team, then scale"], NAVY, MIST],
   ["Where it applies", ["Other insurance carriers and lines of business", "Utilities, telecom, distribution: any invoice-based billing", "Other Cognizant teams facing late payments", "Path to a packaged asset: connectors, training pipeline, app and the guarded AI module"], AMB, "FBEFD9"]].forEach(([h, items, col, fill], i) => {
    const x = 0.5 + i * 3.05; card(s, x, 1.05, 2.85, 3.9, fill);
    T(s, h, { x: x + 0.18, y: 1.12, w: 2.5, h: 0.5, fontSize: 13.5, bold: true, color: col, valign: "middle" });
    bullets(s, items, { x: x + 0.18, y: 1.65, w: 2.55, h: 3.25, fontSize: 11.5, paraSpaceAfter: 5 });
  });
  crit(s, "Criterion 7 · Scalable and reusable");
  s.addNotes(__NOTES__);
